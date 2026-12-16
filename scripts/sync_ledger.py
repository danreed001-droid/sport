#!/usr/bin/env python3
"""Mirrors Diamond Ledger database documents into data/<sport>/<date>.json.

The daily Routines write every slate (and later its grades) to the ledger
database. The hourly "Diamond Ledger — sync to GitHub" Routine exports each
collection with ArtifactData (out_dir) and runs this script on the export,
then commits whatever changed to main.

Usage: python scripts/sync_ledger.py <export_dir>
  <export_dir>/<collection>/<date>.json, as ArtifactData's out_dir writes it
  (collections: days, nfl, cfb, nba, ncaab, soccer).

Rules: a new date is always written; a graded (scored) database doc replaces
the repo copy whenever they differ; an ungraded database doc never replaces a
repo copy that's already graded (the ESPN scoring workflow may have graded it
first).

The daily research check leaves its findings for a sport in that doc's
"auditReport" field (a Markdown section starting "## <Sport> (N games)").
That field stays out of the slate file; the sections for a date are joined
into data/audits/<date>.md instead.
"""
import glob
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(__file__))
from lib import store  # noqa: E402

COLLECTIONS = {"days": "mlb", "nfl": "nfl", "cfb": "cfb", "nba": "nba", "ncaab": "ncaab", "soccer": "soccer"}
AUDIT_INTRO = (
    "Fact-check of the day's slates. The research check has the final say: when a\n"
    "wrong fact changes a pick, it's fixed in the ledger before first pitch/kickoff\n"
    "and listed under **Changed**.\n"
)


def normalize(doc, sport):
    doc = dict(doc)
    doc.pop("id", None)
    doc.pop("version", None)
    doc.pop("auditReport", None)
    if "games" not in doc and "matches" in doc:
        doc["games"] = doc.pop("matches")
    doc["sport"] = sport
    return doc


# Fields this repo writes onto ledger slates itself (scripts/nba_stats_signals.py,
# scripts/nfl_stats_signals.py, scripts/ncaab_stats_signals.py, scripts/nba_totals_signals.py and their grading in score_slate.py). The repo copy is the source of truth
# for them: a database copy may lack them, or hold a stale version mirrored
# back from an earlier repo state, so a sync always takes the repo's.
REPO_OWNED_GAME_FIELDS = ("statsFavors", "statsCheck", "statsRules", "statsCorrect", "statsReturn", "statsCover", "statsSpreadReturn",
                          "nflStatsFavors", "nflStatsCheck", "nflStatsRules", "nflStatsCorrect", "nflStatsReturn",
                          "nflStatsCover", "nflStatsSpreadReturn",
                          "ncaabStatsFavors", "ncaabStatsCheck", "ncaabStatsRules", "ncaabStatsCorrect", "ncaabStatsReturn",
                          "ncaabStatsCover", "ncaabStatsSpreadReturn", "statsBackfill", "nflStatsBackfill",
                          "totalsLine", "totalsFavors", "totalsRules", "totalsCheck", "totalsCorrect", "totalsReturn", "totalsBackfill", "totalsLock",
                          "totalsWatch", "statsWatch", "storylines", "starterOut", "lineMove", "liveLine", "injuries", "probables",
                          # Live lines kept until start (nba_stats_signals.py; slate_totals.py).
                          "statsSpread", "statsLine", "gameTotal", "gameTotalOverOdds", "gameTotalUnderOdds")


