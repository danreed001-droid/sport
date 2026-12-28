#!/usr/bin/env python3
"""Checks lib/trend_patterns.py against the 2026 picks read by hand (through 2026-12-27)."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from lib import store, trend_patterns  # noqa: E402

HAND = {
    "nfl": {
        "2026-09-20": {"Carolina Panthers": "A", "Seattle Seahawks": "C"}, "2026-10-11": {"Las Vegas Raiders": "C"},
        "2026-10-25": {"Denver Broncos": "C"}, "2026-11-15": {"San Francisco 49ers": "C"},
        "2026-11-27": {"Pittsburgh Steelers": "C"}, "2026-12-06": {"Tampa Bay Buccaneers": "A"},
        "2026-12-07": {"Seattle Seahawks": "B"}, "2026-12-13": {"Tampa Bay Buccaneers": "B", "Las Vegas Raiders": "B"},
        "2026-12-27": {"Carolina Panthers": "C+D", "Tampa Bay Buccaneers": "C"}},
    "cfb": {
        "2026-09-19": {"Indiana": "C", "Ole Miss": "D"},
        "2026-09-26": {"Purdue": "A", "Iowa State": "C", "Georgia Southern": "C", "Central Michigan": "C",
                       "Alabama": "C", "LSU": "C+D", "USC": "D"},
        "2026-10-03": {"Clemson": "C", "UCF": "B", "TCU": "B", "Texas Tech": "C+D", "Florida": "C"},
        "2026-10-10": {"Indiana": "C", "Florida": "C", "Ole Miss": "A", "Oklahoma": "A", "Maryland": "A",
                       "LSU": "C+D", "Penn State": "C"},
        "2026-10-24": {"BYU": "C+D", "Houston": "C+D", "Washington State": "A"},
        "2026-10-31": {"Oregon": "A", "Ohio State": "B"}, "2026-11-07": {"BYU": "B", "Ohio State": "A"},
        "2026-11-13": {"Colorado": "B"}, "2026-11-14": {"Miami": "C", "Tennessee": "C+D", "LSU": "A"},
        "2026-11-21": {"West Virginia": "C+D"}, "2026-11-27": {"Mississippi State": "B"}},
}

bad = n = 0
for sport, days in HAND.items():
    for day, picks in days.items():
        with open(os.path.join(store.REPO_ROOT, "data", sport, f"{day}.json"), encoding="utf-8") as f:
            games = json.load(f)["games"]
        got = {g["altTrendFavors"]: trend_patterns.key(g) for g in games if g.get("altTrendFavors")}
        n += len(picks)
        for team in sorted(set(picks) | set(got)):
            if got.get(team) != picks.get(team):
                bad += 1
                print(f"{sport} {day} {team}: read {got.get(team)}, by hand {picks.get(team)}")
print(f"{n - bad} of {n} right" if bad else f"all {n} right")
sys.exit(1 if bad else 0)
