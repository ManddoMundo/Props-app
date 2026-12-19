"""NFL game bench, scoring (project file 65: gates G0a and G0b, tests G1a, G1b and G2). Reads the csv nfl_gbench.py wrote.
Run: python3 nfl_gscore.py <bench csv> <pipeline dir>
"""
import sys, math
import numpy as np, pandas as pd

d = pd.read_csv(sys.argv[1]); sys.path.insert(0, sys.argv[2])
import games as G

TEST = (2015, 2025); HOLD = 2026; BE = 110 / 210


def z50(w, l):
    return (w - l) / math.sqrt(w + l) if w + l else float("nan")


def rec(m, side_home, line, res):
    """[wins, losses] for the picked side against a line (home margin terms). Pushes are left out."""
    y = res[m] - line[m]; s = side_home[m]; y, s = y[y != 0], s[y != 0]
    w = int((s == (y > 0)).sum()); return w, int(len(y) - w)


def fmt(w, l):
    return "%d-%d (%.1f%%, z %.2f)" % (w, l, 100 * w / (w + l) if w + l else float("nan"), z50(w, l))


print("=== G0a gate: the shipped ratings, 2015 to 2025, against the closing spread")
t = d[(d.season >= TEST[0]) & (d.season <= TEST[1]) & d.res.notna()]
rows = [dict(pm=r.pm_elo, res=r.res, spr=None if pd.isna(r.spr) else r.spr, pt=r.pt, tot=r.tot, tl=None if pd.isna(r.tl) else r.tl, sd=13.1, season=r.season) for r in t.itertuples()]
b = G.score(rows)
print("  games", b["n"], "| all", b["ats"]["All"], "(documented 1491-1462) | 4.5 or more off", b["ats"]["Strong"], "(documented 232-195) | miss", b["mae"], "close", b["mae_mkt"])

print("=== G0b gate: v2r, 2015 to 2025")
m = t.spr.notna() & t.pm_v2.notna()
for nm, col in (("ratings", "pm_elo"), ("v2r", "pm_v2"), ("v2r early quarterback", "pm_v2o"), ("closing line", "spr")):
    x = t[m]; mae = float(np.mean(np.abs(x.res - x[col])))
    su = float(np.mean(((x[col] > 0) == (x.res > 0))[x.res != 0]))
    a = "" if col == "spr" else fmt(*rec(np.ones(len(x), bool), (x[col] > x.spr).to_numpy(), x.spr.to_numpy(), x.res.to_numpy()))
    print("  %-22s miss %.3f  winner %.1f%%  against the close %s" % (nm, mae, 100 * su, a))
print("  doc 21: v2 + market memory miss 9.99, winner 65.8%, 1526-1427 (51.7%); ratings 10.18; close 9.81")
print("  by season (miss: ratings, v2r, close | v2r against the close):")
folds = 0
for S in range(TEST[0], TEST[1] + 1):
    x = t[m & (t.season == S)]
    me, mv, mc = (float(np.mean(np.abs(x.res - x[c]))) for c in ("pm_elo", "pm_v2", "spr"))
    folds += mv < me
    print("   ", S, len(x), "%.2f %.2f %.2f |" % (me, mv, mc), fmt(*rec(np.ones(len(x), bool), (x.pm_v2 > x.spr).to_numpy(), x.spr.to_numpy(), x.res.to_numpy())))
print("  v2r lower miss than the ratings in", folds, "of 11 seasons")


