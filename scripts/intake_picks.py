#!/usr/bin/env python3
"""Reads a "picks YYYY-MM-DD" GitHub issue (opened from the Pages pick sheet)
and merges its picks into data/mypicks/<date>.json. Run by
.github/workflows/pick-intake.yml; everything about each game (teams, lines)
is taken from data/<sport>/<date>.json, never from the issue text.

Writes a markdown summary to --summary and changed=true|false to $GITHUB_OUTPUT.
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
from lib import sports, store  # noqa: E402
from lib.altlines import MAX_STEP, alt_price  # noqa: E402
from lib import live_line  # noqa: E402
from lib.picks import UNIT_MAX, UNIT_MIN, clean_units, game_id, game_total_line, is_final, line_for, stake, team_for  # noqa: E402
from lib.results import start_et  # noqa: E402

BLOCK = re.compile(r"```json\s*(\{.*?\})\s*```", re.S)
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# One letter per Second Opinion reason: A away, a half away, N neutral, h half home, H home.
SCORE = re.compile(r"^[AaNhH]*$")
POINTS = {"A": (1, 0), "a": (0.5, 0), "N": (0, 0), "h": (0, 0.5), "H": (0, 1)}


from lib import props as props_lib  # noqa: E402

PROP_STATS = {sp: {k: short for k, _label, short, _keys in v} for sp, v in props_lib.STATS.items()}
TEAM_PROP_STATS = {sp: {k: short for k, _label, short, _spec in v} for sp, v in props_lib.TEAM_STATS.items()}


def _saved_rosters(sport, date_str):
    try:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "raw", "rosters", f"{sport}.json"),
                  encoding="utf-8") as f:
            return json.load(f).get(date_str) or {}
    except (OSError, ValueError):
        return {}


def prop_event_and_player(sport, date_str, g, pid, name, team):
    """(ESPN event id, athlete id, canonical name) for a prop; athlete id is
    looked up on the team's roster by name when the sheet didn't send one.
    (None, ...) when the game can't be found."""
    from lib import espn
    saved = _saved_rosters(sport, date_str)
    eid = (saved.get("events") or {}).get(f"{g['away']}@{g['home']}")
    session = espn.make_session()
    ids = {}
    if not eid or not pid:
        try:
            eid2, ids, _ = props_lib.event_for(session, sport, date_str, g["away"], g["home"])
            eid = eid or eid2
        except Exception:  # noqa: BLE001
            pass
    if not eid:
        return None, pid, name
    if pid:
        return eid, pid, name
    rows = (saved.get("teams") or {}).get(team) or []
    if not rows and ids:
        side = "away" if team == g["away"] else "home"
        try:
            rows = props_lib.team_roster(session, sport, ids.get(side), props_lib.league_slug(session, sport, eid))
        except Exception:  # noqa: BLE001
            rows = []
    want = props_lib.norm(name)
    hit = [r for r in rows if props_lib.norm(r[1]) == want] or [r for r in rows if want and want in props_lib.norm(r[1])]
    if len(hit) == 1:
        return eid, hit[0][0], hit[0][1]
    return eid, "", name   # graded by name from the box score


def clean_reason(text):
    """Your note on a pick: plain text, trimmed, at most 600 characters (None if empty)."""
    return str(text or "").strip()[:600] or None


def tally_text(g, code):
    away = sum(POINTS[c][0] for c in code)
    home = sum(POINTS[c][1] for c in code)
    fmt = lambda v: f"{v:g}"
    return f"{g['away']} {fmt(away)} – {fmt(home)} {g['home']}"


def games_for(date_str):
    found = {}
    for sport, cfg in sports.SPORTS.items():
        doc = store.read_doc(cfg["collection"], date_str)
        if not doc:
            continue
        for g in doc.get("games", []):
            found[game_id(sport, date_str, g)] = (sport, doc, g)
    return found


def _units_for(units_in, gid, old, label, rejected):
    """The stake for a pick being saved: the one sent, else the old pick's, else 1."""
    if gid in units_in:
        u = clean_units(units_in[gid])
        if u is not None:
            return u
        rejected.append(f"{label} — stake {units_in[gid]} isn't between {UNIT_MIN:g} and {UNIT_MAX:g} units (saved at {stake(old):g}u)")
    return stake(old)


