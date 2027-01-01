#!/usr/bin/env python3
"""Builds the GitHub Pages pick sheet: copies site/index.html and writes
data.json with the latest slate, the season scoreboard for the Ledger, the
Second Opinion, the NFL/CFB-only Trend check and Blowout check, and your own
picks (data/mypicks/, each tagged with the models that agreed or disagreed),
and your picks on the latest slate, plus how your category grading has
held up (lib/grading_patterns.py, shown on site/grading.html).

Usage: python scripts/build_site.py [--out _site]
"""
import glob
import hashlib
import csv
import functools
import json
import re
import os
import shutil
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
from lib import grading_patterns, manual, sports, store  # noqa: E402
from lib.nba_stats_rules import RULE_BACKTEST, RULE_NAMES, STACKED_BACKTEST  # noqa: E402
from lib.nba_stats_rules import families as nba_families  # noqa: E402
from lib import nba_totals_rules, ncaab_stats_rules, nfl_stats_rules, storyline_buckets  # noqa: E402
from lib.results import build_results, lead_minutes, results_csv  # noqa: E402
from lib import props as props_lib
from lib import nba_dvp  # noqa: E402
from lib import pos_mix  # noqa: E402
from lib import nfl_dvp  # noqa: E402
from lib import team_strength  # noqa: E402
from lib import game_notes  # noqa: E402
from lib import trend_patterns  # noqa: E402
from lib import blowout_signs  # noqa: E402
from lib.picks import game_id, grade, grade_total, grade_under, is_final, line_for, mine_view, ml_skip, side_of, stake, staked, stats_view, team_for  # noqa: E402

REPO = os.environ.get("GITHUB_REPOSITORY", "danreed001-droid/sport")
SLATE_FIELDS = [
    "away", "home", "time", "awayPitcher", "homePitcher", "statLines",
    "pick", "confidence", "skipped", "skipReason",
    "altPick", "altConfidence", "altCategoryTally", "altReasons",
    "altTrendCheck", "altBlowoutCheck", "altTrendFavors", "altBlowoutFavors",
    "statsFavors", "statsCheck", "statsRules", "nflStatsFavors", "nflStatsCheck", "nflStatsRules",
    "ncaabStatsFavors", "ncaabStatsCheck", "ncaabStatsRules",
    "competition", "awayMoneyline", "homeMoneyline", "drawMoneyline", "awaySpread", "homeSpread", "awaySpreadOdds", "homeSpreadOdds",
    "awayScore", "homeScore", "manualFields",
    "totalsLine", "totalsFavors", "totalsCheck", "totalsRules", "statsWatch", "statsLine", "totalsWatch",
    "gameTotal", "gameTotalOverOdds", "gameTotalUnderOdds", "storylines", "starterOut", "lineMove", "liveLine", "injuries", "probables",
]





# How a game's storylines did by the size of their weighted net lean (the
# card's tally), this season's finished games; lib/storyline_buckets.py has
# the backtest per sport, and the page shows both and the two together.
def storyline_strength(all_docs):
    out = {}
    for sport in ("nba", "nfl", "cfb", "ncaab", "mlb", "soccer"):
        rec = {b: [0, 0, 0] for b in storyline_buckets.BUCKETS}
        for _, doc in all_docs.get(sport, []):
            for g in doc.get("games", []):
                if not g.get("storylines") or not is_final(doc, g):
                    continue
                net = storyline_buckets.net_toward_home(g)
                if net == 0:
                    continue
                margin = g["homeScore"] - g["awayScore"]
                if sport in ("mlb", "soccer"):
                    res = margin
                else:
                    hs = g.get("statsSpread") if sport == "nba" and isinstance(g.get("statsSpread"), (int, float)) else g.get("homeSpread")
                    if not isinstance(hs, (int, float)):
                        continue
                    res = margin + hs
                b = storyline_buckets.bucket(net)
                if res == 0:
                    rec[b][1 if sport == "soccer" else 2] += 1  # soccer: a draw means the leaned team didn't win
                else:
                    rec[b][0 if (res > 0) == (net > 0) else 1] += 1
        if any(sum(v) for v in rec.values()):
            out[sport] = rec
    return out



# ATS trend on the game cards: each slate team's last N graded games (football
# 7, basketball 14) from the sport's slate files -- the cover margin (margin +
# the team's spread; NBA at statsSpread when it has one) per game. College
# slates don't hold every game a team plays, so those trends also read the lines file.
TREND_GAMES = {"nfl": 7, "cfb": 7, "nba": 14, "ncaab": 14, "mlb": 14, "soccer": 7}
# Sports whose trend games may have no spread (MLB's run line is on about half
# the slate games; soccer has none): those games still give a win margin.
NO_LINE_OK = ("mlb", "soccer")


def _team_key(name):
    n = (name or "").lower().replace("la clippers", "los angeles clippers").replace("la lakers", "los angeles lakers")
    return " ".join(n.split())


_LINES = {}
# Regular-season starts for head_to_head (the schedule archive has preseason
# games). Not imported from archive_schedule.py: the Pages build has no curl_cffi.
H2H_START = {"nba": "2026-10-20", "nfl": "2026-09-09", "mlb": "2026-03-25", "cfb": "2026-08-20",
             "ncaab": "2026-11-01", "soccer": "2026-08-01"}


def closing_total(sport, date_str, g):
    """A finished game's closing total: data/raw/<sport>_lines.csv (date +/- a
    day, teams by name), else the slate's own total fields."""
    if sport not in _LINES:
        by = {}
        path = os.path.join(store.REPO_ROOT, "data", "raw", f"{sport}_lines.csv")
        if os.path.exists(path):
            import csv as _csv
            from datetime import date as _date
            with open(path, encoding="utf-8") as f:
                for r in _csv.DictReader(f):
                    try:
                        t = float(r.get("total_close") or "")
                    except ValueError:
                        continue
                    by.setdefault(r["date"], []).append((_team_key(r["away"]), _team_key(r["home"]), t))
        _LINES[sport] = by
    from datetime import date as _date, timedelta as _td
    a, h = _team_key(g.get("away")), _team_key(g.get("home"))
    for off in (0, 1, -1):
        d = (_date.fromisoformat(date_str) + _td(days=off)).isoformat()
        for ra, rh, t in _LINES[sport].get(d, []):
            if (ra == a or ra in a or a in ra) and (rh == h or rh in h or h in rh):
                return t
    for k in ("totalsLine", "gameTotal", "total"):
        if isinstance(g.get(k), (int, float)):
            return g[k]
    return None


_LINE_ROWS = {}


def _line_rows(sport):
    """Every finished game in data/raw/<sport>_lines.csv (not only the ones on our
    slates): (date, away, home, away_score, home_score, home_spread, total)."""
    if sport not in _LINE_ROWS:
        rows = []
        path = os.path.join(store.REPO_ROOT, "data", "raw", f"{sport}_lines.csv")
        if os.path.exists(path):
            import csv as _csv
            with open(path, encoding="utf-8") as f:
                for r in _csv.DictReader(f):
                    def num(k):
                        try:
                            return float(r.get(k) or "")
                        except ValueError:
                            return None
                    a, h = num("away_score"), num("home_score")
                    if a is None or h is None:
                        continue
                    rows.append((r["date"], r["away"], r["home"], a, h, num("spread_close"), num("total_close")))
        _LINE_ROWS[sport] = rows
    return _LINE_ROWS[sport]


def _full_name(sport, name, slate_date):
    """A slate's short school name ("Duke") -> the lines file's full name ("Duke Blue
    Devils"), or None when it's missing or ambiguous (Miami / Miami (OH))."""
    n = _team_key(name)
    names = {}
    for d, a, h, *_ in _line_rows(sport):
        for t in (a, h):
            names.setdefault(_team_key(t), t)
    if n in names:
        return names[n]
    cands = {k: v for k, v in names.items() if k.startswith(n + " ")}
    return next(iter(cands.values())) if len(cands) == 1 else None


def _fill_from_lines(sport, wanted, hist, slate_date, totals):
    """College slates don't hold every game a team plays, so a team whose opponent
    wasn't on earlier slates had no trend line. Add its games from the lines file."""
    if sport not in ("cfb", "ncaab"):
        return
    rows = _line_rows(sport)
    for k, name in wanted.items():
        full = _full_name(sport, name, slate_date)
        if not full:
            continue
        have = {e[0] for e in hist[k]}
        for d, a, h, asc, hsc, hs, tot in rows:
            if (slate_date and d >= slate_date) or d in have or full not in (a, h):
                continue
            home = full == h
            opp = a if home else h
            if totals:
                if tot is None:
                    continue
                hist[k].append([d, opp, round(asc + hsc - tot, 1), tot, int(home)])
            else:
                if hs is None:
                    continue
                my_sp = hs if home else -hs
                m = (hsc - asc) if home else (asc - hsc)
                hist[k].append([d, opp, round(m + my_sp, 1), my_sp, int(home)])


def _fill_from_scores(sport, wanted, hist, slate_date):
    """Soccer slates hold only a few matches a team plays, so its other finished
    matches come from the scores archive (data/raw/master_soccer_scores.csv):
    win margin only, no line."""
    path = os.path.join(store.REPO_ROOT, "data", "raw", f"master_{sport}_scores.csv")
    try:
        with open(path, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
    except OSError:
        return
    for r in rows:
        d = r.get("Date") or ""
        if (slate_date and d >= slate_date) or r.get("Status") not in ("FT", "AET", "FT-Pens", "AGT", "Final"):
            continue
        try:
            a_sc, h_sc = float(r["Away_Score"]), float(r["Home_Score"])
        except (TypeError, ValueError, KeyError):
            continue
        for side, team, opp, m in (("home", r.get("Home_Team"), r.get("Away_Team"), h_sc - a_sc), ("away", r.get("Away_Team"), r.get("Home_Team"), a_sc - h_sc)):
            k = _team_key(team)
            if k in hist and d not in {e[0] for e in hist[k]}:
                hist[k].append([d, opp, None, None, int(side == "home"), None, round(m, 1)])


_QLINES = {}


def quarters(sport, date_str, g, side, totals):
    """The game's periods from data/raw/linescores/<sport>.json: the team's
    margin per quarter (half in NCAAB; overtime periods after), or with
    totals=True the points both teams scored per period. None if not saved."""
    if sport not in _QLINES:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "linescores", f"{sport}.json"), encoding="utf-8") as f:
                _QLINES[sport] = json.load(f)
        except (OSError, ValueError):
            _QLINES[sport] = {}
    ls = (_QLINES[sport].get(date_str) or {}).get(f"{g.get('away')}@{g.get('home')}")
    if not ls or len(ls[0]) != len(ls[1]):
        return None
    a, h = ls
    if totals:
        return [round(x + y) for x, y in zip(a, h)]
    return [round(y - x) if side == "home" else round(x - y) for x, y in zip(a, h)]


_RECS = {}


def record_at(sport, date_str, team):
    """The team's overall record going into its game on that date, from
    data/raw/records/<sport>.json (archive_linescores.py), or None."""
    if sport not in _RECS:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "records", f"{sport}.json"), encoding="utf-8") as f:
                _RECS[sport] = json.load(f)
        except (OSError, ValueError):
            _RECS[sport] = {}
    day = _RECS[sport].get(date_str) or {}
    if team in day:
        return day[team]
    from score_slate import _same_team
    hits = [v for k, v in day.items() if k != "_done" and _same_team(k, team)]
    return hits[0] if len(hits) == 1 else None


REG_PERIODS = {"nba": 4, "nfl": 4, "cfb": 4, "ncaab": 2, "mlb": 9}
_OT_SCHED = {}


def overtime_periods(sport, date_str, team, opp, periods=None):
    """How many extra periods a finished game went (the user's ask, 2026-12-21: mark
    overtime games on the trend bars): 0 = regulation, 1+ = overtimes (MLB: extra
    innings), None = not known. From the game's saved periods when the caller has
    them, else data/raw/schedule/<sport>.json (the date, then a day either side).
    Soccer has no saved periods."""
    reg = REG_PERIODS.get(sport)
    if not reg:
        return None
    if isinstance(periods, list) and periods:
        return max(0, len(periods) - reg)
    if sport not in _OT_SCHED:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "schedule", f"{sport}.json"), encoding="utf-8") as f:
                _OT_SCHED[sport] = json.load(f).get("dates") or {}
        except (OSError, ValueError):
            _OT_SCHED[sport] = {}
    from datetime import date as _date, timedelta as _td
    from score_slate import _same_team
    try:
        d0 = _date.fromisoformat(date_str)
    except (TypeError, ValueError):
        return None
    for off in (0, 1, -1):
        rows = _OT_SCHED[sport].get((d0 + _td(days=off)).isoformat()) or []
        for exact in (True, False):
            for r in rows:
                if len(r) < 9 or not isinstance(r[7], list) or not r[7]:
                    continue
                pair = (r[0], r[1])
                ok = (team in pair and opp in pair) if exact else (
                    (_same_team(r[0], team) and _same_team(r[1], opp)) or (_same_team(r[1], team) and _same_team(r[0], opp)))
                if ok:
                    return max(0, len(r[7]) - reg)
    return None


def ats_trends(all_docs, slate_date, slate_sports, totals=False):
    """totals=False: cover margin per game; True: points over (+) or under (-)
    the closing total."""
    out = {}
    for sport, n in TREND_GAMES.items():
        today = (slate_sports.get(sport) or {}).get("games") or []
        if not today:
            continue
        wanted = {_team_key(t): t for g in today for t in (g.get("away"), g.get("home")) if t}
        hist = {k: [] for k in wanted}
        for date_str, doc in all_docs.get(sport, []):
            if slate_date and date_str >= slate_date:
                continue
            for g in doc.get("games", []):
                if not is_final(doc, g):
                    continue
                sides = [s_ for s_ in ("home", "away") if _team_key(g.get(s_)) in hist]
                if not sides:
                    continue
                if totals:
                    tot = closing_total(sport, date_str, g)
                    if tot is None:
                        continue
                    over = g["homeScore"] + g["awayScore"] - tot
                    for side in sides:
                        hist[_team_key(g.get(side))].append([date_str, g.get("away" if side == "home" else "home"), round(over, 1), tot, _home_flag(sport, date_str, g, side),
                                                             quarters(sport, date_str, g, side, True)])
                    continue
                hs = g.get("statsSpread") if sport == "nba" and isinstance(g.get("statsSpread"), (int, float)) else g.get("homeSpread")
                margin = g["homeScore"] - g["awayScore"]
                if not isinstance(hs, (int, float)):
                    if sport in NO_LINE_OK:
                        for side in sides:
                            hist[_team_key(g.get(side))].append([date_str, g.get("away" if side == "home" else "home"), None, None,
                                                                 _home_flag(sport, date_str, g, side), None, round(margin if side == "home" else -margin, 1)])
                    continue
                for side in sides:
                    k = _team_key(g.get(side))
                    my_sp = hs if side == "home" else -hs
                    m = margin if side == "home" else -margin
                    hist[k].append([date_str, g.get("away" if side == "home" else "home"), round(m + my_sp, 1), my_sp, _home_flag(sport, date_str, g, side),
                                    quarters(sport, date_str, g, side, False)])
        _fill_from_lines(sport, wanted, hist, slate_date, totals)
        # (Soccer isn't filled from data/raw/master_soccer_scores.csv: ESPN's combined
        # feed has women's and youth sides under the same club names and no league
        # column, so only our slates' matches are used. `_fill_from_scores` is kept.)
        out[sport] = {}
        for k, v in hist.items():
            if not v:
                continue
            rows = sorted(v, key=lambda r: (r[0], str(r[1])))[-n:]
            # row[6]: the opponent's record going into the game; row[7]: the team's
            # final margin (also for games with no spread); row[8]: overtime periods
            # (0 = regulation, None = not known; `overtime_periods`)
            out[sport][wanted[k]] = [r[:5] + [r[5] if len(r) > 5 else None, record_at(sport, r[0], r[1]),
                                              round(r[2] - r[3], 1) if isinstance(r[2], (int, float)) and isinstance(r[3], (int, float))
                                              else (r[6] if len(r) > 6 else None),
                                              overtime_periods(sport, r[0], wanted[k], r[1], r[5] if len(r) > 5 else None)] for r in rows]
    return out

_SCHED = {}
NEXT_GAMES = 3


def _schedule(sport):
    """[(date, rows), ...] from data/raw/schedule/<sport>.json, read once."""
    if sport not in _SCHED:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "schedule", f"{sport}.json"), encoding="utf-8") as f:
                _SCHED[sport] = sorted((json.load(f).get("dates") or {}).items())
        except (OSError, ValueError):
            _SCHED[sport] = []
    return _SCHED[sport]


def next_games(slate_date, slate_sports):
    """{sport: {slate team: [[date, opponent, home (1/0), opponent's record], ...]}}:
    each slate team's next NEXT_GAMES games after the slate's date, from
    data/raw/schedule/<sport>.json (archive_schedule.py), for the trend bars.
    Soccer records are left off (ESPN's are per competition)."""
    from score_slate import _same_team
    out = {}
    for sport in TREND_GAMES:
        today = (slate_sports.get(sport) or {}).get("games") or []
        if not today or not slate_date:
            continue
        later = [(d, rows) for d, rows in _schedule(sport) if d > slate_date]
        res = {}
        full = {}
        for g in today:
            fa, fh = resolve_teams(sport, slate_date, g.get("away"), g.get("home"))
            full[g.get("away")], full[g.get("home")] = fa, fh
        for t in {t for g in today for t in (g.get("away"), g.get("home")) if t}:
            ft = full.get(t, t)
            nxt = []
            for d, rows in later:
                for r in rows:
                    me = 1 if r[1] == ft else 0 if r[0] == ft else None
                    if me is None:
                        continue
                    nxt.append([d, r[0] if me else r[1], 2 if str(r[4]) in (_neutral_map().get(sport) or {}) else me,
                                None if sport == "soccer" else (r[2] if me else r[3])])
                    break
                if len(nxt) >= NEXT_GAMES:
                    break
            if nxt:
                res[t] = nxt
        if res:
            out[sport] = res
    return out


def tonight_records(slate_date, slate_sports):
    """{sport: {slate team: its record going into its game on the slate's date}},
    so the trend bars can color tonight's opponent like every past one. From the
    same schedule files as next_games (soccer left off, as there)."""
    out = {}
    for sport in TREND_GAMES:
        games = (slate_sports.get(sport) or {}).get("games") or []
        if sport == "soccer" or not games or not slate_date:
            continue
        rows = dict(_schedule(sport)).get(slate_date) or []
        res = {}
        for g in games:
            fa, fh = resolve_teams(sport, slate_date, g.get("away"), g.get("home"))
            for row in rows:
                if {row[0], row[1]} == {fa, fh}:   # a neutral-site game may list them the other way round
                    recs = {row[0]: row[2], row[1]: row[3]}
                    for name, full in ((g.get("away"), fa), (g.get("home"), fh)):
                        if recs[full]:
                            res[name] = recs[full]
                    break
        if res:
            out[sport] = res
    return out


_SOC_ODDS = {}


def _soccer_odds():
    """{ESPN event id: [home, away, draw] closing moneylines} (archive_soccer_odds.py)."""
    if "x" not in _SOC_ODDS:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "soccer_odds.json"), encoding="utf-8") as f:
                _SOC_ODDS["x"] = json.load(f)
        except (OSError, ValueError):
            _SOC_ODDS["x"] = {}
    return _SOC_ODDS["x"]


def _ml_profit(ml, won):
    """Profit on $100 to win at American odds `ml` (a draw or loss costs the $100)."""
    if not won:
        return -100.0
    return ml if ml > 0 else 10000.0 / -ml


CANDLE_DAYS = None  # None = the whole current season; else only this many days back are rows (the sum still starts at the season)


