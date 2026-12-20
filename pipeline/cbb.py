# Fair Line: men's college basketball (v4.11.0). Tracked picker and paper test. Nothing here is staked and nothing
# here touches daily.py, history.json or the pick policy.
#
#   python3 cbb.py                 rate every team from this season's games, project today's and tomorrow's games,
#                                  grade the paper picks, write out/research/cbb.json for the College page
#   python3 cbb.py picks  DATE     log the paper picks for DATE from the lines the relay just saved (first line seen)
#   python3 cbb.py close  DATE     record the latest line seen for every game still to come (the closing number)
#   python3 cbb.py report          print the paper record
#
# The model is "version 3" from the lab (project docs claude/27 to claude/31): opponent-adjusted offense, defense and
# tempo solved fresh for each game day from earlier games only, a prior from last season pulled toward the conference
# average, shooting luck taken out, a roster shift once a team's roster is known, a league home edge that adjusts inside
# the season, a home edge for each team, regulars who sat the previous game, and market memory (how far earlier closing
# lines this season sat from the model for each team; never a game's own line).
# Seasons before this one are frozen in cbb_state.json.gz (built in the lab by export_state.py), so the daily job only
# runs the current season. Tested against closing lines: accurate, no proven edge at the close. See RUNBOOK "College".
import os, sys, json, gzip, re, math, datetime, unicodedata, difflib, collections
import numpy as np, pandas as pd
from zoneinfo import ZoneInfo

P = "/home/claude/props/"; O = P + "out/"; DT = P + "data/"; S = os.path.dirname(os.path.abspath(__file__)) + "/"
CB = O + "cbb/"                       # kept inside the encrypted books: line store, paper picks, rank history
SEASON = 2027                         # the year the season ends
ET = ZoneInfo("America/New_York")
MU_N = 600
K3O, K3D, KFT = 539.0, 1089.0, 244.0  # shrink constants for shooting skill (public cbb-board project, EXP-011)
RULE_GAP = 2.0                        # paper rule: model this many points or more off the spread
SKIP_BOOKS = {"kalshi", "novig", "polymarket"}          # exchanges are not part of the consensus
BET_BOOK = "hardrockbet"
# v4.28.0 the favourite-size curve (college game model 3.1; project docs 61 and 63, candidate S2). The frozen model ran a little
# high on mid-size favourites and low on the biggest. One curve on the finished margin: a shift, a home-court term and a slope for
# each band of the model's own margin (0 to 6, 6 to 12, 12 to 20, 20 and up). Fitted once on 2021-22 and 2022-23 and frozen; it
# lowered the average miss in each of 2023-24, 2024-25 and 2025-26 and in this season's games through Dec 18 (pooled t 3.05).
# The change to a game is about a fifth of a point on average and under one point at most. Market memory still reads the number from before the curve.
FAV_K = (6.0, 12.0, 20.0)
FAV_C = (0.35415923329350174, -0.3813843093837277, 0.9859225183065113, 0.9381067896643541, 1.062092159629029, 1.021294366629167)
MODEL_VER = "3.1"


def fav_curve(p, site):
    p = np.asarray(p, float); a = np.abs(p); s = np.sign(p); c = FAV_C
    return (c[0] + c[1] * np.asarray(site, float) + s * (c[2] * np.minimum(a, FAV_K[0]) + c[3] * np.clip(a - FAV_K[0], 0, FAV_K[1] - FAV_K[0])
            + c[4] * np.clip(a - FAV_K[1], 0, FAV_K[2] - FAV_K[1]) + c[5] * np.clip(a - FAV_K[2], 0, None)))


def now_et():
    f = os.environ.get("CBB_NOW")     # tests only: CBB_NOW=2026-12-01T11:30
    return datetime.datetime.fromisoformat(f).replace(tzinfo=ET) if f else datetime.datetime.now(ET)


def load_state():
    with gzip.open(S + "cbb_state.json.gz", "rt") as f:
        st = json.load(f)
    for k in ("p1", "p2", "players", "tmin", "p1_T", "p1_HC"):
        st[k] = {int(a): b for a, b in st[k].items()}
    return st


# ---------------------------------------------------------------- data
def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = s.replace("'", "").replace(".", "").replace("&", " and ")
    s = re.sub(r"\bstate\b", "st", s); s = re.sub(r"\bsaint\b", "st", s); s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    for a, b in ALIAS: s = re.sub(a, b, s)      # v4.14.1: spellings the book and the schedule do not share (both sides go through this)
    return s


ALIAS = [(r"\barkansas little rock\b", "little rock"), (r"\bse louisiana\b", "southeastern louisiana"), (r"^gw\b", "george washington"), (r"\bblack knights\b", "knights"),
         (r"\biupui\b", "iu indianapolis"), (r"\bflorida intl\b", "florida international"), (r"\bintl\b", "international")]


def build_games(sched_path=None, box_path=None, today=None):
    """One row per Division I game this season, finished or still to come, oldest first."""
    s = pd.read_parquet(sched_path or DT + f"cbb_sched_{SEASON}.parquet").drop_duplicates("game_id")
    cnt = pd.concat([s.home_id, s.away_id]).astype(int).value_counts(); d1 = set(cnt[cnt >= 15].index)
    done = (s.status_type_completed == True)
    g = pd.DataFrame({"game_id": s.game_id.astype(int), "season": SEASON, "date": pd.to_datetime(s.game_date),
                      "h": s.home_id.astype(int), "a": s.away_id.astype(int),
                      "hs": pd.to_numeric(s.home_score, errors="coerce"), "as_": pd.to_numeric(s.away_score, errors="coerce"),
                      "neutral": s.neutral_site.fillna(False).astype(bool), "periods": pd.to_numeric(s.status_period, errors="coerce").fillna(2),
                      "hname": s.home_location, "aname": s.away_location, "hfull": s.home_display_name, "afull": s.away_display_name,
                      "habbr": s.home_abbreviation, "aabbr": s.away_abbreviation, "hcol": s.home_color, "acol": s.away_color,
                      "hcol2": s.home_alternate_color, "acol2": s.away_alternate_color,
                      "hconf": s.home_conference_id, "aconf": s.away_conference_id,
                      "tip": pd.to_datetime(s.date, utc=True, errors="coerce"), "done": done.values})
    g = g[g.h.isin(d1) & g.a.isin(d1)]
    fin = g.done & (g.hs + g.as_ > 0) & (g.hs != g.as_)
    today = pd.Timestamp(today or now_et().date())
    up = (~g.done) & (g.date >= today - pd.Timedelta(days=1)) & (g.date <= today + pd.Timedelta(days=2))
    g = g[fin | up].copy(); g["done"] = fin.reindex(g.index).values
    g.loc[~g.done, ["hs", "as_"]] = np.nan
    b = pd.read_parquet(box_path or DT + f"cbb_box_{SEASON}.parquet").drop_duplicates(["game_id", "team_id"])
    for c in ["field_goals_attempted", "offensive_rebounds", "free_throws_attempted", "total_turnovers", "turnovers",
              "three_point_field_goals_made", "three_point_field_goals_attempted", "free_throws_made"]:
        b[c] = pd.to_numeric(b[c], errors="coerce")
    to = b.total_turnovers.fillna(b.turnovers)
    b["poss"] = b.field_goals_attempted - b.offensive_rebounds + to + 0.475 * b.free_throws_attempted
    pp = b.groupby("game_id").poss.agg(["mean", "count"]); pp = pp[pp["count"] == 2]["mean"]
    g["poss"] = g.game_id.map(pp.rename(index=int)) if len(pp) else np.nan
    g.loc[~g.done, "poss"] = np.nan
    g["min"] = 40 + 5 * (g.periods - 2).clip(lower=0)
    b["game_id"] = b.game_id.astype(int); b["team_id"] = b.team_id.astype(int); bb = b.set_index(["game_id", "team_id"])
    for side, col in (("h", "h"), ("a", "a")):
        ix = pd.MultiIndex.from_arrays([g.game_id, g[col]])
        for c, src in (("m3", "three_point_field_goals_made"), ("a3", "three_point_field_goals_attempted"), ("fm", "free_throws_made"), ("fa", "free_throws_attempted")):
            g[side + c] = bb[src].reindex(ix).values
    return g.sort_values(["date", "game_id"]).reset_index(drop=True)


