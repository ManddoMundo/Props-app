"""Exchange value lanes (v4.37.0, project files 94 to 96). TRACKING ONLY: nothing here is staked, shown as a pick, or read by daily.py, cbb.py or
gline.py. It never writes history.json. Its one file is out/value_lane.json, kept inside the encrypted books.

A soft book's prop price is held against the middle of the two exchanges (Novig, ProphetX) at the same line. Rules frozen Dec 30, 2026:
  A  NFL props, worth 5% or more at any of six books
  B  NBA props, worth 5% or more at any of six books
  C  NBA and NFL props, worth 3% or more at Hard Rock, Hard Rock's own prices only
One side a lane, player and market: the first pull it shows, the best value on that pull. It counts only if the price is still there (or better)
at the NEXT pull. Price -160 to +150. Value over 15% is thrown out as a bad quote. Do not change a number here: a changed rule is a new lane.
Prices come from the BestBook trail (bb-trail branch, a pull every 15 minutes, first pull of a day holds the whole board).
Commands: python3 valuelane.py run <date> | report      Needs FL_TRAIL (folder with data/trail) and RELAY_PASS."""
import datetime, functools, gzip, math, os, statistics as st, subprocess, sys, time
from collections import defaultdict
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"; sys.path.insert(0, HERE)
ET = ZoneInfo("America/New_York"); SINCE = os.environ.get("FL_VALUE_SINCE") or "2026-12-31"      # first game day that counts
SOFT = ("hardrockbet", "draftkings", "fanduel", "betmgm", "betrivers", "fanatics"); EX = ("novig", "prophetx"); PIN = "pinnacle"; KEEP = set(SOFT) | set(EX) | {PIN}
LANES = {"A": dict(lg=("NFL",), books=SOFT, th=.05, nm="NFL props, 5%+, any of six books"), "B": dict(lg=("NBA",), books=SOFT, th=.05, nm="NBA props, 5%+, any of six books"),
         "C": dict(lg=("NBA", "NFL"), books=("hardrockbet",), th=.03, nm="Hard Rock only, NBA and NFL props, 3%+")}
LO, HI, VMAX, READ_N = -160, 150, .15, 200
NBA_M = ("player_points", "player_rebounds", "player_assists", "player_threes", "player_points_rebounds_assists", "player_points_rebounds", "player_points_assists", "player_rebounds_assists")
NFL_M = dict(player_pass_yds="passing_yards", player_pass_attempts="attempts", player_pass_completions="completions", player_pass_tds="passing_tds", player_rush_yds="rushing_yards",
             player_rush_attempts="carries", player_receptions="receptions", player_reception_yds="receiving_yards")
MK = set(NBA_M) | set(NFL_M)


@functools.lru_cache(None)
def dec(a): return 1 + (a / 100 if a > 0 else 100 / -a)


def fair(q, hi=1.12, lo=.985):
    """Chance of the over with the cut split evenly. None when a side is missing or the pair is not sane."""
    if not q or not q[0] or not q[1]: return None
    a, b = 1 / dec(q[0]), 1 / dec(q[1]); return a / (a + b) if lo <= a + b <= hi else None


def leads(g, line, skip=None):
    """{P, X, C: chance of the over} at one line: Pinnacle, the exchanges, the middle of 3+ other soft books."""
    out = {}; f = fair(g.get((PIN, line)), 1.10)
    if f: out["P"] = f
    x = [f for f in (fair(g.get((b, line)), 1.05) for b in EX) if f]
    if x: out["X"] = sum(x) / len(x)
    c = [f for f in (fair(g.get((b, line)), 1.10) for b in SOFT if b != skip) if f]
    if len(c) >= 3: out["C"] = st.median(c)
    return out


def sides(g, books, th):
    """The best side on the board right now for a lane, or None."""
    best = None
    for (b, line), q in g.items():
        if b not in books or not fair(q): continue
        L = leads(g, line, b)
        if "X" not in L: continue
        for s in (0, 1):
            px = q[s]
            if not LO <= px <= HI: continue
            v = (L["X"] if s == 0 else 1 - L["X"]) * dec(px) - 1
            if th <= v <= VMAX and (best is None or (v, b, line, s) > (best["v"], best["b"], best["l"], best["s"])):
                best = dict(b=b, l=line, s=s, px=px, v=v, o={k: p if s == 0 else 1 - p for k, p in L.items()})
    return best