def pd_candles(slate_date, slate_sports):
    """Point-differential candles (the user's ask, 2026-11-21, from a stock
    chart): {sport: {slate team: {"c0": running margin before the first row,
    "a0": running cover margin before it, "r": [[date, opponent, home (1/0),
    points for, points against, [margin per period] or None, team's closing
    spread or None (, soccer: the team's closing moneyline or None)], ...]}}}
    (row[8] net yards/turnovers..., row[9] the opponent's record, row[10]/[11] efficiency,
    row[12] football net passing / rushing, basketball net free throws / 3s made,
    row[13] basketball's four-factors split of the margin, `_four_factors`,
    row[14] basketball assists, `_assists`,
    row[15] basketball scoring by position group, lib/pos_mix.py: [[guards, wings, bigs points],
    [[top scorer, position, points] x3], the opponent's type that night by who played]; "mx" on each team and "_mx" hold the season's shares and types)
    -- soccer's "a0"/ATS view is the running profit from $100 on the team to win
    each match at its closing moneyline (data/raw/soccer_odds.json) -- every finished game this season (from H2H_START)
    before the slate's date, from data/raw/schedule/<sport>.json (periods saved
    there, else data/raw/linescores), closing spreads from data/raw/<sport>_lines.csv.
    With CANDLE_DAYS set, rows cover only that many days and c0/a0 carry the
    earlier games' sums."""
    from datetime import date as _date, timedelta as _td
    out = {}
    for sport in TREND_GAMES:
        today = (slate_sports.get(sport) or {}).get("games") or []
        if not today or not slate_date:
            continue
        start = H2H_START.get(sport, "")
        past = [(d, rows) for d, rows in _sched_rows(sport) if start <= d < slate_date]
        cut = (_date.fromisoformat(slate_date) - _td(days=CANDLE_DAYS)).isoformat() if CANDLE_DAYS else ""
        full = {}
        for g in today:
            fa, fh = resolve_teams(sport, slate_date, g.get("away"), g.get("home"))
            full[g.get("away")], full[g.get("home")] = fa, fh
        res = {}
        # league average a team-game of row[12]'s two stats, total and by period, this season
        # before the slate (the offense / defense panels' dashed line, 2026-12-10)
        if sport in ("nfl", "cfb", "nba", "ncaab"):
            n_, tot_, q_ = 0, [0.0, 0.0], None
            for d, day in past:
                for r in day:
                    if len(r) < 7 or r[5] is None:
                        continue
                    for me_, op_ in ((r[0], r[1]), (r[1], r[0])):
                        x_ = _split_stats(sport, str(r[4]), me_, op_)
                        if not x_:
                            continue
                        n_ += 1
                        tot_[0] += x_[4][0]
                        tot_[1] += x_[4][2]
                        if q_ is None:
                            q_ = [[0.0] * len(x_[5][0]), [0.0] * len(x_[5][2])]
                        for j_, v_ in enumerate(x_[5][0]):
                            q_[0][j_] += v_
                        for j_, v_ in enumerate(x_[5][2]):
                            q_[1][j_] += v_
            if sport in ("nba", "ncaab"):   # assists a team-game (row[14], 2026-12-11)
                an_, at_, aq_ = 0, 0.0, None
                for d, day in past:
                    for r in day:
                        if len(r) < 7 or r[5] is None:
                            continue
                        for me_, op_ in ((r[0], r[1]), (r[1], r[0])):
                            x_ = _assists(sport, str(r[4]), me_, op_)
                            if not x_:
                                continue
                            an_ += 1
                            at_ += x_[4][0]
                            if x_[5]:
                                if aq_ is None:
                                    aq_ = [0.0] * len(x_[5][0]) + [0]
                                if len(x_[5][0]) == len(aq_) - 1:
                                    for j_, v_ in enumerate(x_[5][0]):
                                        aq_[j_] += v_
                                    aq_[-1] += 1
                if an_:
                    res["_lga"] = {"n": an_, "a": round(at_ / an_, 2),
                                   "aq": [round(v / aq_[-1], 2) for v in aq_[:-1]] if aq_ and aq_[-1] else None}
            if n_:
                res["_lg"] = {"n": n_, "a": round(tot_[0] / n_, 2), "b": round(tot_[1] / n_, 2),
                              "aq": [round(v / n_, 2) for v in q_[0]], "bq": [round(v / n_, 2) for v in q_[1]]}
        # who carries the scoring: guards, wings or bigs (basketball, 2026-12-23)
        mix = pos_mix.build(sport, start, slate_date, {full.get(g.get(s_), g.get(s_)): (g.get("injuries") or {}).get(s_) or {}
                                                       for g in today for s_ in ("away", "home")}) if sport in ("nba", "ncaab") else None
        if mix:
            res["_mx"] = {"lg": mix["lg"], "t": {k: v["t"] for k, v in mix["teams"].items() if v["t"] is not None}
                          if sport == "nba" else {}}
        for t in {t for g in today for t in (g.get("away"), g.get("home")) if t}:
            ft = full.get(t, t)
            c0 = a0 = 0.0
            rows = []
            for d, day in past:
                for r in day:
                    me = 1 if r[1] == ft else 0 if r[0] == ft else None
                    if me is None or len(r) < 7 or r[5] is None or r[6] is None:
                        continue
                    pf, pa = (r[6], r[5]) if me else (r[5], r[6])
                    hs, _tot = _closing(sport, r[4])
                    sp = None if hs is None else (hs if me else -hs)
                    ml = None
                    if sport == "soccer":   # soccer has no spread: the closing moneyline stands in for ATS
                        o3 = _soccer_odds().get(str(r[4]))
                        ml = (o3[0] if me else o3[1]) if o3 else None
                    if d < cut:
                        c0 += pf - pa
                        if sp is not None:
                            a0 += pf - pa + sp
                        elif ml is not None:
                            a0 += _ml_profit(ml, pf > pa)
                        continue
                    if len(r) > 8 and r[7] and r[8]:
                        q = [round(y - x) if me else round(x - y) for x, y in zip(r[7], r[8])]
                    else:
                        q = quarters(sport, d, {"away": r[0], "home": r[1]}, "home" if me else "away", False)
                    # row[9]: the opponent's record going into the game (archive_schedule.py keeps
                    # ESPN's record with the result taken back off for a finished game)
                    rows.append([d, r[0] if me else r[1], 2 if str(r[4]) in (_neutral_map().get(sport) or {}) else me, pf, pa, q, sp,
                                 ml, _yards_turnovers(sport, str(r[4]), r[1] if me else r[0], r[0] if me else r[1]),
                                 r[2] if me else r[3],
                                 _succ_counts(sport, str(r[4]), r[1] if me else r[0], r[0] if me else r[1]),
                                 _succ_quarters(sport, str(r[4]), r[1] if me else r[0], r[0] if me else r[1],
                                                (r[8] if me else r[7]) if len(r) > 8 else None,
                                                (r[7] if me else r[8]) if len(r) > 8 else None),
                                 _split_stats(sport, str(r[4]), r[1] if me else r[0], r[0] if me else r[1]),
                                 _four_factors(sport, str(r[4]), r[1] if me else r[0], r[0] if me else r[1]),
                                 _assists(sport, str(r[4]), r[1] if me else r[0], r[0] if me else r[1])])
                    if mix:
                        g_ = mix["games"].get((str(r[4]), ft))
                        rows[-1].append(g_ and g_ + [mix["night"].get((str(r[4]), r[0] if me else r[1]))])
                        opp = mix["teams"].get(r[0] if me else r[1])
                        if opp and opp["t"] is not None:
                            res["_mx"]["t"][r[0] if me else r[1]] = opp["t"]
            if rows or c0:
                res[t] = {"c0": round(c0, 1), "a0": round(a0, 1), "r": rows}
                m_ = mix and mix["teams"].get(ft)
                if m_:
                    res[t]["mx"] = {k_: v_ for k_, v_ in m_.items() if k_ != "p"}
        if [k for k in res if k not in ("_lg", "_lga", "_mx")]:
            out[sport] = res
    return out


def _sched_rows(sport):
    if sport not in _SCHED:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "schedule", f"{sport}.json"), encoding="utf-8") as f:
                _SCHED[sport] = sorted((json.load(f).get("dates") or {}).items())
        except (OSError, ValueError):
            _SCHED[sport] = []
    return _SCHED[sport]


def season_record(sport, date_str, team):
    """A team's record this season going into date_str (finals in data/raw/schedule/<sport>.json from
    H2H_START, postseason included): "W-L", soccer "W-D-L" across every saved competition; None when
    it has no finished game yet."""
    start, w, d, l, n, known = H2H_START.get(sport, "0000"), 0, 0, 0, 0, False
    for day, rows in _sched_rows(sport):
        if day < start:
            continue
        if day >= date_str:
            known = known or any(team in (r[0], r[1]) for r in rows)
            continue
        for r in rows:
            known = known or team in (r[0], r[1])
            if len(r) < 7 or r[5] is None or r[6] is None or team not in (r[0], r[1]):
                continue
            mine, theirs = (r[5], r[6]) if r[0] == team else (r[6], r[5])
            n += 1
            if mine > theirs:
                w += 1
            elif mine < theirs:
                l += 1
            else:
                d += 1
    if not n:
        return ("0-0-0" if sport == "soccer" else "0-0") if known else None   # first game of its season
    return f"{w}-{d}-{l}" if sport == "soccer" else f"{w}-{l}" + (f"-{d}" if d else "")


def _loose_fit(full, short):
    """_name_fit, plus 0.5 when a 5+ letter word starts the same in both names ("Hamburg SV" /
    "Hamburger SV"): soccer clubs are spelled differently by our slates and ESPN."""
    f = _name_fit(full, short)
    if f:
        return f
    import re
    wa = [w for w in re.findall(r"[a-z]+", full.lower()) if len(w) >= 5]
    wb = [w for w in re.findall(r"[a-z]+", short.lower()) if len(w) >= 5]
    return 0.5 if any(x[:5] == y[:5] for x in wa for y in wb) else 0


def _record_names(sport, date_str, away, home):
    """ESPN's names for a slate game's two teams, for season_record: the schedule game that date (or a
    day either side) that fits both names best, either way round (a neutral-site title game can be
    listed the other way: 2026-12-05 Indiana @ UCLA, ESPN UCLA @ Indiana); else the slate's names."""
    from datetime import date as _date, timedelta as _td
    best, fit = (away, home), 0
    try:
        d0 = _date.fromisoformat(date_str)
    except (TypeError, ValueError):
        return best
    if not away or not home:
        return best
    days = {(d0 + _td(days=k)).isoformat() for k in (-1, 0, 1)}
    for d, rows in _sched_rows(sport):
        if d not in days:
            continue
        for r in rows:
            for a_, h_ in ((r[0], r[1]), (r[1], r[0])):
                fa, fh = _loose_fit(a_, away), _loose_fit(h_, home)
                if fa and fh and fa + fh + (0.1 if d == date_str else 0) > fit:
                    best, fit = (a_, h_), fa + fh + (0.1 if d == date_str else 0)
    return best


def _name_fit(full, short):
    """How well ESPN's full team name fits a slate's name: 3 exact, 2 the slate
    name plus a one-word mascot (or a known two-word one), 1 a looser match, 0 none.
    "Texas" fits "Texas Longhorns" (2), not "Texas A&M Aggies" (1)."""
    from score_slate import _same_team
    if full == short:
        return 3
    if full.startswith(short + " "):
        rest = full[len(short) + 1:]
        if " " not in rest or rest in TWO_WORD_MASCOTS:
            return 2
    return 1 if _same_team(full, short) else 0


TWO_WORD_MASCOTS = {"Crimson Tide", "Blue Devils", "Fighting Illini", "Golden Gophers", "Tar Heels", "Red Raiders", "Sun Devils",
                    "Nittany Lions", "Yellow Jackets", "Scarlet Knights", "Mean Green", "Rainbow Warriors", "Golden Eagles",
                    "Blue Raiders", "Red Wolves", "Wolf Pack", "Golden Flashes", "Black Knights", "Fighting Irish", "Demon Deacons",
                    "Horned Frogs", "Golden Hurricane", "Thundering Herd", "Ragin' Cajuns", "Blue Hens", "Green Wave", "Golden Bears",
                    "Red Storm", "Blue Jays", "Golden Griffins", "Purple Eagles", "Great Danes", "River Hawks", "Big Red", "Big Green",
                    "Mountain Hawks", "Fighting Hawks", "Golden Lions", "Blue Hose", "Red Flash", "Black Bears", "Sea Wolves",
                    "Trail Blazers", "Red Foxes", "Fighting Camels", "Golden Grizzlies", "Purple Aces", "Golden Panthers"}


_NEUTRAL = {}


def _neutral_map():
    """{sport: {ESPN event id: venue}} for neutral-site games (archive_schedule.py)."""
    if not _NEUTRAL:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "neutral_sites.json"), encoding="utf-8") as f:
                _NEUTRAL.update(json.load(f))
        except (OSError, ValueError):
            _NEUTRAL["_"] = {}
    return _NEUTRAL


def neutral_of(sport, date_str, away, home):
    """The venue (or "") when ESPN flags this slate game a neutral site, else None.
    The slate may list the two teams the other way round from ESPN's nominal home
    team (2026-11-26 Saint Mary's @ UCLA: ESPN had UCLA @ Saint Mary's), so the
    schedule game is matched either way, that date or a day either side."""
    nm = _neutral_map().get(sport) or {}
    if not nm or not away or not home:
        return None
    from datetime import date as _date, timedelta as _td
    try:
        d0 = _date.fromisoformat(date_str)
    except (TypeError, ValueError):
        return None
    days = {(d0 + _td(days=k)).isoformat() for k in (-1, 0, 1)}
    best, fit = None, 0
    for d, rows in _sched_rows(sport):
        if d not in days:
            continue
        for r in rows:
            for a_, h_ in ((r[0], r[1]), (r[1], r[0])):
                fa, fh = _name_fit(a_, away), _name_fit(h_, home)
                if fa and fh and fa + fh > fit:
                    best, fit = str(r[4]), fa + fh
    return nm.get(best) if best and best in nm else None


_SOC_POSS = {}


POSS_FILES = {"soccer": "soccer_possession.json", "nfl": "nfl_possession.json", "cfb": "cfb_possession.json"}


def soccer_poss(date_str, away, home, sport="soccer"):
    """Possession by 5 minutes for a finished slate game (the user's ask, 2026-12-13): soccer
    from data/raw/soccer_possession.json (archive_soccer_possession.py), NFL time of possession
    from data/raw/nfl_possession.json (archive_nfl_possession.py; CFB cfb_possession.json), turned round to the slate's
    away / home when ESPN lists the game the other way. None when not saved."""
    if sport not in _SOC_POSS:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", POSS_FILES[sport]), encoding="utf-8") as f:
                _SOC_POSS[sport] = json.load(f)
        except (OSError, ValueError):
            _SOC_POSS[sport] = {}
    have = _SOC_POSS[sport]
    if not have or not away or not home:
        return None
    from datetime import date as _date, timedelta as _td
    try:
        d0 = _date.fromisoformat(date_str)
    except (TypeError, ValueError):
        return None
    days = {(d0 + _td(days=k)).isoformat() for k in (-1, 0, 1)}
    best, fit, swap = None, 0, False
    for d, rows in _sched_rows(sport):
        if d not in days:
            continue
        for r in rows:
            for sw, (a_, h_) in ((False, (r[0], r[1])), (True, (r[1], r[0]))):
                fa, fh = _name_fit(a_, away), _name_fit(h_, home)
                if fa and fh and fa + fh > fit:
                    best, fit, swap = str(r[4]), fa + fh, sw
    e = have.get(best) if best else None
    if not e:
        return None
    if not swap:
        return e
    c = e.get("c") or [None] * 4
    return {"a": e["h"], "h": e["a"], "t": list(reversed(e.get("t") or [None, None])),
            "n": list(reversed(e.get("n") or [None, None])), "c": c[2:4] + c[0:2],
            "g": [[x[0], "h" if x[1] == "a" else "a"] + x[2:] for x in e.get("g") or []]}


def tag_neutral(rows, sport_key, date_key, game_key):
    """Adds "nu" (the venue, or "") to each pick-log / results row whose game was
    at a neutral site, so the pick log and the public results page say so."""
    seen = {}
    for r in rows:
        g = str(r.get(game_key) or "")
        if " @ " not in g:
            continue
        k = (r.get(sport_key), r.get(date_key), g)
        if k not in seen:
            a, h = g.split(" @ ", 1)
            seen[k] = neutral_of(k[0], k[1], a, h)
        if seen[k] is not None:
            r["nu"] = seen[k]


def tagged_plays(plays):
    tag_neutral(plays, "s", "d", "g")
    return plays


_TEAM_BOX = {}


def _succ_counts(sport, eid, me, opp):
    """Football row[10] of pd_candles (the user's ask, 2026-12-02): [plays, successful
    plays, opponent's plays, its successful plays] in one game, from the 5th item of
    data/raw/team_box/<sport>.json, else None."""
    if sport not in ("nfl", "cfb", "nba", "ncaab"):
        return None
    _yards_turnovers(sport, eid, me, opp)   # loads _TEAM_BOX[sport]
    e = _TEAM_BOX.get(sport, {}).get(eid) or {}
    a, b = e.get(me), e.get(opp)
    if not (isinstance(a, list) and isinstance(b, list) and len(a) > 4 and len(b) > 4 and a[4] and b[4] and a[4][0] and b[4][0]):
        return None
    if sport in ("nba", "ncaab"):
        # basketball (offensive / defensive rating, 2026-12-02): [possessions, points, possessions,
        # points allowed]; a team's possessions = FGA - offensive rebounds + turnovers + 0.44 x FTA,
        # the game's = the two teams' average
        def poss(x):
            fga, fta, orb, tov, _ = x[4]
            return None if None in (fga, fta, orb, tov) else fga - orb + tov + 0.44 * fta
        pa, pb = poss(a), poss(b)
        if not pa or not pb or a[4][4] is None or b[4][4] is None:
            return None
        gp = round((pa + pb) / 2, 1)
        return [gp, a[4][4], gp, b[4][4]]
    return [a[4][0], a[4][1], b[4][0], b[4][1]]


def _fold(periods, n):
    """Points per period folded to n periods (overtime into the last), else None."""
    if not periods or len(periods) < n or any(x is None for x in periods):
        return None
    out = list(periods[:n])
    out[-1] += sum(periods[n:])
    return out


def _succ_quarters(sport, eid, me, opp, pf_q, pa_q):
    """row[11] of pd_candles (the user's ask, 2026-12-02: efficiency by quarter):
    football [[plays by quarter], [successful], [opponent's plays], [its successful]];
    basketball [[possessions by period], [points], [points allowed]] -- the
    play-by-play's possessions per period (both teams averaged) scaled to the game's
    box-score possessions, points from the schedule's period scores (NBA quarters,
    NCAAB halves, overtime folded into the last). None when not saved."""
    if sport not in ("nfl", "cfb", "nba", "ncaab"):
        return None
    c = _succ_counts(sport, eid, me, opp)
    if not c:
        return None
    e = _TEAM_BOX.get(sport, {}).get(eid) or {}
    a, b = e.get(me), e.get(opp)
    if sport in ("nfl", "cfb"):
        if len(a[4]) < 4 or len(b[4]) < 4:
            return None
        return [a[4][2], a[4][3], b[4][2], b[4][3]]
    n = 2 if sport == "ncaab" else 4
    if len(a) < 6 or len(b) < 6:
        return None
    pf, pa = _fold(pf_q, n), _fold(pa_q, n)
    raw = [(x + y) / 2 for x, y in zip(a[5][:n], b[5][:n])]
    if not pf or not pa or sum(raw) <= 0 or any(v <= 0 for v in raw):
        return None
    k = c[0] / sum(raw)
    return [[round(v * k, 1) for v in raw], pf, pa]


def _split_stats(sport, eid, me, opp):
    """row[12] of pd_candles (the user's ask, 2026-12-10), shaped like row[8]:
    football [net passing yards, [by quarter], net rushing yards, [by quarter]];
    basketball [net free throws made, [by period], net 3s made, [by period]] (NCAAB
    halves), from data/raw/team_box/<sport>.json (football's 6th item, basketball's
    7th). Quarter yards are moved evenly to add up to the box score's (sacks and
    fumbles move them a little); period counts that don't add up are settled in the
    last period. Then [A, A allowed, B, B allowed] and [[A by period], [A allowed by
    period], [B ...], [B allowed ...]] for the offense / defense panels (2026-12-10,
    the user's ask). None when not saved."""
    if sport not in ("nfl", "cfb", "nba", "ncaab"):
        return None
    _yards_turnovers(sport, eid, me, opp)   # loads _TEAM_BOX[sport]
    e = _TEAM_BOX.get(sport, {}).get(eid) or {}
    a, b = e.get(me), e.get(opp)
    i = 5 if sport in ("nfl", "cfb") else 6
    if not (isinstance(a, list) and isinstance(b, list) and len(a) > i and len(b) > i):
        return None
    x, y = a[i], b[i]
    if sport in ("nfl", "cfb"):
        if None in x[:2] or None in y[:2]:
            return None
        def settle(tot, q):
            return [v + (tot - sum(q)) / len(q) for v in q]
        out, own, oq = [], [], []
        for k in (0, 1):
            qa, qb = settle(x[k], x[2 + k]), settle(y[k], y[2 + k])
            out += [round(x[k] - y[k]), [round(u - v, 1) for u, v in zip(qa, qb)]]
            own += [x[k], y[k]]
            oq += [[round(v, 1) for v in qa], [round(v, 1) for v in qb]]
        return out + [own, oq]
    # basketball: [FTM, FTA, 3PM, 3PA, [FTM by period], [3PM by period]]
    out, own, oq = [], [], []
    for tot_i, q_i in ((0, 4), (2, 5)):
        if x[tot_i] is None or y[tot_i] is None:
            return None
        qa, qb = list(x[q_i]), list(y[q_i])
        qa[-1] += x[tot_i] - sum(qa)
        qb[-1] += y[tot_i] - sum(qb)
        out += [int(x[tot_i] - y[tot_i]), [int(u - v) for u, v in zip(qa, qb)]]
        own += [int(x[tot_i]), int(y[tot_i])]
        oq += [[int(v) for v in qa], [int(v) for v in qb]]
    return out + [own, oq]


def _assists(sport, eid, me, opp):
    """row[14] of pd_candles (the user's ask, 2026-12-11: assists in the running-line
    charts), shaped like row[12] with only its first stat: [net assists, [net by period],
    0, None, [assists, assists allowed, 0, 0], [[by period], [allowed by period], None,
    None] or None]. Assists from the box score (team_box's 8th item); by period from the
    play-by-play's assisted baskets (NCAAB halves), the last period settling any gap to
    the box score. None when not saved."""
    if sport not in ("nba", "ncaab"):
        return None
    _yards_turnovers(sport, eid, me, opp)   # loads _TEAM_BOX[sport]
    e = _TEAM_BOX.get(sport, {}).get(eid) or {}
    a, b = e.get(me), e.get(opp)
    if not (isinstance(a, list) and isinstance(b, list) and len(a) > 7 and len(b) > 7):
        return None
    x, y = a[7], b[7]
    if x[0] is None or y[0] is None:
        return None
    net = int(x[0] - y[0])
    if len(x) > 3 and len(y) > 3 and x[3] and y[3] and len(x[3]) == len(y[3]):
        qa, qb = [int(v) for v in x[3]], [int(v) for v in y[3]]
        qa[-1] += int(x[0]) - sum(qa)
        qb[-1] += int(y[0]) - sum(qb)
        return [net, [u - v for u, v in zip(qa, qb)], 0, None, [int(x[0]), int(y[0]), 0, 0], [qa, qb, None, None]]
    return [net, None, 0, None, [int(x[0]), int(y[0]), 0, 0], None]


