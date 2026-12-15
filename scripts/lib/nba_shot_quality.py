"""Season shot quality from NBA.com's closest-defender splits (NBA Stats rule 73).

data/raw/nba_contested/<season>.json (scripts/archive_nba_contested.py) holds each
team's FGM/FGA/3PM/3PA per game day by how close the nearest defender was (vt 0-2 ft,
t 2-4, o 4-6, wo 6+). A shot's expected points = the league's % for its range and
type (2 or 3) this season, up to the day before tonight; a team-game's xpps =
expected points / FGA (games under 50 FGA skipped, a few have almost no tracking).
Offense xpps = its own shots, defense = its opponent's shots that night.

Each team's season figure is the average over its games this season before tonight
(5+ games with data, 8+ played), ranked among the league: offense high = better looks,
defense low = better (allows worse looks). Rule 73 (2026-12-15): back a FAVORED team
whose offense is bottom 5 when the opponent's defense is bottom 5 (both teams 10+
games). The replay is in scratchpad contested/ (CLAUDE.md has the record).
"""
import json
import os
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIR = os.path.join(ROOT, "data", "raw", "nba_contested")
R = ("vt", "t", "o", "wo")
MIN_FGA = 50
MIN_DATA_GAMES = 5
MIN_RANKED_GP = 8
MIN_GP = 10
BOTTOM = 5
MIN_TEAMS = 28

_files = {}
_cache = {}


def season_of(date_str):
    d = date.fromisoformat(date_str)
    y = d.year if d.month >= 8 else d.year - 1
    return f"{y}-{str(y + 1)[2:]}"


def _load(season):
    if season not in _files:
        fn = os.path.join(DIR, f"{season}.json")
        _files[season] = json.load(open(fn)).get("dates", {}) if os.path.exists(fn) else None
    return _files[season]


def _xpps(v, lp):
    exp = fga = 0
    for k in R:
        m, a, m3, a3 = v.get(k) or (0, 0, 0, 0)
        p2, p3 = lp[k]
        exp += 2 * (a - a3) * p2 + 3 * a3 * p3
        fga += a
    return exp / fga if fga >= MIN_FGA else None


def table(by_team, date_str, season0, same=None):
    """{team: {"off", "dfn", "gp", "n_off", "n_dfn", "off_rank", "dfn_rank"}, "_n": teams ranked}
    from games before date_str, or None when the archive is missing or behind
    (the last night with 3+ games before tonight isn't saved)."""
    key = (date_str, season0)
    if key in _cache:
        return _cache[key]
    data = _load(season_of(date_str))
    out = None
    if data:
        # The archive must have the last night with 3+ games (Cup semifinal and final
        # nights aren't regular season on NBA.com, so they're saved empty).
        per_day = {}
        for gs in by_team.values():
            for g in gs:
                if season0 <= g["date"] < date_str:
                    per_day[g["date"]] = per_day.get(g["date"], 0) + 1
        last_day = max((d for d, k in per_day.items() if k >= 6), default=None)  # 2 rows a game
        if last_day and data.get(last_day):
            same = same or (lambda a, b: a == b)

            def row(day, team):
                teams = data.get(day) or {}
                if team in teams:
                    return teams[team]
                return next((v for k, v in teams.items() if same(team, k)), None)

            days = [d for d, t in data.items() if t and season0 <= d < date_str]
            tot = {k: [0, 0, 0, 0] for k in R}  # 2PM, 2PA, 3PM, 3PA
            for d in days:
                for v in data[d].values():
                    for k in R:
                        m, a, m3, a3 = v.get(k) or (0, 0, 0, 0)
                        L = tot[k]
                        L[0] += m - m3; L[1] += a - a3; L[2] += m3; L[3] += a3
            lp = {k: (L[0] / L[1] if L[1] else 0, L[2] / L[3] if L[3] else 0) for k, L in tot.items()}
            out = {}
            for team, games in by_team.items():
                prior = [g for g in games if season0 <= g["date"] < date_str]
                offs, dfns = [], []
                for g in prior:
                    mine, theirs = row(g["date"], team), row(g["date"], g["opp"])
                    x = _xpps(mine, lp) if mine else None
                    y = _xpps(theirs, lp) if theirs else None
                    if x is not None:
                        offs.append(x)
                    if y is not None:
                        dfns.append(y)
                out[team] = {"gp": len(prior), "n_off": len(offs), "n_dfn": len(dfns),
                             "off": sum(offs) / len(offs) if len(offs) >= MIN_DATA_GAMES else None,
                             "dfn": sum(dfns) / len(dfns) if len(dfns) >= MIN_DATA_GAMES else None}
            ranked = [t for t, v in out.items() if v["gp"] >= MIN_RANKED_GP and v["off"] is not None and v["dfn"] is not None]
            for i, t in enumerate(sorted(ranked, key=lambda t: -out[t]["off"])):
                out[t]["off_rank"] = i + 1
            for i, t in enumerate(sorted(ranked, key=lambda t: out[t]["dfn"])):
                out[t]["dfn_rank"] = i + 1
            out["_n"] = len(ranked)
            out["_lg"] = (sum(out[t]["off"] for t in ranked) / len(ranked)) if ranked else None
    _cache[key] = out
    return out


def check(tab, team, opp, my_spread):
    """The rule-73 facts when `team` (favored at my_spread) has a bottom-5 offense
    and `opp` a bottom-5 defense, else None."""
    if not tab or my_spread is None or my_spread >= 0:
        return None
    n = tab.get("_n") or 0
    me, op = tab.get(team), tab.get(opp)
    if n < MIN_TEAMS or not me or not op or me["gp"] < MIN_GP or op["gp"] < MIN_GP:
        return None
    ro, rd = me.get("off_rank"), op.get("dfn_rank")
    if ro is None or rd is None or ro <= n - BOTTOM or rd <= n - BOTTOM:
        return None
    return {"off": me["off"], "off_rank": ro, "dfn": op["dfn"], "dfn_rank": rd, "n": n, "lg": tab["_lg"]}


def fact(team, opp, f, my_spread):
    return (f"{_pos(team)} offense gets {_worst(f['n'] + 1 - f['off_rank'])} looks of {f['n']} teams this season "
            f"({f['off']:.3f} expected points a shot by defender distance, league {f['lg']:.3f}), and {_pos(opp)} defense "
            f"allows {_worst(f['n'] + 1 - f['dfn_rank'])} ({f['dfn']:.3f}); {team} is favored by {-my_spread:g}")


def _worst(k):
    return "the worst" if k == 1 else f"the {k}{'th' if 10 <= k % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(k % 10, 'th')}-worst"


def _pos(name):
    return name + ("'" if name.endswith("s") else "'s")
