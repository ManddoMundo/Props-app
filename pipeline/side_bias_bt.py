"""Lab (research only). Does the desk's number carry a steady over/under lean in a market that the books also carry,
and does learning a per-market shift from earlier days fix it on later days? Walk-forward on audit.json.
For each day d: shift s per market fitted only on graded Over rows dated before d (grid search on log loss of the over
at the posted line with mean muf + s, shrunk toward 0 by a prior worth N0 rows), then day d's rows are scored with and
without it. Also replays the edge window (3 to 12 points, price -160 to +150) on the shifted prices.
Run: python3 side_bias_bt.py [N0] [markets to shift, comma separated; default all]
v4.26.0: MAXD=YYYY-MM-DD stops the books at that day, MIND starts them, SHOWFROM prints assists, points and rebounds on the days from that
date on by themselves (the days after a choice was made). With none of the three set it runs exactly as before."""
import json, sys, numpy as np, collections
sys.path.insert(0, "/home/claude/props/src")
from daily import probs, dec, CFG
N0 = float(sys.argv[1]) if len(sys.argv) > 1 else 400.0
ONLY = sys.argv[2].split(",") if len(sys.argv) > 2 else None      # shift only these markets (the rest stay at 0)
D = json.load(open("/home/claude/props/out/data.json")); import os; A = {k: r for k, r in json.load(open("/home/claude/props/out/audit.json")).items() if os.environ.get("MIND", "") <= r["date"] <= os.environ.get("MAXD", "9999")}
L = D["NBA"]
MK = ["pts", "reb", "ast", "fg3", "pra", "pr", "pa", "ra"]
R = [dict(k=k, **r) for k, r in A.items() if r["lg"] == "NBA" and r.get("ver") and r.get("nb", 0) >= 2 and r.get("muf") is not None and r["mkt"] in MK]
days = sorted({r["date"] for r in R})
GRID = {m: np.round(np.arange(-1.5, 1.51, 0.05), 3) if m in ("pts", "pra", "pr", "pa") else np.round(np.arange(-0.6, 0.61, 0.02), 3) for m in MK}
cache = {}
def pside(r, s):
    key = (r["mkt"], round(r["muf"] + s, 3), r["line"])
    if key not in cache:
        cache[key] = probs(L, "NBA", r["mkt"], max(r["muf"] + s, 0.05), r["line"])
    ov, un, _ = cache[key]
    return (ov if r["side"] == "Over" else un) / (ov + un)
def ll(rows, s):
    p = np.clip(np.array([pside(r, s) for r in rows]), 1e-4, 1 - 1e-4); w = np.array([r["win"] for r in rows])
    return -(w * np.log(p) + (1 - w) * np.log(1 - p))
# check: recomputed p at s=0 against the audit's own p
chk = [abs(pside(r, 0) - r["p"]) for r in R[-3000:]]
print(f"recomputed p vs audit p (last 3000 rows): median gap {np.median(chk):.4f}, 90th {np.percentile(chk, 90):.4f}")
overs = [r for r in R if r["side"] == "Over"]
def fit(rows):
    out = {}
    for m in MK:
        z = [r for r in rows if r["mkt"] == m]
        if len(z) < 30: out[m] = 0.0; continue
        tot = [ll(z, s).sum() for s in GRID[m]]; sh = float(GRID[m][int(np.argmin(tot))])
        out[m] = sh * len(z) / (len(z) + N0) if (ONLY is None or m in ONLY) else 0.0
    return out
res = []; shifts = {}
for d in days[1:]:
    S = fit([r for r in overs if r["date"] < d]); shifts[d] = S
    for r in [r for r in R if r["date"] == d]:
        s = S[r["mkt"]]; p0, p1 = pside(r, 0), pside(r, s); be = 1 / dec(r["odds"])
        res.append(dict(date=d, mkt=r["mkt"], side=r["side"], win=r["win"], odds=r["odds"], ll0=float(ll([r], 0)[0]), ll1=float(ll([r], s)[0]), e0=p0 - be, e1=p1 - be))
print(f"prior N0 = {N0:.0f} rows")
print("shift carried into a few days (points of the stat; + means the desk number goes up):")
for d in days[1::5] + [days[-1]]:
    print("  ", d, " ".join(f"{m} {shifts[d][m]:+.2f}" for m in MK))
