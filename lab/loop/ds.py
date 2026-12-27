"""Clean build with pre-game features, seasons 2021 to 2027, v4.36.0 form settings. Writes ds.parquet (rows), ds_tr.parquet (teams)."""
import sys,types,numpy as np,pandas as pd,datetime as D
from collections import defaultdict,deque
S0='/home/claude/props-app/pipeline/';sys.path.insert(0,S0)
s=open(S0+'nba.py').read().replace('for y in (2025, 2026, 2027)])','for y in range(2021, 2028)])').replace('tr0 = d[d.season == 2025]','tr0 = d[d.season == 2021]')
nba=types.ModuleType('nl2');nba.__file__=S0+'nba.py';exec(compile(s,'nl2','exec'),nba.__dict__)
from common import pid_str
B=nba.BASE
def main():
    d=nba.load();t0=d[d.season==2021];teams=set(d.team)
    pri={p:{k:x[k].sum()/x['min'].sum() for k in B} for p,x in t0.groupby('pos')};lg={k:float(t0.groupby(['game_id','team'])[k].sum().mean()) for k in B};tt=lambda x,c:float(x[c].sum())
    spri={p:dict(v2=tt(x,'a2')/tt(x,'min'),v3=tt(x,'a3')/tt(x,'min'),vf=tt(x,'fa')/tt(x,'min'),p2=tt(x,'m2')/tt(x,'a2'),p3=tt(x,'m3')/tt(x,'a3'),pf=tt(x,'fm')/tt(x,'fa')) for p,x in t0.groupby('pos')}
    S=nba.State(pri,lg,spri)
    x=pd.concat([pd.read_parquet(f'{nba.D}nba_pb_{y}.parquet') for y in range(2021,2028)]);x=x[x.season_type.isin([2,3,5])&x.team_abbreviation.isin(teams)&x.opponent_team_abbreviation.isin(teams)]
    mn=pd.to_numeric(x.minutes,errors='coerce').fillna(0);x=x[(mn>0)|(x.reason.astype(str).str.upper().str.contains('COACH')&(mn==0))].copy()
    x['pid']=x.athlete_id.map(pid_str);x['pos']=x.athlete_position_abbreviation.map(lambda p:'G' if p in('PG','SG','G') else('C' if p=='C' else 'F'))
    dr={k:list(zip(g.pid,g.pos,g.starter)) for k,g in x.groupby(['game_id','team_abbreviation'])}
    ho={(r.game_id,r.team_abbreviation):r.home_away=='home' for r in x.drop_duplicates(['game_id','team_abbreviation']).itertuples()}
    keep=['pid','name','pos','min','starter','gd']+B+nba.SHOT
    role=defaultdict(lambda:[0.,0.,0.,0.]) # ew minutes, weight as starter / bench
    fouls={};lastg={};cnt=defaultdict(int);since=defaultdict(lambda:99);elo=defaultdict(lambda:1500.);es={};recent=defaultdict(lambda:deque(maxlen=5));gno=defaultdict(int);out=[];tr=[]
    pts=x.drop_duplicates(['game_id','team_abbreviation']).set_index(['game_id','team_abbreviation'])[['team_score','opponent_team_score']]
    pos={}
    for gid,gdf in d.groupby('game_id',sort=False):
        sides=[(t,q.opp.iloc[0],q[keep].to_dict('records')) for t,q in gdf.groupby('team')];season=int(gdf.season.iloc[0]);gd=gdf.gd.iloc[0];day=D.date.fromisoformat(gd[:10])
        for t,o,_ in sides:
            for z in(t,o):
                if es.get(z)!=season: elo[z]=1500+(elo[z]-1500)*.75;es[z]=season;gno[z]=0;recent[z].clear()
            tr.append(dict(game_id=gid,team=t,opp=o,**S.team_feat(t,o)));h=ho[(gid,t)]
            em=(elo[t]-elo[o]+(60 if h else -60))/26;rest=min((day-lastg[t]).days-1,5) if t in lastg else 5;orest=min((day-lastg[o]).days-1,5) if o in lastg else 5
            here={p for p,_,_ in dr[(gid,t)]};reg={}
            for box in recent[t]:
                for p in box: reg[p]=reg.get(p,0)+1
            miss=[]
            for p,c in reg.items():
                if p not in here and S.last[p]['team'] and S.last[p]['team'][-1]==t:
                    f=S.player_feat(p,pos[p]);miss.append((f['m'],f['r_pts'],f['r_ast'],f['r_reb'],pos[p],c,p in recent[t][-1]))
            pool=[]
            for p,ps,st in dr[(gid,t)]:
                f=S.player_feat(p,ps)
                if f['n']<1: continue
                L=S.last[p];ls=bool(L['start'][-1]);st=ls;m0=f['m']
                if st and not ls: f['m']*=nba.LINEUP_F['promoted']
                elif not st and ls: f['m']*=nba.LINEUP_F['demoted']
                mi=list(L['min']);R=role[p];w=1 if st else 0;s_=S.pl[p]
                l5=lambda k:sum(list(L[k])[-5:])/max(sum(mi[-5:]),1)
                fr=[a for a in miss if a[6]]
                pool.append(dict(game_id=gid,team=t,opp=o,season=season,gd=gd,pid=p,pos=ps,ipos='GFC'.index(ps),st=int(st),ls=int(ls),m0=m0,**f,
                    l1=mi[-1],l3=np.mean(mi[-3:]),l5m=np.mean(mi[-5:]),l10=np.mean(mi),mx=max(mi),sd=np.std(mi),st5=sum(list(L['start'])[-5:]),
                    mrole=(R[0]/R[1] if R[1]>.3 else np.nan) if st else (R[2]/R[3] if R[3]>.3 else np.nan),wrole=R[1] if st else R[3],
                    gap=min((day-D.date.fromisoformat(L['meta'][-1][0][:10])).days,120),since=since[p],home=int(h),rest=rest,orest=orest,em=em,aem=abs(em),gno=gno[t],ndr=len(here),
                    mout=sum(a[0] for a in miss),pout=sum(a[0]*a[1] for a in miss),aout=sum(a[0]*a[2] for a in miss),rout=sum(a[0]*a[3] for a in miss),
                    mpos=sum(a[0] for a in miss if a[4]==ps),mnew=sum(a[0] for a in fr),pnew=sum(a[0]*a[1] for a in fr),anew=sum(a[0]*a[2] for a in fr),rnew=sum(a[0]*a[3] for a in fr),
                    q_pts=l5('pts')/max(f['r_pts'],.05),q_reb=l5('reb')/max(f['r_reb'],.02),q_ast=l5('ast')/max(f['r_ast'],.01),q_fg3=l5('fg3')/max(f['r_fg3'],.01)))
            cum=0
            for z in sorted(pool,key=lambda z:(not z['st'],-z['m'])):
                if cum>=246 and not z['st']: continue
                cum+=z['m'];out.append(z)
        for t,o,rr in sides:
            for r in rr:
                p=r['pid'];L=S.last[p];pos[p]=r['pos'];new=bool(L['team']) and L['team'][-1]!=t;since[p]=0 if new else since[p]+1;R=role[p]
                if new: R[1]*=.2;R[0]*=.2;R[3]*=.2;R[2]*=.2
                i=0 if r['starter'] else 2;R[i]=R[i]*.87+r['min'];R[i+1]=R[i+1]*.87+1
            S.update(season,t,o,rr);recent[t].append({r['pid'] for r in rr});lastg[t]=day;gno[t]+=1
        t,o,_=sides[0];a,b=pts.loc[(gid,t)];dd=elo[t]-elo[o]+(60 if ho[(gid,t)] else -60);res=float(a-b)
        if res:
            mult=((abs(res)+3)**.8)/(7.5+.006*(dd if res>0 else -dd));u=25*mult*((res>0)-1/(1+10**(-dd/400)));elo[t]+=u;elo[o]-=u
    o=pd.DataFrame(out).merge(d[['game_id','pid','min']+B].rename(columns={'min':'y_min'}),on=['game_id','pid'],how='left')
    o['game_id']=o.game_id.astype(str);o.to_parquet('ds.parquet');tr=pd.DataFrame(tr);tr['game_id']=tr.game_id.astype(str);tr.to_parquet('ds_tr.parquet');print(len(o),o.y_min.notna().mean(),o.groupby('season').size().to_dict())
main()
