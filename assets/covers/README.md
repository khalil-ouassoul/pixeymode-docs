# Game covers — local identification vs authorized assets

Each game page has a cover strip at the top. Drop a cover file here as
`<slug>.webp` at the game-page hero spec **1920×720** (WebP, ≤220 KB) — for
example `arknights-endfield.webp` — record its source, date and usage in the
game's record in `data/games.json` (`identity.cover_image`), then run
`python3 build/build.py`. The build picks it up automatically.

Rules:
- A cover shown here is a **local documentation identification asset** unless the
  record says authorized (official press-kit file with usage terms, or written
  permission).
- Before any public/commercial launch, replace local identification covers with
  authorized files or obtain authorization.
- Until a file exists, the page shows a generic Pixeymode visual, labelled not a
  screenshot and not official artwork.

Current: `arknights-endfield.webp` (1920×720, PlayStation official image CDN key
visual cropped/resized from 1024×1024, recorded 2027-01-01, local
identification only).
