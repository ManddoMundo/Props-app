"""Four shadow logs (v4.32.0; the fourth in v4.35.0). TRACKING ONLY: nothing here is staked, shown as a pick, or read by daily.py, cbb.py or gline.py. It never writes
history.json. Each part has its own file and its own try block, so one failing touches neither the others nor the daily job.

  1. College totals at the first line   out/cbb/tshadow.json     cbb.py's total (ship) and the challenger (v2) side by side
  2. College game prices                out/cbb/gprice.json      gline.py's rules, unchanged, on college moneylines, spreads and totals at Hard Rock
  3. NFL six-point teaser legs          out/nfl_teaser.json      underdogs +1.5 to +2.5 (and favorites -7.5 to -8.5 for comparison)
  4. NFL totals at the first line       out/nfl_totshadow.json   the Games tab's total against Hard Rock's, always beside a blind under on the same games

Reading rules are in RULES below and in project files 78 and 82. They were written before the first row was logged.
Commands: python3 shadows.py run <date> | report
Needs: the season's college files and books that the daily job already has; for part 1 the BestBook trail at $FL_TRAIL (without it part 1 reads
the relay's own pull and marks the row src=relay). Settings: shadow_set.json (shadow_fit.py)."""
import datetime, json, math, os, sys
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)) + "/"; sys.path.insert(0, HERE)
VER = "1.0"
GAP = 3.0                 # points off the total before a side counts (fixed Dec 21, 2026)
NGAP = 2.0                # the same for NFL totals (fixed Dec 21, 2026, project file 82)
RULES = dict(tot_n=300, tot_be=0.5238, leg_n=100, leg_be=0.7385, ntot_n=150)
TF = ["raw_t", "mmt", "t_min", "t_diff", "ftr_sum", "orb_sum", "tov_sum", "r3_sum", "abs_p", "close_foul"]
RC = ["ftr", "ftrd", "tv", "tvd", "orr", "orrd", "r3", "r3d"]
KN = 6                    # games' worth of league average each team's rates start with
SOFT = ("hardrockbet", "draftkings", "fanduel", "betmgm", "williamhill_us", "betrivers", "fanatics", "pinnacle")


def rj(p, d):
    """A missing file is an empty log. A file that is there and cannot be read stops the part: it must never be replaced by an empty one."""
    if not os.path.exists(p): return d
    with open(p, encoding="utf-8") as f: return json.load(f)


def wj(p, x):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(x, f, separators=(",", ":"), allow_nan=False)
    os.replace(p + ".tmp", p)


def dec(a): a = float(a); return 1 + (a / 100 if a > 0 else 100 / -a)
def rnd(x, n=2): return None if x is None or not math.isfinite(float(x)) else round(float(x), n)


# ------------------------------------------------------------------------------------------------ 1. college totals
def box_rates(path):
    """One row a team a game: its own and its opponent's free throw, turnover, offensive rebound and three point rates."""
    b = pd.read_parquet(path).drop_duplicates(["game_id", "team_id"]); n = lambda c: pd.to_numeric(b[c], errors="coerce")
    d = pd.DataFrame(dict(gid=b.game_id.astype(int), t=b.team_id.astype(int), date=pd.to_datetime(b.game_date), fga=n("field_goals_attempted"), fta=n("free_throws_attempted"),
                          orb=n("offensive_rebounds"), drb=n("defensive_rebounds"), tov=n("total_turnovers").fillna(n("turnovers")), a3=n("three_point_field_goals_attempted")))
    m = d.merge(d.drop(columns="date").rename(columns={c: "o_" + c for c in ("t", "fga", "fta", "orb", "drb", "tov", "a3")}), on="gid"); m = m[m.t != m.o_t].dropna()
    m["poss"] = m.fga - m.orb + m.tov + .475 * m.fta; m = m[(m.poss > 40) & (m.o_fga > 0) & (m.fga > 0)].copy()
    m["ftr"] = m.fta / m.fga; m["ftrd"] = m.o_fta / m.o_fga; m["tv"] = m.tov / m.poss; m["tvd"] = m.o_tov / m.poss
    m["orr"] = m.orb / (m.orb + m.o_drb).clip(lower=1); m["orrd"] = m.o_orb / (m.o_orb + m.drb).clip(lower=1); m["r3"] = m.a3 / m.fga; m["r3d"] = m.o_a3 / m.o_fga
    return m[["t", "date"] + RC].sort_values("date").reset_index(drop=True)


