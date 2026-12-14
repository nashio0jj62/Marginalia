"""Ask a standalone question against an uploaded edition without persisting the text."""

import argparse
from pathlib import Path

import books
import library
import pilot
import reader


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("book", type=Path)
    parser.add_argument(
        "--oz", action="store_true", help="Compatibility option. Editions are auto-detected."
    )
    parser.add_argument("--through", type=int, required=True, help="Last completed chapter or page")
    parser.add_argument("--question", required=True)
    args = parser.parse_args()
    book = books.parse(args.book.read_bytes(), args.book.name)
    if not 1 <= args.through <= len(book.chapters) or not args.question.strip():
        parser.error("Check the question and last completed chapter.")
    docs = books.passages(book.chapters[: args.through])
    vectors = pilot.vectors([f"title: {book.title} | text: " + p["body"] for p in docs])
    [query] = pilot.vectors(["task: search result | query: " + args.question])
    matches = library.rank(args.question, docs, vectors, query, args.through)
    print(book.title, "|", book.unit, args.through)
    print("Retrieved", ", ".join(p["id"] for p in matches))
    result = reader.answer(args.question, matches, args.through)
    print(result["answer"])
    if result["source"]:
        print("Evidence", result["source"]["id"])


if __name__ == "__main__":
    main()
