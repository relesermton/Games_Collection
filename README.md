# Free Game Collection — 1,000 Games

A generated, browsable catalog of **1,000 free / open-source games**. Each game
has its own Markdown file in [`games/`](games/) containing its title, creator,
release year, genre, license, source link, and a dedicated credits section.

## What's included

- **1000 game files** — `games/0001-….md` through `games/1000-….md`
- **[CATALOG.md](CATALOG.md)** — searchable master index with links to all games
- **[CREDITS.md](CREDITS.md)** — source attribution and licensing notes
- **index.html / index.css** — browsable web front-end with search and filters
- **scripts/** — the Python scripts that fetch data and generate the catalog
- **data/** — raw JSON from each source

## Sources

| Source | Records used |
|---|---:|
| Wikipedia + Wikimedia | 277 |
| Internet Archive | 503 |
| GitHub | 374 |

Wikidata (part of Wikimedia) supplies stable entity links for the Wikipedia entries.

## Regenerate

```sh
python3 scripts/parse_wikipedia.py   # parse saved Wikipedia wikitext
python3 scripts/fetch_sources.py     # refresh Wikimedia/Archive/GitHub data
python3 scripts/generate_catalog.py  # write 1,000 files + catalog + credits
python3 scripts/generate_site.py     # write index.html + index.css
```

`parse_wikipedia.py` reads wikitext cached at `/tmp/opengames.json` and
`/tmp/freeware.json`; re-download them with the Wikipedia API if needed.

## Disclaimer

Metadata is sourced from public sources and may be incomplete. Credits and
license information should be verified at the linked source. No game binaries
are included in this repository.
