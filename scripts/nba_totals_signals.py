#!/usr/bin/env python3
"""NBA Totals: patches full-game total picks onto the day's NBA slate
(data/nba/<date>.json), like nba_stats_signals.py does for sides. Rules in
lib/nba_totals_rules.py:

  (1 and 2, the spread-3-or-less and road-team-off-OT unders, were retired:
  below the 61% the user keeps.)
  3. OVER (on trial): the home team won its last game and a player who scored
     30-39 in it is out tonight (ESPN injury report: "Out"); not when the home
     team is on a back-to-back (2026-12-06 audit).
  4-8. UNDER: a team lost its last game AT HOME to a worse-record team (it had
     the better season win % going in, 5+ games played) and now faces a
     better-record team: 4 lost by 1-9; 5 lost by 1-9 and rested; 6 now on the
     road; 7 on the road and rested; 8 on the road after losing by 10+.
  9-15. UNDER (on trial): the home team won its last game by 20+ ON THE ROAD
     (ROAD_BLOWOUT has each one's extra conditions).
  16. OVER (on trial): a team lost its last game by 30+ on the road and now
     faces a worse-record team, with tonight's spread 3.5+ (2026-12-06 audit).
  17-19. UNDER (on trial): both teams on a back-to-back (BOTH_B2B).
  20-21. UNDER (on trial): revenge spot (lib/nba_revenge.py) -- the team that
     lost the last meeting at home is tonight's underdog with the better record.
  25. OVER or UNDER (on trial, below the 61% bar -- the user's call,
     2026-12-06): a Poisson model of this season's scoring (poisson_total) puts
     the game 6+ points off the OPENING total; bet its side, except when both
     teams have 2+ days off (2026-12-06 audit). The edge is in beating the open
     (57.0% there with that cut, 50% at the close), so the line is locked
     when the pick first shows (totalsLock) and graded there.

If an over rule and an under rule both fire, the game gets no pick.

Fields written on a game: totalsLine (the line the pick is graded against),
totalsFavors ("Under" or "Over"), totalsRules ([{rule, name, backtest, detail}]) and
totalsCheck (plain-text why). Until tip-off every run refreshes the line from
ESPN's pickcenter (DraftKings), so grading uses a near-closing total, and the
rules are re-evaluated on it; once a game has started nothing changes.
Regular-season games only (the backtest's scope). Graded in score_slate.py
(totalsCorrect / totalsReturn).

Usage: python scripts/nba_totals_signals.py [YYYY-MM-DD ...]   (default: today ET)
       python scripts/nba_totals_signals.py --backfill [YYYY-MM-DD ...]

--backfill applies the rules to finished games on past slates that have no
NBA Totals fields yet, using the DraftKings closing spread and total archived
in data/raw/nba_lines.csv (the same lines the backtest graded against). Those
picks are marked totalsBackfill (= BACKFILL_VERSION once checked with every rule; for rule 3,
"out" means not in that game's box score). Default: every past slate this season.
"""
import csv
import os
import sys
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
from lib import espn, store  # noqa: E402
from lib.nba_absence import big_scorers, injury_status, watch_entries  # noqa: E402
from lib.nba_revenge import revenge_facts  # noqa: E402
from lib.dates import et_date_of_iso, today_et_str  # noqa: E402
from lib.nba_totals_rules import OT_LOOKBACK_DAYS, OVER_RULES, RULE_BACKTEST, RULE_NAMES  # noqa: E402
from score_slate import _same_team  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCORES_CSV = os.path.join(REPO_ROOT, "data", "raw", "master_nba_scores.csv")
LINES_CSV = os.path.join(REPO_ROOT, "data", "raw", "nba_lines.csv")
FIELDS = ("totalsLine", "totalsFavors", "totalsRules", "totalsCheck", "totalsWatch", "totalsLock")
# Bumped whenever rules are added, so --backfill rechecks past games with them.
BACKFILL_VERSION = 12


