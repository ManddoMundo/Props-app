"""NFL game bench (project file 65, steps G0a and G0b). Lab only: nothing here prices, picks or writes to the books.

Rebuilds two pickers, every game priced only from what was known before it:
  ratings  the shipped Elo and points model, walked with games.py's own classes (gate: the record in the CHANGELOG)
  v2r      a rebuild of game model v2 from project file 21: the ratings, pass and rush EPA per play for each offense and
           defense (opponent adjusted, a fast and a slow speed), the starting quarterback, rest, division, home field and
           market memory (club ratings walked from earlier games' closing spreads; never this game's line).
           Ridge, refitted for each season on earlier seasons only. Two numbers per game: with the quarterbacks who
           started (known at kickoff), and with the quarterbacks who started each club's previous game (known early).

Every speed below was set before anything was scored and is not tuned.

v2.1 (v4.31.0, project files 70 and 74; "variant F" in file 70, tested there before it was built):
  - the weights are fitted on the quarterback as he could be named early (pm_v2i), the same way the model is served live;
    v2 fitted on the kickoff starter and was served the early guess.
  - in week 1 each club is read at its usual quarterback level. Last season's final starter is often a backup.
  - pm_v2o, the number for the page's move card, is the same model with the previous game's starter and NO injury report,
    because the report is posted after the week's first line.
  pm_v2 (kickoff starter known, fitted on kickoff starters) is kept as the ceiling to compare against.

Set-up:  data/games.csv        raw.githubusercontent.com/nflverse/nfldata/master/data/games.csv
         data/nfelo_games.csv  raw.githubusercontent.com/greerreNFL/nfelo/main/output_data/nfelo_games.csv
         data/pbp_<y>.parquet  github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_<y>.parquet (2006 on)
         python3 -I nfl_gbench_prep.py data      (writes team_game.csv and qb_game.csv)
Run:     python3 nfl_gbench.py <data dir> <pipeline dir> <out csv> [scramble_from_season or 0] [state file to write for nfl_v2.py]
         The early quarterback (pm_v2i) also needs data/inj_<y>.parquet (nflverse-data release "injuries", 2009 on).
"""
import sys, math, datetime
import numpy as np, pandas as pd

D = sys.argv[1].rstrip("/") + "/"
sys.path.insert(0, sys.argv[2])
OUT = sys.argv[3]
SCR = int(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4].isdigit() and int(sys.argv[4]) > 0 else None
import games as G      # the shipped classes: Elo, Pts, CFG, PTS, score

NORM = {"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA"}      # LAR: nfelo's code for the Rams (v4.35.0; their openers were missing before)
K_FAST, K_SLOW, REV_EPA, K_MU = 0.12, 0.04, 0.35, 0.005        # EPA rating speeds and the pull to average each new season
QB_PRIOR_N, QB_PRIOR, QB_DECAY, QB_OFF = 200.0, -0.05, 0.985, 0.80   # a new passer starts 0.05 EPA a dropback under average, worth 200 dropbacks
TQ_A = 0.15                                                   # how fast a club's "usual quarterback" level follows its starters
K_MM, REV_MM, K_H = 0.30, 0.25, 0.01                          # market memory speed, season pull, home edge speed
ALPHAS = (1.0, 10.0, 30.0, 100.0, 300.0)
FEATS = ["elo", "pts", "pf", "ps", "rf", "rs", "qb", "qgap", "rest", "div", "hm", "mm"]
FIRST_TRAIN, FIRST_TEST = 2007, 2015
SNAP = 2026          # the live season: the state file holds every rating as that season starts


