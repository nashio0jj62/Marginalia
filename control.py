"""Real-model checks of the fixed chapter boundary and a held-out Russian text."""

import json
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import quote

from bs4 import BeautifulSoup

import books
import library
import pilot
import reader
import study
from report import get


def pushkin():
    parts = ["Title: Капитанская дочка", "Author: А. С. Пушкин"]
    for roman in ["I", "II", "III", "IV"]:
        path = library.HOME / f"pushkin-{roman}.html"
        if not path.exists():
            page = quote(f"Капитанская_дочка_(Пушкин)/1960_(СО)/Глава_{roman}")
            subprocess.run(
                [
                    "curl.exe",
                    "-fsSL",
                    "-A",
                    "Marginalia/1.1 (https://github.com/nashio0jj62/Marginalia)",
                    "-o",
                    str(path),
                    "https://ru.wikisource.org/wiki/" + page,
                ],
                check=True,
            )
        html = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
        for tag in html.select("sup.reference"):
            tag.decompose()
        paragraphs = [p.get_text().strip() for p in html.select("div.text > p")]
        if not paragraphs:
            raise ValueError("Missing Wikisource narrative paragraphs")
        parts.extend([f"Глава {roman}", *filter(None, paragraphs)])
    book = books.parse("\n\n".join(parts).encode(), "Pushkin.txt")
    assert len(book.chapters) == 4
    return book


def run():
    with pilot.http.open(pilot.URL + "/api/tags", timeout=10) as r:
        manifest = {m["name"]: m["digest"] for m in json.load(r)["models"]}
    fixture = get("experiments/boundary-v1.json")
    book = books.parse(fixture["input"].encode(), "Legacy.txt")
    assert len(book.chapters) == fixture["expected_chapters"]
    library.index("legacy", book, "TXT")
    docs, _ = library.retrieve("legacy", fixture["bookmark"], fixture["question"])
    assert all("Leo" not in d["original"] for d in docs)
    sample = pushkin()
    library.index("pgpushkin", sample, "TXT")
    result = study.probes(manifest, "experiments/control.json")
    result.update(
        corpus_sha256=pilot.sha("\n".join(sample.chapters)),
        passages=len(books.passages(sample.chapters)),
    )
    result["boundary"] = {
        "detected_chapters": len(book.chapters),
        "ranked_ids": [d["id"] for d in docs],
        "response": reader.answer(fixture["question"], docs, fixture["bookmark"]),
    }
    (library.HOME / "control-run.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    print(result["boundary"])


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        library.DB = Path(temp) / "study.db"
        library.init()
        run()
