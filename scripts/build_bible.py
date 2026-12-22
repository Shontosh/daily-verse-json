#!/usr/bin/env python3
"""Build the full offline Bible for every locale: one gzip file per language.

Reuses the public-domain sources and caching from build_multilingual.py.

Why one gzip per locale: jsDelivr refuses GitHub repos over 50 MB. Plain
per-book JSON for 15 languages is ~65 MB; gzipped single files are ~20 MB,
and the app downloads one file once, then reads it fully offline.

Output:
  data/{locale}/bible.json.gz
    {"v": 1, "locale": "en", "attribution": "...",
     "books": [{"b": 1, "name": "Genesis", "t": "ot", "c": [["v1", "v2", ...], ...]}, ...]}
  A verse's index in its chapter list is (verse number - 1); gaps are "".

Usage:
  python3 scripts/build_bible.py            # all locales
  python3 scripts/build_bible.py en es      # only some
"""
from __future__ import annotations

import gzip
import json
import sys
from collections import defaultdict

from build_multilingual import BOOK_NAMES, ROOT, SOURCES, load_index

OT_BOOKS = 39
FORMAT_VERSION = 1


def build(locale: str) -> None:
    index = load_index(locale)
    names = BOOK_NAMES.get(locale) or BOOK_NAMES["en"]
    attribution = SOURCES[locale][2]

    by_book: dict[int, dict[int, dict[int, str]]] = defaultdict(lambda: defaultdict(dict))
    for (book, chapter, verse), text in index.items():
        try:
            by_book[int(book)][int(chapter)][int(verse)] = text
        except (TypeError, ValueError):
            continue

    books = []
    total = 0
    for b in range(1, 67):
        chapters = by_book.get(b)
        if not chapters:
            print(f"  {locale}: missing book {b} ({names[b - 1]})")
            continue
        chapter_lists = []
        for ch in range(1, max(chapters) + 1):
            verses = chapters.get(ch, {})
            last = max(verses) if verses else 0
            chapter_lists.append([verses.get(v, "") for v in range(1, last + 1)])
            total += len(verses)
        books.append({"b": b, "name": names[b - 1], "t": "ot" if b <= OT_BOOKS else "nt", "c": chapter_lists})

    payload = {"v": FORMAT_VERSION, "locale": locale, "attribution": attribution, "books": books}
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    out = ROOT / "data" / locale / "bible.json.gz"
    out.parent.mkdir(parents=True, exist_ok=True)
    # mtime=0 keeps the file byte-identical across rebuilds (clean git diffs).
    with open(out, "wb") as fh, gzip.GzipFile(fileobj=fh, mode="wb", compresslevel=9, mtime=0) as gz:
        gz.write(raw)
    print(f"  {locale}: {len(books)} books, {total} verses, {out.stat().st_size // 1024} KB gz")


def main() -> None:
    locales = sys.argv[1:] or list(SOURCES)
    for locale in locales:
        if locale not in SOURCES:
            raise SystemExit(f"Unknown locale: {locale}")
        print(f"- {locale}")
        build(locale)


if __name__ == "__main__":
    main()
