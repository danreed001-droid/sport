#!/usr/bin/env python3
"""NBA storylines: context for the pick sheet, never a pick.

Each storyline is a situation a story could be told about (a team on a 5-game
win streak "fat and happy", a team flying home east "jet lagged"), tested on
every regular-season game from 2018-19 and 2021-22 to 2025-26 (the 2019-20
bubble and 2020-21 empty-arena seasons left out; both teams 8+ games played,
closing spread) on 2026-11-13. Of the ~70 tested, these are the ones where
history leaned 53%+ one way on 50+ games, or was unlikely by chance (p<0.05) --
which side that is can be the opposite of what the story says (a team that
lost the last meeting by 25+ didn't bounce back: it covered 47.0%).
None of them cleared the NBA Stats bar (61%+, 55%+ on unseen seasons), most
are within luck of 50%, and several can apply to one game. They're shown on
the game card with their record and aren't graded or counted anywhere.

Writes `storylines` onto each game of today's NBA slate (or the dates given)
that hasn't started: [{key, name, team, says, fact, record, pct, leans,
leanPct, against}], where `team` is who the story is about, `says` is the
story's bet ("back"/"fade" that team), `record`/`pct` are that bet's history
ATS, and `leans`/`leanPct` the side history favors. Once a game has a score
the entry is kept as it was before tip-off.
"""
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import nba_stats_signals as ns  # noqa: E402
from lib import storyline_live  # noqa: E402
from lib import nba_star_back  # noqa: E402
from lib.altlines import alt_price  # noqa: E402
from lib import espn, store  # noqa: E402
from lib.dates import today_et_str  # noqa: E402
from lib.nba_arenas import time_zone  # noqa: E402
from score_slate import _same_team  # noqa: E402

EAST = {"Boston Celtics", "Brooklyn Nets", "New York Knicks", "Philadelphia 76ers", "Toronto Raptors", "Chicago Bulls",
        "Cleveland Cavaliers", "Detroit Pistons", "Indiana Pacers", "Milwaukee Bucks", "Atlanta Hawks", "Charlotte Hornets",
        "Miami Heat", "Orlando Magic", "Washington Wizards"}
WEST_FAR = {"Golden State Warriors", "Los Angeles Clippers", "LA Clippers", "Los Angeles Lakers", "LA Lakers", "Phoenix Suns",
            "Sacramento Kings", "Portland Trail Blazers", "Utah Jazz", "Denver Nuggets"}

