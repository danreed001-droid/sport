"""Your notes on finished games: what happened, in your words, plus quick tags
for each team's night. Saved under `notes` in data/mypicks/<date>.json by
scripts/intake_notes.py (a "notes YYYY-MM-DD" issue from the pick sheet);
build_site.py lists them with what each team did in its next game.

A record of what you saw, never a pick and never an input to any model.
"""

MAX_TEXT = 1000
MAX_NEXT = 200    # the "next time" line
MAX_WHO = 60      # a player's name on a big-player tag
MAX_TAGS = 8      # per team

BB = ("nba", "ncaab")
FB = ("nfl", "cfb")

# key, label, sports it applies to (None = every sport), group: what the tagged
# team's night looked like. Keys are stored in the notes files, so don't rename
# them; the pick sheet shows them by group (GROUPS), in this order within one.
TAGS = [
    ("blew", "Blew a lead", None, "flow"),
    ("comeback", "Came from behind", None, "flow"),
    ("slow", "Slow start", None, "flow"),
    ("late", "Late collapse", None, "flow"),
    ("ot", "Overtime / extra time", None, "flow"),
    ("tov", "Turnover trouble", BB + FB, "stats"),
    ("boards", "Beaten on the boards", BB, "stats"),
    ("hot", "Shot hot", BB, "stats"),
    ("cold", "Shot cold", BB, "stats"),
    ("redzone", "Red zone trouble", FB, "stats"),
    ("special", "Special teams", FB, "stats"),
    ("flags", "Penalties", FB, "stats"),
    ("backupqb", "Backup quarterback", FB, "players"),
    ("bullpen", "Bullpen", ("mlb",), "stats"),
    ("spout", "Starter knocked out early", ("mlb",), "stats"),
    ("redcard", "Red card", ("soccer",), "stats"),
    ("pen", "Penalty", ("soccer",), "stats"),
    ("weather", "Weather", FB + ("mlb", "soccer"), "spot"),
    ("short", "Short-handed", None, "players"),
    ("bigout", "Big player did not play", None, "players"),
    ("lostbig", "Lost a big player in the game", None, "players"),
    ("star", "Star carried them", None, "players"),
    ("nohelp", "Star got no help", None, "players"),
    ("bench", "Bench won it", BB, "players"),
    ("defense", "Defense won it", None, "spot"),
    ("tired", "Looked tired", None, "spot"),
    ("flat", "Flat, no effort", None, "spot"),
    ("ahead", "Looked ahead to the next game", None, "spot"),
    ("revenge", "Revenge game", None, "spot"),
    ("fouls", "Fouls / free throws", BB, "stats"),
    ("refs", "Referees", None, "spot"),
    ("trade", "Trade or roster change", None, "players"),
    ("lucky", "Lucky win", None, "spot"),
    ("garbage", "Garbage-time points", BB + FB, "flow"),
    ("blowout", "Never in doubt", None, "flow"),
]
GROUPS = [("flow", "How the game went"), ("stats", "In the numbers"), ("players", "Players"), ("spot", "Effort, spot and luck")]
TAG_KEYS = [t[0] for t in TAGS]
LABEL = {t[0]: t[1] for t in TAGS}
WHO_TAGS = ("bigout", "lostbig")   # tags that can name the player
SEEN = ("yes", "no")               # did you see it coming: expected / surprise


def tags_for(sport):
    return [t[0] for t in TAGS if t[2] is None or sport in t[2]]


def clean_text(text, limit=MAX_TEXT):
    return " ".join(str(text or "").split())[:limit]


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


def clean_who(who, tags):
    """{"away": {"bigout": "Name"}, ...}: the player named on a big-player tag the team has."""
    out = {}
    if isinstance(who, dict):
        for side in ("away", "home"):
            got = who.get(side) if isinstance(who.get(side), dict) else {}
            keep = {k: clean_text(got.get(k), MAX_WHO) for k in WHO_TAGS if k in (tags.get(side) or [])}
            keep = {k: v for k, v in keep.items() if v}
            if keep:
                out[side] = keep
    return out


def clean_seen(v):
    return v if v in SEEN else ""