def stamp(f): return datetime.datetime.strptime(f[4:14] + f[15:21], "%Y-%m-%d%H%M%S").replace(tzinfo=ET).timestamp()


def read(p):
    r = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-pass", "env:RELAY_PASS", "-in", p], capture_output=True, check=True)
    return gzip.decompress(r.stdout).decode("utf8")


def walk(S, lg, files, load=read, tick=None):
    """Goes through the pulls in order. Pulls already counted only rebuild the board; new ones log sides, check fills and note the close."""
    B = defaultdict(dict); DEAD = defaultdict(dict); META = {}; new = 0; last = S["last"].get(lg, ""); R = S["rows"]
    mine = {k: r for k, r in R.items() if r["lg"] == lg and "w" not in r}
    for f in files:
        ts = stamp(f); fresh = f[4:21] > last
        if tick and not tick(): print(f"value lanes: {lg} stopped at {f[4:21]} on time, the next run carries on"); break
        try: tx = load(f)
        except Exception:
            S["bad"] = S.get("bad", 0) + int(fresh)
            if fresh: S["last"][lg] = f[4:21]
            continue
        full = " full" in tx.split("\n", 1)[0]; touched = set(); seen = defaultdict(set); gid = None; live = False
        for r in tx.split("\n")[2:]:
            if r[:1] == "#":
                if r.startswith("# game: "):
                    p = r[8:].split(" | "); gid = p[1]
                    try: s0 = datetime.datetime.strptime(p[2][:16].replace("T", " "), "%Y-%m-%d %H:%M").replace(tzinfo=ET).timestamp()
                    except Exception: s0 = None
                    META[gid] = (p[0], s0, p[2][:10]); live = s0 is not None and ts < s0
                continue
            if not r or not live: continue
            c = r.split("|")
            if len(c) != 7 or c[0] not in KEEP or c[1] not in MK: continue
            k = (gid, c[1], c[2]); bl = (c[0], c[3]); touched.add(k); seen[k].add(bl)
            if not c[4] and not c[5]:
                if bl in B[k]: DEAD[k][bl] = B[k].pop(bl) + (ts,)
            else: B[k][bl] = (int(float(c[4])) if c[4] else 0, int(float(c[5])) if c[5] else 0); DEAD[k].pop(bl, None)
        if full:
            for k in list(B):
                for bl in [b for b in B[k] if b not in seen[k]]: DEAD[k][bl] = B[k].pop(bl) + (ts,)
        if not fresh: continue
        for r in mine.values():
            k = (r["g"], r["m"], r["n"]); s0 = (META.get(r["g"]) or (0, None))[1] or r["t0"]; r["t0"] = s0
            if r.get("fill") is None and ts > r["t"]:
                q = B.get(k, {}).get((r["b"], r["l"])); px = q[r["s"]] if q else 0; r["fill"] = int(bool(px and dec(px) >= dec(r["px"]) - 1e-9 and ts < s0))
            if s0 - 3600 <= ts < s0:
                z = dict(B.get(k, {})); z.update({b: q[:2] for b, q in DEAD.get(k, {}).items() if q[2] >= s0 - 3600 and b not in z})
                r["c"] = {a: round(p if r["s"] == 0 else 1 - p, 4) for a, p in leads(z, r["l"], r["b"]).items()}
        for k in touched:
            lab, s0, day = META[k[0]]
            if day < SINCE: continue
            for ln, L in LANES.items():
                key = "|".join((ln,) + k)
                if lg not in L["lg"] or key in R: continue
                x = sides(B[k], L["books"], L["th"])
                if x: x["o"] = {a: round(p, 4) for a, p in x["o"].items()}; R[key] = mine[key] = dict(x, v=round(x["v"], 4), ln=ln, lg=lg, g=k[0], m=k[1], n=k[2], d=day, gm=lab, t=ts, t0=s0, fill=None); new += 1
        S["last"][lg] = f[4:21]
    return new


