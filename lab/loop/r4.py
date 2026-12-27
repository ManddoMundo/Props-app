from loop import *
import itertools,loop
fit=[2022,2023,2024];ga=[2025];K=['game_id','team','pid'];o2=pd.read_parquet('ds2.parquet')
P0,_=base(O,fit);pi=P0.set_index(K);P0=pi.reset_index();ser=lambda s:pd.Series(np.asarray(s),pi.index)
def fitMM(o,mask,bm,bs):
    M=dict(bm=bm,bs=bs,cal={});f=o[mask];ok=lambda x:(x.mn>=15)&x.y_min.notna()
    x=nba.project(f,TR,M);m=ok(x);M['cal']={k:float(x.loc[m,k].sum()/x.loc[m,'mu_'+k].sum()) for k in B}
    x=nba.project(f,TR,M);m=ok(x);M['lin']={k:[float(v) for v in np.polyfit(x.loc[m,'mu_'+k],x.loc[m,k],1)[::-1]] for k in B};return M
def re(fm,fr,bm=.8,bs=None):
    q=o2.copy();ix=pd.MultiIndex.from_frame(q[K]);q['m']=q.m*fm.reindex(ix).values
    for k,v in (fr or {}).items(): q['r_'+k]*=v.reindex(ix).values
    return nba.project(q,TR,fitMM(q,q.season.isin(fit),bm,bs or {k:.5 for k in B})).set_index(K).reindex(pi.index).reset_index()
MF2=[c for c in MF if c!='ndr']+['sm','md','up','ng','ret'];Q0=base(o2,fit)[0].set_index(K).reindex(pi.index).reset_index()
f=ser(ratio(Q0,'y_min','mn',MF2,fit,dict(lv=20,ms=600,lr=.04,it=200),.5,1.7)[0]);P=re(f,None);score(P0,P,ga,'R9 one minutes model (lean)')
P['fm']=f.values;fr={}
for k in B:
    P['ym']=P['mu_'+k]*P.y_min/P.mn;fr[k]=ser(ratio(P,k,'ym',list(dict.fromkeys(RF+['fm','ng','ret','r_'+k,'q_'+k,'T_'+k])),fit,dict(lv=8,ms=600,l2=50,lr=.04,it=150),.75,1.3)[0])
A=re(f,fr);score(P0,A,ga,'R9b lean minutes + lean rates')
for bm in(0,.4,.6,1.): score(P0,re(f,fr,bm),ga,f'R10 team balance {bm}')
for b in(.25,.75,1.): score(P0,re(f,fr,.8,{k:b for k in B}),ga,f'R11 team totals pull {b}')