def _utext(u):
    return f" · {u:g}u" if u != 1 else ""


# Your calls on a game (not bets), shown on each card and recorded on the pick sheet.
CALL_KINDS = {"under": "more likely to underestimate the opponent", "uncomf": "least comfortable"}


def _started(date_str, g):
    t = str(g.get("time") or "")
    if "GMT" in t or "UTC" in t:
        return False          # soccer times aren't Eastern: locked once final instead
    start = start_et(date_str, t)
    return start is not None and datetime.now(timezone.utc) >= start


SPREAD_FIELDS = ("awaySpread", "homeSpread", "awaySpreadOdds", "homeSpreadOdds",
                 "awayMoneyline", "homeMoneyline", "drawMoneyline")


def priced_game(sport, date_str, g, cache):
    """(game with the latest line in the slate's fields, where it came from, when).

    Your pick is locked at the line as it stands when you submit (2026-12-16, the
    user's ask): a fresh read of ESPN's pickcenter (DraftKings) for a game that
    hasn't started, else the game's saved `liveLine` (line_moves.py, hourly; NBA
    every 15 minutes; frozen at the last pre-game look, about the close), else NBA's
    statsLine, else the slate's own line (written by the morning Routine and never
    moved). Field by field, so a missing moneyline still comes from the slate."""
    key = (sport, g.get("away"), g.get("home"), g.get("time"))
    if key in cache:
        return cache[key]
    src, at, line = "slate", None, {}
    fresh = None
    if os.environ.get("INTAKE_NO_FETCH") != "1":
        if "session" not in cache:
            try:
                from lib import espn
                cache["session"] = espn.make_session()
            except Exception:  # noqa: BLE001
                cache["session"] = None
        if cache["session"] is not None:
            try:
                fresh = live_line.fetch(cache["session"], sport, date_str, g)
            except Exception:  # noqa: BLE001
                fresh = None
    if fresh:
        src, line = "live", fresh
    elif g.get("liveLine"):
        src, line = "saved", g["liveLine"]
    elif g.get("statsLine"):
        src, line = "saved", g["statsLine"]
    at = line.get("at") if isinstance(line, dict) else None
    view = dict(g)
    for k in SPREAD_FIELDS:
        if line.get(k) is not None:
            view[k] = line[k]
    if line.get("total") is not None:
        view["gameTotal"] = line["total"]
        view["gameTotalOverOdds"] = line.get("overOdds")
        view["gameTotalUnderOdds"] = line.get("underOdds")
    cache[key] = (view, src, at)
    return cache[key]


def _nc_final(pick):
    """Has that New Claude pick's game finished on ESPN? (Unknown = no.)"""
    try:
        import grade_newclaude as gn
        from lib import espn
        session = espn.make_session()
        eid = pick.get("eventId")
        if not eid:
            return False
        return gn.final_summary(session, pick["league"], eid) is not None
    except Exception:  # noqa: BLE001
        return False


def _base(bases, gid, fallback):
    b = bases.get(gid) if isinstance(bases, dict) else None
    return b if isinstance(b, (int, float)) and not isinstance(b, bool) else fallback


