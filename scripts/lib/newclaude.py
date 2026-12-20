"""New Claude picks (data/newclaude/<date>.json) and your bets on them.

`pick_key` names one of the model's picks the same way on the page, in the
picks issue and at intake. `user_bet` turns that pick into YOUR bet: "with" it
(the same side) or "against" it (the other team at the opposite spread, or the
other side of the total / prop), at the line and price you typed or, left
blank, the model's line (against: -110). The bet has the pick's own shape, so
scripts/grade_newclaude.py grades both with one function.
"""
import json
import os
import re

from lib import store

WAYS = ("with", "against")


def _n(s):
    return re.sub(r"[^a-z0-9]+", "", str(s or "").lower())


def pick_key(p):
    teams = "~".join(sorted([_n(p.get("away")), _n(p.get("home"))]))
    kind = p.get("kind")
    who = _n(p.get("team")) if kind == "spread" else (f"{_n(p.get('player'))}:{p.get('stat')}" if kind == "prop" else "total")
    return f"{p.get('league')}|{kind}|{teams}|{who}"


def load_day(date_str):
    path = os.path.join(store.REPO_ROOT, "data", "newclaude", f"{date_str}.json")
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _half(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and float(v * 2).is_integer()


def user_bet(pick, way, line=None, odds=None):
    """Your bet on that pick, or (None, why not)."""
    kind = pick.get("kind")
    if way not in WAYS or kind not in ("spread", "total", "prop") or not _half(pick.get("line")):
        return None, "not a bet that can be taken"
    bet = {k: pick.get(k) for k in ("league", "kind", "away", "home", "time", "eventId") if pick.get(k) is not None}
    bet.update({"way": way, "ncLine": pick.get("line"), "ncOdds": pick.get("odds")})
    if kind == "spread":
        nc_home = _n(pick.get("team")) == _n(pick.get("home"))
        if not nc_home and _n(pick.get("team")) != _n(pick.get("away")):
            return None, "can't tell which team the pick is on"
        bet["team"] = pick.get("team") if way == "with" else (pick.get("away") if nc_home else pick.get("home"))
        default = pick["line"] if way == "with" else -pick["line"]
        ok = lambda v: _half(v) and abs(v) <= 60          # noqa: E731
    else:
        other = {"over": "under", "under": "over"}
        if pick.get("side") not in other:
            return None, "the pick has no over / under"
        bet["side"] = pick["side"] if way == "with" else other[pick["side"]]
        if kind == "prop":
            bet.update({"player": pick.get("player"), "playerTeam": pick.get("playerTeam"), "stat": pick.get("stat")})
        default = pick["line"]
        ok = lambda v: _half(v) and 0 < v < 1000          # noqa: E731
    if line is None:
        line = default
    if not ok(line):
        return None, "the line must be in half points"
    bet["line"] = line
    if isinstance(odds, (int, float)) and not isinstance(odds, bool) and (odds <= -100 or odds >= 100) and abs(odds) <= 5000:
        bet["odds"] = odds
    elif way == "with" and line == pick["line"] and isinstance(pick.get("odds"), (int, float)):
        bet["odds"] = pick["odds"]
    else:
        bet["odds"] = None
    return bet, None
