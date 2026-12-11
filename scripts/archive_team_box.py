#!/usr/bin/env python3
"""Each finished NFL and college football game's team yards and turnovers, in
total and by quarter, for the cards' "Net yards" and "Turnover margin" running
lines (the user's ask, 2026-11-29). Basketball (NBA, and NCAAB games of teams
that have been on our slates) the same with rebounds in place of yards
(2026-11-29): box-score `totalRebounds` and `totalTurnovers` (team turnovers
included), quarters (NCAAB halves) from the play-by-play's rebound and
turnover plays. MLB (2026-11-29): hits and errors, by innings 1-3 / 4-6 /
7-9+ from the play-by-play (hits to the batting team, an error to the team in
the field; ESPN tags a play with the fielding team; play-by-play hits are
scaled to the box score's). Soccer: shots on target and corners won (box score only,
no halves), matches of clubs that have been on our slates.

Writes data/raw/team_box/<sport>.json:
  {event id: {team: [total yards, turnovers, [yards Q1..], [turnovers Q1..]]}}
Football rows add a 5th item, [scrimmage plays, successful plays, [plays by
quarter], [successful by quarter]] (success rate,
the user's ask 2026-12-02: 40% of the yards needed on 1st down, 60% on 2nd, all
on 3rd/4th; kneels, spikes, two-point tries and penalties left out); games saved
before it are fetched again once.
Football rows add a 6th item (2026-12-10, the user's ask: net passing and net
rushing): [net passing yards, rushing yards, [passing by quarter], [rushing by
quarter]] (a sack is passing in the NFL, rushing in college, as in ESPN's box
scores). Basketball rows add a 7th: [FTM, FTA, 3PM, 3PA, [FTM by period], [3PM
by period]] (net free throws, net 3s made), and an 8th (2026-12-11): [assists, assisted
3PM, assisted 2PM, [assisted baskets by period]] (box score's assists; assisted baskets from the play-by-play, whose
text names the passer). Games saved before are fetched again once.
Totals are ESPN's box score (`totalYards`, `turnovers`). The quarter split
comes from the play-by-play: each offensive play's yards (rushes, passes,
sacks; not kicks, returns or penalties) and each turnover, credited to the
drive's offense; build_site.py scales a team's quarter yards to its box-score
total (the play-by-play runs up to ~150 yards off it). Overtime is folded into
the fourth quarter. Every finished game in data/raw/schedule/<sport>.json, once;
at most MAX_FETCH a sport a run (env TEAM_BOX_MAX). Scoring run, after
archive_schedule.py.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import espn, props, store  # noqa: E402

OUT = os.path.join(store.REPO_ROOT, "data", "raw", "team_box")
SPORTS = {"nfl": "2026-09-01", "cfb": "2026-08-20", "nba": "2026-10-20", "ncaab": "2026-11-01",
          "mlb": "2026-03-25", "soccer": "2026-07-01"}
NPER = {"nfl": 4, "cfb": 4, "nba": 4, "ncaab": 2, "mlb": 3}
HITS = {"Single", "Double", "Triple", "Home Run"}
URLP = {"soccer": "soccer/all"}
MAX_FETCH = int(os.environ.get("TEAM_BOX_MAX", "300"))
OFFENSE = {"Rush", "Pass Reception", "Pass Incompletion", "Sack", "Passing Touchdown", "Rushing Touchdown",
           "Pass Interception Return", "Interception", "Interception Return Touchdown", "Fumble Recovery (Own)",
           "Fumble Recovery (Opponent)", "Fumble Return Touchdown", "Fumble", "Safety", "Pass"}
RUSH = {"Rush", "Rushing Touchdown"}
PASS = {"Pass Reception", "Pass Incompletion", "Sack", "Passing Touchdown", "Pass Interception Return",
        "Interception", "Interception Return Touchdown", "Pass"}


def _n(v):
    try:
        return float(str(v).split("-")[0])
    except (TypeError, ValueError):
        return None


def _att(v):
    """Attempts from a "made-attempted" box-score value ("35-60" -> 60.0)."""
    try:
        return float(str(v).split("-")[1])
    except (TypeError, ValueError, IndexError):
        return None


def parse_bball(d, sport):
    """{team: [rebounds, turnovers, [q rebounds], [q turnovers], [FGA, FTA, offensive
    rebounds, turnovers, points]]} from a basketball summary (the 5th item for
    offensive/defensive efficiency, the user's ask 2026-12-02: possessions = FGA -
    offensive rebounds + turnovers + 0.44 x FTA), [possessions by period from the
    play-by-play, raw]]."""
    comp = ((d.get("header") or {}).get("competitions") or [{}])[0]
    if not ((comp.get("status") or {}).get("type") or {}).get("completed"):
        return None
    n = NPER[sport]
    out, ids = {}, {}
    pts = {(c.get("team") or {}).get("displayName"): _n(c.get("score")) for c in comp.get("competitors") or []}
    for t in (d.get("boxscore") or {}).get("teams") or []:
        name = (t.get("team") or {}).get("displayName")
        ids[str((t.get("team") or {}).get("id"))] = name
        st = {x.get("name"): x.get("displayValue") for x in t.get("statistics") or []}
        out[name] = [_n(st.get("totalRebounds")), _n(st.get("totalTurnovers") or st.get("turnovers")), [0.0] * n, [0] * n,
                     [_att(st.get("fieldGoalsMade-fieldGoalsAttempted")), _att(st.get("freeThrowsMade-freeThrowsAttempted")),
                      _n(st.get("offensiveRebounds")), _n(st.get("totalTurnovers") or st.get("turnovers")), pts.get(name)],
                     [0.0] * n,
                     [_n(st.get("freeThrowsMade-freeThrowsAttempted")), _att(st.get("freeThrowsMade-freeThrowsAttempted")),
                      _n(st.get("threePointFieldGoalsMade-threePointFieldGoalsAttempted")),
                      _att(st.get("threePointFieldGoalsMade-threePointFieldGoalsAttempted")), [0] * n, [0] * n],
                     [_n(st.get("assists")), 0, 0, [0] * n]]
    for p in d.get("plays") or []:
        name = ids.get(str((p.get("team") or {}).get("id")))
        if name not in out:
            continue
        q = min(n, max(1, int(((p.get("period") or {}).get("number")) or 1))) - 1
        typ = (p.get("type") or {}).get("text") or ""
        ft = "FreeThrow" in typ.replace(" ", "")   # NBA "Free Throw - 1 of 2", NCAAB "MadeFreeThrow"
        if "Rebound" in typ:
            out[name][2][q] += 1
        if "Turnover" in typ:
            out[name][3][q] += 1
        # possessions by period (raw play-by-play: FGA - offensive rebounds + turnovers + 0.44 FTA;
        # build_site.py scales them to the box score's total)
        if p.get("shootingPlay") and not ft:
            out[name][5][q] += 1
        elif ft:
            out[name][5][q] += 0.44
        if "Offensive" in typ and "Rebound" in typ:
            out[name][5][q] -= 1
        if "Turnover" in typ:
            out[name][5][q] += 1
        # free throws and threes made by period (the user's ask, 2026-12-10: net free throws / net 3s)
        if p.get("scoringPlay"):
            if ft:
                out[name][6][4][q] += 1
            elif p.get("scoreValue") == 3:
                out[name][6][5][q] += 1
            # assisted baskets (the user's ask, 2026-12-11: assists in the net-points chart): ESPN's
            # play text names the passer, "X makes layup (Y assists)"
            if not ft and p.get("scoreValue") in (2, 3) and "assist" in (p.get("text") or "").lower():
                out[name][7][1 if p.get("scoreValue") == 3 else 2] += 1
                out[name][7][3][q] += 1
    return out or {"skip": True}


def parse_mlb(d):
    """{team: [hits, errors, [hits by thirds], [errors by thirds]]} from an MLB summary."""
    comp = ((d.get("header") or {}).get("competitions") or [{}])[0]
    if not ((comp.get("status") or {}).get("type") or {}).get("completed"):
        return None
    out, ids = {}, {}
    for c in comp.get("competitors") or []:
        name = (c.get("team") or {}).get("displayName")
        ids[str((c.get("team") or {}).get("id"))] = name
        out[name] = [_n(c.get("hits")), _n(c.get("errors")), [0.0] * 3, [0] * 3]
    names, errs = list(out), []
    for p in d.get("plays") or []:
        # ESPN puts the team in the field on a play (checked against the box score's hits)
        field = ids.get(str((p.get("team") or {}).get("id")))
        if field not in out:
            continue
        bat = next((n for n in names if n != field), None)
        third = min(2, (max(1, int(((p.get("period") or {}).get("number")) or 1)) - 1) // 3)
        typ = (p.get("type") or {}).get("text") or ""
        if typ in HITS and bat:
            out[bat][2][third] += 1
        if "error" in (p.get("text") or "").lower() and typ not in HITS and "Pitch" not in typ:
            errs.append((third, field, bat))
    # ESPN's team on an error play isn't consistent: use whichever way round matches
    # the box score's errors, else put each team's errors in the last third
    for pick in (1, 2):
        tally = {n: [0, 0, 0] for n in names}
        for third, f, b in errs:
            tally[f if pick == 1 else b][third] += 1
        if all(sum(tally[n]) == (out[n][1] or 0) for n in names):
            for n in names:
                out[n][3] = tally[n]
            break
    else:
        for n in names:
            out[n][3] = [0, 0, int(out[n][1] or 0)]
    return out or {"skip": True}


def parse_soccer(d):
    """{team: [shots on target, corners won, [], []]} from a soccer summary (no halves)."""
    comp = ((d.get("header") or {}).get("competitions") or [{}])[0]
    if not ((comp.get("status") or {}).get("type") or {}).get("completed"):
        return None
    out = {}
    for t in (d.get("boxscore") or {}).get("teams") or []:
        st = {x.get("name"): x.get("displayValue") for x in t.get("statistics") or []}
        if st.get("shotsOnTarget") is None:
            continue
        out[(t.get("team") or {}).get("displayName")] = [_n(st.get("shotsOnTarget")), _n(st.get("wonCorners")), [], []]
    return out if len(out) == 2 else {"skip": True}


def _norm(n):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFKD", n or "") if not unicodedata.combining(c)).lower().replace(".", "").strip()


def slate_teams(sport):
    """Every team that has been on one of our slates for this sport (NCAAB: only those games are fetched)."""
    import glob
    names = set()
    for path in glob.glob(os.path.join(store.REPO_ROOT, "data", sport, "*.json")):
        try:
            with open(path, encoding="utf-8") as f:
                for g in json.load(f).get("games") or []:
                    names.update(x for x in (g.get("away"), g.get("home")) if x)
        except (OSError, ValueError):
            continue
    return names


def _success(p):
    """1 when a scrimmage play gained 40% of the yards needed on 1st down, 60% on
    2nd, all of them on 3rd/4th (a touchdown always), 0 when not, None for plays
    that don't count (kneels, spikes, two-point tries, no down)."""
    txt = (p.get("text") or "").lower()
    if "kneel" in txt or "spike" in txt or "two-point" in txt or "two point" in txt:
        return None
    st = p.get("start") or {}
    down, dist = st.get("down"), st.get("distance")
    if not down or down < 1 or dist is None:
        return None
    if p.get("scoringPlay") and "touchdown" in txt and "return" not in (((p.get("type") or {}).get("text")) or "").lower():
        return 1
    need = {1: 0.4, 2: 0.6}.get(down, 1.0) * float(dist)
    return 1 if float(p.get("statYardage") or 0) >= need else 0


