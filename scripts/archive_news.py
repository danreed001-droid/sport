#!/usr/bin/env python3
"""Pregame headlines for every slate game (the user's ask, 2026-12-02: "more of
these headlines for each game ... nfl college all sports"): each team's ESPN
news feed (site API `<sport path>/news?team=<id>`), filtered to stories about
that team from the days before the game.

Kept: ESPN news and stories (article types HeadlineNews / Story) tagged with the
team, published in the 5 days (football 8) before the game and before it starts. Left out:
AP previews and video (Preview / Media), league-wide pieces (power rankings,
mock drafts, polls, bracketology, free-agent lists: tagged with 6+ teams or
matched by GENERIC), and the AP game recaps except the team's latest one, kept
as `recap` so a team with no other news still shows how its last game went.

Saved to data/raw/news/<sport>/<date>.json, never in the slate files:
  {"games": {"<away>|<home>|<n>": {"eid": ESPN event id, "checked": ISO time,
             "away": [item, ...], "home": [item, ...]}}}
  item = {"h": headline, "d": description, "t": published (UTC ISO), "u": link,
          "k": "news" | "recap", "both": true when it's tagged with both teams}
<n> counts repeats of the same pairing on a date (doubleheaders). A game's entry
is refreshed every run until it starts, then left as it was, so a past slate
keeps what was known going in. Context only, never a pick.
Usage: archive_news.py [sport ...]   (default all)
"""
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import espn, props, store  # noqa: E402
from lib.picks import is_final  # noqa: E402
from score_slate import _same_team  # noqa: E402

ET = ZoneInfo("America/New_York")
AHEAD = {"nba": 1, "ncaab": 1, "mlb": 1, "soccer": 2, "nfl": 4, "cfb": 4}
DAYS = {"nfl": 8, "cfb": 8}   # how far back before the game a story can be (default 5; weekly sports a week+)
PER_TEAM = 6        # stories kept per team (plus its latest recap)
KEEP = {"HeadlineNews", "Story"}
MANY = 6          # a story tagged with this many teams is a league-wide piece
GENERIC = re.compile(
    r"power rankings|blockbuster trades|biggest surprises|cup: schedule|bracketology|ap top 25|"
    r"ap (?:men's|women's)? ?basketball poll|can't-miss|recruiting class|recruits fit|feast week guide|"
    r"most at stake|fantasy|mock draft|free agen|kits?:? ranking|transfer window preview|"
    r"playoff bubble|top 25 and bracket|what we're hearing|best bets|betting (?:tips|guide|preview|picks)|picks? against the spread|"
    r"odds,? lines|winners and losers|grades for every|takeaways from every", re.I)


def _when(s):
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except ValueError:
        return None


def _team_ids(a):
    ids = set()
    for c in a.get("categories") or []:
        if c.get("type") == "team":
            v = c.get("teamId") or (c.get("team") or {}).get("id")
            if v is not None:
                ids.add(str(v))
    return ids


def team_feed(session, path, tid, cache):
    if tid not in cache:
        try:
            cache[tid] = session.get(f"https://site.api.espn.com/apis/site/v2/sports/{path}/news?team={tid}&limit=30",
                                     timeout=25).json().get("articles") or []
        except Exception as exc:  # noqa: BLE001
            print(f"  news for team {tid}: {exc.__class__.__name__}")
            cache[tid] = None
    return cache[tid]


ALIAS = {"76ers": "Sixers", "Trail Blazers": "Blazers", "Timberwolves": "Wolves", "Mavericks": "Mavs",
         "Manchester United": "Man United", "Manchester City": "Man City", "Tottenham Hotspur": "Spurs",
         "Wolverhampton Wanderers": "Wolves", "Brighton & Hove Albion": "Brighton", "Nottingham Forest": "Forest"}


def team_words(team):
    """Names a story about this team would use: full name, nickname, place, abbreviation."""
    out = set()
    for k in ("displayName", "shortDisplayName", "name", "location", "nickname", "abbreviation"):
        v = (team or {}).get(k)
        if v and len(str(v)) > 2:
            out.add(str(v).lower())
            if str(v) in ALIAS:
                out.add(ALIAS[str(v)].lower())
    return out


