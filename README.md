# daily-verse-json

Public-domain Scripture for **Daily Bible Verse**. The Flutter app reads raw GitHub URLs.

## Layout

```
data/{locale}/verses/home.json
data/{locale}/verses/categories.json
data/{locale}/verses/{slug}.json
```

**Locales:** `en es pt fr de it pl nl ro sv nb da cs hu el`

**URL**

`https://raw.githubusercontent.com/Shontosh/daily-verse-json/main/data/{locale}/verses/{file}.json`

## Wallpapers

```
data/wallpapers/catalog.json     the list the app reads (checked twice a day)
data/wallpapers/{id}.jpg         1080 x 1920
data/wallpapers/{id}_t.jpg       540 x 960 preview
```

New ones appear in the app without an app update. Add, remove and check them with `scripts/wallpapers.py`; the top of that file explains how.

## Slugs

`peace` `love` `hope` `faith` `healing` `psalm` `proverbs` `morning` `evening` `strength` `wisdom` `gratitude` `christmas` `easter` `birthday` `new-year`

About **2,200 unique verses per language** (~33,000 total). Daily pool is **285** verses (rotates by day of year).

## Translations (public domain)

| Locale | Text | Why it is shippable |
|---|---|---|
| en | World English Bible | Public domain |
| es | Reina-Valera 1909 | Public domain |
| pt | Almeida 1819 / Bíblia Livre | Public domain |
| fr | Louis Segond 1910 | Public domain |
| de | Luther 1912 | Public domain |
| it | Diodati 1649 | Public domain |
| pl | Biblia Gdańska | Public domain |
| nl | De Heilige Schrift 1917 | Public domain |
| ro | Cornilescu 1924 | Public domain |
| sv | Bibeln 1917 | Public domain |
| nb | Norsk Bibel 1930 | Public domain |
| da | Dansk Bibel 1931 | Public domain |
| cs | Bible kralická | Public domain |
| hu | Károli | Public domain |
| el | Vamvas 1850 | Public domain |

Do **not** replace these with NIV, ESV, NVI, RVR1960, or other copyrighted texts.

Rebuild from source Bibles (cached under `scripts/.cache/`, not committed):

```bash
python3 scripts/build_multilingual.py
```
