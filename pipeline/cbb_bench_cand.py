# Fair Line college lab bench: see the notes at the top of cbb_bench.py. LAB ONLY.
# Doc 61 candidates S1, S2 and the bench half of T1. Fitted on the tuning seasons, test seasons scored once, holdout last.
import pickle, sys, math, numpy as np, pandas as pd
B = pickle.load(open('/home/claude/bench/bench.pkl', 'rb'))
import os
H = pd.read_pickle('/home/claude/cbbreview/data/X.pkl') if os.path.exists('/home/claude/cbbreview/data/X.pkl') else B[2027].copy()      # this season: the live model's own table when it is on hand (cbb.model() with the books' lines), else the chained one
for c in ('so', 'to'):
    if c not in H: H[c] = np.nan
def prep(X):
    d = X[X.done].copy()
    if 'p0' in d: d['p'] = d['p0']      # v4.28.0 on: score candidates against the number from before the curve
    d['site'] = np.where(d.neutral, 0.0, 1.0); mo = d.date.dt.month; d['b'] = np.where(mo == 11, 0, np.where(mo == 12, 1, 2)); return d
TUNE = pd.concat([prep(B[y]) for y in (2022, 2023)]); TEST = {y: prep(B[y]) for y in (2024, 2025, 2026)}; HOLD = prep(H)
def lsq(A, y): return np.linalg.lstsq(A, y, rcond=None)[0]
# S1: a margin scale, a shift and an extra home edge for each part of the season
def s1_design(d):
    A = np.zeros((len(d), 9))
    for b in range(3):
        k = (d.b.values == b); A[k, 3 * b] = 1.0; A[k, 3 * b + 1] = d.p.values[k]; A[k, 3 * b + 2] = d.site.values[k]
    return A
c1 = lsq(s1_design(TUNE), TUNE.m.values)
# S2: a curve for favourite size, same on both sides, with a shift and a home term
K = (6.0, 12.0, 20.0)
def s2_design(d):
    a = np.abs(d.p.values); s = np.sign(d.p.values)
    return np.c_[np.ones(len(d)), d.site.values, s * np.minimum(a, K[0]), s * np.clip(a - K[0], 0, K[1] - K[0]), s * np.clip(a - K[1], 0, K[2] - K[1]), s * np.clip(a - K[2], 0, None)]
c2 = lsq(s2_design(TUNE), TUNE.m.values)
print('S1 fit (shift, scale, extra home edge) Nov', c1[0:3].round(3), 'Dec', c1[3:6].round(3), 'Jan on', c1[6:9].round(3), '| tuning games', len(TUNE))
print('S2 fit: shift %.3f, home %.3f, slopes for 0-6, 6-12, 12-20, 20+: %s' % (c2[0], c2[1], c2[2:].round(3)))
def score(name, f):
    print(f'\n== {name}')
    tot = []; wins = 0
    for y, d in list(TEST.items()) + [(2027, HOLD)]:
        q = f(d); e0 = np.abs(d.p - d.m).values; e1 = np.abs(q - d.m.values); df = e0 - e1
        # paired t, clustered by game day
        g = pd.Series(df).groupby(d.date.values).sum(); t = g.sum() / (g.std(ddof=1) * math.sqrt(len(g)))
        dl = d[d.line.notna()]; ql = pd.Series(q, index=d.index)[dl.index]; hc = ~dl.neutral.values
        def ats(pp):
            dev = pp + dl.line.values; res = (dl.m + dl.line).values; k = hc & (np.abs(dev) >= 2) & (res != 0); w = int(((dev > 0) == (res > 0))[k].sum()); return w, int(k.sum()) - w
        a0, a1 = ats(dl.p.values), ats(ql.values)
        print(f"{y}{' (holdout)' if y == 2027 else ''}: miss {e0.mean():.4f} -> {e1.mean():.4f} ({-df.mean():+.4f}, t {t:+.2f}) | Nov {e0[d.b.values == 0].mean():.3f} -> {e1[d.b.values == 0].mean():.3f} | 2+ at the close {a0[0]}-{a0[1]} -> {a1[0]}-{a1[1]}")
        if y != 2027: tot.append(df); wins += df.mean() > 0
        else: hold = df.mean()
    allv = np.concatenate(tot); dts = np.concatenate([d.date.values for d in TEST.values()]); g = pd.Series(allv).groupby(dts).sum(); t = g.sum() / (g.std(ddof=1) * math.sqrt(len(g)))
    ok = (allv.mean() > 0) and (t >= 2) and (wins >= 2) and (hold >= -0.02)
    print(f"pooled test seasons: gain {allv.mean():+.4f} a game, t {t:+.2f}, better in {wins} of 3, holdout {hold:+.4f} -> {'PASS' if ok else 'FAIL'}")
score('S1 month split', lambda d: s1_design(d) @ c1)
score('S2 favourite-size curve', lambda d: s2_design(d) @ c2)
# both, fitted together on tuning
A12 = lambda d: np.c_[s1_design(d), s2_design(d)[:, 3:]]; c12 = lsq(A12(TUNE), TUNE.m.values)
score('S1 + S2 together', lambda d: A12(d) @ c12)

# ---- openers on the bench (T1 and, for context, the spread opener)
print('\n== first lines on the bench (ESPN opening numbers)')
def wl(k, win): n = int(k.sum()); w = int((win & k).sum()); z = (w - n / 2) / math.sqrt(n / 4) if n else 0; return f"{w}-{n - w} {100 * w / max(n, 1):.1f}% (z {z:+.1f})"
for y, d in TEST.items():
    t = d[d.to.notna() & d.tline.notna()]; tot = (t.hs + t.as_).values; gap = (t.pt - t.to).values; ok = (tot != t.to.values) & (gap != 0); win = (tot > t.to.values) == (gap > 0)
    gc = (t.pt - t.tline).values; okc = (tot != t.tline.values) & (gc != 0); winc = (tot > t.tline.values) == (gc > 0)
    s = d[d.so.notna() & d.line.notna() & ~d.neutral]; dev = (s.p + s.so).values; res = (s.m + s.so).values; sk = (res != 0); swin = (dev > 0) == (res > 0)
    mv = (s.so - s.line).values * np.sign(dev); k2 = sk & (np.abs(dev) >= 2); moved = k2 & (mv != 0)
    print(f"{y}: totals at the opener, every game {wl(ok, win)} | 2+ off {wl(ok & (np.abs(gap) >= 2), win)} | 3+ off {wl(ok & (np.abs(gap) >= 3), win)} | 2+ off at the close {wl(okc & (np.abs(gc) >= 2), winc)} | opener to close moved {np.mean(np.abs(t.to - t.tline) > 0) * 100:.0f}% of games, mean abs {np.mean(np.abs(t.to - t.tline)):.2f}")
    print(f"      spreads at the opener, home court, 2+ off {wl(k2, swin)} | line moved toward the pick {int((mv[moved] > 0).sum())} of {int(moved.sum())} | model bias on totals vs result {np.mean(t.pt - tot):+.2f}, opener {np.mean(t.to - tot):+.2f}")