def carry_repo_fields(current, doc):
    """Replaces REPO_OWNED_GAME_FIELDS on the incoming database copy with the
    repo copy's values (or their absence), matching games by away/home."""
    rows = lambda d: (d or {}).get("games") or (d or {}).get("matches") or []   # soccer: "matches" before normalizing
    # A doubleheader has the same away/home twice: match by start time, then by
    # order (keying on away/home alone gave both games game 2's fields --
    # storylines, picks, lines -- until 2026-11-14).
    by_matchup = {}
    for g in rows(current):
        by_matchup.setdefault((g.get("away"), g.get("home")), []).append(g)
    seen = {}
    for g in rows(doc):
        key = (g.get("away"), g.get("home"))
        cands = by_matchup.get(key, [])
        old = next((c for c in cands if c.get("time") and c.get("time") == g.get("time")), None)
        if old is None:
            i = seen.get(key, 0)
            old = cands[i] if i < len(cands) else {}
        seen[key] = seen.get(key, 0) + 1
        for k in REPO_OWNED_GAME_FIELDS:
            if k in old:
                g[k] = old[k]
            else:
                g.pop(k, None)
        # A game the repo graded before the rest of its slate finished
        # (score_slate.py: "final" + "gradedFields") keeps its score and grades
        # until the database copy is graded itself.
        if old.get("final") and not doc.get("scored"):
            for k in old.get("gradedFields") or []:
                if k in old:
                    g[k] = old[k]
            g["final"], g["gradedFields"] = True, old.get("gradedFields") or []
    return doc


def render(doc):
    head = ["date", "weekday", "sport", "scored", "scoredAt", "generatedAt"]
    lines = ["{"]
    for k in head:
        if k in doc:
            lines.append(f"  {json.dumps(k)}: {json.dumps(doc[k], ensure_ascii=False)},")
    for k in sorted(k for k in doc if k not in head and k != "games"):
        lines.append(f"  {json.dumps(k)}: {json.dumps(doc[k], ensure_ascii=False, sort_keys=True)},")
    games = doc.get("games", [])
    lines.append('  "games": [')
    lines.append(",\n".join("    " + json.dumps(g, separators=(",", ":"), sort_keys=True, ensure_ascii=False) for g in games))
    lines.append("  ]")
    lines.append("}")
    return "\n".join(lines) + "\n"


def write_audit(date_str, sections):
    """Joins the research check's per-sport sections into data/audits/<date>.md.
    Returns True when the file changed."""
    d = date.fromisoformat(date_str)
    title = f"# Research check — {d.strftime('%A, %b')} {d.day}, {d.year}\n"
    body = title + "\n" + AUDIT_INTRO + "".join("\n" + sec.strip() + "\n" for sec in sections)
    out = os.path.join(store.REPO_ROOT, "data", "audits", f"{date_str}.md")
    if os.path.exists(out):
        with open(out, encoding="utf-8") as f:
            if f.read() == body:
                return False
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(body)
    return True


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    export_dir = sys.argv[1]
    written = []
    audits = {}
    for coll, sport in COLLECTIONS.items():
        for path in sorted(glob.glob(os.path.join(export_dir, coll, "*.json"))):
            with open(path, encoding="utf-8") as f:
                raw = json.load(f)
            doc = normalize(raw, sport)
            date_str = doc.get("date") or os.path.splitext(os.path.basename(path))[0]
            if isinstance(raw.get("auditReport"), str) and raw["auditReport"].strip():
                audits.setdefault(date_str, []).append(raw["auditReport"])
            current = store.read_doc(sport, date_str)
            doc = carry_repo_fields(current, doc)
            if current is not None:
                if normalize(current, sport) == doc:
                    continue
                # A slate NBA Stats built from ESPN (autoSlate) always yields
                # to the routine's own, even after grading; it's re-graded.
                if current.get("scored") and not doc.get("scored") and not current.get("autoSlate"):
                    continue
            out = os.path.join(store.REPO_ROOT, "data", sport, f"{date_str}.json")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with open(out, "w", encoding="utf-8") as f:
                f.write(render(doc))
            written.append(f"{sport}/{date_str}{' (graded)' if doc.get('scored') else ''}")
    for date_str, sections in sorted(audits.items()):
        if write_audit(date_str, sections):
            written.append(f"audits/{date_str}")
    if written:
        print("Updated: " + ", ".join(written))
    else:
        print("No changes.")


if __name__ == "__main__":
    main()
