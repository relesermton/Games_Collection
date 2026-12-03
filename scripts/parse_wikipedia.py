#!/usr/bin/env python3
"""Parse Wikipedia wikitext of game lists into structured JSON.

Sources:
  - List of open-source video games
  - List of freeware video games

Each cell in these tables sits on its own line, so we parse line by line.
"""

import json
import re
from pathlib import Path
from typing import Optional
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)


def clean(text: str) -> str:
    """Convert wikitext markup to plain text."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r'^\s*(?:scope|style|class|align)=["\'][^"\']*["\']\s*\|\s*', "", text)
    text = re.sub(r"<ref[^>]*/>", "", text)
    text = re.sub(r"<ref[^>]*>.*?</ref>", "", text, flags=re.S)

    # Templates: keep the year from {{dts|YYYY|...}} / {{date|...}} before dropping.
    def repl_template(m):
        inner = m.group(1)
        y = re.search(r"\b(?:19|20)\d{2}\b", inner)
        return y.group(0) if y else ""

    text = re.sub(r"\{\{([^{}]*)\}\}", repl_template, text)
    text = re.sub(r"\[\[([^\]|]+)\|([^\]]+)\]\]", r"\2", text)  # [[target|label]]
    text = re.sub(r"\[\[([^\]]+)\]\]", r"\1", text)             # [[target]]
    text = re.sub(r"\[https?://[^\s\]]+\s+([^\]]+)\]", r"\1", text)
    text = text.replace("'''", "").replace("''", "")
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def wiki_url(cell: str) -> Optional[str]:
    m = re.search(r"\[\[([^\]|]+)", cell)
    if not m:
        return None
    target = m.group(1).strip()
    if ":" in target and not target.startswith("List of"):
        # avoid files/categories etc.
        return None
    return "https://en.wikipedia.org/wiki/" + quote(target.replace(" ", "_"))


def parse_tables(wikitext: str):
    rows, row = [], None
    in_table = False
    for line in wikitext.splitlines():
        s = line.strip()
        if s.startswith("{|"):
            in_table = True
            row = None
            continue
        if s.startswith("|}"):
            in_table = False
            row = None
            continue
        if not in_table:
            continue
        if s == "|-":
            if row:
                rows.append(row)
            row = []
            continue
        if s.startswith("!") or (s.startswith("|") and not s.startswith("||")):
            # one cell per line in these lists
            if row is None:
                row = []
            row.append(s[1:].strip())
    if row:
        rows.append(row)
    return rows


def detect_columns(header_row):
    cols = [clean(c).lower() for c in header_row]
    return cols


def extract_creator(text: str) -> Optional[str]:
    patterns = [
        r"\b(?:developed|created|designed|written|made|published|by)\s+by\s+(.+?)(?:[.,;]|\bfor\b|\bwith\b|$)",
        r"\bby\s+([A-Z][\w.'\-]+(?:\s+[A-Z][\w.'\-]+){0,3})",
        r"\b(?:author|developer|creator)\s+([A-Z][\w.'\-]+(?:\s+[A-Z][\w.'\-]+){0,3})",
    ]
    for pat in patterns:
        m = re.search(pat, text, re.I)
        if m:
            cand = clean(m.group(1))
            cand = re.sub(r"^(the|a|an)\s+", "", cand, flags=re.I)
            if cand and len(cand) < 80:
                return cand
    return None


def parse_open_source(wikitext: str):
    games = []
    for row in parse_tables(wikitext):
        if len(row) < 4:
            continue
        cols = [clean(c).lower() for c in row]
        if "title" in cols[0] and "genre" in " ".join(cols):
            continue  # header row
        title_cell = row[0]
        title = clean(title_cell)
        if not title or len(title) > 120:
            continue
        cells = [clean(c) for c in row]
        year = ""
        for c in cells:
            y = re.search(r"\b(?:19|20)\d{2}\b", c)
            if y:
                year = y.group(0)
                break
        genre = cells[3] if len(cells) > 3 else ""
        license_text = ", ".join(filter(None, cells[4:6])) if len(cells) > 5 else ""
        info = cells[7] if len(cells) > 7 else (cells[-1] if len(cells) > 1 else "")
        creator = extract_creator(info)
        games.append({
            "title": title,
            "creator": creator or "Open-source community",
            "year": year,
            "genre": genre or "Various",
            "license": license_text or "See source",
            "source": wiki_url(title_cell) or "https://en.wikipedia.org/wiki/List_of_open-source_video_games",
            "note": info,
            "origin": "Wikipedia: List of open-source video games",
        })
    return games


def parse_freeware(wikitext: str):
    games = []
    for row in parse_tables(wikitext):
        if len(row) < 3:
            continue
        title_cell = row[0]
        title = clean(title_cell)
        if not title or len(title) > 120 or title.lower().startswith("title"):
            continue
        cells = [clean(c) for c in row]
        year = ""
        for c in cells:
            y = re.search(r"\b(?:19|20)\d{2}\b", c)
            if y:
                year = y.group(0)
                break
        notes = cells[-1]
        creator = extract_creator(notes)
        license_text = "Public domain" if re.search(r"public domain", notes, re.I) else "Freeware"
        games.append({
            "title": title,
            "creator": creator or "Independent developer",
            "year": year,
            "genre": "Various",
            "license": license_text,
            "source": wiki_url(title_cell) or "https://en.wikipedia.org/wiki/List_of_freeware_video_games",
            "note": notes,
            "origin": "Wikipedia: List of freeware video games",
        })
    return games


def main():
    open_wt = json.loads((Path("/tmp") / "opengames.json").read_text())["parse"]["wikitext"]["*"]
    free_wt = json.loads((Path("/tmp") / "freeware.json").read_text())["parse"]["wikitext"]["*"]

    games = parse_open_source(open_wt) + parse_freeware(free_wt)

    # dedupe by normalized title
    seen, unique = set(), []
    for g in games:
        key = re.sub(r"[^a-z0-9]", "", g["title"].lower())
        if key and key not in seen:
            seen.add(key)
            unique.append(g)

    out = DATA / "wikipedia_games.json"
    out.write_text(json.dumps(unique, indent=2, ensure_ascii=False))
    print(f"Wrote {len(unique)} games to {out}")
    for g in unique[:5] + unique[-5:]:
        print(" -", g["title"], "|", g["creator"], "|", g["license"])


if __name__ == "__main__":
    main()
