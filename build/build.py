#!/usr/bin/env python3
"""Pixeymode Local Documentation V4 builder.
Ergonomic, clear, one page per game. Data copied from docs-hub-v3 (source of truth preserved).
Local only. No affiliate/tracking links. Internal offers/payouts never read or rendered.
"""
import hashlib, html, json, re, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
V3 = ROOT.parent / "docs-hub-v3"
GEN_DATE = "2027-01-01"
COVERS = ["hero.webp", "controller.webp", "headset.webp", "keyboard.webp"]

def esc(x): return html.escape(str(x if x is not None else ""), quote=True)
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))

games_doc = load(ROOT / "data/games.json")  # V4 is now the living source of truth; V3 preserved untouched
articles_doc = load(ROOT / "data/articles.json")
formats_doc = load(ROOT / "data/image-formats.json")
GAMES = sorted(games_doc["games"], key=lambda g: g["title"].lower())
ARTICLES = articles_doc["articles"]
FORMATS = formats_doc["formats"]
BY_SLUG = {g["slug"]: g for g in GAMES}
ART_BY_GAME = {}
for a in ARTICLES: ART_BY_GAME.setdefault(a["game_slug"], []).append(a)

# ---------- validation / honesty guards ----------
FORBIDDEN = ["payout", "afbooster", "tracking link", "affiliate link"]
def validate():
    assert len(GAMES) == 32, len(GAMES)
    assert len(FORMATS) == 18, len(FORMATS)
    for g in GAMES:
        blob = json.dumps(g).lower()
        for term in FORBIDDEN:
            # allow the honest phrase "no affiliate link until verified" in SEO guidance
            cleaned = blob.replace("no affiliate link until verified", "")
            assert term not in cleaned, (g["slug"], term)
        assert len(g["official_links"]) == 7
        for l in g["official_links"]:
            if l["status"] == "verified":
                assert l["url"] and l["http_status"] == 200 and l["checked_on"], (g["slug"], l)
            elif l["status"] == "url_verified_load_unverified":
                assert l["url"] and l["checked_on"] and l["http_status"] != 200, (g["slug"], l)
            else:
                assert not l["url"], (g["slug"], l)  # unverified carries no URL
        assert g["seo"]["primary_keyword"] and len(g["seo"]["secondary_keywords"]) == 8
        op = g.get("player_reviewer_opinions") or {}
        for src in op.get("sources", []):
            assert src["name"] and src["url"].startswith("https://") and src["date"] and src["checked_on"], (g["slug"], src)
            assert src["platform_version"] and src["rating"] and src["summary"], (g["slug"], src)
    for a in ARTICLES:
        assert a["status"] == "draft_unverified" and a["claims_to_verify"]
        for vc in a.get("verified_claims", []):
            assert vc["claim"] and vc["source_name"] and vc["source_url"].startswith("https://") and vc["checked_on"], (a["slug"], vc)

def checks(g):
    idn = g["identity"]
    items = [
        ("Studio verified", idn["studio"] != "To verify"),
        ("Publisher verified", idn["publisher"] != "To verify"),
        ("Platforms verified", idn["platforms"] != "To verify"),
        ("Authorized official logo on file", idn["official_logo"]["status"] == "authorized"),
    ] + [(f"{l['type']} link verified", l["status"] == "verified") for l in g["official_links"]] + [
        ("Dated sources recorded", bool(g["sources"])),
        ("Published editorial linked", any(e.get("status") == "published_local"
            for v in g["editorial"].values() for e in v)),
    ]
    assert len(items) == 13
    return items

def completeness(g):
    c = checks(g); done = sum(1 for _, ok in c if ok)
    return done, round(done / 13 * 100)

def verified_links(g): return sum(1 for l in g["official_links"] if l["status"] == "verified")
def last_checked(g):
    dates = [l["checked_on"] for l in g["official_links"] if l.get("checked_on")]
    return max(dates) if dates else None
def status_of(g):
    done, pct = completeness(g)
    if pct >= 80: return ("mostly verified", "green")
    if done > 0: return ("in progress", "amber")
    return ("not started", "grey")
def record_hash(g):
    canon = json.dumps(g, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canon).hexdigest()
def cover_for(g): return COVERS[sum(g["slug"].encode()) % len(COVERS)]

def local_asset(g, kind):
    """Per-game logo/cover slot: assets/<kind>/<slug>.webp|png|svg if present.
    A present file is a LOCAL documentation identification asset unless the record
    says authorized — presence alone never completes the authorized-logo check."""
    for ext in ("webp", "png", "svg"):
        if (ROOT / "assets" / kind / f"{g['slug']}.{ext}").exists():
            return f"assets/{kind}/{g['slug']}.{ext}"
    return None

def logo_slot(g, prefix):
    path = local_asset(g, "logos")
    if path:
        authorized = g["identity"]["official_logo"]["status"] == "authorized"
        alt = (f"{esc(g['title'])} official logo (authorized asset)" if authorized
               else f"{esc(g['title'])} logo (local documentation identification)")
        dark = path.endswith(".svg") and "<rect" in (ROOT / path).read_text(encoding="utf-8", errors="ignore")[:400]
        cls = "logo-slot filled dark" if dark else "logo-slot filled"
        return f'<div class="{cls}"><img src="{prefix}{path}" alt="{alt}"></div>'
    return ('<div class="logo-slot empty">'
            f'<span class="logo-word">{esc(g["title"])}</span>'
            '<span class="logo-note">Logo — identification logo pending authorized asset</span></div>')

def cover_html(g, prefix):
    path = local_asset(g, "covers")
    if path:
        cover = g["identity"].get("cover_image") or {}
        if cover.get("status") == "original_pixeymode_artwork":
            return (f'<img src="{prefix}{path}" alt="Original Pixeymode artwork for {esc(g["title"])} '
                    f'— editorial illustration, not official artwork and not a game screenshot">')
        return (f'<img src="{prefix}{path}" alt="{esc(g["title"])} key visual '
                f'(local documentation identification)">')
    return (f'<img src="{prefix}assets/images/{cover_for(g)}" '
            f'alt="Generic Pixeymode visual for {esc(g["title"])} — not a game screenshot">')

# ---------- shared chrome ----------
def sidebar(prefix, active=None):
    items = []
    for g in GAMES:
        label, color = status_of(g)
        cls = "game-link active" if g["slug"] == active else "game-link"
        items.append(f'<a class="{cls}" data-search="{esc(g["title"].lower())}" href="{prefix}games/{g["slug"]}.html">'
                     f'<span class="dot {color}" title="{esc(label)}"></span>{esc(g["title"])}</a>')
    lib = [("Overview", "index.html"), ("Verification log", "verification-log.html"),
           ("Image formats", "image-formats.html"), ("SEO templates", "seo-templates.html"),
           ("Changelog", "changelog.html")]
    lib_html = "".join(f'<a class="lib-link" href="{prefix}{href}">{name}</a>' for name, href in lib)
    return f"""<aside class="sidebar" id="sidebar">
  <a class="brand" href="{prefix}index.html"><img src="{prefix}assets/images/logo.webp" alt="Pixeymode logo" width="40" height="40">
    <span><strong>Pixeymode</strong><small>Local Documentation</small></span></a>
  <label class="searchbox"><span aria-hidden="true">⌕</span>
    <input id="game-search" type="search" placeholder="Search games…  (Ctrl+K)" aria-label="Search games"></label>
  <p class="side-note">Internal documentation, kept up to date from official sources. Not the public site.</p>
  <h2 class="side-h">Games <span class="muted">A–Z · {len(GAMES)}</span></h2>
  <nav class="game-list" aria-label="Games">{''.join(items)}</nav>
  <p class="no-results" id="no-results" hidden>No game matches that search.</p>
  <h2 class="side-h">Library</h2>
  <nav class="lib-list" aria-label="Library">{lib_html}</nav>
  <div class="side-foot"><span class="dot green"></span> mostly verified
    <span class="dot amber"></span> in progress <span class="dot grey"></span> not started</div>
</aside>"""

def wrap_tables(html_text):
    """Every table gets its own overflow-x container so a wide table scrolls
    inside itself on mobile instead of dragging the whole page sideways."""
    def repl(m):
        return m.group(0) if m.group(1) else f'<div class="table-wrap">{m.group(2)}</div>'
    return re.sub(r'(<div class="table-wrap">\s*)?(<table\b.*?</table>)', repl,
                  html_text, flags=re.S)

_ASSET_V = {}
def asset_version(rel):
    """Content hash for cache-busting: ?v=<hash> changes whenever the asset
    content changes, so phones never keep a stale style.css/app.js/i18n."""
    if rel in _ASSET_V: return _ASSET_V[rel]
    if rel == "assets/style.css":
        data = (" ".join(CSS.split()) + "\n").encode("utf-8")
    elif rel == "assets/app.js":
        data = JS.encode("utf-8")
    elif rel == "assets/i18n.js":
        data = I18N_JS.encode("utf-8")
    elif rel == "assets/i18n-ar.js":
        i18n_ar = load(ROOT / "data/i18n-ar.json") if (ROOT / "data/i18n-ar.json").exists() else {}
        titles = sorted((g["title"] for g in GAMES), key=len, reverse=True)
        data = ("window.PIXEY_TITLES=" + json.dumps(titles, ensure_ascii=False) + ";\n"
                "window.PIXEY_I18N_AR=" + json.dumps(i18n_ar, ensure_ascii=False, sort_keys=True) + ";\n").encode("utf-8")
    elif (ROOT / rel).exists():
        data = (ROOT / rel).read_bytes()
    else:
        data = rel.encode("utf-8")
    v = hashlib.sha256(data).hexdigest()[:12]
    _ASSET_V[rel] = v
    return v

def version_assets(html_text, prefix):
    """Append ?v=<content-hash> to every local asset src/href (css/js/images/
    logos/covers/favicon). External URLs and page links are untouched."""
    pat = re.compile(r'((?:src|href)=")(' + re.escape(prefix) + r'(assets/[^"?#]+))(")')
    def repl(m):
        return f'{m.group(1)}{m.group(2)}?v={asset_version(m.group(3))}{m.group(4)}'
    return pat.sub(repl, html_text)

def page(title, prefix, body, active=None, toc=""):
    body = wrap_tables(body)
    return version_assets(f"""<!DOCTYPE html>
<html lang="en" dir="ltr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} · Pixeymode Local Documentation</title>
<meta name="description" content="Pixeymode local documentation: verified identity, official links, news, guides, image formats and SEO for each game on one page.">
<link rel="icon" href="{prefix}assets/images/favicon.webp">
<link rel="stylesheet" href="{prefix}assets/style.css">
<script>try{{var _l=localStorage.getItem('pixeymode-docs-lang');if(_l==='ar'){{document.documentElement.lang='ar';document.documentElement.dir='rtl';}}}}catch(e){{}}</script></head>
<body>
<header class="topbar"><button class="menu-btn" id="menu-btn" aria-label="Open navigation" aria-expanded="false">☰ Menu</button><span class="topbar-spacer"></span></header>
<div class="layout">{sidebar(prefix, active)}
<main class="main">{body}</main>{toc}</div>
<script src="{prefix}assets/i18n-ar.js"></script>
<script src="{prefix}assets/i18n.js"></script>
<script src="{prefix}assets/app.js"></script>
</body></html>""", prefix)

