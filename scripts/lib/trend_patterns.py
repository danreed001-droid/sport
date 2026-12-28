"""Which prior-game pattern(s) a Trend check pick matched, read from its stored note.

The Trend check (NFL and college football) looks at each team's last game for four
patterns (A-D); each one is worth 2 points to the team itself (A, B) or to its opponent
(C, D). The slate docs keep only the side it favors (`altTrendFavors`) and a free-text note
(`altTrendCheck`), so the letters are read back from that text here.

matched(game) -> [{"p": "C", "for": team}, ...], or [] when the note can't be read with
certainty (the page then says so rather than guess).
"""
import re

# letter: (name, what it takes, who gets the points)
PATTERNS = {
    "A": ("Bad beat", "Lost its last game by 11 or more, but still gained 426+ yards.", "own"),
    "B": ("Only the passing worked", "Gained 7.5+ yards per pass attempt in its last game, but 5.15 or fewer yards per play overall.", "own"),
    "C": ("Heavy running and passing", "Ran 34+ times in its last game, and passed at least as often as it ran.", "opp"),
    "D": ("Very high number of plays", "Threw 41+ passes and ran 34+ times in its last game.", "opp"),
}

_FIRE = r"(?:fires|fired|firing|matched|MATCHED|FIRES|also fires)"
_RULES = [
    # "Pattern C fired", "Pattern A 'bad beat' fires", "Pattern C (fade, ...) fires", "C FIRES"
    re.compile(r"(?:[Pp]attern )?\b([ABCD])\b(?: fade)?(?: ?\((?:[^()]|\([^()]*\))*\)| ?['\"][^'\"]*['\"])?(?: fade)?,? (?:also )?" + _FIRE + r"\b"),
    # "matched Pattern C", "matches pattern A", "fires Pattern C fade", "firing the 'bad beat' Pattern A"
    re.compile(r"(?:match(?:es|ed)|fires|fired|firing)(?: the)?(?: ['\"][^'\"]*['\"])? [Pp]attern ([ABCD])\b"),
    # "matched Pattern C (...) AND Pattern D"
    re.compile(r"[Mm]atched Pattern [ABCD] \([^()]*\) (?:AND|and) Pattern ([ABCD])\b"),
    # backfilled college notes: "— C fade (37 rush/37 pass) +2 Iowa State", "— B (YPA 8.00, YPP 5.02) +2 UCF"
    re.compile(r"(?:\u2014|;) ([ABCD])(?: fade)? \([^()]*\) \+2\b"),
]


def _text_order(text):
    """[(position, letter)] of every match, once per mention."""
    found = {}
    for rx in _RULES:
        for m in rx.finditer(text):
            found[m.start(1)] = m.group(1)
    return sorted(found.items())


def matched(g):
    text, fav = g.get("altTrendCheck") or "", g.get("altTrendFavors")
    teams = (g.get("away"), g.get("home"))
    if not text or fav not in teams:
        return []
    out = []
    for pos, letter in _text_order(text):
        # "+2 to X" right after the match names the side; without one it is the pick's.
        side = re.search(r"\+2(?: to)?(?: today's)?(?: opponent)? (" + "|".join(re.escape(t) for t in teams) + r")\b", text[pos:pos + 170])
        hit = {"p": letter, "for": side.group(1) if side else fav}
        if hit not in out:
            out.append(hit)
    net = sum(1 if h["for"] == fav else -1 for h in out)
    return out if net > 0 else []


def key(g):
    """The letters behind the pick itself ("C", "C+D"), or None."""
    return "+".join(sorted({h["p"] for h in matched(g) if h["for"] == g.get("altTrendFavors")})) or None
