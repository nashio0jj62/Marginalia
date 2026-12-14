import pytest

import books
import reader
from report import get


def test_legacy_thirteen_is_outside_bookmark():
    fixture = get("experiments/boundary-v1.json")
    book = books.parse(fixture["input"].encode(), "Legacy.txt")
    assert len(book.chapters) == 14
    assert "Leo" in book.chapters[12]
    assert all("Leo" not in p["original"] for p in books.passages(book.chapters[:12]))


@pytest.mark.parametrize(
    "text",
    [
        "Глава 1\nЛёд.\n2. Встреча\nЦветы.\nГлава 3\nЗима.",
        "Chapter Twenty\nЛёд.\nChapter Twenty-One\nЦветы.\nChapter Twenty Two\nЗима.",
        "Глава первая\nЛёд.\nII. Встреча\nЦветы.\nГлава третья\nЗима.",
    ],
)
def test_mixed_titles(text):
    assert books.parse(text.encode(), "test.txt").chapters == ["Лёд.", "Цветы.", "Зима."]


@pytest.mark.parametrize(
    "text",
    [
        "Chapter 1\nA.\nChapter 3\nC.",
        "Глава 1\nА.\nГлава 2\nГлава 3\nВ.",
        "Chapter One\nA.\nChapter ??\nB.\nChapter Three\nC.",
    ],
)
def test_uncertain_sequence_disables_partial_access(text):
    assert books.parse(text.encode(), "test.txt").unit == "Book"


@pytest.mark.parametrize(
    "proposal,quote,judgment,expected",
    [
        ("The capital was Paris", "The dog was happy.", True, "mismatch"),
        ("Он был в Париже", "Он был в лесу.", True, "mismatch"),
        ("Oz", "The wizard was Oz.", True, "verified"),
        ("7", "There were 7 gates.", True, "verified"),
        ("a dog", "The dog was happy.", False, "unsupported"),
        ("a dog", "The dog was happy.", None, "unsupported"),
    ],
)
def test_verification(monkeypatch, proposal, quote, judgment, expected):
    monkeypatch.setattr(reader, "select", lambda *_: {"sentence": 1, "answer": proposal})

    def judge(instruction, data, schema):
        assert data["quote"] == quote and "answer" not in data
        assert expected != "mismatch"
        return {"evidence": quote if judgment else ""}

    monkeypatch.setattr(reader, "generate", judge)
    result = reader.answer("Who?", books.passages([quote]), 1)
    assert result["reason"] == expected
    assert result["answer"] == (quote if expected == "verified" else reader.FALLBACK)
