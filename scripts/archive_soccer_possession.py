#!/usr/bin/env python3
"""Possession by 5 minutes for finished soccer matches on our slates (the user's ask,
2026-12-13: the live card's stacked 100% chart, kept for finished games).

ESPN gives possession only for a whole match, so each 5-minute window's share of the two
teams' passes stands in for it (Milan-Napoli 12-13: passes 55/45, ESPN's possession 57/43).
For each slate match (data/soccer/<date>.json, this season) that has finished and isn't
saved yet: its ESPN event id from data/raw/schedule/soccer.json (teams matched by name, that
date or a day either side), the summary (team colors, abbreviations, goals and red cards
from keyEvents) and every play from ESPN's core API (passes by team and clock).

Writes data/raw/soccer_possession.json: {event id: {"a": [20 away passes], "h": [20 home
passes], "t": [away abbr, home abbr], "c": [away color, away alt, home color, home alt],
"g": [[window, "a"|"h", minute, player, "g"|"pen"|"og"|"r"], ...], "n": [away name, home
name]}} or null when ESPN has no play-by-play (looked at once). Windows: 0-40 by 5, 45+,
45-85 by 5, 90+ (extra time left out), the same as socBin in site/index.html. ESPN's
"away" / "home"; the page swaps them when the slate lists the match the other way round.
At most MAX_FETCH matches a run. Run in the scoring workflow after archive_schedule.py.
"""
import glob
import json
import os
import re
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import espn, store  # noqa: E402
from build_site import _name_fit, _sched_rows  # noqa: E402
from lib.dates import today_et_str  # noqa: E402

OUT = os.path.join(store.REPO_ROOT, "data", "raw", "soccer_possession.json")
SUMMARY = "https://site.api.espn.com/apis/site/v2/sports/soccer/all/summary?event={}"
PLAYS = ("https://sports.core.api.espn.com/v2/sports/soccer/leagues/all/events/{0}"
         "/competitions/{0}/plays?limit=1000&page={1}")
SEASON_START = "2026-07-01"
MAX_FETCH = int(os.environ.get("SOCCER_POSS_MAX", "120"))