def pill(text, color="grey"): return f'<span class="pill {color}">{esc(text)}</span>'
def bar(pct):
    return f'<div class="bar" role="img" aria-label="{pct}% of checks done"><span style="width:{pct}%"></span></div>'

# ---------- article rendering (inline, same page) ----------
def article_html(a, open_first=False):
    claims = "".join(f"<li>{esc(c)}</li>" for c in a["claims_to_verify"])
    verified = "".join(
        f'<li>{esc(v["claim"])} <span class="muted">— verified {esc(v["checked_on"])} · '
        f'<a href="{esc(v["source_url"])}" rel="noopener">{esc(v["source_name"])}</a></span></li>'
        for v in a.get("verified_claims", []))
    verified_box = (f'<div class="verified-claims"><strong>✓ Verified claims (official sources)</strong><ul>{verified}</ul></div>'
                    if verified else "")
    sources = "".join(f'<li><a href="{esc(s["url"])}" rel="noopener">{esc(s["name"])}</a></li>' for s in a["sources"])
    secs = []
    for s in a["sections"]:
        blocks = []
        for b in s["blocks"]:
            t = esc(b["text"])
            if b["type"] == "heading": blocks.append(f"<h5>{t}</h5>")
            elif b["type"] == "item": blocks.append(f"<li>{t}</li>")
            else: blocks.append(f"<p>{t}</p>")
        # wrap consecutive li
        out, buf = [], []
        for b in blocks:
            if b.startswith("<li>"): buf.append(b)
            else:
                if buf: out.append("<ul>" + "".join(buf) + "</ul>"); buf = []
                out.append(b)
        if buf: out.append("<ul>" + "".join(buf) + "</ul>")
        secs.append(f"<h4>{esc(s['heading'])}</h4>" + "".join(out))
    words = sum(len(b["text"].split()) for s in a["sections"] for b in s["blocks"])
    is_ar = a['slug'].endswith('-ar') or bool(re.search(r'[\u0600-\u06FF]', a['title']))
    slugs = {x['slug'] for x in ARTICLES}
    # Language separation: an Arabic draft shows only in Arabic mode; an English
    # draft with an Arabic counterpart shows only in English mode. An English
    # draft without a counterpart stays visible in Arabic mode, where the i18n
    # dictionary translates it, so no content is lost in either language.
    if is_ar:
        lang_attr = ' data-lang-only="ar" lang="ar" dir="rtl"'
    elif a['slug'] + '-ar' in slugs:
        lang_attr = ' data-lang-only="en" lang="en"'
    else:
        lang_attr = ''
    return f"""<article class="draft" id="draft-{esc(a['slug'])}"{lang_attr}>
  <div class="draft-head"><h3>{esc(a['title'])}</h3>
  {pill('Draft — partly verified, remainder unverified' if a.get('verified_claims') else 'Draft — unverified claims', 'amber')} {pill(a['label'], 'grey')}</div>
  <p class="muted">Prepared {esc(a['prepared_on'])} · imported {esc(a['imported_on'])} · source file {esc(a['source_file'])} ·
  {len(a['sections'])} sections · about {words} words. Full text is on this page below — no need to click away.</p>
  <p>{esc(a['summary'])}</p>
  {verified_box}
  <div class="claims"><strong>⚠ Still unverified — verify before publication</strong><ul>{claims}</ul></div>
  <details {'open' if open_first else ''}><summary>Read the full draft here</summary>
  <div class="draft-body">{''.join(secs)}</div></details>
  <h4>Sources used by the draft</h4><ul class="sources">{sources}</ul></article>"""

def formats_table():
    rows = "".join(
        f"<tr><td><strong>{esc(f['use'])}</strong></td><td>{f['width']} × {f['height']}</td>"
        f"<td>{esc(f['aspect_ratio'])}</td><td>{esc(f['format'])}</td><td>{esc(f['max_weight'])}</td>"
        f"<td><code>{esc(f['naming'])}</code></td><td>{esc(f['alt_text'])}</td><td>{esc(f['safe_zone'])}</td></tr>"
        for f in FORMATS)
    src = formats_doc["responsive_srcset"]
    return f"""<p>{esc(formats_doc['rule'])}</p>
<div class="table-wrap"><table><thead><tr><th>Placement</th><th>Dimensions</th><th>Ratio</th><th>Format</th>
<th>Max weight</th><th>File naming</th><th>Alt text</th><th>Safe zone</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="muted">Responsive srcset widths — hero: {', '.join(map(str, src['hero']))} px ·
cards: {', '.join(map(str, src['cards']))} px · article: {', '.join(map(str, src['article']))} px.
Example: <code>{esc(src['sizes_example'])}</code>. Lazy-load below the fold; hero loads first.</p>"""


# ---------- country demand (only games that have it recorded) ----------
def country_demand_html(seo):
    cd = seo.get("country_demand")
    if not cd:
        return ""
    how = "".join(f"<li>{esc(x)}</li>" for x in cd["how_to_read"])
    verdict = "".join(f"<li>{esc(x)}</li>" for x in cd["verdict"])
    unavail = "".join(f"<li>{esc(x)}</li>" for x in cd["unavailable"])
    tables = ""
    for t in cd["tables"]:
        rows = "".join(
            f"<tr><td><strong>{esc(r[0])}</strong></td><td>{esc(r[1])}</td><td>{esc(r[2])}</td></tr>"
            for r in t["rows"])
        tables += f"""<h4>{esc(t['title'])}</h4>
<table class="kv"><tbody>
<tr><th>Metric type</th><td>{esc(t['metric'])}</td></tr>
<tr><th>Source and date</th><td><a href='{esc(t['source_url'])}' rel='noopener'>{esc(t['source_name'])}</a> · {esc(t['date'])}</td></tr>
</tbody></table>
<div class="table-wrap"><table><thead><tr><th>Country</th><th>Value</th><th>Note</th></tr></thead>
<tbody>{rows}</tbody></table></div>"""
    sources = "".join(
        f"<li><a href='{esc(x['url'])}' rel='noopener'>{esc(x['name'])}</a></li>" for x in cd["sources"])
    return f"""
<details open id="seo-country-demand"><summary>Country demand — where people search · {esc(cd['researched_on'])}</summary>
<h4>How to read these numbers</h4><ul>{how}</ul>
<div class="verified-claims"><strong>Country verdict — open worldwide ranking</strong><ul>{verdict}</ul></div>
{tables}
<h4>Publicly unavailable</h4>
<div class="claims"><strong>Publicly unavailable</strong><ul>{unavail}</ul></div>
<h4>Research sources</h4><ul class="plain">{sources}</ul>
</details>"""

# ---------- deep SEO research (only games that have it recorded) ----------
def seo_research_html(seo):
    r = seo.get("deep_research")
    if not r:
        return country_demand_html(seo)
    metrics = "".join(
        f"<tr><td><strong>{esc(m['label'])}</strong></td><td>{esc(m['value'])}</td>"
        f"<td><a href='{esc(m['source_url'])}' rel='noopener'>{esc(m['source_name'])}</a></td></tr>"
        for m in r["metrics"])
    cluster_rows = "".join(
        f"<tr><td><strong>{esc(c['cluster'])}</strong><div class='muted small'>Volume: {esc(c['search_volume'])}</div></td>"
        f"<td>{'<br>'.join('<code>'+esc(k)+'</code>' for k in c['long_tail_keywords'])}</td>"
        f"<td>{esc(c['intent'])}</td><td>{esc(c['difficulty_inference'])} "
        f"<span class='muted'>(inference, not a tool score)</span></td>"
        f"<td>{esc(c['content_to_create'])}</td></tr>" for c in r["clusters"])
    total_kw = sum(len(c["long_tail_keywords"]) for c in r["clusters"])
    paa = "".join(f"<li>{esc(q)}</li>" for q in r["paa_questions"])
    competitors = "".join(f"<li>{esc(x)}</li>" for x in r["competitors"])
    audience = "".join(f"<li>{esc(x)}</li>" for x in r["audience"])
    opportunities = "".join(f"<li>{esc(x)}</li>" for x in r["opportunities"])
    affiliate = "".join(f"<li>{esc(x)}</li>" for x in r["affiliate_intent"])
    conflicts = "".join(f"<li>{esc(x)}</li>" for x in r["unverified_conflicts"])
    plan_rows = "".join(
        f"<tr><td>{a['order']}</td><td>{esc(a['publish'])}</td><td><strong>{esc(a['article'])}</strong></td>"
        f"<td>{esc(a['intent'])}</td><td>{esc(a['format'])}</td><td>{esc(a['internal_links'])}</td></tr>"
        for a in r["content_plan_30_days"])
    sources = "".join(
        f"<li><a href='{esc(x['url'])}' rel='noopener'>{esc(x['name'])}</a></li>" for x in r["sources"])
    off = r["official_site"]
    return f"""
<div class="seo-research" id="seo-deep-research">
<div lang="en">
<h3>Deep SEO research — SEMrush / Ahrefs / SimilarWeb style · {esc(r['researched_on'])}</h3>
<p class="muted">{esc(r['method'])}</p>
<div class="verified-claims"><strong>Verdict</strong><p style="margin:6px 0 0">{esc(r['verdict'])}</p></div>
<p>{pill(f"{len(r['clusters'])} keyword clusters", 'green')} {pill(f"{total_kw} long-tail keywords listed", 'green')}
{pill(f"{len(r['content_plan_30_days'])}-article 30-day plan", 'grey')} {pill('No invented volumes', 'amber')}</p>
<h4 id="seo-metrics">Public metrics, with sources and dates</h4>
<div class="table-wrap"><table><thead><tr><th>Metric</th><th>Value</th><th>Source</th></tr></thead>
<tbody>{metrics}</tbody></table></div>
{country_demand_html(seo)}
<details open id="seo-clusters"><summary>All keyword clusters found ({len(r['clusters'])} clusters · {total_kw} long-tail keywords)</summary>
<p class="muted">Every cluster from the research is listed here, not only the primary keyword. Difficulty is inference from SERP occupants and freshness, never a tool score. Volume for every cluster: not publicly verified unless a sourced metric is shown in the metrics table above.</p>
<div class="table-wrap"><table><thead><tr><th>Cluster</th><th>Long-tail keywords</th><th>Intent</th>
<th>Difficulty (inference)</th><th>Content to create</th></tr></thead><tbody>{cluster_rows}</tbody></table></div>
<h4>Questions readers ask (PAA-style, observed in ranking FAQs)</h4><ul>{paa}</ul></details>
<details id="seo-competitors"><summary>Competitors and winning formats</summary><ul>{competitors}</ul></details>
<details id="seo-official-audience"><summary>Official site, audience and channels</summary>
<table class="kv"><tbody>
<tr><th>Official site structure</th><td>{esc(off['structure'])}</td></tr>
<tr><th>Cannot outrank</th><td>{esc(off['cannot_outrank'])}</td></tr>
<tr><th>Can outrank / complement</th><td>{esc(off['can_outrank'])}</td></tr>
</tbody></table><h4>Audience, geography and channels</h4><ul>{audience}</ul></details>
<details id="seo-opportunities"><summary>Content gaps, opportunities and hub structure</summary>
<ol>{opportunities}</ol><h4>Internal-linking hub structure</h4><p><code>{esc(r['hub_structure'])}</code></p></details>
<details open id="seo-plan"><summary>Prioritized 30-day content plan ({len(r['content_plan_30_days'])} articles, 2-31 Jan 2027)</summary>
<div class="table-wrap"><table><thead><tr><th>#</th><th>Publish</th><th>Article (target keyword in title)</th>
<th>Intent</th><th>Format</th><th>Internal links</th></tr></thead><tbody>{plan_rows}</tbody></table></div></details>
<details id="seo-affiliate"><summary>Affiliate intent, honestly</summary><ul>{affiliate}</ul></details>
<details id="seo-conflicts"><summary>Not verified / conflicts</summary>
<div class="claims"><strong>Read before publishing</strong><ul>{conflicts}</ul></div></details>
<h4>Research sources</h4><ul class="plain">{sources}</ul></div>
</div>"""

