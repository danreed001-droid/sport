#!/usr/bin/env python3
"""Grade the New Claude model's picks (data/newclaude/<date>.json).

New Claude is a stand-alone research model for the NBA and men's / women's
college basketball (docs/models/new_claude.md): each day it writes 0-3 NBA and
0-3 college bets -- spreads, totals and player props -- with the line and price
it found. It never grades itself. This script does, from ESPN: it finds each
pick's game on the day's scoreboard (saved as `eventId`), and once the game is
final stores `awayScore` / `homeScore`, `result` ("W" / "L" / "P"; "void" for a
prop when the player didn't play), `profit` ($100 at the stored price, -110
when none) and for a prop `actual`. Your own bets with or against its picks
(`ncBets` in data/mypicks/<date>.json, same shape) are graded the same way; the
site applies your stake. Graded picks aren't fetched again. Games
don't need to be on our slates (women's college never is). Run each scoring
run.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import espn, props  # noqa: E402
from lib.picks import payout  # noqa: E402
from score_slate import _same_team  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "newclaude")
MYPICKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "mypicks")
API = "https://site.api.espn.com/apis/site/v2/sports/basketball/"
LEAGUES = {"nba": ("nba", ""), "ncaam": ("mens-college-basketball", "&groups=50"),
           "ncaaw": ("womens-college-basketball", "&groups=50")}


def find_event(session, boards, league, date_str, away, home):
    """(ESPN event id, listed the other way round?) for that game on that Eastern
    date (or the day after: ESPN files late tips under the UTC date), else (None, False)."""
    slug, extra = LEAGUES[league]
    day = datetime.date.fromisoformat(date_str)
    for d in (day, day + datetime.timedelta(days=1)):
        key = (league, d)
        if key not in boards:
            r = session.get(f"{API}{slug}/scoreboard?dates={d:%Y%m%d}&limit=500{extra}", timeout=25)
            boards[key] = r.json().get("events") or []
        for ev in boards[key]:
            comp = (ev.get("competitions") or [{}])[0]
            names = {c.get("homeAway"): (c.get("team") or {}).get("displayName") for c in comp.get("competitors") or []}
            if _same_team(names.get("home"), home) and _same_team(names.get("away"), away):
                return str(ev["id"]), False
            # a neutral-site game may be listed the other way round
            if _same_team(names.get("home"), away) and _same_team(names.get("away"), home):
                return str(ev["id"]), True
    return None, False


def final_summary(session, league, eid):
    """(summary, away score, home score) once ESPN calls the game final, else None."""
    d = session.get(f"{API}{LEAGUES[league][0]}/summary?event={eid}", timeout=25).json()
    comp = ((d.get("header") or {}).get("competitions") or [{}])[0]
    if not ((comp.get("status") or {}).get("type") or {}).get("completed"):
        return None
    sc = {c.get("homeAway"): float(c.get("score")) for c in comp.get("competitors") or [] if c.get("score") not in (None, "")}
    if "home" not in sc or "away" not in sc:
        return None
    return d, sc["away"], sc["home"]


def settle(p, diff):
    """diff > 0 wins, < 0 loses, 0 pushes; $100 at the pick's price."""
    odds = p.get("odds") if isinstance(p.get("odds"), (int, float)) and p.get("odds") else -110
    p["result"] = "P" if diff == 0 else ("W" if diff > 0 else "L")
    p["profit"] = 0.0 if diff == 0 else round(payout(odds, diff > 0), 2)


def grade(p, summary, a, h):
    p["awayScore"], p["homeScore"] = a, h
    kind, line = p.get("kind"), p.get("line")
    if kind == "spread":
        mine = h - a if _same_team(p.get("team"), p.get("home")) else a - h
        settle(p, mine + line)
    elif kind == "total":
        settle(p, (a + h - line) * (1 if p.get("side") == "over" else -1))
    elif kind == "prop":
        box = props.flatten_box(summary)
        want = props.norm(p.get("player"))
        hit = [r for r in box.values() if props.norm(r.get("_name")) == want]
        act = props.stat_value(hit[0], "nba", p.get("stat")) if len(hit) == 1 else None
        if act is None:
            p.update(result="void", profit=0.0, actual=None)
        else:
            p["actual"] = act
            settle(p, (act - line) * (1 if p.get("side") == "over" else -1))


def grade_list(session, boards, name, date_str, picks):
    """Grade the ungraded entries of one list (the model's picks, or your bets on
    them: same shape). True when anything was written."""
    changed = False
    for p in picks:
        if p.get("result") or p.get("league") not in LEAGUES or not isinstance(p.get("line"), (int, float)):
            continue
        if p.get("withdrawn"):   # taken back by the later run before the game started: not a pick
            continue
        try:
            if not p.get("eventId"):
                eid, swapped = find_event(session, boards, p["league"], date_str, p.get("away"), p.get("home"))
                if swapped:   # keep ESPN's away / home so the scores line up
                    p["away"], p["home"] = p.get("home"), p.get("away")
                if not eid:
                    print(f"{name}: no ESPN game for {p.get('away')} @ {p.get('home')} ({p['league']})")
                    continue
                p["eventId"], changed = eid, True
            got = final_summary(session, p["league"], p["eventId"])
        except Exception as exc:  # noqa: BLE001
            print(f"{name}: ESPN unreachable ({exc.__class__.__name__}); try next run")
            continue
        if not got:
            continue
        grade(p, *got)
        p["gradedAt"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        changed = True
        print(f"{name}: {p.get('kind')} {p.get('team') or p.get('player') or p.get('side')} {line_text(p)} -> {p['result']}")
    return changed


def grade_dir(session, boards, root, pick_lists):
    if not os.path.isdir(root):
        return
    for name in sorted(os.listdir(root)):
        if not name.endswith(".json"):
            continue
        path = os.path.join(root, name)
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        picks = pick_lists(doc)
        if picks and grade_list(session, boards, name, doc.get("date") or name[:-5], picks):
            with open(path, "w", encoding="utf-8") as f:
                json.dump(doc, f, indent=2, ensure_ascii=False)
                f.write("\n")


def main():
    session, boards = espn.make_session(), {}
    grade_dir(session, boards, ROOT, lambda doc: doc.get("picks") or [])
    # your bets with / against its picks (data/mypicks/<date>.json `ncBets`, the user's ask 2026-12-20)
    grade_dir(session, boards, MYPICKS, lambda doc: list((doc.get("ncBets") or {}).values()))


def line_text(p):
    return f"{p['line']:+g}" if p.get("kind") == "spread" else f"{p.get('side')} {p['line']:g}"


if __name__ == "__main__":
    main()