def load():
    g = pd.read_csv(D + "games.csv", low_memory=False)
    g = g[g.season >= 2005].sort_values(["season", "week", "gameday", "gametime"]).reset_index(drop=True)
    t = pd.read_csv(D + "team_game.csv"); q = pd.read_csv(D + "qb_game.csv")
    if SCR:      # leakage check: scramble every result and every box from SCR on; nothing before SCR may move
        rng = np.random.default_rng(7); m = g.season >= SCR; idx = g.index[m & g.result.notna()].to_numpy(); p = rng.permutation(idx)
        for c in ("home_score", "away_score", "result", "total"):
            g.loc[idx, c] = g.loc[p, c].to_numpy()
        for df, cols in ((t, ["db", "epa_db", "ru", "epa_ru"]), (q, ["db", "epa"])):
            i2 = df.index[df.season >= SCR].to_numpy(); p2 = rng.permutation(i2)
            df.loc[i2, cols] = df.loc[p2, cols].to_numpy()
    return g, t, q


def injured():
    """(season, week, player id) for everyone listed Out or Doubtful on that week's injury report (nflverse injuries, 2009 on)."""
    out = set()
    for y in range(2009, 2027):
        try:
            i = pd.read_parquet(D + f"inj_{y}.parquet", columns=["season", "week", "gsis_id", "report_status"])
        except Exception:
            continue
        i = i[i.report_status.isin(["Out", "Doubtful"]) & i.gsis_id.notna()]
        out |= set(zip(i.season.astype(int), i.week.astype(int), i.gsis_id))
    return out


class Rate:
    """Opponent-adjusted EPA per play: offense and defense for every club, nudged by each game."""
    def __init__(self, k):
        self.k, self.O, self.Df, self.mu, self.last = k, {}, {}, 0.0, {}

    def pre(self, t, s):
        self.O.setdefault(t, 0.0); self.Df.setdefault(t, 0.0)
        if self.last.get(t) not in (None, s):
            self.O[t] *= 1 - REV_EPA; self.Df[t] *= 1 - REV_EPA
        self.last[t] = s

    def edge(self, h, a):
        return (self.O[h] + self.Df[a]) - (self.O[a] + self.Df[h])

    def update(self, off, de, x):
        e = x - (self.mu + self.O[off] + self.Df[de]); self.O[off] += self.k * e; self.Df[de] += self.k * e; self.mu += K_MU * e


