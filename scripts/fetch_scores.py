#!/usr/bin/env python3
"""Fetch scores/status/moneylines from ESPN's public API for a given sport
and archive them in this repo (data/raw/master_<sport>_scores.csv,
data/raw/active_slate_<sport>.txt).

This is the direct replacement for the Google Drive feed: same idea (a
continuously-refreshed CSV of recent games), but written by this script
straight into the git repo instead of a Colab notebook writing to Drive.
"""
import csv
import os
import sys
import time
from datetime import timedelta

sys.path.insert(0, os.path.dirname(__file__))
from lib import espn, manual, sports, store  # noqa: E402
from lib.dates import ET, now_et  # noqa: E402
from datetime import date, datetime
import score_slate  # noqa: E402

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(REPO_ROOT, "data", "raw")

FIELDNAMES = [
    "Game_ID", "Date", "Status", "Away_Team", "Away_Score", "Away_Diff",
    "Home_Team", "Home_Score", "Home_Diff", "Away_ML", "Home_ML", "Start_ET",
]

# How many days back each run re-crawls. More than yesterday so a slate whose
# late games weren't final at the last run still gets its scores.
CRAWL_DAYS = 3
# Older slates still ungraded (e.g. scores that never arrived) are re-crawled
# too, as far back as this.
PENDING_LOOKBACK_DAYS = 45


# At most this many single-game lookups per sport per run (normally a
# handful at most; the cap only bounds a pathological day).
STALE_REFRESH_MAX = 40


def refresh_unfinished_slate_games(session, cfg, history, now):
    """Backup for the scoreboard. A game on an unscored past slate whose
    archived row isn't final (because the scoreboard stopped listing it, or
    listed it mid-game for the last time) is looked up on its own summary
    page and its row updated. Without this one frozen row holds its whole
    slate ungraded indefinitely (as happened to CFB on 2026-10-31). Returns
    the number of rows updated."""
    today = now.strftime("%Y-%m-%d")
    oldest = (now - timedelta(days=PENDING_LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    by_date = {}
    for row in history.values():
        by_date.setdefault(row.get("Date"), []).append(row)
    stale = []
    for d, doc in store.list_docs(cfg["collection"]):
        if doc.get("scored") or not (oldest <= d < today):
            continue
        age = (date.fromisoformat(today) - date.fromisoformat(d)).days
        m = score_slate.match_slate(doc.get("games", []), by_date.get(d, []), age)
        stale += [r for r in m["unresolved_rows"] if not str(r.get("Game_ID", "")).startswith("manual-")]
    updated = 0
    for row in stale[:STALE_REFRESH_MAX]:
        res = espn.fetch_event_result(session, cfg["espn_sport"], cfg["espn_league"], row["Game_ID"])
        time.sleep(0.1)
        if not res or res["status"] == row.get("Status"):
            continue
        print(f"[{cfg['label']}] {row['Date']} {row['Away_Team']} @ {row['Home_Team']}: "
              f"scoreboard had '{row.get('Status')}', game page says '{res['status']}'")
        row["Status"] = res["status"]
        for side, key in (("away", "Away_Score"), ("home", "Home_Score")):
            score = res[side][1]
            if score not in (None, ""):
                row[key] = score
        updated += 1
    if len(stale) > STALE_REFRESH_MAX:
        print(f"[{cfg['label']}] {len(stale) - STALE_REFRESH_MAX} more unfinished game(s) left for the next run.")
    return updated


def slate_games_off_the_board(session, cfg, date_str, events):
    """College only: ESPN's default scoreboard lists just its featured games
    (8 of 87 on 2026-12-22), so a slate game whose team fell out of the AP Top
    25 never gets a score (La Salle @ BYU). Returns the full division board's
    events for the unscored slate's games missing from `events`."""
    group = cfg.get("espn_group")
    if not group:
        return []
    day = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:]}"
    doc = next((doc for d, doc in store.list_docs(cfg["collection"]) if d == day), None)
    if not doc or doc.get("scored"):
        return []

    def pair(a, h):
        return frozenset((score_slate._norm_team(a), score_slate._norm_team(h)))

    def ev_pair(ev):
        comps = (ev.get("competitions") or [{}])[0].get("competitors", [])
        names = [c.get("team", {}).get("displayName") for c in comps]
        return pair(*names) if len(names) == 2 else None

    listed = {ev_pair(ev) for ev in events}
    wanted = {pair(g["away"], g["home"]) for g in doc.get("games", [])} - listed
    if not wanted:
        return []
    board = espn.fetch_scoreboard(session, cfg["espn_sport"], cfg["espn_league"], date_str, group=group)
    found = [ev for ev in board if ev_pair(ev) in wanted]
    if found:
        print(f"[{cfg['label']}] {day}: {len(found)} slate game(s) found on the full division scoreboard.")
    return found


