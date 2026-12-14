"""Optional local demo editions from Project Gutenberg. Never commit .data/."""

from urllib.request import urlopen

import books
import library
import pilot

# Number, example bookmark, normalized chapter hash for the imported text.
SAMPLES = {
    11: (2, "89a3d995fc6996cfd366f0934cc4fc11f6828e83ff75807fcbff59599689d12d"),
    55: (10, "67d6f639e19e4aa5b35b57d49e06332da17c489082d0755d945a72408e9e2fac"),
    120: (15, "cfd73470a52a65b4d5889034bc017687efada530391af9954862ee7e7fe1ae99"),
}


def edition(number):
    prefix = library.HOME / f"pg{number}"
    book = books.parse(prefix.with_suffix(".txt").read_bytes(), prefix.name + ".txt")
    book.cover = books.thumbnail(prefix.with_suffix(".jpg").read_bytes())
    digest = pilot.sha("\n".join(" ".join(books.WORD.findall(t.lower())) for t in book.chapters))
    if digest != SAMPLES[number][1]:
        raise ValueError(
            f"Unexpected chapter text for #{number}: {digest}. Check edition and parser."
        )
    return book


if __name__ == "__main__":
    library.init()
    for number, (through, _) in SAMPLES.items():
        with library.connect() as db:
            if db.execute("SELECT 1 FROM books WHERE sample=?", (number,)).fetchone():
                continue
        for suffix, remote in (("txt", "txt"), ("jpg", "cover.medium.jpg")):
            path = library.HOME / f"pg{number}.{suffix}"
            if not path.exists():
                url = f"https://www.gutenberg.org/cache/epub/{number}/pg{number}.{remote}"
                with urlopen(url, timeout=60) as response:
                    path.write_bytes(response.read())
        print(library.index(f"pg{number}", edition(number), "TXT", number, through))
