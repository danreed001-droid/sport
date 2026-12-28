#!/usr/bin/env python3
"""Checks data/blowout_signs.json (read by hand) against each note's own "N of 5" and the stored
spread, and that lib/blowout_signs.py's reader never disagrees with it."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from lib import blowout_signs as bs, store  # noqa: E402

with open(os.path.join(store.REPO_ROOT, "data", "blowout_signs.json"), encoding="utf-8") as f:
    hand = json.load(f)
bad = n = read = 0
for sport, days in hand.items():
    for day, picks in days.items():
        with open(os.path.join(store.REPO_ROOT, "data", sport, f"{day}.json"), encoding="utf-8") as f:
            games = {g["altBlowoutFavors"]: g for g in json.load(f)["games"] if g.get("altBlowoutFavors")}
        for team in sorted(set(picks) | set(games)):
            n += 1
            g, signs = games.get(team), picks.get(team)
            if not g or not signs:
                bad += 1
                print(f"{sport} {day} {team}: only in {'the list' if signs else 'the slate'}")
                continue
            if bs.count(g) != len(signs):
                bad += 1
                print(f"{sport} {day} {team}: {len(signs)} signs by hand, the note says {bs.count(g)}")
            line = g.get("homeSpread")
            if isinstance(line, (int, float)):
                faded = line if team == g["away"] else -line
                if (faded <= -3) != (2 in signs):
                    print(f"  note: {sport} {day} {team}: favored-by-3 is {2 in signs}, stored spread {faded:+g}")
            auto = bs.read_signs(g)
            read += bool(auto)
            if auto and auto != signs:
                bad += 1
                print(f"{sport} {day} {team}: reader {auto}, by hand {signs}")
print(f"{n} picks, {bad} problems; the reader could read {read} on its own")
sys.exit(1 if bad else 0)