# ---------- game page ----------

def opinions_html(g):
    """What players and reviewers say (Khalil editorial rule 2027-01-02):
    sourced opinions from people who actually played, summarised in our
    words. Never Pixeymode hands-on, never a Pixeymode score."""
    op = g.get("player_reviewer_opinions") or {}
    disclaimer = ('<div class="claims"><strong>Source opinions only — not Pixeymode hands-on, no Pixeymode score</strong>'
        '<p class="muted" style="margin:6px 0 0">Khalil has not necessarily played this game. This section collects '
        'what players and reviewers who actually played it say, summarised in our own words with source, link, date '
        'and version/platform. Ratings and scores below belong to their sources; Pixeymode gives no score here and '
        'does not present these opinions as hands-on experience.</p></div>')
    if not op.get("sources"):
        return disclaimer + ('<p class="empty">No sourced player/reviewer summary yet. This section is filled only '
            'from trusted sources that actually played the game, with source, link, date and version/platform — '
            'never invented.</p>')
    rows = "".join(
        f"<tr><td><a href='{esc(x['url'])}' rel='noopener'><strong>{esc(x['name'])}</strong></a>"
        f"<div class='muted small'>{esc(x['type'])}</div></td><td>{esc(x['date'])}</td>"
        f"<td>{esc(x['platform_version'])}</td><td>{esc(x['rating'])}</td><td>{esc(x['summary'])}</td></tr>"
        for x in op["sources"])
    def lst(title, items):
        if not items: return ""
        return f"<h3>{title}</h3><ul class='plain'>" + "".join(f"<li>{esc(i)}</li>" for i in items) + "</ul>"
    return (disclaimer + f"<p>{esc(op.get('summary',''))}</p>"
        '<div class="table-wrap"><table><thead><tr><th>Source</th><th>Date</th><th>Platform / version</th>'
        '<th>Source-reported rating</th><th>What they say (our summary)</th></tr></thead>'
        f"<tbody>{rows}</tbody></table></div>"
        + lst("Positives", op.get("positives", []))
        + lst("Negatives", op.get("negatives", []))
        + lst("Disagreements between sources", op.get("disagreements", [])))

def game_page(g):
    prefix = "../"
    done, pct = completeness(g)
    label, color = status_of(g)
    vl = verified_links(g)
    lc = last_checked(g) or "not checked yet"
    idn, seo = g["identity"], g["seo"]
    arts = ART_BY_GAME.get(g["slug"], [])
    guides = [a for a in arts if a["type"] == "guide"]
    news = [a for a in arts if a["type"] == "news"]
    dossiers = [a for a in arts if a["type"] == "dossier"]

    link_rows = []
    for l in g["official_links"]:
        if l["status"] == "verified":
            url = f'<a href="{esc(l["url"])}" rel="noopener">{esc(l["url"])}</a>'
            st = pill(f"✓ Verified · HTTP {l['http_status']}", "green")
        elif l["status"] == "url_verified_load_unverified":
            url = f'<a href="{esc(l["url"])}" rel="noopener">{esc(l["url"])}</a>'
            st = pill(f"URL verified · load unverified (HTTP {l['http_status']})", "amber")
        else:
            url = '<span class="muted">URL withheld until verified</span>'
            st = pill("Not verified yet", "amber" if l.get("checked_on") else "grey")
        note = f'<div class="muted small">{esc(l["note"])}</div>' if l.get("note") else ""
        link_rows.append(f"<tr><td><strong>{esc(l['type'])}</strong>{note}</td><td>{esc(l['region'])}</td>"
                         f"<td class='url'>{url}</td><td>{st}</td><td>{esc(l['checked_on'] or '—')}</td></tr>")

    def editorial_list(key, empty):
        items = g["editorial"].get(key, [])
        if not items: return f'<p class="empty">{esc(empty)}</p>'
        out = []
        for e in items:
            st = (pill("Published (local)", "green") if e["status"] == "published_local"
                  else pill("Ready (local)", "green") if e["status"] == "ready_local"
                  else pill("Draft — unverified", "amber"))
            link = ""
            if e["status"] == "published_local" and e.get("url"):
                link = f' <a href="{esc(e["url"])}">Open the existing Pixeymode preview →</a>'
            out.append(f"<li><strong>{esc(e['title'])}</strong> {st}<div class='muted'>{esc(e['note'])}{link}</div></li>")
        return "<ul class='plain'>" + "".join(out) + "</ul>"

    news_html = "".join(article_html(a) for a in news) or \
        '<p class="empty">No news entries yet. News is added only with a dated official source.</p>'
    guide_html = "".join(article_html(a, open_first=True) for a in guides) or \
        '<p class="empty">No beginner guide yet. Planned from the SEO keyword map below.</p>'
    dossier_html = "".join(article_html(a) for a in dossiers)

    kw_rows = "".join(f"<tr><td><code>{esc(k['keyword'])}</code></td><td>{esc(k['intent'])}</td>"
                       f"<td>{esc(k['content'])}</td></tr>" for k in seo["secondary_keywords"])
    sources_html = "".join(
        f'<li><a href="{esc(s["url"])}" rel="noopener">{esc(s["name"])}</a><div class="muted">{esc(s["note"])}</div></li>'
        for s in g["sources"]) or '<li class="muted">No dated sources recorded yet.</li>'
    check_rows = "".join(f"<tr><td>{esc(n)}</td><td>{pill('✓ Done','green') if ok else pill('Pending','grey')}</td></tr>"
                          for n, ok in checks(g))
    vn = g["verification_notes"]
    logo_path, cover_path = local_asset(g, "logos"), local_asset(g, "covers")
    logo_local = idn["official_logo"].get("local_identification_asset")
    cover_local = idn.get("cover_image")
    if logo_path and idn["official_logo"]["status"] != "authorized":
        header_note = "Logo shown for local documentation identification — authorized asset still pending"
    elif logo_path:
        header_note = "Official logo: authorized asset on file"
    else:
        header_note = f"Official logo: {idn['official_logo']['status'].replace('_',' ')} — slot ready for an authorized file"
    if cover_path and (cover_local or {}).get("status") == "original_pixeymode_artwork":
        cover_note = (f"Cover — theme cover image: original Pixeymode artwork generated for Pixeymode "
                      f"({(cover_local or {}).get('recorded_on', '2027-01-01')}) — editorial illustration, "
                      "not official artwork and not a game screenshot.")
    elif cover_path:
        cover_note = ("Cover — theme cover image: game key visual shown for local documentation identification "
                      "(source recorded in Identity/Verification); not an authorized press-kit asset.")
    else:
        cover_note = ("Cover — theme cover image: generic Pixeymode visual, not a screenshot "
                      "and not official artwork.")
    asset_rows = ""
    if logo_local:
        asset_rows += (f"<tr><th>Logo — identification only</th><td>{esc(logo_local['dimensions'])} · "
                       f"recorded {esc(logo_local['recorded_on'])}<div class='muted'>Source: "
                       f"<a href='{esc(logo_local['source_page'])}' rel='noopener'>{esc(logo_local.get('source_name','source page'))}</a> · "
                       f"<a href='{esc(logo_local['source_url'])}' rel='noopener'>image file</a>. {esc(logo_local['usage'])}</div></td></tr>")
    if cover_local:
        src_link = (f" · <a href='{esc(cover_local['source_url'])}' rel='noopener'>image file</a>"
                    if cover_local.get("source_url") else "")
        asset_rows += (f"<tr><th>Cover — theme cover image</th><td>{esc(cover_local['dimensions'])} · "
                       f"recorded {esc(cover_local['recorded_on'])}<div class='muted'>Source: {esc(cover_local['source_name'])}"
                       f"{src_link}. {esc(cover_local['note'])}</div></td></tr>")
    asset_box = ""
    if (cover_local or {}).get("status") == "original_pixeymode_artwork" and not logo_path:
        asset_box = ('<div class="claims"><strong>Cover — theme cover image: original Pixeymode artwork</strong>'
                     '<p class="muted" style="margin:6px 0 0">The cover at the top of this page is original artwork '
                     'generated for Pixeymode on 2027-01-01. It is an editorial illustration — not official artwork, '
                     'not a game screenshot and not a logo. The official logo slot above stays pending an authorized asset.</p></div>')
    elif logo_path and (cover_local or {}).get("status") == "original_pixeymode_artwork":
        asset_box = ('<div class="claims"><strong>Logo — identification only; Cover — theme cover image</strong>'
                     '<p class="muted" style="margin:6px 0 0">The logo at the top of this page is for local documentation '
                     'identification only, with source and date recorded in Identity; it is not an authorized press-kit '
                     'asset. Separately, the cover is the theme cover image: original Pixeymode artwork, not official '
                     'artwork and not a logo. Replace the logo with an '
                     'authorized file or obtain authorization before any public/commercial launch. The authorized-logo '
                     'check below therefore stays pending.</p></div>')
    elif logo_path or cover_path:
        asset_box = ('<div class="claims"><strong>Logo — identification only; Cover — theme cover image</strong>'
                     '<p class="muted" style="margin:6px 0 0">The logo and cover shown at the top of this page are for '
                     'local documentation identification only, with sources and dates recorded in Identity. The cover is '
                     'the theme cover image, separate from the logo. They are not '
                     'authorized press-kit assets: replace them with authorized files or obtain authorization before any '
                     'public/commercial launch. The authorized-logo check below therefore stays pending.</p></div>')

    body = f"""
<header class="cover">{cover_html(g, prefix)}
  <div class="cover-text">{logo_slot(g, prefix)}
  <div><p class="kicker">Game documentation · one page, everything here</p>
  <h1>{esc(g['title'])}</h1>
  <p class="wordmark">{esc(header_note)}</p></div></div></header>
<p class="cover-note">{esc(cover_note)}</p>
<div class="status-row">{pill(f'{vl}/7 official links verified', 'green' if vl else 'grey')}
  {pill(f'Last checked: {lc}', 'grey')} {pill(f'Documentation {done}/13 checks · {pct}%', color)}
  {pill(label, color)}</div>
{bar(pct)}
<p class="lede">Everything documented for {esc(g['title'])} is on this single page: identity, official links, news,
beginner guide, image formats, SEO and verification. Scroll, or jump with “On this page”.</p>

<section id="identity"><h2><span class="num">1</span> Identity</h2>
<table class="kv"><tbody>
<tr><th>Game</th><td>{esc(g['title'])}</td></tr>
<tr><th>Studio / developer</th><td>{esc(idn['studio'])}</td></tr>
<tr><th>Publisher</th><td>{esc(idn['publisher'])}</td></tr>
<tr><th>Platforms</th><td>{esc(idn['platforms'])}</td></tr>
<tr><th>Official logo</th><td>{pill(idn['official_logo']['status'].replace('_',' '), 'amber')}
<div class="muted">{esc(idn['official_logo']['note'])}</div></td></tr>
{asset_rows}
<tr><th>Record fingerprint</th><td><code class="hash">{record_hash(g)}</code>
<button class="copy" data-copy="{record_hash(g)}">Copy</button>
<div class="muted small">SHA-256 of this documentation record (canonical JSON), generated {GEN_DATE}. It fingerprints our record, not any game file.</div></td></tr>
</tbody></table></section>

<section id="official-links"><h2><span class="num">2</span> Official links</h2>
<p class="muted">Verified means the page was actually opened and checked on the date shown. Unverified rows carry no URL.</p>
<div class="table-wrap"><table><thead><tr><th>Channel</th><th>Region</th><th>URL</th><th>Status</th><th>Checked</th></tr></thead>
<tbody>{''.join(link_rows)}</tbody></table></div></section>

<section id="news"><h2><span class="num">3</span> News</h2>
{editorial_list('news_updates', 'No news entries recorded yet.') if g['editorial'].get('news_updates') or not news else ''}
{news_html}</section>

<section id="beginner-guide"><h2><span class="num">4</span> Beginner guide</h2>
{editorial_list('beginner_guides', 'No beginner guide recorded yet.') if g['editorial'].get('beginner_guides') or not guides else ''}
{guide_html}</section>

<section id="player-reviewer-opinions"><h2><span class="num">4b</span> What players and reviewers say</h2>
{opinions_html(g)}</section>

<section id="image-formats"><h2><span class="num">5</span> Image formats</h2>
<p class="muted">The full {len(FORMATS)}-format specification that applies to this game on Pixeymode and social media.</p>
{formats_table()}</section>

<section id="seo"><h2><span class="num">6</span> SEO</h2>
<table class="kv"><tbody>
<tr><th>Primary keyword</th><td><code>{esc(seo['primary_keyword'])}</code></td></tr>
<tr><th>Title tag</th><td>{esc(seo['title_tag'])} <span class="muted">({len(seo['title_tag'])} characters)</span></td></tr>
<tr><th>Meta description</th><td>{esc(seo['meta_description'])} <span class="muted">({len(seo['meta_description'])} characters)</span></td></tr>
<tr><th>URL slug</th><td><code>{esc(seo['url_slug'])}</code></td></tr>
<tr><th>Search volume</th><td>{esc(seo['search_volume'])}</td></tr>
<tr><th>Schema suggestion</th><td>{esc(seo['schema_type'])}</td></tr>
<tr><th>Internal linking</th><td>{'<br>'.join('<code>'+esc(x)+'</code>' for x in seo['internal_links'])}</td></tr>
<tr><th>Keyword → content map</th><td>{esc(seo['keyword_content_map'])}</td></tr>
</tbody></table>
<h3>Secondary keywords by intent</h3>
<div class="table-wrap"><table><thead><tr><th>Keyword</th><th>Intent</th><th>Content to write</th></tr></thead>
<tbody>{kw_rows}</tbody></table></div>
{seo_research_html(seo)}</section>

<section id="verification"><h2><span class="num">7</span> Verification notes &amp; sources</h2>
{asset_box}
<table class="kv"><tbody>
<tr><th>Regional restrictions</th><td>{esc(vn['regional_restrictions'])}</td></tr>
<tr><th>Separate Chinese client</th><td>{esc(vn['separate_chinese_client'])}</td></tr>
<tr><th>Third-party verification</th><td>{esc(vn['third_party_verification'])}</td></tr>
</tbody></table>
<h3>Sources</h3><ul class="plain">{sources_html}</ul>
<h3>Documentation checks ({done}/13)</h3>
<div class="table-wrap"><table><tbody>{check_rows}</tbody></table></div></section>

<section id="editorial-status"><h2><span class="num">8</span> Editorial status</h2>
<h3>Visual design briefs / dossier</h3>
{editorial_list('visual_design_briefs', 'No visual design brief recorded yet.')}
{dossier_html}
<p class="muted">Drafts stay flagged until every claim is checked against official sources. Nothing here is published as fact before that.</p>
</section>"""

    toc_items = [("identity", "1 · Identity"), ("official-links", "2 · Official links"), ("news", "3 · News"),
                 ("beginner-guide", "4 · Beginner guide"),
                 ("player-reviewer-opinions", "4b · What players and reviewers say"),
                 ("image-formats", "5 · Image formats"),
                 ("seo", "6 · SEO"), ("verification", "7 · Verification & sources"),
                 ("editorial-status", "8 · Editorial status")]
    if seo.get("deep_research"):
        toc_items.insert(6, ("seo-deep-research", "6b · Deep SEO research"))
    elif seo.get("country_demand"):
        toc_items.insert(6, ("seo-country-demand", "6b · Country demand"))
    toc = '<nav class="toc" aria-label="On this page"><h2>On this page</h2>' + "".join(
        f'<a href="#{i}"' + (f' data-lang-only="{it[2]}"' if len(it) > 2 else '') + f'>{esc(it[1])}</a>'
        for it in toc_items for i in [it[0]]) + \
        '<a class="top" href="#">↑ Back to top</a></nav>'
    return page(g["title"], prefix, body, active=g["slug"], toc=toc)

