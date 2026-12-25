"""Fair Line lab: NFL loop, price round 1 (project file 87). READ ONLY. Counts and averages only.
The books' fair chance at their most common line, moved by how far the frozen loop model sits from that line.
  M0 market only: over chance = logistic(a + c*logit(fair))
  V1: logit(fair) + b*z      V2: a + logit(fair) + b*z      V3: a + c*logit(fair) + b*z      z = (our 50/50 number - line)/sqrt(line)
Fitted market by market. Chosen by log loss on 2025, weeks 5 on, each week priced by a fit on earlier 2025 weeks. Then fitted on
all of 2025, frozen, and scored once on 2026.
Bet: best price at that line among the seven books, one side a prop, when chance x price - 1 is 2% or more. 2% was set in advance.
Rule set before the run. PASS for a market or for all together: on 2026, 100 or more bets, return above zero in 95% of week
resamples, better log loss than the fair price, a better return than M0's bets, and 2025 (walked forward) above zero as well.
Known before this was written: receptions showed pull in both seasons at the plain read, so a receptions pass is part hindsight.
Run: python3 nfl_loop_price.py <pred.parquet> <closing folder> <games.csv>
"""
import os, sys
import numpy as np, pandas as pd
from nfl_loop_read import read_day, norm, Y
V = {"M0": (1, 1, 0), "V1": (0, 0, 1), "V2": (1, 0, 1), "V3": (1, 1, 1)}      # which of a, c, b are free (else 0, 1, 0)
LG = lambda p: np.log(p / (1 - p)); SG = lambda x: 1 / (1 + np.exp(-x)); MINEV = .02


def table():
    d = pd.read_parquet(sys.argv[1]); H = sys.argv[2].rstrip("/") + "/"; g = pd.read_csv(sys.argv[3], low_memory=False)
    d = d[d.played & d.season.isin([2025, 2026])].copy(); d["day"] = d.game_id.map(dict(zip(g.game_id, g.gameday))); d["k"] = d.name.map(norm); R = []
    for dy, x in d.groupby("day"):
        if not os.path.exists(H + f"NFL_{dy}.txt"):
            continue
        x = x.drop_duplicates("k", keep=False).set_index("k")
        for (nm, mk), v in read_day(H + f"NFL_{dy}.txt").items():
            if nm not in x.index or len(v) < 2 or not (x.loc[nm, "new_" + mk] == x.loc[nm, "new_" + mk]):
                continue
            r = x.loc[nm]; ln = [a[0] for a in v]; mid = float(np.median(ln)); line = sorted(set(ln), key=lambda l: (-ln.count(l), abs(l - mid), l))[0]
            at = [a for a in v if a[0] == line]
            if len(at) < 2 or line <= 0 or r[Y[mk]] == line:
                continue
            f = np.mean([(1 / o) / (1 / o + 1 / u) for _, o, u in at])
            R.append((r.season, r.week, mk, line, f, max(a[1] for a in at), max(a[2] for a in at), (r["new_" + mk] - line) / line ** .5, float(r[Y[mk]] > line)))
    return pd.DataFrame(R, columns=["season", "week", "mk", "line", "fair", "bo", "bu", "z", "w"])


def fit(x, v, ridge=20.):
    free = np.array(V[v], bool); sc = x.z.std() or 1.; X = np.c_[np.ones(len(x)), LG(x.fair), x.z / sc]; t0 = np.array([0., 1., 0.]); t = t0.copy()
    for _ in range(25):
        p = SG(X @ t); G = X.T @ (x.w.values - p) - np.array([1, ridge, 1]) * (t - t0); Hs = (X * (p * (1 - p))[:, None]).T @ X + np.diag([1, ridge, 1])
        st = np.zeros(3); st[free] = np.linalg.solve(Hs[np.ix_(free, free)], G[free]); t = t + st
    return t * np.array([1, 1, 1 / sc])


def pred(x, t):
    return np.clip(SG(np.c_[np.ones(len(x)), LG(x.fair), x.z] @ t), .02, .98)


def ll(w, p):
    return -(w * np.log(p) + (1 - w) * np.log(1 - p))


