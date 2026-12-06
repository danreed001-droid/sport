"""The "lucky favorite" check, shared by NFL Stats rule 11
(scripts/nfl_stats_signals.py) and the NFL storyline of the same name
(scripts/nfl_storylines.py).

The spot (2026-12-06, the user's ask after their Browns +10 pick vs the
Bengals): a home underdog of 3+ points; the road favorite won at least 2 of
its last 3 regular-season games while gaining fewer yards than the opponent in
those wins; and the home team has none of its important players out. An
important player is the team's QB1, RB1, WR1 or TE1 by usage over its last 4
games (pass attempts, carries, targets) or its starting left tackle on the
depth chart, listed Out or Doubtful.

Backtest (nflverse play-by-play, injury reports, snap counts and depth charts,
regular seasons 2016-2025 without 2020, closing spreads): the home dog covered
19-9 (67.9%); 2016-19 9-6, 2021-25 10-3; by spread 3-4.5 11-5, 5-6.5 3-4, 7+
5-1; it won 11 of the 28 outright. Found after trying many versions (outgained
by margins, all 3 games outgained, the favorite's own injuries -- which added
nothing: the market moves the line for them), so it's optimistic. A road dog
against the same favorites covered only 21-32, and a home dog getting under 3
went 1-8: home field may be doing the work.

Live data: the favorite's games and scores from data/raw/schedule/nfl.json,
yards from data/raw/team_box/nfl.json (archive_team_box.py) else ESPN's box
score; usage from data/raw/nfl_player_box.json; injuries from the game's
`injuries` field (scripts/starter_out.py; known once `starterOut.checked` is
set); the left tackle from ESPN's depth chart, remembered for 16 days in
data/raw/nfl_left_tackles.json so a tackle the chart has already replaced
still counts (the backtest read the previous two weeks' charts).
"""
import json
import os
from datetime import date, timedelta

from lib import store
from lib.dates import today_et_str

MIN_DOG = 3
OUT = {"out", "doubtful", "injured reserve", "suspension", "suspended"}
USAGE_GAMES = 4
LT_DAYS = 16
RAW = os.path.join(store.REPO_ROOT, "data", "raw")
LT_FILE = os.path.join(RAW, "nfl_left_tackles.json")
BACKTEST = (19, 9)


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


def last_games(team, date_str, n=3):
    """The team's last n finished games before date_str from the schedule
    archive: [(date, event id, its points, opponent's points, opponent)]."""
    out = []
    for d, rows in sorted(((_cached("schedule/nfl.json").get("dates") or {}).items())):
        if d >= date_str:
            continue
        for r in rows:
            if len(r) < 7 or r[5] is None or r[6] is None:
                continue
            if _same(r[1], team):
                out.append((d, str(r[4]), r[6], r[5], r[0]))
            elif _same(r[0], team):
                out.append((d, str(r[4]), r[5], r[6], r[1]))
    return out[-n:]


_BOX = {}


