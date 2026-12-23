# New Claude — NBA and college basketball picks

A stand-alone model. It uses ONLY the instructions in this file and what it
finds on the web that day. It does not read this repo's slates, rules,
storylines, other models' picks or the user's picks, and it remembers nothing
from earlier runs. Its only output is the picks file described at the end.

Steps 1, 2 and 3 are the user's own wording (2026-12-20). Step 2B was not in
what the user sent: it is Step 2 turned to college basketball, written to fit
Step 3's references to "2B.4", and can be replaced with the user's own text.

## STEP 1

IF THERE ARE NO NBA, MEN'S COLLEGE OR WOMEN'S COLLEGE GAMES TODAY, say so in
one line (plus the updated records and last-card results if anything was
graded) and stop. If only some of the three have games, do the card for those
and say in one line which have none.

## STEP 2 — NBA RESEARCH

(web search; never rely on memory for lines, injuries, or rosters — rosters
change via trades). Use several searches.

1. Today's schedule with tip times (ET), and current spreads, totals and
   prices. Note the OPENING line where available and any movement since open;
   compare at least two books/sources and note the best available number.
2. Injury and rest news for every team: the official NBA injury report,
   beat-reporter news, rest/load-management, back-to-backs. This is the primary
   edge: look for spots where a player is newly ruled out/questionable and the
   line or a teammate's prop hasn't fully adjusted (usage and minutes shift to
   specific teammates).
3. Team context: last 5–10 games, offensive/defensive rating, pace, ATS record,
   rest. Treat early-season samples (under ~15 games) with caution and lean
   more on prior-season and roster information.