# key: (name, story's bet, wins-losses for that bet, games where it applies)
STORIES = {
    # WEAK (half weight) after the 2026-12-06 audit, the user's call (40-17 together live in 2026-27): replayed 151-137 (52.4%), 2023-24 to 2025-26 80-84.
    "fat_happy": ("Fat and happy", "fade", (151, 137), "on a 5+ game win streak and favored by 7+"),
    # 2026-12-06 audit (replay of the live code, 2018-19 and 2021-22 to 2025-26, both teams 8+ games):
    # both teams 11+ games (the luck gap means little earlier: 10-13 with 10 or fewer).
    "quiet_giant": ("The quiet giant vs the hype machine", "back", (86, 62),
                    "its record undersells its point differential while the opponent's record flatters its own (both 11+ games)"),
    # 2026-12-06 audit: replay record (claimed 217-181).
    "second_battle": ("Second battle", "back", (213, 187), "lost the last meeting within 10 days, now at home"),
    # 2026-12-06 audit: 0-1 days off only (fatigue story; 2+ days off went 17-20 for the fade).
    "running_fumes": ("Running on fumes", "fade", (85, 57),
                      "on a 5+ game win streak with 3+ wins by 5 or fewer in its last 10, 0-1 days off"),
    # 2026-12-06 audit: replay record (claimed 154-135).
    "sleeping_giant": ("The sleeping giant", "back", (156, 139),
                       "a winning team that lost 3 of its last 5, vs a team that won 4 of its last 5"),
    "body_clock": ("Body clock", "fade", (35, 19), "a Western team on the road in the East, tipping before 5 PM ET"),
    # 2026-12-06 audit: 0-1 days off only. It's a letdown right after a Christmas-week game, not holiday
    # rust: teams with 2+ days off (the holiday off) went 36-39 for the fade, the rest 46-24.
    "holiday": ("Holiday hangover", "fade", (46, 24),
                "favored Dec 26-28 with 0-1 days off: a letdown right after its Christmas-week game"),
    "dog_days": ("Dog days of February", "back", (41, 50), "home team, February, both teams .450-.550"),
    # 2026-12-06 audit: exactly 1 day off (2+ days off went 13-17 for the fade).
    "escape": ("Escape artists", "fade", (60, 43), "trailed by 10+ after three quarters and won its last game, 1 day off"),
    # Limited to 0-2 days off on 2026-12-06 (the user's call, after it fired on
    # the Wolves with 3 days off): 2021-22 to 2025-26 1 day off 55-39, 2 days
    # 25-10, 3+ days 9-10. The record is that span's 0-2-day games; the
    # 2018-19 games in the old 102-68 couldn't be split by rest.
    "jet_lag": ("Jet lag homecoming", "fade", (80, 49),
                "first home game after a 3+ game road trip that ended 2+ time zones west, 0-2 days off"),
    "schedule_loss": ("The schedule loss", "fade", (862, 760), "on the road, its 4th game in 6 nights, vs a rested team"),
    # 2026-12-06 audit: replay record (claimed 193-232).
    "friday": ("Friday night lights", "fade", (199, 237), "a road favorite on a Friday"),
    # 2026-12-06 audit: only when that loss was 31+ days ago. History's lean (fade) holds there
    # (fade 162-121); within 30 days the revenge story won (fade 99-112).
    "payback": ("Payback with interest", "back", (121, 162), "lost the last meeting this season by 25+, 31+ days ago"),
    "champions": ("Champions don't lose three", "back", (63, 50), "a .650+ team that lost its last two"),
    "shell_shocked": ("Shell-shocked", "back", (76, 86), "led by 10+ after three quarters last game and lost"),
    # 2026-12-06 audit: only when the star has missed 2-3 straight games (fade 231-190); out 4-14
    # games it was 341-366, and 15+ (241-187) is season-ending injuries and tanking, another story.
    "ghost_town": ("Ghost town", "fade", (231, 190), "an underdog whose top scorer has missed its last 2-3 games"),
    # WEAK (half weight) after the 2026-12-06 audit, the user's call (40-17 together live in 2026-27): replayed 185-202 back (fade 52.2%, p=0.4).
    "prodigal": ("The prodigal star", "back", (185, 202), "an underdog whose top scorer just returned after missing 2+"),
    # 2026-12-06 audit: replay record (claimed 176-152; covers from ESPN closing spreads).
    "emperor": ("The emperor's new clothes", "fade", (153, 134), "favored by 5+ while covering under 40% this season"),
    # WEAK (half weight) after the 2026-12-06 audit, the user's call (40-17 together live in 2026-27): replayed 93-83, 2023-24 to 2025-26 37-38;
    # 11-18 on a back-to-back and 16-24 in March-April.
    "steady": ("Steady Eddie", "back", (93, 83), "favored, after three straight wins by 5-15"),
    # 2026-12-06 audit: both teams on 0-2 days off (the "allowed 125+ last game" goes stale: with
    # either team on 3+ days off the fade went 10-16).
    "leaky": ("Leaky defense meets leaky defense", "back", (100, 127),
              "home team, both teams allowed 125+ last game, both on 0-2 days off"),
    # Letdown storylines (2026-11-14): a 5+ favorite vs a .450-or-worse team.
    # National TV = ESPN, ABC, TNT, NBC, Prime Video, Peacock (ESPN scoreboard
    # broadcasts). After a non-national win the underdog covered 47.9%.
    # 2026-11-14, from the Hawks @ Bulls game (Atlanta 4 days, Chicago 2): the
    # rested team covered 58.1% (186) at 4 vs 2 days; at home or as an underdog
    # 61.2%, every counted season positive; as a road favorite 10-12 (left out).
    "fresh_legs": ("Fresh legs", "back", (112, 71),
                   "4+ days since its last game vs an opponent on 2, at home or as an underdog"),
    # Home/away rest grid (2026-11-14): a 1-day rest edge does nothing; 2+ days
    # does, mostly for the home team. (4+ days vs 2 is NBA Stats rule 68.)
    # 2026-12-06 audit: replay record (claimed 117-82).
    "home_fresh": ("Fresh legs at home", "back", (113, 89),
                   "home team on 3 days since its last game vs a visitor on the second night of a back-to-back"),
    # Retired 2026-11-14 (no longer fires): its strong parts became the two
    # below, and what's left is 180-167 (51.9%). Kept so past entries resolve.
    "tired_hosts": ("Tired hosts", "fade", (389, 318),
                    "home team on the second night of a back-to-back vs a visitor with 2+ days"),
    # 2026-12-06 audit: replay record (claimed 47-32); 2023-24 to 2025-26 18-20.
    "road_fresh_fav": ("Rested road favorite", "back", (43, 36),
                       "road favorite on 3 days since its last game vs a home team on the second night of a back-to-back"),
    # 2026-12-06 audit: replay record (claimed 162-119).
    "road_fresh_dog": ("Fresh underdog on the road", "back", (157, 120),
                       "road underdog on 2 days since its last game vs a home team on the second night of a back-to-back"),
    # 2026-12-06 audit: replay record (claimed 147-114).
    "spotlight": ("Spotlight letdown", "fade", (140, 107),
                  "won its last game on national TV, now a 5+ favorite vs a weaker team and not on national TV"),
    # WEAK (half weight) after the 2026-12-06 audit, the user's call (40-17 together live in 2026-27): the live code replayed 252-231 (52.2%),
    # 2023-24 to 2025-26 139-142; its national-TV reason could never fire (spotlight took those games).
    "letdown": ("Letdown spot", "fade", (252, 231),
                "a 5+ favorite vs a weaker team right after a big game: a national-TV win over a .550+ team "
                "(tonight not national), a win over a classic rival, a 15+ point win over a .600+ team, or its "
                "3rd game in 4 nights vs a rested team"),
    # 2026-11-15, from Mavericks @ Cavaliers (Cleveland sat five of its rotation
    # on a back-to-back and won by 10 as an 8.5-point home underdog): the story
    # says back the gutted team (nothing to lose); history says fade it. Top 5
    # scorers by season points a game (5+ games), "out" = didn't play, players
    # gone 30+ days not counted. 3+ of 5 out: 46.5% ATS overall, at home 42.9%,
    # home underdog 39.7% (100-152, p=0.001), every counted season the fade's
    # way, unseen 2018-19 + 2021-22 24-48; on the road 50%. "Home underdog" was
    # chosen after looking and 4+ out isn't stronger (49.5%, 210 games).
    # 2026-12-06 audit: replay record, "out" = not in the box score (claimed 100-152).
    "gutted": ("Gutted home underdog", "back", (148, 205),
               "home underdog missing 3+ of its top 5 scorers (season points a game, 5+ games)"),
    # 2026-11-23, from Magic @ Wizards (Washington held Toronto to 99 and Chicago
    # to 94, then beat Orlando by 20 as a 4.5-point home underdog): a home team
    # whose last two opponents averaged 7+ under the league's points a game
    # (season to date) covered 54.1% (791-671, p=0.002), every counted season
    # positive, halves 55.5% / 53.0%; 12+ under 54.5%, 3-7 under 47.7%; on the
    # road the same defense was 52-53% (not significant). It holds apart from the
    # momentum rules (NBA Stats 51-54/57/60/62): stingy home teams covered ~54%
    # whether or not they had covered or won their last two (no momentum at all:
    # 53.5%), and a logistic fit with covering/winning streaks, ATS form, point
    # margin, win %, spread and rest left its effect unchanged (p=0.003). Judged
    # against what those two opponents usually score it's weaker (p=0.04), so part
    # of it may be slow, low-scoring games. Pairing it with a road team that won on
    # hot 3-point shooting added nothing.
    # 2026-12-01, from UCLA @ Michigan (Michigan won 18-16 in triple overtime while
    # outgained, then lost 45-0 at Ohio State): a "lucky win" test across six sports.
    # A team that won its last game by 3 or fewer, or in overtime, covered 44.5%
    # next time out (fade 54.9%, p<0.001 with the escape-artist games left out),
    # under 50% in 5 of 6 counted seasons; a win by 4-6 was 50.4%, so it stops at
    # 3 points. Winning while out-shot (worse eFG%) by 4+ was exactly 50%: it's the
    # close finish, not the shooting. College basketball showed the same (fade
    # 53.4%); NFL, MLB and soccer didn't. Skipped when Escape artists fires (that
    # game's comeback is already counted).
    # 2026-12-06 audit: 0-2 days off only (3+ days off went 22-27 for the fade, 4+ days 7-15).
    # 2026-12-11, the user's call ("add the OT win fade as a storyline"): overtime wins split off into their own
    # storyline (ot_win) so a game isn't counted twice; Close call is now regulation wins by 1-3 only. Replay
    # (2018-19 and 2021-22 to 2025-26, both teams 8+ games, 0-2 days off, escape-artist games left out): OT win
    # fade 175-116 (60.1%), halves 59/61; regulation by 1-3 fade 409-344 (54.3%), halves 52/57. This season's
    # Close call entries on OT wins (8 games, fade 5-3) were re-keyed to ot_win.
    "close_call": ("Close call", "fade", (409, 344), "won its last game by 3 or fewer in regulation, 0-2 days off"),
    # OT win vs a better-record team is also NBA Stats rule 2 (fade 83-36 in this replay); vs an equal or worse
    # record it's 92-80. Back-to-back 39-18, 1-2 days off 136-98; home 89-56, road 86-60; favorite 87-64,
    # underdog 87-52; any rest 189-131.
    "ot_win": ("Overtime hangover", "fade", (175, 116), "won its last game in overtime, 0-2 days off"),
    # 2026-12-11, the user's call, from an all-factor pair search (12,800 pairs with a game-level shuffle; this pair
    # was z 3.5, inside what luck throws up, so it's WEAK): in games 9-20 of its season, a team that lost the last
    # meeting this season with tonight's opponent by 15+ covered 63-37 (2018-19 and 2021-22 to 2025-26, both teams
    # 8+ games); left out when The second battle fires (lost within 10 days, home tonight: 16-8), 47-29 (61.8%),
    # every season positive (2025-26 7-7). A cliff: games 21-30 44.5%, 31-45 56.5%, later 48-49%; by margin 5-9
    # 46.9%, 10-14 63.8%, 15+ 63.0%. Home 40-20, road 23-17; underdog 48-26, favorite 14-11. 2026-27 (in the
    # search, so not a test): 16-4.
    # 2026-12-11, the user's call, from the cover-by-10+ deep dive: a team that missed the closing spread in each of
    # its last 3+ games with a line (pushes skipped) vs an opponent that used 8 or fewer players for 10+ minutes in
    # its last game (BoxCache.rotation). 230-156 (59.6%), 2018-19 and 2021-22 to 2025-26, both teams 8+ games,
    # halves 60/59; 2018-19 23-24, every other season positive. It climbs with the short bench (opponent used 7:
    # 31-13, 8: 198-142, 9: 51.8%, 10: 49.5%); streak 3 123-79, 4 41-45, 5+ 66-32; home 110-84, road 120-72,
    # favorite 92-59, underdog 138-96. Missed 3+ straight vs any opponent 52.7%. 2026-27 (in the search) 10-2.
    "short_bench": ("Slump meets a short bench", "back", (230, 156),
                    "missed the spread in each of its last 3+ games, vs an opponent that used 8 or fewer players for "
                    "10+ minutes in its last game"),
    "early_grudge": ("Early grudge", "back", (47, 29),
                     "games 9-20 of its season, lost the last meeting this season with tonight's opponent by 15+"),
    "lockdown": ("Lockdown at home", "back", (791, 671),
                 "home team whose last two opponents scored 7+ under the league average (points a game, season to date)"),
    # 2026-12-09, the user's call, from Magic @ Pistons 11-29 (Detroit won the first meeting 104-86 with the boards
    # even, 42-41; Orlando then out-rebounded Washington 52-37, Detroit was out-rebounded 49-52 by Milwaukee, and
    # Orlando won the rematch 108-101 as a 3.5-point underdog, 51-31 on the boards). A team that lost the last
    # meeting this season (not its last game), won the boards by 10+ in its last game, while tonight's opponent
    # lost the boards in its own last game: 170-131 (56.5%), 2018-19 and 2021-22 to 2025-26, both teams 8+
    # games; every season but 2024-25 (21-23) positive; home 56%, road 58%, favorite 56%, underdog 58%. The
    # same with the opponent out-rebounded by 10+ too: 60-41. It needs the lost meeting (the same rebounding
    # edges in any game: 51.8%), and the boards being even in that meeting adds nothing (it was the user's first
    # idea: 70-82). Rebounds were one of 11 stats tried (assists did about as well; turnovers, threes and free
    # throws nothing), so it's WEAK (half weight). Rebounds: players' rebounds summed (BoxCache).
    "board_revenge": ("Board revenge", "back", (170, 131),
                      "lost the last meeting this season, then won the boards by 10+ in its last game while tonight's "
                      "opponent lost the boards in its own last game"),
    # 2026-12-11, the user's call, from the cover-by-10+ deep dive (lib/nba_star_back.py, shared with NBA Stats
    # rule 72): a team's top scorer (season points a game, 5+ games, seen in its last 25) is back tonight after
    # missing its last game(s). The story says back his team; history says fade it when the other team lost its
    # last game: that team covered 240-153 (61.1%), 2018-19 and 2021-22 to 2025-26, both teams 8+ games, every
    # season positive, home 61%, road 62%, favorite 60%, underdog 62%. When the other team won its last game it's
    # 212-227, and a returning #2 or #3 scorer does nothing (49-51%). Found in a pair scan, so optimistic.
    # "Back tonight": ESPN's injury report before tip-off (not listed = plays), the box score once final.
    "star_back": ("The star is back", "back", (153, 240),
                  "its top scorer returns after missing its last game(s), vs a team that lost its last game"),
    # 2026-12-11, the user's call ("add the rule 72 sell 7 as a storyline too"): the same games, betting the team
    # that lost its last game at its spread minus 7 (sell 4 ~ +158, sell 7 ~ +241 at a -110 line, priced by
    # lib/altlines.alt_price). Replay: 144-263 (35.4%; break-even at +241 is 29.3%), +21.2% return at the model's
    # prices (at the posted spread +17.1%). Every game sold 7 returned -1.7% at those prices (-4.5% at the spread),
    # so the model prices sell 7 a little generously: about the same edge as the posted spread. Its entry has no
    # lean (weight 0): the same games as star_back, which is already in the tally; graded at the line sold 7.
    "star_back_sell7": ("The star is back: sold 7", "back", (144, 263),
                        "the team that lost its last game vs a returning top scorer, at its spread minus 7"),
    # 2026-12-11, the user's call, from 45 named travel scenarios (each with its bet set before looking; 3 at
    # z>=2 the story's way vs 0.9 by chance, p=0.05): a home team that played 8+ of its last 10 games on the
    # road covered 91-130 (fade 58.8%), 2018-19 and 2021-22 to 2025-26, both teams 8+ games, neutral sites out;
    # halves 62/56, no losing season; favorite 81-58, underdog 49-33 for the fade. It's a cliff, not a slope
    # (exactly 7 of 10 is 51.4%; the wider 7+ of its last 9 is 273-216, every season positive), and miles and
    # time zones did nothing in the same study, so it's WEAK (half weight).
    "road_weary": ("Road-weary host", "fade", (130, 91), "home team that played 8+ of its last 10 games on the road"),
}


