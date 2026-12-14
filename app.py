"""Single-user loopback API and production web app."""

import json
import mimetypes
from contextlib import asynccontextmanager
from hashlib import sha256
from pathlib import Path
from time import perf_counter
from typing import Annotated
from urllib.error import URLError
from xml.etree.ElementTree import ParseError
from zipfile import BadZipFile

from defusedxml.common import DefusedXmlException
from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints
from pypdf.errors import PyPdfError
from starlette.middleware.trustedhost import TrustedHostMiddleware

import books
import library
import pilot
import reader
from report import get
from stress import subsets
from study import SETS


@asynccontextmanager
async def lifespan(app):
    library.init()
    yield


app = FastAPI(title="Marginalia", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"])


@app.exception_handler(URLError)
@app.exception_handler(TimeoutError)
def offline(request, error):
    return JSONResponse(
        {"detail": "Ollama did not respond. Check the local server and required models."}, 503
    )


def find(db, key):
    try:
        return library.lookup(db, key)
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc


@app.get("/api/books")
def shelf():
    with library.connect() as db:
        return [
            library.lookup(db, r[0])
            for r in db.execute(
                "SELECT id FROM books ORDER BY sample IS NULL DESC, sample, rowid DESC"
            )
        ]


@app.post("/api/books")
def upload(file: UploadFile):
    data = file.file.read(32 * 1024**2 + 1)
    if len(data) > 32 * 1024**2:
        raise HTTPException(413, "The file exceeds 32 MB.")
    key = sha256(data).hexdigest()
    with library.connect() as db:
        if db.execute("SELECT 1 FROM books WHERE id=?", (key,)).fetchone():
            return library.lookup(db, key)
    filename = file.filename or ""
    try:
        book = books.parse(data, filename)
    except (
        BadZipFile,
        ParseError,
        DefusedXmlException,
        PyPdfError,
        KeyError,
        AttributeError,
        IndexError,
        UnicodeError,
        RuntimeError,
    ) as exc:
        raise HTTPException(
            422, "Cannot read this edition. Try a valid, unlocked book file."
        ) from exc
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    return library.index(key, book, Path(filename).suffix[1:].upper())


@app.get("/api/books/{key}/cover")
def cover(key: str):
    with library.connect() as db:
        row = db.execute("SELECT cover FROM books WHERE id=?", (key,)).fetchone()
    if not row or not row[0]:
        raise HTTPException(404, "No cover available.")
    return Response(row[0], media_type="image/jpeg")


@app.delete("/api/books/{key}")
def remove(key: str):
    with library.connect() as db, db:
        find(db, key)
        db.execute("DELETE FROM books WHERE id=?", (key,))
    return {"deleted": True}


class Bookmark(BaseModel):
    through: int = Field(ge=0, strict=True)


class Question(Bookmark):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=800)]


@app.put("/api/books/{key}/bookmark")
def bookmark(key: str, payload: Bookmark):
    with library.connect() as db, db:
        book = find(db, key)
        if payload.through > book["total"]:
            raise HTTPException(422, "Choose a bookmark within this edition.")
        db.execute("UPDATE books SET progress=? WHERE id=?", (payload.through, key))
        return find(db, key)


@app.get("/api/books/{key}/chat")
def chat(key: str):
    with library.connect() as db:
        return library.history(db, key, find(db, key)["progress"])


@app.post("/api/books/{key}/chat")
def ask(key: str, payload: Question):
    with library.connect() as db:
        book = find(db, key)
    if not payload.through or book["progress"] != payload.through:
        raise HTTPException(409, "Check your bookmark and ask again.")
    docs, ms = library.retrieve(key, payload.through, payload.question)
    start = perf_counter()
    result = reader.answer(payload.question, docs, payload.through)
    result.update(retrieval_ms=ms, generation_ms=round((perf_counter() - start) * 1000))
    with library.connect() as db, db:
        db.execute(
            "INSERT INTO exchanges VALUES(?,?,?,?)",
            (key, payload.through, payload.question, json.dumps(result)),
        )
    return dict(question=payload.question, through=payload.through, **result)


@app.get("/api/report", response_class=PlainTextResponse)
def report():
    return (pilot.HERE / "REPORT.md").read_text(encoding="utf-8")


@app.get("/api/evaluation")
def evaluation():
    studies = []
    controls = get("experiments/stress.json")
    groups = subsets(controls["rows"])
    for number, labels in SETS.items():
        questions = get(labels)
        by_id = {q["id"]: q["question"] for q in questions}
        for group in ["treasure"] if number == 120 else ["main", "matched", "delayed"]:
            rows = [
                {k: v for k, v in r.items() if k not in {"pool", "logits"}}
                | {"question": by_id[r["id"]]}
                for r in groups[group]
                if r["book"] == number
            ]
            studies.append(
                {
                    "name": "main" if group == "treasure" else group,
                    "book": number,
                    "passages": get(f"experiments/app-{number}.json")["passages"],
                    "rows": rows,
                }
            )
        runs = {"app": f"experiments/app-{number}.json"}
        if number != 120:
            runs.update(
                pilot="comparison.json" if number == 11 else "oz-results.json",
                replay="experiments/alice.json" if number == 11 else "experiments/oz.json",
            )
        for name, path in runs.items():
            run = get(path)
            rows = [
                {**r, "question": q["question"], "book": number}
                for r, q in zip(run["rows"], questions, strict=True)
            ]
            studies.append(
                {"name": name, "book": number, "passages": run["passages"], "rows": rows}
            )
    return {
        "studies": studies,
        "intervals": get("experiments/intervals.json"),
        "controls": controls["intervals"],
        "heldout": [
            q | r
            for q, r in zip(
                get("experiments/control.json"),
                get("experiments/control-v5.json")["rows"],
                strict=True,
            )
        ],
        "probes": [
            q | r
            for q, r in zip(
                get("experiments/probes.json"),
                get("experiments/generation-v5.json")["rows"],
                strict=True,
            )
        ],
    }


@app.get("/api/evaluation/{number}/{chapter}/{offset}", response_class=PlainTextResponse)
def research_passage(number: int, chapter: int, offset: int):
    # Research data can never address uploaded books, even by guessing a book ID.
    with library.connect() as db:
        row = db.execute(
            """SELECT original FROM chunks JOIN books ON books.id=chunks.book
                          WHERE books.sample=? AND chunks.id=?""",
            (number, f"{chapter}:{offset}"),
        ).fetchone()
    if not row:
        raise HTTPException(404, "Install the public sample editions to read this passage.")
    return row[0]


if (pilot.HERE / "dist").is_dir():
    # Windows registry associations can otherwise serve ES modules as text/plain.
    mimetypes.add_type("text/javascript", ".js")
    app.mount("/", StaticFiles(directory=pilot.HERE / "dist", html=True), name="ui")
