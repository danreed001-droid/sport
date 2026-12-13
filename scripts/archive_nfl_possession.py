#!/usr/bin/env python3
"""Time of possession by 5 minutes of game clock for finished NFL and CFB games (the user's
ask, 2026-12-13: the soccer possession chart, for NFL, then CFB).

`archive_nfl_possession.py [nfl] [cfb]` (both when none is named). CFB: only games on our CFB
slates (data/cfb/<date>.json, matched to the schedule by team names as build_site.py does), and
college overtime has no game clock, so its column holds no time, only the scores ("OT", "2OT").

From each game's ESPN summary: every drive's team, start (quarter and clock) and time
elapsed, spread over twelve 5-minute windows of the game clock (Q1 15:00-10:00 ... Q4
5:00-0:00) plus one overtime column; the drives add up to the box score's time of
possession (2026-12-07 Cowboys @ Seahawks: 28:36 / 31:24 both ways). Scoring plays
(touchdowns, field goals, safeties) are marked at the window they came in.

Writes data/raw/nfl_possession.json: {event id: {"a": [seconds x 12 or 13], "h": [...],
"t": [away abbr, home abbr], "c": [away color, away alt, home color, home alt],
"g": [[window, "a"|"h", "Q1 13:32", text, type abbr, label], ...]}} or null when ESPN has
no drives (looked at once). ESPN's away / home. Every finished game in
data/raw/schedule/nfl.json this season, at most MAX_FETCH a run. The same windowing is
nflDriveBins in site/index.html (live games). Run in the scoring workflow after
archive_schedule.py.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import espn, store  # noqa: E402
from lib.dates import today_et_str  # noqa: E402

SPORTS = {"nfl": "football/nfl", "cfb": "football/college-football"}
URL = "https://site.api.espn.com/apis/site/v2/sports/{}/summary?event={}"
SEASON_START = "2026-08-01"
MAX_FETCH = int(os.environ.get("NFL_POSS_MAX", "150"))


def sched_path(sport):
    return os.path.join(store.REPO_ROOT, "data", "raw", "schedule", f"{sport}.json")


def out_path(sport):
    return os.path.join(store.REPO_ROOT, "data", "raw", f"{sport}_possession.json")


SCHED, OUT = sched_path("nfl"), out_path("nfl")


def mmss(v):
    try:
        m, s = str(v).split(":")
        return int(m) * 60 + int(s)
    except (ValueError, AttributeError):
        return None


def game_sec(period, left):
    """Seconds of game clock gone at a quarter's clock reading (OT periods 10 minutes)."""
    if period <= 4:
        return (period - 1) * 900 + 900 - left
    return 3600 + (period - 5) * 600 + 600 - left