def tot_features(X, rates, lg):
    """The challenger's inputs for the games in X (needs h, a, date, raw_t, mmt, p, tH, tA), from days strictly before each game's own."""
    g = rates.groupby(["t", "date"])[RC].sum(); g["n"] = rates.groupby(["t", "date"]).size(); cs = g.groupby(level=0).cumsum().reset_index().sort_values("date")
    X = X.reset_index(drop=True); S = {}
    for k in ("h", "a"):
        q = pd.DataFrame(dict(i=np.arange(len(X)), t=X[k].astype(int), date=pd.to_datetime(X.date))).sort_values("date")
        q["date"] = q.date.astype(cs.date.dtype)
        z = pd.merge_asof(q, cs, on="date", by="t", allow_exact_matches=False).sort_values("i"); nn = z.n.fillna(0).values
        for c in RC: S[k + c] = (z[c].fillna(0).values + KN * lg[c]) / (nn + KN)
    F = pd.DataFrame(dict(raw_t=X.raw_t.astype(float), mmt=X.mmt.astype(float)))
    F["t_min"] = np.minimum(X.tH, X.tA); F["t_diff"] = np.abs(X.tH - X.tA)
    s = lambda c: S["h" + c] + S["a" + c] + S["h" + c + "d"] + S["a" + c + "d"]
    F["ftr_sum"] = s("ftr"); F["orb_sum"] = s("orr"); F["tov_sum"] = s("tv"); F["r3_sum"] = s("r3")
    F["abs_p"] = np.abs(X.p.astype(float)); F["close_foul"] = np.exp(-F.abs_p / 5) * F.ftr_sum
    return F


def tot_apply(st, F): return st["a"] + F[st["cols"]].values @ np.array(st["b"])


def next_totals(M, box_path, st):
    """{game_id: (shipped total, challenger total)} for every game still to come."""
    X = M["X"]; up = X[~X.done].copy()
    if not len(up): return {}
    T, ix = M["now"]["T"], M["now"]["ix"]
    up["tH"] = [float(T[ix[t]]) if t in ix else 0.0 for t in up.h]; up["tA"] = [float(T[ix[t]]) if t in ix else 0.0 for t in up.a]
    v = tot_apply(st, tot_features(up, box_rates(box_path), st["lg"]))
    return {int(g): (float(p), float(q)) for g, p, q in zip(up.game_id, up.pt, v) if math.isfinite(p) and math.isfinite(q)}


def tie_trail(G, X):
    """{trail game: schedule row}: tip within 45 minutes (or the same day with no clock) and both names alike. Either listing order."""
    import cbb
    key = lambda s: cbb.norm(s).replace(" ", ""); rows = [(r, r.tip.tz_convert("America/New_York") if r.tip == r.tip else None) for r in X.itertuples()]; out = {}
    sim = lambda nm, ab, loc, full: 1.0 if key(nm) in (key(ab), key(loc), key(full)) else max(cbb._sim(nm, loc), cbb._sim(nm, full))
    for gid, g in G.items():
        a, _, h = g["label"].partition(" @ "); st = None
        try:
            if ":" in g["st"][:16]: st = pd.Timestamp(g["st"][:16], tz="America/New_York")
        except Exception: pass
        best, bs = None, 0.0
        for r, tip in rows:
            if st is not None and tip is not None:
                if abs((tip - st).total_seconds()) > 45 * 60: continue
            elif str(r.date.date()) != g["st"][:10]: continue
            s = max(min(sim(h, r.habbr, r.hname, r.hfull), sim(a, r.aabbr, r.aname, r.afull)), min(sim(h, r.aabbr, r.aname, r.afull), sim(a, r.habbr, r.hname, r.hfull)))
            if s > bs: best, bs = r, s
        if best is not None and bs >= 0.82: out[gid] = best
    return out