# ---------------------------------------------------------------- the ratings engine (one season, seeded from the frozen state)
def season_run(g, st, seed, shift=None):
    """seed: dict with O, D, T, HC per team from last season and the league numbers. Returns per-game numbers and today's ratings."""
    p = st["params"]; lam, carry, lamT, wc, lam_s, wl, hk, lam_h = p["lam"], p["carry"], p["lamT"], p["wc"], p["lam_s"], p["wl"], p["hk"], p["lam_h"]
    pa = (lam + lam_s) / 2.0; pb = (lam_s - lam) / 2.0
    prevO, prevD, prevT, prevH = seed["O"], seed["D"], seed["T"], seed["HC"]
    mu_prev, muT_prev, lg3_prev, lgft_prev = seed["mu_prev"], seed["muT_prev"], seed["lg3_prev"], seed["lgft_prev"]
    h = float(np.mean(seed["h_hist"][-3:]))
    g = g.reset_index(drop=True)
    teams = np.unique(np.r_[g.h.values, g.a.values]); ix = {t: i for i, t in enumerate(teams)}; n = len(teams)
    conf = {}
    for t, c in zip(g.h.values, g.hconf.values): conf.setdefault(t, c)
    for t, c in zip(g.a.values, g.aconf.values): conf.setdefault(t, c)
    dfc = pd.DataFrame({"t": list(conf.keys()), "c": list(conf.values())}); dfc["o"] = dfc.t.map(prevO); dfc["d"] = dfc.t.map(prevD)
    cm = dfc.groupby("c")[["o", "d"]].mean(); cm_o = cm.o.to_dict(); cm_d = cm.d.to_dict()

    def pri(t, prev, cmap, new):
        c = cmap.get(conf.get(t)); c = new if (c is None or c != c) else c
        if t in prev: return carry * ((1 - wc) * prev[t] + wc * c)
        return carry * c
    o0 = np.array([pri(t, prevO, cm_o, -5.0) for t in teams]); d0 = np.array([pri(t, prevD, cm_d, 5.0) for t in teams])
    t0 = np.array([carry * prevT.get(t, 0.0) for t in teams]); hc0 = np.array([prevH.get(t, 0.0) for t in teams])
    hi = g.h.map(ix).values; ai = g.a.map(ix).values; site = np.where(g.neutral.values, 0.0, 1.0)
    poss = g.poss.fillna(0).values.astype(float); ok = (poss > 40) & g.done.values
    hsv = g.hs.fillna(0).values.astype(float); asv = g.as_.fillna(0).values.astype(float)
    eh = np.where(ok, 100 * hsv / np.where(ok, poss, 1), np.nan); ea = np.where(ok, 100 * asv / np.where(ok, poss, 1), np.nan)
    tp = np.where(ok, poss * 40 / g["min"].values, np.nan)
    sh = g[["hm3", "ha3", "hfm", "hfa", "am3", "aa3", "afm", "afa"]].values.astype(float); shok = ~np.isnan(sh).any(axis=1)
    A = np.zeros((2 * n, 2 * n)); ve = np.zeros(2 * n); v1 = np.zeros(2 * n); vs = np.zeros(2 * n)
    AT = np.zeros((n, n)); vt = np.zeros(n); vt1 = np.zeros(n)
    Pn = np.zeros((2 * n, 2 * n)); idn = np.arange(n); Pn[idn, idn] = pa; Pn[n + idn, n + idn] = pa; Pn[idn, n + idn] = pb; Pn[n + idn, idn] = pb
    acc = dict(se=0.0, ne=0.0, st=0.0, nt=0.0, ssum=0.0, sy=0.0, L3m=0.0, L3a=0.0, Lfm=0.0, Lfa=0.0)
    Bh = np.zeros((2 * n, n)); Ch = np.zeros(n); vh = np.zeros(n)
    o3m = np.zeros(n); o3a = np.zeros(n); d3m = np.zeros(n); d3a = np.zeros(n); ofm = np.zeros(n); ofa = np.zeros(n)
    ka = np.zeros(n); kd = np.zeros(n); W3 = np.zeros((n, n)); WF = np.zeros((n, n))
    gp = np.zeros(n); wins = np.zeros(n); losses = np.zeros(n)

    def luckvec():
        lg3 = (acc["L3m"] + 3000 * lg3_prev) / (acc["L3a"] + 3000); lgft = (acc["Lfm"] + 3000 * lgft_prev) / (acc["Lfa"] + 3000)
        e3o = o3a / (o3a + K3O) * (np.divide(o3m, o3a, out=np.full(n, lg3), where=o3a > 0) - lg3)
        e3d = d3a / (d3a + K3D) * (np.divide(d3m, d3a, out=np.full(n, lg3), where=d3a > 0) - lg3)
        efo = ofa / (ofa + KFT) * (np.divide(ofm, ofa, out=np.full(n, lgft), where=ofa > 0) - lgft)
        b = W3.sum(1); c = WF.sum(1); bd = W3.sum(0); cd = WF.sum(0)
        Lo = ka - lg3 * b - lgft * c - e3o * b - efo * c - W3 @ e3d
        Ld = kd - lg3 * bd - lgft * cd - W3.T @ e3o - WF.T @ efo - e3d * bd
        return np.r_[Lo, Ld]

    def solve(th0):
        mu = (acc["se"] + MU_N * mu_prev) / (acc["ne"] + MU_N); muT = (acc["st"] + MU_N / 2 * muT_prev) / (acc["nt"] + MU_N / 2)
        vadj = ve - wl * luckvec() if wl else ve
        m_ = 3 * n + 1; M = np.zeros((m_, m_)); rhs = np.zeros(m_)
        M[:2 * n, :2 * n] = A + Pn; rhs[:2 * n] = vadj - mu * v1 + Pn @ th0
        M[:2 * n, -1] = vs; M[-1, :2 * n] = vs; M[-1, -1] = acc["ssum"] + hk; rhs[-1] = acc["sy"] + hk * h
        M[:2 * n, 2 * n:3 * n] = Bh; M[2 * n:3 * n, :2 * n] = Bh.T; M[2 * n:3 * n, 2 * n:3 * n] = np.diag(Ch + lam_h)
        M[2 * n:3 * n, -1] = Ch; M[-1, 2 * n:3 * n] = Ch; rhs[2 * n:3 * n] = vh + lam_h * hc0
        x = np.linalg.solve(M, rhs)
        T = np.linalg.solve(AT + lamT * np.eye(n), vt - muT * vt1 + lamT * t0)
        return x[:n], x[n:2 * n], x[2 * n:3 * n], x[-1], T, mu, muT

    sO = np.zeros(n); sD = np.zeros(n); sdate = [None] * n
    if shift:
        for t, i in ix.items():
            v = shift.get(t)
            if v is not None: sO[i], sD[i], sdate[i] = v[0], v[1], np.datetime64(v[2])
    son = np.zeros(n, bool)
    dates = g.date.values; ud = np.unique(dates); Pm = np.full((len(g), 7), np.nan)
    for d in ud:
        idx = np.where(dates == d)[0]
        if shift:
            for i in range(n):
                if (not son[i]) and sdate[i] is not None and d > sdate[i]: son[i] = True
        th0 = np.r_[o0 + np.where(son, sO, 0.0), d0 + np.where(son, sD, 0.0)]
        Ov, Dv, HC, hcur, T, mu, muT = solve(th0)
        H = hi[idx]; Aw = ai[idx]; s = site[idx]
        Pm[idx, 0] = mu + Ov[H] + Dv[Aw] + (hcur + HC[H]) * s; Pm[idx, 1] = mu + Ov[Aw] + Dv[H] - (hcur + HC[H]) * s
        Pm[idx, 2] = muT + T[H] + T[Aw]; Pm[idx, 3] = gp[H]; Pm[idx, 4] = gp[Aw]; Pm[idx, 5] = Ov[H] - Dv[H]; Pm[idx, 6] = Ov[Aw] - Dv[Aw]
        for j in idx:
            if not ok[j]: continue
            a_, b_ = hi[j], ai[j]; s_ = site[j]; e1, e2 = eh[j], ea[j]; tpj = tp[j]; shj = sh[j]
            for (oi, di, e, sg) in ((a_, n + b_, e1, s_), (b_, n + a_, e2, -s_)):
                A[oi, oi] += 1; A[di, di] += 1; A[oi, di] += 1; A[di, oi] += 1
                ve[oi] += e; ve[di] += e; v1[oi] += 1; v1[di] += 1; vs[oi] += sg; vs[di] += sg; acc["se"] += e; acc["ne"] += 1
            if s_:
                Bh[a_, a_] += 1; Bh[n + b_, a_] += 1; Bh[b_, a_] -= 1; Bh[n + a_, a_] -= 1; Ch[a_] += 2; vh[a_] += e1 - e2; acc["ssum"] += 2; acc["sy"] += e1 - e2
            AT[a_, a_] += 1; AT[b_, b_] += 1; AT[a_, b_] += 1; AT[b_, a_] += 1; vt[a_] += tpj; vt[b_] += tpj; vt1[a_] += 1; vt1[b_] += 1
            acc["st"] += tpj; acc["nt"] += 1; gp[a_] += 1; gp[b_] += 1
            if hsv[j] > asv[j]: wins[a_] += 1; losses[b_] += 1
            else: wins[b_] += 1; losses[a_] += 1
            if shok[j]:
                o3m[a_] += shj[0]; o3a[a_] += shj[1]; ofm[a_] += shj[2]; ofa[a_] += shj[3]; d3m[b_] += shj[0]; d3a[b_] += shj[1]
                o3m[b_] += shj[4]; o3a[b_] += shj[5]; ofm[b_] += shj[6]; ofa[b_] += shj[7]; d3m[a_] += shj[4]; d3a[a_] += shj[5]
                acc["L3m"] += shj[0] + shj[4]; acc["L3a"] += shj[1] + shj[5]; acc["Lfm"] += shj[2] + shj[6]; acc["Lfa"] += shj[3] + shj[7]
                k = 100.0 / poss[j]
                ka[a_] += k * (3 * shj[0] + shj[2]); kd[b_] += k * (3 * shj[0] + shj[2]); W3[a_, b_] += 3 * k * shj[1]; WF[a_, b_] += k * shj[3]
                ka[b_] += k * (3 * shj[4] + shj[6]); kd[a_] += k * (3 * shj[4] + shj[6]); W3[b_, a_] += 3 * k * shj[5]; WF[b_, a_] += k * shj[7]
    R = g[["game_id", "date", "h", "a"]].copy()
    R["eh"] = Pm[:, 0]; R["ea"] = Pm[:, 1]; R["pp"] = Pm[:, 2]; R["gph"] = Pm[:, 3]; R["gpa"] = Pm[:, 4]; R["nh"] = Pm[:, 5]; R["na"] = Pm[:, 6]
    R["raw_m"] = (R.eh - R.ea) * R.pp / 100; R["raw_t"] = (R.eh + R.ea) * R.pp / 100
    son[:] = [x is not None for x in sdate]
    th0 = np.r_[o0 + np.where(son, sO, 0.0), d0 + np.where(son, sD, 0.0)]
    Ov, Dv, HC, hcur, T, mu, muT = solve(th0)
    now = dict(teams=teams, ix=ix, O=Ov, D=Dv, T=T, HC=HC, h=float(hcur), mu=float(mu), muT=float(muT), o0=o0, d0=d0, gp=gp, wins=wins, losses=losses, conf=conf)
    return R, now


