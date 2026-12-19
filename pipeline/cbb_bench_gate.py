# Fair Line college lab bench: see the notes at the top of cbb_bench.py. LAB ONLY.
import pickle, sys, math, numpy as np, pandas as pd, json, gzip
sys.path.insert(0, '/home/claude/props/src'); import cbb
B = pickle.load(open('/home/claude/bench/bench.pkl', 'rb')); S = pickle.load(open('/home/claude/bench/seeds_2027.pkl', 'rb')); st = cbb.load_state()
a = np.array([[S['s1']['O'].get(t, np.nan), st['p1'][t][0]] for t in st['p1']]); b = np.array([[S['s2']['O'].get(t, np.nan), st['p2'][t][0]] for t in st['p2']])
print('seed check, offense: pass 1 mean abs diff %.3f corr %.4f | pass 2 %.3f corr %.4f' % (np.nanmean(abs(a[:, 0] - a[:, 1])), np.corrcoef(a[~np.isnan(a[:, 0])].T)[0, 1], np.nanmean(abs(b[:, 0] - b[:, 1])), np.corrcoef(b[~np.isnan(b[:, 0])].T)[0, 1]))
print('league numbers: mine', {k: round(S['s2'][k], 4) for k in ('mu_prev', 'muT_prev', 'lg3_prev', 'lgft_prev')}, [round(x, 3) for x in S['s2']['h_hist'][-3:]], '| frozen', {k: round(st[k], 4) for k in ('mu_prev', 'muT_prev', 'lg3_prev', 'lgft_prev')}, [round(x, 3) for x in st['h_hist']])
pl = st['players']; k = [q for q in list(pl)[:400] if q in S['PL']]; d = np.array([[S['PL'][q][i] - pl[q][i] for i in (1, 2, 3, 4)] for q in k]); print('players check (minutes, gs40, team gs40, mpg) mean abs diff', np.abs(d).mean(0).round(3), 'of', len(k), '| same team', np.mean([S['PL'][q][0] == pl[q][0] for q in k]))
def ats(q, col='line'):
    dev = q.p + q[col]; res = q.m + q[col]; q = q[(dev != 0) & (res != 0)]; w = int(((q.p + q[col] > 0) == (q.m + q[col] > 0)).sum()); n = len(q)
    return f"{w}-{n - w} {100 * w / max(n, 1):.1f}%"
for y in (2022, 2023, 2024, 2025, 2026, 2027):
    X = B[y]; d = X[X.done & X.line.notna()].copy(); d['p'] = d['p0'] if 'p0' in d else d['p']; hc = d[~d.neutral]; hcd = hc[hc.date.dt.month != 11] if True else hc
    print(y, 'lined', len(d), 'miss %.3f close %.3f' % (abs(d.p - d.m).mean(), abs(-d.line - d.m).mean()), '| winners %.1f fav %.1f' % (100 * ((d.p > 0) == (d.m > 0)).mean(), 100 * ((d.line < 0) == (d.m > 0))[d.line != 0].mean()),
          '| home-court all', ats(hc), '| 2+', ats(hc[(hc.p + hc.line).abs() >= 2]), '| 2+ Dec on', ats(hcd[(hcd.p + hcd.line).abs() >= 2]), '| openers on file', int(d.so.notna().sum()), int(d.to.notna().sum()))
