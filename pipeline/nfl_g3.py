"""NFL game bench, test G3a (project file 65): previous-game snap load as an input to v2r.
From stevopotpie/gridline: a club that was on the field for more snaps last week plays a little worse this week.
Input, set before scoring: each club's offensive plus defensive plays in its previous game, less 126 (a usual game), counted only
when that game was 8 or fewer days earlier; home minus away. Added to v2r's inputs, same walk-forward, same penalty rule.
Keep rule (doc 21's): lower margin miss than v2r in at least 8 of 11 seasons. Reported: pooled gain and its t by game week.
Run: python3 nfl_g3.py <data dir> <pipeline dir>
"""
import sys, datetime
import numpy as np, pandas as pd

sys.argv = [sys.argv[0], sys.argv[1], sys.argv[2], "/dev/null"]
import nfl_gbench as B

g, t, q = B.load()
d, _, _ = B.build(g, t, q)
d = d[d.season >= 2006].reset_index(drop=True)
t["team"] = t.posteam.replace(B.NORM); t["opp"] = t.defteam.replace(B.NORM); t["plays"] = t.db + t.ru
off = {(r.game_id, r.team): r.plays for r in t.itertuples()}
last, wl = {}, []
for r in d.itertuples():
    day = datetime.date.fromisoformat(r.day); x = {}
    for tm in (r.home, r.away):
        p = last.get(tm)
        x[tm] = (p[1] - 126.0) if p and (day - p[0]).days <= 8 else 0.0
    wl.append(x[r.home] - x[r.away])
    if r.res == r.res:       # played
        tot = off.get((r.gid, r.home), 0) + off.get((r.gid, r.away), 0)      # both clubs were on the field for every play
        on = {r.home: tot, r.away: tot}
        for tm in (r.home, r.away):
            last[tm] = (day, on[tm])
d["wl"] = wl
print("note: every play has both clubs on the field, so the two clubs of one game leave it with the same count; the input")
print("      differs from zero only when the two clubs come from different games, which is nearly always.")
base, _ = B.fit_predict(d)
B.FEATS = B.FEATS + ["wl"]
cand, log = B.fit_predict(d)
x = base[(base.season >= 2015) & (base.season <= 2025) & base.res.notna() & base.spr.notna()].copy()
x["c"] = cand.loc[x.index, "pm_v2"]
x["g"] = (x.res - x.pm_v2).abs() - (x.res - x.c).abs()
better = 0
for S in range(2015, 2026):
    s = x[x.season == S]; a, b = (s.res - s.pm_v2).abs().mean(), (s.res - s.c).abs().mean(); better += b < a
    print(S, "v2r %.3f  with snap load %.3f  %s" % (a, b, "better" if b < a else "worse"))
wk = x.groupby(["season", "week"]).g.mean()
print("pooled: v2r %.3f, with snap load %.3f, gain %.4f points a game, t by game week %.2f | better in %d of 11 seasons" % (
    (x.res - x.pm_v2).abs().mean(), (x.res - x.c).abs().mean(), x.g.mean(), wk.mean() / (wk.std(ddof=1) / np.sqrt(len(wk))), better))
print("weight on the input in the last fold (points per extra play): %.4f | share of games where it is not zero: %.2f" % (log[-1][5]["wl"], (d.wl != 0).mean()))
h = base[(base.season == 2026) & base.res.notna()]
print("2026 holdout: v2r %.3f, with snap load %.3f" % ((h.res - h.pm_v2).abs().mean(), (h.res - cand.loc[h.index, "pm_v2"]).abs().mean()))
print("KEEP" if better >= 8 else "REJECT", "under the rule (8 of 11 seasons)")