def bets(x, p):
    eo, eu = p * x.bo - 1, (1 - p) * x.bu - 1; ov = eo >= eu; ev = np.maximum(eo, eu); u = np.where(ov, np.where(x.w == 1, x.bo - 1, -1), np.where(x.w == 0, x.bu - 1, -1))
    return pd.DataFrame(dict(u=u, ev=ev, ov=ov, wk=x.week, mk=x.mk), index=x.index)[ev >= MINEV]


def line_(name, x, p, seed=1):
    b = bets(x, p); gain = pd.Series(ll(x.w, x.fair) - ll(x.w, p), index=x.index); wk = gain.groupby(x.week).sum(); t = wk.sum() / np.sqrt(((wk - wk.mean()) ** 2).sum())
    if not len(b):
        print(f"| {name} | {len(x)} | {1000*gain.mean():+.2f} ({t:.2f}) | 0 | | | |"); return dict(n=0, r=0, up=0, g=gain.mean())
    w = b.groupby("wk").u.agg(["sum", "count"]).values; rng = np.random.default_rng(seed); ix = rng.integers(0, len(w), (4000, len(w))); s = w[ix].sum(1); up = (s[:, 0] > 0).mean()
    print(f"| {name} | {len(x)} | {1000*gain.mean():+.2f} ({t:.2f}) | {int((b.u>0).sum())}-{int((b.u<0).sum())} | {100*b.u.mean():+.1f}% (said {100*b.ev.mean():+.1f}%) | {100*up:.0f}% | {int(b.ov.sum())} |")
    return dict(n=len(b), r=b.u.mean(), up=up, g=gain.mean())


def main():
    t = table(); a, z = t[t.season == 2025], t[t.season == 2026]; print(f"props: 2025 {len(a)}, 2026 {len(z)}")
    blind = lambda x: 100 * np.r_[np.where(x.w == 1, x.bo - 1, -1), np.where(x.w == 0, x.bu - 1, -1)].mean()
    print("every side bet blind at the best price:", " ".join(f"{m} {blind(a[a.mk==m]):+.1f}%/{blind(z[z.mk==m]):+.1f}%" for m in Y))
    HD = "\n| | Props | Log loss gain on fair x1000 (t) | Record | Return a unit | Above zero | Overs |\n|---|---|---|---|---|---|---|"
    P = {v: pd.Series(np.nan, index=a.index) for v in V}; te = a.week >= 5
    for m in Y:
        for w in sorted(a.week[te].unique()):
            tr, e = a[(a.mk == m) & (a.week < w)], a[(a.mk == m) & (a.week == w)]
            for v in V:
                if len(e): P[v][e.index] = pred(e, fit(tr, v))
    print("\n2025, walked forward, week 5 on" + HD); A = a[te]
    for v in V: line_(v, A, P[v][te])
    best = min(("V1", "V2", "V3"), key=lambda v: ll(A.w, P[v][te]).mean()); print("\nchosen on 2025:", best); D = {}
    print("\n2025 by market, " + best + HD)
    for m in Y: q = A.mk == m; D[m] = line_(m, A[q], P[best][te][q])
    D["all"] = line_("all", A, P[best][te]); F = {v: pd.Series(np.nan, index=z.index) for v in (best, "M0")}
    for m in Y:
        for v in F:
            c = fit(a[a.mk == m], v); F[v][z.index[z.mk == m]] = pred(z[z.mk == m], c)
            if v == best: print(f"frozen {m}: a {c[0]:+.3f} c {c[1]:.3f} b {c[2]:+.3f}")
    print("\n2026, scored once" + HD); E, M = {}, {}
    for m in list(Y) + ["all"]:
        q = z.mk == m if m != "all" else z.mk == z.mk
        E[m] = line_(m + " " + best, z[q], F[best][q]); M[m] = line_(m + " market only", z[q], F["M0"][q])
    print()
    for m, e in E.items():
        ok = e["n"] >= 100 and e["up"] >= .95 and e["g"] > 0 and e["r"] > M[m]["r"] and D[m]["r"] > 0
        print(f"{m}: {'PASS' if ok else 'FAIL'}")


if __name__ == "__main__":
    main()
