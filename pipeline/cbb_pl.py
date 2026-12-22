# Fair Line: college player props (v4.14.0; v4.27.0 adds the pick rule, its record and the read of the shadow book). TRACKING ONLY: nothing here is staked, nothing reaches the desk, daily.py or history.json.
#
# What it does, each time cbb.py runs:
#   1. projects minutes, points, rebounds, assists and made threes for every rotation player in the games still to come
#      (the frozen lab model "pl", project doc 32: decayed per-minute rates pulled toward last season, scaled by the team
#      model's expected points and pace for this game);
#   2. reads the college prop lines the relay saved (out/cprops/CBB_<date>*.txt), ties each quote to a player, and prices
#      the over and the under at each book's line;
#   3. keeps a shadow book (out/cbb/pshadow.json): every line the first time it is seen, graded the next morning, so the
#      page can show whether a "60% over" comes in 60% of the time and how the model's side does at the price on offer;
#   4. writes out/research/cbb_props.json for the Props page under CBB.
# Settings and last season's player totals are frozen in cbb_pl_state.json.gz. Called from cbb.py; never fatal.
import os, re, json, gzip, math
import numpy as np, pandas as pd
from scipy import stats
from common import norm

HERE = os.path.dirname(os.path.abspath(__file__)) + "/"
STATS = {"pts": "points", "reb": "rebounds", "ast": "assists", "fg3": "three_point_field_goals_made"}
MKT = {"player_points": "pts", "player_rebounds": "reb", "player_assists": "ast", "player_threes": "fg3"}
BET_BOOK = "hardrockbet"
SKIP = {"pinnacle", "novig", "kalshi", "polymarket"}      # exchanges and the reference book are shown but never the "best price"
READ_AT = 500                                             # graded lines before the shadow book is read
PICK_GAP = 0.10                                           # v4.27.0: a logged line is a college prop pick when the model rates its own side this much above the books' no-vig chance.
                                                          # The 10% bar is the one written into the test plan on Dec 1 (project doc 35). Tracking only: nothing is staked.
PICK_DAYS = 2                                             # the page gets the picks of the latest two days that have any
# v4.30.0: grades for college prop picks, for unit betting on paper (asked for by Armanddo, Dec 19, 2026). The grade comes from the same gap
# that makes a line a pick (how far the model rates its side above the books' no-vig chance), and the stake comes from the grade:
# (gap at or above, grade, units). Set from the record through Dec 18 by gap band (10 to 15%: 130-97, 15 to 20%: 85-61, 20%+: 36-19 at one
# unit each), so those bands are not a test of the grades. The staked record counts only picks logged after the grades existed.
# A pick keeps the grade and stake it was logged with. One unit is the desk's unit, $25. Paper only.
PICK_GRADES = ((0.20, "AAA", 1.0), (0.15, "AA", 0.75), (0.10, "A", 0.5))
PICK_UNIT = 25.0


def grade_of(gap):
    """(grade, units) for a pick's gap, or (None, None) under the pick bar."""
    for lo, g, u in PICK_GRADES:
        if gap >= lo - 1e-9: return g, u
    return None, None


def load_state():
    return json.load(gzip.open(HERE + "cbb_pl_state.json.gz", "rt"))


def load_box(path):
    cols = ["game_id", "game_date", "athlete_id", "athlete_display_name", "team_id", "minutes", "starter", "did_not_play", "athlete_jersey",
            "athlete_position_abbreviation"] + list(STATS.values())
    p = pd.read_parquet(path, columns=cols)
    p = p[p.athlete_id.notna()].copy(); p["pid"] = p.athlete_id.astype("int64"); p["game_id"] = p.game_id.astype(int); p["team_id"] = p.team_id.astype(int)
    p["mn"] = pd.to_numeric(p.minutes, errors="coerce").fillna(0.0)
    p = p[(~p.did_not_play.fillna(True).astype(bool)) & (p.mn > 0)]
    for k, c in STATS.items(): p[k] = pd.to_numeric(p[c], errors="coerce").fillna(0.0)
    p["date"] = pd.to_datetime(p.game_date); p["st"] = p.starter.fillna(False).astype(float)
    p["pos"] = p.athlete_position_abbreviation.map(lambda x: "G" if x in ("G", "PG", "SG") else "C" if x == "C" else "F")
    return p.drop_duplicates(["game_id", "pid"]).sort_values(["pid", "date", "game_id"])


