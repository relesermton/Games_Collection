#!/usr/bin/env python3
"""Generate a static browsable index.html + index.css for the game catalog.

The game data is embedded in index.html so it works from GitHub Pages, a local
web server, or even a local file without fetch/CORS issues.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def norm(title: str) -> str:
    return re.sub(r"[^a-z0-9]", "", title.lower())


def slug(title: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    return (s[:55] or "game").strip("-")


def load_games():
    games, seen = [], set()
    for fname in ("wikipedia_games.json", "archive_games.json", "github_games.json"):
        path = ROOT / "data" / fname
        if not path.exists():
            continue
        for g in json.loads(path.read_text()):
            key = norm(g.get("title", ""))
            if not key or key in seen:
                continue
            seen.add(key)
            g["data_source"] = {
                "wikipedia_games.json": "Wikipedia / Wikimedia",
                "archive_games.json": "Internet Archive",
                "github_games.json": "GitHub",
            }[fname]
            games.append(g)
    return games[:1000]


def js_json(data) -> str:
    """JSON safe to embed inside a <script> tag."""
    return (
        json.dumps(data, ensure_ascii=False, separators=(",", ":"))
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
        .replace("\u2028", "\\u2028")
        .replace("\u2029", "\\u2029")
    )


HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Free Game Collection — 1,000 Games</title>
<meta name="description" content="A browsable catalog of 1,000 free and open-source games with creator and license credits, sourced from Wikipedia/Wikimedia, Internet Archive, and GitHub.">
<link rel="stylesheet" href="index.css">
</head>
<body>
<a class="skip" href="#results">Skip to games</a>
<header class="site-header">
  <div class="wrap header-inner">
    <div>
      <p class="eyebrow">Wikimedia · Internet Archive · GitHub</p>
      <h1>Free Game Collection</h1>
      <p class="tagline">1,000 free &amp; open games, each with creator, license, and source credits.</p>
    </div>
    <div class="stats" aria-label="Catalog statistics">
      <div><strong>__TOTAL__</strong><span>games</span></div>
      <div><strong>4</strong><span>sources</span></div>
      <div><strong>1,000</strong><span>credit files</span></div>
    </div>
  </div>
</header>

<main class="wrap">
  <section class="controls" aria-label="Search and filters">
    <label class="search">
      <span class="sr-only">Search games</span>
      <svg aria-hidden="true" viewBox="0 0 24 24"><path d="M10 2a8 8 0 1 0 4.9 14.3l5.4 5.4 1.4-1.4-5.4-5.4A8 8 0 0 0 10 2Zm0 2a6 6 0 1 1 0 12 6 6 0 0 1 0-12Z"/></svg>
      <input id="search" type="search" placeholder="Search by title, creator, license, or notes…" autocomplete="off">
    </label>
    <label class="field">
      <span>Source</span>
      <select id="source">
        <option value="">All sources</option>
        __SOURCE_OPTIONS__
      </select>
    </label>
    <label class="field">
      <span>Sort</span>
      <select id="sort">
        <option value="number">Catalog order</option>
        <option value="title">Title A–Z</option>
        <option value="creator">Creator A–Z</option>
      </select>
    </label>
  </section>

  <div class="results-head">
    <p id="count" role="status" aria-live="polite"></p>
    <p class="hint">Click a card to open its full credits file.</p>
  </div>

  <section id="results" class="grid" aria-label="Game list"></section>
  <div class="more-wrap">
    <button id="more" class="more" type="button" hidden>Show more games</button>
  </div>
  <p id="empty" class="empty" hidden>No games match that search. Try a different term.</p>
</main>

<footer class="site-footer">
  <div class="wrap">
    <p>Credits belong to each game's creator. Metadata from
      <a href="https://en.wikipedia.org/wiki/List_of_open-source_video_games">Wikipedia / Wikimedia</a>,
      <a href="https://archive.org/">Internet Archive</a>, and
      <a href="https://github.com/">GitHub</a>.</p>
    <p><a href="CATALOG.md">Full catalog</a> · <a href="CREDITS.md">Credits &amp; attribution</a> · <a href="README.md">README</a></p>
    <p class="small">This site lists links and credits only — no game files are distributed here. Verify licenses at the source.</p>
  </div>
</footer>

<script>
const GAMES = __GAMES_JSON__;
const PAGE = 60;
let shown = PAGE;
let view = [];

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({
  '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
}[c]));

function compute() {
  const q = $('search').value.trim().toLowerCase();
  const source = $('source').value;
  view = GAMES.filter((g) => {
    if (source && g.data_source !== source) return false;
    if (!q) return true;
    return [g.title, g.creator, g.license, g.genre, g.note, g.year]
      .join(' ').toLowerCase().includes(q);
  });
  const sort = $('sort').value;
  if (sort === 'title') view.sort((a, b) => a.title.localeCompare(b.title));
  else if (sort === 'creator') view.sort((a, b) => String(a.creator).localeCompare(String(b.creator)));
  else view.sort((a, b) => a.n - b.n);
  shown = PAGE;
  render();
}

function card(g) {
  const src = g.source || '#';
  const wiki = g.wikidata ? `<a class="pill" href="${esc(g.wikidata)}" target="_blank" rel="noopener">Wikidata</a>` : '';
  return `<article class="card">
    <div class="card-top"><span class="num">#${String(g.n).padStart(4, '0')}</span>
      <span class="badge ${esc(g.badge)}">${esc(g.data_source)}</span></div>
    <h2><a href="games/${esc(g.file)}" target="_blank" rel="noopener">${esc(g.title)}</a></h2>
    <dl>
      <div><dt>Creator</dt><dd>${esc(g.creator || 'Unknown')}</dd></div>
      <div><dt>License</dt><dd>${esc(g.license || 'See source')}</dd></div>
      <div><dt>Released</dt><dd>${esc(g.year || 'Unknown')}</dd></div>
    </dl>
    <div class="card-foot">
      <a class="src" href="${esc(src)}" target="_blank" rel="noopener">Source ↗</a>
      ${wiki}
      <a class="credits" href="games/${esc(g.file)}" target="_blank" rel="noopener">Credits →</a>
    </div>
  </article>`;
}

function render() {
  const list = view.slice(0, shown);
  $('results').innerHTML = list.map(card).join('');
  $('count').textContent = `${view.length.toLocaleString()} of ${GAMES.length.toLocaleString()} games`;
  $('empty').hidden = view.length !== 0;
  $('more').hidden = shown >= view.length;
}

$('search').addEventListener('input', compute);
$('source').addEventListener('change', compute);
$('sort').addEventListener('change', compute);
$('more').addEventListener('click', () => { shown += PAGE; render(); });
compute();
</script>
</body>
</html>
'''

CSS = r''':root {
  --bg: #0b1020;
  --panel: #141b30;
  --panel-2: #1b2440;
  --text: #e8edff;
  --muted: #9aa7c7;
  --accent: #7c9cff;
  --accent-2: #56e0b0;
  --border: #263153;
  --shadow: 0 10px 30px rgba(0, 0, 0, .28);
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  background: radial-gradient(1200px 600px at 80% -10%, #1b2a55 0%, transparent 55%), var(--bg);
  color: var(--text);
  font: 15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}
.wrap { width: min(1180px, 92vw); margin: 0 auto; }
.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0,0,0,0); white-space: nowrap; border: 0; }
.skip { position: absolute; left: -999px; top: 8px; background: var(--accent); color: #081022; padding: 8px 12px; border-radius: 8px; z-index: 10; }
.skip:focus { left: 12px; }
a { color: var(--accent); }
a:hover { color: #a9bdff; }
:focus-visible { outline: 2px solid var(--accent-2); outline-offset: 2px; }

.site-header { border-bottom: 1px solid var(--border); background: rgba(11,16,32,.72); }
.header-inner { display: flex; flex-wrap: wrap; gap: 24px; align-items: center; justify-content: space-between; padding: 44px 0 34px; }
.eyebrow { margin: 0 0 8px; color: var(--accent-2); font-size: 12px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; }
h1 { margin: 0; font-size: clamp(28px, 5vw, 44px); line-height: 1.1; letter-spacing: -.02em; }
.tagline { margin: 10px 0 0; color: var(--muted); font-size: 16px; }
.stats { display: flex; gap: 28px; }
.stats div { display: flex; flex-direction: column; align-items: flex-start; }
.stats strong { font-size: 28px; letter-spacing: -.02em; }
.stats span { color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .08em; }

.controls { display: flex; flex-wrap: wrap; gap: 14px; margin: 30px 0 18px; padding: 16px; background: var(--panel); border: 1px solid var(--border); border-radius: 14px; box-shadow: var(--shadow); }
.search { flex: 1 1 320px; display: flex; align-items: center; gap: 10px; background: var(--panel-2); border: 1px solid var(--border); border-radius: 10px; padding: 0 12px; }
.search svg { width: 18px; height: 18px; fill: var(--muted); flex: none; }
.search input { width: 100%; padding: 12px 0; border: 0; background: transparent; color: var(--text); font: inherit; }
.search input:focus { outline: none; }
.field { display: flex; flex-direction: column; gap: 5px; color: var(--muted); font-size: 12px; text-transform: uppercase; letter-spacing: .06em; }
.field select { min-width: 180px; padding: 11px 12px; border: 1px solid var(--border); border-radius: 10px; background: var(--panel-2); color: var(--text); font: inherit; text-transform: none; letter-spacing: normal; }

.results-head { display: flex; justify-content: space-between; align-items: baseline; gap: 16px; color: var(--muted); }
.results-head p { margin: 6px 0 18px; }
.hint { font-size: 13px; }

.grid { display: grid; gap: 16px; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); }
.card { display: flex; flex-direction: column; min-height: 210px; padding: 18px; background: var(--panel); border: 1px solid var(--border); border-radius: 14px; box-shadow: var(--shadow); transition: transform .15s ease, border-color .15s ease; }
.card:hover { transform: translateY(-3px); border-color: var(--accent); }
.card-top { display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 10px; }
.num { color: var(--muted); font: 600 12px/1 ui-monospace, SFMono-Regular, Menlo, monospace; }
.badge { padding: 4px 9px; border-radius: 999px; font-size: 11px; font-weight: 700; background: #243c6b; color: #bed0ff; }
.badge.archive { background: #22483f; color: #9df0d2; }
.badge.github { background: #3a2a55; color: #d9b9ff; }
.card h2 { margin: 0 0 12px; font-size: 17px; line-height: 1.3; overflow-wrap: anywhere; }
.card h2 a { color: var(--text); text-decoration: none; }
.card h2 a:hover { color: var(--accent); }
.card dl { margin: 0 0 16px; display: grid; gap: 5px; font-size: 13px; }
.card dl div { display: flex; gap: 8px; }
.card dt { flex: 0 0 68px; color: var(--muted); }
.card dd { margin: 0; overflow-wrap: anywhere; }
.card-foot { margin-top: auto; display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: 12px; }
.card-foot a { text-decoration: none; padding: 5px 9px; border: 1px solid var(--border); border-radius: 8px; }
.card-foot a:hover { border-color: var(--accent); }
.card-foot .credits { margin-left: auto; color: var(--accent-2); }
.pill { color: var(--muted); }

.more-wrap { text-align: center; margin: 30px 0 10px; }
.more { padding: 12px 22px; border: 1px solid var(--accent); border-radius: 10px; background: var(--panel-2); color: var(--text); font: inherit; font-weight: 600; cursor: pointer; }
.more:hover { background: var(--accent); color: #081022; }
.empty { text-align: center; color: var(--muted); padding: 40px 0; }

.site-footer { margin-top: 50px; padding: 30px 0 40px; border-top: 1px solid var(--border); color: var(--muted); font-size: 13px; }
.site-footer p { margin: 6px 0; }
.site-footer .small { font-size: 12px; opacity: .8; }

@media (max-width: 640px) {
  .header-inner { padding: 30px 0 24px; }
  .stats { gap: 18px; }
  .stats strong { font-size: 22px; }
  .field select { min-width: 140px; }
  .results-head { flex-direction: column; gap: 0; }
}
'''


def main():
    games = load_games()
    entries = []
    for i, g in enumerate(games, 1):
        source = g.get("data_source", "")
        badge = "wikipedia" if "Wikipedia" in source else "archive" if "Archive" in source else "github"
        entries.append({
            "n": i,
            "title": g.get("title", ""),
            "creator": g.get("creator", ""),
            "year": g.get("year", ""),
            "genre": g.get("genre", ""),
            "license": g.get("license", ""),
            "source": g.get("source", ""),
            "wikidata": g.get("wikidata", ""),
            "note": g.get("note", ""),
            "data_source": source,
            "badge": badge,
            "file": f"{i:04d}-{slug(g.get('title', ''))}.md",
        })
    sources = sorted({e["data_source"] for e in entries})
    options = "\n".join(
        f'        <option value="{s}">{s}</option>' for s in sources
    )
    html = (HTML
            .replace("__TOTAL__", f"{len(entries):,}")
            .replace("__SOURCE_OPTIONS__", options)
            .replace("__GAMES_JSON__", js_json(entries)))
    (ROOT / "index.html").write_text(html)
    (ROOT / "index.css").write_text(CSS)
    (ROOT / "data" / "games.json").write_text(json.dumps(entries, indent=2, ensure_ascii=False))
    print(f"Wrote index.html, index.css and games.json for {len(entries)} games.")


if __name__ == "__main__":
    main()