# ---------------------------------------------------------------- players: roster shift and regulars who sat
def load_pbox(path=None):
    p = pd.read_parquet(path or DT + f"cbb_pbox_{SEASON}.parquet")
    p = p[p.athlete_id.notna()].copy(); p["pid"] = p.athlete_id.astype("int64"); p["game_id"] = p.game_id.astype(int); p["team_id"] = p.team_id.astype(int)
    for c in ["minutes", "field_goals_made", "field_goals_attempted", "free_throws_made", "free_throws_attempted", "offensive_rebounds",
              "defensive_rebounds", "assists", "steals", "blocks", "turnovers", "fouls", "points"]:
        p[c] = pd.to_numeric(p[c], errors="coerce").fillna(0)
    p["gs"] = (p.points + 0.4 * p.field_goals_made - 0.7 * p.field_goals_attempted - 0.4 * (p.free_throws_attempted - p.free_throws_made)
               + 0.7 * p.offensive_rebounds + 0.3 * p.defensive_rebounds + p.steals + 0.7 * p.assists + 0.7 * p.blocks - 0.4 * p.fouls - p.turnovers)
    p["date"] = pd.to_datetime(p.game_date)
    return p[["game_id", "date", "team_id", "pid", "minutes", "gs", "athlete_display_name"]].drop_duplicates(["game_id", "team_id", "pid"])


