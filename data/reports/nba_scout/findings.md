# What carries from one game to the next? (NBA scouting facts, 2025-26)

Built 2026-12-12 from `scripts/nba_scout.py` (ESPN box score + play-by-play for every
regular-season game) and the per-game reports in this folder. Question: does anything a
scout would write about a team's **last** game predict its **next** game against the
spread or the total?

## How it was tested

- **Facts per team-game (54):** margin, cover, over/under, points per possession (both
  ways), the possession battle (extra shots, offensive rebounds, turnovers, steals), shot-making
  (eFG, threes made/attempted/rate), free throws, paint, fast break, blocks, assists, the
  top scorer's points/assists/share of shots/jumper share, everyone else's FG%, bench points,
  rotation size, most minutes by one player, biggest runs, largest lead and deficit, halftime
  and 4th-quarter margins, pace. Each was cut at the top and bottom 15%, for all teams and
  separately after a win or a loss. There were also story flags: won while shooting worse, lost
  while winning the possession battle, blew a 10+ lead, came back from 10+, the star scored
  25+ with 2 or fewer assists, the star was held under 38%, the opponent's star scored 30+, OT,
  close late.
- **Both sides:** the team's own last game and tonight's opponent's last game.
- **Found on 2025-26** (2,300 team-games with a line); a pattern counted at 60+ games,
  56%+ or 44%-, |z| >= 2.
- **Checked on unseen seasons:** 2024-25 (2,236) and 2026-27 to Dec 11 (562).
- **Luck check:** the same search with each team-game's last-game facts shuffled onto another
  team-game (60 times).

## Result

| Bet | Patterns in 2025-26 | By luck (average, 95th) | Held in 2024-25 + 2026-27 | Expected to hold by luck |
|---|---|---|---|---|
| Against the spread | **38** | 13.6, 22 | **1** (seen from both teams) | 1.9 |
| Over/under | 30 | 30.7, 45 | 0 | 1.5 |

- **2025-26 really did have more ATS patterns than luck** (38 vs about 14), but they were
  that season's own: almost none showed up in the season before or this one.
- **Totals: nothing.** The last game's box score says nothing about the next game's total
  that the closing line doesn't already know.

### The one that held: fade a team that won with a player logging 40+ minutes

| Season | Team's next game ATS | Fade |
|---|---|---|
| 2025-26 | 58-91 (38.9%) | 61.1% |
| 2024-25 | 87-110 (44.2%) | 55.8% |
| 2026-27 to date | 9-12 | 57% |

It isn't new:
- In 2024-25 it was mostly **overtime wins**: 15-33 after an OT win, and 72-77 after a
  regulation win. That is the "Overtime hangover" storyline.
- On a back-to-back it is NBA Stats **rule 56**.
- Only in 2025-26 did regulation 40-minute winners fade too (40-68).

Nothing was added to the models.

### Biggest 2025-26 patterns that fell apart (ATS of the team named)

| Last game | 2025-26 | 2024-25 | 2026-27 |
|---|---|---|---|
| Covered by a lot (top 15%), after a win | 218-163 (57%) | 181-169 (52%) | 47-46 |
| Lost while winning the possession battle (top 15% extra shots) | 81-49 (62%) | 66-64 (51%) | 14-17 |
| Won and gave up a lot of fast-break points | 48-80 (38%) | 83-65 (56%, the other way) | 9-5 |
| Won with few blocks (bottom 15%) | 58-91 (39%) | 65-73 (47%) | 18-14 |
| Opponent covered by a lot last game | 163-220 (43%) | 168-183 (48%) | 46-47 |

(The first and last rows are the same spot seen from the two teams.)

## Takeaway

What decided a game (the glass, turnovers, a hot or cold shooting night, a star who scored
without passing, a blown lead) is real in that game. It **does not carry to the next game**
in a way the closing line misses, except the hard-win fade that the models and storylines
already have. The written reports are for understanding games and context, not for picks.

## What came before 10+ covers and 10+ misses (2026-12-12)

