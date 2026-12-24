"""ESPN public API helpers (schedule, scores, standings, odds), parameterized
by sport/league slug so the same functions serve NFL, CFB, and future sports.

Uses curl_cffi with a browser TLS fingerprint because ESPN's site API blocks
plain requests/urllib3 clients without one. This is the "own script" that
fetches scores directly instead of relying on the Google Drive feed.
"""
import time

from curl_cffi import requests as curl_requests

RETRY_STATUSES = {429, 500, 502, 503, 504}


class RetrySession:
    """A curl_cffi session whose get() retries timeouts, connection errors and
    429/5xx responses (3 tries, 2s then 6s apart), so one ESPN hiccup doesn't
    cost a run its picks or grades. Anything else passes straight through."""

    def __init__(self, session, tries=3, waits=(2, 6)):
        self._s, self.tries, self.waits = session, tries, waits

    def get(self, url, **kw):
        for attempt in range(self.tries):
            last = attempt == self.tries - 1
            try:
                r = self._s.get(url, **kw)
            except Exception:
                if last:
                    raise
            else:
                if r.status_code not in RETRY_STATUSES or last:
                    return r
            time.sleep(self.waits[min(attempt, len(self.waits) - 1)])

    def __getattr__(self, name):
        return getattr(self._s, name)


def make_session():
    s = curl_requests.Session(impersonate="chrome120")
    s.headers.update({
        "Accept": "application/json",
        "Accept-Language": "en-US,en;q=0.9",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        ),
    })
    return RetrySession(s)


def fmt_ml(val):
    if val is None or val == "-":
        return None
    try:
        return int(float(val))
    except (TypeError, ValueError):
        return None


def fmt_num(val):
    if val is None or val == "-":
        return None
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


# Each scoreboard is read at more than one page size and the results merged.
# ESPN's page-size handling is inconsistent: on 2026-10-31 college football
# returned only its 25 featured games for limit=1000 but all 47 for limit=500,
# while the combined soccer feed needs more than 300 to get every match. One
# extra request per date is cheap insurance against either cap.
SCOREBOARD_LIMITS = (1000, 500)


def fetch_scoreboard(session, espn_sport, espn_league, yyyymmdd, group=None):
    """Every event on a date's scoreboard, merged across SCOREBOARD_LIMITS
    (deduplicated by event id). `group` asks for a whole college division
    (50 = Division I basketball, 80 = FBS) instead of the featured games. Raises only if every request failed."""
    events, errors = {}, []
    for limit in SCOREBOARD_LIMITS:
        url = (f"https://site.api.espn.com/apis/site/v2/sports/{espn_sport}/{espn_league}"
               f"/scoreboard?dates={yyyymmdd}&limit={limit}" + (f"&groups={group}" if group else ""))
        try:
            r = session.get(url, timeout=15)
            r.raise_for_status()
            for ev in r.json().get("events", []):
                events.setdefault(str(ev.get("id")), ev)
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)
    if errors and len(errors) == len(SCOREBOARD_LIMITS):
        raise errors[0]
    return list(events.values())


def fetch_event_result(session, espn_sport, espn_league, event_id):
    """One game's current status and score from its summary page: the backup
    for a game the scoreboard stopped listing (so its archived row would
    otherwise stay frozen mid-game forever). Returns {"status", "completed",
    "away": (name, score), "home": (name, score)} or None."""
    url = f"https://site.api.espn.com/apis/site/v2/sports/{espn_sport}/{espn_league}/summary?event={event_id}"
    try:
        r = session.get(url, timeout=12)
        if r.status_code != 200:
            return None
        comp = (r.json().get("header", {}).get("competitions") or [{}])[0]
        st = comp.get("status", {}).get("type", {})
        out = {"status": st.get("shortDetail") or st.get("description"), "completed": bool(st.get("completed"))}
        for c in comp.get("competitors", []):
            side = "home" if c.get("homeAway") == "home" else "away"
            out[side] = (c.get("team", {}).get("displayName"), c.get("score"))
        if not out["status"] or "home" not in out or "away" not in out:
            return None
        return out
    except Exception:  # noqa: BLE001
        return None