def pos(name):
    """Possessive: "Bucks'" / "Heat's"."""
    return name + ("'" if name.endswith("s") else "'s")


# Storylines the user chose to count double in the card's "history leans"
# tally (2026-11-13): the comeback-win fade (NFL/NBA escape artists, CFB held
# on for dear life -- the same pattern in three sports), NBA jet lag (climbs
# with time zones crossed) and MLB rust (climbs with the layoff).
STRONG = {'escape', 'jet_lag'}


# Storylines counted as half a point (2026-11-13): their record doesn't hold
# up in both halves of the seasons, or the same idea went the other way in
# another sport.
WEAK = {'body_clock', 'letdown', 'fat_happy', 'prodigal', 'steady', 'board_revenge', 'road_weary', 'early_grudge'}  # letdown..steady: 2026-12-06 audit


def entry(key, team, opp, fact):
    name, says, (w, l), _ = STORIES[key]
    lw, ll = storyline_live.live("nba", key)  # graded since it went live
    w, l = w + lw, l + ll
    pct = 100 * w / (w + l)
    lean, lean_pct = (team, pct) if (pct > 50) == (says == "back") else (opp, 100 - pct)
    if pct == 50:
        lean = None
    return {"weight": 2 if key in STRONG else (0.5 if key in WEAK else 1), "live": f"{lw}-{ll}", "key": key, "name": name, "team": team, "says": says, "fact": fact, "record": f"{w}-{l}", "pct": round(pct, 1),
            "leans": lean, "leanPct": round(max(pct, 100 - pct), 1), "against": pct < 50}