def player_table(pb, st):
    """One row per player: what the model knows about him after his latest game."""
    cfg = st["cfg"]; f = 0.5 ** (1.0 / cfg["hl"]); fm = 0.5 ** (1.0 / cfg["hlm"]); rows = []
    for pid, d in pb.groupby("pid", sort=False):
        a = {k: 0.0 for k in STATS}; amn = 0.0; mmn = 0.0; mone = 0.0
        for r in d.itertuples():
            for k in STATS: a[k] = a[k] * f + getattr(r, k)
            amn = amn * f + r.mn; mmn = mmn * fm + r.mn; mone = mone * fm + 1.0
        last = d.iloc[-1]; pr = st["prior"].get(str(pid))
        pm = pr[0] / max(pr[1], 1) if pr and pr[1] >= 8 else (24.0 if last.st > 0 else 12.0)
        mn = (mmn + cfg["km"] * pm) / (mone + cfg["km"])
        rate = {}
        for i, k in enumerate(STATS):
            p0 = pr[2 + i] / max(pr[0], 1.0) if pr and pr[0] >= 100 else st["lg"][last.pos][k]
            rate[k] = (a[k] + cfg["k"] * p0) / (amn + cfg["k"])
        rows.append(dict(pid=int(pid), name=last.athlete_display_name, team=int(last.team_id), pos=last.pos, num=str(last.athlete_jersey) if last.athlete_jersey is not None else "",
                         n=int(len(d)), mn0=float(mn), s_mn=float(d.mn.mean()), st=float(last.st), last_game=int(last.game_id), last_date=last.date,
                         **{"r_" + k: float(rate[k]) for k in STATS}, **{"s_" + k: float(d[k].mean()) for k in STATS}, **{"l5_" + k: float(d[k].tail(5).mean()) for k in STATS}))
    return pd.DataFrame(rows)


def team_ctx(X):
    """Each team's average points and expected possessions over its finished games."""
    D = X[X.done]; out = {}
    for side, sc in (("h", "hs"), ("a", "as_")):
        for t, d in D.groupby(side):
            o = out.setdefault(int(t), dict(pts=0.0, pp=0.0, n=0, last=None, last_date=None)); o["pts"] += float(d[sc].sum()); o["pp"] += float(d.pp.sum()); o["n"] += int(len(d))
            i = d.date.idxmax()
            if o["last_date"] is None or d.date.max() > o["last_date"]: o["last_date"] = d.date.max(); o["last"] = int(d.loc[i, "game_id"])
    return out


def p_over(mu, line, v):
    """Chance the count goes over the line, and under it (a whole-number line leaves room for a push)."""
    mu = max(float(mu), 1e-6); var = max(v[0] * mu + v[1] * mu * mu, mu * 1.0001); pp = mu / var; n = mu * pp / (1 - pp)
    ov = float(1 - stats.nbinom.cdf(math.floor(line), n, pp)); un = float(stats.nbinom.cdf(math.ceil(line) - 1, n, pp))
    return ov, un


