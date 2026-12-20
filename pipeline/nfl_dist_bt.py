#!/usr/bin/env python3
"""Read-only distributional NFL player prop backtest & modeling lab for Fair Line.

Compares four distributional models head-to-head on a strictly causal walk-forward
pipeline (2023-2024 train -> 2025 validation -> 2026 holdout) across five core NFL
prop markets: rec_yds, rush_yds, pass_yds, rec, rush_att.

Models:
  1. Baseline NB      Current common.fit_dispersion() single-NB MLE on nfl.py projections.
  2. D1 Hurdle        Two-part Zero-Inflated Hurdle Gamma (yardage) / Hurdle Shifted-NB (counts).
  3. D2 MQ-GBDT       Multi-Quantile HistGradientBoostingRegressor with non-crossing CDF.
  4. D3 Line-NB       Line-calibrated NB (fit_line log-loss fit, matching nfl_curve_bt.py).

Usage:
  python3 nfl_dist_bt.py <nfl_public_dir> [<close_dir>]
"""
from __future__ import annotations

import glob
import json
import math
import os
import re
import sys
import unicodedata
from collections import defaultdict
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy import optimize, special, stats
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import GammaRegressor, LogisticRegression, PoissonRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# ---------------------------------------------------------------------------
# Constants & Market Configuration
# ---------------------------------------------------------------------------

MARKETS: Tuple[str, ...] = ("rec_yds", "rush_yds", "pass_yds", "rec", "rush_att")
YARDAGE_MARKETS = frozenset(("rec_yds", "rush_yds", "pass_yds"))
COUNT_MARKETS = frozenset(("rec", "rush_att"))

STATS: Dict[str, Tuple[str, str, float]] = {
    "pass_yds": ("passing_yards", "f_pass", 15.0),
    "pass_att": ("attempts", "f_pass", 15.0),
    "pass_cmp": ("completions", "f_pass", 15.0),
    "pass_td": ("passing_tds", "f_pass", 15.0),
    "rush_yds": ("rushing_yards", "f_rush", 4.0),
    "rush_att": ("carries", "f_rush", 4.0),
    "rec": ("receptions", "mu_tgt", 2.5),
    "rec_yds": ("receiving_yards", "mu_tgt", 2.5),
}

NUM_COLS: List[str] = [
    "completions", "attempts", "passing_yards", "passing_tds",
    "carries", "rushing_yards", "rushing_tds",
    "receptions", "targets", "receiving_yards", "receiving_tds",
]

PRI_T: Dict[str, float] = {"WR": 0.07, "TE": 0.05, "RB": 0.04, "QB": 0.0}
PRI_C: Dict[str, float] = {"WR": 0.01, "TE": 0.0, "RB": 0.15, "QB": 0.08}

HL_FAST = 3.0
HL_SLOW = 10.0
HL_TEAM = 6.0
HL_AIR = 5.0

DF = 0.5 ** (1.0 / HL_FAST)
DS = 0.5 ** (1.0 / HL_SLOW)
DT = 0.5 ** (1.0 / HL_TEAM)
DA = 0.5 ** (1.0 / HL_AIR)

ROLE_OFFSEASON_DECAY = 0.50
SKILL_OFFSEASON_DECAY = 0.80
TEAM_OFFSEASON_DECAY = 0.45

QUANTILES = np.array([0.10, 0.20, 0.30, 0.40, 0.50, 0.60, 0.70, 0.80, 0.90], dtype=float)
LINE_OFFSETS = np.array([-0.35, -0.20, -0.10, 0.0, 0.10, 0.20, 0.35], dtype=float)
SYNTH_EVAL_OFFSETS = np.array([-0.20, -0.10, 0.0, 0.10, 0.20], dtype=float)

TEAM_FEAT_COLS: List[str] = ["t_pa", "t_car", "o_pa", "o_car", "spread", "total"]

MKT_ALIASES: Dict[str, str] = {
    "player_reception_yds": "rec_yds",
    "rec_yds": "rec_yds",
    "receiving_yards": "rec_yds",
    "player_rush_yds": "rush_yds",
    "rush_yds": "rush_yds",
    "rushing_yards": "rush_yds",
    "player_pass_yds": "pass_yds",
    "pass_yds": "pass_yds",
    "passing_yards": "pass_yds",
    "player_receptions": "rec",
    "rec": "rec",
    "receptions": "rec",
    "player_rush_attempts": "rush_att",
    "rush_att": "rush_att",
    "carries": "rush_att",
}

POS_MAP: Dict[str, str] = {"HB": "RB", "FB": "RB"}
VALID_POS = frozenset(("QB", "RB", "WR", "TE"))
VALID_GAME_TYPES = frozenset(("REG", "WC", "DIV", "CON", "SB"))

UPG_FEATURES_BY_MKT: Dict[str, List[str]] = {
    "rec_yds": [
        "log_mu_base_rec_yds", "mu_base_rec_yds", "mu_upg_rec_yds", "log_mu_upg_rec_yds",
        "mu_tgt", "mu_tgt_upg", "ts", "ts_snap", "snap_pct_fast", "snap_pct_slow",
        "snap_trend", "off_snaps_ewma", "tgt_per_snap", "air_share", "adot", "wopr",
        "cr", "ypr", "ypt", "team_qb_epa", "team_qb_cpoe", "team_qb_scramble",
        "PA", "spread", "total", "ip", "home", "is_outdoor", "wind_eff", "wind_high",
        "temp_cold", "padj", "def_pos_rec_yd_mult", "def_pos_rec_vol_mult",
        "pos_is_wr", "pos_is_te", "pos_is_rb", "sample_conf",
        "ftn_pa_rate", "ftn_motion_rate", "ftn_opp_blitz_rate", "part_11_rate",
    ],
    "rec": [
        "log_mu_base_rec", "mu_base_rec", "mu_upg_rec", "log_mu_upg_rec",
        "mu_tgt", "mu_tgt_upg", "ts", "ts_snap", "snap_pct_fast", "snap_pct_slow",
        "snap_trend", "off_snaps_ewma", "tgt_per_snap", "air_share", "adot", "wopr",
        "cr", "ypt", "team_qb_epa", "team_qb_cpoe", "team_qb_scramble",
        "PA", "spread", "total", "ip", "home", "is_outdoor", "wind_eff", "wind_high",
        "padj", "def_pos_rec_vol_mult", "pos_is_wr", "pos_is_te", "pos_is_rb", "sample_conf",
        "ftn_pa_rate", "ftn_motion_rate", "part_11_rate",
    ],
    "rush_yds": [
        "log_mu_base_rush_yds", "mu_base_rush_yds", "mu_upg_rush_yds", "log_mu_upg_rush_yds",
        "f_rush", "mu_rush_att_upg", "cs", "cs_rb_adj", "rb_out_cs", "rb_room_ratio",
        "snap_pct_fast", "snap_pct_slow", "snap_trend", "off_snaps_ewma", "car_per_snap",
        "ypc", "qb_scramble_rate", "team_qb_epa",
        "CAR", "spread", "total", "ip", "home", "is_outdoor", "wind_eff", "temp_cold",
        "radj", "def_pos_rush_yd_mult", "def_pos_rush_vol_mult",
        "pos_is_rb", "pos_is_qb", "sample_conf",
        "ftn_opp_box_avg", "part_avg_box",
    ],
    "rush_att": [
        "log_mu_base_rush_att", "mu_base_rush_att", "mu_upg_rush_att", "log_mu_upg_rush_att",
        "f_rush", "mu_rush_att_upg", "cs", "cs_rb_adj", "rb_out_cs", "rb_room_ratio",
        "snap_pct_fast", "snap_pct_slow", "snap_trend", "off_snaps_ewma", "car_per_snap",
        "ypc", "qb_scramble_rate", "team_qb_epa",
        "CAR", "spread", "total", "ip", "home", "is_outdoor", "wind_eff",
        "radj", "def_pos_rush_vol_mult",
        "pos_is_rb", "pos_is_qb", "sample_conf",
        "ftn_opp_box_avg", "part_avg_box",
    ],
    "pass_yds": [
        "log_mu_base_pass_yds", "mu_base_pass_yds", "mu_upg_pass_yds", "log_mu_upg_pass_yds",
        "f_pass", "asn_clean", "snap_pct_fast", "snap_trend",
        "cp", "ypa", "qb_epa", "qb_cpoe", "qb_scramble_rate",
        "PA", "CAR", "spread", "total", "ip", "home", "is_outdoor", "wind_eff",
        "wind_high", "temp_cold", "padj", "def_pos_pass_yd_mult", "def_pos_pass_vol_mult",
        "sample_conf", "ftn_pa_rate", "ftn_opp_blitz_rate",
    ],
}


# ---------------------------------------------------------------------------
# Core Utility Functions (matching common.py & nfl_curve_bt.py)
# ---------------------------------------------------------------------------

