#!/usr/bin/env python3
"""NFL snap counts for every player in every game this season, for the card's played / missed
strips (the user's ask, 2026-12-22: "how many minutes for NFL, or snap count?"). ESPN's box
scores only list players with a stat, so a lineman or defender who played can't be told from
one who sat; the snap sheet lists everyone who was on the field.

Source: nflverse's weekly snap-count file (github.com/nflverse/nflverse-data, release
`snap_counts`, one CSV a season, updated after each week's games; it is built from the public
gamebooks' snap tables). Writes data/raw/nfl_snaps.json:
  {"season": 2026, "fetched": ISO time, "games": {"<YYYY-MM-DD>|<ESPN team name>":
      {"<player name>": [position, offense snaps, offense %, defense snaps, defense %, special-teams snaps]}}}
The date is the game's local date (from the sheet's game id). Fetched at most once every
MIN_HOURS hours. Run in the scoring workflow.
"""
import csv
import io
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import store  # noqa: E402

OUT = os.path.join(store.REPO_ROOT, "data", "raw", "nfl_snaps.json")
URL = "https://github.com/nflverse/nflverse-data/releases/download/snap_counts/snap_counts_{}.csv"
MIN_HOURS = float(os.environ.get("NFL_SNAPS_HOURS", "6"))
TEAMS = {
    "ARI": "Arizona Cardinals", "ATL": "Atlanta Falcons", "BAL": "Baltimore Ravens", "BUF": "Buffalo Bills",
    "CAR": "Carolina Panthers", "CHI": "Chicago Bears", "CIN": "Cincinnati Bengals", "CLE": "Cleveland Browns",
    "DAL": "Dallas Cowboys", "DEN": "Denver Broncos", "DET": "Detroit Lions", "GB": "Green Bay Packers",
    "HOU": "Houston Texans", "IND": "Indianapolis Colts", "JAX": "Jacksonville Jaguars", "KC": "Kansas City Chiefs",
    "LA": "Los Angeles Rams", "LAR": "Los Angeles Rams", "LAC": "Los Angeles Chargers", "LV": "Las Vegas Raiders",
    "MIA": "Miami Dolphins", "MIN": "Minnesota Vikings", "NE": "New England Patriots", "NO": "New Orleans Saints",
    "NYG": "New York Giants", "NYJ": "New York Jets", "PHI": "Philadelphia Eagles", "PIT": "Pittsburgh Steelers",
    "SEA": "Seattle Seahawks", "SF": "San Francisco 49ers", "TB": "Tampa Bay Buccaneers", "TEN": "Tennessee Titans",
    "WAS": "Washington Commanders",
}


def _int(v):
    try:
        return int(round(float(v)))
    except (TypeError, ValueError):
        return 0


def parse(text):
    games = {}
    for r in csv.DictReader(io.StringIO(text)):
        team, pid = TEAMS.get(r.get("team") or ""), r.get("pfr_game_id") or ""
        if not team or len(pid) < 8 or not pid[:8].isdigit() or not r.get("player"):
            continue
        day = f"{pid[:4]}-{pid[4:6]}-{pid[6:8]}"
        games.setdefault(f"{day}|{team}", {})[r["player"]] = [
            r.get("position") or "", _int(r.get("offense_snaps")), _int(float(r.get("offense_pct") or 0) * 100),
            _int(r.get("defense_snaps")), _int(float(r.get("defense_pct") or 0) * 100), _int(r.get("st_snaps"))]
    return games


def main():
    now = datetime.now(timezone.utc)
    season = now.year if now.month >= 8 else now.year - 1
    old = {}
    try:
        with open(OUT, encoding="utf-8") as f:
            old = json.load(f)
    except (OSError, ValueError):
        pass
    if "--force" not in sys.argv and old.get("season") == season and old.get("fetched"):
        try:
            if (now - datetime.fromisoformat(old["fetched"])).total_seconds() < MIN_HOURS * 3600:
                print("nfl snaps: fetched recently, skipping")
                return
        except ValueError:
            pass
    req = urllib.request.Request(URL.format(season), headers={"User-Agent": "Mozilla/5.0 (compatible; score-archive)"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        games = parse(resp.read().decode("utf-8", "replace"))
    if not games:
        print("nfl snaps: nothing parsed, keeping the saved file")
        return
    if games == old.get("games") and old.get("season") == season:
        print(f"nfl snaps: no change ({len(games)} team-games)")
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump({"season": season, "fetched": now.isoformat(timespec="seconds"), "games": games}, f,
                  separators=(",", ":"), ensure_ascii=False, sort_keys=True)
    print(f"nfl snaps: {len(games)} team-games saved, season {season}")


if __name__ == "__main__":
    main()
