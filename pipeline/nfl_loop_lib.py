"""NFL prop improvement loop: the shipped structure rebuilt, the scoring, and the learned half (project files 86 and 87). Lab only."""
import sys,os,json,numpy as np,pandas as pd,lightgbm as lgb
from scipy import stats
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from common import fit_dispersion,nb_k
D=os.environ.get("LOOP_D","/home/claude/loop/data").rstrip("/")+"/"
MK={"rec_yds":("receiving_yards","mu_tgt",2.5),"rec":("receptions","mu_tgt",2.5),"rush_yds":("rushing_yards","f_rush",4),"pass_yds":("passing_yards","f_pass",15)}
TF=["t_pa","t_car","o_pa","o_car","spread","total"]; DEV=list(range(2016,2024))
def base(d,yrs_back=2,seasons=range(2015,2027)):
    """shipped structure, refit on the `yrs_back` seasons before each season. Adds mu_*, med_* (the shipped curve's 50/50 number)."""
    out=[]
    for s in seasons:
        tr=d[(d.season<s)&(d.season>=s-yrs_back)&d.played];te=d[d.season==s].copy()
        tt=tr.drop_duplicates(["game_id","team"]);X=lambda x:np.c_[np.ones(len(x)),x[TF].values.astype(float)]
        bp,bc=[np.linalg.lstsq(X(tt),tt[c].values,rcond=None)[0] for c in("y_pa","y_car")];lgp=tr.y_targets.sum()/tr.y_attempts.sum()
        def comp(x,beta,full):
            g=full.groupby(["game_id","team"])[["ts","cs"]].sum().rename(columns={"ts":"sts","cs":"scs"});x=x.join(g,on=["game_id","team"])
            x["PA"]=X(x)@bp;x["CAR"]=X(x)@bc;x["tsn"]=x.ts*x.sts**-beta;x["csn"]=x.cs*x.scs**-beta
            x["mu_tgt"]=x.PA*min(lgp,.97)*x.tsn;x["m_rec"]=x.mu_tgt*x.cr;x["m_rec_yds"]=x.m_rec*x.ypr*x.padj;x["f_rush"]=x.CAR*x.csn;x["m_rush_yds"]=x.f_rush*x.ypc*x.radj
            x["f_pass"]=np.where(x.pos=="QB",x.PA*.985,0);x["m_pass_yds"]=x.f_pass*x.ypa*x.padj;return x
        full=d[(d.season<=s)&(d.season>=s-yrs_back)];best=None
        for beta in(.4,.6,.8,1.):
            x=comp(tr.copy(),beta,full);par={}
            for k,(c,f,mn) in MK.items():
                m=x[f]>=mn;b1,b0=np.polyfit(x.loc[m,"m_"+k],x.loc[m,"y_"+c],1);par[k]=(b0,b1)
            e=sum(np.abs(x.loc[x[f]>=mn,"y_"+c]-(par[k][0]+par[k][1]*x.loc[x[f]>=mn,"m_"+k])).mean() for k,(c,f,mn) in MK.items() if k in("rec_yds","rush_yds"))
            if best is None or e<best[0]: best=(e,beta,par,x)
        _,beta,par,xt=best;te=comp(te,beta,full)
        for k,(c,f,mn) in MK.items():
            mu=lambda x:np.maximum(par[k][0]+par[k][1]*x["m_"+k],.05)
            m=xt[f]>=mn;a,b=fit_dispersion(mu(xt[m]),xt.loc[m,"y_"+c].clip(lower=0));te["mu_"+k]=mu(te);kk=nb_k(te["mu_"+k],a,b)
            # median with a continuous step inside the integer, so it is not rounded against the baseline
            p=kk/(kk+te["mu_"+k]);q=stats.nbinom.ppf(.5,kk,p);lo=stats.nbinom.cdf(q-1,kk,p);hi=stats.nbinom.cdf(q,kk,p)
            te["med_"+k]=np.maximum(q-.5+(.5-lo)/np.maximum(hi-lo,1e-9),0)
        out.append(te)
    return pd.concat(out)
def mask(d,k): c,f,mn=MK[k];return d.played&(d[f]>=mn)
def compare(d,ref,new,seasons,mk=MK,verbose=True):
    """ref/new: dict market->series of 50/50 numbers aligned to d."""
    W={};res={};S={}
    for k in mk:
        m=mask(d,k)&d.season.isin(seasons);y=d.loc[m,"y_"+MK[k][0]];a=np.abs(y-ref[k][m]);b=np.abs(y-new[k][m]);A=a.mean();x=(a-b)/A/len(a)
        wk=x.groupby([d.season[m],d.week[m]]).sum();W[k]=wk;t=wk.sum()/np.sqrt(((wk-wk.mean())**2).sum());sg=(a-b).groupby(d.season[m]).mean()/a.groupby(d.season[m]).mean()
        res[k]=dict(n=int(m.sum()),ref=round(A,3),new=round(b.mean(),3),pct=round(100*(A-b.mean())/A,2),t=round(t,2),win=f"{(sg>0).sum()}/{len(sg)}",over=round(float((y>new[k][m]).mean()),3));S[k]=sg
    P=pd.concat(W,axis=1).fillna(0).mean(axis=1);t=P.sum()/np.sqrt(((P-P.mean())**2).sum());sg=pd.concat(S,axis=1).mean(axis=1)
    pool=dict(pct=round(100*P.sum(),3),t=round(t,2),win=int((sg>0).sum()),of=len(sg),by={int(i):round(100*v,2) for i,v in sg.items()})
    if verbose:
        print(pd.DataFrame(res).T.to_string());print("POOLED",pool,flush=True)
    return pool,res

