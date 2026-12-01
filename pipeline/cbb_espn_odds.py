# Pulls past college basketball lines from ESPN's public odds archive for the seasons named on the command line.
# Runs inside GitHub (this needs the open internet). No key, no Odds API credits.
# Output: data/cbb/espn_odds_<season>.jsonl.gz, one line per game: {"game_id":..., "items":[trimmed odds blocks]}
# usage: python3 cbb_espn_odds.py 2025 2024
import sys, os, io, json, gzip, time
from concurrent.futures import ThreadPoolExecutor
import requests, pandas as pd
SCHED="https://raw.githubusercontent.com/sportsdataverse/hoopR-mbb-data/main/mbb/schedules/parquet/mbb_schedule_{}.parquet"
ODDS=("https://sports.core.api.espn.com/v2/sports/basketball/leagues/mens-college-basketball/"
      "events/{id}/competitions/{id}/odds?limit=50")
DROP={"$ref","links","logos","team","logo","href"}
BUDGET_MIN=float(os.environ.get("CBB_MINUTES","75"))
S=requests.Session(); S.headers["User-Agent"]="Mozilla/5.0 (fair-line lab)"
def trim(x):
    if isinstance(x,dict): return {k:trim(v) for k,v in x.items() if k not in DROP}
    if isinstance(x,list): return [trim(v) for v in x]
    return x
def one(gid,deadline):
    if time.time()>deadline: return gid,None,"time"
    for k in range(4):
        try:
            r=S.get(ODDS.format(id=gid),timeout=30)
            if r.status_code==200: return gid,trim(r.json().get("items",[])),"ok"
            if r.status_code==404: return gid,[],"none"
        except Exception: pass
        time.sleep(1.5*(k+1))
    return gid,None,"fail"
def season(y):
    os.makedirs("data/cbb",exist_ok=True); out=f"data/cbb/espn_odds_{y}.jsonl.gz"; done={}
    if os.path.exists(out):
        with gzip.open(out,"rt") as f:
            for l in f:
                try: d=json.loads(l); done[d["game_id"]]=d
                except Exception: pass
    s=pd.read_parquet(io.BytesIO(requests.get(SCHED.format(y),timeout=120).content))
    s=s.drop_duplicates("game_id")
    # Division I = 15 or more games on the full schedule (played or not), so a season in progress works too
    cnt=pd.concat([s.home_id,s.away_id]).astype(int).value_counts(); d1=set(cnt[cnt>=15].index)
    s=s[s.status_type_completed==True]
    s=s[s.home_id.astype(int).isin(d1)&s.away_id.astype(int).isin(d1)]
    ids=[int(g) for g in s.game_id if int(g) not in done]
    deadline=time.time()+BUDGET_MIN*60; st={"ok":0,"none":0,"fail":0,"time":0}
    with ThreadPoolExecutor(12) as ex:
        for gid,items,why in ex.map(lambda g:one(g,deadline),ids):
            st[why]+=1
            if items is not None: done[gid]={"game_id":gid,"items":items}
    with gzip.open(out,"wt") as f:
        for d in done.values(): f.write(json.dumps(d,separators=(",",":"))+"\n")
    with_lines=sum(1 for d in done.values() if d["items"])
    sample=next((d for d in done.values() if d["items"]),None)
    return {"season":y,"games_wanted":int(len(s)),"saved":len(done),"with_lines":with_lines,"this_run":st,"sample":sample}
if __name__=="__main__":
    status=[season(int(a)) for a in sys.argv[1:]]
    json.dump(status,open("data/cbb/espn_odds_status.json","w"),indent=1)
    for s in status: print({k:v for k,v in s.items() if k!="sample"})
