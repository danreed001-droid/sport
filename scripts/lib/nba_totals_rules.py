"""NBA Totals rule names and backtests, shared by scripts/nba_totals_signals.py
(which flags the games), score_slate.py (grading) and build_site.py (the pick
sheet). Rules 4-8 bet the full-game UNDER, rule 3 the OVER, against the
closing total. Rules 5, 7 and 8 are narrower slices of 4 and 6, so they
usually fire together with them. Only rules that backtested at 61%+ are kept.

Backtested on 2022-23 through 2025-26 regular-season games (lines from
DraftKings closing totals since 2025-11-25 and a pre-game snapshot before
that). Rules 4 and 5 were found on 2022-24 and held on 2024-26; 3, 6, 7 and
8 are on trial.

Rule 25 (2026-12-06) is the exception to the 61% bar, at the user's request: the
Poisson total vs the opening line, 57.0% at the open (2023-24 to 2025-26, games
where both teams have 2+ days off left out), graded at the line locked when it
first shows.

2026-12-06 audit (replays of the live code on ESPN closing lines, 2018-19 and
2021-22 to 2025-26): rules 3, 14, 16, 23 and 25 were tightened where the
replay showed the effect fading (rest, near pick'ems); 9, 10, 20, 21 and 22
carry the replay's records; 22 is below the 61% bar on that replay."""

# Retired 2026-11-03 (only rules that backtested at 61%+ are kept): 1, under
# when the spread is 3 points or less (54.2%, 637-539); 2, under when the road
# team is coming off an OT game (55.3%, 131-106). Numbers aren't reused.
RULE_NAMES = {
    3: "Over when the home team won its last game and that game's 30-39 point scorer is out, home team not on a back-to-back (on trial)",
    6: "Under when a team lost at home to a worse-record team and now plays on the road vs. a better-record team (on trial)",
    9: "Under when the home team is back from a 20+ road win, now vs. a weaker team and rested, and wasn't a 7+ pt favorite in that win (on trial)",
    10: "Under when the home team is back from a 20+ road win, now vs. a weaker team, and wasn't a 7+ pt favorite in that win (on trial)",
    14: "Under when the home team is back from a 20+ road win 2 or fewer days ago, now vs. a weaker team (on trial)",
    16: "Over when a team lost by 30+ on the road last game and now faces a weaker team, spread 3.5+ (on trial)",
    20: "Revenge: under when the team that lost the last meeting at home earlier this season is the underdog with the better record (on trial)",
    21: "Revenge: under when the team that lost the last meeting at home by 10-19 is the underdog with the better record (on trial)",
    23: "Over when the home team's last game, 2-3 days ago, went over its total by 10+ and the road team allowed 130+ in its last game (on trial)",
    24: "Over late in the season (home team 66+ games played) when both teams lost their last game (on trial)",
    25: "Poisson model 6+ points off the opening total, not when both teams have 2+ days off: bet its side, locked at the line when it first shows (on trial, below the 61% bar)",
    22: "Under in a near pick'em (spread 2 or less) when the total is 3+ above the teams' season scoring averages and a team's last five went over by 6+ a game (on trial, below the 61% bar in the 2026-12-06 audit)",
}
RULE_BACKTEST = {
    3: "72.7% overs, 48-18 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out), home team not on a back-to-back (audit 2026-12-06: 9-12 on a back-to-back, now left out); unseen 2018-19 + 2021-22: 12-7; 2024-25 to 2026-27 so far 19-3",
    6: "62.2% unders, 107-65 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out); unseen when found, 2018-19 + 2021-22: 38-30",
    9: "61.4% unders, 43-27 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out), replayed in the 2026-12-06 audit; unseen 2018-19 + 2021-22: 16-13",
    10: "61.8% unders, 55-34 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out), replayed in the 2026-12-06 audit; unseen 2018-19 + 2021-22: 22-17",
    14: "63.0% unders, 68-40 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out), blowout 2 or fewer days ago (audit 2026-12-06: 18-20 with 2+ days off, now left out; any rest it was 86-60, 58.9%); unseen 2018-19 + 2021-22: 22-18",
    16: "72.5% overs, 29-11 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out), spread 3.5+ (audit 2026-12-06: 10-10 in near pick'ems, now left out); unseen 2018-19 + 2021-22: 6-5",
    20: "67.0% unders, 61-30 (2018-19 and 2021-22 to 2025-26, replayed in the 2026-12-06 audit); unseen 2018-19 + 2021-22: 21-12; 2024-25 to 2026-27 so far 15-10",
    21: "66.3% unders, 65-33 (2018-19 and 2021-22 to 2025-26, replayed in the 2026-12-06 audit); unseen 24-10; 2024-25 to 2026-27 so far 21-14",
    23: "64.9% overs, 120-65 (2018-19 and 2021-22 to 2025-26), home team on 1-2 days off (audit 2026-12-06: 19-18 on a back-to-back and 3-7 with 3+ days off, now left out); unseen 2018-19 + 2021-22: 21-14; 2024-25 to 2026-27 so far 54-27",
    24: "61.2% overs, 205-130 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 64-50; 2024-now 75-45",
    25: "57.0% at the opening total, overs and unders, 346-261 (2023-24 to 2025-26, ESPN openers), both teams on 2+ days off left out (audit 2026-12-06: 13-26 there, losing every season); 2023-24 154-124, 2024-25 98-71, 2025-26 94-66; at the close about 50%",
    22: "57.7% unders, 97-71 (2018-19 and 2021-22 to 2025-26; audit 2026-12-06 replay, below the 61% bar; claimed 108-66 when found); unseen 2018-19 + 2021-22: 44-37; 2024-25 to 2026-27 so far 14-15",
}

# Retired 2026-11-03 (under 61% on 2018-19 and 2021-22 to now): 4, 5, 11, 12, 13, 15, 17, 18, 19. Earlier: 1, 2.
# Also retired 2026-11-03 for going under 55% on the unseen seasons (2018-19 +
# 2021-22): 7, 8.
# Their code paths stay in nba_totals_signals.py but never pick; numbers aren't reused.
RETIRED = {1, 2, 4, 5, 7, 8, 11, 12, 13, 15, 17, 18, 19}

OVER_RULES = {3, 16, 23, 24}  # rule 25 bets either side (its "side" in totalsRules)
OT_LOOKBACK_DAYS = 10


# Rules 4-8 are overlapping slices of one situation (a home loss to a
# worse-record team): several on one game count as one family, not "stacked".
FAMILY = {**{n: "home-upset-loss" for n in range(4, 9)}, **{n: "home-after-road-blowout" for n in range(9, 16)},
          **{n: "both-b2b" for n in range(17, 20)}, **{n: "revenge" for n in range(20, 22)}}


def families(nums):
    return len({FAMILY.get(n, n) for n in nums})
