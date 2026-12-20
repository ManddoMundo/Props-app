"""NFL game model v2, the live half (v4.29.0; v2.1 in v4.31.0; project files 21, 67, 70 and 74). games.py asks it for a margin
for each NFL game.

What it adds to the Elo and points ratings games.py already walks: pass and rush EPA per play for each offense and defense
(opponent adjusted, a fast and a slow speed), the quarterback (last game's starter, unless the injury report lists him Out or
Doubtful, then the club's most recent other passer), rest, division, home field, and market memory (club ratings walked from
earlier games' closing spreads; never this game's line). The weights were fitted on seasons before the live one.

It reads nfl_v2_state.json.gz (written by the lab bench nfl_gbench.py: every rating as the live season starts, that season's
weights, and the walk-forward number for every game from 2015 to the season before), then carries the ratings through the
live season from the play-by-play file the daily job already downloads. Each number is made before its game.

v2.1 (v4.31.0): the state file's weights are fitted on the early quarterback, the way the model is served here (v2 fitted
on the kickoff starter); in week 1 each club is read at its usual quarterback level, because last season's final starter
is often a backup; and margin_open() gives the same model with the previous game's starter and no injury report, for the
page's move card (the report is posted after the week's first line). The week 1 rule is switched on by the state file
("wk1_usual"), so this file still serves a v2 state file exactly as before.

games.py falls back to its own ratings if this file, the state or the play-by-play file cannot be read. Tracking only:
the Games tab's numbers and line-move read; nothing here is staked and no prop price or pick reads it.
A new season needs a new state file: run the bench with SNAP set to that season (RUNBOOK, "NFL game model v2").
"""
import os, json, gzip, math
import numpy as np, pandas as pd

NORM = {"OAK": "LV", "SD": "LAC", "STL": "LA"}
HERE = os.path.dirname(os.path.abspath(__file__))


