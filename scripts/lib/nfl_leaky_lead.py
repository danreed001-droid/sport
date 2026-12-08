"""The "leaky D behind a big lead" check, shared by NFL Stats rule 12
(scripts/nfl_stats_signals.py) and the NFL storyline of the same name
(scripts/nfl_storylines.py, key `leaky_lead`).

The spot (2026-12-08, the user's ask after Eagles @ Cowboys 11-26: Dallas led
28-10 at the half while Philadelphia gained 170 yards at 7.1 a play, then
missed by 20.5 at Seattle): the ROAD team led by 10+ at the half of its last
game while its defense allowed 150+ yards at 6+ a play in that half, and tonight's home
team has the better record. Fade the road team.

Backtest (nflverse play-by-play and closing spreads, regular seasons, 2020
left out; first-half yards a play on run and pass plays, no two-point tries):
found on 2016-2025, 7-4 for the fade; the seasons it was never looked at,
2010-2015, 5-6 -- so 12-10 (54.5%) on 2010-2025, a coin flip on a tiny sample.
Every venue vs a better team was 24-19 on 2016-2025 but 7-11 on 2010-2015, and
at home vs a better team 20-22 all in; a road team vs a better-record team
covers 50.8% in general. Added at the user's call, on trial.

Live data: scores by quarter from data/raw/schedule/nfl.json (records from its
finals), first-half yards and plays allowed from data/raw/team_box/nfl.json
(archive_team_box.py: the opponent's quarter yards and scrimmage plays, no
penalties, kneels or spikes), else ESPN's play-by-play.
"""
import json
import os

from lib import store

MIN_LEAD = 10
MIN_YPP = 6.0
MIN_YARDS = 150  # 2026-12-08, the user's call: a big half, not a few long plays (no road case had fewer)
RAW = os.path.join(store.REPO_ROOT, "data", "raw")
BACKTEST = (12, 10)  # for the fade, 2010-2025 without 2020


def _load(name):
    try:
        with open(os.path.join(RAW, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


_CACHE = {}


def _cached(name):
    if name not in _CACHE:
        _CACHE[name] = _load(name)
    return _CACHE[name]


def _same(a, b):
    from score_slate import _same_team
    return a == b or _same_team(a, b)


def team_games(team, date_str):
    """The team's finished games before date_str (this season's schedule
    archive): [(date, event id, its points, opp points, opp, its periods,
    opp periods)]."""
    out = []
    for d, rows in sorted(((_cached("schedule/nfl.json").get("dates") or {}).items())):
        if d >= date_str:
            continue
        for r in rows:
            if len(r) < 7 or r[5] is None or r[6] is None:
                continue
            per = (r[7], r[8]) if len(r) >= 9 else ([], [])
            if _same(r[1], team):
                out.append((d, str(r[4]), r[6], r[5], r[0], per[1] or [], per[0] or []))
            elif _same(r[0], team):
                out.append((d, str(r[4]), r[5], r[6], r[1], per[0] or [], per[1] or []))
    return out


def record(games):
    """(win %, "W-L[-T]") from team_games rows, ties half a win."""
    w = sum(1 for g in games if g[2] > g[3])
    l_ = sum(1 for g in games if g[2] < g[3])
    t = len(games) - w - l_
    return (w + t / 2) / len(games) if games else None, f"{w}-{l_}" + (f"-{t}" if t else "")


_PBP = {}


def first_half_allowed(session, eid, opp):
    """(yards, plays) `opp`'s offense had in the first half of a finished game,
    or None when unknown."""
    if str(eid).startswith("manual") or not eid:
        return None
    row = _cached("team_box/nfl.json").get(str(eid))
    if row is None and session is not None:
        if eid not in _PBP:
            try:
                import archive_team_box  # noqa: E402  (only when the saved copy lacks the game)
                d = session.get(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={eid}", timeout=20).json()
                _PBP[eid] = archive_team_box.parse(d, "nfl") or {}
            except Exception:  # noqa: BLE001
                _PBP[eid] = {}
        row = _PBP[eid]
    if not isinstance(row, dict):
        return None
    v = next((x for k, x in row.items() if _same(k, opp)), None)
    if not v or len(v) < 5 or not isinstance(v[4], list) or len(v[4]) < 3:
        return None
    return v[2][0] + v[2][1], v[4][2][0] + v[4][2][1]


def check(session, date_str, g):
    """The spot on one slate game: {team (the road team, faded), opp, lead,
    yards, plays, fact} when it fires, else None (also when something it needs
    is unknown)."""
    road, home = g.get("away"), g.get("home")
    if not road or not home:
        return None
    # Neutral sites (London, Germany...) were left out of the backtest.
    neutral = (_cached("neutral_sites.json").get("nfl") or {})
    tonight = [r for r in (_cached("schedule/nfl.json").get("dates") or {}).get(date_str) or []
               if len(r) >= 5 and {_same(r[0], road) or _same(r[1], road), _same(r[0], home) or _same(r[1], home)} == {True}]
    if g.get("neutral") or any(str(r[4]) in neutral for r in tonight):
        return None
    mine, theirs = team_games(road, date_str), team_games(home, date_str)
    if not mine or not theirs:
        return None
    d, eid, pf, pa, opp, mq, oq = mine[-1]
    if len(mq) < 2 or len(oq) < 2 or None in mq[:2] + oq[:2]:
        return None
    lead = sum(mq[:2]) - sum(oq[:2])
    if lead < MIN_LEAD:
        return None
    (mp, mrec), (tp, trec) = record(mine), record(theirs)
    if not tp > mp:
        return None
    fh = first_half_allowed(session, eid, opp)
    if not fh or not fh[1] or fh[0] < MIN_YARDS or fh[0] / fh[1] < MIN_YPP:
        return None
    fact = (f"{road} led {opp} by {lead:g} at the half last game ({d[5:]}, final {pf:g}-{pa:g}) but allowed {fh[0]:g} "
            f"yards on {fh[1]} plays ({fh[0] / fh[1]:.1f} a play) in that half, and now plays at {home} "
            f"({trec}, a better record than its {mrec}).")
    return {"team": road, "opp": home, "lead": lead, "yards": fh[0], "plays": fh[1], "fact": fact}
