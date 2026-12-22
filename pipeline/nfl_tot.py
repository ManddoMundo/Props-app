"""NFL total model (v4.35.0, project files 80 to 82). games.py asks it for a projected total for each NFL game.

Inputs, all from before the game: opponent-adjusted pass and rush EPA per play for both clubs, plays a game, memory of earlier
games' closing totals (never this game's line), the points model's own total, and the building (dome, retractable, outdoors).
The roof is read from the stadium, not from whether a retractable roof is open that day: that is not known beforehand.
No wind, no injury report, no quarterback input. Ridge, fitted on earlier seasons only.

It reads nfl_tot_state.json.gz: every rating as the live season starts, that season's weights and the walk-forward number for
every game from 2015 to the season before. The live season's play-by-play is the file the daily job already downloads.
games.py keeps the points model's total if anything here cannot be read. A more accurate number, not a bet: it does not beat
the closing total.

Lab half (writes the state file; needs nfl_gbench_prep.py's team_game.csv, games.csv and this folder's games.py):
    python3 nfl_tot.py fit <data dir> <state file> [scramble results from this season on, leak check]
A new season needs a new state file: set SNAP and run the lab half (RUNBOOK, "NFL total model").
"""
import gzip, json, os, sys
import numpy as np, pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__)) + "/"
NORM = {"OAK": "LV", "SD": "LAC", "STL": "LA", "LAR": "LA"}
KE, KP, KM, KL, REV, KMU = .08, .10, .12, .04, .35, .005      # speeds set before anything was scored, not tuned
FEATS = ["ep", "er", "pace", "mem", "pt", "dome", "ret"]
ALPHA, FIRST_FIT, FIRST_TEST, SNAP = 50.0, 2008, 2015, 2026
nz = lambda t: NORM.get(t, t)


class Walk:
    """The ratings. feats() before a game, update() after it. The lab half and the live half both use this class."""
    def __init__(self, st=None):
        st = st or {}
        self.O = {k: dict((st.get("O") or {}).get(k, {})) for k in "pry"}; self.D = {k: dict((st.get("D") or {}).get(k, {})) for k in "pry"}
        self.mu = dict(st.get("mu") or dict(p=0., r=0., y=64.)); self.M = dict(st.get("M") or {}); self.L = float(st.get("L", 42.)); self.last = dict(st.get("last") or {})
        self.dome = set(st.get("dome") or ()); self.ret = set(st.get("ret") or ())

    def dump(self):
        return dict(O={k: dict(v) for k, v in self.O.items()}, D={k: dict(v) for k, v in self.D.items()}, mu=dict(self.mu), M=dict(self.M), L=self.L, last=dict(self.last),
                    dome=sorted(self.dome), ret=sorted(self.ret))

    def feats(self, r, pt):
        h, a, s = nz(r.home_team), nz(r.away_team), int(r.season)
        for c in (h, a):
            for k in "pry":
                self.O[k].setdefault(c, 0.); self.D[k].setdefault(c, 0.)
            self.M.setdefault(c, 0.)
            if self.last.get(c, s) != s:
                for k in "pry":
                    self.O[k][c] *= 1 - REV; self.D[k][c] *= 1 - REV
                self.M[c] *= 1 - REV
            self.last[c] = s
        q = {k: self.O[k][h] + self.O[k][a] + self.D[k][h] + self.D[k][a] for k in "pry"}
        return dict(ep=q["p"], er=q["r"], pace=q["y"], mem=self.L + self.M[h] + self.M[a], pt=float(pt), dome=float(r.stadium_id in self.dome), ret=float(r.stadium_id in self.ret))

    def update(self, r, box):
        """box: {club: (dropbacks, EPA on them, rushes, EPA on them)} for this game; a club with no box is skipped."""
        h, a = nz(r.home_team), nz(r.away_team)
        for o, d in ((h, a), (a, h)):
            x = box.get(o)
            if x is None:
                continue
            for k, v, kk in (("p", x[1] / max(x[0], 1), KE), ("r", x[3] / max(x[2], 1), KE), ("y", x[0] + x[2], KP)):
                e = v - (self.mu[k] + self.O[k][o] + self.D[k][d]); self.O[k][o] += kk * e; self.D[k][d] += kk * e; self.mu[k] += KMU * e
        if not pd.isna(r.total_line):
            e = float(r.total_line) - (self.L + self.M[h] + self.M[a]); self.M[h] += KM * e; self.M[a] += KM * e; self.L += KL * e


