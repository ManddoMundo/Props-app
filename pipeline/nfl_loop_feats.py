"""Pre-game feature table for the NFL prop loop, 2012 to 2026. One row per listed player per game.
Everything on a row is known before kickoff: earlier games, the week's roster status, the final injury report, the starting QB
(the books name him) and the closing spread and total (as nfl.py uses). Results (y_*) and `played` are attached for scoring only."""
import sys, numpy as np, pandas as pd
from collections import defaultdict, deque
import os
EARLY=os.environ.get("LOOP_EARLY")=="1"   # what was knowable about three days out: no injury report, last game's starter at quarterback
D=os.environ.get("LOOP_D","/home/claude/loop/data").rstrip("/")+"/"; OUT=sys.argv[1] if len(sys.argv)>1 else D+"rows.parquet"; SCR=float(sys.argv[2]) if len(sys.argv)>2 else None
NORM={"OAK":"LV","SD":"LAC","STL":"LA","LAR":"LA","JAC":"JAX","ARZ":"ARI","BLT":"BAL","CLV":"CLE","HST":"HOU","SL":"LA"}
nt=lambda s: s.replace(NORM)
Y=range(2012,2027); POS=["QB","RB","WR","TE","FB","HB"]
NUM=["completions","attempts","passing_yards","passing_tds","carries","rushing_yards","rushing_tds","receptions","targets","receiving_yards","receiving_tds"]
EXT=["receiving_air_yards","receiving_yards_after_catch","receiving_epa","receiving_first_downs","rushing_epa","rushing_first_downs","passing_epa","passing_air_yards","sacks_suffered"]
g=pd.read_csv(D+"games.csv"); g=g[g.season>=2012].copy()
for c in("home_team","away_team"): g[c]=nt(g[c])
g=g.sort_values(["gameday","gametime","game_id"])
pw=pd.concat([pd.read_parquet(D+f"stats_player_week_{y}.parquet",columns=["player_id","player_display_name","position","season","week","game_id","team"]+NUM+EXT) for y in Y])
pw=pw[pw.position.isin(POS)].copy(); pw["pos"]=pw.position.replace({"FB":"RB","HB":"RB"}); pw["team"]=nt(pw.team)
pw[NUM+EXT]=pw[NUM+EXT].fillna(0.0)
pl=pd.read_parquet(D+"players.parquet"); mp=dict(pl[["pfr_id","gsis_id"]].dropna().values)
sn=pd.concat([pd.read_parquet(D+f"snap_counts_{y}.parquet") for y in Y]); sn=sn[sn.position.isin(POS)&(sn.offense_snaps>0)].copy()
sn["team"]=nt(sn.team); sn["player_id"]=sn.pfr_player_id.map(mp); print("snaps unmatched",sn.player_id.isna().mean())
sn=sn.dropna(subset=["player_id"]).drop_duplicates(["game_id","player_id"]); sn["pos"]=sn.position.replace({"FB":"RB","HB":"RB"})
have=sn[["game_id","player_id","team","season","week","player","pos","offense_pct"]].merge(pw[["game_id","player_id"]].assign(h=1),on=["game_id","player_id"],how="left")
z=have[have.h.isna()].rename(columns={"player":"player_display_name"}).drop(columns=["h","offense_pct"])
for c in NUM+EXT: z[c]=0.0
pw=pd.concat([pw.drop(columns="position"),z],ignore_index=True).merge(sn[["game_id","player_id","offense_pct"]],on=["game_id","player_id"],how="left")
sgames=set(sn.game_id); pw["played"]=pw.offense_pct.notna(); pw["offense_pct"]=pw.offense_pct.fillna(0.0)
g=g[g.home_score.notna()&g.game_id.isin(sgames)&g.game_id.isin(set(pw.game_id))]
if SCR:   # leak check: shuffle every stat line and score from this season on
    rng=np.random.default_rng(1); m=(pw.season>=SCR).values; ix=np.where(m)[0]; cols=NUM+EXT+["offense_pct"]
    pw.loc[pw.index[ix],cols]=pw.loc[pw.index[rng.permutation(ix)],cols].values