def trail_totals(X, date, now):
    """{game_id: {first: (total, at), hr: (total, over, under, at) now, last: total}} from yesterday's and today's trail files. {} with no trail."""
    t = os.path.join(os.environ.get("FL_TRAIL") or "", "data", "trail")
    if not os.environ.get("FL_TRAIL") or not os.path.isdir(t): return {}
    import cbb_lab_read as L
    d0 = str(datetime.date.fromisoformat(date) - datetime.timedelta(days=1)); G, nf, bad = L.trail_scan(t, d0, date)
    print(f"shadow totals: {nf} trail files ({bad} unreadable), {len(G)} games on the trail"); out = {}
    z = sorted(f[4:21] for f in os.listdir(t) if f.startswith("CBB_")); age = (now - pd.Timestamp(datetime.datetime.strptime(z[-1], "%Y-%m-%d_%H%M%S"), tz="America/New_York")).total_seconds() / 60 if z else 1e9
    if age > 60: print(f"shadow totals: the newest trail file is {age:.0f} minutes old, so no Hard Rock price is logged as takeable on this run")
    for gid, r in tie_trail(G, X).items():
        g = G[gid]; F = [v for (mk, _), v in g["first"].items() if mk == "totals"]; Z = [v for (mk, _), v in g["last"].items() if mk == "totals"]
        if not F: continue
        t0 = min(v[4] for v in F); f = float(np.median([v[1] for v in F if (v[4] - t0).total_seconds() <= 1200])); hr = g["last"].get(("totals", "hardrockbet"))
        out[int(r.game_id)] = dict(first=(f, t0.strftime("%Y-%m-%d %H:%M")), hr=(hr[1], hr[2], hr[3], hr[4].strftime("%Y-%m-%d %H:%M")) if hr and age <= 60 else None, last=float(np.median([v[1] for v in Z])))
    return out


def relay_totals(X, date):
    import cbb
    fs = cbb.read_relay(date); out = {}
    if not fs: return out
    lab, pulled, games = fs[-1]
    for gid, q in cbb.match_relay(games, X).items():
        if q.get("ct") is None: continue
        e = q["books"].get("hardrockbet") or {}; at = f"{date} {pulled}"
        out[gid] = dict(first=(q["ct"], at), hr=(e["t"], e["tp_o"], e["tp_u"], at) if "t" in e else None, last=q["ct"])
    return out


def finals(X):
    """game id, home id, away id -> (home, away) points, or None. The schedule file first, then ESPN's finals (espn_scores.py), either listing order."""
    D = {int(r.game_id): (int(r.h), int(r.a), int(r.hs), int(r.as_)) for r in X[X.done].itertuples()}
    try:
        import espn_scores
        for k, f in espn_scores.finals("CBB").items(): D.setdefault(int(k), (int(f["h"]), int(f["a"]), int(f["hs"]), int(f["as"])))
    except Exception as e: print("shadows: ESPN finals not read:", type(e).__name__)
    def get(gid, h, a):
        v = D.get(int(gid))
        if v is None: return None
        if (v[0], v[1]) == (h, a): return v[2], v[3]
        return (v[3], v[2]) if (v[1], v[0]) == (h, a) else None
    return get


def ou(line, est, tot, po=-110, pu=-110):
    """The side of est against line at final tot: (side, won or None for a push, units)."""
    s = "o" if est > line else "u"
    if tot == line: return s, None, 0.0
    w = int((tot > line) == (s == "o")); return s, w, (dec(po if s == "o" else pu) - 1) if w else -1.0


def totals_part(M, date, P, now, get):
    S = rj(P, {"v": VER, "since": date, "games": {}}); X = M["X"]; J = json.load(open(HERE + "shadow_set.json"))["totals2"]
    E = next_totals(M, os.environ.get("FL_BOX") or __import__("cbb").DT + f"cbb_box_{__import__('cbb').SEASON}.parquet", J)
    win = X[(X.date >= pd.Timestamp(date) - pd.Timedelta(days=1)) & (X.date <= pd.Timestamp(date) + pd.Timedelta(days=2))]
    T = trail_totals(win, date, now); src = "trail" if T else "relay"; T = T or relay_totals(X, date); new = hr = 0
    tips = {int(r.game_id): r for r in win.itertuples()}
    for gid, q in T.items():
        r = tips.get(gid); k = str(gid); e = S["games"].get(k)
        if r is None: continue
        started = r.done or (r.tip == r.tip and (r.tip - now).total_seconds() < 300)
        if not started and gid in E:
            est = dict(ship=rnd(E[gid][0]), v2=rnd(E[gid][1]))
            if e is None:      # the model's numbers are frozen at the run that first sees a total; that total is the first line
                e = S["games"][k] = dict(d=str(r.date.date()), h=int(r.h), a=int(r.a), hn=r.hname, an=r.aname, n=bool(r.neutral), src=src, at=f"{now:%Y-%m-%d %H:%M}", mkt=dict(t=q["first"][0], at=q["first"][1], **est), st="open"); new += 1
            if e.get("hr") is None and q["hr"] and e["st"] == "open":      # Hard Rock's total and price as they stood at this run: the line that could have been taken
                e["hr"] = dict(t=q["hr"][0], o=q["hr"][1], u=q["hr"][2], at=q["hr"][3], **est); hr += 1
        if e is not None and e["st"] == "open": e["last"] = q["last"]      # the trail stops at the tip, so this ends as the closing middle
    done = 0
    for k, e in S["games"].items():
        if e["st"] != "open": continue
        f = get(int(k), e["h"], e["a"])
        if f: e["tot"] = f[0] + f[1]; e["st"] = "done"; done += 1
        elif e["d"] < str((now - pd.Timedelta(days=6)).date()): e["st"] = "void"
    wj(P, S); print(f"shadow totals: {new} new games, {hr} Hard Rock totals logged, {done} graded, {sum(e['st'] == 'open' for e in S['games'].values())} open")