def build(g, t, q):
    c = G.CFG["NFL"]; el, pp = G.Elo(c), G.Pts(G.PTS["NFL"])
    R = {n: Rate(k) for n, k in (("pf", K_FAST), ("ps", K_SLOW), ("rf", K_FAST), ("rs", K_SLOW))}
    TG = {(r.game_id, NORM.get(r.posteam, r.posteam)): r for r in t.itertuples()}
    QG = {}
    for r in q.itertuples():
        QG.setdefault((r.game_id, NORM.get(r.posteam, r.posteam)), []).append(r)
    qn, qd, qlast = {}, {}, {}             # quarterback: decayed EPA above expectation, decayed dropbacks, last season seen
    tq, lastqb, lastday, lastwd = {}, {}, {}, {}
    MR, mlast, H = {}, {}, 2.5
    INJ = injured(); passers = {}          # passers: each club's quarterbacks, most recent first (5 or more dropbacks in a game)
    rows = []

    def early(tm, s, wk):
        """The starter as he can be named before game day: last game's starter, unless the report rules him out, then the
        club's most recent other passer."""
        g0 = lastqb.get(tm)
        if g0 is not None and (s, wk, g0) in INJ:
            return next((x for x in passers.get(tm, []) if x != g0 and (s, wk, x) not in INJ), None)
        return g0

    def qrate(i, s):
        if i is None or (isinstance(i, float) and math.isnan(i)):
            return QB_PRIOR
        if i in qlast and qlast[i] != s:
            qn[i] *= QB_OFF; qd[i] *= QB_OFF; qlast[i] = s
        return (qn.get(i, 0.0) + QB_PRIOR * QB_PRIOR_N) / (qd.get(i, 0.0) + QB_PRIOR_N)

    def qpeek(i, s):
        """The same rating as qrate, read without touching the books (a look at a passer who may never play must not age him)."""
        if i is None or (isinstance(i, float) and math.isnan(i)):
            return QB_PRIOR
        k = QB_OFF if (i in qlast and qlast[i] != s) else 1.0
        return (qn.get(i, 0.0) * k + QB_PRIOR * QB_PRIOR_N) / (qd.get(i, 0.0) * k + QB_PRIOR_N)

    snap = {}
    for r in g.itertuples():
        s = int(r.season); h0, a0 = r.home_team, r.away_team; h, a = NORM.get(h0, h0), NORM.get(a0, a0); neu = r.location == "Neutral"
        if s >= SNAP and not snap:      # every rating as it stood before the first game of the live season (nfl_v2.py carries on from here)
            snap.update(season=SNAP, rates={n: dict(k=x.k, O=dict(x.O), Df=dict(x.Df), mu=x.mu, last=dict(x.last)) for n, x in R.items()},
                        qn=dict(qn), qd=dict(qd), qlast=dict(qlast), tq=dict(tq), lastqb=dict(lastqb), passers={k: list(v) for k, v in passers.items()},
                        MR=dict(MR), mlast=dict(mlast), H=H)
        el.pre(h0, s); el.pre(a0, s); pp.pre(h0, s); pp.pre(a0, s)      # the shipped ratings keep the file's own club codes
        d = el.diff(h0, a0, neu); ph, pa = pp.proj(h0, a0, neu)
        for x in R.values():
            x.pre(h, s); x.pre(a, s)
        for tm in (h, a):
            MR.setdefault(tm, 0.0)
            if mlast.get(tm) not in (None, s):
                MR[tm] *= 1 - REV_MM
            mlast[tm] = s
        day = datetime.date.fromisoformat(str(r.gameday))
        qh = None if pd.isna(r.home_qb_id) else r.home_qb_id; qa = None if pd.isna(r.away_qb_id) else r.away_qb_id
        rh, ra = qrate(qh, s), qrate(qa, s)
        rh0, ra0 = qrate(lastqb.get(h), s), qrate(lastqb.get(a), s)       # the passer who started each club's previous game
        th, ta = tq.get(h, rh0), tq.get(a, ra0)
        eh, ea = early(h, s, int(r.week)), early(a, s, int(r.week)); rh1, ra1 = qpeek(eh, s), qpeek(ea, s)
        rho, rao = rh0, ra0                                               # for the move card: previous starter, no injury report
        if int(r.week) == 1:      # v2.1: week 1 at each club's usual quarterback level (last season's final starter is often a backup)
            rh1, ra1, rho, rao = th, ta, th, ta
        mnf = any(lastwd.get(tm) == "Monday" and (day - lastday[tm]).days <= 8 for tm in (h, a))
        res = None if pd.isna(r.result) else float(r.result)
        rest = 0.0 if pd.isna(r.home_rest) or pd.isna(r.away_rest) else float(np.clip(r.home_rest - r.away_rest, -7, 7))
        f = dict(elo=d / c["PPE"], pts=ph - pa, pf=R["pf"].edge(h, a), ps=R["ps"].edge(h, a), rf=R["rf"].edge(h, a), rs=R["rs"].edge(h, a),
                 qb=rh - ra, qgap=(rh - th) - (ra - ta), rest=rest, div=float(r.div_game) * (0 if neu else 1), hm=0.0 if neu else 1.0,
                 mm=MR[h] - MR[a] + (0 if neu else H))
        rows.append(dict(f, season=s, week=int(r.week), gid=r.game_id, gt=r.game_type, day=str(r.gameday), wd=r.weekday, home=h, away=a, res=res,
                         spr=None if pd.isna(r.spread_line) else float(r.spread_line), tl=None if pd.isna(r.total_line) else float(r.total_line),
                         tot=None if res is None else float(r.home_score + r.away_score), pm_elo=d / c["PPE"], pt=ph + pa,
                         qb_open=rho - rao, qgap_open=(rho - th) - (rao - ta), qb_inj=rh1 - ra1, qgap_inj=(rh1 - th) - (ra1 - ta),
                         ok_prev=int(qh == lastqb.get(h)) + int(qa == lastqb.get(a)), ok_inj=int(qh == eh) + int(qa == ea), mnf=int(mnf), qb_same=int(qh == lastqb.get(h) and qa == lastqb.get(a)),
                         roof=None if pd.isna(r.roof) else r.roof, wind=None if pd.isna(r.wind) else float(r.wind), temp=None if pd.isna(r.temp) else float(r.temp), neutral=int(neu)))
        if res is None:
            continue
        # ---- everything below happens after the game ----
        el.update(h0, a0, d, res, True); pp.update(h0, a0, r.home_score, r.away_score, neu)
        for off, de in ((h, a), (a, h)):
            b = TG.get((r.game_id, off))
            if b is not None:
                if b.db >= 5:
                    R["pf"].update(off, de, b.epa_db / b.db)
                if b.ru >= 5:
                    R["rf"].update(off, de, b.epa_ru / b.ru)
                exp = R["ps"].mu + R["ps"].Df[de]              # what an average passer was expected to do against this defense
                for z in sorted(QG.get((r.game_id, off), []), key=lambda z: z.db):
                    if z.db >= 5:
                        passers[off] = [z.id] + [x for x in passers.get(off, []) if x != z.id]
                    if z.id in qlast and qlast[z.id] != s:
                        qn[z.id] *= QB_OFF; qd[z.id] *= QB_OFF
                    qn[z.id] = qn.get(z.id, 0.0) * QB_DECAY + (z.epa - z.db * exp); qd[z.id] = qd.get(z.id, 0.0) * QB_DECAY + z.db; qlast[z.id] = s
                if b.db >= 5:
                    R["ps"].update(off, de, b.epa_db / b.db)
                if b.ru >= 5:
                    R["rs"].update(off, de, b.epa_ru / b.ru)
        for tm, qi, rr in ((h, qh, rh), (a, qa, ra)):
            if qi is not None:
                tq[tm] = rr if tm not in tq else tq[tm] + TQ_A * (rr - tq[tm]); lastqb[tm] = qi
            lastday[tm] = day; lastwd[tm] = r.weekday
        if not pd.isna(r.spread_line):
            e = float(r.spread_line) - (MR[h] - MR[a] + (0 if neu else H)); MR[h] += K_MM * e / 2; MR[a] -= K_MM * e / 2
            if not neu:
                H += K_H * e
    build.snap = snap
    return pd.DataFrame(rows), el, pp