# ---------- overview / library pages ----------
def overview():
    total_links = sum(verified_links(g) for g in GAMES)
    total_checks = sum(completeness(g)[0] for g in GAMES)
    rows = []
    for g in GAMES:
        done, pct = completeness(g); label, color = status_of(g)
        rows.append(f"""<tr data-search="{esc(g['title'].lower())}" data-status="{esc(label)}">
<td><span class="dot {color}"></span> <a href="games/{g['slug']}.html"><strong>{esc(g['title'])}</strong></a></td>
<td>{pill(label, color)}</td><td>{verified_links(g)}/7</td>
<td>{esc(last_checked(g) or '—')}</td>
<td class="comp">{bar(pct)}<span>{done}/13 · {pct}%</span></td>
<td><code>{esc(g['seo']['primary_keyword'])}</code></td></tr>""")
    body = f"""
<header class="page-head"><img class="head-logo" src="assets/images/logo.webp" alt="Pixeymode logo" width="56" height="56">
<div><p class="kicker">Local documentation · always up to date</p>
<h1>Every game, one clear page.</h1>
<p class="lede">This is the internal documentation for Pixeymode — not the public site. Open a game and everything is on
its single page: identity, official links, news, beginner guide, image formats, SEO and verification.</p></div></header>
<div class="stat-row">
<div class="stat"><strong>{len(GAMES)}</strong><span>games documented</span></div>
<div class="stat"><strong>{total_links}/{len(GAMES)*7}</strong><span>official links verified</span></div>
<div class="stat"><strong>{total_checks}/{len(GAMES)*13}</strong><span>documentation checks done</span></div>
<div class="stat"><strong>{len(ARTICLES)}</strong><span>draft articles flagged</span></div>
<div class="stat"><strong>{len(FORMATS)}</strong><span>image formats specified</span></div></div>
<div class="filters"><label>Search <input id="table-search" type="search" placeholder="Game name or keyword…"></label>
<label>Status <select id="status-filter"><option value="">All statuses</option>
<option>mostly verified</option><option>in progress</option><option>not started</option></select></label>
<span class="muted" id="row-count"></span></div>
<div class="table-wrap"><table id="games-table"><thead><tr><th>Game</th><th>Status</th><th>Links verified</th>
<th>Last checked</th><th>Completeness (checks done)</th><th>Primary keyword</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table></div>
<p class="muted">Completeness counts documentation checks done — it is not a score or rating. Numbers are computed from the records.</p>"""
    return page("Overview", "", body)

def verification_log():
    rows = []
    for g in GAMES:
        done, pct = completeness(g); label, color = status_of(g)
        pending = [n for n, ok in checks(g) if not ok]
        rows.append(f"<tr><td><a href='games/{g['slug']}.html'><strong>{esc(g['title'])}</strong></a></td>"
                    f"<td>{pill(label, color)}</td><td>{verified_links(g)}/7</td><td>{esc(last_checked(g) or '—')}</td>"
                    f"<td>{done}/13 · {pct}%</td><td class='muted'>{esc('; '.join(pending) if pending else '—')}</td></tr>")
    body = f"""<p class="kicker">Library</p><h1>Verification log</h1>
<p class="lede">One line per game: what is verified, what is still pending. A link is verified only after the page was
actually opened and checked; unverified rows never show a URL.</p>
<div class="table-wrap"><table><thead><tr><th>Game</th><th>Status</th><th>Links</th><th>Last checked</th>
<th>Checks</th><th>Still pending</th></tr></thead><tbody>{''.join(rows)}</tbody></table></div>"""
    return page("Verification log", "", body)

def image_formats_page():
    body = f"""<p class="kicker">Library</p><h1>Image formats</h1>
<p class="lede">The complete {len(FORMATS)}-format specification, also shown on every game page so it is never hidden.</p>
{formats_table()}"""
    return page("Image formats", "", body)