def _four_factors(sport, eid, me, opp):
    """row[13] of pd_candles, basketball (the user's ask, 2026-12-11: net points for each
    game, colored by where they came from): [3s, 2s, FT, TO, OREB, other] points that add
    up exactly to the final margin -- since 2026-12-11 (the user's ask: add assists)
    [3s assisted, 3s unassisted, 2s assisted, 2s unassisted, FT, TO, OREB, other] --
    then [3PM, opp, FTM, opp, TOV, opp, OREB, opp, AST, opp, assisted 3PM, opp,
    assisted 2PM, opp]. Each shot type's per-attempt points split into assisted and
    unassisted baskets the same way (3 x assisted 3PM / S ...). A team's scoring attempts S = FGA + 0.44 x FTA, its points per attempt
    e = PTS / S; margin = (S_A - S_B) x avg e + (e_A - e_B) x avg S. The first part is
    extra shots, and S = possessions - turnovers + offensive rebounds, so it splits into
    turnovers (opp TOV - TOV), offensive rebounds (OREB - opp OREB) and the leftover
    possession count (other: end-of-period trips, team rebounds, the 0.44), each times
    avg e. The second is shooting per attempt, split by how the points were scored:
    3 x 3PM / S, 2 x 2PM / S, FTM / S, each team's minus the other's, times avg S (with
    equal shots it's just the net points from 3s, 2s and free throws). From
    data/raw/team_box/<sport>.json (5th item FGA, FTA, OREB, TOV, PTS; 7th FTM, FTA,
    3PM, 3PA; 8th assists, assisted 3PM, assisted 2PM). None when not saved."""
    if sport not in ("nba", "ncaab"):
        return None
    _yards_turnovers(sport, eid, me, opp)   # loads _TEAM_BOX[sport]
    e = _TEAM_BOX.get(sport, {}).get(eid) or {}
    a, b = e.get(me), e.get(opp)
    if not (isinstance(a, list) and isinstance(b, list) and len(a) > 7 and len(b) > 7 and a[4] and b[4] and a[6] and b[6] and a[7] and b[7]):
        return None
    if None in list(a[4][:5]) + list(b[4][:5]) + list(a[6][:3]) + list(b[6][:3]) + list(a[7][:3]) + list(b[7][:3]):
        return None
    def parts(x):
        fga, fta, orb, tov, pts = x[4][:5]
        ftm, tpm = x[6][0], x[6][2]
        ast, a3, a2 = x[7][:3]
        two = (pts - 3 * tpm - ftm) / 2
        return (fga + 0.44 * fta, pts, a3, tpm - a3, a2, two - a2, ftm, tov, orb, fga - orb + tov + 0.44 * fta,
                [tpm, ftm, tov, orb, ast, a3, a2])
    A_, B_ = parts(a), parts(b)
    SA, PA, SB, PB = A_[0], A_[1], B_[0], B_[1]
    if SA <= 0 or SB <= 0 or min(A_[2:6] + B_[2:6]) < 0:
        return None
    eb, sb = (PA / SA + PB / SB) / 2, (SA + SB) / 2
    c = [w * (A_[i] / SA - B_[i] / SB) * sb for i, w in ((2, 3), (3, 3), (4, 2), (5, 2), (6, 1))]
    c += [(B_[7] - A_[7]) * eb, (A_[8] - B_[8]) * eb, (A_[9] - B_[9]) * eb]
    out = [round(v, 1) for v in c]
    out[3] = round(out[3] + (PA - PB) - sum(out), 1)   # rounding settled in unassisted 2s, so the parts add up to the margin
    return out + [[int(v) for pair in zip(A_[10], B_[10]) for v in pair]]


def _yards_turnovers(sport, eid, me, opp):
    """[net yards, [net yards Q1..Q4], turnover margin, [margin Q1..Q4]] for one
    team in one football game (basketball: net rebounds in place of yards, NCAAB
    by half; MLB net hits and error margin by thirds; soccer net shots on target
    and net corners, no halves) (data/raw/team_box/<sport>.json, archive_team_box.py),
    else None. The play-by-play's quarter yards are scaled to the box-score totals;
    quarter turnovers that don't add up to the box score's are settled in Q4."""
    if sport not in ("nfl", "cfb", "nba", "ncaab", "mlb", "soccer"):
        return None
    if sport not in _TEAM_BOX:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "team_box", f"{sport}.json"), encoding="utf-8") as f:
                _TEAM_BOX[sport] = json.load(f)
        except (OSError, ValueError):
            _TEAM_BOX[sport] = {}
    e = _TEAM_BOX[sport].get(eid) or {}
    a, b = e.get(me), e.get(opp)
    if not a or not b or a[0] is None or b[0] is None or a[1] is None or b[1] is None:
        return None
    if sport == "soccer":   # shots on target, corners won: both "net", no halves saved
        return [round(a[0] - b[0]), None, int((a[1] or 0) - (b[1] or 0)), None]
    n = len(a[2])
    def scaled(t):
        s_ = sum(t[2])
        return [x / s_ * t[0] for x in t[2]] if s_ > 0 else [t[0] / n] * n
    qa, qb = scaled(a), scaled(b)
    qy = [round(x - y, 1) for x, y in zip(qa, qb)]
    tom = int(b[1] - a[1])
    qt = [int(y - x) for x, y in zip(a[3], b[3])]
    qt[-1] += tom - sum(qt)
    return [round(a[0] - b[0]), qy, tom, qt]


def _home_flag(sport, date_str, g, side):
    """1 home, 0 away, 2 neutral site (no home border on the trend charts)."""
    if g.get("neutral") or neutral_of(sport, date_str, g.get("away"), g.get("home")) is not None:
        return 2
    return int(side == "home")


def resolve_teams(sport, date_str, away, home):
    """ESPN's full names for a slate game's two teams, from the schedule game
    that date (or a day either side) that fits both names best; else the slate's."""
    from datetime import date as _date, timedelta as _td
    best, fit = (away, home), 0
    try:
        d0 = _date.fromisoformat(date_str)
    except (TypeError, ValueError):
        return best
    days = {(d0 + _td(days=k)).isoformat() for k in (-1, 0, 1)}
    for d, rows in _sched_rows(sport):
        if d not in days:
            continue
        for r in rows:
            fa, fh = _name_fit(r[0], away), _name_fit(r[1], home)
            if fa and fh and fa + fh > fit:
                best, fit = (r[0], r[1]), fa + fh
    return best

_LINES_BY_ID = {}


def _closing(sport, eid):
    """(home closing spread, closing total) from data/raw/<sport>_lines.csv by ESPN id."""
    if sport not in _LINES_BY_ID:
        _LINES_BY_ID[sport] = {}
        path = os.path.join(store.REPO_ROOT, "data", "raw", f"{sport}_lines.csv")
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    _LINES_BY_ID[sport][r.get("game_id")] = r
    r = _LINES_BY_ID[sport].get(str(eid)) or {}
    num = lambda v: float(v) if v not in (None, "") else None  # noqa: E731
    try:
        return num(r.get("spread_close")), num(r.get("total_close"))
    except ValueError:
        return None, None


def success_rates(slate_date, slate_sports):
    """Football success rate and basketball offensive/defensive rating (the user's asks,
    2026-12-02; basketball: points per 100 possessions, `_succ_counts`): {game id: {"lg": league %,
    "n": teams ranked, "away"/"home": {"name", "g", "off", "offRk", "def", "defRk",
    "last": [date, opponent, home flag, off %, def %]}}} for NFL and CFB slate games
    -- this season's games before the slate's date (from H2H_START) in
    data/raw/team_box/<sport>.json (5th item [plays, successful plays], saved by
    archive_team_box.py). A successful play gains 40% of the yards needed on 1st
    down, 60% on 2nd, all of them on 3rd/4th. "def" is the opponents' success rate
    against the team (lower is better). Ranks among teams with 3+ games (1 = best:
    highest offense, lowest allowed)."""
    out = {}
    for sport in ("nfl", "cfb", "nba", "ncaab"):
        today = (slate_sports.get(sport) or {}).get("games") or []
        if not today or not slate_date:
            continue
        start = H2H_START.get(sport, "")
        T = {}
        lg = [0, 0]
        for d, rows in _sched_rows(sport):
            if not (start <= d < slate_date):
                continue
            for r in rows:
                if len(r) < 7 or r[5] is None:
                    continue
                c = _succ_counts(sport, str(r[4]), r[0], r[1])   # away: [its n, its count, home n, home count]
                if not c or c[0] < 10 or c[2] < 10:
                    continue
                for flag in (0, 1):
                    me, op = (c[2], c[3]), (c[0], c[1])
                    if not flag:
                        me, op = op, me
                    name = r[1] if flag else r[0]
                    t = T.setdefault(name, {"op": 0, "os": 0, "dp": 0, "ds": 0, "g": 0, "last": None})
                    t["op"] += me[0]; t["os"] += me[1]; t["dp"] += op[0]; t["ds"] += op[1]; t["g"] += 1
                    t["last"] = [d, r[0] if flag else r[1], flag, round(100 * me[1] / me[0], 1), round(100 * op[1] / op[0], 1)]
                lg[0] += c[0] + c[2]; lg[1] += c[1] + c[3]
        if not lg[0]:
            continue
        for t in T.values():
            t["off"], t["def"] = round(100 * t["os"] / t["op"], 1), round(100 * t["ds"] / t["dp"], 1)
        ranked = [n for n, t in T.items() if t["g"] >= 3]
        for key, rev in (("off", True), ("def", False)):
            for i, n in enumerate(sorted(ranked, key=lambda n: T[n][key], reverse=rev)):
                T[n][key + "Rk"] = i + 1
        for g in today:
            names = resolve_teams(sport, slate_date, g.get("away"), g.get("home"))
            entry = {"lg": round(100 * lg[1] / lg[0], 1), "n": len(ranked)}
            for side, name in zip(("away", "home"), names):
                t = T.get(name)
                if t:
                    entry[side] = {"name": name, "g": t["g"], "off": t["off"], "def": t["def"],
                                   "offRk": t.get("offRk"), "defRk": t.get("defRk"), "last": t["last"]}
            if "away" in entry or "home" in entry:
                out[g["id"]] = entry
    return out


# Wide stat gaps (the user's ask, 2026-12-11, after Pistons @ 76ers: "Detroit is a good 3
# defender, the Sixers don't shoot much -- where there's a wide gap like that, point it out")
GAP_STATS = [   # key, label, value from a team_box basketball row, lower is better for the team
    ("3PA", "3-point attempts", lambda a: a[6][3], False),
    ("3PM", "3s made", lambda a: a[6][2], False),
    ("FTM", "free throws made", lambda a: a[6][0], False),
    ("AST", "assists", lambda a: a[7][0], False),
    ("REB", "rebounds", lambda a: a[0], False),
    ("OREB", "offensive rebounds", lambda a: a[4][2], False),
    ("TOV", "turnovers", lambda a: a[1], True),
]
GAP_MIN_G = 6      # games for a team to be ranked / compared
GAP_Z = 2.0        # flag a gap this many standard deviations (1.5 at first; 2.0 the user's call, 2026-12-11: "if no gap of 2 SD, don't list")


def stat_gaps(slate_date, slate_sports):
    """{game id: {"n": teams ranked, "s": [{"k", "label", "low", "z", "net" (expected
    away - home a game), "flag", "lg" (league), "ea"/"eh" (each team's expected), "za"/"zh",
    "fa"/"fh" (one team's expected far from the league on its own: its offense vs the
    other's defense), "away"/"home": {"off", "offRk", "def", "defRk"}}]}} for
    NBA / NCAAB slate games: each team's averages this season before the slate (what it
    makes and what it allows, from data/raw/team_box/<sport>.json), the game's expected
    count for each team = (its average + what the opponent allows) / 2, and the gap
    between the two in standard deviations of that gap over every pairing of ranked
    teams ("z"; "flag" at GAP_Z+). Ranks: 1 = best (makes most, allows fewest; for
    turnovers commits fewest, forces most). Context, not a pick: in NBA games this
    season, the side a 1.5-SD gap favored was 98-108 ATS over all seven stats."""
    import statistics as _st
    out = {}
    for sport in ("nba", "ncaab"):
        today = (slate_sports.get(sport) or {}).get("games") or []
        if not today or not slate_date:
            continue
        _yards_turnovers(sport, "", "", "")   # loads _TEAM_BOX[sport]
        TB = _TEAM_BOX.get(sport) or {}
        start = H2H_START.get(sport, "")
        T = {}
        for d, rows in _sched_rows(sport):
            if not (start <= d < slate_date):
                continue
            for r in rows:
                if len(r) < 7 or r[5] is None:
                    continue
                e = TB.get(str(r[4])) or {}
                a, h = e.get(r[0]), e.get(r[1])
                if not (isinstance(a, list) and isinstance(h, list) and len(a) > 7 and len(h) > 7):
                    continue
                try:
                    va = [f(a) for _, _, f, _ in GAP_STATS]
                    vh = [f(h) for _, _, f, _ in GAP_STATS]
                except (IndexError, TypeError):
                    continue
                if None in va or None in vh:
                    continue
                for nm, me, op in ((r[0], va, vh), (r[1], vh, va)):
                    t = T.setdefault(nm, {"g": 0, "o": [0.0] * len(GAP_STATS), "d": [0.0] * len(GAP_STATS)})
                    t["g"] += 1
                    for i in range(len(GAP_STATS)):
                        t["o"][i] += me[i]
                        t["d"][i] += op[i]
        ranked = [n for n, t in T.items() if t["g"] >= GAP_MIN_G]
        if len(ranked) < 4:
            continue
        avg = {n: ([v / T[n]["g"] for v in T[n]["o"]], [v / T[n]["g"] for v in T[n]["d"]]) for n in ranked}
        rk = {}
        for i, (_, _, _, low) in enumerate(GAP_STATS):
            for side, rev in ((0, not low), (1, low)):   # offense: most first (turnovers fewest); defense: fewest allowed first
                for j, n in enumerate(sorted(ranked, key=lambda n: avg[n][side][i], reverse=rev)):
                    rk[(n, side, i)] = j + 1
        sd, one = [], []
        for i in range(len(GAP_STATS)):
            gaps = [(avg[x][0][i] + avg[y][1][i]) / 2 - (avg[y][0][i] + avg[x][1][i]) / 2
                    for x in ranked for y in ranked if x < y]
            sd.append(_st.pstdev(gaps) or 1.0)
            # one side alone (2026-12-11, the user's example: the 76ers' 3s, 25th, vs Detroit's
            # 3-point defense, 2nd): a team's expected count vs every opponent, mean and SD
            ex = [(avg[x][0][i] + avg[y][1][i]) / 2 for x in ranked for y in ranked if x != y]
            one.append((_st.mean(ex), _st.pstdev(ex) or 1.0))
        for g in today:
            names = resolve_teams(sport, slate_date, g.get("away"), g.get("home"))
            if not all(n in avg for n in names):
                continue
            A, H = names
            rows_ = []
            for i, (k, label, _, low) in enumerate(GAP_STATS):
                ea, eh = (avg[A][0][i] + avg[H][1][i]) / 2, (avg[H][0][i] + avg[A][1][i]) / 2
                net = ea - eh
                z = net / sd[i]
                za, zh = (ea - one[i][0]) / one[i][1], (eh - one[i][0]) / one[i][1]
                rows_.append({"k": k, "label": label, "low": low, "net": round(net, 1), "z": round(z, 2),
                              "lg": round(one[i][0], 1), "ea": round(ea, 1), "eh": round(eh, 1), "za": round(za, 2), "zh": round(zh, 2),
                              "flag": abs(z) >= GAP_Z, "fa": abs(za) >= GAP_Z, "fh": abs(zh) >= GAP_Z,
                              "away": {"off": round(avg[A][0][i], 1), "offRk": rk[(A, 0, i)], "def": round(avg[A][1][i], 1), "defRk": rk[(A, 1, i)]},
                              "home": {"off": round(avg[H][0][i], 1), "offRk": rk[(H, 0, i)], "def": round(avg[H][1][i], 1), "defRk": rk[(H, 1, i)]}})
            out[g["id"]] = {"n": len(ranked), "s": rows_}
    return out


def game_news(slate_date, slate_sports):
    """{game id: {"away": [item...], "home": [item...]}}: each team's ESPN headlines
    going into the game (scripts/archive_news.py, data/raw/news/<sport>/<date>.json;
    keyed "<away>|<home>|<n>", n counting repeats of a pairing on the date)."""
    out = {}
    for sport, sp in (slate_sports or {}).items():
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "news", sport, f"{slate_date}.json"), encoding="utf-8") as f:
                saved = (json.load(f).get("games") or {})
        except (OSError, ValueError):
            continue
        seen = {}
        for g in sp.get("games") or []:
            pair = f"{g.get('away')}|{g.get('home')}"
            seen[pair] = seen.get(pair, 0) + 1
            e = saved.get(f"{pair}|{seen[pair]}")
            if e and (e.get("away") or e.get("home")):
                out[g["id"]] = {"away": e.get("away") or [], "home": e.get("home") or []}
    return out


def game_research(slate_date, slate_sports):
    """{game id: {...}}: pregame research from outside sources (previews, quotes,
    injuries, picks), written for the day's games to data/research/<sport>/<date>.json
    ({"games": {"<away>|<home>|<n>": {"at", "summary", "points": [{"k", "t"}],
    "sources": [{"t", "u"}]}}}), keyed like game_news. Display only."""
    out = {}
    for sport, sp in (slate_sports or {}).items():
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "research", sport, f"{slate_date}.json"), encoding="utf-8") as f:
                saved = (json.load(f).get("games") or {})
        except (OSError, ValueError):
            continue
        seen = {}
        for g in sp.get("games") or []:
            pair = f"{g.get('away')}|{g.get('home')}"
            seen[pair] = seen.get(pair, 0) + 1
            e = saved.get(f"{pair}|{seen[pair]}")
            if e and (e.get("summary") or e.get("points")):
                out[g["id"]] = e
    return out


def head_to_head(all_docs, slate_date, slate_sports):
    """{game id: [[date, away, home, away score, home score, home spread, total], ...]}:
    this season's earlier meetings between each slate game's two teams, from
    data/raw/schedule/<sport>.json (archive_schedule.py: every game with its final
    score), the closing spread and total from the lines files, else our slate's."""
    from score_slate import _same_team
    out = {}
    for sport, sp in (slate_sports or {}).items():
        games = sp.get("games") or []
        if not games or sport not in H2H_START:
            continue
        if sport not in _SCHED:
            try:
                with open(os.path.join(store.REPO_ROOT, "data", "raw", "schedule", f"{sport}.json"), encoding="utf-8") as f:
                    _SCHED[sport] = sorted((json.load(f).get("dates") or {}).items())
            except (OSError, ValueError):
                _SCHED[sport] = []
        start = H2H_START[sport]   # regular season only (the schedule has preseason games)
        past = [(d, r) for d, rows in _SCHED[sport] if start <= d < slate_date for r in rows if len(r) > 6 and r[5] is not None]
        slates = {d: doc for d, doc in all_docs.get(sport, []) if start <= d < slate_date}
        same = lambda a, b: a == b or _same_team(a, b)  # noqa: E731
        for g in games:
            A, H = resolve_teams(sport, slate_date, g.get("away"), g.get("home"))
            rows = []
            for d, r in past:
                if not ((r[0] == A and r[1] == H) or (r[0] == H and r[1] == A)):
                    continue
                hs, tot = _closing(sport, r[4])
                if hs is None or tot is None:
                    for sg in (slates.get(d) or {}).get("games", []):
                        if same(sg.get("away", ""), r[0]) and same(sg.get("home", ""), r[1]):
                            if hs is None:
                                v = sg.get("statsSpread") if sport == "nba" else None
                                hs = v if isinstance(v, (int, float)) else sg.get("homeSpread") if isinstance(sg.get("homeSpread"), (int, float)) else None
                            if tot is None:
                                v = sg.get("gameTotal", sg.get("totalsLine"))
                                tot = v if isinstance(v, (int, float)) else None
                            break
                rows.append([d, r[0], r[1], r[5], r[6], hs, tot])
            if rows:
                out[g["id"]] = rows
    return out

_BOX = {}
BACK_FILES = {"nba": "nba_player_box.json", "ncaab": "ncaab_player_box.json", "nfl": "nfl_player_box.json",
              "cfb": "cfb_player_box.json", "mlb": "mlb_player_box.json"}
BACK_MAX = 4          # players listed per team
BACK_OUT = {"out", "injured reserve", "suspended", "ir"}


def _box(sport):
    if sport not in _BOX:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", BACK_FILES[sport]), encoding="utf-8") as f:
                _BOX[sport] = json.load(f)
        except (OSError, ValueError):
            _BOX[sport] = {}
    return _BOX[sport]


PROP_COLS = {"points": [5], "rebounds": [6], "assists": [7], "threes": [8], "pra": [5, 6, 7], "pr": [5, 6], "pa": [5, 7], "ra": [6, 7]}


def prop_avgs(props, day):
    """Your basketball player props with the player's average in the stat going in (`avg`, 3+ games this season):
    what the live pace on the page starts from (livePropPace in site/index.html)."""
    out = {}
    for key, p in props.items():
        cols = PROP_COLS.get(p.get("stat")) if p.get("sport") in ("nba", "ncaab") and p.get("kind") != "team" else None
        vals = []
        if cols and day:
            for b in _box(p["sport"]).values():
                if (b.get("date") or "9") >= day:
                    continue
                for rows in (b.get("players") or {}).values():
                    vals += [sum(r[c] or 0 for c in cols) for r in rows if str(r[0]) == str(p.get("playerId")) and r[4]]
        out[key] = {**p, "avg": round(sum(vals) / len(vals), 1)} if len(vals) >= 3 else p
    return out


