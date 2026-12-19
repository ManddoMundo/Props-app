# Fair Line college lab bench (project docs 61 and 63). LAB ONLY: never run by the daily job, reads no books, saves nothing to the repo.
# Rebuilt on Dec 19, 2026 after the first lab's scripts were lost with their workspace. Kept here so that does not happen again.
# What it is: cbb.py's own engine (season_run, roster_shifts, miss_feats, second_stage) chained season by season from 2011-12 with the
# frozen settings, so every past game has the number the frozen model would have given it from earlier games only.
# Set-up, from a clean workspace with this pipeline folder at /home/claude/props/src:
#   1. mkdir -p /home/claude/bench/data; for each season y in 2012..2027 download from
#      https://raw.githubusercontent.com/sportsdataverse/hoopR-mbb-data/main/mbb/ the three files schedules/parquet/mbb_schedule_y.parquet,
#      team_box/parquet/team_box_y.parquet, player_box/parquet/player_box_y.parquet as data/sched_y.parquet, data/box_y.parquet, data/pbox_y.parquet
#   2. lines: copy data/cbb/espn_odds_2024.jsonl.gz and espn_odds_2025.jsonl.gz from the cbb-lab branch into /home/claude/bench/;
#      python3 cbb_bench_pull.py 2022, 2023 and 2026 (ESPN's closing and opening numbers from the public hoopR raw game files, about 3 minutes each)
#   3. python3 cbb_bench.py            (about 4 minutes; writes bench.pkl and seeds_2027.pkl)
#   4. python3 cbb_bench_gate.py       (the gate: 2025-26 average miss within 0.05 of 8.85; on Dec 19 it was 8.859 against the close's 8.854)
#   5. python3 cbb_bench_cand.py       (candidates S1, S2 and the first-line counts); python3 cbb_bench_p1.py (player candidate P1, slow)
# Known gaps to the frozen model: the roster inputs are rebuilt from box scores and differ a little in scale from the frozen ones
# (frozen is about 0.82 x rebuilt + 1.15), and the second-stage settings are the frozen ones, which were fitted through 2025-26.
# This season's chained number misses by 0.03 more than the live model, so the holdout is scored on the live model's own table when it is on hand.
# From v4.28.0 cbb.py applies the favourite-size curve; the frozen 3.0 number is then column p0 and the candidates below are scored against it.
# Rebuilt college bench (doc 61, step 0): cbb.py's own engine chained season by season from 2011-12, frozen settings throughout.
import sys, os, json, gzip, pickle, time
sys.path.insert(0, '/home/claude/props/src'); os.environ['CBB_NOW'] = '2026-12-19T11:30'
import cbb, numpy as np, pandas as pd
D = '/home/claude/bench/data/'; st0 = cbb.load_state()

def lines_for(y):
    L = {}
    if y in (2024, 2025):
        for ln in gzip.open(f'/home/claude/bench/espn_odds_{y}.jsonl.gz', 'rt'):
            r = json.loads(ln); its = [i for i in r.get('items', []) if not any(s in str((i.get('provider') or {}).get('name', '')).lower() for s in cbb._SKIP_PROV)]
            its.sort(key=lambda i: (i.get('provider') or {}).get('priority', 99))
            for it in its:
                h = it.get('homeTeamOdds') or {}; a = it.get('awayTeamOdds') or {}
                g = lambda side, k: cbb._fnum(((side.get(k) or {}).get('pointSpread') or {}).get('american'))
                hc, ac, ho, ao = g(h, 'close'), g(a, 'close'), g(h, 'open'), g(a, 'open')
                if hc is None and ac is not None: hc = -ac
                if ho is None and ao is not None: ho = -ao
                if hc is None or abs(hc) > 60: continue
                tt = lambda k: cbb._fnum(str(((it.get(k) or {}).get('total') or {}).get('american', '')).lstrip('ou')) if isinstance(it.get(k), dict) else None
                L[int(r['game_id'])] = dict(s=hc, t=cbb._fnum(it.get('overUnder')), so=ho, to=tt('open'), hml=h.get('moneyLine'), aml=a.get('moneyLine'), b=(it.get('provider') or {}).get('name')); break
    elif os.path.exists(D + f'raw_lines_{y}.json'):
        for k, v in json.load(open(D + f'raw_lines_{y}.json')).items():
            s = v['sc'] if v.get('sc') is not None else v.get('s')
            if s is None or abs(s) > 60: continue
            L[int(k)] = dict(s=float(s), t=v['tc'] if v.get('tc') is not None else v.get('t'), so=v.get('so'), to=v.get('to'), hml=v.get('hml'), aml=v.get('aml'), b=v.get('prov'))
    elif y == 2027:
        L = {k: dict(v) for k, v in cbb.load_lines().items()}
    # a line whose spread and moneyline name different favourites is a bad row (docs 28, 30): drop it
    bad = [k for k, v in L.items() if v.get('hml') is not None and v.get('aml') is not None and v['s'] != 0 and abs(v['s']) >= 1.5 and ((v['s'] < 0) != (v['hml'] < v['aml']))]
    for k in bad: L.pop(k)
    return L, len(bad)

