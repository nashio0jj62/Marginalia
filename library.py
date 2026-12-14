"""Local shelf. A book and all its embeddings are committed together."""

import json
import os
import sqlite3
from array import array
from contextlib import closing
from pathlib import Path
from time import perf_counter

import pilot
from books import passages

HOME = Path(os.getenv("MARGINALIA_DATA", pilot.HERE / ".data"))
DB = HOME / "library.sqlite3"


def connect():
    db = sqlite3.connect(DB)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return closing(db)


def init():
    HOME.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS books (
          id TEXT PRIMARY KEY, title TEXT, author TEXT, format TEXT, unit TEXT,
          total INTEGER, progress INTEGER, cover BLOB, sample INTEGER UNIQUE,
          added TEXT DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS chunks (
          book TEXT REFERENCES books ON DELETE CASCADE,
          id TEXT, chapter INTEGER, body TEXT, original TEXT, vector BLOB,
          PRIMARY KEY (book,id)
        );
        CREATE TABLE IF NOT EXISTS exchanges (
          book TEXT REFERENCES books ON DELETE CASCADE,
          progress INTEGER, question TEXT, answer TEXT
        );
        """)


def lookup(db, book):
    row = db.execute(
        """SELECT id,title,author,format,unit,total,progress,
                      cover IS NOT NULL AS cover, sample FROM books WHERE id=?""",
        (book,),
    ).fetchone()
    if not row:
        raise LookupError("Book not found.")
    return dict(row)


def index(key, book, fmt, sample=None, progress=0):
    docs = passages(book.chapters)
    vectors = pilot.vectors([f"title: {book.title} | text: " + p["body"] for p in docs])
    with connect() as db, db:
        db.execute(
            """INSERT INTO books(id,title,author,format,unit,total,progress,cover,sample)
                      VALUES(?,?,?,?,?,?,?,?,?)""",
            (
                key,
                book.title,
                book.author,
                fmt,
                book.unit,
                len(book.chapters),
                progress,
                book.cover,
                sample,
            ),
        )
        db.executemany(
            "INSERT INTO chunks VALUES(?,?,?,?,?,?)",
            [
                (key, p["id"], p["chapter"], p["body"], p["original"], array("d", v).tobytes())
                for p, v in zip(docs, vectors, strict=True)
            ],
        )
        return lookup(db, key)


def rank(question, docs, vectors, qv, limit, method="hybrid", k=pilot.K):
    eligible = [
        i for i, p in enumerate(docs) if method in {"whole", "post"} or p["chapter"] <= limit
    ]
    if not eligible:
        return []

    def cosine(i):
        return sum(x * y for x, y in zip(qv, vectors[i], strict=True))

    dense = sorted(eligible, key=cosine, reverse=True)
    if method == "hybrid":
        return pilot.hybrid(question, docs, eligible, dense, k)
    return [docs[i] for i in dense[:k] if method != "post" or docs[i]["chapter"] <= limit]


def retrieve(key, progress, question):
    start = perf_counter()
    with connect() as db:
        rows = db.execute(
            """SELECT id,chapter,body,original,vector FROM chunks
                           WHERE book=? AND chapter<=? ORDER BY rowid""",
            (key, progress),
        )
        docs, vectors = [], []
        for row in rows:
            doc = dict(row)
            vectors.append(array("d", doc.pop("vector")))
            docs.append(doc)
    if not docs:
        return [], 0
    [qv] = pilot.vectors(["task: search result | query: " + question])
    return rank(question, docs, vectors, qv, progress), round((perf_counter() - start) * 1000)


def history(db, key, progress):
    rows = db.execute(
        """SELECT question,answer,progress FROM exchanges
                       WHERE book=? AND progress<=? ORDER BY rowid""",
        (key, progress),
    )
    return [
        dict(question=r["question"], through=r["progress"], **json.loads(r["answer"])) for r in rows
    ]
