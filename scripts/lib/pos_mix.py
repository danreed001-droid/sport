"""Who carries a basketball team's scoring: guards, wings or bigs (2026-12-23, the user's ask: show the
major players on the trend line, "Houston a lot is on centers and forwards, Memphis guards and small
forwards ... that way I can see matches of big teams vs guard teams").

Groups come from lib/nba_dvp.py's derived positions (season to date): guards = PG + SG, wings = SF,
bigs = PF + C. A team's share of points by group this season is set against the league's (`kind`): of
the groups TYPE_MIN points of share or more above the league, the one scoring the most points, else "balanced"
(2026-12-24, the user's call: 61% guards / 34% wings is a guard team, though the wings are further above the league).
Tonight's type (`tn` "t") goes by who is expected to play, so a team without its big men isn't a big team.
Only games before the slate's date count. Context, never a pick."""
from collections import defaultdict

from lib import nba_dvp

GROUP = {"PG": 0, "SG": 0, "SF": 1, "PF": 2, "C": 2}
TYPE_MIN = 6.0      # points of share above the league (one SD between teams is about 12)
MIN_GAMES = 3       # saved games before a team gets a type


# Tonight's projection (2026-12-23, the user's ask: "for the upcoming match show where the team will likely get its
# points from, accounting for players out or in"). Each player's minutes (half season average, half last 5 games) times
# his chance of playing, filled up to a full game's minutes (no one past 38), times his points a minute.
# This season's NBA games since 11-19 with the injury report saved before tip (432 team-games): off by 6.4 points of
# share a group against 7.4 for the season's shares, 6.9 against 8.8 in the 184 where absences moved it 5+. The team's
# total points are no better than its season average.
P_LISTED = {"questionable": .5, "day-to-day": .5, "doubtful": .25, "probable": .9}
MAX_MIN = 38.0


def kind(s, lg):
    """0 guards | 1 wings | 2 bigs | 3 balanced, from shares of points and the league's."""
    up = [i for i in range(3) if s[i] - lg[i] >= TYPE_MIN]
    return max(up, key=lambda i: s[i]) if up else 3


def _chance(status, played_last, minutes, recent, full_report, report):
    s = str(status or "").lower()
    if s in nba_dvp.OUTISH or s.startswith("suspen"):
        return 0.0
    if s:
        return P_LISTED.get(s, .5)
    if played_last:
        return 1.0 if minutes >= 15 else max(recent, .4)
    if minutes >= 20 and report and not full_report:   # a regular who missed the last game and is no longer listed
        return 1.0 if recent > 0 else .5
    return recent * .8 if report else 0.0              # no injury report (college): only the last game's players


def project(sport, rows_by_game, team, pos, last, injuries):
    """One team's scoring tonight: {"s": shares in %, "pt": points by group, "p": [[name, position, points]] top 5,
    "out": [[name, position, points a game, status]], "back": [[name, position, points a game]]} or None.
    `injuries`: {athlete id: status} for this team (ESPN's report, 5 a team at most)."""
    full = 200.0 if sport == "ncaab" else 240.0
    report, own = sport == "nba", defaultdict(dict)
    for i, rows in enumerate(rows_by_game):
        for r in rows:
            if r[4]:
                own[r[0]][i] = r
    n, mins, rate, out, back, name = len(rows_by_game), {}, {}, [], [], {}
    for pid, g in own.items():
        if pid not in pos or last.get(pid) != team:
            continue
        pl = [g[i] for i in sorted(g)]
        m, m5 = sum(r[4] for r in pl) / len(pl), sum(r[4] for r in pl[-5:]) / len(pl[-5:])
        ppg = sum(r[5] for r in pl) / len(pl)
        recent = sum(1 for i in range(max(0, n - 5), n) if i in g) / min(5, n)
        st = injuries.get(pid)
        w = _chance(st, n - 1 in g, m, recent, len(injuries) >= 5, report)
        name[pid] = [pl[-1][1], pos[pid]]
        if (st or (n - 1 not in g and not w)) and ppg >= 5:
            out.append(name[pid] + [round(ppg, 1), str(st or "missed the last game").lower()])
        elif n - 1 not in g and w >= .5 and m >= 20:
            back.append(name[pid] + [round(ppg, 1)])
        if w:
            mins[pid] = w * (m + m5) / 2
            rate[pid] = sum(r[5] for r in pl) / sum(r[4] for r in pl)
    if not mins:
        return None
    for _ in range(6):
        f = full / sum(mins.values())
        mins = {k: min(MAX_MIN, v * f) for k, v in mins.items()}
    pts, g3 = {k: v * rate[k] for k, v in mins.items()}, [0.0, 0.0, 0.0]
    for k, v in pts.items():
        g3[GROUP[pos[k]]] += v
    if not sum(g3):
        return None
    return {"s": [round(100 * x / sum(g3)) for x in g3], "pt": [round(x) for x in g3],
            "p": [name[k] + [round(v)] for k, v in sorted(pts.items(), key=lambda x: -x[1])[:5]],
            "out": sorted(out, key=lambda x: -x[2])[:6], "back": sorted(back, key=lambda x: -x[2])[:4]}


