"""NFL game bench, test T1 (project file 65, amendment 1): totals at the first line of the week.
The shipped points model's total against nfelo's opening total, 2.0 or more points off, the model's side at the opener.
No club off a Monday game. Pass: 52.4% with z of 2.0, 8 of 11 seasons at 50% or better, 52.4% on 2019 to 2025.
Run: python3 -I nfl_t1.py <bench csv from nfl_gbench.py>
"""
import sys, math
import numpy as np, pandas as pd

d = pd.read_csv(sys.argv[1])


def rec(x, line):
    y = x.tot - x[line]; s = x.over[y != 0]; y = y[y != 0]
    w = int((s == (y > 0)).sum()); return w, int(len(y) - w)


def fmt(w, l):
    return "%d-%d (%s)" % (w, l, "none" if w + l == 0 else "%.1f%%, z %.2f" % (100 * w / (w + l), (w - l) / math.sqrt(w + l)))


def run(x, seasons=True):
    x = x[x.top.notna() & x.pt.notna() & x.res.notna()].copy(); x["gap"] = x.pt - x.top; x["over"] = x.gap > 0
    print("  games with an opening total:", len(x), "| model over on", "%.0f%%" % (100 * x.over.mean()), "| model total averages %.1f, opener %.1f, result %.1f" % (x.pt.mean(), x.top.mean(), x.tot.mean()))
    a = x[x.gap.abs() >= 2.0]; p = a[a.mnf == 0]
    print("  every game, 2.0 or more off:", fmt(*rec(a, "top")))
    print("  PRIMARY, no club off a Monday game:", fmt(*rec(p, "top")), "| same sides at the closing total:", fmt(*rec(p[p.tl.notna()], "tl")))
    mv = ((p.tl - p.top) * np.where(p.over, 1, -1)).dropna()
    print("  line then moved toward %d, away %d, average %+.2f points (t %.2f)" % ((mv > 0).sum(), (mv < 0).sum(), mv.mean(), mv.mean() / (mv.std(ddof=1) / math.sqrt(len(mv)))))
    print("  overs:", fmt(*rec(p[p.over], "top")), "| unders:", fmt(*rec(p[~p.over], "top")))
    if seasons:
        ok = 0; W = L = 0
        for S in sorted(p.season.unique()):
            w, l = rec(p[p.season == S], "top"); ok += w >= l and w + l > 0
            if S >= 2019:
                W += w; L += l
            print("    ", S, fmt(w, l))
        print("  seasons at 50%% or better: %d of %d | 2019 to 2025 alone: %s" % (ok, p.season.nunique(), fmt(W, L)))
    for lab, lo, hi in (("under 1", 0, 1), ("1 to 2", 1, 2), ("2 to 3", 2, 3), ("3 to 4.5", 3, 4.5), ("4.5 and up", 4.5, 99)):
        g = x[(x.gap.abs() >= lo) & (x.gap.abs() < hi) & (x.mnf == 0)]; print("    by gap, %s: %s" % (lab, fmt(*rec(g, "top"))))


print("=== T1: totals at the first line, 2015 to 2025")
run(d[(d.season >= 2015) & (d.season <= 2025)])
print("=== T1 holdout: 2026 through the games on file (scored once, too small to decide)")
run(d[d.season == 2026], False)