def players_of(pb):
    """What roster_shifts needs about last season: {pid: [team, minutes, gs per 40, his team's gs per 40, minutes a game]} and each team's minutes."""
    p = pb[pb.minutes > 0]; tm = p.groupby('team_id').agg(mn=('minutes', 'sum'), gs=('gs', 'sum'))
    a = p.sort_values('date').groupby('pid').agg(team=('team_id', 'last'), mn=('minutes', 'sum'), gs=('gs', 'sum'), n=('game_id', 'nunique'))
    PL = {}
    for pid, r in a.iterrows():
        t = int(r.team); tr = tm.loc[t]
        PL[int(pid)] = [t, float(r.mn), float(40 * r.gs / max(r.mn, 1)), float(40 * tr.gs / max(tr.mn, 1)), float(r.mn / max(r.n, 1))]
    return PL, {int(t): float(v) for t, v in tm.mn.items()}

def run(y0=2012, y1=2027, verbose=True):
    s1 = dict(O={}, D={}, T={}, HC={}, mu_prev=102.0, muT_prev=67.0, lg3_prev=0.345, lgft_prev=0.70, h_hist=[3.2]); s2 = json.loads(json.dumps(s1))
    PL, TM = {}, {}; out = {}
    for y in range(y0, y1 + 1):
        t0 = time.time(); cbb.SEASON = y
        g = cbb.build_games(D + f'sched_{y}.parquet', D + f'box_{y}.parquet', today='2100-01-01' if y < 2027 else None); g['season'] = y
        pb = cbb.load_pbox(D + f'pbox_{y}.parquet')
        st = dict(st0); st['players'] = PL; st['tmin'] = TM; st['p1'] = {t: [s1['O'][t], s1['D'][t]] for t in s1['O']}
        R1, now1 = cbb.season_run(g, st, s1)
        sh = cbb.roster_shifts(pb, st, now1) if PL else None
        if sh and os.environ.get('S3'): sh = {t: (v[0], v[1], v[2] - pd.Timedelta(days=1)) for t, v in sh.items()}      # S3 ceiling: the roster known before game one
        R, now = cbb.season_run(g, st, s2, shift=sh)
        lines, nbad = lines_for(y); played, nxt = cbb.miss_feats(pb)
        X, _, _ = cbb.second_stage(g, R, st, lines, played, nxt)
        for c in ('so', 'to'): X[c] = pd.to_numeric(X.game_id.map(lambda i: (lines.get(i) or {}).get(c)), errors='coerce')
        out[y] = X
        fin = g[g.done & (g.poss > 40)]; sh8 = fin[['hm3', 'ha3', 'hfm', 'hfa', 'am3', 'aa3', 'afm', 'afa']].dropna()
        def nxt_seed(s, nw):
            l3 = (sh8.hm3.sum() + sh8.am3.sum() + 3000 * s['lg3_prev']) / (sh8.ha3.sum() + sh8.aa3.sum() + 3000); lf = (sh8.hfm.sum() + sh8.afm.sum() + 3000 * s['lgft_prev']) / (sh8.hfa.sum() + sh8.afa.sum() + 3000)
            return dict(O={int(t): float(nw['O'][i]) for t, i in nw['ix'].items()}, D={int(t): float(nw['D'][i]) for t, i in nw['ix'].items()}, T={int(t): float(nw['T'][i]) for t, i in nw['ix'].items()},
                        HC={int(t): float(nw['HC'][i]) for t, i in nw['ix'].items()}, mu_prev=nw['mu'], muT_prev=nw['muT'], lg3_prev=float(l3), lgft_prev=float(lf), h_hist=s['h_hist'] + [nw['h']])
        if y < 2027: s1n, s2n = nxt_seed(s1, now1), nxt_seed(s2, now); PLn, TMn = players_of(pb)
        d = X[X.done]; dl = d[d.line.notna()]
        if verbose: print(y, f"games {len(d)} miss raw {abs(d.raw_m - d.m).mean():.3f} model {abs(d.p - d.m).mean():.3f}" + (f" | lined {len(dl)} model {abs(dl.p - dl.m).mean():.3f} close {abs(-dl.line - dl.m).mean():.3f} bad rows {nbad}" if len(dl) else "") + f" | {time.time() - t0:.0f}s", flush=True)
        if y < 2027: s1, s2, PL, TM = s1n, s2n, PLn, TMn
        if y == 2026: pickle.dump(dict(s1=s1, s2=s2, PL=PL, TM=TM), open('/home/claude/bench/seeds_2027' + ('_s3' if os.environ.get('S3') else '') + '.pkl', 'wb'))
    pickle.dump(out, open('/home/claude/bench/bench' + ('_s3' if os.environ.get('S3') else '') + '.pkl', 'wb'))
    return out

if __name__ == '__main__':
    run(int(sys.argv[1]) if len(sys.argv) > 1 else 2012, int(sys.argv[2]) if len(sys.argv) > 2 else 2027)