def parse(d, sport="nfl"):
    if sport in ("nba", "ncaab"):
        return parse_bball(d, sport)
    if sport == "mlb":
        return parse_mlb(d)
    if sport == "soccer":
        return parse_soccer(d)
    """{team: [yards, turnovers, [q yards x4], [q turnovers x4]]} from an ESPN summary, or None if not final."""
    comp = ((d.get("header") or {}).get("competitions") or [{}])[0]
    if not ((comp.get("status") or {}).get("type") or {}).get("completed"):
        return None
    out = {}
    for t in (d.get("boxscore") or {}).get("teams") or []:
        name = (t.get("team") or {}).get("displayName")
        st = {x.get("name"): x.get("displayValue") for x in t.get("statistics") or []}
        out[name] = [_n(st.get("totalYards")), _n(st.get("turnovers")), [0.0] * 4, [0] * 4, [0, 0, [0] * 4, [0] * 4],
                     [_n(st.get("netPassingYards")), _n(st.get("rushingYards")), [0.0] * 4, [0.0] * 4]]
    for dr in (d.get("drives") or {}).get("previous") or []:
        off = (dr.get("team") or {}).get("displayName")
        if off not in out:
            continue
        for p in dr.get("plays") or []:
            q = min(4, max(1, int(((p.get("period") or {}).get("number")) or 1))) - 1
            typ = (p.get("type") or {}).get("text") or ""
            if typ in OFFENSE and not p.get("isPenalty"):
                out[off][2][q] += float(p.get("statYardage") or 0)
                # passing / rushing yards by quarter (2026-12-10): a sack is passing in the NFL's
                # box score, rushing in college's; fumbles go nowhere (build_site.py settles
                # each quarter split to the box-score totals)
                if typ in RUSH or (typ == "Sack" and sport == "cfb"):
                    out[off][5][3][q] += float(p.get("statYardage") or 0)
                elif typ in PASS:
                    out[off][5][2][q] += float(p.get("statYardage") or 0)
                ok = _success(p)
                if ok is not None:
                    out[off][4][0] += 1
                    out[off][4][1] += ok
                    out[off][4][2][q] += 1
                    out[off][4][3][q] += ok
            if p.get("isTurnover"):
                out[off][3][q] += 1
    return out or {"skip": True}