SELL_PRICE = 241  # a -110 spread sold 7 (lib/altlines.alt_price), for the record's return


def sell_entry(key, team, opp, team_spread, sell, fact):
    """A storyline graded at an alternate line (the team's spread minus `sell`), kept out of the tally
    (no lean, weight 0): it repeats a storyline that's already counted."""
    name, says, (w, l), _ = STORIES[key]
    lw, ll = storyline_live.live("nba", key)
    w, l = w + lw, l + ll
    line = None if team_spread is None else team_spread - sell
    price = None if team_spread is None else alt_price("nba", "spread", team_spread, -110, line)
    return {"weight": 0, "live": f"{lw}-{ll}", "key": key, "name": name, "team": team, "says": says, "unit": f"sell {sell}",
            "sell": sell, "line": line, "price": price, "fact": fact, "record": f"{w}-{l}", "pct": round(100 * w / (w + l), 1),
            "breakEven": round(100 * 100 / (100 + SELL_PRICE), 1), "roi": round(100 * (w * SELL_PRICE / 100 - l) / (w + l), 1),
            "leans": None, "leanPct": None, "against": False}


def form(games):
    """Season-to-date facts from a team's prior games (oldest first)."""
    n = len(games)
    margins = [g["team_score"] - g["opp_score"] for g in games]
    wins = sum(1 for m in margins if m > 0)
    pd = sum(margins) / n
    streak = 0
    for m in reversed(margins):
        if (m > 0) == (margins[-1] > 0):
            streak += 1
        else:
            break
    return {"gp": n, "wp": wins / n, "pd": pd, "luck": wins / n - (0.5 + 0.033 * pd), "margins": margins,
            "streak": streak if margins[-1] > 0 else -streak, "w5": sum(1 for m in margins[-5:] if m > 0),
            "close_w10": sum(1 for m in margins[-10:] if 0 < m <= 5)}


def star_facts(points, games, team):
    """The team's top scorer (best per game, 5+ games): whether he missed the
    last two games, or played the last one after missing the one before."""
    tot = {}
    played = []
    for g in games:
        box = points.get(g["event_id"], team)
        if box is None:
            return None
        played.append(set(box))
        for pid, (pts, name) in box.items():
            t = tot.setdefault(pid, [0, 0, name])
            t[0] += 1
            t[1] += pts
    best = max(((v[1] / v[0], pid, v[2]) for pid, v in tot.items() if v[0] >= 5), default=None)
    if not best or len(played) < 2:
        return None
    sid = best[1]
    l1, l2 = sid in played[-1], sid in played[-2]
    run = 0  # straight games missed, most recent first
    for p in reversed(played):
        if sid in p:
            break
        run += 1
    return {"name": best[2], "ppg": best[0], "missed2": not l1 and not l2, "returned": l1 and not l2, "missed_run": run}


def tip_hour(time_str):
    """'7:30 PM ET' -> 19.5, or None."""
    try:
        t, ampm = time_str.replace("ET", "").split()[:2]
        h, m = (t.split(":") + ["0"])[:2]
        h = int(h) % 12 + (12 if ampm.upper() == "PM" else 0)
        return h + int(m) / 60
    except (AttributeError, ValueError):
        return None


NATIONAL_NETS = {"ESPN", "ABC", "TNT", "NBC", "Prime Video", "Peacock", "truTV", "HBO Max", "ESPN2", "TBS"}
RIVALS = {frozenset(p) for p in [
    ("Boston Celtics", "Los Angeles Lakers"), ("Boston Celtics", "Philadelphia 76ers"), ("Boston Celtics", "New York Knicks"),
    ("New York Knicks", "Brooklyn Nets"), ("Los Angeles Lakers", "LA Clippers"), ("Los Angeles Lakers", "Los Angeles Clippers"),
    ("Chicago Bulls", "Detroit Pistons"), ("New York Knicks", "Miami Heat"), ("Golden State Warriors", "Cleveland Cavaliers"),
    ("Dallas Mavericks", "San Antonio Spurs"), ("Houston Rockets", "San Antonio Spurs"), ("Dallas Mavericks", "Houston Rockets"),
    ("Los Angeles Lakers", "Golden State Warriors"), ("Phoenix Suns", "Los Angeles Lakers"), ("Miami Heat", "Boston Celtics"),
    ("Indiana Pacers", "New York Knicks"), ("Utah Jazz", "Denver Nuggets"), ("Milwaukee Bucks", "Chicago Bulls"),
    ("Philadelphia 76ers", "Brooklyn Nets"), ("Memphis Grizzlies", "Golden State Warriors")]}
_TV = {}


