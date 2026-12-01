"""v4.8.0 NBA tracking stats in the assists rate (nba.py uses this; model change).

What it reads: data/tracking/<season>/<date>.json.gz, one file a game day, NBA.com's own tracking tables (passing, touches,
rebounding). NBA.com does not answer GitHub's servers, so a scheduled task on Armanddo's computer saves a new day each
morning (fairline_tracking_daily.py, see data/tracking/README.md); site_job.sh copies the folder to /home/claude/props/data/tracking.

What it does: two numbers a player, each a decayed average over his earlier games only (half-life 6 games):
  apc  assists per potential assist       a passer whose teammates have been making an unusual share of his passes gives some back
  tpm  touches per minute                 how much of the offense runs through him
nba.py fits one weight for each on the training games (how far the number sits from the league, against what the model
missed) and turns them into a factor on the player's assists rate, held between 0.88 and 1.12.
The factor goes into the rate itself, so the page's engine and the Python model use the same number and check.js is untouched.

Rebounds per rebound chance (rpc) is still computed but not used. Tested on the same games and lines (lab/trk_judge.py):
assists got better on the average miss and on the odds in both test seasons; the rebounds factor cut the miss by 0.1% and
made the odds slightly worse, so it stays out. To try it again add "reb": ["rpc"] to FEATS.

No files, or a player with fewer than 5 tracked games: the factor is 1 and the model is exactly what it was in 4.7.1.
Lab test behind it: claude/22_ADVANCED_STATS_TEST.md in the Fair Line project (props_nba_track.py)."""
import glob, gzip, json, math, os
from collections import defaultdict
import numpy as np
from common import norm

DIR = "/home/claude/props/data/tracking"
HL = 6.0
DK = 0.5 ** (1 / HL)
MIN_G = 5            # tracked games before a player's numbers count
CAP = 0.12           # the factor stays inside 1 - CAP .. 1 + CAP
ALPHA = 1000.0       # ridge penalty on the weights
FEATS = {"ast": ["apc", "tpm"]}      # rebounds (rpc) was tested and left out: it cut the average miss a hair but made the over/under odds slightly worse
NAN = float("nan")


class Trk:
    def __init__(self, rows, days):
        self.rows = rows                                  # (player name, day) -> [min, ast, potential ast, touches, reb, reb chances]
        self.days = days
        self.first, self.last = (min(days), max(days)) if days else (None, None)
        self.st = defaultdict(lambda: [0.0] * 7)          # per player: weight, then decayed sums of the six
        self.n = defaultdict(int)

    def feat(self, pid):
        """The three numbers from this player's earlier games. NaN until he has MIN_G tracked games."""
        if self.n.get(pid, 0) < MIN_G:
            return dict(tk_apc=NAN, tk_tpm=NAN, tk_rpc=NAN)
        w, mn, ast, past, tch, reb, rch = self.st[pid]
        mn, ast, past, tch, reb, rch = (v / w for v in (mn, ast, past, tch, reb, rch))
        return dict(tk_apc=(ast + 2 * 0.5) / (past + 2), tk_tpm=tch / (mn + 2), tk_rpc=(reb + 3 * 0.58) / (rch + 3))

    def update(self, pid, name, day):
        """Add one finished game. Called after that game's projections were taken."""
        r = self.rows.get((norm(name), day))
        if r is None:
            return
        s = self.st[pid]
        for i in range(7):
            s[i] *= DK
        s[0] += 1.0
        for i, v in enumerate(r):
            s[i + 1] += v
        self.n[pid] += 1


def load(d=DIR):
    """Every day file on disk, or None when there are none (the model then runs as it did before 4.8.0)."""
    files = sorted(glob.glob(os.path.join(d, "*", "*.json.gz")))
    if not files:
        return None
    rows, days = {}, []
    for f in files:
        try:
            doc = json.loads(gzip.open(f, "rb").read().decode("utf-8")); T = doc["tables"]; day = doc["date"]
            tab = {}
            for name, cols in (("Passing", ["MIN", "AST", "POTENTIAL_AST"]), ("Possessions", ["TOUCHES"]), ("Rebounding", ["REB", "REB_CHANCES"])):
                h = T[name]["headers"]; ix = [h.index(c) for c in cols]; ni = h.index("PLAYER_NAME")
                tab[name] = {norm(r[ni]): [float(r[i] or 0) for i in ix] for r in T[name]["rows"]}
        except Exception as e:      # one unreadable day is skipped, not fatal
            print("tracking: skipped", os.path.basename(f), type(e).__name__)
            continue
        for nm, (mn, ast, past) in tab["Passing"].items():
            tch = tab["Possessions"].get(nm, [0.0])[0]; reb, rch = tab["Rebounding"].get(nm, [0.0, 0.0])
            if mn > 0:
                rows[(nm, day)] = [mn, ast, past, tch, reb, rch]
        days.append(day)
    return Trk(rows, days) if days else None


def fit(dd, min_col="mn", floor=15):
    """One weight per number, per market, from games the model has already projected: how far the number sits from the
    league (in standard deviations, capped at 3) times the projection, against what the projection missed. dd needs
    mu_ast, mu_reb, ast, reb and the tk_ columns."""
    W = {}
    d = dd[dd[min_col] >= floor]
    for k, feats in FEATS.items():
        cols = ["tk_" + f for f in feats]
        mu = d[cols].mean(); sd = d[cols].std().replace(0, 1.0)
        z = ((d[cols] - mu) / sd).fillna(0.0).clip(-3, 3).values
        X = z * d[["mu_" + k]].values; y = (d[k] - d["mu_" + k]).values
        w = np.linalg.solve(X.T @ X + ALPHA * np.eye(len(cols)), X.T @ y)
        W[k] = dict(feats=feats, mu=[float(v) for v in mu], sd=[float(v) for v in sd], w=[float(v) for v in w], n=int(d[cols[0]].notna().sum()))
    return W


def factor(vals, wk):
    """The factor for one player and one market from his tk_ numbers (a dict). 1 when a number is missing."""
    s = 0.0
    for f, mu, sd, w in zip(wk["feats"], wk["mu"], wk["sd"], wk["w"]):
        v = vals.get("tk_" + f)
        if v is None or not isinstance(v, (int, float)) or math.isnan(v):
            continue
        s += w * max(-3.0, min(3.0, (v - mu) / sd))
    return max(1 - CAP, min(1 + CAP, 1 + s))


def apply(pr, W):
    """Adds f_ast and f_reb to a table of projected player-games (the backtest path)."""
    out = pr.copy()
    for k, wk in W.items():
        s = np.zeros(len(out))
        for f, mu, sd, w in zip(wk["feats"], wk["mu"], wk["sd"], wk["w"]):
            s += w * ((out["tk_" + f] - mu) / sd).fillna(0.0).clip(-3, 3).values
        out["f_" + k] = np.clip(1 + s, 1 - CAP, 1 + CAP)
    return out


def adjust(pf, vals, W):
    """Tonight's slate: the factor goes into the player's own rates, which is what the page reads."""
    fa = factor(vals, W["ast"]) if "ast" in W else 1.0
    fr = factor(vals, W["reb"]) if "reb" in W else 1.0
    return dict(pf, r_ast=pf["r_ast"] * fa, r_reb=pf["r_reb"] * fr), fa, fr