def project(T, X, st, ctx):
    """Projections for every rotation player in each game still to come. Returns {game_id: {"h": [...], "a": [...]}}."""
    cfg, cal = st["cfg"], st["cal"]; out = {}
    by_team = {t: d.sort_values("mn0", ascending=False) for t, d in T.groupby("team")}
    for g in X[~X.done].itertuples():
        if not (g.p == g.p and g.pt == g.pt): continue
        gm = {}
        for side, tid, ex, mar in (("h", int(g.h), (g.pt + g.p) / 2, g.p), ("a", int(g.a), (g.pt - g.p) / 2, -g.p)):
            c = ctx.get(tid); d = by_team.get(tid); L = []
            if d is None: gm[side] = L; continue
            k_pts = float(np.clip(ex / (c["pts"] / c["n"]), 0.8, 1.25)) if c and c["n"] >= 3 else 1.0
            k_pace = float(np.clip(g.pp / (c["pp"] / c["n"]), 0.9, 1.12)) if c and c["n"] >= 3 else 1.0
            blow = float(np.clip(abs(mar) - 10, 0, 20) / 10.0)
            for r in d.itertuples():
                recent = c is None or (c["last_date"] - r.last_date).days <= 21      # still on the floor in the last three weeks
                if not recent or r.mn0 < 8: continue
                mn = r.mn0 * (1 - cfg["b"] * blow * (r.mn0 > 24)) * cal["mn"]
                pr = {k: mn / cal["mn"] * getattr(r, "r_" + k) * ((k_pts ** cfg["e"]) if k in ("pts", "fg3", "ast") else (k_pace ** cfg["epace"])) * cal[k] for k in STATS}
                L.append(dict(pid=r.pid, name=r.name, pos=r.pos, num=r.num, n=r.n, mn=round(mn, 1), sat=bool(c is not None and r.last_game != c["last"]),
                              pr={k: round(v, 2) for k, v in pr.items()}, avg={k: round(getattr(r, "s_" + k), 1) for k in STATS}, l5={k: round(getattr(r, "l5_" + k), 1) for k in STATS},
                              s_mn=round(r.s_mn, 1)))
            gm[side] = L[:11]
        out[int(g.game_id)] = gm
    return out


def read_props(O, date):
    """The newest college prop file for DATE: (pulled 'HH:MM', label, [{away, home, tip, q: {(player key, market): {book: (line, over, under)}}, names}])."""
    best = None
    for sfx, lab in (("", "midday"), ("_pm", "evening")):
        p = O + f"cprops/CBB_{date}{sfx}.txt"
        if os.path.exists(p): best = (p, lab)
    if not best: return None, None, []
    games = []; cur = None; pulled = ""
    num = lambda s: float(s.replace("+", "")) if re.fullmatch(r"[+-]?\d+(\.\d+)?", s) else None
    for ln in open(best[0], encoding="utf-8"):
        ln = ln.rstrip("\n")
        if ln.startswith("# relay pulled"):
            m = re.search(r"pulled (\d{4}-\d\d-\d\d) (\d\d:\d\d)", ln); pulled = m.group(2) if m else ""
        elif ln.startswith("# game: "):
            a, _, h = ln[8:].partition(" @ "); cur = dict(away=a.strip(), home=h.strip(), tip=None, q={}, names={}); games.append(cur)
        elif ln.startswith("# tip: ") and cur is not None: cur["tip"] = ln[7:23]
        elif cur is not None and ln.count("|") == 5 and not ln.startswith("bookmaker_key"):
            bk, mk, nm, pt, ov, un = [x.strip() for x in ln.split("|")]
            if mk not in MKT or num(pt) is None or num(ov) is None or num(un) is None: continue
            if num(pt) <= 0: continue      # v4.33.0: a player prop line of zero or less is a feed error (FanDuel, Dec 12: -0.5 points was logged as a pick and won)
            cur["q"].setdefault((norm(nm), MKT[mk]), {})[bk] = (num(pt), int(num(ov)), int(num(un))); cur["names"][norm(nm)] = nm
    return pulled, best[1], games


def dec(a): return 1 + (a / 100 if a > 0 else 100 / -a)


