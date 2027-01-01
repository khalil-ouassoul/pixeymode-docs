#!/usr/bin/env python3
"""Ingest fresh intelligence (guides / news / updates / visual briefs) into the hub.

Input: a JSON file containing a list of entries, or {"entries": [...]}.
Each entry REQUIRES: game_slug, type, title, source_url, source_name,
published_on (YYYY-MM-DD). Entries without a source are rejected — the hub
never stores unsourced intelligence.

Dry-run by default: validates and reports what would change.
Use --apply to write into data/games.json, then rebuild with build/build.py.
"""
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TYPE_TO_SECTION = {
    "guide": "beginner_guides",
    "news": "news_updates",
    "update": "news_updates",
    "visual_brief": "visual_design_briefs",
}

def validate_entries(entries, known_slugs):
    accepted, rejected = [], []
    for i, e in enumerate(entries):
        problems = []
        if e.get("game_slug") not in known_slugs:
            problems.append(f"unknown game_slug {e.get('game_slug')!r}")
        if e.get("type") not in TYPE_TO_SECTION:
            problems.append(f"type must be one of {sorted(TYPE_TO_SECTION)}")
        if not e.get("title"):
            problems.append("missing title")
        if not re.match(r"https?://", e.get("source_url") or ""):
            problems.append("missing/invalid source_url (required)")
        if not e.get("source_name"):
            problems.append("missing source_name (required)")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", e.get("published_on") or ""):
            problems.append("published_on must be YYYY-MM-DD (required)")
        (rejected if problems else accepted).append((i, e, problems))
    return accepted, rejected

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", help="Intelligence JSON file")
    ap.add_argument("--apply", action="store_true", help="Write accepted entries into data/games.json (default: dry-run)")
    args = ap.parse_args()

    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
    entries = payload["entries"] if isinstance(payload, dict) else payload
    games_path = ROOT / "data/games.json"
    data = json.loads(games_path.read_text(encoding="utf-8"))
    by_slug = {g["slug"]: g for g in data["games"]}

    accepted, rejected = validate_entries(entries, set(by_slug))
    for i, e, problems in rejected:
        print(f"REJECTED entry {i} ({e.get('title', 'untitled')}): {'; '.join(problems)}")
    for i, e, _ in accepted:
        print(f"ACCEPTED entry {i}: [{e['type']}] {e['title']} -> {e['game_slug']} (source: {e['source_name']}, {e['published_on']})")

    if not args.apply:
        print(f"DRY-RUN: {len(accepted)} accepted, {len(rejected)} rejected. Nothing written. Re-run with --apply to store.")
        return 0 if not rejected else 2

    for _, e, _ in accepted:
        game = by_slug[e["game_slug"]]
        section = TYPE_TO_SECTION[e["type"]]
        record = {"title": e["title"], "status": e.get("status", "published"),
                  "url": e.get("url"), "source_url": e["source_url"],
                  "source_name": e["source_name"], "published_on": e["published_on"]}
        if e.get("summary"):
            record["note"] = e["summary"]
        if record not in game["editorial"][section]:
            game["editorial"][section].append(record)
        source = {"name": e["source_name"], "url": e["source_url"],
                  "note": f"Ingested {e['type']} entry dated {e['published_on']}."}
        if source not in game["sources"]:
            game["sources"].append(source)
    games_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"APPLIED: {len(accepted)} entries stored in data/games.json. Now run: python3 build/build.py")
    return 0 if not rejected else 2

if __name__ == "__main__":
    sys.exit(main())
