"""Lab (project file 94). Walks the BestBook trail once per league and keeps every side a soft book offered at a better price than the sharper
side of the market. READ ONLY on the trail. Output is a pickle for trail_read.py; it holds prices, so it is only ever saved encrypted.
Usage: python3 trail_scan.py <trail folder> <NBA|NFL|CBB> <out.pkl>"""
import os, sys, gzip, pickle, subprocess, datetime, statistics as st, time
from collections import defaultdict
T, LG, OUT = sys.argv[1:4]
SOFT = ("hardrockbet", "draftkings", "fanduel", "betmgm", "betrivers", "fanatics"); EX = ("novig", "prophetx"); PIN = "pinnacle"
KEEP = set(SOFT) | set(EX) | {PIN}; SKIP = {"player_anytime_td"}; GAME = {"h2h", "spreads", "totals"}
THR = (0.0, .01, .02, .03, .05); D = lambda a: 1 + (a / 100 if a > 0 else 100 / -a)
import functools
D = functools.lru_cache(None)(D)
from zoneinfo import ZoneInfo
ET = ZoneInfo("America/New_York")


def dec(p):
    r = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-pass", "env:RELAY_PASS", "-in", p], capture_output=True, check=True)
    return gzip.decompress(r.stdout).decode("utf8")


def fair(q, hi=1.12, lo=.985):
    """Chance of yes with the cut split evenly. None when a side is missing or the pair is not sane."""
    if not q or not q[0] or not q[1]: return None
    a, b = 1 / D(q[0]), 1 / D(q[1]); return a / (a + b) if lo <= a + b <= hi else None


def leads(g, line, skip=None):
    """{lead: (fair yes, newest change)} at one line."""
    out = {}; p = g.get((PIN, line)); f = fair(p, 1.10)
    if f: out["P"] = (f, p[2])
    x = [(fair(g.get((b, line)), 1.05), g[(b, line)][2]) for b in EX if (b, line) in g]; x = [z for z in x if z[0]]
    if x: out["X"] = (sum(z[0] for z in x) / len(x), max(z[1] for z in x))
    c = [(fair(g.get((b, line)), 1.10), g[(b, line)][2]) for b in SOFT if b != skip and (b, line) in g]; c = [z for z in c if z[0]]
    if len(c) >= 3: out["C"] = (st.median(z[0] for z in c), sorted(z[1] for z in c)[-2])
    return out


def mainline(g):
    """Middle of the books' most even lines."""
    best = {}
    for (b, l), q in g.items():
        if b in EX: continue
        f = fair(q)
        if f and (b not in best or abs(f - .5) < best[b][0]): best[b] = (abs(f - .5), float(l) if l not in ("", "None") else 0.0)
    return st.median(v[1] for v in best.values()) if best else None


