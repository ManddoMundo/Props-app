"""Lab, run by hand (never by the daily job): fits the frozen settings shadows.py reads (shadow_set.json).
  totals2   college totals v2, the shadow challenger to cbb.py's own total (project files 77 and 78). A ridge on the shipped inputs (raw_t, mmt)
            plus eight features built from earlier days only. Trained on 2021-22 to 2025-26, then frozen.
  dist      the college score distribution for the game price lane, fitted by gline_fit.fit on closing lines 2022-23 to 2025-26.
Set-up: the college bench data (notes at the top of cbb_bench.py). Then: python3 shadow_fit.py
It runs a patched copy of cbb.py that also keeps each team's tempo rating as it stood before each game; the live file is not changed."""
import json, os, pickle, re, sys, types
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"; sys.path.insert(0, HERE)
B = "/home/claude/bench/"
import shadows


def bench():
    p = B + "bench_tempo.pkl"
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    s = open(HERE + "cbb.py", encoding="utf-8").read()
    for a, b in (("Pm = np.full((len(g), 7), np.nan)", "Pm = np.full((len(g), 9), np.nan)"),
                 ("Pm[idx, 6] = Ov[Aw] - Dv[Aw]\n", "Pm[idx, 6] = Ov[Aw] - Dv[Aw]; Pm[idx, 7] = T[H]; Pm[idx, 8] = T[Aw]\n"),
                 ('    R["raw_m"] = (R.eh', '    globals().setdefault("TT", {})[int(g.season.iloc[0])] = pd.DataFrame(dict(game_id=g.game_id, tH=Pm[:, 7], tA=Pm[:, 8]))\n    R["raw_m"] = (R.eh')):
        assert s.count(a) == 1, a
        s = s.replace(a, b)
    m = types.ModuleType("cbb"); m.__file__ = HERE + "cbb.py"; sys.modules["cbb"] = m; exec(compile(s, "cbb_patched", "exec"), m.__dict__)
    import cbb_bench
    out = cbb_bench.run(2012, 2027)
    out = {y: X.merge(m.TT[y], on="game_id", how="left") for y, X in out.items()}
    pickle.dump(out, open(p, "wb")); return out


def table():
    out = bench(); rows = []; prev = None
    for y in range(2021, 2028):
        r = shadows.box_rates(B + f"data/box_{y}.parquet"); lg = prev or {c: float(r[c].mean()) for c in shadows.RC}; prev = {c: float(r[c].mean()) for c in shadows.RC}
        if y == 2021: continue
        X = out[y]; X = X[X.done].copy()
        F = shadows.tot_features(X, r, lg); F["season"] = y; F["tot"] = (X.hs + X.as_).values; F["pt"] = X.pt.values; F["game_id"] = X.game_id.values; F["date"] = X.date.values
        for c in ("line", "tline", "to"): F[c] = X[c].values
        F["m"] = X.m.values
        rows.append(F)
        if y == 2026: lg27 = prev
    return pd.concat(rows, ignore_index=True), lg27


def ridge(tr, lam=50.0):
    c = shadows.TF; mu = tr[c].mean(); sd = tr[c].std(); A = ((tr[c] - mu) / sd).values; y0 = float(tr.tot.mean())
    w = np.linalg.solve(A.T @ A + lam * np.eye(len(c)), A.T @ (tr.tot.values - y0)); b = w / sd.values
    return dict(cols=c, b=[float(x) for x in b], a=float(y0 - (b * mu.values).sum()))


if __name__ == "__main__":
    import gline_fit, gline
    D, lg = table(); D = D.dropna(subset=shadows.TF + ["tot"])
    for y in (2024, 2025, 2026, 2027):      # walk-forward check before anything is frozen
        s = ridge(D[D.season < y]); d = D[D.season == y]; q = shadows.tot_apply(s, d)
        g = q - d.to; r = d.tot - d.to; k = (g.abs() >= 3) & (r != 0); w = int(((g > 0) == (r > 0))[k].sum())
        print(y, f"miss shipped {abs(d.pt - d.tot).mean():.3f} v2 {abs(q - d.tot).mean():.3f} | v2 3+ off the opener {w}-{int(k.sum()) - w}")
    tot = ridge(D[D.season <= 2026]); tot["lg"] = lg; tot["trained"] = "2021-22 to 2025-26"; tot["n"] = int((D.season <= 2026).sum())
    L = D[D.line.notna() & D.tline.notna() & D.season.between(2023, 2026)]
    d = pd.DataFrame(dict(season=L.season, m=L.m.astype(float), spr=-L.line.astype(float), tot=L.tot.astype(float), tl=L.tline.astype(float))).reset_index(drop=True)
    gline_fit.KMAX["NBA"] = 10
    f0 = gline_fit.fit(d[d.season < 2026], "NBA"); te = d[d.season == 2026]; dm = gline.Dist(f0["sd"], f0["keys"])      # "NBA": no ties, the same as college
    mu = gline_fit.mids(dm, te.spr.values); dt = gline.Dist(f0["tsd"], None, lo=0, hi=400)
    for w in (3, 7):
        print(f"2025-26 held out: margin within {w} of the close {100 * (abs(te.m - te.spr) <= w).mean():.1f}% actual, {100 * np.mean([dm.pmf(mu[s])[abs(dm.k - s) <= w].sum() for s in te.spr]):.1f}% fitted | "
              f"total within {w} {100 * (abs(te.tot - te.tl) <= w).mean():.1f}% actual, {100 * np.mean([dt.pmf(x)[abs(dt.k - x) <= w].sum() for x in te.tl]):.1f}% fitted")
    f = gline_fit.fit(d, "NBA"); print("dist", {k: v for k, v in f.items()})
    json.dump(dict(totals2=tot, dist={"CBB": f}, fitted="shadow_fit.py, Dec 21, 2026. Frozen: do not refit before the reads in project file 78."), open(HERE + "shadow_set.json", "w"), indent=1)
    print("wrote shadow_set.json", tot["n"], "games")
