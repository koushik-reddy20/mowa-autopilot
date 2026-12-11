#!/usr/bin/env python3
"""Add a rendered day to feed.json (read by the phone app), prune old videos,
and optionally ping the phone through ntfy.

Usage: python autopilot/publish.py reels/2026-12-12
Env:   NTFY_TOPIC (optional)  RAW_BASE (optional, raw URL of the repo branch, for the ntfy image)
"""
import json, os, re, sys, urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FEED = ROOT / "feed.json"
KEEP_ENTRIES, KEEP_VIDEO_DAYS = 30, 14


def main(day_dir):
    day = Path(day_dir).resolve()
    info = json.loads((day / "info.json").read_text(encoding="utf-8-sig"))
    rel = day.relative_to(ROOT).as_posix()
    entry = {**info, "video": f"{rel}/reel.mp4", "cover": f"{rel}/cover.jpg"}

    feed = json.loads(FEED.read_text(encoding="utf-8-sig")) if FEED.exists() else {"reels": []}
    feed["reels"] = [r for r in feed["reels"] if r.get("date") != entry["date"]]
    feed["reels"].insert(0, entry)
    feed["reels"].sort(key=lambda r: r.get("date", ""), reverse=True)
    feed["reels"] = feed["reels"][:KEEP_ENTRIES]
    feed["updated"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    FEED.write_text(json.dumps(feed, ensure_ascii=False, indent=2), encoding="utf-8")
    print("feed.json updated:", entry["date"], "-", entry["song"].get("title"))

    # keep the repo small: drop videos older than KEEP_VIDEO_DAYS (plans/info stay)
    cutoff = date.today() - timedelta(days=KEEP_VIDEO_DAYS)
    for d in (ROOT / "reels").iterdir():
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d.name) and date.fromisoformat(d.name) < cutoff:
            for f in ("reel.mp4", "sheet.jpg"):
                (d / f).unlink(missing_ok=True)

    topic = os.environ.get("NTFY_TOPIC")
    if topic:
        song = entry["song"]
        msg = (f"{song.get('title')} ({song.get('movie', '')}) - add the song from {song.get('trend_part', 'the hook')}. "
               f"Post at {entry.get('post_time', '20:00')}.")
        headers = {"Title": "Today's reel is ready", "Tags": "clapper", "Click": "mowaauto://today"}
        if os.environ.get("RAW_BASE"):
            headers["Attach"] = os.environ["RAW_BASE"].rstrip("/") + "/" + entry["cover"]
        req = urllib.request.Request(f"https://ntfy.sh/{topic}", data=msg.encode("utf-8"), headers=headers)
        try:
            urllib.request.urlopen(req, timeout=20)
            print("ntfy sent")
        except Exception as e:
            print("ntfy failed:", e)


if __name__ == "__main__":
    main(sys.argv[1])
