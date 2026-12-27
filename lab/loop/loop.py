import sys,types,numpy as np,pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor as H
sys.path.insert(0,'/home/claude/props-app/pipeline');import nba
B=nba.BASE
O=pd.read_parquet('ds.parquet');TR=pd.read_parquet('ds_tr.parquet')
def fitM(o,mask):
    M=dict(bm=.8,bs={k:.5 for k in B},cal={});f=o[mask]
    ok=lambda x:(x.mn>=15)&x.y_min.notna()
    x=nba.project(f,TR,M);m=ok(x);M['cal']={k:float(x.loc[m,k].sum()/x.loc[m,'mu_'+k].sum()) for k in B}
    x=nba.project(f,TR,M);m=ok(x);M['lin']={k:[float(v) for v in np.polyfit(x.loc[m,'mu_'+k],x.loc[m,k],1)[::-1]] for k in B};return M
def base(o,fit):
    M=fitM(o,o.season.isin(fit));p=nba.project(o,TR,M);return p,M
MF=['mn','m','m0','n','ls','ipos','l1','l3','l5m','l10','mx','sd','st5','mrole','wrole','gap','since','home','rest','orest','em','aem','gno','ndr','mout','mpos','mnew']
RF=['mn','n','ls','ipos','st5','gap','since','home','rest','orest','em','gno','mout','pout','aout','rout','mpos','pnew','anew','rnew','m','l3']
def ratio(p,num,den,F,fit,prm,lo=.7,hi=1.4,w=None):
    """out-of-fold inside the fit seasons is not needed: later seasons only are scored"""
    t=p.season.isin(fit)&p.y_min.notna()&(p[den]>.05)&(p.mn>=5)
    g=H(loss='squared_error',max_iter=prm.get('it',250),learning_rate=prm.get('lr',.04),max_leaf_nodes=prm.get('lv',12),min_samples_leaf=prm.get('ms',300),l2_regularization=prm.get('l2',20),random_state=1)
    g.fit(p.loc[t,F],p.loc[t,num]/p.loc[t,den],sample_weight=p.loc[t,den]);return pd.Series(np.clip(g.predict(p[F]),lo,hi),p.index),g
def score(a,b,seas,lab,show=True):
    ok=(a.mn>=15)&a.y_min.notna()&a.season.isin(seas);r={}
    for k in['min']+B:
        y,m=(a.y_min,'mn') if k=='min' else (a[k],'mu_'+k);r[k]=100*(np.abs(y-b[m])[ok].mean()/np.abs(y-a[m])[ok].mean()-1)
    if show: print(f'{lab:46s}',' '.join(f'{k} {v:+.3f}%' for k,v in r.items()),flush=True)
    return r