def pace_table():
    """data/pace.json (scripts/pace/): how much scoring is still to come at each point of a game."""
    try:
        with open(os.path.join(store.REPO_ROOT, "data", "pace.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _box_players(sport, b, team):
    """{athlete id: row} for one team in a saved box score, or None when the team isn't in it."""
    if not b:
        return None
    rows = (b.get("bat") if sport == "mlb" else b.get("players")) or {}
    if team not in rows:
        return None
    return {str(p[0]): p for p in rows[team]}


def _regulars(sport, games):
    """[(value, athlete id, name, label, first game date)] for a team's regulars over
    `games` ([(date, box rows by id)], oldest first): NBA/NCAAB 20+ minutes a game
    (3+ games); football QB1, RB1, WR1-2, TE1 (2+ games); MLB hitters who started
    half the team's games (10+ games)."""
    n = len(games)
    agg = {}
    for d, rows in games:
        for pid, p in rows.items():
            a = agg.setdefault(pid, {"name": p[1], "pos": p[2], "gp": 0, "s": [0.0] * 12, "first": d})
            a["gp"] += 1
            if sport in ("nba", "ncaab"):
                a["s"][0] += p[4] or 0; a["s"][1] += p[5] or 0
            elif sport in ("nfl", "cfb"):
                for i in range(12):
                    a["s"][i] += (p[3 + i] or 0) if len(p) > 3 + i else 0
            else:
                a["s"][0] += 1 if p[3] else 0
                for i, k in enumerate((4, 6, 8, 7)):   # AB, H, HR, RBI
                    a["s"][1 + i] += p[k] or 0
    out = []
    if sport in ("nba", "ncaab"):
        for pid, a in agg.items():
            mpg, ppg = a["s"][0] / a["gp"], a["s"][1] / a["gp"]
            if a["gp"] >= 3 and mpg >= 20:
                out.append((ppg, pid, a["name"], f"{ppg:.1f} pts, {mpg:.0f} min a game", a["first"]))
    elif sport in ("nfl", "cfb"):
        pos = {"QB": (1, 1, "pass yds"), "RB": (6, 1, "rush yds"), "WR": (9, 2, "rec yds"), "TE": (9, 1, "rec yds")}
        for P, (k, top, lab) in pos.items():
            usage = 1 if P == "QB" else 5 if P == "RB" else 8   # pass att / carries / rec yds
            cands = sorted(((a["s"][usage] / a["gp"], pid, a) for pid, a in agg.items()
                            if a["pos"] == P and a["gp"] >= 2), key=lambda x: -x[0])[:top]
            for _u, pid, a in cands:
                v = a["s"][2 if P == "QB" else k] / a["gp"]
                out.append((v, pid, a["name"], f"{P} · {v:.0f} {lab} a game", a["first"]))
    else:
        for pid, a in agg.items():
            st = a["s"][0]
            if a["gp"] >= 10 and st >= n / 2:
                ab, h, hr, rbi = a["s"][1:5]
                avg = f"{h / ab:.3f}".lstrip("0") if ab else "-"
                out.append((st + hr, pid, a["name"], f"{avg} AVG, {hr:.0f} HR, {rbi:.0f} RBI · started {st:.0f} of {n}", a["first"]))
    return out


def rematch_back(slate_date, slate_sports):
    """{game id: {"d": last meeting's date, "away": [...], "home": [...]}} for rematches
    (the teams met earlier this season, H2H_START on): each team's regulars (_regulars,
    games before tonight) who did NOT play the last meeting and are playing tonight --
    once tonight's box score is saved, he's in it; before then NBA/NFL/MLB: on the saved
    roster (or played one of the team's last 5 games) and not listed out on the game's
    injury report (questionable / doubtful / day-to-day kept, with the status); college
    (no injury report): played the team's last game. Each player: [name, label, status,
    note] (status "played", "listed <status>", "expected", "played last game"; note
    "hadn't played for them yet" when his first game for the team came after it). The user's
    ask, 2026-12-14. Soccer has no saved player box scores."""
    out = {}
    for sport, sp in (slate_sports or {}).items():
        games = sp.get("games") or []
        if not games or sport not in BACK_FILES or sport not in H2H_START:
            continue
        box = _box(sport)
        if not box:
            continue
        start = H2H_START[sport]
        sched = [(d, r) for d, rows in _sched_rows(sport) if start <= d <= slate_date for r in rows]
        roster = None
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "rosters", f"{sport}.json"), encoding="utf-8") as f:
                roster = (json.load(f).get(slate_date) or {}).get("teams")
        except (OSError, ValueError):
            pass
        for g in games:
            A, H = resolve_teams(sport, slate_date, g.get("away"), g.get("home"))
            meets = [(d, r) for d, r in sched if d < slate_date and len(r) > 6 and r[5] is not None
                     and {r[0], r[1]} == {A, H}]
            if not meets:
                continue
            ld, lr = meets[-1]
            lbox = box.get(str(lr[4]))
            tonight = next((r for d, r in sched if d == slate_date and {r[0], r[1]} == {A, H}), None)
            tbox = box.get(str(tonight[4])) if tonight else None
            res = {"d": ld}
            for side, T in (("away", A), ("home", H)):
                last = _box_players(sport, lbox, T)
                if last is None:
                    continue
                played = [(d, _box_players(sport, box.get(str(r[4])), T)) for d, r in sched
                          if d < slate_date and T in (r[0], r[1]) and len(r) > 6 and r[5] is not None]
                played = [(d, x) for d, x in played if x is not None]
                if not played:
                    continue
                inj = {str(k): str(v).lower() for k, v in ((g.get("injuries") or {}).get(side) or {}).items()}
                tnow = _box_players(sport, tbox, T)
                ros = {str(p[0]) for p in (roster or {}).get(T, [])} if roster and T in roster else None
                recent = {pid for _d, x in played[-5:] for pid in x}
                rows = []
                for v, pid, name, label, first in sorted(_regulars(sport, played), key=lambda x: -x[0]):
                    if pid in last:
                        continue
                    if tnow is not None:
                        if pid not in tnow:
                            continue
                        status = "played"
                    elif sport in ("ncaab", "cfb"):
                        if pid not in played[-1][1]:
                            continue
                        status = "played last game"
                    else:
                        st = inj.get(pid)
                        if st in BACK_OUT or (ros is not None and pid not in ros) or (ros is None and pid not in recent):
                            continue
                        status = f"listed {st}" if st else "expected"
                    rows.append([name, label, status, "hadn't played for them yet" if first > ld else ""])
                    if len(rows) >= BACK_MAX:
                        break
                if rows:
                    res[side] = rows
            if len(res) > 1:
                out[g["id"]] = res
    return out


# Injury check (2026-12-15, the user's ask after 12-14 Wizards @ Celtics: the Ledger's
# notes said Boston was "resting Paul George, Payton Pritchard, Neemias Queta" all day,
# while ESPN's report had cleared George and Queta by 1:30 PM ET and ruled Jayson Tatum
# out): compare the players the Routine's injury text names (statLines / altReasons
# lines about injuries) with ESPN's injury report on the game (`injuries`, refreshed
# by starter_out.py until the start) and its starter-out alert. Display only.
INJ_CHECK_SPORTS = ("nba", "nfl", "mlb")
_TEAM_NAMES = {}
_INJ_Q = (("questionable", "questionable"), ("doubtful", "doubtful"), ("day-to-day", "day-to-day"),
          ("day to day", "day-to-day"), ("dtd", "day-to-day"), ("gtd", "game-time decision"),
          ("game-time", "game-time decision"), ("game time", "game-time decision"), ("probable", "probable"))
_INJ_PLAYS = ("returns", "returning", "return", "back from", "is back", "available", "cleared", "active", "upgraded", "healthy")
_INJ_OUT = {"out", "injured reserve", "ir", "suspended", "doubtful"}
_INJ_SOFT = {"day-to-day", "questionable", "probable", "game-time decision"}
_NAME_SUFFIX = {"jr", "jr.", "sr", "sr.", "ii", "iii", "iv", "v"}


def _team_names(sport):
    """{team: {athlete id: name}} from this season's saved box scores plus the saved rosters."""
    if sport not in _TEAM_NAMES:
        m = {}
        keys = ("bat", "pit") if sport == "mlb" else ("players",)
        for b in _box(sport).values():
            for k in keys:
                for team, rows in ((b or {}).get(k) or {}).items():
                    for p in rows:
                        m.setdefault(team, {})[str(p[0])] = p[1]
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "rosters", f"{sport}.json"), encoding="utf-8") as f:
                for _d, v in sorted(json.load(f).items()):
                    for team, rows in ((v or {}).get("teams") or {}).items():
                        for p in rows:
                            m.setdefault(team, {}).setdefault(str(p[0]), p[1])
        except (OSError, ValueError):
            pass
        _TEAM_NAMES[sport] = m
    return _TEAM_NAMES[sport]


def _team_marks(name):
    """Words the Routine uses for a team: full name, nickname, city, 3-letter abbreviations."""
    words = (name or "").split()
    if not words:
        return []
    nick_n = 2 if len(words) > 2 and words[-2] in ("Trail", "Red", "White", "Blue") else 1
    nick, loc = " ".join(words[-nick_n:]), " ".join(words[:-nick_n])
    marks = [name, nick] + ([loc] if loc else [])
    if loc:
        lw = loc.split()
        marks.append(loc[:3].upper())
        if len(lw) > 1:
            marks.append("".join(w[0] for w in lw).upper() + nick[0].upper())
    if loc == "Washington":
        marks.append("WSH")
    return [m for m in marks if m]


def _last_name(n):
    parts = [w for w in n.split() if w.lower().strip(",") not in _NAME_SUFFIX]
    return parts[-1] if parts else n


def injury_check(sport, date_str, g):
    """{"at": when ESPN's report was last read, "rows": [[side, player, ledger said, ESPN says, kind]]}
    for the Routine's injury notes that disagree with ESPN's report, or None. kind "claim" = the
    notes name him with a status ESPN doesn't have; "missing" = a starter ESPN has out that the
    notes don't name (NBA/NFL starter-out alert)."""
    if sport not in INJ_CHECK_SPORTS or "injuries" not in g:
        return None
    texts = [t for t in (g.get("statLines") or []) + (g.get("altReasons") or [])
             if isinstance(t, str) and re.search(r"injur", t[:30], re.I)]
    inj = g.get("injuries") or {}
    A, H = resolve_teams(sport, date_str, g.get("away"), g.get("home"))
    names = _team_names(sport)
    roster = {"away": names.get(A) or names.get(g.get("away")) or {},
              "home": names.get(H) or names.get(g.get("home")) or {}}
    rows, seen = [], set()
    for text in texts:
        low = text.lower()
        # where each team is named, so a bare last name goes with the team named before it
        taken, hits = [], []
        for side in ("away", "home"):
            for pid, nm in roster[side].items():
                for m in re.finditer(r"(?<![\w'])" + re.escape(nm) + r"(?![\w'])", text, re.I):
                    hits.append((m.start(), m.end(), side, pid, nm))
                    taken.append((m.start(), m.end()))
        marks = []
        for side, team in (("away", g.get("away")), ("home", g.get("home"))):
            for mk in set(_team_marks(team) + _team_marks(A if side == "away" else H)):
                flags = 0 if mk.isupper() and len(mk) <= 3 else re.I
                for m in re.finditer(r"(?<![\w'])" + re.escape(mk) + r"(?![\w'])", text, flags):
                    if not any(a <= m.start() < b for a, b in taken):
                        marks.append((m.start(), side))
        marks.sort()
        last = {}
        for side in ("away", "home"):
            for pid, nm in roster[side].items():
                last.setdefault(_last_name(nm).lower(), []).append((side, pid, nm))
        for m in re.finditer(r"(?<![\w'])([A-Z][a-zA-Z'\-\.]+)(?![\w'])", text):
            if any(a <= m.start() < b for a, b in taken):
                continue
            cands = last.get(m.group(1).lower()) or []
            if not cands:
                continue
            before = [s for p, s in marks if p < m.start()]
            if before:
                cands = [c for c in cands if c[0] == before[-1]]
            if len(cands) != 1:
                continue
            side, pid, nm = cands[0]
            hits.append((m.start(), m.end(), side, pid, nm))
        hits = sorted(set(hits))
        delim = re.compile(r"[,;:—]|\s-\s")

        def status_in(w):
            s = next((v for k, v in _INJ_Q if k in w), None)
            return s or ("plays" if any(k in w for k in _INJ_PLAYS) else None)

        own, link = [], []
        for i, (a, b, side, pid, nm) in enumerate(hits):
            nxt = hits[i + 1][0] if i + 1 < len(hits) else len(text)
            m = delim.search(low, b, nxt)
            end = m.start() if m else nxt
            after = low[b:end]
            # "X and Y questionable", "X, Y, Z out": a bare list carries the status of the
            # name after it; "(torn ACL) plus ..." doesn't
            link.append(i + 1 < len(hits) and re.fullmatch(r"\s*(,|and|&|or)?\s*", low[b:nxt]) is not None)
            pm = None
            for pm in delim.finditer(low, hits[i - 1][1] if i else 0, a):
                pass
            start = max(pm.end() if pm else 0, hits[i - 1][1] if i else 0)
            before = " ".join(low[start:a].split()[-3:])
            own.append(status_in(after) or status_in(before))
        claims = [None] * len(hits)
        for i in range(len(hits) - 1, -1, -1):
            claims[i] = own[i] or (claims[i + 1] if link[i] else None) or "out"
        for (a, b, side, pid, nm), claim in zip(hits, claims):
            if (side, pid) in seen:
                continue
            seen.add((side, pid))
            listed = inj.get(side) or {}
            espn = str(listed.get(pid) or "").lower()
            capped = len(listed) >= 5   # ESPN's game page lists at most 5 a team
            if claim == "plays":
                bad = espn in _INJ_OUT
            elif claim == "out":
                bad = espn in _INJ_SOFT or (not espn and not capped)
            else:
                bad = espn in _INJ_OUT or (not espn and not capped)
            if bad:
                rows.append([side, nm, claim, espn or "not listed", "claim"])
    so = g.get("starterOut") or {}
    for side in ("away", "home"):
        for e in so.get(side) or []:
            if not e.get("out") or not texts:
                continue
            if any(roster[side].get(p) == e.get("player") for s, p in seen if s == side):
                continue
            rows.append([side, e.get("player"), "not mentioned",
                             (e.get("status") or "out").lower() + (" (NEW)" if e.get("lastGame") else ""), "missing"])
    if not rows:
        return None
    # a finished game: did he play? (from the saved box score)
    if sport in BACK_FILES:
        sched = [r for d, rs in _sched_rows(sport) if d == date_str for r in rs if {r[0], r[1]} == {A, H}]
        bx = _box(sport).get(str(sched[0][4])) if sched and len(sched[0]) > 4 else None
        if bx:
            for row in rows:
                pl = _box_players(sport, bx, A if row[0] == "away" else H)
                if pl is None:
                    continue
                p = next((p for p in pl.values() if p[1] == row[1]), None)
                if sport == "nba":
                    row.append(f"played {int(round(p[4]))} min" if p and p[4] else "didn't play")
                elif p:
                    row.append("played")
                elif sport == "mlb" or row[2] == "plays":
                    row.append("didn't play")
    at = so.get("checked") or (g.get("lineMove") or {}).get("checked")
    return {"at": at, "rows": rows}


def backtest_wl(text):
    """(wins, losses) from a rule's backtest text ("66.0% ATS, 97-50 (...)" or
    "60.0% ATS, n=100 (...)"), or (None, None) when it can't be read."""
    m = re.search(r"(?:ATS|overs|unders),\s*(\d+)-(\d+)", text or "")
    if m:
        return int(m.group(1)), int(m.group(2))
    m = re.search(r"^([\d.]+)% ATS, n=(\d+)", text or "")
    if m:
        w = round(float(m.group(1)) / 100 * int(m.group(2)))
        return w, int(m.group(2)) - w
    return None, None

def nba_rosters(slate):
    """{slate team name: [[ESPN athlete id, name, points a game], ...]} for the
    NBA teams on today's slate, from the box scores NBA Stats caches
    (data/raw/nba_player_points.json): everyone who played in the team's last
    10 games, best scorers first. Feeds the pick sheet's player-prop picker."""
    from score_slate import _same_team
    games = (slate.get("sports") or {}).get("nba", {}).get("games") or []
    teams = {t for g in games for t in (g.get("away"), g.get("home")) if t}
    if not teams:
        return {}
    try:
        with open(os.path.join(store.REPO_ROOT, "data", "raw", "nba_player_points.json"), encoding="utf-8") as f:
            cache = json.load(f)
    except (OSError, ValueError):
        return {}
    seen = {}  # cache team name -> [box, ...] newest last (event ids grow with time)
    for eid in sorted(cache, key=lambda k: int(k) if str(k).isdigit() else 0):
        for team, box in ((cache[eid] or {}).get("pts") or {}).items():
            seen.setdefault(team, []).append(box)
    out = {}
    for t in teams:
        k = next((x for x in seen if x == t or _same_team(x, t)), None)
        if not k:
            continue
        tot = {}
        for box in seen[k][-10:]:
            for pid, v in box.items():
                if not v:
                    continue
                r = tot.setdefault(pid, [0, 0, v[1]])
                r[0] += 1
                r[1] += v[0] or 0
        out[t] = sorted(([pid, r[2], round(r[1] / r[0], 1)] for pid, r in tot.items()), key=lambda x: -x[2])
    return out


POS_ORDER = {"nfl": ["QB", "RB", "WR", "TE", "FB", "K"], "cfb": ["QB", "RB", "WR", "TE", "FB", "K"],
             "mlb": ["C", "1B", "2B", "3B", "SS", "LF", "CF", "RF", "DH", "OF", "IF", "SP", "RP", "P"],
             "soccer": ["F", "M", "D", "G"]}


def prop_rosters(slate):
    """{sport: {slate team name: [[athlete id, name, tag], ...]}} for the player-
    prop picker: ESPN rosters saved by archive_rosters.py for the slate date
    (tag = position), NBA sorted by points a game from the box-score cache
    (tag = "25.4 ppg"); players who don't play these props' positions last."""
    out = {}
    date_str = slate.get("date")
    nba_ppg = {pid: (name, ppg) for team in nba_rosters(slate).values() for pid, name, ppg in team}
    for sport, block in (slate.get("sports") or {}).items():
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "rosters", f"{sport}.json"), encoding="utf-8") as f:
                teams = (json.load(f).get(date_str) or {}).get("teams") or {}
        except (OSError, ValueError):
            teams = {}
        res = {}
        for g in block.get("games") or []:
            for t in (g.get("away"), g.get("home")):
                if not t or t in res:
                    continue
                rows = [list(r) for r in teams.get(t) or []]
                if sport == "nba":
                    known = {r[0] for r in rows}
                    rows = [[r[0], r[1], f"{nba_ppg[r[0]][1]} ppg" if r[0] in nba_ppg else r[2]] for r in rows]
                    for team_rows in nba_rosters(slate).get(t, []):
                        if team_rows[0] not in known:
                            rows.append([team_rows[0], team_rows[1], f"{team_rows[2]} ppg"])
                    rows.sort(key=lambda r: -float(r[2].split()[0]) if r[2].endswith("ppg") else 1)
                else:
                    order = POS_ORDER.get(sport, [])
                    rows.sort(key=lambda r: (order.index(r[2]) if r[2] in order else len(order), r[1]))
                if rows:
                    res[t] = rows
        if res:
            out[sport] = res
    return out


def load_mypicks():
    out = {}
    for path in sorted(glob.glob(os.path.join(store.REPO_ROOT, "data", "mypicks", "*.json"))):
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
        out[doc["date"]] = doc
    return out


from lib import newclaude as nc_lib  # noqa: E402

NC_SPORT = {"nba": "nba", "ncaam": "ncaab", "ncaaw": "ncaaw"}
NC_STAT = {x[0]: x[2] for x in props_lib.BASKETBALL}


def load_newclaude():
    """{date: doc} of the New Claude model's daily picks files (data/newclaude/,
    docs/models/new_claude.md): a stand-alone research model for the NBA and men's /
    women's college basketball, graded by scripts/grade_newclaude.py."""
    out = {}
    for path in sorted(glob.glob(os.path.join(store.REPO_ROOT, "data", "newclaude", "*.json"))):
        try:
            with open(path, encoding="utf-8") as f:
                doc = json.load(f)
            out[doc["date"]] = doc
        except (OSError, ValueError, KeyError):
            continue
    return out


def nc_label(p):
    """What a New Claude pick bets, in a few words."""
    line = p.get("line")
    if p.get("kind") == "spread":
        return f"{p.get('team')} {line:+g}"
    if p.get("kind") == "total":
        return f"{str(p.get('side')).title()} {line:g}"
    return f"{p.get('player')} {str(p.get('side')).title()} {line:g} {NC_STAT.get(p.get('stat'), p.get('stat'))}"