def tot_lane(S, m, slot, gap=GAP):
    R = []
    for e in S["games"].values():
        q = e.get(slot)
        if e["st"] != "done" or not q or abs(q[m] - q["t"]) < gap: continue
        s, w, u = ou(q["t"], q[m], e["tot"], q.get("o") or -110, q.get("u") or -110)
        R.append(dict(d=e["d"], s=s, w=w, u=u, mv=None if e.get("last") is None else (e["last"] - q["t"]) * (1 if s == "o" else -1)))
    return R


def tally(R):
    n = [r for r in R if r["w"] is not None]; w = sum(r["w"] for r in n); u = sum(r["u"] for r in R); mv = [r for r in R if r.get("mv") is not None]
    by = {}
    for r in mv: by.setdefault(r["d"], []).append(r["mv"])
    m = float(np.mean([r["mv"] for r in mv])) if mv else None; t = None
    if len(by) > 2:
        g = np.array([sum(x - m for x in v) for v in by.values()]); se = math.sqrt((g ** 2).sum() * len(g) / (len(g) - 1)) / len(mv); t = m / se if se > 0 else None
    return dict(n=len(n), w=w, l=len(n) - w, p=len(R) - len(n), u=round(u, 2), pct=w / len(n) if n else None, roi=u / len(R) if R else None, mv=m, t=t, tw=sum(r["mv"] > 0 for r in mv), ag=sum(r["mv"] < 0 for r in mv))


def line(name, a):
    if not a["n"]: return f"  {name:<34} none graded yet"
    return f"  {name:<34} {a['w']}-{a['l']}" + (f"-{a['p']}" if a["p"] else "") + f" ({100 * a['pct']:.1f}%)  {a['u']:+.2f} units, {100 * a['roi']:+.1f}% a bet" + (f"  | line moved toward {a['tw']}, against {a['ag']}, {a['mv']:+.2f} points" + (f" (t {a['t']:.1f})" if a["t"] is not None else "") if a["mv"] is not None else "")


def totals_report(P):
    S = rj(P, None)
    if not S: return ["COLLEGE TOTALS AT THE FIRST LINE (shadow): no games logged yet"]
    G = S["games"].values(); D = [e for e in G if e["st"] == "done"]
    out = [f"COLLEGE TOTALS AT THE FIRST LINE (shadow, not staked) since {S['since']}: {len(D)} graded, {sum(e['st'] == 'open' for e in G)} open. A side counts at {GAP:g}+ points off."]
    for lab, sl in (("Hard Rock when logged", "hr"), ("market's first line", "mkt")):
        for nm, m in (("shipped", "ship"), ("v2", "v2")): out.append(line(f"{nm}, {lab}", tally(tot_lane(S, m, sl))))
    if D: out.append(f"  average miss on {len(D)} games: shipped {np.mean([abs(e['mkt']['ship'] - e['tot']) for e in D]):.2f}, v2 {np.mean([abs(e['mkt']['v2'] - e['tot']) for e in D]):.2f}, first line {np.mean([abs(e['mkt']['t'] - e['tot']) for e in D]):.2f}")
    for nm, m in (("shipped", "ship"), ("v2", "v2")):
        a = tally(tot_lane(S, m, "hr")); n = RULES["tot_n"]
        ok = a["n"] >= n and a["pct"] >= RULES["tot_be"] and a["u"] > 0 and (a["t"] or 0) >= 2
        out.append(f"  READ, {nm} at Hard Rock's price: " + (f"{a['n']} of {n} sides" if a["n"] < n else "PASS" if ok else "FAIL") + ("" if a["n"] >= n else ". Pass needs 52.4% or better, a positive return, and the line moving toward the sides with t of 2 or more"))
    return out