def win(t):
    return 12 if t >= 3600 else max(0, int(t // 300))


def drive_bins(drives, ids):
    """{"a": [...], "h": [...]} seconds of possession per window from ESPN drives."""
    bins = {"a": [0] * 13, "h": [0] * 13}
    for d in drives:
        side = ids.get(str((d.get("team") or {}).get("id")))
        st = d.get("start") or {}
        p = ((st.get("period") or {}).get("number")) or 0
        left = mmss(((st.get("clock") or {}).get("displayValue")))
        dur = mmss(((d.get("timeElapsed") or {}).get("displayValue")))
        if not side or not p or left is None or not dur:
            continue
        # a drive can't run past the half or the end of regulation (drives do carry from Q1 into
        # Q2 and Q3 into Q4; ESPN's elapsed time is sometimes a few seconds long, which spilled
        # regulation time into the overtime column)
        t = game_sec(p, left)
        end = min(t + dur, 1800 if p <= 2 else 3600 if p <= 4 else 3600 + (p - 4) * 600)
        while t < end:
            w = win(t)
            nxt = min(end, 3600 if w >= 11 and t < 3600 else (w + 1) * 300 if w < 12 else end)
            if nxt <= t:
                nxt = end
            bins[side][w] += nxt - t
            t = nxt
    return bins


def scores(summary, ids):
    out, last = [], {"a": 0, "h": 0}
    for sp in summary.get("scoringPlays") or []:
        side = ids.get(str((sp.get("team") or {}).get("id")))
        p = ((sp.get("period") or {}).get("number")) or 0
        c = (sp.get("clock") or {})
        left = c.get("value")
        if left is None:
            left = mmss(c.get("displayValue"))
        if not side or not p or left is None:
            continue
        a, h = sp.get("awayScore"), sp.get("homeScore")
        pts = None
        if isinstance(a, (int, float)) and isinstance(h, (int, float)):
            pts = (a - last["a"]) if side == "a" else (h - last["h"])
            last = {"a": a, "h": h}
        ab = ((sp.get("type") or {}).get("abbreviation")) or ""
        # ESPN sometimes types a touchdown REC / RUSH / nothing: 6-8 points is a TD, 3 a FG
        lab = ab if ab in ("TD", "FG", "SF") else ("TD" if pts in (6, 7, 8) else "FG" if pts == 3
                                                    else str(int(pts)) if pts else ab or "pts")
        out.append([win(max(0, game_sec(p, float(left)) - 0.5)), side,
                    f"Q{p}" if p <= 4 else "OT" if p == 5 else f"{p - 4}OT", sp.get("text") or "", ab, lab,
                    c.get("displayValue") or ""])
    return out


def fetch(session, eid, sport="nfl"):
    s = session.get(URL.format(SPORTS[sport], eid), timeout=25).json()
    comp = ((s.get("header") or {}).get("competitions") or [{}])[0]
    if not ((comp.get("status") or {}).get("type") or {}).get("completed"):
        return "not final"
    sides = {c.get("homeAway"): (c.get("team") or {}) for c in comp.get("competitors") or []}
    ta, th = sides.get("away") or {}, sides.get("home") or {}
    ids = {str(ta.get("id")): "a", str(th.get("id")): "h"}
    drives = ((s.get("drives") or {}).get("previous")) or []
    if not drives:
        return None
    b = drive_bins(drives, ids)
    g = scores(s, ids)
    n = 13 if b["a"][12] or b["h"][12] or any(x[0] >= 12 for x in g) else 12
    for x in g:   # clock text after the quarter: "Q1 13:32"
        x[2] = (x[2] + " " + x.pop(6)).strip()
    return {"a": b["a"][:n], "h": b["h"][:n], "t": [ta.get("abbreviation"), th.get("abbreviation")],
            "c": [ta.get("color"), ta.get("alternateColor"), th.get("color"), th.get("alternateColor")],
            "g": g}


def slate_events(sport, dates):
    """ESPN event ids of the games on our slates for the sport this season (CFB: the slate's names
    matched to the schedule, either way round, a day either side)."""
    import glob
    from datetime import date, timedelta
    from build_site import _name_fit
    out = set()
    for f in sorted(glob.glob(os.path.join(store.REPO_ROOT, "data", sport, "*.json"))):
        d = os.path.basename(f)[:-5]
        if d < SEASON_START:
            continue
        try:
            with open(f, encoding="utf-8") as fh:
                games = json.load(fh).get("games") or []
        except (OSError, ValueError):
            continue
        for g in games:
            away, home = g.get("away"), g.get("home")
            if not away or not home:
                continue
            best, fit = None, 0
            for k in (0, -1, 1):
                for r in dates.get((date.fromisoformat(d) + timedelta(days=k)).isoformat(), []):
                    for a_, h_ in ((r[0], r[1]), (r[1], r[0])):
                        fa, fh_ = _name_fit(a_, away), _name_fit(h_, home)
                        if fa and fh_ and fa + fh_ > fit:
                            best, fit = str(r[4]), fa + fh_
            if best:
                out.add(best)
    return out


def _yesterday(d):
    from datetime import date, timedelta
    return (date.fromisoformat(d) - timedelta(days=1)).isoformat()


def run(sport):
    try:
        with open(sched_path(sport), encoding="utf-8") as f:
            dates = json.load(f).get("dates") or {}
    except (OSError, ValueError):
        print(f"no {sport.upper()} schedule saved")
        return
    try:
        with open(out_path(sport), encoding="utf-8") as f:
            have = json.load(f)
    except (OSError, ValueError):
        have = {}
    # Games dated today or earlier, finished or not by the saved schedule: its scores are only
    # refreshed every few hours, and fetch() skips a game ESPN doesn't call final yet (looked at
    # again next run), so a finished game's chart shows up within the hour.
    today = today_et_str()
    only = slate_events(sport, dates) if sport != "nfl" else None
    todo = [str(r[4]) for d in sorted(dates, reverse=True) if SEASON_START <= d <= today for r in dates[d]
            if len(r) > 4 and str(r[4]) not in have and (r[5] is not None or d >= _yesterday(today))
            and (only is None or str(r[4]) in only)]
    session = espn.make_session()
    got = 0
    for eid in todo[:MAX_FETCH]:
        try:
            r = fetch(session, eid, sport)
        except Exception as exc:  # noqa: BLE001
            print(f"{eid}: {exc.__class__.__name__}")
            continue
        if r == "not final":
            continue
        have[eid] = r
        got += 1
    with open(out_path(sport), "w", encoding="utf-8") as f:
        json.dump(have, f, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
        f.write("\n")
    print(f"{sport.upper()} possession: {got} fetched, {max(0, len(todo) - got)} still to fetch, "
          f"{sum(1 for v in have.values() if v)} of {len(have)} saved with drives")


def main():
    for sport in [a for a in sys.argv[1:] if a in SPORTS] or list(SPORTS):
        run(sport)


if __name__ == "__main__":
    main()
