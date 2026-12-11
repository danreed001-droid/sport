"""Shared game-id and flat-$100 grading logic for the GitHub Pages pick sheet:
used by build_site.py (scoreboard) and intake_picks.py (the issue-driven
workflow that commits your picks into data/mypicks/)."""
import re

BIG_DOG_LIMIT = 7
BIG_DOG_SPORTS = {"nfl", "cfb", "ncaab"}
HEAVY_FAV_ML = -400  # any sport: a pick priced this short or shorter isn't a moneyline bet
DEFAULT_SPREAD_ODDS = -110


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-")


def game_id(sport, date_str, g):
    parts = [sport, date_str, slug(g.get("away")), slug(g.get("home")), slug(g.get("time"))]
    return "-".join(p for p in parts if p)


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def side_of(g, team):
    if team == g.get("away"):
        return "away"
    if team == g.get("home"):
        return "home"
    if isinstance(team, str) and team.lower() == "draw" and _num(g.get("drawMoneyline")):
        return "draw"
    return None


def team_for(g, side):
    return "Draw" if side == "draw" else g.get(side)


STATS_LINE_KEYS = ("homeSpread", "awaySpread", "homeSpreadOdds", "awaySpreadOdds", "homeMoneyline", "awayMoneyline")


def stats_view(g):
    """The game as NBA Stats is graded: its live line (statsLine, kept from
    ESPN's pickcenter until tip-off by nba_stats_signals.py) in place of the
    slate's spread, odds and moneylines. Falls back to statsSpread alone, then
    to the slate. Every other model is graded at the slate's line."""
    line = g.get("statsLine") or {}
    if not line and g.get("statsSpread") is not None:
        line = {"homeSpread": g["statsSpread"], "awaySpread": -g["statsSpread"]}
    if not line:
        return g
    return {**g, **{k: line[k] for k in STATS_LINE_KEYS if line.get(k) is not None}}


def mine_view(g, pick):
    """The game as one of your picks is graded: the spread, its odds and the
    moneyline saved with the pick when you submitted it (an alternate line
    included), in place of the slate's current ones."""
    if not pick or pick.get("side") not in ("away", "home"):
        return g
    side = pick["side"]
    v = dict(g)
    if _num(pick.get("spread")):
        v[f"{side}Spread"] = pick["spread"]
        v[f"{side}SpreadOdds"] = pick.get("spreadOdds")
    if _num(pick.get("moneyline")):
        v[f"{side}Moneyline"] = pick["moneyline"]
    return v


def line_for(g, side):
    return {
        "moneyline": g.get(f"{side}Moneyline"),
        "spread": g.get(f"{side}Spread"),
        "spreadOdds": g.get(f"{side}SpreadOdds"),
    }


def is_final(doc, g):
    # a game graded before the rest of its slate is done carries "final" (score_slate.py)
    return bool(doc.get("scored") or g.get("final")) and _num(g.get("awayScore")) and _num(g.get("homeScore"))


def is_big_dog(sport, spread):
    return sport in BIG_DOG_SPORTS and _num(spread) and spread > BIG_DOG_LIMIT


def is_heavy_fav(moneyline):
    return _num(moneyline) and moneyline <= HEAVY_FAV_ML


def ml_skip(sport, ln):
    """Why a pick stays out of the moneyline record, or None if it counts:
    "dog" for a big football/college basketball dog, "fav" for a -400 or
    shorter favorite."""
    if is_big_dog(sport, ln["spread"]):
        return "dog"
    if is_heavy_fav(ln["moneyline"]):
        return "fav"
    return None


def game_total_line(g):
    """The over/under line the pick sheet offers for a game: (total, over
    odds, under odds). gameTotal comes from scripts/slate_totals.py (every
    sport); NBA games without one fall back to NBA Totals' totalsLine."""
    if _num(g.get("gameTotal")):
        return g["gameTotal"], g.get("gameTotalOverOdds"), g.get("gameTotalUnderOdds")
    if _num(g.get("totalsLine")):
        return g["totalsLine"], None, None
    return None, None, None


def grade_total(g, side, line, odds=None):
    """Your over/under pick on a final game, $100 at its stored odds (-110 if
    none): {"result": "W"|"L"|"P", "profit"}."""
    total = g["awayScore"] + g["homeScore"]
    if total == line:
        return {"result": "P", "profit": 0.0}
    won = (total > line) == (side == "over")
    return {"result": "W" if won else "L", "profit": round(payout(odds if _num(odds) else -110, won), 2)}


