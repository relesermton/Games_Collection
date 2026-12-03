#!/usr/bin/env python3
"""Fetch game metadata from GitHub, Internet Archive, and Wikimedia (Wikidata).

Data is written as JSON into data/. All records contain:
  title, creator, year, genre, license, source, origin, note
"""

import json
import re
import time
from pathlib import Path
from urllib.parse import quote, unquote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(parents=True, exist_ok=True)
UA = "FreeGameCollectionBuilder/1.0 (educational catalog)"


def get_json(url, headers=None, retries=3):
    req = Request(url, headers={"User-Agent": UA, **(headers or {})})
    for attempt in range(retries):
        try:
            with urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as exc:  # noqa: BLE001
            if attempt == retries - 1:
                print(f"  ! failed {url}: {exc}")
                return None
            time.sleep(3 * (attempt + 1))
    return None


# ---------------------------------------------------------------- GitHub
def slug(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return s[:60] or "game"


def fetch_github():
    queries = [
        "topic:game license:mit",
        "topic:game license:gpl-3.0",
        "topic:games license:apache-2.0",
        "topic:video-game license:gpl-2.0",
        "topic:game license:bsd-3-clause",
        "topic:game license:agpl-3.0",
    ]
    skip = re.compile(
        r"engine|framework|library|sdk|tutorial|example|awesome|list|"
        r"collection|template|starter|boilerplate|plugin|tool|utility|demo-repo",
        re.I,
    )
    games, seen = [], set()
    for q in queries:
        url = (
            "https://api.github.com/search/repositories?q="
            + quote(q + " fork:false archived:false")
            + "&per_page=100&sort=stars&order=desc"
        )
        print("GitHub:", q)
        data = get_json(url, {"Accept": "application/vnd.github+json"})
        items = (data or {}).get("items", [])
        print(f"  got {len(items)}")
        for it in items:
            name = it.get("name", "")
            desc = (it.get("description") or "").strip()
            if skip.search(name) or skip.search(desc):
                continue
            key = slug(name)
            if key in seen:
                continue
            seen.add(key)
            lic = (it.get("license") or {}).get("spdx_id") or "See repository"
            games.append({
                "title": name.replace("-", " ").replace("_", " ").title(),
                "creator": (it.get("owner") or {}).get("login", "GitHub user"),
                "year": (it.get("created_at") or "")[:4],
                "genre": desc[:180] or "Video game",
                "license": lic,
                "source": it.get("html_url", ""),
                "origin": "GitHub repository search (topic:game, licensed)",
                "note": desc,
            })
        time.sleep(7)  # stay under GitHub's 10 search requests/minute limit
    out = DATA / "github_games.json"
    out.write_text(json.dumps(games, indent=2, ensure_ascii=False))
    print(f"Wrote {len(games)} GitHub games to {out}\n")
    return games


# ------------------------------------------------------------ Internet Archive
def archive_license(url: str) -> str:
    u = url.lower()
    if "publicdomain/mark" in u or "publicdomain/zero" in u or "/zero/" in u:
        return "Public Domain / CC0"
    if "by-sa" in u:
        return "CC BY-SA"
    if "by-nc-nd" in u:
        return "CC BY-NC-ND"
    if "by-nc" in u:
        return "CC BY-NC"
    if "by-nd" in u:
        return "CC BY-ND"
    if "/by/" in u:
        return "CC BY"
    if "gpl" in u:
        return "GPL"
    if "lgpl" in u:
        return "LGPL"
    if "mit" in u:
        return "MIT"
    return url


def fetch_archive():
    queries = [
        'mediatype:software AND licenseurl:* AND subject:"video games" AND -title:(mod OR modifier OR plugin)',
        "mediatype:software AND licenseurl:* AND title:(game) AND -title:(mod OR modifier OR plugin)",
        'mediatype:software AND licenseurl:* AND subject:(game) AND title:(game OR games OR puzzle OR adventure OR shooter)',
    ]
    games, seen = [], set()
    fields = ["identifier", "title", "creator", "licenseurl", "date", "subject"]
    for q in queries:
        url = (
            "https://archive.org/advancedsearch.php?q="
            + quote(q)
            + "&fl[]=" + "&fl[]=".join(fields)
            + "&rows=300&page=1&output=json"
        )
        print("Archive.org:", q[:70])
        data = get_json(url)
        docs = ((data or {}).get("response") or {}).get("docs", [])
        print(f"  got {len(docs)}")
        for d in docs:
            title = (d.get("title") or "").strip()
            ident = d.get("identifier")
            if not title or not ident:
                continue
            skip_asset = (
                r"\b(rig|skin|texture|model|soundtrack|music|wallpaper|fanart|"
                r"sprite|asset|pack|tool|tutorial|engine|plugin|patch|cheat|"
                r"trainer|mod|modifier|sdk|utility)\b"
            )
            if len(title) > 100 or re.search(skip_asset, title, re.I):
                continue
            if not re.search(
                r"game|puzzle|adventure|shooter|racing|rpg|sim|quest|arcade|"
                r"platformer|strategy|snake|chess|card|solitaire|tetris|demo|"
                r"escape|maze|tycoon|builder|quest|battle|war|space|dungeon",
                title, re.I,
            ):
                continue
            key = slug(title)
            if key in seen:
                continue
            seen.add(key)
            creator = d.get("creator") or "Unknown creator"
            if isinstance(creator, list):
                creator = ", ".join(str(c) for c in creator[:5])
            creator = str(creator).strip()[:120]
            lic_url = d.get("licenseurl") or ""
            lic_url = lic_url[0] if isinstance(lic_url, list) else lic_url
            games.append({
                "title": title,
                "creator": creator or "Unknown creator",
                "year": str(d.get("date") or "")[:4],
                "genre": "Video game",
                "license": archive_license(lic_url),
                "source": f"https://archive.org/details/{ident}",
                "origin": "Internet Archive (licensed software / games)",
                "note": f"License URL: {lic_url}" if lic_url else "",
            })
        time.sleep(2)
    out = DATA / "archive_games.json"
    out.write_text(json.dumps(games, indent=2, ensure_ascii=False))
    print(f"Wrote {len(games)} Archive.org games to {out}\n")
    return games


# ------------------------------------------------------- Wikimedia / Wikidata
def fetch_wikimedia_links():
    path = DATA / "wikipedia_games.json"
    games = json.loads(path.read_text())
    links = {}
    for i in range(0, len(games), 50):
        batch = games[i:i + 50]
        titles = []
        for g in batch:
            src = unquote(g.get("source", ""))
            t = src.split("/wiki/", 1)[-1].replace("_", " ")
            titles.append(t)
        url = (
            "https://en.wikipedia.org/w/api.php?action=query&prop=pageprops"
            "&ppprop=wikibase_item&redirects=1&format=json&titles="
            + quote("|".join(titles))
        )
        data = get_json(url)
        for page in ((data or {}).get("query") or {}).get("pages", {}).values():
            qid = (page.get("pageprops") or {}).get("wikibase_item")
            if qid:
                links[page.get("title", "")] = f"https://www.wikidata.org/wiki/{qid}"
        time.sleep(1)
    for g in games:
        src = unquote(g.get("source", ""))
        t = src.split("/wiki/", 1)[-1].replace("_", " ")
        if t in links:
            g["wikidata"] = links[t]
    path.write_text(json.dumps(games, indent=2, ensure_ascii=False))
    print(f"Linked {len(links)} Wikipedia games to Wikidata entries\n")


def main():
    fetch_wikimedia_links()
    fetch_archive()
    fetch_github()
    print("All sources fetched.")


if __name__ == "__main__":
    main()
