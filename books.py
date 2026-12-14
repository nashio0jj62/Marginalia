"""Turn local editions into ordered reading units, preserving original punctuation."""

import base64
import posixpath
import re
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from urllib.parse import unquote
from zipfile import ZipFile

from bs4 import BeautifulSoup
from defusedxml.ElementTree import fromstring
from PIL import Image, UnidentifiedImageError
from pypdf import PdfReader

from pilot import STRIDE, WIDTH

WORD = re.compile(r"[^\W_]+")
NUMBER = (
    r"(?:\d+|[ivxlcdm]+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|[а-яё]+)"
)
HEADING = re.compile(
    rf"(?im)^[ \t]*(?:(?:chapter|глава|часть|part|book|книга)[ \t]+{NUMBER}\b[^\n]{{0,100}}"
    r"|(?:prologue|epilogue|пролог|эпилог)\b.{0,60}|(?:[IVXLCDM]+|\d+)[.)]?)[ \t]*$"
)
META = re.compile(r"(?im)^[ \t]*(title|author|название|автор)[ \t]*:[ \t]*(.+)$")


@dataclass
class Book:
    title: str
    author: str
    chapters: list[str]
    unit: str = "Chapter"
    cover: bytes | None = None


def split_text(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.split(r"(?mi)^\*{3} END OF THE PROJECT GUTENBERG", text)[0]
    text = re.split(r"(?mi)^\*{3} START OF THE PROJECT GUTENBERG.*$", text)[-1]
    # Part dividers and their titles belong to the next section, never the previous one.
    text = re.sub(r"(?m)^PART [A-Z]+--.*$", "", text)
    matches = list(HEADING.finditer(text))
    if any(re.match(r"(?i)(chapter|глава)\s+", m[0].strip()) for m in matches):
        matches = [m for m in matches if not re.fullmatch(r"[\dIVXLCDM]+[.)]?", m[0].strip())]
    # Some editions repeat a compact contents list before the full headings.
    if re.search(r"(?im)^\s*(contents|оглавление|содержание)\s*$", text):
        first = [
            i
            for i, m in enumerate(matches)
            if re.match(r"(?i)(chapter|глава)\s+(i|1|one|первая)\b", m[0].strip())
        ]
        if len(first) > 1:
            matches = matches[first[1] :]
        elif any(m[0] == "I" for m in matches):
            matches = matches[next(i for i, m in enumerate(matches) if m[0] == "I") :]
    if not matches:
        return [text.strip()] if text.strip() else []
    chapters = []
    for i, m in enumerate(matches):
        part = text[m.end() : matches[i + 1].start() if i + 1 < len(matches) else len(text)]
        # Remove a standalone heading subtitle, as in the research editions.
        if re.fullmatch(r"(?i)(?:chapter\s+)?[IVXLCDM]+\.?", m[0].strip()):
            part = re.sub(r"^\n[^\n.!]{1,95}\n[ \t]*\n", "\n", part)
        if WORD.search(part):
            chapters.append(part.strip())
    return chapters


def read_txt(data, name):
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        raw = data.decode("utf-16")
    else:
        try:
            raw = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            raw = data.decode("cp1251")
    if "\x00" in raw:
        raise ValueError("Use a plain text file encoded in UTF-8, UTF-16 or Windows-1251.")
    metadata = {k.lower(): v.strip() for k, v in META.findall(raw[:2000])}
    byline = re.search(r"(?im)^([^\n]{1,120})\n\s*by[ \t]+([^\n]{1,100})", raw[:1000])
    title = metadata.get("title") or metadata.get("название") or (byline[1] if byline else name)
    author = metadata.get("author") or metadata.get("автор") or (byline[2] if byline else "")
    return Book(title, author, split_text(META.sub("", raw)))


def read_epub(data, name):
    with ZipFile(BytesIO(data)) as archive:
        if sum(z.file_size for z in archive.infolist()) > 160 * 1024**2:
            raise ValueError("Expanded EPUB exceeds 160 MB.")
        container = fromstring(archive.read("META-INF/container.xml"))
        path = container.find(".//{*}rootfile").attrib["full-path"]
        package = fromstring(archive.read(path))
        root = posixpath.dirname(path)
        items = {e.attrib["id"]: e for e in package.findall(".//{*}manifest/{*}item")}

        def file(item):
            href = unquote(item.attrib["href"].split("#")[0])
            return archive.read(posixpath.normpath(posixpath.join(root, href)))

        cover_id = next(
            (e.get("content") for e in package.findall(".//{*}meta") if e.get("name") == "cover"),
            None,
        )
        cover = next(
            (
                file(item)
                for key, item in items.items()
                if key == cover_id or "cover-image" in item.get("properties", "")
            ),
            None,
        )
        chapters = []
        for ref in package.findall(".//{*}spine/{*}itemref"):
            item = items[ref.attrib["idref"]]
            if ref.get("linear") == "no" or "nav" in item.get("properties", "").split():
                continue
            html = BeautifulSoup(file(item), "html.parser", from_encoding="utf-8")
            for tag in html.select(
                "nav, script, style, head, aside, .pg-boilerplate, "
                "[epub\\:type~='titlepage'], [epub\\:type~='toc']"
            ):
                tag.decompose()
            blocks = html.find_all(["h1", "h2", "h3", "p"])
            body = []
            for block in blocks:
                if block.name.startswith("h"):
                    if body:
                        chapters.append("\n\n".join(body))
                        body = []
                elif line := block.get_text("", strip=False).strip():
                    body.append(line)
            if body:
                chapters.append("\n\n".join(body))
            if not blocks:
                chapters.extend(split_text(html.get_text("\n", strip=True)))
        return Book(
            package.findtext(".//{*}title") or name,
            package.findtext(".//{*}creator") or "",
            chapters,
            cover=cover,
        )


def read_fb2(data, name):
    root = fromstring(data)
    info = root.find(".//{*}title-info")
    title, author, cover = name, "", None
    if info is not None:
        title = info.findtext("{*}book-title") or name
        author = ", ".join(
            " ".join(t.strip() for t in e.itertext() if t.strip())
            for e in info.findall("{*}author")
        )
        image = info.find(".//{*}coverpage/{*}image")
        if image is not None:
            href = next((v for k, v in image.attrib.items() if k.endswith("href")), "")
            for binary in root.findall("{*}binary"):
                if href == "#" + binary.get("id", ""):
                    cover = base64.b64decode(binary.text or "")
    chapters = []
    for body in root.findall("{*}body"):
        if body.get("name") in {"notes", "comments"}:
            continue
        paragraphs = []
        for e in body.iter():
            tag = e.tag.split("}")[-1]
            if tag == "section" and paragraphs:
                chapters.append("\n\n".join(paragraphs))
                paragraphs = []
            if tag in {"p", "v"}:
                paragraphs.append("".join(e.itertext()))
        if paragraphs:
            chapters.append("\n\n".join(paragraphs))
    return Book(title, author, chapters, cover=cover)


def read_pdf(data, name):
    reader = PdfReader(BytesIO(data))
    if reader.is_encrypted and not reader.decrypt(""):
        raise ValueError("Unlock this PDF before importing it.")
    meta = reader.metadata
    pages = [page.extract_text() or "" for page in reader.pages]
    if not any(WORD.search(p) for p in pages):
        raise ValueError("No text layer found. Run OCR before importing this PDF.")
    text = "\n\n".join(pages)
    chapters = split_text(text) if re.search(r"(?im)^\s*(chapter|глава)\s+", text) else []
    if len(chapters) < 2:
        starts = sorted(
            {
                reader.get_destination_page_number(e)
                for e in reader.outline
                if not isinstance(e, list)
            }
            - {-1, None}
        )
        if len(starts) > 1:
            chapters = [
                "\n\n".join(pages[start:end])
                for start, end in zip(starts, starts[1:] + [len(pages)])
            ]
        else:
            chapters = pages
    cover = None
    if reader.pages and not pages[0].strip() and reader.pages[0].images:
        cover = reader.pages[0].images[0].data
    return Book(
        (meta.title if meta else None) or name,
        (meta.author if meta else None) or "",
        chapters,
        "Page" if chapters is pages else "Chapter",
        cover,
    )


def thumbnail(blob):
    try:
        with Image.open(BytesIO(blob)) as image:
            image.thumbnail((480, 720))
            stream = BytesIO()
            image.convert("RGB").save(stream, "JPEG", quality=90)
            return stream.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        return None


def parse(data, filename):
    path = Path(filename)
    parser = {".txt": read_txt, ".epub": read_epub, ".fb2": read_fb2, ".pdf": read_pdf}.get(
        path.suffix.lower()
    )
    if not parser:
        raise ValueError("Choose an EPUB, FB2, PDF or TXT file.")
    book = parser(data, path.stem)
    if book.unit != "Page":
        book.chapters = [x.strip() for x in book.chapters if WORD.search(x)]
    if not book.chapters:
        raise ValueError("No readable text found in this book.")
    if book.cover:
        book.cover = thumbnail(book.cover)
    if len(book.chapters) == 1:
        book.unit = "Book"
    return book


def passages(chapters):
    docs = []
    for chapter, text in enumerate(chapters, 1):
        words = list(WORD.finditer(text))
        for start in range(0, len(words), STRIDE):
            span = words[start : start + WIDTH]
            end = start + len(span)
            original = text[
                span[0].start() if start else 0 : words[end].start()
                if end < len(words)
                else len(text)
            ].strip()
            docs.append(
                {
                    "id": f"{chapter}:{start}",
                    "chapter": chapter,
                    "start": start,
                    "end": end,
                    "body": " ".join(m[0].lower() for m in span),
                    "original": original,
                }
            )
            if end == len(words):
                break
    return docs
