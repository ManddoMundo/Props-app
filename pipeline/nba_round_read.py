"""Lab (project file 90, parts B and C). READ ONLY. Prints counts and averages only: no player, no price.
B: the desk's own pick rule replayed on closing prices with the projections of nba_round_proj.py. By market and model weight.
C: the combined fair price shadow book (out/fshadow.json), read against the rule in file 90.
Usage: python3 nba_round_read.py <folder with proj> <folder with closing files> [fshadow.json]"""
import sys, os, glob, json, math, collections as C
import numpy as np, pandas as pd
from scipy import stats
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import nb_k, norm
import daily
from daily import CFG, dec, centre
PJ, CL = sys.argv[1], sys.argv[2]; FS = sys.argv[3] if len(sys.argv) > 3 else None
MK = {"player_points": "pts", "player_rebounds": "reb", "player_assists": "ast", "player_threes": "fg3"}
DISP = json.load(open(f"{PJ}/nba_round_disp.json")); rng = np.random.default_rng(90); TAB = {}
GRID = np.concatenate([np.arange(.02, 6, .02), np.arange(6, 60, .1)])


def curve(mkt, line):
    """P(over | no push) and P(over), P(under) on a grid of means, for one market and line."""
    if (mkt, line) not in TAB:
        k = nb_k(GRID, *DISP[mkt]); pr = k / (k + GRID); un = stats.nbinom.cdf(math.ceil(line) - 1, k, pr)
        pu = stats.nbinom.pmf(int(line), k, pr) if float(line).is_integer() else 0 * un
        TAB[(mkt, line)] = (1 - un - pu, un, (1 - un - pu) / (1 - pu))
    return TAB[(mkt, line)]


def imp(mkt, line, p): return float(np.interp(p, curve(mkt, line)[2], GRID))
def ovun(mkt, mu, line): o, u, _ = curve(mkt, line); return float(np.interp(mu, GRID, o)), float(np.interp(mu, GRID, u))


def quotes():
    Q = {}
    for f in sorted(glob.glob(CL + "/*.txt")):
        day = os.path.basename(f)[4:14]
        for ln in open(f, encoding="utf-8", errors="replace"):
            if ln.startswith("# tip:"): day = ln[6:].strip()[:10]; continue
            c = ln.strip().split("|")
            if ln.startswith("#") or len(c) < 6 or c[1] not in MK or c[0] in CFG["ref_books"]: continue
            try: li, o, u = float(c[3]), float(c[4].replace("+", "")), float(c[5].replace("+", ""))
            except ValueError: continue
            if abs(o) >= 100 and abs(u) >= 100 and CFG["sane"][0] <= 1 / dec(o) + 1 / dec(u) <= CFG["sane"][1]:
                Q.setdefault((day, norm(c[2]), MK[c[1]]), {})[c[0]] = (li, o, u)
    return Q


def boot(v, days, n=4000):
    """Mean of v with its range over resampled days."""
    t = pd.DataFrame(dict(v=v, d=days)).groupby("d").v.agg(["sum", "count"]).values.astype(float)
    ix = rng.integers(0, len(t), (n, len(t))); b = t[ix, 0].sum(1) / t[ix, 1].sum(1)
    return float(np.mean(v)), np.percentile(b, 2.5), np.percentile(b, 97.5), float(np.mean(b > 0)), len(t)


def row(z, lab):
    if len(z) < 1: return f"| {lab} | none | | | | |"
    m, lo, hi, up, nd = boot(z.pl.values, z.date.values); w = int(z.win.sum())
    return f"| {lab} | {w}-{len(z) - w} | {z.win.mean():.1%} (said {z.p.mean():.1%}) | {m:+.1%} | {lo:+.1%} to {hi:+.1%} | {up:.0%} |"


HEAD = "| | Record | Hit | Return a unit | 95% range | Above zero |\n|---|---|---|---|---|---|"