rng = np.random.default_rng(7)
def show(lab, z):
    if len(z) < 40: return
    v = np.array([x["ll1"] - x["ll0"] for x in z]); dd = np.array([x["date"] for x in z]); ud = np.unique(dd)
    bs = [];
    for _ in range(1000):
        pick = rng.choice(ud, len(ud)); bs.append(np.concatenate([v[dd == u] for u in pick]).mean())
    print(f"  {lab:<16} n {len(z):5d}  log loss x1000 {v.mean() * 1000:+.2f}  (shift better in {np.mean(np.array(bs) < 0):.0%} of day resamples)")
print("log loss with the shift minus without (negative = the shift helps), sides scored on days after the fit:")
show("all", res)
for m in MK: show(m, [x for x in res if x["mkt"] == m])
show("pts reb ast", [x for x in res if x["mkt"] in ("pts", "reb", "ast")])
sf = os.environ.get("SHOWFROM")
if sf:
    for m in ("ast","pts","reb"): show(m+" from "+sf[5:], [x for x in res if x["mkt"]==m and x["date"]>=sf])
    for m in ("ast",):
        y=[x for x in res if x["mkt"]==m and x["date"]>=sf]
        print("   ast rows on those days:",len(y),"days",len({x["date"] for x in y}),"log loss x1000", round(float(np.mean([x["ll1"]-x["ll0"] for x in y]))*1000,2) if y else None)
half = days[len(days) // 2]
show("first half", [x for x in res if x["date"] < half]); show("second half", [x for x in res if x["date"] >= half])
def roi(z): return sum((dec(x["odds"]) - 1) if x["win"] else -1 for x in z) / len(z) if z else float("nan")
print("edge window replay, pick markets (pts reb ast), price -160 to +150:")
pm = [x for x in res if x["mkt"] in CFG["pick_markets"]["NBA"] and CFG["min_odds"] <= x["odds"] <= CFG["max_odds"]]
for lab, key in (("as live", "e0"), ("with shift", "e1")):
    z = [x for x in pm if CFG["min_edge"] <= x[key] <= CFG["max_edge"]]; w = sum(x["win"] for x in z)
    by = collections.Counter(x["mkt"] + " " + x["side"] for x in z)
    print(f"  {lab:<11} {len(z):4d} sides {w}-{len(z) - w} roi {roi(z):+.3f}  ", dict(by))
    z = [x for x in pm if 0 < x[key] <= CFG["max_edge"]]; w = sum(x["win"] for x in z)
    print(f"  {lab:<11} edge 0 to 12: {len(z):4d} sides {w}-{len(z) - w} roi {roi(z):+.3f}")
print("with shift, by group and by half (edge 3 to 12, price window):")
z = [x for x in pm if CFG["min_edge"] <= x["e1"] <= CFG["max_edge"]]
for g in sorted({x["mkt"] + " " + x["side"] for x in z}):
    y = [x for x in z if x["mkt"] + " " + x["side"] == g]; w = sum(x["win"] for x in y)
    print(f"  {g:<10} {len(y):4d} {w}-{len(y) - w} roi {roi(y):+.3f}")
for lab, f in (("first half", lambda x: x["date"] < half), ("second half", lambda x: x["date"] >= half)):
    for key in ("e0", "e1"):
        y = [x for x in pm if CFG["min_edge"] <= x[key] <= CFG["max_edge"] and f(x)]; w = sum(x["win"] for x in y)
        print(f"  {lab:<12} {'live' if key == 'e0' else 'shift'} {len(y):4d} {w}-{len(y) - w} roi {roi(y):+.3f}")
# the sides only the shift adds, and the ones only live has
add = [x for x in pm if CFG["min_edge"] <= x["e1"] <= CFG["max_edge"] and not (CFG["min_edge"] <= x["e0"] <= CFG["max_edge"])]
drop = [x for x in pm if CFG["min_edge"] <= x["e0"] <= CFG["max_edge"] and not (CFG["min_edge"] <= x["e1"] <= CFG["max_edge"])]
for lab, y in (("added by shift", add), ("dropped by shift", drop)):
    w = sum(x["win"] for x in y); print(f"  {lab:<16} {len(y):4d} {w}-{len(y) - w} roi {roi(y):+.3f}")
