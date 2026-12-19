"""NBA Stats rule names and backtest rates, shared by the signal engine
(scripts/nba_stats_signals.py) and the site build (scripts/build_site.py),
which has no network dependencies. Each rule only fires on the rest days
where it backtested at 62%+ ATS; the rates below are for those days.
Retired: rule 4 (no rest situation cleared 62%); rules 1, 3, 6, 7, 8, 10,
11, 12 and 15, which went under 60% ATS when replayed on 2023-24 and 2024-25
-- seasons none of the rules were found on; and rules 5 and 13, which then
went under 60% on 2018-19 and 2019-20 too. Rules 18-29 are newer and on
trial: found on 2022-23 to 2025-26 and not yet replayed on unseen seasons.
A "road-upset winner" (20-29) won its last game on the road at a team with a
better record; "less than a 7-pt dog" includes being favored in that game."""

RULE_NAMES = {
    2: "Fade an OT winner vs. a stronger team (0-2 days off)",
    9: "Fade a late comeback on the back-to-back (under 60 games played)",
    16: "Back a home team on a back-to-back after losing to a team that shot 50%+ from three",
    17: "Fade a home team after a win where it allowed 130+ (any rest)",
    20: "Fade a road-upset winner now home vs. a stronger team, rested, after winning by 1-9 as less than a 7-pt dog (on trial)",
    21: "Fade a road-upset winner now home vs. a stronger team, after winning by 1-9 as less than a 7-pt dog (on trial)",
    24: "Fade a road-upset winner now home, rested, after winning by 1-9 as less than a 7-pt dog (on trial)",
    28: "Fade a road-upset winner now home after winning by 1-9 as less than a 7-pt dog (on trial)",
    36: "Back a team on the road after a 30+ point home loss (on trial)",
    37: "Back a team on the road, rested, after a 30+ point home loss (on trial)",
    39: "Back a road team vs. a stronger team after a 20-29 point road loss where it wasn't a 7+ pt dog (on trial)",
    43: "Both teams on a back-to-back: back a home team favored by 5+ that played on the road last night (on trial)",
    44: "Revenge: back a team at home with the worse record after losing the last meeting by 10-19 as the favorite, not on a back-to-back (on trial)",
    45: "Revenge: back a team with the worse record after losing the last meeting by 10-19 as the favorite, its 2nd+ straight loss to them, not on a back-to-back (on trial)",
    46: "Revenge: back a favored team with the worse record after losing the last meeting as the favorite, its 2nd+ straight loss to them (on trial)",
    47: "Revenge: back a team with the worse record whose last meeting, last season, was a 10-19 point loss (its only straight loss to them) (on trial)",
    48: "Revenge: fade a home favorite that lost the last meeting at home as the underdog (on trial)",
    49: "Fade a 7+ point underdog on a back-to-back that used 8 or fewer players (10+ min) last game (on trial)",
    50: "Back the favorite when 60%+ of spread bets are on a 7+ point underdog but the line moved 1-4.5 pts toward the favorite (on trial)",
    51: "Back a losing-record team that won its last two games by 10+ each, with at least a day off (on trial)",
    52: "Back a home team that beat the spread by 15+ in each of its last two games, with at least a day off (on trial)",
    53: "Back a home favorite of 10+ vs. a team at .300 or worse on the second night of a back-to-back (on trial)",
    54: "Back a home team that covered its last two games, in its first 20 games of the season, with at least a day off (on trial)",
    55: "Back a road team in its first road game after 3+ straight at home, 1,000+ miles away, after a loss, with at least a day off (on trial)",
    56: "Fade a team on a back-to-back that won last night with a player logging 40+ minutes (on trial)",
    57: "Back a team beating the spread by 6+ a game over its last five vs. an opponent with no double-digit rebounder in its last two games, with at least a day off (on trial)",
    58: "Fade a team that won its last game by 1-5 when tonight's opponent scored 130+ in its last game (on trial)",
    59: "Fade a home team in its first game back from 4+ straight road games when it's being outscored by 5+ a game, with at least a day off (on trial)",
    60: "Back a team that won its last two by 10+ vs. an opponent whose last game went over its total by 20+ (on trial)",
    61: "Fade a team at .250 or worse (8+ games) that used 8 or fewer players for 10+ minutes in its last game (on trial)",
    62: "Back a team that covered its last 3+ games vs. an opponent whose top scorer scored 10+ over his average last game, with at least a day off (on trial)",
    63: "Fade a team on a back-to-back that won last night shooting 45%+ from three (25+ attempts), unless it's a 10+ point favorite (on trial)",
    64: "Back a home team covering 60%+ this season vs. a team that's .250 or worse on the road, with at least a day off (on trial)",
    66: "Back a team that has missed the spread by 6+ a game over its last five when the opponent's last game went to overtime (on trial)",
    69: "Fade a team that beat the spread by 20+ in a close-spread game (within 3), now vs a better-record team (on trial)",
    70: "Back a home team that missed the spread by 20+ in a close-spread game (within 3), now vs a worse-record team, with 0-2 days off (on trial)",
    68: "Back a team with 4+ days since its last game vs an opponent on 2, at home or as an underdog (on trial)",
    71: "Fade a home team in its first game back from a 3+ game road trip that ended 2+ time zones west, with 0-2 days off (on trial)",
    72: "Back a team that lost its last game when the opponent's top scorer is back tonight after missing its last game(s) (on trial)",
    73: "Back a favored team whose offense gets bottom-5 shot quality this season vs. an opponent whose defense allows bottom-5 shot quality (on trial)",
    74: "Fade a team on a back-to-back that won last night while out-shot (lower blended shooting %, a made three counting 1.5) (on trial)",
    75: "Back an underdog with a losing record that won 3+ of its last 5 when the favorite's last game was a win over a .600+ team, not at a neutral site (on trial)",
    67: "Fade an Eastern home team in its first game back from a road game on the Pacific coast (3 time zones west) (on trial)",
    65: "Near pick'em (spread within 2.5): back the team facing an opponent that plays 60+ more minutes a game of players 6'4\" and under (on trial)",
}
RULE_BACKTEST = {
    2: "67.4% ATS, 91-44 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay, 0-2 days off); unseen 2018-19 + 2021-22: 37-16; 2024-now 27-10; 3+ days off (5-5) left out, any rest was 96-49",
    9: "75.4% ATS, 49-16 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay, under 60 games played); unseen 2018-19 + 2021-22: 16-4; 2024-now 15-7; 60+ games (14-14) left out, all games was 63-30",
    16: "69.0% ATS, 29-13 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out)",
    17: "61.2% ATS, 60-38 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 15-6; 2024-now 22-19 (2025-26 12-12): below the bar in the 2026-12-06 audit, on trial",
    20: "61.9% ATS, 39-24 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 9-11; 2024-now 10-7: below the bar in the 2026-12-06 audit, on trial",
    21: "60.3% ATS, 47-31 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 10-12; 2024-now 15-10: below the bar in the 2026-12-06 audit, on trial",
    24: "59.7% ATS, 74-50 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 20-18; 2024-now 22-17: below the bar in the 2026-12-06 audit, on trial",
    28: "58.6% ATS, 85-60 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 21-21; 2024-now 28-21; on a back-to-back 11-10: below the bar in the 2026-12-06 audit, on trial",
    36: "64.9% ATS, 48-26 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out); unseen when found, 2018-19 + 2021-22: 14-8",
    37: "64.6% ATS, 42-23 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out); unseen when found, 2018-19 + 2021-22: 12-6",
    39: "60.3% ATS, 41-27 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 12-9; 2024-now 12-8; just under the bar in the 2026-12-06 audit",
    43: "64.9% ATS, 37-20 (2018-19 and 2021-22 to now; 2019-20 and 2020-21 left out); unseen when found, 2018-19 + 2021-22: 13-8",
    44: "70.5% ATS, 55-23 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay, revenge team not on a back-to-back); unseen 2018-19 + 2021-22: 19-5; 2024-now 17-14; on a back-to-back (4-7) left out",
    45: "66.7% ATS, 58-29 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay, revenge team not on a back-to-back); unseen 2018-19 + 2021-22: 18-8; 2024-now 18-9; on a back-to-back (6-15) left out, all was 64-44",
    46: "62.2% ATS, 74-45 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 25-12; 2024-now 19-17",
    47: "60.9% ATS, 123-79 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 41-26; 2024-now 45-29; just under the bar in the 2026-12-06 audit",
    48: "62.9% ATS, 90-53 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 24-12; 2024-now 34-27",
    50: "61.8% ATS, 89-55 (Action Network consensus lines, openers and bet splits; 2024-25: 43-30, 2025-26: 46-24)",
    49: "69.5% ATS, 82-36 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 20-7; 2024-now 28-13",
    51: "69.2% ATS, 101-45 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 35-13; 2024-now 43-18",
    52: "65.1% ATS, 54-29 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 17-9; 2024-now 25-8",
    53: "66.7% ATS, 76-38 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 23-14; 2024-now 31-10",
    54: "58.6% ATS, 157-111 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 58-36; 2024-now 46-39; vs a team under .400 35-41: below the bar in the 2026-12-06 audit, on trial",
    55: "66.0% ATS, 97-50 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 33-16; 2024-now 30-19",
    56: "62.2% ATS, 120-73 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 41-21; 2024-now 38-22",
    57: "61.9% ATS, 135-83 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 36-24; 2024-now 60-38",
    58: "63.6% ATS, 119-68 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 30-18; 2024-now 58-22",
    59: "65.1% ATS, 69-37 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 21-7; 2024-now 27-16",
    60: "61.7% ATS, 108-67 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 42-18; 2024-now 42-28",
    61: "61.1% ATS, 118-75 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 33-21; 2024-now 42-22",
    62: "63.9% ATS, 69-39 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 32-12; 2024-now 19-14",
    63: "61.9% ATS, 140-86 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay, not when the faded team is a 10+ favorite); unseen 2018-19 + 2021-22: 48-24; 2024-now 36-28, 2025-26 13-16; 10+ favorites (fade 10-17) left out",
    64: "59.1% ATS, 94-65 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 22-26 (2018-19, 2021-22 and 2022-23 all losing); 2024-now 46-18: below the bar in the 2026-12-06 audit, on trial",
    66: "63.0% ATS, 85-50 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 32-17; 2024-now 23-15",
    69: "65.4% ATS, 51-27 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 14-11; 2024-now 17-9; climbs 15+ 56.9% / 25+ 68.8% (first backtest)",
    70: "65.1% ATS, 28-15 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay, 0-2 days off); unseen 2018-19 + 2021-22: 13-7; 2024-now 6-2; any rest was 57.1% (28-21; 3+ days off 0-6, cut chosen after looking): below the bar in the 2026-12-06 audit, on trial",
    71: "62.0% ATS, 80-49 (2021-22 to 2025-26; 2018-19 not replayed); every season positive (2021-22 12-10); 2024-now 36-16; 3+ days off 9-10 left out",
    72: "61.1% ATS, 240-153 (2018-19 and 2021-22 to 2025-26, who actually played); unseen 2018-19 + 2021-22: 73-44; 2024-now 78-52; every season positive; after the backed team's win 212-227 (left out)",
    73: "60.7% ATS, 136-88 (2018-19 and 2021-22 to 2025-26, closing spreads; shot quality from NBA.com's closest-defender splits); unseen 2018-19 + 2021-22: 42-35; 2024-25 and 2025-26 39-26; 2021-22 15-16 the losing season; as the underdog 66-80 (left out); below the 61% bar, found in a search after looking",
    74: "60.4% ATS, 131-86 (2018-19 and 2021-22 to 2025-26, closing spreads; shots from NBA.com's tracking totals, within a point of the box score on 81% of games); unseen 2018-19 + 2021-22: 38-29; 2024-now 46-34 (2024-25 20-21 the losing season); with a day off 381-391 (left out); below both bars, on trial at the user's call",
    68: "60.6% ATS, 109-71 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay); unseen 2018-19 + 2021-22: 40-33; 2024-now 31-16: below the bar in the 2026-12-06 audit, on trial",
    75: "60.4% ATS, 64-42 (2018-19 and 2021-22 to 2025-26, closing spreads); unseen 2018-19 + 2021-22: 21-16; 2024-now 24-17 (2021-22 8-10 and 2025-26 9-12 the losing seasons); a small sample: .400-.499 underdogs 48-24, under .400 16-18; with a winning-record underdog the same spot was 130-91 (left out at the user's call); losing-record underdogs that won 0-2 of their last 5 were 197-191; found in a combination search, below the 61% bar, on trial at the user's call",
    67: "67.9% ATS, 38-18 (2018-19 and 2021-22 to now); unseen 2018-19 + 2021-22: 12-3; 2024-now 16-7; 2022-23 4-7",
    65: "70.2% ATS, 85-36 (2018-19 and 2021-22 to 2025-26, 2026-12-06 audit replay, spread within 2.5); unseen 2018-19 + 2021-22: 37-17; 2024-now 27-8; spreads of 3-3.5 (34-32) left out",
}