# ------------------------------------------------------------------------------------------------ 2. college game prices
def to_quotes(b):
    """cbb.match_relay's per-book numbers in the shape gline.fair and gline.sides read, with H and A for the clubs."""
    q = {}
    for bk, e in b.items():
        m = {}
        if e.get("ml_h") is not None and e.get("ml_a") is not None: m["h2h"] = {"H": (None, e["ml_h"]), "A": (None, e["ml_a"])}
        if e.get("s") is not None and e.get("sp_h") is not None and e.get("sp_a") is not None: m["spreads"] = {"H": (e["s"], e["sp_h"]), "A": (-e["s"], e["sp_a"])}
        if e.get("t") is not None and e.get("tp_o") is not None and e.get("tp_u") is not None: m["totals"] = {"Over": (e["t"], e["tp_o"]), "Under": (e["t"], e["tp_u"])}
        if m: q[bk] = m
    return q


def ml_agrees(f, dm):
    """Do the books' moneylines and spreads tell the same story? A gap over 6 points of win chance means one of the two is a bad quote."""
    if f["p"] is None or f["mu"] is None: return True
    return abs(dm.over(f["mu"], 0)[0] - f["p"]) <= 0.06


def fair_side(f, dm, dt, x):
    """(chance with pushes out, push) of a logged side under fair numbers f."""
    if x["mkt"] == "h2h": return (None, 0.0) if f["p"] is None else (f["p"] if x["side"] == "H" else 1 - f["p"], 0.0)
    if x["mkt"] == "spreads":
        if f["mu"] is None: return None, 0.0
        p, z = dm.over(f["mu"], -x["line"] if x["side"] == "H" else x["line"]); return (p if x["side"] == "H" else 1 - p), z
    if f["t"] is None: return None, 0.0
    p, z = dt.over(f["t"], x["line"]); return (p if x["side"] == "Over" else 1 - p), z


def prices_part(M, date, P, now, get):
    import cbb, gline
    S = rj(P, {"v": VER, "since": date, "rows": [], "chk": []}); DS = json.load(open(HERE + "shadow_set.json"))["dist"]; dm, dt = gline.dists("CBB", DS); X = M["X"]
    fs = cbb.read_relay(date); new = cl = chk = 0
    if fs:
        lab, pulled, games = fs[-1]; at = f"{date} {pulled}"; Q = cbb.match_relay(games, X); have = {(r["id"], r["mkt"]) for r in S["rows"]}; hc = {(r["id"], r["mkt"]) for r in S["chk"]}
        for r in X[(~X.done) & (X.date == pd.Timestamp(date))].itertuples():
            gid = int(r.game_id); q = Q.get(gid)
            if not q or (r.tip == r.tip and (r.tip - now).total_seconds() < 300): continue
            qq = to_quotes(q["books"]); f = gline.fair("CBB", "A", "H", qq, DS=DS)
            for x in S["rows"]:      # a later price for every open side on this game
                if x["id"] != gid or x["st"] != "open" or x["at"] == at: continue
                p, z = fair_side(f, dm, dt, x)
                if p is not None: x["close"] = dict(at=at, p=round(p, 4), clv=round((1 - z) * (dec(x["px"]) * p - 1), 4), mv=round(p - x["p"], 4)); cl += 1
            if lab != "midday" or not ml_agrees(f, dm): continue
            sd = gline.sides("CBB", "A", "H", qq, f, DS=DS); base = dict(id=gid, d=date, h=int(r.h), a=int(r.a), hn=r.hname, an=r.aname, at=at)
            for mk in gline.MK:
                z = [s for s in sd if s["mkt"] == mk]
                if len(z) == 2 and (gid, mk) not in hc and z[0]["nb"] >= gline.CFG["min_books"]:      # is the fair number itself any good: one side a market, beside Hard Rock's own
                    i = [1 / dec(s["px"]) for s in z]; S["chk"].append(dict(id=gid, d=date, h=int(r.h), a=int(r.a), mkt=mk, side=z[0]["side"], line=z[0]["line"], p=z[0]["p"], hr=round(gline.power_devig(i[0], i[1]), 4), st="open")); chk += 1
                c = [s for s in z if s["ok"]]
                if c and (gid, mk) not in have:
                    s = max(c, key=lambda s: s["ev"]); S["rows"].append(dict(base, **{k: s[k] for k in ("mkt", "side", "line", "px", "p", "push", "ev", "pin_ev", "nb")}, st="open")); new += 1
    done = 0
    for x in S["rows"] + S["chk"]:
        if x["st"] != "open": continue
        f = get(x["id"], x["h"], x["a"])
        if f:
            m, t = f[0] - f[1], f[0] + f[1]; w = gline.settle(dict(mkt=x["mkt"], side=x["side"], home="H", line=x["line"]), float(m), float(t)); x["w"] = w; x["st"] = "done"; done += 1
            if "px" in x: x["u"] = 0.0 if w is None else round(dec(x["px"]) - 1, 4) if w else -1.0
        elif x["d"] < str((now - pd.Timedelta(days=6)).date()): x["st"] = "void"
    wj(P, S); print(f"shadow college prices: {new} sides logged, {chk} markets checked, {cl} later prices, {done} graded")