def l1fit(X,y,it=60):
    """least absolute error line by reweighted least squares (same answer as the linear program, seconds not minutes)"""
    b=np.linalg.lstsq(X,y,rcond=None)[0]
    for j in range(it):
        w=1/np.maximum(np.abs(y-X@b),1e-4*(10 if j<20 else 1));n=np.linalg.solve(X.T@(X*w[:,None]),X.T@(w*y))
        if np.abs(n-b).max()<1e-7:break
        b=n
    return b
B0=["ts","cs","as_","cr","ypr","ypc","cp","ypa","n","w","t_pa","t_car","o_pa","o_car","padj","radj","spread","total","ip","home","PA","CAR","tsn","csn","mu_tgt","f_rush","mu_rec_yds","mu_rec","mu_rush_yds","mu_pass_yds","isR","isT","isW"]
G={"usage":["snp","snp1","snp3","ts1","ts3","ts8","cs1","cs3","cs8","ry3","ry8","ru3","ru8","py3","py8","rkt","rkc"],
"vacancy":["vt","vc","vt_WR","vt_TE","vt_RB","nt","nc","nt_WR","nt_TE","nt_RB","rt","rc","miss","newt","off","gap","nl"],
"efficiency":["adot","yac","tepa","cepa","fdt","fdc"],"quarterback":["q_epa","q_ypa","q_new","q_n"],
"defense":["o_pepa","o_repa","o_sh_WR","o_sh_TE","o_sh_RB","o_yt_WR","o_yt_TE","o_yt_RB"],
"health":["quest","dnp","lim","age","exp","dr"],"setting":["dome","turf","rest","div","wk"]}
def load():
    f=D+"base14.parquet"
    if not os.path.exists(f): base(pd.read_parquet(D+"rows.parquet").reset_index(drop=True),seasons=range(2014,2027)).to_parquet(f)
    d=pd.read_parquet(f).reset_index(drop=True)
    for c,p in(("isR","RB"),("isT","TE"),("isW","WR")): d[c]=(d.pos==p).astype(int)
    return d
def lin_med(d,k,seasons,back=99):
    """50/50 number straight from the projection: straight line fitted to the middle result on earlier seasons."""
    c,f,mn=MK[k];o=pd.Series(np.nan,index=d.index);m=mask(d,k)
    for s in seasons:
        t=m&(d.season<s)&(d.season>=s-back);e=d.season==s;X=lambda q:np.c_[d.loc[q,"mu_"+k],np.sqrt(d.loc[q,"mu_"+k])]
        sc=d.loc[t,"mu_"+k].mean();A=lambda q:np.c_[np.ones(q.sum()),X(q)/sc];r=l1fit(A(t),(d.loc[t,"y_"+c]/sc).values);o[e]=np.maximum(A(e)@r*sc,0)
    return o
P=dict(objective="l1",learning_rate=.03,num_leaves=15,min_data_in_leaf=150,feature_fraction=.5,bagging_fraction=.7,bagging_freq=1,lambda_l2=5,verbose=-1,num_threads=2)
def gbm(d,k,feats,seasons,seeds=(1,2),par=None,iters=None,init=None,ret=False):
    c,f,mn=MK[k];m=mask(d,k);o=pd.Series(np.nan,index=d.index);p={**P,**(par or {})};info={}
    y=d["y_"+c].astype(float)+np.random.default_rng(0).uniform(-.5,.5,len(d))*(k=="rec")*0
    for s in seasons:
        t=m&(d.season<s);v=m&(d.season==s-1);t0=t&~v;e=(d.season==s)&(d[f]>=mn)
        ds=lambda q:lgb.Dataset(d.loc[q,feats],y[q],init_score=None if init is None else init[q])
        if iters is None:
            if t0.sum()<1500: n=80
            else:
                b=lgb.train({**p,"seed":0},ds(t0),1500,valid_sets=[ds(v)],callbacks=[lgb.early_stopping(80,verbose=False)]);n=max(30,int(b.best_iteration*1.1))
        else:n=iters
        pr=0
        for z in seeds: b=lgb.train({**p,"seed":z},ds(t),n);pr=pr+b.predict(d.loc[e,feats])/len(seeds)
        o[e]=np.maximum(pr+(0 if init is None else init[e]),0);info[s]=n
    print(k,"trees",info,flush=True);return o
def log(name,pool,res,note=""):
    keep=pool["t"]>=2 and pool["win"]>=6
    with open(D+"log.jsonl","a") as f:f.write(json.dumps(dict(round=name,keep=bool(keep),pool=pool,res=res,note=note),default=str)+"\n")
    print("==>",name,"KEEP" if keep else "REJECT",flush=True);return keep
