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
