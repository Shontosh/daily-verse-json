# daily-verse-json

Content for **Daily Bible Verse**. The Flutter app reads raw GitHub URLs.

## Layout

```
data/{locale}/verses/home.json
data/{locale}/verses/categories.json
data/{locale}/verses/{slug}.json
```

**Locales:** `en es pt fr de it pl nl ro sv nb da cs hu el`

Category names and `home.json` / `categories.json` are localized. Category verse bodies for non-English locales currently reuse English public-domain text so URLs do not 404; replace those bodies with a licensed translation per language before store release.

**URL**

`https://raw.githubusercontent.com/Shontosh/daily-verse-json/main/data/{locale}/verses/{file}.json`

## Slugs

`peace` `love` `hope` `faith` `healing` `psalm` `proverbs` `morning` `evening` `strength` `wisdom` `gratitude` `christmas` `easter` `birthday` `new-year`

Legacy `data/verses/` was removed on purpose.

## License

Use a public-domain or clearly licensed text **per locale**. Do not copy NIV across all languages.
