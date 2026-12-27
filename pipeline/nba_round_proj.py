"""Lab (project file 90, part B). NBA projections built only from what is known before the tip: everyone who dressed (played, or a
coach's decision), the starting five, the live desk's own rotation fill and lineup factors. Who really played is used only afterwards,
to update histories. Settings are fitted on 2024-25. Public box scores only. Writes nba_round_proj.parquet and nba_round_disp.json."""
import sys, json, os
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nba
from common import fit_dispersion, norm, pid_str
if os.environ.get('OLD_FORM'):      # the build before v4.36.0
    nba.CLUB_M = nba.CLUB_P = nba.CLUB_3 = nba.GAP_3 = 1.0; nba.CARRY_P = nba.CARRY_3 = nba.CARRY
D, OUT = nba.D, sys.argv[1] if len(sys.argv) > 1 else "."
B = nba.BASE


def dressed(teams):
    x = pd.concat([pd.read_parquet(f"{D}nba_pb_{y}.parquet") for y in (2025, 2026, 2027)])
    x = x[x.season_type.isin([2, 3, 5]) & x.team_abbreviation.isin(teams) & x.opponent_team_abbreviation.isin(teams)]
    mn = pd.to_numeric(x.minutes, errors="coerce").fillna(0)
    x = x[(mn > 0) | (x.reason.astype(str).str.upper().str.contains("COACH") & (mn == 0))].copy()
    x["pid"] = x.athlete_id.map(pid_str); x["gd"] = x.game_date.astype(str)
    x["pos"] = x.athlete_position_abbreviation.map(lambda p: "G" if p in ("PG", "SG", "G") else ("C" if p == "C" else "F"))
    return x[["game_id", "gd", "season", "team_abbreviation", "opponent_team_abbreviation", "pid", "athlete_display_name", "pos", "starter"]].rename(
        columns={"team_abbreviation": "team", "opponent_team_abbreviation": "opp", "athlete_display_name": "name"})


def walk(d, S0):
    dr = {g: x for g, x in dressed(set(d.team)).groupby("game_id")}
    rows, tr = [], []; S = S0
    keep = ["pid", "name", "pos", "min", "starter", "gd"] + B + nba.SHOT
    for gid, gdf in d.groupby("game_id", sort=False):
        sides = [(t, x.opp.iloc[0], x[keep].to_dict("records")) for t, x in gdf.groupby("team")]; season = int(gdf.season.iloc[0])
        for t, o, _ in sides:
            tr.append(dict(game_id=gid, team=t, opp=o, **S.team_feat(t, o))); pool = []
            for r in dr[gid][dr[gid].team == t].itertuples():
                f = S.player_feat(r.pid, r.pos); L = S.last[r.pid]; ls = bool(L["start"][-1]) if L["start"] else None
                if f["n"] < 1: continue
                st = bool(r.starter) if pd.notna(r.starter) else False
                if st and ls is False: f["m"] *= nba.LINEUP_F["promoted"]
                elif not st and ls: f["m"] *= nba.LINEUP_F["demoted"]
                m5 = list(L["min"])[-5:]; cv = float(np.std(m5) / max(np.mean(m5), 1e-9)) if len(m5) >= 3 else 0.0
                pool.append(dict(game_id=gid, team=t, opp=o, season=season, gd=r.gd, pid=r.pid, name=r.name, pos=r.pos, st=st, cv=cv, **f))
            cum = 0.0
            for z in sorted(pool, key=lambda z: (not z["st"], -z["m"])):
                if cum >= nba.ROT_T_NEWS and not z["st"]: continue
                cum += z["m"]; rows.append(z)
        for t, o, rr in sides: S.update(season, t, o, rr)
    return pd.DataFrame(rows), pd.DataFrame(tr)


def main():
    d = nba.load(); t0 = d[d.season == 2025]
    pri = {p: {k: x[k].sum() / x["min"].sum() for k in B} for p, x in t0.groupby("pos")}
    lg = {k: float(t0.groupby(["game_id", "team"])[k].sum().mean()) for k in B}; tot = lambda x, c: float(x[c].sum())
    spri = {p: dict(v2=tot(x, "a2") / tot(x, "min"), v3=tot(x, "a3") / tot(x, "min"), vf=tot(x, "fa") / tot(x, "min"), p2=tot(x, "m2") / tot(x, "a2"),
                    p3=tot(x, "m3") / tot(x, "a3"), pf=tot(x, "fm") / tot(x, "fa")) for p, x in t0.groupby("pos")}
    pr, tr = walk(d, nba.State(pri, lg, spri))
    y = d[["game_id", "pid", "min"] + B].rename(columns={"min": "y_min"})
    pr = pr.merge(y, on=["game_id", "pid"], how="left")
    first = pd.Timestamp(pr[pr.season == 2025].gd.min()) + pd.Timedelta(days=21); fit = (pr.season == 2025) & (pr.gd > str(first)[:10])
    M = dict(bm=.8, bs={k: .5 for k in B}, cal={}); ok = lambda x: (x.mn >= 15) & x.y_min.notna()
    x = nba.project(pr[fit], tr, M); m = ok(x); M["cal"] = {k: float(x.loc[m, k].sum() / x.loc[m, "mu_" + k].sum()) for k in B}
    x = nba.project(pr[fit], tr, M); m = ok(x); M["lin"] = {k: [float(v) for v in np.polyfit(x.loc[m, "mu_" + k], x.loc[m, k], 1)[::-1]] for k in B}
    x = nba.project(pr[fit], tr, M); m = ok(x); disp = {k: list(map(float, fit_dispersion(x.loc[m, "mu_" + k], x.loc[m, k]))) for k in B}
    o = nba.project(pr[pr.season >= 2026], tr, M); o["key"] = o.name.map(norm); m = ok(o)
    print("test rows", int(m.sum()), "miss", {k: round(float(np.abs(o.loc[m, k] - o.loc[m, "mu_" + k]).mean()), 3) for k in B}, "minutes", round(float(np.abs(o.loc[m, "y_min"] - o.loc[m, "mn"]).mean()), 3))
    o[["game_id", "gd", "season", "team", "pid", "key", "mn", "n", "cv", "y_min"] + B + ["mu_" + k for k in B]].to_parquet(f"{OUT}/nba_round_proj.parquet")
    json.dump(disp, open(f"{OUT}/nba_round_disp.json", "w"))


if __name__ == "__main__":
    main()