def roster_shifts(pb, st, now1):
    """The shift of each team's prior from its roster, read from the list in its first box score (used from the next day)."""
    PL = st["players"]; tmin_all = st["tmin"]; b = np.array(st["roster_coef"]); out = {}
    net1 = {t: v[0] - v[1] for t, v in st["p1"].items()}
    pri = {t: float(now1["o0"][i] - now1["d0"][i]) for t, i in now1["ix"].items()}
    fg = pb.groupby("team_id").date.min()
    for t, d1 in fg.items():
        if t not in pri: continue
        tmin = tmin_all.get(t, 0.0)
        if not tmin > 0: continue
        ros = pb[(pb.team_id == t) & (pb.date == d1)].pid.unique()
        rs = tr_mpg = tr_gs = lvl = 0.0; rv = 0.0
        for q in ros:
            r = PL.get(int(q))
            if r is None: continue
            team, mn, gs40, tgs40, mpg = r
            if team == t: rs += mn; rv += (mn / tmin) * (gs40 - tgs40)
            else:
                w = min(mpg, 35.0) / 200.0; tr_mpg += w; tr_gs += w * (gs40 - tgs40); lvl += w * (net1.get(team, -12.0) - pri[t])
        ret = rs / tmin
        f = [1.0, pri[t], ret, rv, tr_mpg, tr_gs, lvl, max(0.0, 1 - ret - tr_mpg), pri[t] * (ret - 0.55)]
        dlt = float(np.dot(b, f)); out[t] = (dlt / 2.0, -dlt / 2.0, pd.Timestamp(d1))
    return out


def miss_feats(pb):
    """Regulars (12+ minutes a game so far) who did not play in the team's previous game: share of minutes and value.
    Returns {(game_id, team): (min, val)} for games played and {team: (min, val, names)} for the team's next game."""
    played = {}; nxt = {}
    pb = pb.sort_values(["team_id", "date", "game_id"])
    for t, pt in pb.groupby("team_id"):
        games = pt[["game_id", "date"]].drop_duplicates().values; cum = {}; cumgs = {}; last = set(); ng = 0; nm = {}
        byg = {gid: d for gid, d in pt.groupby("game_id")}

        def cur():
            if ng < 3: return 0.0, 0.0, []
            mpg = {k: v / ng for k, v in cum.items()}; reg = [k for k, v in mpg.items() if v >= 12]
            tot = sum(cum.values()); tg = sum(cumgs.values()) / max(tot, 1); out = [k for k in reg if k not in last]
            return (sum(mpg[k] for k in out) / 200.0, sum((mpg[k] / 200.0) * (40 * (cumgs[k] / max(cum[k], 1) - tg)) for k in out),
                    [(nm.get(k, ""), round(mpg[k], 1)) for k in sorted(out, key=lambda k: -mpg[k])])
        for gid, dt in games:
            a, b, _ = cur(); played[(int(gid), int(t))] = (a, b)
            d = byg[gid]; pl = d[d.minutes > 0]
            for k, mn, gs, name in zip(pl.pid.values, pl.minutes.values, pl.gs.values, pl.athlete_display_name.values):
                cum[k] = cum.get(k, 0) + mn; cumgs[k] = cumgs.get(k, 0) + gs; nm[k] = name
            last = set(pl.pid.values); ng += 1
        nxt[int(t)] = cur()
    return played, nxt


# ---------------------------------------------------------------- second stage and market memory
def second_stage(g, R, st, lines, played, nxt):
    X = g.copy().reset_index(drop=True)
    for c in ["raw_m", "raw_t", "gph", "gpa", "nh", "na", "pp", "eh", "ea"]: X[c] = R[c].values
    X["m"] = X.hs - X.as_; X["t"] = X.hs + X.as_
    mm = np.zeros((len(X), 4)); out_names = {}
    for i, r in enumerate(X.itertuples()):
        for k, tm in ((0, r.h), (2, r.a)):
            v = played.get((r.game_id, tm))
            if v is None and not r.done:
                w = nxt.get(tm, (0.0, 0.0, [])); v = (w[0], w[1]); out_names[(r.game_id, tm)] = w[2]
            if v is None: v = (0.0, 0.0)
            mm[i, k], mm[i, k + 1] = v
    X["mm_h"] = mm[:, 0]; X["mv_h"] = mm[:, 1]; X["mm_a"] = mm[:, 2]; X["mv_a"] = mm[:, 3]
    X["miss_min"] = X.mm_h - X.mm_a; X["miss_val"] = X.mv_h - X.mv_a
    mg = np.minimum(X.gph, X.gpa); X["early"] = X.raw_m / (1.0 + mg / 4.0); X["mingp"] = mg
    X["m_b"] = np.polyval(st["m_b"], X.raw_m); X["t_b"] = np.polyval(st["t_b"], X.raw_t)
    X["line"] = X.game_id.map(lambda i: (lines.get(i) or {}).get("s")); X["tline"] = X.game_id.map(lambda i: (lines.get(i) or {}).get("t"))
    X["line"] = pd.to_numeric(X.line, errors="coerce"); X["tline"] = pd.to_numeric(X.tline, errors="coerce")
    # market memory: only lines of games dated before the day being priced, faded with a 30-day half-life
    LM, hl = st["mm"]["LM"], st["mm"]["hl"]
    teams = np.unique(np.r_[X.h.values, X.a.values]); ix = {t: i for i, t in enumerate(teams)}; n = len(teams)
    A = np.zeros((n, n)); v = np.zeros(n); AT = np.zeros((n, n)); vt = np.zeros(n); last = None
    X["mmd"] = 0.0; X["mmt"] = 0.0
    tdy = pd.Timestamp(now_et().date()); snap = None
    def at_today():      # the memory as it stands today, for the team table and the matchup page (v4.12.1: was read two days out)
        f = 0.5 ** (max(0, (tdy - last).days) / hl) if last is not None else 1.0
        return np.linalg.solve(A * f + LM * np.eye(n), v * f), np.linalg.solve(AT * f + LM * np.eye(n), vt * f)
    for d, gd in X.groupby("date", sort=True):
        if snap is None and d >= tdy: snap = at_today()
        if last is not None:
            f = 0.5 ** (((d - last).days) / hl); A *= f; v *= f; AT *= f; vt *= f
        last = d
        dl = np.linalg.solve(A + LM * np.eye(n), v); dtt = np.linalg.solve(AT + LM * np.eye(n), vt)
        hi = [ix[t] for t in gd.h.values]; ai = [ix[t] for t in gd.a.values]
        X.loc[gd.index, "mmd"] = dl[hi] - dl[ai]; X.loc[gd.index, "mmt"] = dtt[hi] + dtt[ai]
        for r in gd.itertuples():
            if not r.done: continue
            a, b = ix[r.h], ix[r.a]
            if r.line == r.line:
                e = (-r.line) - r.m_b; A[a, a] += 1; A[b, b] += 1; A[a, b] -= 1; A[b, a] -= 1; v[a] += e; v[b] -= e
            if r.tline == r.tline:
                e = r.tline - r.t_b; AT[a, a] += 1; AT[b, b] += 1; AT[a, b] += 1; AT[b, a] += 1; vt[a] += e; vt[b] += e
    # today's market memory for every team, for the matchup simulator
    dl, dtt = snap if snap is not None else at_today()
    mc = st["mcoef"]; tc = st["tcoef"]
    X["p0"] = mc[0] + mc[1] * X.raw_m + mc[2] * X.early + mc[3] * X.miss_min + mc[4] * X.miss_val + mc[5] * X.mmd
    X["p"] = fav_curve(X.p0.values, np.where(X.neutral.values, 0.0, 1.0))      # v4.28.0
    X["pt"] = tc[0] + tc[1] * X.raw_t + tc[2] * X.mmt
    return X, {int(t): (float(dl[i]), float(dtt[i])) for t, i in ix.items()}, out_names