def results(lg, days):
    """{(day, name): {market: number}} from the public box scores the daily job already has."""
    import pandas as pd
    from common import norm
    D = os.environ.get("FL_DATA", "/home/claude/props/data/"); out = {}; have = set()
    if lg == "NBA":
        b = pd.read_parquet(D + "nba_pb_2027.parquet"); b["d"] = b.game_date.astype(str).str[:10]; b = b[b.d.isin(days)]; have = {(d, t) for d, t in zip(b.d, b.team_abbreviation)}
        for r in b[pd.to_numeric(b.minutes, errors="coerce").fillna(0) > 0].itertuples():
            p, q, a = float(r.points), float(r.rebounds), float(r.assists)
            out[(r.d, norm(r.athlete_display_name))] = dict(zip(NBA_M, (p, q, a, float(r.three_point_field_goals_made), p + q + a, p + q, p + a, q + a)))
    else:
        g = pd.read_csv(D + "nfl_games.csv"); y = max(g.season); g = g[(g.season == y) & g.home_score.notna()]; wk = {(r.week, t): r.gameday for r in g.itertuples() for t in (r.home_team, r.away_team)}
        n = pd.read_csv(D + f"nfl_pw_{y}.csv", low_memory=False); tc = "team" if "team" in n else "recent_team"
        for r in n.itertuples():
            d = wk.get((r.week, getattr(r, tc)))
            if d in days: have.add((d, getattr(r, tc))); out[(d, norm(r.player_display_name))] = {k: float(getattr(r, c)) for k, c in NFL_M.items()}
    return out, have


def grade(S, today, res=results):
    from common import norm
    op = [r for r in S["rows"].values() if "w" not in r and r["d"] <= today]; n = 0
    for lg in ("NBA", "NFL"):
        z = [r for r in op if r["lg"] == lg]
        if not z: continue
        X, have = res(lg, {r["d"] for r in z}); late = str(datetime.date.fromisoformat(today) - datetime.timedelta(days=6))
        for r in z:
            y = (X.get((r["d"], norm(r["n"]))) or {}).get(r["m"])
            if y is not None and y == y: r["w"] = None if y == float(r["l"]) else int((y > float(r["l"])) == (r["s"] == 0)); r["y"] = y; n += 1
            elif r["d"] < late: r["w"] = None; r["void"] = 1      # he did not play, or no line of his was found
    return n


def tday(v):
    """Average and t by game day of [(day, number)]."""
    g = defaultdict(list)
    for d, x in v: g[d].append(x)
    if len(v) < 10 or len(g) < 3: return None, None
    m = sum(x for _, x in v) / len(v); se = math.sqrt(sum(sum(x - m for x in z) ** 2 for z in g.values()) * len(g) / (len(g) - 1)) / len(v); return m, m / se if se else None


def score(R):
    import random
    z = [r for r in R if r.get("fill") and r.get("w") in (0, 1)]; u = [(r["d"], dec(r["px"]) - 1 if r["w"] else -1.0) for r in z]; cv, mv = [], []
    for r in R:
        c = r.get("c") or {}; a = next((k for k in "PCX" if k in c), None)
        if not r.get("fill") or not a: continue
        cv.append((r["d"], c[a] * dec(r["px"]) - 1))
        if a in r["o"]: mv.append((r["d"], c[a] - r["o"][a]))
    g = defaultdict(lambda: [0.0, 0])
    for d, x in u: g[d][0] += x; g[d][1] += 1
    G = list(g.values()); rng = random.Random(94); up = None
    if len(G) >= 3:
        k = 0
        for _ in range(2000): k += sum(x[0] for x in rng.choices(G, k=len(G))) > 0
        up = k / 2000
    return dict(n=len(u), w=sum(r["w"] for r in z), u=sum(x for _, x in u), roi=sum(x for _, x in u) / len(u) if u else None, up=up, clv=tday(cv), mv=tday(mv), nc=len(cv))


