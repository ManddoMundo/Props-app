# Lab tool (v4.17.1), never run by the daily job. Calibration of the desk on the graded record (out/audit.json):
#   1. main lines: does a stated chance of the Over happen that often (desk, and model alone)
#   2. NBA milestone floors (10+ points, 6+ rebounds...): the chance the app's own distribution gives, against what happened
# One row per player, game and market (the Over side), so no bet is counted twice. Gaps carry a 95% range from
# resampling whole days. Run node floor_calib.js first. Changes nothing.
import json, math, random, collections
A=json.load(open('/home/claude/props/out/audit.json'))
def stats(rows):   # rows: (p, y, date)
    n=len(rows); 
    if not n: return None
    br=sum((p-y)**2 for p,y,_ in rows)/n; ll=-sum(math.log(min(max(p if y else 1-p,1e-9),1)) for p,y,_ in rows)/n
    return n, sum(p for p,_,_ in rows)/n, sum(y for _,y,_ in rows)/n, br, ll
def ci(rows, B=2000, seed=7):   # bootstrap the gap (observed - said) by day
    by=collections.defaultdict(list)
    for p,y,d in rows: by[d].append((p,y))
    days=list(by); rnd=random.Random(seed); g=[]
    for _ in range(B):
        s=[x for d in (rnd.choice(days) for _ in days) for x in by[d]]
        g.append(sum(y for _,y in s)/len(s)-sum(p for p,_ in s)/len(s))
    g.sort(); return g[int(.025*B)], g[int(.975*B)]
def table(title, rows, edges):
    print(f"\n{title}  (n={len(rows)}, days={len({d for _,_,d in rows})})")
    ece=0
    for lo,hi in zip(edges,edges[1:]):
        b=[r for r in rows if lo<=r[0]<hi or (hi==edges[-1] and r[0]==hi)]
        if not b: print(f"  {lo:.2f}-{hi:.2f}  n=0"); continue
        n,mp,my,_,_=stats(b); a,c=ci(b) if len({d for _,_,d in b})>2 else (float('nan'),float('nan'))
        ece+=len(b)/len(rows)*abs(mp-my)
        print(f"  {lo:.2f}-{hi:.2f}  n={n:5d}  said {mp:.3f}  happened {my:.3f}  gap {my-mp:+.3f}  95% [{a:+.3f},{c:+.3f}]")
    n,mp,my,br,ll=stats(rows); print(f"  all: said {mp:.3f} happened {my:.3f} | Brier {br:.4f} | log-loss {ll:.4f} | ECE {ece:.4f}")
E10=[i/10 for i in range(11)]
# 1. Main lines, one row per player-game-market (the Over side), pushes already excluded by the audit
over=[(k,v) for k,v in A.items() if v['side']=='Over']
for lg in ('NBA','NFL'):
    rows=[(v['p'],v['win'],v['date']) for k,v in over if v['lg']==lg]
    table(f"1. {lg} main lines, desk chance of the Over", rows, E10)
    r0=[(v['p0'],v['win'],v['date']) for k,v in over if v['lg']==lg and v.get('p0') is not None]
    if r0: table(f"1b. {lg} main lines, model alone (p0) chance of the Over", r0, E10)
# tails as confidence: chance of the side the desk favours
for lg in ('NBA','NFL'):
    rows=[(max(v['p'],1-v['p']), v['win'] if v['p']>=.5 else 1-v['win'], v['date']) for k,v in over if v['lg']==lg]
    table(f"1c. {lg} main lines, desk chance of the side it favours", rows, [.5,.55,.6,.65,.7,.8,1.0])
# 2. Floors
F=json.load(open("/home/claude/props/out/floors.json"))
BAND=[.70,.75,.80,.84]
for name,ix in (("model alone (mu)",1),("model centred on the market (cen x mu)",2),("desk number (muf)",3)):
    rows=[]; allf=[]
    for r in F:
        c=[(f[0],f[ix]) for f in r['fl'] if f[ix] is not None]
        for fl,p in c: allf.append((p,int(r['res']>=fl),r['date']))
        inb=[(fl,p) for fl,p in c if .70<=p<=.84]
        if inb:
            fl,p=max(inb); rows.append((p,int(r['res']>=fl),r['date'],r['mkt']))     # the highest floor in the band: one per player, game and market
    table(f"2. NBA floors, {name}: one floor per player-game-market inside 70 to 84%", [x[:3] for x in rows], BAND)
    for mk in ('pts','reb','ast','pr','pra','ra'):
        b=[x[:3] for x in rows if x[3]==mk]
        if b: n,mp,my,_,_=stats(b); a,c=ci(b); print(f"     {mk:4s} n={n:4d} said {mp:.3f} happened {my:.3f} gap {my-mp:+.3f} [{a:+.3f},{c:+.3f}]")
    table(f"2b. NBA floors, {name}: every floor under the line, all chances (rows overlap)", allf, [0,.5,.6,.7,.8,.9,.95,1.0])
