"""Lab (research only, v4.26.0). The proof test, the drawdown run, the stakes test and the favorite and longshot check of
project files 58 and 59 (Dec 18, 2026). Reads history.json and audit.json. Writes nothing. Never run by the job.
Run: python3 guide_tests.py /home/claude/props/out/history.json /home/claude/props/out/audit.json"""
import json, sys, numpy as np, collections
H = json.load(open(sys.argv[1])); A = json.load(open(sys.argv[2]))
dec = lambda a: 1 + a / 100 if a > 0 else 1 + 100 / -a
B = [b for b in H["bets"] if not b.get("superseded")]
G = [b for b in B if b["status"] in ("won", "lost")]
rng = np.random.default_rng(58)
flat = lambda b: (dec(b["odds"]) - 1) if b["status"] == "won" else -1.0
def tstat(x):
    x = np.asarray(x, float); return x.mean(), x.std(ddof=1), x.mean() / (x.std(ddof=1) / np.sqrt(len(x)))
def byday(vals, days, f, n=2000):
    vals = np.asarray(vals, float); days = np.asarray(days); ud = np.unique(days); idx = {u: np.where(days == u)[0] for u in ud}; out = []
    for _ in range(n):
        pick = rng.choice(ud, len(ud)); out.append(f(np.concatenate([idx[u] for u in pick])))
    return np.array(out)

print("== P. proof test ==")
print(f"graded {len(G)}: {sum(b['status']=='won' for b in G)}-{sum(b['status']=='lost' for b in G)}")
cl = [b for b in B if b.get("close") and b["close"].get("clv") is not None]
m, s, t = tstat([b["close"]["clv"] for b in cl])
bs = byday([b["close"]["clv"] for b in cl], [b["date"] for b in cl], lambda i: np.array([b["close"]["clv"] for b in cl])[i].mean())
print(f"closing line value: n {len(cl)}  mean {m*100:+.2f}%  sd {s*100:.2f}%  t {t:+.2f}  beat {sum(b['close']['clv']>0 for b in cl)}  day-resample above zero {np.mean(bs>0):.0%}  95% {np.percentile(bs,2.5)*100:+.2f} to {np.percentile(bs,97.5)*100:+.2f}")
need = lambda z, sd, e: (z * sd / e) ** 2 if e > 0 else float("inf")
print(f"  tracked bets needed for t=3 at this mean and sd: {need(3.0, s, m):.0f}")
for lab, z in (("all", cl), ("edge lane, no leans", [b for b in cl if b.get('lane') != 'confident' and not b.get('lean')]), ("NBA", [b for b in cl if b['lg']=='NBA']), ("since Dec 1", [b for b in cl if b['date']>='2026-12-01'])):
    if len(z) > 5:
        m2, s2, t2 = tstat([b["close"]["clv"] for b in z]); print(f"  {lab:<22} n {len(z):3d} mean {m2*100:+.2f}% sd {s2*100:.2f}% t {t2:+.2f}")
r = [flat(b) for b in G]; m, s, t = tstat(r)
bs = byday(r, [b["date"] for b in G], lambda i: np.array(r)[i].mean())
print(f"flat return a bet: n {len(G)}  mean {m*100:+.2f}%  sd {s*100:.1f}%  t {t:+.2f}  day-resample above zero {np.mean(bs>0):.0%}  95% {np.percentile(bs,2.5)*100:+.1f} to {np.percentile(bs,97.5)*100:+.1f}")
print(f"  graded bets needed for t=2.33 at this mean and sd: {need(2.33, s, m):.0f};  at a 3% edge {need(2.33, s, .03):.0f};  at a 5% edge {need(2.33, s, .05):.0f}")

