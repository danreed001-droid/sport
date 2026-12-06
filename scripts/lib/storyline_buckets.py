"""How a game's storylines did by the size of their weighted net lean (the
card's tally: weight 2 for STRONG, 0.5 for WEAK, else 1): the backtest
record per sport. The pick sheet adds this season's finished games
(build_site.storyline_strength) for an all-in record that keeps updating.

Buckets of |net lean|: "1" (0-1), "1.5-2", "2.5-3", "3.5+". Values are
[wins, losses, pushes] for the side the storylines leaned to: ATS at the
closing spread (NBA, NFL, CFB), the moneyline winner (MLB), the leaned-to
team winning (soccer; a draw is a miss).
"""

BUCKETS = ("1", "1.5-2", "2.5-3", "3.5+")


def bucket(net):
    a = abs(net)
    return "1" if a <= 1 else "1.5-2" if a <= 2 else "2.5-3" if a <= 3 else "3.5+"


def net_toward_home(game):
    """The card's weighted tally as one number: + leans home, - leans away."""
    toward = {}
    for e in game.get("storylines") or []:
        lean = e.get("leans")
        if not lean:
            continue
        w = float(e.get("weight") or 1)
        toward[lean] = toward.get(lean, 0) + (-w if e.get("unit") == "not to win" else w)
    return toward.get(game.get("home"), 0) - toward.get(game.get("away"), 0)


# Recomputed 2026-12-06 after the looseness audit, replaying each sport's
# storylines as they fire now (retired ones out, tightened conditions, current
# STRONG/WEAK weights; the old rows were from 2026-11-13). NBA: 2018-19 and
# 2021-22 to 2025-26, both teams 8+ games. NFL 2010-2025, CFB FBS vs FBS
# 2015-2025, MLB 2015-2025 (2020 out in all three); NCAAB AP Top 25 games
# 2015-16 to 2025-26 without 2020-21; soccer the seasons with prices. MLB and
# soccer are judged against the odds' implied win %, not 50%. Optimistic: the
# audit's tightened conditions were chosen on these same seasons.
BACKTEST = {
    "nba": {"1": [1589, 1404, 28], "1.5-2": [702, 495, 16], "2.5-3": [183, 104, 4], "3.5+": [36, 13, 0]},
    "ncaab": {"1": [1340, 1240, 33], "1.5-2": [669, 607, 17], "2.5-3": [399, 300, 6], "3.5+": [299, 204, 9]},
    "nfl": {"1": [778, 652, 47], "1.5-2": [193, 131, 10], "2.5-3": [48, 21, 0], "3.5+": [4, 3, 1]},
    "cfb": {"1": [933, 780, 18], "1.5-2": [100, 69, 4], "2.5-3": [14, 9, 0], "3.5+": [3, 2, 0]},
    "mlb": {"1": [282, 253, 0], "1.5-2": [334, 255, 0], "2.5-3": [9, 7, 0], "3.5+": [0, 0, 0]},
    "soccer": {"1": [268, 423, 0], "1.5-2": [0, 0, 0], "2.5-3": [0, 0, 0], "3.5+": [0, 0, 0]},
}
NOTES = {
    "nba": "NBA 2018-19 and 2021-22 to 2025-26, the storylines as they fire after the 2026-12-06 audit; optimistic, since each storyline was kept, and several tightened, after looking",
    "ncaab": "games with an AP Top 25 team, 2015-16 to 2025-26 without 2020-21, storylines as of the 2026-12-06 audit; bigger leans are almost all toward the home team (2.5-3: 88%, 3.5+: 98%; home teams covered 52.4%), so part of the climb is home court counted several times",
    "nfl": "NFL regular seasons 2010-2025 without 2020, storylines as of the 2026-12-06 audit (Lucky favorite 2016-2025 only: no injury data before); the tightened conditions were chosen on these seasons, so optimistic",
    "cfb": "FBS vs FBS regular seasons 2015-2025 without 2020, storylines as of the 2026-12-06 audit (the numbers-say-under total isn't a side, so it isn't counted)",
    "mlb": "MLB 2015-2025 without 2020, storylines as of the 2026-12-06 audit; the odds priced the leaned team at 47.3% (1), 52.1% (1.5-2) and 51.7% (2.5-3), so judge the win % against those",
    "soccer": "big five leagues, MLS and Liga MX, priced seasons 2019-20 to 2025-26, storylines as of the 2026-12-06 audit; only 1-point leans happen (no two soccer storylines point the same way), and the leaned team was priced to win 34.3%, so 38.8% beat the odds",
}