def _pending_dates(cfg, now):
    """YYYYMMDD dates of past slates in this sport's collection that are
    still unscored, within PENDING_LOOKBACK_DAYS."""
    today = now.strftime("%Y-%m-%d")
    oldest = (now - timedelta(days=PENDING_LOOKBACK_DAYS)).strftime("%Y-%m-%d")
    return [d.replace("-", "") for d, doc in store.list_docs(cfg["collection"])
            if not doc.get("scored") and oldest <= d < today]


def _et_start(iso_utc):
    """ESPN event times are UTC; the ledger's dates and kickoff times are US
    Eastern, so a 10:10 PM ET game belongs to that day, not the next one."""
    try:
        dt = datetime.fromisoformat(iso_utc.replace("Z", "+00:00")).astimezone(ET)
    except (ValueError, AttributeError):
        return iso_utc[:10], ""
    return dt.strftime("%Y-%m-%d"), dt.strftime("%I:%M %p").lstrip("0")


def _csv_path(sport_key):
    return os.path.join(OUTPUT_DIR, f"master_{sport_key}_scores.csv")


def _slate_path(sport_key):
    return os.path.join(OUTPUT_DIR, f"active_slate_{sport_key}.txt")


def load_history(sport_key):
    history = {}
    path = _csv_path(sport_key)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row.get("Game_ID"):
                    history[row["Game_ID"]] = row
    return history


def _existing_ml(existing, key):
    val = existing.get(key)
    if val in (None, "", "-"):
        return None
    try:
        return int(float(val))
    except ValueError:
        return None


