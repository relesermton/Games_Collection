#!/usr/bin/env python3
"""Generate a 1,000-file free-game catalog with credits.

Input JSON files in data/ come from:
  Wikipedia (Wikimedia), Wikidata (Wikimedia), Internet Archive, GitHub.

Output:
  games/0001-title.md ... one file per game, each with a Credits section
  CATALOG.md             master index with links to every game file
  CREDITS.md             attribution for the catalog's data sources
  README.md              overview and regeneration instructions
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
GAMES = ROOT / "games"
TOTAL = 1000

SOURCES = [
    ("Wikipedia / Wikimedia", "wikipedia_games.json"),
    ("Internet Archive", "archive_games.json"),
    ("GitHub", "github_games.json"),
]


def norm(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())


def slug(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return (s[:55] or "game").strip("-")


def load_games():
    all_games, seen = [], set()
    counts = {}
    for label, fname in SOURCES:
        path = DATA / fname
        if not path.exists():
            print(f"Missing {path}; run fetch_sources.py first.")
            continue
        records = json.loads(path.read_text())
        added = 0
        for g in records:
            title = (g.get("title") or "").strip()
            key = norm(title)
            if not key or key in seen:
                continue
            seen.add(key)
            g["title"] = title
            g["data_source"] = label
            all_games.append(g)
            added += 1
        counts[label] = added
        print(f"  {label}: {added} usable records")
    return all_games[:TOTAL], counts


def md_escape(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).replace("|", "\\|").strip()


def game_file(index: int, g: dict) -> str:
    num = f"{index:04d}"
    title = g.get("title", "Untitled")
    creator = g.get("creator") or "Unknown creator"
    license_ = g.get("license") or "See source"
    source = g.get("source") or ""
    wikidata = g.get("wikidata") or ""
    note = md_escape(g.get("note", "")) or "No additional notes recorded."
    origin = g.get("data_source") or g.get("origin", "")
    wikidata_row = f"| Wikidata (Wikimedia) | {wikidata} |\n" if wikidata else ""
    credit_sources = f"- Source page: {source or 'see source dataset'}\n"
    if wikidata:
        credit_sources += f"- Wikidata (Wikimedia): {wikidata}\n"

    return f"""# {num} — {title}

> Free game catalog entry. Metadata only — no game files are bundled here.

## Details

| Field | Value |
|---|---|
| Title | {md_escape(title)} |
| Creator | {md_escape(creator)} |
| Released | {md_escape(g.get('year', '')) or 'Unknown'} |
| Genre | {md_escape(g.get('genre', '')) or 'Video game'} |
| License | {md_escape(license_)} |
| Source | {source or 'See credits below'} |
{wikidata_row}| Catalog source | {md_escape(origin)} |

## Notes

{note}

## Credits

All rights and credit for this game belong to **{md_escape(creator)}** and its
contributors. The game is listed here under the license **{md_escape(license_)}**.
Verify the license at the source before reuse:

{credit_sources.strip()}

This catalog entry was assembled from public metadata provided by Wikipedia and
Wikidata (Wikimedia), the Internet Archive, and GitHub. See [CREDITS.md](../CREDITS.md)
for full source attribution.