def win_of(period, sec):
    """5-minute window of a play (period 1 / 2, clock seconds from the match start)."""
    m = sec / 60
    if period == 1:
        return int(m // 5) if m < 45 else 9
    if period == 2:
        return 10 if m < 45 else 10 + int((m - 45) // 5) if m < 90 else 19
    return -1


def detail_win(ev):
    dv = ((ev.get("clock") or {}).get("displayValue")) or ""
    v = float((ev.get("clock") or {}).get("value") or 0)
    if dv.startswith("45'+"):
        return 9
    if dv.startswith("90'+"):
        return 19
    return int(v // 300) if v < 2700 else 10 + int((v - 2700) // 300) if v < 5400 else 19


def slate_matches():
    """[(date, away, home)] for every slate match this season."""
    out = []
    for f in sorted(glob.glob(os.path.join(store.REPO_ROOT, "data", "soccer", "*.json"))):
        d = os.path.basename(f)[:-5]
        if d < SEASON_START:
            continue
        try:
            with open(f, encoding="utf-8") as fh:
                games = json.load(fh).get("games") or []
        except (OSError, ValueError):
            continue
        out += [(d, g.get("away"), g.get("home")) for g in games if g.get("away") and g.get("home")]
    return out


def event_of(rows_by_date, d, away, home):
    """(event id, finished) of the schedule match that fits the slate's teams, else None."""
    d0 = date.fromisoformat(d)
    best, fit = None, 0
    for k in (0, -1, 1):
        for r in rows_by_date.get((d0 + timedelta(days=k)).isoformat(), []):
            for a_, h_ in ((r[0], r[1]), (r[1], r[0])):
                fa, fh = _name_fit(a_, away), _name_fit(h_, home)
                if fa and fh and fa + fh > fit:
                    best, fit = (str(r[4]), len(r) > 6 and r[5] is not None), fa + fh
    return best


def fetch(session, eid):
    s = session.get(SUMMARY.format(eid), timeout=25).json()
    comp = ((s.get("header") or {}).get("competitions") or [{}])[0]
    if not ((comp.get("status") or {}).get("type") or {}).get("completed"):
        return "not final"
    sides = {c.get("homeAway"): (c.get("team") or {}) for c in comp.get("competitors") or []}
    ta, th = sides.get("away") or {}, sides.get("home") or {}
    ids = {str(ta.get("id")): "a", str(th.get("id")): "h"}
    bins = {"a": [0] * 20, "h": [0] * 20}
    page, n = 1, 0
    while True:
        d = session.get(PLAYS.format(eid, page), timeout=30).json()
        for p in d.get("items") or []:
            if ((p.get("type") or {}).get("type")) != "pass":
                continue
            m = re.search(r"/teams/(\d+)", ((p.get("team") or {}).get("$ref")) or "")
            side = m and ids.get(m.group(1))
            w = win_of(((p.get("period") or {}).get("number")) or 0, float((p.get("clock") or {}).get("value") or 0))
            if side and w >= 0:
                bins[side][w] += 1
                n += 1
        if page >= (d.get("pageCount") or 1):
            break
        page += 1
    if not n:
        return None
    goals = []
    for ev in s.get("keyEvents") or []:
        red = bool(ev.get("redCard")) or "red card" in ((ev.get("type") or {}).get("text") or "").lower()
        if ev.get("shootout") or not (ev.get("scoringPlay") or red):
            continue
        side = ids.get(str((ev.get("team") or {}).get("id")))
        if not side:
            continue
        who = ((ev.get("participants") or [{}])[0].get("athlete") or {})
        tt = ((ev.get("type") or {}).get("text") or "").lower()
        kind = ("r" if red else "og" if ev.get("ownGoal") or "own goal" in tt
                else "pen" if ev.get("penaltyKick") or "penalty" in tt else "g")
        goals.append([detail_win(ev), side, ((ev.get("clock") or {}).get("displayValue")) or "",
                      who.get("shortName") or who.get("displayName") or "", kind])
    return {"a": bins["a"], "h": bins["h"], "t": [ta.get("abbreviation"), th.get("abbreviation")],
            "n": [ta.get("displayName"), th.get("displayName")],
            "c": [ta.get("color"), ta.get("alternateColor"), th.get("color"), th.get("alternateColor")],
            "g": goals}


def main():
    try:
        with open(OUT, encoding="utf-8") as f:
            have = json.load(f)
    except (OSError, ValueError):
        have = {}
    rows_by_date = dict(_sched_rows("soccer"))
    todo, seen = [], set()
    today = today_et_str()
    recent = (date.fromisoformat(today) - timedelta(days=1)).isoformat()
    for d, a, h in sorted(slate_matches(), reverse=True):
        hit = event_of(rows_by_date, d, a, h)
        # finished by the saved schedule, or played today / yesterday (its scores are refreshed
        # only every few hours; fetch() skips a match ESPN doesn't call final yet)
        if hit and (hit[1] or d >= recent) and d <= today and hit[0] not in have and hit[0] not in seen:
            seen.add(hit[0])
            todo.append(hit[0])
    session = espn.make_session()
    got = 0
    for eid in todo[:MAX_FETCH]:
        try:
            r = fetch(session, eid)
        except Exception as exc:  # noqa: BLE001
            print(f"{eid}: {exc.__class__.__name__}")
            continue
        if r == "not final":
            continue
        have[eid] = r
        got += 1
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(have, f, separators=(",", ":"), sort_keys=True, ensure_ascii=False)
        f.write("\n")
    print(f"soccer possession: {got} fetched, {max(0, len(todo) - got)} still to fetch, "
          f"{sum(1 for v in have.values() if v)} of {len(have)} saved with play-by-play")


if __name__ == "__main__":
    main()