def main():
    files = sorted(f for f in os.listdir(T) if f.startswith(LG + "_") and f.endswith(".enc"))
    S = defaultdict(dict); META = {}; ROWS = {}; PEND = []; DEAD = defaultdict(dict); CL = {}; t0 = time.time(); bad = 0
    for i, f in enumerate(files):
        ts = datetime.datetime.strptime(f[4:14] + f[15:21], "%Y-%m-%d%H%M%S").replace(tzinfo=ET).timestamp()
        try: tx = dec(os.path.join(T, f))
        except Exception: bad += 1; continue
        full = " full" in tx.split("\n", 1)[0]; touched = set(); gid = None; seen = defaultdict(set)
        for r in tx.split("\n")[2:]:
            if r[:1] == "#":
                if r.startswith("# game: "):
                    p = r[8:].split(" | "); gid = p[1]
                    try: s0 = datetime.datetime.strptime(p[2][:16].replace("T", " "), "%Y-%m-%d %H:%M").replace(tzinfo=ET).timestamp()
                    except Exception: s0 = None
                    META[gid] = (p[0], s0, p[2][:16]); live = s0 is None or ts < s0
                continue
            if not r or gid is None or not live: continue
            c = r.split("|")
            if len(c) != 7 or c[0] not in KEEP or c[1] in SKIP: continue
            k = (gid, c[1], c[2]); g = S[k]; bl = (c[0], c[3]); touched.add(k)
            if full: seen[k].add(bl)
            if not c[4] and not c[5]:
                if bl in g: DEAD[k][bl] = g.pop(bl) + (ts,)
            else: g[bl] = (int(float(c[4])) if c[4] else 0, int(float(c[5])) if c[5] else 0, int(c[6] or 0)); DEAD[k].pop(bl, None)
        if full:
            for k in touched:
                for bl in [b for b in S[k] if b not in seen[k]]: DEAD[k][bl] = S[k].pop(bl) + (ts,)
        for w in PEND:      # is the price still there at this pull
            q = S[w["k"]].get((w["book"], w["line"])); px = q[w["s"]] if q else 0
            w["fill"] = bool(px and D(px) >= D(w["px"]) - 1e-9 and (w["start"] is None or ts < w["start"])); w["gap"] = ts - w["t"]
        PEND = []
        for k in touched:
            g = S[k]; m = META[k[0]]; lo, hi = (-200, 200) if k[1] in GAME else (-160, 150)
            for line in {l for b, l in g if b in SOFT}:
                L0 = {}
                for b in SOFT:
                    q = g.get((b, line))
                    if not q or not q[0] or not q[1] or not fair(q): continue
                    L = leads(g, line, b)
                    for ld, (fy, ft) in L.items():
                        for s, p in ((0, fy), (1, 1 - fy)):
                            px = q[s]
                            if not lo <= px <= hi: continue
                            v = p * D(px) - 1
                            if v < 0 or v > .15: continue
                            stale = ft > q[2] and ts - ft <= 3600
                            for th in THR:
                                if v < th: break
                                for sl in ((0, 1) if stale else (0,)):
                                    key = (k, ld, th, sl)
                                    if key in ROWS: continue
                                    o = [x for z, x in ((z, L[z][0]) for z in L)]
                                    w = dict(k=k, lead=ld, th=th, stale=sl, s=s, book=b, line=line, px=px, p=p, v=v, t=ts, start=m[1], ml=mainline(g), all={z: (L[z][0] if s == 0 else 1 - L[z][0]) for z in L},
                                             lage=ts - ft, bage=ts - q[2], fill=None)
                                    ROWS[key] = w; PEND.append(w)
        if i % 200 == 0: print(LG, f[:21], len(ROWS), round(time.time() - t0), flush=True)
    # the close: what was on the board in the last hour before the start
    for k, g in S.items():
        s0 = META[k[0]][1]
        if s0 is None: continue
        z = dict(g); z.update({bl: q[:3] for bl, q in DEAD[k].items() if q[3] >= s0 - 3600 and bl not in z}); CL[k] = z
    end = max((datetime.datetime.strptime(f[4:14] + f[15:21], "%Y-%m-%d%H%M%S").replace(tzinfo=ET).timestamp() for f in files), default=0)
    out = []
    for w in ROWS.values():
        if w["start"] is None or w["start"] > end: continue
        z = CL.get(w["k"], {}); L = leads(z, w["line"], w["book"]); w["cl"] = {a: (x[0] if w["s"] == 0 else 1 - x[0]) for a, x in L.items()}; w["ml2"] = mainline(z); w["label"] = META[w["k"][0]][0]; w["st"] = META[w["k"][0]][2]; out.append(w)
    # moneyline favourites, to read which way a spread's line points
    fav = {}
    for (gid, mk, sub), z in CL.items():
        if mk == "h2h":
            f = [fair(q) for q in z.values()]; f = [x for x in f if x]
            if f: fav[gid] = st.median(f)      # chance of the away team
    pickle.dump(dict(rows=out, fav=fav), open(OUT, "wb")); print(LG, "files", len(files), "unreadable", bad, "sides kept", len(out), "seconds", round(time.time() - t0))


main()
