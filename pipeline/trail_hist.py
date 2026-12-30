"""Lab (project file 94). The exchange rule on the saved price files, games before the trail began. READ ONLY, prints totals only.
Usage: python3 trail_hist.py <repo root>"""
import sys, os, re, glob, math, subprocess
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import norm
ROOT = sys.argv[1]; D = os.environ.get("FL_DATA", "/home/claude/props/data/"); rng = np.random.default_rng(94)
SOFT = ("hardrockbet", "draftkings", "fanduel", "betmgm", "betrivers", "fanatics"); TOP = "2026-12-02"
dec = lambda a: 1 + (a / 100 if a > 0 else 100 / -a); num = lambda s: pd.to_numeric(s, errors="coerce")


def read(p):
    r = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-pass", "env:RELAY_PASS", "-in", p], capture_output=True, check=True); G = {}
    for x in r.stdout.decode("utf8").split("\n"):
        c = x.split("|")
        if x.startswith("#") or len(c) != 6 or c[0] == "bookmaker_key" or not c[4] or not c[5] or not c[3]: continue
        G.setdefault((norm(c[2]), c[1]), {})[c[0]] = (float(c[3]), int(float(c[4])), int(float(c[5])))
    return G


def fair(q, hi, lo=.985):
    a, b = 1 / dec(q[1]), 1 / dec(q[2]); return a / (a + b) if lo <= a + b <= hi else None


def results():
    R = {}
    for y in (2026, 2027):
        b = pd.read_parquet(D + f"nba_pb_{y}.parquet"); b = b[num(b.minutes).fillna(0) > 0]
        for r in b.itertuples(): R[("NBA", str(r.game_date)[:10], norm(r.athlete_display_name))] = (r.game_id, dict(player_points=float(r.points), player_rebounds=float(r.rebounds), player_assists=float(r.assists), player_threes=float(r.three_point_field_goals_made)))
    g = pd.read_csv(D + "nfl_games.csv")
    for y in (2025, 2026):
        wk = {}
        for r in g[(g.season == y) & g.home_score.notna()].itertuples(): wk[(r.week, r.home_team)] = wk[(r.week, r.away_team)] = (r.gameday, r.game_id)
        n = pd.read_csv(D + f"nfl_pw_{y}.csv", low_memory=False); tc = "team" if "team" in n else "recent_team"
        for r in n.itertuples():
            d = wk.get((r.week, getattr(r, tc)))
            if d: R[("NFL", d[0], norm(r.player_display_name))] = (d[1], dict(player_pass_yds=r.passing_yards, player_rush_yds=r.rushing_yards, player_receptions=r.receptions, player_reception_yds=r.receiving_yards))
    return R


def sides(lg, day, G, C, R):
    out = []
    for (nm, mk), B in G.items():
        X = {}
        for e in ("novig", "prophetx"):
            q = B.get(e); f = fair(q, 1.05) if q else None
            if f is not None: X.setdefault(q[0], []).append(f)
        best = None
        for b in SOFT:
            q = B.get(b)
            if not q or q[0] not in X or fair(q, 1.12) is None: continue
            f = sum(X[q[0]]) / len(X[q[0]])
            for s, p in ((0, f), (1, 1 - f)):
                px = q[1 + s]; v = p * dec(px) - 1
                if -160 <= px <= 150 and 0 <= v <= .15 and (best is None or v > best["v"]): best = dict(s=s, p=p, px=px, v=v, book=b, l=q[0])
        if best is None: continue
        L0 = best["l"]
        r = R.get((lg, day, nm)); y = r[1].get(mk) if r else None; w = None if y is None or y != y or y == L0 else float((y > L0) == (best["s"] == 0))
        z = C.get((nm, mk), {}); c = mv = None
        for who, hi in (("pinnacle", 1.10), ("novig", 1.05)):
            q = z.get(who); o = B.get(who)
            if q and o and q[0] == L0 == o[0] and fair(q, hi) and fair(o, hi):
                a, b0 = fair(q, hi), fair(o, hi); c = a if best["s"] == 0 else 1 - a; mv = (a - b0) * (1 if best["s"] == 0 else -1); break
        lm = [q[0] for k, q in z.items() if k in SOFT]; lm = (np.median(lm) - L0) * (1 if best["s"] == 0 else -1) if lm else None
        out.append(dict(best, lg=lg, day=day, mk=mk, nm=nm, gid=r[0] if r else None, w=w, be=1 / dec(best["px"]), pl=None if w is None else dec(best["px"]) - 1 if w else -1.0, clv=None if c is None else c * dec(best["px"]) - 1, mv=mv, lm=lm))
    return out