def price(gm, q, V):
    """Attach the book lines to the players of one game. Returns the unmatched names."""
    idx = {}
    for side in ("h", "a"):
        for pl in gm[side]: idx.setdefault(norm(pl["name"]), []).append(pl)
    miss = set()
    for (nm, mk), books in q.items():
        c = idx.get(nm)
        if not c or len(c) != 1: miss.add(nm); continue
        pl = c[0]; rows = []
        for bk, (line, ov, un) in sorted(books.items(), key=lambda kv: (kv[0] != BET_BOOK, kv[0])):
            po, pu = p_over(pl["pr"][mk], line, V[mk]); den = po + pu
            if den <= 0: continue
            io, iu = 1 / dec(ov), 1 / dec(un); nv = io / (io + iu)
            rows.append(dict(b=bk, l=line, o=ov, u=un, po=round(po / den, 4), nv=round(nv, 4), eo=round(po / den * dec(ov) - 1, 4), eu=round(pu / den * dec(un) - 1, 4)))
        if rows: pl.setdefault("ln", {})[mk] = rows
    return miss


def _rj(p, d):
    try: return json.load(open(p))
    except Exception: return d


def _wj(p, o):
    json.dump(o, open(p + ".tmp", "w"), separators=(",", ":")); os.replace(p + ".tmp", p)


def shadow_log(CB, date, pulled, lab, G, info, tids=None):
    """Log each (game, player, market) once, at the first line seen: Hard Rock's if it has one, else the most common line."""
    S = _rj(CB + "pshadow.json", {"since": None, "rows": {}}); n = 0
    for gid, gm in G.items():
        for side in ("h", "a"):
            for pl in gm[side]:
                for mk, rows in (pl.get("ln") or {}).items():
                    k = f"{date}|{gid}|{pl['pid']}|{mk}"
                    if k in S["rows"]: continue
                    hr = next((r for r in rows if r["b"] == BET_BOOK), None)
                    ls = [r["l"] for r in rows if r["b"] not in SKIP]
                    if not hr and not ls: continue
                    base = hr or max((r for r in rows if r["b"] not in SKIP), key=lambda r: (ls.count(r["l"]), r["b"] == "williamhill_us"))
                    same = [r for r in rows if r["l"] == base["l"] and r["b"] not in SKIP]
                    sd = "o" if base["po"] >= 0.5 else "u"
                    bestp = max((r["o"] if sd == "o" else r["u"]) for r in same)
                    S["rows"][k] = dict(d=date, g=int(gid), pid=pl["pid"], nm=pl["name"], tm=info.get(gid, ""), t=(tids or {}).get(gid, {}).get(side), mk=mk, l=base["l"], bk=base["b"], hr=bool(hr), mu=pl["pr"][mk],
                                        po=base["po"], nv=float(np.median([r["nv"] for r in same])), sd=sd, px=int(base["o"] if sd == "o" else base["u"]), best=int(bestp),
                                        at=f"{date} {pulled}", run=lab, st="open"); n += 1
                    gr, su = grade_of(sgap(S["rows"][k]))      # v4.30.0: a pick is graded and staked once, when it is logged
                    if gr: S["rows"][k].update(gr=gr, su=su)
    if n and not S["since"]: S["since"] = date
    _wj(CB + "pshadow.json", S); return S, n


def shadow_grade(CB, pb):
    S = _rj(CB + "pshadow.json", {"since": None, "rows": {}}); n = v = 0
    if not S["rows"]: return S, 0
    box = {(int(r.game_id), int(r.pid)): r for r in pb.itertuples()}; done = set(int(x) for x in pb.game_id.unique())
    for k, e in S["rows"].items():
        if e["st"] != "open": continue
        r = box.get((e["g"], e["pid"]))
        if r is None:
            if e["g"] in done: e["st"] = "void"; v += 1      # the game is in the books and he did not play: the bet is off
            continue
        y = float(getattr(r, e["mk"])); e["y"] = y; e["st"] = "push" if y == e["l"] else "done"
        if e["st"] == "done":
            e["over"] = bool(y > e["l"]); e["won"] = bool(e["over"] == (e["sd"] == "o")); e["u"] = round(dec(e["px"]) - 1 if e["won"] else -1.0, 3)
        n += 1
    if n or v: _wj(CB + "pshadow.json", S)
    return S, n


