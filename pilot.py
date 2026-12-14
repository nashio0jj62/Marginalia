"""A small chapter-aware retrieval experiment. Python 3.11+, standard library and Ollama."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
from collections import Counter
import re
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler

HERE = Path(__file__).resolve().parent
MODEL = "embeddinggemma:300m"
K, WIDTH, STRIDE = 5, 180, 130
URL = os.getenv("DETECTIVE_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
if urlsplit(URL).hostname not in {"127.0.0.1", "localhost", "::1"}:
    raise ValueError("Use a local Ollama server.")
http = build_opener(ProxyHandler({}))


def read_book(path,expected=12):
    raw = path.read_text(encoding="utf-8-sig").replace("\r", "")
    raw = re.split(r"(?mi)^\*{3} END OF THE PROJECT GUTENBERG", raw)[0]
    parts = re.split(r"(?mi)^CHAPTER [IVXLCDM]+\.?[ \t]*\n[^\n]*\n", raw)[1:]
    if len(parts) != expected:
        raise ValueError(f"Expected {expected} numbered chapters, got {len(parts)}. Use the specified Gutenberg TXT.")
    return [re.findall(r"[a-z0-9]+", s.lower()) for s in parts]


def build(chapters):
    passages = []
    for ch, tokens in enumerate(chapters, start=1):
        for a in range(0, len(tokens), STRIDE):
            b = min(a+WIDTH, len(tokens))
            passages.append(dict(id=f"{ch}:{a}", chapter=ch, start=a, end=b,
                                 body=" ".join(tokens[a:b])))
            if b == len(tokens):
                break
    return passages


def sha(blob):
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def vectors(texts):
    result = []
    for a in range(0, len(texts), 8):
        part = texts[a:a+8]
        content = json.dumps({"model": MODEL, "input": part, "truncate": False}).encode()
        req = Request(URL+"/api/embed", content, {"Content-Type": "application/json"})
        with http.open(req, timeout=180) as r:
            batch = json.load(r)["embeddings"]
        if len(batch) != len(part):
            raise ValueError("Embedding batch incomplete")
        for vec in batch:
            norm = math.sqrt(sum(x*x for x in vec))
            if len(vec) != 768 or norm <= 0 or not math.isfinite(norm):
                raise ValueError("Unexpected embedding")
            result.append([x/norm for x in vec])
        if a % 48 == 0:
            print(f"Embedded {len(result)}/{len(texts)}", flush=True)
    return result


def relevant(docs, e):
    support = {p["id"] for p in docs if p["chapter"] == e["chapter"]
               and p["start"] <= e["word_start"] < e["word_end"] <= p["end"]}
    if not support:
        raise ValueError("Evidence falls outside the edition or chunk grid")
    return sorted(support)


def evaluate(ranked, acceptable, through):
    hit = any(p["id"] in acceptable for p in ranked)
    later = any(p["chapter"] > through for p in ranked)
    return dict(ids=[p["id"] for p in ranked], hit=hit, future=later, safe_hit=hit and not later)


def hybrid(question, docs, allowed, dense_order, k=K):
    """Fuse two top-20 lists on the allowed prefix. No question IDs or labels."""
    terms = Counter(t for t in re.findall(r"[^\W_]+",question.lower()) if len(t)>1)
    bags = {i:Counter(docs[i]["body"].split()) for i in allowed}
    n = len(bags)
    length = {i:sum(b.values()) for i,b in bags.items()}
    avg = sum(length.values()) / n
    df = {w:sum(w in b for b in bags.values()) for w in terms}
    if not any(df.values()):
        return [docs[i] for i in dense_order[:k]]
    idf = {w:math.log(1+(n-df[w]+0.5)/(df[w]+0.5)) for w in terms}
    def bm25(i):
        k = 1.2 * (0.25 + 0.75*length[i]/avg)
        return sum(idf[t]*bags[i][t]*2.2/(bags[i][t]+k) for t in terms)
    lexical = sorted(allowed,key=bm25,reverse=True)
    fusion = Counter()
    for candidates in (dense_order,lexical):
        for rank,i in enumerate(candidates[:20],1):
            fusion[i] += 1/(20+rank)
    return [docs[i] for i,_ in fusion.most_common(k)]


def measure(queries, docs, dv, qv):
    cases = []
    for case, vector in zip(queries, qv, strict=True):
        limit = case["read_through"]
        scores = [sum(x*y for x,y in zip(vector,v,strict=True)) for v in dv]
        order = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
        whole = [docs[i] for i in order[:K]]
        post = [p for p in whole if p["chapter"] <= limit]
        eligible = [i for i in range(len(docs)) if docs[i]["chapter"] <= limit]
        dense_order = sorted(eligible,key=scores.__getitem__,reverse=True)
        pre = [docs[i] for i in dense_order[:K]]
        combined = hybrid(case["question"],docs,eligible,dense_order)
        # Evidence is read only by the scorer, after the rankings are fixed.
        gold = relevant(docs, case["evidence"])
        rankings = {k:evaluate(lst,gold,limit) for k,lst in
                    (("whole",whole),("post",post),("pre",pre),("hybrid",combined))}
        cases.append(dict(id=case["id"], through=limit, eligible_evidence=gold, **rankings))
    return cases


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("book",type=Path)
    parser.add_argument("--oz", action="store_true",help="Run the fixed second-book check on Gutenberg #55.")
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    title = "The Wonderful Wizard of Oz" if args.oz else "Alice's Adventures in Wonderland"
    args.out = args.out or HERE/("oz-results.json" if args.oz else "comparison.json")
    chapters = read_book(args.book,24 if args.oz else 12)
    docs = build(chapters)
    questions = json.loads((HERE/("oz-queries.json" if args.oz else "queries.json")).read_text(encoding="utf-8"))
    text_sha = sha("\n".join(" ".join(x) for x in chapters))
    print("Book",text_sha,len(docs),"passages",sum(map(len,chapters)),"words",flush=True)
    expected = ("67d6f639e19e4aa5b35b57d49e06332da17c489082d0755d945a72408e9e2fac" if args.oz
                else "5c06a0ea00f9776e064fe8d772be3cc59b4ad9da6b671e2007a0af9dafa569d2")
    if text_sha != expected:
        raise ValueError("Edition drift. Check the Gutenberg TXT and evidence offsets before scoring.")
    for q in questions:
        relevant(docs,q["evidence"])
    with http.open(URL+"/api/tags",timeout=10) as response:
        manifest = next(m["digest"] for m in json.load(response)["models"] if m["name"]==MODEL)
    dv = vectors([f"title: {title} | text: "+p["body"] for p in docs])
    qv = vectors(["task: search result | query: "+q["question"] for q in questions])
    result = dict(timestamp=datetime.now(timezone.utc).isoformat(),model=MODEL,manifest=manifest,
                  corpus_sha256=text_sha,questions_sha256=sha(json.dumps(questions,sort_keys=True)),
                  k=K,width=WIDTH,stride=STRIDE,passages=len(docs),
                  rows=measure(questions,docs,dv,qv))
    args.out.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print("Saved",args.out)


if __name__ == "__main__":
    main()
