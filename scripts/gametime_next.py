#!/usr/bin/env python3
"""Whether it's game-time-check time (`--window`, used by keeper.yml), and how long the game-time chaser should wait before starting the next NBA
game-time run (the removed gametime-chaser.yml; keeper.yml now uses --window).

GitHub's scheduler often skips the every-15-minutes evening runs (none ran on
the evening of 2026-11-30, so Wembanyama's late scratch never reached the
card). The chaser keeps them going itself: after every game-time or scoring
run it waits the number of seconds this prints, then starts a game-time run,
whose finishing starts the chaser again.

- An NBA game today hasn't tipped yet and it's 3:30 PM ET or later: 15 minutes.
- Games today, earlier than 3:30 PM: until 3:30 PM.
- Nothing left today: until 3:30 PM on the next day with NBA games (within 2 days).
- No NBA games today, tomorrow or the day after: stop.
Waits are capped at 5.5 hours (a GitHub job runs at most 6); after a capped
wait the chaser starts a game-time run anyway (harmless: it only re-checks
picks for games that haven't started), which keeps the chain alive.

Writes `wait=<seconds>` or `wait=none` to $GITHUB_OUTPUT and prints why.
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
ET = ZoneInfo("America/New_York")
START = (15, 30)        # evening checks from 3:30 PM ET
EVERY = 15 * 60
CAP = int(5.5 * 3600)
LATE_TIP = (22, 30)     # assumed last tip when a slate has no usable times


def _tips(day):
    """Tip-off datetimes (ET) of the NBA games on `day`'s slate, or None when
    there's no slate; schedule-only days get one assumed late tip."""
    path = os.path.join(ROOT, "data", "nba", f"{day.isoformat()}.json")
    tips = []
    if os.path.exists(path):
        try:
            games = json.load(open(path)).get("games") or []
        except (OSError, ValueError):
            games = []
        for g in games:
            if isinstance(g.get("awayScore"), (int, float)):
                continue  # final: nothing to check
            m = re.match(r"\s*(\d{1,2}):(\d{2})\s*([AP]M)", str(g.get("time") or ""), re.I)
            if m:
                h = int(m.group(1)) % 12 + (12 if m.group(3).upper() == "PM" else 0)
                tips.append(datetime(day.year, day.month, day.day, h, int(m.group(2)), tzinfo=ET))
            else:
                tips.append(datetime(day.year, day.month, day.day, *LATE_TIP, tzinfo=ET))
        if games:
            return tips
    try:
        sched = json.load(open(os.path.join(ROOT, "data", "raw", "schedule", "nba.json")))["dates"]
    except (OSError, ValueError, KeyError):
        sched = {}
    if sched.get(day.isoformat()):
        return [datetime(day.year, day.month, day.day, *LATE_TIP, tzinfo=ET)]
    return tips or None


def decide(now):
    today = now.date()
    start = datetime(today.year, today.month, today.day, *START, tzinfo=ET)
    left = [t for t in (_tips(today) or []) if t > now - timedelta(minutes=5)]
    if left:
        if now >= start:
            return EVERY, f"{len(left)} NBA game(s) today not started yet; next check in 15 minutes."
        return min(int((start - now).total_seconds()), CAP), "NBA games today; waiting for 3:30 PM ET."
    for ahead in (1, 2):
        day = today + timedelta(days=ahead)
        if _tips(day):
            target = datetime(day.year, day.month, day.day, *START, tzinfo=ET)
            return min(int((target - now).total_seconds()), CAP), f"Next NBA games {day}; waiting toward 3:30 PM ET."
    return None, "No NBA games today or in the next two days: the chain stops (a scoring run restarts it)."


def main():
    now = datetime.now(ET)
    when = [a for a in sys.argv[1:] if not a.startswith("--")]
    if when:  # for testing: an ET time, e.g. 2026-11-30T18:05
        now = datetime.fromisoformat(when[0]).replace(tzinfo=ET)
    wait, why = decide(now)
    print(f"{now:%Y-%m-%d %H:%M} ET: {why} wait={wait if wait is not None else 'none'}")
    out = os.environ.get("GITHUB_OUTPUT")
    window = wait == EVERY  # inside the 15-minute evening window
    if out:
        with open(out, "a") as f:
            f.write(f"wait={wait if wait is not None else 'none'}\nwindow={'true' if window else 'false'}\n")
    if "--window" in sys.argv:
        print("WINDOW" if window else "OUTSIDE")


if __name__ == "__main__":
    main()