def seo_templates():
    rows = "".join(f"<tr><td><a href='games/{g['slug']}.html#seo'><strong>{esc(g['title'])}</strong></a></td>"
                   f"<td><code>{esc(g['seo']['primary_keyword'])}</code></td><td>{esc(g['seo']['title_tag'])}</td>"
                   f"<td>{len(g['seo']['secondary_keywords'])}</td><td class='muted'>to check in a keyword tool</td></tr>"
                   for g in GAMES)
    body = f"""<p class="kicker">Library</p><h1>SEO templates</h1>
<p class="lede">Every game page carries its full SEO section. This index is the quick view: primary keyword and title tag
per game. Search volumes are never invented — they stay “to check in a keyword tool” until measured.</p>
<h2>How the template works</h2><ul>
<li>Primary keyword → the game hub page.</li>
<li>Beginner / tips keywords → the beginner guide, labelled by method.</li>
<li>News keywords → dated news entries with official sources.</li>
<li>Release date / official site / download → verified identity + official-links sections.</li>
<li>Preview before review: a hands-on review only after actually playing.</li></ul>
<div class="table-wrap"><table><thead><tr><th>Game</th><th>Primary keyword</th><th>Title tag</th>
<th>Secondary keywords</th><th>Volume</th></tr></thead><tbody>{rows}</tbody></table></div>"""
    return page("SEO templates", "", body)

def changelog():
    entries = [
        ("2027-01-02", "Game of Thrones: Winter Is Coming original covers prepared for Audit",
         "Game of Thrones: Winter Is Coming now has an original Pixeymode cover pack prepared locally for Audit before any publishing (GitHub Worker deploys last): 3 generated character-forward medieval winter masters (hub, beginner guide, news) declined in 17 formats each (51 images), hub game-hero as the page cover, selected beginner-guide/news covers under assets/images/game-of-thrones-winter-is-coming/, and the header logo for local documentation identification with source recorded. Characters shown are original Pixeymode characters, not Game of Thrones/HBO characters: licensed real-character use stays pending a verified press-kit/affiliate creative licence and terms, and changing only the background does not clear copyright. Not official artwork or screenshots."),
        ("2027-01-02", "Game of Thrones: Winter Is Coming documentation prepared for Audit",
         "Khalil confirmed the game is Game of Thrones; exact title verified from official sources as Game of Thrones: Winter Is Coming, the YOOZOO Games browser/PC strategy game officially licensed by Warner Bros. Interactive Entertainment under HBO — not Kingsroad and not Conquest. Prepared locally for Audit checking before any final publishing (GitHub Worker deploys last after Audit OK): YOOZOO Games developer+publisher via GTArcade (Steam: YOUZU (SINGAPORE) PTE. LTD.), live free-to-play in PC browser, Windows desktop client and Steam app 1105420; global browser launch 15 Mar 2019, Steam 14 Nov 2019, Facebook version closed 30 Sep 2026, latest official update 24 Dec 2026. Official links 5/7 verified (website, Facebook, YouTube, Instagram, Steam); X URL official-linked but profile load unverified; no official Discord found (fan-based server only). Logo visible in the page header for local documentation identification from the official website; no press-kit/logo pack found, authorized-logo check stays pending. What players and reviewers say collected from Steam players, PC Gamer, ArcanePlayer and PerfCore with dates and version/platform. Completeness 9/13."),
        ("2027-01-02", "Game of Thrones: Winter Is Coming deep SEO research prepared locally for Audit",
         "Deep SEO research for Game of Thrones: Winter Is Coming integrated locally into Section 6 of its page, prepared for Audit checking before any final publishing (GitHub Worker deploys last): live game with official update notice 23 Dec 2026, Facebook web play ended 30 Sep 2026 and Great Reunion Server opened 19 Nov 2026; 9 keyword clusters with 33 long-tail keywords, intent and labelled SERP-inference difficulty, no invented volumes (Ahrefs human-check, SimilarWeb blank, SEMrush sign-in), competitors and winning formats, official-site can/cannot, audience, gaps, hub structure, 15-article 30-day plan, honest affiliate intent (no public GTArcade terms found), HBO/Warner Bros. IP caution and unverified/conflicts. Existing country demand reused with a dated update note and still labelled the weakest public country evidence. English with full Arabic via the EN/Arabic toggle; keywords stay in English."),
        ("2027-01-02", "Neverness To Everness deep SEO research prepared locally for Audit",
         "Deep SEO research for Neverness To Everness integrated locally into Section 6 of its page, prepared for Audit checking before any final publishing (GitHub Worker deploys last): live version 1.6 to 3 Feb 2027 with phase 2 on 13 Jan, 11 keyword clusters with 52 long-tail keywords, intent and labelled SERP-inference difficulty, no invented volumes (no public volume database found; prior US 90,500/month not re-verified), competitors and winning formats, official-site can/cannot, audience, gaps, hub structure, 14-article 30-day plan, honest affiliate intent and unverified/conflicts. Existing country demand reused with a dated update note: Japan mobile-spend share about 33% later estimate supersedes 44% as current share. English with full Arabic via the EN/Arabic toggle; keywords stay in English."),
        ("2027-01-02", "Neverness To Everness documentation prepared for Audit",
         "Neverness To Everness (NTE) verified from official sources and prepared locally for Audit checking before any final publishing (GitHub Worker deploys last after Audit OK): Hotta Studio developer, Perfect World Games publisher (mobile seller N2E ENTERTAINMENT PTE. LTD.), live free-to-play on Windows PC, macOS, PlayStation 5, iOS and Android; China launch 23 Apr 2026, worldwide 29 Apr 2026, Steam app 4508340 and Epic 7 Jul 2026, current version 1.6 Crimson Vows and Final Bows (22 Dec 2026). Official links 6/7 verified (website, Facebook, YouTube, Instagram, Discord, Steam); X URL official-linked but profile load unverified. Logo visible in the page header for local documentation identification from the official website; a press kit including logo was announced 26 Mar 2026 but licence terms are unverified, so the authorized-logo check stays pending. What players and reviewers say collected from Steam, Google Play, App Store, Metacritic and Push Square with dates and version/platform. Completeness 10/13."),
        ("2027-01-02", "Neverness To Everness original covers prepared for Audit",
         "Neverness To Everness now has an original Pixeymode cover pack prepared locally for Audit before any publishing (GitHub Worker deploys last): 3 generated character-forward urban supernatural masters (hub, beginner guide, news) declined in 17 formats each (51 images), hub game-hero as the page cover, selected beginner-guide/news covers under assets/images/neverness-to-everness/, and a header logo for local documentation identification with source recorded. Characters shown are original Pixeymode characters, not real game characters: licensed real-character use stays pending a verified press-kit/affiliate creative licence and terms, and changing only the background does not clear copyright. Not official artwork or screenshots."),
        ("2027-01-02", "Aniimo store IDs corrected after Audit conflict check",
         "Audit flagged conflicting Aniimo store IDs in this documentation. Official verification resolved it: the correct Google Play package is com.x.aniimos and the correct App Store ID is id6759098797, both listed under PAWPRINT INTERACTIVE ENTERTAINMENT PTE. LTD. and linked from the official Aniimo site; the previously recorded com.pawprint.aniimo and id6752837899 were wrong and have been corrected everywhere. The Google Play and App Store ratings in the What players and reviewers say section already pointed at the correct listings, so those ratings belong to Aniimo. Prepared locally for Audit; not published."),
        ("2027-01-02", "Player/reviewer opinions for Entropy, Aniimo and Endfield prepared for Audit",
         "New editorial rule applied to Project Entropy, Aniimo and Arknights: Endfield and generalised in the template for every game: a What players and reviewers say section (4b) collecting opinions only from trusted sources that actually played the game, with source, link, date and version/platform, summarised in our own words with positives, negatives and disagreements. Ratings and scores belong to their sources; Pixeymode gives no score and does not present source opinions as hands-on experience, and Khalil has not necessarily played the game. The other 29 games carry the honest empty state until sourced. Local documentation is the source of truth first, Audit checks each game, then articles/site take the approved summary. Prepared locally, not published."),
        ("2027-01-01", "Project Entropy deep SEO research prepared locally for Audit",
         "Deep SEO research for Project Entropy (FunPlus, also marketed as Entropy 2099) integrated locally into Section 6 of its page, prepared for Audit checking before any final publishing (GitHub Worker deploys last): 9 keyword clusters with 66 long-tail keywords, intent and labelled SERP-inference difficulty, no invented volumes (none publicly available), competitors and winning formats, official-site can/cannot outrank, audience signals, content gaps, hub structure, the prioritized 20-article 30-day plan, honest affiliate intent (no official programme found; emulator only, top-up not recommended until authorisation is verified) and unverified/conflicts. Existing country demand reused with a dated country update note. English with full Arabic via the EN/Arabic toggle; keywords stay in English."),
        ("2027-01-01", "Project Entropy original covers integrated",
         "Project Entropy now has its own original Pixeymode image pack: 3 generated sci-fi strategy masters (hub, beginner guide, news) declined in 17 formats each (51 images), with the hub game-hero as the page cover and selected beginner-guide/news covers under assets/images/entropy/. These are original Pixeymode editorial illustrations — not official artwork, logos or screenshots — so no authorization is pending for the cover; the header logo is a separate local-identification asset and its authorized check stays pending. Alt-text guidance and honest labelling are recorded in the pack README and Section 8 visual briefs."),
        ("2027-01-01", "Project Entropy documentation prepared for Audit",
         "Project Entropy (FunPlus) verified from official sources and prepared locally for Audit checking before any final publishing (new pipeline; GitHub Worker deploys last after Audit OK): FunPlus International AG developer+publisher, live free-to-play on Windows PC (official launcher + Steam app 2806410, 16 Apr 2024), iOS and Android (version 1.54.0, 24 Dec 2026). Official links 4/7 verified (website, YouTube, Discord, Steam); Facebook URL official-linked but load login-walled, no official X or Instagram found. Logo visible in the page header for local documentation identification from the official website; authorized-logo check stays pending (no press-kit/logo pack found). Separate Chinese client not found/unverified. Completeness 8/13."),
        ("2027-01-01", "Country demand SEO: final stage 7 (5 games)",
         "Final stage 7 country demand added to Section 6 of World of Sea Battle, World of Tanks, World of Tanks HEAT, Wuthering Waves and Zenless Zone Zero with open worldwide ranking, metric types kept separate, every number sourced and dated, unavailable stated. All 32 games now carry country demand. English with full Arabic via the EN/Arabic toggle."),
        ("2027-01-01", "Country demand SEO: stage 6 (5 games)",
         "Stage 6 country demand added to Section 6 of Star Trek Fleet Command, Taonga: The Island Farm, Three Kingdoms: Strategy for the World, War Thunder and Where Winds Meet with open worldwide ranking, metric types kept separate, every number sourced and dated, unavailable stated. English with full Arabic via the EN/Arabic toggle."),
        ("2027-01-01", "Country demand SEO: stage 5 (5 games)",
         "Stage 5 country demand added to Section 6 of Raid: Shadow Legends, Rise of Kingdoms, Soul Land: Awakening World, STALZONE and Star Stable Online with open worldwide ranking, metric types kept separate, every number sourced and dated, unavailable stated. English with full Arabic via the EN/Arabic toggle."),
        ("2027-01-01", "Country demand SEO: stage 4 (5 games)",
         "Stage 4 country demand added to Section 6 of Invokers: Titan Legacy, Merge Gardens, MU: Dark Epoch, NARAKA: BLADEPOINT and Neverness To Everness with open worldwide ranking, metric types kept separate, every number sourced and dated, unavailable stated. English with full Arabic via the EN/Arabic toggle."),
        ("2027-01-01", "Country demand SEO: stage 3 (5 games)",
         "Stage 3 country demand added to Section 6 of Entropy, Foundation: Galactic Frontier, Game of Thrones: Winter Is Coming, Genshin Impact and Infinity Kingdom with open worldwide ranking, metric types kept separate, every number sourced and dated, unavailable stated. Entropy identity is explicitly ambiguous in this documentation (record unverified): country data is for Project Entropy and is not merged with the distinct 2026 Steam game titled Entropy. English with full Arabic via the EN/Arabic toggle."),
        ("2027-01-01", "Country demand SEO: open ranking verdicts + stage 2 (5 games)",
         "Audit correction applied: Endfield and Aniimo country verdicts now lead with the open worldwide ranking of the real top countries (Endfield Japan, United States, Germany, Indonesia, France; Aniimo United States, Indonesia, Philippines, France, Thailand), with the example countries secondary and unavailable data explicit. Stage 2 country demand added to Section 6 of Arknights, Azur Promilia, DarkOrbit, Drakensang Online and Enlisted with the same open ranking, metric types kept separate, every number sourced and dated, unavailable stated. English with full Arabic via the EN/Arabic toggle."),
        ("2027-01-01", "Country demand SEO: Endfield + Aniimo (stage 1)",
         "Country-level search demand integrated into Section 6 of the Arknights: Endfield and Aniimo pages: traffic-share, Trends-index, keyword-volume and spend/app-proxy tables kept strictly separate, every number with source and date, USA/Japan/Thailand/UAE verdict, unavailable metrics stated explicitly. Scope correction: SEMrush 9,900 is the Japan-database volume for the English spelling searched in Japan, not a US or global volume, fixed everywhere it appeared. English content with full Arabic translation via the EN/Arabic toggle; no separate Darija block."),
        ("2027-01-01", "Aniimo logo in page header + publisher unified", "Audit fix matching Endfield treatment: Aniimo logo now visible at the top of its page for local documentation identification (FunPlus official Aniimo reveal page image, 1024x442 PNG, recorded 2027-01-01; original Pixeymode cover kept and distinguished). Authorized-logo check stays pending (no press-kit/logo pack found). Publisher unified from official sources: Kingsglory (publishing label established by FunPlus) was publisher until 15 Apr 2026, Pawprint Interactive Entertainment Pte. Ltd. (Pawprint Studio) since 15 Apr 2026; guide drafts EN+AR corrected. X rechecked 2027-01-01: URL official-linked, profile load still unverified (403/blocked), so links stay 6/7 and completeness stays 10/13 with authorized logo, X load and published editorial pending."),
        ("2027-01-01", "Aniimo guides restored + verification completed", "Repair: beginner/platform guides (EN + Arabic drafts, de4c33f) restored after covers overwrite (653088e) and merged with original Pixeymode covers. Aniimo verified from official sources: Pawprint Studio developer+publisher, live free-to-play (16 Sep 2026 PC/PS5/Xbox/Steam/Epic, 23 Sep 2026 mobile), 6/7 official links HTTP 200 verified, X URL official-linked but load 403 (not counted verified), Discord preview loaded. Separate Chinese client and press-kit/logo pack not found/unverified; original cover kept, logo slot pending authorized asset."),
        ("2027-01-01", "Aniimo deep SEO research integrated + Arabic translation",
         "The full SEMrush/Ahrefs/SimilarWeb-style SEO research for Aniimo now lives in Section 6 of its documentation page, with the status correction that Aniimo is live in Season 2 (launched 16 Sep 2026 PC/PS5/Xbox, 23 Sep 2026 mobile, free-to-play, Pawprint Studio; Season 2 Part I ends 20 Jan 2027, next update 21 Jan 2027): all 17 keyword clusters with 86 long-tail keywords, intent and labelled difficulty inference, public metrics with sources/dates or not-publicly-verified, competitors, official-site can/cannot, audience, opportunities, hub structure, the 24-article 30-day plan, honest affiliate intent and unverified/conflicts. No volumes invented. A complete Moroccan Darija translation in Arabic script (RTL block, keywords kept in English) is on the same page. Identity, platforms and official links remain To verify; this research does not complete those checks."),
        ("2027-01-01", "Aniimo original covers integrated",
         "Aniimo now has its own original Pixeymode image pack: 3 generated masters (hub, beginner guide, news) declined in 17 formats each (51 images), with the hub game-hero as the page cover and selected beginner-guide/news covers under assets/images/aniimo/. These are original Pixeymode editorial illustrations — not official artwork, logos or screenshots — so no authorization is pending for the cover; the official Aniimo logo slot stays pending an authorized asset. Alt-text guidance and honest labelling are recorded in the pack README and Section 8 visual briefs."),
        ("2027-01-01", "Full bilingual English + Arabic documentation",
         "At Khalil's request the whole documentation is now bilingual: an EN / Arabic toggle on every page, full Arabic translation (not a summary) with right-to-left layout, choice remembered between visits. SEO keywords, title tags and meta descriptions stay in English because that is how people search them; their explanations are translated. Numbers, dates, links, sources and verification statuses are unchanged."),
        ("2027-01-01", "Endfield deep SEO research integrated + Arabic translation", "At Khalil's request, the full SEMrush/Ahrefs/SimilarWeb-style SEO research for Arknights: Endfield now lives in Section 6 of its documentation page: verdict, public metrics with sources/dates (SEMrush Japan-database volume 9,900 for the English spelling searched in Japan, not US/global, and Japanese volumes, SimilarWeb 11.1M visits Nov 2026, parent-domain scope kept separate), all 16 keyword clusters with 77 long-tail keywords, intent and labelled difficulty inference, competitors, official-site can/cannot, audience, opportunities, hub structure, the 22-article 30-day plan, honest affiliate intent and unverified/conflicts. No volumes invented. A Moroccan Darija translation in Arabic script (RTL block, keywords kept in English) is on the same page. Other 31 games unchanged; completeness stays 12/13."),
        ("2027-01-01", "Endfield logo + cover in page header", "At Khalil's request, the Arknights: Endfield page now shows the game logo in the header slot and the game key visual as its cover strip, with the same logo+cover slots ready in the template for every game. Both files are local documentation identification assets only (logo: IGDB press-kit image; cover: PlayStation official image CDN, cropped to 1920x720 WebP), sources/dates recorded on the page. Neither is an authorized press-kit asset, so the authorized-logo check stays pending (12/13) and both must be replaced/authorized before any public/commercial launch."),
        ("2027-01-01", "Endfield audit checklist applied", "Date/version conflicts resolved from official sources (global debut 22 Jan 2026; Steam 14 Oct 2026 Steam-only; Version 2.0 [The Pallid's End] 7 Jan 2027, approaching 1st anniversary, exact date not asserted; current/upcoming banner windows verified). Discord closed: official invite verified, 7/7 links, 12/13 checks. Logo still pending authorized asset (no press/media kit found). Drafts now separate verified claims (exact source + date) from still-unverified claims; rewards/redeem code/pity/lore remain flagged. Record hash and Last checked regenerated; spevil-v3 preview editorial note synced."),
        ("2027-01-01", "Documentation V4", "Ergonomic clear redesign approved from mockup: light documentation style (not the main-site gaming style), Pixeymode logo added, sidebar search, one full page per game with identity, official links, news, beginner guide, image formats, SEO and verification all visible by scrolling."),
        ("2027-01-01", "Docs Hub V3", "Khalil's local files integrated as flagged drafts; 18-format image specification and per-game SEO for all 32 games added. Judged mixed-up with poor ergonomics, SEO not visible enough."),
        ("2027-01-01", "Docs Hub V2", "Premium dark dashboard, working search/filters/compare. Judged too basic on design, content and features before the rebuild, then superseded on ergonomics."),
        ("2027-01-01", "Arknights: Endfield verified", "First verified record from official sources: Hypergryph / GRYPHLINE, platforms, 6/7 official links verified, Discord kept unverified with URL withheld, distinct Chinese client verified, geo/account separation unverified, no official press kit found."),
        ("2027-01-01", "Docs Hub V1", "39 internal offers deduplicated to 32 unique games; data-driven build, SHA-256 record fingerprints, ingestion rejecting unsourced entries."),
    ]
    items = "".join(f"<li><strong>{d}</strong> — <strong>{esc(t)}</strong><div class='muted'>{esc(x)}</div></li>"
                    for d, t, x in entries)
    body = f"""<p class="kicker">Library</p><h1>Changelog</h1>
<p class="lede">What changed in this documentation, newest first.</p><ul class="plain changelog">{items}</ul>"""
    return page("Changelog", "", body)

CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth}
body{margin:0;font:16px/1.65 -apple-system,'Segoe UI',Roboto,'Helvetica Neue',Arial,sans-serif;color:#24272b;background:#f7f7f5}
a{color:#b3121f;text-decoration:none}a:hover{text-decoration:underline}
code{background:#f1f1ee;border:1px solid #e3e3de;border-radius:5px;padding:1px 6px;font-size:.88em;word-break:break-word}
.layout{display:flex;max-width:1500px;margin:0 auto;min-height:100vh}
.sidebar{width:280px;flex:none;position:sticky;top:56px;height:calc(100vh - 56px);overflow:auto;background:#fff;border-right:1px solid #e6e6e1;padding:20px 16px}
.brand{display:flex;gap:11px;align-items:center;color:#24272b;margin-bottom:16px}
.brand img{border-radius:10px;width:40px;height:40px;object-fit:cover;flex:none}.brand strong{font-size:19px;display:block;line-height:1.15}
.brand small{color:#6b7078;display:block}
.searchbox{display:flex;gap:7px;align-items:center;border:1px solid #d9d9d2;border-radius:9px;padding:8px 11px;background:#fbfbfa}
.searchbox input{border:0;outline:0;background:none;width:100%;font:inherit;font-size:14px}
.side-note{color:#6b7078;font-size:13px;margin:12px 2px}
.side-h{font-size:12px;letter-spacing:.09em;text-transform:uppercase;color:#8a8f97;margin:20px 2px 8px}
.game-link,.lib-link{display:flex;gap:9px;align-items:center;padding:6px 9px;border-radius:8px;color:#33373d;font-size:14.5px}
.game-link:hover,.lib-link:hover{background:#f3f3f0;text-decoration:none}
.game-link.active{background:#fdecec;color:#8f0f1a;font-weight:600}
.dot{width:9px;height:9px;border-radius:50%;flex:none;display:inline-block}
.dot.green{background:#1e9e57}.dot.amber{background:#e8a13a}.dot.grey{background:#c4c8cd}
.side-foot{margin-top:22px;color:#6b7078;font-size:12.5px;border-top:1px solid #ecece7;padding-top:12px}
.main{flex:1 1 auto;padding:34px 42px 80px;min-width:0;background:#fff}
.toc{width:220px;flex:none;position:sticky;top:56px;height:calc(100vh - 56px);overflow:auto;padding:38px 18px;font-size:14px}
.toc h2{font-size:12px;letter-spacing:.09em;text-transform:uppercase;color:#8a8f97}
.toc a{display:block;padding:5px 9px;border-left:2px solid #e6e6e1;color:#4a4f57}
.toc a:hover{border-color:#d21f2c;color:#8f0f1a;text-decoration:none}
h1{font-size:38px;line-height:1.15;margin:6px 0 10px}
h2{font-size:25px;margin:46px 0 14px;padding-top:20px;border-top:1px solid #ecece7}
h2 .num{display:inline-grid;place-items:center;width:30px;height:30px;border-radius:50%;background:#fdecec;color:#b3121f;font-size:16px;vertical-align:3px;margin-right:8px}
h3{font-size:19px;margin:26px 0 8px}h4{margin:20px 0 6px}h5{margin:14px 0 4px}
.kicker{color:#b3121f;font-weight:700;letter-spacing:.08em;text-transform:uppercase;font-size:12.5px;margin:0}
.lede{font-size:17.5px;color:#3c4148;max-width:72ch}
.muted{color:#6b7078}.small{font-size:13px}
.cover{position:relative;border-radius:16px;overflow:hidden;background:#171215}
.cover>img{width:100%;height:300px;object-fit:cover;object-position:center 38%;display:block}
.cover-text{position:absolute;inset:auto 0 0 0;padding:26px 30px;color:#fff;background:linear-gradient(transparent,rgba(0,0,0,.78))}
.cover-text h1{color:#fff;margin:2px 0;font-size:34px;line-height:1.12;text-shadow:0 2px 14px rgba(0,0,0,.55)}.cover-text .kicker{color:#ffb3ba}
.wordmark{margin:0;color:#e8e2e4}
.cover-text{display:flex;gap:22px;align-items:center}
.logo-slot{flex:none;width:fit-content;max-width:230px;min-height:0;border-radius:13px;display:grid;place-items:center;text-align:center;padding:8px}
.logo-slot.empty{border:2px dashed rgba(255,255,255,.55);background:rgba(255,255,255,.10)}
.logo-slot.filled{background:rgba(255,255,255,.92);box-shadow:0 8px 28px rgba(0,0,0,.28)}.logo-slot.filled.dark{background:rgba(10,12,16,.45);box-shadow:none;padding:0}.logo-slot.filled.dark img{border-radius:13px}
.logo-slot img{width:auto;height:auto;max-width:206px;max-height:96px;object-fit:contain;display:block}
.logo-word{font-weight:800;font-size:21px;line-height:1.2;color:#fff}
.logo-note{font-size:11.5px;color:#f0d9dc;margin-top:6px}.logo-note code{background:rgba(0,0,0,.35);color:#fff;border:0}
@media(max-width:820px){.cover-text{flex-direction:column;align-items:flex-start;gap:12px}.logo-slot{width:200px;min-height:84px}}.cover-note{color:#8a8f97;font-size:13px;margin:7px 2px}
.page-head{display:flex;gap:18px;align-items:flex-start}.head-logo{border-radius:14px;margin-top:6px;width:56px;height:56px;object-fit:cover;flex:none}
.status-row{display:flex;flex-wrap:wrap;gap:8px;margin:16px 0 10px}
.pill{display:inline-block;max-width:100%;padding:2px 11px;border-radius:999px;font-size:13px;font-weight:600;background:#f1f1ee;color:#4a4f57;overflow-wrap:anywhere}
.pill.green{background:#e2f4e9;color:#146c3c}.pill.amber{background:#fdf0dc;color:#8a5a12}.pill.grey{background:#f1f1ee;color:#5b6068}
.bar{height:9px;background:#eeeeea;border-radius:99px;overflow:hidden;min-width:110px}
.bar span{display:block;height:100%;background:linear-gradient(90deg,#931319,#ff1e2d);border-radius:99px}
.stat-row{display:flex;flex-wrap:wrap;gap:13px;margin:24px 0}
.stat{flex:1 1 150px;background:#fbfbfa;border:1px solid #e6e6e1;border-radius:13px;padding:16px}
.stat strong{font-size:30px;display:block;color:#8f0f1a}.stat span{color:#6b7078;font-size:13.5px}
.filters{display:flex;flex-wrap:wrap;gap:16px;align-items:end;margin:18px 0}
.filters input,.filters select{font:inherit;padding:8px 11px;border:1px solid #d9d9d2;border-radius:9px;margin-left:7px;background:#fff}
.table-wrap{overflow-x:auto;max-width:100%;min-width:0;-webkit-overflow-scrolling:touch;border:1px solid #e6e6e1;border-radius:13px;margin:12px 0}
table{border-collapse:collapse;width:100%;max-width:100%;font-size:14.5px}
th,td{text-align:left;padding:10px 13px;border-bottom:1px solid #efefeb;vertical-align:top;overflow-wrap:break-word;word-break:normal}
thead th{background:#f7f7f4;font-size:12.5px;letter-spacing:.05em;text-transform:uppercase;color:#6b7078}
tbody tr:hover{background:#fcfcfa}td.url{word-break:break-all;overflow-wrap:anywhere;min-width:180px}
td a,th a,code,.hash{overflow-wrap:anywhere;word-break:break-word}
section,details,.draft,.claims,.verified-claims,.seo-research,.arabic-block,.cover,.stat,.filters,.main{min-width:0;max-width:100%}
img,video,pre{max-width:100%}pre{overflow-x:auto}
p,li,h1,h2,h3,h4,a{overflow-wrap:break-word}
table.kv th{width:230px;background:#f7f7f4;color:#4a4f57}
td.comp{display:flex;gap:10px;align-items:center}
ul.plain{list-style:none;padding:0}ul.plain li{padding:10px 0;border-bottom:1px solid #efefeb}
.empty{background:#fbfbfa;border:1px dashed #d9d9d2;border-radius:11px;padding:14px 17px;color:#6b7078}
.draft{border:1px solid #e6e6e1;border-radius:15px;padding:20px 23px;margin:16px 0;background:#fffdf8}
.draft-head{display:flex;flex-wrap:wrap;gap:9px;align-items:center}.draft-head h3{margin:0}
.claims{background:#fdf0dc;border:1px solid #f0d9ae;border-radius:11px;padding:13px 18px;margin:14px 0}
.verified-claims{background:#e9f6ee;border:1px solid #bfe3cd;border-radius:11px;padding:13px 18px;margin:14px 0}
details{border:1px solid #e6e6e1;border-radius:11px;padding:12px 18px;background:#fff}
summary{cursor:pointer;font-weight:700;color:#8f0f1a}
.copy{font:inherit;font-size:13px;border:1px solid #d9d9d2;background:#fff;border-radius:8px;padding:3px 11px;cursor:pointer}
.hash{font-size:12px}
/* Fixed top bar with solid background: Menu + EN/عربي live inside it, so
   scrolled text passes underneath the bar, never under bare floating buttons. */
.topbar{position:fixed;top:0;left:0;right:0;height:56px;z-index:70;display:flex;align-items:center;
justify-content:space-between;gap:12px;padding:0 14px;background:#fff;border-bottom:1px solid #e6e6e1;
box-shadow:0 2px 12px rgba(0,0,0,.06)}
.topbar-spacer{flex:1}
section[id],h2[id],article[id],details[id]{scroll-margin-top:72px}
.menu-btn{display:none}
.changelog li{padding:14px 0}
@media(max-width:1180px){.sidebar{width:260px}.toc{display:none}}
@media(max-width:820px){.layout{display:block}
.sidebar{position:fixed;inset:0 auto 0 0;width:292px;z-index:80;transform:translateX(-105%);transition:transform .2s;box-shadow:0 0 40px rgba(0,0,0,.18)}
.sidebar.open{transform:none}.main{padding:76px 19px 60px}
.menu-btn{display:block;position:static;font:inherit;font-weight:700;
border:1px solid #d9d9d2;background:#fff;border-radius:10px;padding:8px 14px;cursor:pointer}
h1{font-size:31px}.cover>img{height:360px}
.table-wrap table{min-width:640px;font-size:15px;line-height:1.5}
.table-wrap table.kv{min-width:600px}
#games-table{min-width:0}
th,td{min-width:120px;padding:10px 12px;overflow-wrap:break-word;word-break:normal}
table.kv th{width:190px;min-width:170px}table.kv td{min-width:330px}
td.url{min-width:240px;overflow-wrap:anywhere;word-break:break-all}
code,.hash,td a{overflow-wrap:anywhere}
.filters input,.filters select{max-width:100%;margin-left:0}
.cover-text{padding:18px}.logo-slot{max-width:100%}.stat{flex-basis:130px}}

.seo-research{margin-top:30px;border-top:2px solid #f3d7da;padding-top:8px}
.seo-research details{margin:14px 0}
.seo-research summary{font-size:17px}
.arabic-block{direction:rtl;text-align:right;background:#fbfaf7;border:1px solid #e8e0cf;border-radius:15px;
padding:22px 26px;margin:28px 0;font-size:17px;line-height:1.9}
.arabic-block h3{color:#8f0f1a}.arabic-block table{font-size:15px}
.arabic-block th,.arabic-block td{text-align:right}
.arabic-block code{direction:ltr;unicode-bidi:embed}

[data-lang-only][hidden]{display:none!important} .lang-toggle{position:static;display:flex;background:#fff;
border:1px solid #d9d9d2;border-radius:999px;overflow:hidden;flex:none}
.lang-toggle button{font:inherit;font-weight:700;font-size:14px;border:0;background:none;padding:8px 16px;cursor:pointer;color:#5b6068}
.lang-toggle button.active{background:#b3121f;color:#fff}
.main{padding-top:66px}.toc{padding-top:72px}
[dir=rtl] body{font-family:'Segoe UI',Tahoma,-apple-system,Roboto,Arial,sans-serif}
[dir=rtl] .sidebar{border-right:0;border-left:1px solid #e6e6e1}
[dir=rtl] th,[dir=rtl] td{text-align:right}
[dir=rtl] .toc a{border-left:0;border-right:2px solid #e6e6e1}
[dir=rtl] .toc a:hover{border-color:#d21f2c}
[dir=rtl] h2 .num{margin-right:0;margin-left:8px}
[dir=rtl] .filters input,[dir=rtl] .filters select{margin-left:0;margin-right:7px}
[dir=rtl] code{direction:ltr;unicode-bidi:embed}
[dir=rtl] td.url{direction:ltr;text-align:left}
[dir=rtl] .hash{direction:ltr;unicode-bidi:embed}
@media(max-width:820px){
[dir=rtl] .sidebar{inset:0 0 0 auto;transform:translateX(105%)}
[dir=rtl] .sidebar.open{transform:none}}
@media print{.topbar,.lang-toggle{display:none!important}}
@media print{.sidebar,.toc,.menu-btn,.filters,.copy{display:none!important}
.layout{grid-template-columns:1fr}.main{padding:0}details{border:0}details>*{display:block}
a{color:#24272b}section{break-inside:avoid}}
"""

JS = """
(function(){
var search=document.getElementById('game-search');
var links=[].slice.call(document.querySelectorAll('.game-link'));
var none=document.getElementById('no-results');
function filterGames(q){q=(q||'').trim().toLowerCase();var shown=0;
 links.forEach(function(a){var hit=!q||(a.dataset.search+' '+a.textContent.toLowerCase()).indexOf(q)>-1;
  a.style.display=hit?'':'none';if(hit)shown++;});
 if(none)none.hidden=shown>0;}
if(search)search.addEventListener('input',function(){filterGames(search.value);});
document.addEventListener('keydown',function(e){
 if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();
  var sb=document.getElementById('sidebar');if(sb)sb.classList.add('open');
  if(search){search.focus();search.select();}}});
var btn=document.getElementById('menu-btn'),sb=document.getElementById('sidebar');
if(btn&&sb)btn.addEventListener('click',function(){
 var open=sb.classList.toggle('open');btn.setAttribute('aria-expanded',open);});
document.querySelectorAll('[data-copy]').forEach(function(b){
 b.addEventListener('click',function(){
  var done=function(){b.textContent=window.pixeyT?pixeyT('Copied ✓'):'Copied ✓';setTimeout(function(){b.textContent=window.pixeyT?pixeyT('Copy'):'Copy';},1600);};
  if(navigator.clipboard&&navigator.clipboard.writeText)
    navigator.clipboard.writeText(b.dataset.copy).then(done,done);else done();});});
var ts=document.getElementById('table-search'),sf=document.getElementById('status-filter');
var rows=[].slice.call(document.querySelectorAll('#games-table tbody tr'));
var count=document.getElementById('row-count');
function filterTable(){var q=ts?ts.value.trim().toLowerCase():'',s=sf?sf.value:'',shown=0;
 rows.forEach(function(r){var hit=(!q||r.textContent.toLowerCase().indexOf(q)>-1)&&(!s||r.dataset.status===s);
  r.style.display=hit?'':'none';if(hit)shown++;});
 if(count)count.textContent=window.pixeyT?pixeyT(shown+' of '+rows.length+' games shown'):(shown+' of '+rows.length+' games shown');}
if(ts)ts.addEventListener('input',filterTable);
if(sf)sf.addEventListener('change',filterTable);
filterTable();
document.addEventListener('pixey-lang',filterTable);
})();
"""


I18N_JS = r"""
(function(){
var RAW=window.PIXEY_I18N_AR||{}, TITLES=window.PIXEY_TITLES||[], DICT={};
Object.keys(RAW).forEach(function(k){DICT[k.replace(/\s+/g,' ')]=RAW[k];});
var lang='en';
try{lang=localStorage.getItem('pixeymode-docs-lang')==='ar'?'ar':'en';}catch(e){}
function normalize(s){for(var i=0;i<TITLES.length;i++){if(s.indexOf(TITLES[i])>-1)s=s.split(TITLES[i]).join('{TITLE}');}return s;}
function denormalize(s,orig){for(var i=0;i<TITLES.length;i++){if(orig.indexOf(TITLES[i])>-1)s=s.split('{TITLE}').join(TITLES[i]);}return s;}
function translate(s){
 if(lang!=='ar')return s;
 var t=s.trim().replace(/\s+/g,' '); if(!t)return s;
 var hit=DICT[t];
 if(hit===undefined){var n=normalize(t); if(DICT[n]!==undefined)hit=denormalize(DICT[n],t);}
 if(hit===undefined){
   var m=t.match(/^(\d+) of (\d+) games shown$/);
   if(m&&DICT['{n} of {total} games shown'])hit=DICT['{n} of {total} games shown'].replace('{n}',m[1]).replace('{total}',m[2]);
 }
 if(hit===undefined)return s;
 var lead=s.match(/^\s*/)[0], tail=s.match(/\s*$/)[0];
 return lead+hit+tail;
}
window.pixeyT=function(s){return translate(s);};
var origText=new Map(), origAttr=new Map();
function collect(){
 var walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT,{acceptNode:function(n){
   var p=n.parentNode; if(!p)return NodeFilter.FILTER_REJECT;
   var tag=p.nodeName; if(tag==='SCRIPT'||tag==='STYLE'||tag==='CODE')return NodeFilter.FILTER_REJECT;
   return n.nodeValue.trim()?NodeFilter.FILTER_ACCEPT:NodeFilter.FILTER_REJECT;}});
 var nodes=[]; while(walker.nextNode())nodes.push(walker.currentNode);
 nodes.forEach(function(n){if(!origText.has(n))origText.set(n,n.nodeValue);});
 document.querySelectorAll('[placeholder],[title],[aria-label],[alt]').forEach(function(el){
   ['placeholder','title','aria-label','alt'].forEach(function(a){
     if(el.hasAttribute(a)&&!origAttr.has(el+'|'+a))origAttr.set(el+'|'+a,el.getAttribute(a));});});
}
function apply(){
 document.documentElement.lang=lang==='ar'?'ar':'en';
 document.documentElement.dir=lang==='ar'?'rtl':'ltr';
 origText.forEach(function(orig,node){node.nodeValue=translate(orig);});
 document.querySelectorAll('[placeholder],[title],[aria-label],[alt]').forEach(function(el){
   ['placeholder','title','aria-label','alt'].forEach(function(a){
     var k=el.dataset['orig_'+a.replace('-','_')];
     if(k!==undefined)el.setAttribute(a,translate(k));});});
 document.querySelectorAll('[data-lang-only]').forEach(function(el){
   el.hidden=el.dataset.langOnly!==lang;});
 document.querySelectorAll('.lang-toggle button').forEach(function(b){
   b.classList.toggle('active',b.dataset.lang===lang);
   b.setAttribute('aria-pressed',b.dataset.lang===lang?'true':'false');});
 document.dispatchEvent(new Event('pixey-lang'));
}
function storeAttrs(){
 document.querySelectorAll('[placeholder],[title],[aria-label],[alt]').forEach(function(el){
   ['placeholder','title','aria-label','alt'].forEach(function(a){
     if(el.hasAttribute(a))el.dataset['orig_'+a.replace('-','_')]=el.getAttribute(a);});});
}
var bar=document.createElement('div');bar.className='lang-toggle';bar.setAttribute('role','group');
bar.setAttribute('aria-label','Language / اللغة');
bar.innerHTML='<button type="button" data-lang="en">EN</button><button type="button" data-lang="ar" lang="ar">عربي</button>';
(document.querySelector('.topbar')||document.body).appendChild(bar);
bar.addEventListener('click',function(e){
 var b=e.target.closest('button'); if(!b)return;
 lang=b.dataset.lang;
 try{localStorage.setItem('pixeymode-docs-lang',lang);}catch(err){}
 apply();
});
collect();storeAttrs();apply();
})();
"""

def main():
    validate()
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    (ROOT / "games").mkdir(exist_ok=True)
    (ROOT / "assets/images").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets/logos").mkdir(parents=True, exist_ok=True)
    (ROOT / "assets/covers").mkdir(parents=True, exist_ok=True)
    for name in ["articles.json", "image-formats.json"]:
        if not (ROOT / "data" / name).exists():
            shutil.copyfile(V3 / "data" / name, ROOT / "data" / name)
    for img in ["logo.webp", "favicon.webp", "hero.webp", "controller.webp", "headset.webp", "keyboard.webp"]:
        shutil.copyfile(V3 / "assets/images" / img, ROOT / "assets/images" / img)
    shutil.copyfile(V3 / "docs/image-format-spec.md", ROOT / "docs/image-format-spec.md")
    (ROOT / "assets/style.css").write_text(" ".join(CSS.split()) + "\n", encoding="utf-8")  # one line
    (ROOT / "assets/app.js").write_text(JS, encoding="utf-8")
    (ROOT / "assets/i18n.js").write_text(I18N_JS, encoding="utf-8")
    i18n_ar = {}
    i18n_path = ROOT / "data/i18n-ar.json"
    if i18n_path.exists():
        i18n_ar = load(i18n_path)
    titles = sorted((g["title"] for g in GAMES), key=len, reverse=True)
    (ROOT / "assets/i18n-ar.js").write_text(
        "window.PIXEY_TITLES=" + json.dumps(titles, ensure_ascii=False) + ";\n"
        "window.PIXEY_I18N_AR=" + json.dumps(i18n_ar, ensure_ascii=False, sort_keys=True) + ";\n",
        encoding="utf-8")
    (ROOT / "index.html").write_text(overview(), encoding="utf-8")
    (ROOT / "verification-log.html").write_text(verification_log(), encoding="utf-8")
    (ROOT / "image-formats.html").write_text(image_formats_page(), encoding="utf-8")
    (ROOT / "seo-templates.html").write_text(seo_templates(), encoding="utf-8")
    (ROOT / "changelog.html").write_text(changelog(), encoding="utf-8")
    for g in GAMES:
        (ROOT / "games" / f"{g['slug']}.html").write_text(game_page(g), encoding="utf-8")
    manifest = {
        "generated_on": GEN_DATE, "docs_version": 4, "game_count": len(GAMES),
        "article_count": len(ARTICLES),
        "hash_algorithm": "SHA-256 of canonical JSON record (sorted keys, UTF-8)",
        "completeness": "13 checks: studio, publisher, platforms, authorized logo, 7 official links, sources, published editorial",
        "records": [{"slug": g["slug"], "title": g["title"], "sha256": record_hash(g),
                     "page": f"games/{g['slug']}.html",
                     "completeness_percent": completeness(g)[1],
                     "verified_links": verified_links(g), "last_checked": last_checked(g)} for g in GAMES],
    }
    (ROOT / "data/manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Built docs-v4: {len(GAMES)} game pages + overview + 4 library pages; "
          f"{sum(verified_links(g) for g in GAMES)}/{len(GAMES)*7} links verified")

if __name__ == "__main__":
    main()