def prices_report(P):
    import gline
    S = rj(P, None)
    if not S: return ["COLLEGE GAME PRICES (shadow): nothing logged yet"]
    R = [x for x in S["rows"] if x["st"] == "done"]; C = [x for x in S["rows"] if x.get("close")]; pr = gline.CFG["promote"]
    out = [f"COLLEGE GAME PRICES (shadow, not staked) since {S['since']}: Hard Rock against the other books, the same rules as the NBA and NFL lane. {len(S['rows'])} sides logged, {len(R)} graded"]
    for nm, z in [("all sides", R)] + [(gline.NAME[k].lower() + "s", [x for x in R if x["mkt"] == k]) for k in gline.MK]: out.append(line(nm, tally([dict(d=x["d"], w=x["w"], u=x["u"]) for x in z])))
    clv = [x["close"]["clv"] for x in C]; mv = tally([dict(d=x["d"], w=None, u=0.0, mv=x["close"]["mv"] * 100) for x in C])
    if C: out.append(f"  against the later price on {len(C)}: value {100 * np.mean(clv):+.2f}% (part of it is built in), the market's own chance moved {mv['mv']:+.2f} points, toward {mv['tw']}, against {mv['ag']}" + (f", t {mv['t']:.1f}" if mv["t"] is not None else ""))
    K = [x for x in S["chk"] if x["st"] == "done" and x.get("w") is not None]
    if K:
        ll = lambda k: float(np.mean([-math.log(min(max(x[k] if x["w"] else 1 - x[k], 1e-4), 1)) for x in K])); out.append(f"  fair number check on {len(K)} markets: log loss {ll('p'):.4f} against Hard Rock's own {ll('hr'):.4f}")
    a = tally([dict(d=x["d"], w=x["w"], u=x["u"]) for x in R]); g = {}
    for x in C: g.setdefault(x["id"], []).append(x["close"]["clv"])
    t = None
    if len(g) > 2: m = float(np.mean(clv)); v = np.array([sum(c - m for c in z) for z in g.values()]); se = math.sqrt((v ** 2).sum() * len(v) / (len(v) - 1)) / len(clv); t = m / se if se > 0 else None
    zr = a["u"] / math.sqrt(sum(((x["u"]) - (a["roi"] or 0)) ** 2 for x in R)) if a["n"] > 1 and any(x["u"] != R[0]["u"] for x in R) else None
    n = min(a["n"], len(C))
    if n < pr["n"]: out.append(f"  READ: {n} of {pr['n']} graded sides with a later price. Pass is the NBA and NFL lane's own promotion test, and the market's chance must not have moved against the sides (t above -2)")
    else: out.append("  READ: " + ("PASS" if np.mean(clv) >= pr["clv"] and (t or 0) >= pr["t_clv"] and np.mean([c > 0 for c in clv]) >= pr["beat"] and (zr or 0) >= pr["z_roi"] and (mv["t"] or 0) > -2 else "FAIL"))
    return out


