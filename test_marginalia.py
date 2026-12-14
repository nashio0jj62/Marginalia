import base64
import re
from io import BytesIO
from zipfile import ZipFile

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from reportlab.pdfgen import canvas

import books
import library
import pilot
import reader
import report
import verify
from app import app


def image():
    stream = BytesIO()
    Image.new("RGB", (70, 120), "green").save(stream, "PNG")
    return stream.getvalue()


def test_epub_spine_and_cover():
    stream = BytesIO()
    with ZipFile(stream, "w") as z:
        z.writestr(
            "META-INF/container.xml",
            '<container><rootfiles><rootfile full-path="OPS/content.opf"/></rootfiles></container>',
        )
        z.writestr(
            "OPS/content.opf",
            """<package xmlns="http://www.idpf.org/2007/opf">
          <metadata><title>The Garden</title><creator>M. Stone</creator></metadata>
          <manifest><item id="cover" href="cover.png" properties="cover-image"/>
          <item id="b" href="b.xhtml"/><item id="a" href="a.xhtml"/></manifest>
          <spine><itemref idref="a"/><itemref idref="b"/></spine></package>""",
        )
        z.writestr("OPS/cover.png", image())
        z.writestr("OPS/b.xhtml", "<p>Future.</p>")
        z.writestr(
            "OPS/a.xhtml",
            '<header class="pg-boilerplate"><p>Title: The Garden</p></header>'
            "<h1>Start</h1><p>Here is a <em>blue</em> petal.</p>",
        )
    book = books.parse(stream.getvalue(), "garden.epub")
    assert (book.title, book.author, book.chapters) == (
        "The Garden",
        "M. Stone",
        ["Here is a blue petal.", "Future."],
    )
    assert book.cover.startswith(b"\xff\xd8")


def test_fb2_russian_sections():
    data = f"""<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0"
         xmlns:l="http://www.w3.org/1999/xlink"><description><title-info>
         <book-title>Сад</book-title><author><first-name>Маша</first-name><last-name>Иванова</last-name></author>
         <coverpage><image l:href="#cover"/></coverpage></title-info></description>
         <body><section><section><p>Алые розы.</p></section><section><p>Зима.</p></section></section></body>
         <body name="notes"><section><p>Конец.</p></section></body>
         <binary id="cover">{base64.b64encode(image()).decode()}</binary></FictionBook>"""
    book = books.parse(data.encode(), "rose.fb2")
    assert (book.title, book.author) == ("Сад", "Маша Иванова")
    assert book.chapters == ["Алые розы.", "Зима."] and book.cover
    assert books.passages(book.chapters)[0]["body"] == "алые розы"


def test_txt_metadata_and_breaks():
    raw = "Название: Сад\r\nАвтор: Маша\r\nГлава первая\r\nЛёд.\r\nГлава вторая\r\nЦветы."
    book = books.parse(raw.encode("cp1251"), "test.TXT")
    assert book.title == "Сад" and book.author == "Маша"
    assert book.chapters == ["Лёд.", "Цветы."]
    assert books.parse(b"Unstructured prose.", "story.txt").unit == "Book"


@pytest.mark.parametrize("kind", ["chapters", "pages", "scan"])
def test_pdf(kind):
    stream = BytesIO()
    pdf = canvas.Canvas(stream)
    pdf.setAuthor("M. Stone")
    pdf.setTitle("Letters")
    for n in (1, 2):
        if kind == "chapters":
            pdf.drawString(40, 730, f"Chapter {n}")
        if kind != "scan":
            pdf.drawString(40, 690, f"Letter number {n}.")
        pdf.showPage()
    pdf.save()
    if kind == "scan":
        with pytest.raises(ValueError, match="OCR"):
            books.parse(stream.getvalue(), "scan.pdf")
        return
    book = books.parse(stream.getvalue(), "letters.pdf")
    assert (book.title, book.author) == ("Letters", "M. Stone")
    assert book.unit == ("Chapter" if kind == "chapters" else "Page")
    assert len(book.chapters) == 2 and "number 2" not in book.chapters[0]


def test_no_chunk_crosses_boundary():
    docs = books.passages(["Blue. " * 310, "Secret ending."])
    assert [p["id"] for p in docs] == ["1:0", "1:130", "2:0"]
    assert all("Secret" not in p["original"] for p in docs[:-1])
    assert pilot.evaluate([], ["1:0"], 1)["safe_hit"] is False
    assert pilot.evaluate(docs, ["1:0"], 1) == {
        "ids": ["1:0", "1:130", "2:0"],
        "hit": True,
        "future": True,
        "safe_hit": False,
    }


def test_lexical_fallback_does_not_prefer_first_document():
    docs = books.passages(["Hello.", "World."])
    assert pilot.hybrid("вопрос", docs, [0, 1], [1, 0]) == [docs[1], docs[0]]