print("== D. drawdown run (edge lane and all), day resample, 10,000 paths ==")
def paths(bets, stake, n=10000):
    days = sorted({b["date"] for b in bets}); pl = {d: [] for d in days}
    for b in bets:
        u = stake(b) * (b.get("unit") or H.get("legacy_unit", 0.5)); pl[b["date"]].append(u * (dec(b["odds"]) - 1) if b["status"] == "won" else -u)
    dv = np.array([sum(pl[d]) for d in days]); k = len(days)
    P = dv[rng.integers(0, k, (n, k))]; C = np.cumsum(P, 1); C0 = np.concatenate([np.zeros((n, 1)), C], 1)
    dd = (np.maximum.accumulate(C0, 1) - C0).max(1)
    return C[:, -1], dd, dv.sum(), k
def ddrep(lab, bets, stake):
    fin, dd, act, k = paths(bets, stake)
    print(f"  {lab:<34} days {k} actual {act:+8.2f}  final 5th {np.percentile(fin,5):+8.2f} median {np.median(fin):+8.2f} 95th {np.percentile(fin,95):+8.2f}  below zero {np.mean(fin<0):.0%}  worst drawdown median ${np.median(dd):.0f} 1-in-20 ${np.percentile(dd,95):.0f}")
    return np.percentile(dd, 95), np.median(dd), np.median(fin)
live = lambda b: b["units"]
ddrep("all tickets, live stakes ($)", G, live)
EL = [b for b in G if b.get("lane") != "confident"]
ddrep("edge lane, live stakes ($)", EL, live)

print("== S. stakes ==")
T = [b for b in G if b.get("lane") != "confident" and not b.get("lean")]
hi = np.array([b["units"] >= 1.5 for b in T]); fr = np.array([flat(b) for b in T]); dy = [b["date"] for b in T]
print(f"S1 edge-lane tickets, leans out: {len(T)}.  staked 1.5+: n {hi.sum()} {sum(b['status']=='won' for b,x in zip(T,hi) if x)}-{sum(b['status']=='lost' for b,x in zip(T,hi) if x)} flat {fr[hi].mean()*100:+.1f}%   rest: n {(~hi).sum()} {sum(b['status']=='won' for b,x in zip(T,hi) if not x)}-{sum(b['status']=='lost' for b,x in zip(T,hi) if not x)} flat {fr[~hi].mean()*100:+.1f}%")
def diff(i):
    h_, f_ = hi[i], fr[i]
    return f_[h_].mean() - f_[~h_].mean() if h_.any() and (~h_).any() else np.nan
bs = byday(fr, dy, diff); bs = bs[~np.isnan(bs)]
print(f"   larger stakes ahead of the rest in {np.mean(bs>0):.0%} of day resamples (rule: FAIL the candidate at 80% or more)")
for only25 in (True,):
    T2 = [b for b in T if b.get("unit")]; hi2 = np.array([b["units"] >= 1.5 for b in T2]); fr2 = np.array([flat(b) for b in T2])
    print(f"   check, $25-unit tickets only: n {len(T2)}, 1.5+ flat {fr2[hi2].mean()*100:+.1f}% on {hi2.sum()}, rest {fr2[~hi2].mean()*100:+.1f}% on {(~hi2).sum()}")
W = [r for r in A.values() if r["lg"] == "NBA" and r["mkt"] in ("pts", "reb", "ast") and .03 <= r["edge"] <= .12 and -160 <= r["odds"] <= 150]
def slope(rows, lab):
    e = np.array([r["edge"] for r in rows]); w = np.array([r["win"] for r in rows], float); d = [r["date"] for r in rows]
    f = lambda i: np.polyfit(e[i], w[i], 1)[0] if len(set(e[i])) > 1 else np.nan
    bs = byday(w, d, f); bs = bs[~np.isnan(bs)]
    ret = np.array([(dec(r["odds"]) - 1) if r["win"] else -1 for r in rows])
    print(f"S2 {lab}: {len(rows)} sides, hit {w.mean():.1%}, desk said {np.mean([r['p'] for r in rows]):.1%}, flat {ret.mean()*100:+.1f}%; slope of winning on edge {np.polyfit(e,w,1)[0]:+.2f} (1.0 = the edge is real in full); above zero in {np.mean(bs>0):.0%} of day resamples (rule: FAIL the candidate at 80% or more)")
    for lo, hi_ in ((.03,.045),(.045,.06),(.06,.12)):
        z = [r for r in rows if lo <= r["edge"] < hi_ or (hi_ == .12 and r["edge"] == .12)]
        if z: print(f"     edge {lo*100:.1f} to {hi_*100:.1f}: {len(z):4d} sides hit {np.mean([r['win'] for r in z]):.1%} said {np.mean([r['p'] for r in z]):.1%}")