def process(issue):
    m = BLOCK.search(issue.get("body") or "")
    if not m:
        return False, "No picks block found in this issue. Submit picks from the pick sheet's **Submit** button."
    try:
        payload = json.loads(m.group(1))
    except json.JSONDecodeError as e:
        return False, f"Couldn't read the picks block ({e}). Submit again from the pick sheet."

    date_str = payload.get("date")
    picks = payload.get("picks") or {}
    scores = payload.get("scores") or {}
    totals = payload.get("totals") or {}
    alts = payload.get("alts") or {}            # game id -> your alternate spread
    # game id -> your note on why (side pick / over-under); "" clears it
    reasons = payload.get("reasons") if isinstance(payload.get("reasons"), dict) else {}
    total_reasons = payload.get("totalReasons") if isinstance(payload.get("totalReasons"), dict) else {}
    total_alts = payload.get("totalAlts") or {}  # game id -> your alternate total
    # game id -> the line the page showed when you set the alternate: the alternate
    # is kept as that many points off the line now (the line may have moved since)
    bases = payload.get("bases") if isinstance(payload.get("bases"), dict) else {}
    total_bases = payload.get("totalBases") if isinstance(payload.get("totalBases"), dict) else {}
    lines_cache = {}
    # game id -> your stake in units (1 unit = $100); a pick not listed keeps the
    # stake it had (a new pick: 1). Props carry their own "units".
    units_in = payload.get("units") if isinstance(payload.get("units"), dict) else {}
    total_units_in = payload.get("totalUnits") if isinstance(payload.get("totalUnits"), dict) else {}
    # Your calls (2026-12-11, the user's ask), {kind: {game id: "away" / "home" / "none"}}:
    # "under" = the team more likely to underestimate its opponent, "uncomf" = the team
    # least comfortable tonight. Not bets; locked at start.
    calls_in = payload.get("calls") if isinstance(payload.get("calls"), dict) else {}
    if not isinstance(alts, dict): alts = {}
    if not isinstance(total_alts, dict): total_alts = {}
    if (not isinstance(date_str, str) or not DATE.match(date_str) or not isinstance(picks, dict) or not isinstance(scores, dict)
            or not isinstance(totals, dict)):
        return False, "The picks block is missing a valid date or picks list."

    games = games_for(date_str)
    if not games and not payload.get("ncBets"):
        return False, f"There's no slate in the repo for {date_str}."

    path = os.path.join(store.REPO_ROOT, "data", "mypicks", f"{date_str}.json")
    current = {"date": date_str, "picks": {}, "scores": {}}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            current = json.load(f)
    current.setdefault("picks", {})
    current.setdefault("scores", {})
    current.setdefault("totals", {})

    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    saved, cleared, rejected, scored = [], [], [], []

    for gid, code in scores.items():
        if gid not in games:
            rejected.append(f"`{gid}` — not on the {date_str} slate")
            continue
        sport, doc, g = games[gid]
        label = f"{g['away']} @ {g['home']}"
        n = len(g.get("altReasons") or [])
        if not isinstance(code, str) or not SCORE.match(code) or len(code) != n:
            rejected.append(f"{label} — reason scores don't match its {n} Second Opinion reasons")
            continue
        if is_final(doc, g):
            rejected.append(f"{label} — already final, reason scores are locked")
            continue
        current["scores"][gid] = code
        scored.append(f"{label}: {tally_text(g, code)}")

    for gid, side in picks.items():
        if gid not in games:
            rejected.append(f"`{gid}` — not on the {date_str} slate")
            continue
        sport, doc, g = games[gid]
        label = f"{g['away']} @ {g['home']}"
        allowed = ("away", "home", "none", "draw") if g.get("drawMoneyline") is not None else ("away", "home", "none")
        if side not in allowed:
            rejected.append(f"{label} — unknown side `{side}`")
            continue
        if is_final(doc, g):
            rejected.append(f"{label} — already final, picks are locked")
            continue
        if side == "none":
            if current["picks"].pop(gid, None):
                cleared.append(label)
            continue
        old = current["picks"].get(gid) or {}
        alt = alts.get(gid)
        if old.get("side") == side and "spread" in old and (alt is None or alt == old.get("spread")):
            # the same pick sent again: it keeps the line it was locked at
            entry = dict(old)
            entry.pop("reason", None)
            entry.pop("units", None)
            alt = None
        else:
            pg, src, at = priced_game(sport, date_str, g, lines_cache)
            ln = line_for(pg, side)
            entry = {
                "sport": sport, "away": g["away"], "home": g["home"], "time": g.get("time"),
                "side": side, "team": team_for(g, side), "spread": ln["spread"], "spreadOdds": ln["spreadOdds"],
                "moneyline": ln["moneyline"], "submittedAt": now, "issue": issue.get("number"), "lineFrom": src,
            }
            if at:
                entry["lineAt"] = at
            if src != "slate" and line_for(g, side)["spread"] != ln["spread"]:
                entry["slateSpread"] = line_for(g, side)["spread"]
        if alt is not None and side in ("away", "home"):
            # the alternate as points off the line the page showed, applied to the line now
            if isinstance(alt, (int, float)) and ln["spread"] is not None:
                shown = _base(bases, gid, line_for(g, side)["spread"])
                if isinstance(shown, (int, float)):
                    alt = ln["spread"] + (alt - shown)
            ok = isinstance(alt, (int, float)) and ln["spread"] is not None and float(alt * 2).is_integer() \
                and abs(alt - ln["spread"]) <= MAX_STEP
            price = alt_price(sport, "spread", ln["spread"], ln["spreadOdds"], alt) if ok else None
            if price is None:
                rejected.append(f"{label} — alternate line {alt} isn't available (saved at the posted line)")
            elif alt != ln["spread"]:
                entry.update({"spread": alt, "spreadOdds": price, "alt": True,
                              "posted": {"spread": ln["spread"], "spreadOdds": ln["spreadOdds"]}})
        why = clean_reason(reasons[gid]) if gid in reasons else (current["picks"].get(gid) or {}).get("reason")
        if why:
            entry["reason"] = why
        u = _units_for(units_in, gid, current["picks"].get(gid), label, rejected)
        if u != 1:
            entry["units"] = u
        current["picks"][gid] = entry
        spread = entry["spread"]
        alt_note = f" (alternate line, est. {entry['spreadOdds']:+g})" if entry.get("alt") else ""
        if entry.get("slateSpread") is not None and not entry.get("alt"):
            alt_note += f" (line now; the slate had {entry['slateSpread']:+g})"
        saved.append(f"{team_for(g, side)} {'' if spread is None else ('+' if spread > 0 else '') + f'{spread:g}'}{alt_note}{_utext(u)} ({label})".replace("  ", " "))

    # Over/under picks: locked at the slate's line (and its odds) when submitted.
    for gid, ou in totals.items():
        if gid not in games:
            rejected.append(f"`{gid}` — not on the {date_str} slate")
            continue
        sport, doc, g = games[gid]
        label = f"{g['away']} @ {g['home']}"
        if ou not in ("over", "under", "none"):
            rejected.append(f"{label} — unknown total pick `{ou}`")
            continue
        if is_final(doc, g):
            rejected.append(f"{label} — already final, picks are locked")
            continue
        if ou == "none":
            if current["totals"].pop(gid, None):
                cleared.append(f"{label} total")
            continue
        told = current["totals"].get(gid) or {}
        talt = total_alts.get(gid)
        if told.get("side") == ou and "line" in told and (talt is None or talt == told.get("line")):
            tentry = dict(told)       # the same over/under sent again keeps its line
            tentry.pop("reason", None)
            tentry.pop("units", None)
            line, odds = tentry.get("posted", {}).get("line", tentry["line"]), tentry.get("posted", {}).get("odds", tentry["odds"])
            talt = None
        else:
            pg, src, at = priced_game(sport, date_str, g, lines_cache)
            line, over_odds, under_odds = game_total_line(pg)
            if line is None:
                rejected.append(f"{label} — no over/under line on the slate yet")
                continue
            odds = over_odds if ou == "over" else under_odds
            tentry = {"sport": sport, "away": g["away"], "home": g["home"], "time": g.get("time"),
                      "side": ou, "line": line, "odds": odds, "submittedAt": now, "issue": issue.get("number"),
                      "lineFrom": src}
            if at:
                tentry["lineAt"] = at
        if talt is not None:
            if isinstance(talt, (int, float)):
                shown = _base(total_bases, gid, game_total_line(g)[0])
                if isinstance(shown, (int, float)):
                    talt = line + (talt - shown)
            ok = isinstance(talt, (int, float)) and float(talt * 2).is_integer() and abs(talt - line) <= MAX_STEP
            price = alt_price(sport, ou, line, odds, talt) if ok else None
            if price is None:
                rejected.append(f"{label} — alternate total {talt} isn't available (saved at the posted total)")
            elif talt != line:
                tentry.update({"line": talt, "odds": price, "alt": True, "posted": {"line": line, "odds": odds}})
        why = clean_reason(total_reasons[gid]) if gid in total_reasons else (current["totals"].get(gid) or {}).get("reason")
        if why:
            tentry["reason"] = why
        u = _units_for(total_units_in, gid, current["totals"].get(gid), label, rejected)
        if u != 1:
            tentry["units"] = u
        current["totals"][gid] = tentry
        line, odds = tentry["line"], tentry["odds"]
        saved.append(f"{ou.title()} {line:g}{'' if odds is None else f' ({odds:+g})'}{_utext(u)} ({label})")

    # Your calls: which team is more likely to underestimate its opponent / least
    # comfortable. Saved with that team's spread and moneyline; locked once the game starts.
    for kind, cmap in calls_in.items():
        if kind not in CALL_KINDS or not isinstance(cmap, dict):
            rejected.append(f"unknown call `{kind}`")
            continue
        store_k = current.setdefault("calls", {}).setdefault(kind, {})
        for gid, uc in cmap.items():
            if gid not in games:
                rejected.append(f"`{gid}` — not on the {date_str} slate")
                continue
            sport, doc, g = games[gid]
            label = f"{g['away']} @ {g['home']}"
            if uc not in ("away", "home", "none"):
                rejected.append(f"{label} — unknown call `{uc}`")
                continue
            if is_final(doc, g) or _started(date_str, g):
                rejected.append(f"{label} — already started, calls are locked")
                continue
            if uc == "none":
                if store_k.pop(gid, None):
                    cleared.append(f"{label} {CALL_KINDS[kind]} call")
                continue
            team = g[uc]
            store_k[gid] = {"sport": sport, "away": g["away"], "home": g["home"], "time": g.get("time"),
                            "side": uc, "team": team, "spread": g.get(f"{uc}Spread"),
                            "moneyline": g.get(f"{uc}Moneyline"), "submittedAt": now, "issue": issue.get("number")}
            saved.append(f"{team}: {CALL_KINDS[kind]} ({label})")

    # A note added or changed on a pick that's already in the repo (side or
    # over/under unchanged): just the reason is updated, until the game is final.
    for key, notes, picks_in in (("picks", reasons, picks), ("totals", total_reasons, totals)):
        for gid, text in notes.items():
            if gid in picks_in or gid not in games or gid not in current.get(key, {}):
                continue
            sport, doc, g = games[gid]
            label = f"{g['away']} @ {g['home']}"
            if is_final(doc, g):
                rejected.append(f"{label} — already final, the note is locked")
                continue
            why = clean_reason(text)
            if why:
                current[key][gid]["reason"] = why
            else:
                current[key][gid].pop("reason", None)
            saved.append(f"note on your {'pick' if key == 'picks' else 'over/under'} ({label})")

    # A stake changed on a pick already in the repo (side or over/under
    # unchanged): only until the game starts, so a stake can't be raised on a
    # game in progress.
    for key, units_map, picks_in in (("picks", units_in, picks), ("totals", total_units_in, totals)):
        for gid, v in units_map.items():
            if gid in picks_in or gid not in games or gid not in current.get(key, {}):
                continue
            sport, doc, g = games[gid]
            label = f"{g['away']} @ {g['home']}"
            u = clean_units(v)
            if u is None:
                rejected.append(f"{label} — stake {v} isn't between {UNIT_MIN:g} and {UNIT_MAX:g} units")
                continue
            if u == stake(current[key][gid]):
                continue
            if is_final(doc, g) or _started(date_str, g):
                rejected.append(f"{label} — the game has started, the stake is locked at {stake(current[key][gid]):g}u")
                continue
            if u == 1:
                current[key][gid].pop("units", None)
            else:
                current[key][gid]["units"] = u
            saved.append(f"stake on your {'pick' if key == 'picks' else 'over/under'} now {u:g}u ({label})")

    # Player props (NBA): {pending key: {gameId, playerId, player, team, stat, side, line, odds, reason} or "none"}
    current.setdefault("props", {})
    for pkey, pe in (payload.get("props") or {}).items():
        gid = (pe or {}).get("gameId") if isinstance(pe, dict) else str(pkey).split("|")[0]
        if gid not in games:
            rejected.append(f"prop {pkey} — game isn't on the {date_str} slate")
            continue
        sport, doc, g = games[gid]
        label = f"{g['away']} @ {g['home']}"
        parts = str(pkey).split("|")
        if pe == "none" or (isinstance(pe, dict) and pe.get("remove")):
            pid, stat = (parts + ["", "", ""])[1:3]
            hit = [k for k, v in current["props"].items() if v.get("gameId") == gid and v.get("stat") == stat
                   and (str(v.get("playerId")) == pid or "n:" + props_lib.norm(v.get("player")) == pid)]
            if hit and is_final(doc, g):
                rejected.append(f"{label} — prop already final, can't remove")
                continue
            for k in hit:
                cleared.append(f"{current['props'][k].get('player')} {current['props'][k].get('stat')} ({label})")
                current["props"].pop(k)
            continue
        if not isinstance(pe, dict) or sport not in PROP_STATS:
            rejected.append(f"{label} — no player props for this sport yet")
            continue
        if is_final(doc, g):
            rejected.append(f"{label} — already final, props are locked")
            continue
        stat, side, line, odds = pe.get("stat"), pe.get("side"), pe.get("line"), pe.get("odds")
        if str(pe.get("playerId") or "").startswith("t:"):
            # Team prop: one team's number in the game (lib/props.py TEAM_STATS).
            tside = str(pe["playerId"])[2:]
            if tside not in ("home", "away") or stat not in TEAM_PROP_STATS.get(sport, {}) or side not in ("over", "under") \
                    or not isinstance(line, (int, float)) or not float(line * 2).is_integer() or not 0 <= line < 2000:
                rejected.append(f"{label} — team prop isn't complete (team, stat, over/under, a line in half points)")
                continue
            if not (isinstance(odds, (int, float)) and (odds <= -100 or odds >= 100) and abs(odds) <= 5000):
                odds = None
            team = g[tside]
            eid, _pid, _n = prop_event_and_player(sport, date_str, g, "t", team, team)
            if eid is None:
                rejected.append(f"{label} — couldn't find the game on ESPN to grade the prop; try again")
                continue
            key = f"{sport}-espn-{eid}|t:{tside}|{stat}"
            current["props"][key] = {"sport": sport, "kind": "team", "eventId": eid, "gameId": gid, "away": g["away"], "home": g["home"],
                                     "time": g.get("time"), "player": team, "playerId": f"t:{tside}", "teamSide": tside,
                                     "team": team, "stat": stat, "line": line, "side": side,
                                     "odds": odds, "reason": str(pe.get("reason") or "").strip()[:600] or None,
                                     "submittedAt": now, "issue": issue.get("number")}
            pu = clean_units(pe.get("units")) or 1.0
            if pu != 1:
                current["props"][key]["units"] = pu
            saved.append(f"{team} {side.title()} {line:g} {TEAM_PROP_STATS[sport][stat]}{'' if odds is None else f' ({odds:+g})'}{_utext(pu)} ({label})")
            continue
        pid, player = str(pe.get("playerId") or ""), str(pe.get("player") or "").strip()[:60]
        if stat not in PROP_STATS[sport] or side not in ("over", "under") or not isinstance(line, (int, float)) \
                or not float(line * 2).is_integer() or not 0 < line < 1000 or (pid and not pid.isdigit()) or not player:
            rejected.append(f"{label} — prop {player or pkey} isn't complete (player, stat, over/under, a line in half points)")
            continue
        if not (isinstance(odds, (int, float)) and (odds <= -100 or odds >= 100) and abs(odds) <= 5000):
            odds = None
        team = str(pe.get("team") or "")[:60]
        eid, pid, player = prop_event_and_player(sport, date_str, g, pid, player, team)
        if eid is None:
            rejected.append(f"{label} — couldn't find the game on ESPN to grade the prop; try again")
            continue
        key = f"{sport}-espn-{eid}|{pid or 'n:' + props_lib.norm(player)}|{stat}"
        current["props"][key] = {"sport": sport, "eventId": eid, "gameId": gid, "away": g["away"], "home": g["home"],
                                 "time": g.get("time"), "player": player, "playerId": pid,
                                 "team": team, "stat": stat, "line": line, "side": side,
                                 "odds": odds, "reason": str(pe.get("reason") or "").strip()[:600] or None,
                                 "submittedAt": now, "issue": issue.get("number")}
        pu = clean_units(pe.get("units")) or 1.0
        if pu != 1:
            current["props"][key]["units"] = pu
        saved.append(f"{player} {side.title()} {line:g} {PROP_STATS[sport][stat]}{'' if pid else ' (matched by name at grading)'}{'' if odds is None else f' ({odds:+g})'}{_utext(pu)} ({label})")

    # Your bets on the New Claude model's picks (2026-12-20, the user's ask): {pick key:
    # {way: "with" / "against", line, odds, units} or "none"}. They count in your record.
    nc_in = payload.get("ncBets") if isinstance(payload.get("ncBets"), dict) else {}
    if nc_in:
        from lib import newclaude as nc_lib
        nc_doc = nc_lib.load_day(date_str) or {}
        nc_picks = {nc_lib.pick_key(p): p for p in nc_doc.get("picks") or []}
        current.setdefault("ncBets", {})
        for key, be in nc_in.items():
            pick, old = nc_picks.get(key), current["ncBets"].get(key)
            if pick is None:
                rejected.append(f"New Claude bet `{key}` — that pick isn't in data/newclaude/{date_str}.json")
                continue
            label = f"New Claude: {pick.get('away')} @ {pick.get('home')}"
            if pick.get("result") or (old or {}).get("result") or _nc_final(pick):
                rejected.append(f"{label} — already final, bets are locked")
                continue
            if be == "none":
                if old:
                    current["ncBets"].pop(key)
                    cleared.append(f"your bet {old.get('way')} New Claude ({label})")
                continue
            if pick.get("withdrawn"):
                rejected.append(f"{label} — the model withdrew that pick; a bet you already saved on it stays")
                continue
            if not isinstance(be, dict):
                rejected.append(f"{label} — the bet isn't complete")
                continue
            bet, why = nc_lib.user_bet(pick, be.get("way"), be.get("line"), be.get("odds"))
            if bet is None:
                rejected.append(f"{label} — {why}")
                continue
            pu = clean_units(be.get("units")) or 1.0
            if pu != 1:
                bet["units"] = pu
            same = old and all(old.get(k) == bet.get(k) for k in ("way", "line", "odds", "team", "side")) and stake(old) == pu
            if same:
                continue
            bet.update({"submittedAt": now, "issue": issue.get("number")})
            current["ncBets"][key] = bet
            what = (f"{bet['team']} {bet['line']:+g}" if bet["kind"] == "spread" else
                    f"{(bet.get('player') + ' ') if bet.get('player') else ''}{bet['side'].title()} {bet['line']:g}"
                    f"{(' ' + str(bet.get('stat'))) if bet.get('stat') else ''}")
            price = "" if bet.get("odds") is None else f" ({bet['odds']:+g})"
            saved.append(f"{what}{price}{_utext(pu)} — {bet['way']} New Claude ({label})")
        if not current["ncBets"]:
            current.pop("ncBets")
        else:
            current["ncBets"] = dict(sorted(current["ncBets"].items()))

    changed = bool(saved or cleared or scored)
    if changed:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        current["picks"] = dict(sorted(current["picks"].items()))
        current["scores"] = dict(sorted(current["scores"].items()))
        current["totals"] = dict(sorted(current["totals"].items()))
        current["props"] = dict(sorted(current["props"].items()))
        calls = {k: dict(sorted(v.items())) for k, v in sorted((current.get("calls") or {}).items()) if v}
        if calls:
            current["calls"] = calls
        else:
            current.pop("calls", None)
        if not current["props"]:
            current.pop("props")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=2, ensure_ascii=False)
            f.write("\n")

    lines = [f"**Picks for {date_str}**", ""]
    if saved:
        lines += ["Saved:"] + [f"- {s}" for s in saved] + [""]
    if cleared:
        lines += ["Cleared:"] + [f"- {s}" for s in cleared] + [""]
    if scored:
        lines += ["Reason scores (your tally):"] + [f"- {s}" for s in scored] + [""]
    if rejected:
        lines += ["Not saved:"] + [f"- {s}" for s in rejected] + [""]
    if changed:
        lines.append(f"Committed to `data/mypicks/{date_str}.json`. The pick sheet updates in a minute or two.")
    elif not rejected:
        lines.append("Nothing changed.")
    return changed, "\n".join(lines)


def main():
    summary_path = sys.argv[sys.argv.index("--summary") + 1] if "--summary" in sys.argv else None
    with open(os.environ["GITHUB_EVENT_PATH"], encoding="utf-8") as f:
        issue = json.load(f)["issue"]
    if str(issue.get("title") or "").startswith("notes "):   # your notes on finished games (2026-12-18)
        import intake_notes
        changed, summary = intake_notes.process(issue, games_for)
    else:
        changed, summary = process(issue)
    print(summary)
    if summary_path:
        with open(summary_path, "w", encoding="utf-8") as f:
            f.write(summary + "\n")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"changed={'true' if changed else 'false'}\n")


if __name__ == "__main__":
    main()
