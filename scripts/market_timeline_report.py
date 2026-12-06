"""Monthly report on the market timeline (data/raw/market/timeline/, saved by
archive_market_timeline.py from 2026-12-06): does anything in how the betting
market moves before a game -- early or late moves, steam, money vs bets,
reverse line movement, or the best book's number -- beat the spread?

Each test bets one side at a line it could actually have been bet at (the line
showing when the signal appears, or the close), grades it on the final score
from data/raw/schedule/<sport>.json (ESPN), and counts $100 at -110. Lines from
a book more than 3 points (spread) / 6 points (total) off the consensus are
treated as junk and ignored (the feed mixes in alternate lines).

usage: market_timeline_report.py [--month YYYY-MM] [--out PATH]
  --month  the month in the report's "this month" columns (default: last month)
  --out    write the Markdown there too (e.g. data/reports/market/<month>.md)
The "all saved" columns always cover every saved game."""
import argparse
import glob
import json
import math
import os
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import store  # noqa: E402

TL = os.path.join(store.REPO_ROOT, "data", "raw", "market", "timeline")
SPORTS = ("nba", "ncaab", "nfl", "cfb")
NAMES = {"nba": "NBA", "ncaab": "NCAAB", "nfl": "NFL", "cfb": "CFB"}
CONS, OPEN = "15", "30"
MOVE = 1.0          # a spread move of a point or more
TMOVE = 1.5         # a total move
EARLY_H = 6         # "early" = the open to 6 hours before the start