def tv(q, c):
    q = q[q[c].notna()]
    if len(q) < 10: return "-"
    g = q.groupby("day")[c].agg(["sum", "count"]); m = q[c].astype(float).mean(); se = math.sqrt(((g["sum"].astype(float) - m * g["count"]) ** 2).sum()) / len(q); return f"{m:+.2%} (t {m / se:+.1f}, {len(q)})"


def line(F, lab):
    q = F[F.pl.notna()]
    if len(q) < 10: return f"| {lab} | {len(F)} | {len(q)} | too few | | | | | | |"
    q = q.assign(pl=q.pl.astype(float)); g = q.groupby("gid").pl.agg(["sum", "count"]).values; ix = rng.integers(0, len(g), (4000, len(g))); b = g[ix, 0].sum(1) / g[ix, 1].sum(1); w = int(q.w.sum()); v = F[F.lm.notna()]
    return f"| {lab} | {len(F)} | {len(q)} | {w}-{len(q) - w} | {q.pl.mean():+.1%} | {np.mean(b > 0):.0%} | {q.p.mean():.1%} / {q.be.mean():.1%} / {q.w.mean():.1%} | {tv(F, 'clv')} | {tv(F, 'mv')} | {int((v.lm > 0).sum())} to {int((v.lm < 0).sum())} |"


def main():
    R = results(); A = {}; have = {}
    for p in sorted(glob.glob(ROOT + "/data/history/*.enc")):
        m = re.match(r"(NBA|NFL)_(\d{4}-\d\d-\d\d)(_am|_e72|_e24)?\.txt\.enc$", os.path.basename(p))
        if m and m[2] < TOP: have[(m[1], m[2], m[3] or "")] = read(p)
    n = {}
    for (lg, d, k), G in have.items():
        s = (lg, "this" if d >= "2026-08-01" else "last", k); a = n.setdefault(s, [0, 0, 0]); a[0] += 1; a[1] += len(G); a[2] += sum("novig" in B or "prophetx" in B for B in G.values())
        A.setdefault((lg, k), []).extend(sides(lg, d, G, have.get((lg, d, ""), {}) if k else {}, R))
    print("# The exchange rule on the saved price files, games before Dec 2, 2026\n\n| League, season, snapshot | Days | Props | With an exchange |\n|---|---|---|---|")
    for s, a in sorted(n.items()): print(f"| {s[0]} {s[1]} {s[2] or 'close'} | {a[0]} | {a[1]} | {a[2]} |")
    for (lg, k), r in sorted(A.items()):
        F = pd.DataFrame(r); print(f"\n## {lg} {dict(_e72='72 hours out', _e24='24 hours out', _am='11:30 AM').get(k, '10 minutes out')}\n| | Seen | Graded | Record | Return | Above zero, by game | Exchanges said / needed / won | Value at the close | Market's move | Line moved toward to against |\n|---|---|---|---|---|---|---|---|---|---|")
        if not len(F): print("| none | | | | | | | | | |"); continue
        for th in (0, .01, .02, .03, .05): print(line(F[F.v >= th], f"{th:.0%}+"))
        q = F[F.v >= .05]; print(line(q[q.day < "2026-08-01"], "5%+ last season")); print(line(q[q.day >= "2026-08-01"], "5%+ this season")); print(line(q[q.s == 0], "5%+ overs")); print(line(q[q.s == 1], "5%+ unders")); print(line(q[q.book == "hardrockbet"], "5%+ Hard Rock"))
        for s_, n_ in ((0, "overs"), (1, "unders")): print(line(F[(F.v < .02) & (F.s == s_)], f"control, 0 to 2%, {n_}"))
        q = F[F.v >= .03]; print(line(q[q.book == "hardrockbet"], "3%+ Hard Rock")); print(line(q[q.s == 0], "3%+ overs")); print(line(q[q.s == 1], "3%+ unders"))


main()
