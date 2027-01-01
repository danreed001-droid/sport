# Diamond Ledger — old test results

Moved word for word from CLAUDE.md on 2026-12-24. Search this before running a new test. "Above", "below" and
"the same day" refer to where the text sat in CLAUDE.md. Scratchpad scripts named here were not kept.

## NBA: what comes before a 10+ cover

  **Cover-by-10+ deep dive** (2026-12-11, the user's ask: what do teams that cover by
  10+ do in prior games, injuries; scratchpad cover10/): 13,666 team-games (2018-19,
  2021-22 to 2026-12-06, both teams 8+ games). A 10+ cover is 21.7% of team-games (so is
  a 10+ miss; cover-margin SD 13.4) and is mostly the night's shooting (covering team
  40.7% on 3s vs 31.3%; 45% were already 10+ ahead of the spread at the half). 129
  pre-game factors (last game / last 2-3-5-10, schedule, line, who is out / back by
  scoring rank and games missed, reasons from the box score's DNP notes): 6 at |z|>=2.6
  vs 0.9 by a game-level shuffle; 27,495 pairs: 82 at 58%+ in both halves vs 52 by
  chance (p=0.02); no spot lifts the 10+ cover rate past ~30% (the top-30 pairs average
  30.0% vs 29.0% by chance), the best ones mostly cut the 10+ miss rate to 12-15%.
  What held up: (1) fade a team whose TOP scorer (season ppg, 5+ games) returns after
  missing its last game(s): 462-384 (54.6%), and when the team being backed lost its
  last game 250-157 (61.4%, every season positive, halves 62/61, 2026-27 10-4; home
  and road, favorite and underdog 59-62%; after that team's win 48.3%; a returning #2
  or #3 scorer 49-51%) -- found in the pair scan, so optimistic; NBA Stats rule 72 and
  the `star_back` storyline since the same day (below). (2) A team that missed the spread 3+ straight vs an opponent whose last
  game used 8 or fewer players for 10+ minutes: 240-158 (60.3%, 2018-19 23-24, the rest
  positive; 2026-27 10-2); + opponent's last game OT 61-31 (rule 66's family). (3)
  Already live: rest edge 2+ days at home 235-174, covered its last two by 15+
  124-87, last-game win by 1-9 fade 1,699-1,534. Injuries otherwise priced: top scorer
  newly out 491-491, more points sitting than the opponent 49-51%, getting healthier
  since the last game 47.5% (937-1,036), 4 of the top 5 out 186-225. Last-3 unders by
  12+ a game covered 54.6% (568-472; no totals saved for 2023-25) and 57.7% as a
  favorite.

## NBA: opponents, stands and trips, travel, combinations, selling points

  Same deep dive, part two (the user's ask: who they played, home / road, how many
  home or road games, travel for either side; 13,666 team-games): ATS is ~50% vs every
  opponent record (vs .300-or-worse 52.5%, vs .700+ 52.3%, the middle 48-50%) and the
  10+ cover rate 20-22% in each; by line the 10+ cover rate is highest for small
  underdogs (road dog 1-4.5 25.8%, home 24.3%) and big favorites (23%), lowest for a
  home underdog of 10+ (16.1%). Stands and trips: 4th straight home game 304-257
  (54.2%, 10+ cover 25.7%) but 5th+ 205-240; road games 1-5+ of a trip 48-51%; first
  home game after a 4+ game trip 47-48% (10+ miss 26%). Two opponent-schedule spots,
  not added (cliffs, found after looking): opponent played 8+ of its last 10 on the
  road -> back the team 197-142 (58.1%, halves 61/56, 2018-19 16-17, 2025-26 25-26;
  exactly 7 of 10 is 49.6%); opponent's last 5 all at home -> back the team 257-192
  (57.2%, halves 54/59, 2018-19 19-24; that opponent home again 110-71). Travel does
  nothing: miles to tonight's game for either team 49-51% in every bucket to 2,000+,
  time zones crossed 46-51%, miles in the last 7 days 49-51% except the team at 4,500+
  175-204 (46.2%, 10+ miss 26.3%); a road team 1,000+ miles in on a back-to-back 29-40.
  Travel scenarios (2026-12-11, the user's ask: "travel distance", then "come up with
  scenarios, be creative"; scratchpad travel/, 13,496 team-games, neutral sites out).
  Distance alone: 68 cells (miles tonight for either team, the gap, 7-day miles, by
  rest, home and road, zones) gave 2 at |z|>=2 vs 2.0 by a game-level shuffle. Then 45
  named scenarios, each with its bet set before looking (red-eye back-to-back, altitude
  at Denver / Utah and the game after, getaway game, trip opener, one-off cross-country
  game, pit stop at home, ping-pong, zig-zag trip, same-city road games, series game
  two, home-and-home, nightlife cities, the Toronto border, 14-day and season miles,
  body-clock first games, three cities in four nights...): 3 at z>=2 the story's way vs
  0.9 by chance (p=0.05); 42 were 46-55%. (1) Road-weary host: fade a HOME team that
  played 8+ of its last 10 on the road, 130-91 (58.8%, halves 62/56, no losing season;
  favorite 81-58, underdog 49-33), but 7 of 10 is 51.4% (a cliff); the wider 7+ of its
  last 9 is 273-216 (55.8%, every season positive); the same team as the VISITOR 68-54.
  (2) Home team with 2+ days off whose last game was at home vs a visitor on a
  back-to-back: 79-48 (62.2%), unseen 24-21; the visitor's miles don't matter (under 300
  60%, 800+ 59%), so it's rest (the `home_fresh` storyline's family), not travel. (3)
  Home team with no road game in 12+ days, fade 150-117, isn't steady (7-9 days the
  home team covered 54%; 4th straight home game covered 54%, 6th faded 63%): noise.
  Altitude, nightlife, customs, red-eyes, miles and body clocks: nothing. Not added
  (the user's call).
  Combinations (2026-12-11, the user's ask: "combine scenarios, permutation combos", then
  "not just travel but everything"; scratchpad travel/combos.py, all/): a game-level
  shuffle on every pair and triple (100+ games, 30+ each half; pass = 58%+ one way and
  55%+ in both halves) of the 45 travel scenarios, the 129 cover10 factors, every NBA
  Stats rule as replayed and every storyline (13,496 team-games). With rules or
  storylines in, nearly everything "passes" (81% of rule pairs): they were chosen on these
  seasons, so that says nothing. Raw pieces only (travel + factors): pairs 294 vs 214 by
  chance (p=0.01), triples 5,298 vs 4,040 (p=0.03); travel + travel 2 vs 1.8, travel +
  factor 76 vs 52 (p=0.03) with no single pair past what luck gives (top z 3.2; Ping-pong
  in 14 of them, 53.1% alone). The top raw pair is rule 72 itself (lost last game + the
  opponent's star back, 250-155, z 4.7 vs a chance 95th of 4.6), then the slump spot (a
  team that used 8 or fewer players last game vs an opponent that missed 3+ straight,
  fade 240-158). New but unconfirmed: games 9-20 after losing the last meeting by 15+
  79-41 (2026-27 16-4); won its last game in OT, fade 195-134. Inside rule picks (3,398
  replayed, 60.9%) no raw flag splits them beyond luck (|z|>=2.6: 1 vs 1.6). All rules
  replayed on 2026-27 to 12-05: 73-65 (52.9%). Nothing added.
  Selling points (2026-12-11, the user's ask; scratchpad sell72/; prices from
  `lib/altlines.alt_price`, -110 posted: sell 4 about +158, sell 7 about +241): rule
  72 ROI +17.1% at the spread / +18.3% sell 4 / +21.2% sell 7 (35.4% wins, break-even
  29.3%); the slump spot (missed the spread 3+ straight vs an opponent that used 8 or
  fewer players last game) +15.0% / +12.7% / +23.0%. But every game sold 7 was -1.7%
  against -4.5% at the spread, so the model prices sell 7 a bit generously; measured
  against that, all three lines are about the same edge (rule 72 +21.6 / +22.8 / +22.9
  points over the baseline). The edge is a ~2.5-point shift in the cover margin (SD
  unchanged), not more blowout covers. Nothing added; real books' alternate lines
  usually carry more hold than the model's 4.5%.

## NBA: news-speed log (stopped; scripts/news_speed.py unused)

  **News-speed log** (2026-12-15, the user's call: "build the news-speed model to log
  quietly"; not on the site, not a pick): `scripts/news_speed.py` (scoring run and NBA
  game-time run, after line_moves.py, so the timeline is fresh) reads ESPN's league injury
  feed (`.../basketball/nba/injuries`: every team's full list, no 5-a-team cap, Out /
  Day-To-Day, with ESPN's update time) refined by each game page's status (questionable,
  doubtful, probable), gives each player a chance of sitting (`P_OUT`) and a value in spread
  points (`value`: 0.07 a point a game + 0.10 a point over 15; points a game from this
  season's box file, 3+ games, else last season's scout file; fitted on 2024-25 to 2026-27
  closes: a lone 20+ ppg regular newly out moved the close ~2.7-2.9, n=38, a 10-20 one ~1),
  and logs to `data/raw/market/news_speed/nba/<date>.json` (committed with data/raw/market/).
  First look at a game: statuses and each book's home spread (timeline folded, books 4+ off
  the consensus dropped). Later, a player's chance of sitting moving 0.2+ is an event:
  changes, `expected` (home-spread points, + = home weaker), lines at the previous saved look
  and now, and `flags` (|expected| >= 1 and a book still 1+ point short of its old line plus
  expected; `bet` = the side that gains at that book's line). Once started, `close` = each
  book's last line. `news_speed.py --report` grades flags by points the line moved our way
  to the close. Purpose: test whether books lag ESPN's injury news (and recalibrate `value`)
  once a month or two is logged. Written only when a status or line changes.
  Replay (2026-12-15, the user's ask; scratchpad newsspeed/replay.py): the same logic on Dec 6-14 (52
  games), statuses from the git history of the slates' `injuries` (ESPN game page, 5 a team, as each
  run saw them), lines from the market timeline: 106 status changes, 28 worth 1+ point, 26 flagged
  (87 book flags). At the close the flags gained -0.09 points on average (13 beat it, 17 lost, 57 no
  change); the 8 real status changes (day-to-day <-> out) -0.37 (5-11). The consensus had already
  moved +0.23 points toward the news by our look, then -0.14 to the close: the books were not behind
  at our hourly / 15-minute looks. Most "changes" were players dropping on or off the game page's
  5-a-team list, not news (the live log reads the uncapped league feed instead).
  Stopped the same day (the user's call: "if nothing came out then don't do it"): the workflow steps
  were removed; the script and the two days it logged stay, unused.

## NBA: big vs guard vs wing teams

  Test (2026-12-23, the user's ask: "run that test"; scratchpad mixtest/; 6,711 games, 2018-19 and 2021-22 to 2026-12-22,
  both teams 10+ games, closing lines, neutral sites out; past seasons' positions from heights where ESPN's isn't saved):
  big vs guard teams 519-520 ATS for the big team (2026-27 26-15), wing vs guard 579-601, big vs wing 575-552; with the
  types from who actually played 558-516, 612-572, 523-531. No climb with the gap (season share of points from bigs 10+
  above the opponent's 50.1%, 20+ 50.2%, 30+ 51.2%; by tonight's players 50.7 / 52.1 / 52.8%); home / road, favorite /
  underdog, records, season stage 46-53%; big team on a back-to-back 68-91. Outs that push a team's guard share up 10+
  673-749 (p=0.04). Totals 44-54% by pairing (big vs guard 357-329 over). 63 cells, 2 at p<0.05 vs 4.1 by luck: priced,
  nothing added. Context, not a pick.
  With the new naming: big vs guard 532-530 (2026-27 29-17), wing vs guard 582-602, big vs wing 552-552.

## NBA and NFL: efficiency ratings vs totals

  Totals test (2026-12-02): NBA 2025-26 + this season (1,121 games, overs 47.7%):
  ratings added, defenses added, expected points (ratings x pace) vs the total --
  no edge (the "ratings say over" fifth went under 58%, both seasons, p=0.02 of 5
  tests); a big net-rating mismatch went over 56.4% (p=0.06; 2025-26 58%, this
  season 52%). NFL 2016-25 success rates vs the total: 46-54% by fifth, nothing.

## NBA: scouting reports and last-game patterns (scripts/nba_scout.py)

  **NBA scouting reports** (2026-12-12, the user's ask after a scout write-up of the
  Celtics' Cup final win over the Spurs: "the same done for last season, every game ... record
  your findings ... find patterns prior game that carried to next game for bets"):
  `scripts/nba_scout.py fetch <season>` saves each regular-season game's facts from ESPN's
  summary (team box, players with 5+ minutes, zero fields left out; each top scorer's shot
  zones; team shot zones from the play-by-play text: rim 0-4 ft, 5-14, 15-22, three; biggest
  runs, largest leads, the margin into the 4th, close late; DraftKings closing spread/total)
  to `data/raw/nba_scout/<season>.json` (2024-25, 2025-26, 2026-27 to 12-11; ESPN's summaries
  have no odds for 2024-25 or Oct-Nov 2025, so those lines came from the ESPN core-odds
  closes saved for earlier studies, `lineSource: espn-core`). `nba_scout.py text <season>`
  writes one short analysis per game (`scripts/nba_scout_text.py`: line result, bottom line
  split into shot-making vs possession battle, possessions, shooting, each top scorer's line
  and shot diet with everyone else's shooting, bench, flow) to
  `data/reports/nba_scout/<season>/<YYYY-MM>.md`. Not run automatically. Pattern test
  (`data/reports/nba_scout/findings.md`): 54 last-game facts plus story flags, top/bottom 15%,
  the team's and the opponent's last game, found on 2025-26 and checked on 2024-25 and
  2026-27: ATS 38 patterns vs 13.6 by luck in 2025-26 but only 1 held elsewhere (1.9 by luck):
  fade a team that won with a player at 40+ minutes (2025-26 58-91, 2024-25 87-110, 2026-27
  9-12), which is mostly OT wins (Overtime hangover) and rule 56. Totals 30 vs 30.7, none
  held. Nothing added.
  Follow-up the same day (the user's ask: anything in the last game, plus opponent
  strength, home / road, line, rest, travel, injuries, before 10+ covers and 10+ misses):
  those situations are priced (10+ cover / miss rates within a point or two), and every
  last-game fact x 34 situations (7,034 combinations) was at luck (58%+ in both 2024-25 and
  2025-26: 28 vs 24 by chance; those went 201-237 on 2026-27). In findings.md. Nothing added.
  Threes (the user's ask: "check multiple combos"): 2.1 million triples of those flags,
  58%+ in both 2024-25 and 2025-26: 5,733 vs 4,168 by chance (p<0.01), but 47.8% on
  2026-27 together (built mostly on close-late last games and backing big wins / covers,
  which flipped this season). Nothing added.
  The written reports read back as labels (41 per team: how it was won, the top scorer's
  tag, comebacks, runs, covers, upsets): no label held at 55%+ in both seasons; with the
  situations, pairs 19 vs 16 by luck and triples 463 vs 386 (2026-27 48.4%). Fading a
  win from behind after three quarters (223-181) is the Escape artists / Close call family.
  Same labels for 10+ covers vs 10+ misses (pairs 9 vs 6.6 by luck, triples 125 vs 96) and
  for totals (one row per game; pairs 49 vs 60, triples 1,465 vs 1,631): nothing. 2024-25's
  scout file got closing totals from ESPN's saved closes (`totalSource: espn-core`) and its
  reports were rewritten with them.

## NFL: scheme matchups, leaky defense behind a big lead

  Scheme matchup test (2026-12-08, the user's ask: can the kind of defense
  tell when an offense will struggle?): nflverse FTN charting 2022-2026 (box
  count, blitzers, rushers, play action, motion, screens, RPO, no-huddle,
  shotgun; updated weekly in season) plus Next Gen participation 2022-2025
  (man/zone, coverage shell, defensive personnel; released after the season,
  so never live). Each offense's season-to-date EPA by situation, weighted by
  how tonight's defense differs from what that offense has faced (and the
  mirror for offense-chosen looks), weeks 5+, 1,920 team-games: it didn't
  predict the offense's EPA beyond its season averages (r 0.00) or points
  beyond the implied team total (r 0.03); fifths 43.5/49.2/54.2/49.1/54.0%
  ATS (the low fifth p=0.01 but 2024 48-48, 2026 20-14: noise); game net vs
  ATS r 0.05, sum vs totals r 0.01; coverage/personnel (not live) also 0.
  Bad-vs-blitz offenses facing top-third blitz defenses scored +0.2 vs their
  implied total, 101-102 ATS. Nothing added. Scripts: scratchpad scratch/.
  Leaky D behind a big lead (2026-12-08, the user's ask after Eagles @ Cowboys
  11-26: Dallas led 28-10 at the half while Philadelphia gained 170 yards at
  7.1 a play): a defense whose team led by 14+ at the half while allowing 6+
  yards a play in that half, next week (NFL 2016-2026 without 2020): 24-30 ATS,
  allowed +1.9 vs the implied total, but 2016-19 13-12 and 2024-26 7-6 (2021-23
  4-12 is all of it); 175+/200+ first-half yards and a 10+ lead 49-52%. Noise;
  nothing added (Dallas itself missed by 20.5 the next week). Next opponent
  with the better record (the user's follow-up): 4-10 ATS (6+ yds/play, 14+
  lead), 5-11 (175+ yards), 21-27 (10+ lead); by era 2-6, 0-3, 2-1; worse-record
  opponents 47-55%. Same direction every cut but tiny and overlapping, under
  the storyline bar (50+ games, p<0.05).

## NFL: possession patterns

  Test: does last game's possession pattern carry to the next game? (2026-12-13, the user's
  ask, then "test with scenarios and combis"; scratchpad topstudy/; nflverse drives 2010-2025
  without 2020, regular season, 7,154 team-games with a next game within 2 weeks; the same
  5-minute windows). Alone: nothing -- fifths of ToP share, 1H / 2H / Q1 / Q4 share, the
  half-to-half swing, windows at 75%+ / 25%-, window-to-window spread (std) were 47-52% ATS
  next game (1 cell at p<0.05 vs 1.2 by a game-level shuffle); the opponent's last game,
  last-3 averages and next-game totals the same. Pairs with 19 situations (home / road,
  favorite / dog, 7+, within 3, won / lost / by 14+, covered / missed, short week, 9+ days,
  opponent won / lost, weeks 1-6 / 13+): 7 pass (58%+, 55%+ in 2010-15 and 2016-25) vs 2.7 by
  chance (p=0.03; each spot shows twice, once from each side); triples 210 vs 192 (luck). Two
  spots with a steady dose-response: (A) "steady ball control" -- fade a team that had the
  ball 56%+ of its last game (top fifth) spread evenly across the windows (window std bottom
  fifth): 195-137 (58.7%, p=0.002), 2010-15 88-68, 2016-25 107-69, 12 of 15 seasons positive;
  climbs with ToP (55%+ 55.8%, 58%+ 57.7%, 62%+ 61.7%, 64%+ 63.2%), top-fifth ToP that wasn't
  even is 49.0%; won or lost last, home or road, favorite or dog all 57-64%, weeks 9+ 62.4%
  vs 1-8 53.6%. (B) fade a 7+ point favorite whose last game's possession swung window to
  window (std top fifth): 115-81 (58.7%), 2010-15 49-28, 2016-25 66-53; climbs with the
  spread (3+ 53.8%, 5+ 56.9%, 10+ 62.8%); a 7+ favorite after losing the ball late (2H share
  far under 1H) 103-74 overlaps it. Found in a search, so optimistic.

## NFL: won with little of the ball, red zone luck

  Won with little of the ball (the user's follow-up the same day: "teams with 23 min or less but
  won"): next game ATS 27-31 (23:00 or less, 2010-2025 without 2020, OT included), 22:00 or
  less 10-17, 24:00 53-65, 25:00 94-109, 26:00 148-169 (46-47%, p 0.2-0.6; any win 49.8%);
  after a loss with 23:00 or less 207-195. Slightly fadeable, never significant; 2026 so far 1-1
  (25:00 or less 4-3). Nothing added.
  Red zone luck (2026-12-14, the user's ask after the 2025 Falcons: won 22-6 at Minnesota with 1 TD
  on 5 red-zone trips, +3 turnovers, 12-6 after three quarters, then lost 30-0 at Carolina as 5.5-point
  favorites; scratchpad rzluck/; nflverse 2010-2025 without 2020, regular season, next game in the same
  season, records for the FADE). The user's combination -- won, poor red zone, +2 turnovers, within 7
  after Q3 and won by 10+ -- 15-20 (tiny, the wrong way); turnovers alone 618-627, the late pull-away
  175-173, both added nothing. The red zone alone did: won with 3+ trips inside the 20 and TDs on a
  third or fewer 344-270 (56.0%, p=0.003), 2010-17 207-162, 2018-25 137-108, 10 of 15 seasons
  positive; TD rate 25% or less 55.5%, 40% 54.2%, 50% 51.9%; 5+ trips 76-49; weeks 9+ 176-124, 1-8
  168-146; next game home / away / favored / underdog all 55.6-56.5%; the turnover battle and yards
  don't change it. After a loss the same red zone is 357-357, so it's a win built on field goals that
  the market overrates. A shuffle of the 12-cell threshold grid gives a cell this strong 2% of the
  time (more cuts were tried around it).

## NFL: held the ball, barely won

  Test (2027-01-01, the user's ask: does a team with a massive time of possession that only wins narrowly flop
  the next week -- home / away, good / bad team, points scored): ESPN box scores and the median sportsbook
  spread, regular seasons 2012-2026, 7,314 team-games with a next game. Outright: no -- 35+ minutes (per 60) and won by
  1-7 then won 141-112 (56%, the spread said 55%), 117-131-5 ATS; home next 60-72, away 57-59, .600+ teams 55-56,
  .400- 13-19, scored 20 or less 38-29, 28+ 30-50, short week 10-22, underdog next 49-46. As a FAVORITE next: 33+
  minutes and won by 1-7 122-159 ATS, by 1-3 43-76, by 8+ 275-275; 27-33 minutes and won by 1-7 271-233. Final cut
  (55%+ share, won by 1-3, favored, no neutral sites, 2012-2025 without 2020): 64-40 for the fade, halves 31-19 /
  33-21, 10 of 13 seasons; won by 4-7 72-70. Dozens of splits tried, so optimistic.

## CFB: possession patterns

  CFB possession test (2026-12-13, the user's ask: "test CFB possession trends with scenarios and
  combis"; scratchpad cfbposs/): cfbfastR play-by-play drives (sportsdataverse-data releases,
  `cfbfastR_cfb_pbp`; ESPN game ids) 2015-2025 without 2020, regular season, FBS vs FBS, the same
  5-minute windows (regulation, drives clipped at the half), ESPN core-odds closes; 12,586 team-games
  with a next game within 16 days. ATS: nothing -- fifths of every fact 48-52% (0 cells at p<0.05 vs
  1.3 by a game-level shuffle), pairs with 22 situations (home / road / neutral, favorite / dog by
  7 / 14, within 3, won / lost / by 14+, covered, short week, off a bye, opponent won / lost, weeks
  1-4 / 9+) 1 vs 0.6, triples 183 vs 186; NFL's steady-control fade 297-259 (2015-19 163-165), at its
  exact cuts 520-493; won with 23 min or less 132-118 for the team. Totals: a team that had the ball
  a lot (top-fifth share, 56.9%+) -> its next game under 1,185-1,055 (52.9%, base 51.2%; halves
  53.5 / 52.3; 2026 98-84), the bottom fifth leans over; pairs 7 vs 1.5 by chance (p=0.02, each
  mirrored once), triples 342 vs 240 (p=0.08). Best: top-fifth share and now a 14+ underdog, under
  181-128 (58.6%), but by share 50%+ 56.4 / 55%+ 58.9 / 60%+ 54.4%, 2016 13-23, 2026 10-8; both
  teams under ~45% of the ball last game -> over 53.9% (2026 53-52). Nothing added.

## NCAAB, NFL, CFB: totals models

- Totals models for other sports were tested on 2026-11-08 with the NBA
  Totals bars (61%+ counted, 55%+ unseen, found on 2022-24) and a game-level
  shuffle: NCAAB (AP Top 25 games 2018-19 to 2025-26, 3,819 with a total; 22
  passes vs 18.9 by chance, p=0.34), NFL (2017-2025, 1,780 games; 1 pass vs 3.9,
  and 12 vs 11.6 with 2021-22 as the finding seasons since ESPN has few 2023
  totals) and CFB (ranked-team games 2018-2025, 1,313; 10 vs 3.3, p=0.13).
  None is better than luck, so there are no NFL/NCAA totals models.
  `TOTALS_OF` in `site/index.html` would fold one into its tile if one is added.

## NBA: missing bigs, guards, wings; rebounders vs threes

  Missing bigs + rebounding gap (2026-12-13, the user's ask after the Cup final: the
  Spurs without Kornet / Quaintance gave up 17 offensive rebounds to Boston's 5; scratchpad
  bigs/; 13,482 team-games, 2018-19 and 2021-22 to 2026-12-06, both teams 8+ games, neutral
  sites out; who sits from the box score, as in rule 72's replay): back the team whose
  opponent is missing rebounders -- top rebounder out 1,131-1,106 (50.6%), newly out
  428-407, top two out 252-247, 10+ / 15+ rebounds a game sitting 50.7% / 51.6%. With the
  backed team a good rebounding team: rebound margin 0+ 603-522 (53.6%, p=0.02) but +2
  52.3%, +4 50.9% (not steady); offensive rebounding (2024-25 on) 12+ a game and 10+ rpg
  sitting 335-286 (p=0.05), 13+ 50.9%, 2026-27 20-23. About 45 cuts, so ~2 at p<0.05 by luck.
  It barely shows on the glass either: with the opponent's top rebounder out a team gets
  0.25 more offensive rebounds than expected (+0.6 margin). Priced; nothing added.
  Missing guards + turnover gap (2026-12-13, the user's follow-up; scratchpad bigs/guards.py;
  the scout files, 2024-25 to 2026-12-11, 4,778 team-games: older seasons have no saved player
  assists or team turnovers): back the team whose opponent is missing ball handlers -- top
  assist man out 435-460 (48.6%; newly out 158-181), top two out 115-92 (55.6%, p=0.11),
  8+ / 10+ assists a game sitting 50.3% / 49.6%, 50+ guard minutes (6'5" and under) 49.5%.
  With the team forcing 15+ / 16+ turnovers a game, the opponent committing 15+, or a season
  turnover gap of 3+ / 5+: 46-53% in every combination. In the game the short-handed side
  commits about 0.3 more turnovers than expected (top two out +0.7). Priced; nothing added.
  Missing wings + 3-point defense gap (2026-12-13, the user's follow-up; scratchpad
  bigs/wings.py; 13,482 team-games, 2018-19 and 2021-22 to 2026-12-06; wing = 6'5" to 6'9",
  15+ minutes a game; who sits from the box score): back the team whose opponent is missing
  wings -- top wing out 1,067-1,088 (49.5%; newly out 380-404), top two out 243-224 (52.0%),
  25+ / 40+ / 60+ wing minutes a game sitting 49.6% / 49.8% / 51.1%. With the team making or
  taking more 3s than the league, the opponent allowing more 3s (made or %), or the expected
  3PM gap between the teams: 43-54% in every combination; the best cell, opponent allowing 2+
  3PM over the league with its top wing out, 29-18 (p=0.11, one of ~30). In the game the
  opponent missing wings gives up 0.2-0.6 more 3PM than expected (60+ wing minutes out +0.5
  3PM margin, about 1.5 points). Priced; nothing added.
  Good defensive rebounders vs high-volume 3s (2026-12-13, the user's idea: long 3-point
  misses take away a strong rebounding team's edge; scratchpad bigs/dreb3.py; scout files
  2024-25 to 2026-12-11, 4,778 team-games, season-to-date DREB% and 3PA/FGA, thirds within
  each season): the top-third DREB% team vs a top-third 3-point-rate offense went 269-261
  ATS (50.8%; vs a bottom-third 3-point offense 239-240), top fifth vs top fifth 111-104;
  overs 48.5%. In the game its DREB% was 0.3 points under expected vs high-3 teams, -0.1
  vs low-3, +0.4 vs the middle, and weak rebounders slipped the same (-0.3); over every
  team-game the opponent's 3-point rate vs DREB% beyond expected r = -0.01. The one
  standout went the other way (good DREB team vs a high-3, poor offensive rebounding team
  88-66, p=0.08, one of ~12 cuts). Nothing added.
  Scenarios (the user's follow-up; bigs/dreb3s.py): 35 splits of that matchup (home / road,
  favorite / underdog / 7+, home or road favorite / dog, either team on a back-to-back or
  rested, both on a back-to-back, rest edge, the 3-point team shooting well or poorly, its
  offensive rebounding, the DREB team's own 3s, last game won / lost / boards / 45+ 3s, season
  stage): 0 at p<0.05 vs 1.8 by luck; the widest 41-44% (DREB team a 7+ dog 31-44, on a
  back-to-back 41-52, won the boards by 10+ last game 46-59) and 55-57% (3-point team on a
  back-to-back 59-45, DREB team lost the boards last game 102-81), none steady by season.

## NBA: money over bets, hot underdogs, groove, size, makeup of good teams, deep teams, collapses, momentum

  Money over bets + revenge (2026-12-13, the user's ask: money % well over bet % on a team
  that lost its last meeting with tonight's opponent; scratchpad mvb/rev.py, the same Action
  Network splits, meetings within 400 days from the same feed). NBA (3,897 games): money 7+
  over bets and lost the last meeting 415-375 (52.5%; not revenge 331-328), 15+ 173-135 but
  2023-24 131-99 and 42-36 since (2023-24's feed has far more big gaps); lost that meeting by
  10+ 228-177 (56.3%, p=0.01; 2024-25 36-48), by 1-9 187-198; lost it by 10+ at home 109-73
  (59.9%, every season positive) -- one of ~35 cuts, found after looking. Revenge alone
  1,977-1,920. NCAAB (5,528): the money side goes the WRONG way -- money 7+ over bets on the
  team that WON the last meeting 639-754 (45.9%), and the revenge team the money is against
  covers 754-639 (54.1%, p<0.01, 2024-25 186-145, 2025-26 487-425, 2026-27 81-69); money 7+
  over bets on all these games 47.8%, revenge alone 52.0%, so it's mostly college rematches
  favoring the team that lost, with the money on the other side. Money on the revenge team
  itself 576-572. NFL (378): tiny, 55-50. Nothing added.
  Hot underdog (2026-12-13, the user's ask: won its last 2 / last 4 by double digits, now an
  underdog, no major injuries; scratchpad bigs/hotdog.py, NBA 13,482 team-games, 2018-19 and
  2021-22 to 2026-12-06; "healthy" = the top 2 / top 3 scorers by season ppg play, from the
  box score): won last 2 by 10+ 636-512 (55.4%) at any line, as a favorite 454-361, as an
  underdog 182-151 (54.7%), underdog with the top 3 playing 98-72 (57.6%, p=0.05), with a
  top-2 scorer out 72-57 -- injuries don't change it. Most of it is losing-record teams (rule
  51's spot: 114-60 at any line, underdog + healthy 31-15); .500-or-better teams 522-452 any
  line, as an underdog 119-113, healthy underdog 67-57. More wins fade it: last 3 by 10+
  242-208 (underdog 57-52, healthy 29-29), last 4 by 10+ 93-100 (underdog 21-19), won last 4
  any margin as a healthy underdog 77-80. Margin: last 2 by 5+ 51.9%, 10+ 55.4%, 15+ 55.5%,
  20+ 52.6%. Nothing added (rule 51 already plays it).
  In a groove (2026-12-13, the user's ask: a winning, healthy team beating the spread, on a regular
  schedule with no long trips; scratchpad bigs/groove.py, the same 13,482 team-games): .600+ record, top 3
  scorers playing, 55%+ ATS this season and 3+ of its last 5, 1-2 days off before tonight and each of its
  last 4 games, under 1,000 miles to tonight and 2,000 in 7 days: 67-74 (47.5%). Built up a piece at a time
  it only slides: .600+ 48.8%, + healthy 1,078-1,194 (47.4%, p=0.01; the fade is +0.3% ROI after the vig),
  + covering 46.6%, + regular rest 48.3%, + short travel 47.5%; leaving any piece out 46-49%; home 42-51,
  favorite 53-63, at home after a home game 32-44. The market prices a good, healthy, rested team fully, if
  anything a little too high. Nothing added.
  Not rested (the user's follow-up: a steady, busy schedule instead of rest; bigs/groove2.py): the same
  groove with exactly 1 day off before tonight and each of the last 4 games 34-34; 0-1 days off each time
  (back-to-backs in the rhythm, no 2+ day break) 81-80; 4+ games in the last 7 days 51-52; 3 games 125-146;
  no rest condition at all 218-253; 2+ days off tonight 49-56. On a back-to-back tonight 30-47 (39.0%,
  p=0.05; 2022-23 4-4); .600+ and covering on a back-to-back with any health or travel 107-139 (43.5%,
  p=0.04; 2022-23 16-14, 2025-26 25-25). One of ~14 cuts and rule 56 / 63 territory (fading a winning team
  on a back-to-back). Nothing added.
  Steady rhythm (the user's clarification: the same interval between every game, e.g. every other day;
  bigs/groove3.py, groove4.py): in practice that's 1 day off each time (3 straight games on 2 days off
  happened 30 times in all). Any team on the same rest for its last 3 / 4 / 5 / 6 games (tonight included)
  50.6% / 51.4% / 50.5% / 50.1%. The groove team on it 53-58 / 34-34 / 15-19 / 6-9; .600+ and covering
  144-156 / 86-89 / 42-51 / 18-30; .600+ and healthy 257-299 / 156-170 / 84-98 / 41-67 (38.0%, p=0.01,
  every season negative but tiny ones, one of ~30 cuts). A steady schedule does nothing; good healthy
  teams keep sliding under 50%. Nothing added.
  On the road (the user's follow-up; bigs/groove5.py): the groove team on the road 89-99; road with its last
  3 on the same rest 22-22; game 3+ of a road trip with steady rest the whole way 11-4 (15 games, p=0.07);
  the wider .600+ and healthy version of that 35-37, .600+ and covering 22-18, any team 214-221. The 11-4 is
  a tiny slice that the wider versions don't back up. Nothing added.
  Size edge in near pick'ems (2026-12-13, the user's ask after a Grizzlies / Celtics size comparison;
  scratchpad bigs/size.py, size2.py; 13,482 team-games, minutes-weighted height from data/raw/nba_heights.json,
  season to date, last 5, or tonight's players at their season minutes). Spread within 3.5: taller by 0.5+ in
  579-505 (53.4%), 1+ in 231-220, 1.5+ in 82-68; fifths of the height edge 47.5 / 47.9 / 49.9 / 52.1 / 52.6%
  (the same tilt as 2026-11-12); 20+ / 40+ more minutes a game at 6'10" and up 48.3% / 49.0% (big men
  nothing). The one real piece is the opponent's small guards: 40+ more minutes a game at 6'4" and under
  (season) 254-167 (60.3%), 50+ 160-98, 60+ 84-46 -- but that's rule 65's spot; without rule 65's games (last
  5, 60+, within 2.5) 40+ is 178-139 (56.2%) and 60+ 39-33. Same edges at spreads of 4+: 48-50%. Tonight's
  players' version weaker (40+ small 53.5%). Rule 65 already plays it; nothing added.
  What good teams are made of (2026-12-13, the user's ask: the makeup of good teams, last 5 years, does it
  change; scratchpad bigs/makeup.py, makeup2.py; box file, 2018-19 and 2021-22 to 2025-26 full seasons, 2026-27
  to 12-06; top 8 vs bottom 8 by point differential). Size doesn't separate them: minutes-weighted height r
  -0.17 to +0.05 every season; minutes by height bucket flip sign year to year (6'5"-6'7" wings the most
  consistent, +0.14 to +0.27 in 4 of 7; 2025-26 top 8 101 a game vs 86 league). What does: concentration. The
  top 5 players' share of minutes (top 8 ~55-58% vs bottom 8 ~45-50%, r +0.47 to +0.66), the top scorer's
  share of points (19-21% vs 13.5-17%, r +0.42 to +0.72) and top 3's (r +0.58 to +0.76), and a short rotation
  (15+ mpg regulars 10-11 vs 12.5-14.6, r -0.40 to -0.69); 3PA a game r +0.03 to +0.35 (good teams shot more
  3s in 2018-19, about the same since). Partly cause and effect the other way (bad teams churn rosters through
  injuries and tanking): 25 games into 2026-27 those gaps haven't opened (top 3 share r +0.06). Stable across
  seasons; nothing changed except 3s flattening. Context only, nothing tested ATS.
  Vs the spread (the user's follow-up; bigs/mkats.py, mkats2.py; 11,988 team-games, both teams 15+ games,
  each stat season to date before tonight, ranked among the league that day): top scorer share of points rank
  1-8 1,551-1,520 (50.5%), 23-30 49.4%; top 3 share 50.2% / 48.6%; top 5 minutes share 49.6% / 49.7%; short
  rotation 49.7% / 49.7%; 3PA 51.1% / 48.9%; height 51.0% / 50.0%; wing minutes 50.6% / 50.1%. Team top 8 vs
  opponent bottom 8 in the stat: 49.1-52.3% for all seven. Concentration profile (top 8 in 2+ of the four
  concentration stats vs an opponent bottom 8 in 2+) 604-616, and 23 scenarios of it (home / road, favorite /
  underdog, back-to-backs, rest edge, records, ATS form, season stage) plus 23 of the top-scorer version: 95 cuts,
  4 at p<0.05 vs ~5 by luck (the profile team as a 1-6.5 favorite 171-210, games 15-40 233-280; a team bottom 8
  in 3-4 of the stats, deep and spread out, 939-1,046). Priced; nothing added.
  Deep team fade with scenarios (the user's follow-up; bigs/deep.py, deep2.py; records for the fade): bottom 8
  in 1+ / 2+ / 3+ / 4 of the four 50.2% / 51.4% / 52.7% / 52.6%. 45 scenarios: 14 at p<0.05 (nested in an
  already-positive set, so more than the 2.2 a fresh search would give means little), but one is a clean
  story: season stage. Games 15-30 46.4%, 31-50 51.8%, 51-65 52.1%, 66+ 336-245 (57.8%, every season
  positive: 24-22, 58-40, 54-44, 48-30, 85-60, 67-49); before game 66 deep teams are 710-694. Late (66+) it
  climbs with depth (bottom 8 in 1+ 51.2%, 2+ 53.9%, 3+ 57.8%, 4 59.1%), games 75+ 151-101, and it's the
  depth, not the record: under .400 and deep 204-145, under .400 not deep 69-75, .400+ and deep 132-100; any
  team 66+ 49.9%. Best slices: deep team at home 177-114, as an underdog 255-170, vs a .500+ opponent
  195-128, rested 281-198. Unseen 2018-19 + 2021-22 82-62 (56.9%). Story: late-season teams spreading
  minutes (resting, developing, tanking). Below the 61% rule bar; found in a scenario search. Not added
  (the user's call).
  Collapses (2026-12-15, the user's ask after Washington blew a 23-point lead to Charlotte and then
  lost by a lot at Boston; scratchpad collapse/): next game ATS for a team that led by 10+ at a quarter
  break and lost 380-399 (48.8%), 15+ 100-112, 20+ 20-14, 15+ at the half 53-68, 10+ after three
  quarters 81-95 (any loss 50.4%); blew 15+ at home, next on the road 23-26. 31 scenarios (where the
  collapse happened, next game's venue / line / rest / opponent / record / season stage): no single
  one at p<0.05; pairs 22 pass vs 27.7 by chance, triples 247 vs 244 (15+: 17 vs 15.5, 77 vs 51,
  p=0.12). Best looking: blew 15+, next on the road vs a team that won its last 18-37, but 12+ is
  57-80 and 18+ 9-9 (a cliff). Nothing added.
  In-game momentum (2026-12-16, the user's ask: what happens at the shift after a timeout, half or
  hard foul; scratchpad momentum/, ESPN play-by-play 2024-25 to 2026-12-15, 2,824 games; margins
  over 3:00 of game clock, adjusted for the closing spread). Runs don't carry on: a team facing a
  6+ point unanswered run outscores the opponent +0.6 over the next 3:00 without a timeout, +0.3
  with one (timeout -0.39 after run size, lead and quarter, z -6; it scores next 55% vs 60%: the
  gap is all in the first minute, likely lost transition chances and coaches calling it when things
  look worse than the score). Inside a quarter a hot 3:00 reverses a little (slope -0.05; won the
  stretch by 8+ -> next 3:00 -0.48); across a quarter break or halftime it's flat (+0.00; 8+ ->
  +0.21, halftime +0.03). A team that lost a quarter by 10+ wins the next by +1.1 to +1.8 (Q2 -> Q3
  the smallest: no special halftime adjustment). Flagrants and technicals (1,822) come from the team
  losing the stretch (the other side +1.7 in the 3:00 before) and the next 3:00 is even (-0.16 for
  the wronged team after the free throws). No in-game lines saved, so no betting test. Nothing added.

## NBA: closest past games, shooters out, shooting number

  Closest past games (2026-12-18, the user's ask: match tonight's game to the past games whose
  teams came in the same way, and use what happened; scratchpad knn/). For each game, each team's
  prior 2 / 3 / 4 / 5 games in order: win margin, home or road, and the share of its top-3 scorers'
  points a game that played (season ppg, 5+ games), plus who plays tonight (box score). Distance:
  margin / 14, a home/road mismatch 1, the whole top 3 missing 2. Library: 6,612 games (2018-19,
  2021-22 to 2025-26, both teams 8+ games, no neutral sites); tested on 2026-27 to 12-17 (274 games)
  and on each past season from the others. Prediction from the closest 1 / 5 / 10 / 25 / 50 games.
  Winners: the single closest game 54%, the closest 25-50 61-62% (the home team alone 55.7%, the
  favorite 68.5%; with tonight's spread in the match 66-67%); when 80%+ of the closest 25 went one
  way 351-123, but those are big favorites. Spread: 48.2-51.8% in all 200 setups on the past seasons
  (7 at p<0.05 vs 11 by a sign-flip shuffle); 2026-27 44-58% (best cell 158-115, the single closest
  game on 5 prior games, 49.6% on the past seasons; a best cell that good in 42% of shuffles). The
  25 closest covering 68%+ one way 256-257; the closest quarter of matches 47-52%; exact home/road
  order required 49-51%; cover margins in place of win margins the same. The matched margin tracks
  the real one r 0.28 (the spread 0.49) and adds nothing to the spread (r -0.004). Nothing added.
  With team records and who sits (the user's follow-up the same day; knn/knn2.py): each team's win %
  going in added to the match (0.15 of win % = 14 points of margin), sitting counted in points a game
  (the top-3 scorers' ppg that sat, each prior game and tonight), and a version that only takes past
  games where the same-ranked scorers (#1 / #2 / #3) sat tonight for both teams. Winners: the single
  closest game 56%, the closest 25-50 64% (was 61-62%; with the spread 66-67%; the favorite 68.5%);
  90%+ of the closest 25 one way 61-9. Spread: 48.5-51.9% in 200 setups on the past seasons (13 at
  p<0.05 vs 12 by a sign-flip shuffle), 2026-27 42-58% (7 vs 7). The closest 25 covering 68%+ one
  way went 224-259 (same players sitting 197-245: a lean to fade them, one of a few cuts). Matched
  margin vs the real one r 0.36; on top of the spread r -0.009. Nothing added.
  Only when 80%+ of the closest covered one way (the user's follow-up; knn/c80.py; 16 setups): 8+ of
  the closest 10 covering one side is about a tenth of games and went 46.8-53.8% by setup on the past
  seasons (the main one, record + share sitting on 5 prior games, 317-344; 2026-27 9-15 to 19-14);
  9+ of 10 43.7-55.9% on 110-145 games; 5 of 5 43.9-51.4%; 20+ of the closest 25 happens 20-28
  times in six seasons (8-11 to 18-7). Nothing added.
  As a pick a game (the user's ask: the single closest past game's result is the pick; knn/season.py,
  strict match on 5 prior games): 2026-27 to 12-17 (274 games, from 11-04) to win 165-109 (60.2%;
  the favorite 179-95), +$952 at $100 a game on the closing moneylines (underdog picks 43-57, +$1,241);
  vs the spread 143-131 (-$100 at -110; November 86-93, December 57-38). From 2025-26 alone: 149-125
  and 132-142. Past seasons the same pick was 55.5% to win and 49.7% vs the spread.
  Spreads in the match (the user's follow-up; knn/lines.py): tonight's spread, each team's spread in
  each prior game (so its cover margins too), both, and both at double weight, on 2 / 3 / 5 prior
  games. Single closest game, past seasons: to win 55.9-58.9% (was 55.2-55.7%), vs the spread
  49.1-51.1%; closest 25 to win 62-65%, spread 49.0-50.5%; 8+ of 10 covering 43.8-49.7%. 2026-27: to
  win 149-125 to 165-109, spread 126-147 to 141-132, and the single-closest moneyline result was
  -$141 to -$2,747 in every setup with lines (the +$952 above was one setup's luck). Nothing added.
  Every criterion at once (the user's follow-up: "all the criteria I mentioned": back-to-backs, record, ATS,
  win margin, player contributions; knn/build3.py, full.py): per prior game the margin, home/road, its spread
  and cover margin, days off before it (back-to-back flag), each top-3 scorer's points in it (0 = sat); tonight
  each team's days off / back-to-back, who of the top 3 sits (strict) and their points a game, record, season
  ATS record, tonight's spread. Single closest game, past seasons (each from the others): to win 55.8-56.8%
  on 2 / 3 / 4 / 5 prior games, vs the spread 50.0 / 50.4 / 49.5 / 49.8% (by season on 5 games 48.2 / 54.1 /
  51.0 / 46.9 / 48.1 / 50.6%); closest 25 to win 63-64%, spread 49.6-50.4%; 8+ of the closest 10 covering
  47-49%. 2026-27: to win 155-119 to 158-116 (the favorite 179-95), spread 141-131 / 150-124 / 146-127 /
  139-134 (November 85-93, December 54-41 on 5 games). Leaving out one group at a time (spreads, rest, players,
  record) changes nothing vs the spread (48.6-50.5% past seasons); without the player facts winners rise to
  57-58% (closest 25 65-66%). Nothing added.
  Only when the closest game covered by 10+ (the user's follow-up, and the closest 5; knn/cov10.py, all
  criteria): the single closest game covering by 10+ is about 45% of games; past seasons 50.3 / 50.4 / 50.0 /
  50.7% on 5 / 3 / 4 / 2 prior games (5 games: 1,495-1,479; by season 49.2 / 54.2 / 50.0 / 46.4 / 50.8 /
  51.4%; by 15+ 50.4%, 20+ 49.7%), 2026-27 64-61 / 65-61 / 70-63 / 64-66 (15+ 39-28, 39-25, 41-27, 36-38:
  not in the past seasons). Closest 5: average cover margin 5+ 48.9-50.2% past, 10+ 46.6-52.4% (2026-27 9-12
  to 14-23); 3+ of the 5 covering by 10+ one way 47.9-51.3% (2026-27 18-20 to 21-17); 4+ of 5 covering at all
  47.0-50.6%, 5 of 5 43.3-52.2%. Nothing added.
  Margins must match, in order (the user's follow-up: "-20 -10 -5 ... I'd take -18 -8 -3", then "the order is
  important, for all criteria"; knn/mgmatch.py, strict.py): a past game counts only when every one of both
  teams' last k margins is within T points, game for game. Six seasons can't supply it: last 2 within 3
  points 189 of 2026-27's 274 games have a match (majority of matches 90-71; past seasons 50.0%), last 3
  within 3 only 10 games (2-7), within 5 96 (28-48; past 50.3%), last 4 within 5 6 games, last 5 within 5
  none. Adding the other criteria game for game (same home/road order, same back-to-backs, same number of top-3
  scorers sitting, covered / missed, then tonight's back-to-back, who sits, spread within 3, record within
  .150): last 2 within 5 -> 244 / 122 / 50 / 8 / 1 / 0 games (51-49, 27-18, 8-0, 1-0; the same steps on past
  seasons 48.2%, 48.2%, 39-38); last 3 within 5 -> 96 / 3 / 1 / 0. Each team matched on its own to past teams
  in the same seat (3+ each, pick the team whose matches covered more): last 2 within 3 135-125, + home/road
  103-139, + back-to-backs 84-109, + sitting 28-29; last 3 within 5 126-117, 64-68, 18-33. Nothing added.
  Who takes the threes tonight (2026-12-18, the user's ask: does a team's 3-point night shift when its shooters
  are out or back, more than the line assumes; scratchpad shooters/; 13,634 team-games, 2018-19 and 2021-22 to
  2026-12-06, both teams 8+ games, who plays from the box score; the box file's player rows hold 3PM and 3PA in
  items 5 and 6; regulars = 5+ games, 12+ minutes, played one of the last 15). A night's team 3PM swings 3.7
  around its average and its 3P% 8.3 points. Shooters sitting move it a little: each 3PM a game sitting costs
  the team 0.43 3PM (1.0 fewer attempts; the 3P% drops 0.17 points); the top shooter (3+ made a game) newly out
  -1.1 3PM, -1.8 3PA, -1.35 points of 3P%; the worst tenth of lineup shooting mix (attempts-weighted, shrunk 3P%
  of tonight's players vs the roster) -0.3 3PM. All of it priced: points vs the implied team total and the
  cover margin don't move with 3PM sitting (t 0.0); team ATS by 3PM sitting, newly out, lineup mix, share of
  attempts playing, edge over the opponent 48-52% (49 cells, 5 at p<0.05 vs 2.5 by luck, 4 of them one effect).
  That effect is shooters BACK: top shooter back after missing 324-387 (45.6%), 3+ a game 144-183, a top-2
  scorer 218-272, not a top-2 scorer 106-115 -- the star-back fade (rule 72) again, not shooting. Totals: a team
  with 3+ 3PM a game newly out -> over 506-428 (54.2%; 4+ 261-211), but 2021-22 is 97-63 of it, 2018-19 34-47,
  the rest 52.8%; 15+ points newly out with few threes 138-137. Nothing added.
  Offense + defense shooting number (2026-12-18, the user's idea: own blended shooting % -- eFG, a made 3 counts 1.5 --
  plus 100 minus the opponent's that night, so 100 = even; charts drawn in chat for three games, then "test this number vs
  the spread across past seasons" and "win even though the number is lower than average, and vice versa"; scratchpad
  efgtest/; shots from data/raw/nba_contested summed over defender ranges, within a point of the box score's eFG on 81% of
  team-games; 13,482 team-games, 2018-19 and 2021-22 to 2026-12-05, both teams 8+ games, neutral sites out). In the game it
  is the result: r 0.82 with the margin (about 1.4 points per point), out-shot the opponent -> won 82%, covered 76%. It
  barely carries over (season number vs tonight's r 0.21, last game's 0.08) and the line has it (season edge vs the spread r
  0.66, vs the cover margin -0.004). Back the team with the higher number: season 3,366-3,375 (49.9%; 2026-27 95-109), by gap
  0-2 50.3% / 2-4 51.5% / 4-6 48.8% / 6+ 47.4%; last 10 49.8%, last 5 49.5%, last game 49.6%; hot or cold last 5 vs its own
  season 49-51%. Won the last game while out-shot (number under 100): next game 580-650 (47.2%, every season under 50%);
  lost while out-shooting 595-627 (no bounce back; over 103 256-298). Best looking: won its last game with the number 5+
  below its own season average -> fade 221-163 (57.6%; 2+ below 521-431, 8+ 71-47; next game on the road 119-71; 2024-25
  34-37 the one losing season; after a LOSS the same dip is 50.7%), the lucky-win fade again (Close call / Escape artists
  family). 73 cuts: 5 at p<0.05 vs 3.3 by a game-level shuffle (as many in 25% of shuffles). Nothing added.
  By rest and the next opponent's record (the user's follow-up; efgtest/next.py; records for that team's next game): won
  while out-shot and now on a back-to-back 89-135 (39.7%, halves 38/41; every team on a back-to-back 48.3%; the hard-win
  family, rules 2/9/56/63), 1 day off 381-391, 2 days 81-99; the opponent's rest does nothing (46-49%); vs an opponent with
  the worse record by .100+ 235-290, the better record 139-124. Won with the number 5+ below its average: 40-45% at every
  rest, vs an opponent under .350 42-41 (no fade there), .350-.499 34-58, .500-.649 59-85, .650+ 28-37; road 71-119 whatever
  the opponent's record. Lost while out-shooting: 47-54% in every rest and record cut (2+ more days off than the opponent
  36-21, the same rest edge every team has, 373-299). About 115 cuts inside sets already chosen for leaning. Nothing added.

## NBA: neural networks, trap games, missing starters, stars out, underdog big covers, favorite off a big win

  Neural network test (2026-12-19, the user's ask: "can we use a neural network to do anything here", "do it"; scratchpad
  nn/nn.py, scikit-learn; the closest-games study's features, knn/rows3.json: each team's last 5 games in order -- margin,
  home/road, cover margin, days off, its top-3 scorers' points, points sitting -- record, ATS record, rest tonight, who of
  the top 3 sits tonight (box score), top-3 ppg, with or without tonight's spread; 126 inputs, two rows a game, the two
  views averaged). Trained on 2018-19 and 2021-22 to 2025-26, picked every 2026-27 game to 12-17 (274), and each past
  season from the other five (6,600 games). A small network (64-32, 5 seeds), a big one (256-128-64), a plain logistic fit
  and gradient-boosted trees. To win, without the spread: network 176-98 (64.2%), logistic 178-96, the favorite 179-95
  (past seasons 66.1% vs the favorite's 68.5%); with the spread as an input 184-90 (67.2%; past 67.7%): it learns to pick
  the favorite, far better than the single closest game (56%) and no better than the line. Vs the spread: network 140-134
  (51.1%; past 3,263-3,280, 49.9%; its most confident quarter 38-30, past 51.7%), big network 149-125 (54.4%, p=0.15;
  past 50.6%), logistic 142-132 (past 50.1%), trees 125-149 (past 3,364-3,179, 51.4%, p=0.02, 2025-26 600-501 most of
  it). Without the spread as an input the same (network 140-134, past 50.1%). No model is past luck in both this season
  and the past ones. Nothing added.
  Neural network edge hunt (2026-12-19, the user's ask: "looking for ATS edge from neural network, let's go"; scratchpad
  nn/nn2.py, interp.py): every pre-game number saved in earlier studies in one table -- the cover-by-10+ factors (form,
  schedule, travel, line, who is out / back, top-5 scorers), contested-shot quality (season / last 5 / 3 / 1, offense and
  defense, both teams) and the blended shooting numbers; 329 inputs, 13,528 team-games (2018-19, 2021-22 to 2026-12-05,
  both teams 8+ games), closing spreads, one pick a game (the two teams' views averaged). Models: logistic, two networks,
  a network fitted to the cover margin ("nnreg", 64-32, 5 seeds), boosted trees. 2026-27 (205 games, trained on the six
  earlier seasons): 104-101 to 113-92 by setup; nnreg without the inputs only known from tonight's box score (who actually
  played) 109-96 (53.2%), its most confident quarter 27-24; Oct-Nov 97-82, Dec 12-14. Past seasons, each from the other
  five: 51.1-52.8% in all 17 model x input-set runs (nnreg 3,446-3,113, 52.5%; confident quarter 919-720, 56.1%), and the
  same with shots only (52.0-52.2%), no shots (51.7-52.0%), no injury inputs (52.4%); injury inputs alone 51.1-51.3%.
  Walk-forward (trained only on earlier seasons): 2022-23 573-510, 2023-24 551-539, 2024-25 601-504, 2025-26 569-537 =
  2,294-2,090 (52.3%); with 2026-27 2,403-2,186 (52.4%, the break-even at -110); the confident quarter of each season
  617-528 (53.9%, +2.9% ROI). Results shuffled by game (three runs): 50.8 / 49.7 / 50.7%, confident quarter 49-53%. So a
  real but thin edge, no single input behind it (ridge weights all under 0.35 points of cover margin per SD: fade teams
  hot over their last 10 or on a cover streak, back good recent open-shot numbers and defenses allowing poor shot
  quality). With NBA Stats this season: agreeing 43-31, disagreeing 20-20; confident and agreeing 14-7. Limits: closing
  lines, 205 holdout games, inputs designed on the same seasons, the league shot % behind "luck" is the full season's.
  Nothing added.
  Trap game / underestimating a short-handed team (2026-12-19, the user's ask after Knicks 105 @ Wizards 108 on 12-18: New
  York a 9.5-point favorite in game 5 of a road trip it was 3-1 on (wins by 11, 6 and 1), Washington home from a 31-point
  loss at Boston with Anthony Davis newly out; scratchpad trap/trap.py, the cover10 table, 2018-19 and 2021-22 to
  2026-12-05, who sits from the box score, closing spreads; records for the short-handed / weak team). Top scorer newly out
  (played its last game): 491-491; as an underdog of 3+ / 5+ / 7+ / 9+ 50.4 / 48.9 / 48.4 / 46.8%; home underdog of 5+
  71-67, road 144-158; under .400 vs a .500+ team 62-72; favorite won 3+ of its last 5 147-148; favorite's last win by 1-6
  34-31, by 10+ 88-75; favorite LOST its last game 73-98 (the one lean, the other way); it beat this favorite last meeting
  50-57. The whole spot without the injury: home underdog of 5+ 644-663, under .400 vs .500+ 353-363, favorite on road game
  4+ of its trip 53-51, and won 3+ of its last 5 37-34, favorite's last win by 1-6 76-62 (p=0.23), home star newly out
  30-26. About 35 cuts, none at p<0.05. 2026-27 alone is running the story's way (home underdogs of 5+ 27-18, a newly-out
  star's team as a 7+ dog 9-4), on small counts. Priced; nothing added.
  Trap-game combinations (the user's follow-up the same day: "it's all about combos for all of them"; trap/combos.py):
  40 pieces of the story -- T, the team that might be underestimated (top scorer newly out / already out, 2+ of its top 3
  out, 20+ ppg sitting, home / road, underdog 3-6.5 / 7-9.5 / 10+, under .400 / .300, lost its last by 15+, lost 3+ straight,
  missed the spread 2+ straight, beat F / lost by 10+ in their last meeting, rested, on a back-to-back, first home game after
  2+ on the road, home game 3+ of a stand) and F, the team that might look past it (.500+ / .600+, won its last / by 1-6 / by
  10+ / lost it, won 3+ or 4+ of its last 5, 3+ straight, won 2+ of its last 3 by 6 or less a game, road game 3+ / 4+ of a
  trip, last road game before going home, next game vs a .600+ team, last game a win over a .600+ team, back-to-back, top 3
  scorers all play, top scorer out, covered 3+ straight, won its last but missed the spread). Every pair, triple and four-way,
  found on 2018-19 and 2021-22 to 2025-26 (58%+ either way, 55%+ in both halves, 100+ games; four-ways 60+), 2026-27 to
  12-05 held out, a game-level shuffle for chance. Pairs 3 pass vs 3.4 by chance; triples 148 vs 117 (p=0.17); four-ways
  1,859 vs 1,651 (p=0.18); the best combination's z at the chance 95th (3.8 vs 4.4, 4.3 vs 4.3). The passers on 2026-27,
  summed: triples 383-355 (51.9%), four-ways 2,844-2,740 (50.9%). No piece alone past 54% (F won its last but missed the
  spread, back T 618-530; F won its last by 1-6 1,072-978, the Close call storyline). The one thread that repeats is F on a
  back-to-back after a win, at full strength (F .500+, won its last, back-to-back, top 3 play: back T 250-162, 2026-27 7-6;
  + won but missed the spread 65-29) -- the hard-win family the rules already play (2, 9, 56, 63, 74). With T's star newly
  out: no pair, 4 triples (best 82-55 vs a .600+ team at full strength, 2026-27 3-2). The Knicks spot's own pieces (T 2+ of
  its top 3 out vs F on road game 4+ of a trip, back T 83-55, 2026-27 3-0; F's last road game before going home after a 1-6
  win and 4+ of its last 5, back T 63-37) are among what luck gives. Nothing added.
  The underdog's first game home / first road game added to those pairs (the user's follow-up; trap/first.py; found
  seasons, 2026-27 apart). Alone: an underdog in its first home game back from 2+ road games 284-344 (45.2%, p=0.02, a fade;
  1+ road games 505-545), in its first road game after a home game 863-847. T missing 2+ of its top 3 vs F on road game 4+
  of a trip (83-55; T is home there): T's first home game back 31-23, later in a home stand 52-32. F's last road game
  before going home after a 1-6 win and 4+ of its last 5 (63-37): T's first home game back 30-13 (as the underdog 17-5,
  2026-27 1-0), later in a stand 33-24. T's star newly out vs a .600+ team at full strength (82-55): first road game
  19-21, 2nd+ straight road game 31-14, first home game back 14-10; star newly out vs anyone, first home game back 80-99.
  F .500+ on a back-to-back after a win at full strength (250-162): T's first road game 51-32 (2026-27 5-0), first home game
  back 55-36, the rest 60-61%. About 45 cells on 20-100 games; it doesn't sharpen any of them. Nothing added.
  Home underdogs missing 3+ starters (2026-12-21, the user's ask during Trail Blazers @ Nets: Brooklyn a 9.5-point home
  underdog on a back-to-back without Sharpe, Brown and Murphy, leading by 20 after three quarters on 15-of-29 threes;
  scratchpad starters3/t.py; 13,628 team-games, 2018-19 and 2021-22 to 2026-12-20, both teams 8+ games, neutral sites out,
  closing spreads; regular starter = started 5+ of the team's last 10 games, missing = no minutes tonight, box score;
  records for that team). Home underdog missing 0 / 1 / 2 / 3+: 516-528, 516-489, 188-211, 67-80 (45.6%, p=0.28; won
  outright 28.6% vs 33.6% for every home underdog; 10+ cover 24.5%, 10+ miss 22.4%); seasons 4-6, 12-16, 16-14, 6-11,
  17-16, 8-16, 2026-27 4-1. Road underdog missing 3+ 128-126, home favorite 40-39, road favorite 18-23. Inside the 147
  games: a 10+ underdog 16-32 (p=0.02), 5-9.5 30-31, 1-4.5 21-17; team under .400 29-48, .400+ 38-32; on a back-to-back
  17-26; vs a .600+ team 19-32; all three newly out 17-19; about 25 cuts, 2 at p<0.05 vs ~1.3 by luck. Missing 3+ of the
  LAST game's starting five: 22-24 (on a back-to-back 9-10). The same lean as the Gutted home underdog storyline (3+ of the
  top 5 scorers out, fade), weaker when counted by starters. Nothing added.
  Exactly 3 out, and the favorite's win streak (the user's follow-ups the same night): exactly 3 starters out 51-62
  (all three played the game before 7-13; a 7+ underdog 25-40; under 7 26-22; 2026-27 3-1, all outright wins). By the
  favorite's streak going in, home underdog missing 3+: favorite lost its last 27-34, won 1 straight 22-12, 2 straight
  3-12, 3 straight 5-6, 2 or 3 straight 8-18 (30.8%, p=0.05; a 7+ underdog 4-13, none won outright), 4+ straight 10-16.
  Not steady by streak length, the same cut with 2+ starters out is 54-55, and a ROAD underdog missing 3+ vs a favorite on
  2 or 3 straight went 33-21 the other way: noise on 26 games. Portland came in on 2 straight wins. Nothing added.
  Star's first missed game of the season (2026-12-21, the user's ask the night Darius Garland sat for rest after
  playing all 27 Clippers games; scratchpad firstout/f.py; 13,684 team-games, 2018-19 and 2021-22 to 2026-12-21, both
  teams 8+ games, closing spreads, box score; a top-3 scorer by season ppg, 5+ games, who had played every team game and
  sits tonight; records for FADING his team). 12+ ppg 184-211, 15+ 156-183, 18+ 103-135 (43.3%, p=0.04; the team covers
  56.7%, +1.4 a game vs the spread; 2026-27 10-16), 20+ 77-99, 25+ 30-38; the top scorer alone 15+ 64-74; fade by season
  (18+) 13-19, 16-18, 16-21, 18-17, 19-22, 11-22, 10-16. Newly out but had already missed games: 705-720. So the fade
  loses; if anything the line overreacts to the first absence. Inside it (for the team): .500+ teams 88-51, after a win
  63-39, with a day off 108-75, games 9-20 76-48; under .500 47-52, on a back-to-back (rest nights) 27-28, an underdog of
  5+ 45-46, game 41+ 13-21. The next games he misses: 2nd 65-61, 3rd 42-55, 4th 36-41 for the team. About 35 cuts, the
  18-point line one of five tried. Nothing added.
  Broken home momentum (2026-12-23, the user's idea on Hornets @ Magic: a team on a good home run goes on the road and
  has just lost a main player; scratchpad trap/mojo.py, the cover10 table, 2018-19 and 2021-22 to 2026-12-05, both teams 8+
  games, closing spreads; records for FADING that team). First road game after 3+ / 4+ / 5+ straight at home 514-526 /
  287-280 / 147-121 (54.9%, p=0.11); 3+ at home and won 4+ of its last 5 154-138. A top-5 scorer newly out: any team
  1,649-1,691, first road game 364-399, after 3+ at home 121-151 (44.5%, p=0.07, the other way), + won 4+ of its last 5
  39-38. About 17 cuts, none at p<0.05: priced. Nothing added.
  Road back-to-back vs a team already beaten (2026-12-24, the user's ask; scratchpad b2bh2h/; 7,801 NBA games, 2018-19 and
  2021-22 to 2026-12-22, closing lines, neutral sites out): on the road on the second night of a back-to-back, won the last
  meeting this season with tonight's opponent: 246-253 ATS, 234-269 straight up (2026-27 7-6, 9-4). Lost that meeting
  201-222, not met yet 271-266, any 718-741. Won it by 10+ 125-135, at the opponent's building 48-56; favorite tonight
  112-104, underdog 133-148; won last night 131-148, lost it 115-105; beat this same team last night 6-14. Rested road team
  that won the last meeting 1,030-1,051; home back-to-back 167-195. Priced; nothing added.
  Underdogs that cover by 10+ after losing a major player or on a losing streak (2026-12-19, the user's ask: "neural
  network or the best way ... combine potential ways the favorite might have underestimated them ... all the data we have";
  scratchpad dog10/part1.py, model.py). The set: an underdog of 1+ that just lost a top-3 scorer at 15+ ppg (out, 0-2 games
  missed so far; box score) or is on a 3+ game losing streak: 3,175 games (2018-19, 2021-22 to 2026-12-05), 724 covered by
  10+ (22.8%; every underdog 23.1%, every team-game 21.9%), 20.3% missed by 10+, ATS 1,598-1,577, won outright 29.6%. Lost
  a player 22.3%, top scorer newly out 22.5%, 3+ losing streak 23.2%, 5+ 21.9%, both 22.0%; by line 27.9% as a 1-3.5 dog
  down to 15.0% at 13+ (a small dog needs less to cover by 10). 24 signs the favorite had an easy night in mind (won 4+ of
  5, 3+ straight, last win by 10+, covered 3+ straight, road game 3+ of a trip, last road game before home, a .600+ team
  next, just beat a .600+ team, back-to-back, 3rd in 4 nights, beat T by 10+ last meeting, .600+ vs under .400, at full
  strength, hot shooting or a star's big night last game, T lost by 15+ / missed 3+ straight / home / rested / first game
  back): 2 at |z|>=2 vs 1.6 by a shuffle (one is just the line: 8+ dogs 19.3%); the other, F just beat a .600+ team, 27.2%
  vs 22.2% (halves 35% / 23%, 2026-27 2 of 22). Counting 11 of the signs set before looking: 0 signs 22.4%, 1 24.6%, 2
  21.8%, 3 22.9%, 4 24.3%, 5 19.5%, 6+ 20.0% -- no climb. Models on all 329 saved inputs (logistic, boosted trees, a neural
  network, a network on the cover margin; trained on the set, on every underdog or on every team-game; target a 10+ cover or
  any cover; 40 runs): walk-forward (2022-23 to 2025-26, earlier seasons only), each model's top quarter covered by 10+
  19.2-25.7% (base 22.6%), top tenth 17.3-28.0%, top quarter ATS 257-280 to 286-251; each past season from the other five a
  little better (trees' top quarter 26-27%, ATS 412-355) but not walk-forward; 2026-27 (110 games, 23 big covers) top
  quarter 7-32% on 28 games. Nothing found that picks out the big covers in advance; they look like the night's shooting
  (the cover-by-10+ deep dive: 40.7% vs 31.3% on 3s). Nothing added.
  The favorite just beat a .600+ team, with combinations (2026-12-19, the user's ask: "test the favorite just beat a .600+
  team with combos"; scratchpad dog10/beat600.py, beat600b.py; F's last game a win over a team at .600+ with 8+ games, T its
  opponent tonight; found on 2018-19 and 2021-22 to 2025-26, 2026-27 to 12-05 held out; records for backing T). Alone: 736-668
  (52.4%; 2026-27 29-32), T an underdog 445-394 (53.0%; 10+ cover 26.6% vs 23.1%; 2026-27 17-18), in the lost-a-player / skid
  set 204-174; by the beaten team's record .500+ 51.5 / .600+ 52.4 / .700+ 50.8% (no climb); F lost to a .600+ team 49.3%, beat a
  team under .400 49.6%. How F won it (margin, upset or favorite, home or road), rest, line, season stage: 48.5-56.7% (T .400-.599
  377-291, games 56+ 263-201, F won it as the favorite 323-262). With one more piece (62 pieces): every game 0 pass vs 0.5 by
  chance, T an underdog 1 vs 0.9, study set 3 vs 2.9; with two more 50 vs 25.7 (p=0.10), 67 vs 32.5 (p=0.06), 69 vs 59; best z 4.5
  vs a chance 95th of 3.9. One thread runs through the passers: T is an underdog that won 3+ of its last 5 -- 194-133 (59.3%),
  halves 90-67 / 104-66, seasons 37-22, 25-26, 28-19, 37-19, 32-19, 35-28, 2026-27 6-4; covered by 10+ 32.7%, won outright 41.9%.
  It climbs with the team F beat (.500+ 54.4%, .550+ 56.3%, .600+ 59.3%, .650+ 61.1%, .700+ 58-30) and needs both parts: the same
  underdogs vs any favorite 1,174-1,198, vs a favorite that beat a lesser team 555-577, vs one that lost its last 425-488; T won
  0-2 of its last 5 251-261 (by wins 0-5: 45 / 55 / 46 / 60 / 55 / 68%, not steady). Home 72-49, road 122-84; underdog of 1-4.5
  94-85, 5-9.5 85-36, 10+ 15-12; F won that game by 10+ 100-55, by 1-9 94-78; T just lost a top-3 scorer 64-32 (10+ cover 41%), top
  3 all play 85-72; T favored 202-176. A grid of 4 underdog-form x 12 favorite-last-game cells has one this strong in 2.5% of
  shuffles, but the sign was picked from 24 and the form cut from 62 pieces, so optimistic; under the 61% rule bar. Nothing added.
