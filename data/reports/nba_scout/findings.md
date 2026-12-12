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

### Three at a time (the user's follow-up: "check multiple combos")

Every set of three from the same 234 flags (200 last-game facts for both teams and the 34
situations): 2.1 million combinations. Bar: 30+ games and 58%+ against the spread in **both**
2024-25 and 2025-26. Luck from 100 runs of the same game-level shuffle.

- **5,733 passed vs 4,168 by luck** (95th percentile 5,226; none of the 100 shuffles reached
  5,733). So across those two seasons, three-way spots did beat luck as a group.
- **But they didn't carry to this season.** Counted together (they overlap, so this is a rough
  read), they went **22,893-25,012 (47.8%)** on 2026-27. The 369 with 150+ games went
  2,867-3,251 (46.9%). Of the 1,982 with 10+ games this season, 987 were under 50%.
- What they're built from: the most common pieces were "the team's last game was not close
  late" and "the opponent's last game was close late" (620 and 614 of them; the one fact that
  had held in the single-fact check), then "won its last game by 16+" (393; 2026-27
  1,386-1,910) and "covered by 13.5+" (358; 1,530-2,230). Backing a team off a big win or
  cover worked in 2024-25 and 2025-26 and has flipped this season. The close-late pieces were
  about even this season (2,543-2,983 and 3,309-3,396).
- Best-looking by the two seasons (150+ games): last game 45+ threes tried, favorite tonight,
  opponent's top scorer out: 47-23 and 57-24, then 5-7. Not close late last game, opponent had
  2 or fewer blocks last game, better record: 44-18 and 56-32, then 3-2.

Nothing added. Three-way combinations add many more chances to fit two seasons, and the ones
that fit didn't hold on the games they hadn't seen. Script: scratchpad scout/pat/triple.py.

### The written reports themselves (the user's ask: use the scout write-ups, not only the numbers)

Each report was read back and turned into its labels for both teams (2,824 games, 41 labels:
the bottom line -- won on shooting and possessions / on shooting while losing possessions / on
extra possessions while shooting worse, and the loser's side of each; the top scorer's tag --
"scored, but created little", "contained", "ran the offense", 35+ points; the supporting cast
at 52%+ or 38%- from the field; comeback win after trailing 10+; won from behind after three
quarters; cruised (up 15+ into the 4th); tied into the 4th; close late; overtime; won or lost
by 20+; a 15-0 run for or against; 8 or fewer players at 10+ minutes; covered / missed (by
10+), covered as the loser; upset win or loss; the game over or under). Each team's labels from
its last game, and its opponent's, against its next game.

- **One label at a time:** none was 55%+ (or 45%-) in both 2024-25 and 2025-26 with 60+ games
  each (0; by luck 0.1). The ones furthest from 50% across all three seasons:
  - Fade a team that **won from behind after three quarters**: 223-181 for the fade (55.2%), every
    season (95-76, 106-89, 22-16); without overtime 190-160. Nearly all of them were also close
    late, which is the "Escape artists" / "Close call" storyline family already on the cards; on a
    back-to-back 31-18 for the fade (small).
  - Fade an **overtime winner**: 74-48 for the fade (the Overtime hangover storyline / rule 2).
  - Back a team that **won by 20+**: 287-229 (55.6%) in 2024-25 and 2025-26, then 18-25 this season.
  - Fade a team that **won on extra possessions while shooting worse**: 45.5% for it, but 87-88 in
    2024-25 (one season).
- **Labels with your situations** (110 flags: the labels for both teams plus the 34 situations --
  opponent's record, home / road, the line, rest, travel, who's out or back, recent form):
  pairs 58%+ in both 2024-25 and 2025-26 (40+ games each): **19 vs 16 by luck** (p 0.31), then
  107-108 on 2026-27; triples (30+ each): **463 vs 386** (p 0.15), then 1,960-2,089 (48.4%).

So the written calls (who controlled the glass, who shot it, who ran the offense, how the game
was won) don't point to the next game beyond what's already in the storylines and rules.
Scripts: scratchpad scout/pat/textparse.py, textscan.py, texttri.py.