def main():
    P = pd.read_parquet(f"{PJ}/nba_round_proj.parquet"); P["gd"] = P.gd.astype(str)
    n = P.groupby(["gd", "key"]).pid.transform("nunique"); P = P[n == 1]; BY = {(r.gd, r.key): r for r in P.itertuples()}
    R = []; Q = quotes()
    for (day, key, mkt), q in Q.items():
        r = BY.get((day, key)); bet = {b: x for b, x in q.items() if b in CFG["bet_books"]}
        if r is None or not bet or not r.y_min > 0: continue
        im = {b: imp(mkt, x[0], (1 / dec(x[1])) / (1 / dec(x[1]) + 1 / dec(x[2]))) for b, x in q.items()}
        R.append(dict(date=day, mkt=mkt, r=r, bet=bet, q=q, mm=float(np.median(list(im.values()))), nb=len(im) - 1, mu=getattr(r, "mu_" + mkt), y=getattr(r, mkt), season=r.season))
    print(f"\nprops matched: {len(R):,} on {len({x['date'] for x in R})} days ({dict(C.Counter(int(x['season']) for x in R))})")
    cen = {}
    g = C.defaultdict(list)
    for x in R:
        if x["nb"] >= 2: g[(x["date"], x["mkt"])].append((x["mu"], x["mm"]))
    cen = {k: centre(v) for k, v in g.items()}
    R = [x for x in R if x["nb"] >= 2]
    print("\n## How much of the model's gap from the books showed up in results (0 none, 1 all)")
    print("| | Season | Props | Share | 95% range |\n|---|---|---|---|---|")
    for mkt in ("pts", "reb", "ast", "fg3"):
        for s in (2026, 2027):
            z = [x for x in R if x["mkt"] == mkt and x["season"] == s and x["r"].mn >= 15]
            if len(z) < 100: continue
            d = np.array([cen[(x["date"], mkt)] * x["mu"] - x["mm"] for x in z]); e = np.array([x["y"] - x["mm"] for x in z])
            t = pd.DataFrame(dict(a=d * e, b=d * d, d=[x["date"] for x in z])).groupby("d").sum().values; ix = rng.integers(0, len(t), (4000, len(t)))
            b = t[ix, 0].sum(1) / t[ix, 1].sum(1); print(f"| {mkt} | {s} | {len(z):,} | {(d @ e) / (d @ d):+.3f} | {np.percentile(b, 2.5):+.3f} to {np.percentile(b, 97.5):+.3f} |")
    for w in (0.10, 0.20, 0.25):
        rows = []
        for x in R:
            r, mkt = x["r"], x["mkt"]; c0 = cen[(x["date"], mkt)]
            if r.n < CFG["min_games"] or r.mn < CFG["nba_min_minutes"]: continue
            muf = x["mm"] + w * (c0 * x["mu"] - x["mm"]); best = None
            conf = (.85 if r.n < 10 else 1) * (.88 if r.cv > .22 else 1) * (.92 if x["mu"] < 2 else 1)
            for b, (li, o, u) in x["bet"].items():
                po, pu = ovun(mkt, muf, li); co, cu = ovun(mkt, c0 * x["mu"], li)
                for sd, a, l, ca, cl, px in (("Over", po, pu, co, cu, o), ("Under", pu, po, cu, co, u)):
                    p = a / (a + l); edge = p - 1 / dec(px); ev = a * (dec(px) - 1) - l; adj = ev * (conf * (.85 if edge >= .10 else 1) if ev > 0 else 1)
                    if not (CFG["min_odds"] <= px <= CFG["max_odds"] and CFG["min_edge"] <= edge <= CFG["max_edge"] and adj >= CFG["min_adj_ev"] and ca / (ca + cl) - 1 / dec(px) <= CFG["hold_edge"]["NBA"]): continue
                    if best is None or adj > best["adj"]: best = dict(date=x["date"], season=x["season"], mkt=mkt, side=sd, line=li, px=px, p=p, adj=adj, y=x["y"], book=b, id=r.pid, same=float(np.median([v[0] for k2, v in x["q"].items() if k2 != b])) == li)
            if best and best["y"] != best["line"]: rows.append(best)
        z = pd.DataFrame(rows); z["win"] = ((z.y > z.line) == (z.side == "Over")).astype(int); z["pl"] = np.where(z.win == 1, z.px.map(dec) - 1, -1.0)
        for s in (2026, 2027):
            q = z[z.season == s]
            if not len(q): continue
            print(f"\n## Sides that clear the desk's rule, model weight {w:.2f}, season {s}\n" + HEAD)
            print(row(q[q.mkt != "fg3"], "points, rebounds, assists")); print(row(q[q.mkt.isin(["pts", "reb"])], "points and rebounds only"))
            for mkt in ("pts", "reb", "ast", "fg3"):
                print(row(q[q.mkt == mkt], mkt))
            for sd in ("Over", "Under"): print(row(q[(q.mkt == "ast") & (q.side == sd)], "ast " + sd.lower() + "s"))
            med = sorted(q[q.mkt == "ast"].date.unique()); med = med[len(med) // 2] if len(med) else ""
            print(row(q[(q.mkt == "ast") & (q.date < med)], "ast first half")); print(row(q[(q.mkt == "ast") & (q.date >= med)], "ast second half"))
            for lab, mk in (("three a day, all three markets", ("pts", "reb", "ast")), ("three a day, no assists", ("pts", "reb")), ("three a day, threes in for assists", ("pts", "reb", "fg3"))):
                t = q[q.mkt.isin(mk)].sort_values("adj", ascending=False).drop_duplicates(["date", "id"]).groupby("date").head(3); print(row(t, lab))
            if s == 2026 and w >= .2:      # file 90, part D: checks 1, 2, 3 and 5
                f = q[q.mkt == "fg3"]; ds = sorted(f.date.unique()); h = ds[len(ds) // 2]
                print(f"\n### Threes checks, weight {w:.2f}\n" + HEAD); print(row(f[f.date < h], "first half")); print(row(f[f.date >= h], "second half"))
                print(row(f[f.side == "Over"], "overs")); print(row(f[f.side == "Under"], "unders"))
                for b in sorted(f.book.unique()): print(row(f[f.book != b], f"without {b} ({int((f.book == b).sum())} sides)"))
                print(row(f[f.same], "same line as the others")); print(row(f[~f.same.astype(bool)], "a different line"))
                for lab, mk in (("three a day, no threes", ("pts", "reb", "ast")), ("three a day, threes added", ("pts", "reb", "ast", "fg3"))):
                    print(row(q[q.mkt.isin(mk)].sort_values("adj", ascending=False).drop_duplicates(["date", "id"]).groupby("date").head(3), lab))
            if s == 2027:
                for lab, mk in (("three a day, no threes", ("pts", "reb", "ast")), ("three a day, threes added", ("pts", "reb", "ast", "fg3"))):
                    print(row(q[q.mkt.isin(mk)].sort_values("adj", ascending=False).drop_duplicates(["date", "id"]).groupby("date").head(3), lab))
    if FS and os.path.exists(FS):
        S = [x for x in json.load(open(FS)) if x["scope"] == "best" and x["status"] in ("won", "lost")]
        print("\n## The combined fair price shadow book, best price\n" + HEAD)
        for v, lab in (("us", "books only"), ("s", "+ over shift"), ("pm", "+ Pinnacle + model"), ("all", "all three")):
            z = pd.DataFrame([dict(date=x["date"], win=int(x["status"] == "won"), pl=x["pnl"], p=x["p"], val=x["val"], mkt=x["mkt"], side=x["side"], book=x["book"], pin=x["pin"],
                                   mv=(x["close"]["p"] - x["p"]) if x.get("close") else None, mvs=(x["close"]["clv_s"] - x["val"]) if x.get("close") else None, clvs=x["close"]["clv_s"] if x.get("close") else None) for x in S if x["var"] == v])
            print(row(z, lab))
            if v != "all": continue
            ds = sorted(z.date.unique()); h = ds[len(ds) // 2]
            print(row(z[z.date < h], "first half of the days")); print(row(z[z.date >= h], "second half"))
            for mkt in ("pts", "reb", "ast"): print(row(z[z.mkt == mkt], mkt))
            for sd in ("Over", "Under"): print(row(z[z.side == sd], sd.lower() + "s"))
            print(row(z.sort_values("val", ascending=False).groupby("date").head(3), "best three a day")); print(row(z[z.pin], "Pinnacle on the line")); print(row(z[~z.pin.astype(bool)], "no Pinnacle"))
            keep = z
        for c, lab in (("mv", "move of the plain chance, filing to later (points of chance)"), ("mvs", "move of value with the same over shift on both ends"), ("clvs", "later value with the over shift")):
            q = keep[keep[c].notna()]; dm = q.groupby("date")[c].agg(["sum", "count"]); m = q[c].mean(); se = math.sqrt(((dm["sum"] - m * dm["count"]) ** 2).sum()) / len(q)
            print(f"\n{lab}: {m:+.4f} on {len(q)}, t by day {m / se:+.2f}")


if __name__ == "__main__":
    main()
