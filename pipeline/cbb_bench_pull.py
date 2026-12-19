# Fair Line college lab bench: see the notes at the top of cbb_bench.py. LAB ONLY.
# closing and opening spread and total from the public hoopR raw game files, one season
import pandas as pd, json, sys, subprocess, concurrent.futures as cf
y = int(sys.argv[1])
s = pd.read_parquet(f'/home/claude/bench/data/sched_{y}.parquet').drop_duplicates('game_id'); ids = [int(x) for x in s[s.status_type_completed == True].game_id]
U = 'https://raw.githubusercontent.com/sportsdataverse/hoopR-mbb-raw/main/mbb/json/final/%d.json'
def num(x):
    try: return 0.0 if str(x).upper() in ('EVEN', 'PK', 'PICK') else float(str(x).replace('+', ''))
    except Exception: return None
def one(i):
    try:
        r = subprocess.run(['curl', '-sSfL', '--max-time', '90', '--retry', '2', U % i], capture_output=True)
        if r.returncode: return i, None, 'http'
        pc = (json.loads(r.stdout).get('pickcenter') or [])
        if not pc: return i, None, 'nopc'
        p = pc[0]; ps = (p.get('pointSpread') or {}).get('home') or {}; tt = p.get('total') or {}
        return i, dict(prov=(p.get('provider') or {}).get('name'), s=p.get('spread'), t=p.get('overUnder'), hfav=(p.get('homeTeamOdds') or {}).get('favorite'),
                       hml=(p.get('homeTeamOdds') or {}).get('moneyLine'), aml=(p.get('awayTeamOdds') or {}).get('moneyLine'),
                       so=num(((ps.get('open') or {}).get('line'))), sc=num(((ps.get('close') or {}).get('line'))),
                       to=num(str(((tt.get('over') or {}).get('open') or {}).get('line', '')).lstrip('ou')), tc=num(str(((tt.get('over') or {}).get('close') or {}).get('line', '')).lstrip('ou'))), 'ok'
    except Exception as e: return i, None, type(e).__name__
out = {}; why = {}
with cf.ThreadPoolExecutor(14) as ex:
    for i, v, w in ex.map(one, ids):
        why[w] = why.get(w, 0) + 1
        if v: out[i] = v
json.dump(out, open(f'/home/claude/bench/data/raw_lines_{y}.json', 'w')); print(y, len(ids), why)