def model(g=None, pb=None, lines=None, st=None):
    st = st or load_state(); g = build_games() if g is None else g; pb = load_pbox() if pb is None else pb
    lines = load_lines() if lines is None else lines
    seed1 = dict(O={t: v[0] for t, v in st["p1"].items()}, D={t: v[1] for t, v in st["p1"].items()}, T=st["p1_T"], HC=st["p1_HC"],
                 mu_prev=st["p1_meta"]["mu_prev"], muT_prev=st["p1_meta"]["muT_prev"], lg3_prev=st["p1_meta"]["lg3_prev"],
                 lgft_prev=st["p1_meta"]["lgft_prev"], h_hist=st["p1_meta"]["h_hist"])
    _, now1 = season_run(g, st, seed1)
    sh = roster_shifts(pb, st, now1)
    seed2 = dict(O={t: v[0] for t, v in st["p2"].items()}, D={t: v[1] for t, v in st["p2"].items()}, T={t: v[2] for t, v in st["p2"].items()},
                 HC={t: v[3] for t, v in st["p2"].items()}, mu_prev=st["mu_prev"], muT_prev=st["muT_prev"], lg3_prev=st["lg3_prev"],
                 lgft_prev=st["lgft_prev"], h_hist=st["h_hist"])
    R, now = season_run(g, st, seed2, shift=sh)
    played, nxt = miss_feats(pb)
    X, mmem, outs = second_stage(g, R, st, lines, played, nxt)
    return dict(st=st, g=g, X=X, now=now, shifts=sh, mmem=mmem, nxt=nxt, outs=outs)


# ---------------------------------------------------------------- lines: closing numbers for market memory, today's book numbers
def _rj(p, default):
    try:
        with open(p) as f: return json.load(f)
    except Exception: return default


def _wj(p, obj):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w") as f: json.dump(obj, f, separators=(",", ":"))
    os.replace(p + ".tmp", p)


def load_lines():
    """{game_id: {"s": home spread at the close, "t": total}}: the seed that ships with the pipeline (ESPN, through Nov 30, 2026),
    then whatever the job has added since."""
    L = {}
    try:
        with gzip.open(S + "cbb_lines_seed.json.gz", "rt") as f:
            L.update({int(k): v for k, v in json.load(f).items()})
    except Exception: pass
    L.update({int(k): v for k, v in _rj(CB + "lines.json", {}).items()})
    return L


ESPN_ODDS = ("https://sports.core.api.espn.com/v2/sports/basketball/leagues/mens-college-basketball/events/{id}/competitions/{id}/odds?limit=50")
_SKIP_PROV = ("live", "numberfire", "teamrankings", "projection", "accuscore", "predict")


def _fnum(x):
    try: return 0.0 if str(x).upper() in ("EVEN", "PK", "PICK") else float(str(x).replace("+", ""))
    except Exception: return None


def fetch_closes(g, budget_sec=75):
    """ESPN's stored closing spread and total for finished games not on file yet. Free, no key. Never fatal."""
    import urllib.request, time
    from concurrent.futures import ThreadPoolExecutor
    store = _rj(CB + "lines.json", {}); have = load_lines(); tried = _rj(CB + "lines_tried.json", {})
    need = [int(i) for i in g[g.done].game_id if int(i) not in have and tried.get(str(int(i)), 0) < 3]
    if not need: return 0
    t0 = time.time()

    def one(gid):
        if time.time() - t0 > budget_sec: return gid, None
        try:
            req = urllib.request.Request(ESPN_ODDS.format(id=gid), headers={"User-Agent": "Mozilla/5.0 (fair-line)"})
            with urllib.request.urlopen(req, timeout=20) as r: js = json.load(r)
        except Exception: return gid, None
        its = [i for i in js.get("items", []) if not any(s in str((i.get("provider") or {}).get("name", "")).lower() for s in _SKIP_PROV)]
        its.sort(key=lambda i: (i.get("provider") or {}).get("priority", 99))
        for it in its:
            h = it.get("homeTeamOdds") or {}; a = it.get("awayTeamOdds") or {}
            hc = _fnum(((h.get("close") or {}).get("pointSpread") or {}).get("american")); ac = _fnum(((a.get("close") or {}).get("pointSpread") or {}).get("american"))
            if hc is None and ac is not None: hc = -ac
            if hc is None or abs(hc) > 60: continue
            return gid, {"s": hc, "t": _fnum(it.get("overUnder")), "b": (it.get("provider") or {}).get("name")}
        return gid, {}
    got = 0
    with ThreadPoolExecutor(10) as ex:
        for gid, v in ex.map(one, need):
            if v: store[str(gid)] = v; got += 1
            elif v is not None: tried[str(gid)] = tried.get(str(gid), 0) + 1
    _wj(CB + "lines.json", store); _wj(CB + "lines_tried.json", tried)
    return got


def read_relay(date):
    """Every college game-odds file the relay saved for DATE, oldest first: [(label, pulled 'HH:MM', [games])].
    A game: dict(away, home, tip, books={book: {"s": {team: (point, price)}, "t": {"Over": (point, price), ...}, "h": {team: price}}})."""
    out = []
    for sfx, lab in (("", "midday"), ("_close12", "midday"), ("_close13", "midday"), ("_pm", "evening"), ("_late", "late")):
        p = O + f"games/CBB_{date}{sfx}.txt"
        if not os.path.exists(p): continue
        games = []; cur = None; pulled = ""
        for ln in open(p, encoding="utf-8"):
            ln = ln.rstrip("\n")
            if ln.startswith("# relay pulled"):
                m = re.search(r"pulled (\d{4}-\d\d-\d\d) (\d\d:\d\d)", ln); pulled = m.group(2) if m else ""
            elif ln.startswith("# game: "):
                a, _, h = ln[8:].partition(" @ "); cur = dict(away=a.strip(), home=h.strip(), tip=None, books={}); games.append(cur)
            elif ln.startswith("# tip: ") and cur is not None: cur["tip"] = ln[7:23]
            elif cur is not None and ln.count("|") == 4 and not ln.startswith("bookmaker_key"):
                bk, mk, team, pt, px = ln.split("|")
                try: px = int(float(px)); pt = float(pt) if pt != "" else None
                except ValueError: continue
                d = cur["books"].setdefault(bk, {"s": {}, "t": {}, "h": {}})
                if mk == "spreads" and pt is not None: d["s"][team] = (pt, px)
                elif mk == "totals" and pt is not None: d["t"][team] = (pt, px)
                elif mk == "h2h": d["h"][team] = px
        mt = os.path.getmtime(p)
        out.append((mt, lab, pulled, games))
    out.sort(key=lambda x: x[0])
    return [(lab, pulled, games) for _, lab, pulled, games in out]


def _sim(a, b):
    a, b = norm(a), norm(b)
    return 1.0 if a == b else difflib.SequenceMatcher(None, a, b).ratio()


