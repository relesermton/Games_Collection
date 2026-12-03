# Credits & Attribution

This catalog is built from public metadata. Every game remains the work of
its own creator(s); the credits for each game are shown in its individual file
under `games/`. The sources used to assemble the catalog are below.

## Data sources

| Source | What was used | Entries contributed |
|---|---|---:|
| [Wikipedia](https://en.wikipedia.org/wiki/List_of_open-source_video_games) and [Wikimedia](https://commons.wikimedia.org/wiki/Category:Free_video_games) | Game titles, releases, genres, license terms, creator notes | 277 |
| [Wikidata](https://www.wikidata.org/) (Wikimedia) | Stable entity links for Wikipedia-listed games | see per-game `Wikidata` field |
| [Internet Archive](https://archive.org/) | Licensed software/game items with creator and licenseurl metadata | 503 |
| [GitHub](https://github.com/) | Open-source game repositories with owner (creator) and SPDX license | 374 |

Wikipedia text is available under the Creative Commons Attribution-ShareAlike
License; Wikidata data is CC0. Internet Archive items carry their own licenses
(shown per game). GitHub repositories carry their repository license (shown
per game). This catalog redistributes only short factual metadata and links.

## Catalog compilation

Compiled automatically by `scripts/generate_catalog.py`. Regenerate with:

```sh
python3 scripts/parse_wikipedia.py
python3 scripts/fetch_sources.py
python3 scripts/generate_catalog.py
python3 scripts/generate_site.py
```

## Important note

This is a **catalog of links and credits**, not a distribution of game files.
Always check the linked source and its license before downloading, playing,
modifying, or redistributing any game.
