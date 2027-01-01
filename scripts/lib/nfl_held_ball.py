"""The "Held the ball, barely won" check for the NFL storyline of the same name
(scripts/nfl_storylines.py, key `held_ball`; the user's ask, 2027-01-01: does a team with a
huge time of possession that only wins narrowly flop the next week?).

The spot: a team that had the ball for 55%+ of its last game (33 of 60 minutes, overtime
counted) but won by only 1-3 points, and is FAVORED in its next game. Fade it.

Backtest (ESPN box scores and the median of the sportsbooks' spreads, regular seasons 2012-2025
without 2020, next game not at a neutral site): 64-40 for the fade (61.5%), 2012-18 31-19,
2019-25 33-21, 10 of 13 seasons ahead. Next game home 47-29, away 17-11; without overtime games
55-34. By share: 50%+ 54.6%, 52%+ 55.3%, 54%+ 58.2%, 56%+ 62.1%, 58%+ 61.1%, 60%+ 20-16. It
needs all three parts: won by 4-7 is 72-70, won by 8+ 232-240, 45-55% of the ball and won by 1-3
89-111, an underdog next 44-47. 2020, left out as in the other NFL storylines, was 8-1. They
still won about as often as favorites like them should (59% vs 64%): it's about the spread.
Found among dozens of splits, so the record is optimistic.

Live data: the team's last finished game this season (lib/nfl_steady_control.last_game) and its
possession from data/raw/nfl_possession.json, else ESPN's summary (all windows added up match
ESPN's box score within 0.11 points of share on all 241 games of 2026).
"""
from lib import nfl_steady_control

MIN_SHARE = 0.55
MAX_MARGIN = 3
BACKTEST = (64, 40)  # for the fade, 2012-2025 without 2020


def check(session, date_str, team, line):
    """{share, margin, fact} when the spot fits, else None (also when something it needs is
    unknown). `line` is the team's own spread today (negative = favored)."""
    if line is None or line >= 0:
        return None
    lg = nfl_steady_control.last_game(team, date_str)
    if not lg:
        return None
    d, eid, side, pf, pa, opp = lg
    if not 1 <= pf - pa <= MAX_MARGIN:
        return None
    p = nfl_steady_control.possession(session, eid)
    if not p:
        return None
    me = sum(p[side])
    tot = me + sum(p["h" if side == "a" else "a"])
    if not tot or me / tot < MIN_SHARE:
        return None
    fact = (f"had the ball {me // 60:g}:{int(me % 60):02d} ({100 * me / tot:.0f}%) in its last game but won by only "
            f"{pf - pa:g} ({pf:g}-{pa:g} vs {opp}, {d[5:]}), and is a {-line:g}-point favorite now")
    return {"share": me / tot, "margin": pf - pa, "fact": fact}