def fetch_standings(session, espn_sport, espn_league):
    """Return {team displayName: {diff, games, wins, losses, ties}} using
    season-to-date point differential from ESPN standings. Falls back to
    pointsFor - pointsAgainst when a direct differential stat isn't present
    (seen on some non-NFL standings payloads)."""
    url = f"https://site.api.espn.com/apis/v2/sports/{espn_sport}/{espn_league}/standings"
    r = session.get(url, timeout=15)
    r.raise_for_status()
    data = r.json()
    out = {}

    def walk(node):
        if isinstance(node, dict):
            if "team" in node and "stats" in node:
                team = node["team"].get("displayName", "Unknown")
                stat_map = {s.get("name"): s for s in node["stats"] if isinstance(s, dict)}
                diff = stat_map.get("pointDifferential") or stat_map.get("differential")
                diff_val = fmt_num(diff.get("value")) if diff else None
                if diff_val is None:
                    pf = stat_map.get("pointsFor")
                    pa = stat_map.get("pointsAgainst")
                    if pf and pa:
                        pf_val, pa_val = fmt_num(pf.get("value")), fmt_num(pa.get("value"))
                        if pf_val is not None and pa_val is not None:
                            diff_val = pf_val - pa_val
                games = stat_map.get("gamesPlayed")
                wins = stat_map.get("wins")
                losses = stat_map.get("losses")
                ties = stat_map.get("ties")
                out[team] = {
                    "diff": diff_val,
                    "games": fmt_num(games.get("value")) if games else None,
                    "wins": fmt_num(wins.get("value")) if wins else None,
                    "losses": fmt_num(losses.get("value")) if losses else None,
                    "ties": fmt_num(ties.get("value")) if ties else None,
                }
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(data)
    return out


def pd_per_game(standings_entry):
    if not standings_entry:
        return None
    diff = standings_entry.get("diff")
    games = standings_entry.get("games")
    if diff is None or not games:
        return None
    return round(diff / games, 2)


def fetch_event_odds_from_scoreboard(comp):
    """Pull moneylines straight off a scoreboard competition block. The
    "details" string (e.g. "BUF -3.5") is a favorite-plus-price summary, not
    a real two-sided spread, so it is intentionally NOT parsed here —
    signed spreads always come from the Claude research step instead."""
    odds_list = comp.get("odds", [])
    home_ml = away_ml = None
    if odds_list and isinstance(odds_list[0], dict):  # soccer feeds can send [None]
        odds_data = odds_list[0]
        home_ml = fmt_ml((odds_data.get("homeTeamOdds") or {}).get("moneyLine"))
        away_ml = fmt_ml((odds_data.get("awayTeamOdds") or {}).get("moneyLine"))
    return away_ml, home_ml


def fetch_summary_odds(session, espn_sport, espn_league, event_id):
    """Fallback moneyline lookup via the game summary/pickcenter payload,
    used only for backfilling completed games that lacked scoreboard odds."""
    url = f"https://site.api.espn.com/apis/site/v2/sports/{espn_sport}/{espn_league}/summary?event={event_id}"
    try:
        r = session.get(url, timeout=12)
        if r.status_code != 200:
            return None, None
        data = r.json()
        odds_pool = data.get("pickcenter", []) or data.get("odds", [])
        if not odds_pool and "competitions" in data:
            odds_pool = data["competitions"][0].get("odds", [])
        for o in odds_pool:
            if not isinstance(o, dict):
                continue
            home_ml = fmt_ml((o.get("homeTeamOdds") or {}).get("moneyLine") or (o.get("homeTeamOdds") or {}).get("value"))
            away_ml = fmt_ml((o.get("awayTeamOdds") or {}).get("moneyLine") or (o.get("awayTeamOdds") or {}).get("value"))
            if home_ml or away_ml:
                return away_ml, home_ml
    except Exception:
        pass
    return None, None


def pickcenter_lines(session, espn_sport, espn_league, event_id, with_open=False):
    """Current lines from a game's summary (ESPN's pickcenter): {homeSpread,
    awaySpread, homeSpreadOdds, awaySpreadOdds, homeMoneyline, awayMoneyline,
    total}, only the ones posted; {} when there are none yet. with_open adds
    totalOpen, the total as it opened (pickcenter's total.over.open line)."""
    try:
        d = session.get(f"https://site.api.espn.com/apis/site/v2/sports/{espn_sport}/{espn_league}/summary?event={event_id}",
                        timeout=20).json()
    except Exception:
        return {}
    pc = (d.get("pickcenter") or [{}])[0]
    if not isinstance(pc, dict):
        return {}
    home, away = pc.get("homeTeamOdds") or {}, pc.get("awayTeamOdds") or {}
    close = ((pc.get("pointSpread") or {}).get("home") or {}).get("close") or {}
    spread = fmt_num(str(close.get("line", "")).replace("+", "") or None) if close.get("line") is not None else fmt_num(pc.get("spread"))
    out = {}
    if spread is not None:
        out.update(homeSpread=spread, awaySpread=-spread)
    for key, side, field in (("homeSpreadOdds", home, "spreadOdds"), ("awaySpreadOdds", away, "spreadOdds"),
                             ("homeMoneyline", home, "moneyLine"), ("awayMoneyline", away, "moneyLine")):
        v = fmt_ml(side.get(field))
        if v is not None:
            out[key] = v
    if fmt_num(pc.get("overUnder")) is not None:
        out["total"] = fmt_num(pc.get("overUnder"))
    if with_open:
        line = (((pc.get("total") or {}).get("over") or {}).get("open") or {}).get("line")
        t = fmt_num(str(line).lstrip("ou")) if line is not None else None
        if t is not None:
            out["totalOpen"] = t
    return out