class V2:
    def __init__(self, D, state=None):
        with gzip.open(state or os.path.join(HERE, "nfl_v2_state.json.gz"), "rt") as f:
            st = json.load(f)
        self.S = int(st["season"]); self.hist = st["hist"]; self.c = st["const"]; self.feats = st["feats"]
        self.ver = str(st.get("ver", "2.0")); self.wk1_usual = bool(st.get("wk1_usual")); self.hist_open = st.get("hist_open") or {}; self._open = {}
        self.sc = np.array(st["scale"], float); self.b = np.array(st["beta"], float)
        self.R = {n: dict(k=x["k"], O=dict(x["O"]), Df=dict(x["Df"]), mu=x["mu"], last=dict(x["last"])) for n, x in st["rates"].items()}
        self.qn, self.qd, self.qlast = dict(st["qn"]), dict(st["qd"]), dict(st["qlast"])
        self.tq, self.lastqb, self.passers = dict(st["tq"]), dict(st["lastqb"]), {k: list(v) for k, v in st["passers"].items()}
        self.MR, self.mlast, self.H = dict(st["MR"]), dict(st["mlast"]), float(st["H"])
        self.TG, self.QG, self.INJ, self._pre = {}, {}, set(), {}
        self.pbp_games = 0
        f = D + f"nfl_play_by_play_{self.S}.parquet"
        cols = ["game_id", "posteam", "defteam", "epa", "qb_dropback", "rush", "pass", "qb_kneel", "qb_spike", "two_point_attempt", "id"]
        p = pd.read_parquet(f, columns=cols)       # a missing file raises, and games.py then keeps its own ratings
        p = p[p.epa.notna() & p.posteam.notna() & (p.qb_kneel != 1) & (p.qb_spike != 1) & (p.two_point_attempt != 1)]
        p = p[(p["pass"] == 1) | (p.rush == 1)].copy()
        p["db"] = (p.qb_dropback == 1).astype(int); p["ru"] = 1 - p.db; p["epa_db"] = p.epa * p.db; p["epa_ru"] = p.epa * p.ru
        t = p.groupby(["game_id", "posteam"], as_index=False).agg(db=("db", "sum"), epa_db=("epa_db", "sum"), ru=("ru", "sum"), epa_ru=("epa_ru", "sum"))
        for r in t.itertuples():
            self.TG[(r.game_id, NORM.get(r.posteam, r.posteam))] = r
        q = p[(p.db == 1) & p.id.notna()].groupby(["game_id", "posteam", "id"], as_index=False).agg(db=("db", "sum"), epa=("epa", "sum"))
        for r in q.itertuples():
            self.QG.setdefault((r.game_id, NORM.get(r.posteam, r.posteam)), []).append(r)
        self.pbp_games = t.game_id.nunique()
        try:
            i = pd.read_parquet(D + f"nfl_injuries_{self.S}.parquet", columns=["season", "week", "gsis_id", "report_status"])
            i = i[i.report_status.isin(["Out", "Doubtful"]) & i.gsis_id.notna()]
            self.INJ = set(zip(i.season.astype(int), i.week.astype(int), i.gsis_id))
        except Exception as e:      # without the report the quarterback is last game's starter
            print("NFL v2: injury report not read, last game's starters are used:", str(e)[:80])

    # ---- quarterbacks ----
    def _none(self, i):
        return i is None or (isinstance(i, float) and math.isnan(i))

    def _qrate(self, i, s):
        c = self.c
        if self._none(i):
            return c["QB_PRIOR"]
        if i in self.qlast and self.qlast[i] != s:
            self.qn[i] *= c["QB_OFF"]; self.qd[i] *= c["QB_OFF"]; self.qlast[i] = s
        return (self.qn.get(i, 0.0) + c["QB_PRIOR"] * c["QB_PRIOR_N"]) / (self.qd.get(i, 0.0) + c["QB_PRIOR_N"])

    def _qpeek(self, i, s):
        c = self.c
        if self._none(i):
            return c["QB_PRIOR"]
        k = c["QB_OFF"] if (i in self.qlast and self.qlast[i] != s) else 1.0
        return (self.qn.get(i, 0.0) * k + c["QB_PRIOR"] * c["QB_PRIOR_N"]) / (self.qd.get(i, 0.0) * k + c["QB_PRIOR_N"])

    def _early(self, tm, s, wk):
        g0 = self.lastqb.get(tm)
        if g0 is not None and (s, wk, g0) in self.INJ:
            return next((x for x in self.passers.get(tm, []) if x != g0 and (s, wk, x) not in self.INJ), None)
        return g0

    # ---- one game ----
    def margin(self, r, elo, pts):
        """The model's home margin for this game, made from what was known before it. None when it has no number (games
        before the frozen history), so games.py keeps its own."""
        s = int(r.season)
        if s < self.S:
            return self.hist.get(r.game_id)
        if s > self.S:
            return None      # the state file is for one season; a later one needs a new file
        c = self.c; h, a = NORM.get(r.home_team, r.home_team), NORM.get(r.away_team, r.away_team); neu = r.location == "Neutral"
        for x in self.R.values():
            for tm in (h, a):
                x["O"].setdefault(tm, 0.0); x["Df"].setdefault(tm, 0.0)
                if x["last"].get(tm) not in (None, s):
                    x["O"][tm] *= 1 - c["REV_EPA"]; x["Df"][tm] *= 1 - c["REV_EPA"]
                x["last"][tm] = s
        for tm in (h, a):
            self.MR.setdefault(tm, 0.0)
            if self.mlast.get(tm) not in (None, s):
                self.MR[tm] *= 1 - c["REV_MM"]
            self.mlast[tm] = s
        qh = None if pd.isna(r.home_qb_id) else r.home_qb_id; qa = None if pd.isna(r.away_qb_id) else r.away_qb_id
        rh, ra = self._qrate(qh, s), self._qrate(qa, s)
        rh0, ra0 = self._qrate(self.lastqb.get(h), s), self._qrate(self.lastqb.get(a), s)
        th, ta = self.tq.get(h, rh0), self.tq.get(a, ra0)
        eh, ea = self._early(h, s, int(r.week)), self._early(a, s, int(r.week)); rh1, ra1 = self._qpeek(eh, s), self._qpeek(ea, s)
        rho, rao = rh0, ra0                                    # for the move card: previous starter, no injury report
        if self.wk1_usual and int(r.week) == 1:                # v2.1: week 1 at each club's usual quarterback level
            rh1, ra1, rho, rao = th, ta, th, ta
        edge = lambda x: (x["O"][h] + x["Df"][a]) - (x["O"][a] + x["Df"][h])
        rest = 0.0 if pd.isna(r.home_rest) or pd.isna(r.away_rest) else float(np.clip(r.home_rest - r.away_rest, -7, 7))
        f = dict(elo=elo, pts=pts, pf=edge(self.R["pf"]), ps=edge(self.R["ps"]), rf=edge(self.R["rf"]), rs=edge(self.R["rs"]),
                 qb=rh1 - ra1, qgap=(rh1 - th) - (ra1 - ta), rest=rest, div=float(r.div_game) * (0 if neu else 1), hm=0.0 if neu else 1.0,
                 mm=self.MR[h] - self.MR[a] + (0 if neu else self.H))
        self._pre[r.game_id] = (h, a, neu, qh, qa, rh, ra, eh, ea)
        fo = dict(f, qb=rho - rao, qgap=(rho - th) - (rao - ta))
        self._open[r.game_id] = float((np.array([fo[k] for k in self.feats], float) / self.sc) @ self.b)
        return float((np.array([f[k] for k in self.feats], float) / self.sc) @ self.b)

    def margin_open(self, r):
        """The same model with the previous game's starter and no injury report: what it would have said when the week's
        first line went up. For the move card only. None where there is no such number (a v2 state file, or a game
        margin() has not priced)."""
        s = int(r.season)
        if s < self.S:
            return self.hist_open.get(r.game_id)
        return self._open.get(r.game_id) if s == self.S else None

    def qbs(self, gid):
        """(home, away) player ids of the quarterbacks the number was made with, for the log."""
        p = self._pre.get(gid); return (p[7], p[8]) if p else (None, None)

    def update(self, r):
        """After a game: carry every rating forward. Called only for games with a result, in the order games.py walks them."""
        p = self._pre.pop(r.game_id, None)
        if p is None or int(r.season) != self.S:
            return
        h, a, neu, qh, qa, rh, ra, _, _ = p; c = self.c; s = self.S

        def up(x, off, de, v, k):
            e = v - (x["mu"] + x["O"][off] + x["Df"][de]); x["O"][off] += k * e; x["Df"][de] += k * e; x["mu"] += c["K_MU"] * e
        for off, de in ((h, a), (a, h)):
            b = self.TG.get((r.game_id, off))
            if b is not None:
                if b.db >= 5:
                    up(self.R["pf"], off, de, b.epa_db / b.db, c["K_FAST"])
                if b.ru >= 5:
                    up(self.R["rf"], off, de, b.epa_ru / b.ru, c["K_FAST"])
                exp = self.R["ps"]["mu"] + self.R["ps"]["Df"][de]
                for z in sorted(self.QG.get((r.game_id, off), []), key=lambda z: z.db):
                    if z.db >= 5:
                        self.passers[off] = [z.id] + [x for x in self.passers.get(off, []) if x != z.id]
                    if z.id in self.qlast and self.qlast[z.id] != s:
                        self.qn[z.id] *= c["QB_OFF"]; self.qd[z.id] *= c["QB_OFF"]
                    self.qn[z.id] = self.qn.get(z.id, 0.0) * c["QB_DECAY"] + (z.epa - z.db * exp)
                    self.qd[z.id] = self.qd.get(z.id, 0.0) * c["QB_DECAY"] + z.db; self.qlast[z.id] = s
                if b.db >= 5:
                    up(self.R["ps"], off, de, b.epa_db / b.db, c["K_SLOW"])
                if b.ru >= 5:
                    up(self.R["rs"], off, de, b.epa_ru / b.ru, c["K_SLOW"])
        for tm, qi, rr in ((h, qh, rh), (a, qa, ra)):
            if qi is not None:
                self.tq[tm] = rr if tm not in self.tq else self.tq[tm] + c["TQ_A"] * (rr - self.tq[tm]); self.lastqb[tm] = qi
        if not pd.isna(r.spread_line):
            e = float(r.spread_line) - (self.MR[h] - self.MR[a] + (0 if neu else self.H)); self.MR[h] += c["K_MM"] * e / 2; self.MR[a] -= c["K_MM"] * e / 2
            if not neu:
                self.H += c["K_H"] * e