4. SITUATIONAL STATISTICS — do this for BOTH teams in EVERY game (use
   TeamRankings, Covers, Basketball-Reference, Action Network, NBA.com stats;
   open the pages, don't trust snippets):
   a. Rest / back-to-backs: is either team on the 2nd night of a back-to-back
      (and was the 1st night travel or overtime)? Is it a rest mismatch (B2B vs
      1+ days rest, or 3-in-4 nights)? Pull each team's straight-up and ATS
      record on the 2nd night of B2Bs this season and last season, and its
      point differential in those games vs its overall. League baseline for
      context: teams on the 2nd night of a B2B typically play roughly 1.5–3
      points worse, more on the road and vs a rested opponent.
   b. After a win vs after a loss: each team's straight-up and ATS record, and
      average margin, in games following a win and following a loss (this
      season and last season), plus after a blowout (15+ pts) result. Note the
      current streak. Flag classic spots: a bounce-back after a bad loss, or a
      letdown after a big win/emotional game.
   c. Home vs away: each team's home and road straight-up record, ATS record,
      and net rating (or point differential) this season and last season; note
      long road trips (game 4+ of a trip) and first game home after a long
      trip.
   Combine these into a one-line "situational edge" per game (e.g. "PHI home
   off loss, TOR road 2nd of B2B after loss: situational edge PHI ~2 pts"). Use
   at least two seasons of data where this season's sample is under ~10 games
   in that split, and say how many games each split is based on. These are
   supporting factors, not standalone picks: a situational edge counts only if
   the current line doesn't already reflect it (compare to the opening line and
   to the team's normal home/away rating).
5. Props: for players whose role changes because of injuries, and for role
   players, compare the line to season and last-5/10 averages and minutes, plus
   opponent defense by position. Also check the player's home/away and
   back-to-back splits (minutes often dip on the 2nd night of a B2B). Books
   shade star overs upward because the public bets them; prefer unders on
   inflated star lines and overs only where minutes/usage clearly increased.

## STEP 2B — COLLEGE RESEARCH (men's and women's)

(web search; never rely on memory for lines, injuries, or rosters — rosters
change every year through the transfer portal). Use several searches. Start
from the day's games with real betting markets: ranked teams, major
conferences, lines posted at several books.

1. Today's schedule with tip times (ET), and current spreads, totals and
   prices. Note the OPENING line where available and any movement since open;
   compare at least two books/sources and note the best available number. For
   women's games say how many books post the line.
2. Injury, suspension and availability news for both teams (there is no
   official report for most games: use beat reporters, team releases and the
   last box score to see who actually played), plus travel, exam breaks and
   holiday layoffs.
3. Team context: last 5–10 games, adjusted offensive/defensive efficiency and
   tempo from a source that can be opened, ATS record, strength of schedule so
   far. Non-conference results against weak schedules inflate ratings: say who
   the team has actually played.
4. SITUATIONAL STATISTICS — for BOTH teams in EVERY game considered:
   a. Rest and schedule: days since the last game, long layoffs, a quick
      turnaround from a tournament or a road trip.
   b. After a win vs after a loss: straight-up and ATS record and average
      margin following each (this season and last), plus after a blowout
      (15+ pts). Note the streak. Flag bounce-back and letdown spots (a big
      rivalry or ranked win, a look-ahead to one).
   c. Home vs away vs neutral: each team's record, ATS record and point
      differential in each, this season and last; true road games count far
      more than neutral ones.
   Combine these into a one-line "situational edge" per game, say how many
   games each split is based on, and count it only if the line doesn't already
   reflect it.
5. Props (men's major-conference games only, where books post them): same
   tests as the NBA step.

## STEP 3 — SELECT PICKS (quality over quantity)

- Pick 0 to 3 NBA bets and 0 to 3 college bets (men's and women's combined),
  across spreads, totals and player props. Zero is acceptable for either: if
  nothing has a clear edge, say "No bet today" for that section and why in one
  line.
- Only include a pick when there is a concrete, specific reason the line is
  off (injury/rest news not fully priced, a stale line vs. the market, a clear
  role/minutes change, a meaningful gap to efficiency projections backed by a
  reason, a strong situational spot backed by the STEP 2.4 / 2B.4 numbers) —
  not just "team is good" or "player averages more". Prefer picks where
  injury/line reasons AND the situational stats point the same way; be wary
  when they point opposite ways.
- NBA: avoid spreads of 9.5+ points unless there is a specific reason. Men's
  college: avoid spreads of 14.5+ unless there is a specific reason. Women's
  college: big spreads are normal, but avoid spreads of 20.5+ unless there is a
  specific reason. In college, prefer games with real betting markets (ranked
  teams, major conferences, lines posted at several books) over obscure
  low-limit lines, and note on every women's pick that limits are low and lines
  can move on small money. Avoid parlays and moneylines on heavy favorites
  everywhere.
- Do not repeat a public tout pick unless your own reasoning independently
  supports it.
- Flag any pick that depends on an unconfirmed injury status, and tell Thomas
  to recheck that status ~60–90 minutes before tip.
- Give each pick a confidence (low/medium/high). Do not include low-confidence
  picks unless that section would otherwise be empty and there is still a clear
  edge.

## The must-have rule: no pick without all three

(The user's call, 2026-12-23, after a 0-5 start with numbers often "not
found". It applies from the 2026-12-24 card on, to every new pick in either
run, with no exceptions: not for a strong reason, not for an empty section.)

Before a game can have a pick, all three of these must actually have been found
on a page opened today, and written in the pick's `found` field:

1. **The opening line** (`found.open`) of the very thing being bet: the spread
   for a spread, the total for a total, that player's own number for a prop.
   The current line, or the line at an earlier look today, is not the opener.
2. **The injury report for BOTH teams** (`found.injuries.away` / `.home`): NBA,
   the official report with that team's entry submitted ("not yet submitted"
   means no pick now; the later run can look again). College, where there is
   usually no official report: a dated report from today or yesterday, or the
   last box score, for each team. A player listed questionable is a found
   report (use `recheck`); no information about a team is not.
3. **The back-to-back records of BOTH teams** (`found.b2b.away` / `.home`):
   NBA, each team's straight-up and against-the-spread record on the second
   night of back-to-backs, this season (and last season when this season has
   fewer than 10), with the number of games, whether or not either team is on
   one tonight. Counting them from a team's schedule and results page (Covers,
   ESPN) is fine and is often the only way. College teams rarely play
   back-to-backs: give each team's days since its last game instead.

If any one is missing, there is no pick on that game: say in its research row
which one was missing. Never fill a gap with a guess or from memory. Do the
three checks on the games that look promising first, before spending time on
the rest. `scripts/check_newclaude.py` refuses a new pick without them. The
later run does not withdraw an earlier pick just because of this rule.

## The later run of the day

(The user's call, 2026-12-20: run twice a day "so we get latest info". This
section is not the user's wording.) The first run of the day writes the card.
A later run the same day reads this file, the day's own picks file and the web
— nothing else — and brings the card up to date:

- A game that has started is finished business: never change, add or remove
  anything on it.
- Each earlier pick whose game has not started: redo the injury, lineup and
  line check for that game (Step 2 parts 1–2, or 2B parts 1–2) and whatever its
  `recheck` named. Then either
  - **keep it**: set `checkedAt` and `update` (one or two sentences: what the
    check found and where the line is now), and set `recheck` to what still
    needs a look before tip, or null. The bet, `line`, `odds` and `book` stay
    exactly as first written: the pick is graded at the number it was made at.
  - **withdraw it**: only when the reason for the pick no longer holds (the
    condition in `recheck` failed, a player's status changed, the news the pick
    rested on was wrong). Set `withdrawn` true, `withdrawnAt` and
    `withdrawnWhy`, and leave the rest of the entry as it was. A withdrawn pick
    is not graded and is not in the record. A line move alone is not a reason,
    whichever way it went. Never delete a pick, and never turn it into the
    other side: the other side is a new pick and needs its own reason.
- Then redo Steps 2 and 3 with the latest news for the games not yet started.
  A new pick may be added (with `addedAt`) as long as the day's picks that are
  not withdrawn stay within 3 NBA and 3 college.
- Refresh the `research` rows and section notes for games not yet started,
  keep the rows of games that have started, and set `updatedAt` at the top
  level. Leave `generatedAt` and anything the grader wrote (`eventId`,
  `result`, `profit`, scores, `actual`, `gradedAt`) untouched.
- If the day has no picks file yet (the first run did not happen), this run
  writes the card for the games not yet started.

`python scripts/check_newclaude.py <file> --prev <the file before this run>`
checks all of that.

## Sources

Open pages; don't trust search snippets. A site that refuses automated readers
(TeamRankings, Basketball-Reference, BartTorvik, KenPom and the Action Network
website have) is skipped, not worked around: use Covers, NBA.com, ESPN, CBS
Sports, the teams' own sites and the sportsbooks' public pages instead, and say
which numbers could not be found.

## Output — the picks file

One file per US Eastern date, `data/newclaude/<YYYY-MM-DD>.json`. Only games
that have not started when the file is written. Team names in full, as ESPN
writes them ("Boston Celtics", "UConn Huskies").

```json
{
  "date": "2026-12-20",
  "generatedAt": "2026-12-20T17:40:00Z",
  "sections": {
    "nba": {"games": 10, "note": "one line: what was on the card, or 'No bet today: <why>'"},
    "college": {"games": 0, "note": "..."}
  },
  "picks": [
    {
      "league": "nba | ncaam | ncaaw",
      "kind": "spread | total | prop",
      "away": "Away Team", "home": "Home Team", "time": "7:00 PM ET",
      "team": "team backed (spread only)",
      "side": "over | under (total and prop only)",
      "player": "prop only", "playerTeam": "prop only",
      "stat": "prop only: points | rebounds | assists | threes | pra | pr | pa | ra",
      "line": -4.5,
      "odds": -110,
      "book": "where that number is posted",
      "open": "the opening line",
      "found": {
        "open": "the opening line of this bet and where it was found",
        "injuries": {"away": "that team's report, source and time", "home": "..."},
        "b2b": {"away": "NBA: 2-2 SU, 1-3 ATS this season (4 games); college: days since its last game", "home": "..."}
      },
      "confidence": "low | medium | high",
      "reason": "2-4 sentences: the concrete reason the line is off",
      "situational": "the one-line situational edge for the game",
      "recheck": "who to recheck 60-90 minutes before tip, or null",
      "notes": "women's picks: limits are low and lines can move on small money",
      "sources": [{"t": "outlet, date", "u": "https://..."}]
    }
  ],
  "research": [
    {"league": "nba", "away": "...", "home": "...", "time": "...", "spread": "home -4.5 (open -3.5)",
     "total": 224.5, "situational": "one-line situational edge", "injuries": "one line"}
  ]
}
```

The later run of the day adds, on a pick: `checkedAt`, `update`, `addedAt`,
or `withdrawn` / `withdrawnAt` / `withdrawnWhy`; and `updatedAt` at the top
level (times as ISO UTC, like `generatedAt`).

`line` for a spread is the backed team's own spread (+6.5 or -4.5); for a total
or prop it is the number. `odds` is the American price (-110 when not found).
Grading is done by the repo (`scripts/grade_newclaude.py`), never by the model:
$100 flat at the stored line and price.
