# Pixeymode Image Format Specification

No official game logos or artwork without authorization (press-kit terms or written permission). Generic Pixeymode visuals must be labelled as not screenshots. SVG only for Pixeymode's own icons/wordmark, never copied game logos.

## Responsive srcset

- Hero widths: [768, 1280, 1920] · Cards: [480, 800, 1200] · Article: [640, 960, 1200, 1600]
- Example: `srcset="img-480.webp 480w, img-800.webp 800w, img-1200.webp 1200w" sizes="(max-width: 768px) 100vw, (max-width: 1280px) 50vw, 1200px"`
- Always set width/height attributes, lazy-load below the fold, fetchpriority=high only on the hero.

## Formats

| Use | Dimensions | Ratio | Format | Max weight | Naming | Alt text | Safe zone / crop |
|---|---|---|---|---|---|---|---|
| Homepage hero | 1920×1080 | 16:9 | WebP (AVIF optional) | ≤250 KB | `hero-home-1920x1080.webp` | Generic Pixeymode visual or authorized art only; alt describes scene, never claims screenshot | Keep headline zone (left 55%) low-detail; subject right; safe crop center-right |
| Homepage featured article | 1600×900 | 16:9 | WebP | ≤200 KB | `featured-{slug}-1600x900.webp` | Describe visual + article topic | Title-safe bottom third; no text baked in |
| Homepage listing/news/guide cards | 1200×675 | 16:9 | WebP | ≤120 KB | `card-{slug}-1200x675.webp` | Topic + game name | Center crop safe; faces/subjects away from edges |
| Game hub card | 1200×800 | 3:2 | WebP | ≤120 KB | `game-{slug}-1200x800.webp` | {Game} record visual (generic/authorized) | Wordmark zone bottom; no unofficial logo |
| Game page hero/header | 1920×720 | 8:3 | WebP | ≤220 KB | `game-{slug}-hero-1920x720.webp` | Generic/authorized visual, labelled | Panoramic crop; keep center band detailed, edges fade |
| Article hero | 1600×900 | 16:9 | WebP | ≤200 KB | `article-{slug}-hero-1600x900.webp` | Article topic visual | Same as featured; reuse card crop via srcset |
| Article in-body image | 1200×675 | 16:9 (or native ratio) | WebP (PNG for UI/diagrams with text) | ≤150 KB | `article-{slug}-body-01-1200x675.webp` | Explain what reader should notice | No upscale beyond source; caption + credit line |
| Article thumbnail | 800×450 | 16:9 | WebP | ≤60 KB | `article-{slug}-thumb-800x450.webp` | Short topic alt | Derived crop of hero, center-safe |
| Open Graph / Twitter share | 1200×630 | 1.91:1 | JPG or PNG (WebP fallback only) | ≤300 KB | `og-{slug}-1200x630.jpg` | Share title visual | Logo/title inside central 1080x566 safe zone |
| Instagram post | 1080×1080 | 1:1 (or 1080x1350 4:5) | JPG | ≤500 KB | `ig-post-{slug}-1080x1080.jpg` | Caption carries alt meaning | 4:5 preferred for feed height; safe margins 60px |
| Instagram story / reel cover | 1080×1920 | 9:16 | JPG (cover) / MP4 (reel) | ≤500 KB cover | `ig-story-{slug}-1080x1920.jpg` | — | Keep text between y=250 and y=1670 (UI safe zones) |
| Facebook post / link | 1200×630 | 1.91:1 | JPG | ≤300 KB | `fb-{slug}-1200x630.jpg` | Share title visual | Same master as OG |
| X post | 1600×900 | 16:9 | JPG/WebP | ≤400 KB | `x-{slug}-1600x900.jpg` | Alt text required on X | Center-safe; preview crops sides on some clients |
| YouTube thumbnail | 1280×720 | 16:9 | JPG/PNG | ≤2 MB (aim ≤500 KB) | `yt-thumb-{slug}-1280x720.jpg` | Video topic | Big text ≤4 words; bottom-right timestamp safe zone clear |
| YouTube community post | 1080×1080 | 1:1 | JPG | ≤500 KB | `yt-community-{slug}-1080x1080.jpg` | Post topic | Reuse IG post master |
| Discord banner | 960×540 | 16:9 | PNG/JPG | ≤500 KB | `discord-banner-960x540.png` | Server identity | Center logo safe; edges may crop on mobile |
| Discord icon | 512×512 | 1:1 | PNG | ≤200 KB | `discord-icon-512x512.png` | Pixeymode logo | Circular crop safe: keep mark in central 80% |
| TikTok cover | 1080×1920 | 9:16 | JPG | ≤500 KB | `tiktok-cover-{slug}-1080x1920.jpg` | Video topic | Title in middle third; avoid right rail + bottom caption zones |

## Alt-text rules
- Describe content and purpose in one sentence; include game/article topic; never keyword-stuff.
- Generic visuals: say so ("Generic Pixeymode gaming setup visual — not a game screenshot").
- Decorative images: empty alt. Logos: brand name only, and only authorized assets.