# ------------------------------------------------------------------------------------------------ 3. NFL teaser legs
def leg_of(home_line):
    """[(side, role, the club's own spread)] for a home spread: dogs +1.5 to +2.5, favorites -8.5 to -7.5."""
    out = []
    for s, l in (("h", home_line), ("a", -home_line)):
        if 1.5 <= l <= 2.5: out.append((s, "dog", l))
        elif -8.5 <= l <= -7.5: out.append((s, "fav", l))
    return out


def teaser_part(date, P, now, res=None, games=None):
    import gline
    S = rj(P, {"v": VER, "since": date, "games": {}})
    if games is None: games, asof = gline.slate("NFL", date, gline.load_dist())
    else: games, asof = games
    n = 0; end = str(datetime.date.fromisoformat(date) + datetime.timedelta(days=7))
    for g in games:
        if not (date <= g["day"] < end): continue
        q = lambda bk: ((g["q"].get(bk) or {}).get("spreads") or {}).get(g["home"], (None, None))[0]
        l, bk = q("hardrockbet"), "hardrockbet"
        if l is None: z = [x for x in (q(b) for b in SOFT) if x is not None]; l, bk = (float(np.median(z)), "median") if z else (None, None)
        if l is None: continue
        e = S["games"].setdefault(str(g["id"]), dict(d=g["day"], h=g["home"], a=g["away"], first=dict(l=l, bk=bk, at=asof), st="open"))
        if e["st"] == "open" and not (bk == "median" and (e.get("last") or {}).get("bk") == "hardrockbet"): e["last"] = dict(l=l, bk=bk, at=asof); n += 1
    R = gline.results() if res is None else res; done = 0
    for k, e in S["games"].items():
        if e["st"] != "open": continue
        if ("NFL", k) in R: e["m"] = R[("NFL", k)][0]; e["st"] = "done"; done += 1
        elif e["d"] < str((now - pd.Timedelta(days=14)).date()): e["st"] = "void"
    wj(P, S); print(f"shadow teasers: {n} NFL lines read, {done} games graded")


def legs(S, slot, role):
    R = []
    for e in S["games"].values():
        if e["st"] != "done" or not e.get(slot): continue
        for s, r, l in leg_of(e[slot]["l"]):
            if r != role: continue
            v = (e["m"] if s == "h" else -e["m"]) + l + 6; R.append(None if v == 0 else int(v > 0))
    return R


def teaser_report(P):
    S = rj(P, None)
    if not S: return ["NFL TEASER LEGS (shadow): nothing logged yet"]
    out = [f"NFL SIX-POINT TEASER LEGS (shadow, not staked) since {S['since']}. A leg has to win {100 * RULES['leg_be']:.1f}% for a two-leg teaser at -120 to break even"]
    for nm, role, sl in (("underdogs +1.5 to +2.5, last line", "dog", "last"), ("the same at the first line logged", "dog", "first"), ("favorites -7.5 to -8.5, last line", "fav", "last")):
        R = legs(S, sl, role); z = [x for x in R if x is not None]; op = sum(1 for e in S["games"].values() if e["st"] == "open" and e.get(sl) and any(r == role for _, r, _ in leg_of(e[sl]["l"])))
        out.append(f"  {nm:<34} " + (f"{sum(z)}-{len(z) - sum(z)}" + (f"-{len(R) - len(z)}" if len(R) > len(z) else "") + f" ({100 * np.mean(z):.1f}%)" if z else "none graded yet") + (f", {op} open" if op else ""))
    z = [x for x in legs(S, "last", "dog") if x is not None]; n = RULES["leg_n"]
    out.append("  READ: " + (f"{len(z)} of {n} underdog legs (about two seasons)" if len(z) < n else "PASS" if np.mean(z) >= RULES["leg_be"] else "FAIL")); return out


