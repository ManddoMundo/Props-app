"""The exam (file 92). Frozen: R12 = lean minutes + lean rates, team pull points .75, threes .25, rest .5. Fitted on 2021-22 to 2024-25."""
from loop import *
import pickle,sys
K=['game_id','team','pid'];o2=pd.read_parquet('ds2.parquet')
def build(fit,bsn,bso):
    def fitMM(o,mask,bs):
        M=dict(bm=.8,bs=bs,cal={});f=o[mask];ok=lambda x:(x.mn>=15)&x.y_min.notna()
        x=nba.project(f,TR,M);m=ok(x);M['cal']={k:float(x.loc[m,k].sum()/x.loc[m,'mu_'+k].sum()) for k in B}
        x=nba.project(f,TR,M);m=ok(x);M['lin']={k:[float(v) for v in np.polyfit(x.loc[m,'mu_'+k],x.loc[m,k],1)[::-1]] for k in B};return M
    P0=nba.project(o2,TR,fitMM(o2,o2.season.isin(fit),bso));pi=P0.set_index(K);P0=pi.reset_index()
    def re(fm,fr):
        q=o2.copy();ix=pd.MultiIndex.from_frame(q[K]);q['m']=q.m*fm.reindex(ix).values
        for k,v in (fr or {}).items(): q['r_'+k]*=v.reindex(ix).values
        M=fitMM(q,q.season.isin(fit),bsn);return nba.project(q,TR,M).set_index(K).reindex(pi.index).reset_index(),M
    F1=[c for c in MF if c!='ndr']+['sm','md','up','ng','ret'];G={}
    f,G['min']=ratio(P0,'y_min','mn',F1,fit,dict(lv=20,ms=600,lr=.04,it=200),.5,1.7);f=pd.Series(f.values,pi.index);P,_=re(f,None);P['fm']=f.values;fr={}
    for k in B:
        P['ym']=P['mu_'+k]*P.y_min/P.mn;F=list(dict.fromkeys(RF+['fm','ng','ret','r_'+k,'q_'+k,'T_'+k]))
        g,G[k]=ratio(P,k,'ym',F,fit,dict(lv=8,ms=600,l2=50,lr=.04,it=150),.75,1.3);fr[k]=pd.Series(g.values,pi.index)
    P,M=re(f,fr);return P0,P,G,M
def judge(P0,P,seas):
    rng=np.random.default_rng(9)
    for k in['min']+B:
        y,m=(P0.y_min,'mn') if k=='min' else (P0[k],'mu_'+k);ok=(P0.mn>=15)&P0.y_min.notna()&P0.season.isin(seas)
        q=pd.DataFrame(dict(a=np.abs(y-P0[m]),b=np.abs(y-P[m]),d=P0.gd,s=P0.season))[ok];g=q.groupby('d')[['a','b']].sum().values;z=g[rng.integers(0,len(g),(4000,len(g)))].sum(1);s=q.groupby('s')[['a','b']].mean()
        print(f"{k:4s} n {len(q)} {q.a.mean():.4f} -> {q.b.mean():.4f} {100*(q.b.mean()/q.a.mean()-1):+.2f}% better {np.mean(z[:,1]<z[:,0]):.0%} | "+' '.join(f"{i} {100*(r.b/r.a-1):+.2f}%" for i,r in s.iterrows())+f" | bias {(P0[m]-y)[ok].mean():+.3f} -> {(P[m]-y)[ok].mean():+.3f}")
if __name__=='__main__':
    OLD={k:.5 for k in B};NEW=dict(pts=.75,reb=.5,ast=.5,fg3=.25)
    P0,P,_,_=build([2022,2023,2024],NEW,OLD);print('R12 on 2024-25');judge(P0,P,[2025])
    P0,P,G,M=build([2022,2023,2024,2025],NEW,eval(sys.argv[1]) if len(sys.argv)>1 else OLD);print('EXAM');judge(P0,P,[2026,2027])
    pickle.dump((P0,P,G,M),open('final.pkl','wb'))
