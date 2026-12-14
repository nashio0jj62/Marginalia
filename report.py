"""Recompute the pilot metrics and paired uncertainty without a model or book."""
from collections import defaultdict
import json
import hashlib
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
methods = {"whole":"Whole book","post":"Filter after top five","pre":"Filter before top five",
           "hybrid":"Filter first + dense and BM25"}
def get(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))

def verify(run, queries):
    assert run["questions_sha256"] == hashlib.sha256(json.dumps(queries, sort_keys=True).encode()).hexdigest()
    assert len(queries)==len({q["id"] for q in queries})==len(run["rows"])
    for row,q in zip(run["rows"],queries,strict=True):
        assert row["id"]==q["id"] and row["through"]==q["read_through"]
        e=q["evidence"]
        for method in methods:
            if method not in row and method=="hybrid":
                continue
            r=row[method]
            assert len(r["ids"])<=5 and len(set(r["ids"]))==len(r["ids"])
            if method!="post":
                assert len(r["ids"])==5
            spans=[tuple(map(int,p.split(":"))) for p in r["ids"]]
            future=any(ch>row["through"] for ch,_ in spans)
            hit=any(ch==e["chapter"] and a<=e["word_start"]<e["word_end"]<=a+run["width"]
                    for ch,a in spans)
            assert (hit,future,hit and not future)==(r["hit"],r["future"],r["safe_hit"])
            assert method=="whole" or not future
        assert row["post"]["ids"] == [p for p in row["whole"]["ids"] if int(p.split(":")[0])<=row["through"]]
        assert row["pre"]["ids"][:len(row["post"]["ids"])] == row["post"]["ids"]

def ci(rows, left, right, metric="safe_hit"):
    groups=defaultdict(list)
    for r in rows:
        groups[r["through"]].append(int(r[right][metric])-int(r[left][metric]))
    assert len(set(map(len,groups.values())))==1
    sums=[sum(g) for g in groups.values()]
    rng=random.Random(42)
    values=sorted(100 * sum(rng.choices(sums,k=len(sums)))/len(rows) for _ in range(10000))
    return values[249],values[9749]

def report(oz=False):
    qs=get("oz-queries.json" if oz else "queries.json")
    file="oz-results.json" if oz else "comparison.json"
    run=get(file)
    verify(run,qs)
    initial=get("pilot-results.json") if not oz else run
    verify(initial,qs)
    for key in ("corpus_sha256","questions_sha256","model","manifest","width","stride","k","passages"):
        assert initial[key]==run[key]
    rows=run["rows"]
    same=all(a[k]["ids"]==b[k]["ids"] for a,b in zip(initial["rows"],rows,strict=True)
             for k in ("whole","post","pre"))
    n=len(rows)
    title="The Wonderful Wizard of Oz · Transfer check" if oz else "Alice’s Adventures in Wonderland · Development"
    lines=["# Marginalia · "+title, "",
       "## Retrieval pilot · 14 December 2026", "",
       "A reader finishes a chapter and asks about a detail. The reader sees up to five passages. "
       "A useful result must include the annotated evidence and keep every displayed passage within the reading boundary.",
       "", "The primary measure, **safe hit@5**, is the share of questions passing both checks. "
       "The secondary measure, **hit@5**, asks only whether the evidence is present. "
       "A later chapter is a boundary violation even if the text happens to reveal no plot detail.",
       "", "| Method | Hit@5 | Questions with future text | Safe hit@5 | Passages returned |",
       "| --- | ---: | ---: | ---: | ---: |"]
    for key, name in methods.items():
        hits,leaks,safe=[sum(r[key][f] for r in rows) for f in ["hit","future","safe_hit"]]
        shown=sum(len(r[key]["ids"]) for r in rows)
        lines.append(f"| {name} | {hits}/{n} ({hits/n:.1%}) | {leaks}/{n} | {safe}/{n} ({safe/n:.1%}) | {shown} |")
    lines+=["","## Paired comparisons","",
            "| Change | Wins / losses | Safe hit change | Relative lift | 95% interval for change |",
            "| --- | ---: | ---: | ---: | ---: |"]
    for a,b in [("whole","pre"),("post","pre"),("pre","hybrid"),("whole","hybrid")]:
        diffs=[int(r[b]["safe_hit"])-int(r[a]["safe_hit"]) for r in rows]
        base=sum(r[a]["safe_hit"] for r in rows)
        lo,hi=ci(rows,a,b)
        lines.append(f"| {methods[a]} → {methods[b]} | {diffs.count(1)} / {diffs.count(-1)} | "
                     f"{100*sum(diffs)/n:+.1f} pp | {sum(diffs)/base:+.1%} | {lo:+.1f} to {hi:+.1f} pp |")
    raw0=sum(r["whole"]["hit"] for r in rows)
    raw1=sum(r["hybrid"]["hit"] for r in rows)
    lo,hi=ci(rows,"whole","hybrid","hit")
    repeat=("The settings were fixed on Alice before this second book was scored. One run was performed on Oz."
            if oz else f"The three dense rankings matched across both launches for every question: **{same}**. "
            "The two runs use the same questions, so the sample size stays at 36.")
    lines+=["",f"Ordinary hit@5 changed from {raw0}/{n} to {raw1}/{n}, a relative lift of "
            f"{(raw1-raw0)/raw0:+.1%}. The paired interval for its absolute change is {lo:+.1f} to {hi:+.1f} pp.",
            "", "Intervals use 10,000 paired resamples of chapter groups with seed 42. "
            "They describe variation across chapters within one book. They do not estimate variation across novels.",
            "",repeat,
            "", "## Individual cases", "",
            "A check means the evidence was present and every returned chunk respected the reading boundary. "
            f"A dash means at least one condition failed. See the [raw rankings]({file}).","",
            "| ID | Read through | Whole | Post | Pre | Hybrid | Question |",
            "| --- | ---: | ---: | ---: | ---: | ---: | --- |"]
    for q,r in zip(qs,rows,strict=True):
        marks=" | ".join("✓" if r[k]["safe_hit"] else "—" for k in methods)
        lines.append(f"| {q['id']} | {r['through']} | {marks} | {q['question']} |")
    lines+=["","[Study design, limitations and reproduction](README.md)",""]
    (HERE/("OZ.md" if oz else "RESULTS.md")).write_text("\n".join(lines),encoding="utf-8",newline="\n")
    print("\n".join(lines[:27]))
