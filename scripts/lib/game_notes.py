"""Your notes on finished games: what happened, in your words, plus quick tags
for each team's night. Saved under `notes` in data/mypicks/<date>.json by
scripts/intake_notes.py (a "notes YYYY-MM-DD" issue from the pick sheet);
build_site.py lists them with what each team did in its next game.

A record of what you saw, never a pick and never an input to any model.
"""

MAX_TEXT = 1000
MAX_TAGS = 8      # per team

# key, label: what the tagged team's night looked like. Keys are stored in the
# notes files, so don't rename them; add new ones at the end.
TAGS = [
    ("blew", "Blew a lead"),
    ("comeback", "Came from behind"),
    ("tov", "Turnover trouble"),
    ("boards", "Beaten on the boards"),
    ("hot", "Shot hot"),
    ("cold", "Shot cold"),
    ("short", "Short-handed"),
    ("bigout", "Big player did not play"),
    ("lostbig", "Lost a big player in the game"),
    ("star", "Star carried them"),
    ("nohelp", "Star got no help"),
    ("bench", "Bench won it"),
    ("defense", "Defense won it"),
    ("tired", "Looked tired"),
    ("flat", "Flat, no effort"),
    ("fouls", "Fouls / free throws"),
    ("trade", "Trade or roster change"),
    ("lucky", "Lucky win"),
    ("garbage", "Garbage-time points"),
    ("blowout", "Never in doubt"),
]
TAG_KEYS = [k for k, _ in TAGS]


def clean_text(text):
    return " ".join(str(text or "").split())[:MAX_TEXT]


def clean_tags(tags):
    """{"away": [...], "home": [...]} with only known keys, in TAGS order."""
    out = {}
    if isinstance(tags, dict):
        for side in ("away", "home"):
            got = tags.get(side) if isinstance(tags.get(side), list) else []
            keep = [k for k in TAG_KEYS if k in got][:MAX_TAGS]
            if keep:
                out[side] = keep
    return out