def main():
    os.makedirs(OUT, exist_ok=True)
    session = espn.make_session()
    only = [a for a in sys.argv[1:] if a in SPORTS]   # optional: just these sports (a backfill)
    for sport, start in SPORTS.items():
        if only and sport not in only:
            continue
        path = os.path.join(OUT, f"{sport}.json")
        try:
            with open(path, encoding="utf-8") as f:
                have = json.load(f)
        except (OSError, ValueError):
            have = {}
        try:
            with open(os.path.join(store.REPO_ROOT, "data", "raw", "schedule", f"{sport}.json"), encoding="utf-8") as f:
                dates = json.load(f).get("dates") or {}
        except (OSError, ValueError):
            continue
        keep = {_norm(n) for n in slate_teams(sport)} if sport in ("ncaab", "soccer") else None
        def missing(eid):  # not saved, or a football/basketball game saved before its 5th item (2026-12-02)
            e = have.get(eid)
            if e is None:
                return True
            if not isinstance(e, dict) or "skip" in e:
                return False
            rows_ = [v for v in e.values() if isinstance(v, list)]
            if sport in ("nfl", "cfb"):   # needs [plays, successful, [by quarter], [by quarter]] (2026-12-02)
                # and [passing yards, rushing yards, [by quarter], [by quarter]] (2026-12-10)
                return any(len(v) < 6 or not isinstance(v[4], list) or len(v[4]) < 4 for v in rows_)
            if sport in ("nba", "ncaab"):  # needs the possession inputs and possessions by period (2026-12-02)
                return any(len(v) < 8 or len(v[7]) < 4 for v in rows_)   # free throws / threes made (2026-12-10), assists (2026-12-11)
            return False
        todo = [str(r[4]) for d in sorted(dates) if d >= start for r in dates[d]
                if len(r) > 6 and r[5] is not None and missing(str(r[4]))
                and (keep is None or _norm(r[0]) in keep or _norm(r[1]) in keep)]
        got = 0
        for eid in todo[:MAX_FETCH]:
            try:
                d = session.get(f"https://site.api.espn.com/apis/site/v2/sports/{URLP.get(sport) or props.espn_path(sport)}/summary?event={eid}",
                                timeout=25).json()
            except Exception as exc:  # noqa: BLE001
                print(f"{sport} {eid}: {exc.__class__.__name__}")
                continue
            res = parse(d, sport)
            if res is not None:
                have[eid] = res
                got += 1
        with open(path, "w", encoding="utf-8") as f:
            json.dump(have, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
            f.write("\n")
        print(f"{sport} team box: {got} fetched, {max(0, len(todo) - got)} still to fetch, {len(have)} saved")


if __name__ == "__main__":
    main()