def sgap(e):
    """How far the model rates its own side above the books' no-vig chance for that side (it can be negative)."""
    return (e["po"] - e["nv"]) if e["sd"] == "o" else (e["nv"] - e["po"])


def is_pick(e): return sgap(e) >= PICK_GAP - 1e-9


def _rec(R):
    w = sum(1 for e in R if e["won"]); return dict(w=int(w), l=int(len(R) - w), units=round(float(sum(e["u"] for e in R)), 2))


def pick_summary(S, R):
    """v4.27.0: the record of the lines shown as picks (PICK_GAP), counted on every graded line since the book opened."""
    P = [e for e in R if is_pick(e)]
    o = dict(_rec(P), gap=PICK_GAP, open=sum(1 for e in S["rows"].values() if e["st"] == "open" and is_pick(e)))
    o["hr"] = _rec([e for e in P if e["hr"]]); o["o"] = _rec([e for e in P if e["sd"] == "o"]); o["u"] = _rec([e for e in P if e["sd"] == "u"])
    o["by"] = {mk: _rec([e for e in P if e["mk"] == mk]) for mk in sorted({e["mk"] for e in P})}
    days = sorted({e["d"] for e in P})[-14:]
    o["days"] = [[d] + [x[k] for k in ("w", "l", "units")] for d in days for x in [_rec([e for e in P if e["d"] == d])]]
    # v4.30.0 grades. "flat": every graded pick by the grade its gap gives, at one unit (this includes the picks the grades were set from).
    # "stk": only picks that were logged with a grade and a stake, at that stake.
    def _stk(Z):
        w = sum(1 for e in Z if e["won"]); return dict(w=int(w), l=int(len(Z) - w), units=round(float(sum(e["su"] * e["u"] for e in Z)), 2), risk=round(float(sum(e["su"] for e in Z)), 2))
    G = [e for e in P if e.get("su")]; ALLG = [e for e in S["rows"].values() if e.get("su")]
    o["unit"] = PICK_UNIT; o["stk"] = dict(_stk(G), since=min((e["d"] for e in ALLG), default=None), open=sum(1 for e in ALLG if e["st"] == "open"))
    o["grades"] = [dict(g=g, lo=lo, su=u, flat=_rec([e for e in P if grade_of(sgap(e))[0] == g]), stk=_stk([e for e in G if e.get("gr") == g])) for lo, g, u in PICK_GRADES]
    return o


def read_summary(R):
    """v4.27.0: the planned read of the shadow book (project docs 33 and 61). Counts only; no row leaves the books."""
    cut = lambda Z, f, B: [[lo, hi] + [x[k] for k in ("w", "l", "units")] for lo, hi in B for x in [_rec([e for e in Z if lo <= f(e) < hi])]]
    GB = ((-1, 0), (0, .05), (.05, .10), (.10, .15), (.15, .20), (.20, 1.01)); PB = ((-100000, -150), (-150, -120), (-120, -100), (-100, 100000))
    H = [e for e in R if e["hr"]]
    return dict(gap=cut(R, sgap, GB), hr_gap=cut(H, sgap, GB), px=cut(R, lambda e: e["px"] if e["px"] < 0 else e["px"] - 200.0 if e["px"] < 100 else e["px"], PB),
                side={k: _rec([e for e in R if e["sd"] == k]) for k in ("o", "u")}, mk={mk: _rec([e for e in R if e["mk"] == mk]) for mk in sorted({e["mk"] for e in R})},
                side_gap={k: cut([e for e in R if e["sd"] == k], sgap, GB) for k in ("o", "u")})


