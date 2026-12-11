"""The star-back fade: one check shared by NBA Stats rule 72
(scripts/nba_stats_signals.py) and the NBA storyline "The star is back"
(scripts/nba_storylines.py).

A team's top scorer (season points a game, 5+ games played, seen in the team's
last 25 games) missed its last game or more and plays tonight. The story says
back his team; history says fade it WHEN the other team lost its last game:
that other team covered 61.1% (240-153) on 2018-19 and 2021-22 to 2025-26, both
teams 8+ games, every season positive, about the same home and road, favorite
and underdog. When the other team won its last game it's 48.3% (212-227), and a
returning #2 or #3 scorer does nothing (49-51%). Found on 2026-12-11 in the
cover-by-10+ deep dive's pair scan, so the record is optimistic.

"Plays tonight": the backtest used who actually played. Before tip-off it's
ESPN's injury report for the game: not listed = expected to play; listed with
a WATCH status (questionable, doubtful, day-to-day) = not known yet (nothing
fires; the caller may show an injury watch); anything else listed (Out,
suspended...) = not playing. On a finished game it's the box score.
"""
from lib.nba_absence import WATCH

MIN_GAMES = 8        # both teams, as backtested
STAR_GAMES = 5       # games the top scorer needs this season
SEEN_WITHIN = 25     # ...and he must have played within the team's last 25 games
MIN_REGULARS = 5     # as backtested: the team has 5+ such players


def returning_star(points, prior, team):
    """`team`'s top scorer if he missed its last game: {id, name, ppg, missed
    (straight games)}. None when he played it, or a box score is missing.
    prior: the team's games this season before tonight, oldest first; points:
    the NBA Stats BoxCache."""
    tot = {}
    n = len(prior)
    for i, g in enumerate(prior):
        if str(g.get("event_id", "")).startswith("manual-"):
            if i == n - 1:
                return None  # can't tell who played a hand-entered last game
            continue
        box = points.get(g["event_id"], team)
        if box is None:
            return None
        for pid, v in box.items():
            if not v:
                continue
            t = tot.setdefault(pid, [0, 0, v[1], i])
            t[0] += 1
            t[1] += v[0]
            t[3] = i
    reg = [(v[1] / v[0], pid, v) for pid, v in tot.items() if v[0] >= STAR_GAMES and n - 1 - v[3] < SEEN_WITHIN]
    if len(reg) < MIN_REGULARS:
        return None
    ppg, pid, v = max(reg, key=lambda x: (x[0], x[1]))
    missed = n - 1 - v[3]
    if missed < 1:
        return None
    return {"id": pid, "name": v[2], "ppg": ppg, "missed": missed}


def plays(star, statuses=None, box=None):
    """Is the returning star playing tonight? True / False, "watch" (listed
    questionable, doubtful or day-to-day: {..., "status"} is set on `star`),
    or None when unknown. box: tonight's finished box score for his team
    ({player id: ...}); statuses: {player id: (name, status)} from ESPN's
    injury report before tip-off (lib/nba_absence.injury_status)."""
    if box is not None:
        return star["id"] in box
    if statuses is None:
        return None
    st = statuses.get(star["id"])
    if st is None or st[1] in ("probable", "available", "active"):
        return True
    if st[1] in WATCH:
        star["status"] = st[1].title()
        return "watch"
    return False


def fact(team, opp, star, last, name_opp=True):
    """The sentence both the rule and the storyline show. team = the returning
    star's team, opp = the team being backed, last = opp's last game.
    name_opp=False starts "lost its last game..." (the rule's text already
    names the team it backs)."""
    n = star["missed"]
    apos = "'" if team.endswith("s") else "'s"
    return (f"{opp + ' ' if name_opp else ''}lost its last game ({last['team_score']:g}-{last['opp_score']:g} "
            f"{'vs' if last['is_home'] else 'at'} {last['opp']}), and {team}{apos} top scorer {star['name']} "
            f"({star['ppg']:.1f} a game) is back tonight after missing {n} game{'s' if n != 1 else ''}")