# Your stake on a pick (the user's ask, 2026-12-02: "bet twice the normal amount
# ... that would count to my record"): `units` on a pick, over/under or prop in
# data/mypicks/ (1 unit = $100; missing = 1). W-L stays a count of picks; every
# profit figure of yours is the $100 figure times the stake.
UNITS = (0.5, 1, 1.5, 2, 2.5, 3, 4, 5)   # the pick sheet's quick buttons
UNIT_MIN, UNIT_MAX = 0.1, 25              # any stake typed in this range (2026-12-02, the user's ask)


def stake(entry):
    """The units on one of your picks (1 when not set)."""
    u = (entry or {}).get("units") if isinstance(entry, dict) else None
    return float(u) if isinstance(u, (int, float)) and not isinstance(u, bool) and u > 0 else 1.0


def clean_units(v):
    """A submitted stake: UNIT_MIN to UNIT_MAX units, to 2 decimals; else None."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    if f != f or not UNIT_MIN <= f <= UNIT_MAX:
        return None
    f = round(f, 2)
    return int(f) if f.is_integer() else f


def staked(r, units):
    """A grade() or grade_total() result with every profit times `units`."""
    if units == 1 or not r:
        return r
    out = dict(r)
    for k in ("ml", "ats"):
        if isinstance(out.get(k), dict):
            out[k] = dict(out[k])
            if _num(out[k].get("profit")):
                out[k]["profit"] = round(out[k]["profit"] * units, 2)
    if _num(out.get("profit")):
        out["profit"] = round(out["profit"] * units, 2)
    return out


def payout(odds, won):
    if not won:
        return -100.0
    return float(odds) if odds > 0 else 10000.0 / abs(odds)


def grade(sport, g, side):
    """Grade one side of a final game. Moneyline is skipped (counted=False,
    skip says why) when the pick is an NFL, college football or college
    basketball dog of more than 7 points, or in any sport a favorite priced
    -400 or shorter. A soccer draw pick is moneyline-only."""
    if side == "draw":
        won = g["awayScore"] == g["homeScore"]
        odds = g.get("drawMoneyline")
        heavy = is_heavy_fav(odds)
        return {"ml": {"result": "W" if won else "L", "profit": round(payout(odds, won), 2) if _num(odds) else None,
                       "counted": not heavy, "skip": "fav" if heavy else None},
                "ats": {"result": None, "profit": None}}
    other = "home" if side == "away" else "away"
    mine, theirs = g[f"{side}Score"], g[f"{other}Score"]
    ln = line_for(g, side)

    skip = ml_skip(sport, ln)
    ml = {"result": None, "profit": None, "counted": skip is None, "skip": skip}
    three_way = _num(g.get("drawMoneyline"))
    # Result and profit are always computed, even when `counted` is False
    # (a -400-or-shorter favorite, or a 7+ point NFL/college dog) — the site
    # decides whether to include those in the moneyline record via a filter,
    # rather than the grading step throwing the numbers away.
    if mine != theirs or three_way:
        won = mine > theirs
        ml["result"] = "W" if won else "L"
        if _num(ln["moneyline"]):
            ml["profit"] = round(payout(ln["moneyline"], won), 2)

    ats = {"result": None, "profit": None}
    if _num(ln["spread"]):
        margin = mine - theirs + ln["spread"]
        odds = ln["spreadOdds"] if _num(ln["spreadOdds"]) else DEFAULT_SPREAD_ODDS
        if margin > 0:
            ats = {"result": "cover", "profit": round(payout(odds, True), 2)}
        elif margin < 0:
            ats = {"result": "miss", "profit": -100.0}
        else:
            ats = {"result": "push", "profit": 0.0}
    return {"ml": ml, "ats": ats}


def grade_under(g, entry):
    """One of your calls on a game (2026-12-11, the user's ask): "more likely to
    underestimate the opponent" or "least comfortable"; `entry["side"]` is the
    team you named. Not a bet. Returns that team's result: su W/L/D, its margin, ats
    cover/miss/push at the spread saved with the call (else the slate's; None
    when there's no spread, e.g. soccer), and hit -- the call was right when the
    team failed to cover, or with no spread, didn't win."""
    side = entry.get("side")
    if side not in ("away", "home") or not (_num(g.get("awayScore")) and _num(g.get("homeScore"))):
        return None
    other = "home" if side == "away" else "away"
    mg = g[f"{side}Score"] - g[f"{other}Score"]
    sp = entry.get("spread") if _num(entry.get("spread")) else g.get(f"{side}Spread")
    ats = None
    if _num(sp):
        c = mg + sp
        ats = "cover" if c > 0 else "miss" if c < 0 else "push"
    su = "W" if mg > 0 else "L" if mg < 0 else "D"
    hit = (None if ats == "push" else ats == "miss") if ats else su != "W"
    return {"su": su, "mg": mg, "ats": ats, "hit": hit, "sp": sp if _num(sp) else None}
