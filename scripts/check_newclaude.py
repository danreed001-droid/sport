#!/usr/bin/env python3
"""Check a New Claude picks file before it is committed.

    python scripts/check_newclaude.py data/newclaude/2026-12-20.json
    python scripts/check_newclaude.py data/newclaude/2026-12-20.json --prev /tmp/before.json

The format is in docs/models/new_claude.md. Prints each problem and exits 1
when there is one; prints a one-line count and exits 0 when the file is good.
The daily New Claude runs use it so a malformed file never reaches the page.

--prev is for the later run of the day: the file as it was before that run
(`git show HEAD:data/newclaude/<date>.json`). Every earlier pick must still be
there with the same bet, line and price and its grading untouched (a pick is
kept or marked withdrawn, never deleted or re-priced).
"""
import json
import os
import re
import sys

LEAGUES = ("nba", "ncaam", "ncaaw")
KINDS = ("spread", "total", "prop")
STATS = ("points", "rebounds", "assists", "threes", "pra", "pr", "pa", "ra")
MAX_NBA = 3
MAX_COLLEGE = 3


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _key(p):
    kind = p.get("kind")
    what = p.get("team") if kind == "spread" else (p.get("player"), p.get("stat")) if kind == "prop" else "total"
    return (p.get("league"), kind, frozenset((p.get("away"), p.get("home"))), what)


GRADER = ("result", "profit", "awayScore", "homeScore", "actual", "gradedAt")
FIXED = ("league", "kind", "team", "side", "player", "stat", "line", "odds") + GRADER


