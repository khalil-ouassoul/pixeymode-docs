import hashlib, html, json, re, subprocess, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GAMES = json.loads((ROOT / "data/games.json").read_text())["games"]
ARTICLES = json.loads((ROOT / "data/articles.json").read_text())["articles"]
FORMATS = json.loads((ROOT / "data/image-formats.json").read_text())["formats"]
MANIFEST = json.loads((ROOT / "data/manifest.json").read_text())

def read(p): return (ROOT / p).read_text(encoding="utf-8")

class TestDocsV4(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(GAMES), 32)
        self.assertEqual(len(FORMATS), 18)
        self.assertEqual(len(list((ROOT / "games").glob("*.html"))), 32)
        for p in ["index.html", "verification-log.html", "image-formats.html",
                  "seo-templates.html", "changelog.html"]:
            self.assertTrue((ROOT / p).exists(), p)

    def test_endfield_verified_record_preserved(self):
        e = next(g for g in GAMES if g["slug"] == "arknights-endfield")
        verified = [l for l in e["official_links"] if l["status"] == "verified"]
        self.assertEqual(len(verified), 7)
        discord = next(l for l in e["official_links"] if l["type"] == "Discord")
        self.assertEqual(discord["status"], "verified")
        self.assertEqual(discord["url"], "https://discord.gg/Ssh74ME2Y4")
        self.assertEqual(discord["http_status"], 200)
        self.assertEqual(discord["checked_on"], "2027-01-01")
        page = read("games/arknights-endfield.html")
        self.assertIn("7/7 official links verified", page)
        self.assertIn("12/13 checks · 92%", page)
        self.assertIn("discord.gg/Ssh74ME2Y4", page)
        self.assertNotIn("discord.com/invite", page)
        # audit-resolved dates, exact anniversary date never asserted
        for text in ["22 Jan 2026", "14 Oct 2026", "7 Jan 2027", "The Pallid",
                     "Mountain Contour", "pending authorized asset"]:
            self.assertIn(text, page)
        self.assertNotIn("anniversary on 22 Jan 2027", page)

    def test_one_page_everything_visible(self):
        for g in GAMES:
            page = read(f"games/{g['slug']}.html")
            for anchor in ["identity", "official-links", "news", "beginner-guide",
                           "image-formats", "seo", "verification", "editorial-status"]:
                self.assertIn(f'id="{anchor}"', page, (g["slug"], anchor))
                self.assertIn(f'href="#{anchor}"', page, (g["slug"], anchor))
            self.assertIn(g["seo"]["primary_keyword"], page)
            self.assertIn("Homepage hero", page)          # image formats visible
            self.assertIn("TikTok cover", page)           # all 18, incl. last
            self.assertIn("assets/images/logo.webp", page)  # Pixeymode logo present
            self.assertNotIn('role="tab"', page)          # nothing tab-hidden

    def test_logo_slot_on_every_game_page(self):
        for g in GAMES:
            page = read(f"games/{g['slug']}.html")
            self.assertIn("logo-slot", page, g["slug"])
            self.assertIn("pending authorized asset", page, g["slug"])
            if g["slug"] == "arknights-endfield":
                # local identification logo + cover wired in; authorized check stays pending
                self.assertIn("assets/logos/arknights-endfield.png", page)
                self.assertIn("assets/covers/arknights-endfield.webp", page)
                self.assertIn("local documentation identification", page)
                self.assertIn("12/13 checks", page)
                self.assertTrue((ROOT / "assets/logos/arknights-endfield.png").exists())
                self.assertTrue((ROOT / "assets/covers/arknights-endfield.webp").exists())
            elif g["slug"] == "aniimo":
                # original Pixeymode cover wired in; official logo still pending authorized
                self.assertIn("assets/covers/aniimo.webp", page)
                self.assertIn("Original Pixeymode artwork", page)
                self.assertIn("not official artwork", page)
                self.assertIn("Season 2 key visual", page)  # official visual source recorded; cover itself is original Pixeymode artwork
                self.assertTrue((ROOT / "assets/covers/aniimo.webp").exists())
                self.assertIn("assets/logos/aniimo.svg", page)
                self.assertIn("logo-slot filled", page)
                self.assertIn("local documentation identification", page)
                self.assertIn("FunPlus official Aniimo reveal page", page)
                self.assertIn("publisher since 15 Apr 2026", page)
                self.assertNotIn("published by Kingsglory", page)
                self.assertTrue((ROOT / "assets/logos/aniimo.svg").exists())
            elif g["slug"] == "entropy":
                # Project Entropy: local identification logo wired in; authorized check pending
                self.assertIn("assets/logos/entropy.svg", page)
                self.assertIn("logo-slot filled", page)
                self.assertIn("local documentation identification", page)
                self.assertIn("Project Entropy official website", page)
                self.assertIn("FunPlus International AG", page)
                self.assertIn("8/13 checks", page)
                self.assertTrue((ROOT / "assets/logos/entropy.svg").exists())
            elif g["slug"] == "neverness-to-everness":
                self.assertIn("assets/logos/neverness-to-everness.svg", page)
                self.assertIn("assets/covers/neverness-to-everness.webp", page)
                self.assertIn("logo-slot filled", page)
                self.assertIn("local documentation identification", page)
                self.assertIn("Hotta Studio", page)
                self.assertIn("10/13 checks", page)
                self.assertTrue((ROOT / "assets/logos/neverness-to-everness.svg").exists())
                self.assertTrue((ROOT / "assets/covers/neverness-to-everness.webp").exists())
            elif g["slug"] == "game-of-thrones-winter-is-coming":
                self.assertIn("assets/logos/game-of-thrones-winter-is-coming.svg", page)
                self.assertIn("logo-slot filled", page)
                self.assertIn("local documentation identification", page)
                self.assertIn("YOOZOO Games", page)
                self.assertIn("9/13 checks", page)
                self.assertTrue((ROOT / "assets/logos/game-of-thrones-winter-is-coming.svg").exists())
            else:
                # no local asset yet: marked empty wordmark slot + cover slot ready
                self.assertIn(f"assets/logos/{g['slug']}.png", page, g["slug"])
                self.assertIn(f"assets/covers/{g['slug']}.webp", page, g["slug"])

    def test_drafts_inline_and_flagged(self):
        page = read("games/arknights-endfield.html")
        for a in ARTICLES:
            apage = read(f"games/{a['game_slug']}.html")
            self.assertEqual(a["status"], "draft_unverified")
            self.assertIn(html.escape(a["title"].split("—")[0].strip()), apage)
            for claim in a["claims_to_verify"]:
                self.assertIn(html.escape(claim.split("(")[0].strip()[:40]), apage)
        self.assertIn("Still unverified — verify before publication", page)
        self.assertIn("Verified claims (official sources)", page)
        for a in ARTICLES:
            apage = read(f"games/{a['game_slug']}.html")
            for vc in a.get("verified_claims", []):
                self.assertIn(vc["checked_on"], apage)
                self.assertIn(vc["source_url"], apage)
        self.assertIn("Read the full draft here", page)

    def test_hashes_match_manifest_and_pages(self):
        recs = {r["slug"]: r for r in MANIFEST["records"]}
        self.assertEqual(len(recs), 32)
        for g in GAMES:
            canon = json.dumps(g, sort_keys=True, ensure_ascii=False).encode()
            h = hashlib.sha256(canon).hexdigest()
            self.assertEqual(h, recs[g["slug"]]["sha256"])
            self.assertIn(h, read(f"games/{g['slug']}.html"))

    def test_no_internal_leaks(self):
        banned = ["afbooster", "payout"]  # verified public Discord invites are official links, not internal data
        for p in ROOT.rglob("*"):
            if p.is_file() and p.suffix in {".html", ".json", ".md", ".js", ".css"} \
               and "tests" not in p.parts and p.name != "build.py":
                text = p.read_text(encoding="utf-8", errors="ignore").lower()
                for term in banned:
                    if p.name == "README.md" and term in {"afbooster", "payout"}:
                        continue  # README states the exclusion policy only, no data
                    self.assertNotIn(term, text, (str(p), term))

    def test_local_references_resolve(self):
        missing, checked = [], 0
        for p in list(ROOT.glob("*.html")) + list((ROOT / "games").glob("*.html")):
            for ref in re.findall(r'(?:href|src)="([^"#]+)"', p.read_text(encoding="utf-8")):
                if re.match(r"https?://|mailto:", ref):
                    continue
                checked += 1
                target = (p.parent / ref.split("#")[0].split("?")[0]).resolve()
                # the one workspace-relative link to the existing Pixeymode preview
                if not target.exists():
                    missing.append((str(p.relative_to(ROOT)), ref))
        print(f"local references checked: {checked}, missing: {missing}")
        self.assertEqual(missing, [])

    def test_css_one_line_and_js_syntax(self):
        css = read("assets/style.css").strip()
        self.assertNotIn("\n", css)
        r = subprocess.run(["node", "--check", str(ROOT / "assets/app.js")],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_ingest_rejects_unsourced(self):
        bad = ROOT / "tests" / "_bad.json"
        bad.write_text(json.dumps([{"game_slug": "aniimo", "type": "news", "title": "x"}]))
        try:
            r = subprocess.run([sys.executable, str(ROOT / "build/ingest.py"), str(bad)],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
        finally:
            bad.unlink(missing_ok=True)

    def test_endfield_deep_seo_research_and_arabic(self):
        e = next(g for g in GAMES if g["slug"] == "arknights-endfield")
        r = e["seo"]["deep_research"]
        self.assertEqual(len(r["clusters"]), 16)
        self.assertEqual(sum(len(c["long_tail_keywords"]) for c in r["clusters"]), 77)
        self.assertEqual(len(r["content_plan_30_days"]), 22)
        page = read("games/arknights-endfield.html")
        for text in ["Deep SEO research", "9,900", "110,000", "11.1M", "93.51%",
                     "not publicly verified", "inference, not a tool score",
                     "warfarin vs namtch", "aic live-run", "22-article", "12/13 checks"]:
            self.assertIn(text, page, text)
        for c in r["clusters"]:
            self.assertIn(c["cluster"], page)
            for kw in c["long_tail_keywords"]:
                self.assertIn(kw, page, kw)
        # other games do not carry the research block
        other = read("games/genshin-impact.html")
        self.assertNotIn("Deep SEO research", other)

    def test_aniimo_deep_seo_research_and_arabic(self):
        a = next(g for g in GAMES if g["slug"] == "aniimo")
        r = a["seo"]["deep_research"]
        self.assertEqual(r["researched_on"], "2027-01-01")
        self.assertEqual(len(r["clusters"]), 17)
        self.assertEqual(sum(len(c["long_tail_keywords"]) for c in r["clusters"]), 86)
        self.assertEqual(len(r["content_plan_30_days"]), 24)
        self.assertTrue(all(c["search_volume"] == "not publicly verified" for c in r["clusters"]))
        page = read("games/aniimo.html")
        for text in ["Deep SEO research", "16 Sep 2026", "23 Sep 2026", "Season 2",
                     "20 Jan 2027", "21 Jan 2027", "Pawprint Studio", "free-to-play",
                     "not publicly verified", "inference, not a tool score",
                     "helion or lunara", "aniimo codes january 2027", "24-article", "To verify"]:
            self.assertIn(text, page, text)
        for c in r["clusters"]:
            self.assertIn(c["cluster"], page)
            for kw in c["long_tail_keywords"]:
                self.assertIn(kw, page, kw)
        # Identity/links verified separately from official sources 2027-01-01
        self.assertEqual(a["identity"]["studio"], "Pawprint Studio")
        self.assertEqual(sum(1 for l in a["official_links"] if l["status"] == "verified"), 6)
        x = next(l for l in a["official_links"] if l["type"] == "X")
        self.assertEqual(x["status"], "url_verified_load_unverified")

    def test_entropy_deep_seo_research_and_arabic(self):
        # Prepared locally for Audit first, GitHub Worker last: no publish
        # is asserted here, only local page/data readiness.
        e = next(g for g in GAMES if g["slug"] == "entropy")
        r = e["seo"]["deep_research"]
        self.assertEqual(r["researched_on"], "2027-01-01")
        self.assertEqual(len(r["clusters"]), 9)
        self.assertEqual(sum(len(c["long_tail_keywords"]) for c in r["clusters"]), 66)
        self.assertEqual(len(r["content_plan_30_days"]), 20)
        self.assertTrue(all(c["search_volume"] == "not publicly verified" for c in r["clusters"]))
        self.assertIn("country_demand", e["seo"])  # existing block reused
        page = read("games/entropy.html")
        for text in ["Deep SEO research", "Entropy 2099", "1.54.0", "16 Dec 2022",
                     "season reset", "not publicly verified",
                     "inference, not a tool score", "project entropy codes january 2027",
                     "20-article", "Country update note", "Kazakhstan"]:
            self.assertIn(text, page, text)
        for c in r["clusters"]:
            self.assertIn(c["cluster"], page)
            for kw in c["long_tail_keywords"]:
                self.assertIn(kw, page, kw)
        self.assertNotIn("seo-arabic", page)

    def test_nte_deep_seo_research_and_arabic(self):
        # Prepared locally for Audit first, GitHub Worker last: no publish
        # is asserted here, only local page/data readiness.
        n = next(g for g in GAMES if g["slug"] == "neverness-to-everness")
        r = n["seo"]["deep_research"]
        self.assertEqual(r["researched_on"], "2027-01-02")
        self.assertEqual(len(r["clusters"]), 11)
        self.assertEqual(sum(len(c["long_tail_keywords"]) for c in r["clusters"]), 52)
        self.assertEqual(len(r["content_plan_30_days"]), 14)
        self.assertTrue(all(c["search_volume"] == "not publicly verified" for c in r["clusters"]))
        self.assertIn("country_demand", n["seo"])  # existing block reused
        page = read("games/neverness-to-everness.html")
        for text in ["Deep SEO research", "Crimson Vows and Final Bows", "3 Feb 2027",
                     "13 Jan 2027", "not publicly verified",
                     "inference, not a tool score", "should you pull nitsa or save for ellie",
                     "14-article", "Country update note", "superseded", "about 33%",
                     "90,500/month", "not re-verified"]:
            self.assertIn(text, page, text)
        for c in r["clusters"]:
            self.assertIn(c["cluster"], page)
            for kw in c["long_tail_keywords"]:
                self.assertIn(kw, page, kw)
        self.assertNotIn("seo-arabic", page)

    def test_got_winter_deep_seo_research_and_arabic(self):
        # Prepared locally for Audit first, GitHub Worker last: no publish
        # is asserted here, only local page/data readiness.
        g = next(x for x in GAMES if x["slug"] == "game-of-thrones-winter-is-coming")
        r = g["seo"]["deep_research"]
        self.assertEqual(r["researched_on"], "2027-01-02")
        self.assertEqual(len(r["clusters"]), 9)
        self.assertEqual(sum(len(c["long_tail_keywords"]) for c in r["clusters"]), 33)
        self.assertEqual(len(r["content_plan_30_days"]), 15)
        self.assertTrue(all(c["search_volume"] == "not publicly verified" for c in r["clusters"]))
        self.assertIn("country_demand", g["seo"])  # existing block reused
        page = read("games/game-of-thrones-winter-is-coming.html")
        for text in ["Deep SEO research", "23 Dec 2026", "30 Sep 2026", "19 Nov 2026",
                     "Great Reunion", "not publicly verified",
                     "inference, not a tool score",
                     "got winter is coming m removed what happened",
                     "15-article", "Country update note 2027-01-02",
                     "weakest public country evidence", "IP caution on every hub page",
                     "no public GTArcade"]:
            self.assertIn(text, page, text)
        for c in r["clusters"]:
            self.assertIn(c["cluster"], page)
            for kw in c["long_tail_keywords"]:
                self.assertIn(kw, page, kw)
        self.assertNotIn("seo-arabic", page)

    def test_country_demand_endfield_aniimo(self):
        for slug, needles in (
            ("arknights-endfield", ["71.95%", "27.82%", "Japan database", "NOT a US or global volume",
                                    "Trends index 0-100", "Publicly unavailable", "Country verdict"]),
            ("aniimo", ["17.14%", "6.12%", "27,100", "pre-launch", "Publicly unavailable",
                        "Country verdict", "Trends index 0-100"]),
        ):
            g = next(x for x in GAMES if x["slug"] == slug)
            cd = g["seo"]["country_demand"]
            self.assertEqual(cd["researched_on"], "2027-01-01")
            self.assertGreaterEqual(len(cd["tables"]), 5)
            for t in cd["tables"]:
                self.assertTrue(t["source_url"].startswith("https://"))
                self.assertTrue(t["date"])
                self.assertTrue(t["rows"])
            page = read(f"games/{slug}.html")
            self.assertIn('id="seo-country-demand"', page)
            for n in needles:
                self.assertIn(n, page, (slug, n))
            self.assertNotIn("geography unspecified", page)
        # 9,900 scope fixed everywhere in data
        import json as _j
        blob = _j.dumps(GAMES, ensure_ascii=False)
        self.assertNotIn("geography unspecified", blob)


    def test_country_demand_open_verdict_and_stage2(self):
        # Audit correction: verdicts lead with open worldwide ranking,
        # example countries secondary only.
        for slug, needles in (
            ("arknights-endfield", ["Open worldwide ranking", "Germany 2.03%", "Indonesia 1.63%", "France 1.55%"]),
            ("aniimo", ["Open worldwide ranking", "Indonesia 8.19%", "Philippines 8.17%", "France 7.87%"]),
            ("arknights", ["18.85%", "60,500/month", "Publicly unavailable"]),
            ("azur-promilia", ["20.37%", "9,900/month", "summer 2027"]),
            ("darkorbit", ["China 14.8%", "Türkiye 12.74%", "1,000/month"]),
            ("drakensang-online-shadow-of-the-immortals", ["Ukraine 10.74%", "590/month", "stale"]),
            ("enlisted", ["66.11%", "enlisted game", "Publicly unavailable"]),
        ):
            g = next(x for x in GAMES if x["slug"] == slug)
            cd = g["seo"]["country_demand"]
            self.assertEqual(cd["researched_on"], "2027-01-01")
            self.assertTrue(cd["verdict"] and cd["tables"] and cd["unavailable"])
            for t in cd["tables"]:
                self.assertTrue(t["source_url"].startswith("https://"))
                self.assertTrue(t["date"] and t["rows"])
            page = read(f"games/{slug}.html")
            self.assertIn('id="seo-country-demand"', page, slug)
            self.assertIn("Country verdict — open worldwide ranking", page, slug)
            self.assertNotIn("Country verdict: USA, Japan, Thailand, UAE", page, slug)
            for n in needles:
                self.assertIn(n, page, (slug, n))

    def test_country_demand_stage3(self):
        for slug, needles in (
            ("entropy", ["Identity confirmed 2027-01-01", "Project Entropy", "Kazakhstan", "Publicly unavailable"]),
            ("foundation-galactic-frontier", ["United States 22.44%", "Japan 12.12%", "Publicly unavailable"]),
            ("game-of-thrones-winter-is-coming", ["weakest public country evidence", "3.3M+", "Publicly unavailable"]),
            ("genshin-impact", ["China 33.8%", "Russia 100", "3,350,000/month", "Publicly unavailable"]),
            ("infinity-kingdom", ["South Africa #7", "Norway #15", "Publicly unavailable"]),
        ):
            g = next(x for x in GAMES if x["slug"] == slug)
            cd = g["seo"]["country_demand"]
            self.assertEqual(cd["researched_on"], "2027-01-02" if slug == "game-of-thrones-winter-is-coming" else "2027-01-01")
            self.assertTrue(cd["verdict"] and cd["tables"] and cd["unavailable"])
            for t in cd["tables"]:
                self.assertTrue(t["source_url"].startswith("https://"))
                self.assertTrue(t["date"] and t["rows"])
            page = read(f"games/{slug}.html")
            self.assertIn('id="seo-country-demand"', page, slug)
            self.assertIn("Country verdict — open worldwide ranking", page, slug)
            for n in needles:
                self.assertIn(n, page, (slug, n))

    def test_country_demand_stage4(self):
        for slug, needles in (
            ("invokers-titan-legacy", ["France", "#8", "No data", "Publicly unavailable"]),
            ("merge-gardens", ["60.66%", "2,400/month", "1,600/month", "Publicly unavailable"]),
            ("mu-dark-epoch", ["Brazil", "30%", "1,000/month", "Publicly unavailable"]),
            ("naraka-bladepoint", ["Thailand", "#3", "8,100/month", "Publicly unavailable"]),
            ("neverness-to-everness", ["90,500/month", "44%", "Publicly unavailable"]),
        ):
            g = next(x for x in GAMES if x["slug"] == slug)
            cd = g["seo"]["country_demand"]
            self.assertEqual(cd["researched_on"], "2027-01-02" if slug == "neverness-to-everness" else "2027-01-01")
            self.assertTrue(cd["verdict"] and cd["tables"] and cd["unavailable"])
            for t in cd["tables"]:
                self.assertTrue(t["source_url"].startswith("https://"))
                self.assertTrue(t["date"] and t["rows"])
            page = read(f"games/{slug}.html")
            self.assertIn('id="seo-country-demand"', page, slug)
            self.assertIn("Country verdict — open worldwide ranking", page, slug)
            for n in needles:
                self.assertIn(n, page, (slug, n))

    def test_country_demand_stage5(self):
        for slug, needles in (
            ("raid-shadow-legends", ["59.4%", "#180", "Publicly unavailable"]),
            ("rise-of-kingdoms", ["Türkiye", "Saudi Arabia", "Publicly unavailable"]),
            ("soul-land-awakening-world", ["Thailand 19%", "35%", "Publicly unavailable"]),
            ("stalzone", ["Russia 49%", "71%", "Publicly unavailable"]),
            ("star-stable-online", ["35.93%", "12,100/month", "Publicly unavailable"]),
        ):
            g = next(x for x in GAMES if x["slug"] == slug)
            cd = g["seo"]["country_demand"]
            self.assertEqual(cd["researched_on"], "2027-01-01")
            self.assertTrue(cd["verdict"] and cd["tables"] and cd["unavailable"])
            for t in cd["tables"]:
                self.assertTrue(t["source_url"].startswith("https://"))
                self.assertTrue(t["date"] and t["rows"])
            page = read(f"games/{slug}.html")
            self.assertIn('id="seo-country-demand"', page, slug)
            self.assertIn("Country verdict — open worldwide ranking", page, slug)
            for n in needles:
                self.assertIn(n, page, (slug, n))

    def test_country_demand_stage6(self):
        for slug, needles in (
            ("star-trek-fleet-command", ["853,241", "Close to 62%", "Publicly unavailable"]),
            ("taonga-farms", ["Italy", "#556", "Publicly unavailable"]),
            ("three-kingdoms-strategy-for-the-world", ["Top 3 iOS grossing", "Taiwan", "Publicly unavailable"]),
            ("war-thunder", ["30.19%", "74,000/month", "Publicly unavailable"]),
            ("where-winds-meet", ["29.73%", "165,000/month", "77%", "Publicly unavailable"]),
        ):
            g = next(x for x in GAMES if x["slug"] == slug)
            cd = g["seo"]["country_demand"]
            self.assertEqual(cd["researched_on"], "2027-01-01")
            self.assertTrue(cd["verdict"] and cd["tables"] and cd["unavailable"])
            for t in cd["tables"]:
                self.assertTrue(t["source_url"].startswith("https://"))
                self.assertTrue(t["date"] and t["rows"])
            page = read(f"games/{slug}.html")
            self.assertIn('id="seo-country-demand"', page, slug)
            self.assertIn("Country verdict — open worldwide ranking", page, slug)
            for n in needles:
                self.assertIn(n, page, (slug, n))

    def test_country_demand_final_stage7_all_32(self):
        self.assertEqual(len(GAMES), 32)
        for g in GAMES:
            self.assertIn("country_demand", g["seo"], g["slug"])
        for slug, needles in (
            ("world-of-sea-battle", ["45.71%", "2,900/month", "Publicly unavailable"]),
            ("world-of-tanks", ["16.99%", "43.54%", "Publicly unavailable"]),
            ("world-of-tanks-heat", ["17%", "31%", "Publicly unavailable"]),
            ("wuthering-waves", ["South Korea", "90,500/month", "Publicly unavailable"]),
            ("zenless-zone-zero", ["368,000/month", "42%", "Publicly unavailable"]),
        ):
            g = next(x for x in GAMES if x["slug"] == slug)
            cd = g["seo"]["country_demand"]
            self.assertEqual(cd["researched_on"], "2027-01-01")
            self.assertTrue(cd["verdict"] and cd["tables"] and cd["unavailable"])
            for t in cd["tables"]:
                self.assertTrue(t["source_url"].startswith("https://"))
                self.assertTrue(t["date"] and t["rows"])
            page = read(f"games/{slug}.html")
            self.assertIn('id="seo-country-demand"', page, slug)
            self.assertIn("Country verdict — open worldwide ranking", page, slug)
            for n in needles:
                self.assertIn(n, page, (slug, n))

    def test_bilingual_toggle_and_dictionary_coverage(self):
        import collections
        from html.parser import HTMLParser
        i18n = json.loads((ROOT / "data/i18n-ar.json").read_text(encoding="utf-8"))
        self.assertGreater(len(i18n), 900)
        titles = sorted((g["title"] for g in GAMES), key=len, reverse=True)
        seo_keep = set()
        for g in GAMES:
            seo = g["seo"]
            for k in ("primary_keyword", "title_tag", "meta_description", "url_slug", "schema_type"):
                if isinstance(seo.get(k), str): seo_keep.add(seo[k].strip())
            seo_keep.update(x.strip() for x in seo.get("internal_links", []))
            seo_keep.update(k["keyword"].strip() for k in seo.get("secondary_keywords", []))
        class P(HTMLParser):
            def __init__(self):
                super().__init__(); self.items = []; self.skip = 0; self.code = 0
            def handle_starttag(self, t, a):
                if t in ("script", "style"): self.skip += 1
                if t == "code": self.code += 1
                for k, v in a:
                    if k in ("placeholder", "title", "aria-label", "alt") and v and v.strip():
                        self.items.append(v.strip())
            def handle_endtag(self, t):
                if t in ("script", "style") and self.skip: self.skip -= 1
                if t == "code" and self.code: self.code -= 1
            def handle_data(self, d):
                if not self.skip and not self.code and d.strip():
                    self.items.append(d.strip())
        missing = collections.Counter()
        pages = list(ROOT.glob("*.html")) + list((ROOT / "games").glob("*.html"))
        self.assertEqual(len(pages), 37)
        for f in pages:
            text = f.read_text(encoding="utf-8")
            self.assertIn("assets/i18n.js", text, str(f))
            self.assertIn("assets/i18n-ar.js", text, str(f))
            self.assertIn("pixeymode-docs-lang", text, str(f))
            parser = P(); parser.feed(text)
            for item in parser.items:
                if item in seo_keep or item in titles or item.startswith("http"):
                    continue
                if not re.search(r"[A-Za-z]{2,}", item):
                    continue
                norm = item
                for t in titles:
                    norm = norm.replace(t, "{TITLE}")
                if not re.search(r"[A-Za-z]{2,}", norm.replace("{TITLE}", "")):
                    continue
                if norm not in i18n:
                    missing[norm] += 1
        self.assertEqual(dict(missing), {}, f"untranslated strings: {list(missing)[:10]}")
        # every translation that should be Arabic contains Arabic script
        # (except strings already Arabic in source, which map to themselves)
        for en, ar in i18n.items():
            if re.search(r"[A-Za-z]{4,}", en) and not re.search(r"[\u0600-\u06FF]", en):
                # proper nouns / brand tokens stay in Latin script
                words = [w for w in re.split(r"[^A-Za-z]+", en) if w]
                if ar == en and len(en) <= 45 and en.count(' ') <= 2:  # proper noun / technical token
                    continue
                self.assertRegex(ar, r"[\u0600-\u06FF]", en[:80])
        for js in ("assets/i18n.js", "assets/i18n-ar.js"):
            r = subprocess.run(["node", "--check", str(ROOT / js)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, (js, r.stderr))
        css = read("assets/style.css")
        self.assertIn("[dir=rtl]", css)
        self.assertIn(".lang-toggle", css)

    def test_language_separation_en_ar(self):
        # Khalil's rule: English mode shows only English, Arabic mode only
        # Arabic (exceptions: SEO keywords, game/proper names, URLs, numbers).
        # Arabic-script body text must live inside a data-lang-only="ar"
        # subtree, which i18n.js hides in English mode; English drafts that
        # have an Arabic counterpart must be data-lang-only="en".
        # Deep SEO research is shared: EN text, i18n-translated in Arabic mode.
        from html.parser import HTMLParser
        class P(HTMLParser):
            def __init__(self):
                super().__init__(); self.stack = []; self.bad = []
            def handle_starttag(self, t, a):
                self.stack.append((t, dict(a).get("data-lang-only")))
            def handle_endtag(self, t):
                for i in range(len(self.stack) - 1, -1, -1):
                    if self.stack[i][0] == t:
                        del self.stack[i:]; break
            def handle_data(self, d):
                if re.search(r"[\u0600-\u06FF]", d):
                    langs = [l for _, l in self.stack if l]
                    if not langs or langs[-1] != "ar":
                        self.bad.append(d.strip()[:80])
        pages = list(ROOT.glob("*.html")) + list((ROOT / "games").glob("*.html"))
        self.assertEqual(len(pages), 37)
        for f in pages:
            parser = P(); parser.feed(f.read_text(encoding="utf-8"))
            self.assertEqual(parser.bad, [], (str(f), parser.bad[:3]))
        slugs = {a["slug"] for a in ARTICLES}
        for a in ARTICLES:
            page = read(f"games/{a['game_slug']}.html")
            m = re.search(rf'<article class="draft" id="draft-{re.escape(a["slug"])}"([^>]*)>', page)
            self.assertIsNotNone(m, a["slug"])
            attrs = m.group(1)
            if a["slug"].endswith("-ar"):
                self.assertIn('data-lang-only="ar"', attrs, a["slug"])
            elif a["slug"] + "-ar" in slugs:
                self.assertIn('data-lang-only="en"', attrs, a["slug"])
        for slug in ("aniimo", "arknights-endfield"):
            page = read(f"games/{slug}.html")
            # Darija SEO block removed 2027-01-01: deep SEO shows in both
            # modes, translated by the i18n dictionary in Arabic mode.
            self.assertNotIn("seo-arabic", page, slug)
            self.assertNotIn("SEO بالدارجة", page, slug)
            self.assertIn('id="seo-deep-research"', page, slug)
            self.assertNotIn('href="#seo-deep-research" data-lang-only', page, slug)
        i18n_js = read("assets/i18n.js")
        self.assertIn("[data-lang-only]", i18n_js)
        self.assertIn("el.hidden=el.dataset.langOnly!==lang", i18n_js)
        self.assertIn("[data-lang-only][hidden]", read("assets/style.css"))

    def test_mobile_no_horizontal_scroll_tables_wrapped(self):
        # Audit 2027-01-01: unwrapped kv tables with long links/hashes dragged
        # game pages sideways on mobile. Every table must sit in its own
        # overflow-x container; cells wrap anywhere; nothing is hidden.
        pages = list(ROOT.glob("*.html")) + list((ROOT / "games").glob("*.html"))
        for f in pages:
            page = f.read_text(encoding="utf-8")
            tables = len(re.findall(r"<table\b", page))
            wrapped = len(re.findall(r'class="table-wrap"><table', page))
            self.assertEqual(tables, wrapped, (str(f), tables, wrapped))
        css = read("assets/style.css")
        for rule in [".table-wrap{overflow-x:auto;max-width:100%;min-width:0",
                     "td.url{word-break:break-all;overflow-wrap:anywhere",
                     "min-width:0;max-width:100%"]:
            self.assertIn(rule, css)
        # Audit 2027-01-01 (2): tables were readable-width squeezed on
        # mobile. Wide tables keep a readable minimum width and scroll
        # inside their own .table-wrap; normal text wraps normally,
        # anywhere-breaking only for URLs/hashes/code. Homepage table
        # (#games-table) is exempt/unchanged.
        for rule in [".table-wrap table{min-width:640px;font-size:15px",
                     ".table-wrap table.kv{min-width:600px}",
                     "#games-table{min-width:0}",
                     "th,td{min-width:120px;padding:10px 12px;overflow-wrap:break-word;word-break:normal}",
                     "table.kv th{width:190px;min-width:170px}",
                     "table.kv td{min-width:330px}",
                     "td.url{min-width:240px;overflow-wrap:anywhere;word-break:break-all}",
                     "code,.hash,td a{overflow-wrap:anywhere}"]:
            self.assertIn(rule, css)

    def test_asset_versioning_and_topbar_no_overlap(self):
        # Audit 2027-01-01 urgent: phone kept stale bare style.css from cache
        # (tables crushed) and floating Menu/EN-AR buttons covered scrolled
        # text. Every local asset ref must carry ?v=<content-hash>; Menu and
        # the language toggle must live inside a solid fixed top bar.
        import hashlib as _h
        pages = list(ROOT.glob("*.html")) + list((ROOT / "games").glob("*.html"))
        self.assertEqual(len(pages), 37)
        for f in pages:
            text = f.read_text(encoding="utf-8")
            bare = re.findall(r'(?:src|href)="(?:\.\./)?(assets/[^"?#]+)"', text)
            self.assertEqual(bare, [], (str(f), bare[:3]))
            for asset in ("assets/style.css", "assets/app.js",
                          "assets/i18n.js", "assets/i18n-ar.js"):
                m = re.search(re.escape(asset) + r'\?v=([0-9a-f]{12})', text)
                self.assertIsNotNone(m, (str(f), asset))
                expect = _h.sha256((ROOT / asset).read_bytes()).hexdigest()[:12]
                self.assertEqual(m.group(1), expect, (str(f), asset))
            self.assertIn('<header class="topbar">', text, str(f))
            self.assertIn('class="menu-btn"', text, str(f))
        css = read("assets/style.css")
        for rule in [".topbar{position:fixed;top:0;left:0;right:0;height:56px;z-index:70",
                     "background:#fff;border-bottom:1px solid #e6e6e1",
                     "scroll-margin-top:72px",
                     ".lang-toggle{position:static",
                     ".menu-btn{display:block;position:static"]:
            self.assertIn(rule, css)
        self.assertNotIn(".lang-toggle{position:fixed", css)
        self.assertNotIn(".menu-btn{display:block;position:fixed", css)
        self.assertIn("document.querySelector('.topbar')", read("assets/i18n.js"))


    def test_player_reviewer_opinions_template(self):
        # Khalil editorial rule 2027-01-02: sourced player/reviewer opinions,
        # never Pixeymode hands-on or a Pixeymode score. Entropy, Aniimo and
        # Endfield filled; every other game honest empty state.
        filled = {"entropy", "aniimo", "arknights-endfield", "neverness-to-everness", "game-of-thrones-winter-is-coming"}
        for g in GAMES:
            page = read(f"games/{g['slug']}.html")
            self.assertIn('id="player-reviewer-opinions"', page, g["slug"])
            self.assertIn("What players and reviewers say", page, g["slug"])
            self.assertIn("not Pixeymode hands-on, no Pixeymode score", page, g["slug"])
            self.assertIn("Khalil has not necessarily played this game", page, g["slug"])
            op = g["player_reviewer_opinions"]
            if g["slug"] in filled:
                self.assertGreaterEqual(len(op["sources"]), 4, g["slug"])
                for src in op["sources"]:
                    self.assertTrue(src["url"].startswith("https://"), src)
                    self.assertTrue(src["date"] and src["checked_on"], src)
                    self.assertTrue(src["platform_version"] and src["rating"], src)
                    self.assertIn(src["name"], page, (g["slug"], src["name"]))
                for key in ("positives", "negatives", "disagreements"):
                    self.assertTrue(op[key], (g["slug"], key))
                self.assertIn("Disagreements between sources", page, g["slug"])
            else:
                self.assertEqual(op["sources"], [], g["slug"])
                self.assertIn("No sourced player/reviewer summary yet", page, g["slug"])
        i18n = json.loads((ROOT / "data/i18n-ar.json").read_text(encoding="utf-8"))
        for key in ("What players and reviewers say",
                    "Source opinions only — not Pixeymode hands-on, no Pixeymode score",
                    "No sourced player/reviewer summary yet. This section is filled only from trusted sources that actually played the game, with source, link, date and version/platform — never invented."):
            self.assertIn(key, i18n)
            self.assertRegex(i18n[key], r"[\u0600-\u06FF]", key)

if __name__ == "__main__":
    unittest.main()

    def test_no_internal_cover_logo_paths_visible(self):
        for g in GAMES:
            page=(ROOT/'games'/f"{g['slug']}.html").read_text(encoding='utf-8')
            self.assertNotIn('Cover slot ready',page,g['slug'])
            self.assertNotIn('Drop a logo file at',page,g['slug'])
            self.assertNotIn('<code>assets/covers/',page,g['slug'])
            self.assertNotIn('<code>assets/logos/',page,g['slug'])
            self.assertIn('Cover — theme cover image',page,g['slug'])
