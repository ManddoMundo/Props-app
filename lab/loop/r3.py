from loop import *
fit=[2022,2023,2024];ga=[2025];K=['game_id','team','pid']
P0,_=base(O,fit);pi=P0.set_index(K);P0=pi.reset_index();ser=lambda s:pd.Series(np.asarray(s),pi.index)
def reproj(fm,fr=None,o=O):
    q=o.copy();ix=pd.MultiIndex.from_frame(q[K]);q['m']=q.m*fm.reindex(ix).values
    if fr:
        for k,v in fr.items(): q['r_'+k]=q['r_'+k]*v.reindex(ix).values
    return base(q,fit)[0].set_index(K).reindex(pi.index).reset_index()
best=dict(lv=24,ms=600)
# round 4: slower learning, several seeds averaged
def multi(P,num,den,F,prms,lo=.7,hi=1.4):
    return np.mean([ratio(P,num,den,F,fit,p,lo,hi)[0].values for p in prms],0)
PM=[dict(lv=24,ms=600,lr=.025,it=400),dict(lv=40,ms=800,lr=.025,it=300),dict(lv=12,ms=400,lr=.03,it=500)]
f=multi(P0,'y_min','mn',MF,PM,.5,1.7);P1=reproj(ser(f));score(P0,P1,ga,'R4 minutes, 3 averaged, wider range')
# round 5: rates on top, 3 averaged
def rates(P1,F0,prms,lo=.75,hi=1.3):
    fr={}
    for k in B:
        P1['ym']=P1['mu_'+k]*P1.y_min/P1.mn;fr[k]=ser(multi(P1,k,'ym',F0+['r_'+k,'q_'+k,'T_'+k],prms,lo,hi))
    return fr
RP=[dict(lv=8,ms=500,l2=50,lr=.03,it=250),dict(lv=16,ms=800,l2=80,lr=.025,it=200),dict(lv=5,ms=400,l2=50,lr=.04,it=300)]
fr=rates(P1,RF,RP);P2=reproj(ser(f),fr);score(P0,P2,ga,'R5 + rates, 3 averaged')

MF=[c for c in MF if c!='ndr']      # the probe showed it adds nothing
f=multi(P0,'y_min','mn',MF,PM,.5,1.7);P1=reproj(ser(f));score(P0,P1,ga,'R6 minutes without players-dressed')
def rates2(P1,F0,prms,lo=.75,hi=1.3):
    fr={}
    for k in B:
        P1['ym']=P1['mu_'+k]*P1.y_min/P1.mn;F=list(dict.fromkeys(F0+['r_'+k,'q_'+k,'T_'+k]));fr[k]=ser(multi(P1,k,'ym',F,prms,lo,hi))
    return fr
P1['fm']=f;fr=rates2(P1,RF+['fm','r_pts','r_reb','r_ast','r_fg3','T_pts','T_reb','T_ast'],RP);P3=reproj(ser(f),fr);score(P0,P3,ga,'R7 all rates as inputs')
# round 8: extra history. Season-long minutes, minutes in the last three games he was not hurt or blown out, games since return
X=O.sort_values('gd').copy();g=X.groupby(['pid','season']);X['ym']=X.y_min
X['sm']=g.ym.transform(lambda s:s.shift().expanding().mean());X['md']=X.groupby('pid').ym.transform(lambda s:s.shift().rolling(7,min_periods=3).median())
X['up']=X.groupby('pid').ym.transform(lambda s:s.shift().rolling(7,min_periods=3).quantile(.8));X['ng']=g.cumcount();X['big']=(X.gap>=12).groupby(X.pid).cumsum();X['ret']=X.groupby(['pid','big']).cumcount().where(X.big>0,60).clip(upper=60)
o2=O.merge(X[K+['sm','md','up','ng','ret']],on=K,how='left')
Q0=base(o2,fit)[0].set_index(K).reindex(pi.index).reset_index()
MF2=MF+['sm','md','up','ng','ret'];f=multi(Q0,'y_min','mn',MF2,PM,.5,1.7);P4=reproj(ser(f),None,o2);score(P0,P4,ga,'R8 minutes + season, median, return games')
P4['fm']=f;fr=rates2(P4,RF+['fm','ng','ret'],RP);P5=reproj(ser(f),fr,o2);score(P0,P5,ga,'R8b + rates')
o2.to_parquet('ds2.parquet')
rng=np.random.default_rng(1)
for n,P in(('R5',P2),('R8b',P5)):
    ok=(P0.mn>=15)&P0.y_min.notna()&(P0.season==2025)
    for k in B:
        q=pd.DataFrame(dict(a=np.abs(P0[k]-P0['mu_'+k]),b=np.abs(P[k]-P['mu_'+k]),d=P0.gd))[ok];g_=q.groupby('d')[['a','b']].sum().values;z=g_[rng.integers(0,len(g_),(2000,len(g_)))].sum(1)
        print(n,k,f"{100*(q.b.mean()/q.a.mean()-1):+.2f}% better {np.mean(z[:,1]<z[:,0]):.0%} bias {(P['mu_'+k]-P[k])[ok].mean():+.3f} was {(P0['mu_'+k]-P0[k])[ok].mean():+.3f}")
