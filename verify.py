"""Audit published results. Add --live after running the local reproduction commands."""

import argparse
import json

import books
import library
import pilot
import stress
from report import get, methods, verify
from samples import edition
from study import SETS, bootstrap, describe


def verify_grid(run, questions, docs):
    verify(run, questions)
    by_id = {p["id"]: p for p in docs}
    assert len(by_id) == run["passages"]
    for q, r in zip(questions, run["rows"], strict=True):
        gold = pilot.relevant(docs, q["evidence"])
        assert r["eligible_evidence"] == gold
        for method in methods:
            actual = [by_id[k] for k in r[method]["ids"]]
            assert pilot.evaluate(actual, gold, r["through"]) == r[method]


def verify_generation(run, questions, indexes=None):
    assert run["questions_sha256"] == pilot.sha(json.dumps(questions, sort_keys=True))
    for q, r in zip(questions, run["rows"], strict=True):
        assert q["id"] == r["id"]
        assert all(int(i.split(":")[0]) <= q["through"] for i in r["ids"])
        c = r["citation"]
        if c is None:
            assert r["passed"] == (not q["terms"])
            assert r["exact_citation"] is None
            continue
        assert c["id"] in r["ids"] and r["exact_citation"] and c["start"] < c["end"]
        if indexes:
            doc = indexes[q["book"]][c["id"]]
            quote = doc["original"][c["start"] : c["end"]]
            assert pilot.sha(quote) == c["sha256"]
            assert r["passed"] == (
                bool(q["terms"])
                and doc["chapter"] == q["evidence"]
                and all(w in books.WORD.findall(quote.lower()) for w in q["terms"])
            )


def compare(reference, replay):
    for k in (
        "manifest",
        "corpus_sha256",
        "questions_sha256",
        "model",
        "width",
        "stride",
        "k",
        "passages",
    ):
        assert reference[k] == replay[k], k
    for method in methods:
        pairs = list(zip(reference["rows"], replay["rows"], strict=True))
        changed = [x["id"] for x, y in pairs if x[method]["ids"] != y[method]["ids"]]
        print(
            method,
            "ordered lists changed",
            len(changed),
            "safe outcomes changed",
            [x["id"] for x, y in pairs if x[method]["safe_hit"] != y[method]["safe_hit"]],
        )


def verify_controls(run):
    assert run["revision"] == stress.REVISION and run["files"] == stress.FILES
    rows = run["rows"]
    assert run["intervals"] == stress.intervals(rows)
    assert len(rows) == len({(r["id"], r["lag"]) for r in rows}) == 120
    for number, labels in SETS.items():
        source = get(f"experiments/app-{number}.json")
        reference = {r["id"]: r for r in source["rows"]}
        qs = {q["id"]: q for q in get(labels)}
        for r in (row for row in rows if row["book"] == number):
            q = qs[r["id"]]
            old = reference[r["id"]]
            assert r["lag"] in ([0] if number == 120 else [0, 3])
            assert r["through"] == q["read_through"] + r["lag"] <= {11: 12, 55: 24, 120: 34}[number]
            assert r["eligible_evidence"] == old["eligible_evidence"]
            if not r["lag"]:
                assert all(r[m] == old[m] for m in methods)
            assert r["pool"][:5] == r["hybrid"]["ids"] and len(r["pool"]) <= 20
            assert all(int(p.split(":")[0]) <= r["through"] for p in r["pool"])
            assert all(int(p.split(":")[0]) == r["through"] for p in r["last"]["ids"])
            pairs = zip(r["pool"], r["logits"], strict=True)
            assert [p for p, _ in sorted(pairs, key=lambda pair: -pair[1])[:5]] == r["rerank"][
                "ids"
            ]
            for m in [*methods, "last", "rerank"]:
                ids = r[m]["ids"]
                assert len(ids) == len(set(ids)) <= 5
                docs = [{"id": p, "chapter": int(p.split(":")[0])} for p in ids]
                assert r[m] == pilot.evaluate(docs, old["eligible_evidence"], r["through"])
                assert m == "whole" or not r[m]["future"]


