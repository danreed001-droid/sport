"""The game's line right now (the user's ask, 2026-12-16: "the line for your pick
should be the latest"). A slate's spread and moneylines are written once by the
morning Routine and never move, so a pick made in the evening was locked at a
number the market had long left (12-16 Spurs @ Raptors: slate Toronto +1.5,
market Toronto -4.5).

`from_pickcenter` turns ESPN's pickcenter (DraftKings) into the slate's own
field names; `fetch` finds the game on ESPN's scoreboard and reads it, only while
the game hasn't started. line_moves.py saves the result on each game as
`liveLine` (hourly, NBA every 15 minutes); intake_picks.py reads it fresh when
you submit and falls back to the saved one, then the slate's.
"""
from datetime import datetime, timezone

GROUPS = {"ncaab": "&groups=50", "cfb": "&groups=80"}
FIELDS = ("awaySpread", "homeSpread", "awaySpreadOdds", "homeSpreadOdds",
          "awayMoneyline", "homeMoneyline", "drawMoneyline", "total", "overOdds", "underOdds")


def _num(v):
    if isinstance(v, str) and v.strip().upper() == "EVEN":
        return 100
    try:
        x = float(str(v).strip().lstrip("ou").replace("+", ""))
    except (TypeError, ValueError):
        return None
    return int(x) if x.is_integer() else x


def _ml(v):
    x = _num(v)
    return None if x is None or abs(x) >= 10000 else x     # ESPN's +/-10000 = no real price


def _close(o, key):
    c = (o or {}).get("close") or {}
    return c.get(key)


def from_pickcenter(pc):
    """{slate field: value} from one pickcenter entry; fields ESPN doesn't give are left out."""
    pc = pc or {}
    sp, ml, to = pc.get("pointSpread") or {}, pc.get("moneyline") or {}, pc.get("total") or {}
    out = {
        "awaySpread": _num(_close(sp.get("away"), "line")),
        "homeSpread": _num(_close(sp.get("home"), "line")),
        "awaySpreadOdds": _num(_close(sp.get("away"), "odds")),
        "homeSpreadOdds": _num(_close(sp.get("home"), "odds")),
        "awayMoneyline": _ml(_close(ml.get("away"), "odds")),
        "homeMoneyline": _ml(_close(ml.get("home"), "odds")),
        "drawMoneyline": _ml(_close(ml.get("draw"), "odds")),
        "total": _num(_close(to.get("over"), "line")),
        "overOdds": _num(_close(to.get("over"), "odds")),
        "underOdds": _num(_close(to.get("under"), "odds")),
    }
    # older pickcenter entries without the open/close blocks
    if out["homeSpread"] is None and _num(pc.get("spread")) is not None:
        out["homeSpread"] = _num(pc.get("spread"))
        out["awaySpread"] = -out["homeSpread"]
        out["homeSpreadOdds"] = _num((pc.get("homeTeamOdds") or {}).get("spreadOdds"))
        out["awaySpreadOdds"] = _num((pc.get("awayTeamOdds") or {}).get("spreadOdds"))
    if out["homeMoneyline"] is None:
        out["homeMoneyline"] = _ml((pc.get("homeTeamOdds") or {}).get("moneyLine"))
        out["awayMoneyline"] = _ml((pc.get("awayTeamOdds") or {}).get("moneyLine"))
    if out["total"] is None and _num(pc.get("overUnder")) is not None:
        out["total"], out["overOdds"], out["underOdds"] = _num(pc.get("overUnder")), _num(pc.get("overOdds")), _num(pc.get("underOdds"))
    return {k: v for k, v in out.items() if v is not None}


def fetch(session, sport, date_str, g):
    """(line with "at", or None) for a slate game that hasn't started yet."""
    from lib import props
    from score_slate import _same_team
    path = props.espn_path(sport)
    try:
        evs = session.get(f"https://site.api.espn.com/apis/site/v2/sports/{path}/scoreboard"
                          f"?dates={date_str.replace('-', '')}&limit=1000{GROUPS.get(sport, '')}", timeout=20).json().get("events", [])
    except Exception:  # noqa: BLE001
        return None
    for ev in evs:
        t = {c["homeAway"]: c["team"]["displayName"] for c in ev["competitions"][0]["competitors"]}
        if not (_same_team(t.get("away", ""), g.get("away", "")) and _same_team(t.get("home", ""), g.get("home", ""))):
            continue
        if ((ev.get("status") or {}).get("type") or {}).get("state") not in (None, "pre"):
            return None
        spath = path
        if sport == "soccer":
            lg = props.league_slug(session, "soccer", ev["id"])
            spath = f"soccer/{lg}" if lg else path
        try:
            d = session.get(f"https://site.api.espn.com/apis/site/v2/sports/{spath}/summary?event={ev['id']}", timeout=20).json()
        except Exception:  # noqa: BLE001
            return None
        line = from_pickcenter((d.get("pickcenter") or [{}])[0])
        if not line:
            return None
        return dict(line, at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    return None