The user's follow-up: not only patterns that carry over, but anything in a team's last
game (the facts the reports are written from) that shows up before a 10+ point cover or a
10+ point miss, together with who they play (record), home / road, the line, rest, travel
(miles from the last game's arena to tonight's) and injuries (season top scorer and points a
game sitting, star back from missing games). 4,810 team-games with a line, 2024-25 to
2026-12-11, both teams 8+ games. A 10+ cover and a 10+ miss are each 21.9% of games.

### One thing at a time

| Spot | ATS | 10+ cover | 10+ miss | 24-25 / 25-26 / 26-27 |
|---|---|---|---|---|
| Everyone | 50.0% | 21.9% | 21.9% | |
| Opponent .650+ | 50.2% | 20.5% | 22.8% | 170-182 / 207-203 / 79-68 |
| Opponent under .350 | 49.8% | 20.6% | 19.6% | 231-213 / 267-264 / 57-82 |
| Record 20+ points better / worse than the opponent | 49.7% / 50.3% | 21.5 / 20.0% | 20.1 / 21.5% | |
| Home / road | 49.7% / 50.3% | 21.6 / 22.1% | 22.1 / 21.6% | |
| Small underdog (+0.5 to +4.5) | 52.5% | 25.7% | 19.5% | 214-201 / 226-199 / 56-48 |
| Favorite of 10+ | 48.7% | 18.1% | 24.9% | 115-136 / 146-152 / 27-15 |
| 2+ more days of rest than the opponent | 57.2% | 24.9% | 18.4% | 50-34 / 49-39 / 16-13 |
| On a back-to-back | 48.4% | 22.1% | 23.8% | |
| Traveled 1,500+ miles | 46.2% | 20.3% | 25.9% | 62-72 / 64-71 / 13-19 |
| Top scorer out | 48.6% | 20.0% | 23.0% | 295-309 / 332-361 / 32-28 |
| Top scorer newly out (played last game) | 48.2% | 19.9% | 24.4% | |
| Opponent's star back + team lost its last game | 61.3% | 24.6% | 18.3% | 33-27 / 43-22 / 11-6 |
| Won all of its last 5 | 45.6% | 20.8% | 22.8% | 69-71 / 58-77 / 13-19 |

Most of it is priced: opponent strength, home / road and who's hurt move the 10+ cover and
10+ miss rates by a point or two at most. What stands out is already in the models or
storylines (2+ days more rest at home: `home_fresh` family; the star back: rule 72 / `star_back`)
or was checked on a longer history and didn't hold (1,500+ miles was 49-51% on 2018-19 and
2021-22 to 2026; small underdogs and 5-game win streaks are leans of about a point and a half,
under the -110 break-even).

In a team's last game, only one fact differed between 10+ covers and 10+ misses in every
season beyond chance: a game that was within 5 points in the last 5 minutes. That team covered
44.0% when the opponent's last game wasn't close (2025-26), but 48.3% in 2024-25 and 49.6% in
2026-27, so it's mostly one season. The other was a player at 40+ minutes (the hard-win fade above).

### Last-game facts combined with the situations

Every last-game fact (top / bottom 15% of 50 numbers: shooting, the glass, turnovers, steals,
blocks, the shot diet, the top scorer's line, bench, rotation, runs, leads, the margin and the
cover, for both teams) crossed with 34 situations (home / road, favorite / underdog, 7+ either
way, back-to-back, rest edge, 1,000+ miles or stayed put, top scorer out or back, 30+ points
a game sitting, records .600+ / .400-, better or worse record, won or covered 4+ / 1- of the
last 5): 7,034 combinations. A game-level shuffle (each game's cover margin given to a random
side) measured luck.

- Found on 2025-26 (58%+, 40+ games) and held on the other seasons (55%+): 56, by luck 49.6 (p 0.30).
- Found on 2024-25 and held on the others: 71, by luck 51.4 (p 0.08).
- 58%+ in both 2024-25 and 2025-26: 28, by luck 24.0 (p 0.30). Those 28 went **201-237 (45.9%)**
  on this season's games, which none of them had seen.

The "best" ones read like stories (a team that won by 16+ while its opponent's top scorer is out
tonight 144-90 in the two seasons, then 5-4; a 7+ favorite that scored under a point a
possession last game 61-29, then 5-9), but as a group they're what luck gives. Nothing added.
Scripts: scratchpad scout/pat/ (profile.py, buckets.py, combo.py, combo2.py), not in the repo.