def value(w, f):
    return float(w["a"] + sum(b * (f[k] - m) / s for k, b, m, s in zip(FEATS, w["b"], w["m"], w["s"])))


def boxes(p):
    """{game: {club: (dropbacks, EPA, rushes, EPA)}} from a play-by-play table, counted the way nfl_gbench_prep.py does."""
    p = p[p.epa.notna() & p.posteam.notna() & (p.qb_kneel != 1) & (p.qb_spike != 1) & (p.two_point_attempt != 1)]
    p = p[(p["pass"] == 1) | (p.rush == 1)].copy(); p["db"] = (p.qb_dropback == 1).astype(int); p["ru"] = 1 - p.db; p["ed"] = p.epa * p.db; p["er"] = p.epa * p.ru
    out = {}
    for (g, t), x in p.groupby(["game_id", "posteam"])[["db", "ed", "ru", "er"]].sum().iterrows():
        out.setdefault(g, {})[nz(t)] = (float(x.db), float(x.ed), float(x.ru), float(x.er))
    return out


class Tot:
    """The live half: total(row, points total) before a game, update(row) after it."""
    def __init__(self, D, state=None):
        with gzip.open(state or HERE + "nfl_tot_state.json.gz", "rt") as f:
            st = json.load(f)
        self.S, self.hist, self.w, self.W = int(st["season"]), st["hist"], st["w"], Walk(st["walk"])
        self.box = boxes(pd.read_parquet(D + f"nfl_play_by_play_{self.S}.parquet", columns=["game_id", "posteam", "epa", "qb_dropback", "rush", "pass", "qb_kneel", "qb_spike", "two_point_attempt"]))

    def total(self, r, pt):
        s = int(r.season)
        if s != self.S:
            return self.hist.get(r.game_id)      # an earlier season: the number made before that game; a later one: none
        return value(self.w, self.W.feats(r, pt))

    def update(self, r):
        if int(r.season) == self.S:
            self.W.update(r, self.box.get(r.game_id, {}))


