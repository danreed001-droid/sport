"""News-speed log (the user's call, 2026-12-15: "build the news-speed model to log quietly").

Idea: the market is efficient at the close but not instantly. When ESPN's injury report changes
(a player newly out, upgraded, back), work out how far the spread should move and see which books
haven't moved yet. Nothing is shown on the site and nothing is a pick: every event is logged so the
idea can be graded later by closing-line value (did the books' lines move the way the news said,
and how far, after we saw it?).

Each run (NBA: hourly scoring run and the 15-minute game-time run, after archive_market_timeline.py
so the market file is fresh):
  * ESPN's league injury feed (site.api.espn.com/.../nba/injuries: every team's full list, no
    5-a-team cap, statuses Out / Day-To-Day) plus each game page's finer status (questionable,
    doubtful, probable) where the page lists the player.
  * Each player's chance of sitting (P_OUT) times his value in points of spread (`value`):
    0.07 a point a game plus 0.10 a point over 15 (20 ppg ~1.9, 25 ~2.75, 30 ~3.6). From closing
    lines 2024-25 to 2026-27 (scout files): a lone 20+ ppg regular newly out moved the close about
    2.7-2.9 points (n=38), a 10-20 ppg one about 1; recalibrate from this log.
    Points a game: this season's box scores (3+ games), else last season's scout file (10+), else
    no value (logged with value None).
  * The market: data/raw/market/timeline/nba/<date>.json folded to now (Action Network books).
For each game not yet started, the first look records the statuses and lines (no event: what was
known before we watched). A later look where a player's chance of sitting changed by 0.2+ writes an
event: the changes, `expected` (home-spread points: + = the home team got weaker), each book's
home spread at the previous saved look ("prev"; a look is saved only when a status or line changed)
and now, the consensus, and `flags`: books whose line is still
1+ point short of (previous line + expected) when |expected| >= 1 (`bet` = the side that gains,
at that book's current line). Once the game starts, `close` = each book's last line (the
timeline's last snapshot before the start).

data/raw/market/news_speed/nba/<ET game date>.json:
  {"date", "games": {"<away>|<home>": {"eid", "start", "seen": ISO, "status": {pid: [p, status,
   name, side, value]}, "market": {book: home spread}, "events": [...], "close": {...}}}}
Usage: news_speed.py            (today and tomorrow)
       news_speed.py --report    (what the log says so far)
"""
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from statistics import median
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import store  # noqa: E402

ET = ZoneInfo("America/New_York")
RAW = os.path.join(store.REPO_ROOT, "data", "raw")
OUT = os.path.join(RAW, "market", "news_speed", "nba")
TL = os.path.join(RAW, "market", "timeline", "nba")
FEED = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
BOARD = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates={d}"
SUMMARY = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={e}"
P_OUT = {"out": 1.0, "injured reserve": 1.0, "suspension": 1.0, "suspended": 1.0, "doubtful": 0.8,
         "questionable": 0.45, "game time decision": 0.45, "gtd": 0.45, "day-to-day": 0.35, "probable": 0.1}
BOOKS = ("49", "68", "69", "71", "75")      # Caesars, DraftKings, FanDuel, BetRivers, BetMGM (15 consensus, 30 open)
BOOK_NAME = {"15": "consensus", "30": "open", "49": "Caesars", "68": "DraftKings", "69": "FanDuel",
             "71": "BetRivers", "75": "BetMGM"}
MIN_CHANGE, MIN_EXPECTED, MIN_GAP, JUNK = 0.2, 1.0, 1.0, 4.0


def value(ppg):
    return None if ppg is None else round(0.07 * ppg + 0.10 * max(ppg - 15, 0), 2)