def newclaude_plays(nc):
    """New Claude's picks as plays: spreads "w": "nc" (no moneyline), totals "nctotal"
    and player props "ncprop" (tl line, tr result, tp profit), $100 flat at the price it
    found. The page counts all three as ONE record, "New Claude" (the user's call,
    2026-12-20), the same in the spread and moneyline views: no "x" on the spread
    plays, so the moneyline view doesn't leave them out."""
    out = []
    for date_str, doc in sorted(nc.items()):
        for p in doc.get("picks") or []:
            if p.get("league") not in NC_SPORT or not isinstance(p.get("line"), (int, float)) or p.get("withdrawn"):
                continue
            res, kind = p.get("result"), p.get("kind")
            play = {"d": date_str, "s": NC_SPORT[p["league"]], "g": f"{p.get('away')} @ {p.get('home')}", "k": nc_label(p),
                    "o": p.get("odds"), "cf": p.get("confidence"), "why": p.get("reason")}
            if isinstance(p.get("awayScore"), (int, float)) and isinstance(p.get("homeScore"), (int, float)):
                play["sc"] = f"{p['awayScore']:g}–{p['homeScore']:g}"
            if kind == "spread":
                play.update({"w": "nc", "k": p.get("team"), "sp": p["line"], "mo": None, "m": None, "mp": None,
                             "a": res if res in ("W", "L", "P") else None, "ap": p.get("profit") if res in ("W", "L", "P") else None})
            else:
                play.update({"w": "nctotal" if kind == "total" else "ncprop", "tl": p["line"]})
                if kind == "prop":
                    play.update({"r": res, "act": p.get("actual")})
                if res in ("W", "L", "P"):
                    play.update({"tr": res, "tp": p.get("profit")})
            if not res:
                play["pd"] = 1
            out.append(play)
    return out


def nc_side(nc, date_str, sport, g):
    """"away" / "home": the side of New Claude's spread pick on that slate game, else
    None (for the "with / against New Claude" rows of the agreement table)."""
    from score_slate import _same_team
    for p in (nc.get(date_str) or {}).get("picks") or []:
        if p.get("kind") != "spread" or NC_SPORT.get(p.get("league")) != sport or p.get("withdrawn"):
            continue
        for a, h, flip in ((g.get("away"), g.get("home"), False), (g.get("home"), g.get("away"), True)):
            if _same_team(a, p.get("away")) and _same_team(h, p.get("home")):
                home = _same_team(p.get("team"), p.get("home")) != flip
                return "home" if home else "away"
    return None


def nc_bet_plays(mypicks):
    """Your bets with or against New Claude's picks (`ncBets` in data/mypicks/, the
    user's ask 2026-12-20) as plays: "w": "myprop" with `nc` = "with" / "against", so
    they count in your record exactly like your props and over/unders (tl line, tr
    result, tp profit times your stake)."""
    out = []
    for date_str, doc in sorted(mypicks.items()):
        for b in (doc.get("ncBets") or {}).values():
            if b.get("league") not in NC_SPORT or not isinstance(b.get("line"), (int, float)):
                continue
            res = b.get("result")
            play = {"d": date_str, "s": NC_SPORT[b["league"]], "w": "myprop", "nc": b.get("way"),
                    "g": f"{b.get('away')} @ {b.get('home')}", "k": nc_label(b), "tl": b["line"], "o": b.get("odds"),
                    "r": res, "act": b.get("actual"), "team": 0}
            if stake(b) != 1:
                play["u"] = stake(b)
            if res in ("W", "L", "P"):
                pr = b.get("profit")
                play.update({"tr": res, "tp": round(pr * stake(b), 2) if isinstance(pr, (int, float)) else pr})
            elif not res:
                play["pd"] = 1
            out.append(play)
    return out


def newclaude_day(nc, slate_date, slate_sports, my_bets=None):
    """The New Claude card for one date (slate payloads, `newClaude`): its picks with
    the reason, confidence, what to recheck and sources, each tagged with the slate
    game it is on (`gid`) when we have that game, plus the section notes and the
    research rows. None when it didn't run that day."""
    doc = nc.get(slate_date)
    if not doc:
        return None
    from score_slate import _same_team
    ids = {}
    for sport, sp in (slate_sports or {}).items():
        for g in sp.get("games") or []:
            ids[(sport, g.get("away"), g.get("home"))] = g.get("id")
    picks = []
    for p in doc.get("picks") or []:
        if p.get("league") not in NC_SPORT or not isinstance(p.get("line"), (int, float)):
            continue
        sport = NC_SPORT[p["league"]]
        gid = next((i for (sp_, a, h), i in ids.items()
                    if sp_ == sport and _same_team(a, p.get("away")) and _same_team(h, p.get("home"))), None)
        picks.append({**{k: p.get(k) for k in ("league", "kind", "away", "home", "time", "team", "side", "player", "playerTeam", "stat",
                                                "line", "odds", "book", "open", "confidence", "reason", "situational", "recheck",
                                                "notes", "sources", "awayScore", "homeScore", "result", "profit", "actual",
                                                "withdrawn", "withdrawnAt", "withdrawnWhy", "update", "checkedAt", "addedAt")},
                      "label": nc_label(p), "gid": gid, "key": nc_lib.pick_key(p),
                      "statLabel": NC_STAT.get(p.get("stat"), p.get("stat"))})
        mine = (my_bets or {}).get(picks[-1]["key"])
        if mine and isinstance(mine.get("line"), (int, float)):
            pr = mine.get("profit")
            picks[-1]["mine"] = {"way": mine.get("way"), "label": nc_label(mine), "line": mine["line"], "odds": mine.get("odds"),
                                 "units": stake(mine), "result": mine.get("result"), "actual": mine.get("actual"),
                                 "profit": round(pr * stake(mine), 2) if isinstance(pr, (int, float)) else None}
    return {"date": slate_date, "at": doc.get("generatedAt"), "updated": doc.get("updatedAt"), "sections": doc.get("sections") or {}, "picks": picks,
            "research": doc.get("research") or []}


def prop_log(mypicks):
    """Every prop of yours (player and team) as plays ("w": "myprop"): they count
    in your record like your over/unders (tl line, tr result, tp profit; a void
    prop has no result)."""
    out = []
    for date_str, doc in sorted(mypicks.items()):
        for p in (doc.get("props") or {}).values():
            sd = props_lib.any_stat_def(p.get("sport", "nba"), p.get("stat"))
            res = p.get("result")
            play = {"d": date_str, "s": p.get("sport", "nba"), "w": "myprop", "g": f"{p.get('away')} @ {p.get('home')}",
                    "k": f"{p.get('player')} {str(p.get('side')).title()} {p.get('line'):g} {sd[2] if sd else p.get('stat')}",
                    "tl": p.get("line"), "o": p.get("odds"), "r": res, "act": p.get("actual"), "why": p.get("reason"),
                    "team": 1 if p.get("kind") == "team" else 0}
            if stake(p) != 1:
                play["u"] = stake(p)
            if res in ("W", "L", "P"):
                pr = p.get("profit")
                play.update({"tr": res, "tp": round(pr * stake(p), 2) if isinstance(pr, (int, float)) else pr})
            elif not res:
                play["pd"] = 1
            out.append(play)
    return out


def blank():
    return {"atsW": 0, "atsL": 0, "atsP": 0, "atsProfit": 0.0, "atsPriced": 0,
            "mlW": 0, "mlL": 0, "mlProfit": 0.0, "mlPriced": 0, "mlSkipped": 0}


def tally(acc, g_result):
    ats, ml = g_result["ats"], g_result["ml"]
    if ats["result"] == "cover":
        acc["atsW"] += 1
    elif ats["result"] == "miss":
        acc["atsL"] += 1
    elif ats["result"] == "push":
        acc["atsP"] += 1
    if ats["profit"] is not None:
        acc["atsProfit"] += ats["profit"]
        acc["atsPriced"] += 1
    if not ml["counted"]:
        acc["mlSkipped"] += 1
    elif ml["result"] == "W":
        acc["mlW"] += 1
    elif ml["result"] == "L":
        acc["mlL"] += 1
    # A moneyline pick the grading rules skip (priced -400 or shorter, or an
    # NFL/CFB/NCAAB dog of 7+) is left out of the profit too, as on the page.
    if ml["counted"] and ml["profit"] is not None:
        acc["mlProfit"] += ml["profit"]
        acc["mlPriced"] += 1


def ledger_side(g):
    if g.get("pick") and g.get("confidence") != "skip" and not g.get("skipped"):
        return side_of(g, g["pick"])
    return None


def alt_side(g):
    if g.get("altPick") and g.get("altConfidence") != "pass":
        return side_of(g, g["altPick"])
    return None


def trend_side(g):
    return side_of(g, g["altTrendFavors"]) if g.get("altTrendFavors") else None


def blowout_side(g):
    return side_of(g, g["altBlowoutFavors"]) if g.get("altBlowoutFavors") else None


def stats_side(g):
    return side_of(g, g["statsFavors"]) if g.get("statsFavors") else None


def nflstats_side(g):
    return side_of(g, g["nflStatsFavors"]) if g.get("nflStatsFavors") else None


def ncaabstats_side(g):
    return side_of(g, g["ncaabStatsFavors"]) if g.get("ncaabStatsFavors") else None


# Storyline veto (the user's call, 2026-11-13): from this date on, a model's
# pick on a game whose storylines lean the other way (the card's weighted
# tally, frozen at the start) sits out -- it counts neither for nor against
# the model anywhere on the page. Your own picks always count. The pick log
# keeps what the pick would have done ("sx"/"sxa"), so the change can be judged.
# The storyline veto ran 2026-11-13 to 2026-11-15 and was removed on
# 2026-11-16 at the user's request (storylines didn't do much better than the
# models): every model pick counts again, those days included. Set a date
# here to turn it back on from that date.
STORY_VETO_FROM = None
STORY_VETO_REMOVED = "2026-11-16"


def story_vetoed(date_str, g, side):
    if not STORY_VETO_FROM or date_str < STORY_VETO_FROM or side not in ("home", "away") or not g.get("storylines"):
        return False
    net = storyline_buckets.net_toward_home(g)
    return (net < 0) if side == "home" else (net > 0)


def trend_pattern_table(plays):
    """The Trend check's four patterns in words, and this season's record against the spread by
    the pattern(s) behind each pick ("C", or "C+D" when both matched), per sport."""
    rec = {}
    for p in plays:
        if p.get("w") != "trend" or not p.get("pt") or p.get("a") not in ("W", "L", "P"):
            continue
        row = rec.setdefault(p["s"], {}).setdefault(p["pt"], {"w": 0, "l": 0, "p": 0, "u": 0.0})
        row[p["a"].lower()] += 1
        row["u"] = round(row["u"] + (p.get("ap") or 0), 2)
    return {"names": {k: {"name": v[0], "what": v[1], "side": v[2]} for k, v in trend_patterns.PATTERNS.items()}, "rec": rec}


def blowout_sign_table(plays):
    """The Blowout check's five signs in words, and this season's record against the spread per sport:
    by how many signs fit ("n") and for picks where each sign was one of them ("s"; these overlap)."""
    rec = {}
    for p in plays:
        if p.get("w") != "blowout" or not p.get("bw") or p.get("a") not in ("W", "L", "P"):
            continue
        by = rec.setdefault(p["s"], {"n": {}, "s": {}})
        for part, k in [("n", str(p["bw"]["n"]))] + [("s", str(k)) for k in p["bw"].get("s") or []]:
            row = by[part].setdefault(k, {"w": 0, "l": 0, "p": 0, "u": 0.0})
            row[p["a"].lower()] += 1
            row["u"] = round(row["u"] + (p.get("ap") or 0), 2)
    return {"names": {k: {"name": v[0], "what": v[1]} for k, v in blowout_signs.SIGNS.items()}, "rec": rec}


# Trend/blowout are only populated on NFL and CFB games, stats only on NBA
# games and nflstats only on NFL games; every other sport's games lack these
# keys entirely so these "models" contribute nothing outside their sport.
MODEL_SIDES = (("ledger", ledger_side), ("alt", alt_side), ("trend", trend_side),
               ("blowout", blowout_side), ("stats", stats_side), ("nflstats", nflstats_side), ("ncaabstats", ncaabstats_side))


_TEAM_GAMES = {}


def _team_games(sport):
    """{ESPN team name: [(date, schedule row)]} this season (from H2H_START), in date order."""
    if sport not in _TEAM_GAMES:
        idx, start = {}, H2H_START.get(sport, "")
        for day, rows in _sched_rows(sport):
            if day < start:
                continue
            for r in rows:
                for t in (r[0], r[1]):
                    idx.setdefault(t, []).append((day, r))
        _TEAM_GAMES[sport] = idx
    return _TEAM_GAMES[sport]


def rest_context(sport, date_str, team, opp):
    """A team's schedule spot around its game vs opp on date_str (ESPN names), for the game notes
    (2026-12-18, the user's ask: days since the last game, and back-to-back games vs the same team):
    rest = days off before the game (0 = played the day before), prevSame = the date of its previous
    game when that was against this opponent too, nextSame = the date of its next game when that is."""
    from datetime import date as _date
    games = _team_games(sport).get(team) or []
    try:
        d0 = _date.fromisoformat(date_str)
    except (TypeError, ValueError):
        return {}
    at = next((i for i, (d, r) in enumerate(games)
               if opp in (r[0], r[1]) and abs((_date.fromisoformat(d) - d0).days) <= 1), None)
    if at is None:
        return {}
    out, day = {}, _date.fromisoformat(games[at][0])
    if at > 0:
        pd, pr = games[at - 1]
        out["rest"] = max(0, (day - _date.fromisoformat(pd)).days - 1)
        if opp in (pr[0], pr[1]):
            out["prevSame"] = pd
    if at + 1 < len(games):
        nd, nr = games[at + 1]
        if opp in (nr[0], nr[1]):
            out["nextSame"] = nd
    return out


# Tag suggestions for the game notes (2026-12-18, the user's ask: "add all of them"): what the
# saved numbers support for each team's night, shown on a finished game's Notes tab for you to
# confirm with a tap. Never saved by itself.
NOTE_REG = {"nba": 4, "ncaab": 2, "nfl": 4, "cfb": 4, "mlb": 9}
NOTE_LEAD = {"nba": 10, "ncaab": 10, "nfl": 10, "cfb": 10, "mlb": 3}        # a lead at a break that counts
NOTE_BLOWOUT = {"nba": 20, "ncaab": 20, "nfl": 21, "cfb": 21, "mlb": 7, "soccer": 3}
NOTE_PERIOD = {"nba": "quarter", "ncaab": "half", "nfl": "quarter", "cfb": "quarter", "mlb": "inning"}
NOTE_BIG_PPG = {"nba": 15, "ncaab": 12}
_PLAYER_GAMES = {}
_REDZONE = {}


def _ordinal(n):
    return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def _player_games(sport, team):
    """[(date, event id, {athlete id: row})] for a team's saved box scores this season, oldest first."""
    key = (sport, team)
    if key not in _PLAYER_GAMES:
        box, out = _box(sport) if sport in BACK_FILES else {}, []
        for d, r in _team_games(sport).get(team) or []:
            if len(r) > 6 and r[5] is not None:
                rows = _box_players(sport, box.get(str(r[4])), team)
                if rows is not None:
                    out.append((d, str(r[4]), rows))
        _PLAYER_GAMES[key] = out
    return _PLAYER_GAMES[key]


def _sched_game(sport, date_str, team, opp):
    """The schedule row of team's game vs opp on date_str (+/- a day), ESPN names, else None."""
    from datetime import date as _date
    try:
        d0 = _date.fromisoformat(date_str)
    except (TypeError, ValueError):
        return None
    for d, r in _team_games(sport).get(team) or []:
        if opp in (r[0], r[1]) and abs((_date.fromisoformat(d) - d0).days) <= 1:
            return r
    return None


# Played / missed strip for the players on a game's injury report (2026-12-22, the user's ask:
# "for players missing or out, can we add a trend showing games they played or missed", "sparkline",
# "a creative way so I know how long someone has been missing visually"). Display only.
OUT_TREND_SPORTS = ("nba", "nfl", "soccer", "ncaab", "cfb", "mlb")
OUT_TREND_MAX = 8      # listed players a team
MLB_TREND_GAMES = 30   # MLB strips cover the team's last 30 games (162 slots don't fit)
CFB_REG_USE = {"QB": 12, "RB": 8, "WR": 3, "TE": 3}   # pass attempts / carries + catches / catches a game
MLB_IDLE_GAMES = 3     # a regular hitter is "not playing lately" after this many straight games missed
NFL_START_SLOTS = (("QB", 1), ("RB", 1), ("WR", 2), ("TE", 1))


def _nfl_usage(p):
    """How much of the offense ran through a player in one game: pass attempts (QB), carries (RB),
    targets, else catches (WR / TE)."""
    g = lambda i: (p[i] or 0) if len(p) > i else 0   # noqa: E731
    return {"QB": g(4), "RB": g(8) + g(11)}.get(p[2], g(14) or g(11))


@functools.lru_cache(maxsize=None)
def _day_roster(sport, date_str):
    """{team: {athlete ids}} from the rosters saved for that day (the last few days are kept), else {}."""
    try:
        with open(os.path.join(store.REPO_ROOT, "data", "raw", "rosters", f"{sport}.json"), encoding="utf-8") as f:
            teams = (json.load(f).get(date_str) or {}).get("teams") or {}
    except (OSError, ValueError):
        return {}
    return {t: {str(p[0]) for p in rows} for t, rows in teams.items()}


def _start_score(known, pid, last_w):
    """How likely a basketball player or MLB hitter is to start tonight: the share of HIS OWN last 10
    games played that he started (so games he missed don't count against him), `last_w` more when he
    started the team's last game, his minutes a game (plate appearances) as the tiebreaker.
    2026-12-23, after Jaylen Brown was left off the 76ers: starts in the team's last 10 games had
    put his fill-ins ahead of him."""
    own = [rows[pid] for rows in reversed(known) if pid in rows and (rows[pid][4] or 0) > 0][:10]
    if not own:
        return 0.0
    last = known[-1].get(pid)
    return (sum(1 for p in own if p[3]) / (len(own) + 1) + (last_w if last and last[3] and (last[4] or 0) > 0 else 0)
            + 0.01 * sum(p[4] or 0 for p in own) / len(own))


_SNAPS = {}


def _plain_name(name):
    words = [w.strip(".,'") for w in (name or "").lower().replace("-", " ").replace("'", "").replace(".", "").split()]
    return " ".join(w for w in words if w and w not in _NAME_SUFFIX)


def _nfl_snaps(team, date_str):
    """{plain name: [position, offense snaps, offense %, defense snaps, defense %, special-teams
    snaps]} for a team's game on date_str (+/- a day) from data/raw/nfl_snaps.json
    (archive_nfl_snaps.py), or None when that game's snap sheet isn't saved."""
    from datetime import date as _date, timedelta as _td
    if not _SNAPS:
        _SNAPS["by"] = {}
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "nfl_snaps.json"), encoding="utf-8") as f:
                for key, rows in (json.load(f).get("games") or {}).items():
                    d, _sep, tm = key.partition("|")
                    _SNAPS["by"].setdefault(tm, {})[d] = {_plain_name(n): r for n, r in rows.items()}
        except (OSError, ValueError):
            pass
    by = _SNAPS["by"].get(team) or {}
    if date_str in by:
        return by[date_str]
    try:
        d0 = _date.fromisoformat(date_str)
    except (TypeError, ValueError):
        return None
    for k in (-1, 1):
        d = (d0 + _td(days=k)).isoformat()
        if d in by:
            return by[d]
    return None


_LINEUPS = {}


def _soccer_squad(eid, team):
    """{athlete id: [id, name, position, started, minutes]} (shaped like an NBA box row) for a club's
    squad in one match from data/raw/soccer_lineups.json (archive_soccer_lineups.py; minutes 0 = on
    the bench, not used), or None when that match's lineup isn't saved."""
    if not _LINEUPS:
        _LINEUPS.update({"names": {}, "games": {}})
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "soccer_lineups.json"), encoding="utf-8") as f:
                _LINEUPS.update(json.load(f))
        except (OSError, ValueError):
            pass
    rows = (_LINEUPS["games"].get(str(eid)) or {}).get(team)
    if not rows:
        return None
    nm = _LINEUPS["names"]
    return {str(r[0]): [str(r[0]), (nm.get(str(r[0])) or [""])[0], (nm.get(str(r[0])) or ["", ""])[1], r[2], r[1]] for r in rows}


def _soccer_line(pos):
    """0 keeper, 1 defender, 2 midfielder, 3 forward, from ESPN's position abbreviation."""
    p = (pos or "").upper().split("-")[0]
    if p == "G":
        return 0
    if p in ("CD", "CB", "LB", "RB", "LWB", "RWB", "SW", "D"):
        return 1
    return 2 if "M" in p else 3