def national(session, date_str, a, b):
    """True when ESPN lists a national broadcast for a vs b on date_str, False
    when it lists the game without one, None when unknown."""
    if date_str not in _TV:
        try:
            evs = espn.fetch_scoreboard(session, "basketball", "nba", date_str.replace("-", ""))
        except Exception:
            return None  # not cached: retried on the next use
        day = []
        for ev in evs:
            comp = ev["competitions"][0]
            names = [c["team"]["displayName"] for c in comp["competitors"]]
            nets = set()
            for bc in comp.get("broadcasts") or []:
                if (bc.get("market") or "").lower() == "national":
                    nets.update(bc.get("names") or [])
            for gb in comp.get("geoBroadcasts") or []:
                if ((gb.get("market") or {}).get("type") or "").lower() == "national":
                    nets.add((gb.get("media") or {}).get("shortName"))
            day.append((names, bool(nets & NATIONAL_NETS)))
        _TV[date_str] = day
    for names, nat in _TV[date_str]:
        if any(_same_team(a, x) for x in names) and any(_same_team(b, x) for x in names):
            return nat
    return None


def record_before(games, before):
    """Win pct from a team's games before a date (None with no games)."""
    gs = [g for g in games if g["date"] < before]
    return sum(g["won"] for g in gs) / len(gs) if gs else None


def top_scorers(points, games, date_str, n=5):
    """[(ppg, player_id, name)] for the team's top n scorers by points a game
    (5+ games), leaving out players who haven't played in 30+ days (long-term
    injuries and trades, as backtested). None if a box score is missing."""
    D = date.fromisoformat(date_str)
    tot = {}
    for g in games:
        box = points.get(g["event_id"], g["team"])
        if box is None:
            return None
        for pid, (pts, name) in box.items():
            t = tot.setdefault(pid, [0, 0, name, g["date"]])
            t[0] += 1
            t[1] += pts
            t[3] = max(t[3], g["date"])
    ranked = sorted(((v[1] / v[0], pid, v[2]) for pid, v in tot.items()
                     if v[0] >= 5 and (D - date.fromisoformat(v[3])).days < 30), reverse=True)
    return ranked[:n] if len(ranked) >= n else None


def reb_margin(points, g, team):
    """Rebounds minus the opponent's in game g (players' rebounds summed), or None."""
    if str(g.get("event_id", "")).startswith("manual-"):
        return None
    reb = points._entry(g["event_id"]).get("reb") or {}
    mine = next((v for k, v in reb.items() if _same_team(k, team)), None)
    theirs = next((v for k, v in reb.items() if not _same_team(k, team)), None)
    return None if mine is None or theirs is None or len(reb) != 2 else mine - theirs


def league_ppg(by_team, date_str):
    """League points per team-game this season before date_str (None under 40 team-games)."""
    s0 = ns.season_start(date_str)
    pts = [g["team_score"] for games in (by_team or {}).values() for g in games
           if s0 <= g["date"] < date_str and g.get("team_score") is not None]
    return sum(pts) / len(pts) if len(pts) >= 40 else None