def norm_name(s: Any) -> str:
    """Canonical ASCII lowercase player name key (matches common.norm)."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z ]", "", s.replace("-", " "))
    return " ".join(t for t in s.split() if t not in ("jr", "sr", "ii", "iii", "iv", "v"))


def american_to_decimal(odds: float) -> float:
    return 1.0 + odds / 100.0 if odds > 0 else 1.0 + 100.0 / (-odds)


def nb_k(mu: np.ndarray | float, a: float, b: float) -> np.ndarray:
    """Negative binomial dispersion parameter k = exp(a + b * log(mu))."""
    return np.clip(np.exp(a + b * np.log(np.maximum(np.asarray(mu, dtype=float), 1e-6))), 0.05, 400.0)


def fit_dispersion(mu: np.ndarray, y: np.ndarray) -> Tuple[float, float]:
    """Fit log k = a + b log mu by NB MLE (reproduces common.fit_dispersion)."""
    mu_arr = np.maximum(np.asarray(mu, dtype=float), 1e-4)
    y_arr = np.maximum(np.round(np.asarray(y, dtype=float)), 0).astype(int)

    def nll(p: np.ndarray) -> float:
        k = nb_k(mu_arr, float(p[0]), float(p[1]))
        pr = k / (k + mu_arr)
        val = -float(stats.nbinom.logpmf(y_arr, k, pr).sum())
        return val if math.isfinite(val) else 1e18

    best = None
    for a0 in (0.0, 1.0, 2.5):
        r = optimize.minimize(
            nll, [a0, 0.0], method="Nelder-Mead",
            options={"xatol": 1e-3, "fatol": 1e-3, "maxiter": 800},
        )
        if best is None or r.fun < best.fun:
            best = r
    return float(best.x[0]), float(best.x[1])


def nb_prob_over(mu: np.ndarray | float, line: np.ndarray | float, a: float, b: float) -> np.ndarray:
    """P(Y > line) under NB(k(mu, a, b), k/(k+mu))."""
    mu_arr = np.maximum(np.asarray(mu, dtype=float), 1e-4)
    line_arr = np.asarray(line, dtype=float)
    k = nb_k(mu_arr, a, b)
    pr = k / (k + mu_arr)
    # For line < 0, Y >= 0 implies P(Y > line) = 1.0
    p_le = np.where(line_arr < 0.0, 0.0, stats.nbinom.cdf(np.floor(line_arr), k, pr))
    return np.clip(1.0 - p_le, 0.0, 1.0)


def fit_line_nb(mu: np.ndarray, y: np.ndarray, start: Tuple[float, float]) -> Tuple[float, float]:
    """Fit NB (a, b) minimizing binary log-loss at realistic prop lines (nfl_curve_bt.py)."""
    mu_arr = np.maximum(np.asarray(mu, dtype=float), 1e-4)
    y_arr = np.asarray(y, dtype=float)

    def ll_lines(p: np.ndarray) -> float:
        tot = 0.0
        for o in LINE_OFFSETS:
            line = np.floor(mu_arr * (1.0 + o)) + 0.5
            q = np.clip(nb_prob_over(mu_arr, line, float(p[0]), float(p[1])), 1e-4, 1.0 - 1e-4)
            h = (y_arr > line).astype(float)
            tot += float(-np.mean(h * np.log(q) + (1.0 - h) * np.log(1.0 - q)))
        return tot / len(LINE_OFFSETS)

    best = None
    for s in (start, (0.5, 0.5), (1.5, 0.3)):
        r = optimize.minimize(
            ll_lines, list(s), method="Nelder-Mead",
            options={"xatol": 1e-3, "fatol": 1e-6, "maxiter": 600},
        )
        if best is None or r.fun < best.fun:
            best = r
    return float(best.x[0]), float(best.x[1])


def cluster_tstat(diffs: np.ndarray, clusters: np.ndarray) -> Tuple[float, float, float]:
    """Week-clustered (Liang-Zeger) mean, SE, and t-statistic of paired differences.

    Positive diff = candidate model is better (lower loss) than baseline.
    """
    d = np.asarray(diffs, dtype=float)
    c = np.asarray(clusters)
    n = len(d)
    if n == 0:
        return 0.0, 0.0, 0.0
    mean_d = float(np.mean(d))
    uniq = pd.unique(c)
    g = len(uniq)
    if g <= 1:
        se = float(np.std(d, ddof=1) / math.sqrt(n)) if n > 1 else 0.0
        tval = mean_d / se if se > 1e-12 else 0.0
        return mean_d, se, tval
    df_tmp = pd.DataFrame({"res": d - mean_d, "cl": c})
    sums = df_tmp.groupby("cl", sort=False)["res"].sum().values
    var_hat = (g / (g - 1.0)) * float(np.sum(sums ** 2)) / (n * n)
    se = math.sqrt(max(var_hat, 0.0))
    tval = mean_d / se if se > 1e-12 else 0.0
    return mean_d, se, float(tval)


def pinball_loss_matrix(y: np.ndarray, q_mat: np.ndarray, quantiles: np.ndarray = QUANTILES) -> float:
    """Average pinball loss across observations and quantile levels."""
    y_col = np.asarray(y, dtype=float)[:, None]
    err = y_col - np.asarray(q_mat, dtype=float)
    tau = np.asarray(quantiles, dtype=float)[None, :]
    loss = np.maximum(tau * err, (tau - 1.0) * err)
    return float(np.mean(loss))


def crps_from_quantiles(y: np.ndarray, q_mat: np.ndarray, quantiles: np.ndarray = QUANTILES) -> float:
    """Quantile-grid CRPS approximation: 2 * mean pinball loss across quantile levels."""
    return 2.0 * pinball_loss_matrix(y, q_mat, quantiles)


# ---------------------------------------------------------------------------
# Data Loading (flexible public directory & optional closing lines)
# ---------------------------------------------------------------------------

def _find_file(base_dir: str, candidates: Sequence[str]) -> Optional[str]:
    for name in candidates:
        p = os.path.join(base_dir, name)
        if os.path.isfile(p):
            return p
    return None


def _read_table(path: str) -> pd.DataFrame:
    if path.endswith(".parquet"):
        return pd.read_parquet(path)
    return pd.read_csv(path, low_memory=False)


def _norm_pos_series(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.upper().replace(POS_MAP)


def load_public_data(
    public_dir: str,
    seasons: Sequence[int] = (2023, 2024, 2025, 2026),
) -> Dict[str, Any]:
    """Load games, weekly stats, snaps (with HB->RB), players, injuries, optional FTN/participation."""
    games_path = _find_file(public_dir, ("games.csv", "nfl_games.csv", "games.parquet", "nfl_games.parquet"))
    if games_path is None:
        raise FileNotFoundError(f"Could not find games.csv or nfl_games.csv in {public_dir}")
    games = _read_table(games_path)
    games = games[games["season"].isin(seasons)].copy()
    if "game_type" in games.columns:
        games = games[games["game_type"].isin(VALID_GAME_TYPES)].copy()
    if "gameday" not in games.columns:
        games["gameday"] = games["season"].astype(str) + "-" + games["week"].astype(int).astype(str).str.zfill(2)

    # Optional nfelo opener lines (strictly pre-game opener when available)
    nfelo_path = _find_file(public_dir, ("nfelo_games.csv",))
    if nfelo_path is not None:
        try:
            nf = pd.read_csv(nfelo_path, low_memory=False)
            keep_cols = [c for c in ("game_id", "home_line_open", "total_line_open", "spread_line_open") if c in nf.columns]
            if "game_id" in keep_cols and len(keep_cols) > 1:
                games = games.merge(nf[keep_cols].drop_duplicates("game_id"), on="game_id", how="left")
        except Exception:
            pass

    # Players ID map (pfr_id -> gsis_id)
    players_path = _find_file(public_dir, ("players.parquet", "nfl_players.parquet", "players.csv", "nfl_players.csv"))
    pfr2gsis: Dict[str, str] = {}
    player_pos_map: Dict[str, str] = {}
    if players_path is not None:
        pl = _read_table(players_path)
        if {"gsis_id", "pfr_id"}.issubset(pl.columns):
            sub = pl[["gsis_id", "pfr_id"]].dropna()
            pfr2gsis = dict(zip(sub["pfr_id"].astype(str), sub["gsis_id"].astype(str)))
        if {"gsis_id", "position"}.issubset(pl.columns):
            subp = pl[["gsis_id", "position"]].dropna().drop_duplicates("gsis_id")
            player_pos_map = dict(zip(subp["gsis_id"].astype(str), _norm_pos_series(subp["position"])))

    # Weekly player stats
    pw_frames: List[pd.DataFrame] = []
    for y in seasons:
        p = _find_file(public_dir, (f"pw_{y}.csv", f"nfl_pw_{y}.csv", f"pw_{y}.parquet", f"nfl_pw_{y}.parquet"))
        if p is not None:
            pw_frames.append(_read_table(p))
    if not pw_frames:
        raise FileNotFoundError(f"No pw_<year>.csv or nfl_pw_<year>.csv found in {public_dir}")
    pw = pd.concat(pw_frames, ignore_index=True)

    # Harmonize team column names (nflverse uses recent_team or team)
    if "team" not in pw.columns and "recent_team" in pw.columns:
        pw["team"] = pw["recent_team"]
    if "player_display_name" not in pw.columns:
        pw["player_display_name"] = pw.get("player_name", pw["player_id"].astype(str))
    if "game_id" not in pw.columns:
        # Join game_id from games via (season, week, team)
        g_map = {}
        for r in games.itertuples():
            g_map[(int(r.season), int(r.week), str(r.home_team))] = r.game_id
            g_map[(int(r.season), int(r.week), str(r.away_team))] = r.game_id
        pw["game_id"] = [g_map.get((int(s), int(w), str(t))) for s, w, t in zip(pw["season"], pw["week"], pw["team"])]
        pw = pw[pw["game_id"].notna()].copy()
    if "opponent_team" not in pw.columns:
        opp_map = {}
        for r in games.itertuples():
            opp_map[(r.game_id, str(r.home_team))] = str(r.away_team)
            opp_map[(r.game_id, str(r.away_team))] = str(r.home_team)
        pw["opponent_team"] = [opp_map.get((gid, str(t)), "") for gid, t in zip(pw["game_id"], pw["team"])]

    pw["player_id"] = pw["player_id"].astype(str)
    pw["pos"] = _norm_pos_series(pw["position"])
    pw = pw[pw["pos"].isin(VALID_POS)].copy()

    for c in NUM_COLS:
        if c not in pw.columns:
            pw[c] = 0.0
        pw[c] = pd.to_numeric(pw[c], errors="coerce").fillna(0.0)

    # Optional rich weekly stat columns
    for opt_col in ("receiving_air_yards", "passing_epa", "passing_cpoe", "cpoe", "sacks", "sacks_suffered"):
        if opt_col in pw.columns:
            pw[opt_col] = pd.to_numeric(pw[opt_col], errors="coerce")
    if "receiving_air_yards" not in pw.columns:
        pw["receiving_air_yards"] = 0.0
    else:
        pw["receiving_air_yards"] = pw["receiving_air_yards"].fillna(0.0)
    if "passing_cpoe" not in pw.columns and "cpoe" in pw.columns:
        pw["passing_cpoe"] = pw["cpoe"]
    if "sacks" not in pw.columns:
        pw["sacks"] = pw["sacks_suffered"].fillna(0.0) if "sacks_suffered" in pw.columns else 0.0
    else:
        pw["sacks"] = pw["sacks"].fillna(0.0)
    pw["zf"] = 0

    # Snap counts (including HB -> RB!) + zero-stat game reconstruction
    sn_frames: List[pd.DataFrame] = []
    for y in seasons:
        p = _find_file(public_dir, (f"snaps_{y}.csv", f"nfl_snaps_{y}.csv", f"snaps_{y}.parquet", f"nfl_snaps_{y}.parquet"))
        if p is not None:
            sn_frames.append(_read_table(p))

    if sn_frames:
        sn = pd.concat(sn_frames, ignore_index=True)
        if "game_type" in sn.columns:
            sn = sn[sn["game_type"].isin(VALID_GAME_TYPES)].copy()
        sn["pos"] = _norm_pos_series(sn["position"])
        sn["offense_snaps"] = pd.to_numeric(sn["offense_snaps"], errors="coerce").fillna(0.0)
        sn["offense_pct"] = pd.to_numeric(sn["offense_pct"], errors="coerce").fillna(0.0)
        sn = sn[sn["offense_snaps"] > 0].copy()

        # Resolve player_id strictly without future leakage
        if "player_id" in sn.columns and sn["player_id"].notna().any():
            sn["player_id"] = sn["player_id"].astype(str)
        elif "pfr_player_id" in sn.columns and pfr2gsis:
            sn["player_id"] = sn["pfr_player_id"].astype(str).map(pfr2gsis)
        else:
            sn["player_id"] = np.nan

        # Fallback match by (team, norm_name) strictly using pw rows with season <= snap season
        pw["_kname"] = pw["player_display_name"].map(norm_name)
        if "player" in sn.columns:
            sn["_kname"] = sn["player"].map(norm_name)
            miss_mask = sn["player_id"].isna()
            if miss_mask.any():
                for y_sn in sorted(sn.loc[miss_mask, "season"].dropna().unique()):
                    pw_le = pw[pw["season"] <= y_sn].sort_values(["season", "week"])
                    nm_map_y = (
                        pw_le.drop_duplicates(["team", "_kname"], keep="first")
                        .set_index(["team", "_kname"])["player_id"]
                        .to_dict()
                    )
                    m_y = miss_mask & (sn["season"] == y_sn)
                    sn.loc[m_y, "player_id"] = [
                        nm_map_y.get((t, kn))
                        for t, kn in zip(sn.loc[m_y, "team"], sn.loc[m_y, "_kname"])
                    ]
            # For still-unmapped players with a pfr_player_id, create stable synthetic id
            still_miss = sn["player_id"].isna()
            if still_miss.any():
                if "pfr_player_id" in sn.columns:
                    sn.loc[still_miss, "player_id"] = "pfr_" + sn.loc[still_miss, "pfr_player_id"].astype(str)
                else:
                    sn.loc[still_miss, "player_id"] = "nm_" + sn.loc[still_miss, "_kname"].astype(str)

        # Fill pos from static players table only if missing/unusual, never from future pw
        bad_pos = ~sn["pos"].isin(VALID_POS)
        if bad_pos.any() and player_pos_map:
            sn.loc[bad_pos, "pos"] = sn.loc[bad_pos, "player_id"].map(player_pos_map).fillna(sn.loc[bad_pos, "pos"])
        sn = sn[sn["pos"].isin(VALID_POS)].copy()

        # Reconstruct zero-stat games (players who took offensive snaps with no box-score row)
        have = set(zip(pw["player_id"], pw["game_id"]))
        zero_rows: List[Dict[str, Any]] = []
        for r in sn.itertuples():
            pid = str(r.player_id)
            gid = r.game_id
            if (pid, gid) in have:
                continue
            have.add((pid, gid))
            nm = getattr(r, "player", pid)
            opp = getattr(r, "opponent", "")
            zero_rows.append(dict(
                player_id=pid,
                player_display_name=nm,
                position=r.pos,
                pos=r.pos,
                season=int(r.season),
                week=int(r.week),
                game_id=gid,
                team=r.team,
                opponent_team=opp,
                zf=1,
                receiving_air_yards=0.0,
                passing_epa=np.nan,
                passing_cpoe=np.nan,
                sacks=0.0,
                **{c: 0.0 for c in NUM_COLS},
            ))
        if zero_rows:
            pw = pd.concat([pw, pd.DataFrame(zero_rows)], ignore_index=True)

        sn_agg = (
            sn.groupby(["game_id", "player_id"], as_index=False)[["offense_snaps", "offense_pct"]]
            .max()
        )
        pw = pw.merge(sn_agg, on=["game_id", "player_id"], how="left")
        pw["offense_snaps"] = pw["offense_snaps"].fillna(0.0)
        pw["offense_pct"] = pw["offense_pct"].fillna(0.0)
    else:
        pw["offense_snaps"] = 0.0
        pw["offense_pct"] = 0.0

    if "_kname" in pw.columns:
        pw = pw.drop(columns=["_kname"])

    # Pre-game injury reports: inj_<y>.parquet
    inj_out_by_week: Dict[Tuple[int, int, str], set] = defaultdict(set)
    inj_out_names_by_week: Dict[Tuple[int, int, str], set] = defaultdict(set)
    for y in seasons:
        p = _find_file(public_dir, (f"inj_{y}.parquet", f"nfl_injuries_{y}.parquet", f"inj_{y}.csv", f"nfl_injuries_{y}.csv"))
        if p is None:
            continue
        inj = _read_table(p)
        status_col = "report_status" if "report_status" in inj.columns else ("status" if "status" in inj.columns else None)
        if status_col is None:
            continue
        id_col = "gsis_id" if "gsis_id" in inj.columns else ("player_id" if "player_id" in inj.columns else None)
        nm_col = "full_name" if "full_name" in inj.columns else ("player_name" if "player_name" in inj.columns else None)
        tm_col = "team" if "team" in inj.columns else ("club_code" if "club_code" in inj.columns else None)
        if tm_col is None or "week" not in inj.columns:
            continue
        st_low = inj[status_col].astype(str).str.lower()
        is_out = st_low.str.contains("out|doubtful|ir|injured reserve|pup|suspen", regex=True, na=False)
        for r in inj[is_out].itertuples():
            se = int(getattr(r, "season", y))
            wk = int(getattr(r, "week"))
            tm = str(getattr(r, tm_col))
            if id_col is not None:
                pid = getattr(r, id_col)
                if pd.notna(pid):
                    inj_out_by_week[(se, wk, tm)].add(str(pid))
            if nm_col is not None:
                nm = getattr(r, nm_col)
                if pd.notna(nm):
                    inj_out_names_by_week[(se, wk, tm)].add(norm_name(nm))

    # Optional FTN charting per-game team aggregates (strictly lagged in walk-forward)
    ftn_by_game: Dict[Tuple[str, str], Dict[str, float]] = {}
    for y in seasons:
        p = _find_file(public_dir, (f"ftn_{y}.parquet", f"nfl_ftn_charting_{y}.parquet", f"ftn_{y}.csv"))
        if p is None:
            continue
        try:
            ftn = _read_table(p)
            gid_col = "nflverse_game_id" if "nflverse_game_id" in ftn.columns else ("game_id" if "game_id" in ftn.columns else None)
            tm_col = "posteam" if "posteam" in ftn.columns else ("team" if "team" in ftn.columns else None)
            if gid_col and tm_col:
                for (gid, tm), grp in ftn.groupby([gid_col, tm_col]):
                    rec: Dict[str, float] = {}
                    if "is_play_action" in grp.columns:
                        rec["pa_rate"] = float(pd.to_numeric(grp["is_play_action"], errors="coerce").mean())
                    if "is_motion" in grp.columns:
                        rec["motion_rate"] = float(pd.to_numeric(grp["is_motion"], errors="coerce").mean())
                    if "n_blitzers" in grp.columns:
                        rec["blitz_rate"] = float((pd.to_numeric(grp["n_blitzers"], errors="coerce").fillna(0) >= 5).mean())
                    if "n_defense_box" in grp.columns:
                        rec["box_avg"] = float(pd.to_numeric(grp["n_defense_box"], errors="coerce").mean())
                    ftn_by_game[(str(gid), str(tm))] = rec
        except Exception:
            pass

    # Optional participation per-game team aggregates (strictly lagged in walk-forward)
    part_by_game: Dict[Tuple[str, str], Dict[str, float]] = {}
    for y in seasons:
        p = _find_file(public_dir, (f"participation_{y}.parquet", f"nfl_participation_{y}.parquet", f"participation_{y}.csv"))
        if p is None:
            continue
        try:
            pt = _read_table(p)
            gid_col = "nflverse_game_id" if "nflverse_game_id" in pt.columns else ("game_id" if "game_id" in pt.columns else None)
            tm_col = "possession_team" if "possession_team" in pt.columns else ("posteam" if "posteam" in pt.columns else None)
            if gid_col and tm_col:
                for (gid, tm), grp in pt.groupby([gid_col, tm_col]):
                    rec = {}
                    if "offense_personnel" in grp.columns:
                        s_pers = grp["offense_personnel"].astype(str)
                        rec["pers11_rate"] = float(s_pers.str.contains("1 RB, 1 TE, 3 WR", regex=False, na=False).mean())
                    if "defenders_in_box" in grp.columns:
                        rec["avg_box"] = float(pd.to_numeric(grp["defenders_in_box"], errors="coerce").mean())
                    part_by_game[(str(gid), str(tm))] = rec
        except Exception:
            pass

    return {
        "pw": pw,
        "games": games,
        "inj_out_ids": inj_out_by_week,
        "inj_out_names": inj_out_names_by_week,
        "ftn_by_game": ftn_by_game,
        "part_by_game": part_by_game,
    }


def load_closing_lines(close_dir: Optional[str], games: pd.DataFrame) -> pd.DataFrame:
    """Load closing prop lines from CSV, Parquet, JSON audit, or relay TXT files in close_dir.

    Returns DataFrame with columns:
      ['game_id', 'season', 'week', 'player_id', 'kname', 'mkt', 'line', 'p_mkt']
    """
    cols = ["game_id", "season", "week", "player_id", "kname", "mkt", "line", "p_mkt"]
    if not close_dir or not os.path.isdir(close_dir):
        return pd.DataFrame(columns=cols)

    records: List[Dict[str, Any]] = []
    # Lookup by (gameday, away, home) -> (game_id, season, week)
    game_by_day_match: Dict[Tuple[str, str, str], Tuple[str, int, int]] = {}
    game_by_id: Dict[str, Tuple[int, int]] = {}
    for r in games.itertuples():
        gid = str(r.game_id)
        se, wk = int(r.season), int(r.week)
        game_by_id[gid] = (se, wk)
        game_by_day_match[(str(r.gameday)[:10], str(r.away_team), str(r.home_team))] = (gid, se, wk)

    # 1. Structured CSV / Parquet closing files
    for pat in ("*.csv", "*.parquet"):
        for path in sorted(glob.glob(os.path.join(close_dir, pat))):
            try:
                df = _read_table(path)
            except Exception:
                continue
            mkt_col = next((c for c in ("mkt", "market", "stat") if c in df.columns), None)
            line_col = next((c for c in ("line", "close_line", "prop_line") if c in df.columns), None)
            if mkt_col is None or line_col is None:
                continue
            pid_col = next((c for c in ("player_id", "gsis_id", "pid") if c in df.columns), None)
            nm_col = next((c for c in ("player", "name", "player_name", "player_display_name") if c in df.columns), None)
            ov_col = next((c for c in ("over_odds", "o", "over_price", "over") if c in df.columns), None)
            un_col = next((c for c in ("under_odds", "u", "under_price", "under") if c in df.columns), None)
            pm_col = next((c for c in ("p_mkt", "p_over", "fair_over") if c in df.columns), None)

            for r in df.itertuples():
                mkt = MKT_ALIASES.get(str(getattr(r, mkt_col)).strip().lower())
                if mkt not in MARKETS:
                    continue
                ln = pd.to_numeric(getattr(r, line_col), errors="coerce")
                if pd.isna(ln):
                    continue
                gid = str(getattr(r, "game_id")) if "game_id" in df.columns and pd.notna(getattr(r, "game_id")) else ""
                se = int(getattr(r, "season")) if "season" in df.columns and pd.notna(getattr(r, "season")) else (game_by_id[gid][0] if gid in game_by_id else -1)
                wk = int(getattr(r, "week")) if "week" in df.columns and pd.notna(getattr(r, "week")) else (game_by_id[gid][1] if gid in game_by_id else -1)
                pid = str(getattr(r, pid_col)) if pid_col and pd.notna(getattr(r, pid_col)) else ""
                kname = norm_name(getattr(r, nm_col)) if nm_col and pd.notna(getattr(r, nm_col)) else ""
                p_mkt = 0.50
                if pm_col and pd.notna(getattr(r, pm_col)):
                    p_mkt = float(np.clip(float(getattr(r, pm_col)), 0.05, 0.95))
                elif ov_col and un_col and pd.notna(getattr(r, ov_col)) and pd.notna(getattr(r, un_col)):
                    try:
                        po = 1.0 / american_to_decimal(float(getattr(r, ov_col)))
                        pu = 1.0 / american_to_decimal(float(getattr(r, un_col)))
                        if po + pu > 0:
                            p_mkt = float(np.clip(po / (po + pu), 0.05, 0.95))
                    except Exception:
                        p_mkt = 0.50
                records.append(dict(game_id=gid, season=se, week=wk, player_id=pid, kname=kname, mkt=mkt, line=float(ln), p_mkt=p_mkt))

    # 2. Relay pipe-delimited .txt files (e.g., NFL_2025-10-12*.txt)
    for path in sorted(glob.glob(os.path.join(close_dir, "*.txt"))):
        m_dt = re.search(r"(20\d\d-\d\d-\d\d)", os.path.basename(path))
        fdate = m_dt.group(1) if m_dt else ""
        cur_game: Optional[Tuple[str, str]] = None
        grouped: Dict[Tuple[str, str, str], List[Tuple[float, float]]] = defaultdict(list)
        try:
            with open(path, encoding="utf-8", errors="replace") as fh:
                for raw in fh:
                    t = raw.strip()
                    if t.startswith("# game:"):
                        parts = [x.strip() for x in t.split(":", 1)[1].split("@")]
                        cur_game = (parts[0], parts[1]) if len(parts) == 2 else None
                        continue
                    c = [x.strip() for x in (t.strip("|") if t.startswith("|") else t).split("|")]
                    if len(c) < 6 or c[0] in ("bookmaker_key", "") or c[0].startswith("#") or set(c[0]) <= set("-: "):
                        continue
                    mkt = MKT_ALIASES.get(c[1].lower())
                    if mkt not in MARKETS:
                        continue
                    try:
                        ln = float(c[3])
                        ov = float(c[4].replace("+", ""))
                        un = float(c[5].replace("+", ""))
                        po = 1.0 / american_to_decimal(ov)
                        pu = 1.0 / american_to_decimal(un)
                        pm = float(np.clip(po / (po + pu), 0.05, 0.95))
                    except Exception:
                        continue
                    gid = ""
                    if cur_game and fdate:
                        hit = game_by_day_match.get((fdate, cur_game[0], cur_game[1]))
                        if hit:
                            gid = hit[0]
                    grouped[(gid, norm_name(c[2]), mkt)].append((ln, pm))
        except Exception:
            continue
        for (gid, kn, mkt), vals in grouped.items():
            se, wk = game_by_id.get(gid, (-1, -1))
            med_line = float(np.median([v[0] for v in vals]))
            same = [v[1] for v in vals if abs(v[0] - med_line) < 1e-6]
            pm = float(np.median(same)) if same else 0.50
            records.append(dict(game_id=gid, season=se, week=wk, player_id="", kname=kn, mkt=mkt, line=med_line, p_mkt=pm))

    if not records:
        return pd.DataFrame(columns=cols)
    out = pd.DataFrame(records, columns=cols)
    # Deduplicate keeping last quote per (game_id, player_id, kname, mkt)
    out = out.groupby(["game_id", "season", "week", "player_id", "kname", "mkt"], as_index=False).agg(
        line=("line", "median"), p_mkt=("p_mkt", "median")
    )
    return out


# ---------------------------------------------------------------------------
# Strictly Causal Walk-Forward Feature Pipeline
# ---------------------------------------------------------------------------

def fit_train_priors(pw: pd.DataFrame, train_max_season: int = 2024) -> Dict[str, Any]:
    """Fit all positional and league priors STRICTLY on training seasons (<= train_max_season)."""
    tr = pw[pw["season"] <= train_max_season]
    if tr.empty:
        raise ValueError(f"No training rows found for season <= {train_max_season}")

    P: Dict[str, Any] = {}
    tm_game = tr.groupby(["game_id", "team"])[
        ["attempts", "targets", "carries", "passing_yards", "rushing_yards", "receiving_air_yards"]
    ].sum()
    tm_air_map = tm_game["receiving_air_yards"].to_dict()
    tr_air_share = np.array([
        ay / max(tm_air_map.get((gid, tm), 0.0), 1.0)
        for gid, tm, ay in zip(tr["game_id"], tr["team"], tr["receiving_air_yards"])
    ], dtype=float)
    tr = tr.assign(_air_share=tr_air_share)

    for pos in VALID_POS:
        d = tr[tr["pos"] == pos]
        if d.empty:
            P[pos] = dict(
                cr=0.65, ypr=11.0, ypt=7.0, ypc=4.2, rtd=0.04, rutd=0.025,
                snap_pct=0.50, tprs=0.10, cprs=0.05, air_share=0.10, adot=8.0,
            )
            continue
        tot_tgt = max(float(d["targets"].sum()), 1.0)
        tot_rec = max(float(d["receptions"].sum()), 1.0)
        tot_car = max(float(d["carries"].sum()), 1.0)
        tot_sn = max(float(d["offense_snaps"].sum()), 1.0)
        P[pos] = dict(
            cr=float(d["receptions"].sum() / tot_tgt),
            ypr=float(d["receiving_yards"].sum() / tot_rec),
            ypt=float(d["receiving_yards"].sum() / tot_tgt),
            ypc=float(d["rushing_yards"].sum() / tot_car),
            rtd=float(d["receiving_tds"].sum() / tot_tgt),
            rutd=float(d["rushing_tds"].sum() / tot_car),
            snap_pct=float(d["offense_pct"].mean()) if (d["offense_pct"] > 0).any() else 0.50,
            tprs=float(d["targets"].sum() / tot_sn) if tot_sn > 1.0 else (PRI_T[pos] * 0.5),
            cprs=float(d["carries"].sum() / tot_sn) if tot_sn > 1.0 else (PRI_C[pos] * 0.4),
            air_share=float(d["_air_share"].mean()) if (d["receiving_air_yards"] > 0).any() else PRI_T[pos],
            adot=float(d["receiving_air_yards"].sum() / tot_tgt) if (d["receiving_air_yards"] > 0).any() else 8.0,
        )

    q = tr[tr["pos"] == "QB"]
    q_att = max(float(q["attempts"].sum()), 1.0)
    q_dropbacks = max(float(q["attempts"].sum() + q["carries"].sum() + q["sacks"].sum()), 1.0)
    P["QB"].update(
        cp=float(q["completions"].sum() / q_att) if not q.empty else 0.65,
        ypa=float(q["passing_yards"].sum() / q_att) if not q.empty else 7.0,
        ptd=float(q["passing_tds"].sum() / q_att) if not q.empty else 0.045,
        epa=float(q["passing_epa"].sum() / q_att) if ("passing_epa" in q.columns and q["passing_epa"].notna().any()) else 0.0,
        cpoe=float(q["passing_cpoe"].dropna().mean()) if ("passing_cpoe" in q.columns and q["passing_cpoe"].notna().any()) else 0.0,
        scramble=float(q["carries"].sum() / q_dropbacks) if not q.empty else 0.09,
    )

    P["lg"] = dict(
        tpa=float(tm_game["targets"].sum() / max(tm_game["attempts"].sum(), 1.0)),
        ypa=float(tm_game["passing_yards"].sum() / max(tm_game["attempts"].sum(), 1.0)),
        ypc=float(tm_game["rushing_yards"].sum() / max(tm_game["carries"].sum(), 1.0)),
        pa=float(tm_game["attempts"].mean()),
        car=float(tm_game["carries"].mean()),
        snaps=64.0,
        targets=float(tm_game["targets"].mean()),
    )

    # Positional defense allowed per game (training seasons only!)
    def_pri: Dict[str, Dict[str, float]] = {}
    n_team_games = max(len(tm_game), 1)
    for pos in VALID_POS:
        dp = tr[tr["pos"] == pos]
        def_pri[pos] = dict(
            rec_yds=max(float(dp["receiving_yards"].sum()) / n_team_games, 1.0),
            targets=max(float(dp["targets"].sum()) / n_team_games, 0.5),
            rush_yds=max(float(dp["rushing_yards"].sum()) / n_team_games, 1.0),
            carries=max(float(dp["carries"].sum()) / n_team_games, 0.5),
            pass_yds=max(float(dp["passing_yards"].sum()) / n_team_games, 1.0),
            attempts=max(float(dp["attempts"].sum()) / n_team_games, 1.0),
        )
    P["def_pos"] = def_pri
    return P


def build_game_context(games: pd.DataFrame) -> Dict[Tuple[str, str], Dict[str, float]]:
    """Pre-game Vegas and fixed-outdoor weather context from each team's perspective."""
    out: Dict[Tuple[str, str], Dict[str, float]] = {}
    for r in games.itertuples():
        # Prefer opener spread/total from nfelo when available, else games.csv spread_line/total_line
        sp_open = getattr(r, "home_line_open", getattr(r, "spread_line_open", np.nan))
        tot_open = getattr(r, "total_line_open", np.nan)
        sp_raw = sp_open if pd.notna(sp_open) else getattr(r, "spread_line", np.nan)
        tot_raw = tot_open if pd.notna(tot_open) else getattr(r, "total_line", np.nan)
        ok = pd.notna(sp_raw) and pd.notna(tot_raw)
        sp = float(sp_raw) if ok else 0.0
        tot = float(tot_raw) if ok else 44.0

        roof = str(getattr(r, "roof", "outdoors") or "outdoors").strip().lower()
        is_outdoor = 1.0 if roof == "outdoors" else 0.0
        raw_wind = getattr(r, "wind", np.nan)
        raw_temp = getattr(r, "temp", np.nan)
        # Fixed-outdoor wind rule: wind only counts when roof == "outdoors"
        wind_eff = float(raw_wind) if (is_outdoor > 0.5 and pd.notna(raw_wind)) else 0.0
        wind_eff = max(0.0, wind_eff)
        wind_high = max(0.0, wind_eff - 10.0)
        temp_val = float(raw_temp) if (is_outdoor > 0.5 and pd.notna(raw_temp)) else 65.0
        temp_cold = max(0.0, 40.0 - temp_val) if is_outdoor > 0.5 else 0.0

        neutral = str(getattr(r, "location", "Home") or "Home").strip().lower() == "neutral"
        gid = str(r.game_id)
        out[(gid, str(r.home_team))] = dict(
            spread=sp, total=tot, ip=tot / 2.0 + sp / 2.0, home=0.0 if neutral else 1.0,
            is_outdoor=is_outdoor, wind_eff=wind_eff, wind_high=wind_high, temp_cold=temp_cold,
        )
        out[(gid, str(r.away_team))] = dict(
            spread=-sp, total=tot, ip=tot / 2.0 - sp / 2.0, home=0.0,
            is_outdoor=is_outdoor, wind_eff=wind_eff, wind_high=wind_high, temp_cold=temp_cold,
        )
    return out