def season_start(date_str):
    """First NBA slate date of date_str's season (the slates start with the
    regular season), so a preseason OT never counts as a 'last game'."""
    y = int(date_str[:4]) - (0 if date_str[5:7] >= "08" else 1)
    first = [d for d, _ in store.list_docs("nba") if f"{y}-08-01" <= d <= date_str]
    return min(first) if first else f"{y}-10-15"


def last_game(rows, team, before, since):
    """The team's latest finished game in the scores archive before `before`."""
    best = None
    for r in rows:
        if not (since <= r["Date"] < before) or not str(r["Status"]).lower().startswith("final"):
            continue
        if _same_team(team, r["Away_Team"]) or _same_team(team, r["Home_Team"]):
            if best is None or r["Date"] > best["Date"]:
                best = r
    return best


def team_log(rows, team, since, before):
    """The team's finished games in [since, before), oldest first:
    [{date, home, opp, pf, pa}]."""
    out = []
    for r in rows:
        if not (since <= r["Date"] < before) or not str(r["Status"]).lower().startswith("final"):
            continue
        try:
            a, h = float(r["Away_Score"]), float(r["Home_Score"])
        except (TypeError, ValueError):
            continue
        if _same_team(team, r["Home_Team"]):
            out.append({"date": r["Date"], "home": True, "opp": r["Away_Team"], "pf": h, "pa": a, "id": r.get("Game_ID")})
        elif _same_team(team, r["Away_Team"]):
            out.append({"date": r["Date"], "home": False, "opp": r["Home_Team"], "pf": a, "pa": h, "id": r.get("Game_ID")})
    return sorted(out, key=lambda x: x["date"])


def win_pct(log):
    return sum(1 for x in log if x["pf"] > x["pa"]) / len(log) if log else None


def home_upset_loss(rows, team, opp_now, date_str, since):
    """If `team`'s last game (within 10 days) was a home loss to a worse-record
    team and tonight's opponent has the better record, the facts rules 4-8
    use; else None. Records are season win % going into each game."""
    log = team_log(rows, team, since, date_str)
    if not log:
        return None
    last = log[-1]
    gap = (date.fromisoformat(date_str) - date.fromisoformat(last["date"])).days
    if gap > OT_LOOKBACK_DAYS or not last["home"] or last["pf"] >= last["pa"]:
        return None
    before = log[:-1]
    them = team_log(rows, last["opp"], since, last["date"])
    if len(before) < 5 or not them or not win_pct(before) > win_pct(them):
        return None
    mine, theirs = win_pct(log), win_pct(team_log(rows, opp_now, since, date_str))
    if theirs is None or not theirs > mine:
        return None
    return {"last": last, "margin": last["pa"] - last["pf"], "rested": gap > 1, "record": (mine, theirs)}


def home_after_road_blowout(rows, home_team, opp_now, date_str, since):
    """Rules 9-15: the HOME team's last game (within 10 days) was a 20+ point
    road win. Returns the facts the rules use, or None. Records are season win
    % going in (games between equal records excluded, as backtested); the
    win's spread is the archived closing line (data/raw/nba_lines.csv)."""
    import nba_stats_signals as NS  # its lines lookup (also patched by replays)
    log = team_log(rows, home_team, since, date_str)
    if not log:
        return None
    last = log[-1]
    gap = (date.fromisoformat(date_str) - date.fromisoformat(last["date"])).days
    if gap > OT_LOOKBACK_DAYS or last["home"] or last["pf"] - last["pa"] < 20:
        return None
    mine, theirs = win_pct(log), win_pct(team_log(rows, opp_now, since, date_str))
    if mine is None or theirs is None or mine == theirs:
        return None
    hs = NS.home_spread_of(last["id"]) if last.get("id") else None
    my_spread = -hs if hs is not None else None  # it was the road team
    return {"last": last, "gap": gap, "margin": last["pf"] - last["pa"], "rested": gap > 1, "weaker": theirs < mine,
            "notbig": my_spread is None or my_spread > -7, "spread": my_spread}


