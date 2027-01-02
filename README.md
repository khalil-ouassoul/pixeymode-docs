# Pixeymode Local Documentation V4

Clear, ergonomic, local-first documentation for every game — **always up to date,
one page per game, everything visible by scrolling**. **Fully bilingual
English + Arabic** at Khalil's request: EN / عربي toggle on every page, full
Arabic translation (not a summary), RTL layout, choice remembered. SEO
keywords/title tags/meta descriptions stay in English (that is how people
search them) with Arabic explanations; numbers, dates, links, sources and
verification statuses unchanged. Project Entropy deep SEO (2027-01-01, prepared locally for Audit, not yet published by the GitHub Worker): Section 6 of games/entropy.html carries 9 clusters / 66 long-tail keywords, competitors, official-site can/cannot, gaps, hub, 20-article 30-day plan, honest affiliate intent and unverified/conflicts, no invented volumes, existing country demand reused with a dated update note, EN + Arabic toggle. Final stage 7 country-demand SEO (2027-01-01): World of Sea Battle, World of Tanks, World of Tanks HEAT, Wuthering Waves and Zenless Zone Zero Section 6 carry open worldwide country tables, completing country demand for all 32 games. Stage 6 country-demand SEO (2027-01-01): Star Trek Fleet Command, Taonga: The Island Farm, Three Kingdoms: Strategy for the World, War Thunder and Where Winds Meet Section 6 carry open worldwide country tables. Stage 5 country-demand SEO (2027-01-01): Raid: Shadow Legends, Rise of Kingdoms, Soul Land: Awakening World, STALZONE and Star Stable Online Section 6 carry open worldwide country tables. Stage 4 country-demand SEO (2027-01-01): Invokers: Titan Legacy, Merge Gardens, MU: Dark Epoch, NARAKA: BLADEPOINT and Neverness To Everness Section 6 carry open worldwide country tables. Stage 3 country-demand SEO (2027-01-01): Entropy (identity explicitly ambiguous, data for Project Entropy), Foundation: Galactic Frontier, Game of Thrones: Winter Is Coming, Genshin Impact and Infinity Kingdom Section 6 carry open worldwide country tables. Stage 1 country-demand SEO (2027-01-01):
Arknights: Endfield and Aniimo Section 6 carry country tables in
`seo.country_demand` (traffic share vs Trends index vs keyword volume vs
spend/app proxies kept separate, source + date per number, USA/Japan/
Thailand/UAE verdict, unavailable explicit). SEMrush 9,900 is Japan-database
scope (English spelling searched in Japan), not US/global. Dictionary source: `data/i18n-ar.json`
(generated to `assets/i18n-ar.js` by the builder; coverage enforced by tests).
Published for Khalil's live preview via GitHub Pages
(https://khalil-ouassoul.github.io/pixeymode-docs/) — no Cloudflare. No affiliate/tracking links, no payout data on any
page, Pixeymode main site untouched, docs hub v1–v3 preserved beside this version.

## Why V4 exists

Khalil approved the clean Notion-like mockup and asked for the Pixeymode logo to be
added, noted the mockup felt a bit dry/incomplete, and asked whether it was just an
example. It was: **this real version is fully filled with the real data** from V3 —
32 games, Endfield's verified record, the 3 flagged draft articles in full, the
18-format image specification and per-game SEO on every page — warmed up with the
logo, a generic cover strip per game, status pills and a completeness bar, while
staying clear and easy to search. It deliberately does **not** use the main
Pixeymode site's gaming graphic style.

## How it is organised

- `index.html` — overview table of all 32 games: status, links verified, last
  checked, completeness (checks done, not a score), primary keyword. Search + status filter.
- `games/<slug>.html` — **one page per game, nothing hidden behind tabs**:
  1 Identity · 2 Official links · 3 News · 4 Beginner guide · 5 Image formats ·
  6 SEO · 7 Verification notes & sources · 8 Editorial status.
  Draft articles are printed in full on the page (expandable), with their
  "claims to verify" box. Right-hand "On this page" anchors jump between sections.
- Library pages: `verification-log.html`, `image-formats.html`, `seo-templates.html`,
  `changelog.html`.
- Sidebar on every page: Pixeymode logo, game search (Ctrl+K), alphabetical list of
  all 32 games with a status dot, library links. Collapsible on mobile. Print-friendly.

## Data and automation

- `data/games.json` (32 games + SEO), `data/articles.json` (3 drafts),
  `data/image-formats.json` (18 formats), `data/manifest.json` (SHA-256 record
  fingerprints — of our documentation records, not game files). Copied unchanged
  from Docs Hub V3; V4 changes presentation and ergonomics, not the verified facts.
- `python3 build/build.py` validates and regenerates every page + manifest.
  Builder-enforced honesty: verified link ⇒ URL + observed HTTP status + check date;
  unverified link ⇒ no URL at all; public records
  containing payout/affiliate/tracking terms are rejected.
- `build/ingest.py` adds fresh guides/news only with source URL, source name and
  date; dry-run by default, `--apply` to store, then rebuild.

## Honesty rules (unchanged)

No fabricated stats, scores, search volumes or dates. A game logo/cover shown in a
page header is a **local documentation identification asset** with source + date
recorded on the page unless the record says authorized; it never completes the
authorized-logo check, and must be replaced with an authorized file or authorized
before any public/commercial launch. Games without a local asset show a typographic
wordmark + generic Pixeymode cover, labelled not screenshots. Draft claims flagged,
never published as fact; the news redeem code stays withheld. Internal offer/payout
data is excluded from every page and the zip.
`assets/style.css` is one line.

## Game logos and covers

Each game page header has a logo slot next to the title and a cover strip at the
top, ready for every game: drop files at `assets/logos/<slug>.png` (or
`.svg`/`.webp`) and `assets/covers/<slug>.webp` (1920×720), record source/date/
usage in the game's record in `data/games.json`, and rebuild — the build picks
them up automatically.

Arknights: Endfield is filled (2027-01-01, at Khalil's request): logo
`assets/logos/arknights-endfield.png` (1280×640, IGDB press-kit image) and cover
`assets/covers/arknights-endfield.webp` (1920×720, PlayStation official image
CDN key visual). Both are **local documentation identification only — not
authorized press-kit assets** (none found on gryphline.com/hypergryph.com), so
Endfield stays 12/13 with the authorized-logo check pending; replace/authorize
before any public/commercial launch. Other games show the marked empty slot +
generic cover until their files are added the same way.
See `assets/logos/README.md` and `assets/covers/README.md`.

## Keeping it up to date

1. Verify the next game from official sources only (official site buttons →
   store/social pages, cross-check bios/backlinks, record caveats).
2. Update its record in `data/games.json` (identity, links with status + date,
   sources, regional/Chinese-client notes kept as separate claims).
3. Ingest new guides/news with `build/ingest.py` (sourced entries only).
4. Rebuild, run tests, check the verification log shows the new state.

## Tests

```bash
python3 build/build.py
python3 -m unittest discover -s tests -v
node --check assets/app.js
```

## Pending

Verified 2027-01-01 (batch 2): Genshin Impact, Wuthering Waves, Zenless Zone Zero, Arknights and Where Winds Meet — identity, platforms and official links from official sources (27/224 links verified in total with Endfield, now 7/7 after the Discord audit closure). Endfield audit checklist applied 2027-01-01: date/version conflicts resolved (global debut 22 Jan 2026; Steam 14 Oct 2026 Steam-only; Version 2.0 [The Pallid's End] 7 Jan 2027, approaching 1st anniversary, exact date not asserted; banner windows verified), drafts separate verified claims (exact source + date) from still-unverified claims. Verify the remaining 26 games one by one; authorized
official logos (Endfield logo+cover shown locally for identification, authorized asset still pending — no press/media kit found); remaining flagged claims in the 3 drafts (rewards, redeem code withheld, pity, lore/operators); keyword volumes in a real tool;
AFBooster terms/countries/prelander/tracking before any affiliate use; Pixeymode
integration after the main-site V4 style approval.

## Deep SEO research (Endfield, 2027-01-01)

Section 6 of `games/arknights-endfield.html` carries the full SEMrush/Ahrefs/
SimilarWeb-style research: public metrics with sources/dates, all 16 keyword
clusters (77 long-tail keywords, intent, labelled difficulty inference),
competitors, audience, opportunities, hub structure, 22-article 30-day plan,
honest affiliate intent and unverified/conflicts, plus a Moroccan Darija
Arabic-script translation block (RTL, keywords kept in English). Data lives in
`data/games.json` under `seo.deep_research`; the builder renders it for any
game that has it. No search volumes are invented.

## Deep SEO research (Aniimo, 2027-01-01)

Section 6 of `games/aniimo.html` carries the full SEMrush/Ahrefs/SimilarWeb-style
research with the status correction that Aniimo is live in Season 2 (launched
16 Sep 2026 PC/PS5/Xbox, 23 Sep 2026 mobile, free-to-play, Pawprint Studio;
Season 2 Part I ends 20 Jan 2027, next update 21 Jan 2027): all 17 keyword
clusters (86 long-tail keywords, intent, labelled difficulty inference),
public metrics with sources/dates or not-publicly-verified, competitors,
official-site can/cannot, audience, opportunities, hub structure, 24-article
30-day plan, honest affiliate intent and unverified/conflicts, plus a complete
Moroccan Darija Arabic-script translation block (RTL, keywords kept in
English). Identity, platforms and official links remain To verify — the SEO
research does not complete those documentation checks. No volumes invented.
Prepared locally; publishing follows the agreed order (Documentation first,
then SEO).

## Deep SEO research (Neverness To Everness, 2027-01-02)

Section 6 of `games/neverness-to-everness.html` carries the full
SEMrush/Ahrefs/SimilarWeb-style research, prepared locally for Audit (no final
publish; GitHub Worker last): live version 1.6 to 3 Feb 2027, phase 2
13 Jan 2027, all 11 keyword clusters (52 long-tail keywords, intent, labelled
difficulty inference), competitors, official-site can/cannot, audience, gaps,
hub structure, 14-article 30-day plan, honest affiliate intent and
unverified/conflicts. No volumes invented: no public volume database was
found and the prior US 90,500/month figure was not re-verified. Existing
country demand is reused with a dated update note (Japan mobile-spend share
about 33% later estimate supersedes 44% as current share). EN only with full
Arabic via the EN/Arabic toggle; keywords stay in English.

## Deep SEO research (Game of Thrones: Winter Is Coming, 2027-01-02)

Section 6 of `games/game-of-thrones-winter-is-coming.html` carries the full
SEMrush/Ahrefs/SimilarWeb-style research, prepared locally for Audit (no final
publish; GitHub Worker last): live game (official update notice 23 Dec 2026,
Facebook web play ended 30 Sep 2026, Great Reunion Server opened 19 Nov 2026),
all 9 keyword clusters (33 long-tail keywords, intent, labelled difficulty
inference), competitors, official-site can/cannot, audience, gaps including
HBO/Warner Bros. IP caution, hub structure, 15-article 30-day plan, honest
affiliate intent (no public GTArcade terms found) and unverified/conflicts.
No volumes invented: Ahrefs presented a human-check, SimilarWeb rendered
blank and SEMrush requires sign-in. Existing country demand is reused with a
dated update note and remains the weakest public country evidence. EN only
with full Arabic via the EN/Arabic toggle; keywords stay in English.
