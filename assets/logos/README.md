# Game logos — local identification vs authorized assets

Each game page header has a logo slot next to the title. Drop a logo file here as
`<slug>.png` (or `.svg`/`.webp`) — for example `arknights-endfield.png` — record
its source, date and usage in the game's record in `data/games.json`
(`identity.official_logo`), then run `python3 build/build.py`. The build picks it
up automatically (max 206×96 px display, contained).

Rules:
- A logo shown here is a **local documentation identification asset** unless the
  record status is `authorized` (official press-kit file with usage terms, or
  written permission). Presence of a file never completes the authorized-logo
  check by itself.
- Before any public/commercial launch, replace local identification logos with
  authorized files or obtain authorization.
- SVG vector preferred for authorized assets; otherwise transparent PNG at
  least 1024 px wide.
- Until a file exists, the page shows a typographic wordmark in a clearly marked
  empty slot.

Current: `arknights-endfield.png` (1280×640, IGDB press-kit image, recorded
2027-01-01, local identification only — authorized asset still pending).
Game slugs are the file names in `games/` (e.g. `genshin-impact`).