def audit(live=False):
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled.")
    verify_controls(get("experiments/stress.json"))
    original, app, indexes = [], [], {}
    for n, filename in SETS.items():
        qs = get(filename)
        run = get(f"experiments/app-{n}.json")
        verify(run, qs)
        repeat = get(f"experiments/repeat/app-{n}.json")
        verify(repeat, qs)
        assert all(
            a[m] == b[m] for a, b in zip(run["rows"], repeat["rows"], strict=True) for m in methods
        )
        app.append(run["rows"])
        if n != 120:
            old = get("comparison.json" if n == 11 else "oz-results.json")
            slug = "alice" if n == 11 else "oz"
            replay = get(f"experiments/{slug}.json")
            verify(old, qs)
            verify(replay, qs)
            original.append(old["rows"])
            print("Pilot replay", n)
            compare(old, replay)
        if live:
            book = edition(n)
            docs = books.passages(book.chapters)
            indexes[n] = {p["id"]: p for p in docs}
            verify_grid(run, qs, docs)
            fresh = get(library.HOME / f"rerun/app-{n}.json")
            verify_grid(fresh, qs, docs)
            print("Live application", n)
            compare(run, fresh)
            describe(fresh["rows"])
            if n != 120:
                grid = pilot.build(pilot.read_book(library.HOME / f"pg{n}.txt", len(book.chapters)))
                new = get(library.HOME / f"{slug}.json")
                for data in (old, replay, new):
                    verify_grid(data, qs, grid)
                print("Live pilot", n)
                compare(old, new)
    verify(get("pilot-results.json"), get("queries.json"))
    intervals = get("experiments/intervals.json")
    for name, group in (("pilot", original), ("application", app[:2]), ("treasure", app[2:])):
        print(name)
        describe([row for run in group for row in run])
        for metric in ("hit", "safe_hit"):
            assert bootstrap(group, metric=metric) == intervals[name][metric]
        assert bootstrap(group, "pre") == intervals[name]["pre_to_hybrid"]
    prompts = get("experiments/probes.json")
    control_labels = get("experiments/control.json")
    if live:
        from control import pushkin

        russian = pushkin()
        indexes["pushkin"] = {p["id"]: p for p in books.passages(russian.chapters)}
    for version in (4, 5):
        dev = get(f"experiments/generation-v{version}.json")
        verify_generation(dev, prompts, indexes)
        control = get(f"experiments/control-v{version}.json")
        verify_generation(control, control_labels, indexes)
        boundary = control["boundary"]
        assert boundary["detected_chapters"] == 14
        assert all(int(p.split(":")[0]) <= 12 for p in boundary["ranked_ids"])
        assert boundary["response"]["source"] is None
        if live:
            assert control["corpus_sha256"] == pilot.sha("\n".join(russian.chapters))
        print(
            "Reader",
            version,
            "development",
            sum(r["passed"] for r in dev["rows"]),
            "control",
            sum(r["passed"] for r in control["rows"]),
        )
    if live:
        fresh_control = get(library.HOME / "control-run.json")
        assert control["corpus_sha256"] == fresh_control["corpus_sha256"]
        verify_generation(fresh_control, control_labels, indexes)
        print("Live control", sum(r["passed"] for r in fresh_control["rows"]))
    for name in ("generation-v1", "generation-v2", "generation"):
        run = get(f"experiments/{name}.json")
        verify_generation(run, prompts, indexes)
        print(name, sum(r["passed"] for r in run["rows"]), "/", len(prompts))
    repeat = get("experiments/repeat/generation.json")
    verify_generation(repeat, prompts, indexes)
    assert all(
        a[k] == b[k]
        for a, b in zip(run["rows"], repeat["rows"], strict=True)
        for k in ("reason", "citation", "passed")
    )
    if live:
        check = get(library.HOME / "rerun/generation.json")
        verify_generation(check, prompts, indexes)
        assert check["manifest"] == run["manifest"]
        print("Live generation", sum(r["passed"] for r in check["rows"]), "/", len(prompts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    audit(parser.parse_args().live)
