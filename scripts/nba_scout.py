"""NBA scouting reports: every game's box score and play-by-play from ESPN,
turned into the facts a scout would write about (possession battle, the star's
shot diet and passing, the supporting cast, glass, runs, the 4th quarter) and a
short written analysis per game.

  python scripts/nba_scout.py fetch 2025-26 [2024-25 ...]   # ESPN -> data/raw/nba_scout/<season>.json
  python scripts/nba_scout.py text 2025-26                   # -> data/reports/nba_scout/<season>/<YYYY-MM>.md

A season's game list comes from ESPN's regular-season scoreboards. Lines are
ESPN pickcenter's (DraftKings) closing spread and total from the game summary.
The facts file keeps no raw play-by-play, only what the report and the
next-game pattern tests use.
"""
import json
import os
import re
import sys
import concurrent.futures as cf
from collections import Counter
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "nba_scout")
REPORTS = os.path.join(ROOT, "data", "reports", "nba_scout")
BASE = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba"

STAT_NAMES = {
    "fieldGoalsMade-fieldGoalsAttempted": ("fgm", "fga"),
    "threePointFieldGoalsMade-threePointFieldGoalsAttempted": ("tpm", "tpa"),
    "freeThrowsMade-freeThrowsAttempted": ("ftm", "fta"),
}
SINGLE = {"offensiveRebounds": "oreb", "defensiveRebounds": "dreb", "totalRebounds": "reb",
          "assists": "ast", "steals": "stl", "blocks": "blk", "turnovers": "tov",
          "totalTurnovers": "ttov", "fouls": "pf", "fastBreakPoints": "fbp",
          "pointsInPaint": "pip", "turnoverPoints": "ptov", "largestLead": "lead"}


def season_label(end_year):
    return f"{end_year - 1}-{str(end_year)[2:]}"


def season_events(session, end_year):
    """Regular-season event ids for the season ending in end_year."""
    y = end_year - 1
    months = [f"{y}10", f"{y}11", f"{y}12"] + [f"{end_year}{m:02d}" for m in range(1, 7)]
    ids = {}
    for ym in months:
        for lim in (1000, 300):
            try:
                evs = session.get(f"{BASE}/scoreboard?dates={ym}&limit={lim}&seasontype=2",
                                  timeout=30).json().get("events", []) or []
            except Exception as exc:  # noqa: BLE001
                print(f"scoreboard {ym}: {exc}")
                continue
            for e in evs:
                if e.get("season", {}).get("type") == 2 and \
                        e["competitions"][0]["status"]["type"].get("completed"):
                    ids[e["id"]] = e["date"]
    return ids


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _et_date(iso):
    t = datetime.fromisoformat(iso.replace("Z", "+00:00"))
    return (t - timedelta(hours=5)).date().isoformat()  # ET (EST; close enough for game dates)


def _clock(p):
    c = p.get("clock", {}).get("displayValue", "0")
    if ":" in c:
        m, s = c.split(":")
        left = int(m) * 60 + float(s)
    else:
        left = float(c or 0)
    per = p.get("period", {}).get("number", 1)
    return per, left


def _zone(text):
    if "three point" in text:
        return "3"
    m = re.search(r"(\d+)-foot", text)
    ft = int(m.group(1)) if m else 0
    if ft <= 4:
        return "rim"
    return "short" if ft <= 14 else "mid"