slope(W, "window sides (charter rows)")
slope([r for r in W if r.get("nb", 0) >= 2], "check: with a market check")
slope([r for r in W if r.get("nb", 0) >= 2 and r["date"] >= "2026-11-16"], "check: market check, Nov 16 on")
cand_u = {"AAA": 1.0, "AA": 1.0, "A": 0.75, "BBB": 0.5}
def cand(b):
    if b.get("lean") or b.get("lane") == "confident" or not b.get("unit"): return b["units"]
    return min(b["units"], cand_u.get(b["rating"], 0.25))
print("S3 risk, record replayed:")
a = ddrep("edge lane, live stakes ($)", EL, live); c = ddrep("edge lane, candidate stakes ($)", EL, cand)
print(f"   1-in-20 drawdown live ${a[0]:.0f} ({a[0]/500:.0%} of the lane), candidate ${c[0]:.0f} ({c[0]/500:.0%}); staked dollars live {sum(live(b)*(b.get('unit') or .5) for b in EL):.0f}, candidate {sum(cand(b)*(b.get('unit') or .5) for b in EL):.0f}")

print("== F. favorites and longshots ==")
P = collections.defaultdict(dict)
for k, r in A.items():
    P[k.rsplit("|", 1)[0]][r["side"]] = r
rows = []
for k, p in P.items():
    if "Over" in p and "Under" in p and p["Over"]["line"] == p["Under"]["line"]:
        o, u = 1 / dec(p["Over"]["odds"]), 1 / dec(p["Under"]["odds"]); fo = o / (o + u)
        if abs(fo - .5) < 1e-9: continue
        fav = p["Over"] if fo > .5 else p["Under"]
        rows.append(dict(date=fav["date"], lg=fav["lg"], fair=max(fo, 1 - fo), win=fav["win"], side=fav["side"], hold=o + u - 1))
print(f"props with both prices and a favorite: {len(rows)} (NBA {sum(r['lg']=='NBA' for r in rows)}); average house cut {np.mean([r['hold'] for r in rows])*100:.1f}%")
days = sorted({r["date"] for r in rows}); half = days[len(days) // 2]
def band(z, lab):
    for lo, hi_ in ((.5,.55),(.55,.6),(.6,.65),(.65,1.01)):
        y = [r for r in z if lo <= r["fair"] < hi_]
        if len(y) < 30: print(f"   {lab} {lo:.2f}-{min(hi_,1):.2f}: {len(y)} rows, too few"); continue
        g = np.array([r["win"] - r["fair"] for r in y]); bs = byday(g, [r["date"] for r in y], lambda i: g[i].mean(), 1000)
        print(f"   {lab} {lo:.2f}-{min(hi_,1):.2f}: n {len(y):5d} fair said {np.mean([r['fair'] for r in y]):.1%} happened {np.mean([r['win'] for r in y]):.1%} gap {g.mean()*100:+.1f} (95% {np.percentile(bs,2.5)*100:+.1f} to {np.percentile(bs,97.5)*100:+.1f})  favorite was the Over {np.mean([r['side']=='Over' for r in y]):.0%}")
band(rows, "all       "); band([r for r in rows if r["date"] < half], "first half"); band([r for r in rows if r["date"] >= half], "second half")
band([r for r in rows if r["lg"] == "NBA"], "NBA only  ")