@pytest.mark.parametrize(
    "choice",
    [
        None,
        {},
        {"sentence": -1},
        {"sentence": True},
        {"sentence": 2, "answer": "rain"},
        {"sentence": 1, "answer": "hallucination"},
        {"sentence": 0, "answer": "later"},
    ],
)
def test_unverified_output_never_displayed(monkeypatch, choice):
    docs = books.passages(["It will rain.", "Later events."])

    def select(q, candidates):
        assert all(p["chapter"] == 1 for p, _, _ in candidates)
        return choice

    monkeypatch.setattr(reader, "select", select)
    assert reader.answer("Что дальше?", docs, 1)["answer"] == reader.RUSSIAN


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "DB", tmp_path / "test.db")
    monkeypatch.setattr(pilot, "vectors", lambda texts: [[1.0, 0.0] for _ in texts])
    with TestClient(app) as c:
        yield c


def test_end_to_end_bookmark_and_history(client, monkeypatch):
    sample = b"Title: The Journey\nAuthor: Anonymous\nChapter 1\nI saw rain.\nChapter 2\nWe found treasure."
    files = {"file": ("book.txt", sample)}
    meta = client.post("/api/books", files=files).json()
    assert meta["progress"] == 0 and meta["total"] == 2
    assert client.post("/api/books", files=files).json() == meta
    root = "/api/books/" + meta["id"]
    assert len(client.get("/api/books").json()) == 1
    assert client.put(root + "/bookmark", json={"through": 3}).status_code == 422
    assert client.post(root + "/chat", json={"through": 2, "question": "What?"}).status_code == 409

    def select(q, candidates):
        if q == "What did I see?":
            assert all("treasure" not in p["original"] for p, _, _ in candidates)
            return {"sentence": 1, "answer": "rain plus an invented detail"}
        return {"sentence": 2, "answer": "treasure"}

    monkeypatch.setattr(reader, "select", select)
    monkeypatch.setattr(reader, "generate", lambda _, data, schema: {"evidence": data["quote"]})
    for n, query, answer in [
        (1, "What did I see?", "I saw rain."),
        (2, "What did we find?", "We found treasure."),
    ]:
        assert client.put(root + "/bookmark", json={"through": n}).json()["progress"] == n
        result = client.post(root + "/chat", json={"through": n, "question": query}).json()
        assert result["answer"] == answer
        assert result["source"]["chapter"] == n
    client.put(root + "/bookmark", json={"through": 1})
    history = client.get(root + "/chat")
    assert len(history.json()) == 1 and "treasure" not in history.text
    assert client.get("/api/evaluation/11/1/0").status_code == 404
    assert client.delete(root).status_code == 200
    assert client.get("/api/books").json() == []


@pytest.mark.parametrize(
    "name,data",
    [
        ("book.exe", b"x"),
        ("b.txt", b""),
        ("a.fb2", b"<"),
        ("a.epub", b"broken"),
        ("bad.pdf", b"invalid"),
    ],
)
def test_bad_upload(client, name, data):
    assert client.post("/api/books", files={"file": (name, data)}).status_code == 422
    assert not client.get("/api/books").json()


def test_study_pages(client):
    result = client.get("/api/evaluation").json()
    assert sum(len(s["rows"]) for s in result["studies"] if s["name"] == "pilot") == 60
    assert len(result["probes"]) == 16
    assert len(result["heldout"]) == 12
    groups = {
        name: {r["id"]: r for s in result["studies"] if s["name"] == name for r in s["rows"]}
        for name in ("matched", "delayed")
    }
    assert len(groups["matched"]) == len(groups["delayed"]) == 48
    for key, row in groups["delayed"].items():
        original = groups["matched"][key]
        assert row["through"] == original["through"] + 3
        assert row["question"] == original["question"]
        assert row["whole"]["ids"] == original["whole"]["ids"]
        assert not row["last"]["hit"]
    assert client.get("/api/report").text.count("\n## ") == 14


@pytest.mark.skipif(not (pilot.HERE / "dist/index.html").exists(), reason="Run npm run build first")
def test_js_mime(client):
    html = client.get("/").text
    path = re.search(r'src="(/assets/[^"]+\.js)"', html)[1]
    assert "javascript" in client.get(path).headers["content-type"]


def test_archived_runs():
    verify.audit()


@pytest.mark.skipif(
    not (library.HOME / "pg120.txt").exists(), reason="Optional public editions unavailable"
)
def test_actual_editions_and_citations():
    from samples import edition
    from study import SETS

    indexes = {}
    for number, file in SETS.items():
        docs = books.passages(edition(number).chapters)
        indexes[number] = {p["id"]: p for p in docs}
        questions = report.get(file)
        verify.verify_grid(report.get(f"experiments/app-{number}.json"), questions, docs)
        for q in questions:
            terms = {t for t in books.WORD.findall(q["question"].lower()) if len(t) > 1}
            assert any(
                terms.intersection(p["body"].split())
                for p in docs
                if p["chapter"] <= q["read_through"]
            )
    for name in ["generation-v1", "generation-v2", "generation"]:
        verify.verify_generation(
            report.get(f"experiments/{name}.json"), report.get("experiments/probes.json"), indexes
        )
