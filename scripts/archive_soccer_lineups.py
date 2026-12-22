#!/usr/bin/env python3
"""Matchday squads for finished soccer matches of clubs on our slates, for the card's played /
missed strips (the user's ask, 2026-12-22: "can it be done for soccer?"). ESPN has no soccer
injury report, but its match summary lists each club's squad: who started, who came on (and
when) and who stayed on the bench.

Matches: the event ids in data/raw/team_box/soccer.json (archive_team_box.py: every finished
match of a club that has been on our slates), newest first, at most MAX_FETCH a run.
Writes data/raw/soccer_lineups.json:
  {"names": {athlete id: [name, position]},
   "games": {event id: {ESPN team name: [[athlete id, minutes, started 1/0], ...]} or null}}
minutes: 90 for a starter who stayed on, the substitution minute for one taken off, 90 minus it
for one who came on (at least 1; extra time isn't counted), 0 = on the bench and not used. A
player who isn't in a club's list wasn't in its squad. null = ESPN has no lineup (looked at once).
Run in the scoring workflow after archive_team_box.py.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import espn, store  # noqa: E402

SRC = os.path.join(store.REPO_ROOT, "data", "raw", "team_box", "soccer.json")
OUT = os.path.join(store.REPO_ROOT, "data", "raw", "soccer_lineups.json")
URL = "https://site.api.espn.com/apis/site/v2/sports/soccer/all/summary?event={}"
MAX_FETCH = int(os.environ.get("SOCCER_LINEUPS_MAX", "250"))


def _minute(play):
    m = re.match(r"\s*(\d+)", str(((play or {}).get("clock") or {}).get("displayValue") or ""))
    return min(90, int(m.group(1))) if m else None


def squads(summary, names):
    """{team name: [[athlete id, minutes, started]]} from a summary's rosters, else None."""
    out = {}
    for t in summary.get("rosters") or []:
        team = (t.get("team") or {}).get("displayName")
        rows = []
        for p in t.get("roster") or []:
            a = p.get("athlete") or {}
            pid = str(a.get("id") or "")
            if not pid:
                continue
            subs = [_minute(x) for x in p.get("plays") or [] if x.get("substitution")]
            subs = [x for x in subs if x is not None]
            start = 1 if p.get("starter") else 0
            if start:
                mins = (subs[-1] if subs else 90) if p.get("subbedOut") else 90
            elif p.get("subbedIn"):
                on = subs[0] if subs else 75
                off = subs[-1] if (p.get("subbedOut") and len(subs) > 1) else 90
                mins = max(1, off - on)
            else:
                mins = 0
            pos = (p.get("position") or {}).get("abbreviation") or ""
            if pos == "SUB":
                pos = (a.get("position") or {}).get("abbreviation") or ""
            old = names.get(pid)
            names[pid] = [a.get("displayName") or (old or [""])[0], pos or (old or ["", ""])[1]]
            rows.append([pid, max(0, mins), start])
        if team and sum(1 for r in rows if r[2]) >= 7:
            out[team] = rows
    return out or None


def main():
    try:
        with open(SRC, encoding="utf-8") as f:
            ids = list(json.load(f))
    except (OSError, ValueError):
        print("soccer lineups: no team box file")
        return
    data = {"names": {}, "games": {}}
    try:
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        pass
    names, games = data.setdefault("names", {}), data.setdefault("games", {})
    todo = sorted((e for e in ids if e not in games), key=lambda e: -int(e) if e.isdigit() else 0)
    if not todo:
        print("soccer lineups: nothing new")
        return
    session, done = espn.make_session(), 0
    for eid in todo[:MAX_FETCH]:
        try:
            summary = session.get(URL.format(eid), timeout=25).json()
        except Exception as e:  # noqa: BLE001
            print(f"soccer lineups: {eid} failed: {e}")
            continue
        games[eid] = squads(summary, names)
        done += 1
        if done % 100 == 0:
            with open(OUT, "w", encoding="utf-8") as f:
                json.dump(data, f, separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(data, f, separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    print(f"soccer lineups: {done} matches read, {len(todo) - done} still to do, {len(games)} saved")


if __name__ == "__main__":
    main()