def match_relay(games, X):
    """Tie each relay game to a schedule game by team names and tip time. Returns {game_id: quote} with the home side worked out."""
    out = {}; miss = []
    cand = X[~X.done]
    for rg in games:
        try: tip = pd.Timestamp(rg["tip"], tz=ET)
        except Exception: tip = None
        best, bs, flip = None, 0.0, False
        for r in cand.itertuples():
            if tip is not None and r.tip == r.tip and abs((r.tip - tip.tz_convert("UTC")).total_seconds()) > 4 * 3600: continue
            s1 = min(_sim(rg["home"], r.hfull), _sim(rg["away"], r.afull)); s2 = min(_sim(rg["home"], r.afull), _sim(rg["away"], r.hfull))
            if max(s1, s2) > bs: best, bs, flip = r, max(s1, s2), s2 > s1
        if best is None or bs < 0.82:
            miss.append(f"{rg['away']} @ {rg['home']} ({bs:.2f})"); continue
        home_nm, away_nm = (rg["away"], rg["home"]) if flip else (rg["home"], rg["away"])
        q = dict(books={}, tip=rg["tip"])
        for bk, d in rg["books"].items():
            e = {}
            if home_nm in d["s"] and away_nm in d["s"]: e["s"] = d["s"][home_nm][0]; e["sp_h"] = d["s"][home_nm][1]; e["sp_a"] = d["s"][away_nm][1]
            if "Over" in d["t"] and "Under" in d["t"]: e["t"] = d["t"]["Over"][0]; e["tp_o"] = d["t"]["Over"][1]; e["tp_u"] = d["t"]["Under"][1]
            if home_nm in d["h"] and away_nm in d["h"]: e["ml_h"] = d["h"][home_nm]; e["ml_a"] = d["h"][away_nm]
            if e: q["books"][bk] = e
        sp = [e["s"] for b, e in q["books"].items() if "s" in e and b not in SKIP_BOOKS]; tt = [e["t"] for b, e in q["books"].items() if "t" in e and b not in SKIP_BOOKS]
        q["cs"] = float(np.median(sp)) if sp else None; q["ct"] = float(np.median(tt)) if tt else None; q["nb"] = len(sp)
        out[int(best.game_id)] = q
    if miss:      # book games the schedule could not place (non Division I opponents, or a name the two sources spell too differently)
        print(f"college lines: {len(miss)} of {len(games)} book games not matched to the schedule: " + "; ".join(miss[:8]))
        try:
            os.makedirs(CB, exist_ok=True); json.dump({"at": f"{now_et():%Y-%m-%d %H:%M}", "n": len(games), "miss": miss}, open(CB + "unmatched.json", "w"))
        except Exception: pass
    return out


# ---------------------------------------------------------------- the paper test
def paper_load(): return _rj(CB + "paper.json", {"v": 1, "since": None, "games": {}})


def _side_price(e, side): return e.get("sp_h" if side == "h" else "sp_a")


def paper_log(date, M, kind="picks"):
    """picks: the first line seen for a game is logged, with a pick when the rule fires. close: the latest line seen is recorded."""
    now = now_et(); X = M["X"]; pap = paper_load(); pap["since"] = pap["since"] or date
    files = read_relay(date)
    if not files: print(f"college paper test: no college lines on file for {date}"); return pap
    lab, pulled, games = files[-1]; Q = match_relay(games, X); n_new = n_pick = n_upd = 0
    for r in X[(~X.done) & (X.date == pd.Timestamp(date))].itertuples():
        q = Q.get(int(r.game_id))
        if not q: continue
        hr = q["books"].get(BET_BOOK) or {}
        line = hr.get("s", q["cs"]); book = BET_BOOK if "s" in hr else "consensus"
        if line is None: continue
        if r.tip == r.tip and (r.tip.tz_convert(ET) - now).total_seconds() < 5 * 60: continue      # already under way: never log or update
        k = str(int(r.game_id)); e = pap["games"].get(k)
        snap = dict(line=line, book=book, cs=q["cs"], nb=q["nb"], ph=hr.get("sp_h"), pa=hr.get("sp_a"), at=f"{date} {pulled}", run=lab)
        if e is None:
            if kind != "picks": continue      # a first line is only ever logged by the midday run, so an evening line is never called the first line
            gap = float(r.p + line); pick = None
            rule = (not r.neutral) and date[5:7] != "11" and book == BET_BOOK and abs(gap) >= RULE_GAP
            if rule: pick = "h" if gap > 0 else "a"
            e = dict(date=date, h=int(r.h), a=int(r.a), hn=r.hname, an=r.aname, neutral=bool(r.neutral), p=round(float(r.p), 2), mv=MODEL_VER, first=snap, last=snap,
                     pick=pick, price=_side_price(hr, pick) if pick else None, status="open")
            pap["games"][k] = e; n_new += 1; n_pick += bool(pick)
        elif e.get("status") == "open":
            if e["last"].get("book") == BET_BOOK and book != BET_BOOK: continue      # Hard Rock took the game down: keep its last number, never swap in the consensus
            e["last"] = snap; n_upd += 1
    _wj(CB + "paper.json", pap)
    print(f"college paper test {date} ({lab} pull {pulled}): {len(Q)} games matched to lines, {n_new} first lines logged, {n_pick} picks, {n_upd} later lines recorded")
    return pap


def _settle(side, line, price, m):
    """Result of a spread bet on side at home line `line`: 1 win, 0 loss, None push; and units won on one unit risked."""
    res = (m + line) if side == "h" else -(m + line)
    if res == 0: return None, 0.0
    px = price if price else -110
    return (1, (px / 100.0) if px > 0 else (100.0 / -px)) if res > 0 else (0, -1.0)


def paper_grade(M):
    X = M["X"].set_index("game_id"); pap = paper_load(); n = 0
    # v4.19.0: finals from ESPN's own scoreboard (espn_scores.py) for games the schedule file does not have as finished yet.
    # The file always wins where it has the game. An ESPN final is used only when its two team numbers are this game's.
    try:
        import espn_scores
        ES = espn_scores.finals("CBB")
    except Exception as x:
        ES = {}; print("college: ESPN finals not read:", x)
    ahead = 0
    for k, e in pap["games"].items():
        if e.get("status") != "open": continue
        gid = int(k)
        r = X.loc[gid] if gid in X.index else None
        if r is not None and r.done:
            hs, as_ = int(r.hs), int(r.as_)
            # v4.29.1: on a neutral court the schedule can swap which club it calls home after the line was logged (Iowa State and
            # Missouri State, Dec 18). The line, the pick and the model number in this row belong to the home club it was logged with,
            # so the score is read that way round too. No pick has ever been logged on a neutral court, so no past grade changes.
            if "h" in r.index and "a" in r.index and e.get("h") is not None and r["h"] == r["h"] and r["a"] == r["a"] and int(r["h"]) == int(e["a"]) and int(r["a"]) == int(e["h"]): hs, as_ = as_, hs
        else:
            f = ES.get(str(gid))
            if f and int(f["h"]) == int(e["h"]) and int(f["a"]) == int(e["a"]):
                hs, as_ = int(f["hs"]), int(f["as"]); e["src"] = "espn"; ahead += 1
            else:
                if r is None and e["date"] < str((now_et() - datetime.timedelta(days=5)).date()): e["status"] = "void"
                continue
        m = float(hs - as_); e["final"] = [as_, hs]; e["m"] = m; e["status"] = "done"; n += 1
        if e.get("pick"):
            e["won"], e["units"] = _settle(e["pick"], e["first"]["line"], e.get("price"), m)
            e["move"] = round((e["first"]["line"] - e["last"]["line"]) * (1 if e["pick"] == "h" else -1), 2)      # + means the line moved toward the pick
        # the closing lane: the same rule read at the last line seen
        lc = e["last"]["line"]; gap = e["p"] + lc
        if (not e["neutral"]) and e["date"][5:7] != "11" and e["last"]["book"] == BET_BOOK and abs(gap) >= RULE_GAP:
            sd = "h" if gap > 0 else "a"; px = e["last"].get("ph" if sd == "h" else "pa")
            w, u = _settle(sd, lc, px, m); e["cpick"] = sd; e["cwon"] = w; e["cunits"] = u; e["cprice"] = px
    if ahead: print(f"college: {ahead} finals taken from ESPN's scoreboard ahead of the schedule file")
    _wj(CB + "paper.json", pap)
    return pap, n