def report(S):
    out = [f"EXCHANGE VALUE LANES (shadow, not staked), games from {S['since']}. A price worth more than the middle of Novig and ProphetX says, still there 15 minutes later"]
    for ln, L in LANES.items():
        R = [r for r in S["rows"].values() if r["ln"] == ln]; a = score(R); op = sum(1 for r in R if "w" not in r); gone = sum(1 for r in R if r.get("fill") == 0)
        o = f"  {ln} {L['nm']:<42} " + (f"{a['w']}-{a['n'] - a['w']}  flat units {a['u']:+.2f}  per bet {100 * a['roi']:+.1f}%" if a["n"] else "none graded yet")
        if a["clv"][1] is not None: o += f"  value at the close {100 * a['clv'][0]:+.1f}% (t={a['clv'][1]:+.1f}, {a['nc']})"
        out.append(o + f"  {len(R)} seen, {gone} gone before the next pull, {op} open")
        if ln != "C":
            h = score([r for r in R if r["b"] == "hardrockbet"])
            if h["n"]: out.append(f"      at Hard Rock {h['w']}-{h['n'] - h['w']}  flat units {h['u']:+.2f}")
        if a["n"] < READ_N: out.append(f"      READ: {a['n']} of {READ_N} graded sides")
        else:
            ok = a["u"] > 0 and (a["up"] or 0) >= .95 and (a["clv"][1] or 0) >= 2 and a["clv"][0] > 0 and a["mv"][1] is not None and a["mv"][1] > -2
            out.append(f"      READ: {'PASS' if ok else 'FAIL'}  above zero in {100 * (a['up'] or 0):.0f}% of day resamples (needs 95), close t {a['clv'][1] or 0:+.1f} (needs 2), market moved t {a['mv'][1] or 0:+.1f} (needs above -2). A pass is for Armanddo to decide on, it starts nothing")
    if S.get("bad") or S.get("gaps"): out.append(f"  pulls that could not be read: {S.get('bad', 0)}, days missed: {', '.join(S.get('gaps', [])) or 'none'}")
    return out


def path(): return os.environ.get("FL_OUT", "/home/claude/props/out/") + "value_lane.json"


def load_state():
    import shadows
    return shadows.rj(path(), {"v": "1.0", "since": SINCE, "last": {}, "rows": {}})


def main():
    import shadows
    if (sys.argv[1] if len(sys.argv) > 1 else "report") == "report":
        for l in report(load_state()) if os.path.exists(path()) else ["EXCHANGE VALUE LANES (shadow): nothing logged yet"]: print(l)
        return
    date = sys.argv[2]; S = load_state(); T = os.path.join(os.environ.get("FL_TRAIL") or "", "data", "trail"); t0 = time.time(); lim = float(os.environ.get("FL_VALUE_SECONDS") or 330)
    if not os.environ.get("FL_TRAIL") or not os.path.isdir(T): print("value lanes: no trail this run, nothing logged; the next run catches up")
    else:
        for i, lg in enumerate(("NFL", "NBA")):
            allf = sorted(f for f in os.listdir(T) if f.startswith(lg + "_") and f.endswith(".enc") and f[4:14] <= date); last = S["last"].get(lg)
            d0 = last[:10] if last else date      # start at the first pull of the last counted day: it holds the whole board
            fs = [f for f in allf if f[4:14] >= d0]
            if last and fs and fs[0][4:14] > d0:
                gap = f"{lg} after {last}"; S.setdefault("gaps", [])
                if gap not in S["gaps"]: S["gaps"].append(gap)
            n = walk(S, lg, fs, lambda f: read(os.path.join(T, f)), lambda: time.time() - t0 < lim * (i + 1) / 2); print(f"value lanes: {lg} {len(fs)} pulls read, {n} new sides, {time.time() - t0:.0f} seconds")
    try: print("value lanes:", grade(S, date), "sides graded")
    except Exception as e: print("VALUE LANES NOT GRADED:", type(e).__name__, str(e)[:120])
    shadows.wj(path(), S)


if __name__ == "__main__": main()
