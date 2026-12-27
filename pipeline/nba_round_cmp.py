"""Lab (project file 92). READ ONLY. Old against new projections on the same closing props. Counts and averages only.
Usage: nba_round_cmp.py <folder old> <folder new> <closing files>"""
import sys, json, numpy as np, pandas as pd
A = sys.argv[1:4]; sys.argv = ["x", A[0], A[2]]
import nba_round_read as R
from daily import dec, centre
Q = R.quotes(); T = {}
for tag, d in (("old", A[0]), ("new", A[1])):
    R.DISP = json.load(open(d + "/nba_round_disp.json")); R.TAB.clear()
    P = pd.read_parquet(d + "/nba_round_proj.parquet"); P["gd"] = P.gd.astype(str); n = P.groupby(["gd", "key"]).pid.transform("nunique"); BY = {(r.gd, r.key): r for r in P[n == 1].itertuples()}
    rows = []
    for (day, key, m), q in Q.items():
        r = BY.get((day, key))
        if r is None or not r.y_min > 0 or r.mn < 15 or len(q) < 3: continue
        li = float(np.median([x[0] for x in q.values()])); im = [R.imp(m, x[0], (1 / dec(x[1])) / (1 / dec(x[1]) + 1 / dec(x[2]))) for x in q.values()]
        if li == int(li): li += .5
        rows.append(dict(k=f"{day}|{key}|{m}", d=day, m=m, s=r.season, y=getattr(r, m), mu=getattr(r, "mu_" + m), mm=float(np.median(im)), li=li))
    x = pd.DataFrame(rows); x["mu"] *= x.groupby(["d", "m"]).apply(lambda g: pd.Series(centre(list(zip(g.mu, g.mm))), g.index), include_groups=False).reset_index(level=[0, 1], drop=True)
    for w in (0, .1, .2, .3, .4):
        p = np.array([(lambda o, u: o / (o + u))(*R.ovun(m, mm + w * (mu - mm), li)) for m, mm, mu, li in zip(x.m, x.mm, x.mu, x.li)]).clip(.01, .99); x[f"L{w}"] = np.where(x.y > x.li, -np.log(p), -np.log(1 - p))
    T[tag] = x.set_index("k")
ix = T["old"].index.intersection(T["new"].index); a, b = T["old"].loc[ix], T["new"].loc[ix]; rng = np.random.default_rng(92)
print(f"\nsame props: {len(ix):,}\n\n| | Season | Miss books | Miss old | Miss new | Share of gap real, old | new | new above old |\n|---|---|---|---|---|---|---|---|")
def sh(x, d):
    g = x.mu - x.mm; e = x.y - x.mm; return pd.DataFrame(dict(a=g * e, b=g * g, d=d)).groupby("d").sum().values
for lab, ms in (("pts", ["pts"]), ("reb", ["reb"]), ("ast", ["ast"]), ("fg3", ["fg3"]), ("pts+reb", ["pts", "reb"]), ("all", ["pts", "reb", "ast", "fg3"])):
    for s in (2026, 2027):
        z = a.m.isin(ms) & (a.s == s); x, y = a[z].copy(), b[z].copy()
        if len(ms) > 1:
            rt = np.sqrt(x.mm.values)      # fixed Dec 27: the first version scaled the new column with an already scaled number
            for t in (x, y):
                for c in ("mu", "y", "mm"): t[c] = t[c].values / rt
        u, v = sh(x, x.d), sh(y, x.d); i = rng.integers(0, len(u), (4000, len(u))); f = lambda t: t[i, 0].sum(1) / t[i, 1].sum(1)
        mi = lambda c, t: np.abs(t.y - t[c]).mean()
        print(f"| {lab} | {s} | {mi('mm', x):.4f} | {mi('mu', x):.4f} | {mi('mu', y):.4f} | {u[:, 0].sum() / u[:, 1].sum():+.3f} | {v[:, 0].sum() / v[:, 1].sum():+.3f} ({np.percentile(f(v), 2.5):+.2f} to {np.percentile(f(v), 97.5):+.2f}) | {np.mean(f(v) > f(u)):.0%} |")
print("\nLog loss x1000 against the books alone (lower is better), points, rebounds, assists\n| Season | Weight | Old | New | New beats old | New beats books |\n|---|---|---|---|---|---|")
for s in (2026, 2027):
    z = a.m.isin(["pts", "reb", "ast"]) & (a.s == s)
    for w in (.1, .2, .3, .4):
        t = pd.DataFrame(dict(o=a[f"L{w}"] - a["L0"], n=b[f"L{w}"] - b["L0"], c=1, d=a.d))[z].groupby("d").sum().values; i = rng.integers(0, len(t), (4000, len(t))); q = t[i].sum(1)
        print(f"| {s} | {w} | {1000 * t[:, 0].sum() / t[:, 2].sum():+.3f} | {1000 * t[:, 1].sum() / t[:, 2].sum():+.3f} | {np.mean(q[:, 1] < q[:, 0]):.0%} | {np.mean(q[:, 1] < 0):.0%} |")
