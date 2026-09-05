#!/usr/bin/env python3
"""Build index, mood categories, plans, and images manifests from existing verse files."""

from __future__ import annotations

import json
import re
from pathlib import Path

from build_multilingual import BOOK_NAMES, BOOKS

ROOT = Path(__file__).resolve().parents[1]
LOCALES = "en es pt fr de it pl nl ro sv nb da cs hu el".split()
FLUTTER_EN = Path(__file__).resolve().parents[2] / "bibleverses-new-flutter/assets/data/en"

SLUGS = [
    "peace",
    "love",
    "hope",
    "faith",
    "healing",
    "psalm",
    "proverbs",
    "morning",
    "evening",
    "strength",
    "wisdom",
    "gratitude",
    "christmas",
    "easter",
    "birthday",
    "new-year",
]

MOOD_SOURCES = {
    "anxiety": ["strength", "healing", "evening"],
    "grief": ["psalm", "hope", "healing"],
    "forgiveness": ["love", "faith", "hope"],
    "patience": ["wisdom", "proverbs", "faith"],
    "guidance": ["wisdom", "proverbs", "psalm"],
    "work": ["wisdom", "strength", "proverbs"],
    "family": ["love", "gratitude", "peace"],
}

# Same WEB references in every locale. Rank these first so moods/plans
# match the theme instead of copying the first verses of a source file.
MOOD_PREFERRED = {
    "anxiety": [
        "Isaiah 41:10",
        "Joshua 1:9",
        "Psalm 46:1",
        "Psalm 27:1",
        "Psalm 28:7",
        "Philippians 4:13",
        "Ephesians 6:10",
        "2 Timothy 1:7",
        "Psalm 56:3",
        "1 Peter 5:7",
        "Matthew 6:34",
        "John 14:27",
    ],
    "grief": [
        "Psalm 147:3",
        "Psalm 34:18",
        "Psalm 23:4",
        "Psalm 30:11",
        "Revelation 21:4",
        "Luke 4:18",
        "Matthew 11:28",
        "Lamentations 3:21-23",
        "Psalm 42:11",
        "Romans 8:18",
        "Psalm 73:26",
    ],
}

PLAN_PREFERRED = {
    "anxiety-7": [
        "Isaiah 41:10",
        "Joshua 1:9",
        "Psalm 46:1",
        "Psalm 27:1",
        "Psalm 28:7",
        "Philippians 4:13",
        "Ephesians 6:10",
    ],
    "grief-7": [
        "Psalm 147:3",
        "Psalm 34:18",
        "Psalm 23:4",
        "Psalm 30:11",
        "Revelation 21:4",
        "Luke 4:18",
        "Matthew 11:28",
    ],
}

PLAN_SPECS = [
    ("peace-7", "Peace for 7 days", "A short week of verses on peace.", "peace", 7),
    ("anxiety-7", "When you are anxious", "Seven verses for a restless mind.", "anxiety", 7),
    ("grief-7", "Comfort in grief", "Seven verses for a heavy day.", "grief", 7),
    ("faith-14", "Fourteen days of faith", "A two-week walk through faith.", "faith", 14),
    ("morning-7", "Morning light", "Start seven mornings with Scripture.", "morning", 7),
    ("grateful-7", "Seven days of thanks", "A week of gratitude.", "gratitude", 7),
    ("advent-24", "Advent", "Twenty-four days toward Christmas.", "christmas", 24),
    ("easter-7", "Easter week", "Seven verses of resurrection hope.", "easter", 7),
]

TAG_BY_SLUG = {
    "peace": ["peace", "fear"],
    "love": ["love"],
    "hope": ["hope"],
    "faith": ["faith"],
    "healing": ["healing", "fear"],
    "psalm": ["worship"],
    "proverbs": ["wisdom"],
    "morning": ["morning"],
    "evening": ["evening"],
    "strength": ["strength"],
    "wisdom": ["wisdom"],
    "gratitude": ["gratitude"],
    "christmas": ["christmas"],
    "easter": ["easter"],
    "birthday": ["blessing"],
    "new-year": ["hope"],
    "anxiety": ["fear", "peace"],
    "grief": ["hope", "grief"],
    "forgiveness": ["love", "forgiveness"],
    "patience": ["patience", "wisdom"],
    "guidance": ["wisdom", "guidance"],
    "work": ["work", "strength"],
    "family": ["love", "family"],
}

BOOK_RE = re.compile(r"^(.+?)\s+\d")
REF_PARTS = re.compile(r"^(.*)\s+(\d+:\d+(?:-\d+)?)\s*$")

CANON_BOOKS = [name for name, _ in BOOKS]
BOOK_CANON: dict[str, str] = {"psalms": "Psalm", "psalm": "Psalm"}
for names in BOOK_NAMES.values():
    for i, name in enumerate(names):
        BOOK_CANON[name.casefold()] = CANON_BOOKS[i]