### The written labels vs 10+ covers and 10+ misses

The same 41 labels, scored on the next game's big results only (a 10+ cover vs a 10+ miss; each
21.9% of games). Bar: 62%+ of the big results one way in both 2024-25 and 2025-26.

- One label at a time: none (luck 0). Steadiest lean: a team whose last game was **close late**
  (won or lost) while the opponent's wasn't: 10+ covers 18.1% vs 10+ misses 25.3% (91-124,
  96-149, then 28-27 this season), the same thing the numbers found. "Star scored, but created
  little" 136-160 (all three seasons the same way, small).
- With the situations: pairs **9 vs 6.6 by luck** (p 0.23), then 40-35 on 2026-27; triples
  **125 vs 96** (p 0.22), then 351-398.

### The written labels vs totals

One row per game (2,281 with a closing total; 2024-25 totals filled from ESPN's saved closes,
`totalSource: espn-core`, and its reports rewritten with them). Each label for the home team,
the away team, either, or both, plus 26 game situations (the total's size, the spread, either
or both on a back-to-back or rested, travel, stars out or back, both good or bad, form, early or
late season): 165 flags. Over or under at 55%+ alone (60+ games a season) or 58%+ in pairs and
triples, in both 2024-25 and 2025-26.

- Alone: 1 vs 2.6 by luck: under when the home team **blew a 10+ lead** last game, 76-60 and
  73-57, then 10-15 this season.
- Pairs: **49 vs 60 by luck**; triples: **1,465 vs 1,631**, below chance (p 0.61 and 0.63), and
  50.5% for their bet on 2026-27.

Nothing in the written reports points to the next game's total either. Scripts: scratchpad
scout/pat/textbig.py, totscan.py.

### Looking back from the 10+ covers (the user's way round)

Start from the result: every 10+ cover and 10+ miss, split by the situation (home, road, favorite,
underdog, 7+ either way, back-to-back either side, 2+ days more rest, 1,000+ miles, vs a better or
worse record, either top scorer out), and list which written labels from the team's and the
opponent's last game were more common before the covers than before the misses. Most gaps were
3-7 points and ran the same way in only 2 of 3 seasons; "close late" (won or lost) showed up before
misses in almost every split. The biggest that agreed all three seasons, turned into bets:

| Bet | Scout seasons | 2018-19, 2021-22 to 2023-24 |
|---|---|---|
| Back a team that covered by 10+ last game vs an opponent missing its top scorer | 174-123 (58.6%) | 223-239 (48.3%) |
| Back a team that covered by 10+ last game vs a better record | 175-141 (55.4%) | 276-269 (50.6%) |
| Back a road team that covered and won last game | 468-439 (51.6%) | 869-930 (48.3%) |
| Fade a home team that lost as a favorite last game | 179-166 (51.9%) | 362-366 (49.7%) |
| Back a 7+ underdog that lost on shooting while winning possessions | 163-134 (54.9%) | (no scout data) |
| Fade a 7+ favorite whose top scorer scored 35+ last game | 113-95 (54.3%) | (no scout data) |
| Fade a team 1,000+ miles in vs an opponent that cruised last game | 78-60 (56.5%) | (no scout data) |

