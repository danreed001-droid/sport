"""Written scouting reports from data/raw/nba_scout/<season>.json (see
nba_scout.py): one short analysis per game, a Markdown file per month in
data/reports/nba_scout/<season>/. `derive` is also what the next-game pattern
tests read.
"""
import json
import os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "nba_scout")
REPORTS = os.path.join(ROOT, "data", "reports", "nba_scout")
OTHER = {"home": "away", "away": "home"}
# player fields saved only when non-zero (data/raw/nba_scout keeps the files small)
PDEF = {k: 0 for k in ("min", "pts", "fgm", "fga", "tpm", "tpa", "ftm", "fta", "reb", "ast", "tov",
                       "stl", "blk", "oreb", "pm")}
PDEF["st"] = False


def short(name):
    return "Blazers" if name == "Portland Trail Blazers" else name.split()[-1]


def poss_(name):
    return name + ("'" if name.endswith("s") else "'s")


def _z(z, k):
    return (z or {}).get(k, 0)


def derive(g):
    """Per-side numbers a scout reads: {"home": {...}, "away": {...}, "game": {...}}."""
    out = {}
    T = g["teams"]
    for s in ("home", "away"):
        t, o = T[s], T[OTHER[s]]
        tov = t.get("ttov") or t.get("tov") or 0
        poss = t["fga"] - (t.get("oreb") or 0) + tov + 0.44 * t["fta"]
        out[s] = {"poss": poss, "tov": tov}
    for s in ("home", "away"):
        t, o = T[s], T[OTHER[s]]
        me, op = out[s], out[OTHER[s]]
        pts = g[s + "Score"]
        poss = (me["poss"] + op["poss"]) / 2
        att = t["fga"] + 0.44 * t["fta"]
        players = [dict(PDEF, **p) for p in g["players"].get(s, [])]
        star = max(players, key=lambda p: (p["pts"], p["fga"])) if players else None
        zones = g["playerZones"].get(star["id"]) if star else None
        bench = [p for p in players if not p["st"]]
        rest_fgm = t["fgm"] - (star["fgm"] if star else 0)
        rest_fga = t["fga"] - (star["fga"] if star else 0)
        rest_tpm = t["tpm"] - (star["tpm"] if star else 0)
        rest_tpa = t["tpa"] - (star["tpa"] if star else 0)
        z = g.get("zones", {}).get(s, {})
        shots = sum(_z(z, k + "A") for k in ("rim", "short", "mid", "3")) or 1
        me.update({
            "pts": pts, "opp": g[OTHER[s] + "Score"], "margin": pts - g[OTHER[s] + "Score"],
            "pace": poss, "ppp": pts / poss if poss else 0,
            "fga": t["fga"], "fgaDiff": t["fga"] - o["fga"], "att": att, "attDiff": att - (o["fga"] + 0.44 * o["fta"]),
            "efg": (t["fgm"] + 0.5 * t["tpm"]) / t["fga"] if t["fga"] else 0,
            "oefg": (o["fgm"] + 0.5 * o["tpm"]) / o["fga"] if o["fga"] else 0,
            "tpm": t["tpm"], "tpa": t["tpa"], "tp": t["tpm"] / t["tpa"] if t["tpa"] else 0,
            "tpRate": t["tpa"] / t["fga"] if t["fga"] else 0,
            "ftm": t["ftm"], "fta": t["fta"], "ftDiff": t["ftm"] - o["ftm"],
            "oreb": t.get("oreb") or 0, "orebDiff": (t.get("oreb") or 0) - (o.get("oreb") or 0),
            "orebPct": (t.get("oreb") or 0) / (((t.get("oreb") or 0) + (o.get("dreb") or 0)) or 1),
            "rebDiff": (t.get("reb") or 0) - (o.get("reb") or 0),
            "tovDiff": me["tov"] - op["tov"], "stl": t.get("stl") or 0, "stlDiff": (t.get("stl") or 0) - (o.get("stl") or 0),
            "ast": t.get("ast") or 0, "astRate": (t.get("ast") or 0) / t["fgm"] if t["fgm"] else 0,
            "fbp": t.get("fbp") or 0, "pip": t.get("pip") or 0, "blk": t.get("blk") or 0,
            "rimShare": _z(z, "rimA") / shots, "midShare": _z(z, "midA") / shots,
            "rimPct": _z(z, "rimM") / _z(z, "rimA") if _z(z, "rimA") else 0,
            "star": star["n"] if star else None, "starPts": star["pts"] if star else 0,
            "starFga": star["fga"] if star else 0, "starFgm": star["fgm"] if star else 0,
            "starAst": star["ast"] if star else 0, "starTpa": star["tpa"] if star else 0,
            "starTpm": star["tpm"] if star else 0, "starMin": star["min"] if star else 0,
            "starShare": (star["fga"] / t["fga"]) if star and t["fga"] else 0,
            "starRim": _z(zones, "rimA"), "starJumpers": _z(zones, "midA") + _z(zones, "3A"),
            "restFgm": rest_fgm, "restFga": rest_fga, "restFg": rest_fgm / rest_fga if rest_fga else 0,
            "restTpm": rest_tpm, "restTpa": rest_tpa,
            "benchPts": sum(p["pts"] for p in bench), "rotation": sum(1 for p in players if (p["min"] or 0) >= 10),
            "maxMin": max((p["min"] or 0) for p in players) if players else 0,
            "best": max(players, key=lambda p: p["pm"])["n"] if players else None,
            "bestPm": max(p["pm"] for p in players) if players else 0,
            "bestRun": g.get("bestRun", {}).get(s, 0), "oppBestRun": g.get("bestRun", {}).get(OTHER[s], 0),
            "maxLead": g.get("maxLead", {}).get(s, 0), "maxTrail": g.get("maxLead", {}).get(OTHER[s], 0),
            "q": g.get(s + "Q", []), "oq": g.get(OTHER[s] + "Q", []),
        })
        lq4 = g.get("leadQ4")
        me["leadQ4"] = None if lq4 is None else (lq4 if s == "home" else -lq4)
        if len(me["q"]) >= 4 and len(me["oq"]) >= 4:
            me["q4"] = me["q"][3] - me["oq"][3]
            me["half"] = sum(me["q"][:2]) - sum(me["oq"][:2])
        else:
            me["q4"] = me["half"] = None
        me["ot"] = len(me["q"]) > 4
    # margin split: scoring attempts x average efficiency vs efficiency x average attempts
    h, a = out["home"], out["away"]
    eh, ea = h["pts"] / h["att"], a["pts"] / a["att"]
    avg_e, avg_s = (eh + ea) / 2, (h["att"] + a["att"]) / 2
    for s, me, op, e, oe in (("home", h, a, eh, ea), ("away", a, h, ea, eh)):
        me["volEdge"] = (me["att"] - op["att"]) * avg_e
        me["shotEdge"] = (e - oe) * avg_s
    hs, tot = g.get("homeSpread"), g.get("total")
    game = {"total": tot, "homeSpread": hs, "points": h["pts"] + a["pts"]}
    for s, me in (("home", h), ("away", a)):
        sp = None if hs is None else (hs if s == "home" else -hs)
        me["spread"] = sp
        me["cover"] = None if sp is None else me["margin"] + sp
        me["ou"] = None if tot is None else game["points"] - tot
    out["game"] = game
    return out


