"""The "steady ball control" check for the NFL storyline of the same name
(scripts/nfl_storylines.py, key `steady_control`; the user's call, 2026-12-13).

The spot: a team that had the ball for 56.3%+ of the regulation game clock in its last
game (the top fifth) and had it evenly through the game -- the spread of its share across
the twelve 5-minute windows (standard deviation of the window shares) 0.214 or less (the
bottom fifth). Fade it.

Backtest (nflverse drives, regular seasons 2010-2025 without 2020, next game within two
weeks, closing spreads; scratchpad topstudy/): 195-137 for the fade (58.7%, p=0.002),
2010-15 88-68, 2016-25 107-69, 12 of 15 seasons positive. It climbs with the share (55%+
55.8%, 58%+ 57.7%, 62%+ 61.7%, 64%+ 63.2%) and needs the "evenly": top-fifth possession
that came in bursts was 49.0%. Won or lost last, home or road, favorite or underdog 57-64%;
weeks 9+ 62.4%, weeks 1-8 53.6%. Found in a search of possession facts x situations (pairs
passed 7 vs 2.7 by chance), so the record is optimistic.

Live data: the team's last finished game this season from data/raw/schedule/nfl.json and
its time of possession by window from data/raw/nfl_possession.json
(archive_nfl_possession.py), else ESPN's summary.
"""
import json
import math
import os

from lib import store

MIN_SHARE = 0.563
MAX_STD = 0.214
BACKTEST = (195, 137)  # for the fade, 2010-2025 without 2020
RAW = os.path.join(store.REPO_ROOT, "data", "raw")
_CACHE = {}


def _cached(name):
    if name not in _CACHE:
        try:
            with open(os.path.join(RAW, name), encoding="utf-8") as f:
                _CACHE[name] = json.load(f)
        except (OSError, ValueError):
            _CACHE[name] = {}
    return _CACHE[name]


def _same(a, b):
    from score_slate import _same_team
    return a == b or _same_team(a, b)


def last_game(team, date_str):
    """(date, event id, "a"|"h", its points, opp points, opp) of the team's last finished
    game before date_str this season, else None."""
    best = None
    for d, rows in sorted(((_cached("schedule/nfl.json").get("dates") or {}).items())):
        if d >= date_str:
            continue
        for r in rows:
            if len(r) < 7 or r[5] is None or r[6] is None:
                continue
            if _same(r[0], team):
                best = (d, str(r[4]), "a", r[5], r[6], r[1])
            elif _same(r[1], team):
                best = (d, str(r[4]), "h", r[6], r[5], r[0])
    return best


_LIVE = {}


def possession(session, eid):
    """{"a": [...], "h": [...]} seconds of possession per window for a finished game."""
    e = _cached("nfl_possession.json").get(eid)
    if e is None and session is not None:
        if eid not in _LIVE:
            try:
                import archive_nfl_possession  # noqa: E402  (only when the saved copy lacks the game)
                r = archive_nfl_possession.fetch(session, eid)
                _LIVE[eid] = r if isinstance(r, dict) else None
            except Exception:  # noqa: BLE001
                _LIVE[eid] = None
        e = _LIVE[eid]
    return e if isinstance(e, dict) and e.get("a") and e.get("h") else None


def profile(p, side):
    """(share of the regulation clock with the ball, std of the 12 window shares)."""
    me, them = p[side][:12], p["h" if side == "a" else "a"][:12]
    if len(me) < 12 or len(them) < 12:
        return None
    tot = sum(me) + sum(them)
    if not tot:
        return None
    w = [m / max(m + t, 1) for m, t in zip(me, them)]
    mu = sum(w) / 12
    return sum(me) / tot, math.sqrt(sum((x - mu) ** 2 for x in w) / 12)


def check(session, date_str, team):
    """{share, std, fact} when the team's last game fits the spot, else None (also when
    something it needs is unknown)."""
    lg = last_game(team, date_str)
    if not lg:
        return None
    d, eid, side, pf, pa, opp = lg
    p = possession(session, eid)
    pr = p and profile(p, side)
    if not pr:
        return None
    share, std = pr
    if share < MIN_SHARE or std > MAX_STD:
        return None
    me = sum(p[side][:12])
    res = "won" if pf > pa else "lost" if pf < pa else "tied"
    fact = (f"had the ball {100 * share:.0f}% of regulation in its last game ({d[5:]}, {res} {pf:g}-{pa:g} vs {opp}; "
            f"{me // 60:g}:{int(me % 60):02d}), evenly through the game (window spread {std:.2f})")
    return {"share": share, "std": std, "fact": fact}