class CausalNFLState:
    """Walk-forward player + team state with offseason decay for BOTH players and teams."""

    def __init__(self, P: Dict[str, Any]):
        self.P = P
        self.pl: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self.tm: Dict[str, Dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self.tdef: Dict[Tuple[str, str], Dict[str, float]] = defaultdict(lambda: defaultdict(float))
        self.pseason: Dict[str, int] = {}
        self.tseason: Dict[str, int] = {}
        self.team_last_rbs: Dict[str, set] = defaultdict(set)
        self.team_last_qbs: Dict[str, set] = defaultdict(set)

    def maybe_decay_team(self, team: str, season: int) -> None:
        """Mean-revert team offense and positional defense ratings between seasons."""
        prev = self.tseason.get(team)
        if prev is not None and prev != season:
            T = self.tm[team]
            for k in list(T.keys()):
                T[k] *= TEAM_OFFSEASON_DECAY
            for pos in VALID_POS:
                D = self.tdef[(team, pos)]
                for k in list(D.keys()):
                    D[k] *= TEAM_OFFSEASON_DECAY
            self.team_last_rbs[team] = set()
            self.team_last_qbs[team] = set()
        self.tseason[team] = season

    def maybe_decay_player(self, pid: str, season: int) -> None:
        """Decay player opportunity roles faster than efficiency across seasons."""
        prev = self.pseason.get(pid)
        if prev is not None and prev != season:
            s = self.pl[pid]
            for k in ("tgt", "ttgt", "car", "tcar", "att", "tatt", "pct_f", "wp_f", "sn_f", "air", "tair", "w_air"):
                s[k] *= ROLE_OFFSEASON_DECAY
            for k in (
                "tgt_s", "rec", "recyd", "rectd", "car_s", "rushyd", "rushtd",
                "att_s", "comp", "passyd", "passtd", "pct_s", "wp_s", "sn_s",
                "tsn_s", "ttg_s", "ay_s", "epa_s", "cpoe_s", "cpoe_w", "qb_car_s", "qb_db_s",
            ):
                s[k] *= SKILL_OFFSEASON_DECAY
        self.pseason[pid] = season

    def team_feat(self, t: str, o: str) -> Dict[str, float]:
        L, T, O = self.P["lg"], self.tm[t], self.tm[o]
        w, wo = T["g"], O["g"]
        f = dict(
            t_pa=(T["pa"] + 2.0 * L["pa"]) / (w + 2.0),
            t_car=(T["car"] + 2.0 * L["car"]) / (w + 2.0),
            o_pa=(O["pa_f"] + 2.0 * L["pa"]) / (wo + 2.0),
            o_car=(O["car_f"] + 2.0 * L["car"]) / (wo + 2.0),
            padj=((O["py_a"] + 150.0 * L["ypa"]) / (O["pa_f"] + 150.0)) / L["ypa"],
            radj=((O["ry_a"] + 120.0 * L["ypc"]) / (O["car_f"] + 120.0)) / L["ypc"],
            ftn_pa_rate=(T["ftn_pa"] + 2.0 * 0.22) / (T["ftn_g"] + 2.0),
            ftn_motion_rate=(T["ftn_mot"] + 2.0 * 0.45) / (T["ftn_g"] + 2.0),
            ftn_opp_blitz_rate=(O["ftn_blitz"] + 2.0 * 0.27) / (O["ftn_def_g"] + 2.0),
            ftn_opp_box_avg=(O["ftn_box"] + 2.0 * 6.4) / (O["ftn_def_g"] + 2.0),
            part_11_rate=(T["part_11"] + 2.0 * 0.62) / (T["part_g"] + 2.0),
            part_avg_box=(O["part_box"] + 2.0 * 6.4) / (O["part_def_g"] + 2.0),
        )
        return f

    def def_pos_feat(self, opp: str, pos: str) -> Dict[str, float]:
        """Shrunk, offseason-regressed positional opponent defense multipliers."""
        D = self.tdef[(opp, pos)]
        pr = self.P["def_pos"][pos]
        g = D["g"]
        k_prior = 4.0
        rec_yd_pg = (D["rec_yds"] + k_prior * pr["rec_yds"]) / (g + k_prior)
        rec_vol_pg = (D["targets"] + k_prior * pr["targets"]) / (g + k_prior)
        rush_yd_pg = (D["rush_yds"] + k_prior * pr["rush_yds"]) / (g + k_prior)
        rush_vol_pg = (D["carries"] + k_prior * pr["carries"]) / (g + k_prior)
        pass_yd_pg = (D["pass_yds"] + k_prior * pr["pass_yds"]) / (g + k_prior)
        pass_vol_pg = (D["attempts"] + k_prior * pr["attempts"]) / (g + k_prior)
        return dict(
            def_pos_rec_yd_mult=float(np.clip(rec_yd_pg / pr["rec_yds"], 0.60, 1.50)),
            def_pos_rec_vol_mult=float(np.clip(rec_vol_pg / pr["targets"], 0.65, 1.45)),
            def_pos_rush_yd_mult=float(np.clip(rush_yd_pg / pr["rush_yds"], 0.60, 1.50)),
            def_pos_rush_vol_mult=float(np.clip(rush_vol_pg / pr["carries"], 0.65, 1.45)),
            def_pos_pass_yd_mult=float(np.clip(pass_yd_pg / pr["pass_yds"], 0.65, 1.45)),
            def_pos_pass_vol_mult=float(np.clip(pass_vol_pg / pr["attempts"], 0.70, 1.35)),
        )

    def player_feat(self, pid: str, pos: str) -> Dict[str, float]:
        s = self.pl[pid]
        pp = self.P[pos]
        ts = (s["tgt"] + 30.0 * PRI_T[pos]) / (s["ttgt"] + 30.0)
        cs = (s["car"] + 25.0 * PRI_C[pos]) / (s["tcar"] + 25.0)
        as_ = (s["att"] + 30.0 * (0.05 if pos == "QB" else 0.0)) / (s["tatt"] + 30.0) if pos == "QB" else 0.0
        cr = (s["rec"] + 30.0 * pp["cr"]) / (s["tgt_s"] + 30.0)
        ypr = (s["recyd"] + 25.0 * pp["ypr"]) / (s["rec"] + 25.0)
        ypt = (s["recyd"] + 30.0 * pp["ypt"]) / (s["tgt_s"] + 30.0)
        ypc = (s["rushyd"] + 50.0 * pp["ypc"]) / (s["car_s"] + 50.0)
        rtd = (s["rectd"] + 100.0 * pp["rtd"]) / (s["tgt_s"] + 100.0)
        rutd = (s["rushtd"] + 120.0 * pp["rutd"]) / (s["car_s"] + 120.0)

        # Upgraded opportunity features: snap share EWMA & trend, targets/snap, carries/snap
        snap_pct_fast = (s["pct_f"] + 0.5 * pp["snap_pct"]) / (s["wp_f"] + 0.5)
        snap_pct_slow = (s["pct_s"] + 1.5 * pp["snap_pct"]) / (s["wp_s"] + 1.5)
        snap_trend = snap_pct_fast - snap_pct_slow
        off_snaps_ewma = (s["sn_f"] + 0.5 * (pp["snap_pct"] * self.P["lg"]["snaps"])) / (s["wp_f"] + 0.5)

        tgt_per_snap = (s["tgt_s"] + 100.0 * pp["tprs"]) / (s["sn_s"] + 100.0)
        car_per_snap = (s["car_s"] + 100.0 * pp["cprs"]) / (s["sn_s"] + 100.0)
        ts_snap = snap_pct_fast * tgt_per_snap * (s["tsn_s"] + 65.0) / max(s["ttg_s"] + 33.0, 1.0)

        # Air yards share, aDOT, and WOPR (1.5 * tgt_share + 0.7 * air_share)
        air_share = (s["air"] + 1.5 * pp["air_share"]) / (s["w_air"] + 1.5)
        adot = (s["ay_s"] + 25.0 * pp["adot"]) / (s["tgt_s"] + 25.0)
        wopr = 1.5 * ts + 0.7 * air_share

        if pos == "QB":
            q = self.P["QB"]
            cp = (s["comp"] + 150.0 * q["cp"]) / (s["att_s"] + 150.0)
            ypa = (s["passyd"] + 200.0 * q["ypa"]) / (s["att_s"] + 200.0)
            ptd = (s["passtd"] + 300.0 * q["ptd"]) / (s["att_s"] + 300.0)
            qb_epa = (s["epa_s"] + 150.0 * q["epa"]) / (s["att_s"] + 150.0)
            qb_cpoe = (s["cpoe_s"] + 4.0 * q["cpoe"]) / (s["cpoe_w"] + 4.0)
            qb_scramble_rate = (s["qb_car_s"] + 80.0 * q["scramble"]) / (s["qb_db_s"] + 80.0)
        else:
            cp = 0.0
            ypa = 0.0
            ptd = 0.0
            qb_epa = 0.0
            qb_cpoe = 0.0
            qb_scramble_rate = 0.0

        return dict(
            ts=ts, cs=cs, as_=as_, cr=cr, ypr=ypr, ypt=ypt, ypc=ypc, rtd=rtd, rutd=rutd,
            cp=cp, ypa=ypa, ptd=ptd,
            snap_pct_fast=snap_pct_fast, snap_pct_slow=snap_pct_slow, snap_trend=snap_trend,
            off_snaps_ewma=off_snaps_ewma, tgt_per_snap=tgt_per_snap, car_per_snap=car_per_snap,
            ts_snap=ts_snap, air_share=air_share, adot=adot, wopr=wopr,
            qb_epa=qb_epa, qb_cpoe=qb_cpoe, qb_scramble_rate=qb_scramble_rate,
            n_games=s["n"], sample_conf=min(s["n"], 16.0) / 16.0, w=s["w"],
        )

    def update(
        self,
        season: int,
        game_id: str,
        t: str,
        o: str,
        rows: List[Dict[str, Any]],
        ftn_rec: Optional[Dict[str, float]] = None,
        ftn_opp_rec: Optional[Dict[str, float]] = None,
        part_rec: Optional[Dict[str, float]] = None,
        part_opp_rec: Optional[Dict[str, float]] = None,
    ) -> None:
        tot = {c: float(sum(r[c] for r in rows)) for c in NUM_COLS}
        tot_air = max(float(sum(max(r.get("receiving_air_yards", 0.0), 0.0) for r in rows)), 1.0)
        tm_sn = max(max((float(r.get("offense_snaps", 0.0)) for r in rows), default=0.0), 1.0)
        tm_tg = max(tot["targets"], 1.0)

        T, O = self.tm[t], self.tm[o]
        for k in ("pa", "car", "g"):
            T[k] *= DT
        for k in ("pa_f", "car_f", "py_a", "ry_a"):
            O[k] *= DT
        T["pa"] += tot["attempts"]
        T["car"] += tot["carries"]
        T["g"] += 1.0
        O["pa_f"] += tot["attempts"]
        O["car_f"] += tot["carries"]
        O["py_a"] += tot["passing_yards"]
        O["ry_a"] += tot["rushing_yards"]

        if ftn_rec:
            for k in ("ftn_pa", "ftn_mot", "ftn_g"):
                T[k] *= DT
            if "pa_rate" in ftn_rec and math.isfinite(ftn_rec["pa_rate"]):
                T["ftn_pa"] += ftn_rec["pa_rate"]
            if "motion_rate" in ftn_rec and math.isfinite(ftn_rec["motion_rate"]):
                T["ftn_mot"] += ftn_rec["motion_rate"]
            T["ftn_g"] += 1.0
        if ftn_opp_rec:
            for k in ("ftn_blitz", "ftn_box", "ftn_def_g"):
                O[k] *= DT
            if "blitz_rate" in ftn_opp_rec and math.isfinite(ftn_opp_rec["blitz_rate"]):
                O["ftn_blitz"] += ftn_opp_rec["blitz_rate"]
            if "box_avg" in ftn_opp_rec and math.isfinite(ftn_opp_rec["box_avg"]):
                O["ftn_box"] += ftn_opp_rec["box_avg"]
            O["ftn_def_g"] += 1.0
        if part_rec:
            for k in ("part_11", "part_g"):
                T[k] *= DT
            if "pers11_rate" in part_rec and math.isfinite(part_rec["pers11_rate"]):
                T["part_11"] += part_rec["pers11_rate"]
            T["part_g"] += 1.0
        if part_opp_rec:
            for k in ("part_box", "part_def_g"):
                O[k] *= DT
            if "avg_box" in part_opp_rec and math.isfinite(part_opp_rec["avg_box"]):
                O["part_box"] += part_opp_rec["avg_box"]
            O["part_def_g"] += 1.0

        # Positional opponent defense update
        pos_totals: Dict[str, Dict[str, float]] = {
            p: dict(rec_yds=0.0, targets=0.0, rush_yds=0.0, carries=0.0, pass_yds=0.0, attempts=0.0)
            for p in VALID_POS
        }
        for r in rows:
            ps = r["pos"]
            if ps in pos_totals:
                pos_totals[ps]["rec_yds"] += float(r["receiving_yards"])
                pos_totals[ps]["targets"] += float(r["targets"])
                pos_totals[ps]["rush_yds"] += float(r["rushing_yards"])
                pos_totals[ps]["carries"] += float(r["carries"])
                pos_totals[ps]["pass_yds"] += float(r["passing_yards"])
                pos_totals[ps]["attempts"] += float(r["attempts"])
        for ps, vals in pos_totals.items():
            D = self.tdef[(o, ps)]
            for k in ("rec_yds", "targets", "rush_yds", "carries", "pass_yds", "attempts", "g"):
                D[k] *= DT
            for k, v in vals.items():
                D[k] += v
            D["g"] += 1.0

        # Track last week's RBs and QBs for team roster continuity
        self.team_last_rbs[t] = {str(r["player_id"]) for r in rows if r["pos"] == "RB"}
        self.team_last_qbs[t] = {str(r["player_id"]) for r in rows if r["pos"] == "QB"}

        for r in rows:
            pid = str(r["player_id"])
            self.maybe_decay_player(pid, season)
            s = self.pl[pid]
            for k in ("tgt", "ttgt", "car", "tcar", "att", "tatt", "pct_f", "wp_f", "sn_f"):
                s[k] *= DF
            for k in ("air", "w_air"):
                s[k] *= DA
            for k in (
                "tgt_s", "rec", "recyd", "rectd", "car_s", "rushyd", "rushtd",
                "att_s", "comp", "passyd", "passtd", "w", "pct_s", "wp_s", "sn_s",
                "tsn_s", "ttg_s", "ay_s", "epa_s", "cpoe_s", "cpoe_w", "qb_car_s", "qb_db_s",
            ):
                s[k] *= DS

            s["tgt"] += r["targets"]
            s["ttgt"] += tot["targets"]
            s["car"] += r["carries"]
            s["tcar"] += tot["carries"]
            # Avoid garbage-time / 0-attempt backup QB snaps distorting QB attempt shares
            if r["pos"] == "QB" and (r["attempts"] > 0 or tot["attempts"] > 0):
                s["att"] += r["attempts"]
                s["tatt"] += tot["attempts"]

            s["tgt_s"] += r["targets"]
            s["rec"] += r["receptions"]
            s["recyd"] += r["receiving_yards"]
            s["rectd"] += r["receiving_tds"]
            s["car_s"] += r["carries"]
            s["rushyd"] += r["rushing_yards"]
            s["rushtd"] += r["rushing_tds"]
            s["att_s"] += r["attempts"]
            s["comp"] += r["completions"]
            s["passyd"] += r["passing_yards"]
            s["passtd"] += r["passing_tds"]

            sn_val = float(r.get("offense_snaps", 0.0))
            pct_val = float(r.get("offense_pct", 0.0))
            s["pct_f"] += pct_val
            s["wp_f"] += 1.0
            s["sn_f"] += sn_val
            s["pct_s"] += pct_val
            s["wp_s"] += 1.0
            s["sn_s"] += sn_val
            s["tsn_s"] += tm_sn
            s["ttg_s"] += tm_tg

            ay = max(float(r.get("receiving_air_yards", 0.0)), 0.0)
            s["air"] += ay / tot_air
            s["w_air"] += 1.0
            s["ay_s"] += ay

            if r["pos"] == "QB" and r["attempts"] > 0:
                epa = r.get("passing_epa", np.nan)
                if pd.notna(epa) and math.isfinite(float(epa)):
                    s["epa_s"] += float(epa)
                else:
                    # Proxy EPA from YPA above league mean
                    s["epa_s"] += (r["passing_yards"] - r["attempts"] * self.P["lg"]["ypa"]) * 0.08
                cpoe = r.get("passing_cpoe", np.nan)
                if pd.notna(cpoe) and math.isfinite(float(cpoe)):
                    s["cpoe_s"] += float(cpoe)
                    s["cpoe_w"] += 1.0
                s["qb_car_s"] += r["carries"]
                s["qb_db_s"] += r["attempts"] + r["carries"] + float(r.get("sacks", 0.0))

            s["n"] += 1.0
            s["w"] += 1.0


def _pick_starter_qb(
    rows: List[Dict[str, Any]],
    pfeats: Dict[str, Dict[str, float]],
    sched_qb_id: Optional[str],
    sched_qb_name: Optional[str],
) -> Optional[str]:
    """Identify the team's starting QB strictly from pre-game schedule or prior attempt share."""
    qbs = [r for r in rows if r["pos"] == "QB"]
    if not qbs:
        return None
    if sched_qb_id:
        for r in qbs:
            if str(r["player_id"]) == sched_qb_id:
                return sched_qb_id
    if sched_qb_name:
        kn = norm_name(sched_qb_name)
        for r in qbs:
            if norm_name(r.get("player_display_name", "")) == kn:
                return str(r["player_id"])
    # Fallback strictly to prior attempt share (pre-game state)
    best = max(qbs, key=lambda r: (pfeats[str(r["player_id"])]["as_"], pfeats[str(r["player_id"])]["snap_pct_fast"]))
    return str(best["player_id"])


def _fit_team_ols(tr_train: pd.DataFrame) -> Dict[str, List[float]]:
    X = np.c_[np.ones(len(tr_train)), tr_train[TEAM_FEAT_COLS].values]
    return {
        "pa": np.linalg.lstsq(X, tr_train["y_pa"].values, rcond=None)[0].tolist(),
        "car": np.linalg.lstsq(X, tr_train["y_car"].values, rcond=None)[0].tolist(),
    }


def _project_baseline(
    pr: pd.DataFrame,
    tr: pd.DataFrame,
    M: Dict[str, Any],
    P: Dict[str, Any],
) -> pd.DataFrame:
    """Reproduce nfl.py's baseline projection using train-only fitted parameters."""
    X = np.c_[np.ones(len(tr)), tr[TEAM_FEAT_COLS].values]
    tr2 = tr.assign(
        PA=X @ np.array(M["team"]["pa"]),
        CAR=X @ np.array(M["team"]["car"]),
        tdadj=(tr["ip"] / M["lg_ip"]).clip(0.45, 1.8),
    )
    d = pr.merge(
        tr2[["game_id", "team", "PA", "CAR", "padj", "radj", "tdadj"]],
        on=["game_id", "team"],
        how="left",
    )
    grp = d.groupby(["game_id", "team"])
    b = M["beta"]
    d["tsn"] = d["ts"] * grp["ts"].transform("sum").clip(lower=1e-9) ** (-b)
    d["csn"] = d["cs"] * grp["cs"].transform("sum").clip(lower=1e-9) ** (-b)
    d["asn"] = np.minimum(d["as_"] / grp["as_"].transform("sum").clip(lower=1e-6), 1.0) * 0.985

    c = M["cal"]
    d["mu_tgt"] = d["PA"] * P["lg"]["tpa"] * d["tsn"]
    d["mu_base_rec"] = d["mu_tgt"] * d["cr"] * c["rec"]
    d["mu_base_rec_yds"] = d["mu_tgt"] * d["cr"] * d["ypr"] * d["padj"] * c["rec_yds"]
    d["mu_base_rush_att"] = d["CAR"] * d["csn"] * c["rush_att"]
    d["f_rush"] = d["mu_base_rush_att"]
    d["mu_base_rush_yds"] = d["CAR"] * d["csn"] * d["ypc"] * d["radj"] * c["rush_yds"]
    d["mu_base_pass_att"] = d["PA"] * d["asn"] * c["pass_att"]
    d["f_pass"] = d["mu_base_pass_att"]
    d["mu_base_pass_cmp"] = d["PA"] * d["asn"] * d["cp"] * c["pass_cmp"]
    d["mu_base_pass_yds"] = d["PA"] * d["asn"] * d["ypa"] * d["padj"] * c["pass_yds"]
    d["mu_base_pass_td"] = d["PA"] * d["asn"] * d["ptd"] * d["tdadj"] * c["pass_td"]

    for k, (a0, b0) in M.get("lin", {}).items():
        d["mu_base_" + k] = np.maximum(a0 + b0 * d["mu_base_" + k], 0.05)
    return d


def build_walkforward_dataset(
    data: Dict[str, Any],
    train_max_season: int = 2024,
) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Build strictly causal player-game dataset with baseline + upgraded features.

    Zero leakage guarantees:
      - All priors, team OLS, lg_ip, beta, cal, lin, and RB room expectations fit strictly on season <= train_max_season.
      - Games walked strictly by (season, week): all pre-game features for week w are extracted before
        ANY game from week w updates player or team state.
      - Offseason mean-reversion applied to both player and team offense/defense states.
      - Mid-game backup QBs never dilute the starting QB's attempt share (asn_clean).
      - RB-only carry redistribution when backfield teammate is Out; NO linear WR upward boost!
    """
    pw: pd.DataFrame = data["pw"]
    games: pd.DataFrame = data["games"]
    inj_out_ids = data["inj_out_ids"]
    inj_out_names = data["inj_out_names"]
    ftn_by_game = data["ftn_by_game"]
    part_by_game = data["part_by_game"]

    P = fit_train_priors(pw, train_max_season=train_max_season)
    C = build_game_context(games)

    done = games[games["home_score"].notna()].sort_values(["season", "week", "gameday", "game_id"])
    byg = {k: v for k, v in pw.groupby(["game_id", "team"])}

    S = CausalNFLState(P)
    prow: List[Dict[str, Any]] = []
    trow: List[Dict[str, Any]] = []

    # Process strictly week-by-week so NO same-week or future game can leak into week w features
    for (se, wk), wk_games in done.groupby(["season", "week"], sort=True):
        se_i, wk_i = int(se), int(wk)
        pend_updates: List[Tuple[str, str, str, List[Dict[str, Any]]]] = []

        for r in wk_games.itertuples():
            gid = str(r.game_id)
            home_qb_id = str(getattr(r, "home_qb_id", "")) if pd.notna(getattr(r, "home_qb_id", np.nan)) else None
            away_qb_id = str(getattr(r, "away_qb_id", "")) if pd.notna(getattr(r, "away_qb_id", np.nan)) else None
            home_qb_nm = str(getattr(r, "home_qb_name", "")) if pd.notna(getattr(r, "home_qb_name", np.nan)) else None
            away_qb_nm = str(getattr(r, "away_qb_name", "")) if pd.notna(getattr(r, "away_qb_name", np.nan)) else None

            side_specs = (
                (str(r.home_team), str(r.away_team), home_qb_id, home_qb_nm),
                (str(r.away_team), str(r.home_team), away_qb_id, away_qb_nm),
            )
            for t, o, qb_id_sched, qb_nm_sched in side_specs:
                S.maybe_decay_team(t, se_i)
                S.maybe_decay_team(o, se_i)

                d = byg.get((gid, t))
                if d is None:
                    continue
                rows = d.to_dict("records")
                tf = S.team_feat(t, o)
                c = C[(gid, t)]
                trow.append(dict(
                    game_id=gid, team=t, opp=o, season=se_i, week=wk_i, **tf, **c,
                    y_pa=float(sum(x["attempts"] for x in rows)),
                    y_car=float(sum(x["carries"] for x in rows)),
                ))

                # Pre-game player features (apply offseason decay before reading!)
                pfeats: Dict[str, Dict[str, float]] = {}
                for x in rows:
                    pid = str(x["player_id"])
                    S.maybe_decay_player(pid, se_i)
                    pfeats[pid] = S.player_feat(pid, x["pos"])

                # Starting QB identification (prevents backup QB dilution of starter asn!)
                qb1_pid = _pick_starter_qb(rows, pfeats, qb_id_sched, qb_nm_sched)
                if qb1_pid is not None and qb1_pid in pfeats:
                    team_qb_epa = pfeats[qb1_pid]["qb_epa"]
                    team_qb_cpoe = pfeats[qb1_pid]["qb_cpoe"]
                    team_qb_scramble = pfeats[qb1_pid]["qb_scramble_rate"]
                else:
                    team_qb_epa = P["QB"]["epa"]
                    team_qb_cpoe = P["QB"]["cpoe"]
                    team_qb_scramble = P["QB"]["scramble"]

                # Pre-game RB-only injury check: sum prior carry share of Out/Doubtful RBs on team t
                out_ids = inj_out_ids.get((se_i, wk_i, t), set())
                out_nms = inj_out_names.get((se_i, wk_i, t), set())
                active_ids = {str(x["player_id"]) for x in rows}
                rb_out_cs = 0.0
                # Check previously active RBs on team t who are listed Out this week
                for prev_rb in S.team_last_rbs.get(t, set()):
                    if prev_rb in out_ids and prev_rb not in active_ids:
                        S.maybe_decay_player(prev_rb, se_i)
                        rb_out_cs += S.player_feat(prev_rb, "RB")["cs"]
                # Also check any player explicitly in out_ids with RB carry history
                for oid in out_ids:
                    if oid not in active_ids and oid not in S.team_last_rbs.get(t, set()) and oid in S.pl:
                        S.maybe_decay_player(oid, se_i)
                        if S.pl[oid]["car"] > 1.0:
                            rb_out_cs += S.player_feat(oid, "RB")["cs"]

                # Active RB room prior carry share sum (matching nfl_room_bt.py rb_only)
                rb_room_cs = sum(
                    pfeats[str(x["player_id"])]["cs"]
                    for x in rows
                    if x["pos"] == "RB" and str(x["player_id"]) not in out_ids and norm_name(x.get("player_display_name", "")) not in out_nms
                )
                rb_room_cs = max(rb_room_cs, 1e-6)

                for x in rows:
                    pid = str(x["player_id"])
                    pos = x["pos"]
                    pf = pfeats[pid]
                    dpf = S.def_pos_feat(o, pos)

                    # Un-diluted starting QB attempt share: starter gets primary share, backups do not dilute QB1
                    if pos == "QB":
                        asn_clean = 0.985 if pid == qb1_pid else min(pf["as_"], 0.15)
                    else:
                        asn_clean = 0.0

                    prow.append(dict(
                        game_id=gid, team=t, opp=o, season=se_i, week=wk_i,
                        gameday=str(r.gameday),
                        player_id=pid,
                        name=str(x.get("player_display_name", pid)),
                        kname=norm_name(x.get("player_display_name", pid)),
                        pos=pos,
                        zf=int(x.get("zf", 0) or 0),
                        is_qb1=1.0 if (pos == "QB" and pid == qb1_pid) else 0.0,
                        asn_clean=asn_clean,
                        team_qb_epa=team_qb_epa,
                        team_qb_cpoe=team_qb_cpoe,
                        team_qb_scramble=team_qb_scramble,
                        rb_out_cs=rb_out_cs if pos == "RB" else 0.0,
                        rb_room_cs=rb_room_cs,
                        pos_is_wr=1.0 if pos == "WR" else 0.0,
                        pos_is_te=1.0 if pos == "TE" else 0.0,
                        pos_is_rb=1.0 if pos == "RB" else 0.0,
                        pos_is_qb=1.0 if pos == "QB" else 0.0,
                        spread=c["spread"], total=c["total"], ip=c["ip"], home=c["home"],
                        is_outdoor=c["is_outdoor"], wind_eff=c["wind_eff"],
                        wind_high=c["wind_high"], temp_cold=c["temp_cold"],
                        ftn_pa_rate=tf["ftn_pa_rate"], ftn_motion_rate=tf["ftn_motion_rate"],
                        ftn_opp_blitz_rate=tf["ftn_opp_blitz_rate"], ftn_opp_box_avg=tf["ftn_opp_box_avg"],
                        part_11_rate=tf["part_11_rate"], part_avg_box=tf["part_avg_box"],
                        **pf, **dpf,
                        **{col: float(x[col]) for col in NUM_COLS},
                    ))
                pend_updates.append((gid, t, o, rows))

        # Apply updates ONLY after every game in (se_i, wk_i) has emitted pre-game features
        for gid, t, o, rows in pend_updates:
            S.update(
                se_i, gid, t, o, rows,
                ftn_rec=ftn_by_game.get((gid, t)),
                ftn_opp_rec=ftn_by_game.get((gid, o)),
                part_rec=part_by_game.get((gid, t)),
                part_opp_rec=part_by_game.get((gid, o)),
            )

    pr_df = pd.DataFrame(prow)
    tr_df = pd.DataFrame(trow)

    # Fit baseline team & share calibration parameters STRICTLY on training seasons (<= train_max_season)
    min_season = int(pr_df["season"].min())
    warm_p = ~((pr_df["season"] == min_season) & (pr_df["week"] <= 4))
    warm_t = ~((tr_df["season"] == min_season) & (tr_df["week"] <= 4))
    is_tr_p = warm_p & (pr_df["season"] <= train_max_season)
    is_tr_t = warm_t & (tr_df["season"] <= train_max_season)

    # Fallback if dataset is small (e.g., synthetic with <= 4 weeks in first season)
    if is_tr_p.sum() < 50:
        is_tr_p = pr_df["season"] <= train_max_season
        is_tr_t = tr_df["season"] <= train_max_season

    lg_ip_train = float(tr_df.loc[is_tr_t, "ip"].mean())  # STRICTLY train-only!
    team_ols = _fit_team_ols(tr_df[is_tr_t])

    def _fit_base_params(beta: float) -> Dict[str, Any]:
        m: Dict[str, Any] = {
            "lg_ip": lg_ip_train,
            "beta": beta,
            "cal": defaultdict(lambda: 1.0),
            "team": team_ols,
        }
        d0 = _project_baseline(pr_df[is_tr_p], tr_df, m, P)
        cal: Dict[str, float] = {}
        for k, (col, fcol, mn) in STATS.items():
            mm = d0[fcol] >= mn
            if mm.sum() >= 5 and d0.loc[mm, "mu_base_" + k].sum() > 0:
                cal[k] = float(d0.loc[mm, col].sum() / d0.loc[mm, "mu_base_" + k].sum())
            else:
                cal[k] = 1.0
        m["cal"] = cal
        d1 = _project_baseline(pr_df[is_tr_p], tr_df, m, P)
        lin: Dict[str, List[float]] = {}
        for k, (col, fcol, mn) in STATS.items():
            mm = d1[fcol] >= mn
            if mm.sum() >= 10 and d1.loc[mm, "mu_base_" + k].std() > 1e-6:
                slope, intercept = np.polyfit(d1.loc[mm, "mu_base_" + k], d1.loc[mm, col], 1)
                lin[k] = [float(intercept), float(slope)]
            else:
                lin[k] = [0.0, 1.0]
        m["lin"] = lin
        return m

    best_beta = (float("inf"), 0.8)
    for beta in (0.0, 0.4, 0.6, 0.8, 1.0):
        m_try = _fit_base_params(beta)
        d_try = _project_baseline(pr_df[is_tr_p], tr_df, m_try, P)
        m_rec = d_try["mu_tgt"] >= 2.5
        m_rush = d_try["f_rush"] >= 4.0
        e_rec = float(np.abs(d_try.loc[m_rec, "receiving_yards"] - d_try.loc[m_rec, "mu_base_rec_yds"]).mean()) if m_rec.any() else 0.0
        e_rush = float(np.abs(d_try.loc[m_rush, "rushing_yards"] - d_try.loc[m_rush, "mu_base_rush_yds"]).mean()) if m_rush.any() else 0.0
        err = e_rec + e_rush
        if err < best_beta[0]:
            best_beta = (err, beta)

    M_base = _fit_base_params(best_beta[1])
    full_df = _project_baseline(pr_df, tr_df, M_base, P)

    # RB-only room carry redistribution (fitted strictly on train <= train_max_season!)
    tr_rb = full_df[is_tr_p & (full_df["pos"] == "RB")]
    exp_rb_cs = float(tr_rb.groupby(["game_id", "team"])["rb_room_cs"].first().mean()) if not tr_rb.empty else 0.72
    exp_rb_cs = max(exp_rb_cs, 0.15)
    full_df["rb_room_ratio"] = np.clip(full_df["rb_room_cs"] / exp_rb_cs, 0.35, 1.50)

    # RB-only carry redistribution; WRs/TEs keep raw ts without linear upward redistribution!
    rb_mask = full_df["pos"] == "RB"
    full_df["cs_rb_adj"] = np.where(
        rb_mask,
        full_df["cs"] * (full_df["rb_room_ratio"] ** (-0.75)) + 0.35 * full_df["rb_out_cs"] * np.clip(full_df["cs"] / np.maximum(full_df["rb_room_cs"], 0.1), 0.0, 1.0),
        full_df["cs"],
    )
    # Receiving target share: blend raw ts and snap-decomposed ts_snap (NO St ** -0.8 upward boost!)
    full_df["ts_upg"] = 0.50 * full_df["ts"] + 0.50 * full_df["ts_snap"]
    full_df["mu_tgt_upg"] = full_df["PA"] * P["lg"]["tpa"] * full_df["ts_upg"]

    # Upgraded structural point estimates (multiplicative with positional defense & fixed-outdoor wind)
    wind_pass_factor = np.clip(1.0 - 0.008 * full_df["wind_high"], 0.80, 1.0)
    full_df["mu_upg_rec"] = np.maximum(
        full_df["mu_tgt_upg"] * full_df["cr"] * full_df["def_pos_rec_vol_mult"] * wind_pass_factor, 0.05
    )
    full_df["mu_upg_rec_yds"] = np.maximum(
        full_df["mu_tgt_upg"] * full_df["ypt"] * full_df["def_pos_rec_yd_mult"] * wind_pass_factor, 0.05
    )
    full_df["mu_upg_rush_att"] = np.maximum(
        full_df["CAR"] * full_df["cs_rb_adj"] * full_df["def_pos_rush_vol_mult"], 0.05
    )
    full_df["mu_upg_rush_yds"] = np.maximum(
        full_df["mu_upg_rush_att"] * full_df["ypc"] * full_df["def_pos_rush_yd_mult"], 0.05
    )
    full_df["mu_upg_pass_yds"] = np.maximum(
        full_df["PA"] * full_df["asn_clean"] * full_df["ypa"] * full_df["def_pos_pass_yd_mult"] * wind_pass_factor, 0.05
    )

    for mkt in MARKETS:
        full_df["log_mu_base_" + mkt] = np.log(np.maximum(full_df["mu_base_" + mkt].values, 0.1))
        full_df["log_mu_upg_" + mkt] = np.log(np.maximum(full_df["mu_upg_" + mkt].values, 0.1))

    full_df["is_train"] = is_tr_p.values
    meta = {"priors": P, "base_model": M_base, "exp_rb_cs": exp_rb_cs}
    return full_df, meta


# ---------------------------------------------------------------------------
# Four Distributional Models
# ---------------------------------------------------------------------------

class BaseDistModel:
    name: str = "base"

    def fit(self, X: np.ndarray, mu_base: np.ndarray, y: np.ndarray) -> "BaseDistModel":
        raise NotImplementedError

    def predict_mean(self, X: np.ndarray, mu_base: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def cdf(self, X: np.ndarray, mu_base: np.ndarray, line: np.ndarray | float) -> np.ndarray:
        raise NotImplementedError

    def prob_over(self, X: np.ndarray, mu_base: np.ndarray, line: np.ndarray | float) -> np.ndarray:
        return np.clip(1.0 - self.cdf(X, mu_base, line), 0.0, 1.0)

    def quantiles(self, X: np.ndarray, mu_base: np.ndarray, qs: np.ndarray = QUANTILES) -> np.ndarray:
        raise NotImplementedError

    def prob_over_at_mean(self, mu: float, line: float, **kwargs: Any) -> float:
        raise NotImplementedError

    def implied_mean(self, line: float, p_over: float, **kwargs: Any) -> float:
        raise NotImplementedError


class BaselineNBModel(BaseDistModel):
    """Model 1: Current production single-NB MLE (common.fit_dispersion)."""

    name = "Baseline NB"

    def __init__(self, market: str):
        self.market = market
        self.a: float = 0.0
        self.b: float = 0.0

    def fit(self, X: np.ndarray, mu_base: np.ndarray, y: np.ndarray) -> "BaselineNBModel":
        self.a, self.b = fit_dispersion(mu_base, y)
        return self

    def predict_mean(self, X: np.ndarray, mu_base: np.ndarray) -> np.ndarray:
        return np.maximum(np.asarray(mu_base, dtype=float), 0.05)

    def cdf(self, X: np.ndarray, mu_base: np.ndarray, line: np.ndarray | float) -> np.ndarray:
        mu = self.predict_mean(X, mu_base)
        ln = np.broadcast_to(np.asarray(line, dtype=float), mu.shape)
        k = nb_k(mu, self.a, self.b)
        pr = k / (k + mu)
        return np.where(ln < 0.0, 0.0, stats.nbinom.cdf(np.floor(ln), k, pr))

    def quantiles(self, X: np.ndarray, mu_base: np.ndarray, qs: np.ndarray = QUANTILES) -> np.ndarray:
        mu = self.predict_mean(X, mu_base)
        k = nb_k(mu, self.a, self.b)
        pr = k / (k + mu)
        out = np.column_stack([stats.nbinom.ppf(q, k, pr) for q in qs])
        return np.maximum(out, 0.0)

    def prob_over_at_mean(self, mu: float, line: float, **kwargs: Any) -> float:
        return float(nb_prob_over(max(mu, 1e-4), line, self.a, self.b))

    def implied_mean(self, line: float, p_over: float, **kwargs: Any) -> float:
        p_t = float(np.clip(p_over, 1e-5, 1.0 - 1e-5))
        if line < 0.0:
            return 0.05
        lo, hi = 1e-4, max(8.0 * max(line, 1.0) + 40.0, 50.0)
        while self.prob_over_at_mean(hi, line) < p_t and hi < 1e6:
            hi *= 2.0
        if self.prob_over_at_mean(lo, line) >= p_t:
            return lo
        return float(optimize.brentq(lambda m: self.prob_over_at_mean(m, line) - p_t, lo, hi, xtol=1e-10, rtol=1e-10))


class LineCalibratedNBModel(BaselineNBModel):
    """Model 4 (D3): Line-calibrated NB minimizing log-loss at prop lines (nfl_curve_bt.py)."""

    name = "D3 Line-NB"

    def fit(self, X: np.ndarray, mu_base: np.ndarray, y: np.ndarray) -> "LineCalibratedNBModel":
        mle_start = fit_dispersion(mu_base, y)
        self.a, self.b = fit_line_nb(mu_base, y, mle_start)
        return self


class HurdleDistModel(BaseDistModel):
    """Model 2 (D1): Two-Part Zero-Inflated Hurdle Gamma (yardage) / Hurdle Shifted-NB (counts).

    Part 1: Calibrated LogisticRegression predicting pi(x) = P(Y > 0 | X = x).
    Part 2:
      - Yardage: GammaRegressor(log link) for mu_+(x) = E[Y | Y > 0, X] + log-linear shape
        alpha(mu_+) = exp(c0 + c1 * log(mu_+)) with c1 in [0, 1].
      - Counts: PoissonRegressor(log link) for m(x) = E[Y - 1 | Y >= 1, X] + log-linear dispersion
        k(m) = exp(c0 + c1 * log(m)) with c1 in [0, 1] (Shifted NB on {1, 2, ...}).

    Restricting c1 in [0, 1] guarantees strict stochastic dominance in mu_+ for EVERY line L > 0,
    yielding an exact, strictly monotonic inverse implied_mean(line, p_over) to < 1e-10 tolerance.
    """

    name = "D1 Hurdle"

    def __init__(self, market: str, reg_alpha: Optional[float] = None, clf_c: float = 0.5):
        self.market = market
        self.is_yardage = market in YARDAGE_MARKETS
        self.reg_alpha = reg_alpha
        self.clf_c = clf_c
        self.clf: Optional[Pipeline] = None
        self.const_pi: Optional[float] = None
        self.reg: Optional[Pipeline] = None
        self.c0: float = 0.5
        self.c1: float = 0.2
        self.gamma0: float = 2.0
        self.gamma1: float = 0.5
        self.has_zeros: bool = True

    def _shape_or_k(self, val: np.ndarray | float) -> np.ndarray:
        v = np.maximum(np.asarray(val, dtype=float), 1e-4)
        return np.clip(np.exp(self.c0 + self.c1 * np.log(v)), 0.25, 250.0)

    def _pi_from_t(self, t: float) -> float:
        """Monotonic market-level hurdle probability pi(t) = sigmoid(gamma0 + gamma1 * log(t))."""
        if not self.has_zeros:
            return 1.0
        z = self.gamma0 + self.gamma1 * math.log(max(t, 1e-4))
        return float(special.expit(z))

    def _fit_positive_shape(self, mu_pos: np.ndarray, y_pos: np.ndarray) -> Tuple[float, float]:
        """Exact MLE for log-linear Gamma shape or Shifted-NB dispersion with c1 in [0, 1]."""
        if self.is_yardage:
            mp = np.maximum(mu_pos, 0.5)
            yp = np.maximum(y_pos, 0.5)

            def nll_gamma(p: np.ndarray) -> float:
                c0 = float(np.clip(p[0], -4.5, 6.0))
                c1 = float(np.clip(p[1], 0.0, 1.0))
                alpha = np.clip(np.exp(c0 + c1 * np.log(mp)), 0.25, 250.0)
                scale = mp / alpha
                val = -float(stats.gamma.logpdf(yp, a=alpha, scale=scale).sum())
                return val if math.isfinite(val) else 1e18

            best = None
            for init in ((0.5, 0.1), (-0.5, 0.4), (1.5, 0.2)):
                r = optimize.minimize(
                    nll_gamma, list(init), method="L-BFGS-B",
                    bounds=[(-4.5, 6.0), (0.0, 1.0)],
                )
                if best is None or r.fun < best.fun:
                    best = r
            return float(best.x[0]), float(best.x[1])
        else:
            # Shifted NB: W = Y - 1 >= 0 with mean m = mu_pos - 1 > 0
            m = np.maximum(mu_pos - 1.0, 0.05)
            w = np.maximum(np.round(y_pos) - 1.0, 0.0).astype(int)

            def nll_snb(p: np.ndarray) -> float:
                c0 = float(np.clip(p[0], -4.5, 6.0))
                c1 = float(np.clip(p[1], 0.0, 1.0))
                k = np.clip(np.exp(c0 + c1 * np.log(m)), 0.25, 250.0)
                pr = k / (k + m)
                val = -float(stats.nbinom.logpmf(w, k, pr).sum())
                return val if math.isfinite(val) else 1e18

            best = None
            for init in ((0.5, 0.1), (1.5, 0.2), (2.5, 0.0)):
                r = optimize.minimize(
                    nll_snb, list(init), method="L-BFGS-B",
                    bounds=[(-4.5, 6.0), (0.0, 1.0)],
                )
                if best is None or r.fun < best.fun:
                    best = r
            return float(best.x[0]), float(best.x[1])

    def _fit_hurdle_link(self, mu_pos_all: np.ndarray, y_bin: np.ndarray) -> None:
        """Fit monotonic pi(t) = sigmoid(gamma0 + gamma1 * log(t)) with gamma1 >= 0.05."""
        pos_rate = float(np.mean(y_bin))
        if pos_rate >= 0.998:
            self.has_zeros = False
            self.gamma0, self.gamma1 = 10.0, 0.0
            return
        self.has_zeros = True
        lt = np.log(np.maximum(mu_pos_all, 0.5))

        def nll(p: np.ndarray) -> float:
            g0, g1 = float(p[0]), float(p[1])
            z = np.clip(g0 + g1 * lt, -20.0, 20.0)
            pr = special.expit(z)
            pr = np.clip(pr, 1e-6, 1.0 - 1e-6)
            return float(-np.sum(y_bin * np.log(pr) + (1.0 - y_bin) * np.log(1.0 - pr)))

        r = optimize.minimize(
            nll, [0.0, 0.5], method="L-BFGS-B",
            bounds=[(-12.0, 12.0), (0.20, 6.0)],
        )
        self.gamma0, self.gamma1 = float(r.x[0]), float(r.x[1])

    def fit(self, X: np.ndarray, mu_base: np.ndarray, y: np.ndarray) -> "HurdleDistModel":
        X_arr = np.asarray(X, dtype=float)
        y_arr = np.asarray(y, dtype=float)
        y_bin = (y_arr > 0.0).astype(int)

        # Part 1: Hurdle probability P(Y > 0 | X)
        n_pos = int(y_bin.sum())
        n_neg = len(y_bin) - n_pos
        if n_neg < 5 or n_pos < 5:
            self.clf = None
            self.const_pi = float(np.clip((n_pos + 1.0) / (len(y_bin) + 2.0), 0.01, 0.999))
        else:
            self.const_pi = None
            self.clf = Pipeline([
                ("imp", SimpleImputer(strategy="median")),
                ("sc", StandardScaler()),
                ("lr", LogisticRegression(C=self.clf_c, max_iter=1000, solver="lbfgs")),
            ])
            self.clf.fit(X_arr, y_bin)

        # Part 2: Positive severity model (strictly on Y > 0 rows)
        pos_mask = y_arr > 0.0
        X_pos = X_arr[pos_mask]
        y_pos = y_arr[pos_mask]

        if self.is_yardage:
            y_fit = np.maximum(y_pos, 0.5)
            alpha_use = self.reg_alpha if self.reg_alpha is not None else self._select_glm_alpha(X_pos, y_fit, is_gamma=True)
            self.reg = Pipeline([
                ("imp", SimpleImputer(strategy="median")),
                ("sc", StandardScaler()),
                ("gam", GammaRegressor(alpha=alpha_use, max_iter=1000)),
            ])
            self.reg.fit(X_pos, y_fit)
            mu_pos_tr = np.maximum(self.reg.predict(X_pos), 0.5)
            mu_pos_all = np.maximum(self.reg.predict(X_arr), 0.5)
        else:
            y_shift = np.maximum(np.round(y_pos) - 1.0, 0.0)
            alpha_use = self.reg_alpha if self.reg_alpha is not None else self._select_glm_alpha(X_pos, y_shift, is_gamma=False)
            self.reg = Pipeline([
                ("imp", SimpleImputer(strategy="median")),
                ("sc", StandardScaler()),
                ("pois", PoissonRegressor(alpha=alpha_use, max_iter=1000)),
            ])
            self.reg.fit(X_pos, y_shift)
            mu_pos_tr = 1.0 + np.maximum(self.reg.predict(X_pos), 0.05)
            mu_pos_all = 1.0 + np.maximum(self.reg.predict(X_arr), 0.05)

        self.c0, self.c1 = self._fit_positive_shape(mu_pos_tr, y_pos)
        self._fit_hurdle_link(mu_pos_all, y_bin)
        return self

    def _select_glm_alpha(self, X_pos: np.ndarray, y_fit: np.ndarray, is_gamma: bool) -> float:
        """Select GLM L2 penalty strictly on training rows via deterministic 4-fold chronological split."""
        n = len(y_fit)
        grid = (0.005, 0.02, 0.08, 0.25) if is_gamma else (0.01, 0.05, 0.20, 0.60)
        if n < 40:
            return grid[1]
        k_folds = 4
        fold_idx = np.arange(n) % k_folds
        best_a, best_loss = grid[1], float("inf")
        for a_try in grid:
            losses = []
            for f in range(k_folds):
                va = fold_idx == f
                tr = ~va
                est = GammaRegressor(alpha=a_try, max_iter=500) if is_gamma else PoissonRegressor(alpha=a_try, max_iter=500)
                pipe = Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler()), ("m", est)])
                pipe.fit(X_pos[tr], y_fit[tr])
                pred = np.maximum(pipe.predict(X_pos[va]), 1e-4)
                if is_gamma:
                    # Gamma deviance
                    yv = y_fit[va]
                    dev = 2.0 * (np.log(pred / yv) + yv / pred - 1.0)
                else:
                    yv = y_fit[va]
                    dev = 2.0 * (np.where(yv > 0, yv * np.log(np.maximum(yv, 1e-9) / pred), 0.0) - (yv - pred))
                losses.append(float(np.mean(dev)))
            avg_l = float(np.mean(losses))
            if math.isfinite(avg_l) and avg_l < best_loss:
                best_loss = avg_l
                best_a = a_try
        return best_a

    def predict_parts(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Return (pi = P(Y > 0 | X), mu_pos = E[Y | Y > 0, X])."""
        X_arr = np.asarray(X, dtype=float)
        if self.clf is not None:
            pi = np.clip(self.clf.predict_proba(X_arr)[:, 1], 1e-4, 1.0 - 1e-4)
        else:
            pi = np.full(len(X_arr), self.const_pi if self.const_pi is not None else 0.99, dtype=float)

        assert self.reg is not None
        if self.is_yardage:
            mu_pos = np.clip(self.reg.predict(X_arr), 0.5, 650.0)
        else:
            mu_pos = 1.0 + np.clip(self.reg.predict(X_arr), 0.05, 60.0)
        return pi, mu_pos

    def predict_mean(self, X: np.ndarray, mu_base: np.ndarray) -> np.ndarray:
        pi, mu_pos = self.predict_parts(X)
        return pi * mu_pos

    def _pos_cdf(self, line: np.ndarray, mu_pos: np.ndarray) -> np.ndarray:
        """Conditional CDF F(L | Y > 0) for L > 0."""
        if self.is_yardage:
            alpha = self._shape_or_k(mu_pos)
            scale = mu_pos / alpha
            return np.clip(stats.gamma.cdf(line, a=alpha, scale=scale), 0.0, 1.0)
        else:
            # Shifted NB on {1, 2, ...}: P(Y <= L | Y >= 1) = P(W <= floor(L) - 1)
            m = np.maximum(mu_pos - 1.0, 0.05)
            k = self._shape_or_k(m)
            pr = k / (k + m)
            n_w = np.floor(line) - 1.0
            return np.where(n_w < 0.0, 0.0, np.clip(stats.nbinom.cdf(n_w, k, pr), 0.0, 1.0))

    def cdf(self, X: np.ndarray, mu_base: np.ndarray, line: np.ndarray | float) -> np.ndarray:
        pi, mu_pos = self.predict_parts(X)
        ln = np.broadcast_to(np.asarray(line, dtype=float), pi.shape)
        f_pos = self._pos_cdf(np.maximum(ln, 0.0), mu_pos)
        out = np.where(ln < 0.0, 0.0, np.where(ln == 0.0, 1.0 - pi, (1.0 - pi) + pi * f_pos))
        return np.clip(out, 0.0, 1.0)

    def quantiles(self, X: np.ndarray, mu_base: np.ndarray, qs: np.ndarray = QUANTILES) -> np.ndarray:
        pi, mu_pos = self.predict_parts(X)
        cols: List[np.ndarray] = []
        if self.is_yardage:
            alpha = self._shape_or_k(mu_pos)
            scale = mu_pos / alpha
            for q in qs:
                q_cond = (q - (1.0 - pi)) / np.maximum(pi, 1e-6)
                val = np.where(
                    q <= (1.0 - pi),
                    0.0,
                    stats.gamma.ppf(np.clip(q_cond, 1e-9, 1.0 - 1e-9), a=alpha, scale=scale),
                )
                cols.append(np.maximum(val, 0.0))
        else:
            m = np.maximum(mu_pos - 1.0, 0.05)
            k = self._shape_or_k(m)
            pr = k / (k + m)
            for q in qs:
                q_cond = (q - (1.0 - pi)) / np.maximum(pi, 1e-6)
                val = np.where(
                    q <= (1.0 - pi),
                    0.0,
                    1.0 + stats.nbinom.ppf(np.clip(q_cond, 1e-9, 1.0 - 1e-9), k, pr),
                )
                cols.append(np.maximum(val, 0.0))
        return np.column_stack(cols)

    def _prob_over_from_t(self, t: float, line: float, pi_fixed: Optional[float] = None) -> float:
        """Exact P(Y > line) parameterized by positive-conditional mean t = mu_+."""
        if line < 0.0:
            return 1.0
        pi = float(np.clip(pi_fixed, 1e-6, 1.0)) if pi_fixed is not None else self._pi_from_t(t)
        if line == 0.0:
            return pi
        if self.is_yardage:
            t_eff = max(t, 1e-6)
            alpha = float(self._shape_or_k(t_eff))
            scale = t_eff / alpha
            surv = float(stats.gamma.sf(line, a=alpha, scale=scale))
            return float(np.clip(pi * surv, 0.0, 1.0))
        else:
            n_w = math.floor(line) - 1
            if n_w < 0:
                return pi
            m = max(t - 1.0, 1e-6)
            k = float(self._shape_or_k(m))
            pr = k / (k + m)
            surv = float(1.0 - stats.nbinom.cdf(n_w, k, pr))
            return float(np.clip(pi * surv, 0.0, 1.0))

    def _t_from_unconditional_mean(self, mu: float, pi_fixed: Optional[float] = None) -> float:
        """Invert strictly increasing mu = pi(t) * t to recover positive mean t."""
        mu_eff = max(float(mu), 1e-6)
        if pi_fixed is not None:
            t_val = mu_eff / max(float(pi_fixed), 1e-6)
            return max(t_val, 1.0 + 1e-6) if not self.is_yardage else max(t_val, 1e-6)
        if not self.has_zeros:
            return max(mu_eff, 1.0 + 1e-6) if not self.is_yardage else mu_eff
        lo = 1.0 + 1e-7 if not self.is_yardage else 1e-7
        if self._pi_from_t(lo) * lo >= mu_eff:
            return lo
        hi = max(mu_eff * 2.0 + 10.0, 20.0)
        while self._pi_from_t(hi) * hi < mu_eff and hi < 1e7:
            hi *= 2.0
        return float(optimize.brentq(lambda t: self._pi_from_t(t) * t - mu_eff, lo, hi, xtol=1e-11, rtol=1e-11))

    def prob_over_at_mean(self, mu: float, line: float, pi: Optional[float] = None, **kwargs: Any) -> float:
        """Exact P(Y > line) given unconditional mean mu (and optional fixed hurdle pi)."""
        t = self._t_from_unconditional_mean(mu, pi_fixed=pi)
        return self._prob_over_from_t(t, line, pi_fixed=pi)

    def implied_mean(self, line: float, p_over: float, pi: Optional[float] = None, **kwargs: Any) -> float:
        """Exact monotonic inverse: find unconditional mean mu such that P(Y > line | mu) == p_over."""
        if line < 0.0:
            return 0.05
        p_t = float(np.clip(p_over, 1e-6, 1.0 - 1e-6))
        if pi is not None:
            pi_f = float(np.clip(pi, 1e-4, 1.0))
            if p_t >= pi_f:
                # Impossible under fixed pi < p_over; fall back to market hurdle link
                pi_use: Optional[float] = None
            else:
                pi_use = pi_f
        else:
            pi_use = None

        lo = (1.0 + 1e-7) if not self.is_yardage else 1e-7
        hi = max(8.0 * max(line, 1.0) + 40.0, 50.0)
        if self._prob_over_from_t(lo, line, pi_fixed=pi_use) >= p_t:
            t_star = lo
        else:
            while self._prob_over_from_t(hi, line, pi_fixed=pi_use) < p_t and hi < 1e12:
                hi *= 2.0
            if self._prob_over_from_t(hi, line, pi_fixed=pi_use) < p_t:
                t_star = hi
            else:
                t_star = float(optimize.brentq(
                    lambda t: self._prob_over_from_t(t, line, pi_fixed=pi_use) - p_t,
                    lo, hi, xtol=1e-11, rtol=1e-11,
                ))
        pi_at = pi_use if pi_use is not None else self._pi_from_t(t_star)
        return float(pi_at * t_star)


class MultiQuantileGBDTModel(BaseDistModel):
    """Model 3 (D2): Multi-Quantile HistGradientBoostingRegressor with non-crossing CDF & tail extrapolation."""

    name = "D2 MQ-GBDT"

    def __init__(
        self,
        market: str,
        quantiles: np.ndarray = QUANTILES,
        max_iter: int = 120,
        max_depth: int = 3,
        learning_rate: float = 0.04,
        l2_regularization: float = 5.0,
        random_state: int = 42,
    ):
        self.market = market
        self.qs = np.asarray(quantiles, dtype=float)
        self.max_iter = max_iter
        self.max_depth = max_depth
        self.learning_rate = learning_rate
        self.l2_regularization = l2_regularization
        self.random_state = random_state
        self.models: List[HistGradientBoostingRegressor] = []
        self.ref_profile: np.ndarray = np.linspace(0.2, 2.0, len(self.qs))
        self.min_tail_scale: float = 1.0 if market in YARDAGE_MARKETS else 0.5

    def fit(self, X: np.ndarray, mu_base: np.ndarray, y: np.ndarray) -> "MultiQuantileGBDTModel":
        X_arr = np.asarray(X, dtype=float)
        y_arr = np.maximum(np.asarray(y, dtype=float), 0.0)
        n = len(y_arr)
        min_leaf = min(40, max(12, n // 20))
        use_es = n >= 200
        self.models = []
        for q in self.qs:
            est = HistGradientBoostingRegressor(
                loss="quantile",
                quantile=float(q),
                max_iter=self.max_iter,
                max_depth=self.max_depth,
                max_leaf_nodes=12,
                min_samples_leaf=min_leaf,
                learning_rate=self.learning_rate,
                l2_regularization=self.l2_regularization,
                early_stopping=use_es,
                validation_fraction=0.15 if use_es else None,
                n_iter_no_change=12,
                random_state=self.random_state,
            )
            est.fit(X_arr, y_arr)
            self.models.append(est)

        # Normalized canonical quantile shape profile from training set (for market-level implied_mean)
        q_tr = self.quantiles(X_arr, mu_base)
        means_tr = self._means_from_q(q_tr)
        valid = means_tr > 0.5
        if valid.any():
            prof = np.median(q_tr[valid] / means_tr[valid, None], axis=0)
            prof = np.sort(np.maximum(prof, 0.0))
            if prof[-1] <= 0.1:
                prof = np.linspace(0.2, 2.0, len(self.qs))
            self.ref_profile = prof / max(self._mean_of_single_q(prof), 1e-6)
        return self

    def quantiles(self, X: np.ndarray, mu_base: np.ndarray, qs: np.ndarray = QUANTILES) -> np.ndarray:
        """Predict quantiles with exact sort/isotonic rearrangement guaranteeing non-crossing."""
        X_arr = np.asarray(X, dtype=float)
        raw = np.column_stack([m.predict(X_arr) for m in self.models])
        # Non-negativity + isotonic rearrangement (exact L2 projection on uniform quantile grid)
        q_sorted = np.sort(np.maximum(raw, 0.0), axis=1)
        if np.array_equal(qs, self.qs):
            return q_sorted
        # Interpolate if caller asks for a different quantile vector
        out = np.empty((len(X_arr), len(qs)), dtype=float)
        for i in range(len(X_arr)):
            out[i] = np.interp(qs, self.qs, q_sorted[i])
        return np.sort(np.maximum(out, 0.0), axis=1)

    def _tail_rate(self, q_row: np.ndarray) -> float:
        """Scale-invariant exponential decay rate lambda for L > q_90, anchored to (q_70, q_90)."""
        span_70_90 = float(q_row[-1] - q_row[-3])  # q90 - q70
        span_50_90 = float(q_row[-1] - q_row[len(q_row) // 2])
        span = max(span_70_90, 0.5 * span_50_90, 0.15 * max(float(q_row[-1]), 0.0), 1e-3)
        # Survival drops from 0.30 at q70 to 0.10 at q90 => ratio = 3.0
        return math.log(3.0) / span

    def _mean_of_single_q(self, q_row: np.ndarray) -> float:
        """Expectation E[Y] integrated over piecewise-linear quantile curve + exponential upper tail."""
        # Lower tail [0, 0.10]: linear from 0 to q10
        area = 0.5 * self.qs[0] * q_row[0]
        # Interior [0.10, 0.90]: trapezoidal rule
        area += float(np.trapezoid(q_row, self.qs)) if hasattr(np, "trapezoid") else float(np.trapz(q_row, self.qs))
        # Upper tail [0.90, 1.0]: exponential tail E[Y | Y > q90] = q90 + 1 / lambda
        lam = self._tail_rate(q_row)
        area += (1.0 - self.qs[-1]) * (q_row[-1] + 1.0 / lam)
        return max(float(area), 0.0)

    def _means_from_q(self, q_mat: np.ndarray) -> np.ndarray:
        return np.array([self._mean_of_single_q(row) for row in q_mat], dtype=float)

    def predict_mean(self, X: np.ndarray, mu_base: np.ndarray) -> np.ndarray:
        q_mat = self.quantiles(X, mu_base)
        return self._means_from_q(q_mat)

    def _single_cdf(self, q_row: np.ndarray, line: float) -> float:
        """Right-continuous CDF F(line) from rearranged quantiles with smooth tail extrapolation."""
        if line < 0.0:
            return 0.0
        # Handle point mass at 0 when lowest quantile(s) == 0
        if line == 0.0:
            zeros = np.where(q_row <= 0.0)[0]
            return float(self.qs[zeros[-1]]) if len(zeros) else 0.0
        if line < q_row[0]:
            # Smooth lower tail from (0, 0) to (q10, 0.10)
            return float(self.qs[0] * (line / max(q_row[0], 1e-9)))
        if line >= q_row[-1]:
            if q_row[-1] <= 0.0:
                lam = math.log(3.0) / self.min_tail_scale
                return float(np.clip(1.0 - (1.0 - self.qs[-1]) * math.exp(-lam * line), 0.0, 1.0))
            lam = self._tail_rate(q_row)
            surv = (1.0 - self.qs[-1]) * math.exp(-lam * (line - q_row[-1]))
            return float(np.clip(1.0 - surv, 0.0, 1.0))
        # Interior: right-continuous piecewise linear interpolation across possibly flat knots
        idx_hi = int(np.searchsorted(q_row, line, side="right"))
        if idx_hi <= 0:
            return float(self.qs[0])
        if idx_hi >= len(q_row):
            return float(self.qs[-1])
        q_lo = q_row[idx_hi - 1]
        q_hi = q_row[idx_hi]
        tau_lo = self.qs[idx_hi - 1]
        tau_hi = self.qs[idx_hi]
        if q_hi <= q_lo + 1e-12:
            return float(tau_hi)
        frac = (line - q_lo) / (q_hi - q_lo)
        return float(np.clip(tau_lo + frac * (tau_hi - tau_lo), 0.0, 1.0))

    def cdf(self, X: np.ndarray, mu_base: np.ndarray, line: np.ndarray | float) -> np.ndarray:
        q_mat = self.quantiles(X, mu_base)
        ln = np.broadcast_to(np.asarray(line, dtype=float), (len(q_mat),))
        out = np.array([self._single_cdf(q_mat[i], float(ln[i])) for i in range(len(q_mat))], dtype=float)
        return np.clip(out, 0.0, 1.0)

    def prob_over_at_mean(self, mu: float, line: float, q_profile: Optional[np.ndarray] = None, **kwargs: Any) -> float:
        """Evaluate P(Y > line) for a scaled quantile profile with unconditional mean mu."""
        prof = self.ref_profile if q_profile is None else np.asarray(q_profile, dtype=float)
        base_m = max(self._mean_of_single_q(prof), 1e-6)
        scaled = prof * (max(float(mu), 1e-6) / base_m)
        return float(np.clip(1.0 - self._single_cdf(scaled, line), 0.0, 1.0))

    def implied_mean(self, line: float, p_over: float, q_profile: Optional[np.ndarray] = None, **kwargs: Any) -> float:
        """Monotonic scale-inversion of the quantile profile to match P(Y > line) == p_over."""
        if line < 0.0:
            return 0.05
        p_t = float(np.clip(p_over, 1e-5, 1.0 - 1e-5))
        prof = self.ref_profile if q_profile is None else np.asarray(q_profile, dtype=float)
        # Check max achievable survival if ref_profile has point mass at 0
        max_surv = 1.0 - self._single_cdf(prof, 0.0)
        if p_t >= max_surv - 1e-5:
            p_t = max(max_surv - 1e-4, 0.05)
        lo, hi = 1e-4, max(8.0 * max(line, 1.0) + 40.0, 50.0)
        while self.prob_over_at_mean(hi, line, q_profile=prof) < p_t and hi < 1e6:
            hi *= 2.0
        if self.prob_over_at_mean(lo, line, q_profile=prof) >= p_t:
            return lo
        return float(optimize.brentq(
            lambda m: self.prob_over_at_mean(m, line, q_profile=prof) - p_t,
            lo, hi, xtol=1e-9, rtol=1e-9,
        ))


# ---------------------------------------------------------------------------
# Walk-Forward Evaluation & Pre-Registered Pass Rule
# ---------------------------------------------------------------------------

def _attach_eval_lines(
    df_sub: pd.DataFrame,
    mkt: str,
    close_df: pd.DataFrame,
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, str]:
    """Build evaluation (row_idx, line, p_mkt, y_actual, week_cluster) arrays.

    Uses matched closing lines when close_df has >= 20 matches; otherwise constructs
    deterministic, model-independent median-anchored prop lines from mu_base.
    """
    col = STATS[mkt][0]
    y_all = df_sub[col].values.astype(float)
    mu_base_all = df_sub["mu_base_" + mkt].values.astype(float)
    wks_all = (df_sub["season"].astype(str) + "_W" + df_sub["week"].astype(str)).values

    if close_df is not None and not close_df.empty:
        c_mkt = close_df[close_df["mkt"] == mkt]
        if not c_mkt.empty:
            by_pid = {
                (str(r.game_id), str(r.player_id)): (float(r.line), float(r.p_mkt))
                for r in c_mkt.itertuples() if r.game_id and r.player_id
            }
            by_name = {
                (str(r.game_id), str(r.kname)): (float(r.line), float(r.p_mkt))
                for r in c_mkt.itertuples() if r.game_id and r.kname
            }
            by_wk_name = {
                (int(r.season), int(r.week), str(r.kname)): (float(r.line), float(r.p_mkt))
                for r in c_mkt.itertuples() if r.season > 0 and r.week > 0 and r.kname
            }
            idxs, lines, pmkt_l = [], [], []
            for i, r in enumerate(df_sub.itertuples()):
                hit = (
                    by_pid.get((str(r.game_id), str(r.player_id)))
                    or by_name.get((str(r.game_id), str(r.kname)))
                    or by_wk_name.get((int(r.season), int(r.week), str(r.kname)))
                )
                if hit is not None:
                    idxs.append(i)
                    lines.append(hit[0])
                    pmkt_l.append(hit[1])
            if len(idxs) >= 20:
                idx_arr = np.array(idxs, dtype=int)
                return (
                    idx_arr,
                    np.array(lines, dtype=float),
                    np.array(pmkt_l, dtype=float),
                    y_all[idx_arr],
                    wks_all[idx_arr],
                    "closing",
                )

    # Synthetic median-anchored half-point prop lines (strictly identical across all 4 models)
    # Anchor factor reflects realistic NFL median/mean ratio (~0.85 yardage, ~0.90 counts)
    med_anchor = 0.85 if mkt in YARDAGE_MARKETS else 0.90
    idxs_list: List[np.ndarray] = []
    lines_list: List[np.ndarray] = []
    for off in SYNTH_EVAL_OFFSETS:
        ln = np.maximum(np.floor(mu_base_all * med_anchor * (1.0 + off)), 0.0) + 0.5
        idxs_list.append(np.arange(len(df_sub), dtype=int))
        lines_list.append(ln)
    idx_arr = np.concatenate(idxs_list)
    line_arr = np.concatenate(lines_list)
    pmkt_arr = np.full(len(idx_arr), 0.50, dtype=float)
    return idx_arr, line_arr, pmkt_arr, y_all[idx_arr], wks_all[idx_arr], "synthetic"


def _evaluate_model_on_split(
    model: BaseDistModel,
    X_te: np.ndarray,
    mu_base_te: np.ndarray,
    y_te: np.ndarray,
    idx_arr: np.ndarray,
    line_arr: np.ndarray,
    pmkt_arr: np.ndarray,
    y_line: np.ndarray,
    wks_line: np.ndarray,
    base_ll_vec: Optional[np.ndarray] = None,
) -> Tuple[Dict[str, Any], np.ndarray]:
    """Compute full distributional metrics + implied_mean round-trip & distortion checks."""
    # Per-row quantiles and mean
    q_mat = model.quantiles(X_te, mu_base_te, QUANTILES)
    mu_pred = model.predict_mean(X_te, mu_base_te)
    q10 = q_mat[:, 0]
    q50 = q_mat[:, 4]
    q90 = q_mat[:, 8]

    # Evaluate probabilities at prop lines (handle integer line push adjustment cleanly)
    X_ln = X_te[idx_arr]
    mu_b_ln = mu_base_te[idx_arr]
    p_over = model.prob_over(X_ln, mu_b_ln, line_arr)
    is_int = (line_arr == np.floor(line_arr))
    if np.any(is_int):
        # Exclude pushes for integer lines (matching daily.py settled bet probability)
        p_under = model.cdf(X_ln, mu_b_ln, line_arr - 1e-6)
        p_settled = np.where(is_int, p_over / np.maximum(p_over + p_under, 1e-9), p_over)
        keep = ~(is_int & (y_line == line_arr))
    else:
        p_settled = p_over
        keep = np.ones(len(line_arr), dtype=bool)

    p_clip = np.clip(p_settled[keep], 1e-4, 1.0 - 1e-4)
    hit = (y_line[keep] > line_arr[keep]).astype(float)
    ll_vec = -(hit * np.log(p_clip) + (1.0 - hit) * np.log(1.0 - p_clip))
    brier = float(np.mean((p_clip - hit) ** 2))

    # Week-clustered t-stat vs Baseline NB
    if base_ll_vec is not None and len(base_ll_vec) == len(ll_vec):
        diff_ll, se_ll, t_ll = cluster_tstat(base_ll_vec - ll_vec, wks_line[keep])
    else:
        diff_ll, se_ll, t_ll = 0.0, 0.0, 0.0

    # Quantile-based metrics
    pinball = pinball_loss_matrix(y_te, q_mat, QUANTILES)
    crps = crps_from_quantiles(y_te, q_mat, QUANTILES)
    over_med = float(np.mean(y_te > q50))
    cover80 = float(np.mean((y_te >= q10) & (y_te <= q90)))
    mae = float(np.mean(np.abs(y_te - mu_pred)))
    bias = float(np.mean(y_te - mu_pred))

    # implied_mean() round-trip check & empirical distortion check
    # For distortion: evaluate at the center/closing lines (for synthetic, use the offset=0 lines)
    n_rows = len(y_te)
    if len(line_arr) == n_rows * len(SYNTH_EVAL_OFFSETS):
        # Center slice (offset == 0.0 -> index 2 of 5)
        c0 = 2 * n_rows
        c1 = 3 * n_rows
        d_lines = line_arr[c0:c1]
        d_pmkt = pmkt_arr[c0:c1]
        d_y = y_line[c0:c1]
        # Empirical fair over rate at these lines (for synthetic, actual empirical hit rate)
        emp_fair = float(np.clip(np.mean(d_y > d_lines), 0.15, 0.85))
        d_p_eval = np.full(len(d_lines), emp_fair, dtype=float)
    else:
        d_lines = line_arr
        d_pmkt = pmkt_arr
        d_y = y_line
        d_p_eval = d_pmkt

    # Subsample up to 250 lines evenly for fast exact brentq inversion
    step = max(1, len(d_lines) // 250)
    sub_l = d_lines[::step]
    sub_p = d_p_eval[::step]
    sub_y = d_y[::step]

    imp_means = np.array([model.implied_mean(float(ln), float(pv)) for ln, pv in zip(sub_l, sub_p)], dtype=float)
    # Round-trip check at p=0.50 on representative lines
    rt_lines = np.unique(np.quantile(sub_l, [0.15, 0.35, 0.50, 0.65, 0.85]))
    rt_errs = []
    for ln in rt_lines:
        im50 = model.implied_mean(float(ln), 0.50)
        p_back = model.prob_over_at_mean(im50, float(ln))
        rt_errs.append(abs(p_back - 0.50))
    rt_max_err = float(max(rt_errs)) if rt_errs else 0.0

    # Holdout hit rate where model prices p_over near 0.50 (within [0.45, 0.55])
    near50 = (p_clip >= 0.45) & (p_clip <= 0.55)
    hit_at_50 = float(np.mean(hit[near50])) if near50.sum() >= 10 else float("nan")

    imp_distortion = float(abs(np.mean(imp_means) - np.mean(sub_y)))
    imp_signed_bias = float(np.mean(imp_means) - np.mean(sub_y))

    metrics = dict(
        n_rows=int(n_rows),
        n_lines=int(keep.sum()),
        logloss=float(np.mean(ll_vec)),
        ll_gain=float(diff_ll),
        ll_tstat=float(t_ll),
        brier=brier,
        pinball=pinball,
        crps=crps,
        over_median=over_med,
        cover80=cover80,
        mae=mae,
        bias=bias,
        rt_max_err=rt_max_err,
        imp_distortion=imp_distortion,
        imp_signed_bias=imp_signed_bias,
        hit_at_50=hit_at_50,
    )
    return metrics, ll_vec


def run_benchmark(
    full_df: pd.DataFrame,
    close_df: Optional[pd.DataFrame] = None,
    train_max_season: int = 2024,
    eval_seasons: Sequence[int] = (2025, 2026),
    markets: Sequence[str] = MARKETS,
    gbdt_max_iter: int = 120,
) -> Dict[str, Any]:
    """Fit all 4 models on train (<= 2024) and evaluate out-of-sample on 2025 and 2026."""
    if close_df is None:
        close_df = pd.DataFrame()

    results: Dict[str, Any] = {
        "markets": {},
        "eval_seasons": list(eval_seasons),
        "models": ["Baseline NB", "D1 Hurdle", "D2 MQ-GBDT", "D3 Line-NB"],
        "verdicts": {},
    }

    for mkt in markets:
        col, fcol, mn = STATS[mkt]
        feat_cols = [c for c in UPG_FEATURES_BY_MKT[mkt] if c in full_df.columns]
        elig = full_df[fcol] >= mn
        if mkt == "pass_yds":
            elig = elig & (full_df["pos"] == "QB")

        tr_df = full_df[full_df["is_train"] & elig]
        if len(tr_df) < 30:
            continue

        X_tr = tr_df[feat_cols].values.astype(float)
        mu_tr = tr_df["mu_base_" + mkt].values.astype(float)
        y_tr = tr_df[col].values.astype(float)

        models: List[BaseDistModel] = [
            BaselineNBModel(mkt),
            HurdleDistModel(mkt),
            MultiQuantileGBDTModel(mkt, max_iter=gbdt_max_iter),
            LineCalibratedNBModel(mkt),
        ]
        for mdl in models:
            mdl.fit(X_tr, mu_tr, y_tr)

        mkt_res: Dict[str, Any] = {"seasons": {}, "params": {}}
        mkt_res["params"]["Baseline NB"] = {"a": round(models[0].a, 3), "b": round(models[0].b, 3)}
        mkt_res["params"]["D3 Line-NB"] = {"a": round(models[3].a, 3), "b": round(models[3].b, 3)}
        mkt_res["params"]["D1 Hurdle"] = {
            "family": "Hurdle-Gamma" if mkt in YARDAGE_MARKETS else "Hurdle-ShiftedNB",
            "c0": round(models[1].c0, 3),
            "c1": round(models[1].c1, 3),
        }

        for se in eval_seasons:
            te_df = full_df[(full_df["season"] == se) & elig]
            if len(te_df) < 10:
                continue
            X_te = te_df[feat_cols].values.astype(float)
            mu_te = te_df["mu_base_" + mkt].values.astype(float)
            y_te = te_df[col].values.astype(float)

            idx_arr, line_arr, pmkt_arr, y_line, wks_line, line_src = _attach_eval_lines(te_df, mkt, close_df)

            se_res: Dict[str, Any] = {"line_source": line_src, "models": {}}
            base_m, base_ll_vec = _evaluate_model_on_split(
                models[0], X_te, mu_te, y_te, idx_arr, line_arr, pmkt_arr, y_line, wks_line, base_ll_vec=None
            )
            base_m["dist_reduction_pct"] = 0.0
            se_res["models"][models[0].name] = base_m

            for mdl in models[1:]:
                m_metrics, _ = _evaluate_model_on_split(
                    mdl, X_te, mu_te, y_te, idx_arr, line_arr, pmkt_arr, y_line, wks_line, base_ll_vec=base_ll_vec
                )
                base_dist = base_m["imp_distortion"]
                if base_dist > 1e-6:
                    m_metrics["dist_reduction_pct"] = float(100.0 * (1.0 - m_metrics["imp_distortion"] / base_dist))
                else:
                    m_metrics["dist_reduction_pct"] = 0.0
                se_res["models"][mdl.name] = m_metrics

            mkt_res["seasons"][int(se)] = se_res

        # Pre-registered PASS rule per candidate model for this market
        mkt_verdict: Dict[str, Dict[str, Any]] = {}
        for mname in ("D1 Hurdle", "D2 MQ-GBDT", "D3 Line-NB"):
            checks: Dict[str, Any] = {}
            ll_ok_all = True
            med_ok_all = True
            dist_ok_all = True
            present_seasons = 0
            for se in eval_seasons:
                sdat = mkt_res["seasons"].get(int(se))
                if not sdat:
                    continue
                present_seasons += 1
                mm = sdat["models"][mname]
                bm = sdat["models"]["Baseline NB"]
                ll_ok = mm["ll_tstat"] >= 2.0
                med_ok = abs(mm["over_median"] - 0.50) <= 0.02
                # Distortion check: >= 50% reduction (or already minimal distortion < 1.0 when base < 1.0)
                dist_ok = (mm["dist_reduction_pct"] >= 50.0) if bm["imp_distortion"] >= 1.0 else (mm["imp_distortion"] <= max(bm["imp_distortion"], 1.0))
                checks[int(se)] = {"ll_t_ge_2": ll_ok, "med_within_2pct": med_ok, "dist_red_50pct": dist_ok}
                ll_ok_all = ll_ok_all and ll_ok
                med_ok_all = med_ok_all and med_ok
                dist_ok_all = dist_ok_all and dist_ok
            passed = present_seasons == len(eval_seasons) and ll_ok_all and med_ok_all and dist_ok_all
            mkt_verdict[mname] = {
                "pass": passed,
                "ll_ok": ll_ok_all,
                "med_ok": med_ok_all,
                "dist_ok": dist_ok_all,
                "by_season": checks,
            }
        mkt_res["verdicts"] = mkt_verdict
        results["markets"][mkt] = mkt_res

    return results


def format_markdown_report(results: Dict[str, Any]) -> str:
    """Format benchmark results into clean GitHub-Flavored Markdown (no em dashes, no emojis)."""
    lines: List[str] = []
    lines.append("# NFL Distributional Prop Benchmark Report")
    lines.append("")
    lines.append("Walk-forward protocol: fit strictly on 2023-2024 (post-warmup), scored out-of-sample on 2025 (val) and 2026 (holdout).")
    lines.append("Pre-registered PASS rule: beats Baseline NB on log-loss (week-clustered t >= 2.0) in both 2025 and 2026, median calibration within +/-2.0% of 50.0%, and implied_mean distortion reduced by >= 50%.")
    lines.append("")

    for mkt, mdat in results["markets"].items():
        lines.append(f"## Market: `{mkt}`")
        p_base = mdat["params"].get("Baseline NB", {})
        p_d1 = mdat["params"].get("D1 Hurdle", {})
        p_d3 = mdat["params"].get("D3 Line-NB", {})
        lines.append(
            f"Fitted params: Baseline NB (a={p_base.get('a')}, b={p_base.get('b')}), "
            f"D1 {p_d1.get('family')} (c0={p_d1.get('c0')}, c1={p_d1.get('c1')}), "
            f"D3 Line-NB (a={p_d3.get('a')}, b={p_d3.get('b')})."
        )
        lines.append("")

        for se in results["eval_seasons"]:
            sdat = mdat["seasons"].get(int(se))
            if not sdat:
                continue
            src = sdat["line_source"]
            lines.append(f"### Season {se} (lines: {src})")
            lines.append("")
            lines.append(
                "| Model | Rows | Lines scored | LogLoss | Delta LL | Week t | Brier | Pinball | CRPS | P(Y>Med) | Cov80 | ImpDist | DistRed | RT Err |"
            )
            lines.append(
                "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |"
            )
            for mname in results["models"]:
                m = sdat["models"].get(mname)
                if not m:
                    continue
                lines.append(
                    f"| {mname} | {m['n_rows']} | {m['n_lines']} | {m['logloss']:.4f} | {m['ll_gain']:+.4f} | {m['ll_tstat']:+.2f} "
                    f"| {m['brier']:.4f} | {m['pinball']:.3f} | {m['crps']:.3f} | {100.0 * m['over_median']:.1f}% "
                    f"| {100.0 * m['cover80']:.1f}% | {m['imp_distortion']:.2f} | {m['dist_reduction_pct']:+.1f}% | {m['rt_max_err']:.1e} |"
                )
            lines.append("")

        lines.append("### Pre-Registered PASS Rule")
        lines.append("")
        lines.append("| Candidate | LogLoss t>=2 (2025 & 2026) | Median 48-52% | ImpliedMean DistRed >=50% | Verdict |")
        lines.append("| :--- | :--- | :--- | :--- | :--- |")
        for mname, v in mdat["verdicts"].items():
            lines.append(
                f"| {mname} | {'PASS' if v['ll_ok'] else 'FAIL'} | {'PASS' if v['med_ok'] else 'FAIL'} "
                f"| {'PASS' if v['dist_ok'] else 'FAIL'} | **{'PASS' if v['pass'] else 'FAIL'}** |"
            )
        lines.append("")

    return "\n".join(lines)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if not args or args[0] in ("-h", "--help"):
        print("Usage: python3 nfl_dist_bt.py <nfl_public_dir> [<close_dir>]")
        return 1

    public_dir = args[0]
    close_dir = args[1] if len(args) > 1 else None

    data = load_public_data(public_dir)
    close_df = load_closing_lines(close_dir, data["games"])
    full_df, _ = build_walkforward_dataset(data, train_max_season=2024)
    results = run_benchmark(full_df, close_df=close_df, train_max_season=2024, eval_seasons=(2025, 2026))
    report = format_markdown_report(results)
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
