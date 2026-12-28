"""Which of the Blowout check's five warning signs fit, for the pick sheet.

The Blowout check (NFL and college football) looks at a team whose last game was a win by 17+.
Five signs say the win may not carry over; three or more give the next opponent +6. The slate docs
keep only the side it favors (`altBlowoutFavors`) and a free-text note (`altBlowoutCheck`).

data/blowout_signs.json holds the signs read by hand for every pick through 2026-12-27
({sport: {date: {team favored: [1, 2, 4]}}}); add a line there to correct or fill in a pick. A newer
note is read by `read_signs`, which gives an answer only when it adds up (as many signs as the note's own
"N of 5", and "favored by 3+" agreeing with the stored spread). Otherwise only the count is shown.
"""
import functools
import json
import os
import re

from . import store

SIGNS = {
    1: ("Padded win", "won the turnover battle by 2 or more, or was within 8 points at halftime before pulling away"),
    2: ("Bettors bought in", "is favored by 3 or more this time"),
    3: ("Opponent has a tough defense", "faces a top-10 team in takeaways, or a top-5 team in points allowed or pass defense"),
    4: ("Run-heavy win", "ran 33+ times in the big win"),
    5: ("Turnover-prone", "has had turnover trouble this season"),
}
_NUM = re.compile(r"(?:(?<=\()|(?<=\s)|^)([1-5]|i{1,3}|iv|v)\) ")
_ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4, "v": 5}
# A verdict of "not met" / "NOT hit" is read first and taken out, so its "met" doesn't count as a yes.
_NOT = re.compile(r"\b(?:NOT|not) (?:met|MET|hit|HIT)\b")
_NO = re.compile(r"\b(?:NO|No|FAIL(?:S|ED)?|fails?|FALSE|miss|not conclusively established|unconfirmed|inconclusive)\b")
_YES = re.compile(r"\b(?:MET|met|HITS?|hits?|YES|Yes|TRUE|holds|fires)\b")


@functools.lru_cache(maxsize=1)
def _by_hand():
    try:
        with open(os.path.join(store.REPO_ROOT, "data", "blowout_signs.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def count(g):
    """N in the note's own "N of 5" for the check that fired, or None."""
    if not g.get("altBlowoutFavors"):
        return None
    found = {int(n) for n in re.findall(r"\b([1-5]) ?(?:of|/) ?5\b", g.get("altBlowoutCheck") or "") if int(n) >= 3}
    return found.pop() if len(found) == 1 else None


def read_signs(g):
    text, n = g.get("altBlowoutCheck") or "", count(g)
    if not n:
        return None
    marks = [(m.start(), m.end(), _ROMAN.get(m.group(1)) or int(m.group(1))) for m in _NUM.finditer(text)]
    if [k for _, _, k in marks] != [1, 2, 3, 4, 5]:
        return None   # only a note that lists all five, once, in order
    ends = [m[0] for m in marks[1:]] + [len(text)]
    signs = []
    for (_, start, k), end in zip(marks, ends):
        part = re.split(r"\b[1-5] ?(?:of|/) ?5\b", text[start:end])[0]
        rest = _NOT.sub(" ", part)
        yes, no = bool(_YES.search(rest)), rest != part or bool(_NO.search(rest))
        if yes == no:
            return None
        if yes:
            signs.append(k)
    if len(signs) != n:
        return None
    line = g.get("homeSpread")
    if isinstance(line, (int, float)):
        faded = line if g.get("altBlowoutFavors") == g.get("away") else -line
        if (faded <= -3) != (2 in signs):
            return None
    return signs


def matched(sport, date_str, g):
    """{"n": 3, "s": [1, 2, 4]} for a Blowout check pick ("s" missing when it can't be read), or None."""
    fav = g.get("altBlowoutFavors")
    if not fav:
        return None
    signs = _by_hand().get(sport, {}).get(date_str, {}).get(fav) or read_signs(g)
    if signs:
        return {"n": len(signs), "s": signs}
    n = count(g)
    return {"n": n} if n else None