def paper_summary(pap):
    def lane(won, units, pick):
        w = l = p = 0; u = 0.0; mv = []; toward = moved = 0
        for e in pap["games"].values():
            if e.get("status") != "done" or not e.get(pick): continue
            r = e.get(won)
            if r is None: p += 1
            elif r: w += 1
            else: l += 1
            u += e.get(units) or 0.0
            if pick == "pick" and e.get("move") is not None:
                mv.append(e["move"]); moved += e["move"] != 0; toward += e["move"] > 0
        n = w + l
        return dict(w=w, l=l, p=p, units=round(u, 2), pct=round(100 * w / n, 1) if n else None, roi=round(100 * u / (n + p), 1) if n + p else None,
                    move=round(float(np.mean(mv)), 2) if mv else None, toward=toward, moved=moved)
    op = sum(1 for e in pap["games"].values() if e.get("status") == "open" and e.get("pick"))
    return dict(since=pap.get("since"), am=lane("won", "units", "pick"), close=lane("cwon", "cunits", "cpick"), open=op,
                seen=sum(1 for e in pap["games"].values() if e.get("status") in ("done", "open")))


# ---------------------------------------------------------------- output for the page
def _hex(c, d):
    c = str(c or "").strip().lstrip("#")
    return "#" + c if re.fullmatch(r"[0-9a-fA-F]{6}", c) else d