def team_side(session, points, q_cache, date_str, team, opp, is_home, prior, opp_prior, my_spread, tip, by_team=None,
              out_ids=None, plays=None):
    """Storylines about `team` tonight."""
    out = []
    D = date.fromisoformat(date_str)
    t, o = form(prior), form(opp_prior)
    last = prior[-1]
    rest = (D - date.fromisoformat(last["date"])).days
    orest = (D - date.fromisoformat(opp_prior[-1]["date"])).days
    sp = my_spread
    rec = f"{round(t['wp'] * t['gp'])}-{t['gp'] - round(t['wp'] * t['gp'])}"

    if t["streak"] >= 5 and sp is not None and sp <= -7:  # fat_happy: WEAK (half weight) after the 2026-12-06 audit (replay ~52%; 40-17 together live in 2026-27 when audited)
        out.append(entry("fat_happy", team, opp, f"{team} has won {t['streak']} straight and is a {sp:+g} favorite."))
    if t["luck"] <= -0.05 and o["luck"] >= 0.10 and t["gp"] >= 11 and o["gp"] >= 11:  # 11+ games: 2026-12-06 audit
        out.append(entry("quiet_giant", team, opp, f"{pos(team)} point differential ({t['pd']:+.1f} a game) is better than "
                                                   f"its {rec} record, and {pos(opp)} record is better than its {o['pd']:+.1f}."))
    meets = [g for g in prior if g["opp"] == opp or _same_team(g["opp"], opp)]
    if meets:
        m = meets[-1]
        margin = m["team_score"] - m["opp_score"]
        days = (D - date.fromisoformat(m["date"])).days
        if days <= 10 and margin < 0 and is_home:
            out.append(entry("second_battle", team, opp, f"{team} lost to {opp} {m['team_score']:g}-{m['opp_score']:g} "
                                                         f"{days} days ago and is at home tonight."))
        if margin <= -15 and len(prior) <= 19 and not (days <= 10 and is_home):  # early_grudge (second_battle takes those)
            out.append(entry("early_grudge", team, opp, f"{team} lost to {opp} {m['team_score']:g}-{m['opp_score']:g} "
                                                        f"({m['date']}) and plays game {len(prior) + 1} of its season tonight."))
        if margin <= -25 and days > 30:  # 31+ days ago: 2026-12-06 audit
            out.append(entry("payback", team, opp, f"{team} lost the last meeting {m['team_score']:g}-{m['opp_score']:g} "
                                                   f"({m['date']})."))
        if margin < 0 and m["event_id"] != last["event_id"]:
            mr = reb_margin(points, last, team)
            olast = opp_prior[-1]
            orr = reb_margin(points, olast, opp) if mr is not None and mr >= 10 else None
            if orr is not None and orr < 0:
                out.append(entry("board_revenge", team, opp,
                                 f"{team} lost to {opp} {m['team_score']:g}-{m['opp_score']:g} ({m['date']}), then won the boards "
                                 f"by {mr:g} vs {last['opp']} last game; {opp} lost them by {-orr:g} to {olast['opp']} in its last game."))
    if t["streak"] >= 5 and t["close_w10"] >= 3 and rest <= 2:  # 0-1 days off: 2026-12-06 audit
        out.append(entry("running_fumes", team, opp, f"{team} has won {t['streak']} straight, {t['close_w10']} of its last 10 "
                                                     f"by 5 or fewer."))
    if t["wp"] >= 0.55 and t["w5"] <= 2 and o["w5"] >= 4:
        out.append(entry("sleeping_giant", team, opp, f"{team} ({rec}) is {t['w5']}-{min(5, t['gp']) - t['w5']} in its last "
                                                      f"five; {opp} is {o['w5']}-{min(5, o['gp']) - o['w5']}."))
    if not is_home and team in WEST_FAR and opp in EAST and tip is not None and tip < 17:
        out.append(entry("body_clock", team, opp, f"{team} plays at {opp} with an early tip."))
    if (D.month, D.day) in ((12, 26), (12, 27), (12, 28)) and sp is not None and sp < 0 and rest <= 2:  # 2026-12-06 audit
        out.append(entry("holiday", team, opp, f"{team} is a {sp:+g} favorite right after Christmas."))
    if is_home and D.month == 2 and 0.45 <= t["wp"] <= 0.55 and 0.45 <= o["wp"] <= 0.55:
        out.append(entry("dog_days", team, opp, f"February, {team} and {opp} both near .500."))
    q = ns.quarter_data(session, q_cache, last["date"])
    qe = next((v for v in q.values() if team in v["teams"] and last["opp"] in v["teams"]), None)
    trailed = ns.trailed_after_three(qe, team, last["opp"]) if qe else None
    escaped = trailed is not None and trailed >= 10 and last["won"] and rest == 2  # as escape fires (2026-12-06 audit)
    lm = last["team_score"] - last["opp_score"]
    ot = bool(qe) and len(qe["teams"].get(team) or []) > 4
    if lm > 0 and ot and not escaped and rest <= 3:  # ot_win: split from close_call 2026-12-11
        out.append(entry("ot_win", team, opp, f"{team} beat {last['opp']} {last['team_score']:g}-{last['opp_score']:g} "
                                              f"in overtime last time out."))
    elif lm > 0 and lm <= 3 and not escaped and rest <= 3:  # 0-2 days off: 2026-12-06 audit
        out.append(entry("close_call", team, opp, f"{team} beat {last['opp']} {last['team_score']:g}-{last['opp_score']:g}"
                                                  f" last time out."))
    if trailed is not None:
        if trailed >= 10 and last["won"] and rest == 2:  # exactly 1 day off: 2026-12-06 audit
            out.append(entry("escape", team, opp, f"{team} trailed {last['opp']} by {trailed:g} after three quarters and won "
                                                  f"{last['team_score']:g}-{last['opp_score']:g}."))
        if trailed <= -10 and not last["won"]:
            out.append(entry("shell_shocked", team, opp, f"{team} led {last['opp']} by {-trailed:g} after three quarters and lost "
                                                         f"{last['team_score']:g}-{last['opp_score']:g}."))
    if is_home and not last["is_home"]:
        trip = 0
        for g in reversed(prior):
            if g["is_home"]:
                break
            trip += 1
        zh, zl = time_zone(team), time_zone(last["opp"])
        if False and trip >= 3 and zh is not None and zl is not None and zh - zl >= 2 and rest <= 3:  # NBA Stats rule 71 since 2026-12-06
            out.append(entry("jet_lag", team, opp, f"{pos(team)} first home game after a {trip}-game road trip that ended at "
                                                   f"{last['opp']}, {zh - zl} time zones west, "
                                                   f"{'on a back-to-back' if rest == 1 else str(rest - 1) + (' day' if rest == 2 else ' days') + ' off'}."))
    in6 = 1 + sum(1 for g in prior if (D - date.fromisoformat(g["date"])).days <= 5)
    if not is_home and in6 >= 4 and orest >= 2:
        out.append(entry("schedule_loss", team, opp, f"{pos(team)} {in6}th game in 6 nights, on the road; {opp} has had "
                                                     f"{orest - 1} day{'s' if orest != 2 else ''} off."))
    if not is_home and D.weekday() == 4 and sp is not None and sp < 0:
        out.append(entry("friday", team, opp, f"{team} is a {sp:+g} road favorite on a Friday."))
    if t["wp"] >= 0.65 and t["streak"] == -2:
        out.append(entry("champions", team, opp, f"{team} ({rec}) lost its last two."))
    if sp is not None and sp > 0:
        st = star_facts(points, prior, team)
        if st and st["missed2"] and st["missed_run"] <= 3:  # out 2-3 straight: 2026-12-06 audit
            out.append(entry("ghost_town", team, opp, f"{pos(team)} top scorer {st['name']} ({st['ppg']:.1f} a game) missed its "
                                                       f"last two games; {team} is a {sp:+g} underdog."))
        if st and st["returned"]:  # prodigal: WEAK (half weight) after the 2026-12-06 audit (replay ~52%; 40-17 together live in 2026-27 when audited)
            out.append(entry("prodigal", team, opp, f"{pos(team)} top scorer {st['name']} ({st['ppg']:.1f} a game) returned last "
                                                     f"game after missing the one before; {team} is a {sp:+g} underdog."))
    if sp is not None and sp <= -5 and t["gp"] >= 10:
        covers = []
        for g in prior:
            hs = ns.home_spread_of(g["event_id"])
            if hs is None:
                continue
            cm = g["team_score"] - g["opp_score"] + (hs if g["is_home"] else -hs)
            if cm != 0:
                covers.append(cm > 0)
        if len(covers) >= 8 and sum(covers) / len(covers) < 0.4:
            out.append(entry("emperor", team, opp, f"{team} is a {sp:+g} favorite but has covered {sum(covers)} of "
                                                   f"{len(covers)} this season."))
    if sp is not None and sp < 0 and len(t["margins"]) >= 3 and all(5 <= m <= 15 for m in t["margins"][-3:]):  # steady: WEAK (half weight) after the 2026-12-06 audit (replay ~52%; 40-17 together live in 2026-27 when audited)
        out.append(entry("steady", team, opp, f"{team} won its last three by "
                                              f"{', '.join(f'{m:g}' for m in reversed(t['margins'][-3:]))}."))
    if False and rest >= 4 and orest == 2 and (is_home or (sp is not None and sp > 0)):  # promoted to NBA Stats rule 68
        out.append(entry("fresh_legs", team, opp, f"{team} has had {rest} days since its last game ({last['date']}), {opp} 2"
                                                  f"{', and ' + team + ' is at home' if is_home else ''}"
                                                  f"{', as a ' + format(sp, '+g') + ' underdog' if sp is not None and sp > 0 else ''}."))
    if is_home and rest == 3 and orest == 1:
        out.append(entry("home_fresh", team, opp, f"{team} is at home on 3 days' rest; {opp} played last night ({opp_prior[-1]['date']})."))
    if not is_home and orest == 1 and sp is not None:
        if rest == 3 and sp < 0:
            out.append(entry("road_fresh_fav", team, opp, f"{team} is a {sp:+g} road favorite on 3 days' rest; {opp} "
                                                          f"played last night ({opp_prior[-1]['date']})."))
        if rest == 2 and sp > 0:
            out.append(entry("road_fresh_dog", team, opp, f"{team} is a {sp:+g} road underdog on 2 days' rest; {opp} "
                                                          f"played last night ({opp_prior[-1]['date']})."))
    if False and is_home and rest == 1 and orest >= 2:  # Tired hosts, retired 2026-11-14
        out.append(entry("tired_hosts", team, opp, f"{team} played last night ({last['date']}) and is at home vs {opp}, "
                                                   f"which has had {orest} days since its last game."))
    # Letdown storylines: a 5+ favorite vs a .450-or-worse team.
    if sp is not None and sp <= -5 and o["wp"] <= 0.45:
        won_by = last["team_score"] - last["opp_score"]
        prev_opp_games = (by_team or {}).get(next((k for k in (by_team or {}) if _same_team(last["opp"], k)), ""), [])
        pwp = record_before([g for g in prev_opp_games if g["date"] >= ns.season_start(date_str)], last["date"])
        prev_nat = national(session, last["date"], team, last["opp"]) if won_by > 0 else None
        now_nat = national(session, date_str, team, opp)
        spot = won_by > 0 and prev_nat is True and now_nat is False
        if spot:
            out.append(entry("spotlight", team, opp, f"{team} beat {last['opp']} {last['team_score']:g}-{last['opp_score']:g} "
                                                     f"on national TV and is a {sp:+g} favorite tonight off national TV."))
        reasons = []
        if spot and pwp is not None and pwp >= 0.55:
            reasons.append(f"it just beat {last['opp']} on national TV")
        if won_by > 0 and frozenset((team, last["opp"])) in RIVALS:
            reasons.append(f"it just beat rival {last['opp']}")
        if won_by >= 15 and pwp is not None and pwp >= 0.60:
            reasons.append(f"it just beat {last['opp']} ({pwp:.3f}) by {won_by:g}")
        if 1 + sum(1 for g in prior if (D - date.fromisoformat(g["date"])).days <= 3) >= 3 and orest >= 2:
            reasons.append(f"it's playing its 3rd game in 4 nights and {opp} is rested")
        if reasons and not spot:  # letdown: WEAK (half weight) after the 2026-12-06 audit (replay ~52%; 40-17 together live in 2026-27 when audited)
            out.append(entry("letdown", team, opp, f"{team} is a {sp:+g} favorite vs {opp} ({round(o['wp'] * o['gp'])}-"
                                                   f"{o['gp'] - round(o['wp'] * o['gp'])}): " + "; ".join(reasons) + "."))
    if is_home and last["opp_score"] >= 125 and opp_prior[-1]["opp_score"] >= 125 and rest <= 3 and orest <= 3:  # 2026-12-06 audit
        out.append(entry("leaky", team, opp, f"{team} allowed {last['opp_score']:g} last game and {opp} allowed "
                                             f"{opp_prior[-1]['opp_score']:g}."))
    if is_home and len(prior) >= 2:
        lg = league_ppg(by_team, date_str)
        g1, g2 = prior[-1], prior[-2]
        if lg is not None and (g1["opp_score"] + g2["opp_score"]) / 2 <= lg - 7:
            under = lg - (g1["opp_score"] + g2["opp_score"]) / 2
            out.append(entry("lockdown", team, opp, f"{team} held {g1['opp']} to {g1['opp_score']:g} and {g2['opp']} to "
                                                    f"{g2['opp_score']:g}, {under:.1f} under the league's {lg:.1f} a game, "
                                                    f"and is at home."))
    if is_home and len(prior) >= 10:
        road10 = sum(1 for g in prior[-10:] if not g["is_home"])
        if road10 >= 8:
            out.append(entry("road_weary", team, opp, f"{team} is home after playing {road10} of its last 10 games "
                                                      f"on the road."))
    misses = 0
    for g in reversed(prior):  # short_bench: straight games missing the closing spread (pushes, no line skipped)
        hs = ns.home_spread_of(g["event_id"])
        if hs is None:
            continue
        cm = g["team_score"] - g["opp_score"] + (hs if g["is_home"] else -hs)
        if cm == 0:
            continue
        if cm > 0:
            break
        misses += 1
    if misses >= 3:
        olast = opp_prior[-1]
        rot = points.rotation(olast["event_id"], opp)
        if rot is not None and rot <= 8:
            out.append(entry("short_bench", team, opp, f"{team} has missed the spread {misses} straight, and {opp} used only "
                                                       f"{rot} players for 10+ minutes in its last game (vs {olast['opp']})."))
    if plays is not None and not opp_prior[-1]["won"]:  # star_back: the other team lost its last game
        star = nba_star_back.returning_star(points, prior, team)
        if star and plays(team, star) is True:
            out.append(entry("star_back", team, opp, nba_star_back.fact(team, opp, star, opp_prior[-1]) + "."))
            out.append(sell_entry("star_back_sell7", opp, team, None if sp is None else -sp, 7,
                                  f"{opp} at its spread sold 7 points, the same spot as The star is back."))
    if is_home and sp is not None and sp > 0 and out_ids is not None:
        top = top_scorers(points, [dict(g, team=team) for g in prior], date_str)
        gone = [(ppg, name) for ppg, pid, name in (top or []) if pid in out_ids]
        if len(gone) >= 3:
            out.append(entry("gutted", team, opp, f"{team} is a {sp:+g} home underdog without {len(gone)} of its top 5 "
                                                  f"scorers: " + ", ".join(f"{nm} ({ppg:.1f})" for ppg, nm in gone) + "."))
    return out