def out_trend(sport, date_str, g, fa, fh, final):
    """{"away"/"home": {"games": [[date, opponent, home flag, team margin, cover margin or None]],
    "players": [...], "starters": [...], "actual": bool}} (NBA, NFL): the team's finished games this
    season before this one, oldest first, and one entry a player -- {"id", "n", "pos", "st", "v", "p",
    "s" / "pc", "now"} with one value a game in "v":
      NBA minutes (0 = didn't play); "p" = his points, "s" = 1 when he started;
      NFL snaps on offense + defense (special teams when that's all he played; None = didn't play);
      "pc" = his share of his unit's snaps (%), "p" = his passing + rushing + receiving yards. From
      the saved snap sheets (_nfl_snaps); a game without one: -2 = in the box score (played, snaps
      not known), None = a player the box scores do list who isn't in this one, else -1;
      soccer minutes (0 = on the bench, not used; None = not in the squad), "s" = 1 when he started,
      from the saved lineups (_soccer_squad); no cover margins (no spread);
      -1 = not known (no box score / snap sheet / lineup saved).
    "now" = the same for this game once it's final.
    "players" = the game's injury report (`injuries`, as it stood before the start; "st" = status).
    "starters" = the possible starters (the user's follow-up the same day): NBA the five who
    start most often when they play, last game's starters first (`_start_score`), who played one of the
    team's last 5 and aren't listed out; NFL QB1, RB1, WR1-2, TE1 by usage a game played over the
    team's last 4 games, played one of its last 2, not listed out. Once the game is final and its box score is saved they
    are the players who did start (NBA) / led each position that day (NFL), "actual" true.
    Soccer has no injury report: "players" = the club's regular starters (started half of its last
    10 matches with a lineup, 3+) who weren't in the squad for its last match, "st" "not in the last
    squad"; "starters" = the eleven with the most starts in its last 5 matches who were in the last
    squad (then last match's starters, then minutes), keeper to forwards; final: who started.
    College and MLB (the user's follow-up, "do the same for mlb and college"):
      NCAAB like the NBA from its saved box scores (games of teams that have been on our slates); no
      injury report, so "players" = regulars (started half of the team's last 10 saved games, 3+, or
      20+ minutes a game in them) who didn't play its last game, "st" "did not play the last game";
      "starters" = `_start_score` (last game's starters first) among those who played the last game.
      CFB has no snap counts: "v" = touches (pass attempts + carries + catches; None = not in the box
      score, which only holds players with a stat), "p" = yards; "players" = the QB1, RB1, WR1-2, TE1
      by use over the 4 games before the last one (in 3+ of them, at CFB_REG_USE a game) who aren't in
      the last box score.
      MLB covers the team's last MLB_TREND_GAMES games ("cap"): hitters "v" = plate appearances
      (AB + BB, 1 at least; None = didn't play), "p" = hits, "s" = started; pitchers ("pit": 1) "v" =
      outs, "p" = runs allowed, "s" = started. "players" = the game's `injuries` when saved, else
      regular hitters (started half of those games, 10+) who missed the last MLB_IDLE_GAMES+;
      "starters" = the probable starting pitcher (`probables`) and the nine hitters with the
      best `_start_score` who played one of the last 5; final: who started.
    "inf": 1 on a side whose "players" were worked out this way instead of read from an injury report.
    fa / fh = ESPN names."""
    if sport not in OUT_TREND_SPORTS:
        return None
    inj = g.get("injuries") or {}
    NB, SC, ML, CF = sport in ("nba", "ncaab"), sport == "soccer", sport == "mlb", sport == "cfb"
    box, names = ({} if SC else _box(sport)), ({} if SC else _team_names(sport))
    MIN = NB or SC      # minutes with a started flag
    out = {}
    for side, T, O in (("away", fa, fh), ("home", fh, fa)):
        listed = {str(k): str(v).lower() for k, v in (inj.get(side) or {}).items()}
        ton = _sched_game(sport, date_str, T, O)
        teid = str(ton[4]) if ton else None
        tg = [(d, r) for d, r in _team_games(sport).get(T) or []
              if d <= date_str and str(r[4]) != teid and len(r) > 6 and r[5] is not None]
        if ton is None:
            tg = [(d, r) for d, r in tg if d < date_str]
        if not tg:
            continue
        if ML:
            tg = tg[-MLB_TREND_GAMES:]
        pit_of = lambda eid: ({str(p[0]): p for p in ((box.get(str(eid)) or {}).get("pit") or {}).get(T) or []}   # noqa: E731
                              if ML and box.get(str(eid)) else None)
        games, rowsets, snapsets, pitsets = [], [], [], []
        for d, r in tg:
            home = r[1] == T
            mg = (r[6] - r[5]) if home else (r[5] - r[6])
            hsp = _closing(sport, r[4])[0]
            cov = None if hsp is None else round(mg + (hsp if home else -hsp), 1)
            games.append([d, r[0] if home else r[1], 1 if home else 0, mg, cov])
            rowsets.append(_soccer_squad(r[4], T) if SC else _box_players(sport, box.get(str(r[4])), T))
            snapsets.append(_nfl_snaps(T, d) if sport == "nfl" else None)
            pitsets.append(pit_of(r[4]))
        trow = (_soccer_squad(teid, T) if SC else _box_players(sport, box.get(teid), T)) if (final and teid) else None
        tsnap = _nfl_snaps(T, date_str) if (sport == "nfl" and final) else None
        tpit = pit_of(teid) if (final and teid) else None
        known = [rows for rows in rowsets if rows is not None]
        inferred = SC or CF or sport == "ncaab" or (ML and not inj)
        pitchers = set()
        if ML:
            np_, nb_ = {}, {}
            for rows, pits in zip(rowsets, pitsets):
                for pid in pits or {}:
                    np_[pid] = np_.get(pid, 0) + 1
                for pid, p in (rows or {}).items():
                    if (p[4] or 0) + (p[9] or 0) > 0:
                        nb_[pid] = nb_.get(pid, 0) + 1
            pitchers = {pid for pid, k in np_.items() if k >= nb_.get(pid, 0)}
            pitchers |= {pid for pid in (tpit or {}) if pid not in nb_}
        if inferred and not known:
            continue
        if sport == "ncaab":
            st_n, mins = {}, {}
            for rows in known[-10:]:
                for pid, p in rows.items():
                    if (p[4] or 0) > 0:
                        st_n[pid] = st_n.get(pid, 0) + (1 if p[3] else 0)
                        mins.setdefault(pid, []).append(p[4])
            need = max(3, (min(10, len(known)) + 1) // 2)
            listed = {pid: "did not play the last game" for pid, m in mins.items()
                      if pid not in known[-1] and (st_n[pid] >= need or (len(m) >= 3 and sum(m) / len(m) >= 20))}
        elif CF:
            listed, use = {}, {}
            for rows in known[-5:-1]:
                for pid, p in rows.items():
                    u = use.setdefault(pid, [p[2], 0.0, 0])
                    u[1] += _nfl_usage(p)
                    u[2] += 1
            for P, top in NFL_START_SLOTS:
                c = sorted(((u, pid) for pid, (pp, u, k) in use.items() if pp == P and u > 0 and k >= 2), reverse=True)
                for u, pid in c[:top]:
                    # a real regular: in 3 of those 4 box scores and enough of the ball that a blank
                    # box score means he sat (a two-catch receiver is shut out too often to say)
                    if pid not in known[-1] and use[pid][2] >= 3 and u / use[pid][2] >= CFB_REG_USE[P]:
                        listed[pid] = "not in the last box score"
        elif ML and inferred:
            st_n = {}
            for rows in known:
                for pid, p in rows.items():
                    if p[3]:
                        st_n[pid] = st_n.get(pid, 0) + 1
            listed = {pid: "not playing lately" for pid, k in st_n.items()
                      if len(known) >= 10 and k >= len(known) / 2 and pid not in pitchers
                      and not any(pid in rows for rows in known[-MLB_IDLE_GAMES:])}
        if SC:
            starts = {}
            for rows in known[-10:]:
                for pid, p in rows.items():
                    if p[3]:
                        starts[pid] = starts.get(pid, 0) + 1
            need = max(3, (min(10, len(known)) + 1) // 2)
            listed = {pid: "not in the last squad" for pid, n in starts.items() if n >= need and pid not in known[-1]}

        def val(rows, snaps, pid, key, skill, pits=None):
            """(value, points / yards / hits, started flag / snap %) for one game."""
            p = rows.get(pid) if rows else None
            if ML:
                if rows is None:
                    return -1, None, 0
                if pid in pitchers:
                    q = (pits or {}).get(pid)
                    return (None, None, 0) if q is None else (max(1, int(q[3] or 0)), round(q[5] or 0), 1 if q[2] else 0)
                if p is None:
                    return None, None, 0
                return max(1, round((p[4] or 0) + (p[9] or 0))), round(p[6] or 0), 1 if p[3] else 0
            if CF:
                if rows is None:
                    return -1, None, None
                if p is None:
                    return None, None, None
                touches = sum((p[i] or 0) for i in (4, 8, 11) if len(p) > i)
                return max(1, round(touches)), round(sum((p[i] or 0) for i in (5, 9, 12) if len(p) > i)), None
            if NB:
                if rows is None:
                    return -1, None, 0
                if p is None or not (p[4] or 0):
                    return 0, None, 0
                return round(p[4]), round(p[5] or 0), 1 if p[3] else 0
            if SC:
                if rows is None:
                    return -1, None, 0
                if p is None:
                    return None, None, 0
                return int(p[4] or 0), None, 1 if p[3] else 0
            yds = round(sum((p[i] or 0) for i in (5, 9, 12) if len(p) > i)) if p else None
            if snaps is not None:
                sn = snaps.get(key)
                if sn and (sn[1] + sn[3] + sn[5]) > 0:
                    return (sn[1] + sn[3]) or sn[5], yds, max(sn[2], sn[4]) or None
                return (-2 if p else None), yds, None
            if p:
                return -2, yds, None
            return (None if (skill and rows is not None) else -1), None, None

        def entry(pid, st):
            name = (names.get(T) or {}).get(pid) or next((rows[pid][1] for rows in reversed(known + ([trow] if trow else [])) if pid in rows), None)
            if not name:
                return None, 0
            key, skill = _plain_name(name), any(pid in rows for rows in known)
            vp = [val(rows, sn, pid, key, skill, pits) for rows, sn, pits in zip(rowsets, snapsets, pitsets)]
            v = [x[0] for x in vp]
            played = [x for x in v if x is not None and x > 0]
            pos = next((rows[pid][2] for rows in reversed(known + ([trow] if trow else [])) if pid in rows), "")
            if ML and pid in pitchers:
                pos = "P"
            if not pos and sport == "nfl":
                pos = next((sn[key][0] for sn in reversed(snapsets) if sn and key in sn), "")
            e = {"id": pid, "n": name, "pos": pos, "st": st, "v": v}
            if not SC:
                e["p"] = [x[1] for x in vp]
            if NB:                                  # rebounds and assists a game when he plays
                on = [rows[pid] for rows in known if pid in rows and (rows[pid][4] or 0) > 0]
                if on:
                    e["ra"] = [round(sum(p[i] or 0 for p in on) / len(on), 1) for i in (6, 7)]
            if not CF:
                e["s" if (MIN or ML) else "pc"] = [x[2] for x in vp]
            if ML and pid in pitchers:
                e["pit"] = 1
            if final and (trow is not None or tsnap is not None):
                e["now"] = val(trow, tsnap, pid, key, skill, tpit)[0]
            return e, (sum(played) / len(played) if played else 0)

        players = []
        for pid, st in listed.items():
            e, avg = entry(pid, st)
            if e:
                players.append((0 if st in BACK_OUT else 1, -avg, e))
        players.sort(key=lambda x: x[:2])
        res = {"games": games}
        if players:
            res["players"] = [e for _a, _b, e in players[:OUT_TREND_MAX]]
            if inferred and not SC:
                res["inf"] = 1
        if ML:
            res["cap"] = MLB_TREND_GAMES

        ids, actual = [], False
        if trow:                                   # the game is final: who did start
            if MIN:
                ids = [pid for pid, p in trow.items() if p[3] and (p[4] or 0) > 0]
            elif ML:
                ids = [pid for pid, q in (tpit or {}).items() if q[2]][:1] + [pid for pid, p in trow.items() if p[3] and pid not in pitchers]
            else:
                for P, top in NFL_START_SLOTS:
                    c = sorted(((_nfl_usage(p), pid) for pid, p in trow.items() if p[2] == P), reverse=True)
                    ids += [pid for u, pid in c[:top] if u > 0]
            actual = bool(ids)
        if not ids and known:
            ros = _day_roster(sport, date_str).get(T) if sport in ("nba", "nfl", "mlb") else None
            # out, or no longer on the team (traded / waived: not on that day's saved roster)
            is_out = lambda pid: listed.get(pid) in BACK_OUT or bool(ros and pid not in ros)   # noqa: E731
            if ML:
                prob = (g.get("probables") or {}).get(side)
                if prob and prob[0]:
                    ids.append(str(prob[0]))
                    pitchers.add(str(prob[0]))
                cand = {}
                for rows in known[-10:]:
                    for pid, p in rows.items():
                        if p[3] and pid not in pitchers:
                            cand[pid] = cand.get(pid, 0) + 1
                ok = [pid for pid in cand if not is_out(pid) and any(pid in rows for rows in known[-5:])]
                ids += sorted(ok, key=lambda pid: -_start_score(known, pid, 0.15))[:9]
            elif MIN:
                one = SC or sport == "ncaab"     # no injury report: he has to have been there last time
                last10, last5 = (known[-5:] if SC else known[-10:], known[-1:]) if one else (known[-10:], known[-5:])
                cand = {}
                for rows in last10:
                    for pid, p in rows.items():
                        if (p[4] or 0) > 0:
                            c = cand.setdefault(pid, [0, 0, 0.0])
                            c[0] += 1 if p[3] else 0
                            c[2] += p[4] or 0
                for pid, p in known[-1].items():
                    if pid in cand and p[3] and (p[4] or 0) > 0:
                        cand[pid][1] = 1
                ok = [pid for pid in cand if not is_out(pid)
                      and any(pid in rows and (SC or (rows[pid][4] or 0) > 0) for rows in last5)]
                if SC:
                    ids = sorted(ok, key=lambda pid: tuple(-x for x in cand[pid]))[:11]
                else:
                    ids = sorted(ok, key=lambda pid: -_start_score(known, pid, 1.0 if one else 0.5))[:5]
            else:
                last4, last2 = known[-4:], (known[-1:] if CF else known[-2:])
                use = {}
                for rows in last4:
                    for pid, p in rows.items():
                        u = use.setdefault(pid, [p[2], 0.0, 0])
                        u[1] += _nfl_usage(p)
                        u[2] += 1
                if not CF:                       # NFL: use a game he played, so a missed week doesn't count against him
                    for u in use.values():
                        u[1] /= u[2]
                for P, top in NFL_START_SLOTS:
                    c = sorted(((u, pid) for pid, (pp, u, _k) in use.items() if pp == P and u > 0 and not is_out(pid)
                                and any(pid in rows for rows in last2)), reverse=True)
                    ids += [pid for _u, pid in c[:top]]
        starters = []
        for pid in ids:
            e, avg = entry(pid, listed.get(pid, ""))
            if e:
                starters.append((-avg if NB else 0, e))
        if NB:
            starters.sort(key=lambda x: x[0])
        elif SC:
            starters.sort(key=lambda x: _soccer_line(x[1]["pos"]))
        if starters:
            res["starters"] = [e for _a, e in starters]
            if actual:
                res["actual"] = True
        if len(res) > 1:
            out[side] = res
    return out or None


def note_suggest(sport, date_str, g, fa, fh, poss=None):
    """{"away": [[tag, reason, player or None], ...], "home": [...], "names": {"away": [...], "home": [...]}}
    for a finished game: tags the saved numbers support (period scores from the schedule file, the
    team box score, the player box scores, NFL red-zone trips, soccer's saved goals and cards) and
    each team's regulars' names for the big-player tags' name box. fa / fh = ESPN names of the
    slate's away / home team; poss = the game's saved possession chart (soccer cards and penalties)."""
    out = {"away": [], "home": []}
    names = {}
    sa, sh = g.get("awayScore"), g.get("homeScore")
    if sa is None or sh is None:
        return None
    r = _sched_game(sport, date_str, fa, fh)
    eid = str(r[4]) if r and len(r) > 4 else None
    per = {}
    if r and len(r) > 8 and r[7] and r[8]:
        per = {r[0]: r[7], r[1]: r[8]}
    reg, lead_min, pname = NOTE_REG.get(sport), NOTE_LEAD.get(sport), NOTE_PERIOD.get(sport, "period")
    _yards_turnovers(sport, eid, fa, fh)            # loads _TEAM_BOX[sport]
    tbox = _TEAM_BOX.get(sport, {}).get(eid) or {}
    if sport == "nfl" and "nfl" not in _REDZONE:
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "nfl_redzone.json"), encoding="utf-8") as f:
                _REDZONE["nfl"] = json.load(f)
        except (OSError, ValueError):
            _REDZONE["nfl"] = {}
    for side, me, opp, mine, theirs in (("away", fa, fh, sa, sh), ("home", fh, fa, sh, sa)):
        S = out[side]
        add = lambda k, why, who=None: S.append([k, why, who])   # noqa: E731
        won, lost, margin = mine > theirs, mine < theirs, mine - theirs
        pm, po = per.get(me), per.get(opp)
        cum = []
        if pm and po and reg and len(pm) >= reg and len(po) >= reg:
            t = 0
            for a, b in zip(pm[:reg], po[:reg]):
                t += a - b
                cum.append(t)
            breaks = cum[:-1]                       # the margin after each period but the last
            if len(pm) > reg or len(po) > reg:
                add("ot", "extra innings" if sport == "mlb" else "went to overtime")
            if breaks:
                hi, lo = max(breaks), min(breaks)
                if lost and hi >= lead_min:
                    add("blew", f"led by {hi:.0f} after the {_ordinal(breaks.index(hi) + 1)} {pname}")
                if won and lo <= -lead_min:
                    add("comeback", f"trailed by {-lo:.0f} after the {_ordinal(breaks.index(lo) + 1)} {pname}")
                if sport != "mlb" and cum[0] <= -10:
                    add("slow", f"lost the 1st {pname} by {-cum[0]:.0f}")
                if lost and sport in ("nba", "nfl", "cfb") and breaks[-1] > 0:
                    add("late", f"led by {breaks[-1]:.0f} going into the 4th quarter")
                if lost and sport == "mlb" and len(cum) >= 6 and cum[5] > 0:
                    add("bullpen", f"led by {cum[5]:.0f} after six innings")
                if won and margin >= NOTE_BLOWOUT.get(sport, 99) and lo > 0:
                    add("blowout", f"won by {margin:.0f}, ahead at every break")
        elif won and margin >= NOTE_BLOWOUT.get(sport, 99):
            add("blowout", f"won by {margin:.0f}")
        a, b = tbox.get(me), tbox.get(opp)
        if sport in ("nba", "ncaab") and isinstance(a, list) and isinstance(b, list):
            if a[1] is not None and b[1] is not None and a[1] - b[1] >= 5:
                add("tov", f"{a[1]:.0f} turnovers to {b[1]:.0f}")
            if a[0] is not None and b[0] is not None and a[0] - b[0] <= -10:
                add("boards", f"out-rebounded {a[0]:.0f}-{b[0]:.0f}")
            if len(a) > 6 and a[6] and len(b) > 6 and b[6] and None not in list(a[6][:4]) + list(b[6][:4]):
                tpm, tpa = a[6][2], a[6][3]
                if tpa >= 20 and tpm / tpa >= 0.42:
                    add("hot", f"{tpm:.0f} of {tpa:.0f} on 3s ({100 * tpm / tpa:.0f}%)")
                if tpa >= 20 and tpm / tpa <= 0.27:
                    add("cold", f"{tpm:.0f} of {tpa:.0f} on 3s ({100 * tpm / tpa:.0f}%)")
                if b[6][1] - a[6][1] >= 12:
                    add("fouls", f"{b[6][1]:.0f} free throws for the other side to {a[6][1]:.0f}")
        if sport in ("nfl", "cfb") and isinstance(a, list) and isinstance(b, list):
            if a[1] is not None and b[1] is not None and a[1] - b[1] >= 2:
                add("tov", f"{a[1]:.0f} turnovers to {b[1]:.0f}")
        if sport == "nfl" and r:
            rz = (_REDZONE.get("nfl", {}).get(eid) or {}).get("a" if r[0] == me else "h")
            if rz and rz[1] >= 3 and 3 * rz[0] <= rz[1]:
                add("redzone", f"{rz[0]} touchdown{'s' if rz[0] != 1 else ''} on {rz[1]} red-zone trips")
        if sport == "soccer" and poss:
            evs = [ev for ev in poss.get("g") or [] if len(ev) > 4]   # [window, a|h, minute, player, g|pen|og|r]
            for ev in evs:
                if ev[1] == side[0]:
                    if ev[4] == "r":
                        add("redcard", f"{ev[3]} sent off ({ev[2]})", None)
                    elif ev[4] == "pen":
                        add("pen", f"{ev[3]} scored from the spot ({ev[2]})")
            goals = [ev for ev in evs if ev[4] != "r"]
            if goals and sum(1 for ev in goals if ev[1] == side[0]) == mine and len(goals) == mine + theirs:
                f = a_ = 0                               # the score as each goal went in
                best = worst = 0
                at_best = at_worst = ""
                late = None
                for ev in goals:
                    was = f - a_
                    if ev[1] == side[0]:
                        f += 1
                    else:
                        a_ += 1
                        m_ = re.match(r"(\d+)", str(ev[2]))
                        if m_ and int(m_.group(1)) >= 85 and was >= 0:
                            late = ev
                    if f - a_ > best:
                        best, at_best = f - a_, f"{f}-{a_}"
                    if f - a_ < worst:
                        worst, at_worst = f - a_, f"{a_}-{f}"
                if best > 0 and not won:
                    add("blew", f"led {at_best}, finished {mine:.0f}-{theirs:.0f}")
                if worst < 0 and not lost:
                    add("comeback", f"trailed {at_worst}, finished {mine:.0f}-{theirs:.0f}")
                if late and not won:
                    add("late", f"conceded in the {late[2]} minute ({late[3]})".replace("' minute", "th minute").replace("'+", "+").replace("'", ""))
        if sport == "mlb" and eid:
            mb = _box("mlb").get(eid) or {}
            pit = (mb.get("pit") or {}).get(me) or []     # [id, name, starter, outs, H, R, ER, BB, K]
            bat = (mb.get("bat") or {}).get(me) or []     # [id, name, pos, starter, AB, R, H, RBI, HR, BB, K]
            sp_ = next((x for x in pit if x[2]), None)
            inn = lambda o: f"{int(o // 3)}{'.' + str(int(o % 3)) if o % 3 else ''}"   # noqa: E731
            if sp_ and sp_[3] <= 9 and sp_[5] >= 3:
                add("spout", f"{sp_[1]} gone after {inn(sp_[3])} innings, {sp_[5]:.0f} runs")
            pen_runs = sum(x[5] or 0 for x in pit if not x[2])
            if lost and pen_runs >= 4:
                add("bullpen", f"relievers gave up {pen_runs:.0f} runs")
            if won and sp_ and sp_[3] >= 21 and sp_[5] <= 1:
                add("star", f"{sp_[1]}: {inn(sp_[3])} innings, {sp_[5]:.0f} run{'s' if sp_[5] != 1 else ''}")
            elif won:
                big = max(bat, key=lambda x: (x[8] or 0) * 2 + (x[7] or 0), default=None)
                if big and ((big[8] or 0) >= 2 or (big[7] or 0) >= 4):
                    add("star", f"{big[1]}: {big[8] or 0:.0f} HR, {big[7] or 0:.0f} RBI")
            names[side] = ([sp_[1]] if sp_ else []) + [x[1] for x in bat if x[3]][:10]
        if sport in ("nba", "ncaab", "nfl", "cfb"):
            games = _player_games(sport, me)
            before = [(d, rows) for d, _e, rows in games if d < date_str and _e != eid]
            now = next((rows for d, e, rows in games if e == eid), None)
            regs = sorted(_regulars(sport, before), key=lambda x: -x[0]) if len(before) >= 3 else []
            recent = {pid for _d, rows in before[-15:] for pid in rows}
            regs = [x for x in regs if x[1] in recent]
            names[side] = [x[2] for x in regs][:14] or ([p[1] for p in now.values()][:14] if now else [])
            if now is not None and regs:
                missing = [x for x in regs if x[1] not in now]
                if sport in ("nba", "ncaab"):
                    big = [x for x in missing if x[0] >= NOTE_BIG_PPG[sport] and x in regs[:3]]
                    if big:
                        add("bigout", f"{big[0][2]} ({big[0][0]:.1f} points a game) did not play", big[0][2])
                    if len(missing) >= 2:
                        add("short", f"{len(missing)} regulars out: " + ", ".join(x[2] for x in missing[:4]))
                    if abs(margin) < 20:
                        for x in regs:
                            pid = x[1]
                            row = now.get(pid)
                            avg = sum((rows[pid][4] or 0) for _d, rows in before if pid in rows) / max(1, sum(1 for _d, rows in before if pid in rows))
                            if row and avg >= 28 and (row[4] or 0) <= 15:
                                add("lostbig", f"{x[2]} played {row[4] or 0:.0f} minutes (averages {avg:.0f})", x[2])
                                break
                else:
                    qb = [x for x in missing if x[3].startswith("QB") and x[0] >= 120]   # a real starter: 120+ pass yds a game
                    if qb:
                        add("backupqb", f"{qb[0][2]} ({qb[0][3]}) did not play", None)
                        add("bigout", f"{qb[0][2]} did not play", qb[0][2])
                    else:
                        rb = [x for x in missing if x[3].startswith("RB") and x[0] >= 50]
                        if rb:
                            add("bigout", f"{rb[0][2]} ({rb[0][3]}) did not play", rb[0][2])
            if now is not None and sport in ("nba", "ncaab"):
                top = max(now.values(), key=lambda p: p[5] or 0, default=None)
                if top and (top[5] or 0) >= (35 if sport == "nba" else 30):
                    add("star" if won else "nohelp", f"{top[1]} scored {top[5]:.0f}")
                onow = next((rows for d, e, rows in _player_games(sport, opp) if e == eid), None)
                if won and onow is not None:
                    bench = sum(p[5] or 0 for p in now.values() if not p[3])
                    obench = sum(p[5] or 0 for p in onow.values() if not p[3])
                    if bench - obench >= 20:
                        add("bench", f"bench points {bench:.0f} to {obench:.0f}")
    names = {k: v for k, v in names.items() if v}
    for side in ("away", "home"):                    # one suggestion a tag
        seen = set()
        out[side] = [x for x in out[side] if not (x[0] in seen or seen.add(x[0]))]
    if not out["away"] and not out["home"] and not names:
        return None
    if names:
        out["names"] = names
    return out