def check(doc, name=None, prev=None):
    """Problems with a picks file. `prev` = the same day's file before a later run."""
    bad = []
    if not isinstance(doc, dict):
        return ["the file is not a JSON object"]
    date = doc.get("date")
    if not (isinstance(date, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date)):
        bad.append("date must be YYYY-MM-DD")
    elif name and os.path.basename(name) != date + ".json":
        bad.append(f"date {date} does not match the file name {os.path.basename(name)}")
    if not isinstance(doc.get("generatedAt"), str):
        bad.append("generatedAt is missing")
    sections = doc.get("sections")
    if not isinstance(sections, dict):
        bad.append("sections is missing")
    else:
        for k in ("nba", "college"):
            s = sections.get(k)
            if not isinstance(s, dict) or not isinstance(s.get("note"), str):
                bad.append(f"sections.{k} needs games and a note")
    picks = doc.get("picks")
    if not isinstance(picks, list):
        return bad + ["picks must be a list (empty when there is no bet)"]
    seen = set()
    for i, p in enumerate(picks):
        w = f"pick {i + 1}"
        if not isinstance(p, dict):
            bad.append(f"{w}: not an object")
            continue
        if p.get("league") not in LEAGUES:
            bad.append(f"{w}: league must be one of {', '.join(LEAGUES)}")
        kind = p.get("kind")
        if kind not in KINDS:
            bad.append(f"{w}: kind must be one of {', '.join(KINDS)}")
        for f in ("away", "home", "time", "reason"):
            if not (isinstance(p.get(f), str) and p[f].strip()):
                bad.append(f"{w}: {f} is missing")
        if p.get("away") and p.get("away") == p.get("home"):
            bad.append(f"{w}: away and home are the same team")
        line = p.get("line")
        if not _num(line) or abs(line * 2 - round(line * 2)) > 1e-9:
            bad.append(f"{w}: line must be a number in half points")
        elif kind == "spread" and abs(line) > 60:
            bad.append(f"{w}: spread {line} is out of range")
        elif kind in ("total", "prop") and not 0 < line < 1000:
            bad.append(f"{w}: line {line} is out of range")
        odds = p.get("odds")
        if odds is not None and not (_num(odds) and (odds <= -100 or odds >= 100) and abs(odds) <= 5000):
            bad.append(f"{w}: odds must be an American price such as -110 or +105")
        if kind == "spread":
            if p.get("team") not in (p.get("away"), p.get("home")):
                bad.append(f"{w}: team must be exactly the away or the home name")
        elif kind in ("total", "prop"):
            if p.get("side") not in ("over", "under"):
                bad.append(f"{w}: side must be over or under")
        if kind == "prop":
            if not (isinstance(p.get("player"), str) and p["player"].strip()):
                bad.append(f"{w}: player is missing")
            if p.get("stat") not in STATS:
                bad.append(f"{w}: stat must be one of {', '.join(STATS)}")
            if p.get("playerTeam") not in (p.get("away"), p.get("home")):
                bad.append(f"{w}: playerTeam must be exactly the away or the home name")
        if p.get("confidence") not in ("low", "medium", "high"):
            bad.append(f"{w}: confidence must be low, medium or high")
        srcs = p.get("sources")
        if srcs is not None and not (isinstance(srcs, list) and all(isinstance(s, dict) and s.get("t") for s in srcs)):
            bad.append(f"{w}: sources must be a list of {{t, u}}")
        if prev is None:
            for f in GRADER:
                if f in p:
                    bad.append(f"{w}: {f} is written by the grader, not the model")
            for f in ("withdrawn", "update", "checkedAt", "addedAt"):
                if f in p:
                    bad.append(f"{w}: {f} belongs to the later run of the day, not the first card")
        if p.get("withdrawn"):
            if p.get("withdrawn") is not True or not p.get("withdrawnAt") or not (isinstance(p.get("withdrawnWhy"), str) and p["withdrawnWhy"].strip()):
                bad.append(f"{w}: a withdrawn pick needs withdrawn true, withdrawnAt and withdrawnWhy")
            if p.get("result"):
                bad.append(f"{w}: a graded pick cannot be withdrawn")
        key = _key(p)
        if key in seen:
            bad.append(f"{w}: the same bet is listed twice")
        seen.add(key)
    live = [p for p in picks if isinstance(p, dict) and not p.get("withdrawn")]
    if prev is not None:
        now = {_key(p): p for p in picks if isinstance(p, dict)}
        for q in (prev.get("picks") or []):
            if not isinstance(q, dict):
                continue
            what = q.get("team") or q.get("player") or q.get("side")
            p = now.get(_key(q))
            if p is None:
                bad.append(f"earlier pick ({q.get('kind')} {what}) is gone: keep it, or mark it withdrawn")
                continue
            for f in FIXED:
                if p.get(f) != q.get(f):
                    bad.append(f"earlier pick ({q.get('kind')} {what}): {f} changed from {q.get(f)!r} to {p.get(f)!r}")
            if q.get("withdrawn") and not p.get("withdrawn"):
                bad.append(f"earlier pick ({q.get('kind')} {what}): a withdrawn pick cannot come back")
            if q.get("result") and p.get("withdrawn") and not q.get("withdrawn"):
                bad.append(f"earlier pick ({q.get('kind')} {what}): already graded, cannot be withdrawn")
        old = {_key(q) for q in (prev.get("picks") or []) if isinstance(q, dict)}
        for i, p in enumerate(picks):
            if isinstance(p, dict) and _key(p) not in old:
                if not p.get("addedAt"):
                    bad.append(f"pick {i + 1}: a pick added by the later run needs addedAt")
                for f in GRADER:
                    if f in p:
                        bad.append(f"pick {i + 1}: {f} is written by the grader, not the model")
    n_nba = sum(1 for p in live if p.get("league") == "nba")
    n_col = sum(1 for p in live if p.get("league") in ("ncaam", "ncaaw"))
    if n_nba > MAX_NBA:
        bad.append(f"{n_nba} NBA picks; the limit is {MAX_NBA}")
    if n_col > MAX_COLLEGE:
        bad.append(f"{n_col} college picks; the limit is {MAX_COLLEGE} (men's and women's together)")
    research = doc.get("research")
    if not isinstance(research, list):
        bad.append("research must be a list")
    else:
        for i, r in enumerate(research):
            if not (isinstance(r, dict) and r.get("league") in LEAGUES and r.get("away") and r.get("home")):
                bad.append(f"research row {i + 1}: needs league, away and home")
    return bad


def main(argv):
    prev = None
    if len(argv) == 4 and argv[2] == "--prev":
        try:
            with open(argv[3], encoding="utf-8") as f:
                prev = json.load(f)
        except (OSError, ValueError) as e:
            print(f"cannot read {argv[3]}: {e}")
            return 1
    elif len(argv) != 2:
        print(__doc__)
        return 2
    try:
        with open(argv[1], encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError) as e:
        print(f"cannot read {argv[1]}: {e}")
        return 1
    bad = check(doc, argv[1], prev)
    for b in bad:
        print("PROBLEM:", b)
    if bad:
        return 1
    picks = doc["picks"]
    out = sum(1 for p in picks if p.get("withdrawn"))
    print(f"OK: {len(picks) - out} pick(s){f', {out} withdrawn' if out else ''}, {len(doc.get('research') or [])} research row(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