# Storylines about playing at home or on the road. Their backtests had a real
# home team (neutral sites left out), so they don't fire at a neutral site
# (2026-12-12: lockdown, road_weary and friday fired on the Cup final at
# Hinkle Fieldhouse).
HOME_ROAD_KEYS = {"second_battle", "body_clock", "dog_days", "jet_lag", "schedule_loss", "friday", "fresh_legs",
                  "home_fresh", "road_fresh_fav", "road_fresh_dog", "tired_hosts", "leaky", "lockdown", "road_weary",
                  "gutted"}


def neutral_ids():
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "raw", "neutral_sites.json")) as f:
            return set((json.load(f).get("nba") or {}).keys())
    except (OSError, ValueError):
        return set()


def storylines_for(session, points, by_team, q_cache, date_str, home, away, home_spread, tip, out_fn=None, plays=None,
                   neutral=False):
    """out_fn(team) -> set of player ids out tonight (None if unknown);
    plays(team, star) -> is that team's returning top scorer playing tonight
    (lib/nba_star_back.plays: True / False / "watch" / None); neutral: the
    game is at a neutral site (home/road storylines left out)."""
    s0 = ns.season_start(date_str)

    def resolve(name):
        if name in by_team:
            return name
        return next((k for k in by_team if _same_team(name, k)), None)

    h, a = resolve(home), resolve(away)
    if not h or not a:
        return []
    hp = [g for g in by_team[h] if s0 <= g["date"] < date_str]
    ap = [g for g in by_team[a] if s0 <= g["date"] < date_str]
    if len(hp) < 8 or len(ap) < 8:  # as backtested: both teams 8+ games
        return []
    out = team_side(session, points, q_cache, date_str, h, a, True, hp, ap, home_spread, tip, by_team,
                    out_fn(home) if out_fn else None, plays=plays)
    out += team_side(session, points, q_cache, date_str, a, h, False, ap, hp,
                     None if home_spread is None else -home_spread, tip, by_team, plays=plays)
    if neutral:
        out = [e for e in out if e["key"] not in HOME_ROAD_KEYS]
    # Name teams as the slate does.
    names = {h: home, a: away}
    for e in out:
        e["team"] = names.get(e["team"], e["team"])
        if e["leans"]:
            e["leans"] = names.get(e["leans"], e["leans"])
    return out