# Rules 17-19: both teams on a back-to-back -> under, when:
BOTH_B2B = {
    17: {"road_better": True, "home_was_home": False, "road_was_home": False},
    18: {"road_fav": True, "road_better": True, "home_was_home": False},
    19: {"home_was_home": False, "road_won": False, "big_spread": True},
}


# Rules 9-15 conditions on (vs weaker team?, rested?, won by 20-29?, not a 7+ favorite in that win?).
ROAD_BLOWOUT = {
    9: {"weaker": True, "rested": True, "notbig": True},
    10: {"weaker": True, "notbig": True},
    11: {"weaker": True, "small": True, "notbig": True},
    12: {"small": True, "notbig": True},
    13: {"small": True},
    # 2026-12-06 audit: 14 only when the road blowout was <= 2 days ago (the letdown fades with rest:
    # back-to-back 21-9, 1 day off 47-31, 2 days 17-15, 3+ days 1-5).
    14: {"weaker": True, "fresh": True},
    15: {"weaker": True, "small": True},
}


_TOTAL_CLOSE = None


def total_close_of(game_id):
    """A finished game's closing total (data/raw/nba_lines.csv), or None."""
    global _TOTAL_CLOSE
    if _TOTAL_CLOSE is None:
        _TOTAL_CLOSE = {}
        if os.path.exists(LINES_CSV):
            with open(LINES_CSV, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    try:
                        _TOTAL_CLOSE[r["game_id"]] = float(r["total_close"])
                    except (TypeError, ValueError):
                        pass
    return _TOTAL_CLOSE.get(str(game_id))


def inflated_total(hlog, alog, spread, total):
    """Rule 22's facts, or None: a near pick'em (spread 2 or less) whose total
    is 3+ above what the two teams' season scoring averages give, with a team
    whose last five games went over their closing totals by 6+ a game.
    As backtested: both teams 5+ games played; 4+ of the last five with a line."""
    if spread is None or total is None or abs(spread) > 2 or len(hlog) < 5 or len(alog) < 5:
        return None
    avg = lambda log, k: sum(x[k] for x in log) / len(log)
    model = (avg(hlog, "pf") + avg(alog, "pa")) / 2 + (avg(alog, "pf") + avg(hlog, "pa")) / 2
    if total - model < 3:
        return None
    def over5(log):
        d = [x["pf"] + x["pa"] - c for x in log[-5:] for c in [total_close_of(x.get("id"))] if c is not None]
        return sum(d) / len(d) if len(d) >= 4 else None
    hot = [(side, o) for side, o in (("home", over5(hlog)), ("away", over5(alog))) if o is not None and o >= 6]
    return {"model": model, "gap": total - model, "hot": hot} if hot else None


# Rule 25 (2026-12-06): Poisson model vs the opening total. Backtest 2023-24 to
# 2025-26 (ESPN core odds openers; model fit walk-forward on each season's earlier
# games): model 6+ off the open, its side at the open 358-286 (55.6%), 54-57%
# every season; the line moved the model's way 69% of the time, and at the
# close it's 50% -- so it only pays if bet early.
POISSON_EDGE = 6.0
POISSON_MIN_GAMES, POISSON_SHRINK, POISSON_MIN_LEAGUE = 8, 5, 40


def poisson_total(rows, home, away, date_str, since):
    """Expected total points for home vs away from this season's finished games
    before date_str: multiplicative attack/defense ratings (Poisson means, each
    shrunk toward the league by POISSON_SHRINK games, home edge from the
    league's home/road scoring), refit for each date. None until both teams
    have POISSON_MIN_GAMES games and the league POISSON_MIN_LEAGUE."""
    games = []
    for r in rows:
        if not str(r.get("Status", "")).startswith("Final") or not (since <= r.get("Date", "") < date_str):
            continue
        try:
            games.append((r["Home_Team"], r["Away_Team"], float(r["Home_Score"]), float(r["Away_Score"])))
        except (KeyError, TypeError, ValueError):
            continue
    if len(games) < POISSON_MIN_LEAGUE:
        return None
    teams = {t for g in games for t in g[:2]}
    h = next((t for t in teams if _same_team(home, t)), None)
    a = next((t for t in teams if _same_team(away, t)), None)
    n = {t: 0 for t in teams}
    for g in games:
        n[g[0]] += 1; n[g[1]] += 1
    if h is None or a is None or n[h] < POISSON_MIN_GAMES or n[a] < POISSON_MIN_GAMES:
        return None
    L = sum(g[2] + g[3] for g in games) / (2 * len(games))
    ha = (sum(g[2] for g in games) / sum(g[3] for g in games)) ** 0.5
    att, dfn, K = {t: 1.0 for t in teams}, {t: 1.0 for t in teams}, POISSON_SHRINK
    for _ in range(8):
        num, den = dict.fromkeys(teams, 0.0), dict.fromkeys(teams, 0.0)
        for hh, aa, hs, as_ in games:
            num[hh] += hs; den[hh] += L * ha * dfn[aa]; num[aa] += as_; den[aa] += L / ha * dfn[hh]
        att = {t: (num[t] + K * L) / (den[t] + K * L) for t in teams}
        num, den = dict.fromkeys(teams, 0.0), dict.fromkeys(teams, 0.0)
        for hh, aa, hs, as_ in games:
            num[aa] += hs; den[aa] += L * ha * att[hh]; num[hh] += as_; den[hh] += L / ha * att[aa]
        dfn = {t: (num[t] + K * L) / (den[t] + K * L) for t in teams}
    return L * ha * att[h] * dfn[a] + L / ha * att[a] * dfn[h]


def evaluate(g, rows, date_str, since, spread, points=None, absent=None, status=None, watch=None, total=None, total_open=None):
    """Rules that fire for game g. absent(team_name) -> set of player ids out
    tonight (None if unknown); points is NBA Stats' BoxCache. Without them
    rule 3 isn't checked."""
    rules = []
    # Rules 1 (spread 3 or less, 54.2%) and 2 (road team off OT, 55.3%) were
    # retired 2026-11-03: only rules that backtested at 61%+ are kept.
    hl = last_game(rows, g["home"], date_str, since) if points is not None and absent is not None else None
    # 2026-12-06 audit: not when the home team is on a back-to-back (planned rest, priced; 9-12 there,
    # 48-18 otherwise on 2018-19 and 2021-22 to 2025-26).
    if hl and 2 <= (date.fromisoformat(date_str) - date.fromisoformat(hl["Date"])).days <= OT_LOOKBACK_DAYS:
        was_home = _same_team(g["home"], hl["Home_Team"])
        team = hl["Home_Team"] if was_home else hl["Away_Team"]
        mine, theirs = (float(hl["Home_Score"]), float(hl["Away_Score"])) if was_home else (float(hl["Away_Score"]), float(hl["Home_Score"]))
        if mine > theirs:
            out_now = absent(g["home"])
            big = big_scorers(points, hl["Game_ID"], team, 30, 39)
            sitting = [b for b in big if out_now is not None and b[0] in out_now]
            if not sitting and watch is not None and status is not None:
                watch += watch_entries(big, status(g["home"]), 3, "NBA Totals rule 3 would bet the over")
            if sitting:
                who = ", ".join(f"{n} ({p})" for _, p, n in sitting)
                rules.append({"rule": 3, "detail": f"{g['home']} (home) won its last game on {hl['Date']} and {who} "
                                                   f"is out tonight."})
    for side, opp in (("home", "away"), ("away", "home")):
        u = home_upset_loss(rows, g[side], g[opp], date_str, since)
        if not u:
            continue
        lost = f"{g[side]} lost at home to {u['last']['opp']} by {u['margin']:g} on {u['last']['date']} (the worse-record team)"
        vs = f"now {'on the road' if side == 'away' else 'at home'} vs. better-record {g[opp]}"
        if u["margin"] <= 9:
            rules.append({"rule": 4, "detail": f"{lost}; {vs}."})
            if u["rested"]:
                rules.append({"rule": 5, "detail": f"{lost}; {vs}, rested."})
        if side == "away":
            rules.append({"rule": 6, "detail": f"{lost}; {vs}."})
            if u["rested"]:
                rules.append({"rule": 7, "detail": f"{lost}; {vs}, rested."})
            if u["margin"] >= 10:
                rules.append({"rule": 8, "detail": f"{lost} (10+); {vs}."})
    # Rules 17-19: both teams on the second night of a back-to-back -> under.
    prev = date.fromordinal(date.fromisoformat(date_str).toordinal() - 1).isoformat()
    hlog, alog = team_log(rows, g["home"], since, date_str), team_log(rows, g["away"], since, date_str)
    if hlog and alog and hlog[-1]["date"] == prev and alog[-1]["date"] == prev and spread not in (None, 0):
        hp, ap = win_pct(hlog), win_pct(alog)
        if hp is not None and ap is not None and hp != ap:
            f = {"road_better": ap > hp, "road_fav": spread > 0, "home_was_home": hlog[-1]["home"],
                 "road_was_home": alog[-1]["home"], "road_won": alog[-1]["pf"] > alog[-1]["pa"], "big_spread": abs(spread) >= 5}
            why = (f"Both teams played last night: {g['home']} {'at home' if f['home_was_home'] else 'on the road'}, "
                   f"{g['away']} {'at home' if f['road_was_home'] else 'on the road'} ({'won' if f['road_won'] else 'lost'}); "
                   f"spread {g['home']} {spread:+g}; {'the road team' if f['road_better'] else 'the home team'} has the better record.")
            for n, cond in BOTH_B2B.items():
                if all(f[k] == v for k, v in cond.items()):
                    rules.append({"rule": n, "detail": why})
    for side, opp in (("home", "away"), ("away", "home")):  # rule 16: after a 30+ road loss, vs a weaker team -> over
        log = team_log(rows, g[side], since, date_str)
        if not log:
            continue
        last = log[-1]
        if (date.fromisoformat(date_str) - date.fromisoformat(last["date"])).days > OT_LOOKBACK_DAYS:
            continue
        if last["home"] or last["pa"] - last["pf"] < 30:
            continue
        mine, theirs = win_pct(log), win_pct(team_log(rows, g[opp], since, date_str))
        if mine is None or theirs is None or not theirs < mine:
            continue
        # 2026-12-06 audit: only with a real mismatch on the line, 3.5+ points (near pick'em 10-10, else 29-11).
        if spread is None or abs(spread) < 3.5:
            continue
        rules.append({"rule": 16, "detail": f"{g[side]} lost by {last['pa'] - last['pf']:g} on the road at {last['opp']} on "
                                            f"{last['date']}; now {'home' if side == 'home' else 'on the road'} vs. worse-record {g[opp]}."})
    b = home_after_road_blowout(rows, g["home"], g["away"], date_str, since)
    if b:
        # "fresh": the blowout was 2 or fewer days ago (rule 14, 2026-12-06 audit).
        facts = {"weaker": b["weaker"], "rested": b["rested"], "small": b["margin"] <= 29, "notbig": b["notbig"],
                 "fresh": b["gap"] <= 2}
        line = f" as a {b['spread']:+g}" if b["spread"] is not None else ""
        why = (f"{g['home']} won by {b['margin']:g} on the road at {b['last']['opp']} on {b['last']['date']}{line}; "
               f"now home vs. {'a worse' if b['weaker'] else 'a better'}-record {g['away']}"
               f"{', rested' if b['rested'] else ', on a back-to-back'}.")
        for n, cond in ROAD_BLOWOUT.items():
            if all(facts[k] == v for k, v in cond.items()):
                rules.append({"rule": n, "detail": why})
    # Rules 20-21: revenge spot where the revenge team has the better record but is the underdog -> under.
    rv = revenge_facts(g["home"], g["away"], date_str, spread, _same_team)
    if rv and rv["lost_at_home"] and not rv["fav_now"] and not rv["worse_now"]:
        rt = g["home"] if rv["rev"] == "home" else g["away"]
        why = (f"{rt} lost the last meeting at home by {rv['margin']:g} ({rv['last_score']}, {rv['last_date']}); "
               f"tonight the underdog with the better record.")
        if rv["recent"] == "earlier this season":
            rules.append({"rule": 20, "detail": why})
        if 10 <= rv["margin"] <= 19:
            rules.append({"rule": 21, "detail": why})
    # Rule 22: near pick'em, total above the teams' season averages, a team running hot on overs -> under.
    it = inflated_total(hlog, alog, spread, total)
    if it:
        who = " and ".join(f"{g[side]}'s last five went over by {o:.1f} a game" for side, o in it["hot"])
        rules.append({"rule": 22, "detail": f"Spread {g['home']} {spread:+g} (2 or less); the total {total:g} is {it['gap']:.1f} above "
                                            f"the {it['model']:.1f} the two teams' season scoring averages give; {who}."})
    # Rules 23-24 (overs, 2026-11-12). 23: the home team's last game went over
    # its closing total by 10+ and the road team allowed 130+ in its last game
    # (both teams 5+ games). 24: late season (home team 66+ games played) and
    # both teams lost their last game.
    if len(hlog) >= 5 and len(alog) >= 5:
        hl2, al2 = hlog[-1], alog[-1]
        hclose = total_close_of(hl2.get("id"))
        hrest = (date.fromisoformat(date_str) - date.fromisoformat(hl2["date"])).days
        # 2026-12-06 audit: 23 only on 1-2 days off for the home team (back-to-back 19-18, 3+ days off 3-7).
        if hclose is not None and hl2["pf"] + hl2["pa"] - hclose >= 10 and al2["pa"] >= 130 and 2 <= hrest <= 3:
            rules.append({"rule": 23, "detail": f"{g['home']}'s last game ({hl2['pf']:g}-{hl2['pa']:g} on {hl2['date']}) went over its total "
                                                f"of {hclose:g} by {hl2['pf'] + hl2['pa'] - hclose:g}, and {g['away']} allowed "
                                                f"{al2['pa']:g} in its last game."})
        if len(hlog) >= 66 and hl2["pf"] < hl2["pa"] and al2["pf"] < al2["pa"]:
            rules.append({"rule": 24, "detail": f"Late season ({g['home']} has played {len(hlog)} games) and both teams lost their last "
                                                f"game ({g['home']} {hl2['pf']:g}-{hl2['pa']:g}, {g['away']} {al2['pf']:g}-{al2['pa']:g})."})
    # Rule 25: the Poisson model 6+ points off the opening total -> its side.
    # 2026-12-06 audit: not when both teams have 2+ days off (rest >= 3): the model has no rest input
    # and went 13-26 there, losing every season 2023-24 to 2025-26.
    both_rested = (bool(hlog) and bool(alog) and (date.fromisoformat(date_str) - date.fromisoformat(hlog[-1]["date"])).days >= 3
                   and (date.fromisoformat(date_str) - date.fromisoformat(alog[-1]["date"])).days >= 3)
    if total_open is not None and not both_rested:
        m = poisson_total(rows, g["home"], g["away"], date_str, since)
        if m is not None and abs(m - total_open) >= POISSON_EDGE:
            rules.append({"rule": 25, "side": "Over" if m > total_open else "Under", "detail": f"The Poisson model of this season's scoring says {m:.1f}, "
                                                f"{abs(m - total_open):.1f} {'above' if m > total_open else 'below'} the opening total of "
                                                f"{total_open:g}: {'over' if m > total_open else 'under'}."})
    rules = [r for r in rules if r["rule"] in RULE_NAMES]  # retired rules (lib/nba_totals_rules.RETIRED) never pick
    for r in rules:
        r["name"], r["backtest"] = RULE_NAMES[r["rule"]], RULE_BACKTEST[r["rule"]]
    return rules


def verdict(rules):
    """'Over', 'Under', or None when no rule fired or the rules disagree."""
    sides = {r.get("side") or ("Over" if r["rule"] in OVER_RULES else "Under") for r in rules}
    return sides.pop() if len(sides) == 1 else None


def run_for_date(session, points, rows, date_str):
    doc = store.read_doc("nba", date_str)
    if doc is None:
        print(f"{date_str}: no NBA slate yet, nothing to patch.")
        return
    try:
        events = espn.fetch_scoreboard(session, "basketball", "nba", date_str.replace("-", ""))
    except Exception as exc:
        print(f"{date_str}: ESPN scoreboard unavailable ({exc}); leaving NBA Totals as they are.")
        return
    evs = []
    for ev in events:
        if et_date_of_iso(ev["date"]) != date_str:
            continue
        comp = ev["competitions"][0]
        teams = {c["homeAway"]: c["team"]["displayName"] for c in comp["competitors"]}
        evs.append({"id": ev["id"], "away": teams.get("away"), "home": teams.get("home"),
                    "state": (comp.get("status") or {}).get("type", {}).get("state"),
                    "regular": (ev.get("season") or {}).get("type") == 2})
    since = season_start(date_str)
    changed = picks = 0
    for g in doc.get("games", []):
        ev = next((e for e in evs if _same_team(g.get("away"), e["away"]) and _same_team(g.get("home"), e["home"])), None)
        if ev is None or ev["state"] != "pre":
            picks += bool(g.get("totalsFavors"))
            continue  # not found, or already started: keep whatever it has
        before = {k: g.get(k) for k in FIELDS}
        if not ev["regular"]:
            for k in FIELDS:
                g.pop(k, None)
        else:
            lines = espn.pickcenter_lines(session, "basketball", "nba", ev["id"], with_open=True)
            if lines.get("total") is not None:
                g["totalsLine"] = lines["total"]
            spread = lines.get("homeSpread", g.get("homeSpread"))
            inj = injury_status(session, ev["id"])
            def status(team, inj=inj):
                if inj is None:
                    return None
                merged = {}
                for k, v in inj.items():
                    if _same_team(team, k):
                        merged.update(v)
                return merged
            def absent(team):
                st = status(team)
                return None if st is None else {pid for pid, v in st.items() if v[1] == "out"}
            watch = []
            rules = evaluate(g, rows, date_str, since, spread, points, absent, status, watch, total=g.get("totalsLine"),
                             total_open=lines.get("totalOpen", (g.get("totalsLock") or {}).get("open")))
            # Rule 25 is graded at the line when it first showed (near the open, where its
            # edge is): lock it then, and keep it while the rule still fires.
            if any(r["rule"] == 25 for r in rules) and verdict(rules) and g.get("totalsLine") is not None:
                if not g.get("totalsLock"):
                    g["totalsLock"] = {"line": g["totalsLine"], "open": lines.get("totalOpen"),
                                       "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                g["totalsLine"] = g["totalsLock"]["line"]
                for r in rules:
                    if r["rule"] == 25:
                        r["detail"] += f" Locked at {g['totalsLock']['line']:g}, the total when this first showed."
            else:
                g.pop("totalsLock", None)
            if watch:
                g["totalsWatch"] = watch
            else:
                g.pop("totalsWatch", None)
            side = verdict(rules)
            if rules and not side:
                print(f"  {date_str} {g['away']} @ {g['home']}: rules {[r['rule'] for r in rules]} disagree -- no pick")
            if side and g.get("totalsLine") is not None:
                g["totalsFavors"] = side
                g["totalsRules"] = rules
                g["totalsCheck"] = " ".join(f"Rule {r['rule']}: {r['detail']}" for r in rules)
                picks += 1
                print(f"  {date_str} {g['away']} @ {g['home']}: {side} {g['totalsLine']:g} -- rules {[r['rule'] for r in rules]}")
            else:
                for k in ("totalsFavors", "totalsRules", "totalsCheck"):
                    g.pop(k, None)
        if {k: g.get(k) for k in FIELDS} != before:
            changed += 1
    if changed:
        store.write_doc("nba", date_str, doc)
    print(f"{date_str}: {picks} NBA Totals pick(s).")


def backfill(points, rows, dates):
    with open(LINES_CSV, encoding="utf-8") as f:
        lines = list(csv.DictReader(f))
    today = today_et_str()
    total_picks = 0
    for date_str in dates:
        if date_str >= today:
            continue
        doc = store.read_doc("nba", date_str)
        if doc is None:
            continue
        since = season_start(date_str)
        changed = 0
        for g in doc.get("games", []):
            if g.get("totalsBackfill") == BACKFILL_VERSION or (g.get("totalsFavors") and not g.get("totalsBackfill")):
                continue  # already checked with every rule, or a live pick
            if not isinstance(g.get("awayScore"), (int, float)) or not isinstance(g.get("homeScore"), (int, float)):
                continue  # not final
            ln = next((r for r in lines if r["date"] == date_str and _same_team(g.get("away"), r["away"])
                       and _same_team(g.get("home"), r["home"])), None)
            try:
                total, spread = float(ln["total_close"]), float(ln["spread_close"])
            except (TypeError, ValueError):
                continue  # no archived closing line
            try:
                total_open = float(ln["total_open"])
            except (TypeError, ValueError):
                total_open = None
            def absent(team, gid=ln["game_id"]):
                """Players out of this finished game: anyone not in its box score."""
                points.get(gid, team)  # makes sure the game's box is cached
                names = list(((points.data.get(gid) or {}).get("pts") or {}))
                key = next((k for k in names if _same_team(team, k)), None)
                box = points.get(gid, key) if key else None
                return None if box is None else _NotIn(box)
            rules = evaluate(g, rows, date_str, since, spread, points, absent, total=total, total_open=total_open)
            side = verdict(rules)
            if [r["rule"] for r in rules] == [25] and total_open is not None:
                total = total_open  # rule 25 alone is graded at the opening total (backfill's stand-in for the line it would have locked)
            before = (g.get("totalsFavors"), [r["rule"] for r in g.get("totalsRules") or []])
            g["totalsBackfill"] = BACKFILL_VERSION  # checked with every rule, even when none fired, so it's never re-done
            # A game with no pick keeps the line recorded before tip-off; a backfilled pick uses the closing line.
            for k in (("totalsLine",) if side else ()) + ("totalsFavors", "totalsRules", "totalsCheck", "totalsCorrect", "totalsReturn"):
                g.pop(k, None)
            if side:
                g["totalsLine"], g["totalsFavors"], g["totalsRules"] = total, side, rules
                g["totalsCheck"] = " ".join(f"Rule {r['rule']}: {r['detail']}" for r in rules) + (
                    " (backfilled at the DraftKings opening total)" if [r["rule"] for r in rules] == [25]
                    else " (backfilled from the DraftKings closing line)")
                total_picks += 1
                if before != (side, [r["rule"] for r in rules]):
                    print(f"  {date_str} {g['away']} @ {g['home']}: {side} {total:g} -- rules {[r['rule'] for r in rules]}")
            elif before[0]:
                print(f"  {date_str} {g['away']} @ {g['home']}: was {before[0]} {before[1]}, now no pick (rules {[r['rule'] for r in rules]})")
            changed += 1
        if changed:
            store.write_doc("nba", date_str, doc)
    print(f"backfilled {total_picks} NBA Totals pick(s).")


class _NotIn:
    """'Players out' for a finished game: anyone not in its box score."""
    def __init__(self, box):
        self.box = box

    def __contains__(self, pid):
        return pid not in self.box


def main():
    from nba_stats_signals import BoxCache
    session = espn.make_session()
    points = BoxCache(session)
    with open(SCORES_CSV, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    try:
        if sys.argv[1:2] == ["--backfill"]:
            start = season_start(today_et_str())
            backfill(points, rows, sys.argv[2:] or [d for d, _ in store.list_docs("nba") if d >= start])
            return
        for d in sys.argv[1:] or [today_et_str()]:
            run_for_date(session, points, rows, d)
    finally:
        points.save()


if __name__ == "__main__":
    main()
