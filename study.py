"""Refresh the separate application benchmark and evaluate the extractive reader."""

import argparse
import json
import random
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from statistics import median
from time import perf_counter

import library
import pilot
import reader
from books import WORD, passages
from report import get, methods, verify
from samples import edition

SETS = {11: "queries.json", 55: "oz-queries.json", 120: "experiments/treasure-queries.json"}


def bootstrap(books, left="whole", right="hybrid", metric="safe_hit"):
    groups = []
    for rows in books:
        chapters = defaultdict(list)
        for r in rows:
            chapters[r["through"]].append((int(r[left][metric]), int(r[right][metric])))
        groups.append(
            [
                (sum(x for x, _ in values), sum(y for _, y in values), len(values))
                for values in chapters.values()
            ]
        )
    rng = random.Random(42)
    delta, margin = [], []
    for _ in range(10000):
        sample = [g for group in groups for g in rng.choices(group, k=len(group))]
        a, b, n = map(sum, zip(*sample))
        delta.append(100 * (b - a) / n)
        # In percentage points, success beyond the specified relative target.
        margin.append(100 * (b - 1.30 * a) / n)

    def interval(xs):
        xs.sort()
        return [round(xs[i], 3) for i in (249, 9749)]

    return {"change_pp": interval(delta), "above_30_percent_pp": interval(margin)}


def benchmark(number, manifest):
    book = edition(number)
    docs = passages(book.chapters)
    queries = get(SETS[number])
    texts = [f"title: {book.title} | text: " + p["body"] for p in docs]
    dv = pilot.vectors(texts)
    rows = []
    for index, q in enumerate(queries):
        start = perf_counter()
        [qv] = pilot.vectors(["task: search result | query: " + q["question"]])
        embedding = round((perf_counter() - start) * 1000, 3)
        timings = defaultdict(list)
        rankings = {}
        for repeat in range(5):
            keys = list(methods)
            shift = (index + repeat) % len(keys)
            for method in keys[shift:] + keys[:shift]:
                start = perf_counter()
                ranking = library.rank(q["question"], docs, dv, qv, q["read_through"], method)
                timings[method].append(round((perf_counter() - start) * 1000, 3))
                rankings[method] = ranking
        gold = pilot.relevant(docs, q["evidence"])
        scores = {m: pilot.evaluate(r, gold, q["read_through"]) for m, r in rankings.items()}
        rows.append(
            dict(
                id=q["id"],
                through=q["read_through"],
                eligible_evidence=gold,
                embedding_ms=embedding,
                rank_ms=timings,
                **scores,
            )
        )
    digest = pilot.sha("\n".join(" ".join(WORD.findall(t.lower())) for t in book.chapters))
    run = {
        "timestamp": datetime.now(UTC).isoformat(),
        "model": pilot.MODEL,
        "manifest": manifest[pilot.MODEL],
        "corpus_sha256": digest,
        "questions_sha256": pilot.sha(json.dumps(queries, sort_keys=True)),
        "k": pilot.K,
        "width": pilot.WIDTH,
        "stride": pilot.STRIDE,
        "passages": len(docs),
        "rows": rows,
    }
    verify(run, queries)
    return run


def probes(manifest, labels="experiments/probes.json", retrieve=library.retrieve):
    rows = []
    # Separate retrieval and generation phases to avoid repeated model swaps on a small GPU.
    questions = get(labels)
    contexts = [retrieve("pg" + str(q["book"]), q["through"], q["question"]) for q in questions]
    for q, (docs, ms) in zip(questions, contexts, strict=True):
        start = perf_counter()
        response = reader.answer(q["question"], docs, q["through"])
        duration = round(1000 * (perf_counter() - start))
        source = response["source"]
        expected = bool(q["terms"])
        valid, citation = None, None
        if source:
            original = next(p["original"] for p in docs if p["id"] == source["id"])
            valid = (
                response["answer"] == original[source["start"] : source["end"]]
                and source["chapter"] <= q["through"]
            )
            citation = {
                "id": source["id"],
                "start": source["start"],
                "end": source["end"],
                "sha256": pilot.sha(response["answer"]),
            }
        passed = (
            bool(source)
            and valid
            and source["chapter"] == q["evidence"]
            and all(t in WORD.findall(response["answer"].lower()) for t in q["terms"])
            if expected
            else not source
        )
        rows.append(
            {
                "id": q["id"],
                "ids": [d["id"] for d in docs],
                "retrieval_ms": ms,
                "generation_ms": duration,
                "reason": response["reason"],
                "citation": citation,
                "exact_citation": valid,
                "passed": passed,
            }
        )
        print(q["id"], passed, response["reason"], response["answer"], flush=True)
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "model": reader.CHAT_MODEL,
        "manifest": manifest[reader.CHAT_MODEL],
        "embedding_manifest": manifest[pilot.MODEL],
        "questions_sha256": pilot.sha(json.dumps(questions, sort_keys=True)),
        "rows": rows,
    }


def describe(rows):
    for m in methods:
        print(m, *(sum(row[m][field] for row in rows) for field in ("hit", "future", "safe_hit")))
        if "rank_ms" in rows[0]:
            rank = [median(r["rank_ms"][m]) for r in rows]
            print(
                "Median ranking, p50 and p95 query + ranking (ms)",
                median(rank),
                median(r["embedding_ms"] + x for r, x in zip(rows, rank)),
                sorted(r["embedding_ms"] + x for r, x in zip(rows, rank))[
                    int(0.95 * len(rows) - 0.001)
                ],
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=library.HOME / "rerun")
    parser.add_argument("--generation", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    with pilot.http.open(pilot.URL + "/api/tags", timeout=10) as r:
        manifest = {m["name"]: m["digest"] for m in json.load(r)["models"]}
    if args.generation:
        result = probes(manifest)
        (args.out / "generation.json").write_text(
            json.dumps(result, indent=2) + "\n", encoding="utf-8"
        )
    else:
        runs = []
        for number in SETS:
            result = benchmark(number, manifest)
            (args.out / f"app-{number}.json").write_text(
                json.dumps(result, indent=2) + "\n", encoding="utf-8"
            )
            runs.append(result["rows"])
            describe(result["rows"])
        original = [get(name)["rows"] for name in ("comparison.json", "oz-results.json")]
        intervals = {}
        for label, books in (
            ("pilot", original),
            ("application", runs[:2]),
            ("treasure", runs[2:]),
        ):
            intervals[label] = {m: bootstrap(books, metric=m) for m in ("safe_hit", "hit")}
            intervals[label]["pre_to_hybrid"] = bootstrap(books, "pre")
            print(label, intervals[label])
        (args.out / "intervals.json").write_text(
            json.dumps(intervals, indent=2) + "\n", encoding="utf-8"
        )