def ridge(X, y, a):
    return np.linalg.solve(X.T @ X + a * np.eye(X.shape[1]), X.T @ y)


def write_state(path, d):
    """The file nfl_v2.py reads: the ratings as the live season starts, that season's fitted weights, and the walk-forward
    number for every earlier game (so the page's track record is the model's own, made before each game)."""
    import json, gzip
    sc, b = fit_predict.fits[SNAP]; st = dict(build.snap)
    st.update(feats=FEATS, scale=[float(x) for x in sc], beta=[float(x) for x in b],
              const=dict(K_FAST=K_FAST, K_SLOW=K_SLOW, REV_EPA=REV_EPA, K_MU=K_MU, QB_PRIOR_N=QB_PRIOR_N, QB_PRIOR=QB_PRIOR, QB_DECAY=QB_DECAY, QB_OFF=QB_OFF,
                         TQ_A=TQ_A, K_MM=K_MM, REV_MM=REV_MM, K_H=K_H),
              hist={r.gid: round(float(r.pm_v2i), 3) for r in d[(d.season >= FIRST_TEST) & (d.season < SNAP) & d.pm_v2i.notna()].itertuples()},
              hist_open={r.gid: round(float(r.pm_v2o), 3) for r in d[(d.season >= FIRST_TEST) & (d.season < SNAP) & d.pm_v2o.notna()].itertuples()},
              ver="2.1", wk1_usual=True,
              made="nfl_gbench.py, project files 67, 70 and 74; v2.1: fitted on the early quarterback (last game's starter unless Out or "
                   "Doubtful), week 1 at each club's usual level; hist_open is the same model with no injury report")
    with gzip.open(path, "wt") as f:
        json.dump(st, f)
    print("state written:", path, "| games with a frozen number:", len(st["hist"]))


