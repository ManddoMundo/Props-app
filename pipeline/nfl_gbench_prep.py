"""NFL game bench, step 1: boil the play-by-play files down to two small tables.

  team_game.csv  one row per club per game: dropbacks, pass EPA, rushes, rush EPA (offense; the defense is the opponent's row)
  qb_game.csv    one row per quarterback per game: dropbacks and EPA on them (nflfastR's primary player on a dropback)

Reads data/pbp_<season>.parquet (nflverse-data release "pbp"). Regular season and playoffs. Kneels, spikes and two-point
tries are left out. Run: python3 -I nfl_gbench_prep.py <data dir>
"""
import sys, pandas as pd

D = sys.argv[1].rstrip("/") + "/"
COLS = ["game_id", "season", "week", "posteam", "defteam", "epa", "qb_dropback", "rush", "pass", "qb_kneel", "qb_spike", "two_point_attempt", "id"]
T, Q = [], []
for y in range(2006, 2027):
    p = pd.read_parquet(D + f"pbp_{y}.parquet", columns=COLS)
    p = p[p.epa.notna() & p.posteam.notna() & (p.qb_kneel != 1) & (p.qb_spike != 1) & (p.two_point_attempt != 1)]
    p = p[(p["pass"] == 1) | (p.rush == 1)]
    p["db"] = (p.qb_dropback == 1).astype(int); p["ru"] = 1 - p.db
    p["epa_db"] = p.epa * p.db; p["epa_ru"] = p.epa * p.ru
    t = p.groupby(["game_id", "season", "week", "posteam", "defteam"], as_index=False).agg(db=("db", "sum"), epa_db=("epa_db", "sum"), ru=("ru", "sum"), epa_ru=("epa_ru", "sum"))
    T.append(t)
    q = p[(p.db == 1) & p.id.notna()].groupby(["game_id", "season", "week", "posteam", "defteam", "id"], as_index=False).agg(db=("db", "sum"), epa=("epa", "sum"))
    Q.append(q)
    print(y, len(t), len(q), flush=True)
pd.concat(T).to_csv(D + "team_game.csv", index=False)
pd.concat(Q).to_csv(D + "qb_game.csv", index=False)
print("done")