# Retired 2026-11-03 (under 61% ATS on 2018-19 and 2021-22 to now, with the
# 2019-20 bubble and 2020-21 empty-arena seasons left out): 14, 18, 19, 22, 23, 25, 26, 27, 29, 33, 34, 38, 40, 42.
# Also retired 2026-11-03 for going under 55% on the unseen seasons (2018-19 +
# 2021-22): 35.
# Their code paths stay in nba_stats_signals.py but never pick; numbers aren't reused.
# Retired 2026-11-05: 41 (60.0%, 27-18) once 2025-26 games were dated by their
# Eastern tip-off date -- the lines archive's 2025-26 dates are UTC, a day late
# for evening games, which had miscounted some back-to-backs in the replay.
# 67 retired 2026-11-13 the day it was added: 2022-23 was a losing season (4-7).
RETIRED = {14, 18, 19, 22, 23, 25, 26, 27, 29, 33, 34, 35, 38, 40, 41, 42, 67}

# A pick two or more rule families agree on ("stacked"). 2026-12-06 audit:
# replayed with the rules as they now fire (tightened conditions, retired ones
# out; rule 50 has no history before 2024-25, so it isn't in it) on 2018-19 and
# 2021-22 to 2025-26, a game with rules on both sides left out as live: every
# season 61%+ (2022-23 the low, 38-24). Most rules were found on these seasons,
# so it's in-sample and optimistic. The old line (27-13) was the 2026-11-03
# rule set on its unseen seasons.
STACKED_BACKTEST = "72.3% ATS, 313-120 (2018-19 and 2021-22 to 2025-26 replay of the rules after the 2026-12-06 audit, in-sample); one-family picks 62.7%"


# Rules 20-29 (a road-upset win) and 35-40 (a 20+ point loss) are overlapping
# slices of one situation each, so
# several firing on one game is not independent agreement: "stacked" counts
# distinct families, not rules.
FAMILY = {**{n: "road-upset" for n in range(20, 30)}, **{n: "blowout-loss" for n in range(35, 41)},
          **{n: "both-b2b" for n in range(41, 44)}, **{n: "revenge" for n in range(44, 49)},
          51: "momentum", 52: "momentum", 54: "momentum", 57: "momentum", 60: "momentum", 62: "momentum", 49: "tired-underdog", 53: "tired-underdog", 61: "tired-underdog",
          2: "hard-win", 9: "hard-win", 56: "hard-win", 63: "hard-win", 66: "hard-win", 74: "hard-win"}


def families(nums):
    return len({FAMILY.get(n, n) for n in nums})