class _NotIn:
    """Player ids that aren't in a finished game's box score."""

    def __init__(self, played):
        self.played = played

    def __contains__(self, pid):
        return pid not in self.played


def out_fn(tonight, g, final, points):
    """team -> player ids out tonight: ESPN's injury report ("Out") before
    tip-off, or who isn't in the box score once the game is final (as
    backtested). None when unknown."""
    t = next((v for (a, h), v in tonight.items() if _same_team(a or "", g["away"]) and _same_team(h or "", g["home"])), None)
    if t is None:
        return None

    def f(team):
        if final:
            boxes = points._entry(t["id"]).get("pts", {})
            box = next((v for k, v in boxes.items() if _same_team(k, team)), None)
            return _NotIn(set(box)) if box else None
        return t["out"](team)
    return f


def plays_fn(tonight, g, final, points):
    """(team, star) -> is the returning top scorer playing tonight? ESPN's
    injury report before tip-off, the box score once the game is final, None
    (unknown) in between or when ESPN doesn't list the game."""
    t = next((v for (a, h), v in tonight.items() if _same_team(a or "", g["away"]) and _same_team(h or "", g["home"])), None)
    if t is None:
        return None

    def f(team, star):
        if final:
            boxes = points._entry(t["id"]).get("pts", {})
            box = next((v for k, v in boxes.items() if _same_team(k, team)), None)
            return nba_star_back.plays(star, box=box) if box else None
        if t.get("state") != "pre":
            return None
        return nba_star_back.plays(star, statuses=t["status"](team))
    return f


def is_neutral(tonight, g, nids):
    t = next((v for (a, h), v in tonight.items() if _same_team(a or "", g["away"]) and _same_team(h or "", g["home"])), None)
    if g.get("neutral"):
        return True
    return bool(t) and (t.get("neutral") or str(t.get("id")) in nids)


def game_state(tonight, g):
    t = next((v for (a, h), v in tonight.items() if _same_team(a or "", g["away"]) and _same_team(h or "", g["home"])), None)
    return (t or {}).get("state")


def main():
    # --backfill: also finished games (this season's games before storylines
    # went live, from the games before each one); run storyline_records.py after.
    backfill = "--backfill" in sys.argv
    # --only KEY[,KEY]: on finished games, add just these storylines and leave
    # the rest as frozen before tip-off (for a storyline added later).
    only = next((a.split("=", 1)[1].split(",") for a in sys.argv[1:] if a.startswith("--only=")), None)
    dates = [a for a in sys.argv[1:] if not a.startswith("--")] or [today_et_str()]
    session = espn.make_session()
    points = ns.BoxCache(session)

    def regular(g, team):
        if str(g["event_id"]).startswith("manual-"):
            return True
        t = points.season_type(g["event_id"])
        if t is None:
            return ns.manual.team_game("nba", g["date"], team) is not None
        return t == 2

    by_team = {team: [g for g in games if regular(g, team)] for team, games in ns.load_team_logs().items()}
    q_cache = {}
    nids = neutral_ids()
    try:
        for date_str in dates:
            doc = store.read_doc("nba", date_str)
            if doc is None:
                print(f"{date_str}: no NBA slate.")
                continue
            regular_today = ns.regular_season_games(session, date_str)
            tonight = ns.tonight_games(session, date_str)
            changed = 0
            for g in doc.get("games", []):
                final = isinstance(g.get("awayScore"), (int, float))
                if not g.get("away") or not g.get("home") or (final and not backfill and not only):
                    continue  # started or final: keep what was there before tip-off
                if only and not final:
                    continue
                if not regular_today.get((g["away"], g["home"]), True):
                    new = []
                else:
                    new = storylines_for(session, points, by_team, q_cache, date_str, g["home"], g["away"],
                                         g.get("statsSpread", g.get("homeSpread")), tip_hour(g.get("time")),
                                         out_fn(tonight, g, final, points), plays_fn(tonight, g, final, points),
                                         neutral=is_neutral(tonight, g, nids))
                    if not final and game_state(tonight, g) != "pre":
                        # Tipped off but no score on the slate yet: who plays was settled
                        # before tip-off, so keep the star_back entries as they were.
                        keep = ("star_back", "star_back_sell7")
                        new = [e for e in new if e["key"] not in keep] + \
                              [e for e in g.get("storylines") or [] if e.get("key") in keep]
                if only:
                    old = g.get("storylines") or []
                    have = {(e["key"], e["team"]) for e in old}
                    add = [dict(e, backfill=True) for e in new if e["key"] in only and (e["key"], e["team"]) not in have]
                    new = old + add
                if new != (g.get("storylines") or []):
                    if new:
                        g["storylines"] = new
                    else:
                        g.pop("storylines", None)
                    changed += 1
                for e in new:
                    print(f"  {g['away']} @ {g['home']}: {e['name']} ({e['team']}) -> leans {e['leans']} {e['leanPct']}%")
            if changed:
                store.write_doc("nba", date_str, doc)
            print(f"{date_str}: storylines on {sum(1 for g in doc.get('games', []) if g.get('storylines'))} game(s).")
    finally:
        points.save()


if __name__ == "__main__":
    main()
