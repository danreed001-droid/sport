"""Save NBA shooting by closest defender, per team per game day, from NBA.com's stats site.

stats.nba.com/stats/leaguedashteamptshot with CloseDefDistRange and DateFrom = DateTo = one day
gives each team that played that day its FGM/FGA/3PM/3PA by how close the nearest defender was:
  vt  0-2 feet (very tight)   t  2-4 feet (tight)   o  4-6 feet (open)   wo  6+ feet (wide open)
A team plays once a day, so what a defense allowed is its opponent's row that day.

data/raw/nba_contested/<season>.json:
  {"dates": {"YYYY-MM-DD": {"<team name>": {"vt": [FGM, FGA, 3PM, 3PA], "t": [...], "o": [...], "wo": [...]}}}}
A date with no regular-season games is saved as {} so it isn't read again (one in the last
3 days is read again: NBA.com may not have posted it yet). NBA Cup semifinals and the final
aren't regular-season games there, so those days are {} too.

  python scripts/archive_nba_contested.py                  # today's season, days not yet saved (to yesterday)
  python scripts/archive_nba_contested.py --season 2025-26  # backfill a season
stats.nba.com has no robots.txt; it needs browser-like headers (curl_cffi).
"""
import argparse
import json
import os
import sys
import time
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from curl_cffi import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "raw", "nba_contested")
URL = "https://stats.nba.com/stats/leaguedashteamptshot"
HEAD = {"Referer": "https://www.nba.com/", "Origin": "https://www.nba.com",
        "x-nba-stats-origin": "stats", "x-nba-stats-token": "true"}
RANGES = {"vt": "0-2 Feet - Very Tight", "t": "2-4 Feet - Tight",
          "o": "4-6 Feet - Open", "wo": "6+ Feet - Wide Open"}
# regular-season windows (first day, last day) -- days outside are skipped
SEASONS = {
    "2013-14": ("2013-10-29", "2014-04-16"), "2014-15": ("2014-10-28", "2015-04-15"),
    "2015-16": ("2015-10-27", "2016-04-13"), "2016-17": ("2016-10-25", "2017-04-12"),
    "2017-18": ("2017-10-17", "2018-04-11"), "2018-19": ("2018-10-16", "2019-04-10"),
    "2019-20": ("2019-10-22", "2020-08-14"), "2020-21": ("2020-12-22", "2021-05-16"),
    "2021-22": ("2021-10-19", "2022-04-10"), "2022-23": ("2022-10-18", "2023-04-09"),
    "2023-24": ("2023-10-24", "2024-04-14"), "2024-25": ("2024-10-22", "2025-04-13"),
    "2025-26": ("2025-10-21", "2026-04-12"), "2026-27": ("2026-10-20", "2027-04-11"),
}
ALIAS = {"LA Clippers": "Los Angeles Clippers"}
PAUSE = 0.7
RECHECK_DAYS = 3   # empty days this recent are read again
READY_HOUR = 5     # last night's games are read from 5 AM ET (late West games end ~1 AM)


def season_of(d):
    y = d.year if d.month >= 8 else d.year - 1
    return f"{y}-{str(y + 1)[2:]}"


def get(params, tries=5):
    for i in range(tries):
        try:
            r = requests.get(URL, params=params, headers=HEAD, impersonate="chrome", timeout=40)
            if r.status_code == 200:
                return r.json()
            print(f"  HTTP {r.status_code}", file=sys.stderr)
        except Exception as e:  # network hiccup, Akamai reset
            print(f"  {type(e).__name__}: {e}", file=sys.stderr)
        time.sleep(5 * (i + 1))
    raise RuntimeError("stats.nba.com did not answer")


def day(season, d):
    out = {}
    us = d.strftime("%m/%d/%Y")
    for k, rng in RANGES.items():
        j = get(dict(CloseDefDistRange=rng, Season=season, SeasonType="Regular Season", PerMode="Totals",
                     LeagueID="00", DateFrom=us, DateTo=us, Month=0, OpponentTeamID=0, Period=0,
                     LastNGames=0, PORound=0, TeamID=0))
        rs = j["resultSets"][0]
        ix = {h: i for i, h in enumerate(rs["headers"])}
        for row in rs["rowSet"]:
            name = ALIAS.get(row[ix["TEAM_NAME"]], row[ix["TEAM_NAME"]])
            out.setdefault(name, {})[k] = [row[ix["FGM"]], row[ix["FGA"]], row[ix["FG3M"]], row[ix["FG3A"]]]
        time.sleep(PAUSE)
        if k == "vt" and not out:      # no games that day: skip the other three ranges
            break
    # a team with no shots in a range gets no row there
    for t in out.values():
        for k in RANGES:
            t.setdefault(k, [0, 0, 0, 0])
    return out


def run(season, until):
    os.makedirs(OUT, exist_ok=True)
    fn = os.path.join(OUT, f"{season}.json")
    data = json.load(open(fn)) if os.path.exists(fn) else {"dates": {}}
    a, b = (date.fromisoformat(x) for x in SEASONS[season])
    d, n = a, 0
    while d <= min(b, until):
        ds = d.isoformat()
        # A recent day saved empty may have been read before NBA.com posted it: read it again.
        if ds not in data["dates"] or (not data["dates"][ds] and d >= until - timedelta(days=RECHECK_DAYS)):
            data["dates"][ds] = day(season, d)
            n += 1
            if n % 10 == 0:
                json.dump(data, open(fn, "w"), separators=(",", ":"), sort_keys=True)
                print(f"{season} {ds} ({len(data['dates'][ds])} teams)", flush=True)
        d += timedelta(days=1)
    json.dump(data, open(fn, "w"), separators=(",", ":"), sort_keys=True)
    print(f"{season}: {n} new days, {sum(1 for v in data['dates'].values() if v)} game days saved", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--season", nargs="*")
    a = ap.parse_args()
    now = datetime.now(ZoneInfo("America/New_York"))
    today = now.date()
    yday = today - timedelta(days=1 if now.hour >= READY_HOUR else 2)
    for s in (a.season or [season_of(today)]):
        run(s, yday)


if __name__ == "__main__":
    main()