def ncdf(x): return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def build_output(M, pap):
    st, g, X, now = M["st"], M["g"], M["X"], M["now"]; ne = now_et(); today = pd.Timestamp(ne.date())
    ix = now["ix"]; teams = now["teams"]; net = now["O"] - now["D"]
    # names, colors, conferences from the schedule
    info = {}
    for r in g.itertuples():
        info.setdefault(int(r.h), (r.hname, r.habbr, _hex(r.hcol, "#3a4a44"), _hex(r.hcol2, "#d8d2c0"), r.hfull)); info.setdefault(int(r.a), (r.aname, r.aabbr, _hex(r.acol, "#3a4a44"), _hex(r.acol2, "#d8d2c0"), r.afull))
    # schedule strength: average net rating of the opponents played
    opp = collections.defaultdict(list)
    for r in X[X.done].itertuples(): opp[int(r.h)].append(net[ix[r.a]]); opp[int(r.a)].append(net[ix[r.h]])
    order = np.argsort(-net); rank = {int(teams[i]): k + 1 for k, i in enumerate(order)}
    # rank a week ago, from the daily history kept with the books
    hist = _rj(CB + "ranks.json", {}); hist[str(ne.date())] = {str(t): r for t, r in rank.items()}
    for k in sorted(hist)[:-40]: hist.pop(k, None)
    _wj(CB + "ranks.json", hist)
    past = [k for k in sorted(hist) if k <= str((ne - datetime.timedelta(days=7)).date())]; ref = hist[past[-1]] if past else (hist[sorted(hist)[0]] if len(hist) > 1 else {})
    mmem = M["mmem"]; nxt = M["nxt"]; T = []
    for t in teams:
        t = int(t); i = ix[t]; nm = info.get(t, (str(t), str(t), "#3a4a44", "#d8d2c0", str(t)))
        mm = nxt.get(t, (0.0, 0.0, []))
        T.append(dict(id=t, n=nm[0], ab=nm[1], c=nm[2], c2=nm[3], rk=rank[t], was=int(ref.get(str(t), 0)) or None, net=round(float(net[i]), 1),
                      o=round(float(now["mu"] + now["O"][i]), 1), d=round(float(now["mu"] + now["D"][i]), 1), tp=round(float(now["muT"] + now["T"][i]), 1),
                      w=int(now["wins"][i]), l=int(now["losses"][i]), sos=round(float(np.mean(opp[t])), 1) if opp[t] else None,
                      O=round(float(now["O"][i]), 3), D=round(float(now["D"][i]), 3), T=round(float(now["T"][i]), 3), H=round(float(now["HC"][i]), 3),
                      mm=round(mmem.get(t, (0, 0))[0], 3), mt=round(mmem.get(t, (0, 0))[1], 3), xm=round(mm[0], 4), xv=round(mm[1], 4), gp=int(now["gp"][i]),
                      out=[a for a, _ in mm[2]][:3]))
    T.sort(key=lambda x: x["rk"])
    # today's and tomorrow's games, with the book's numbers from the newest relay pull
    quotes = {}; pulled = None
    for dd in (today, today + pd.Timedelta(days=1)):
        fs = read_relay(str(dd.date()))
        if fs and pulled is None: pulled = f"{dd.date()} {fs[-1][1]}"
        for lab, pl, games in fs: quotes.update(match_relay(games, X))
    fs0 = read_relay(str(today.date()))
    if fs0:
        for lab, pl, games in fs0: quotes.update(match_relay(games, X))
    G = []; sd = st["sd"]
    days = sorted({d for d in X.date.unique() if today - pd.Timedelta(days=1) <= pd.Timestamp(d) <= today + pd.Timedelta(days=1)})
    lines = load_lines()
    try:      # v4.29.1: finals ESPN's scoreboard already has (the same file the grader reads), for games the schedule file has not finished yet
        import espn_scores
        ES = espn_scores.finals("CBB")
    except Exception:
        ES = {}
    for r in X[X.date.isin(days)].itertuples():
        q = quotes.get(int(r.game_id)) or {}; hr = (q.get("books") or {}).get(BET_BOOK) or {}
        ph = (r.pt + r.p) / 2.0; pa = (r.pt - r.p) / 2.0
        e = dict(id=int(r.game_id), day=str(pd.Timestamp(r.date).date()), tip=r.tip.tz_convert(ET).strftime("%Y-%m-%dT%H:%M") if r.tip == r.tip else None,
                 h=int(r.h), a=int(r.a), nu=bool(r.neutral), p=round(float(r.p), 1), pt=round(float(r.pt), 1), sh=round(float(ph), 0), sa=round(float(pa), 0),
                 wp=round(float(ncdf(r.p / sd)), 3), done=bool(r.done))
        if r.done:
            e["fs"] = [int(r.as_), int(r.hs)]; cl = lines.get(int(r.game_id)) or {}
            if cl.get("s") is not None: e["cl"] = cl["s"]
            if cl.get("t") is not None: e["clt"] = cl["t"]
        else:      # v4.29.1: a pick could be graded from ESPN's final while its game still showed as not finished
            f = ES.get(str(int(r.game_id)))
            try:
                if f and int(f["h"]) == int(r.h) and int(f["a"]) == int(r.a): e["done"] = True; e["fs"] = [int(f["as"]), int(f["hs"])]; e["fsrc"] = "espn"
                elif f and int(f["h"]) == int(r.a) and int(f["a"]) == int(r.h): e["done"] = True; e["fs"] = [int(f["hs"]), int(f["as"])]; e["fsrc"] = "espn"
            except Exception: pass
        if q:
            bs = hr.get("s", q.get("cs")); bt = hr.get("t", q.get("ct"))
            e.update(bs=bs, bt=bt, bk="hr" if "s" in hr else "cs", nb=q.get("nb"), sph=hr.get("sp_h"), spa=hr.get("sp_a"), mlh=hr.get("ml_h"), mla=hr.get("ml_a"))
            if q.get("cs") is not None: e["cs"] = q["cs"]
        pe = pap["games"].get(str(int(r.game_id)))
        if pe:
            # v4.29.1: a row logged with the other club as home (a neutral court the schedule later turned round) is shown for today's home club
            sw = pe.get("h") is not None and pe.get("a") is not None and int(pe["h"]) == int(r.a) and int(pe["a"]) == int(r.h)
            fl = (lambda v: None if v is None else -v) if sw else (lambda v: v); sdf = (lambda s: {"h": "a", "a": "h"}.get(s, s)) if sw else (lambda s: s)
            e["pp"] = dict(pick=sdf(pe.get("pick")), line=fl(pe["first"]["line"]), price=pe.get("price"), at=pe["first"]["at"], last=fl(pe["last"]["line"]), won=pe.get("won"), cpick=sdf(pe.get("cpick")), cwon=pe.get("cwon"))
            if e.get("bs") is None and not r.done: e["bs"] = fl(pe["last"]["line"]); e["bk"] = "hr" if pe["last"]["book"] == BET_BOOK else "cs"
        G.append(e)
    # game of the day: best combined rank among today's games, closeness as the tiebreak
    td = [e for e in G if e["day"] == str(today.date())] or [e for e in G if not e["done"]]
    if td:
        best = min(td, key=lambda e: (rank[e["h"]] + rank[e["a"]], abs(e["p"]))); best["gotd"] = True
    # the picker's season so far, replayed day by day with only earlier games (no line needed for the first three)
    D = X[X.done & X.p.notna()]
    rec = dict(n=int(len(D)), win=round(100 * float(((D.p > 0) == (D.m > 0)).mean()), 1) if len(D) else None, miss=round(float((D.m - D.p).abs().mean()), 2) if len(D) else None)
    L = D[D.line.notna()]
    if len(L):
        nz = L[L.line != 0]; rec.update(lined=int(len(L)), miss_l=round(float((L.m - L.p).abs().mean()), 2), miss_c=round(float((L.m + L.line).abs().mean()), 2),
                                        fav=round(100 * float(((nz.line < 0) == (nz.m > 0)).mean()), 1) if len(nz) else None)
        Hc = L[~L.neutral]; gp_ = (Hc.p + Hc.line).values; rs = (Hc.m + Hc.line).values; k = (gp_ != 0) & (rs != 0)
        rec["ats"] = [int((np.sign(gp_[k]) == np.sign(rs[k])).sum()), int(k.sum() - (np.sign(gp_[k]) == np.sign(rs[k])).sum())]
    recent = sorted([dict(id=int(k), d=e["date"], hn=e["hn"], an=e["an"], h=e["h"], a=e["a"], pick=e.get("pick"), line=e["first"]["line"], price=e.get("price"), last=e["last"]["line"],
                          fs=e.get("final"), won=e.get("won"), units=e.get("units"), st=e["status"], cpick=e.get("cpick"), cwon=e.get("cwon"))
                     for k, e in pap["games"].items() if e.get("pick") or e.get("cpick")], key=lambda x: (x["d"], x["id"]), reverse=True)[:60]
    out = dict(v=1, season=SEASON, built=ne.strftime("%Y-%m-%d %H:%M"), through=str(X[X.done].date.max().date()) if X.done.any() else None, lines_at=pulled,
               teams=T, games=G, rec=rec, paper=paper_summary(pap), picks=recent,
               k=dict(mu=round(now["mu"], 3), muT=round(now["muT"], 3), h=round(now["h"], 3), m_b=st["m_b"], t_b=st["t_b"], mc=st["mcoef"], tc=st["tcoef"], sd=round(st["sd"], 2), sdt=round(st["sdt"], 2), gap=RULE_GAP, fc=dict(k=list(FAV_K), c=list(FAV_C)), ver=MODEL_VER),
               test=dict(clean="295-273", clean_pct=51.9, dev="2413-2104", dev_pct=53.4, open3="1087-941", open3_pct=53.6, need=1000))
    os.makedirs(O + "research", exist_ok=True)
    with open(O + "research/cbb.json", "w") as f: json.dump(out, f, separators=(",", ":"))
    return out


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "run"
    if cmd == "report":
        s = paper_summary(paper_load()); a, c = s["am"], s["close"]
        print(f"College paper test (tracking only) since {s['since']}: first line {a['w']}-{a['l']}-{a['p']}, {a['units']:+.2f} units"
              + (f", line moved toward the pick {a['toward']} of {a['moved']}" if a["moved"] else "") + f" | closing line {c['w']}-{c['l']}-{c['p']}, {c['units']:+.2f} units | open {s['open']}")
        try:
            import cbb_pl; t = cbb_pl.report(CB)
            if t: print(t)
        except Exception: pass
        return
    os.makedirs(CB, exist_ok=True)
    g = build_games()
    if cmd == "run":
        try: got = fetch_closes(g); print(f"college closing lines added from ESPN: {got}")
        except Exception as e: print("college closing lines not refreshed:", type(e).__name__)
    M = model(g=g)
    if cmd == "picks": paper_log(sys.argv[2], M, "picks"); pap = paper_load()
    elif cmd == "close": paper_log(sys.argv[2], M, "close"); pap = paper_load()
    else: pap, n = paper_grade(M); print(f"college paper picks graded: {n}")
    out = build_output(M, pap); X = M["X"]; up = X[~X.done]
    print(f"college: {int(X.done.sum())} games through {out['through']}, {len(up)} to come in the window, {len(out['teams'])} teams, "
          f"lines on file for {int(X[X.done].line.notna().sum())} finished games, book numbers on {sum(1 for e in out['games'] if e.get('bs') is not None)} of {len(out['games'])} listed")
    print("top 8:", ", ".join(f"{t['n']} {t['net']:+.1f}" for t in out["teams"][:8]))
    try:      # v4.14.0: college player props, tracking only. A failure here never touches the team pages above
        import cbb_pl; cbb_pl.run(M, out, O, CB, pd.Timestamp(now_et().date()))
    except Exception as e:
        print("COLLEGE PROPS STEP FAILED:", type(e).__name__, str(e)[:160])


if __name__ == "__main__":
    main()
