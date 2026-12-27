from loop import *
fit=[2022,2023,2024];ga=[2025]
P0,M0=base(O,fit);ok=(P0.mn>=15)&P0.y_min.notna()&(P0.season==2025);print('gate rows',ok.sum(),{k:round(float(np.abs(P0[k]-P0['mu_'+k])[ok].mean()),4) for k in B},'min',round(float(np.abs(P0.y_min-P0.mn)[ok].mean()),4))
K=['game_id','team','pid'];pi=P0.set_index(K)
def reproj(o,fm=None,fr=None):
    q=o.copy();ix=pd.MultiIndex.from_frame(q[K])
    if fm is not None: q['m']=q.m*fm.reindex(ix).values
    if fr:
        for k,v in fr.items(): q['r_'+k]=q['r_'+k]*v.reindex(ix).values
    p,_=base(q,fit);return p.set_index(K).reindex(pi.index).reset_index()
P0=pi.reset_index();ser=lambda s:pd.Series(s.values,pi.index)
# round 1: minutes model
for prm in(dict(),dict(lv=6,it=350),dict(lv=24,ms=600)):
    f,g=ratio(P0,'y_min','mn',MF,fit,prm);P1=reproj(O,ser(f));score(P0,P1,ga,f'R1 minutes {prm}')
# round 2: rates given minutes
f,g=ratio(P0,'y_min','mn',MF,fit,dict());P1=reproj(O,ser(f))
fr={}
for k in B:
    P1['ym_'+k]=P1['mu_'+k]*P1.y_min/P1.mn   # what the rate should have given over the minutes he played
    F=RF+['r_'+k,'q_'+k,'T_'+k];fr[k],_=ratio(P1,k,'ym_'+k,F,fit,dict(lv=8,ms=500,l2=50),.75,1.3)
P2=reproj(O,ser(f),{k:ser(v) for k,v in fr.items()});score(P0,P2,ga,'R2 minutes + rates')
# round 3: rates only
P3=reproj(O,None,{k:ser(v) for k,v in fr.items()});score(P0,P3,ga,'R3 rates only')
