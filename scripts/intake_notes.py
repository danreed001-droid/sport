#!/usr/bin/env python3
"""Reads a "notes ..." GitHub issue (opened from a game card's Notes tab or the
Game notes section on the pick sheet) and saves your notes on each date's games
under `notes` in data/mypicks/<date>.json. Run by .github/workflows/pick-intake.yml through
intake_picks.py. A note with no text, tags, "saw it coming" mark or "next time" line removes the saved one.

process(issue) -> (changed, markdown summary)
"""
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(__file__))
from lib import game_notes, store  # noqa: E402

BLOCK = re.compile(r"```json\s*(\{.*?\})\s*```", re.S)
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
LABEL = game_notes.LABEL
MAX_DAYS = 45   # dates one issue may carry


def process(issue, games_for):
    m = BLOCK.search(issue.get("body") or "")
    if not m:
        return False, "No notes block found in this issue. Save notes from a game card's **Notes** tab on the pick sheet."
    try:
        payload = json.loads(m.group(1))
    except json.JSONDecodeError as e:
        return False, f"Couldn't read the notes block ({e}). Save again from the pick sheet."
    # One date ({"date", "notes"}) or several at once ({"days": {date: notes}}, the Game notes
    # section's "Save all", 2026-12-23).
    days = payload.get("days")
    items = sorted(days.items()) if isinstance(days, dict) and days else [(payload.get("date"), payload.get("notes"))]
    changed, parts = False, []
    for date_str, notes in items[:MAX_DAYS]:
        if not isinstance(date_str, str) or not DATE.match(date_str) or not isinstance(notes, dict):
            parts.append("The notes block has no date or no notes. Save again from the pick sheet.")
            continue
        ch, text = _one_day(issue, games_for, date_str, notes)
        changed = changed or ch
        parts.append(text)
    return changed, "\n\n".join(parts)


def _one_day(issue, games_for, date_str, notes):
    games = games_for(date_str)
    path = os.path.join(store.REPO_ROOT, "data", "mypicks", f"{date_str}.json")
    try:
        with open(path, encoding="utf-8") as f:
            current = json.load(f)
    except (OSError, ValueError):
        current = {"date": date_str, "picks": {}, "scores": {}, "totals": {}}
    have = current.get("notes") if isinstance(current.get("notes"), dict) else {}
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    saved, cleared, rejected = [], [], []
    for gid, n in notes.items():
        if gid not in games:
            rejected.append(f"`{gid}` isn't a game on the {date_str} slate")
            continue
        sport, _doc, g = games[gid]
        label = f"{g['away']} @ {g['home']}"
        n = n if isinstance(n, dict) else {}
        text, tags = game_notes.clean_text(n.get("text")), game_notes.clean_tags(n.get("tags"))
        who = game_notes.clean_who(n.get("who"), tags)                  # the player named on a big-player tag
        seen = game_notes.clean_seen(n.get("seen"))                     # saw it coming: yes / no
        nxt = game_notes.clean_text(n.get("next"), game_notes.MAX_NEXT)  # "next time" line
        if not text and not tags and not seen and not nxt:
            if gid in have:
                del have[gid]
                cleared.append(label)
            continue
        old = have.get(gid) or {}
        if (old.get("text", "") == text and (old.get("tags") or {}) == tags and (old.get("who") or {}) == who
                and (old.get("seen") or "") == seen and (old.get("next") or "") == nxt):
            continue
        entry = {"sport": sport, "away": g["away"], "home": g["home"], "text": text}
        if tags:
            entry["tags"] = tags
        if who:
            entry["who"] = who
        if seen:
            entry["seen"] = seen
        if nxt:
            entry["next"] = nxt
        entry["at"] = now
        entry["issue"] = issue.get("number")
        have[gid] = entry
        def tag_text(s, k):
            name = (who.get(s) or {}).get(k)
            return LABEL[k] + (f" ({name})" if name else "")
        bits = [f"{g[s]}: {', '.join(tag_text(s, k) for k in tags[s])}" for s in ("away", "home") if tags.get(s)]
        if seen:
            bits.append("saw it coming" if seen == "yes" else "a surprise")
        if nxt:
            bits.append(f"next time: {nxt}")
        saved.append(label + (" — " + "; ".join(bits) if bits else "") + (f" — \u201c{text[:120]}{'…' if len(text) > 120 else ''}\u201d" if text else ""))

    changed = bool(saved or cleared)
    if changed:
        if have:
            current["notes"] = dict(sorted(have.items()))
        else:
            current.pop("notes", None)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(current, f, indent=2, ensure_ascii=False)
            f.write("\n")
    lines = [f"**Game notes for {date_str}**", ""]
    if saved:
        lines += ["Saved:"] + [f"- {s}" for s in saved] + [""]
    if cleared:
        lines += ["Removed:"] + [f"- {s}" for s in cleared] + [""]
    if rejected:
        lines += ["Not saved:"] + [f"- {s}" for s in rejected] + [""]
    if changed:
        lines.append(f"Committed to `data/mypicks/{date_str}.json`. The pick sheet updates in a minute or two.")
    elif not rejected:
        lines.append("Nothing changed.")
    return changed, "\n".join(lines)
