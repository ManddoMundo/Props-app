# Fair Line college lab bench: see the notes at the top of cbb_bench.py. LAB ONLY.
# Doc 61 candidate P1: scale each team's projected rotation so it totals 200 minutes. Walk forward, this season and 2025-26.
import sys, os, json, gzip, pickle, math, time
sys.path.insert(0, '/home/claude/props/src'); os.environ['CBB_NOW'] = '2026-12-19T11:30'
import cbb, cbb_pl, numpy as np, pandas as pd
D = '/home/claude/bench/data/'; st0 = cbb_pl.load_state(); STATS = list(cbb_pl.STATS)
def prior_from(path):
    pb = cbb_pl.load_box(path); a = pb.groupby('pid').agg(mn=('mn', 'sum'), n=('game_id', 'nunique'), **{k: (k, 'sum') for k in STATS})
    return {str(int(p)): [float(r.mn), int(r.n)] + [float(r[k]) for k in STATS] for p, r in a.iterrows()}
def run(season, X, dates):
    st = dict(st0); st['season'] = season
    if season != 2027: st['prior'] = prior_from(D + f'pbox_{season - 1}.parquet')
    pb = cbb_pl.load_box(D + f'pbox_{season}.parquet'); rows = []
    box = pb.set_index(['game_id', 'pid'])
    for dte in dates:
        day = pd.Timestamp(dte); gd = X[(X.date == day) & X.done]
        if not len(gd): continue
        Xd = X.copy(); Xd.loc[Xd.date >= day, 'done'] = False
        T = cbb_pl.player_table(pb[pb.date < day], st)
        if not len(T): continue
        G = cbb_pl.project(T, Xd[(Xd.date <= day)], st, cbb_pl.team_ctx(Xd))
        for g in gd.itertuples():
            gm = G.get(int(g.game_id))
            if not gm: continue
            for side in ('h', 'a'):
                L = gm[side]; S = sum(p['mn'] for p in L)
                if S <= 0: continue
                f = 200.0 / S
                for p in L:
                    k = (int(g.game_id), int(p['pid']))
                    if k not in box.index: continue      # did not play: a prop on him is void
                    b = box.loc[k]; mn1 = min(p['mn'] * f, 39.0); r = mn1 / p['mn']
                    rows.append(dict(d=day, g=int(g.game_id), mn0=p['mn'], mn1=mn1, mn=float(b.mn), S=S, n=len(L), **{k0 + '0': p['pr'][k0] for k0 in STATS}, **{k0 + '1': p['pr'][k0] * r for k0 in STATS}, **{k0: float(b[k0]) for k0 in STATS}))
    return pd.DataFrame(rows)
def report(name, R):
    R = R[R.mn0 >= 20]      # the players books post props for
    print(f"\n{name}: {len(R)} player games (20+ projected minutes), {R.d.nunique()} days. Team rotation total before scaling: mean {R.S.mean():.1f}, 10th to 90th pct {R.S.quantile(.1):.0f} to {R.S.quantile(.9):.0f}")
    ok = True
    for k, a, b, y in [('minutes', 'mn0', 'mn1', 'mn')] + [(s, s + '0', s + '1', s) for s in STATS]:
        e0 = (R[a] - R[y]).abs(); e1 = (R[b] - R[y]).abs(); df = e0 - e1; g = df.groupby(R.g).sum(); t = g.sum() / (g.std(ddof=1) * math.sqrt(len(g)))
        l0 = (R[y] - R[a]).mean(); l1 = (R[y] - R[b]).mean()
        print(f"  {k:8s} miss {e0.mean():.4f} -> {e1.mean():.4f} ({-df.mean():+.4f}, t {t:+.2f}) | player minus model {l0:+.3f} -> {l1:+.3f}")
        if k in ('minutes', 'pts') and not (df.mean() > 0 and t >= 2): ok = False
        if k != 'minutes' and abs(l1) > abs(l0) + 0.05: ok = False
    print('  ->', 'PASS in this season' if ok else 'FAIL in this season'); return ok
if __name__ == '__main__':
    t0 = time.time()
    X27 = pd.read_pickle('/home/claude/cbbreview/data/X.pkl'); d27 = sorted(X27[X27.done & (X27.date >= '2026-11-20')].date.unique())
    R27 = run(2027, X27, d27); R27.to_pickle('p1_2027.pkl'); a = report('This season, Nov 20 on', R27); print(f'{time.time() - t0:.0f}s', flush=True)
    B = pickle.load(open('/home/claude/bench/bench.pkl', 'rb')); X26 = B[2026]; d26 = sorted(X26[X26.done & (X26.date >= '2025-11-20') & (X26.date <= '2026-03-10')].date.unique())[::3]
    R26 = run(2026, X26, d26); R26.to_pickle('p1_2026.pkl'); b = report('2025-26, every third day Nov 20 to Mar 10', R26); print(f'{time.time() - t0:.0f}s')
    print('\nP1:', 'PASS' if a and b else 'FAIL')