inj=pd.concat([pd.read_parquet(D+f"injuries_{y}.parquet",columns=["season","week","team","gsis_id","report_status","practice_status"]) for y in Y]).dropna(subset=["gsis_id"])
INJ={(int(s),int(w),i):(r,p) for s,w,i,r,p in zip(inj.season,inj.week,inj.gsis_id,inj.report_status,inj.practice_status)}
ro=pd.concat([pd.read_parquet(D+f"roster_weekly_{y}.parquet",columns=["season","week","team","gsis_id","status","position","birth_date","years_exp","draft_number","entry_year"]) for y in Y]).dropna(subset=["gsis_id"])
ro["team"]=nt(ro.team); ro=ro[ro.position.isin(POS)]
RO=defaultdict(dict)
for s,w,t,i,st,p,b,x in zip(ro.season,ro.week,ro.team,ro.gsis_id,ro.status,ro.position,pd.to_datetime(ro.birth_date,errors="coerce"),ro.years_exp): RO[(int(s),int(w),t)][i]=(st,"RB" if p in("FB","HB") else p,b,x)
DR=dict(zip(pl.gsis_id,pl.draft_pick)) if "draft_pick" in pl else {}
dec=lambda h:0.5**(1/h); DF,DS,DT=dec(3),dec(10),dec(6)
PT={"WR":.07,"TE":.05,"RB":.04,"QB":0.};PC={"WR":.01,"TE":0.,"RB":.15,"QB":.08}
def priors(d):
    P={}
    for p,x in d.groupby("pos"): P[p]=dict(cr=x.receptions.sum()/max(x.targets.sum(),1),ypr=x.receiving_yards.sum()/max(x.receptions.sum(),1),ypc=x.rushing_yards.sum()/max(x.carries.sum(),1))
    q=d[d.pos=="QB"]; P["QB"].update(cp=q.completions.sum()/q.attempts.sum(),ypa=q.passing_yards.sum()/q.attempts.sum(),epa=q.passing_epa.sum()/(q.attempts.sum()+q.sacks_suffered.sum()))
    r=d[d.pos!="QB"]; tm=d.groupby(["game_id","team"])[["attempts","targets","carries","passing_yards","rushing_yards"]].sum()
    P["lg"]=dict(tpa=tm.targets.sum()/tm.attempts.sum(),ypa=tm.passing_yards.sum()/tm.attempts.sum(),ypc=tm.rushing_yards.sum()/tm.carries.sum(),pa=tm.attempts.mean(),car=tm.carries.mean(),
        adot=r.receiving_air_yards.sum()/r.targets.sum(),yac=r.receiving_yards_after_catch.sum()/r.receptions.sum(),tepa=r.receiving_epa.sum()/r.targets.sum(),cepa=r.rushing_epa.sum()/max(r.carries.sum(),1),
        **{f"ds_{p}":d[d.pos==p].targets.sum()/d.targets.sum() for p in("WR","TE","RB")},**{f"dy_{p}":d[d.pos==p].receiving_yards.sum()/max(d[d.pos==p].targets.sum(),1) for p in("WR","TE","RB")})
    return P