_NOTE_IDX = {}


def last_notes(all_docs, mypicks, sport, date_str, g, fa, fh):
    """{"away": {...}, "home": {...}}: your latest saved note on each team from a game before
    date_str (the user's ask, 2026-12-18: your last note on tonight's card): d date, o opponent,
    hm 1 when it was at home, sc [its score, the opponent's], t text, g its tags, og the
    opponent's tags, w the players named on its tags, sn seen-it-coming, lz the next-time line,
    ago = games the team has played since (0 = it was its last game), n = notes saved on it."""
    key = id(mypicks)
    if _NOTE_IDX.get("key") != key:
        games = {}
        for sp, docs in all_docs.items():
            for d, doc in docs:
                for x in doc.get("games", []):
                    games[game_id(sp, d, x)] = x
        idx = {}
        for d, doc in sorted(mypicks.items()):
            for gid, n in (doc.get("notes") or {}).items():
                x = games.get(gid)
                if not x:
                    continue
                for side, other in (("away", "home"), ("home", "away")):
                    e = {"d": d, "id": gid, "o": x.get(other), "hm": int(side == "home"), "t": n.get("text") or "",
                         "g": (n.get("tags") or {}).get(side) or [], "og": (n.get("tags") or {}).get(other) or [],
                         "w": (n.get("who") or {}).get(side) or {}, "sn": n.get("seen") or "", "lz": n.get("next") or ""}
                    if x.get("awayScore") is not None and x.get("homeScore") is not None:
                        e["sc"] = [x[f"{side}Score"], x[f"{other}Score"]]
                    idx.setdefault((n.get("sport"), x.get(side)), []).append(e)
        _NOTE_IDX.clear()
        _NOTE_IDX.update({"key": key, "idx": idx})
    out = {}
    for side, team, full in (("away", g.get("away"), fa), ("home", g.get("home"), fh)):
        rows = [e for e in _NOTE_IDX["idx"].get((sport, team), []) if e["d"] < date_str]
        if not rows:
            continue
        e = dict(rows[-1])
        e["n"] = len(rows)
        e["ago"] = sum(1 for d, r in _team_games(sport).get(full) or [] if e["d"] < d < date_str)
        out[side] = e
    return out


def note_pick(sport, mine, date_str, gid, g):
    """Your side pick and over/under on a game, graded at the line you took, for its note:
    {"s": {"side", "team", "sp", "r": W/L/P}, "o": {"side", "line", "r"}} (r missing until final)."""
    out = {}
    final = g.get("awayScore") is not None and g.get("homeScore") is not None
    p = (mine.get("picks") or {}).get(gid)
    if p and p.get("side") in ("away", "home", "draw"):
        e = {"side": p["side"], "team": "Draw" if p["side"] == "draw" else g.get(p["side"])}
        if isinstance(p.get("spread"), (int, float)):
            e["sp"] = p["spread"]
        if final:
            res = grade(sport, mine_view(g, p), p["side"])
            ats = (res.get("ats") or {}).get("result")
            r = {"cover": "W", "miss": "L", "push": "P"}.get(ats) or (res.get("ml") or {}).get("result")
            if r:
                e["r"] = r
        out["s"] = e
    t = (mine.get("totals") or {}).get(gid)
    if t and t.get("side") in ("over", "under") and isinstance(t.get("line"), (int, float)):
        e = {"side": t["side"], "line": t["line"]}
        if final:
            e["r"] = grade_total(g, t["side"], t["line"], t.get("odds"))["result"]
        out["o"] = e
    return out


NOTE_TODO_DAYS = 21
NOTE_TODO_MAX = 40


def note_todo(all_docs, mypicks):
    """Finished games you had a pick, over/under or prop on in the last NOTE_TODO_DAYS days that
    have no note yet, newest first, for the Game notes section's "still to note" list:
    [{d, s, id, a, h, sc, mp}]."""
    from datetime import date as _date, timedelta as _td
    by_game = {}
    for sport, docs in all_docs.items():
        for date_str, doc in docs:
            for g in doc.get("games", []):
                if is_final(doc, g) and g.get("awayScore") is not None and g.get("homeScore") is not None:
                    by_game[game_id(sport, date_str, g)] = (sport, g)
    dates = sorted(mypicks)
    if not dates:
        return []
    floor = (_date.fromisoformat(max(max(dates), max((d for docs in all_docs.values() for d, _ in docs), default=dates[-1]))) - _td(days=NOTE_TODO_DAYS)).isoformat()
    out = []
    for d in reversed(dates):
        if d < floor:
            break
        doc = mypicks[d]
        ids = list(doc.get("picks") or {}) + list(doc.get("totals") or {})
        ids += [p.get("gameId") for p in (doc.get("props") or {}).values() if isinstance(p, dict)]
        for gid in dict.fromkeys(i for i in ids if i):
            if gid in (doc.get("notes") or {}) or gid not in by_game:
                continue
            sport, g = by_game[gid]
            row = {"d": d, "s": sport, "id": gid, "a": g.get("away"), "h": g.get("home"), "sc": [g["awayScore"], g["homeScore"]]}
            mp = note_pick(sport, doc, d, gid, g)
            if mp:
                row["mp"] = mp
            out.append(row)
    return out[:NOTE_TODO_MAX]


def note_rows(all_docs, mypicks):
    """Your notes on finished games (data/mypicks `notes`, 2026-12-18), every date, for the pick
    sheet's "Game notes" section: the game, its score and spread, your text and tags, and each
    team's next game (date, opponent, margin once played, its closing spread) so a tag can be
    read against what the team did next."""
    by_game = {}
    for sport, docs in all_docs.items():
        for date_str, doc in docs:
            for g in doc.get("games", []):
                by_game[game_id(sport, date_str, g)] = (sport, date_str, g)

    def slate_spread(sport, day, fa, fh):
        for d, doc in all_docs.get(sport, []):
            if d != day:
                continue
            for g in doc.get("games", []):
                if _name_fit(fa, g.get("away") or "") and _name_fit(fh, g.get("home") or ""):
                    v = g.get("statsSpread") if sport == "nba" and g.get("statsSpread") is not None else g.get("homeSpread")
                    return v if isinstance(v, (int, float)) else None
        return None

    def next_game(sport, date_str, team):
        for day, rows in _sched_rows(sport):
            if day <= date_str:
                continue
            for r in rows:
                if team not in (r[0], r[1]):
                    continue
                home = r[1] == team
                out = {"d": day, "o": r[0] if home else r[1], "h": int(home)}
                if len(r) >= 7 and r[5] is not None and r[6] is not None:
                    out["m"] = (r[6] - r[5]) if home else (r[5] - r[6])
                sp = _closing(sport, r[4])[0] if len(r) > 4 else None
                if sp is None:
                    sp = slate_spread(sport, day, r[0], r[1])
                if sp is not None:
                    out["sp"] = sp if home else -sp
                try:
                    from datetime import date as _date
                    out["rest"] = max(0, (_date.fromisoformat(day) - _date.fromisoformat(date_str)).days - 1)
                except ValueError:
                    pass
                return out
        return None

    rows = []
    for date_str, doc in sorted(mypicks.items()):
        for gid, n in (doc.get("notes") or {}).items():
            if gid not in by_game:
                continue
            sport, _d, g = by_game[gid]
            row = {"d": date_str, "s": sport, "id": gid, "a": g.get("away"), "h": g.get("home"),
                   "t": n.get("text") or "", "g": n.get("tags") or {}, "at": n.get("at")}
            if g.get("awayScore") is not None and g.get("homeScore") is not None:
                row["sc"] = [g["awayScore"], g["homeScore"]]
            sp = g.get("statsSpread") if sport == "nba" and g.get("statsSpread") is not None else g.get("homeSpread")
            if isinstance(sp, (int, float)):
                row["sp"] = sp
            for k, v in (("w", n.get("who")), ("sn", n.get("seen")), ("lz", n.get("next"))):
                if v:
                    row[k] = v
            mp = note_pick(sport, doc, date_str, gid, g)
            if mp:
                row["mp"] = mp
            fa, fh = resolve_teams(sport, date_str, g.get("away"), g.get("home"))
            row["nx"] = {side: nx for side, nx in (("away", next_game(sport, date_str, fa)), ("home", next_game(sport, date_str, fh))) if nx}
            for side, opp in (("away", fh), ("home", fa)):   # the next game is against the same team again
                if side in row["nx"] and row["nx"][side]["o"] == opp:
                    row["nx"][side]["same"] = 1
            row["rs"] = {"away": rest_context(sport, date_str, fa, fh), "home": rest_context(sport, date_str, fh, fa)}
            rows.append(row)
    return rows


def slate_payload(all_docs, mypicks, slate_date, with_rosters=True):
    """Everything the slate section of the pick sheet shows for one date: its
    games (with results once final), your picks, over/unders and props on it,
    and the trend charts as they stood going into that date. The latest date
    goes in data.json; past dates are written to slates/<date>.json for the
    sheet's date picker."""
    slate = {"date": slate_date, "weekday": None, "sports": {}}
    for sport, docs in all_docs.items():
        for date_str, doc in docs:
            if date_str != slate_date:
                continue
            slate["weekday"] = doc.get("weekday") or slate["weekday"]
            games = []
            for g in doc.get("games", []):
                row = {k: g.get(k) for k in SLATE_FIELDS}
                row["id"] = game_id(sport, date_str, g)
                row["final"] = is_final(doc, g)
                # Each team's record going into the game (the card's team rows; the user's ask).
                fa, fh = _record_names(sport, date_str, g.get("away"), g.get("home"))
                row["awayRec"], row["homeRec"] = season_record(sport, date_str, fa), season_record(sport, date_str, fh)
                if row["final"]:   # the Notes tab's schedule line: days off, straight games vs the same team
                    rc = {"away": rest_context(sport, date_str, fa, fh), "home": rest_context(sport, date_str, fh, fa)}
                    if rc["away"] or rc["home"]:
                        row["restCtx"] = rc
                ln = last_notes(all_docs, mypicks, sport, date_str, g, fa, fh)   # your last note on each team
                if ln:
                    row["lastNote"] = ln
                venue = neutral_of(sport, date_str, g.get("away"), g.get("home"))
                if venue is not None or g.get("neutral"):
                    row["neutral"] = True
                    row["venue"] = venue or None
                ic = injury_check(sport, date_str, g)
                if ic:
                    row["injCheck"] = ic
                ot = out_trend(sport, date_str, g, fa, fh, row["final"])
                if ot:
                    row["outTrend"] = ot
                tp = trend_patterns.matched(g)
                if tp:
                    row["trendPat"] = tp   # which last-game pattern(s) the Trend check matched
                bw = blowout_signs.matched(sport, date_str, g)
                if bw:
                    row["blowSigns"] = bw   # which of the Blowout check's five signs fit
                if sport in POSS_FILES and row["final"]:
                    pz = soccer_poss(date_str, g.get("away"), g.get("home"), sport)
                    if pz:
                        row["poss"] = pz
                if row["final"]:   # tags the box score supports, for the Notes tab to offer
                    sg = note_suggest(sport, date_str, g, fa, fh, row.get("poss"))
                    if sg:
                        row["noteSug"] = sg
                if row["final"]:
                    row["results"] = {
                        who: ({"sx": 1} if story_vetoed(date_str, g, side) else grade(sport, stats_view(g) if who == "stats" else g, side))
                        for who, side in [(k, f(g)) for k, f in MODEL_SIDES]
                        if side
                    }
                    t = totals_result(g)
                    if t:
                        row["results"]["totals"] = {"result": t}
                games.append(row)
            slate["sports"][sport] = {"label": sports.SPORTS[sport]["label"], "games": games}

    committed = {}
    for gid, p in mypicks.get(slate_date, {}).get("picks", {}).items():
        entry = dict(p)
        sport = p.get("sport")
        game = next((g for g in slate["sports"].get(sport, {}).get("games", []) if g["id"] == gid), None)
        if game:
            game = mine_view(game, p)   # graded at the line you took
            skip = ml_skip(sport, line_for(game, p["side"]))
            entry["bigDog"] = skip == "dog"
            entry["heavyFav"] = skip == "fav"
            if game["final"]:
                entry["result"] = staked(grade(sport, game, p["side"]), stake(p))
        committed[gid] = entry

    my_totals = {}
    for gid, t in mypicks.get(slate_date, {}).get("totals", {}).items():
        entry = dict(t)
        game = next((g for g in slate["sports"].get(t.get("sport"), {}).get("games", []) if g["id"] == gid), None)
        if game and game["final"] and isinstance(t.get("line"), (int, float)):
            entry["result"] = staked(grade_total(game, t["side"], t["line"], t.get("odds")), stake(t))
        my_totals[gid] = entry

    my_calls = {}   # your calls (underestimate / least comfortable), 2026-12-11
    for kind, cmap in (mypicks.get(slate_date, {}).get("calls") or {}).items():
        for gid, u in cmap.items():
            entry = dict(u)
            game = next((g for g in slate["sports"].get(u.get("sport"), {}).get("games", []) if g["id"] == gid), None)
            if game and game["final"]:
                entry["result"] = grade_under(game, u)
            my_calls.setdefault(kind, {})[gid] = entry

    return {
        "slate": slate,
        "myPicks": committed,
        "myTotals": my_totals,
        "myCalls": my_calls,
        "myProps": prop_avgs(mypicks.get(slate_date, {}).get("props", {}), slate_date),
        "myNotes": mypicks.get(slate_date, {}).get("notes") or {},
        "myScores": mypicks.get(slate_date, {}).get("scores", {}),
        "rosters": prop_rosters(slate) if with_rosters else {},
        "atsTrend": ats_trends(all_docs, slate.get("date"), slate.get("sports") or {}),
        "ouTrend": ats_trends(all_docs, slate.get("date"), slate.get("sports") or {}, totals=True),
        "atsNext": next_games(slate.get("date"), slate.get("sports") or {}),
        "atsNow": tonight_records(slate.get("date"), slate.get("sports") or {}),
        "pdCandles": pd_candles(slate.get("date"), slate.get("sports") or {}),
        "h2h": head_to_head(all_docs, slate.get("date"), slate.get("sports") or {}),
        "back": rematch_back(slate.get("date"), slate.get("sports") or {}),
        "news": game_news(slate.get("date"), slate.get("sports") or {}),
        "research": game_research(slate.get("date"), slate.get("sports") or {}),
        "newClaude": newclaude_day(load_newclaude(), slate.get("date"), slate.get("sports") or {},
                                   (mypicks.get(slate.get("date")) or {}).get("ncBets")),
        "dvp": nba_dvp.for_slate(slate_date, [(g["id"], g.get("away"), g.get("home"))
                                              for g in (slate.get("sports") or {}).get("nba", {}).get("games", [])], "nba",
                                 {g["id"]: g.get("injuries") for g in (slate.get("sports") or {}).get("nba", {}).get("games", [])}),
        "dvpNfl": nfl_dvp.for_slate(slate_date, [(g["id"], g.get("away"), g.get("home"))
                                                 for g in (slate.get("sports") or {}).get("nfl", {}).get("games", [])], "nfl",
                                    {g["id"]: g.get("injuries") for g in (slate.get("sports") or {}).get("nfl", {}).get("games", [])}),
        "dvpNcaab": nba_dvp.for_slate(slate_date, [(g["id"], g.get("away"), g.get("home"))
                                                   for g in (slate.get("sports") or {}).get("ncaab", {}).get("games", [])], "ncaab"),
        "dvpCfb": nfl_dvp.for_slate(slate_date, [(g["id"], g.get("away"), g.get("home"))
                                                 for g in (slate.get("sports") or {}).get("cfb", {}).get("games", [])], "cfb"),
        "succ": success_rates(slate.get("date"), slate.get("sports") or {}),
        "gaps": stat_gaps(slate.get("date"), slate.get("sports") or {}),
        "teamStr": {sp: team_strength.for_slate(slate_date, [(g["id"], g.get("away"), g.get("home"))
                                                             for g in (slate.get("sports") or {}).get(sp, {}).get("games", [])], sp,
                                                {g["id"]: g.get("injuries") for g in (slate.get("sports") or {}).get(sp, {}).get("games", [])},
                                                {g["id"]: g.get("probables") for g in (slate.get("sports") or {}).get(sp, {}).get("games", [])})
                    for sp in ("mlb", "soccer")},
    }


# How far back the pick sheet's slate date picker goes (calendar days before the
# latest slate). Each past date is its own small file, fetched only when picked.
SLATE_HISTORY_DAYS = None   # None = every date this season


def past_slate_dates(all_docs, latest):
    """Dates before the latest slate that had at least one game, newest first."""
    if not latest:
        return []
    days = {d for docs in all_docs.values() for d, doc in docs if d < latest and doc.get("games")}
    if SLATE_HISTORY_DAYS:
        from datetime import date as _d, timedelta
        lo = (_d.fromisoformat(latest) - timedelta(days=SLATE_HISTORY_DAYS)).isoformat()
        days = {d for d in days if d >= lo}
    return sorted(days, reverse=True)