def _load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def ppg_table(before):
    """{athlete id: points a game}: this season's box scores (3+ games), else last season's scout file (10+)."""
    pts = defaultdict(list)
    for e in _load(os.path.join(RAW, "nba_player_box.json"), {}).values():
        if e.get("date", "") >= before:
            continue
        for rows in (e.get("players") or {}).values():
            for r in rows:
                if (r[4] or 0) > 0:
                    pts[str(r[0])].append(r[5] or 0)
    out = {pid: sum(v) / len(v) for pid, v in pts.items() if len(v) >= 3}
    d = datetime.fromisoformat(before)
    y = d.year if d.month >= 8 else d.year - 1
    last = _load(os.path.join(RAW, "nba_scout", f"{y - 1}-{str(y)[2:]}.json"), {})
    last = last.get("games", last)
    lp = defaultdict(list)
    for g in last.values():
        for side in ("home", "away"):
            for p in (g.get("players") or {}).get(side, []):
                lp[str(p["id"])].append(p.get("pts", 0))
    for pid, v in lp.items():
        if pid not in out and len(v) >= 10:
            out[pid] = sum(v) / len(v)
    return out


def athlete_id(inj):
    a = inj.get("athlete") or {}
    if a.get("id"):
        return str(a["id"])
    for ln in a.get("links") or []:
        h = ln.get("href", "")
        if "/id/" in h:
            return h.split("/id/")[1].split("/")[0]
    return None


def fold(snaps, until=None):
    st = {}
    for t in sorted(snaps):
        if until and t > until:
            break
        st.update(snaps[t])
    return st


def spreads(state):
    """{book: home spread} from a folded timeline state, books far off the consensus dropped (junk lines)."""
    sp = {k[3:]: v[0] for k, v in state.items() if k.startswith("sp.") and v and v[0] is not None}
    ref = sp.get("15")
    if ref is None:
        rest = [v for k, v in sp.items() if k in BOOKS]
        ref = median(rest) if rest else None
    return {k: v for k, v in sp.items() if ref is None or abs(v - ref) <= JUNK}


