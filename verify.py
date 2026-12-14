"""Audit published results. Add --live after running the local reproduction commands."""

import argparse
import json

import books
import library
import pilot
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


def audit(live=False):
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled.")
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