[← Back to catalog](../CATALOG.md)
"""


def build_catalog(games):
    lines = [
        "# Free Game Collection — 1,000 Games",
        "",
        "A catalog of **1,000 free / open games**, one file per game, each with",
        "creator and license/source credits. Data sourced from Wikipedia, Wikimedia",
        "(Wikidata), the Internet Archive, and GitHub.",
        "",
        "See [CREDITS.md](CREDITS.md) for full attribution and [README.md](README.md)",
        "for details. This is a metadata catalog — it does not contain game binaries.",
        "",
        "| # | Game | Creator | License | Source | File |",
        "|---:|---|---|---|---|---|",
    ]
    for i, g in enumerate(games, 1):
        fname = f"{i:04d}-{slug(g['title'])}.md"
        lines.append(
            f"| {i} | {md_escape(g['title'])} | {md_escape(g.get('creator',''))} | "
            f"{md_escape(g.get('license',''))} | [link]({g.get('source','')}) | "
            f"[{fname}](games/{fname}) |"
        )
    lines += [
        "",
        "---",
        "",
        "Credits: game credits belong to their respective creators. Catalog data from",
        "Wikipedia / Wikimedia, Wikidata, Internet Archive, and GitHub.",
    ]
    (ROOT / "CATALOG.md").write_text("\n".join(lines) + "\n")


def build_credits(counts):
    lines = [
        "# Credits & Attribution",
        "",
        "This catalog is built from public metadata. Every game remains the work of",
        "its own creator(s); the credits for each game are shown in its individual file",
        "under `games/`. The sources used to assemble the catalog are below.",
        "",
        "## Data sources",
        "",
        "| Source | What was used | Entries contributed |",
        "|---|---|---:|",
        f"| [Wikipedia](https://en.wikipedia.org/wiki/List_of_open-source_video_games) and [Wikimedia](https://commons.wikimedia.org/wiki/Category:Free_video_games) | Game titles, releases, genres, license terms, creator notes | {counts.get('Wikipedia / Wikimedia', 0)} |",
        "| [Wikidata](https://www.wikidata.org/) (Wikimedia) | Stable entity links for Wikipedia-listed games | see per-game `Wikidata` field |",
        f"| [Internet Archive](https://archive.org/) | Licensed software/game items with creator and licenseurl metadata | {counts.get('Internet Archive', 0)} |",
        f"| [GitHub](https://github.com/) | Open-source game repositories with owner (creator) and SPDX license | {counts.get('GitHub', 0)} |",
        "",
        "Wikipedia text is available under the Creative Commons Attribution-ShareAlike",
        "License; Wikidata data is CC0. Internet Archive items carry their own licenses",
        "(shown per game). GitHub repositories carry their repository license (shown",
        "per game). This catalog redistributes only short factual metadata and links.",
        "",
        "## Catalog compilation",
        "",
        "Compiled automatically by `scripts/generate_catalog.py`. Regenerate with:",
        "",
        "```sh",
        "python3 scripts/parse_wikipedia.py",
        "python3 scripts/fetch_sources.py",
        "python3 scripts/generate_catalog.py",
        "python3 scripts/generate_site.py",
        "```",
        "",
        "## Important note",
        "",
        "This is a **catalog of links and credits**, not a distribution of game files.",
        "Always check the linked source and its license before downloading, playing,",
        "modifying, or redistributing any game.",
    ]
    (ROOT / "CREDITS.md").write_text("\n".join(lines) + "\n")


def build_readme(counts):
    lines = [
        "# Free Game Collection — 1,000 Games",
        "",
        "A generated, browsable catalog of **1,000 free / open-source games**. Each game",
        "has its own Markdown file in [`games/`](games/) containing its title, creator,",
        "release year, genre, license, source link, and a dedicated credits section.",
        "",
        "## What's included",
        "",
        f"- **{TOTAL} game files** — `games/0001-….md` through `games/{TOTAL:04d}-….md`",
        "- **[CATALOG.md](CATALOG.md)** — searchable master index with links to all games",
        "- **[CREDITS.md](CREDITS.md)** — source attribution and licensing notes",
        "- **index.html / index.css** — browsable web front-end with search and filters",
        "- **scripts/** — the Python scripts that fetch data and generate the catalog",
        "- **data/** — raw JSON from each source",
        "",
        "## Sources",
        "",
        "| Source | Records used |",
        "|---|---:|",
        f"| Wikipedia + Wikimedia | {counts.get('Wikipedia / Wikimedia', 0)} |",
        f"| Internet Archive | {counts.get('Internet Archive', 0)} |",
        f"| GitHub | {counts.get('GitHub', 0)} |",
        "",
        "Wikidata (part of Wikimedia) supplies stable entity links for the Wikipedia entries.",
        "",
        "## Regenerate",
        "",
        "```sh",
        "python3 scripts/parse_wikipedia.py   # parse saved Wikipedia wikitext",
        "python3 scripts/fetch_sources.py     # refresh Wikimedia/Archive/GitHub data",
        "python3 scripts/generate_catalog.py  # write 1,000 files + catalog + credits",
        "python3 scripts/generate_site.py     # write index.html + index.css",
        "```",
        "",
        "`parse_wikipedia.py` reads wikitext cached at `/tmp/opengames.json` and",
        "`/tmp/freeware.json`; re-download them with the Wikipedia API if needed.",
        "",
        "## Disclaimer",
        "",
        "Metadata is sourced from public sources and may be incomplete. Credits and",
        "license information should be verified at the linked source. No game binaries",
        "are included in this repository.",
    ]
    (ROOT / "README.md").write_text("\n".join(lines) + "\n")


def main():
    games, counts = load_games()
    if len(games) < TOTAL:
        print(f"Only {len(games)} games available; need {TOTAL}. Fetch more sources.")
        return
    print(f"Generating {len(games)} game files...")
    if GAMES.exists():
        for f in GAMES.glob("*.md"):
            f.unlink()
    GAMES.mkdir(exist_ok=True)
    for i, g in enumerate(games, 1):
        fname = f"{i:04d}-{slug(g['title'])}.md"
        (GAMES / fname).write_text(game_file(i, g))
    build_catalog(games)
    build_credits(counts)
    build_readme(counts)
    print(f"Done: {len(list(GAMES.glob('*.md')))} files in {GAMES}")


if __name__ == "__main__":
    main()