def pct(x):
    return f"{100 * x:.0f}%"


def sgn(x):
    return f"+{x:g}" if x > 0 else f"{x:g}"


def report(g):
    d = derive(g)
    h, a = d["home"], d["away"]
    W, L = ("home", "away") if h["margin"] > 0 else ("away", "home")
    w, l = d[W], d[L]
    Wn, Ln = short(g[W]), short(g[L])
    lines = []
    head = f"### {short(g['away'])} {g['awayScore']} @ {short(g['home'])} {g['homeScore']}"
    if w["ot"]:
        head += f" ({len(w['q']) - 4}OT)" if len(w["q"]) > 5 else " (OT)"
    if g.get("neutral"):
        head += " · neutral site"
    lines.append(head)
    if h["spread"] is not None:
        fav = short(g["home"]) if h["spread"] < 0 else short(g["away"])
        line = f"{fav} {-abs(h['spread']):g}" if h["spread"] else "pick'em"
        cov = h["cover"]
        ctxt = "push" if cov == 0 else f"{short(g['home']) if cov > 0 else short(g['away'])} covered by {abs(cov):g}"
        tot = d["game"]["total"]
        ttxt = "" if tot is None else f"; total {tot:g}, {'over' if h['ou'] > 0 else 'under' if h['ou'] < 0 else 'push'} by {abs(h['ou']):g}" if h["ou"] else f"; total {tot:g}, push"
        lines.append(f"Line: {line}{ttxt}. {ctxt}.")
    # bottom line: what decided it
    vol, shot = w["volEdge"], w["shotEdge"]
    if vol > 0 and shot > 0:
        why = f"won the shot-making (+{shot:.0f}) and the possession battle (+{vol:.0f})"
    elif shot >= vol:
        why = f"out-shot them (+{shot:.0f} points of efficiency) while losing the possession battle ({vol:.0f})"
    else:
        why = f"won on extra possessions (+{vol:.0f}) despite shooting worse ({shot:.0f})"
    lines.append(f"**Bottom line:** {Wn} by {w['margin']}: {why}.")
    b = []
    b.append(f"Possessions: shots {w['fga']}-{l['fga']}, offensive rebounds {w['oreb']:g}-{l['oreb']:g} "
             f"({pct(w['orebPct'])} vs {pct(l['orebPct'])} of misses), turnovers {w['tov']:g}-{l['tov']:g}, "
             f"steals {w['stl']:g}-{l['stl']:g}. Points per possession {w['ppp']:.2f}-{l['ppp']:.2f} on ~{w['pace']:.0f} possessions.")
    b.append(f"Shooting: eFG {pct(w['efg'])}-{pct(l['efg'])}; threes {w['tpm']}-{w['tpa']} vs {l['tpm']}-{l['tpa']}; "
             f"free throws {w['ftm']}-{w['fta']} vs {l['ftm']}-{l['fta']}; paint {w['pip']:g}-{l['pip']:g}, fast break {w['fbp']:g}-{l['fbp']:g}.")
    for s in (W, L):
        m = d[s]
        if not m["star"]:
            continue
        diet = ""
        if m["starFga"] >= 8:
            diet = f"; {m['starRim']} at the rim, {m['starJumpers']} from 15+ ft or three"
        tag = ""
        if m["starPts"] >= 25 and m["starAst"] <= 2:
            tag = " Scored, but created little for others."
        elif m["starFga"] >= 12 and m["starFgm"] / m["starFga"] < 0.38:
            tag = " Contained: an inefficient night."
        elif m["starAst"] >= 8:
            tag = " Ran the offense."
        b.append(f"{poss_(short(g[s]))} top scorer {m['star']}: {m['starPts']} on {m['starFgm']}-{m['starFga']} "
                 f"({m['starTpm']}-{m['starTpa']} 3s), {m['starAst']} ast{diet}.{tag} "
                 f"Everyone else {m['restFgm']}-{m['restFga']} ({pct(m['restFg'])}), {m['restTpm']}-{m['restTpa']} from three.")
    b.append(f"Bench points {w['benchPts']}-{l['benchPts']}; rotations {w['rotation']} and {l['rotation']} players at 10+ min; "
             f"best +/- {w['best']} ({sgn(w['bestPm'])}).")
    flow = f"Quarters {'-'.join(map(str, w['q']))} vs {'-'.join(map(str, l['q']))}; biggest runs {w['bestRun']}-0 ({Wn}) and {l['bestRun']}-0 ({Ln}); " \
           f"{Wn} led by as many as {w['maxLead']}"
    if w["maxTrail"] >= 10:
        flow += f" after trailing by {w['maxTrail']} (comeback)"
    elif l["maxLead"] >= 10:
        flow += f"; {Ln} blew a {l['maxLead']}-point lead"
    if w["leadQ4"] is not None:
        if w["leadQ4"] > 0:
            flow += f". Up {w['leadQ4']} into the 4th"
        elif w["leadQ4"] < 0:
            flow += f". Down {-w['leadQ4']} into the 4th and won it {w['q'][3]}-{l['q'][3]}" if len(w["q"]) >= 4 else ""
        else:
            flow += ". Tied into the 4th"
    flow += "; close late (within 5 in the last 5 minutes)." if g.get("clutch") else "."
    b.append(flow)
    lines += [f"- {x}" for x in b]
    return "\n".join(lines)


def write_season(label):
    data = json.load(open(os.path.join(RAW, f"{label}.json")))
    by_month = defaultdict(list)
    for eid, g in data.items():
        by_month[g["date"][:7]].append((g["date"], eid, g))
    out = os.path.join(REPORTS, label)
    os.makedirs(out, exist_ok=True)
    for m, games in sorted(by_month.items()):
        games.sort()
        parts = [f"# NBA scouting reports, {label}: {m}\n",
                 "Written from ESPN's box score and play-by-play by scripts/nba_scout.py. "
                 "Line = DraftKings close (ESPN). 'Possession battle' = extra scoring attempts "
                 "(field goals + 0.44 x free throws) x the game's points per attempt; 'shot-making' = "
                 "points per attempt edge x the game's attempts (the two add up to the margin).\n"]
        day = None
        for date, eid, g in games:
            if date != day:
                parts.append(f"\n## {date}\n")
                day = date
            parts.append(report(g) + "\n")
        open(os.path.join(out, f"{m}.md"), "w").write("\n".join(parts))
    print(f"{label}: {len(data)} reports in {len(by_month)} files")
