"""Test P1 (project file 65), the public half: find the surprise game-day scratches. No prices, no results are read here.

A trigger: a WR, TE or RB whose weekly roster status is INA (game-day inactive), who was not listed Out or Doubtful on that
week's injury report, and who had SHARE or more of his club's targets over his previous 3 games for that club (reaching
into the season before early in the year, as the rule's authors do; at least 2 games). One row per trigger; the price
half groups them by club and game.

Files (nflverse-data releases): stats_player_week_<y>.csv as pw_<y>.csv, roster_weekly_<y>.parquet as roster_<y>.parquet,
injuries_<y>.parquet as inj_<y>.parquet.   Run: python3 -I nfl_p1_triggers.py <data dir> [last day YYYY-MM-DD for the newest season]
"""
import sys
import pandas as pd

D = sys.argv[1].rstrip("/") + "/"
SEASONS = (2025, 2026)
POS = ("WR", "TE", "RB")


def triggers(season, share=0.10):
    pw = pd.concat([pd.read_csv(D + f"pw_{y}.csv", low_memory=False) for y in (season - 1, season)])
    pw = pw[["player_id", "player_display_name", "position", "season", "week", "team", "targets", "game_id"]].copy(); pw["targets"] = pw.targets.fillna(0)
    pw["t"] = (pw.season - season) * 100 + pw.week          # one clock across the two seasons: last season's weeks are negative
    tt = pw.groupby(["team", "t"]).targets.sum()
    ro = pd.read_parquet(D + f"roster_{season}.parquet"); inj = pd.read_parquet(D + f"inj_{season}.parquet")
    known = set(map(tuple, inj[inj.report_status.isin(["Out", "Doubtful"])][["week", "team", "gsis_id"]].to_numpy()))
    ina = ro[(ro.status == "INA") & ro.position.isin(POS) & ro.gsis_id.notna()]
    by = {k: v.sort_values("t") for k, v in pw.groupby("player_id")}
    out = []
    for r in ina.itertuples():
        if (r.week, r.team, r.gsis_id) in known:
            continue
        h = by.get(r.gsis_id)
        if h is None:
            continue
        h = h[(h.t < r.week) & (h.team == r.team)].tail(3)
        if len(h) < 2:
            continue
        den = sum(tt.get((r.team, w), 0) for w in h.t)
        sh = float(h.targets.sum() / den) if den else 0.0
        if sh >= share:
            out.append(dict(season=season, week=int(r.week), team=r.team, gsis_id=r.gsis_id, name=r.full_name, pos=r.position, share=round(sh, 3),
                            weeks_since=int(r.week - h.t.max()) if h.t.max() > 0 else 99, game_type=r.game_type))
    return pd.DataFrame(out)


if __name__ == "__main__":
    last = sys.argv[2] if len(sys.argv) > 2 else None
    g = pd.read_csv(D + "games.csv", low_memory=False)
    for S in SEASONS:
        for sh in (0.10, 0.15):
            t = triggers(S, sh)
            if last and S == max(SEASONS) and len(t):
                wk = g[(g.season == S) & (g.gameday <= last)].week.max(); t = t[t.week <= wk]
            tg = t.drop_duplicates(["week", "team"]) if len(t) else t
            print(S, "share %.0f%%:" % (100 * sh), len(t), "players in", len(tg), "club-games | last played more than 3 weeks before:", int((t.weeks_since > 3).sum()) if len(t) else 0,
                  "| by position", t.pos.value_counts().to_dict() if len(t) else {})