def fit(D, out, scr=None):
    import games as G
    g = pd.read_csv(D + "games.csv", low_memory=False); g = g[g.season >= 2005].sort_values(["season", "week", "gameday", "gametime"]).reset_index(drop=True)
    t = pd.read_csv(D + "team_game.csv")
    if scr:      # leak check: shuffle every result, line and box from this season on; nothing earlier may move
        rng = np.random.default_rng(7); ix = g.index[(g.season >= scr) & g.result.notna()].to_numpy(); p = rng.permutation(ix)
        for c in ("home_score", "away_score", "result", "total", "total_line"): g.loc[ix, c] = g.loc[p, c].to_numpy()
        i2 = t.index[t.season >= scr].to_numpy(); t.loc[i2, ["db", "epa_db", "ru", "epa_ru"]] = t.loc[rng.permutation(i2), ["db", "epa_db", "ru", "epa_ru"]].to_numpy()
    B = {}
    for r in t.itertuples(): B.setdefault(r.game_id, {})[nz(r.posteam)] = (r.db, r.epa_db, r.ru, r.epa_ru)
    P, W, rows, snap = G.Pts(G.PTS["NFL"]), Walk(), [], None
    W.ret = set(g[g.roof.isin(["open", "closed"])].stadium_id); W.dome = set(g[g.roof == "dome"].stadium_id) - W.ret      # what kind of building it is, a fact of the stadium
    for r in g.itertuples():
        if r.season == SNAP and snap is None: snap = W.dump()
        P.pre(r.home_team, r.season); P.pre(r.away_team, r.season); neu = r.location == "Neutral"; ph, pa = P.proj(r.home_team, r.away_team, neu)
        rows.append(dict(W.feats(r, ph + pa), gid=r.game_id, season=int(r.season), week=int(r.week), tot=r.total, tl=r.total_line))
        if pd.isna(r.result): continue
        P.update(r.home_team, r.away_team, r.home_score, r.away_score, neu); W.update(r, B.get(r.game_id, {}))
    f = pd.DataFrame(rows); f["t3"] = np.nan; ws = {}
    for S in range(FIRST_TEST, SNAP + 1):
        tr = f[(f.season >= FIRST_FIT) & (f.season < S) & f.tot.notna()]; assert tr.season.max() < S
        m, s = tr[FEATS].mean(), tr[FEATS].std(); X = ((tr[FEATS] - m) / s).to_numpy(); y = (tr.tot - tr.tot.mean()).to_numpy()
        ws[S] = dict(a=float(tr.tot.mean()), b=[float(x) for x in np.linalg.solve(X.T @ X + ALPHA * np.eye(len(FEATS)), X.T @ y)], m=[float(x) for x in m], s=[float(x) for x in s])
        for i in f.index[f.season == S]: f.loc[i, "t3"] = value(ws[S], f.loc[i])
    if out:
        with gzip.open(out, "wt") as z:
            json.dump(dict(season=SNAP, w=ws[SNAP], walk=snap, hist={r.gid: round(r.t3, 3) for r in f[(f.season >= FIRST_TEST) & (f.season < SNAP)].itertuples()}, ver="1.0",
                           made="nfl_tot.py fit, project files 80 to 82"), z)
    return f


def gate(f):
    """The release rule: lower miss than the points model in 8 of 11 seasons, t of 2.0 by game week, the live season not worse."""
    d = f[f.tot.notna() & f.t3.notna()].copy(); d["g"] = (d.pt - d.tot).abs() - (d.t3 - d.tot).abs(); a = d[d.season < SNAP]; n = d[d.season == SNAP]
    x = a.groupby(["season", "week"]).g.agg(["sum", "size"]); m = a.g.mean(); se = np.sqrt(((x["sum"] - m * x["size"]) ** 2).sum() * len(x) / (len(x) - 1)) / len(a); w = int((a.groupby("season").g.mean() > 0).sum())
    print(f"{len(a)} games: points model {(a.pt - a.tot).abs().mean():.3f}, this {(a.t3 - a.tot).abs().mean():.3f}, close {(a.tl - a.tot).abs().mean():.3f} | gain {m:+.3f}, t {m / se:.2f}, better in {w} of {a.season.nunique()} seasons")
    print(f"{SNAP}, {len(n)} games: points model {(n.pt - n.tot).abs().mean():.3f}, this {(n.t3 - n.tot).abs().mean():.3f}, close {(n.tl - n.tot).abs().mean():.3f} | bias {(n.t3 - n.tot).mean():+.2f}")
    print("GATE:", "PASS" if w >= 8 and m / se >= 2 and n.g.mean() >= 0 else "FAIL")


if __name__ == "__main__" and sys.argv[1:2] == ["fit"]:
    sys.path.insert(0, HERE); D = sys.argv[2].rstrip("/") + "/"; F = fit(D, sys.argv[3]); gate(F)
    if len(sys.argv) > 4:
        q = fit(D, None, int(sys.argv[4])); e = F.season < int(sys.argv[4]); print("leak check, games before", sys.argv[4], ":", int((e & F.t3.notna()).sum()), "largest change", float((F.t3 - q.t3)[e].abs().max()))