def net_yards(session, eid, team):
    """The team's total yards minus the opponent's in one game, or None."""
    box = _cached("team_box/nfl.json").get(eid) or {}
    row = next((v for k, v in box.items() if _same(k, team)), None)
    other = next((v for k, v in box.items() if not _same(k, team)), None)
    if row and other and row[0] is not None and other[0] is not None:
        return row[0] - other[0]  # [total yards, turnovers, ...] per team
    if session is None:
        return None
    if eid not in _BOX:
        try:
            d = session.get(f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/summary?event={eid}", timeout=20).json()
            yds = {}
            for t in (d.get("boxscore") or {}).get("teams") or []:
                st = {x.get("name"): x.get("displayValue") for x in t.get("statistics") or []}
                yds[t["team"]["displayName"]] = float(st["totalYards"])
            _BOX[eid] = yds if len(yds) == 2 else None
        except Exception:  # noqa: BLE001
            _BOX[eid] = None
    yds = _BOX[eid]
    if not yds:
        return None
    mine = next((v for k, v in yds.items() if _same(k, team)), None)
    theirs = next((v for k, v in yds.items() if not _same(k, team)), None)
    return None if mine is None or theirs is None else mine - theirs


def important_players(team, date_str):
    """{athlete id: label} for the team's QB1, RB1, WR1 and TE1 by usage over
    its last USAGE_GAMES games in the player box archive."""
    games = [g for g in _cached("nfl_player_box.json").values()
             if g.get("date", "") < date_str and any(_same(k, team) for k in (g.get("players") or {}))]
    games.sort(key=lambda g: g["date"])
    use = {}
    for g in games[-USAGE_GAMES:]:
        rows = next(v for k, v in g["players"].items() if _same(k, team))
        for r in rows:
            pid, name, pos = str(r[0]), r[1], r[2]
            for lab, ok, idx in (("QB1", pos == "QB", 4), ("RB1", pos in ("RB", "FB"), 8),
                                 ("WR1", pos == "WR", 14), ("TE1", pos == "TE", 14)):
                if ok and len(r) > idx and r[idx]:
                    u = use.setdefault(lab, {})
                    u[pid] = (name, u.get(pid, (name, 0))[1] + r[idx])
    return {max(u, key=lambda p: u[p][1]): (lab, u[max(u, key=lambda p: u[p][1])][0]) for lab, u in use.items()}


_TEAM_IDS = {}


def team_id(session, team):
    if not _TEAM_IDS and session is not None:
        try:
            d = session.get("https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams", timeout=20).json()
            for t in d["sports"][0]["leagues"][0]["teams"]:
                _TEAM_IDS[t["team"]["displayName"]] = t["team"]["id"]
        except Exception:  # noqa: BLE001
            pass
    return next((v for k, v in _TEAM_IDS.items() if _same(k, team)), None)


def left_tackles(session, team, date_str):
    """Athlete ids listed first at LT on ESPN's depth chart today or in the
    LT_DAYS days before date_str (remembered in data/raw/nfl_left_tackles.json;
    only today's runs add to it)."""
    saved = _load("nfl_left_tackles.json")
    key = next((k for k in saved if _same(k, team)), team)
    seen = saved.get(key, {})
    tid = team_id(session, team) if date_str == today_et_str() else None
    if tid:
        try:
            year = int(date_str[:4]) if date_str[5:7] >= "03" else int(date_str[:4]) - 1
            d = session.get(f"https://sports.core.api.espn.com/v2/sports/football/leagues/nfl/seasons/{year}/teams/{tid}/depthcharts",
                            timeout=20).json()
            for item in d.get("items") or []:
                lt = (item.get("positions") or {}).get("lt")
                first = next((a for a in (lt or {}).get("athletes") or [] if a.get("rank") == 1), None)
                if first:
                    pid = first["athlete"]["$ref"].split("/athletes/")[1].split("?")[0]
                    if seen.get(date_str) != pid:
                        seen[date_str] = pid
                        saved[key] = {k: v for k, v in seen.items() if k >= (date.fromisoformat(date_str) - timedelta(days=60)).isoformat()}
                        with open(LT_FILE, "w", encoding="utf-8") as f:
                            json.dump(saved, f, indent=1, sort_keys=True)
                    break
        except Exception:  # noqa: BLE001
            pass
    lo = (date.fromisoformat(date_str) - timedelta(days=LT_DAYS)).isoformat()
    return {pid for d, pid in seen.items() if lo <= d <= date_str}


def check(session, date_str, g):
    """The spot on one slate game: {fav, dog, wins: [(date, opp, score, net
    yards)], last3: "W-L", fact} when it fires, else None. None also when
    something it needs is unknown (no spread, injuries not checked yet, yards
    missing)."""
    hs = g.get("homeSpread")
    try:
        hs = float(str(hs).replace("+", ""))
    except (TypeError, ValueError):
        return None
    if hs < MIN_DOG:
        return None
    fav, dog = g["away"], g["home"]
    games = last_games(fav, date_str)
    if len(games) < 3:
        return None
    wins, w = [], 0
    for d, eid, pf, pa, opp in games:
        if pf > pa:
            w += 1
            net = net_yards(session, eid, fav)
            if net is None:
                return None
            if net < 0:
                wins.append((d, opp, f"{pf:g}-{pa:g}", net))
    if len(wins) < 2:
        return None
    checked = (g.get("starterOut") or {}).get("checked") or g.get("injuries")
    if not checked:
        return None
    hurt = {pid for pid, s in ((g.get("injuries") or {}).get("home") or {}).items() if s in OUT}
    imp = important_players(dog, date_str)
    out_imp = [f"{imp[p][1]} ({imp[p][0]})" for p in hurt if p in imp]
    out_imp += ["their starting left tackle" for p in hurt & left_tackles(session, dog, date_str) if p not in imp]
    if out_imp:
        return None
    won = "; ".join(f"{d[5:]} vs {opp} {sc}, outgained by {-net:g} yds" for d, opp, sc, net in wins)
    fact = (f"{fav} won {w} of its last 3 but was outgained in {len(wins)} of those wins ({won}), and is a "
            f"{hs:g}-point road favorite; {dog} has no starting QB, top RB/WR/TE or left tackle out.")
    return {"fav": fav, "dog": dog, "wins": wins, "last3": f"{w}-{3 - w}", "fact": fact}