def shadow_summary(S):
    R = [e for e in S["rows"].values() if e["st"] == "done"]; o = dict(since=S.get("since"), n=len(R), open=sum(1 for e in S["rows"].values() if e["st"] == "open"), need=READ_AT)
    if R:
        w = sum(e["won"] for e in R); o.update(w=int(w), l=int(len(R) - w), units=round(sum(e["u"] for e in R), 2))
        H = [e for e in R if e["hr"]]; o["hr"] = dict(w=int(sum(e["won"] for e in H)), l=int(len(H) - sum(e["won"] for e in H)), units=round(sum(e["u"] for e in H), 2))
        E = [e for e in R if abs(e["po"] - e["nv"]) >= 0.05]; o["gap"] = dict(w=int(sum(e["won"] for e in E)), l=int(len(E) - sum(e["won"] for e in E)), units=round(sum(e["u"] for e in E), 2))
        o["miss"] = round(float(np.mean([abs(e["y"] - e["mu"]) for e in R])), 2); o["miss_line"] = round(float(np.mean([abs(e["y"] - e["l"]) for e in R])), 2)
        cal = []
        for lo, hi in ((0, .4), (.4, .5), (.5, .6), (.6, 1.01)):
            z = [e for e in R if lo <= e["po"] < hi]
            if z: cal.append([round(float(np.mean([e["po"] for e in z])), 3), round(float(np.mean([e["over"] for e in z])), 3), len(z)])
        o["cal"] = cal
        by = {}
        for e in R: b = by.setdefault(e["mk"], [0, 0]); b[0 if e["won"] else 1] += 1
        o["by"] = by
        o["read"] = read_summary(R)
    o["pk"] = pick_summary(S, R)
    return o


def pick_rows(S, tmap):
    """The picks of the latest PICK_DAYS days that have any, biggest gap first. For the college Desk and the Record."""
    P = [(k, e) for k, e in S["rows"].items() if is_pick(e)]; days = sorted({e["d"] for _, e in P})[-PICK_DAYS:]
    out = []
    for k, e in P:
        if e["d"] not in days: continue
        who = tmap.get(e["pid"]) or {}
        out.append(dict(k=k, d=e["d"], g=e["g"], pid=e["pid"], nm=e["nm"], t=e.get("t") or who.get("t"), num=who.get("num", ""), pos=who.get("pos", ""), tm=e.get("tm", ""), mk=e["mk"], l=e["l"], sd=e["sd"], px=e["px"], bk=e["bk"],
                        hr=bool(e["hr"]), po=round(float(e["po"]), 4), nv=round(float(e["nv"]), 4), mu=round(float(e["mu"]), 2), gap=round(float(sgap(e)), 4), st=e["st"],
                        y=e.get("y"), won=e.get("won"), u=e.get("u"), at=e.get("at", ""),
                        gr=e.get("gr") or grade_of(sgap(e))[0], su=e.get("su")))      # v4.30.0: su is only there for picks logged with a stake
    out.sort(key=lambda r: (r["d"], r["gap"]), reverse=True)
    return out