def T(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def norm(s):
    return " ".join((s or "").lower().replace(".", "").replace("&", "and").replace("'", "").split())


def finals(sport):
    """{(ET date, away, home): (away score, home score)} from ESPN's schedule archive."""
    path = os.path.join(store.REPO_ROOT, "data", "raw", "schedule", f"{sport}.json")
    if not os.path.exists(path):
        return {}
    out = {}
    for d, rows in (json.load(open(path)).get("dates") or {}).items():
        for r in (rows.values() if isinstance(rows, dict) else rows):
            if r[5] is not None and r[6] is not None:
                out[(d, norm(r[0]), norm(r[1]))] = (r[5], r[6])
    return out


def find_final(F, d, away, home):
    a, h = norm(away), norm(home)
    for dd in (d, (date.fromisoformat(d) - timedelta(1)).isoformat(), (date.fromisoformat(d) + timedelta(1)).isoformat()):
        if (dd, a, h) in F:
            return F[(dd, a, h)]
        for (fd, fa, fh), v in F.items():   # "Duke" vs "Duke Blue Devils" and the like
            if fd == dd and (fa.startswith(a) or a.startswith(fa)) and (fh.startswith(h) or h.startswith(fh)):
                return v
    return None


def states(snaps, start):
    """[(time, folded market)] for every snapshot before the start."""
    out, cur = [], {}
    for t in sorted(snaps):
        if start and T(t) >= start:
            break
        cur = {**cur, **snaps[t]}
        out.append((T(t), dict(cur)))
    return out


def books(st, kind, cons, limit):
    """Each book's line of a kind ('sp'/'to') that's within `limit` of the consensus."""
    out = {}
    for k, v in st.items():
        b = k.split(".", 1)[1] if k.startswith(kind + ".") else None
        if b in (None, CONS, OPEN) or not v or v[0] is None or cons is None:
            continue
        if abs(v[0] - cons) <= limit:
            out[b] = v
    return out


class Tally:
    def __init__(self):
        self.r = defaultdict(lambda: {"all": [], "month": []})

    def add(self, key, won, in_month, clv=None):
        if won is None:
            return
        for k in ("all", "month") if in_month else ("all",):
            self.r[key][k].append((won, clv))


def wl(xs):
    w = sum(1 for x in xs if x[0]); n = len(xs)
    if not n:
        return "-", ""
    pct = 100 * w / n
    p = math.erfc(abs(w - n / 2) / math.sqrt(n / 4) / math.sqrt(2))
    money = w * 90.91 - (n - w) * 100
    return f"{w}-{n - w} ({pct:.1f}%)", f"{money:+,.0f} p={p:.2f}"


def cover(margin_home, home_line, side):
    """True/False/None (push) for a side at a home spread."""
    c = (margin_home + home_line) * (1 if side == "home" else -1)
    return None if c == 0 else c > 0


def over(total_pts, line, side):
    c = (total_pts - line) * (1 if side == "over" else -1)
    return None if c == 0 else c > 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--month")
    ap.add_argument("--out")
    a = ap.parse_args()
    if not a.month:
        first = date.today().replace(day=1)
        a.month = (first - timedelta(1)).strftime("%Y-%m")
    tally = {sp: Tally() for sp in SPORTS}
    counts = defaultdict(lambda: [0, 0, 0])   # sport -> [games saved, graded, graded this month]
    for sp in SPORTS:
        F = finals(sp)
        for path in sorted(glob.glob(os.path.join(TL, sp, "*.json"))):
            doc = json.load(open(path)); d = doc["date"]; in_month = d.startswith(a.month)
            for key, g in doc.get("games", {}).items():
                away, home = key.split("|", 1)
                counts[sp][0] += 1
                fin = find_final(F, d, away, home)
                start = T(g["start"]) if g.get("start") else None
                S = states(g.get("snaps") or {}, start)
                if not fin or not S or start is None:
                    continue
                counts[sp][1] += 1; counts[sp][2] += in_month
                m = fin[1] - fin[0]; pts = fin[0] + fin[1]
                close = S[-1][1]; cons_c = (close.get(f"sp.{CONS}") or [None])[0]
                tl = tally[sp]
                if cons_c is None:
                    continue
                opn = (close.get(f"sp.{OPEN}") or S[0][1].get(f"sp.{CONS}") or [None])[0]
                early = [s for t, s in S if (start - t).total_seconds() >= EARLY_H * 3600]
                e_line = (early[-1].get(f"sp.{CONS}") or [None])[0] if early else None
                # 1. early move: open -> 6h before; follow / fade at the line then
                if opn is not None and e_line is not None and abs(e_line - opn) >= MOVE:
                    side = "home" if e_line < opn else "away"; other = "away" if side == "home" else "home"
                    sg = 1 if side == "home" else -1
                    tl.add("Spread: early move (open -> 6h before), follow it", cover(m, e_line, side), in_month, (e_line - cons_c) * sg)
                    tl.add("Spread: early move, fade it", cover(m, e_line, other), in_month, (e_line - cons_c) * -sg)
                # 2. late move: 6h before -> close; the side it went to, at the close
                if e_line is not None and abs(cons_c - e_line) >= MOVE:
                    side = "home" if cons_c < e_line else "away"; other = "away" if side == "home" else "home"
                    tl.add("Spread: late move (6h before -> close), follow at the close", cover(m, cons_c, side), in_month)
                    tl.add("Spread: late move, fade at the close", cover(m, cons_c, other), in_month)
                # 3. steam: a point or more between two looks within an hour; follow at the new line
                for (t0, s0), (t1, s1) in zip(S, S[1:]):
                    l0, l1 = (s0.get(f"sp.{CONS}") or [None])[0], (s1.get(f"sp.{CONS}") or [None])[0]
                    if l0 is not None and l1 is not None and (t1 - t0).total_seconds() <= 3600 and abs(l1 - l0) >= MOVE:
                        side = "home" if l1 < l0 else "away"
                        tl.add("Spread: steam (1+ pt within an hour), follow at the new line", cover(m, l1, side), in_month,
                               (l1 - cons_c) * (1 if side == "home" else -1))
                        break
                # 4. public splits at the close
                pub = close.get("pub.sp")
                if pub and pub[0] is not None and pub[1] is not None:
                    gap = pub[1] - pub[0]   # money% - bets% on home
                    if abs(gap) >= 10:
                        tl.add("Spread: money% 10+ above bets% on a side, follow the money", cover(m, cons_c, "home" if gap > 0 else "away"), in_month)
                    if pub[0] >= 70 or pub[0] <= 30:
                        tl.add("Spread: 70%+ of bets on a side, fade the public", cover(m, cons_c, "away" if pub[0] >= 70 else "home"), in_month)
                    if opn is not None:
                        pub_side = "home" if pub[0] >= 60 else ("away" if pub[0] <= 40 else None)
                        moved_to = "home" if cons_c < opn - 0.5 else ("away" if cons_c > opn + 0.5 else None)
                        if pub_side and moved_to and moved_to != pub_side:
                            tl.add("Spread: reverse line move (60%+ bets one way, line the other), back the line", cover(m, cons_c, moved_to), in_month)
                # 5. best book at the close vs the consensus
                bk = books(close, "sp", cons_c, 3)
                if bk:
                    best_h = max(v[0] for v in bk.values()); best_a = min(v[0] for v in bk.values())
                    for side, best in (("home", best_h), ("away", best_a)):
                        extra = (best - cons_c) if side == "home" else (cons_c - best)
                        if extra >= 0.5:
                            tl.add("Line shopping: a book 0.5+ better than consensus, at its number", cover(m, best, side), in_month)
                            tl.add("   same bets at the consensus number", cover(m, cons_c, side), in_month)
                # 6. totals: early move and the public's over
                tc = (close.get(f"to.{CONS}") or [None])[0]
                if tc is not None:
                    to_open = (close.get(f"to.{OPEN}") or S[0][1].get(f"to.{CONS}") or [None])[0]
                    te = (early[-1].get(f"to.{CONS}") or [None])[0] if early else None
                    if to_open is not None and te is not None and abs(te - to_open) >= TMOVE:
                        side = "over" if te > to_open else "under"
                        tl.add("Total: early move (open -> 6h before), follow it", over(pts, te, side), in_month)
                    if te is not None and abs(tc - te) >= TMOVE:
                        tl.add("Total: late move, follow at the close", over(pts, tc, "over" if tc > te else "under"), in_month)
                    pt = close.get("pub.to")
                    if pt and pt[0] is not None and pt[0] >= 70:
                        tl.add("Total: 70%+ of bets on the over, take the under", over(pts, tc, "under"), in_month)
                    if pt and pt[0] is not None and pt[1] is not None and abs(pt[1] - pt[0]) >= 10:
                        tl.add("Total: money% 10+ above bets%, follow the money", over(pts, tc, "over" if pt[1] > pt[0] else "under"), in_month)
                    tb = books(close, "to", tc, 6)
                    if tb:
                        hi = max(v[0] for v in tb.values()); lo = min(v[0] for v in tb.values())
                        if tc - lo >= 1:
                            tl.add("Line shopping (totals): an over 1+ lower than consensus", over(pts, lo, "over"), in_month)
                        if hi - tc >= 1:
                            tl.add("Line shopping (totals): an under 1+ higher than consensus", over(pts, hi, "under"), in_month)
    lines = [f"# Market timeline report -- {a.month}", "",
             f"Built {date.today().isoformat()} by `scripts/market_timeline_report.py` from "
             "`data/raw/market/timeline/` (saved from 2026-12-06). Each row bets the side at a line that could "
             "have been bet then, graded on the final score, $100 at -110. A row needs a few hundred bets before "
             "its % means much; 52.4% is break-even.", "",
             "| Sport | Games saved | Graded | Graded this month |", "|---|---|---|---|"]
    for sp in SPORTS:
        c = counts[sp]
        lines.append(f"| {NAMES[sp]} | {c[0]} | {c[1]} | {c[2]} |")
    # every sport together, then each sport
    keys = []
    for sp in SPORTS:
        for k in tally[sp].r:
            if k not in keys:
                keys.append(k)
    for title, sps in [("All four sports", SPORTS)] + [(NAMES[s], (s,)) for s in SPORTS]:
        rows = []
        for k in keys:
            al = [x for s in sps for x in tally[s].r.get(k, {}).get("all", [])]
            mo = [x for s in sps for x in tally[s].r.get(k, {}).get("month", [])]
            if not al:
                continue
            r1, m1 = wl(al); r2, m2 = wl(mo)
            rows.append(f"| {k} | {r1} | {m1} | {r2} | {m2} |")
        if rows:
            lines += ["", f"## {title}", "", "| Test | All saved | $ / p | This month | $ / p |", "|---|---|---|---|---|"] + rows
    text = "\n".join(lines) + "\n"
    print(text)
    if a.out:
        os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
        with open(a.out, "w", encoding="utf-8") as f:
            f.write(text)


if __name__ == "__main__":
    main()