Every one that could be rebuilt on the older seasons (from the cover-by-10+ study's rows) fell to
48-51% there. Looking back finds ideas; only a forward test on seasons it wasn't found on says
whether it's a bet.

### The situation each team was in during its last game, plus what the report said

Same lookback, but with the last game's own situation (home or road there, favored or underdog,
7+ either way, on a back-to-back or rested, its opponent on a back-to-back, vs a better or worse
record, 1,000+ miles in, either top scorer out) crossed with that game's written labels (432
combinations with 80+ games). The ones furthest apart (scout seasons, ATS next game) and the same
spot on 2018-19 and 2021-22 to 2023-24 (cover-by-10+ rows; "won close late" approximated as "won
by 1-5", which the older rows have):

| Spot (fade or back the team next game) | Scout seasons | Older seasons |
|---|---|---|
| Fade: last game a 7+ favorite and won close late | 157-116 (57.5%) | won by 1-5: 98-103 (48.8%) |
| Fade: last game a favorite and won by 1-5 | 196-139 (58.5%) | 311-303 (50.7%) |
| Fade: last game's opponent missing its top scorer and won close late | 179-129 (58.1%) | won by 1-5: 104-123 (45.8%) |
| Fade: last game's opponent missing its top scorer and won as an underdog | 80-63 | 104-91 (53.3%) |
| Back: last game at home and won by 20+ | 165-128 (56.3%) | 242-239 (50.3%) |
| Back: last game a 7+ favorite and won by 20+ | 151-119 (55.9%) | 186-188 (49.7%) |
| Back: last game a 7+ underdog and won | 108-89 (54.8%) | 154-180 (46.1%) |
| Back: last game's opponent missing its top scorer and won by 20+ | 122-97 (55.7%) | 121-119 (50.4%) |

None holds on the older seasons. Fading a favorite's narrow win has been good since 2024-25 (the
Close call storyline's ground) but was even before.

### Starting from the 10+ covers: what was common, then tested (the user's ask)

All 1,052 team-games that covered by 10+ (2024-25 to 2026-12-11), and for each: its last game's
scout report (the written labels and the numbers, top / bottom 15%, both teams), the situation
each team was in during its last game (home or road, favored or underdog, back-to-back, the record
of that game's opponent), and tonight's situation. 400 single things, 300 pairs, 300 triples
ranked by how often they showed up before a 10+ cover.

The most common things are common everywhere: "the opponent was favored last game" was there
before 53% of 10+ covers, 49% of all games and 50% of 10+ misses; "tonight's underdog" 52 / 50 /
48%; every one of the top 25 singles bet 49-51% ATS. So the useful list is the common things
(10%+ of 10+ covers) that showed up more before covers than in games overall:

| Common before 10+ covers | Covers / all / misses | ATS, scout seasons | ATS, 2018-19 and 2021-22 to 2023-24 |
|---|---|---|---|
| Held its last opponent to 1.0 points per possession or less | 17 / 15 / 13% | 401-321 (55.5%) | proxy, bottom-15% points allowed: 938-879 (51.6%) |
| Won its last game by 16+ | 18 / 16 / 15% | 414-351 (54.1%) | (won by 20+ checked earlier: ~50%) |
| Opponent was favored last game and missed the spread | 29 / 25 / 23% (pair) | 635-577 (52.4%) | 1,044-1,065 (49.5%) |
| ... and tonight the team is the underdog | 19 / 16 / 14% | 427-364 (54.0%) | 648-665 (49.4%) |
| ... and the team was at home last game | 16 / 12 / 10% | 342-281 (54.9%) | 524-530 (49.7%) |
| Opponent favored and on the road last game, team at home last game | 14 / 11 / 9% | 282-239 (54.1%) | 405-429 (48.6%) |
| Opponent favored and on the road last game, team the underdog tonight | 16 / 13 / 13% | 341-301 (53.1%) | 502-537 (48.3%) |
| Opponent on the road last game vs a worse record, team the underdog tonight | 14 / 11 / 11% | 295-250 (54.1%) | 446-470 (48.7%) |
| Last game: offensive rebound edge 6+ | 20 / 16 / 17% | 417-372 (52.9%) | (no scout data) |
| Last game: 9+ more shots than the opponent | 21 / 17 / 17% | 442-394 (52.9%) | (no scout data) |

One theme ran through the most over-represented combinations of 2024-26: a team getting points
tonight against an opponent that was favored last game and didn't cover, often on the road. It
was positive in all three scout seasons, but even on the four seasons before (48-50%), so it's
how 2024-26 went, not something the line misses. The scout-only facts (points per possession
allowed, offensive rebounds, extra shots) can't be checked further back without fetching older
seasons' game data. Nothing added. Script: scratchpad scout/pat/common.py.