def items_for(arts, tid, other, start, kick, words=None):
    """The team's stories in [start, kick), newest first, and its latest recap.
    A story tagged with 3+ teams counts only when it names this team (`words`):
    a piece on another club's injuries is often tagged with its recent opponents."""
    news, recap = [], None
    for a in arts:
        t = _when(a.get("published"))
        h = (a.get("headline") or "").strip()
        if not t or not h or not (start <= t < kick):
            continue
        ids = _team_ids(a)
        if ids and tid not in ids:
            continue
        item = {"h": h, "d": (a.get("description") or "").strip().lstrip("— ").strip()[:260],
                "t": t.astimezone(timezone.utc).isoformat(timespec="minutes"),
                "u": (((a.get("links") or {}).get("web") or {}).get("href") or "")}
        if other in ids:
            item["both"] = True
        typ = a.get("type")
        if typ == "Recap":
            if recap is None or item["t"] > recap["t"]:
                recap = dict(item, k="recap")
            continue
        if typ not in KEEP or len(ids) >= MANY or GENERIC.search(h):
            continue
        if words and len(ids) >= 3:
            text = f"{h} {item['d']}".lower()
            if not any(re.search(r"\b" + re.escape(w) + r"\b", text) for w in words):
                continue
        news.append(dict(item, k="news"))
    news.sort(key=lambda x: x["t"], reverse=True)
    seen, out = set(), []
    for x in news:
        if x["h"] not in seen:
            seen.add(x["h"])
            out.append(x)
    out = out[:PER_TEAM]
    if recap and recap["h"] not in seen:
        out.append(recap)
    return out


def run(sport, session):
    today = datetime.now(ET).date()
    path = props.espn_path(sport)
    cache, changed = {}, 0
    for i in range(AHEAD[sport] + 1):
        date_str = (today + timedelta(days=i)).isoformat()
        doc = store.read_doc(sport, date_str)
        if not doc or not doc.get("games"):
            continue
        try:
            evs = session.get(f"https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard?dates={date_str.replace('-', '')}&limit=1000"
                              + ("&groups=50" if sport == "ncaab" else "&groups=80" if sport == "cfb" else ""), timeout=25).json().get("events", [])
        except Exception as exc:  # noqa: BLE001
            print(f"{sport} {date_str}: {exc.__class__.__name__}")
            continue
        fpath = os.path.join(store.REPO_ROOT, "data", "raw", "news", sport, f"{date_str}.json")
        try:
            with open(fpath, encoding="utf-8") as f:
                saved = json.load(f)
        except (OSError, ValueError):
            saved = {"games": {}}
        before = json.dumps(saved, sort_keys=True)
        seen = {}
        for g in doc["games"]:
            pair = f"{g.get('away')}|{g.get('home')}"
            seen[pair] = seen.get(pair, 0) + 1
            key = f"{pair}|{seen[pair]}"
            if is_final(doc, g):
                continue
            ev = None
            for e in evs:
                t = {c["homeAway"]: c["team"]["displayName"] for c in e["competitions"][0]["competitors"]}
                if _same_team(t.get("away", ""), g.get("away", "")) and _same_team(t.get("home", ""), g.get("home", "")):
                    if ev is None or e["id"] != (saved["games"].get(key) or {}).get("eid"):
                        ev = e
                    if e["id"] == (saved["games"].get(key) or {}).get("eid"):
                        break
            if not ev or (((ev.get("status") or {}).get("type") or {}).get("state") not in (None, "pre")):
                continue          # not found, or started: keep what was saved going in
            kick = _when(ev.get("date")) or datetime.now(timezone.utc)
            start = kick - timedelta(days=DAYS.get(sport, 5))
            comp = {c["homeAway"]: str(c["team"]["id"]) for c in ev["competitions"][0]["competitors"]}
            teams = {c["homeAway"]: c["team"] for c in ev["competitions"][0]["competitors"]}
            entry = {"eid": ev["id"]}
            for side, other in (("away", "home"), ("home", "away")):
                arts = team_feed(session, path, comp.get(side), cache)
                if arts is None:
                    entry = None
                    break
                entry[side] = items_for(arts, comp.get(side), comp.get(other), start, kick, team_words(teams.get(side)))
            if entry is None:
                continue
            old = {k: v for k, v in (saved["games"].get(key) or {}).items() if k != "checked"}
            if old != entry:
                saved["games"][key] = dict(entry, checked=datetime.now(timezone.utc).isoformat(timespec="seconds"))
                changed += 1
        if json.dumps(saved, sort_keys=True) != before:
            os.makedirs(os.path.dirname(fpath), exist_ok=True)
            with open(fpath, "w", encoding="utf-8") as f:
                json.dump(saved, f, indent=1, ensure_ascii=False)
                f.write("\n")
    print(f"{sport}: headlines updated on {changed} game(s)")


def main():
    session = espn.make_session()
    for sport in [a for a in sys.argv[1:] if a in AHEAD] or list(AHEAD):
        run(sport, session)


if __name__ == "__main__":
    main()