def build(sport, start, slate_date, injuries=None):
    """`injuries`: {team: {athlete id: status}} for the teams playing tonight (each gets "tn", `project`, and
    "act", what it did, once that game is in the box file).
    {"lg": [g, w, b] league share of points in %, "teams": {team: {"n", "s": [g, w, b], "t": 0|1|2|3
    (3 = balanced) or None, "tn": tonight (`project`, plus "t": tonight's type, NBA)}},
    "games": {(event id, team): [[g, w, b] points, [[name, position, points] x3]]},
    "night": {(event id, team): its type that night, by who played}} or None."""
    games, heights = nba_dvp._load(sport)
    tonight = [x[2] for x in games if x[0] == slate_date]
    games = [x for x in games if start <= x[0] < slate_date]
    if not games:
        return None
    pos = nba_dvp.derive_positions(games, heights, sport == "ncaab")
    tot, n, per, night = defaultdict(lambda: [0.0, 0.0, 0.0]), defaultdict(int), {}, {}
    pm = defaultdict(lambda: [0.0, 0.0])   # each player's points and minutes this season
    for _d, _e, e in games:
        for rows in e["players"].values():
            for r in rows:
                if r[4]:
                    pm[r[0]][0] += r[5]
                    pm[r[0]][1] += r[4]
    last = {}
    mine = defaultdict(list)
    for _d, eid, e in games:   # in date order
        for team, rows in e["players"].items():
            if team in (injuries or {}):
                mine[team].append(rows)
            pts, top, exp = [0.0, 0.0, 0.0], [], [0.0, 0.0, 0.0]
            for r in rows:
                last[r[0]] = team
                if r[0] not in pos or not r[4]:
                    continue
                pts[GROUP[pos[r[0]]]] += r[5]
                exp[GROUP[pos[r[0]]]] += r[4] * pm[r[0]][0] / pm[r[0]][1]
                top.append([r[1], pos[r[0]], r[5]])
            if not sum(pts):
                continue
            n[team] += 1
            for i in range(3):
                tot[team][i] += pts[i]
            night[(str(eid), team)] = exp
            top.sort(key=lambda x: -x[2])
            per[(str(eid), team)] = [[round(x) for x in pts], [[a, b, round(c)] for a, b, c in top[:3]]]
    lg = [sum(v[i] for v in tot.values()) for i in range(3)]
    lg = [100 * x / sum(lg) for x in lg]
    # each past game's type by who played it: their minutes that night x their season points a minute, so one
    # player's hot night doesn't change it (2026-12-24, the user's ask: past games in [brackets] too)
    night = {k: kind([100 * x / sum(v) for x in v], lg) for k, v in night.items() if sum(v)}
    teams = {}
    for team, v in tot.items():
        s = [100 * x / sum(v) for x in v]
        teams[team] = {"n": n[team], "s": [round(x) for x in s], "t": None if n[team] < MIN_GAMES else kind(s, lg)}
    for team, inj in (injuries or {}).items():
        if team not in teams or n[team] < MIN_GAMES:
            continue
        tn = project(sport, mine[team], team, pos, last, inj)
        if not tn:
            continue
        if sport == "nba":   # college has no injury report: its projection is no closer than the season, so no tonight's type
            tn["t"] = kind(tn["s"], lg)
        for e in tonight:
            if team in e["players"]:
                g3, top = [0, 0, 0], sorted((r for r in e["players"][team] if r[4]), key=lambda r: -r[5])
                for r in top:   # someone with no games before tonight goes by ESPN's position
                    g3[GROUP.get(pos.get(r[0]) or {"G": "SG", "C": "C"}.get(r[2], "SF"))] += r[5]
                tn["act"] = [[round(x) for x in g3], [[r[1], pos.get(r[0]) or {"G": "SG", "C": "C"}.get(r[2], "SF"), round(r[5])] for r in top[:3]]]
        teams[team]["tn"] = tn
    return {"lg": [round(x) for x in lg], "teams": teams, "games": per, "night": night}