def build():
    mypicks = load_mypicks()
    all_docs = {k: store.list_docs(cfg["collection"]) for k, cfg in sports.SPORTS.items()}

    totals = {k: blank() for k in ("ledger", "alt", "trend", "blowout", "stats", "nflstats", "ncaabstats", "mine")}
    by_sport = {}
    plays = []
    call_rows = []   # your calls (underestimate / least comfortable), every date (2026-12-11)
    nc_all = load_newclaude()
    for sport, docs in all_docs.items():
        for date_str, doc in docs:
            picks_today = mypicks.get(date_str, {}).get("picks", {})
            calls_today = mypicks.get(date_str, {}).get("calls") or {}
            for g in doc.get("games", []):
                final = is_final(doc, g)
                for kind, cmap in calls_today.items():
                    uc = cmap.get(game_id(sport, date_str, g))
                    if not (uc and uc.get("side") in ("away", "home")):
                        continue
                    side, other = uc["side"], ("home" if uc["side"] == "away" else "away")
                    row = {"k": kind, "d": date_str, "s": sport, "id": game_id(sport, date_str, g), "t": g.get(side), "o": g.get(other),
                           "h": 1 if side == "home" else 0, "sp": uc.get("spread"), "ml": uc.get("moneyline")}
                    if final:
                        row["r"] = grade_under(g, uc)
                        row["sc"] = f"{g['awayScore']:g}–{g['homeScore']:g}"
                    call_rows.append(row)
                mine = picks_today.get(game_id(sport, date_str, g), {}).get("side")
                model_sides = [(k, f(g)) for k, f in MODEL_SIDES]
                for who, side in model_sides + [("mine", mine)]:
                    if side not in ("away", "home", "draw"):
                        continue
                    tier = g.get("confidence") if who == "ledger" else g.get("altConfidence") if who == "alt" else None
                    rule_src = {"stats": ("statsRules", RULE_NAMES, RULE_BACKTEST),
                                "nflstats": ("nflStatsRules", nfl_stats_rules.RULE_NAMES, nfl_stats_rules.RULE_BACKTEST),
                                "ncaabstats": ("ncaabStatsRules", ncaab_stats_rules.RULE_NAMES, ncaab_stats_rules.RULE_BACKTEST)}.get(who)
                    play_rules = None
                    if rule_src and g.get(rule_src[0]):
                        nums = [str(r.get("rule")) for r in g[rule_src[0]]]
                        stacked = (nba_families([r.get("rule") for r in g[rule_src[0]]]) if who == "stats" else len(nums)) > 1
                        tier = ("Rules " if len(nums) > 1 else "Rule ") + " + ".join(nums) + (" · stacked" if stacked else "")
                        play_rules = [{"n": r.get("rule"), "name": rule_src[1].get(r.get("rule"), r.get("name", "")),
                                       "bt": rule_src[2].get(r.get("rule"), r.get("backtest", ""))} for r in g[rule_src[0]]]
                    # NBA Stats: graded at its live line; your picks: at the line you took.
                    gv = (stats_view(g) if who == "stats"
                          else mine_view(g, picks_today.get(game_id(sport, date_str, g))) if who == "mine" else g)
                    ln = line_for(gv, side)
                    play = {"d": date_str, "s": sport, "w": who, "t": tier,
                            "g": f"{g.get('away')} @ {g.get('home')}", "k": team_for(g, side),
                            "sp": ln["spread"], "mo": ln["moneyline"]}
                    if play_rules:
                        play["rr"] = play_rules
                    if who == "trend" and trend_patterns.key(g):
                        play["pt"] = trend_patterns.key(g)   # the pattern letter(s) behind the pick
                    if who == "blowout" and blowout_signs.matched(sport, date_str, g):
                        play["bw"] = blowout_signs.matched(sport, date_str, g)   # {n: signs that fit, s: which}
                    if who == "mine":
                        pk = picks_today.get(game_id(sport, date_str, g)) or {}
                        lead = lead_minutes(date_str, pk.get("time"), pk.get("submittedAt"))
                        if lead is not None and lead < 0:
                            play["lt"] = 1   # submitted after the game started (the public Results page leaves it out)
                        if pk.get("reason"):
                            play["why"] = pk["reason"]
                        if stake(pk) != 1:
                            play["u"] = stake(pk)
                        # Which models were on your side ("ag") or the other
                        # side ("op") of this game, for the agreement table.
                        live_sides = [(k, s) for k, s in model_sides if s and not story_vetoed(date_str, g, s)]  # sat-out picks don't count
                        nc_s = nc_side(nc_all, date_str, sport, g)   # New Claude's spread pick on this game, if any
                        if nc_s:
                            live_sides.append(("nc", nc_s))
                        play["ag"] = [k for k, s in live_sides if s == side]
                        play["op"] = [k for k, s in live_sides if s != side]
                        # Storylines' net lean toward your side (each storyline's
                        # tally weight; + with you, - against), when the game had any.
                        if g.get("storylines"):
                            mine_team, net = team_for(g, side), 0.0
                            for e in g["storylines"]:
                                lean, wt = e.get("leans"), float(e.get("weight") or 1)
                                if not lean:
                                    continue
                                if e.get("unit") == "not to win":
                                    net -= wt if lean == mine_team else 0
                                else:
                                    net += wt if lean == mine_team else -wt
                            play["sl"] = net
                    vetoed = who != "mine" and story_vetoed(date_str, g, side)
                    if vetoed:
                        play["sx"] = 1   # sits out: the storylines leaned the other way
                    if not final:
                        play.update({"a": None, "ap": None, "m": None, "mp": None, "x": 0, "pd": 1})
                        plays.append(play)
                        continue
                    r = grade(sport, gv, side)
                    if who == "mine":   # your stake: profit x units (W-L unchanged)
                        r = staked(r, stake(picks_today.get(game_id(sport, date_str, g))))
                    if vetoed:
                        # Not counted anywhere; "sxa"/"sxm" keep what it would have done.
                        play.update({"a": None, "ap": None, "m": None, "mp": None, "x": 0,
                                     "sxa": {"cover": "W", "miss": "L", "push": "P"}.get(r["ats"]["result"]),
                                     "sxm": r["ml"]["result"], "sc": f"{g['awayScore']:g}–{g['homeScore']:g}"})
                        plays.append(play)
                        continue
                    tally(totals[who], r)
                    ats_code = {"cover": "W", "miss": "L", "push": "P"}.get(r["ats"]["result"])
                    # "m"/"mp" carry the moneyline result/profit even for a skipped
                    # pick (a -400-or-shorter fav, or a 7+ point NFL/college dog) —
                    # "x" flags why, so the site can include or exclude those via
                    # its own filter instead of the build baking in one answer.
                    play.update({"a": ats_code, "ap": r["ats"]["profit"],
                                 "m": r["ml"]["result"], "mp": r["ml"]["profit"],
                                 "x": {"dog": 1, "fav": 2}.get(r["ml"]["skip"], 0), "sc": f"{g['awayScore']:g}–{g['homeScore']:g}"})
                    plays.append(play)
                    bucket = by_sport.setdefault(sport, {k: blank() for k in ("ledger", "alt", "trend", "blowout", "stats", "nflstats", "ncaabstats", "mine")})
                    tally(bucket[who], r)
                # Your own over/under picks (data/mypicks totals), graded at the
                # line they were submitted at; kept apart from sides like NBA Totals.
                mt = mypicks.get(date_str, {}).get("totals", {}).get(game_id(sport, date_str, g))
                if mt and isinstance(mt.get("line"), (int, float)):
                    play = {"d": date_str, "s": sport, "w": "mytotal", "g": f"{g.get('away')} @ {g.get('home')}",
                            "k": f"{mt['side'].title()} {mt['line']:g}", "tl": mt["line"]}
                    if mt.get("reason"):
                        play["why"] = mt["reason"]
                    if stake(mt) != 1:
                        play["u"] = stake(mt)
                    lead = lead_minutes(date_str, mt.get("time"), mt.get("submittedAt"))
                    if lead is not None and lead < 0:
                        play["lt"] = 1
                    if final:
                        r = staked(grade_total(g, mt["side"], mt["line"], mt.get("odds")), stake(mt))
                        play.update({"tr": r["result"], "tp": r["profit"], "sc": f"{g['awayScore']:g}–{g['homeScore']:g}"})
                    else:
                        play["pd"] = 1
                    plays.append(play)
                # NBA Totals picks go in the pick log too, under their own keys
                # (tl line, tr result, tp profit) so the spread/moneyline
                # dashboard figures never count them.
                if sport == "nba" and g.get("totalsFavors") and isinstance(g.get("totalsLine"), (int, float)):
                    play = {"d": date_str, "s": sport, "w": "totals", "g": f"{g.get('away')} @ {g.get('home')}",
                            "k": f"{g['totalsFavors']} {g['totalsLine']:g}", "tl": g["totalsLine"],
                            "rr": [{"n": x.get("rule"), "name": nba_totals_rules.RULE_NAMES.get(x.get("rule"), x.get("name", "")),
                                    "bt": nba_totals_rules.RULE_BACKTEST.get(x.get("rule"), x.get("backtest", ""))}
                                   for x in g.get("totalsRules") or []]}
                    if final:
                        play.update({"tr": totals_result(g), "tp": g.get("totalsReturn"),
                                     "sc": f"{g['awayScore']:g}–{g['homeScore']:g}"})
                    else:
                        play["pd"] = 1
                    plays.append(play)

    # NBA Stats record per rule this season: a pick counts toward every rule
    # that triggered it.
    rule_records = {n: {"w": 0, "l": 0, "p": 0} for n in RULE_NAMES}
    for date_str, doc in all_docs.get("nba", []):
        for g in doc.get("games", []):
            if not g.get("statsFavors") or not is_final(doc, g) or story_vetoed(date_str, g, side_of(g, g["statsFavors"])):
                continue
            r = grade("nba", stats_view(g), side_of(g, g["statsFavors"]))["ats"]["result"]
            key = {"cover": "w", "miss": "l", "push": "p"}.get(r)
            for rule in g.get("statsRules") or []:
                if key and rule.get("rule") in rule_records:
                    rule_records[rule["rule"]][key] += 1
    stats_stacked = {**stacked_record(all_docs.get("nba", []), "nba", "statsFavors", "statsRules", nba_families, stats_view),
                     "backtest": STACKED_BACKTEST}
    stats_rules = [{"rule": n, "name": RULE_NAMES[n], "backtest": RULE_BACKTEST[n], **rule_records[n],
                    **dict(zip(("btW", "btL"), backtest_wl(RULE_BACKTEST[n])))}
                   for n in sorted(RULE_NAMES)]
    # NBA Stats picks (or rules on a pick) added after the fact by
    # `nba_stats_signals.py --backfill`, so the page can say so.
    stats_backfilled = sum(1 for _, doc in all_docs.get("nba", []) for g in doc.get("games", [])
                           if g.get("statsFavors") and any(r.get("backfill") for r in g.get("statsRules") or []))
    nfl_records = {n: {"w": 0, "l": 0, "p": 0} for n in nfl_stats_rules.RULE_NAMES}
    for date_str, doc in all_docs.get("nfl", []):
        for g in doc.get("games", []):
            if not g.get("nflStatsFavors") or not is_final(doc, g) or story_vetoed(date_str, g, side_of(g, g["nflStatsFavors"])):
                continue
            key = {"cover": "w", "miss": "l", "push": "p"}.get(grade("nfl", g, side_of(g, g["nflStatsFavors"]))["ats"]["result"])
            for rule in g.get("nflStatsRules") or []:
                if key and rule.get("rule") in nfl_records:
                    nfl_records[rule["rule"]][key] += 1
    nfl_stacked = {**stacked_record(all_docs.get("nfl", []), "nfl", "nflStatsFavors", "nflStatsRules"),
                   "backtest": nfl_stats_rules.STACKED_BACKTEST}
    nfl_rules = [{"rule": n, "name": nfl_stats_rules.RULE_NAMES[n], "backtest": nfl_stats_rules.RULE_BACKTEST[n], **nfl_records[n],
                  **dict(zip(("btW", "btL"), backtest_wl(nfl_stats_rules.RULE_BACKTEST[n])))}
                 for n in sorted(nfl_stats_rules.RULE_NAMES)]
    ncaab_records = {n: {"w": 0, "l": 0, "p": 0} for n in ncaab_stats_rules.RULE_NAMES}
    for date_str, doc in all_docs.get("ncaab", []):
        for g in doc.get("games", []):
            if not g.get("ncaabStatsFavors") or not is_final(doc, g) or story_vetoed(date_str, g, side_of(g, g["ncaabStatsFavors"])):
                continue
            key = {"cover": "w", "miss": "l", "push": "p"}.get(grade("ncaab", g, side_of(g, g["ncaabStatsFavors"]))["ats"]["result"])
            for rule in g.get("ncaabStatsRules") or []:
                if key and rule.get("rule") in ncaab_records:
                    ncaab_records[rule["rule"]][key] += 1
    ncaab_rules = [{"rule": n, "name": ncaab_stats_rules.RULE_NAMES[n], "backtest": ncaab_stats_rules.RULE_BACKTEST[n], **ncaab_records[n],
                    **dict(zip(("btW", "btL"), backtest_wl(ncaab_stats_rules.RULE_BACKTEST[n])))}
                   for n in sorted(ncaab_stats_rules.RULE_NAMES)]

    nba_totals = nba_totals_record(all_docs.get("nba", []))

    slate_date = max((d for docs in all_docs.values() for d, _ in docs), default=None)
    cur = slate_payload(all_docs, mypicks, slate_date)
    slate = cur["slate"]

    for block in [totals, *by_sport.values()]:
        for acc in block.values():
            acc["atsProfit"] = round(acc["atsProfit"], 2)
            acc["mlProfit"] = round(acc["mlProfit"], 2)

    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repo": REPO,
        "slate": slate,
        "myPicks": cur["myPicks"],
        "myTotals": cur["myTotals"],
        "myCalls": cur["myCalls"],
        "callRows": sorted(call_rows, key=lambda r: r["d"]),
        "myProps": cur["myProps"],
        "pace": pace_table(),
        "myNotes": cur["myNotes"],
        "noteRows": note_rows(all_docs, mypicks),
        "noteTags": [[k, label, list(sp) if sp else None, grp] for k, label, sp, grp in game_notes.TAGS],
        "noteGroups": [list(x) for x in game_notes.GROUPS],
        "noteTodo": note_todo(all_docs, mypicks),
        "rosters": cur["rosters"],
        "propStats": {k: [[x[0], x[1], x[2]] for x in v] for k, v in props_lib.STATS.items()},
        "teamPropStats": {k: [[x[0], x[1], x[2]] for x in v] for k, v in props_lib.TEAM_STATS.items()},
        "myScores": cur["myScores"],
        "scoreboard": totals,
        "plays": sorted(tagged_plays(plays + prop_log(mypicks) + nc_bet_plays(mypicks) + newclaude_plays(load_newclaude())), key=lambda p: p["d"]),
        "sportLabels": {**{k: cfg["label"] for k, cfg in sports.SPORTS.items()}, "ncaaw": "NCAAW"},
        "newClaude": cur["newClaude"],
        "bySport": {k: {"label": sports.SPORTS[k]["label"], **v} for k, v in by_sport.items()},
        "statsRules": stats_rules,
        "storyStrength": storyline_strength(all_docs),
        "atsTrend": cur["atsTrend"],
        "ouTrend": cur["ouTrend"],
        "atsNext": cur["atsNext"],
        "atsNow": cur["atsNow"],
        "pdCandles": cur["pdCandles"],
        "h2h": cur["h2h"],
        "back": cur["back"],
        "news": cur["news"],
        "research": cur["research"],
        "dvp": cur["dvp"],
        "dvpNfl": cur["dvpNfl"],
        "dvpNcaab": cur["dvpNcaab"],
        "dvpCfb": cur["dvpCfb"],
        "teamStr": cur["teamStr"],
        "succ": cur["succ"],
        "gaps": cur["gaps"],
        "slateDates": past_slate_dates(all_docs, slate_date),
        "storyVetoFrom": STORY_VETO_FROM,
        "storyVetoRemoved": STORY_VETO_REMOVED,
        "storyBacktest": storyline_buckets.BACKTEST,
        "storyBacktestNotes": storyline_buckets.NOTES,
        "statsBackfilled": stats_backfilled,
        "nflStatsRules": nfl_rules,
        "trendPatterns": trend_pattern_table(plays),
        "blowoutSigns": blowout_sign_table(plays),
        "ncaabStatsRules": ncaab_rules,
        "health": read_health(),
        "manual": read_manual(),
        "grading": grading_patterns.build(mypicks),
        "statsStacked": stats_stacked,
        "nbaTotalsRules": nba_totals["rules"],
        "nbaTotals": nba_totals["all"],
        "nbaTotalsPlays": nba_totals["plays"],
        "nflStatsStacked": nfl_stacked,
    }


def read_manual():
    """{sport: {date: {game key: entry}}} -- every hand-entered game, so the
    "Enter data by hand" page can show and correct what's already there."""
    out = {}
    for sport in manual.SPORTS:
        for d in manual.dates(sport):
            out.setdefault(sport, {})[d] = manual.load(sport, d)
    return out


def read_health():
    """data/health.json (each scoring step's last status), or {} if absent."""
    try:
        with open(os.path.join(store.REPO_ROOT, "data", "health.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def totals_result(g):
    """'W', 'L' or 'P' for a graded NBA Totals pick, else None."""
    if not g.get("totalsFavors") or "totalsCorrect" not in g:
        return None
    if g["totalsCorrect"] is None:
        return "P" if g.get("totalsReturn") == 0 else None
    return "W" if g["totalsCorrect"] else "L"


def nba_totals_record(docs):
    """This season's NBA Totals record: per rule (a pick counts for every rule
    that flagged it), picks both rules agreed on, and all picks with $100
    profit at -110, plus how many were backfilled (totalsBackfill: graded
    after the fact on the archived closing line, see nba_totals_signals.py)."""
    rules = {n: {"w": 0, "l": 0, "p": 0} for n in nba_totals_rules.RULE_NAMES}
    both = {"w": 0, "l": 0, "p": 0}
    allp = {"w": 0, "l": 0, "p": 0, "profit": 0.0, "backfilled": 0, "backfilledThrough": None}
    plays = []  # every graded pick {d, r, v}, so the dashboard can filter by date
    for date_str, doc in docs:
        for g in doc.get("games", []):
            r = totals_result(g)
            if not r or not is_final(doc, g):
                continue
            key = r.lower()
            nums = [x.get("rule") for x in g.get("totalsRules") or []]
            for n in nums:
                if n in rules:
                    rules[n][key] += 1
            if nba_totals_rules.families(nums) > 1:
                both[key] += 1
            allp[key] += 1
            allp["profit"] += g.get("totalsReturn") or 0
            plays.append({"d": date_str, "r": r, "v": g.get("totalsReturn") or 0})
            if g.get("totalsBackfill"):
                allp["backfilled"] += 1
                allp["backfilledThrough"] = max(allp["backfilledThrough"] or date_str, date_str)
    allp["profit"] = round(allp["profit"], 2)
    return {"rules": [{"rule": n, "name": nba_totals_rules.RULE_NAMES[n], "backtest": nba_totals_rules.RULE_BACKTEST[n], **rules[n],
                       **dict(zip(("btW", "btL"), backtest_wl(nba_totals_rules.RULE_BACKTEST[n])))}
                      for n in sorted(rules)],
            "all": {**allp, "both": both}, "plays": plays}


def stacked_record(docs, sport, favors, rules, families=len, view=lambda g: g):
    """This season's record on picks two or more rules agreed on (rule
    families for NBA Stats: overlapping slices of one situation count once)."""
    rec = {"w": 0, "l": 0, "p": 0}
    for date_str, doc in docs:
        for g in doc.get("games", []):
            nums = [r.get("rule") for r in g.get(rules) or []]
            if not g.get(favors) or families(nums) < 2 or not is_final(doc, g) or story_vetoed(date_str, g, side_of(g, g[favors])):
                continue
            key = {"cover": "w", "miss": "l", "push": "p"}.get(grade(sport, view(g), side_of(g, g[favors]))["ats"]["result"])
            if key:
                rec[key] += 1
    return rec


def main():
    out_dir = os.path.join(store.REPO_ROOT, "_site")
    if "--out" in sys.argv:
        out_dir = sys.argv[sys.argv.index("--out") + 1]
    os.makedirs(out_dir, exist_ok=True)
    # The page's code version goes into both the HTML and data.json. data.json
    # is always fetched fresh, so a browser holding an older cached copy of
    # the page sees the mismatch and reloads itself (site/index.html).
    with open(os.path.join(store.REPO_ROOT, "site", "index.html"), encoding="utf-8") as f:
        page = f.read()
    version = hashlib.sha1(page.encode("utf-8")).hexdigest()[:12]
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(page.replace("__PAGE_VERSION__", version))
    for extra in ("manual.html", "grading.html", "results.html", "manifest.webmanifest", "sw.js"):
        shutil.copy(os.path.join(store.REPO_ROOT, "site", extra), os.path.join(out_dir, extra))
    # App icons (installable app: manifest.webmanifest + sw.js).
    shutil.copytree(os.path.join(store.REPO_ROOT, "site", "icons"), os.path.join(out_dir, "icons"), dirs_exist_ok=True)
    payload = build()
    payload["pageVersion"] = version
    # Past slates for the date picker: slates/<date>.json, same fields as data.json's slate part.
    sdir = os.path.join(out_dir, "slates")
    os.makedirs(sdir, exist_ok=True)
    docs_all = {k: store.list_docs(cfg["collection"]) for k, cfg in sports.SPORTS.items()}
    mp = load_mypicks()
    for d in payload.get("slateDates") or []:
        with open(os.path.join(sdir, f"{d}.json"), "w", encoding="utf-8") as f:
            json.dump(slate_payload(docs_all, mp, d, with_rosters=False), f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out_dir, "data.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, separators=(",", ":"))
    # Public results: every pick of yours, graded at the line you took (site/results.html).
    rows = build_results(load_mypicks(), {k: store.list_docs(cfg["collection"]) for k, cfg in sports.SPORTS.items()})
    tag_neutral(rows, "sport", "d", "game")
    with open(os.path.join(out_dir, "results.json"), "w", encoding="utf-8") as f:
        json.dump({"generatedAt": payload["generatedAt"], "repo": REPO, "rows": rows}, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(out_dir, "results.csv"), "w", encoding="utf-8", newline="") as f:
        f.write(results_csv(rows))
    n = sum(len(s["games"]) for s in payload["slate"]["sports"].values())
    print(f"Wrote {out_dir}: slate {payload['slate']['date']} ({n} games), {len(payload['myPicks'])} of your picks on it.")


if __name__ == "__main__":
    main()