def save_history(sport_key, history):
    """Write the scores archive, newest first; returns the rows."""
    all_records = sorted(history.values(), key=lambda x: x.get("Date", ""), reverse=True)
    path = _csv_path(sport_key)
    with open(path + ".tmp", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        writer.writerows(all_records)
    os.replace(path + ".tmp", path)
    return all_records


def apply_manual_scores(sport_key, history):
    """Hand-entered final scores (data/manual/<sport>/, see lib/manual.py)
    win over ESPN's: they overwrite the matching archive row, or add one when
    ESPN never listed the game. Re-applied every run, so a later ESPN crawl
    can't undo them."""
    n = 0
    for date_str in manual.dates(sport_key):
        for e in manual.load(sport_key, date_str).values():
            if not manual.has_final(e):
                continue
            row = next((r for r in history.values() if r.get("Date") == date_str
                        and r.get("Away_Team") == e["away"] and r.get("Home_Team") == e["home"]), None)
            if row is None:
                gid = "manual-" + "-".join("".join(c for c in s.lower() if c.isalnum()) for s in (date_str, e["away"], e["home"]))
                row = history[gid] = {"Game_ID": gid, "Date": date_str, "Away_Team": e["away"], "Home_Team": e["home"],
                                      "Away_Diff": "-", "Home_Diff": "-", "Away_ML": "-", "Home_ML": "-", "Start_ET": e.get("time", "")}
            row["Away_Score"], row["Home_Score"] = e["awayScore"], e["homeScore"]
            row["Status"] = "FT-Pens (manual)" if e.get("decidedAfter90") else ("Final/OT (manual)" if e.get("ot") else "Final (manual)")
            if "awayMoneyline" in e:
                row["Away_ML"] = e["awayMoneyline"]
            if "homeMoneyline" in e:
                row["Home_ML"] = e["homeMoneyline"]
            n += 1
    if n:
        print(f"[{sports.get(sport_key)['label']}] {n} hand-entered final score(s) applied.")


def main(sport_key):
    cfg = sports.get(sport_key)
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    session = espn.make_session()
    history = load_history(sport_key)
    print(f"[{cfg['label']}] loaded {len(history)} historical games from repo archive.")

    try:
        differentials = espn.fetch_standings(session, cfg["espn_sport"], cfg["espn_league"])
    except Exception as exc:  # e.g. soccer's combined "all" feed has no standings
        print(f"[{cfg['label']}] no standings ({exc}); point differentials left blank.")
        differentials = {}

    now = now_et()
    dates_to_crawl = [(now - timedelta(days=n)).strftime("%Y%m%d") for n in range(CRAWL_DAYS, -1, -1)]
    dates_to_crawl = sorted(set(dates_to_crawl) | set(_pending_dates(cfg, now)))

    for date_str in dates_to_crawl:
        try:
            events = espn.fetch_scoreboard(session, cfg["espn_sport"], cfg["espn_league"], date_str)
        except Exception as exc:
            print(f"[{cfg['label']}] scoreboard fetch failed for {date_str}: {exc}")
            continue
        try:
            events += slate_games_off_the_board(session, cfg, date_str, events)
        except Exception as exc:  # noqa: BLE001 -- a backup must never cost the run its scoreboard data
            print(f"[{cfg['label']}] full division scoreboard skipped for {date_str}: {exc}")

        for ev in events:
            try:
                game_id = str(ev.get("id"))
                existing = history.get(game_id, {})
                game_date, start_et = _et_start(ev.get("date", ""))
                status_type = ev.get("status", {}).get("type", {})
                detail = status_type.get("shortDetail") or status_type.get("description", "Scheduled")
                is_completed = bool(status_type.get("completed"))

                comp = ev.get("competitions", [{}])[0]
                competitors = comp.get("competitors", [])

                away_ml, home_ml = espn.fetch_event_odds_from_scoreboard(comp)
                if away_ml is None:
                    away_ml = _existing_ml(existing, "Away_ML")
                if home_ml is None:
                    home_ml = _existing_ml(existing, "Home_ML")

                if (cfg.get("summary_odds", True) and (away_ml is None or home_ml is None)
                        and (is_completed or "final" in str(detail).lower())):
                    s_aml, s_hml = espn.fetch_summary_odds(session, cfg["espn_sport"], cfg["espn_league"], game_id)
                    away_ml = away_ml if away_ml is not None else s_aml
                    home_ml = home_ml if home_ml is not None else s_hml
                    time.sleep(0.1)

                home_team = away_team = None
                home_score = away_score = None
                for c in competitors:
                    name = c.get("team", {}).get("displayName", "Unknown")
                    score = c.get("score")
                    if c.get("homeAway") == "home":
                        home_team, home_score = name, score
                    else:
                        away_team, away_score = name, score

                away_diff = espn.pd_per_game(differentials.get(away_team))
                home_diff = espn.pd_per_game(differentials.get(home_team))

                history[game_id] = {
                    "Game_ID": game_id,
                    "Date": game_date,
                    "Status": detail,
                    "Away_Team": away_team,
                    "Away_Score": away_score if away_score not in (None, "") else "-",
                    "Away_Diff": away_diff if away_diff is not None else existing.get("Away_Diff", "-"),
                    "Home_Team": home_team,
                    "Home_Score": home_score if home_score not in (None, "") else "-",
                    "Home_Diff": home_diff if home_diff is not None else existing.get("Home_Diff", "-"),
                    "Away_ML": away_ml if away_ml is not None else "-",
                    "Home_ML": home_ml if home_ml is not None else "-",
                    "Start_ET": start_et,
                }
            except Exception as exc:
                print(f"[{cfg['label']}] skipping event due to error: {exc}")
                continue

    try:
        refresh_unfinished_slate_games(session, cfg, history, now)
    except Exception as exc:  # noqa: BLE001 -- a backup must never cost the run its scoreboard data
        print(f"[{cfg['label']}] single-game refresh skipped: {exc}")

    apply_manual_scores(sport_key, history)
    all_records = save_history(sport_key, history)

    yesterday_str = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    today_str = now.strftime("%Y-%m-%d")
    recent = [r for r in all_records if r.get("Date") in (yesterday_str, today_str)]

    with open(_slate_path(sport_key), "w", encoding="utf-8") as f:
        f.write(f"{cfg['label']} Slate (Yesterday & Today) as of {now.strftime('%Y-%m-%d %H:%M:%S %Z')}\n")
        current_date = ""
        for g in recent:
            if g["Date"] != current_date:
                current_date = g["Date"]
                f.write(f"\n==== DATE: {current_date} ====\n")
            f.write(f"{g['Away_Team']} (Diff: {g['Away_Diff']}) at {g['Home_Team']} (Diff: {g['Home_Diff']}) | {g['Status']}\n")
            f.write(f"Score: {g['Away_Team']} {g['Away_Score']} - {g['Home_Team']} {g['Home_Score']}\n")
            f.write(f"ML: Away {g['Away_ML']} / Home {g['Home_ML']}\n")
            f.write("-" * 35 + "\n")

    print(f"[{cfg['label']}] archive updated: {len(all_records)} total games tracked.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "nfl")