def fit_predict(d):
    """Season walk-forward. Scale and penalty are chosen inside the training window (the last three training seasons
    as the inner check), then the model is refitted on every training season and the test season is priced once.
    Two fits a season: on the kickoff starters (pm_v2, the ceiling) and, v2.1, on the early quarterback (pm_v2i, the live
    number, and pm_v2o, the move card's number)."""
    d = d.copy(); d["pm_v2"] = np.nan; d["pm_v2o"] = np.nan; d["pm_v2i"] = np.nan; log = []

    def fit(tr, S):
        sc = tr[FEATS].std().replace(0, 1.0).to_numpy()
        inner_tr = tr[tr.season < S - 3]; inner_va = tr[tr.season >= S - 3]; best = None
        for a in ALPHAS:
            b = ridge(inner_tr[FEATS].to_numpy() / sc, inner_tr.res.to_numpy(), a)
            m = float(np.mean(np.abs(inner_va.res.to_numpy() - (inner_va[FEATS].to_numpy() / sc) @ b)))
            if best is None or m < best[0]:
                best = (m, a)
        return sc, ridge(tr[FEATS].to_numpy() / sc, tr.res.to_numpy(), best[1]), best[1]

    for S in sorted(x for x in d.season.unique() if x >= FIRST_TEST):
        tr = d[(d.season >= FIRST_TRAIN) & (d.season < S) & d.res.notna()]
        assert tr.season.max() < S
        sc, b, a_k = fit(tr, S)                                     # kickoff starters
        te = d.season == S
        d.loc[te, "pm_v2"] = (d.loc[te, FEATS].to_numpy() / sc) @ b
        tre = tr.copy(); tre["qb"] = tre["qb_inj"]; tre["qgap"] = tre["qgap_inj"]
        sce, be, a_e = fit(tre, S)                                  # v2.1: the early quarterback, as served
        Xo = d.loc[te, FEATS].copy(); Xo["qb"] = d.loc[te, "qb_open"]; Xo["qgap"] = d.loc[te, "qgap_open"]
        d.loc[te, "pm_v2o"] = (Xo.to_numpy() / sce) @ be
        Xi = d.loc[te, FEATS].copy(); Xi["qb"] = d.loc[te, "qb_inj"]; Xi["qgap"] = d.loc[te, "qgap_inj"]
        d.loc[te, "pm_v2i"] = (Xi.to_numpy() / sce) @ be
        fit_predict.fits[int(S)] = (sce, be)
        log.append((int(S), len(tr), int(tr.season.min()), int(tr.season.max()), a_e, dict(zip(FEATS, np.round(be / sce, 3)))))
    return d, log


fit_predict.fits = {}

if __name__ == "__main__":
    g, t, q = load()
    d, el, pp = build(g, t, q)
    d = d[d.season >= 2006].reset_index(drop=True)
    d, log = fit_predict(d)
    n = pd.read_csv(D + "nfelo_games.csv"); k = n.game_id.str.split("_", expand=True)
    n["key"] = k[0] + "_" + k[1] + "_" + k[2].replace(NORM) + "_" + k[3].replace(NORM)
    d["key"] = d.season.astype(str) + "_" + d.week.map(lambda w: "%02d" % w) + "_" + d.away + "_" + d.home
    n = n.drop_duplicates("key").set_index("key")
    d["op"] = -d.key.map(n.home_line_open); d["cl_nf"] = -d.key.map(n.home_line_close); d["top"] = d.key.map(n.total_line_open)
    d.to_csv(OUT, index=False)
    for x in log:
        print("fold", x[0], "train", x[1], "games", x[2], "to", x[3], "penalty", x[4])
    print("last fold weights (points per unit):", log[-1][5])
    if len(sys.argv) > 5:
        write_state(sys.argv[5], d)
    print("rows", len(d), "with a number", int(d.pm_v2.notna().sum()), "with an opener", int(d.op.notna().sum()))