def facts(j):
    """One game's facts from an ESPN summary, or None if it isn't usable."""
    comp = j["header"]["competitions"][0]
    side_of = {c["team"]["id"]: c["homeAway"] for c in comp["competitors"]}
    g = {"date": _et_date(comp["date"]), "neutral": bool(comp.get("neutralSite"))}
    for c in comp["competitors"]:
        s = c["homeAway"]
        g[s] = c["team"]["displayName"]
        g[s + "Abbr"] = c["team"].get("abbreviation")
        g[s + "Score"] = int(float(c["score"]))
        g[s + "Q"] = [int(float(x["displayValue"])) for x in c.get("linescores", [])]
    # closing line (DraftKings via pickcenter)
    pc = (j.get("pickcenter") or [{}])[0]
    hs = None
    try:
        hs = float(pc["pointSpread"]["home"]["close"]["line"])
    except (KeyError, TypeError, ValueError):
        if pc.get("spread") is not None and pc.get("details"):
            fav = pc["details"].split()[0]
            hs = -abs(pc["spread"]) if fav == g.get("homeAbbr") else abs(pc["spread"])
            if pc["details"].upper().startswith("EVEN"):
                hs = 0.0
    g["homeSpread"] = hs
    g["total"] = _num(pc.get("overUnder"))
    try:
        g["totalOpen"] = float(pc["total"]["over"]["open"]["line"].lstrip("ou"))
        g["homeSpreadOpen"] = float(pc["pointSpread"]["home"]["open"]["line"])
    except (KeyError, TypeError, ValueError, AttributeError):
        pass
    # team box
    teams = {}
    for t in j["boxscore"]["teams"]:
        s = side_of.get(t["team"]["id"])
        if not s:
            return None
        st = {}
        for x in t.get("statistics", []):
            n, v = x.get("name"), x.get("displayValue")
            if n in STAT_NAMES and v and "-" in v:
                a, b = v.split("-")
                st[STAT_NAMES[n][0]], st[STAT_NAMES[n][1]] = int(a), int(b)
            elif n in SINGLE:
                st[SINGLE[n]] = _num(v)
        teams[s] = st
    if set(teams) != {"home", "away"}:
        return None
    # players
    players = {"home": [], "away": []}
    for p in j["boxscore"].get("players", []):
        s = side_of.get(p["team"]["id"])
        if not s or not p.get("statistics"):
            continue
        lab = p["statistics"][0]["labels"]
        for a in p["statistics"][0]["athletes"]:
            vals = a.get("stats") or []
            if not vals or len(vals) != len(lab):
                continue
            d = dict(zip(lab, vals))
            if (_num(d.get("MIN")) or 0) < 5:
                continue

            def mk(k):
                x = d.get(k, "0-0").split("-")
                return int(x[0] or 0), int(x[1] or 0)
            fgm, fga = mk("FG")
            tpm, tpa = mk("3PT")
            ftm, fta = mk("FT")
            players[s].append({
                "id": a["athlete"]["id"], "n": a["athlete"]["displayName"], "st": bool(a.get("starter")),
                "min": _num(d.get("MIN")), "pts": int(_num(d.get("PTS")) or 0), "fgm": fgm, "fga": fga,
                "tpm": tpm, "tpa": tpa, "ftm": ftm, "fta": fta, "reb": int(_num(d.get("REB")) or 0),
                "ast": int(_num(d.get("AST")) or 0), "tov": int(_num(d.get("TO")) or 0),
                "stl": int(_num(d.get("STL")) or 0), "blk": int(_num(d.get("BLK")) or 0),
                "oreb": int(_num(d.get("OREB")) or 0), "pm": _num(str(d.get("+/-", "0")).replace("+", "")) or 0})
    for pl in players.values():  # zero fields left out to keep the files small
        for x in pl:
            for k in [k for k, v in x.items() if v in (0, False) and k not in ("pts", "ast", "fga", "fgm", "st", "pm")]:
                del x[k]
    g["players"] = players
    # play-by-play: shot zones (team and each player), runs, leads, 4th quarter, clutch
    zones = {"home": Counter(), "away": Counter()}
    pz = {}
    prev = (0, 0)
    run_side, run_pts = None, 0
    best_run = {"home": 0, "away": 0}
    max_lead = {"home": 0, "away": 0}
    clutch = False
    q4 = {"home": 0, "away": 0}
    lead_q4_start = None
    for p in j.get("plays", []):
        t = p.get("text", "") or ""
        s = side_of.get((p.get("team") or {}).get("id"))
        per, left = _clock(p)
        if p.get("shootingPlay") and s and "free throw" not in t:
            z = _zone(t)
            made = bool(p.get("scoringPlay"))
            zones[s][z + "A"] += 1
            zones[s][z + "M"] += made
            aid = ((p.get("participants") or [{}])[0].get("athlete") or {}).get("id")
            if aid:
                c = pz.setdefault(aid, Counter())
                c[z + "A"] += 1
                c[z + "M"] += made
        a, h = p.get("awayScore", prev[0]), p.get("homeScore", prev[1])
        if per == 4 and lead_q4_start is None:
            lead_q4_start = prev[1] - prev[0]
        if (a, h) != prev:
            for side, pts in (("away", a - prev[0]), ("home", h - prev[1])):
                if pts <= 0:
                    continue
                if per >= 4:
                    q4[side] += pts if per == 4 else 0
                if run_side == side:
                    run_pts += pts
                else:
                    run_side, run_pts = side, pts
                best_run[side] = max(best_run[side], run_pts)
            prev = (a, h)
            max_lead["home"] = max(max_lead["home"], h - a)
            max_lead["away"] = max(max_lead["away"], a - h)
        if per >= 4 and left <= 300 and abs(prev[1] - prev[0]) <= 5:
            clutch = True
    g["zones"] = {s: dict(v) for s, v in zones.items()}
    tops = {max(pl, key=lambda x: (x["pts"], x["fga"]))["id"] for pl in players.values() if pl}
    g["playerZones"] = {k: dict(v) for k, v in pz.items() if k in tops}  # each team's top scorer
    g["bestRun"] = best_run
    g["maxLead"] = max_lead
    g["clutch"] = clutch
    g["leadQ4"] = lead_q4_start
    g["teams"] = teams
    return g


def fetch(label):
    from lib import espn
    end_year = int(label.split("-")[0]) + 1
    os.makedirs(RAW, exist_ok=True)
    path = os.path.join(RAW, f"{label}.json")
    have = json.load(open(path)) if os.path.exists(path) else {}
    s = espn.make_session()
    ids = season_events(s, end_year)
    todo = [e for e in ids if e not in have]
    print(f"{label}: {len(ids)} games, {len(todo)} to fetch")

    def one(eid):
        try:
            j = s.get(f"{BASE}/summary?event={eid}", timeout=30).json()
            return eid, facts(j)
        except Exception as exc:  # noqa: BLE001
            return eid, {"error": str(exc)[:200]}
    done = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for eid, g in ex.map(one, todo):
            if g and "error" not in g:
                have[eid] = g
            else:
                print(eid, g)
            done += 1
            if done % 200 == 0:
                print(done, flush=True)
                json.dump(have, open(path, "w"), separators=(",", ":"))
    json.dump(have, open(path, "w"), separators=(",", ":"))
    print(f"{label}: saved {len(have)}")


if __name__ == "__main__":
    cmd, labels = sys.argv[1], sys.argv[2:]
    if cmd == "fetch":
        for lab in labels:
            fetch(lab)
    elif cmd == "text":
        from nba_scout_text import write_season
        for lab in labels:
            write_season(lab)
