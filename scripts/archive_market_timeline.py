"""Save how each game's betting market moves before it starts, so early moves,
late moves, steam, money vs bets and the best book's number can be tested
later (the user's ask, 2026-12-06; data/raw/market/nba/<date>.json keeps only
the latest look, so the day's path was lost).

Every run (scoring hourly, NBA game-time every 15 minutes) reads Action
Network's scoreboard for each sport and adds a snapshot to
data/raw/market/timeline/<sport>/<date>.json for each game that hasn't
started, when anything in its market changed since the last saved snapshot:

  {"date", "sport", "books": {id: name},
   "games": {"<away>|<home>": {"start": ISO, "snaps": {"<ISO time>": {...}}}}}

A snapshot holds only the fields that changed since the game's previous one
(the first holds everything); fold them in time order to get the market at
any moment. Fields are lib/action_network.market_state's: "sp.<book>" [home
spread, home odds, away odds], "to.<book>" [total, over, under], "ml.<book>"
[home, away], "pub.sp"/"pub.to"/"pub.ml" [% bets, % money] on the home team /
the over. Values are absolute, so snapshots written by two runs at once still
fold correctly (the JSON merge driver keeps both sides' new keys). Once a game
starts it gets no more snapshots: its last one is the close.

Files are by each game's date in US Eastern. Feeds read: basketball today and
tomorrow; football today and the next 6 days (the football feed returns the
whole week whatever the date; games are de-duplicated by id).
usage: archive_market_timeline.py [nba nfl cfb ncaab]"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import action_network as an, store  # noqa: E402

OUT_DIR = os.path.join(store.REPO_ROOT, "data", "raw", "market", "timeline")
ET = ZoneInfo("America/New_York")
DAYS = {"nba": 2, "ncaab": 2, "nfl": 7, "cfb": 7}


def fold(snaps):
    """The market as of the last snapshot: every field's latest value."""
    state = {}
    for t in sorted(snaps):
        state.update(snaps[t])
    return state


def game_date(start):
    """A game's date in US Eastern (the slates' dates)."""
    return datetime.fromisoformat(start.replace("Z", "+00:00")).astimezone(ET).date().isoformat()


def run(sport, dates, now):
    games = {}
    for d in dates:
        data = an.scoreboard(sport, d)
        if data is None:
            print(f"{sport} {d}: Action Network feed unreachable -- skipped.")
            continue
        for g in data.get("games", []):   # the football feed returns the whole week for any date
            games.setdefault(g.get("id"), g)
    docs, added = {}, 0
    for g in games.values():
        start = g.get("start_time")
        if g.get("status") != "scheduled" or not start:
            continue
        try:
            if datetime.fromisoformat(start.replace("Z", "+00:00")) <= now:
                continue
            ds = game_date(start)
        except ValueError:
            continue
        teams = {t["id"]: t.get("full_name") for t in g.get("teams", [])}
        away, home = teams.get(g.get("away_team_id")), teams.get(g.get("home_team_id"))
        state = an.market_state(g)
        if not away or not home or not state:
            continue
        if ds not in docs:
            path = os.path.join(OUT_DIR, sport, f"{ds}.json")
            docs[ds] = {"date": ds, "sport": sport, "books": an.BOOKS, "games": {}}
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    docs[ds] = json.load(f)
        entry = docs[ds]["games"].setdefault(f"{away}|{home}", {"start": start, "snaps": {}})
        entry["start"] = start
        last = fold(entry["snaps"])
        diff = {k: v for k, v in state.items() if last.get(k) != v}
        if diff:
            entry["snaps"][now.isoformat(timespec="seconds")] = diff
            added += 1
    for ds, doc in docs.items():
        path = os.path.join(OUT_DIR, sport, f"{ds}.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(doc, f, separators=(",", ":"), sort_keys=True)
            f.write("\n")
    print(f"{sport}: {added} game(s) with a new snapshot across {len(docs)} date(s).")


def main(sports):
    now = datetime.now(timezone.utc)
    today = now.astimezone(ET).date()
    for sport in sports:
        run(sport, [(today + timedelta(days=i)).isoformat() for i in range(DAYS[sport])], now)


if __name__ == "__main__":
    main(sys.argv[1:] or list(DAYS))