# ------------------------------------------------------------------------------------------------ 4. NFL totals at the first line
def nfltot_part(date, P, now, res=None, games=None, pts=None, model=None):
    """Logs each NFL game once: Hard Rock's total and prices at the first run that has both them and our own total. Our number is frozen with them."""
    import gline
    S = rj(P, {"v": VER, "since": date, "games": {}})
    if games is None: games, asof = gline.slate("NFL", date, gline.load_dist())
    else: games, asof = games
    if pts is None:
        O = os.environ.get("FL_OUT", "/home/claude/props/out/"); J = (rj(O + "games.json", {}) or {}).get("NFL") or {}
        pts = {str(g["id"]): g.get("pt") for g in J.get("games", [])}; model = J.get("tot_model")
    new = 0; end = str(datetime.date.fromisoformat(date) + datetime.timedelta(days=7))
    for g in games:
        k = str(g["id"]); e = S["games"].get(k)
        if not (date <= g["day"] < end): continue
        tl = lambda bk, s="Over": ((g["q"].get(bk) or {}).get("totals") or {}).get(s) or (None, None)
        z = [x for x in (tl(b)[0] for b in SOFT) if x is not None]
        if e is None and pts.get(k) is not None:
            (t, o), (t2, u) = tl("hardrockbet"), tl("hardrockbet", "Under")
            if None not in (t, o, t2, u) and t == t2: e = S["games"][k] = dict(d=g["day"], h=g["home"], a=g["away"], t=t, o=o, u=u, at=asof, pt=pts[k], m=model, st="open"); new += 1
        if e is not None and e["st"] == "open" and z: e["last"] = float(np.median(z))
    R = gline.results() if res is None else res; done = 0
    for k, e in S["games"].items():
        if e["st"] != "open": continue
        if ("NFL", k) in R: e["tot"] = R[("NFL", k)][1]; e["st"] = "done"; done += 1
        elif e["d"] < str((now - pd.Timedelta(days=14)).date()): e["st"] = "void"
    wj(P, S); print(f"shadow NFL totals: {new} new games, {done} graded, {sum(e['st'] == 'open' for e in S['games'].values())} open")


def nfltot_lane(S, blind=False):
    R = []
    for e in S["games"].values():
        if e["st"] != "done" or e.get("m") != "nfl_tot" or abs(e["pt"] - e["t"]) < NGAP: continue      # games logged on the fallback points model are not counted
        s, w, u = ou(e["t"], e["t"] - 1 if blind else e["pt"], e["tot"], e["o"], e["u"])
        R.append(dict(d=e["d"], s=s, w=w, u=u, mv=None if e.get("last") is None else (e["last"] - e["t"]) * (1 if s == "o" else -1)))
    return R


def nfltot_report(P):
    S = rj(P, None)
    if not S: return ["NFL TOTALS AT THE FIRST LINE (shadow): nothing logged yet"]
    G = S["games"].values(); a, b, n = tally(nfltot_lane(S)), tally(nfltot_lane(S, True)), RULES["ntot_n"]
    out = [f"NFL TOTALS AT THE FIRST LINE (shadow, not staked) since {S['since']}: {sum(e['st'] == 'done' for e in G)} graded, {sum(e['st'] == 'open' for e in G)} open. A side counts at {NGAP:g}+ points off Hard Rock's first total we see",
           line("our side", a), line("blind under, same games", b)]
    ok = a["n"] >= n and a["pct"] >= RULES["tot_be"] and a["u"] > 0 and a["u"] > b["u"] and (a["t"] or 0) >= 2
    out.append("  READ: " + (f"{a['n']} of {n} sides. Pass needs 52.4% or better, a positive return, more units than the blind under, and the line moving toward the sides with t of 2 or more" if a["n"] < n else "PASS" if ok else "FAIL")); return out


# ------------------------------------------------------------------------------------------------ the daily step
def paths():
    O = os.environ.get("FL_OUT", "/home/claude/props/out/"); return O + "cbb/tshadow.json", O + "cbb/gprice.json", O + "nfl_teaser.json", O + "nfl_totshadow.json"


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"; T, G, N, NT = paths(); bad = 0
    def part(name, fn):
        nonlocal bad
        try: return fn()
        except Exception as e: bad += 1; print(f"SHADOW PART FAILED: {name}: {type(e).__name__}: {str(e)[:200]}")
    if cmd == "report":
        for nm, fn, p in (("college totals", totals_report, T), ("college prices", prices_report, G), ("NFL teasers", teaser_report, N), ("NFL totals", nfltot_report, NT)):
            for l in part(nm, lambda: fn(p)) or []: print(l)
        return
    import cbb
    date = sys.argv[2]; now = pd.Timestamp(cbb.now_et()); part("NFL teasers", lambda: teaser_part(date, N, now)); part("NFL totals", lambda: nfltot_part(date, NT, now))
    M = part("college model", lambda: cbb.model())
    if M:
        get = finals(M["X"]); part("college totals", lambda: totals_part(M, date, T, now, get)); part("college prices", lambda: prices_part(M, date, G, now, get))
    if bad: sys.exit(1)


if __name__ == "__main__": main()
