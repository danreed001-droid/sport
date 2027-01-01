# Diamond Ledger — repo notes for Claude

`main` is the default branch and the only long-lived one. Work on a branch and
merge into `main`; the scoring, pick-intake and Pages workflows all run from it.

## Old test results are in docs/test_results.md

Studies that led to no rule, storyline or page change live there, word for word (moved 2026-12-24, the
user's ask, so a new chat has less to read). Don't read it at the start of a chat: search it before running
a new test, in case the idea was already tried. Write new test results there too; here, only what changes
how the site, rules or tasks work. An "above" or "below" that points to nothing here means that file.

## How data flows

- **Picks:** the daily Diamond Ledger Routines (NFL, CFB, MLB, NBA/NCAAB,
  soccer) research each day's games and write the slate to the ledger
  database only. They don't push to git.
  **Basketball Routine paused (2026-12-23, the user's call: "for nba and college --- lets pause the
  2nd opinion and ledger fetches and picks ... since they are not working").** The scheduled task
  "Diamond Ledger — Basketball (NBA + college)" (daily 11:00 AM ET; it wrote the Ledger and Second
  Opinion for the NBA and men's college basketball) is switched off (`enabled: false`; turn it back on
  in the app's scheduled tasks, or `update_trigger enabled=true`). From 12-23 the NBA and NCAAB slates
  are the ESPN-built stand-ins (`autoSlate`: `nba_stats_signals.build_espn_slate`, `auto_slate.py
  ncaab`), so cards read "The Ledger: No pick" / "Second Opinion: Pass"; NBA Stats, NBA Totals,
  storylines, New Claude, the user's picks and grading are unchanged, and the two models' records to
  12-22 stay on the page. The 11:40 research check has no database doc for those sports, so it skips
  them (no `auditReport`, no ESPN injury check of Routine notes: there are none). NFL, CFB and soccer
  Routines still run.
- **Into the repo:** the hourly "Diamond Ledger — sync to GitHub" Routine runs
  `scripts/sync_ledger.py` on an export of the database and commits new or
  changed slates in `data/<sport>/` to `main`. Repo-owned fields (picks the
  repo patches on, storylines, live lines) are carried over from the repo copy
  by matching games on away/home, then start time, then order -- a doubleheader
  has the same teams twice (matching on teams alone gave both MLB games game 2's
  fields until 2026-11-14). Mirror the database exactly;
  never generate a second, different slate for a date that already has one.
- **Research check (final say):** the "Diamond Ledger — research check"
  Routine runs at 11:40 AM ET. It fact-checks that day's slates in the database,
  fixes a wrong fact that changes a pick (or removes a moved game) for games
  that haven't started, and marks each change with `auditNote`/`auditChanges`.
  Its findings for a sport go in that doc's `auditReport` field (a Markdown
  section); `sync_ledger.py` keeps the field out of the slate file and joins
  the sections into `data/audits/<date>.md`.
  Nothing else changes a pick after it's generated.
  Injury check (2026-12-15, the user's ask, after the 12-14 NBA slate said Boston was
  "resting Paul George, Payton Pritchard, Neemias Queta": ESPN had listed them out overnight, eased
  George and Queta to day-to-day by 10:42 AM ET and cleared them by 1:30 PM, when Jayson Tatum was
  ruled out; the Routine wrote its slate at 11:05 AM and the note was never updated): the research
  check now compares every injury claim on NBA, NFL and MLB slates with ESPN's injury report (and
  ESPN's Out starters the slate misses), writes unsettled statuses as day-to-day / questionable, re-runs
  the weighting rules, and always writes data/audits/<date>.md when there was a slate. It still runs
  once (11:40 AM ET), so later changes are only on the card's ESPN-based sections (starter-out alert,
  matchup injuries), not in the Routine's "Ledger inputs" text.
  Card warning (2026-12-15, the user's ask): `injury_check` in build_site.py (NBA/NFL/MLB, `injCheck`
  on payload games) reads the injury claims in the Ledger's statLines and the Second Opinion's
  Injuries reason (full names, or last names after a team mark; a bare list takes the next name's
  status) and compares each with the game's saved ESPN `injuries` and `starterOut`: a claimed out
  ESPN doesn't list (or lists questionable / day-to-day), a claimed questionable ESPN has out or
  doesn't list, a claimed "plays" ESPN has out, and an ESPN Out starter the notes don't mention.
  "Not listed" is skipped when ESPN lists 5 for that team (its game page caps at 5). Finished games
  add whether he played (box score). The card shows "⚠ Ledger injury notes vs ESPN's report"
  (`injCheckBox`, under the starter-out alert) and the Ledger inputs summary is tagged "injury notes
  out of date". Display only; picks unchanged. NBA Nov-Dec check: notes questionable / ESPN out sat
  66 of 72; questionable / not listed played 46 of 48; a starter missing from the notes, ESPN out,
  sat 82 of 83; notes out / ESPN not listed played 29 of 43.
- **Grading:** `.github/workflows/diamond-ledger.yml` grades NFL, CFB, MLB,
  NBA, NCAAB and soccer every hour from ESPN (`fetch_scores.py` then
  `score_slate.py`), after patching on the NBA Stats and NFL Stats picks. The
  sport Routines no longer grade. Soccer uses ESPN's combined soccer feed and
  grades the 3-way moneyline; matches decided in extra time or on penalties
  get no result.

## Keeping it running unattended

- The scoring workflow runs hourly (GitHub starts scheduled runs late and
  sometimes skips them; every run is idempotent). Its steps fail
  independently, whatever succeeded is still committed, and the run is then
  marked failed. ESPN requests retry transient errors (`lib/espn.py`).
- Score redundancy, so one bad feed can't hold a slate ungraded: each
  scoreboard date is read at two page sizes and merged (ESPN's CFB board
  dropped to 25 games at `limit=1000` on 2026-10-31); then any game on an
  unscored past slate whose archived row still isn't final is looked up on its
  own ESPN game page (`refresh_unfinished_slate_games` in `fetch_scores.py`).
  College (2026-12-24): a slate game missing from ESPN's default board is
  looked up on the full division board (`slate_games_off_the_board`,
  `espn_group` in lib/sports.py); the default lists only featured games, so
  La Salle @ BYU on 12-22 never got a score.
  If a slate is still ungraded at noon ET the next day, the health check
  starts a scoring run and opens its issue naming the games, for entry by hand.
- **Finished games graded right away** (2026-11-28, the user's ask: run grading
  by hand without waiting a day): score_slate.py grades every slate dated today
  or earlier that isn't fully scored; on one still waiting on games, each final
  game is scored and graded on its own and marked `final` with `gradedFields`
  (the fields it wrote). `lib/picks.is_final` counts `final` games, so the page,
  records and your picks grade them at once; the slate gets `scored` (and the
  per-game marks are dropped) when every game is done. sync_ledger.py keeps a
  `final` game's `gradedFields` while the database copy is ungraded, so the
  hourly sync can't undo them. The Refresh button's "run the workflows" link
  (a `refresh` issue) starts a scoring run that grades whatever is final.
- **Keeper** (`.github/workflows/keeper.yml`, 2026-12-02, the user's call; it
  replaced the scoring chaser of 2026-11-19 and the game-time chaser of
  2026-12-01): GitHub's scheduler is unreliable here (one scheduled scoring run
  in 17 hours on 2026-12-01; no 15-minute game-time runs on the evening of
  2026-11-30, so Wembanyama's late scratch, line -13.5 to -8.5, never reached
  the card). Both chasers relied on `workflow_run`, which GitHub doesn't fire
  for runs our own bot started, so each only fired once after a scheduled run.
  The Keeper is one job that loops for 5.5 hours: every 5 minutes it starts
  `diamond-ledger.yml` if no scoring run started in the last 55 minutes
  (tried 14 on 2026-12-02 for 15-minute grading; the user chose hourly to go
  easy on ESPN's feeds), and,
  from 3:30 PM ET until the day's last NBA tip-off (`scripts/gametime_next.py
  --window`), `nba-gametime.yml` if none started in the last 14 minutes, never
  while one of that kind is queued or running; then it starts the next Keeper
  with `workflow_dispatch` (which the bot can do) and ends. Its own 3-hourly
  schedule and the end of any scheduled scoring run restart it if the chain
  breaks; `concurrency: keeper` keeps one running and at most one waiting.
  It also starts `pages.yml` whenever a scoring or game-time run finished after
  the last site build (2026-12-04: pages.yml's `workflow_run` doesn't fire for
  runs the Keeper started either, so from 12-02 the site only rebuilt after
  scheduled runs and pushes and fell 3+ hours behind).
  `scripts/scoring_pending.py` (graded-games check) is kept but unused.
- `data/health.json` holds each step's last status (dates only, so it changes
  about once a day: that daily bot commit keeps GitHub from switching off the
  scheduled workflows after 60 days without repo activity in the off-season).
  The pick sheet shows a warning banner when the page is 6+ hours old or a
  step is failing.
- `.github/workflows/health.yml` (every 4 hours) re-enables the scoring and
  Pages workflows, re-runs scoring if nothing has succeeded in 3+ hours,
  rebuilds the site if the live data.json is 6+ hours old, and opens a
  "Health check" issue (closed automatically on recovery) when it can't fix
  things itself.
- **Rule bar (2026-11-03):** NBA Stats and NBA Totals keep only rules at 61%+
  when every current rule is replayed on 2018-19 and 2021-22 to now (the
  2019-20 bubble and 2020-21 empty-arena seasons left out; 2018-19 and
  2021-22 were never seen by the rules found on 2022-26), and 55%+ on those two
  unseen seasons alone. Active: NBA Stats 2, 9, 16, 17, 20, 21, 24, 28, 36,
  37, 39, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 68, 69, 70, 71, 72, 73, 74, 75; NBA Totals 3, 6, 9, 10, 14, 16, 20, 21, 22, 23, 24. Retired rules are listed in `RETIRED` in each rules file;
  their code stays but the scripts drop them, and numbers aren't reused.
  `data/raw/nba_lines.csv` dates for 2025-26 are the UTC date (a day late for
  evening games; 2026-27 rows are Eastern): backtests date games by ESPN's
  start time in Eastern. Re-dating them on 2026-11-05 retired NBA Stats 41
  (60.0%).
  Older seasons' odds (kyleskom, 2018-19 to 2021-22) store the spread
  unsigned, so the favorite comes from the moneylines, and call Charlotte
  "Bobcats".
- NBA Totals (`scripts/nba_totals_signals.py`, rules in `scripts/lib/nba_totals_rules.py`)
  runs right after NBA Stats each scoring run and flags full-game totals on the
  NBA slate. Only rules that backtested at 61%+ are kept (the user's bar for
  NBA Stats and NBA Totals); rules 1-2 (54-55% unders) were retired on
  2026-11-03 and their numbers aren't reused. Rule 3 OVER (on trial), the
  home team won its last game and that game's 30-39 point scorer is out
  tonight (ESPN injury report "Out", `lib/nba_absence.py`); rules 4-8 UNDER
  after a team lost at home to a worse-record team and now faces a
  better-record one (4 lost by 1-9, 5 that and rested, 6 now on the road, 7
  that and rested, 8 road after losing by 10+); rules 9-15 UNDER (on trial)
  when the home team is back from a 20+ point road win (`ROAD_BLOWOUT`); rule
  16 OVER (on trial) after a 30+ point road loss, now vs. a worse-record team;
  rules 17-19 UNDER (on trial) when both teams are on a back-to-back (`BOTH_B2B`);
  rules 20-21 UNDER (on trial, revenge family) when the team that lost the last
  meeting at home is now the underdog with the better record (20 that meeting
  earlier this season, 21 lost it by 10-19). An over and an under rule on
  the same game cancel out (no pick). Adding rules: bump BACKFILL_VERSION in
  `nba_totals_signals.py` and rerun `--backfill` so past games are rechecked. It writes `totalsLine` (refreshed from
  ESPN's pickcenter every run until tip-off, then frozen), `totalsFavors`,
  `totalsRules` and `totalsCheck`; `score_slate.py` grades them
  (`totalsCorrect`/`totalsReturn`, $100 at -110). Regular season only. The
  pick sheet shows them as "NBA Totals". The season's games
  before NBA Totals went live (2026-10-20 to 11-02) were backfilled with
  `nba_totals_signals.py --backfill` on the archived DraftKings closing lines
  and are marked `totalsBackfill: true`; the pick sheet says how many.
- NBA Stats rule 18 (on trial) backs a home team vs. a better-record team when
  the player who scored 30+ in its last game is listed Out tonight; it's
  checked until tip-off and then frozen (the game's existing statsRules). NBA
  Stats looks teams up by the scores archive's name, so a slate's "LA Lakers"
  still finds "Los Angeles Lakers". Rule 19 (on trial) backs a road team on a
  back-to-back after a home loss to a worse-record team (games between equal
  records excluded, as in the backtest). Rules 20-29 (on trial) fade a team
  coming off a road upset win (`ROAD_UPSET` in `nba_stats_signals.py`; the
  win's spread comes from `data/raw/nba_lines.csv`). Rules 33-34 (on trial)
  back a team after a 30+ point win (33 now home vs. a stronger team, 34 a
  road win where it wasn't a 7+ favorite); 30-32 were tried and removed.
  Rules 35-40 (on trial) play a team after a 20+ point loss (`BLOWOUT_LOSS`;
  38 fades, the rest back), one family. Rules 41-43 (on trial) back the home
  team when both teams are on a back-to-back (`BOTH_B2B`; they need tonight's
  spread, passed in as `home_spread`). `nba_stats_signals.py --backfill
  RULE ...` applies just those rules to this season's finished games (rules
  marked `"backfill": true`, a pick made only by backfill `statsBackfill:
  true`); a game already picked the other way is left alone. 38-39 were
  backfilled on 2026-11-03 (4 games).
  Rules 44-48 (on trial, one "revenge" family) play the team that lost the
  last regular-season meeting with tonight's opponent (this season or last,
  within 400 days; `lib/nba_revenge.py`, meetings from `data/raw/nba_lines.csv`,
  equal records excluded): 44 lost it by 10-19 as the favorite, now home with
  the worse record; 45 same margin as the favorite, worse record, 2+ straight
  losses to them; 46 favored then and now, worse record, 2+ straight; 47 lost by
  10-19 last season, worse record, only that meeting; 48 FADES a team that lost
  at home as the underdog and is now a home favorite. Revenge with both teams in
  good form, and adding turnover trends, were tested and didn't clear the bar.
  Rule 49 (on trial) fades a 7+ point underdog on a back-to-back whose last
  game used 8 or fewer players for 10+ minutes (`BoxCache.rotation`, from the
  box score's MIN; both teams 6+ games played). It came from a 2026-11-05
  search of player box-score facts (last game / last 3, both teams) where a
  game-level shuffle passed 36-91 combinations vs 79 real, so it's on trial;
  last-game team stats and 3/5-game stat trends were also searched and were
  no better than luck.
  Rule 50 (on trial) backs the favorite when 60%+ of spread bets are on a 7+
  point underdog but the line moved 1-4.5 points toward the favorite since
  the open (reverse line movement), from Action Network's public feed
  (`lib/action_network.py`: consensus line, opener, ticket %); 89-55 replayed
  on 2024-25 and 2025-26 (no openers in the 2023-24 feed). Moves of 5+ are
  left out: some are injury news, some a bad opener (a few have home/away
  swapped). Checked until
  tip-off, then frozen; no feed means it just doesn't fire. Public %, money %
  and plain line moves on their own tested at 49-54% (2023-24 to now).
  Rule 51 (on trial) backs a team with a losing record that won its last two
  games by 10+ each, with at least a day off (5+ games played): 101-45 rested,
  114-62 any rest (13-17 on a back-to-back, so those are left out); every
  season positive. It came from a 2026-11-11 search of schedule, travel,
  home-stand, vs-the-spread and streak facts (8,300 side and 6,600 total
  combinations) that was otherwise no better than luck (39 passes vs 32 by
  chance); the losing-record cut was chosen after looking, so treat the
  backtest as optimistic. Backfilled for 2026-27 (1 game). It can point the
  other way from rules 20-29 (a disagreement means no pick).
  Rule 52 (on trial, one "momentum" family with 51) backs a home team that
  beat the closing spread by 15+ in each of its last two games
  (`data/raw/nba_lines.csv`), with at least a day off: 58-30 rested, 68-40 any
  rest (10-10 on a back-to-back); 2022-23 was 5-8. Beating the spread twice
  running climbs steadily (5+ 53.6%, 10+ 56.3%, 15+ 58.5%; at home 63.0%), but
  on the road it's 54%. Found on 2026-11-11 from seven scenario families (270
  variants; this family passes by luck ~2% of the time). 2026-11-02 Pelicans
  @ Grizzlies had 51 on New Orleans and 52 on Memphis: no pick, as live.
  Rule 53 (on trial, one "tired-underdog" family with 49) backs a home
  favorite of 10+ (tonight's `statsSpread`) vs. a team at .300 or worse (8+
  games played) on the second night of a back-to-back: 76-38, unseen 23-14,
  every counted season positive; it climbs with the spread (7+ 63.6%, 12+
  74.7%), and the same bad teams with a day off covered 50% (194-193), so the
  back-to-back is the signal. Found on 2026-11-11 by drilling into a lean
  from the Knicks-Bucks game (which itself was NOT a back-to-back for
  Milwaukee and isn't a rule-53 game); no 2026-27 games qualified at backfill.
  Rule 54 (on trial, "momentum" family with 51-52) backs a home team that
  covered its last two games with a line (`data/raw/nba_lines.csv`, pushes
  skipped), in games 6-20 of its season, with at least a day off: 172-105
  rested, 202-126 any rest (30-21 on a back-to-back); flat 50% from game 21
  on and 46% on the road; 2024-now only 52-38 and 2020-21 was 24-28. Found
  on 2026-11-11 from a split-season search of 243,000 three-way side
  combinations (162 held in both halves vs 89 by chance); its own family
  passes by luck 0.3% of the time. Backfilled for 2026-27: 10-8
  (2026-11-02 Pelicans @ Grizzlies left with no pick: 51 was on New Orleans).
  Rule 55 (on trial) backs a road team in its first road game after 3+
  straight at home, 1,000+ miles from home (`lib/nba_arenas.py`, arena to
  arena), after losing its last game, with at least a day off: 97-50, unseen
  33-16, 2024-now 30-19. The weakest of 51-55: the same spot after a win is
  47.5% and it isn't steady as the miles go up; its family passes by luck
  about 1% of the time. Backfilled for 2026-27: 2 games.
  Rule 56 (on trial, one "hard-win" family with 2 and 9) fades a team on the
  second night of a back-to-back that won last night with a player logging
  40+ minutes (`BoxCache.max_minutes`, the box score's MIN; both teams 5+
  games): 120-73, unseen 41-21, 2024-now 38-22, no losing season. It needs
  all three parts: after a loss it's 102-103, with rest 51%; 38+ min is 57.5%
  and 42+ is 64.0%. From a 2026-11-11 split-season search of 206,000 side
  combinations with a player box-score fact (137 held vs 85 by chance); its
  family passes by luck 0.7% of the time. Rebounding facts (50+ team
  rebounds vs. a team on a back-to-back: 56.6%) and totals with player facts
  didn't clear the bar. Backfilled for 2026-27: 1 game (already a pick).
  Rules 57-61 (on trial) came from a 2026-11-11 two-condition search of 203
  facts (player box score, streaks, rest, travel, spread results; 22 pairs
  held at 58%+ in both halves of the seasons vs 8 by chance), each then
  checked for a steady dose-response and its own family shuffle:
  57 ("momentum" family) backs a team beating the closing spread by 6+ a game
  over its last five (4+ with a line) vs. an opponent with no double-digit
  rebounder in either of its last two games (`BoxCache.top_rebounds`), rested:
  144-79, unseen 38-22, 2024-now 65-35; vs. an opponent that had one in each
  it's 49.2%. 58 fades a team that won its last game by 1-5 when tonight's
  opponent scored 130+ in its last game: 119-68, unseen 30-18, 2024-now 58-22;
  climbs 115+ 54.8% / 120+ 58.0% / 125+ 60.8% / 135+ 70.2%. 59 fades a home
  team in its first game back from 4+ straight road games that's being
  outscored by 5+ a game, rested: 69-37, unseen 21-7 (road trip alone 50.1%;
  good teams 47.8%; smallest sample). 60 ("momentum") backs a team that won
  its last two by 10+ vs. an opponent whose last game went over its closing
  total by 20+ (`total_close_of`): 111-61, unseen 45-15; climbs with the size
  of the over; 2023-24 was 11-10. 61 ("tired-underdog" family with 49, 53)
  fades a team at .250 or worse (8+ games) that used 8 or fewer players for
  10+ minutes last game: 118-75, unseen 33-21; only just clears 61% (.300
  teams 59.5%). Backfilled for 2026-27: 57 2-1, 58 1-1, 59 1-1, 60 1-1, 61
  0-2 (several on games that already had a pick; four left alone because an
  existing pick was on the other side).
  Rules 62-64 (on trial) came from a 2026-11-11 search adding star-player
  (top scorer by points per game, 5+ games: missed / big night), pace,
  schedule-density and home/road-record facts; those new facts alone were
  weak (7 pairs vs 3.6 by chance). 62 ("momentum") backs a team that covered
  its last 3+ games with a line vs. an opponent whose top scorer scored 10+
  over his average last game, rested: 71-33 (83-42 any rest), unseen 38-11,
  2024-now 23-16; climbs 8+ 58.6% / 10+ 66.4% / 12+ 71.8%. 63 ("hard-win"
  with 2, 9, 56) fades a team on a back-to-back that won last night shooting
  45%+ from three on 25+ attempts (`BoxCache.threes`): 152-96, unseen 54-25,
  but 2024-now 39-33 and 2025-26 14-16; rested it's 48-51%, after a loss
  28-33. 64 backs a home team covering 60%+ this season (8+ games with a
  line) vs. a team .250 or worse on the road (3+ road games), rested:
  106-61, unseen 30-24 (just over 55%), 2024-now 44-15; it doesn't strengthen
  with a higher bar (65%+ ATS: 54.7%). An OT winner with a 30+ scorer
  (146-88) was left out: rule 2 already covers most of it and the rest is
  57.9%. Backfilled for 2026-27: 62 0-1, 63 0-2, 64 4-0 (one new pick; the
  rest on games that already had one).
  Rule 65 (on trial) backs a team in a near pick'em (tonight's spread within
  3.5) whose opponent has been giving 60+ more minutes a game to players 6'4"
  and under over its last five games (`small_guard_minutes`: per-player minutes
  from `BoxCache.minutes`, heights from `lib/nba_heights.py` /
  `data/raw/nba_heights.json`, ESPN athlete pages, new players looked up once;
  a game counts with 7+ known heights, 3+ such games): 114-66, unseen 54-32,
  2024-now 36-16; climbs 20+ 53.2% / 40+ 58.5% / 60+ 63.3%. From a 2026-11-12
  look at player size: minutes-weighted height edge alone tilts ATS 47.5% ->
  52.5% across fifths; weight predicts wins, not covers; a shorter (1+ in) or
  guard-heavy team on a back-to-back covers ~40-43% (watch list, under the
  bar); size x rest/travel/strength grids (1,478 side, 1,157 total
  combinations) were luck overall and size does nothing for totals.
  Rule 66 (on trial, "hard-win" family with 2, 9, 56, 63) backs a team that has
  missed the closing spread by 6+ a game over its last five (4+ with a line)
  when tonight's opponent's last game went to overtime, won or lost
  (`went_to_ot`: ESPN scoreboard period > 4, hand-entered data first): 84-45,
  unseen 31-18, 2024-now 23-12, every counted season positive; climbs with
  the slump (0+ 53.2%, 4+ 60.3%, 8+ 68.4%, 10+ 79.5%); its family passes by
  luck 0.1% of the time. From a 2026-11-13 search of what precedes an 8+ point
  cover (base rate 26.8%; single factors reach ~31%, pairs were at chance, 4
  vs 2.5). No 2026-27 game had both conditions at backfill.
  (Test results moved: docs/test_results.md, "NBA: what comes before a 10+ cover".)
  **Rule 72 / storyline "The star is back"** (2026-12-11, the user's call: "add the
  star back fade as a storyline and NBA Stats rule"; one check, `lib/nba_star_back.py`,
  feeds both, as lib/nfl_lucky_fav.py does for NFL): a team's top scorer (season points
  a game, 5+ games, seen in the team's last 25 games; the team has 5+ such players)
  missed its last game or more and plays tonight -> back the OTHER team when it lost
  its last game (both teams 8+ games, any rest). Rule 72 (on trial) backs that team;
  the storyline is about the star's team (story "back", record 153-240, so `against`,
  weight 1). Record 240-153 (61.1%) on 2018-19 and 2021-22 to 2025-26, unseen 73-44,
  2024-now 78-52, every season positive (2018-19 32-26 the low). "Plays tonight": the
  replay used who actually played; live it's ESPN's injury report until tip-off (not
  listed = plays; questionable / doubtful / day-to-day = nothing fires yet; Out = no),
  then frozen (rule: the game's existing statsRules; storyline: its old entry once the
  game isn't "pre"); a finished game uses the box score. A report that can't be read
  keeps an existing rule-72 pick. While he's listed questionable / doubtful /
  day-to-day the game's `statsWatch` gets an `ifPlays` row ({player, pts = his points a
  game, status, rule 72, missed, ifPlays}) and the card's Injury watch reads "if he
  plays: NBA Stats rule 72 would back X" (`injuryWatch` in site/index.html; the other
  rows are "if he sits"). Backfilled 2026-27 (`--backfill 72`,
  `nba_storylines.py --only=star_back`): 17 games; rule 72 11-4 (14 new picks, 11-30
  Hornets added to rule 44; 11-13 Hawks and 11-21 Bucks left alone, NBA Stats had the
  other side), the storyline's fade 12-5. Backfills rewrite a slate through
  store.write_doc (indent 2) and score_slate.py (scores become 119.0, new scoredAt):
  put the file back in its layout (`sync_ledger.render` for the one-game-per-line
  ones) and keep unchanged values as they were before committing.
  (Test results moved: docs/test_results.md, "NBA: opponents, stands and trips, travel, combinations, selling points".)
  Rule 67 (retired 2026-11-13, the day it was added, because 2022-23 was a
  losing season; code kept, in `RETIRED`; "jet lag homecoming") faded an Eastern home team in its
  first game back from a road game on the Pacific coast, 3 time zones west
  (`time_zone` in `lib/nba_arenas.py`; both teams 8+ games, any rest): 38-18,
  unseen 12-3, 2024-now 16-7, but 2022-23 was 4-7 and it's a small sample.
  Flying home east climbs with the zones crossed (0: 47.7%, 1: 47.1%, 2:
  56.9%, 3: 66.7% after 3+ game trips) and flying home west is 49.7%. From a
  2026-11-13 test of 49 "storyline" situations (4 at p<0.05 vs ~2.5 by
  chance). No 2026-27 game had qualified, so no picks to remove.
  NBA Totals rules 23-24 (on trial, OVER; 2026-11-12): no single factor of 128
  moved totals 5+ points in both halves and all-pairs searches were at chance,
  but two pairs had steady patterns of their own. 23: the home team's last
  game went over its closing total by 10+ and the road team allowed 130+ in
  its last game (141-85, unseen 27-17, 2024-now 60-38; 125+ 58.5%, 135+ 59.1%;
  the mirror, road over / home allowed, is 51.6%). 24: late season (home team
  66+ games played) and both teams lost their last game (205-130, unseen
  64-50, 2024-now 75-45; climbs 50+ 55.9% / 60+ 58.7% / 74+ 63.4%, nothing
  before game 50; fires from about March). Backfilled 2026-27: 23 on 3 games.
  NBA Totals rule 25 (on trial, 2026-12-06, the user's call: "add it" -- below
  the 61% bar, the only such rule): a Poisson model of this season's scoring
  (`poisson_total` in nba_totals_signals.py: multiplicative attack/defense
  ratings from the season's finished games in master_nba_scores.csv, each team
  shrunk 5 games toward the league, home edge from home/road scoring, both teams
  8+ games) puts the game 6+ points off the OPENING total (pickcenter
  `total.over.open`, `pickcenter_lines(..., with_open=True)`); bet its side
  (the rule entry carries `side`). Backtest 2023-24 to 2025-26 (ESPN core-odds
  openers): 358-286 at the open (55.6%), 54-57% every season, the line moved
  the model's way 69% of the time -- but 50% at the close, so it's graded at
  the line when it first shows: `totalsLock` {line, open, at} (repo-owned)
  keeps totalsLine there while the rule fires. Backfilled 2026-27 (BACKFILL_VERSION
  12): rule 25 alone at the archived DraftKings opener, 15-12; a game with
  another rule keeps that rule's closing line (11-09 Pelicans @ Warriors, 23+25).
  The backfill would also have added two rule-22 picks to live no-pick games
  (11-18, 11-23); those were put back. Same study (scratchpad, 2026-12-06): a
  Poisson model loses to the closing line in every sport (54,000 games); vs the
  opener it also moved NFL spreads and CFB totals its way (CFB model-under 9+
  below the open 52-16, small, side chosen after looking: not added); weather,
  injuries and lineups priced (NFL wind 10+ unders 54.9%, MLB 91F+ overs 58%,
  NBA star-back fade 53%).
  NBA Totals rule 22 (on trial) bets the UNDER in a near pick'em (spread 2 or
  less) when the total is 3+ above the two teams' season scoring averages
  (`inflated_total` in `nba_totals_signals.py`: (home PF + away PA)/2 + (away
  PF + home PA)/2, both 5+ games) and a team's last five went over their
  closing totals by 6+ a game: 108-66, unseen 46-32, 2024-now 18-11. Tighter
  spreads and bigger gaps do better (spread 3-/5+ 61.0%, 4.5- 54%). From a
  2026-11-11 split-season totals search (5,240 combinations, about chance
  overall); its family passes by luck under 0.1% of the time. No 2026-27 games yet.
  Shuffle checks must permute only games that have a result (2% of games
  are pushes or have no line): an early version of the 2026-11-11 checks
  shuffled the blanks in too, which overstated chance for side searches; the
  figures for 51-55 and Totals 22 above are from the corrected check.
  `scripts/archive_market.py` (each scoring and game-time run) saves Action
  Network's NBA board for today and tomorrow to `data/raw/market/nba/<date>.json`
  (consensus line, opener, bet/money splits, and `rlmFavorite`, the team rule
  50's test backs). The Basketball Routine can't reach Action Network (the
  scheduled-task network blocks it, and its robots.txt bars WebFetch) but can
  read raw.githubusercontent.com, so its Market category reads this file.
  **Market timeline** (2026-12-06, the user's ask): that file keeps only the
  latest look (git kept about one version a day), so the path a line took was
  lost. `scripts/archive_market_timeline.py` (scoring run: NBA, NFL, CFB,
  NCAAB; game-time run: NBA every 15 minutes) adds a snapshot to
  `data/raw/market/timeline/<sport>/<ET game date>.json` for each game not yet
  started whenever its market changed: every book in Action Network's feed
  (`BOOKS` in lib/action_network.py: 15 consensus, 30 opener, DraftKings,
  FanDuel, BetMGM, BetRivers, Caesars; `market_state`: "sp.<book>" [home spread,
  odds, odds], "to.<book>" [total, over, under], "ml.<book>" [home, away],
  "pub.sp/to/ml" [% bets, % money] on home / the over), each snapshot only the
  fields that changed (fold in time order; values are absolute, so two runs
  writing at once merge cleanly). The last snapshot before the start is the
  close. Football feeds return the whole week for any date (games de-duplicated
  by id). Some books' lines in the feed are junk (BetMGM's NBA lines on
  2026-12-06 were alternate lines, -18.5 at +310, total 11.5): saved as given,
  screen anything far from the consensus when analyzing. Purpose: test early vs
  late moves, steam, money vs bets and the best book's number once a couple of
  months are saved (the 2026-12-06 tests: ESPN's 2023-24 multi-book lines
  showed the best book's number 1+ point off the median winning 54-57% vs ~50%
  at the median; per-model closing-line value this season was about 0).
  Monthly report (the user's ask): `scripts/market_timeline_report.py [--month
  YYYY-MM] [--out PATH]` grades the saved timeline (finals from
  data/raw/schedule/<sport>.json) on early/late moves, steam, money vs bets,
  fading 70%+ public, reverse line moves, line shopping and the same for
  totals, all saved and the month; a monthly scheduled task ("Diamond Ledger
  -- market timeline report", the 1st of each month) runs it, commits
  `data/reports/market/<YYYY-MM>.md` and sends the user a plain-words summary.
  (Test results moved: docs/test_results.md, "NBA: news-speed log (stopped; scripts/news_speed.py unused)".)
  NBA Stats rules that read tonight's spread use `statsSpread`: ESPN
  pickcenter's (DraftKings) line, refreshed until tip-off and then kept,
  because a slate's line can be stale (2026-11-05 Heat @ Warriors: slate
  -7.5, market -3.5). The whole live line (spread, its odds, moneylines) is
  kept as `statsLine`, and NBA Stats picks are graded at it everywhere
  (`lib/picks.stats_view`: score_slate.py, the dashboard, pick log, rule
  records); every other model is still graded at the slate's line. Games
  from before 2026-11-05 have no statsLine and stay graded at the slate's.
  Overlapping slices of one situation (NBA Stats 2+9+56+63+66+74, 20-29, 35-40, 41-43, 44-48, 49+53+61, 51-52+54+57+60+62; NBA Totals 4-8,
  9-15, 17-19, 20-21) are one "family": several firing
  on a game don't make it "stacked" (`families()` in the rules files, `famCount`
  in `site/index.html`).
- **Refresh button** (pick sheet's top bar): re-fetches `data.json` in place (pending picks kept). **Update all** (2026-12-30) beside it opens a `refresh` issue, then follows the scoring run and the Pages build on GitHub's public API and loads the new data itself (`updCheck`); `.github/workflows/refresh-intake.yml` (owner's issues only) starts `diamond-ledger.yml` and closes it, and `pages.yml` rebuilds when it finishes. It used to start `nba-gametime.yml` too; the two then collided pushing today's NBA slate and the scoring run failed (2026-11-12), so now both workflows' push steps retry a conflicted rebase with `-X theirs` (this run's lines win) and push only if the touched JSON still parses. Since 2026-11-14 the data JSON files merge field by field instead (`scripts/json_merge.py`, a git merge driver: `.gitattributes` `data/**/*.json merge=jsonmerge`, enabled by `git config merge.jsonmerge.driver ...` in the scoring, game-time, pick-intake and data-intake push steps): a field only one side changed keeps that change, a field both changed takes the run's value, games/entries are matched by identity, and each file keeps its layout. A line merge had let a scoring run's push undo a same-hour hand fix to two MLB slates (a whole game sits on one line); `-X theirs` now only applies to non-JSON files. Run the same `git config` in a local clone before rebasing data changes. A static page can't start a workflow without a token, hence the issue, as for picks and hand-entered data.
- `.github/workflows/nba-gametime.yml` re-runs only `nba_stats_signals.py` and
  `nba_totals_signals.py` every 15 minutes, 4 PM-midnight ET, so injury-based
  rules (NBA Stats 18, NBA Totals 3) and totals lines are checked near
  tip-off; it commits `data/nba/` and pages.yml rebuilds after it. When a
  pick would fire if a listed-but-not-Out player sits (questionable,
  doubtful, day-to-day), the scripts write `statsWatch` / `totalsWatch` and
  the card shows an "Injury watch" until the game is final.
- Game cards (2026-11-14 redesign, the user approved screenshots first):
  `matchupHeader` (team rows with a colored badge, Away/Home, spread chip and
  moneyline, a time/Final pill; final scores replace the lines and the loser is
  dimmed), a two-team color stripe on top (`--ca`/`--ch`), `leanMeter` (since
  2026-11-15 the same win-% blend as the mix donut, `mixData`: each team's
  blended %, soccer's draw in gray), accented model
  badges (`.badge` left border in the model's color; sat-out dashed). Team
  colors/abbreviations: `TEAM_COLORS`/`TEAM_ABBR` (NBA, NFL), `TEAM_COLORS2`
  second colors used when a color is near-black or the two teams look alike
  (`gameColors`); other teams get a hashed color and initials.
  Model + storyline mix donut (2026-11-15, `modelPie`/`pieRow` in
  site/index.html, the user approved screenshots): a slice per model with a
  pick (sat-out ones included, marked *) and per storyline (STY, sized by its
  tally weight); each slice is split by the model's season win % in that
  sport (`modelRec`; no record = 50%) or the storyline's leanPct -- that
  share in the pick's team color, the rest lighter to the other side (soccer:
  split between the other two results). The middle is the weighted blend.
  The lean meter shows the same blend (`mixData` feeds both). Display only:
  records and the veto are unchanged.
  Trend charts (2026-11-14): "ATS trend" and "Totals trend" on NBA/NFL/CFB/
  NCAAB cards (`trendChart` in site/index.html; data `atsTrend`/`ouTrend`
  from `ats_trends` in build_site.py): each team's running cover margin, and
  running points over/under the closing total, over its last 14 (basketball)
  or 7 (football) graded games on the sport's slates; college slates don't
  hold every game, so CFB/NCAAB teams are filled from `data/raw/<sport>_lines.csv`
  (`_fill_from_lines`; full-name match, ambiguous names like Miami/Michigan stay slate-only). Closing totals come from `data/raw/<sport>_lines.csv`
  (`closing_total`, date +/- a day, teams by name), else the slate's own total;
  `archive_lines.py` now also archives CFB (seeded with 2026's 434 games).
  By quarter (2026-11-18): each trend game also carries its periods (row[5],
  `quarters` in build_site.py from `data/raw/linescores/<sport>.json`, saved by
  `scripts/archive_linescores.py` each scoring run): the team's margin per
  quarter (NCAAB halves) on the ATS chart, both teams' points per period on the
  totals chart. On the chart itself each game's step is split into its
  quarters (NCAAB: halves; the user asked for the quarter trend inside the game
  trend, not separate charts): small dots after each quarter, at the running
  total plus the quarter's margin and a quarter of the spread (totals: points
  minus a quarter of the total), so the last step lands on the game's big dot
  (overtime folded into it); games without quarter scores go straight. Each game
  dot is labelled with the opponent (`@` = away; `oppLabels` nudges a label out
  a row when it would overlap another; the higher line's labels go above) and
  the opponent's record going into the game (row[6], `record_at` in
  build_site.py from `data/raw/records/<sport>.json`, which
  `archive_linescores.py` saves from the same scoreboards: ESPN's record on a
  finished game is the one after it, so the result is taken back off; college
  dates come from the lines files too). Hovers show it as well. The label's color
  is the opponent's win % going in, not the team color (the user's call):
  blue winning, red losing, deeper further from .500 (full at .750/.250),
  gray at .500 or 0-0 (`recColor`, `--recw`/`--recl`/`--recn`, with a key). Then a
  table of each team's average per period (`quarterTable`). The game dots'
  hovers list the quarters. Books' covers stay full-game.
  ATS bars (2026-11-19, the user's call, from a Basketball-Reference "Game
  Results" screenshot): the ATS trend is no longer a line -- `atsBars` draws
  one panel per team, a bar per game for how much it beat (green, up) or
  missed (red, down) the closing spread, oldest to newest, on a labelled scale,
  then tonight's game as a gray dashed bar (its opponent's record is colored
  too since 2026-12-30: `atsNow`, `tonight_records` in build_site.py); under each bar the opponent (@ =
  away; phone puts @/vs on its own line) and its record going in, colored by
  it (`recShade`). Hovers give the spread and the quarters; `quarterTable`
  (bars=true) keeps the per-quarter averages. The totals trend is still the
  running line with quarter steps.
  Bars sit on a calendar, one slot per day (the user asked for the spacing,
  as on that page): a back-to-back is the next slot, every day not played is
  an empty slot with a dash on the zero line (no cap: an NFL bye is a wide gap); each bar's
  label starts with its rest (orange "B2B" or "Nd off"; tonight's from the
  slate date), and a label that would overlap drops a level with a thin
  connector. An "ATS | Win margin" switch (top right; phone, above) flips every
  card's bars between the cover margin and the final score margin (r[2] -
  r[3]): `atsBars` draws both via `abBuild(..., WIN)` and `html.abwin` picks
  one, remembered in localStorage `dl-abmode`.
  MLB and soccer have the bars too (2026-11-19, the user's call: "all
  sports"; `TREND_GAMES` mlb 14, soccer 7, `NO_LINE_OK`): MLB's ATS is the run
  line where the slate has one (about half its games; the rest show "no line",
  and Win margin covers every game), soccer is Win margin only (no spread; W-D-L
  record). Each row carries row[7], the final margin, for games with no line.
  Soccer uses only our slates' matches: ESPN's combined soccer archive mixes
  women's/youth sides under the same club names with no league column, so
  `_fill_from_scores` is kept but unused. MLB records come from the same
  archive script (`archive_linescores.py`, records only: NO_LINESCORES); in the
  postseason ESPN shows the final regular-season record, kept as is.
  MLB abbreviations: `MLB_ABBR` in site/index.html. Bar numbers are left off
  where bars are packed (MLB's daily games on a phone); the hover has them.
  Overtime marks (2026-12-21, the user's ask: "like the win margin ATS ... I want to know if a game was
  overtime or not"): atsTrend / ouTrend rows carry row[8], the extra periods (`overtime_periods` in
  build_site.py, `REG_PERIODS`: 0 = regulation, 1+ = overtimes, MLB extra innings, None = not known; from the
  row's saved periods, else data/raw/schedule/<sport>.json by date and teams; soccer has none). The bars (ATS
  and Win margin) print a purple "OT" / "2OT" (MLB "11i") on the zero line, on the side away from the bar
  (`otTag` / `.otg`, `--ot`), the hover says "went to overtime", each team's header adds "N in overtime", the
  note has a key, and the totals trend adds it to the game's opponent label.
  Guards, wings or bigs (2026-12-23, the user's ask: "add to the trend line what the major players were ... Houston a
  lot is on centers and forwards, Memphis guards and small forwards ... see matches of big teams vs guard teams", then
  "for the win margin ATS trend I want to see that data with the games they played", then "for the upcoming match show
  where the team will likely get its points, accounting for players out or in"; NBA and NCAAB): under each ATS / Win
  margin bar a stacked column (height = the points scored, one 0-based scale for both teams, the total printed on
  each; the user's ask the same day, they were all one height at first) splits that game's points into guards (PG + SG), wings (SF) and bigs (PF + C, positions
  from `lib/nba_dvp.derive_positions`), an outlined column on tonight's slot is the projection, and the last word under
  each opponent is its type (guard / wing / big / bal.; bold = tonight's opponent's type). Under the bars "Who carries
  the scoring" (`mixBox` in site/index.html): each team's type, this game's likely split and scorers with who is out /
  back (and what happened once final), the season's split against the league, and each team's W-L and ATS against each
  type. Data: `lib/pos_mix.py` -> pdCandles rows' row[15] ([[g, w, b points], top 3 scorers]), `mx` on each team
  (`s` shares, `t` type, `tn` tonight) and `_mx` (league shares, every team's type). Type (`kind`) = of the groups 6+ points of
  share above the league's, the one scoring the most points, else balanced (2026-12-24, the user's call on the Spurs without
  Wembanyama, 61% guards / 34% wings: "I'd call it guard over wing"; it was the group furthest above the league); `_mx.t` is the
  usual style, season to date. Past games' opponents go by who played that night (`night` in pos_mix.py, r[15][2], `mxThen`;
  2026-12-24, the user's ask): each player's minutes that night x his season points a minute, so a hot night doesn't change
  it; the "Record vs" table uses the same. About 23% of past NBA games differ from the usual style. Next games keep the usual
  one. Tonight's opponent goes by who is expected to play (`tn.t`, NBA only;
  `mxNow` in site/index.html; the user's ask: "if Wemby sits they are not a big team"), in brackets,
  "[guard]", when that isn't its usual style (the user's ask). 11-20 to 12-22, 423 team-games: it matched the type of what happened 291 times, the season's 278; where they
  differed 43 vs 30.
  Projection (`project`): minutes (half season average, half last 5) x chance of playing (listed out 0, questionable /
  day-to-day half), filled up to a full game, x points a minute. This season's NBA games since 11-20 with the injury
  report saved before tip (424 team-games): 6.4 points of share off a group vs 7.3 for the season split (6.9 vs 8.8
  when absences move it 5+); team points no better than the season average; NCAAB (no injury report) 7.8 vs 7.8. A
  list of the last 3 games' scorers under the bars was tried and taken off the same day (the user's call).
  (Test results moved: docs/test_results.md, "NBA: big vs guard vs wing teams".)
  Next 3 games (2026-11-19, the user's ask): after tonight's gray bar, each
  team's next 3 games sit on the same calendar as dashed empty outlines (white
  dashes at home) with rest, opponent and its record (`atsNext`, `next_games`
  in build_site.py; soccer without records, ESPN's are per competition). From
  `scripts/archive_schedule.py` (each scoring run): `data/raw/schedule/<sport>.json`,
  every game back to the season's start (past dates saved once, so a past slate
  shows the games that followed it) and ahead (looked at again every 4 hours);
  NBA/NFL/MLB a month per request, college a day at a time, soccer per league
  (`SOCCER_LEAGUES`; a club in an unlisted competition shows fewer). Edge labels
  are kept inside the chart (`lx`).
  Point-differential candles (2026-11-21, the user's ask from a stock chart of
  daily candles with each week as a hollow candle): `pdCandles` in site/index.html
  (`cdBuild`), after the ATS bars on every trend card. Each team's running point
  differential this season (from `H2H_START`) as one candle per game on a calendar
  (open = the running total before it, close = after; the wick is the high and low
  through its quarters, halves or innings, saved in the schedule rows; soccer's
  scoreboards have no periods, so no wick), each
  Mon-Sun week (NFL/CFB: month) a hollow candle around its games, tonight a dashed
  outline. A "Point diff | ATS" switch (`dl-cdmode`, `html.cdats`) shows the running
  cover margin instead (margin + closing spread from `data/raw/<sport>_lines.csv`;
  no line = a flat gray candle; no switch where no line is saved, MLB and soccer).
  Soccer (2026-11-23, the user's ask: soccer has no spread) gets "Goal diff |
  Moneyline" instead: the running profit from $100 on the team to win each match
  at its closing 3-way moneyline (a win pays the price, a draw or loss costs
  $100; no line saved = flat gray), from `scripts/archive_soccer_odds.py`
  (scoring run, after archive_schedule.py): each finished match in the soccer
  schedule's ESPN summary (`soccer/all/summary?event=`, pickcenter's DraftKings
  home/away/draw) into `data/raw/soccer_odds.json` ({event id: [home, away,
  draw] or null}), at most 400 new matches a run; row[7] of soccer's
  `pdCandles` rows.
  A 1M | 2M | 3M | Season range (2026-11-21, the user's ask; `CD_RANGES`,
  `dl-cdrange`, every card at once: `cdInner` redraws each `.cdwrap`) shows only
  the last 30/61/91 days, the running total still counted from the season's start
  (the header adds the change "in this range" when games were cut).
  Data: `pd_candles` in build_site.py from `data/raw/schedule/<sport>.json`, the
  whole current season (`CANDLE_DAYS` None; a number would keep only that many
  days as rows, the earlier games summed into `c0`/`a0`). For it,
  archive_schedule.py saves each finished game's points per period (row[7] away,
  row[8] home; MLB pads the home team's unplayed 9th with 0) and reads every
  scoreboard at limit=1000 and 300 and merges them: ESPN's CFB board gave 25
  games at 1000 (52 at 300), so the CFB schedule had missed most Saturday games
  until 2026-11-21.
  **Running lines replace the candles** (2026-11-29, the user's ask): the same
  `pdCandles` rows drawn by `lnBuild`/`lnChart` in site/index.html (`cdBuild` is
  kept but unused): one chart with both teams (away line dashed), spaced by game
  (G1, G2...; the user found the calendar spacing squeezed each game's quarters
  into a vertical jump), each game's step split into its periods (NCAAB halves,
  MLB innings in thirds, OT folded into the last) with small dots, a big dot per
  game, and a per-period average table under it. Point diff | ATS switch (soccer
  Goal diff | Moneyline), Point diff by default (`dl-cdmode`); the 1M/2M/3M/Season
  range still applies. Tap a game (`.lnhit`) for both teams' game N in a panel
  (`.lndet`): opponent, score, spread and cover, quarters, net yards/turnovers.
  Football adds a second chart with a Net yards | Turnovers switch (`fbLines`,
  `dl-fbmode`, `html.fbto`): running net yards and turnover margin by quarter,
  per-quarter tables, a chip per game (opponent by school name, `oppShort`) and a
  note on records when winning / losing the turnover battle. Data: row[7] the
  soccer moneyline (None elsewhere), row[8] `_yards_turnovers` in build_site.py
  ([net yds, [Q1..Q4], TO margin, [Q1..Q4]]) from `scripts/archive_team_box.py`
  (scoring run; `data/raw/team_box/<sport>.json` for nfl/cfb: box-score totals,
  play-by-play quarter splits scaled to them; 2026 backfilled 168 NFL / 877 CFB).
  Basketball (2026-11-29, the user's ask) gets the same second chart as Net
  rebounds | Turnovers (NBA quarters, NCAAB halves; `totalRebounds`/
  `totalTurnovers` with the play-by-play's rebound and turnover plays; NCAAB only
  games of teams that have been on our slates, `slate_teams`; backfilled 283 NBA /
  917 NCAAB). Opponents' records going in (row[9], from the schedule rows) ring
  each game dot on the Point diff / ATS line in `recShade` colors (blue winning,
  red losing, deeper further from .500), printed over the dot when the slots are
  wide enough (football; NBA too crowded) and in the tap panel.
  MLB and soccer (2026-11-29, the user's ask) get the second chart too
  (`fbLines`, per-sport labels in `X2`): MLB Net hits | Errors (error margin =
  opponent's errors - own; innings in thirds; ESPN tags a play with the team in
  the field; error plays are matched to the box score's errors either way round,
  else put in the last third; 2,470 games backfilled), soccer Net shots on target
  | Net corners (box score only, no halves; 1,614 matches of slate clubs). Soccer
  records are W-D-L (`recShade(rec, soc)`). A season of 40+ games (MLB) draws
  compact: small dots, no quarter dots or rings, labels every 25 games; chips show
  the last 15. A 1M/2M/3M range scales to its own games (`o.cut`).
  Football success rate (2026-12-02, the user's ask): the second chart's toggle
  adds Off. success | Def. success on NFL/CFB cards (`srBuild`/`srChips` in
  fbLines; `fbMode`, html.fbso/fbsd, `.m-fso`/`.m-fsd`; a card with no data keeps
  Net yards showing, `.nosr`): each game's success rate (40% of the yards needed
  on 1st down, 60% on 2nd, all on 3rd/4th; kneels, spikes, two-point tries,
  penalties out) as a dot, the league average as a dashed line (`o.ref` in
  lnChart), per-game chips, tap for both offenses and the season rate. Data:
  archive_team_box.py's football rows carry a 5th item [plays, successful]
  (older games re-fetched once; NFL 2026 backfilled 179, CFB fills in 300 a run),
  pd_candles row[10] = [plays, successful, opponent's plays, its successful]
  (`_succ_counts`), and `succ` in slate payloads (`success_rates`: league %, each
  team's season offense/defense % and ranks, last game; in SLATE_KEYS). NFL
  2023-25: a game at 50%+ won 63%, 55%+ 75%; season-to-date success rate picked
  winners (best fifth of the matchup 69%) but went 50.2% ATS.
  Basketball offensive / defensive rating (2026-12-02, the user's ask: "same for
  NBA and college"): the same toggle on NBA/NCAAB cards reads Off. rating | Def.
  rating (`BB` in fbLines): points scored / allowed per 100 possessions each game,
  the season average dashed. Possessions = FGA - offensive rebounds + turnovers +
  0.44 x FTA, the game's = the two teams' average (`_succ_counts`: [poss, points,
  poss, points allowed]); archive_team_box.py's basketball rows carry a 5th item
  [FGA, FTA, OREB, TOV, points] (NBA 311 / NCAAB 1,035 backfilled; NCAAB only
  games of slate teams, so its average is over those games). `success_rates` /
  `succ` cover nba/ncaab too. `archive_team_box.py nba ncaab` limits a run to
  those sports (backfills). CFB success rate backfilled 891 games.
  Net rating (2026-12-02, the user's ask: offense above average and defense
  below average both count plus): a 5th basketball button (`SN_`/`snChips`,
  `.m-fsn`, html.fbsn; cards without it keep Net rebounds, `.nosn`): each game's
  offensive minus defensive rating, 0 line, season figure by the team's name.
  Football has it too as Net success (offense success rate minus the rate its
  defense allowed). A 6th button, Net total / Net success total (`.m-fsc`,
  html.fbsc; `cum` on each SN_ team), draws the running sum of those per-game
  numbers (the user's ask). On phones the toggle wraps to rows of three
  (`.fbtog` flex-wrap).
  By quarter (2026-12-02, the user's ask): pd_candles row[11] (`_succ_quarters`):
  football [plays, successful, opponent's plays, its successful] per quarter
  (archive_team_box.py's 5th item now [plays, successful, [by quarter], [by
  quarter]]); basketball [possessions, points, points allowed] per period
  (6th item: the play-by-play's raw possessions per period, scaled to the
  box-score total; points from the schedule's period scores, OT folded into the
  last). Every efficiency chart gets a by-quarter (NCAAB by-half) table
  (`qTable`: summed counts, colored vs the average / 0, defense lower = better),
  the tap panel lists the game's quarters (`qLine`), and the running-total chart
  steps through each quarter (contributions sum to the game's net). Backfilled
  2026: NFL 179, CFB 891, NBA 311, NCAAB 1,035.
  (Test results moved: docs/test_results.md, "NBA and NFL: efficiency ratings vs totals".)
  **One chart, one selector** (2026-12-09, the user's ask: don't keep point diff
  / ATS apart from the other stats, all sports): `cdInner` makes every running-line
  chart a panel (`.trp`) -- Point diff, ATS (MLB Run line, soccer Moneyline; only
  where a line is saved), then `fbLines`' panels (it now returns
  [{k, label, html}]: yds, to, so, sd, sn, sc) -- with one row of buttons
  (`.trtog`) plus the 1M/2M/3M/Season range above it. The choice applies to every
  card (`trApply`, localStorage `dl-trmode`, seeded from the old `dl-cdmode`); a
  card without that stat shows Point diff. The html.cdats / fbto / fbso... classes
  and `fbMode` are gone. The ATS bars and totals trend stay separate charts.
  Net passing | Net rushing (NFL/CFB) and Net free throws | Net 3s (NBA/NCAAB)
  (2026-12-10, the user's ask): four more running-line panels in that selector
  (keys py/ry, ft/tp), after Turnovers, by quarter (NCAAB halves) with chips and
  "won / lost that count" records like the turnover panel. pd_candles row[12]
  (`_split_stats` in build_site.py, shaped like row[8]: [net A, [by period], net
  B, [by period]]) from archive_team_box.py's new items: football 6th [net
  passing yards, rushing yards, [passing by quarter], [rushing by quarter]] (ESPN
  box `netPassingYards`/`rushingYards`; a sack is passing in the NFL, rushing in
  college, as ESPN's box scores count it; quarter yards moved evenly to add up to
  the box score), basketball 7th [FTM, FTA, 3PM, 3PA, [FTM by period], [3PM by
  period]] (scoring plays; NCAAB's free-throw plays are "MadeFreeThrow", which
  the possessions-by-period count had missed -- fixed the same day, so NCAAB
  ratings by half changed slightly). 2026 backfilled: NFL 193, CFB 901, NBA 342,
  NCAAB 1,356.
  Offense and defense of each (2026-12-10, the user's follow-up): Pass off. /
  Pass def. after Net passing, Rush off. / Rush def. after Net rushing, FT made /
  FT allowed after Net free throws, 3s made / 3s allowed after Net 3s -- all in
  the same button row (keys po/pd2, ro/rd, fo/fd, to3/td3; `odPanel` in fbLines):
  each game's number as a dot, the league's average a team-game dashed, by-quarter
  table with a League row (lnChart's table `ref` may be one number per column, a
  row's 4th item overrides its name), chips green/red vs the league. row[12]
  items 4-5: [A, A allowed, B, B allowed] and the same by period; league averages
  in `pdCandles[sport]._lg` ({n, a, b, aq, bq}, this season before the slate; NCAAB
  and CFB over saved games only). The button rows fill left to right (`.cdctl
  .trtog`).
  **Net points by source** (2026-12-11, the user's ask: each team's net points a
  game colored by turnovers, free throws and 3s, "some kind of model"; the user
  chose replace + four factors + basketball only): NBA and NCAAB cards now show the
  ATS / Win margin bars and then this chart (`ffWrap`/`ffInner` in site/index.html)
  in place of the running-line panels and the totals trend (`atsTrend`; their code
  stays and other sports keep them; Headlines are unchanged). One panel per team, a
  stacked bar per game (parts that helped up from zero, hurt down; dot = final
  margin), tap for the game's split (`.lnhit`/`.lndet`), the 1M/2M/3M/Season range
  (`.ffwrap` redrawn by the `.cdrng` handler), and an "Average a game" table for
  the two teams. Colors `--ff3/--ff2/--fft/--ffto/--ffor` (validated light and
  dark), Other a dashed outline. Data: pd_candles row[13] (`_four_factors` in
  build_site.py): [3s, 2s, FT, TO, OREB, other] adding up exactly to the margin,
  then [3PM, opp, FTM, opp, TOV, opp, OREB, opp]. Model: scoring attempts S = FGA +
  0.44 FTA, points per attempt e = PTS / S; margin = (S_A - S_B) x avg e + (e_A -
  e_B) x avg S; the first part splits by S = possessions - TOV + OREB into
  turnovers (opp TOV - TOV), offensive rebounds and the leftover possession count
  (other), each x avg e; the second into 3 x 3PM / S, 2 x 2PM / S, FTM / S (each
  team's minus the other's) x avg S. Other averages ~2.8 NBA / 1.7 NCAAB points.
  A team heavy on 3s shows big + on 3s and - on 2s (real: its points came from 3s).
  NCAAB covers only games of teams that have been on our slates (team_box).
  Assists (2026-12-11, the user's ask; they chose the split): the 3s and 2s parts
  are each split into assisted (solid) and unassisted (lighter, `color-mix` with
  the surface) baskets, so row[13] is now 8 parts [3s ast, 3s unast, 2s ast, 2s
  unast, FT, TO, OREB, other] (still adding up exactly to the margin) and 14 counts
  [3PM, opp, FTM, opp, TOV, opp, OREB, opp, AST, opp, assisted 3PM, opp, assisted
  2PM, opp]; the tap panel and the averages table add net assists (inside the 3s
  and 2s, not a separate part). archive_team_box.py's basketball rows carry an 8th
  item [assists (box), assisted 3PM, assisted 2PM]: scoring plays worth 2 or 3
  whose text has "assist" (matches the box-score assists exactly on checked
  games). Backfilled 2026: NBA 342, NCAAB 1,475.
  Colors (2026-12-11, the user's ask: "better colors ... easy to digest", then "red
  3s, pink 2s"): one hue per shot type, solid = off a pass (assisted), striped in the
  same hue = on their own (SVG `<pattern>` per panel, `pid`/`FFP`; swatches a CSS
  stripe, `ffSw(c, striped)`); the legend groups them ("3-pointers: off a pass / on
  their own"). Tokens (validated light and dark with the dataviz validator, all
  checks pass): 3s red `#d93a3b`, 2s pink `#f28cc0` light / `#e070b0` dark, free
  throws blue, turnovers gold, offensive rebounds teal.
  **Last game raw** (2026-12-11, the user's ask): a "By source | Last game raw"
  switch on the net points chart (`ffMode`, localStorage `dl-ffmode`, every card;
  `.ffmd`). Raw = each team's last game (`ffRaw`): its points as one stacked column
  (3s / 2s off a pass and on their own, free throws; "12 × 3 = 36" labels), the two
  teams side by side, with won/lost and the score, the opponent, home or away and
  the date; then a table of the counts (points, 3PM, 2PM, FTM, assists, turnovers,
  offensive rebounds, each with the opponent's that night). 2PM = (points - FTM -
  3 x 3PM) / 2 from row[13]'s counts.
  "Last 5 raw" (the user's ask the same day; `dl-ffmode` 'raw5', `ffRaw(..., 5)`):
  the same view averaged a game over each team's last five, with its record and
  home / away count in them, each game listed (date, W/L and score, @/vs opponent,
  home or away; `.ffgl`), and the table's numbers a game.
  "Last game vs 5" (the user's ask the same day: "the last 5 raw and last game raw side
  by side"; `dl-ffmode` 'cmp', `ffCmp`): each team two stacked columns, its last game and
  its last-5 average (that game included), baskets made printed in each part; a table of
  last / last 5 / ± (green better, red worse; adds unassisted points = 3s and 2s on their
  own, and points allowed). Same day's test (scratchpad l5/): a team whose last game beat
  its last-5 average in unassisted points (NBA/NCAAB this season) or 3PM (NBA 2018-19 and
  2021-22 to now, 14,282 team-games) did nothing ATS next game, home or away, vs a .500+
  or worse team (49-53%); NBA 3PM 5+ above went 505-444 (53.2%, p~0.05, one of many cuts,
  2026-27 13-14): context, nothing added.
  (Test results moved: docs/test_results.md, "NBA: scouting reports and last-game patterns (scripts/nba_scout.py)".)
  The same day (the user's call, "take it off the cards"), the running-line chart
  (Point diff / ATS / Net rebounds / ... / Net total buttons, `pdCandles`) came off
  NBA and NCAAB cards: they show ATS bars, the net points chart and the totals
  trend. Its code and data stay; other sports keep it.
  Later the same day (the user's ask: "add the net points trend line and ATS trend
  line again"): the running-line chart is back on NBA/NCAAB cards with only its
  Point diff and ATS panels (`cdInner` skips `fbLines` for basketball), after the
  ATS bars and before the net points chart.
  **Old view back, plus assists** (2026-12-11, the user's call the same day: "I
  meant the old view with the trend lines and toggles, but add assists"): NBA and
  NCAAB cards show the running-line panels and totals trend again; the net points
  chart came off the cards, then went back the same day at the user's ask ("bring
  it all back"): `atsTrend` draws ATS bars, the running lines, the net points chart
  (assisted / unassisted 3s and 2s) and the totals trend, in that order. Three panels join the toggle row after 3s allowed: Net assists
  (running, by quarter / half, chips and "had more assists" records, key `as`),
  Assists and Assists allowed (`ao`/`ad`, `odPanel(..., 14, C._lga)`: each game
  vs the league's average a team-game, dashed). Data: pd_candles row[14]
  (`_assists` in build_site.py, shaped like row[12] with only its first stat) and
  `pdCandles[sport]._lga` ({n, a, aq}); team_box's 8th item adds [assisted baskets
  by period] (re-fetched once). NBA averages 26.3 assists a team-game.
  **Stat gaps** (2026-12-11, the user's ask after Pistons @ 76ers: "Detroit is a good
  3 defender, the Sixers don't shoot much -- where there's a wide gap like that, point
  it out"): a "↕ Stat gaps" box on NBA / NCAAB cards under the head-to-head
  (`gapBlock` in site/index.html, `gaps` in slate payloads / SLATE_KEYS from
  `stat_gaps` in build_site.py). Seven stats (`GAP_STATS`: 3PA, 3PM, FTM, AST, REB,
  OREB, TOV) from team_box this season before the slate: each team's average made and
  allowed, ranked (1st = best; turnovers fewest committed / most forced; teams with
  `GAP_MIN_G` 6+ games, NCAAB over saved games). Each team's expected = (its average +
  what the opponent allows) / 2. Wide (`GAP_Z` 1.5 SD) when the edge between the teams
  is, or when one team's own expected is far from the league (a weak offense into a
  strong defense: the 76ers' 3s, 25th, vs Detroit's 2nd, 1.8 SD); 2+ SD is tagged
  "very wide" (the user asked about 2: about a third as many). Open when something is
  wide; the full table folds. Test, NBA this season (scratchpad gaps/): wide gaps
  mostly showed up in the game (one-sided 3PA 48 of 54, 3PM 38 of 57, AST 42 of 54;
  at 2 SD 3PA 19 of 21) but ATS the side helped went 189-204 one-sided, 98-108 on the
  edge (2 SD 64-72): context, not a pick.
  Offense vs defense only (2026-12-11, the user's follow-up: "it's Detroit 3-point D vs
  Philly 3-point O -- that's the gap I'm looking for"): the box lists each wide
  matchup as one team's offense in a stat vs the other's defense in it (`fa`/`fh`),
  "good / bad for" that team, its average and rank, the defense's and rank, and the
  expected number vs the league; the edge-between-the-teams flag (`flag`, `net`) is
  still in the payload but no longer shown, and the table's edge column is gone.
  2+ SD only (the user's call the same night: "if no gap of 2 SD, don't list"):
  `GAP_Z` 2.0, and a game without one gets no box at all (about a third as many:
  2 SD one-sided, NBA this season, 3PA 19 of 21 showed up, FTM 17 of 21, AST 13 of
  18, 3PM 8 of 14; ATS 64-72).
  Team colors too close to the page background (`needsOutline`: contrast under
  2.6:1, e.g. the Nets' black on the dark theme) get a light outline on the line
  and dots (`.lnhalo`, `circle.lnol`), and their labels use the ink color
  (2026-11-29, the user's ask); the totals trend line too.
  Home games' bars have a white border (`.hm`, every sport, both views and
  tonight's bar; the user's call), with a thin dark ring on the light theme so
  it shows on a light background; a key in the chart's note.
  Shared dates (2026-12-02, the user's ask: "align the dates... for each
  team", then "same for net rating, turnovers and all charts"): the two teams'
  ATS / win-margin panels use one calendar (`abBuild`: `D0`/`D1` over both
  teams' games, tonight and next games, so a date is at the same x in both
  panels; Monday marks `.wkline`/`.wklab`, every other week past 75 days; two
  games on one day sit half a slot apart). The running-line charts (`lnChart`,
  every chart it draws) give both teams the same slots: one per date either
  team played, football one per Tue-Mon week (`o.week`, labelled with the
  earliest game date in it), each row carrying its date (`d`) and slot (`s`);
  running charts (`o.cum`) hold flat across a slot the team didn't play, x
  labels are dates instead of G1, G2, and the tap panel is per slot (only the
  teams that played). Rows without dates fall back to game order.
- Slate date picker (2026-11-19, the user's call; since 2026-12-14 the same calendar control as
  Live scores, the user's ask: `slatePicker` ‹ [date] › label Today, `slateGo`; a day without a
  slate shows the nearest earlier one, or the first / latest outside the season, with a note in
  `#slatehint`): the slate bar's "Date" control and ‹ › show any past slate as it stood -- games, results, model and your
  picks, props, storylines, trend charts going into that day -- view only
  (`.pastview`: pick buttons off, prop forms and the submit bar hidden; a note
  with "Back to today"). `slate_payload` in build_site.py makes the slate part
  of data.json for the latest date and `slates/<date>.json` (same keys, no
  rosters) for every earlier date with games (`past_slate_dates`,
  `SLATE_HISTORY_DAYS` None = all season; ~70 files, 3.8 MB, built in ~2 s,
  each fetched only when picked; `_site` isn't committed). `data.json`'s
  `slateDates` lists them. The page swaps `SLATE_KEYS` into DATA and redraws
  only the slate (`rerenderSlate`); the dashboard and pick log don't change.
  A "Slate results" box tops each slate once any of its games are graded
  (`slateResultsHtml`, today's too): per model and You, that day's ATS and ML
  record with $, over/unders and props (NBA Totals with NBA Stats, yours with
  You), and pending, from DATA.plays for that date with the scorecard's
  `belongs`; follows the league and model filters (`applySlateFilter`).
  Each finished game's card is scored right under its header (`resultStrip`,
  the user's ask: "each game scored in its section"): who won and by how much,
  who covered the spread (MLB run line; NBA at statsSpread when set), the total
  against its line, then every pick on that game graded as chips -- models
  from `g.results` (ATS and counted ML), NBA Totals, your pick (ATS with $,
  ML), your O/U and your props (with the player's number). Shown as three tiles
  (2026-11-19, the user wanted better visuals than a text line): Winner (team
  badge, margin, score), Spread (who covered, by how much) and Total
  (OVER orange / UNDER blue, by how much), each topped in the team's or
  over/under color, the spread and total with a gauge (`gauge`: the line in
  the middle, a dot where the game finished); the pick chips below.
- **Matchup by position** (2026-11-19, the user's ask from an article on
  Indiana allowing 3s to point guards): a "Matchup by position" bar on NBA and
  NFL cards, above the trend charts, opens what each defense allows a game to
  each position (rank, green above / red below the league average) and each
  player's averages with ▲/▼ when tonight's defense gives his position 12%+
  more or less. NBA: `scripts/archive_nba_player_box.py` saves every player's
  line (`data/raw/nba_player_box.json`); `lib/nba_dvp.py` derives PG/SG/SF/PF/C
  (ESPN only lists G/F/C: guards 5+ assists per 36 = PG, forwards 6'9"+ = PF,
  `nba_heights.json`), pts/reb/ast/3PM, plus each player's average +/- (row[9]
  in the box file, the user's ask; games saved before it are re-fetched). NFL: `scripts/archive_nfl_player_box.py`
  (`data/raw/nfl_player_box.json`, positions from ESPN rosters in
  `data/raw/nfl_positions.json`), `lib/nfl_dvp.py`: QB pass yds/TD/INT/rush yds,
  RB rush yds/rec/rec yds/TD, WR and TE rec/rec yds/TD/targets. Both count only
  games before the slate's date (`dvp`/`dvpNfl` in slate payloads). Tested on
  2025-26 NBA (14,000 player-games, before-the-game data only): softest vs
  toughest fifth of defenses, players beat their own average 59% vs 54% (points),
  58% vs 50% (rebounds), 52.5% vs 49% (assists), 49% vs 45% (3PM); PGs vs a top-5
  "3s to PGs" defense 47%. Small, and books already price matchups: context,
  not a pick.
  Matchup score (2026-11-19, the user's ask for "a rubric to show mismatches"):
  each offense vs tonight's defense graded A-F (`score` in `lib/nba_dvp.py` /
  `lib/nfl_dvp.py`, `mmBlock`/`mmChips` in site/index.html; the grades also sit
  on the closed "Matchup by position" bar). Per position, what the defense
  allows vs the league (NBA pts .5 / reb .2 / ast .2 / 3PM .1; NFL per
  position, INT counted against), each position weighted by its share of the
  offense's points (NFL: passing share split QB .45 / WR .40 / TE .15, rushing
  to RB). Cuts (`MM_CUT`): NBA A +8% / B +4% / D -4% / F -8%, NFL +-10/+-20
  (its scores swing wider). 2025-26 NBA replay (979 games, 10+ games in): about
  0.77 points vs the team's own last-10 average per 1% (A +8.2, beat it 71%;
  B +5.9, 67%; D -4.9, 37%), but the gap between the two offenses' scores did
  nothing ATS (50.6%); both high over 53% (104-92), both low under 57% (111-85,
  p=0.07). NFL not backtested. Context, not a pick.
  Overall grade (2026-11-24, the user's ask to count how good the team is): the
  big grade (card rows, the closed bar's chips, the Mismatch line) is now the
  offense's points a game vs the league (`off`, `ppg`) plus what tonight's
  defense allows a game vs the league (`dfn`, `papg`), 1:1; the position score
  stays as the "Matchup" sub-grade with its bars (`overall` in `score`, points
  from `data/raw/schedule/<sport>.json` via `team_points` in lib/nba_dvp.py;
  `lg` per game = league points a game). Cuts `OV_CUT` (about a tenth at A and
  at F this season) and `OFF_CUT` for the offense/defense parts. Predicting a
  team's points (correlation; matchup alone / offense + matchup / offense +
  points allowed): NBA 2025-26 .27/.33/.39, this season NBA .05/.14/.32, NCAAB
  .36/.50/.54, CFB .25/.39/.41, NFL .18/.29/.28; the matchup on top of offense
  + points allowed adds about nothing. ATS nothing (49.9%).
  Players out (2026-11-24, the user's ask) also come off the Offense part
  (`offBase` = with everyone, `offLost` = points taken off): NBA `OUT_KEEP`
  0.11 of each out player's points a team game (2025-26: teams missing 20 a
  game of regulars scored ~2 under expectation); NFL 0.5 of his share of team
  yards (rush + rec + half the QB's passing; a QB counts half) times its points
  a game (this season NFL fit 0.76 on 228 team-games, CFB 0.36).
  College and soccer can't be adjusted: ESPN's summaries and team injury
  lists are empty for them (checked 2026-11-24).
  MLB and soccer (2026-11-24, the user's ask: "do all sports"): a "Team
  strength" box (`tsBlock`, `TS_CUT` in site/index.html; `teamStr` in slate
  payloads from `lib/team_strength.py`): the same overall grade without the
  position part -- runs/goals a game vs the league plus what the opponent
  allows, this season (MLB from 03-25, soccer from 07-01; 10/4 games min) from
  `data/raw/schedule/<sport>.json`. Correlation with runs/goals scored: MLB .10
  (the starting pitcher isn't in it), soccer .24 (the league average mixes every
  saved competition; opponent-adjusted was no better).
  MLB injuries (2026-11-24, the user's ask): `scripts/archive_mlb_player_box.py`
  (scoring run, after archive_schedule.py; 300 games a run, `MLB_BOX_MAX`) saves
  every regular- and postseason game's batting and pitching lines
  (`data/raw/mlb_player_box.json`, 2026 backfilled: 2,470 games, 5 MB);
  starter_out.py writes `injuries` on MLB games too (no starter alerts). Hitters
  listed out come off the offense at `OUT_KEEP` 0.15 of their (R + RBI) / 2 a
  team game (2026: regulars missing 3-30 straight games cost ~0.16 of it; rest
  days nothing measurable), shown as `offBase`/`offLost`/`out`. Soccer has no
  injury adjustment (no ESPN injury report).
  MLB starting pitchers (2026-11-24, the user's ask): starter_out.py also writes
  `probables` ({side: [athlete id, name]}, ESPN scoreboard probables, before the
  game; repo-owned in sync_ledger.py, passed through build_site.py); a past game
  without them uses its box score's starter. The opponent's allowed (`dfn`, with
  `dfnBase` before) adds `sp.adj`: the starter's runs per out as a starter this
  season, shrunk toward the league's starters by `SP_SHRINK` 60 outs, minus his
  team's starters' rate, x 27 x his average share of a game, as % of league
  runs, plus `SP_CENTER` 2.4 (the raw adjustment averaged -2.4%). 2026 replay:
  correlation with runs scored .095 -> .112 (first half .072 -> .097, second
  .131 -> .132); best fifth of starters' opponents scored 3.78, worst 4.92.
  (Test results moved: docs/test_results.md, "NFL: scheme matchups, leaky defense behind a big lead".)
  **Storyline `leaky_lead`** (2026-12-08, the user's call: "add the road one
  as a storyline"; check in `lib/nfl_leaky_lead.py`): fade a ROAD team that
  led by 10+ at the half of its last game while allowing 150+ yards at 6+ a
  play in that half (the 150-yard floor the user's call; no road case had
  fewer, so the records don't change), at a better-record team (neutral sites
  left out). Found on
  2016-25 7-4; the unseen 2010-15 (nflverse play-by-play fetched for this) went
  5-6, so 12-10 all in -- a coin flip on a tiny sample. The every-venue version
  (added first, the same day) was 24-19 on 2016-25 but 7-11 on 2010-15 and at
  home 20-22, so it's road-only (its home entries removed). Live: quarter
  scores and records from data/raw/schedule/nfl.json, first-half yards/plays
  allowed from data/raw/team_box/nfl.json (else the play-by-play). WEAK (half
  weight). Backfilled 2026 (`nfl_storylines.py --only=leaky_lead`): 2-0
  (Panthers at Minnesota 12-06, Cowboys at Seattle 12-07). It was also NFL
  Stats rule 12 for a few hours the same day; the user had it removed (the
  12-07 Seattle pick it added was taken off; the number isn't reused). Not in
  the lean-size backtest.
  College (2026-11-19, the user's ask): NCAAB and CFB cards have the same
  matchup view and score (`dvpNcaab`/`dvpCfb`; `for_slate(..., sport)` in
  `lib/nba_dvp.py` / `lib/nfl_dvp.py`). `scripts/archive_college_player_box.py`
  (scoring run, after `archive_schedule.py`, whose event ids it uses; at most 250
  fetches a sport a run) saves every finished game of a team that has been on
  our slates for that sport (`data/raw/ncaab_player_box.json`, NBA rows with no
  +/-; `data/raw/cfb_player_box.json`, NFL rows with no targets, positions from
  ESPN rosters in `data/raw/cfb_positions.json`). So a defense needs 3+ saved
  games to be ranked (`MIN_TEAM_GAMES`; NBA/NFL too) and the league average is
  over the ranked defenses, which in college are mostly ranked teams. NCAAB
  positions: no heights, so forwards split by rebounds; guards PG at 4+ assists
  per 36 or the team's top-assist guard (college plays three guards, so SG is
  the big bucket). A slate name matching two schools ("Miami") takes the one with
  more saved games. Cuts: NCAAB +-12/+-25, CFB +-15/+-30 (scores swing much
  more: few games, cupcake opponents). Not backtested.
- **Starter-out alert** (2026-11-19, the user's ask for an edge outside stats:
  injury news the line may not have caught up to): `scripts/starter_out.py`
  (scoring run for NBA and NFL; NBA also in the game-time run every 15 min)
  writes `starterOut` on each game that hasn't started (repo-owned in
  `sync_ledger.py`, passed through in build_site.py's game fields; frozen once
  ESPN's summary state isn't "pre"): regular starters on ESPN's injury report
  (Out/IR/suspended = out; questionable, doubtful, day-to-day = watch), NEW when
  he played the team's last game, else "out Ng" (missed N straight: likely
  priced); the line's move since it opened (ESPN pickcenter `pointSpread`
  open/close, DraftKings); and up to 3 teammates at his position with their
  averages with him and in this season's games without him (NBA min/pts/reb/
  ast/3PM; NFL by position). Starters: NBA started half the last 10 games or
  60%+ of his games with 20+ min (positions from `lib/nba_dvp.py`); NFL the
  top QB1/RB1/WR1-2/TE1 by usage a game (2+ games). The card's
  `starterAlert` (under the lean meter) adds the opponent defense's number vs
  that position from the matchup data. Context, not a pick.
  Injuries in the matchup view (2026-11-20, the user's ask): starter_out.py also
  writes `injuries` on every NBA/NFL game before it starts ({side: {athlete id:
  status}} for out / questionable / doubtful / day-to-day; repo-owned, passed
  through build_site.py's game fields). `for_slate(..., injuries)` in
  lib/nba_dvp.py / nfl_dvp.py marks those players in the matchup tables (OUT
  struck through, Q/D tags; an out player stays listed and the next man up is
  added) and adjusts the matchup score: NBA takes an out player's points a team
  game off his position and re-weights the rest (`out`, and `base` = the score
  with everyone, shown as "Adjusted for ... out"); NFL only moves an out
  player's rushing yards off the run share (a missing QB or receiver doesn't
  change how much a team throws). The defense side isn't adjusted for missing
  defenders. College isn't covered (no injury feed in starter_out.py).
  Played / missed strips (2026-12-22, the user's asks: "for players missing or out, can we add a trend showing
  games they played or missed", "sparkline", "a creative way so I know how long someone has been missing
  visually", then "similar for possible starters ... add as toggle so it can be collapsed", "minutes for NFL
  or snap count?", "can it be done for soccer?"): `out_trend` in build_site.py (`OUT_TREND_SPORTS` nba, nfl,
  soccer) puts `outTrend` on payload games: per side `games` (the team's finished games this season before
  this one: [date, opponent, home flag, team margin, cover margin at the lines file's close or None]),
  `players` and `starters` (and `actual` once final). A player entry has one value a game in `v`, plus `now`
  for this game once final:
  NBA minutes (0 = didn't play; `p` points, `s` started); NFL snaps on offense + defense, special teams when
  that's all he played (None = didn't play; `pc` = share of his unit's snaps, `p` = pass + rush + receiving
  yards; a game with no snap sheet yet: -2 = in the box score, snaps not known); soccer minutes (0 = on the
  bench, not used; None = not in the squad; `s` started); -1 = nothing saved for that game.
  `players`: NBA / NFL the game's `injuries` (out first, then by minutes / snaps; 8 a team). Soccer has no
  injury report, so it is the club's regular starters (started half of its last 10 matches with a lineup, 3+)
  who weren't in the squad for its last match ("not in the last squad": injured, suspended, rested or dropped,
  it can't say which; every saved competition counts, so cup rotation shows).
  `starters` (possible starters, a guess): NBA `_start_score` (below) among those who played one of
  the team's last 5 and aren't listed out; NFL QB1, RB1, WR1-2,
  TE1 by use a game played over the last 4 (`_nfl_usage`), played one of the last 2, not listed out; soccer the eleven
  with the most starts in the last 5 matches who were in the last squad, keeper to forwards
  (`_soccer_line`). Final games: who did start (NFL: who led each position that day), `actual` true.
  Data: `scripts/archive_nfl_snaps.py` (scoring run; nflverse's `snap_counts_<season>.csv` release file, at
  most every 6 hours, plain request) -> `data/raw/nfl_snaps.json` ({"games": {"<date>|<ESPN team>": {player:
  [pos, offense snaps, offense %, defense snaps, defense %, special-teams snaps]}}}, 0.75 MB; matched to
  ESPN's players by name, `_plain_name`; posted a day or two after a game). It lists everyone who was on the
  field, so linemen, defenders and kickers have strips (ESPN's NFL box scores only hold players with a stat).
  `scripts/archive_soccer_lineups.py` (scoring run, after archive_team_box.py, 250 matches a run) ->
  `data/raw/soccer_lineups.json` ({"names": {athlete id: [name, position]}, "games": {event id: {ESPN team:
  [[athlete id, minutes, started]]} or null}}) for the event ids in data/raw/team_box/soccer.json (every
  finished match of a club that has been on our slates), from ESPN's summary `rosters` (starter, subbedIn /
  subbedOut and the substitution minute; 90 for a starter who stayed on, extra time not counted). Backfilled
  2026-12-22.
  Page: `outTrendBox` in site/index.html (Injuries & news tab, after the starter-out alert): a `<details>`
  box "Games played and missed" that folds to one summary line ("DET Cunningham 12g, Duren 2g ...": 12g = has
  missed 12 straight, new = played the last game; open / shut remembered for every card in localStorage
  `dl-otopen`, set by a capturing `toggle` listener), with a switch "Out or listed | Possible starters"
  (soccer "Missing from the last squad | Possible eleven"; `html.otst`, `dl-otmode`, every card; `.ottog`).
  A strip per player (`.otstrip`), one slot per team game oldest to newest: a gray bar when he played (height
  = minutes, NFL his share of the snaps; fainter = off the bench / came on as a sub; striped = played, snaps
  not in yet), a small red mark when he didn't (soccer: not in the squad; a hollow mark = unused sub), the
  absence he's in now shaded as one red block (`.otrun`) running into tonight's dashed slot (a final game:
  his bar, or a ringed red mark), with a headline ("Missed the last 9 games · 23 days since he last played
  (Nov 28)", "First game he misses this season · played all 27", "Newly out ...", "Back 2 games after missing
  9", "Played the last 14 straight · missed 3 of 28"), the team's W-L and ATS (soccer W-D-L) with and without
  him and his averages; players with no game this season are one line. Each slot's hover has the game.
  About 6-8 KB a game in the payload. Display only, not a pick.
  College and MLB (2026-12-22, the user's ask: "do the same for mlb and college"; `OUT_TREND_SPORTS` adds ncaab, cfb, mlb;
  no new data files). None has an injury report saved, so a side's `players` are worked out and it carries `inf` 1 (the
  page: no status tags, the switch reads "Missed the last game" / MLB "Regulars not playing"):
  NCAAB like the NBA from data/raw/ncaab_player_box.json (minutes, started; only saved games of teams that have been on
  our slates): regulars (started half of the team's last 10 saved games, 3+, or 20+ minutes a game in them) who didn't
  play its last game; possible starters = `_start_score` among those who played the last game.
  CFB has no snap counts (nflverse is NFL only): `v` = touches (pass attempts + carries + catches; None = not in the box
  score, which only holds players with a stat), `p` = yards; `players` = the QB1, RB1, WR1-2, TE1 by use over the four
  games before the last one, in 3+ of them at `CFB_REG_USE` a game (12 attempts / 8 touches / 3 catches), who aren't in
  the last box score; starters = the same slots over the last 4 games, in the last one. Linemen and defenders can't be
  shown.
  MLB covers the team's last 30 games (`MLB_TREND_GAMES`, `cap` on the side; 162 slots don't fit): hitters `v` = plate
  appearances (AB + BB), `p` hits, `s` started; pitchers (`pit` 1, more outings than games batted) `v` = outs, `p` runs
  allowed, `s` started -- a healthy pitcher's days between outings draw as hollow marks with "Last pitched Oct 7 · 2 team
  games ago", not as an absence. `players` = the game's `injuries` when saved (none was in 2026: starter_out.py began
  writing them for MLB on 11-24), else regular hitters (started half of those 30, 10+) who missed the last 3+
  (`MLB_IDLE_GAMES`); the lineup = the probable starting pitcher (`probables`) and the nine hitters with the best `_start_score`
  who played one of the last 5; final: who started.
  Who counts as a possible starter (2026-12-23, the user's ask: "jaylen brown is a starter why dont you have him",
  then "how about stats like pts average rebound average with minutes"): it ranked by starts in the TEAM's last 10
  games, so a regular back from injury lost to his fill-ins (Brown started all 18 he played but had 2 starts in the
  76ers' last 10). Now `_start_score` in build_site.py: the share of his OWN last 10 games played that he started,
  + 0.5 when he started the team's last game (NCAAB 1.0, MLB 0.15), + 0.01 x minutes a game. This season's box
  scores, who actually started: NBA all five right 49% -> 61% of team-games, NCAAB 44% -> 61%, MLB nine 34% -> 36%;
  NFL (use a game played, not the 4-game sum) slots right 79% -> 80%, players back from missed games 40% -> 56%.
  (The NBA / MLB test took only players who did play that night as available, standing in for the injury report.)
  Averages alone pick worse (NBA all five: minutes 33%, points + rebounds 27%) and add nothing on top, so they only
  break ties. A player not on the team's roster saved for that day (`_day_roster`, NBA / NFL / MLB) is left out:
  Rui Hachimura was still a possible Clippers starter two games after going to Denver. Soccer and CFB didn't improve and are unchanged. NBA / NCAAB strips also show rebounds and assists a
  game when he plays (`ra` on the entry).
  The switch now sits on the box's always-visible line (the same day, the user couldn't find it inside the folded box:
  "i dont see the toggle", "where is it"): title, a Show / Hide chip (`.otsh`), the summary, then the two buttons; tapping
  a button opens the box on that view. A missed-games headline adds "played 4 of 28 this season" when he has missed other
  games too (the user's question about a strip that was nearly all red under "Missed the last 5 games").
  Strips are on every past slate (NFL from 09-20, soccer 09-26, NBA 10-22); NBA / NFL "Out or listed" starts 11-19, when
  `injuries` was first saved. Slate files 38 MB -> 45 MB (MLB about 9 KB a game).
- **Line-move check** (2026-11-19, the user's ask): `scripts/line_moves.py`
  (scoring run, every sport; NBA also in the game-time run) writes `lineMove` on
  each game that hasn't started (repo-owned; frozen at the last pre-game look,
  about the close): spread (home), total and moneyline as they opened and now
  from ESPN pickcenter (DraftKings `pointSpread`/`total`/`moneyline` open/close;
  soccer adds the draw), and for NBA the public split and rule 50's
  `rlmFavorite` from `data/raw/market/nba/<date>.json`. The card's `lineMoveRow`
  (under the lean meter) flags a big move (2+ basketball, 1.5+ football),
  football crossing 3 or 7, and a spread move against a 60%+ public side.
  The starter-out box drops its own line text when this row is there.
- **Earlier this season** (2026-11-19, the user's ask: "a record of in-season
  games already played between the teams in the slate"): `head_to_head` in
  build_site.py (`h2h` in slate payloads, so past slates too) lists this
  season's earlier meetings of each game's two teams from
  `data/raw/schedule/<sport>.json` (archive_schedule.py now keeps final scores,
  row[5]/row[6]; older rows were re-fetched once), regular season on
  (`H2H_START`: NBA 10-20, NFL 09-09, MLB 03-25; postseason included), with
  the closing spread and total from `data/raw/<sport>_lines.csv` by ESPN id,
  else our slate's. The card's `h2hBlock` (under the line-move row): series
  record, ATS record, each game's score, who covered, total over/under; more
  than 4 meetings fold the earlier ones. Team names: `resolve_teams` finds
  ESPN's full names from the schedule game that night (`_name_fit`: exact, or
  the slate name plus a one-word or known two-word mascot), so "Texas" no
  longer matches Texas A&M or "Missouri" Missouri State; `next_games` uses it too.
  **Back for the rematch** (2026-12-14, the user's ask: "a player who did not play the last
  game who is playing in the rematch", all sports): under the meetings, `backHtml` lists each
  team's regulars who missed the LAST meeting and play tonight (`back` in slate payloads /
  SLATE_KEYS, `rematch_back` in build_site.py, from the saved player box scores
  `BACK_FILES`). Regulars (`_regulars`, this season before tonight): NBA/NCAAB 20+ minutes a
  game (3+ games), NFL/CFB QB1, RB1, WR1-2, TE1 by usage (2+ games; the football box files
  only hold players with a stat, so a receiver shut out reads as missing), MLB hitters who
  started half the team's games (10+). Playing tonight: in tonight's box score once saved;
  before that NBA/NFL/MLB on the day's saved roster (else played one of the last 5) and not
  listed out / IR / suspended (questionable, doubtful, day-to-day shown as "listed ...");
  college (no injury report) played the team's last game. Up to 4 a team, best first; "hadn't
  played for them yet" when his first game for the team came after that meeting (new or hurt
  all season to then). Soccer: no saved player box scores, so none. MLB lists a lot (series
  games, regulars' days off). This season: NBA 73 rematches with someone back of 381 games,
  NFL 11, MLB 178, NCAAB 2, CFB 2. Context, not a pick.
  build_site.py runs in pages.yml without `curl_cffi` installed: it must not
  import a script that imports `lib.espn` (the first h2h push failed the Pages
  build on `from archive_schedule import CFG`; the live site stayed up).
- **Headlines** (2026-12-02, the user's ask after the Embiid-ducking-Jokic
  story: "more of these headlines for each game ... all sports"):
  `scripts/archive_news.py` (scoring run, every sport; NBA also in the game-time
  run) saves each slate game's teams' ESPN news (`<sport path>/news?team=<id>`) to
  `data/raw/news/<sport>/<date>.json` ({"games": {"<away>|<home>|<n>": {eid,
  checked, away: [item], home: [item]}}}; item h/d/t/u, k news|recap, `both` when
  tagged with both teams), refreshed each run until the game starts, then kept
  (past slates show what was known going in). Kept: HeadlineNews/Story tagged with
  the team, published in the 5 days (football 8) before kickoff; left out:
  Preview/Media, stories tagged with 6+ teams or matching `GENERIC` (rankings,
  polls, mock drafts, free agency, fantasy...), and a 3+ team story that doesn't
  name the team (`team_words`, `ALIAS`); each team's latest AP recap is kept as
  "Last game". `game_news` in build_site.py -> `news` in slate payloads
  (SLATE_KEYS); the card's collapsed "📰 Headlines" box (`newsBlock`, under the
  head-to-head) lists both-team stories first, then each team's. Not in the slate
  files, so sync_ledger.py is untouched. Context, not a pick. ESPN's game summary
  `news` is the league-wide feed (same on every game), so it isn't used.
- **Pregame research** (2026-12-15, the user's ask: "can the research go in the slate?", after
  outside-source research on tonight's games: previews, quotes, injuries, last games, picks; not our
  data): `data/research/<sport>/<date>.json` ({"games": {"<away>|<home>|<n>": {at, summary, points:
  [{k, t}], sources: [{t, u}]}}}, keyed like the news archive) -> `game_research` in build_site.py ->
  `research` in slate payloads (SLATE_KEYS) -> the card's collapsed "🔎 Pregame research" box
  (`researchBlock`, under Headlines): summary, a row per topic, sources linked. Not in the slate
  files, so sync_ledger.py is untouched. Context, not a pick. Written by the scheduled task "Diamond
  Ledger — pregame research" (2026-12-15, the user's ask: "set up daily research for all sports"; a
  fresh session at 12:17 PM and 4:17 PM ET): every game on today's NBA/NFL/NCAAB/CFB/MLB/soccer slate
  files not yet started (the user's picked games first), from previews, injury reports, quotes,
  weather and published picks; the 4:17 run updates games still to come and leaves started ones as
  they were; it commits only data/research/. Games before 12:17 PM ET (early soccer) get none.
  The first file (2026-12-15: 2 NBA, 5 NCAAB) was written by hand in a session.
- **Neutral sites** (2026-11-26, the user's ask after UCLA-Saint Mary's at San
  Diego showed UCLA at home; ESPN had Saint Mary's as the nominal home team):
  archive_schedule.py saves every game ESPN flags `neutralSite` to
  `data/raw/neutral_sites.json` ({sport: {event id: venue}}; `--neutral-backfill
  [sport...]` re-reads the season for it alone; 2026 backfill: NCAAB 298, CFB 37,
  NFL 9, NBA 8, MLB 6, soccer 0 -- ESPN doesn't flag soccer). build_site.py's
  `neutral_of` matches a slate game to its schedule game either way round and
  sets `neutral`/`venue` on the payload game: the card's header says "Neutral"
  for both teams plus a "Neutral site · venue" tag, and the trend bars mark
  those games home flag 2 ("neu"/"n·", no white home border; ATS trend, next
  games, candles). Slates aren't rewritten (picks are keyed on their order and
  grading matches swapped games). Feast Week: 7 of 8 and 11 of 11 NCAAB games
  on 11-25/26 were neutral, 5 listed opposite ESPN. The user's three 11-26 NCAAB
  picks were voided at their request after tip-off (in `voided`, noted).
  Every sport (2026-11-27, the user's ask): ESPN never flags soccer, so
  archive_schedule.py keeps every soccer match's venue (`data/raw/soccer_venues.json`,
  {event id: [home club, venue id, venue]}) and `soccer_neutral` flags a match
  away from the home club's usual ground (60%+ of its home matches, 3+) or at
  another club's usual ground (34 this season: stadium moves, cup finals; Betis
  back at its old ground counts; ESPN puts all Shakhtar UCL home games at
  Stamford Bridge, so those aren't caught). Soccer cards say "Not at X's usual
  ground · venue" and keep Away/Home. The pick log (`nuTag`) and the results
  page tag those games too (`tag_neutral` in build_site.py: `nu` = venue).
- **Team records and odds on cards** (2026-12-06, the user's ask): each team row in `matchupHeader` shows its record this season going into the game (`awayRec`/`homeRec` on payload games from `season_record` in build_site.py: finals in data/raw/schedule/<sport>.json from H2H_START, postseason included; soccer W-D-L over every saved competition) and its chance to win by the moneylines with the bookmaker's cut taken out (`oddsWin`; soccer splits all three and adds the draw's % to the Draw line before kickoff).
- **Jump bar** (2026-11-22, the user's ask for a way to move between sections):
  a sticky strip under the top bar (`.jumpstrip`, `renderJump`/`jumpSync` in
  site/index.html; on a phone only the strip sticks, the top bar scrolls away)
  with chips for Scorecard, Pick log, Today (the slate bar, `#slatetop`) and each
  league on the slate with its game count, in page order; the chip for the
  section in view is lit, leagues hidden by the Leagues filter drop out. A
  "Game..." select jumps to any card (`id="g-<game id>"`), and a round back-to-top
  button shows after scrolling. Jumps are instant (a smooth window scroll was cut
  short when the strip scrolled itself); `--tbh` is the sticky height, used as
  `scroll-margin-top`.
- **Folding and the top Sports row** (2026-12-07, the user's ask): the long
  models write-up under the date is a closed "How the models work" box
  (`#about`), and the Scorecard and Pick log fold with a Hide/Show button
  (`foldHead`/`foldToggle`, `section.fold.shut`; open/shut per browser in
  localStorage `dl-fold`; a jump-bar chip opens a folded section, and opening
  the Scorecard redraws its charts). Each league section on the slate folds the
  same way (key = the sport; an empty league is key `e-<sport>` and starts
  shut), and jumping to a game opens its folded league. Game cards fold to
  their header and result tiles ("Show details" / "Hide details", `.gfold`,
  the rest of the card in `.gbody`, display:contents when open; folded game
  ids in localStorage `dl-gfold`, the latest 300), with "Game cards: Open all
  / Fold all" on the slate bar; a second "Hide details" sits at the bottom of each
  open card (`.gfold.bot`, 2026-12-07, the user's ask) and scrolls the folded
  card's header back under the sticky bar; the bottom of the slate repeats
  "Game cards: Open all / Hide all details" (`.slateend`; hiding from there
  jumps back up to the slate bar); picking a game from the Game list opens it. Each
  league's rules and storyline tables sit in one closed "Rules and records"
  box (`rulesBox`, `details.rulesbox`; open/shut in `dl-fold` as `r-<sport>`),
  each table inside still opening on its own. Card tabs (2026-12-17, the user's ask: "UX friendly and
  easy to navigate ... don't cut anything"; they picked tabs over a slate list, a bottom tab bar or moving
  the slate up): under the result tiles each card's details sit in tabs, one shown at a time
  (`cardTabs` / `gtabShow` in site/index.html, `.gtabs` / `.gtp`): Overview (lean meter, models, mix
  donut, the models' "why", line move, earlier meetings), Your pick (Second Opinion reasons and the pick
  row), Charts (possession, ATS bars, running lines, net points, totals trend), Matchup (by position, team
  strength, stat gaps), Injuries & news (starter-out alert, injury-notes check, injury watch, headlines,
  pregame research; a ⚠ on the tab when one of the first three is there), Storylines (count on the tab).
  An empty tab isn't shown; Your pick gets a ✓ when you have a side or total on the game. The chosen tab
  is kept per game (localStorage `dl-gtab`, latest 300; Overview is the default). Phone page height went
  from about 105,000 px to 35,000 (an open card ~6,100 -> 1,300-1,900).
  The sticky jump strip has a second row,
  "Sports" (`#sportrow`, a copy of `leagueChips()`), the same filter as the
  Leagues chips below.
- **Page tabs** (2026-12-27, the user's ask: make the page UX friendly): Games / Live / Picks / Records
  (`#viewtabs`, `setView`, CSS on `#app[data-view]` in site/index.html) show one part of the page at a time;
  every section is still in the page. Games = date, slate, then New Claude and the day's results under the
  games; Live = live scores; Picks = pick log, your calls, game notes; Records = scorecard. Opens on Games,
  a reload keeps the tab (sessionStorage `dl-view`), each tab keeps its scroll place, and `jumpTo` /
  `noteJumpTo` switch to the tab that holds the target. Jump chips show only the open tab's sections. On
  phones Results / My grading / Enter data by hand sit behind Menu, and the first game starts about 660 px
  down. A hidden section measures 0 wide: draw charts after its tab opens (`setView` does).
- **Live scores** (2026-12-13, the user's ask: "a live scoreline for each sport ... maybe a
  code snippet from another site"): no embed -- ESPN's public scoreboard
  (`site.api.espn.com/apis/site/v2/sports/<path>/scoreboard`) answers any site
  (Access-Control-Allow-Origin *), so the page reads it in the browser (`LIVE_SPORTS`,
  `liveTick`/`liveRender` in site/index.html). A foldable "Live scores" section at the top
  (`#live`, jump chip "Live"): a tab per sport with games (NBA, NFL, NCAAB, CFB, MLB, soccer;
  live count), "Our slate | All games" (`dl-livescope`, tab `dl-livetab`), tiles with logo,
  record, score, clock, NFL/CFB down and distance and possession, MLB outs and runners, TV
  before the start; a slate game's tile links to its card and shows your side pick and O/U
  against the score now (covering by / short by, already over / to spare). Today's cards get a
  live line under the header (`.lvstrip`, `liveCards`; also "Final on ESPN" until graded here).
  Slate games are matched by team names (`liveFit`: display name, short name, location, pro
  nickname; `LIVE_ALIAS`). Every 30 s while a game is live and the page is in view, else every
  2 minutes; only due sports are fetched again (open tab, live or starting soon, today's slate
  sports), all every 10 minutes. Display only: grading still comes from the scoring run.
  Soccer's combined board (`soccer/all`) stops at 100 matches unless asked for more, so the page
  reads it with `?limit=400` (2026-12-14, the user saw "100" on the Soccer tab: 125 that day; slate
  matches past the 100th were missing). The tab's number is the day's games on ESPN's board.
  Finding games (2026-12-14, the user's ask: a way to find games without scrolling through 125):
  under Our slate | All games, status chips All / Live / Upcoming / Final with counts (`dl-livest`;
  a saved status with no games shows All), a "Find a team" box (searches every game on that sport's
  board, ignoring the other filters; typing redraws only `#lvbody`), and groups: soccer by
  competition (ESPN's league slug from the match links, e.g. `/league/eng.1`, named by `SOC_LG`, else
  country + tier from `SOC_CC`; a few matches without the slug fall back to the uid's league id,
  `SOC_LGID`, or the season slug), NCAAB/CFB by Top 25 team playing or not (`liveGroup`). A
  scrollable chip row picks one group (`dl-livegrp`, per sport); with all shown the tiles sit under
  foldable headers (`dl-liveshut`), groups with our slate's games first, then ones with live games,
  then the big leagues (`SOC_LG_ORDER`), then by size.
  The chosen chip stays in view (the redraw used to scroll the chip row back to the start, so a
  picked league looked like the filter had reset; the row keeps its scroll and scrolls to the chosen
  chip), and a "Showing: <league> · <status> · <search>" line with "✕ Clear filters" (back to All /
  All competitions / no search; Our slate | All games is left as is) shows whenever a filter is on
  (2026-12-14, the user's ask).
  Date picker (2026-12-14, the user's ask; today is the default and a picked date isn't saved): a
  "Date ‹ [date] › Today" row tops the section (`liveDateBar`, `LIVE.date`, null = today's board).
  Another day reads ESPN's `?dates=YYYYMMDD` board for every sport at once (`liveFetchDate`, kept in
  `LIVE.dev[date]`; soccer and NCAAB keep their limit / groups params). CFB's bowl board ignores the
  date and lists every bowl, so CFB reads `groups=80&limit=300` with seasontype 2 and 3 and keeps that
  Eastern day's games. That day's slate (`slates/<date>.json`, else today's or the viewed one) is loaded
  so "Our slate" and your pick notes work there, and tapping one of its games switches the slate view to
  that date first (`showSlate(d, then)`). A chosen day is read again only on ↻ Refresh or while it has a
  game on; today's board keeps polling for the cards' live lines either way.
  NCAAB conferences (2026-12-14, the user's ask): the NCAAB tab reads ESPN's whole Division I board
  (`?groups=50&limit=400`; the default board is only its featured games, 4 of 36 on 12-13). Chips:
  Top 25, then each conference (`NCAAB_CONF`, ESPN's 32 Division I conference ids from the core API's
  groups/50/children; power conferences first, `NCAAB_CONF_ORDER`); a chip takes every game with a
  team from that conference, non-conference games included (`liveTags` / `liveHasTag`; each team's
  `conferenceId`). With All shown, conference games sit under their conference
  (`competitions[0].groups`) and the rest under "Non-conference games".
  CFB the same (2026-12-14, the user's ask): `COLLEGE_CONF` / `COLLEGE_CONF_ORDER` per sport (football:
  ESPN's FBS conferences, core API groups/80/children, then FCS groups/81 tagged "(FCS)" and listed
  last, `COLLEGE_FCS`); its board stays ESPN's default (all FBS games on a Saturday, 58 on 11-21; in
  December it lists every bowl ahead). Postseason games (`season.type` 3) sit under "Bowls and playoff".
  Who has the ball and the drive (2026-12-13, the user's ask): football uses ESPN's
  `situation.possession`, basketball reads it off the last play (`liveBBPoss`: rebound /
  timeout -> that team; basket, last free throw, turnover, foul -> the other; a miss or
  stoppage -> nobody); the team with the ball gets a tinted row and a ball icon (`LV_BALL` /
  `LV_BB`), basketball tiles add the last play. NFL/CFB draw the field (`liveField`: away goal
  line left, home right, end zones in team colors, first-down line, red zone, an arrow from the
  drive's start -- `lastPlay.drive.start.text`, only when the last play was the offense's -- to
  the ball; ESPN spots like "KC 30" are read against the offense's abbreviation): a small bar
  and "Drive 53 yds · 11 plays" on the tile (`compact`), the full field with end-zone labels
  and the drive's plays, yards, time and start on the card's live line. Tiles of slate games
  are links (`href="#g-<id>"`, `liveGo`), and a league hidden by the Leagues filter is shown for
  the jump; other games link to ESPN. A floating "N live" / "Live scores" button (`#tolive`,
  above back-to-top, which is now instant) jumps back to the section once it's off screen.
  MLB, soccer and the full last play (2026-12-13, the user's ask): MLB tiles draw the bases
  (filled = runner on) and three out dots (`liveDiamond`/`liveMlb`), with the count, "Bases
  loaded / On 1st, 3rd" and who's batting vs who's pitching; the card's live line adds the
  last play. Soccer tiles list each goal and red card with the minute and player ((pen),
  (og); `liveSoc`, from the competition's `details`), a possession bar and shots (on target);
  the card adds corners. Bar colors from `liveTwoCols` (a white kit color takes the team's
  alternate, else gray; two close colors are pulled apart). Basketball's "Last:" line wraps
  instead of being cut off, and the card's live line shows it too.
  Soccer possession by 5 minutes (2026-12-13, the user's ask, "a stacked 100 chart" with the
  goals marked): ESPN gives possession only for the match so far, so each 5-minute window's
  share of the two teams' passes stands in for it (Milan-Napoli 12-13: passes 55/45, ESPN
  57/43). `socPlays` reads ESPN's core API in the browser
  (`sports.core.api.espn.com/v2/sports/soccer/leagues/all/events/<id>/competitions/<id>/plays?limit=1000&page=N`,
  CORS open, every touch with its team and clock; full pages kept in `LIVE.sp`, only the last
  read again, at most every 2 minutes, slate matches that have started, once more after the
  final). `socPossChart` on the card's live line: 20 columns (0-40 by 5, 45+, 45-85 by 5,
  90+; extra time left out), home on top, away below with its share printed, a dashed 50% line,
  windows under 12 passes faded, future windows dashed outlines; goals as dots in the scoring
  team's color with the minute (home above, away below; red cards as red bars) in the window
  they came in (`socDetailBin`); a goal whose label would touch another moves a row out.
  Finished games too (the user's ask the same day): `scripts/archive_soccer_possession.py`
  (scoring run, after archive_soccer_odds.py; 120 matches a run) saves each finished slate
  match this season (ESPN event id from data/raw/schedule/soccer.json by team names) to
  `data/raw/soccer_possession.json` ({event id: {a, h: 20 windows of passes, t abbrs, n
  names, c colors, g [[window, a|h, minute, player, g|pen|og|r]]}} or null with no
  play-by-play; ESPN's away / home, own goals on the team credited), about 350 bytes a match
  (backfilled 2026-12-13: 378 matches, 131 KB, 371 with play-by-play). build_site.py's
  `soccer_poss` puts it on finished soccer payload games as `poss`, turned round to the
  slate's away / home; the card draws it at the top of its details (`socPossSaved`, same
  `socPossSvg` as the live chart), past slates included.
  NFL time of possession by 5 minutes (the user's ask the same day): real time of possession,
  not a stand-in -- ESPN's drive chart (each drive's team, start quarter and clock, time
  elapsed) spread over twelve 5-minute windows of the game clock (Q1 15:00-10:00 ... Q4
  5:00-0:00) plus one OT column; the drives add up to the box score's time of possession
  (12-07 Cowboys @ Seahawks 28:36 / 31:24 exactly). Scoring plays marked TD / FG / SF.
  `scripts/archive_nfl_possession.py` (scoring run, after the soccer one; every finished game
  this season, 150 a run) -> `data/raw/nfl_possession.json` ({event id: {a, h: seconds per
  window, t, c, g [[window, a|h, "Q1 13:32", text, type, label]]}}; backfilled 194 games, 165
  KB); `soccer_poss(..., sport)` in build_site.py (`POSS_FILES`) puts it on finished NFL cards;
  live NFL cards read the game's summary every 2 minutes (`nflPlays`, `nflDriveBins`, the
  current drive included). Both archives also take today's and yesterday's games whatever the
  saved schedule says (2026-12-13: its scores refresh only every few hours, so the day's finished
  games had no chart until then; fetch() skips a game ESPN doesn't call final yet). One drawing
  CFB too (the user's ask the same day): `archive_nfl_possession.py [nfl] [cfb]` (both by default)
  -> `data/raw/cfb_possession.json`, only games on our CFB slates (214 backfilled, 195 KB); college
  overtime has no game clock, so its column holds only the scores (dashed; `CFB_CFG`/`fbCfg`); live
  CFB cards read the college summary. Fixes found doing it: a drive is clipped at the half and at
  the end of regulation (ESPN's elapsed time can run a few seconds over, which put regulation
  seconds in an OT column), and a 6-8 point score ESPN types REC / RUSH / nothing is labelled TD.
  One drawing
  function for both sports, `possSvg(bins, goals, ta, th,
  cfg)` with `SOC_CFG` / `NFL_CFG` (columns, gaps, axis, faded-under, labels); its width is
  capped at 1.55x the chart's own units so the 13-column NFL chart doesn't blow up on desktop,
  and a label past the last column widens the chart instead of being cut off.
  (Test results moved: docs/test_results.md, "NFL: possession patterns".)
  **Storyline "Steady ball control"** (NFL, key `steady_control`, 2026-12-13, the user's call:
  "add the steady ball control fade as a storyline"; check in `lib/nfl_steady_control.py`):
  fade a team that had the ball 56.3%+ of its last game's regulation clock (`MIN_SHARE`, the
  top fifth) with the window shares' std 0.214 or less (`MAX_STD`, the bottom fifth), from
  data/raw/nfl_possession.json (else ESPN's summary); either team, any venue (neutral games
  skipped like every NFL storyline). Record 195-137 (spot A above). Weight 1 (halves agree,
  dose-response; found in a search). Fires on about 3% of team-games this season (11 of 388).
  Backfilled 2026 (`nfl_storylines.py --only=steady_control`): 7-4 for the fade.
  (Test results moved: docs/test_results.md, "NFL: won with little of the ball, red zone luck".)
  **Storyline "Won on field goals"** (NFL, key `fg_win`, 2026-12-14, the user's call; check in
  `lib/nfl_redzone_win.py`): fade a team that won its last game with 3+ red-zone trips and TDs on a
  third or fewer (3 * TD <= trips), 344-270 above; either team, any venue (neutral games skipped
  like every NFL storyline). Weight 1. Live: the last game from data/raw/schedule/nfl.json
  (`nfl_steady_control.last_game`) and ESPN's box `redZoneAttempts` ("TD-trips"; matched the
  play-by-play on 50 of 50 team-games in 2025), saved once per game to data/raw/nfl_redzone.json
  ({event id: {"a": [TD, trips], "h": [...]}} or null; `save()` at the end of nfl_storylines.py).
  Backfilled 2026 (`--only=fg_win`): 20 games, 12-8 for the fade. Not in the lean-size backtest.
  **Storyline "Held the ball, barely won"** (NFL, key `held_ball`, 2027-01-01, the user's ask: "a team
  with a massive time of possession but wins narrowly"; check in `lib/nfl_held_ball.py`): fade a team
  FAVORED now that had the ball 55%+ of its last game (overtime counted) and won by only 1-3. Backtest
  64-40 (ESPN box scores and spreads 2012-2025 without 2020). Weight 1. Backfilled 2026
  (`--only=held_ball`): 3-1 for the fade. Not in the lean-size backtest.
  (Test results: docs/test_results.md, "NFL: held the ball, barely won".)
  (Test results moved: docs/test_results.md, "CFB: possession patterns".)
- `site/index.html` builds its text inside single-quoted JavaScript strings:
  escape apostrophes (`\'`). `scripts/check_site_js.py` syntax-checks every
  built page in pages.yml and stops the deploy on an error, so a broken page
  never replaces the live one.
  After deploying, pages.yml also force-pushes the built `data.json` to the
  `site-data` branch (one commit, data.json only; the reason the workflow has
  `contents: write`), so a Routine that can read raw.githubusercontent.com but
  not the Pages site can fetch it. The Basketball Routine reads it: today's
  NCAAB stand-in slate as its starting game list and spread check, and the
  season records and NBA Stats/Totals rule flags for its closing summary
  (context only, never an input to the Ledger or Second Opinion).
- The pick sheet is an installable app (PWA): `site/manifest.webmanifest`,
  `site/sw.js` and `site/icons/` (copied into `_site` by `build_site.py`), with
  the manifest/icon tags and the service-worker registration in each page's
  head/body. The service worker is network-first for this site's own files, so
  pages and data.json are always fresh online and the last copy opens offline;
  bump `CACHE` in sw.js only to clear old caches.
  The first load never waits for good (2026-12-30, a stalled download on a weak
  signal left "Loading today's slate" up): `loadSlate` gives each try 20 seconds,
  shows the phone's saved copy after 4, and ends in a Try again button.
- (Test results moved: docs/test_results.md, "NCAAB, NFL, CFB: totals models".)
- **Storylines** (`scripts/nba_storylines.py`, each scoring and game-time run;
  `storylines` on each NBA game, repo-owned in `sync_ledger.py`): situations a
  story could be told about (fat and happy, jet lag homecoming, the schedule
  loss, ghost town...), 20 of ~70 tested on 2026-11-13 -- the ones where
  history leaned 53%+ one way on 50+ games or p<0.05, sometimes the opposite
  of the story (`against`). Each entry has the story's bet, its ATS record from
  2018-19 and 2021-22 to 2025-26 (both teams 8+ games) and the side history
  leans to. The card shows them in a collapsed "Storylines" box with a tally.
  Context only: never a pick, not graded, not an input to any model; frozen
  once the game has a score. NFL: `scripts/nfl_storylines.py` (2010-2025,
  2020 left out; 62 tested in two rounds, 1 at p<0.05 vs 3.1 by chance, 16 shown; the wind
  story has no allowed live forecast source, and the QB-vs-old-team table runs
  through 2025 and needs a refresh each offseason). Penalty storylines (2026-11-16, nflverse
  play-by-play 2016-2025, 2020 out): "Beat the refs too" backs a team that
  won its last game while penalized 40+ more yards than the opponent (134-102,
  56.8%, halves 59/55; home favorite 63.3%), "Help from the flags" fades one
  that won with the opponent penalized 40+ more (156-119); after a loss the gap
  means nothing; split cells beat luck (13 vs 6.3, p=0.01). Live from ESPN's box
  score `totalPenaltiesYards` (`penalty_yards`). `nfl_storylines.py --only=KEY
  DATE...` adds just those storylines to finished games (others stay frozen);
  backfilled 2026: beat_refs 7-6-1, flag_help 8-4 (fade). "Won every quarter"
  (2026-12-02, the user's ask after a quarters-won test, nflverse 2016-2025, 2020
  out): fades a team that won all four quarters of its last game, 73-48 for the
  fade (48-73 for the team, 39.7%, p=0.03; it won 56% of those games); 0-3
  quarters won were 50-51%; one of ~9 cuts, so WEAK (half weight). `qw` in
  `team_log`. Backfilled 2026 with `--only=every_quarter`. The same quarters test
  on NBA found only the close-win fade (Close call). CFB:
  `scripts/cfb_storylines.py` (FBS vs FBS, 2015-2025, 2020 left out; 53
  tested, none at p<0.05 vs 2.7 by chance, 14 shown; AP poll from ESPN's
  weekly rankings, the date is skipped until that week's poll exists; bowls,
  conference title games and FCS opponents left out). Soccer:
  `scripts/soccer_storylines.py` (big five leagues 2018-19 to 2025-26, MLS,
  Liga MX; ESPN's stored pre-match 1X2, no-vig by the power method; 55
  tested, 1 at p<0.05 vs 2.2 by chance, 4 shown, all the opposite of their
  story). NBA letdown storylines (2026-11-14, from ~85 letdown variants, none
  near the rule bar): "Spotlight letdown" fades a 5+ favorite vs a .450-or-worse
  team that won its last game on national TV and isn't on national TV tonight
  (`national()`: ESPN scoreboard broadcasts, ESPN/ABC/TNT/NBC/Prime/Peacock;
  147-114, 56.3%, p=0.047; after a non-national win 47.9%; 2025-26 was 34-34),
  and "Letdown spot" fades that favorite after any of: that national-TV win over
  a .550+ team, a win over a classic rival (`RIVALS`), a 15+ point win over a
  .600+ team, or its 3rd game in 4 nights vs a rested team (355-299, 54.3%,
  chosen after looking; skipped when Spotlight fires). Backfilled to 2026-11-12
  only (the veto started 11-13); not in the NBA lean-size backtest. "Fresh legs"
  (2026-11-14, from Hawks @ Bulls) backs a team with 4+ days since its last
  game vs an opponent on 2, at home or as an underdog: 112-71 (61.2%), every
  counted season positive, unseen 2018-19 + 2021-22 41-32 -- it would clear the
  NBA Stats rule bar, but it was found after looking at one game; 4 vs 2 as a
  road favorite went 10-12 and is left out. Backfilled to 2026-11-12: 2-1.
  Promoted the same day, at the user's request, to NBA Stats rule 68 (on
  trial; same conditions, both teams 8+ games, tonight's statsSpread for
  "underdog"); the storyline no longer fires (the past entries stay).
  `--backfill 68`: 2 games (2026-11-08 Bulls, Pistons); Clippers left alone,
  NBA Stats already had the Pelicans.
  Rules 69-70 (on trial, 2026-11-14, from the Nets 145 @ Pelicans 111 game):
  the team's last game had a closing spread within 3 (`home_spread_of`) and it
  beat or missed the spread by 20+. 69 fades it when it beat the spread by 20+
  and now faces a better-record team (by .050+): 47-25, unseen 12-8, 2024-now
  16-10; climbs 15+ 56.9% / 20+ 65.3% / 25+ 68.8%. 70 backs a home team that
  missed by 20+ when it now faces a worse-record team: 31-17, unseen 14-9, but
  2018-19 7-8 and 2025-26 3-4 (the weaker of the two). Overall a big miss or
  cover in a close game predicts nothing (48-52%); it's who's next. From ~60
  cells (2-3 at p<0.05, about luck), kept for the dose-response and both
  halves. Backfill: none (2026-11-12 76ers left alone, NBA Stats had Toronto).
  Rest grid storylines (2026-11-14; home/away rest grid: a 1-day edge does
  nothing, 2+ days helps mostly at home): "Fresh legs at home" backs a home team
  on 3 days vs a visitor on a back-to-back (117-82, 58.8%, p=0.02, halves
  54%/64%); "Tired hosts" fades a home team on a back-to-back vs a visitor
  on 2+ days (389-318, 55.0%) -- retired the same day (no longer fires) when its
  two strong slices became "Rested road favorite" (road favorite on 3 days vs a
  home team on a back-to-back, 47-32, 59.5%) and "Fresh underdog on the road"
  (road underdog on 2 days vs a home team on a back-to-back, 162-119, 57.7%,
  p=0.01, halves 55%/60%); the rest of it was 180-167. Rest does nothing for totals (16 cells, none at
  p<0.05; a 2+ day gap either way leans over 53.8%). The same rest, letdown and
  big-underdog tests on NFL, CFB, NCAAB, MLB and soccer were at chance
  (scratchpad TESTS3.md per sport): these are NBA-only effects. "Gutted home underdog"
  (2026-11-15, from Mavericks @ Cavaliers): a home underdog missing 3+ of its
  top 5 scorers (season points a game, 5+ games; players out 30+ days not
  counted; `top_scorers`) -- the story backs it, history fades it: 100-152
  (fade 60.3%, p=0.001, every counted season, unseen 48-24; road 50%,
  4+ out 49.5%, "home underdog" chosen after looking). Live, "out" is ESPN's
  injury report Out (checked until tip-off); on finished games, not in the box
  score. `nba_storylines.py --only=KEY DATE...` adds just that storyline to
  finished games, leaving their other entries as frozen; backfilled for
  2026-27: 2 games (Hornets 11-09, Cavaliers 11-14), both covered. Moneyline entries carry `implied` and `roi`, and `unit` is the
  favored bet ("to win" / "not to win"). football-data.co.uk's robots.txt
  bars ClaudeBot: don't fetch it. MLB: `scripts/mlb_storylines.py`
  (2015-2025, 2020 left out; Retrosheet event files for game context, closing
  moneylines from SportsbookReviewsOnline to 2021 and ESPN core odds after;
  46 tested, 1 at p<0.05 vs 2.2 by chance, 4 shown: Rust, Split the
  doubleheader, Ace vs ace dog, Extra-innings hangover). Live it reads ESPN's
  probable starters, so a late pitching change can change what fires. NCAAB:
  `scripts/ncaab_storylines.py` (games with an AP Top 25 team, 2015-16 to
  2025-26, 2020-21 left out; 79 tested, 5 at p<0.05 vs ~4 by chance, 26
  shown -- the user asked for 20+ at the same bar; several are slices of one
  effect, ranked teams covering 47.3% in the other team's gym; Nail-biters
  and Home skid are WEAK).
  "Lockdown at home" (2026-11-23, from Magic @ Wizards): backs a home team whose
  last two opponents averaged 7+ under the league's points a game, season to date
  (`league_ppg`; both teams 8+ games): 791-671 (54.1%, p=0.002), every counted
  season positive, halves 55.5%/53.0%; on the road 52-53%. Checked apart from
  the momentum rules (51-54/57/60/62) before adding, at the user's request: ~54%
  whether or not the team covered or won its last two (no momentum at all 53.5%),
  and a logistic fit with streaks, ATS form, margin, win %, spread and rest left
  it at p=0.003; vs what those opponents usually score it's weaker (p=0.04).
  Pairing it with a road team that won on hot threes added nothing. Backfilled
  for 2026-27 (`--only=lockdown`; Nov 22 added before that slate was graded):
  8-17 on the season's graded games at backfill.
  "Road-weary host" (NBA, key `road_weary`, 2026-12-11, the user's call, from the travel
  scenarios above): fade a home team that played 8+ of its last 10 games on the road (as
  the scores archive lists home/away; both teams 8+ games). 130-91 for the fade (58.8%),
  2018-19 and 2021-22 to 2025-26, neutral sites out, halves 62/56, no losing season; a
  cliff (7 of 10 is 51.4%), so WEAK (half weight). Backfilled 2026-27
  (`--only=road_weary`): 2-1 (11-18 Thunder, 11-27 Celtics hit; 11-12 Wizards miss);
  first live game 12-11 Spurs @ Celtics. Not in the lean-size backtest.
  Neutral sites (2026-12-12, the user's call after the Cup final at Hinkle Fieldhouse had
  Lockdown at home, Road-weary host and Friday night lights on it): NBA storylines about
  home or road (`HOME_ROAD_KEYS` in nba_storylines.py: second battle, body clock, dog days,
  jet lag, schedule loss, Friday, home/road rest, leaky, lockdown, road-weary, gutted) don't
  fire at a neutral site -- their backtests had a real home team. Neutral = the slate game's
  `neutral`, ESPN's scoreboard `neutralSite` (`tonight_games`) or data/raw/neutral_sites.json.
  The 12-11 Spurs @ Celtics entries were removed (lockdown hit, road_weary miss, friday hit);
  11-07 Nuggets @ Pacers (Mexico City) had none.
  Contested vs open shots (2026-12-15, the user's ask; scratchpad contested/):
  `scripts/archive_nba_contested.py` saves NBA.com's shooting by closest defender (very tight 0-2 ft,
  tight 2-4, open 4-6, wide open 6+; FGM/FGA/3PM/3PA) per team per game day to
  `data/raw/nba_contested/<season>.json` (stats.nba.com `leaguedashteamptshot`, one day at a time,
  browser headers via curl_cffi, no robots.txt; a few games have almost no tracking and are skipped
  under 50 shots). Backfilled 2018-19 and 2021-22 to 2026-12-14; not in any workflow yet. Test on
  15,158 team-games: shot-making luck (FG points minus the league's % for each shot's range and type)
  decides covers in the game (net +10 covered 86%, -10 14%) but doesn't carry over (next game r 0.07;
  wide-open 3P% r 0.02), while shot quality and open-shot share do (r 0.8 / 0.4). ATS 10 of 125
  fifths at p<0.05 vs 4 by a game shuffle (95th 9), nearly all one effect: the shot-quality /
  open-shot matchup (season expected points per shot of a team's offense plus what the opponent's
  defense allows, minus the reverse; ranked within season): top 5% 383-294 (56.6%), top 10% 743-609,
  every season 2018-19 to 2024-25 positive, but 2025-26 108-112 and 2026-27 19-22 (top 10%). Totals
  3 of 60 vs 3 (overs 50.7%): nothing. Context; nothing added.
  Top 5 vs bottom 5 (the user's follow-up): each team's season-to-date open-shot share and shot quality
  (expected points a shot), offense and defense ranked among the 30 that day: the top-5 offense vs a bottom-5
  defense 184-148 open-shot share (188-174 shot quality); top 5 either end vs bottom 5 either end 631-529 /
  604-539; home vs away no different; as a favorite open-shot top 5 either end 417-333. Standout: a FAVORED
  team whose offense is bottom 5 in shot quality vs a defense bottom 5 (allows the best looks) 145-89, as an
  underdog 66-80 (about 80 cuts, found after looking).
  **NBA Stats rule 73** (2026-12-15, the user's call: "Nba stat"; `lib/nba_shot_quality.py`): back that
  favored team (tonight's statsSpread; both teams 10+ games). xpps = each shot at the league's % for its
  closest-defender range and 2/3 this season to the day before (live code; the test used the full season's),
  over FGA, games under 50 FGA skipped; a team's figure is its games' average this season (5+ with data, 8+
  played to be ranked; offense = its shots, defense = its opponent's shots that night); 28+ teams ranked.
  Replay of the live code at closing spreads: 136-88 (60.7%) on 2018-19 and 2021-22 to 2025-26, unseen
  2018-19 + 2021-22 42-35 (54.5%), 2024-25 and 2025-26 39-26, 2021-22 15-16; below both bars, on trial at
  the user's call (like NBA Totals 25). Checked until tip-off, then frozen (the game's existing statsRules);
  no pick when the archive is missing or behind (it must have the last night with 3+ games: Cup semifinal
  and final nights aren't regular season on NBA.com and are saved empty). `archive_nba_contested.py` now
  runs in each scoring run (4-minute cap, not counted as a failed step; stats.nba.com does not answer
  GitHub's machines: every run times out, nothing was saved from 12-15 to 12-29 until it was run from a
  Claude session on 12-30, so run it there), reads last night's games from 5 AM ET and re-reads a day saved empty in the last 3 days (12-14
  had been saved empty before NBA.com posted it). Backfilled 2026-27 (`--backfill 73`, which now passes
  statsSpread like the live run): 8 games, 2-6. Added to existing picks: 11-12 Pistons (lost), 11-20 Bulls
  (lost), 11-23 Lakers (won). New picks, 1-4: 11-30 Pistons won; 11-18 and 11-21 Celtics, 12-10 Lakers,
  12-13 Pistons lost. 11-24 and 12-14 Celtics left alone (NBA Stats had Washington).
  (Test results moved: docs/test_results.md, "NBA: missing bigs, guards, wings; rebounders vs threes".)
  Other sports checked the same day: NFL and MLB skip neutral games outright; CFB and
  NCAAB treat a neutral site as its own `site` (ESPN's flag), so their road/home stories
  can't fire there (42 NCAAB and 3 CFB neutral games with storylines: none home/road);
  soccer's one venue story (MLS midweek road) has fired once, at a normal ground.
  "Board revenge" (NBA, key `board_revenge`, 2026-12-09, the user's call, from
  Magic @ Pistons 11-29: Detroit won the first meeting 104-86 with the boards even,
  Orlando then out-rebounded Washington 52-37 while Detroit was out-rebounded 49-52
  by Milwaukee, and Orlando won the rematch 108-101 as a 3.5-point dog, 51-31 on the
  boards): back a team that lost the last meeting this season (not its last game),
  won the boards by 10+ in its last game, while tonight's opponent lost the boards
  in its own last game (`reb_margin`: players' rebounds summed, BoxCache). 170-131
  (56.5%), 2018-19 and 2021-22 to 2025-26, both teams 8+ games; every season but
  2024-25 (21-23) positive; home/road and favorite/underdog all 56-58%; opponent
  out-rebounded by 10+ too 60-41. It needs the lost meeting (the same edges in any
  game 51.8%); the boards being even in that meeting (the user's first idea) went
  70-82. One of 11 stats tried (assists about as good; turnovers, threes, free
  throws nothing), so WEAK (half weight). Backfilled 2026-27 (`--only=board_revenge`):
  4-1 (11-14 Heat, 11-18 Jazz, 11-25 Rockets, 11-29 Magic hit; 11-28 Hornets miss).
  Same study: money % 5/7/10+ over bet % (Action Network, NBA 2023-24 on, NCAAB
  2024-25 on, NFL 2023 on) was 49-53% ATS everywhere; nothing added.
  (Test results moved: docs/test_results.md, "NBA: money over bets, hot underdogs, groove, size, makeup of good teams, deep teams, collapses, momentum".)
  (Test results moved: docs/test_results.md, "NBA: closest past games, shooters out, shooting number".)
  **NBA Stats rule 74** (2026-12-19, the user's call: "Nba stat", "Push as nba stat"; "hard-win" family with
  2, 9, 56, 63, 66): fade a team on the second night of a back-to-back that won last night while out-shot --
  its blended shooting % (eFG, a made three = 1.5) under the opponent's in that game (`BoxCache.efg`: the box
  score's team `fieldGoalsMade-fieldGoalsAttempted` and threes, saved as `fg` in nba_player_points.json; older
  entries are fetched again once, when needed); both teams 8+ games, `ALLOWED_REST` b2b only. Record 131-86
  (60.4%) on 2018-19 and 2021-22 to 2025-26 (the shooting-number test above, shots from the contested-shot
  archive, not the box score), unseen 2018-19 + 2021-22 38-29 (56.7%), 2024-25 20-21 the one losing season,
  2025-26 26-13; faded team at home 55-40, on the road 76-46; a 10+ favorite 8-8 (not cut: too few). Below
  the 61% bar (it clears 55% unseen), on trial at the user's call like rule 73 and NBA Totals 25. With a day
  off the same win is 381-391, so the back-to-back is needed. Backfilled 2026-27 (`--backfill 74`): 8 games
  qualified, 3-3 on the six it went on. Added to existing picks: 11-05 Warriors (won), 11-07 Trail Blazers
  (lost), 12-02 Nuggets (lost). New picks, 2-1: 11-17 Trail Blazers and 11-18 Jazz won, 11-11 Jazz lost.
  11-14 Pistons and 12-16 Raptors left alone (NBA Stats had the other side). The slates were put back in
  their layouts with only the stats fields changed.
  (Test results moved: docs/test_results.md, "NBA: neural networks, trap games, missing starters, stars out, underdog big covers, favorite off a big win".)
  **NBA Stats rule 75** (2026-12-19, the user's call: "Nba stats add"; "big-win letdown", its own family): back an
  underdog of 1+ (tonight's statsSpread) that won 3+ of its last 5 games when the favorite's last game was a win over a
  team at .600+ going into it (8+ games played then, `season_record` to that date); both teams 8+ games, any rest. Record
  194-133 (59.3%) on 2018-19 and 2021-22 to 2025-26 at closing spreads (the study above, not a replay of the live code),
  unseen 2018-19 + 2021-22 62-48 (56.4%), 2024-25 and 2025-26 67-47, 2021-22 25-26 the one losing season; below the 61%
  bar (it clears 55% unseen), on trial at the user's call like 73, 74 and NBA Totals 25. Depends only on past results and
  statsSpread (frozen at tip-off), so nothing special is kept after the start. Not at a neutral site (the user's call the
  same day, "exclude neutral site games", after the backfill put it on the 12-11 Cup final: a title game isn't a letdown
  spot): `neutral` in evaluate_game = ESPN's `neutralSite` tonight or the event id in data/raw/neutral_sites.json
  (`neutral_ids()`; Cup semifinals, the final and games abroad). The 194-133 wasn't re-run without neutral games (that file
  only covers 2026-27; a handful of games at most). Backfilled 2026-27 (`--backfill 75`): 13 games qualified, 3-5 on the
  eight it went on. Added to existing picks, 3-1: 11-17 Trail Blazers, 11-22 Bulls and 12-01 Raptors won, 12-07 Heat lost.
  New picks, 0-4: 11-11 Warriors and Thunder, 12-02 Grizzlies, 12-08 Hawks lost (the 12-11 Celtics pick on the Cup final,
  a win, was taken back off). Left alone (NBA Stats had the other side; rule 75's side went 2-3): 11-06 Pelicans, 11-30
  Lakers, 12-13 Nets and Pacers, 12-16 Warriors. The slates were put back in their layouts with only the stats fields
  changed.
  Losing-record underdogs only (the user's call the same day, after asking why the winning Celtics were a pick: "this
  should apply to teams with losing records"; `team_w < team_l` going in; scratchpad dog10/losing.py): 64-42 (60.4%) on
  2018-19 and 2021-22 to 2025-26, halves 31-21 / 33-21, unseen 21-16, 2024-now 24-17, 2021-22 8-10 and 2025-26 9-12 the
  losing seasons; about a third of the games at the same rate (a .500+ underdog in the spot was 130-91, 58.8%). Inside it
  .400-.499 48-24 and under .400 16-18 (not cut: small). It needs the form part: a losing-record underdog that won 0-2
  of its last 5 vs the same favorites 197-191. Rule 75 was taken off this season's .500+ underdogs (the files put back
  as before the backfill): 11-11 Warriors and Thunder, 12-02 Grizzlies, 12-08 Hawks (all lost; no NBA Stats pick again),
  11-17 Trail Blazers (won; stays on rule 74), 12-07 Heat (lost; stays on 20/21/24/28). Left: 11-22 Bulls (4-11) and
  12-01 Raptors (8-11), both won, both on games that already had a pick: 2-0.
  Not under .400 either (the user's call the same day: "exclude under .400"; `team_w >= 0.4 * games`): the rule is
  now an underdog at .400-.499. 48-24 (66.7%) on 2018-19 and 2021-22 to 2025-26, halves 24-12 / 24-12, unseen 16-8,
  2024-now 18-8, every season positive (9-3, 7-5, 8-4, 7-4, 12-4, 5-4); about 12 games a season, and both record cuts
  were chosen after looking (under .400 16-18, .500+ 130-91), so optimistic. Rule 75 came off 11-22 Bulls (4-11; won;
  stays on rules 47 and 57). Left: 12-01 Raptors (8-11, won, already a pick on rule 51): 1-0.
  "The numbers say under" (CFB, key `model_under`, 2026-12-06, the user's ask
  after the Poisson study): the first TOTALS storyline. A points-based Poisson
  model of this season's FBS scoring (`poisson_total` in cfb_storylines.py,
  from the season rows the script already loads; both teams 3+ games, neutral
  sites even) 9+ points BELOW the opening total (slate `lineMove.total[0]`, else
  pickcenter's opener) -> the story says under. Backtest 2023-2026 (ESPN
  openers): 51-16 at the open, 44-23 at the close (replaced in the 2026-12-06 audit: weeks 1-10, 18-9); unders
  were chosen after seeing the split. The entry has team None, says "under",
  unit "total", leans None (kept out of the side tally, donut, lean buckets
  and veto); storyline_records.py grades it under vs gameTotal (older slates:
  `line`, the archived close); the card says "vs the total at kickoff".
  `cfb_storylines.py --model-under [DATE...]` adds just this one to finished
  games: 2026 backfill 12 games, 7-5. Regular season only (no bowls, no
  conference title games), so it's mostly a next-season thing.
  "Close call" (2026-12-01, the user's ask after UCLA @ Michigan: Michigan won
  18-16 in 3OT while outgained, then lost 45-0 at Ohio State): fades a team that
  won its last game by 3 or fewer or in overtime. From a "lucky win" test in six
  sports (scratchpad lucky/): NBA fade 647-531 (54.9%, p<0.001; skipped when
  Escape artists fires), wins by 4-6 50.4%; winning while out-shot (worse eFG)
  by 4+ was exactly 50%, so it's the close finish; NCAAB (`ncaab_storylines.py`,
  the team's actual last game, tonight an AP-set game) fade 644-562 (53.4%,
  p=0.02). CFB (2017-25: won by 1-3 48.9%, outgained 49.6%, outgained +
  turnovers +2 47.8%, OT 49.3%), NFL (won by 1-3 50.5%, outgained 49.3%, outgained + turnovers +2
  49.8%, OT win 41.8% on 110), MLB (outhit, 1-run, extra innings: at the
  moneyline's implied %) and soccer (fewer shots on target: at the implied %)
  showed nothing, so no storyline there. `ncaab_storylines.py` takes `--only=KEY`
  too. Backfilled 2026-27 with `--only=close_call`: NBA 15-16, NCAAB 10-5.
  "Overtime hangover" (NBA, key `ot_win`, 2026-12-11, the user's call: "add the OT win
  fade as a storyline"): NBA overtime wins were split out of Close call so a game isn't
  counted twice; NBA Close call is now regulation wins by 1-3 (fade 409-344, 54.3%,
  halves 52/57) and Overtime hangover fades a team that won its last game in OT, 0-2 days
  off, escape-artist games left out: 175-116 (60.1%), halves 59/61 (2018-19 and 2021-22 to
  2025-26, both teams 8+ games; any rest 189-131; back-to-back 39-18; vs a better record
  83-36, which is also NBA Stats rule 2; vs an equal or worse record 92-80). Weight 1.
  This season's 8 NBA Close call entries on OT wins were re-keyed (`--only=ot_win`):
  fade 5-3. NCAAB Close call is unchanged.
  "Early grudge" (NBA, key `early_grudge`, 2026-12-11, the user's call, from the
  all-factor combination search): back a team in games 9-20 of its season that lost the
  last meeting this season with tonight's opponent by 15+; skipped when The second battle
  fires (lost within 10 days, home tonight). 47-29 (61.8%) on 2018-19 and 2021-22 to
  2025-26, every season positive (2025-26 7-7); 63-37 with the second-battle games. A
  cliff (games 21-30 44.5%; losses by 5-9 46.9%) found in a big search, so WEAK (half
  weight). Backfilled 2026-27 (`--only=early_grudge`): 12-4 (11-06 Wizards has no line).
  "Slump meets a short bench" (NBA, key `short_bench`, 2026-12-11, the user's call: the
  slump spot from the cover-by-10+ deep dive): back a team that missed the closing spread
  in each of its last 3+ games with a line (`ns.home_spread_of`, pushes skipped) vs an
  opponent that used 8 or fewer players for 10+ minutes in its last game
  (`BoxCache.rotation`). 230-156 (59.6%), 2018-19 and 2021-22 to 2025-26, both teams 8+
  games, halves 60/59, 2018-19 23-24 the only losing season; climbs with the short bench
  (7 players 31-13, 8 198-142, 9 51.8%, 10 49.5%). Weight 1. Backfilled 2026-27
  (`--only=short_bench`): 10-3.
  "The star is back: sold 7" (NBA, key `star_back_sell7`, 2026-12-11, the user's call:
  "add the rule 72 sell 7 as a storyline"): on every star_back game, the team that lost
  its last game at its spread minus 7 (`sell_entry` in nba_storylines.py: `sell`, `line`,
  `price` from lib/altlines.alt_price, `breakEven`, `roi` at +241). Replay 144-263 (35.4%
  vs 29.3% needed), +21.2% at the model's prices, but every game sold 7 was -1.7% at those
  prices, so about the same edge as the posted spread. The first storyline graded at an
  alternate line: storyline_records.py takes `sell` off the cover margin. Weight 0 and no
  lean (the same games as star_back, already in the tally), so out of the tally, donut,
  lean buckets and agreement rows; the card tags it "not counted" (`r.sell` branch in the
  Storylines list). Kept as it was once a game tips off, like star_back. Backfilled 2026-27
  (`--only=star_back_sell7`): 6-11, +$346 at +241.
  Live records: `scripts/storyline_records.py` (after scoring, each run)
  marks each storyline on a finished game `result` hit/miss/push for the
  story's bet (ATS at the slate's line, NBA at statsSpread; soccer/MLB the
  moneyline) and totals them in `data/storylines_record.json`; each script
  adds those to its backtest record (`lib/storyline_live.py`), so records,
  % and the side history leans keep updating (`live` shows the part since
  going live). This season's finished games were backfilled on 2026-11-13
  (`--include-final --backfill`, NBA `--backfill`). Tally weights (the
  user's choice, `weight`): 2 for `STRONG` (the comeback-win fade -- NBA/NFL
  escape artists -- NBA jet lag, MLB rust; CFB held on dropped to 1 in the
  2026-12-06 audit), 0.5 for `WEAK` (NBA body clock; NFL short week after OT,
  night owls, 1 PM body clock; plus the audit's list below), else 1.
  NBA jet lag homecoming fires only with 0-2 days off (2026-12-06, the user's
  call after it fired on the Wolves with 3 days off; 2021-22 to 2025-26: 1 day
  off 55-39, 2 days 25-10, 3+ days 9-10); its backtest record is now that
  span's 0-2-day games, 80-49 (the old 102-68 had 2018-19 games that couldn't
  be split by rest). Past entries stay as frozen, so its live record keeps them.
  The same day, at the user's request, it was promoted to NBA Stats rule 71 (on
  trial; both teams 8+ games, any trip of 3+ road games ending 2+ zones west,
  0-2 days off; 80-49, every season 2021-22 to 2025-26 positive, 2024-now
  36-16; 2018-19 not replayed) and the storyline no longer fires. `--backfill
  71`: 4 games (11-13 Bucks, Cavaliers; 11-18 Hawks new picks; 12-02 Lakers
  added to rule 62).
  The NBA/NFL/NCAAB Stats and NBA Totals rules tables add an "All in" column:
  backtest W-L (`backtest_wl` in build_site.py) plus this season.
  Each sport's section has "Storylines — does a bigger lean do better?"
  (backtest per sport in `lib/storyline_buckets.py`, this season's finished
  games from `storyline_strength` in build_site.py, and the two all in; buckets
  of the card's weighted net lean 1 / 1.5-2 / 2.5-3 / 3.5+; ATS, MLB and soccer
  by winner), and each card's Storylines summary shows the game's net lean and
  that bucket's all-in record (`storyNet`/`storyBucketRec` in site/index.html),
  and the agreement table has rows for storylines leaning with/against your
  pick (`sl` on your plays). NBA backtest by net lean (recomputed after the
  2026-12-06 audit): 53.1% / 58.6% / 63.8% (2.5-3) / 73.5% (3.5+, 49 games);
  NFL 54.4 / 59.6 / 69.6 / 4-3; CFB 54.5 / 59.2 / 14-9 / 3-2; NCAAB 51.9 /
  52.4 / 57.1 / 59.4 (mostly home court stacked) -- optimistic, since each
  storyline was kept for leaning and the audit's cuts were chosen on the same
  seasons. Best NBA pairs (20+ games, in-sample):
  ghost town + quiet giant 19-6, payback + prodigal 18-6, schedule loss +
  second battle 56-37.
- **NFL Stats rule 11 / storyline "Lucky favorite"** (2026-12-06, the user's call
  after their Browns +10 pick: "add it as a storyline ... and NFL Stats"):
  back a home underdog of 3+ when the road favorite won 2+ of its last 3 games
  while gaining fewer yards than the opponent in those wins, and the home team
  has no important player Out/Doubtful (QB1, RB1, WR1, TE1 by usage over its
  last 4 games from data/raw/nfl_player_box.json; starting LT from ESPN's depth
  chart, remembered 16 days in data/raw/nfl_left_tackles.json). One check,
  `lib/nfl_lucky_fav.py`, feeds both. Backtest (nflverse 2016-2025 without
  2020: play-by-play yards, injury reports, depth charts, closing spreads):
  19-9 (67.9%), 2016-19 9-6, 2021-25 10-3, spread 7+ 5-1. Found after trying
  many versions, so optimistic. What the test showed: the favorite's own
  injuries added nothing (priced); "outgained in 2 of 3" with only one of them a
  win (the Bengals' spot that day) was 15-15; a road dog vs the same favorites
  21-32; a home dog under 3 1-8. Injuries come from the game's `injuries`
  (starter_out.py, which runs after NFL Stats in the scoring run, so the
  previous hour's report); unknown = no pick. Rule 11 is added only before
  kickoff (`started` from ESPN's scoreboard) and kept after. Backfilled 2026
  (`nfl_stats_signals.py --backfill-lucky DATE...`, `nfl_storylines.py
  --only=lucky_fav`): 11-27 Broncos @ Steelers (Steelers 27-5); games before
  11-19 have no saved injuries, so none there. `nflStatsBackfill` marks it.
- **Looseness audit (2026-12-06, the user's ask after jet lag fired on the
  Wolves with 3 days off; then "fix everything and update everything including
  picks").** Every live rule and storyline was replayed from its live code on
  past seasons at the closing line and split by what its story says should
  matter (rest, days since the trigger, home/road, spread, season stage). A
  slice was cut only when the story predicts the fade there, the replay was
  ~50% or worse with enough games, and ideally both halves agreed; the new
  records are the replay of the tightened rule (chosen after looking, so
  optimistic). Scripts and full tables: scratchpad audit/ (not in the repo).
  Each change is marked `# 2026-12-06 audit:` in the code. This season's
  entries that no longer qualify were REMOVED from the slates (model picks
  and storylines; the user's own picks untouched); nothing was added.
  - NBA Stats: 44/45 not when the revenge team is on a back-to-back (45 was
    6-15 there); 65 spread within 2.5 (3-3.5 went 34-32); 63 not when the faded
    team is a 10+ favorite; 9 before game 60; 2 and 70 0-2 days off. On trial
    with replay records ("below the bar in the 2026-12-06 audit"): 17, 20, 21,
    24, 28, 54, 64, 68. Other records corrected to the replay. A retired rule
    could still pick (67 was in RULE_NAMES and RETIRED): the filter now checks
    RETIRED. Removed: 11-09 Grizzlies @ Raptors rule 65 entry (pick kept on 36/37).
  - NBA Totals: 3 not when the home team is on a back-to-back; 14 only when the
    road blowout was 2 or fewer days ago (3+ days 1-5); 16 spread 3.5+; 23 home
    team 2-3 days since its last game; 25 not when both teams have 3+ days
    since their last game (13-26, every season). 22 kept, replay 97-71.
    Removed: 11-02 Raptors @ Clippers, 11-14 Pistons @ Heat, 11-15 Lakers @
    Suns (won), 11-18 Hawks @ Thunder (lost), 12-06 Suns @ Rockets and Bucks @
    Jazz (rule 25); 11-14 Mavericks @ Cavaliers kept on rule 16.
  - NFL Stats: 2 only when the upset was 8 or fewer days ago; 5 weeks 1-12;
    10's fade side needs 7+ games with a line (`ATS_MIN_FADE`). 1, 2, 4, 5, 6,
    10 are on trial: each was about 50% on the seasons before it was found
    (2010-16; R1 2010-19 79-78). The five picks it removed (10-18 Titans,
    10-25 Dolphins, both covered; 11-08 Eagles, 12-06 Chargers, both lost;
    12-06 Cardinals, removed mid-game) were all put back at the user's request
    the same night, as made before kickoff (`KEEP_PICKS` in
    nfl_stats_signals.py: never re-checked); the new limits apply from then on.
  - NBA storylines: close_call rest <= 3 (4+ days 22-27); escape rest == 2;
    running_fumes rest <= 2; holiday 0-1 days off (a letdown right after the
    Christmas game, not the holiday); leaky both rest <= 3; quiet_giant both
    teams 11+ games; payback only when the blowout was 30+ days ago; ghost_town
    only when the star has been out 2-3 straight games. letdown, fat_happy,
    prodigal and steady replay ~52% (letdown's national-TV reason never fires:
    spotlight takes those games) but were 40-17 live this season: kept at half
    weight (WEAK) with replay records (the user's call, my recommendation).
  - NFL storylines: ot_short 5 or fewer days; heartbreak home only; every_quarter
    weeks 1-6; frozen_tundra retired (it wasn't the cold: 45F or colder 61-57);
    WEAK: bye_rust, west_night, hidden_gem, flag_help.
  - CFB storylines: fell_out underdogs only (favorites 92-92); ats_cold underdogs,
    not vs a team off a bye; cold_nov never in a dome; fifty_win only after a
    50-point win over an FBS team; held_on weight 1; model_under weeks 1-10,
    record now the 2023-25 replay at the close 18-9 (the old 44-23 included the
    2026 games its side was chosen on).
  - NCAAB storylines: close_call and steamroller ranked teams only; revenge,
    payback, ot_loser only when the team played within 6 days; midweek_road not
    when the home team is off 7+ days; hostile_gym not Dec 15-Jan 3 (empty
    campus); after_dark retired; WEAK: rust, holiday_fav, poll_riser,
    mte_hangover (home_skid already was).
  - MLB: rust 30+ day layoffs and only when the faded team played yesterday;
    ace_vs_ace no underdog at +160 or longer; extra_hangover retired (lost after
    the 2020 extra-innings runner rule). Soccer: cup_120_midweek needs real extra
    time (League Cup / Coupe de France ties go straight to penalties) and 3-4.5
    days since; beach_vs_desperate only vs a team in the drop zone;
    intl_break_fav WEAK, no Friday kick-offs; mls_midweek_road WEAK.
  - `lib/storyline_buckets.py`'s "bigger lean" backtests were recomputed with
    the storylines as they now fire, and `STACKED_BACKTEST` (2+ rules agree)
    too: NBA Stats 313-120 (72.3%, 2018-19 and 2021-22 to 2025-26, in-sample;
    one-family picks 62.7%; rule 50 not replayed), NFL Stats 86-43 (66.7%,
    2010-2025 without 2020; 2010-16, before the rules were found, 33-29).
- NBA and NFL Stats only pick regular-season games, and NBA Stats only reads
  the current season's games from the growing scores archive.
- `curl_cffi` is pinned in `requirements.txt`; bump it deliberately.
- NCAA basketball: when no Routine has written the day's slate,
  `scripts/auto_slate.py ncaab` (every scoring run) builds it from ESPN's
  default scoreboard -- the games involving an AP Top 25 team, the Basketball
  Routine's scope and the feed the grader reads -- with lines from ESPN's
  pickcenter, marked autoSlate so a Routine's slate still replaces it.
  `archive_lines.py` keeps NCAAB opening/closing lines too.
- NCAAB Ledger inputs: KenPom is paywalled, BartTorvik's robots.txt bars
  ClaudeBot and TeamRankings errors, so the Basketball Routine skipped every
  NCAAB game "no-data" on 2026-11-06. `scripts/archive_ncaab_ratings.py`
  (each scoring run; fetches at most once a day after 8 AM ET, plain request,
  allowed by robots.txt) saves Sports Reference's ratings page to
  `data/raw/ncaab/ratings/<date>.json`, plus last season's final once
  (`final-<season>.json`): MOV (= PD/g) and adjusted ORtg/DRtg per 100
  possessions with ranks, and the Ledger's inputs with its early-season rule
  already applied (`ledgerMov`, `ledgerORtg`/`ledgerDRtg` and their ranks
  among `ledgerN` teams; 0 games = last final, first 10 = 50/50 blend). The
  Routine and the research check read it through raw.githubusercontent.com.
  Sports Reference names schools its own way (Connecticut, Mississippi,
  Louisiana State, Miami (FL)). Don't fetch sites that block bots.
- NCAAB Stats (`scripts/ncaab_stats_signals.py`, rules in `scripts/lib/ncaab_stats_rules.py`)
  patches picks onto the NCAAB slate each run, like NBA/NFL Stats, but has no
  active rules: Rule 1 (back a team after a loss where the opponent out-shot it
  from three by 25+ points of 3P%) replayed at 58.7% on 2018-19 to 2025-26 and
  was retired on 2026-11-03 under the same 61% bar; the NBA rules translated
  to college and 2,100 college combinations didn't clear it either (AP Top 25
  games, ESPN core-odds closing lines). The step still runs and can take new
  rules. Each team's previous game comes from ESPN's team schedule and its box score.
- **Hand-entered data is the last resort** when a feed doesn't deliver: the
  pick sheet's "Enter data by hand" page (`site/manual.html`) opens a
  `data <sport> YYYY-MM-DD` issue; `.github/workflows/data-intake.yml` runs
  `scripts/intake_manual.py` to merge it into `data/manual/<sport>/<date>.json`
  (format in `scripts/lib/manual.py`) and starts a scoring run. Those values
  win over ESPN everywhere: `apply_manual.py` (first step of every scoring
  run) puts games and lines on the slates, building a slate when none exists,
  and re-grades edited ones; `fetch_scores.py` writes the finals into the
  scores archive; NBA/NFL Stats read the box-score facts for their rules.
  Don't edit `data/manual/` on the user's behalf unless they ask.

- **Storyline veto: REMOVED 2026-11-16 (the user's call: storylines weren't
  doing much better than the models).** `STORY_VETO_FROM = None` in
  `build_site.py`, so `story_vetoed` is always false and every model pick
  counts again, Nov 13-15 included (the 20 benched picks went 12-8); no
  note on the page (removed 2026-11-18 at the user's request). The code below is kept
  and comes back by setting a date. What it did while it ran:
- **Storyline veto (the user's call, 2026-11-13):** from `STORY_VETO_FROM`
  in `build_site.py` on, a model's side pick (Ledger, Second Opinion, Trend,
  Blowout, NBA/NFL/NCAAB Stats) on a game whose storylines' weighted net lean
  (`storyline_buckets.net_toward_home`, the frozen pre-game tally) points the
  other way sits out (`story_vetoed`): it's left out of every record on the
  page -- scoreboard, by-sport, plays/tiles/charts, rule records, stacked
  rows, the agreement table -- and the pick log shows "Sat out" with what it
  would have done (`sx`/`sxa`/`sxm`); on cards the model's badge shows "Sat
  out" instead of its pick (`satBadge`), it's left off the sides line, and a
  "Sitting out" note explains (`vetoLine`)
  and a "sat out" chip. Each card also lists the models on each side with
  their season win % in that sport (`sidesLine`: ATS, soccer moneyline, from
  `DATA.bySport`, so veto-aware). Your own picks always count; NBA Totals (not a side)
  are unaffected; picks before that date are unchanged. Reason: model picks
  with the storylines went 35-17 and against 31-40 that season to date. The
  slate files keep every pick and `score_slate.py` still grades it; only the
  page's records apply the veto, and the scorecard has a note saying so.

## New Claude: a stand-alone model for the NBA and college basketball

(2026-12-20, the user's call: "I want this to be a new model for NBA and college ball ... no context ...
forget everything we have done, just use these instructions", then "add New Claude as model name to page".)
`docs/models/new_claude.md` holds the whole model: the user's own Steps 1-3 (find the day's games; NBA
research: lines at two books with the opener, injury and rest news, team context, situational statistics for
both teams in every game -- back-to-backs, after a win / loss, home / road -- and props; then pick 0-3 NBA and
0-3 college bets, men's and women's combined, across spreads, totals and player props, only with a concrete
reason the line is off, each with a confidence and anything to recheck 60-90 minutes before tip). Step 2B
(college research) was not in what the user sent; it is Step 2 turned to college and can be replaced with
their text. A run is a FRESH session that reads only that file and the web: it must not read the slates,
rules, storylines, other models' picks or the user's picks, and nothing here feeds it. Sites that refuse
automated readers (TeamRankings, Basketball-Reference, BartTorvik, KenPom, the Action Network website) are
skipped, though the user's text names some of them.
- Output: `data/newclaude/<date>.json` ({date, generatedAt, sections {nba, college: {games, note}}, picks
  [{league nba|ncaam|ncaaw, kind spread|total|prop, away, home, time, team | side | player + stat, line, odds,
  book, open, confidence, reason, situational, recheck, notes, sources}], research [one row a game]}). The
  model never grades itself.
- Grading: `scripts/grade_newclaude.py` (scoring run, after grade_props.py) finds each pick's game on ESPN's
  scoreboard for its league (NBA, men's or women's college, `groups=50`; saved as `eventId`; the games need
  not be on our slates, and women's college never is) and, once final, writes awayScore / homeScore, result
  (W / L / P; "void" for a prop when the player didn't play), profit ($100 at the stored price, -110 when
  none) and a prop's `actual`.
- Page: build_site.py `newclaude_plays` adds its picks to DATA.plays -- spreads `w: "nc"` (no moneyline;
  no `x`, see "One record" below), totals `nctotal`, props `ncprop` (tl / tr / tp, like NBA Totals and your props), sport nba /
  ncaab / `ncaaw` (label NCAAW, in `ORDER`) -- so "New Claude" (`WHO`, color `--nc`) has a Scorecard tile,
  chart lines, pick-log rows (confidence chip `ncCf`, the reason as "why") and a Slate results row, and is in
  the Models filter (`isTotW` / `isPropW` in site/index.html now cover every totals / prop play type).
  `newclaude_day` -> `newClaude` in slate payloads (SLATE_KEYS): the "New Claude" box above the league
  sections (`ncHtml`, `#newclaude`, jump chip): each pick with line, price, book, confidence, reason,
  situational line, the recheck warning until graded, sources and its result; then a folded table of every
  game it researched. A pick on a slate game (`gid`) also shows as a badge with the other models (`ncBadge`).
- It is not an input to anything else: not in the mix donut, lean meter or sides line.
- Your bets on its picks (2026-12-20, the user's ask: "place bets for me on picks made by New Claude whether I
  agree or go the other way ... and count towards You"): every ungraded pick in the New Claude box has a "Your
  bet" row (`ncBetRow` in site/index.html): With it | Against it, then your line, odds (blank = -110) and stake,
  starting at the model's line (against: the other team at the opposite spread, or the other side of the total
  / prop, at -110). Pending in the browser as `pendingNc` {pick key: {way, line, odds, units} or "none"}, sent
  as `ncBets` in the picks issue. `lib/newclaude.py`: `pick_key` (league|kind|the two teams sorted|team or
  player:stat) and `user_bet` (your bet in the pick's own shape). intake_picks.py saves it under `ncBets` in
  `data/mypicks/<date>.json` (locked once the pick is graded or ESPN calls the game final; a picks issue with
  only `ncBets` is taken on a day with no slate); grade_newclaude.py grades those with the same function
  (`grade_dir` over data/mypicks). build_site.py `nc_bet_plays` adds them to DATA.plays as `w: "myprop"` with
  `nc` = with / against, so they count in You exactly like your props (profit times your stake; pick log "Your
  bet with / against New Claude"); `mine` on each pick of the `newClaude` payload shows the saved bet and its
  result; lib/results.py lists them on the results page (spread = a side row with no moneyline).
- Agreement table (the user's ask the same day: New Claude's stats everywhere): `nc_side` in build_site.py adds
  "nc" to a side pick's `ag` / `op` when New Claude has a spread pick on that slate game, so "With / Against
  the New Claude" rows show with the other models'.

- Twice a day (2026-12-20, the user's call: "once a day at 11:30", then "run it twice a day ... so we get
  latest info"): one scheduled task, "Diamond Ledger — New Claude picks", a fresh session at 11:02 AM and
  5:02 PM ET (the minute moved off the half hour, where scheduled runs queue up). The first run writes the
  card. The later run ("The later run of the day" in docs/models/new_claude.md) reads only that file, the day's
  own picks file and the web: a game that has started is left alone; each earlier pick not yet started is
  rechecked and either kept (`checkedAt`, `update`; the bet, line and price never change, it is graded at the
  number it was made at) or withdrawn when its reason no longer holds (`withdrawn` true, `withdrawnAt`,
  `withdrawnWhy`; never deleted, never flipped); new picks may be added (`addedAt`) while the day's
  not-withdrawn picks stay within 3 NBA and 3 college; `updatedAt` at the top. A withdrawn pick is not graded
  (grade_newclaude.py), not a play, badge or agreement side (build_site.py), takes no new bet of yours
  (intake_picks.py; a bet you already saved on it stays and is graded), and shows struck through with the
  reason in the New Claude box (`.ncpick.wd`); a kept pick shows "✓ Rechecked <time>: ..." (`.ncupd`).
  `scripts/check_newclaude.py <file> [--prev <the file before the later run>]` checks the format, the 3 + 3
  limit and, with --prev, that no earlier pick was deleted, re-priced or un-withdrawn; both runs use it before
  committing. The runs commit only data/newclaude/<date>.json.

- Scheduled runs couldn't save (found 2026-12-23, the user's ask: "why are claude picks not working, only
  worked on dec 20"). The 12-20 card was pushed from a working session. Every scheduled run after it (12-21,
  12-22, both times a day) did the research and wrote a card, then `git push` was refused: "access denied by
  the git proxy: danreed001-droid/sport is not in this session's authorized repository set". A task made
  with `create_trigger` from a session starts its runs with NO repository attached (`get_session`: no
  `sources`; the "sync to GitHub" task, made in the app with the repo chosen, has it), and the runs looked
  for `add_repo` with a ToolSearch keyword search, which doesn't list it (it is an ordinary tool, not a
  deferred one), so they gave up. "Diamond Ledger — pregame research" had the same fault from its first
  scheduled run (12-15 to 12-22: nothing saved). Fix, 12-23: both task prompts now start with a step 0 that
  calls `mcp__claude-code-remote__add_repo` (owner danreed001-droid, repo sport, access push) directly, then
  `git push --dry-run`, and sends a push notification if it is still refused. If a run still can't push, the
  task needs the repository added in the app (scheduled task -> repositories), or to be re-made from there.
  Recovered (the user's ask the same day: "if it's been making picks, get those picks and grade them and add to page"):
  the 12-22 5:02 PM run's card was rebuilt from that run's transcript (`list_events` on its session) into
  data/newclaude/2026-12-22.json (`recoveredAt`, `recoveredNote`) and graded: Creighton +4.5 at Xavier, -114, lost
  65-71. Record 0-4. The 12-21 runs and the 12-22 morning run could not be read: a scheduled run's session isn't in
  `list_sessions`, and the task only keeps its latest run's id (`last_run`), so their cards are lost unless the user
  copies them from those runs in the app.
  That step 0 did NOT work (12-23, 11:02 AM ET run): a scheduled run has no `add_repo` tool at all ("No such tool
  available"), and the push got the same 403. Nothing in a prompt can fix it: the repository has to be added to the
  task in the app. Until then a run's card can be copied over from its transcript (the trigger's `last_run.session_id`,
  `list_events`) before the next run replaces that id; the 12-23 card (Georgetown +13.5 at UConn, -114) was saved that
  way before its 3 PM tip (`recoveredAt`).
  Check after changing a task: `gh api "repos/danreed001-droid/sport/commits?path=data/newclaude&per_page=5"`.

- Must-have rule (2026-12-23, the user's call after an 0-5 start: "yes add that rule"): from the 12-24 card on, New
  Claude makes no pick unless it found the opening line of that bet, both teams' injury reports (NBA: submitted) and both
  teams' back-to-back records (college: days since the last game). In docs/models/new_claude.md ("The must-have rule")
  and enforced by scripts/check_newclaude.py (`must_have`, `MUST_HAVE_FROM`): every new pick carries `found` {open,
  injuries {away, home}, b2b {away, home}}; a missing or "not found" / "not yet submitted" entry fails the file. Earlier
  picks and cards aren't touched.

- Its record in the box (2026-12-23, the user's ask: "you said claude had been making picks ... but I only see 1
  day"): the New Claude box ends with "Its record so far" (`ncHist` in site/index.html, from DATA.plays): W-L and
  profit over every graded pick, then its picks from the other days, newest first, 5 at a time ("Show all N earlier
  picks"), each with line, price, score and result; the date opens that day (`data-ncday` -> `dayAll`). A day with no
  card yet shows the box with "no card yet today" and the record instead of no box.

- Follows the date filter (2026-12-29, the user's ask: the list of earlier picks kept growing, "should work with the
  date filter"): the list above is gone. The box shows only the chosen day's card, then one line, "All days together
  2-6 -$415" (`ncHist`). A past day with no card says "no picks this day"; days before its first card show no box.
  Every pick in one list is still in the pick log (New Claude filter).

- One record (2026-12-20, the user's call: "prop and no prop should go into 1"): New Claude's spreads, totals and
  props are one model record everywhere on the page. The plays keep their three types (`nc` / `nctotal` / `ncprop`,
  all labelled "New Claude" in the pick log) but the spread plays no longer carry `x`, and `outcome` returns a
  `nc` play's spread result in the moneyline view too, so its tile, charts and tables read the same in both
  views. The tile says "profit on all its bets" with one note ("One record for all its bets: 1 spread, 1 total,
  1 prop", `ncMix`) in place of the over/under and prop notes; its Slate results row is one cell across ATS / ML /
  O/U ("2-1 +$84 all bets"); the pick log's ML cell for its spread picks is a dash.

- Easier to scan (2026-12-20, the user's ask: "make sure UX friendly as well"): the New Claude box folds like the
  other sections (`foldCls` / `foldHead('newclaude', ...)`, open by default, `dl-fold`; the jump chip opens it)
  with a one-line tally by its title (`.nctally`: picks, W-L, pending, withdrawn, "you bet N"). Each pick card is
  short: bet and price, confidence, Pending or the result, the game line, then what needs acting on (withdrawn /
  rechecked note, the recheck warning), a 3-line "Why" preview that opens the full reasoning, situational edge,
  books and sources (`details.ncwhy`, `.ncprev`), and your bet row. Section notes fold the same way ("What it
  looked at"); picks still to play come first, withdrawn last. `ncRedraw` keeps every open fold (`data-dk`).
  Nothing was removed. Phone height of the box with 3 picks: about 3,500 px -> 1,270 px.

## The user's own picks come from the pick sheet, not from Claude

The GitHub Pages pick sheet (`site/index.html`, built by `scripts/build_site.py`,
deployed by `.github/workflows/pages.yml`) is where the user makes picks. They
pick a side and score each Second Opinion reason (A away, a half away, N
neutral, h half home, H home); a tally margin of 2.5+ sets the pick. Submitting
opens a `picks YYYY-MM-DD` issue, and `.github/workflows/pick-intake.yml` runs
`scripts/intake_picks.py` to commit them to `data/mypicks/<date>.json`.
The "My grading" page (`site/grading.html`, data from
`scripts/lib/grading_patterns.py` via `build_site.py`) shows how those
category grades have held up: for each non-neutral grade, did the graded side
win and cover, by category, full vs half grade, sport, lean size, and
favorite vs underdog. It's a record of their grading, never a pick.


Your calls (2026-12-11, the user's ask: "a section I check and you record: who is more
likely to underestimate the opponent", then "who is least comfortable"; all sports):
each game card's pick row has "Who's more likely to underestimate the opponent?" and
"Who's least comfortable?" (`CALL_KINDS` / `callRowInner` in site/index.html, pending
`pendingCalls` {kind: {game id: side}}, sent as `calls` in the picks issue). Not bets,
not in any record. `intake_picks.py` saves them under `calls` -> `under` / `uncomf` in
`data/mypicks/<date>.json` with the team's spread and moneyline at the time, locked once
the game starts (`_started`). `grade_under` in lib/picks.py grades the named team: a
call is right ("called it") when it fails to cover the saved spread (no spread: doesn't
win). build_site.py: `myCalls` in slate payloads (SLATE_KEYS), `callRows` (every date)
in data.json; the "Your calls" section (`callsHtml`/`renderCalls`, after the Pick log,
jump-bar chip) switches between the two kinds and shows called-it W-L, the named
team's W-L and ATS, by sport / favorite-underdog / home-road, and every call.

Trend check patterns (2026-12-28, the user's ask: the pattern's explanation and its result on the page):
`scripts/lib/trend_patterns.py` holds the four patterns (A-D) in plain words and reads which one(s) matched from the
stored `altTrendCheck` text (no field for it in the slate docs); `matched` -> `trendPat` on payload games, `key`
("C", "C+D") -> `pt` on pick-log rows, `trend_pattern_table` -> `trendPatterns` {names, rec} in data.json. The card's
Trend check badge shows "Pattern C · 5-1 ATS" and "Trend check — why" starts with the pattern, who got the +2 and
that pattern's record this season in that sport (C + D together counts apart from C alone). A note it can't read
shows no pattern line. `python3 scripts/test_trend_patterns.py` checks it against 46 picks read by hand.

Blowout check signs (2026-12-28, the user's ask: "do the same for blowout check"): `scripts/lib/blowout_signs.py`
holds the check's five warning signs in plain words. Which ones fit: `data/blowout_signs.json` (every pick through
2026-12-27, read by hand from the notes; add a line to correct or fill in a pick), else `read_signs`, which only
answers when a numbered note adds up (its own "N of 5" and the stored spread); otherwise just the count shows.
`blowSigns` {n, s} on payload games, `bw` on pick-log rows, `blowout_sign_table` -> `blowoutSigns` {names, rec: by
count "n" and by sign "s", which overlap}. The badge says "4 of 5 signs · 7-5 ATS"; "Blowout check — why" lists the
five signs with a tick and record. `python3 scripts/test_blowout_signs.py` checks the list, the notes and the reader.

Game notes (2026-12-18, the user's ask: "a section to older games where I can add notes of what
happened ... hopefully these notes will show a pattern down the line"; all sports): every finished
game's card has a **Notes** tab (`noteBox` in site/index.html, last in `cardTabs`; today's finished
games and any past slate through the Date control): a text box (1,000 characters) and, per team, a
foldable row of tags for that team's night (`TAGS` in scripts/lib/game_notes.py: blew a lead, came from
behind, turnover trouble, beaten on the boards, shot hot / cold, short-handed, big player did not play, lost a big player in the game
(`bigout` / `lostbig`, the user's ask the same day), star carried them, star
got no help, bench, defense, tired, flat, fouls, trade or roster change, lucky win, garbage-time points,
never in doubt; 8 a team; keys are stored, so add new ones at the end and don't rename). Notes wait in
the browser (localStorage `dl-notes`, {date: {game id: {text, tags: {away, home}}}}; tab mark ● unsaved,
✎ saved) until "Save" opens a `notes YYYY-MM-DD` issue with that date's unsaved notes; pick-intake.yml
takes `notes ` titles too and intake_picks.py hands them to `scripts/intake_notes.py`, which saves them
under `notes` in `data/mypicks/<date>.json` ({game id: {sport, away, home, text, tags, at, issue}}; a
note with no text and no tags removes the saved one; the commit reads "My game notes from issue #N").
build_site.py: `myNotes` in slate payloads (SLATE_KEYS), `noteRows` (every date, `note_rows`: the game's
score and home spread -- NBA statsSpread -- and each team's next game from data/raw/schedule: date,
opponent, margin once played, its closing spread from the lines file, else our slate's) and `noteTags`
in data.json. The "Game notes" section (`notesHtml` / `renderNotes`, after Your calls, jump chip): unsaved
notes with a Save link, a table per tag (times used, the tagged team's W-L and record vs the spread in
that game and in its next game), tag filter chips, and every note newest first with "Open card" (switches
the slate to that date and opens the card's Notes tab). The user's own record of what they saw: never a
pick, not in any record, not an input to any model. Don't write notes on the user's behalf unless they ask.
Schedule spot on each note (the same day, the user's ask: "how many days since last game ... if a game is
back to back vs same team"): `rest_context` in build_site.py (ESPN names, data/raw/schedule from H2H_START)
gives each team's days off going in (`rest`, 0 = played the day before) and the date of its previous / next
game when that is against the same opponent (`prevSame` / `nextSame`). It goes on every finished payload
game as `restCtx` (the Notes tab's "Going in" line, `noteCtx`) and on each `noteRows` row as `rs`; a row's
next games (`nx`) carry `rest` and `same`. The card and the list say "2nd straight game between these
teams" / "They play each other again next", and the next-game line adds the days off and "same team again".

More on notes (2026-12-18, the user's calls the same day: "add all of them then push", "all sports", "make it
UX friendly so easy to navigate"). Tags are now `TAGS` 4-tuples (key, label, sports or None, group) in
lib/game_notes.py, 35 of them in four groups (`GROUPS`: how the game went / in the numbers / players / effort,
spot and luck; new: slow start, late collapse, overtime, looked ahead, revenge game, referees, plus sport ones
such as backup QB, red zone, bullpen, starter knocked out early, red card, penalty); `noteTags` in data.json is
[key, label, sports|null, group] with `noteGroups`. A note also holds `who` ({side: {bigout|lostbig: name}},
`WHO_TAGS`, 60 characters: who did not play / who they lost), `seen` ("yes" / "no": did you see it coming) and
`next` (a "next time" line, 200 characters); intake_notes.py cleans and saves them. No notes were saved before
this, so keys could still change; from here add at the end and don't rename.
Box-score suggestions (`note_suggest` in build_site.py -> `noteSug` on final payload games: {away / home:
[[tag, reason, player or None]], names: {side: regulars}}): dashed chips "The box score suggests -- tap the
ones you agree with" above each team's tags; nothing is tagged until the user taps. Rules: period scores ->
overtime, blew a lead / came from behind (`NOTE_LEAD`), slow start (lost the 1st period by 10+, not MLB), late
collapse (led going into the 4th and lost), blowout; basketball team box -> turnovers (5+ more than the
opponent), boards (-10), shot hot (42%+ on 20+ threes) / cold (27% or less), fouls (opponent 12+ more free
throws); football -> turnovers (2+ more), NFL red zone (3+ trips, TDs on a third or fewer, nfl_redzone.json);
soccer -> red card, penalty, lead changes from the goal list (only when the goals add up to the score); MLB ->
bullpen (led after six and lost, or relievers gave up 4+ in a loss), starter out early (9 outs or fewer and 3+
runs), star (starter 21+ outs and a run or less, or a hitter with 2+ HR / 4+ RBI in a win); NBA / NCAAB player
box -> big player did not play (a top-3 regular at 15+ / 12+ points a game, named), short-handed (2+ regulars
missing), lost a big player (28+ minutes a game, played 15 or fewer, margin under 20), star carried / no help
(35+ / 30+ points), bench (+20 in a win); NFL / CFB -> backup QB (QB1 at 120+ pass yards a game missing), RB1
at 50+ rush yards missing. One suggestion per tag per side. About 0.5 MB over all past slates.
Your last note on tonight's card (`last_notes` -> `lastNote` on every payload game: each team's most recent
noted game before this date, with the text, its tags, named players, seen and next-time line): a box at the top
of the Your pick tab (`lastNoteBox`), and that tab gets a ✎. Notes carry your pick on the game (`note_pick`,
`mp`: side, total and result), shown on the Notes tab and in the list, and the tag table adds "You on them" /
"You against" (your side picks on games with that tag) and a sub-row per named player.
Finding your way: every finished card has a "✎ Add a note on this game" / "✎ Your note" button under the result
tiles (`noteQuick`, opens the card on its Notes tab); the Game notes section starts with "Still to note:
finished games you had a pick on" (`note_todo` -> `noteTodo`, the last 21 days, 40 at most, "✎ Add note" jumps
to that date's card), then the tag table, filter chips (tags, Surprises, Saw it coming) and a search box
(`#gnq`: team or any word, redraws only the list). "All tags" on the card is grouped under the four headings.
Short lists (2026-12-18, the user's ask after saving their first note: "is this going to keep adding on the
page ... show only 5"): the notes list shows the latest 5 (`NOTE_PAGE`, `NOTEN`) with "Show 5 more" / "Show all
N" / "Back to the latest 5" (`data-nmore`, redraws only `#gnlistwrap`; a filter or search starts again at 5);
the filter chips show All, Surprises, Saw it coming and the 5 most-used tags, the rest behind "+ N more tags"
(`NOTEMORE`; a chosen tag never hides); the by-tag table shows the 5 most-used tags with "Show all N tags"
(`NOTETB`). A row of jump chips tops the section (To note / Your notes / By tag with counts, `noteJumpTo`, the
jump bar's instant offset scroll), and the order is: still to note, your notes (chips, search, list), by tag.
One panel at a time (2026-12-23, the user's ask with a screenshot: "looks clunky ... this will get big quick with
time", "fix"): the section no longer stacks its three blocks. The jump chips became tabs (`NOTETAB`, `data-ntab`,
localStorage `dl-gntab`; To note / Your notes / By tag with counts; Your notes is the default) and only the chosen
panel is drawn. Unsaved notes are one bar ("3 notes not saved yet · Dec 20, Dec 21, Dec 22") with one **Save all**
(`noteIssueUrlAll`: a "notes <first> to <last>" issue carrying `{"days": {date: notes}}`; intake_notes.py `process`
takes that or the one-date `{"date", "notes"}` block, `_one_day` per date, 45 dates at most; a link past 7,000
characters falls back to a Save button per date). The to-note list shows 5 with "Show 5 more" (`NOTETN`), and the
long intro is one line with "How it works" (`details.gnhow`). Phone height with 3 unsaved dates and 32 to note: about
1,250 px -> 770 px, and it no longer grows with the number of notes.
`score_slate._norm_team` is memoized (`functools.lru_cache`): a site build called it 19 million times; the
build went from about 81 s to 58 s.

One day for the whole page (2026-12-18, the user's ask: "make every date selector work across all
sections"): `DAY` in site/index.html (null = today, never saved: a reload starts on today) is set by
`dayAll(d, src, hold)`, which every day control calls -- Live scores (`#lvdate`, its ‹ ›, Today), the slate
bar (`#slatedate`, ‹ ›, Today, the past-slate note's "Back to today") and the pick log's Day (`#ldate`, ‹ ›).
It moves all three (`liveSetDate`, `slateGo`, `logDayTo`; a day without a slate shows the nearest earlier
one with the usual hint, and the slate's own pick takes the date it lands on), and while the day is earlier
than the latest slate (`dayOn()`) the Scorecard (`rangeBounds` returns that day), Your calls and the Game
notes list (not its by-tag table) show that day only, each under a `dayNote` line with "Show all dates"
(`DAYWIDE`, until the day changes) and "Back to today". A chip in the sticky jump strip (`#dayback`, outside
the scrolling bar) shows the day and goes back to today. Ranges: picking a Scorecard range (or its custom
dates) puts the pick log on Range with the same dates (`logRangeFromDash`) and leaves the one-day view;
the pick log's range dates set the Scorecard to Custom. `holdPlace(id)` keeps the tapped control where it
is while sections above it redraw (Safari has no scroll anchoring; it stops once the reader scrolls).
Refresh goes back to today.

A **Models** filter (multi-select chips, like Leagues; `DASH.models`, empty = all,
saved in localStorage) sits in the scorecard's filters and the pick log: it limits
the tiles, charts, legends, by-sport bars, chart tables, the pick log rows and the
game cards' model badges to the chosen models (`shownWho`, `playModelOn`,
`BADGE_OF`). NBA Totals follow NBA Stats and your O/U follows You; the
agreement table hides when You isn't selected. Your pick row on each card always shows.

Dashboard numbers all come from one calculation: `belongs` / `outcome` / `summarize` /
`seriesFor` in `site/index.html` count over/unders (NBA Totals in NBA Stats, your O/U
in You; `TOTALS_OF`) in the tiles, sparklines, running-profit and win-rate lines,
by-sport bars and every table, so they can't disagree (2026-11-08: tiles had them,
charts didn't). The agreement table is side picks only. Plays you made after the
game started carry `lt`; nothing on the pages uses it now.

Over/under picks: each game's pick row also has Over / Under buttons at the
game's total. `scripts/slate_totals.py` (every scoring run, and NBA in the
game-time run) puts ESPN pickcenter's line on today's and tomorrow's slates as
`gameTotal`, `gameTotalOverOdds`, `gameTotalUnderOdds`, refreshed until the game
starts (repo-owned in `sync_ledger.py`). The submitted payload's `totals` map
(game id -> over/under/none) is saved by `intake_picks.py` under `totals` in
`data/mypicks/<date>.json`, locked at the slate's line and odds at submission
(NBA falls back to `totalsLine`). They're graded in `lib/picks.grade_total`
($100 at the locked odds, -110 if none; landing on the line is a push) and
shown in the pick log ("Your O/U") and as a row on the dashboard's You card,
kept out of the ATS/moneyline figures.

Your picks are graded at the line you took, never the slate's current one:
`lib/picks.mine_view` puts the spread, its odds and the moneyline saved with
the pick in place of the slate's (the dashboard, pick log and the card).
Latest line (2026-12-16, the user's ask: "the line for your pick should be the latest...
looks like they don't update"): a slate's spread and moneylines are written once by the morning
Routine and never move (12-16 Spurs @ Raptors: slate Spurs -1.5, market +4.5 by evening), and picks
were locked at them. Now `line_moves.py` also writes `liveLine` on each game not yet started
(`lib/live_line.from_pickcenter`: ESPN pickcenter / DraftKings in the slate's field names, awaySpread
... drawMoneyline, total, overOdds, underOdds, `at` = last change; repo-owned in sync_ledger.py,
passed through build_site.py; frozen at the last pre-game look). `intake_picks.py` locks a new pick
or over/under at a fresh read when you submit (`priced_game`: `live_line.fetch`, else `liveLine`,
else NBA `statsLine`, else the slate's; field by field) and saves `lineFrom` (live / saved / slate),
`lineAt` and `slateSpread` when it differs; the same pick sent again keeps the line it was locked
at. An alternate line is kept as that many points off the line the page showed (`bases` /
`totalBases` in the payload; no base = the slate's spread / gameTotal) and applied to the line now.
The page (`lineG` / `liveOn` in site/index.html) shows the line now on the pick buttons, alternate
stepper, totals and the card header (the slate's line under it, "slate -1.5", when they differ), with
a note under the pick when it has moved. The models are still graded at the slate's line. Picks made
before 2026-12-16 keep their slate lines.
Alternate lines: a picked side or total gets a − / + stepper (half points, up
to 10 either way, not soccer) with an estimated price. `lib/altlines.alt_price`
estimates it from the posted line and price (normal margin/total model with
football key numbers, 4.5% hold); `site/index.html`'s `altPrice` is the same
math in JavaScript (2,000 random cases match exactly) and `intake_picks.py`
recomputes the price itself from the payload's `alts` / `totalAlts`, saving
`alt: true` and the `posted` line with the pick. The user's picks may be
corrected by hand only when they ask (2026-11-07 Miami was taken at +7.5,
slate said +7; the entry keeps `posted` and a `correction` note).
Voided picks (2026-11-21, the user's call, option 2 of 3 offered): picks entered
by mistake that the user asks to void after kickoff move from `picks` to
`voided` in `data/mypicks/<date>.json` (the original entry plus `voidedAt`,
`voidNote`), so no record counts them; `lib/results.py` still lists them, "Void"
with a "voided*" tag and the note in Corrections. A pick the user meant to make
but asked for only after kickoff goes in `uncounted` (listed "not counted*",
never graded). First use: 2026-11-21 CFB, Miami, Arizona, Louisville and Boise
State voided (two lost, one won, one at halftime), Utah -7.5 uncounted.

Stakes in units (2026-12-02, the user's ask: "bet twice the normal amount ... that would count to my record"):
each of your side picks, over/unders and props can be any stake from 0.1 to 25 units, to 2 decimals
(`UNIT_MIN`/`UNIT_MAX`, `clean_units` in `lib/picks.py`; 1 unit = $100, the default): quick buttons for
½-5 (`UNITS`) plus a box to type any stake (`.stakenum`, the user's ask the same night; the prop forms
have the box too). The pick sheet's "Stake" chips under the pick / total
(`stakeRow`, pending `pendingUnits`/`pendingTotUnits`, sent as `units`/`totalUnits`) and a Stake box in
the prop forms (`units` on the prop). `intake_picks.py` saves `units` on the entry when it isn't 1 (a
re-pick keeps the old stake unless a new one is sent; a stake-only change is taken until the game starts,
then locked; an invalid stake is rejected). W-L stays a count of picks; every profit is times the stake
(`staked()` in lib/picks.py: build_site.py's plays and slate payloads, `lib/results.py`, prop profit x
stake), plays carry `u`, ROI is profit over units staked (`roi`/`summarize.staked`), and the pick log,
cards and results page tag a non-1 stake ("2u"; results CSV `stake` column). The Ledger and the other
models stay $100 flat.
Flat / staked switch (2026-12-17, the user's call: "we are testing models", then "keep both ... a toggle
where 1 is all are 1 unit and the other is with units"): the scorecard's filters have "Your stakes: 1 unit
($100) each | With stakes" (`DASH.stakes`, default flat, saved with the other filters): `applyStakes()` in
site/index.html rescales DATA.plays in place (profit / u, `u` 1) for the tiles, charts, pick log and slate
results; the card chips use `stkMul`. The results page has a Stakes select (`viewRows`, localStorage
`results.stakes`, default flat). The data and build stay staked; the stake buttons stay on the pick sheet.

Your notes on a pick (2026-11-23, the user's ask): a "Why this pick?" box under
your side pick and a "Why this over/under?" box under your total (`whyBox` in
site/index.html; pending in localStorage as `why`/`totWhy`, sent as `reasons` /
`totalReasons` in the picks issue). `intake_picks.py` saves it as `reason` on the
pick or total (600 characters; re-picking keeps the old note unless a new one is
sent; a note alone updates a pick already in the repo until the game is final).
It shows on the results page under the pick, in the pick log ("why: ...") and on
the card once final.

Public results page (`site/results.html`, linked from the pick sheet): every one of
the user's picks, sides and over/unders, graded at the line taken. `lib/results.py`
builds `results.json` / `results.csv` in `build_site.py`. The page and CSV don't
show when a pick was made (the user's call, 2026-11-15; the JSON keeps
`submitted`/`lead` for ordering). Every pick counts and none is labelled late (it
used to flag and leave out picks that reached the repo after the listed start,
but NBA tips ~10 minutes after it and the timestamp is the issue, not the bet).
Intake only blocks final games. Corrections and alternate
lines are labelled. "vs close" (2026-11-15, `close`/`clv` in `lib/results.py`):
points better or worse than the closing line (lines archives; NBA spreads
the slate's statsSpread; an alternate measured from its posted line), with a "Beat the closing line" tile. The pick
sheet warns under an alternate line priced -150 or worse with its break-even
win % (`altwarn`): the user's bought-point picks went 4-4, -$186, vs +$4 at
the posted lines. The repo and Pages site are public, so the picks files and
their commit timestamps are the verification trail. It's the user's record, not
advice, and has a sample-size note (95% range).

Player props (2026-11-17, every sport since 2026-11-18): each game card's pick
row has "Your player props" (`propsInner` in site/index.html): pick a player
(from `DATA.rosters`, saved daily by `scripts/archive_rosters.py` from ESPN team
rosters into `data/raw/rosters/<sport>.json`, NBA sorted by points a game from
the box-score cache; a typed name + team when there's no roster), a stat
(`lib/props.py` STATS per sport: basketball pts/reb/ast/3PM/combos, football
passing/rushing/receiving yards, receptions, TDs..., MLB hits/HR/RBI/runs/H+R+RBI/
batter and pitcher Ks/outs..., soccer goals/assists/shots/SOT), Over/Under, line,
odds (blank = -110) and an optional reason. They go out in the picks issue as
`props`; `intake_picks.py` finds the ESPN event (saved rosters file, else the
scoreboard) and the athlete id (a typed name is matched on the roster, else
graded by name) and saves them under `props` in `data/mypicks/<date>.json`,
keyed `<sport>-espn-<event id>|<athlete id or n:name>|<stat>`, with the reason.
`scripts/grade_props.py` (scoring run) fills `actual`/`result`/`profit` from the
box score once final (`lib/props.flatten_box`/`stat_value`; "void" if he didn't
play). `lib/results.py` lists them (kind "prop", with the reason) and the
results page has a Player props tile and type filter, kept out of the
spread/over-under units. Since 2026-11-19 props count in your record like your
over/unders (the user's call): `prop_log` in build_site.py adds them to
`DATA.plays` as `w: "myprop"` (tl/tr/tp; a void prop has no result), `belongs`
puts them in You, the You card notes how many, and the pick log shows them
(`propLogRow`, "Your prop" / "Your team prop"). Team props (2026-11-19): one
team's number over/under a line -- points, 1st/2nd half, 1st quarter, 3PM,
rebounds..., football yards/first downs/turnovers/sacks, MLB runs/first 5/hits/
HR/pitcher Ks, soccer goals/1H goals/corners/shots/SOT/cards (`TEAM_STATS` and
`team_value` in lib/props.py: the score, its periods, or the team box score;
soccer's box comes from the league's own summary). The card's "Add a team
prop" form sends `playerId: "t:home"/"t:away"`; intake saves `kind: "team"`,
`teamSide`, keyed `<sport>-espn-<eid>|t:<side>|<stat>`; grade_props.py grades
them. A prop entered by hand is tagged "entered by hand*" on
the results page (not "corrected*"); the CSV type is "player prop". First prop (entered by hand before the form existed):
Daniss Jenkins under 17 points +100, 2026-11-17 Pistons @ Spurs.

Don't write picks into game objects in `data/<sport>/` (no `userPick`,
`yourPick`, `myPick` fields) and don't ask the user to tell you their picks.
Grading of their picks happens in `scripts/lib/picks.py` from the game's final
score and stored lines: ATS and moneyline at $100 flat, with NFL, CFB and NCAAB picks on a
team getting more than 7 points counted ATS only. In any sport, a pick priced
-400 or shorter is left out of the moneyline record and profit (win or lose);
this applies to the Ledger and Second Opinion too (`scripts/lib/grading.py`).

Props on the live scores (2026-12-30, the user's ask: "have it check prop picks as well and list them and show
how it's doing"): `livePickNotes` in site/index.html lists each of your props on its game's live tile and slate
card strip next to the side pick and over/under, with the number now (`livePropNow`). Team points, runs, goals
and halves / quarters come from the scoreboard; NBA and men's college player props and other team stats from that
game's ESPN box score (`liveBox`, every 45 seconds, only for a game with a prop on it). Other sports' stats say
"counted after the game". The record itself still comes from the scoring run.

Live pace (2026-12-31, the user's ask: "on pace, under pace, over pace ... based on historical data ... a lot of points are scored in
final 2 minutes", "all leagues and sports where we have this so football and basketball"): a second line under your
over/unders and props on the live scores while the bet is undecided: "Over pace: heading for about 120 · about 85% to hit".
NBA, men's college, NFL, CFB game totals, team points, halves and 1st quarter; NBA and men's college player points / rebounds /
assists / threes and combos. `livePace` / `paceOdds` / `paceHtml` in site/index.html read DATA.pace = data/pace.json (made by
scripts/pace/, see its README): points still to come = a x the line before the game (team: from total and spread; player: his season
average, `avg` on the prop from `prop_avgs` in build_site.py, 3+ games) + b x the number so far + c x the margin, per moment of
the game, with its spread; the chance counts scores one by one (football in 3s and 7s). "heading for" is the middle outcome;
none in overtime, in the first 30 seconds, or for stats with no live number. Tested on games it did not see: NBA totals off
by 7.7 points on average across the game against 12.2 for straight-line pace; chances within a few points of what happened.
Last two minutes, overtime included: NBA 11.4 points a game (an even share is 9.5), men's college 11.8 (7.3).
