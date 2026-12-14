"""The "Won on field goals" check for the NFL storyline of the same name
(scripts/nfl_storylines.py, key `fg_win`; the user's call, 2026-12-14, after the 2025
Falcons won 22-6 at Minnesota with 1 touchdown on 5 red-zone trips, then lost 30-0 at
Carolina as 5.5-point favorites).

The spot: a team that WON its last game with 3+ trips inside the opponent's 20 and
touchdowns on a third or fewer of them. Fade it.

Backtest (nflverse play-by-play, regular seasons 2010-2025 without 2020, next game in the
same season at the closing spread; scratchpad rzluck/): 344-270 for the fade (56.0%,
p=0.003), 2010-17 207-162, 2018-25 137-108, 10 of 15 seasons positive. TD rate 25% or less
55.5%, 40% or less 54.2%, half or less 51.9%; 5+ trips 76-49; weeks 9+ 176-124, weeks 1-8
168-146; next game home / away / favored / underdog all 55.6-56.5%; the turnover battle and
yards gained don't change it. After a LOSS the same red zone is 357-357. The cut (a third)
was chosen from a grid of 12; a shuffle gives a cell that strong 2% of the time, so the
record is optimistic.

Live data: the team's last finished game this season from data/raw/schedule/nfl.json
(lib/nfl_steady_control.last_game) and ESPN's box score "Red Zone (Made-Att)"
(`redZoneAttempts`; it matched the play-by-play's trips and touchdowns on 50 of 50
team-games in 2025), saved to data/raw/nfl_redzone.json ({event id: {"a": [TD, trips],
"h": [...]}} or null when ESPN has no figure) so each game is read once.
"""
import json
import os

from lib import nfl_steady_control, store

MIN_TRIPS = 3
BACKTEST = (344, 270)  # for the fade, 2010-2025 without 2020
PATH = os.path.join(store.REPO_ROOT, "data", "raw", "nfl_redzone.json")
URL = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={}"
_DATA = None
_DIRTY = [False]


def _load():
    global _DATA
    if _DATA is None:
        try:
            with open(PATH, encoding="utf-8") as f:
                _DATA = json.load(f)
        except (OSError, ValueError):
            _DATA = {}
    return _DATA


def save():
    """Write data/raw/nfl_redzone.json when this run read new games."""
    if _DIRTY[0]:
        with open(PATH, "w", encoding="utf-8") as f:
            json.dump(_load(), f, separators=(",", ":"), sort_keys=True)
            f.write("\n")
        _DIRTY[0] = False


def red_zone(session, eid):
    """{"a": [TD, trips], "h": [TD, trips]} for a finished game, else None."""
    data = _load()
    if eid in data:
        return data[eid]
    if session is None:
        return None
    try:
        s = session.get(URL.format(eid), timeout=25).json()
    except Exception:  # noqa: BLE001
        return None
    comp = ((s.get("header") or {}).get("competitions") or [{}])[0]
    if not ((comp.get("status") or {}).get("type") or {}).get("completed"):
        return None
    out = {}
    for t in (s.get("boxscore") or {}).get("teams") or []:
        v = next((x.get("displayValue") for x in t.get("statistics") or [] if x.get("name") == "redZoneAttempts"), None)
        try:
            made, att = (int(p) for p in str(v).split("-"))
        except (TypeError, ValueError):
            continue
        if t.get("homeAway") in ("home", "away"):
            out[t["homeAway"][0]] = [made, att]
    data[eid] = out if len(out) == 2 else None
    _DIRTY[0] = True
    return data[eid]


def check(session, date_str, team):
    """{td, trips, fact} when the team won its last game with 3+ red-zone trips and TDs on a
    third or fewer of them, else None (also when something it needs is unknown)."""
    lg = nfl_steady_control.last_game(team, date_str)
    if not lg:
        return None
    d, eid, side, pf, pa, opp = lg
    if not pf > pa:
        return None
    rz = red_zone(session, eid)
    if not rz or side not in rz:
        return None
    td, trips = rz[side]
    if trips < MIN_TRIPS or 3 * td > trips:
        return None
    fact = (f"won its last game {pf:g}-{pa:g} vs {opp} ({d[5:]}) with {td} touchdown{'' if td == 1 else 's'} "
            f"on {trips} red-zone trips")
    return {"td": td, "trips": trips, "fact": fact}
