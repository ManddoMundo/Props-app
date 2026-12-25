"""Fits the frozen loop build on earlier seasons only, scores 2024 to 2026, saves nfl_loop_pred.parquet. Lab only."""
from nfl_loop_lib import *
import pickle
r=pd.read_parquet(D+"rows.parquet").reset_index(drop=True);fin=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"nfl_loop_final.json")));w=fin["w"];S=[2024,2025,2026]
d=base(r,2,range(2014,2027)).reset_index(drop=True);x=base(r,6,range(2014,2027)).reset_index(drop=True);b0={k:d["med_"+k] for k in MK}
for k in MK:d["mu_"+k]=x["mu_"+k]
for c,p in(("isR","RB"),("isT","TE"),("isW","WR")): d[c]=(d.pos==p).astype(int)
line={k:lin_med(d,k,range(2015,2027)) for k in MK};t={k:gbm(d,k,fin["feats"],S,seeds=(1,2,3,4)) for k in MK};F={k:np.maximum((1-w)*line[k]+w*t[k],0) for k in MK}
for nm,ss in(("2024",[2024]),("2025",[2025]),("2024+2025",[2024,2025]),("2026",[2026])): print("--",nm);compare(d,b0,F,ss)
o=d.loc[d.season.isin(S),["game_id","qbsame","season","week","team","player_id","name","pos","played","mu_tgt","f_rush","f_pass","y_receiving_yards","y_receptions","y_rushing_yards","y_passing_yards"]].copy()
for k in MK:o["new_"+k]=F[k];o["old_"+k]=b0[k]
o.to_parquet(D+"nfl_loop_pred.parquet");print(o.shape)
