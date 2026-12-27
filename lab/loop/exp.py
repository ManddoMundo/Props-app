import pickle,json,numpy as np,pandas as pd,sys
sys.path.insert(0,'/home/claude/props-app/pipeline');from common import fit_dispersion,norm
P0,P,G,M=pickle.load(open('final.pkl','rb'));B=['pts','reb','ast','fg3']
nm=pd.concat([pd.read_parquet(f'/home/claude/props/data/nba_pb_{y}.parquet',columns=['athlete_id','athlete_display_name']) for y in(2025,2026,2027)]).drop_duplicates('athlete_id')
from common import pid_str
N={pid_str(a):norm(n) for a,n in zip(nm.athlete_id,nm.athlete_display_name)}
for n,p in(('old',P0),('new',P)):
    q=p[(p.season==2025)&(p.mn>=15)&p.y_min.notna()];json.dump({k:list(map(float,fit_dispersion(q['mu_'+k],q[k]))) for k in B},open(f'/home/claude/work/lab/disp_{n}.json','w'))
    o=p[p.season>=2026].copy();o['key']=o.pid.map(N);o['cv']=o.sd/o.l10.clip(lower=1);o[['game_id','gd','season','team','pid','key','mn','n','cv','y_min']+B+['mu_'+k for k in B]].to_parquet(f'proj_{n}.parquet')