def run(M, out, O, CB, today):
    """M: cbb.py's model bundle. out: the College page's own output (for team names). Writes research/cbb_props.json."""
    import cbb
    st = load_state(); X = M["X"]
    pb = load_box(cbb.DT + f"cbb_pbox_{st['season']}.parquet")
    T = player_table(pb, st); ctx = team_ctx(X); G = project(T, X, st, ctx)
    S, graded = shadow_grade(CB, pb)
    date = str(today.date()); pulled, lab, games = read_props(O, date); matched = 0; miss_names = []; lined = set()
    if games:
        cand = X[~X.done]
        for rg in games:
            try: tip = pd.Timestamp(rg["tip"], tz=cbb.ET)
            except Exception: tip = None
            best, bs = None, 0.0
            for r in cand.itertuples():
                if tip is not None and r.tip == r.tip and abs((r.tip - tip.tz_convert("UTC")).total_seconds()) > 4 * 3600: continue
                s = max(min(cbb._sim(rg["home"], r.hfull), cbb._sim(rg["away"], r.afull)), min(cbb._sim(rg["home"], r.afull), cbb._sim(rg["away"], r.hfull)))
                if s > bs: best, bs = r, s
            if best is None or bs < 0.82 or int(best.game_id) not in G: continue
            matched += 1; lined.add(int(best.game_id))
            ms = price(G[int(best.game_id)], rg["q"], st["V"]); miss_names += [rg["names"].get(m, m) for m in ms]
        tn = {t["id"]: t["ab"] for t in out["teams"]}
        info = {int(r.game_id): f"{tn.get(int(r.a), '')} @ {tn.get(int(r.h), '')}" for r in cand.itertuples()}
        tipped = {int(r.game_id) for r in cand.itertuples() if r.tip == r.tip and (r.tip.tz_convert(cbb.ET) - cbb.now_et()).total_seconds() < 5 * 60}
        tids = {int(r.game_id): {"h": int(r.h), "a": int(r.a)} for r in cand.itertuples()}
        S, logged = shadow_log(CB, date, pulled, lab, {g: v for g, v in G.items() if g in lined and g not in tipped}, info, tids)
    else: logged = 0
    # the page's file: games with a prop line first, then today's other games with projections only for the top of the rotation
    games_out = []
    for e in out["games"]:
        gm = G.get(e["id"])
        if e["done"] or not gm: continue
        has = e["id"] in lined
        if not has and not (e.get("gotd") or min(M_rank(out, e["h"]), M_rank(out, e["a"])) <= 25): continue
        cut = lambda L: [p for p in L if has or p["mn"] >= 18][:9]
        games_out.append(dict(id=e["id"], day=e["day"], tip=e.get("tip"), h=e["h"], a=e["a"], nu=e["nu"], p=e["p"], pt=e["pt"], sh=e["sh"], sa=e["sa"], lined=has,
                              hp=cut(gm["h"]), ap=cut(gm["a"])))
    tmap = {int(r.pid): dict(t=int(r.team), num=r.num, pos=r.pos) for r in T.itertuples()}
    res = dict(built=out["built"], season=st["season"], lines_at=f"{date} {pulled}" if pulled else None, games=games_out, shadow=shadow_summary(S), picks=pick_rows(S, tmap), test=st["test"], test_first=st["test_first"],
               n_lines=sum(len(p.get("ln") or {}) for g in games_out for p in g["hp"] + g["ap"]), unmatched=sorted(set(miss_names))[:40])
    os.makedirs(O + "research", exist_ok=True); _wj(O + "research/cbb_props.json", res)
    print(f"college props: {len(T)} players rated, {len(games_out)} games on the page, {matched} of {len(games)} book games matched, {res['n_lines']} lines priced, "
          f"{logged} logged to the shadow book, {graded} graded" + (f", {len(set(miss_names))} book names not matched: {', '.join(sorted(set(miss_names))[:6])}" if miss_names else ""))
    return res


def M_rank(out, tid, _c={}):
    if "r" not in _c: _c["r"] = {t["id"]: t["rk"] for t in out["teams"]}
    return _c["r"].get(tid, 999)


def report(CB):
    s = shadow_summary(_rj(CB + "pshadow.json", {"since": None, "rows": {}}))
    if not s["n"] and not s["open"]: return ""
    return (f"College props shadow book (tracking only) since {s['since']}: {s['n']} graded of {READ_AT} needed"
            + (f", model side {s['w']}-{s['l']} {s['units']:+.2f} units, average miss {s['miss']} against the line's {s['miss_line']}" if s["n"] else "") + f", {s['open']} open"
            + (f"\nCollege prop picks (tracking only; model {int(round(100 * PICK_GAP))}% or more above the books on its side): {s['pk']['w']}-{s['pk']['l']} {s['pk']['units']:+.2f} units"
               f" | overs {s['pk']['o']['w']}-{s['pk']['o']['l']} {s['pk']['o']['units']:+.2f} | unders {s['pk']['u']['w']}-{s['pk']['u']['l']} {s['pk']['u']['units']:+.2f}"
               f" | at Hard Rock {s['pk']['hr']['w']}-{s['pk']['hr']['l']} {s['pk']['hr']['units']:+.2f} | {s['pk']['open']} open" if s["n"] else ""))
