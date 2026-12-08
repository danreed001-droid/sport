"""NFL Stats rule names and backtest rates, shared by the signal engine
(scripts/nfl_stats_signals.py) and the site build (scripts/build_site.py),
which has no network dependencies. Backtested on every NFL regular-season
game 2020-2025 with ESPN closing spreads (core odds feed); it was one of 20
ideas set before looking, found on 2020-23 and confirmed on 2024-25.
Rule 2 came from a second batch of pre-set ideas and was checked on
2017-2025; the NFL bar is 60% (smaller samples than the NBA's 62%).
The 2026-12-06 audit replayed them on 2010-2025 (without 2020); the records
below are that replay, and the rules that were about break-even before they
were found are marked on trial."""

RULE_NAMES = {
    1: "Back a home underdog of 7+ points (fade a road favorite of 7+) (on trial)",
    2: "Fade a team that won its last game as a 7+ point underdog, 8 or fewer days ago (on trial)",
    3: "Back an underdog whose top rusher ran for 150+ yards last game",
    4: "Fade a home team vs. a weaker team after its QB threw for 300+ yards in a win (on trial)",
    5: "Back a road team after a 10+ point loss with 3+ turnovers and yards within 75, weeks 1-12 (on trial)",
    6: "Fade a team that gained 500+ yards, 300+ of them passing, last game (on trial)",
    9: "Fade a team after a game with both a 100-yard rusher and a 350-yard passer",
    10: "Bet on the ATS record catching up: back a winning team covering under 40%, fade a losing team covering 60%+ (on trial)",
    11: "Back a healthy home underdog of 3+ vs. a favorite that won 2 of its last 3 while outgained (lucky favorite)",
    12: "Fade a road team that led by 10+ at the half last game while allowing 6+ yards a play in that half, at a better-record team (on trial)",
}
# 2026-12-06 audit (nflverse closing lines and play-by-play, 2010-2025
# without 2020): rules 1, 2, 4, 5, 6 and 10 were about break-even on the
# seasons before they were found, so they keep firing on trial with these
# replayed records. Rule 2 now needs the upset 8 or fewer days ago, rule 5
# weeks 1-12, and rule 10's fade side 7+ games with a line.
RULE_BACKTEST = {
    1: "55.4% ATS, 148-119 (2010-2025 without 2020); 2010-19 79-78, 2021-25 69-41 -- failed the seasons before it was found in the 2026-12-06 audit (on trial)",
    2: "54.4% ATS, 93-78 (2010-2025 without 2020, upset 8 or fewer days ago); 2010-16 41-42, 2017-25 52-36 -- failed the seasons before it was found in the 2026-12-06 audit (on trial)",
    3: "61.4% ATS, 27-17 (2017-2025); 2010-25 without 2020 54-41 (56.8%), small sample",
    4: "57.1% ATS, 125-94 (2010-2025 without 2020); 2010-16 51-48, 2017-25 74-46 -- failed the seasons before it was found in the 2026-12-06 audit (on trial)",
    5: "56.6% ATS, 64-49 (2010-2025 without 2020, weeks 1-12); 2010-16 27-31, 2017-25 37-18 -- failed the seasons before it was found in the 2026-12-06 audit (on trial)",
    6: "54.5% ATS, 114-95 (2010-2025 without 2020); 2010-16 51-51, 2017-25 63-44 -- failed the seasons before it was found in the 2026-12-06 audit (on trial)",
    9: "83.3% ATS, n=24 (2017-2025); 2017-21 14-4, 2022-25 6-0; no losing season (small sample)",
    10: "57.5% ATS, 154-114 (2010-2025 without 2020: back side 63-48, fade side 91-66 with 7+ games with a line); 2010-16 60-51 -- failed the seasons before it was found in the 2026-12-06 audit (on trial)",
    11: "67.9% ATS, 19-9 (2016-2025 without 2020); 2016-19 9-6, 2021-25 10-3; found after looking (the user's call, on trial)",
    12: "54.5% ATS, 12-10 (2010-2025 without 2020); found on 2016-25 7-4, the unseen 2010-15 5-6 -- a coin flip on a tiny sample (the user's call, on trial)",
}
# A pick two or more rules agree on ("stacked"). 2026-12-06 audit: replayed
# with the rules as they now fire on 2010-2025 without 2020 (rule 11 from 2016:
# no injury data before), a game with rules on both sides left out as live.
# 2017-2025 53-14 (the old 52-15 replay); the seasons before the rules were
# found, 2010-16, 33-29 -- so most of the edge is in-sample.
STACKED_BACKTEST = "66.7% ATS, 86-43 (2010-2025 without 2020, rules after the 2026-12-06 audit); 2010-16 33-29, 2017-25 53-14; one-rule picks 55.1%"