def summary():
    books = [get(name)["rows"] for name in ("comparison.json","oz-results.json")]
    rows = books[0]+books[1]
    lines = ["# Marginalia · Two-book retrieval results", "",
             "Questions are weighted equally. Alice contributes 36 questions and Oz contributes 24.",
             "", "| Search method | Hit@5 | Returned later text | Safe hit@5 |",
             "| --- | ---: | ---: | ---: |"]
    for k,title in methods.items():
        totals = [sum(r[k][f] for r in rows) for f in ("hit","future","safe_hit")]
        lines.append("| "+title+" | "+" | ".join(f"{v}/{len(rows)} ({v/len(rows):.1%})" for v in totals)+" |")
    lines += ["", "## Whole-book dense retrieval compared with the filtered hybrid", ""]
    for metric, title in [("safe_hit","Safe hit@5"),("hit","Hit@5")]:
        base = sum(r["whole"][metric] for r in rows)
        final = sum(r["hybrid"][metric] for r in rows)
        samples = []
        for book in books:
            diffs = defaultdict(int)
            for r in book:
                diffs[r["through"]] += int(r["hybrid"][metric])-int(r["whole"][metric])
            samples.append(list(diffs.values()))
        rng=random.Random(42)
        values=sorted(100*sum(sum(rng.choices(s,k=len(s))) for s in samples)/len(rows)
                      for _ in range(10000))
        lines.append(f"- **{title}** increased by {100*(final-base)/len(rows):.1f} percentage points "
                     f"({(final-base)/base:+.1%} relative). The 95% interval for the change was "
                     f"{values[249]:+.1f} to {values[9749]:+.1f} percentage points.")
    lines += ["", "Paired bootstrap over chapters within each book, 10,000 draws, seed 42. "
              "The interval covers question variation within these books. It cannot establish performance on other titles.",
              "", "[Alice cases](RESULTS.md) · [Oz cases](OZ.md) · [Method and interpretation](README.md)", ""]
    (HERE/"SUMMARY.md").write_text("\n".join(lines),encoding="utf-8",newline="\n")

if __name__=="__main__":
    report()
    report(oz=True)
    summary()