def g1(name, col, frame, show_seasons=True):
    x = frame[frame.op.notna() & frame[col].notna() & frame.res.notna()].copy()
    gap = x[col] - x.op; side = (gap > 0).to_numpy(); res = x.res.to_numpy(); op = x.op.to_numpy(); cl = x.spr.to_numpy()
    print("  --", name, "| games with an opener:", len(x))
    for lab, mk in (("every game, 2.0 or more off", (gap.abs() >= 2.0).to_numpy()),
                    ("PRIMARY: no club off a Monday game, 2.0 or more off", ((gap.abs() >= 2.0) & (x.mnf == 0)).to_numpy())):
        w, l = rec(mk, side, op, res); wc, lc = rec(mk, side, cl, res)
        mv = (cl - op)[mk] * np.where(side[mk], 1, -1)        # points the line moved toward the pick (home-margin terms: a home pick gains when the close is higher)
        mv = mv[~np.isnan(mv)]
        toward, away_ = int((mv > 0).sum()), int((mv < 0).sum())
        se = float(np.std(mv, ddof=1) / math.sqrt(len(mv))) if len(mv) > 1 else float("nan")
        print("    %s: at the opener %s | same sides at the close %s | line moved toward %d, away %d, average %+.2f points (t %.2f)" % (lab, fmt(w, l), fmt(wc, lc), toward, away_, float(mv.mean()), float(mv.mean()) / se))
    mk = ((gap.abs() >= 2.0) & (x.mnf == 0)).to_numpy()
    if show_seasons:
        ok = 0; W = L = 0
        for S in sorted(x.season.unique()):
            ms = mk & (x.season == S).to_numpy(); w, l = rec(ms, side, op, res); ok += (w >= l) and (w + l > 0)
            if S >= 2019:
                W += w; L += l
            print("      ", S, fmt(w, l))
        print("    seasons at 50%% or better: %d of %d | 2019 to 2025 alone: %s" % (ok, x.season.nunique(), fmt(W, L)))
    for lab, lo, hi in (("under 1", 0, 1), ("1 to 2", 1, 2), ("2 to 3", 2, 3), ("3 to 4.5", 3, 4.5), ("4.5 and up", 4.5, 99)):
        ms = ((gap.abs() >= lo) & (gap.abs() < hi) & (x.mnf == 0)).to_numpy(); print("      by gap, %s: %s" % (lab, fmt(*rec(ms, side, op, res))))
    wk1 = mk & (x.week == 1).to_numpy(); print("      week 1 alone: %s | weeks 2 on: %s" % (fmt(*rec(wk1, side, op, res)), fmt(*rec(mk & ~(x.week == 1).to_numpy(), side, op, res))))


print("=== G1: spreads at the first line (nfelo's opener), 2015 to 2025. Pass: 52.4%, z 2.0, 8 of 11 seasons at 50%+, 52.4% on 2019 to 2025")
g1("G1a the shipped ratings", "pm_elo", t)
g1("G1b v2r with the previous game's quarterbacks", "pm_v2o", t)
print("=== G1 holdout: 2026 through the games on file (scored once, too small to decide)")
h = d[(d.season == HOLD) & d.res.notna()]
g1("G1a the shipped ratings", "pm_elo", h, False)
g1("G1b v2r with the previous game's quarterbacks", "pm_v2o", h, False)
x = h[h.spr.notna() & h.pm_v2.notna()]
print("  2026 at the close: games %d | miss ratings %.2f, v2r %.2f, close %.2f | v2r against the close %s" % (len(x), np.mean(np.abs(x.res - x.pm_elo)), np.mean(np.abs(x.res - x.pm_v2)), np.mean(np.abs(x.res - x.spr)),
      fmt(*rec(np.ones(len(x), bool), (x.pm_v2 > x.spr).to_numpy(), x.spr.to_numpy(), x.res.to_numpy()))))

print("=== G2: unders at the closing total, outdoor games, measured wind 10 to 19 mph, 2014 to 2025. Pass: 52.4%, z 2.0, 52.4% on 2019 to 2025, 8 of 12 seasons at 50%+")
a = d[(d.season >= 2014) & (d.season <= 2025) & d.res.notna() & d.tl.notna() & d.roof.isin(["outdoors", "open"]) & d.wind.notna()]
def und(f):
    y = f.tot - f.tl; y = y[y != 0]; return int((y < 0).sum()), int((y > 0).sum())
band = a[(a.wind >= 10) & (a.wind <= 19)]
print("  outdoor games with a wind reading:", len(a), "| in the band:", len(band), "|", fmt(*und(band)))
ok = 0; W = L = 0
for S in range(2014, 2026):
    w, l = und(band[band.season == S]); ok += w >= l and w + l > 0
    if S >= 2019:
        W += w; L += l
    print("   ", S, "outdoor readings", int((a.season == S).sum()), "|", fmt(w, l))
print("  seasons at 50%% or better: %d of 12 | 2019 to 2025 alone: %s" % (ok, fmt(W, L)))
for lab, lo, hi in (("under 5", 0, 4.99), ("5 to 9", 5, 9.99), ("10 to 14", 10, 14.99), ("15 to 19", 15, 19.99), ("20 and up", 20, 99)):
    print("    wind %s: %s" % (lab, fmt(*und(a[(a.wind >= lo) & (a.wind <= hi)]))))
dm = d[(d.season >= 2014) & (d.season <= 2025) & d.res.notna() & d.tl.notna() & d.roof.isin(["dome", "closed"])]
print("    for scale, domes and closed roofs:", fmt(*und(dm)), "| every game:", fmt(*und(d[(d.season >= 2014) & (d.season <= 2025) & d.res.notna() & d.tl.notna()])))
h2 = d[(d.season == 2026) & d.res.notna() & d.tl.notna() & d.roof.isin(["outdoors", "open"]) & d.wind.notna()]
print("  2026 so far (wind readings are posted late; %d outdoor games have one): band %s" % (len(h2), fmt(*und(h2[(h2.wind >= 10) & (h2.wind <= 19)]))))