def run(session):
    from score_slate import _same_team
    now = datetime.now(timezone.utc)
    now_s = now.isoformat(timespec="seconds")
    today = now.astimezone(ET).date()
    feed = session.get(FEED, timeout=25).json()
    league = {}                                  # team display name -> {pid: (status, name, updated)}
    for t in feed.get("injuries") or []:
        league[t.get("displayName")] = {athlete_id(i): (str(i.get("status", "")).lower(),
                                                        (i.get("athlete") or {}).get("displayName"), i.get("date"))
                                        for i in t.get("injuries") or [] if athlete_id(i)}
    vals = ppg_table(today.isoformat())
    n_ev = n_flag = 0
    for d in (today, today + timedelta(days=1)):
        ds = d.isoformat()
        path = os.path.join(OUT, f"{ds}.json")
        doc = _load(path, {"date": ds, "games": {}})
        tl = _load(os.path.join(TL, f"{ds}.json"), {}).get("games", {})
        try:
            events = session.get(BOARD.format(d=ds.replace("-", "")), timeout=25).json().get("events", [])
        except Exception as exc:  # noqa: BLE001
            print(f"news_speed {ds}: scoreboard {exc.__class__.__name__}")
            continue
        dirty = False
        for ev in events:
            comp = ev["competitions"][0]
            teams = {c["homeAway"]: c["team"]["displayName"] for c in comp["competitors"]}
            key = f"{teams['away']}|{teams['home']}"
            state = comp.get("status", {}).get("type", {}).get("state")
            tkey = next((k for k in tl if _same_team(k.split("|")[0], teams["away"]) and _same_team(k.split("|")[1], teams["home"])), None)
            g = doc["games"].get(key)
            if state != "pre":
                if g and "close" not in g and tkey:
                    start = tl[tkey].get("start") or ev.get("date")
                    g["close"] = spreads(fold(tl[tkey].get("snaps", {}), start))
                    dirty = True
                continue
            # tonight's statuses: the league feed, refined by the game page where it lists the player
            fine = {}
            try:
                s = session.get(SUMMARY.format(e=ev["id"]), timeout=25).json()
                for t in s.get("injuries") or []:
                    for i in t.get("injuries") or []:
                        pid = athlete_id(i)
                        if pid:
                            fine[pid] = str(i.get("status", "")).lower()
            except Exception:  # noqa: BLE001
                pass
            status = {}
            for side in ("away", "home"):
                lst = next((v for k, v in league.items() if k and _same_team(k, teams[side])), {})
                for pid, (st, name, upd) in lst.items():
                    st = fine.get(pid, st)
                    p = P_OUT.get(st, 0.5)
                    status[pid] = [p, st, name, side, value(vals.get(pid)), upd]
            market = spreads(fold(tl[tkey]["snaps"])) if tkey else {}
            if g is None:
                doc["games"][key] = {"eid": str(ev["id"]), "start": ev.get("date"), "seen": now_s,
                                     "status": status, "market": market, "events": []}
                dirty = True
                continue
            old = g.get("status", {})
            changes, expected = [], 0.0
            for pid in set(old) | set(status):
                a = old.get(pid); b = status.get(pid)
                pa = a[0] if a else 0.0
                pb = b[0] if b else 0.0
                if abs(pb - pa) < MIN_CHANGE:
                    continue
                ref = b or a
                v = ref[4]
                changes.append([ref[3], ref[2], pid, a[1] if a else "not listed", b[1] if b else "not listed",
                                v, round(pb - pa, 2), (b or [None] * 6)[5]])
                if v:
                    expected += (pb - pa) * v * (1 if ref[3] == "home" else -1)
            if changes:
                before = g.get("market", {})
                e = {"at": now_s, "prev": g.get("seen"), "changes": changes, "expected": round(expected, 2),
                     "before": before, "now": market, "flags": []}
                if abs(expected) >= MIN_EXPECTED:
                    for b in BOOKS:
                        if b in before and b in market:
                            fair = before[b] + expected
                            gap = round(fair - market[b], 2)
                            if abs(gap) >= MIN_GAP and gap * expected > 0:
                                side = "away" if gap > 0 else "home"
                                line = -market[b] if side == "away" else market[b]
                                e["flags"].append({"book": b, "line": market[b], "fair": round(fair, 2), "gap": gap,
                                                   "bet": [side, teams[side], line]})
                g["events"].append(e)
                n_ev += 1
                n_flag += bool(e["flags"])
            # saved only when a status or line changed, so quiet runs don't commit ("seen" = last saved look)
            if changes or market != g.get("market") or status != g.get("status"):
                g["status"], g["market"], g["seen"] = status, market, now_s
                dirty = True
        if dirty:
            os.makedirs(OUT, exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(doc, f, indent=1, sort_keys=True)
                f.write("\n")
    print(f"news_speed: {n_ev} injury-status event(s), {n_flag} with a book behind the news")


def report():
    rows = []
    for fn in sorted(os.listdir(OUT)) if os.path.isdir(OUT) else []:
        doc = _load(os.path.join(OUT, fn), {})
        for key, g in doc.get("games", {}).items():
            for e in g.get("events", []):
                rows.append((fn[:-5], key, g, e))
    print(f"{len(rows)} events, {sum(bool(e['flags']) for *_, e in rows)} with a flag")
    clv = []
    for d, key, g, e in rows:
        close = g.get("close") or {}
        for f in e["flags"]:
            c = close.get(f["book"], close.get("15"))
            if c is None:
                continue
            # points the line moved our way from the flagged number to the close
            got = (c - f["line"]) if f["bet"][0] == "away" else (f["line"] - c)
            clv.append(got)
            print(f"  {d} {key}: {f['bet'][1]} {f['bet'][2]:+} at {BOOK_NAME.get(f['book'], f['book'])} "
                  f"(home {f['line']:+}, fair {f['fair']:+}, close {c:+}) -> {got:+.1f} pts our way")
    if clv:
        print(f"flags graded: {len(clv)}, average move our way {sum(clv) / len(clv):+.2f} pts, "
              f"beat the close {sum(x > 0 for x in clv)}-{sum(x < 0 for x in clv)}")


def main():
    if "--report" in sys.argv:
        report()
        return
    from lib import espn
    run(espn.make_session())


if __name__ == "__main__":
    main()
