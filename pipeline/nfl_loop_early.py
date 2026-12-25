"""Fair Line lab: NFL loop, price round 2 (project file 87): prices about three days before the game (30 hours for midweek games).
READ ONLY, counts and averages only. The same frozen build, rebuilt without the injury report and with the previous game's quarterback.
Same blend, choice on 2025 and single score on 2026 as nfl_loop_price.py. Games where the club's starter then changed are left out,
because the closing spread and total the model reads would carry that news.
Rule set before the run. PASS needs all of round 1's rule AND the books' middle line moving toward the bets by the close, t of 2.0 or
more by week, on 2026. File 56 failed an older model on these same early prices; this is a second look at them.
Run: python3 nfl_loop_early.py <early pred.parquet> <early folder> <closing folder> <games.csv>
"""
import sys, os
import numpy as np, pandas as pd
import nfl_loop_price as Q
from nfl_loop_read import read_day, norm, Y


def main():
    pf, ef, cf, gf = sys.argv[1:5]; tmp = pf + ".same"; d = pd.read_parquet(pf); d = d[d.qbsame == 1]; d.to_parquet(tmp)
    sys.argv = [sys.argv[0], tmp, ef, gf]; Q.main()
    # line move, 2026, on the bets the frozen blend makes
    t = Q.table(); a, z = t[t.season == 2025], t[t.season == 2026]
    te = a[a.week >= 5]; P = {v: pd.Series(np.nan, index=te.index) for v in ("V1", "V2", "V3")}
    for m in Y:
        for w in sorted(te.week.unique()):
            e = te[(te.mk == m) & (te.week == w)]
            for v in P:
                if len(e): P[v][e.index] = Q.pred(e, Q.fit(a[(a.mk == m) & (a.week < w)], v))
    best = min(P, key=lambda v: Q.ll(te.w, P[v]).mean())
    g = pd.read_csv(gf, low_memory=False); d = d[d.played & (d.season == 2026)].copy(); d["day"] = d.game_id.map(dict(zip(g.game_id, g.gameday))); d["k"] = d.name.map(norm)
    C = []
    for dy, x in d.groupby("day"):
        if not (os.path.exists(f"{ef}/NFL_{dy}.txt") and os.path.exists(f"{cf}/NFL_{dy}.txt")): continue
        x = x.drop_duplicates("k", keep=False).set_index("k"); E, K = read_day(f"{ef}/NFL_{dy}.txt"), read_day(f"{cf}/NFL_{dy}.txt")
        for (nm, mk), v in E.items():
            if nm not in x.index or (nm, mk) not in K or len(v) < 2: continue
            n = x.loc[nm, "new_" + mk]
            if n != n: continue
            ln = [q[0] for q in v]; mid = float(np.median(ln)); line = sorted(set(ln), key=lambda l: (-ln.count(l), abs(l - mid), l))[0]; at = [q for q in v if q[0] == line]
            if len(at) < 2 or line <= 0: continue
            C.append((x.loc[nm, "week"], mk, line, np.mean([(1 / o) / (1 / o + 1 / u) for _, o, u in at]), max(q[1] for q in at), max(q[2] for q in at), (n - line) / line ** .5, 0., (float(np.median([q[0] for q in K[(nm, mk)]])) - mid) / mid))
    c = pd.DataFrame(C, columns=["week", "mk", "line", "fair", "bo", "bu", "z", "w", "mv"]); p = pd.Series(np.nan, index=c.index)
    for m in Y: p[c.mk == m] = Q.pred(c[c.mk == m], Q.fit(a[a.mk == m], best))
    b = Q.bets(c, p); mv = c.mv[b.index] * np.where(b.ov, 1, -1); w = mv.groupby(b.wk).sum(); s = np.sqrt(((w - w.mean()) ** 2).sum())
    print(f"\nLine move on 2026 bets: {len(b)} bets, toward {int((mv>0).sum())}, against {int((mv<0).sum())}, average {100*mv.mean():+.2f}% of the line, t {w.sum()/s:.2f}")
    print("Our number against the early line, all props: line moved toward us on", f"{int((np.sign(c.mv)*np.sign(c.z)>0).sum())}, away on {int((np.sign(c.mv)*np.sign(c.z)<0).sum())}")


if __name__ == "__main__":
    main()