def load_verses(path: Path) -> list[dict]:
    if not path.exists():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    block = data.get("data") or data
    return list(block.get("verses") or [])


def envelope(message: str, data: dict) -> dict:
    return {"status": "success", "message": message, "meta": {}, "data": data, "error": []}


def book_of(reference: str) -> str:
    match = BOOK_RE.match(reference.strip())
    return match.group(1).strip() if match else reference


def canon_key(reference: str) -> str:
    match = REF_PARTS.match(reference.strip())
    if not match:
        return reference.strip().casefold()
    book, nums = match.group(1).strip(), match.group(2)
    canon = BOOK_CANON.get(book.casefold(), book.casefold())
    return f"{canon}|{nums}"


def unique_from(
    sources: list[list[dict]],
    limit: int,
    preferred: list[str] | None = None,
) -> list[dict]:
    by_key: dict[str, dict] = {}
    order: list[str] = []
    for group in sources:
        for item in group:
            ref = item.get("reference") or ""
            if not ref:
                continue
            key = canon_key(ref)
            if key in by_key:
                continue
            by_key[key] = {"verse": item.get("verse") or "", "reference": ref}
            order.append(key)
    out: list[dict] = []
    seen: set[str] = set()
    for ref in preferred or []:
        key = canon_key(ref)
        rec = by_key.get(key)
        if rec is None or key in seen:
            continue
        seen.add(key)
        out.append(rec)
        if len(out) >= limit:
            return out
    for key in order:
        if key in seen:
            continue
        seen.add(key)
        out.append(by_key[key])
        if len(out) >= limit:
            return out
    return out


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def build_locale(locale: str) -> None:
    folder = ROOT / "data" / locale / "verses"
    by_slug: dict[str, list[dict]] = {slug: load_verses(folder / f"{slug}.json") for slug in SLUGS}

    for mood, sources in MOOD_SOURCES.items():
        verses = unique_from(
            [by_slug.get(s, []) for s in sources],
            80,
            MOOD_PREFERRED.get(mood),
        )
        write_json(
            folder / f"{mood}.json",
            envelope(f"{mood} verses", {"category": mood, "verses": verses}),
        )
        by_slug[mood] = verses

    index: list[dict] = []
    seen: set[str] = set()
    for slug, verses in by_slug.items():
        for item in verses:
            ref = item.get("reference") or ""
            verse = item.get("verse") or ""
            key = f"{ref}|{verse}"
            if key in seen:
                existing = next((x for x in index if x["reference"] == ref and x["verse"] == verse), None)
                if existing and slug not in existing["slugs"]:
                    existing["slugs"].append(slug)
                    for tag in TAG_BY_SLUG.get(slug, []):
                        if tag not in existing["tags"]:
                            existing["tags"].append(tag)
                continue
            seen.add(key)
            index.append(
                {
                    "id": f"{locale}|{ref}|{hash(verse) & 0xFFFFFFFF}",
                    "verse": verse,
                    "reference": ref,
                    "book": book_of(ref),
                    "slugs": [slug],
                    "tags": list(TAG_BY_SLUG.get(slug, [])),
                }
            )
    write_json(folder / "index.json", envelope("Search index", {"verses": index}))

    plans = []
    used_keys: set[str] = set()
    for plan_id, title, description, slug, days in PLAN_SPECS:
        verses: list[dict] = []
        pool = by_slug.get(slug, [])
        ranked = unique_from([pool], len(pool), PLAN_PREFERRED.get(plan_id))
        for item in ranked:
            ref = item.get("reference") or ""
            key = canon_key(ref) if ref else ""
            if not key or key in used_keys:
                continue
            used_keys.add(key)
            verses.append({"verse": item.get("verse") or "", "reference": ref})
            if len(verses) >= days:
                break
        if len(verses) < min(3, days):
            continue
        plans.append(
            {
                "id": plan_id,
                "title": title,
                "description": description,
                "days": len(verses),
                "verses": verses,
            }
        )
    write_json(folder / "plans.json", envelope("Reading plans", {"plans": plans}))

    images = [
        {
            "id": item["id"],
            "reference": item["reference"],
            "verse": item["verse"],
            "imageUrl": None,
        }
        for item in index[:40]
    ]
    write_json(folder / "images.json", envelope("Image verses", {"images": images}))

    if locale == "en":
        for name in ["index.json", "plans.json", "images.json", *MOOD_SOURCES.keys()]:
            src = folder / (name if name.endswith(".json") else f"{name}.json")
            dest = FLUTTER_EN / src.name
            if src.exists():
                dest.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")


def main() -> None:
    FLUTTER_EN.mkdir(parents=True, exist_ok=True)
    for locale in LOCALES:
        if (ROOT / "data" / locale / "verses").exists():
            build_locale(locale)
            print(f"built companion files for {locale}")


if __name__ == "__main__":
    main()