PR={y:priors(pw[pw.season.isin([y-2,y-1]) if y>2012 else pw.season==2012]) for y in Y}
S=defaultdict(lambda:defaultdict(float)); T=defaultdict(lambda:defaultdict(float)); L=defaultdict(lambda:deque(maxlen=8)); PS={}; LT={}; NAME={}; TG=defaultdict(lambda:deque(maxlen=6)); LASTDAY={}; LASTQB={}; TS=defaultdict(float)
FAST=("tgt","ttgt","car","tcar","att","tatt","snp","sg"); SLOW=("tgt_s","rec","recyd","car_s","rushyd","att_s","comp","passyd","w","air","yac","tepa","cepa","pepa","db","fd","rfd")
byg={k:v.to_dict("records") for k,v in pw.groupby(["game_id","team"])}
rows=[]
for r in g.itertuples():
    s,w=int(r.season),int(r.week); P=PR[s]; lg=P["lg"]; day=pd.Timestamp(r.gameday); pend=[]
    for t,o,h in((r.home_team,r.away_team,1),(r.away_team,r.home_team,0)):
        box=byg.get((r.game_id,t))
        if box is None: continue
        act={x["player_id"]:x for x in box}; pend.append((t,o,box))
        qb=(LASTQB.get(t) if EARLY else None) or (r.home_qb_id if h else r.away_qb_id); ros=RO.get((s,w,t),{}); lastg=TG[t][-1] if TG[t] else set(); wk1=LASTDAY.get(t,(0,))[0]!=s
        cand=set(ros)|set(lastg)|({qb} if isinstance(qb,str) else set()); lst=[];out=[]
        for i in sorted(cand):
            st,p0,bd,yx=ros.get(i,(None,None,None,None)); pos=NAME.get(i,(None,p0))[1] or p0
            if pos not in PT: continue
            rep,pra=INJ.get((s,w,i),(None,None)); q=S[i]; ts=q["tgt"]/(q["ttgt"]+10) if q["ttgt"] else 0; cs=q["car"]/(q["tcar"]+10) if q["tcar"] else 0
            onr=st in("ACT","INA") or (not ros)
            gone=rep in("Out","Doubtful") or not onr
            if EARLY: rep=pra=None;gone=(i not in lastg) and not onr
            if i==qb: lst.append((i,pos,rep,pra,bd,yx,0)); continue
            if pos=="QB": continue
            inl=i in lastg and not wk1
            if gone:
                if max(ts,cs)>.05 and LT.get(i)==t: out.append((i,pos,int(inl)))
                continue
            if inl or max(ts,cs)>.05: lst.append((i,pos,rep,pra,bd,yx,int(not inl)))
        if not lst: continue
        TT,OO=T[t],T[o]; a=TT["g"];b=OO["g"]; sp=r.spread_line*(1 if h else -1) if pd.notna(r.spread_line) else 0.; tot=r.total_line if pd.notna(r.total_line) else 44.
        tf=dict(t_pa=(TT["pa"]+2*lg["pa"])/(a+2),t_car=(TT["car"]+2*lg["car"])/(a+2),o_pa=(OO["pa_f"]+2*lg["pa"])/(b+2),o_car=(OO["car_f"]+2*lg["car"])/(b+2),
            padj=((OO["py_a"]+150*lg["ypa"])/(OO["pa_f"]+150))/lg["ypa"],radj=((OO["ry_a"]+120*lg["ypc"])/(OO["car_f"]+120))/lg["ypc"],spread=sp,total=tot,ip=tot/2+sp/2,home=h,
            o_pepa=OO["pe_a"]/(OO["pa_f"]+100),o_repa=OO["re_a"]/(OO["car_f"]+80),
            **{f"o_sh_{p}":(OO["dt_"+p]+100*lg["ds_"+p])/(OO["dt"]+100)/lg["ds_"+p] for p in("WR","TE","RB")},**{f"o_yt_{p}":(OO["dy_"+p]+60*lg["dy_"+p])/(OO["dt_"+p]+60)/lg["dy_"+p] for p in("WR","TE","RB")})
        qs=S[qb] if isinstance(qb,str) else defaultdict(float)
        qf=dict(q_epa=(qs["pepa"]+200*(P["QB"]["epa"]-.05))/(qs["db"]+200),q_ypa=(qs["passyd"]+200*P["QB"]["ypa"])/(qs["att_s"]+200),q_new=int(LASTQB.get(t)!=qb),q_n=qs["n"])
        sh=lambda i,p:((S[i]["tgt"]+30*PT[p])/(S[i]["ttgt"]+30),(S[i]["car"]+25*PC[p])/(S[i]["tcar"]+25))
        vac=defaultdict(float); 
        for i,p,new in out:
            x=sh(i,p); vac["vt"]+=x[0];vac["vc"]+=x[1];vac["vt_"+p]+=x[0]
            if new: vac["nt"]+=x[0];vac["nc"]+=x[1];vac["nt_"+p]+=x[0]
        ret=defaultdict(float)
        for i,p,*_,m in lst:
            if m: x=sh(i,p);ret["rt"]+=x[0];ret["rc"]+=x[1]
        shs={i:sh(i,p) for i,p,*_ in lst}
        rk=lambda k:{i:n+1 for n,i in enumerate(sorted(shs,key=lambda i:-shs[i][k]))}
        rt,rc=rk(0),rk(1)
        for i,p,rep,pra,bd,yx,miss in lst:
            q=S[i];pp=P[p];l=L[i];k3=list(l)[-3:];hs=PS.get(i,s)!=s
            m=lambda c,n:float(np.mean([x[c] for x in list(l)[-n:]])) if l else np.nan
            y=act.get(i); pl_=bool(y and y["played"])
            f=dict(game_id=r.game_id,season=s,week=w,team=t,opp=o,player_id=i,name=NAME.get(i,("",))[0],pos=p,played=pl_,
              ts=shs[i][0],cs=shs[i][1],as_=((q["att"]+1.5)/(q["tatt"]+30)) if p=="QB" else 0.,cr=(q["rec"]+30*pp["cr"])/(q["tgt_s"]+30),ypr=(q["recyd"]+25*pp["ypr"])/(q["rec"]+25),ypc=(q["rushyd"]+50*pp["ypc"])/(q["car_s"]+50),
              cp=(q["comp"]+150*P["QB"]["cp"])/(q["att_s"]+150) if p=="QB" else 0.,ypa=(q["passyd"]+200*P["QB"]["ypa"])/(q["att_s"]+200) if p=="QB" else 0.,n=q["n"],w=q["w"],**tf,**qf,
              snp=(q["snp"]/q["sg"]) if q["sg"] else np.nan,snp1=l[-1]["sp"] if l else np.nan,snp3=m("sp",3),ts1=l[-1]["ts"] if l else np.nan,ts3=m("ts",3),ts8=m("ts",8),cs1=l[-1]["cs"] if l else np.nan,cs3=m("cs",3),cs8=m("cs",8),
              ry3=m("ry",3),ry8=m("ry",8),ru3=m("ru",3),ru8=m("ru",8),py3=m("py",3),py8=m("py",8),
              adot=(q["air"]+30*lg["adot"])/(q["tgt_s"]+30),yac=(q["yac"]+25*lg["yac"])/(q["rec"]+25),tepa=(q["tepa"]+40*lg["tepa"])/(q["tgt_s"]+40),cepa=(q["cepa"]+60*lg["cepa"])/(q["car_s"]+60),fdt=q["fd"]/(q["tgt_s"]+30),fdc=q["rfd"]/(q["car_s"]+50),
              **{k:vac[k] for k in("vt","vc","vt_WR","vt_TE","vt_RB","nt","nc","nt_WR","nt_TE","nt_RB")},rt=ret["rt"],rc=ret["rc"],miss=miss,newt=int(LT.get(i,t)!=t),off=int(hs),gap=min((day-LASTDAY.get(i,(0,day-pd.Timedelta(days=400)))[1]).days,400),
              rkt=rt[i],rkc=rc[i],nl=len(lst),quest=int(rep=="Questionable"),dnp=int(str(pra).startswith("Did Not")),lim=int(str(pra).startswith("Limited")),
              age=(day-bd).days/365.25 if bd is not None and pd.notna(bd) else np.nan,exp=yx if yx is not None else np.nan,dr=DR.get(i,np.nan),
              dome=int(r.roof in("dome","closed")),turf=int(str(r.surface).strip()!="grass"),rest=r.home_rest if h else r.away_rest,div=r.div_game,wk=w,
              **{"y_"+c:(y[c] if y else 0.) for c in("receiving_yards","receptions","rushing_yards","passing_yards","targets","carries","attempts")},
              qbsame=int(qb==(r.home_qb_id if h else r.away_qb_id)),y_pa=sum(x["attempts"] for x in box),y_car=sum(x["carries"] for x in box))
            rows.append(f)
    for t,o,box in pend:
        tot={c:sum(x[c] for x in box) for c in NUM+["passing_epa","rushing_epa"]};TT,OO=T[t],T[o]
        for k in("pa","car","g"): TT[k]*=DT
        for k in [k for k in OO if k not in("pa","car","g")]: OO[k]*=DT
        TT["pa"]+=tot["attempts"];TT["car"]+=tot["carries"];TT["g"]+=1
        OO["pa_f"]+=tot["attempts"];OO["car_f"]+=tot["carries"];OO["py_a"]+=tot["passing_yards"];OO["ry_a"]+=tot["rushing_yards"];OO["pe_a"]+=tot["passing_epa"];OO["re_a"]+=tot["rushing_epa"];OO["dt"]+=tot["targets"]
        for x in box:
            i,p=x["player_id"],x["pos"];q=S[i];NAME[i]=(x["player_display_name"],p)
            if p!="QB": OO["dt_"+p]+=x["targets"];OO["dy_"+p]+=x["receiving_yards"]
            if PS.get(i,s)!=s:
                for k in FAST:q[k]*=.5
                for k in SLOW:
                    if k!="w":q[k]*=.8
            PS[i]=s
            for k in FAST:q[k]*=DF
            for k in SLOW:q[k]*=DS
            for k,c in(("tgt","targets"),("car","carries"),("att","attempts"),("tgt_s","targets"),("rec","receptions"),("recyd","receiving_yards"),("car_s","carries"),("rushyd","rushing_yards"),("att_s","attempts"),("comp","completions"),("passyd","passing_yards"),
                ("air","receiving_air_yards"),("yac","receiving_yards_after_catch"),("tepa","receiving_epa"),("cepa","rushing_epa"),("pepa","passing_epa"),("fd","receiving_first_downs"),("rfd","rushing_first_downs")): q[k]+=x[c]
            q["db"]+=x["attempts"]+x["sacks_suffered"];q["ttgt"]+=tot["targets"];q["tcar"]+=tot["carries"];q["tatt"]+=tot["attempts"];q["snp"]+=x["offense_pct"];q["sg"]+=1;q["n"]+=1;q["w"]+=1
            L[i].append(dict(sp=x["offense_pct"],ts=x["targets"]/max(tot["targets"],1),cs=x["carries"]/max(tot["carries"],1),ry=x["receiving_yards"],ru=x["rushing_yards"],py=x["passing_yards"]));LT[i]=t;LASTDAY[i]=(s,day)
        TG[t].append({x["player_id"] for x in box if x["played"]});LASTDAY[t]=(s,day);LASTQB[t]=r.home_qb_id if t==r.home_team else r.away_qb_id
d=pd.DataFrame(rows);d.to_parquet(OUT);print(d.shape,d.groupby("season").agg(n=("played","size"),pl=("played","mean")).T.to_string());print("QB starter played",d[d.pos=="QB"].played.mean())
