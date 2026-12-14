"""Exploratory bookmark controls and a local CPU cross-encoder, outside the serving path."""

import json
from array import array
from datetime import UTC, datetime
from hashlib import sha256
from time import perf_counter
from urllib.request import urlopen

import library
import pilot
from books import passages
from report import get, methods
from samples import edition
from study import SETS, bootstrap

REVISION = "a09144355adeed5f58c8ed011d209bf8ee5a1fec"
FILES = {
    "onnx/model_quantized.onnx": "e9d8ebf845c413e981c175bfe49a3bfa9b3dcce2a3ba54875ee5df5a58639fbe",
    "tokenizer.json": "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66",
}


def reranker():
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    for name, digest in FILES.items():
        path = library.HOME / name.split("/")[-1]
        if not path.exists():
            url = f"https://huggingface.co/Xenova/ms-marco-MiniLM-L-6-v2/resolve/{REVISION}/{name}"
            with urlopen(url, timeout=90) as reply:
                path.write_bytes(reply.read())
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Unexpected checksum for {name}")

    tok = Tokenizer.from_file(str(library.HOME / "tokenizer.json"))
    tok.enable_padding()
    tok.enable_truncation(max_length=512)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 4
    model = ort.InferenceSession(
        str(library.HOME / "model_quantized.onnx"), opts, providers=["CPUExecutionProvider"]
    )

    def score(query, docs):
        enc = tok.encode_batch([(query, d["original"]) for d in docs])
        inputs = {
            k: np.array([getattr(e, attr) for e in enc], dtype=np.int64)
            for k, attr in (
                ("input_ids", "ids"),
                ("attention_mask", "attention_mask"),
                ("token_type_ids", "type_ids"),
            )
        }
        return model.run(None, inputs)[0].ravel().tolist()

    return score


def subsets(rows):
    shifted = {r["id"] for r in rows if r["lag"]}
    return {
        "main": [r for r in rows if r["book"] != 120 and not r["lag"]],
        "matched": [r for r in rows if r["id"] in shifted and not r["lag"]],
        "delayed": [r for r in rows if r["lag"]],
        "treasure": [r for r in rows if r["book"] == 120],
    }


def intervals(rows):
    result = {}
    for label, subset in subsets(rows).items():
        groups = [
            [r for r in subset if r["book"] == n] for n in sorted({r["book"] for r in subset})
        ]
        result[label] = {
            f"{a}_to_{b}": bootstrap(groups, a, b)
            for a, b in [
                ("whole", "hybrid"),
                ("pre", "hybrid"),
                ("last", "hybrid"),
                ("hybrid", "rerank"),
            ]
        }
    return result


def run():
    score = reranker()
    rows = []
    for n, labels in SETS.items():
        book = edition(n)
        docs = passages(book.chapters)
        with library.connect() as db:
            vectors = {
                r[0]: array("d", r[1])
                for r in db.execute("SELECT id,vector FROM chunks WHERE book=?", (f"pg{n}",))
            }
        dv = [vectors[d["id"]] for d in docs]
        for q in get(labels):
            query = q["question"]
            [qv] = pilot.vectors(["task: search result | query: " + query])
            for lag in (0, 3):
                through = q["read_through"] + lag
                if lag and (n == 120 or through > len(book.chapters)):
                    continue
                ranked = {m: library.rank(query, docs, dv, qv, through, m) for m in methods}
                current = [i for i, d in enumerate(docs) if d["chapter"] == through]
                ranked["last"] = library.rank(
                    query, [docs[i] for i in current], [dv[i] for i in current], qv, through, "pre"
                )
                start = perf_counter()
                pool = library.rank(query, docs, dv, qv, through, k=20)
                assert pool[:5] == ranked["hybrid"]
                logits = score(query, pool)
                ranked["rerank"] = [
                    d for d, _ in sorted(zip(pool, logits, strict=True), key=lambda t: -t[1])[:5]
                ]
                ms = round((perf_counter() - start) * 1000, 3)
                gold = pilot.relevant(docs, q["evidence"])
                rows.append(
                    dict(
                        id=q["id"],
                        book=n,
                        lag=lag,
                        through=through,
                        eligible_evidence=gold,
                        pool=[d["id"] for d in pool],
                        logits=logits,
                        rerank_ms=ms,
                        **{m: pilot.evaluate(r, gold, through) for m, r in ranked.items()},
                    )
                )
                print(q["id"], lag, ms, flush=True)
    for label, subset in subsets(rows).items():
        print(
            label,
            len(subset),
            {m: sum(r[m]["safe_hit"] for r in subset) for m in [*methods, "last", "rerank"]},
        )
    return {
        "timestamp": datetime.now(UTC).isoformat(),
        "revision": REVISION,
        "files": FILES,
        "intervals": intervals(rows),
        "rows": rows,
    }


if __name__ == "__main__":
    (library.HOME / "stress.json").write_text(json.dumps(run(), indent=2) + "\n", encoding="utf-8")
