#!/usr/bin/env python3
"""Fair Line lab: Correlated NFL Same-Game Parlay (SGP) Copula Backtest (The Press).

READ ONLY. Prints aggregate Markdown tables only (never raw player names or rows),
saves nothing to the repository, logs no pick, and spends zero API credits.

Fits empirical Gaussian and Student-t copulas (with degrees of freedom `df` fitted via
exact profile log-likelihood over Kendall's-tau correlation) strictly walk-forward:
  - Train:    season <= 2024  -> Validate: season == 2025
  - Train:    season <= 2025  -> Holdout:  season == 2026

On 8-dimensional standardized game-level NFL residual vectors (per team-game):
  [QB_pass_yds, WR1_rec_yds, WR2_rec_yds, TE1_rec_yds,
   RB1_rush_yds, RB1_rec_yds, team_margin, game_total]

Evaluates 2-leg and 3-leg correlated SGP calibration (log-loss, Brier score, calibration
buckets, and alt-line tail stress tests) against naive leg independence (`prod p_i`).

Dependencies: pure numpy, pandas, scipy, pyarrow.

Usage:
  python3 nfl_copula_bt.py <data_dir> [--shrink 0.05] [--scramble-from 0]
"""

from __future__ import annotations

import argparse
import glob
import math
import os
import sys
from typing import Dict, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
from scipy import optimize, special, stats

DIMS: Tuple[str, ...] = (
    "QB_pass_yds",
    "WR1_rec_yds",
    "WR2_rec_yds",
    "TE1_rec_yds",
    "RB1_rush_yds",
    "RB1_rec_yds",
    "team_margin",
    "game_total",
)
DIM_IDX: Dict[str, int] = {d: i for i, d in enumerate(DIMS)}

NORM_TEAM: Dict[str, str] = {
    "OAK": "LV",
    "SD": "LAC",
    "STL": "LA",
    "LAR": "LA",
    "JAC": "JAX",
}

# Positional defaults (used only before enough prior games accumulate)
POS_PRIOR_MEAN: Dict[str, float] = {
    "QB_pass_yds": 225.0,
    "WR1_rec_yds": 62.0,
    "WR2_rec_yds": 38.0,
    "TE1_rec_yds": 36.0,
    "RB1_rush_yds": 58.0,
    "RB1_rec_yds": 20.0,
    "team_margin": 0.0,
    "game_total": 44.5,
}
POS_PRIOR_SD: Dict[str, float] = {
    "QB_pass_yds": 68.0,
    "WR1_rec_yds": 36.0,
    "WR2_rec_yds": 28.0,
    "TE1_rec_yds": 26.0,
    "RB1_rush_yds": 34.0,
    "RB1_rec_yds": 18.0,
    "team_margin": 13.5,
    "game_total": 13.5,
}
POS_MIN_SD: Dict[str, float] = {
    "QB_pass_yds": 40.0,
    "WR1_rec_yds": 20.0,
    "WR2_rec_yds": 15.0,
    "TE1_rec_yds": 15.0,
    "RB1_rush_yds": 18.0,
    "RB1_rec_yds": 10.0,
    "team_margin": 10.0,
    "game_total": 10.0,
}

# SGP stacks evaluated: (label, list of (dim_name, sign), filter_kind, n_legs)
# sign: +1 = Over / Cover (upper tail), -1 = Under / Fade (lower tail)
SGP_STACKS: Tuple[Tuple[str, Tuple[Tuple[str, int], ...], str, int], ...] = (
    ("Passing: QB pass_yds Over + WR1 rec_yds Over", (("QB_pass_yds", 1), ("WR1_rec_yds", 1)), "all", 2),
    ("Passing: QB pass_yds Over + WR2 rec_yds Over", (("QB_pass_yds", 1), ("WR2_rec_yds", 1)), "all", 2),
    ("Passing: QB pass_yds Over + TE1 rec_yds Over", (("QB_pass_yds", 1), ("TE1_rec_yds", 1)), "all", 2),
    ("Script: Favorite -spread + RB1 rush_yds Over", (("team_margin", 1), ("RB1_rush_yds", 1)), "fav", 2),
    ("Script: Underdog +spread + WR1 rec_yds Over", (("team_margin", 1), ("WR1_rec_yds", 1)), "dog", 2),
    ("Total: Game Over + QB pass_yds Over", (("game_total", 1), ("QB_pass_yds", 1)), "all", 2),
    ("3-Leg Pass: QB + WR1 + WR2 Over", (("QB_pass_yds", 1), ("WR1_rec_yds", 1), ("WR2_rec_yds", 1)), "all", 3),
    ("3-Leg Pass: QB + WR1 + TE1 Over", (("QB_pass_yds", 1), ("WR1_rec_yds", 1), ("TE1_rec_yds", 1)), "all", 3),
    ("3-Leg Total: Game Over + QB + WR1 Over", (("game_total", 1), ("QB_pass_yds", 1), ("WR1_rec_yds", 1)), "all", 3),
)


# ---------------------------------------------------------------------------
# Correlation shrinkage and nearest-PSD projection
# ---------------------------------------------------------------------------

def nearest_psd_corr(
    R: np.ndarray,
    shrink: float = 0.05,
    min_eig: float = 1e-4,
    max_iter: int = 50,
) -> np.ndarray:
    """Shrink a correlation matrix toward identity and project to the nearest strictly PD
    correlation matrix (symmetric, unit diagonal, min eigenvalue >= min_eig)."""
    A = np.asarray(R, dtype=float).copy()
    d = A.shape[0]
    if A.ndim != 2 or A.shape[0] != A.shape[1]:
        raise ValueError(f"Expected square matrix, got shape {A.shape}")
    if d == 0:
        return A
    A = np.where(np.isfinite(A), A, 0.0)
    A = 0.5 * (A + A.T)
    np.fill_diagonal(A, 1.0)
    np.clip(A, -0.999, 0.999, out=A)
    np.fill_diagonal(A, 1.0)

    shrink = float(np.clip(shrink, 0.0, 1.0))
    if shrink > 0.0:
        A = (1.0 - shrink) * A + shrink * np.eye(d)

    # Alternating spectral projection + unit diagonal rescaling (Higham-style)
    for _ in range(max_iter):
        eigvals, eigvecs = np.linalg.eigh(A)
        if eigvals[0] >= min_eig and np.allclose(np.diag(A), 1.0, atol=1e-10):
            break
        eigvals_clipped = np.maximum(eigvals, min_eig)
        A = (eigvecs * eigvals_clipped) @ eigvecs.T
        A = 0.5 * (A + A.T)
        diag_sqrt = np.sqrt(np.maximum(np.diag(A), 1e-12))
        A = A / np.outer(diag_sqrt, diag_sqrt)
        A = 0.5 * (A + A.T)
        np.fill_diagonal(A, 1.0)

    # Final safety guard if rescaling nudged min_eig just below min_eig
    eigvals = np.linalg.eigvalsh(A)
    if eigvals[0] < min_eig:
        lam = (min_eig - eigvals[0]) / (1.0 - eigvals[0] + 1e-12)
        lam = float(np.clip(lam + 1e-6, 0.0, 1.0))
        A = (1.0 - lam) * A + lam * np.eye(d)
        A = 0.5 * (A + A.T)
        np.fill_diagonal(A, 1.0)
    return A


def pairwise_pearson(X: np.ndarray, min_obs: int = 15) -> np.ndarray:
    """Pairwise-complete Pearson correlation matrix handling NaNs."""
    X = np.asarray(X, dtype=float)
    d = X.shape[1]
    R = np.eye(d, dtype=float)
    for i in range(d):
        xi = X[:, i]
        for j in range(i + 1, d):
            xj = X[:, j]
            m = np.isfinite(xi) & np.isfinite(xj)
            if int(m.sum()) < min_obs:
                r = 0.0
            else:
                a = xi[m] - xi[m].mean()
                b = xj[m] - xj[m].mean()
                denom = math.sqrt(float((a @ a) * (b @ b)))
                r = float((a @ b) / denom) if denom > 1e-12 else 0.0
            R[i, j] = R[j, i] = float(np.clip(r, -0.995, 0.995))
    return R


def pairwise_kendall_corr(U: np.ndarray, min_obs: int = 15) -> np.ndarray:
    """Elliptical copula correlation estimator via Kendall's tau: R_ij = sin(pi/2 * tau_ij)."""
    U = np.asarray(U, dtype=float)
    d = U.shape[1]
    R = np.eye(d, dtype=float)
    for i in range(d):
        ui = U[:, i]
        for j in range(i + 1, d):
            uj = U[:, j]
            m = np.isfinite(ui) & np.isfinite(uj)
            if int(m.sum()) < min_obs:
                r = 0.0
            else:
                tau = stats.kendalltau(ui[m], uj[m]).statistic
                r = math.sin(0.5 * math.pi * float(tau)) if np.isfinite(tau) else 0.0
            R[i, j] = R[j, i] = float(np.clip(r, -0.995, 0.995))
    return R


# ---------------------------------------------------------------------------
# Empirical marginal PIT (fitted strictly on training residuals)
# ---------------------------------------------------------------------------

class EmpiricalMarginal:
    """Smooth empirical CDF fitted on training standardized residuals."""

    def __init__(self, z_train: np.ndarray):
        v = np.asarray(z_train, dtype=float)
        v = v[np.isfinite(v)]
        if len(v) < 5:
            self.xs = np.array([-3.0, 0.0, 3.0], dtype=float)
            self.us = np.array([0.005, 0.5, 0.995], dtype=float)
            self.mean = 0.0
            self.sd = 1.0
        else:
            self.xs = np.sort(v)
            n = len(self.xs)
            # Weibull plotting positions in (0, 1)
            self.us = np.arange(1, n + 1, dtype=float) / (n + 1.0)
            self.mean = float(v.mean())
            self.sd = float(max(v.std(ddof=1), 1e-3))

    def cdf(self, z: np.ndarray | float) -> np.ndarray | float:
        scalar = np.ndim(z) == 0
        arr = np.atleast_1d(np.asarray(z, dtype=float))
        out = np.full_like(arr, np.nan, dtype=float)
        ok = np.isfinite(arr)
        if ok.any():
            vals = arr[ok]
            # Linear interpolation inside empirical support; Normal-tail blend outside
            u = np.interp(vals, self.xs, self.us)
            lo_mask = vals < self.xs[0]
            hi_mask = vals > self.xs[-1]
            if lo_mask.any():
                u_tail = stats.norm.cdf((vals[lo_mask] - self.mean) / self.sd)
                u[lo_mask] = np.minimum(self.us[0], np.maximum(u_tail, 1e-4))
            if hi_mask.any():
                u_tail = stats.norm.cdf((vals[hi_mask] - self.mean) / self.sd)
                u[hi_mask] = np.maximum(self.us[-1], np.minimum(u_tail, 1.0 - 1e-4))
            out[ok] = np.clip(u, 1e-4, 1.0 - 1e-4)
        return float(out[0]) if scalar else out


# ---------------------------------------------------------------------------
# Gaussian and Student-t Copulas
# ---------------------------------------------------------------------------

def _effective_corr(R_sub: np.ndarray, signs: Optional[Sequence[int]] = None) -> np.ndarray:
    R = np.asarray(R_sub, dtype=float)
    if signs is None:
        return R
    s = np.asarray(signs, dtype=float)
    return (s[:, None] * s[None, :]) * R


def joint_prob_gaussian(
    probs: Sequence[float],
    R_sub: np.ndarray,
    signs: Optional[Sequence[int]] = None,
) -> float:
    """Exact Gaussian copula joint hit probability for k legs.

    probs[j]: marginal probability that leg j hits.
    signs[j]: +1 for upper-tail event (Over / Cover), -1 for lower-tail event (Under).
    """
    p = np.clip(np.asarray(probs, dtype=float), 1e-6, 1.0 - 1e-6)
    k = len(p)
    if k == 1:
        return float(p[0])
    R_eff = _effective_corr(R_sub, signs)
    if np.allclose(R_eff, np.eye(k), atol=1e-12):
        return float(np.prod(p))
    a = stats.norm.ppf(p)
    val = stats.multivariate_normal.cdf(a, mean=np.zeros(k), cov=R_eff)
    return float(np.clip(val, 1e-6, 1.0 - 1e-6))


def joint_prob_t(
    probs: Sequence[float],
    R_sub: np.ndarray,
    df: float,
    signs: Optional[Sequence[int]] = None,
) -> float:
    """Student-t copula joint hit probability for k legs (deterministic QMC via SciPy).

    Converges to Gaussian copula as df -> inf.
    """
    p = np.clip(np.asarray(probs, dtype=float), 1e-6, 1.0 - 1e-6)
    k = len(p)
    if k == 1:
        return float(p[0])
    if df is None or (not np.isfinite(df)) or df >= 1e5:
        return joint_prob_gaussian(p, R_sub, signs=signs)
    R_eff = _effective_corr(R_sub, signs)
    a = stats.t.ppf(p, df=float(df))
    val = stats.multivariate_t.cdf(a, loc=np.zeros(k), shape=R_eff, df=float(df), random_state=0)
    return float(np.clip(val, 1e-6, 1.0 - 1e-6))


def tail_dependence_t(rho: float, df: float) -> float:
    """Analytic upper/lower tail dependence coefficient lambda(rho, df) of a bivariate Student-t copula."""
    if not np.isfinite(df) or df >= 1e5:
        return 0.0 if rho < 1.0 else 1.0
    rho = float(np.clip(rho, -0.9999, 0.9999))
    arg = -math.sqrt((df + 1.0) * (1.0 - rho) / (1.0 + rho))
    return float(2.0 * stats.t.cdf(arg, df=df + 1.0))


def _t_copula_loglik(U: np.ndarray, R: np.ndarray, df: float) -> float:
    """Exact Student-t copula log-likelihood across rows with >= 2 observed dimensions."""
    if df <= 2.05:
        return -1e18
    X = stats.t.ppf(np.clip(U, 1e-4, 1.0 - 1e-4), df=df)
    valid = np.isfinite(U)
    # Group rows by their missingness bitmask to cache Cholesky/logdet per observed subset
    patterns: Dict[Tuple[int, ...], List[int]] = {}
    for row_i in range(U.shape[0]):
        cols = tuple(np.flatnonzero(valid[row_i]).tolist())
        if len(cols) >= 2:
            patterns.setdefault(cols, []).append(row_i)

    ll = 0.0
    lg_half_nu = special.gammaln(0.5 * df)
    lg_half_nu1 = special.gammaln(0.5 * (df + 1.0))
    for cols, idxs in patterns.items():
        d = len(cols)
        sub_R = R[np.ix_(cols, cols)]
        sign, logdet = np.linalg.slogdet(sub_R)
        if sign <= 0:
            return -1e18
        R_inv = np.linalg.inv(sub_R)
        Xs = X[np.ix_(idxs, cols)]  # [m, d]
        quad = np.einsum("ij,jk,ik->i", Xs, R_inv, Xs)
        # Joint multivariate-t log-density minus sum of univariate-t log-densities
        c_joint = special.gammaln(0.5 * (df + d)) - lg_half_nu - 0.5 * logdet
        log_joint = c_joint - 0.5 * (df + d) * np.log1p(quad / df)
        c_marg = d * (lg_half_nu1 - lg_half_nu)
        log_marg = c_marg - 0.5 * (df + 1.0) * np.log1p((Xs * Xs) / df).sum(axis=1)
        ll += float(np.sum(log_joint - log_marg))
    return ll


def _gauss_copula_loglik(U: np.ndarray, R: np.ndarray) -> float:
    """Exact Gaussian copula log-likelihood across rows with >= 2 observed dimensions."""
    Z = stats.norm.ppf(np.clip(U, 1e-4, 1.0 - 1e-4))
    valid = np.isfinite(U)
    patterns: Dict[Tuple[int, ...], List[int]] = {}
    for row_i in range(U.shape[0]):
        cols = tuple(np.flatnonzero(valid[row_i]).tolist())
        if len(cols) >= 2:
            patterns.setdefault(cols, []).append(row_i)

    ll = 0.0
    for cols, idxs in patterns.items():
        d = len(cols)
        sub_R = R[np.ix_(cols, cols)]
        sign, logdet = np.linalg.slogdet(sub_R)
        if sign <= 0:
            return -1e18
        R_inv_minus_I = np.linalg.inv(sub_R) - np.eye(d)
        Zs = Z[np.ix_(idxs, cols)]
        quad = np.einsum("ij,jk,ik->i", Zs, R_inv_minus_I, Zs)
        ll += float(np.sum(-0.5 * logdet - 0.5 * quad))
    return ll


class GaussianCopula:
    """Empirical Gaussian copula with nearest-PSD correlation shrinkage."""

    def __init__(self, R: np.ndarray, loglik: float = 0.0):
        self.R = R
        self.loglik = loglik

    @classmethod
    def fit(cls, U: np.ndarray, shrink: float = 0.05) -> "GaussianCopula":
        Z = stats.norm.ppf(np.clip(U, 1e-4, 1.0 - 1e-4))
        R_raw = pairwise_pearson(Z)
        R = nearest_psd_corr(R_raw, shrink=shrink)
        ll = _gauss_copula_loglik(U, R)
        return cls(R=R, loglik=ll)

    def joint_prob(self, idxs: Sequence[int], probs: Sequence[float], signs: Sequence[int]) -> float:
        R_sub = self.R[np.ix_(idxs, idxs)]
        return joint_prob_gaussian(probs, R_sub, signs=signs)


class StudentTCopula:
    """Empirical Student-t copula: Kendall's-tau PSD correlation + profile-MLE df."""

    def __init__(self, R: np.ndarray, df: float, loglik: float = 0.0):
        self.R = R
        self.df = float(df)
        self.loglik = float(loglik)

    @classmethod
    def fit(
        cls,
        U: np.ndarray,
        shrink: float = 0.05,
        df_grid: Sequence[float] = (3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 14.0, 20.0, 35.0, 60.0),
    ) -> "StudentTCopula":
        R_raw = pairwise_kendall_corr(U)
        R = nearest_psd_corr(R_raw, shrink=shrink)
        scores = [(_t_copula_loglik(U, R, float(v)), float(v)) for v in df_grid]
        best_ll, best_df = max(scores, key=lambda x: x[0])
        best_idx = [x[1] for x in scores].index(best_df)
        lo = 2.2 if best_idx == 0 else df_grid[best_idx - 1]
        hi = 120.0 if best_idx == len(df_grid) - 1 else df_grid[best_idx + 1]
        res = optimize.minimize_scalar(
            lambda v: -_t_copula_loglik(U, R, float(v)),
            bounds=(float(lo), float(hi)),
            method="bounded",
            options={"xatol": 1e-2, "maxiter": 25},
        )
        if res.success and -float(res.fun) >= best_ll:
            best_df = float(res.x)
            best_ll = -float(res.fun)
        return cls(R=R, df=best_df, loglik=best_ll)

    def joint_prob(self, idxs: Sequence[int], probs: Sequence[float], signs: Sequence[int]) -> float:
        R_sub = self.R[np.ix_(idxs, idxs)]
        return joint_prob_t(probs, R_sub, df=self.df, signs=signs)


# ---------------------------------------------------------------------------
# Walk-forward game-level residual panel builder (zero lookahead)
# ---------------------------------------------------------------------------

def _pick_col(df: pd.DataFrame, candidates: Sequence[str]) -> Optional[str]:
    for c in candidates:
        if c in df.columns:
            return c
    return None


def load_nfl_datasets(data_dir: str) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Load games and player-week stats from a data directory with flexible nflverse filenames."""
    data_dir = data_dir.rstrip("/\\")
    game_path = None
    for name in ("games.csv", "nfl_games.csv"):
        cand = os.path.join(data_dir, name)
        if os.path.exists(cand):
            game_path = cand
            break
    if game_path is None:
        raise FileNotFoundError(f"No games.csv or nfl_games.csv found in {data_dir}")
    games = pd.read_csv(game_path, low_memory=False)

    pw_files = sorted(
        set(
            glob.glob(os.path.join(data_dir, "pw_*.csv"))
            + glob.glob(os.path.join(data_dir, "nfl_pw_*.csv"))
            + glob.glob(os.path.join(data_dir, "stats_player_week_*.csv"))
        )
    )
    if not pw_files:
        raise FileNotFoundError(f"No player-week CSV files (pw_*.csv / stats_player_week_*.csv) found in {data_dir}")
    pw = pd.concat([pd.read_csv(f, low_memory=False) for f in pw_files], ignore_index=True)

    # Normalize team codes and column names
    for col in ("home_team", "away_team"):
        if col in games.columns:
            games[col] = games[col].replace(NORM_TEAM)
    team_col = _pick_col(pw, ("team", "recent_team"))
    if team_col is None:
        raise ValueError("Player-week table missing team / recent_team column")
    if team_col != "team":
        pw = pw.rename(columns={team_col: "team"})
    pw["team"] = pw["team"].replace(NORM_TEAM)

    pos_col = _pick_col(pw, ("position", "pos"))
    if pos_col is None:
        raise ValueError("Player-week table missing position column")
    if pos_col != "position":
        pw = pw.rename(columns={pos_col: "position"})
    pw["pos"] = pw["position"].replace({"FB": "RB"})
    pw = pw[pw["pos"].isin(["QB", "WR", "TE", "RB"])].copy()

    num_cols = ["passing_yards", "attempts", "receiving_yards", "targets", "rushing_yards", "carries"]
    for c in num_cols:
        if c not in pw.columns:
            pw[c] = 0.0
        pw[c] = pd.to_numeric(pw[c], errors="coerce").fillna(0.0)

    # Ensure game_id exists on pw (join via season, week, team if absent)
    if "game_id" not in pw.columns or pw["game_id"].isna().any():
        gmap_h = games[["game_id", "season", "week", "home_team"]].rename(columns={"home_team": "team"})
        gmap_a = games[["game_id", "season", "week", "away_team"]].rename(columns={"away_team": "team"})
        gmap = pd.concat([gmap_h, gmap_a], ignore_index=True).drop_duplicates(["season", "week", "team"])
        if "game_id" in pw.columns:
            pw = pw.drop(columns=["game_id"])
        pw = pw.merge(gmap, on=["season", "week", "team"], how="inner")

    return games, pw


def build_game_panel(
    games_df: pd.DataFrame,
    pw_df: pd.DataFrame,
    hl_games: float = 4.0,
    scramble_from: Optional[int] = None,
    scramble_seed: int = 7,
) -> pd.DataFrame:
    """Walk-forward builder for 8-dimensional standardized team-game residual vectors.

    Every role ranking (WR1 vs WR2, QB, TE1, RB1), every expected stat `mu`, and every
    residual scale `sd` uses strictly games played BEFORE the current game.

    If `scramble_from` is set, outcomes and stats for `season >= scramble_from` are
    permuted before walking forward (leakage test: nothing in `season < scramble_from`
    may change).
    """
    g = games_df.copy()
    pw = pw_df.copy()
    if "team" not in pw.columns and "recent_team" in pw.columns:
        pw = pw.rename(columns={"recent_team": "team"})
    if "pos" not in pw.columns:
        if "position" in pw.columns:
            pw["pos"] = pw["position"].replace({"FB": "RB"})
        else:
            raise ValueError("pw_df must contain 'pos' or 'position' column")
    pw = pw[pw["pos"].isin(["QB", "WR", "TE", "RB"])].copy()
    g = g[g["home_score"].notna() & g["away_score"].notna()].copy()
    if "gameday" not in g.columns:
        g["gameday"] = g["season"].astype(str) + "-" + g["week"].astype(str).str.zfill(2) + "-01"
    if "gametime" not in g.columns:
        g["gametime"] = "13:00"
    g = g.sort_values(["season", "week", "gameday", "gametime", "game_id"]).reset_index(drop=True)

    if scramble_from is not None and scramble_from > 0:
        rng = np.random.default_rng(scramble_seed)
        mg = g["season"] >= scramble_from
        idx_g = g.index[mg].to_numpy()
        if len(idx_g) > 1:
            perm_g = rng.permutation(idx_g)
            for col in ("home_score", "away_score"):
                g.loc[idx_g, col] = g.loc[perm_g, col].to_numpy()
        mp = pw["season"] >= scramble_from
        idx_p = pw.index[mp].to_numpy()
        if len(idx_p) > 1:
            perm_p = rng.permutation(idx_p)
            stat_cols = ["passing_yards", "attempts", "receiving_yards", "targets", "rushing_yards", "carries"]
            pw.loc[idx_p, stat_cols] = pw.loc[perm_p, stat_cols].to_numpy()

    # Group player rows by (game_id, team)
    by_gt: Dict[Tuple[str, str], pd.DataFrame] = {
        (str(k[0]), str(k[1])): grp for k, grp in pw.groupby(["game_id", "team"], sort=False)
    }

    decay = 0.5 ** (1.0 / hl_games)
    prior_n = 2.0

    # Walk-forward player state: pid -> dict of decayed sums and effective weight w
    pstate: Dict[str, Dict[str, float]] = {}
    # Walk-forward positional running stats for prior mean/sd (strictly past games)
    slot_sum = {d: POS_PRIOR_MEAN[d] * 30.0 for d in DIMS}
    slot_sq = {d: (POS_PRIOR_SD[d] ** 2) * 30.0 for d in DIMS}
    slot_cnt = {d: 30.0 for d in DIMS}

    def get_p_ewma(pid: str, key: str, default: float) -> Tuple[float, float]:
        st = pstate.get(pid)
        if not st or st["w"] <= 1e-9:
            return default, 0.0
        w = st["w"]
        val = (st[key] + prior_n * default) / (w + prior_n)
        return val, w

    def get_p_sd(pid: str, err_key: str, slot: str) -> float:
        prior_var = slot_sq[slot] / max(slot_cnt[slot], 1.0)
        st = pstate.get(pid)
        if not st or st["w"] <= 1e-9:
            return max(math.sqrt(prior_var), POS_MIN_SD[slot])
        w = st["w"]
        var = (st[err_key] + 4.0 * prior_var) / (w + 4.0)
        return max(math.sqrt(max(var, 1.0)), POS_MIN_SD[slot])

    def update_player(pid: str, row, pred_pass: float, pred_rec: float, pred_rush: float) -> None:
        st = pstate.get(pid)
        if st is None:
            st = dict(w=0.0, att=0.0, tgt=0.0, car=0.0, pass_yds=0.0, rec_yds=0.0, rush_yds=0.0,
                      e_pass=0.0, e_rec=0.0, e_rush=0.0)
            pstate[pid] = st
        for k in st:
            st[k] *= decay
        st["w"] += 1.0
        st["att"] += float(row.attempts)
        st["tgt"] += float(row.targets)
        st["car"] += float(row.carries)
        st["pass_yds"] += float(row.passing_yards)
        st["rec_yds"] += float(row.receiving_yards)
        st["rush_yds"] += float(row.rushing_yards)
        st["e_pass"] += (float(row.passing_yards) - pred_pass) ** 2
        st["e_rec"] += (float(row.receiving_yards) - pred_rec) ** 2
        st["e_rush"] += (float(row.rushing_yards) - pred_rush) ** 2

    records: List[Dict[str, object]] = []

    for r in g.itertuples():
        gid = str(r.game_id)
        season = int(r.season)
        week = int(r.week)
        hs = float(r.home_score)
        as_ = float(r.away_score)
        spread = float(r.spread_line) if ("spread_line" in g.columns and pd.notna(r.spread_line)) else 0.0
        tline = float(r.total_line) if ("total_line" in g.columns and pd.notna(r.total_line)) else 44.5

        margin_sd = max(math.sqrt(slot_sq["team_margin"] / max(slot_cnt["team_margin"], 1.0)), POS_MIN_SD["team_margin"])
        total_sd = max(math.sqrt(slot_sq["game_total"] / max(slot_cnt["game_total"], 1.0)), POS_MIN_SD["game_total"])

        pending_updates = []

        for is_home, team in ((1, str(r.home_team)), (0, str(r.away_team))):
            grp = by_gt.get((gid, team))
            if grp is None or grp.empty:
                continue

            # Pre-game role selection: strictly by PRIOR-GAME EWMA usage (never current box score!)
            qbs, wrs, tes, rbs = [], [], [], []
            player_preds: Dict[str, Tuple[float, float, float]] = {}

            for pr in grp.itertuples():
                pid = str(pr.player_id)
                pos = str(pr.pos)
                pre_att, w_att = get_p_ewma(pid, "att", 0.0)
                pre_tgt, w_tgt = get_p_ewma(pid, "tgt", 0.0)
                pre_car, w_car = get_p_ewma(pid, "car", 0.0)

                mu_p, _ = get_p_ewma(pid, "pass_yds", slot_sum["QB_pass_yds"] / slot_cnt["QB_pass_yds"])
                mu_r_slot = "WR1_rec_yds" if pos == "WR" else ("TE1_rec_yds" if pos == "TE" else "RB1_rec_yds")
                mu_rec, _ = get_p_ewma(pid, "rec_yds", slot_sum[mu_r_slot] / slot_cnt[mu_r_slot])
                mu_ru, _ = get_p_ewma(pid, "rush_yds", slot_sum["RB1_rush_yds"] / slot_cnt["RB1_rush_yds"])
                player_preds[pid] = (mu_p, mu_rec, mu_ru)

                if pos == "QB" and w_att > 0:
                    qbs.append((pre_att, w_att, pr))
                elif pos == "WR" and w_tgt > 0:
                    wrs.append((pre_tgt, w_tgt, pr))
                elif pos == "TE" and w_tgt > 0:
                    tes.append((pre_tgt, w_tgt, pr))
                elif pos == "RB" and (w_car > 0 or w_tgt > 0):
                    rbs.append((pre_car, pre_tgt, pr))

            qbs.sort(key=lambda x: (-x[0], -x[1], str(x[2].player_id)))
            wrs.sort(key=lambda x: (-x[0], -x[1], str(x[2].player_id)))
            tes.sort(key=lambda x: (-x[0], -x[1], str(x[2].player_id)))
            rbs.sort(key=lambda x: (-x[0], -x[1], str(x[2].player_id)))

            rec: Dict[str, object] = {
                "game_id": gid,
                "season": season,
                "week": week,
                "team": team,
                "is_home": is_home,
            }

            # Fill the 6 player slots using strictly pre-game expectations & scales
            def fill_slot(slot: str, entry, stat_attr: str, err_key: str, min_usage: float) -> None:
                if entry is None or entry[0] < min_usage:
                    rec[f"y_{slot}"] = np.nan
                    rec[f"mu_{slot}"] = np.nan
                    rec[f"sd_{slot}"] = np.nan
                    rec[f"z_{slot}"] = np.nan
                    return
                pr = entry[-1]
                pid = str(pr.player_id)
                prior_m = slot_sum[slot] / slot_cnt[slot]
                key_map = {
                    "passing_yards": "pass_yds",
                    "receiving_yards": "rec_yds",
                    "rushing_yards": "rush_yds",
                }
                mu, _ = get_p_ewma(pid, key_map[stat_attr], prior_m)
                sd = get_p_sd(pid, err_key, slot)
                y = float(getattr(pr, stat_attr))
                rec[f"y_{slot}"] = y
                rec[f"mu_{slot}"] = mu
                rec[f"sd_{slot}"] = sd
                rec[f"z_{slot}"] = (y - mu) / sd

            fill_slot("QB_pass_yds", qbs[0] if len(qbs) >= 1 else None, "passing_yards", "e_pass", 8.0)
            fill_slot("WR1_rec_yds", wrs[0] if len(wrs) >= 1 else None, "receiving_yards", "e_rec", 2.0)
            fill_slot("WR2_rec_yds", wrs[1] if len(wrs) >= 2 else None, "receiving_yards", "e_rec", 1.5)
            fill_slot("TE1_rec_yds", tes[0] if len(tes) >= 1 else None, "receiving_yards", "e_rec", 1.5)
            fill_slot("RB1_rush_yds", rbs[0] if len(rbs) >= 1 else None, "rushing_yards", "e_rush", 4.0)
            fill_slot("RB1_rec_yds", rbs[0] if len(rbs) >= 1 else None, "receiving_yards", "e_rec", 1.0)

            # Game-level slots: team_margin and game_total
            team_spread = spread if is_home else -spread
            team_margin = (hs - as_) if is_home else (as_ - hs)
            game_total = hs + as_

            rec["y_team_margin"] = team_margin
            rec["mu_team_margin"] = team_spread
            rec["sd_team_margin"] = margin_sd
            rec["z_team_margin"] = (team_margin - team_spread) / margin_sd

            rec["y_game_total"] = game_total
            rec["mu_game_total"] = tline
            rec["sd_game_total"] = total_sd
            rec["z_game_total"] = (game_total - tline) / total_sd

            records.append(rec)
            pending_updates.append((grp, player_preds, rec))

        # --- Post-game updates ONLY after both sides' pre-game rows are frozen ---
        for grp, player_preds, rec in pending_updates:
            for pr in grp.itertuples():
                pid = str(pr.player_id)
                mp, mr, mru = player_preds[pid]
                update_player(pid, pr, mp, mr, mru)
            for slot in DIMS:
                y_val = rec[f"y_{slot}"]
                mu_val = rec[f"mu_{slot}"]
                if isinstance(y_val, float) and np.isfinite(y_val) and np.isfinite(mu_val):
                    slot_sum[slot] += y_val
                    slot_sq[slot] += (y_val - mu_val) ** 2
                    slot_cnt[slot] += 1.0

    return pd.DataFrame(records)


# ---------------------------------------------------------------------------
# Walk-forward SGP evaluation
# ---------------------------------------------------------------------------

def fit_fold(train_df: pd.DataFrame, shrink: float = 0.05) -> Dict[str, object]:
    """Fit empirical marginals, Gaussian copula, and Student-t copula strictly on train_df."""
    marginals: Dict[str, EmpiricalMarginal] = {}
    U_cols = []
    for d in DIMS:
        z = train_df[f"z_{d}"].to_numpy(dtype=float)
        m = EmpiricalMarginal(z)
        marginals[d] = m
        U_cols.append(m.cdf(z))
    U = np.column_stack(U_cols)
    gauss = GaussianCopula.fit(U, shrink=shrink)
    tcop = StudentTCopula.fit(U, shrink=shrink)
    return {"marginals": marginals, "gauss": gauss, "tcop": tcop, "n_train": len(train_df)}


def evaluate_sgps(
    eval_df: pd.DataFrame,
    fit_obj: Dict[str, object],
    z_shift: float = 0.0,
    fav_thresh: float = 1.5,
) -> pd.DataFrame:
    """Evaluate 2-leg and 3-leg SGP stacks out-of-sample on eval_df.

    For player yard legs, the tested threshold is `mu + z_shift * sd` (i.e., z_thresh = z_shift).
    For game spread/total legs, the tested threshold is always the game line (`z_thresh = 0.0`),
    with pushes (`y == line`) excluded.
    """
    marginals: Dict[str, EmpiricalMarginal] = fit_obj["marginals"]  # type: ignore[assignment]
    gauss: GaussianCopula = fit_obj["gauss"]  # type: ignore[assignment]
    tcop: StudentTCopula = fit_obj["tcop"]  # type: ignore[assignment]

    rows = []
    for r in eval_df.itertuples():
        team_spread = float(r.mu_team_margin)
        for label, legs, filt, n_legs in SGP_STACKS:
            if filt == "fav" and team_spread < fav_thresh:
                continue
            if filt == "dog" and team_spread > -fav_thresh:
                continue

            idxs: List[int] = []
            signs: List[int] = []
            marg_probs: List[float] = []
            hits: List[bool] = []
            skip = False

            for dim, sgn in legs:
                z_val = float(getattr(r, f"z_{dim}"))
                y_val = float(getattr(r, f"y_{dim}"))
                mu_val = float(getattr(r, f"mu_{dim}"))
                sd_val = float(getattr(r, f"sd_{dim}"))
                if not (np.isfinite(z_val) and np.isfinite(y_val) and np.isfinite(mu_val) and np.isfinite(sd_val)):
                    skip = True
                    break

                # Game spread / total legs always evaluate at the market line; player props shift by z_shift
                thr_z = 0.0 if dim in ("team_margin", "game_total") else float(z_shift)
                thr_y = mu_val + thr_z * sd_val
                if abs(y_val - thr_y) < 1e-9:
                    skip = True  # exclude pushes
                    break

                u_thr = float(marginals[dim].cdf(thr_z))
                p_leg = (1.0 - u_thr) if sgn > 0 else u_thr
                p_leg = float(np.clip(p_leg, 1e-4, 1.0 - 1e-4))
                leg_hit = (y_val > thr_y) if sgn > 0 else (y_val < thr_y)

                idxs.append(DIM_IDX[dim])
                signs.append(sgn)
                marg_probs.append(p_leg)
                hits.append(bool(leg_hit))

            if skip:
                continue

            p_ind = float(np.clip(np.prod(marg_probs), 1e-6, 1.0 - 1e-6))
            p_gau = gauss.joint_prob(idxs, marg_probs, signs)
            p_t = tcop.joint_prob(idxs, marg_probs, signs)
            y_joint = 1.0 if all(hits) else 0.0

            rows.append(
                {
                    "season": int(r.season),
                    "stack": label,
                    "n_legs": n_legs,
                    "z_shift": z_shift,
                    "y": y_joint,
                    "p_ind": p_ind,
                    "p_gauss": p_gau,
                    "p_t": p_t,
                }
            )
    return pd.DataFrame(rows)


def _metrics(df: pd.DataFrame) -> Dict[str, float]:
    y = df["y"].to_numpy(dtype=float)
    out: Dict[str, float] = {"n": float(len(y)), "hit": float(y.mean())}
    for key, col in (("ind", "p_ind"), ("gauss", "p_gauss"), ("t", "p_t")):
        p = np.clip(df[col].to_numpy(dtype=float), 1e-5, 1.0 - 1e-5)
        out[f"mean_{key}"] = float(p.mean())
        out[f"brier_{key}"] = float(np.mean((p - y) ** 2))
        out[f"ll_{key}"] = float(-np.mean(y * np.log(p) + (1.0 - y) * np.log(1.0 - p)))
    out["ll_gain_gauss_pct"] = (1.0 - out["ll_gauss"] / max(out["ll_ind"], 1e-12)) * 100.0
    out["ll_gain_t_pct"] = (1.0 - out["ll_t"] / max(out["ll_ind"], 1e-12)) * 100.0
    return out


# ---------------------------------------------------------------------------
# Aggregate Markdown formatting (zero raw player rows)
# ---------------------------------------------------------------------------

def _fmt_corr_table(R: np.ndarray, title: str) -> str:
    short = ["QB_py", "WR1", "WR2", "TE1", "RB_ru", "RB_re", "Mgn", "Tot"]
    lines = [f"### {title}", "", "| Dim | " + " | ".join(short) + " |", "|---|" + "|".join(["---:"] * len(short)) + "|"]
    for i, name in enumerate(short):
        vals = " | ".join(f"{R[i, j]:+.2f}" for j in range(len(short)))
        lines.append(f"| **{name}** | {vals} |")
    return "\n".join(lines)


def _fmt_sgp_table(res: pd.DataFrame, title: str) -> str:
    if res.empty:
        return f"### {title}\n\n_No completed games available for this split._"
    lines = [
        f"### {title}",
        "",
        "| Stack | Legs | N | Actual | Indep | Gauss | t-Copula | LL Indep | LL Gauss | LL t | Brier Ind | Brier t | t vs Ind LL |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for label, _, _, n_legs in SGP_STACKS:
        sub = res[res["stack"] == label]
        if sub.empty:
            continue
        m = _metrics(sub)
        lines.append(
            f"| {label} | {n_legs} | {int(m['n'])} | {m['hit']*100:.1f}% | "
            f"{m['mean_ind']*100:.1f}% | {m['mean_gauss']*100:.1f}% | {m['mean_t']*100:.1f}% | "
            f"{m['ll_ind']:.4f} | {m['ll_gauss']:.4f} | {m['ll_t']:.4f} | "
            f"{m['brier_ind']:.4f} | {m['brier_t']:.4f} | {m['ll_gain_t_pct']:+.2f}% |"
        )
    for legs_label, mask in (("All 2-Leg Stacks", res["n_legs"] == 2), ("All 3-Leg Stacks", res["n_legs"] == 3), ("**All Stacks Pooled**", np.ones(len(res), dtype=bool))):
        sub = res[mask]
        if sub.empty:
            continue
        m = _metrics(sub)
        lines.append(
            f"| {legs_label} | - | {int(m['n'])} | {m['hit']*100:.1f}% | "
            f"{m['mean_ind']*100:.1f}% | {m['mean_gauss']*100:.1f}% | {m['mean_t']*100:.1f}% | "
            f"{m['ll_ind']:.4f} | {m['ll_gauss']:.4f} | {m['ll_t']:.4f} | "
            f"{m['brier_ind']:.4f} | {m['brier_t']:.4f} | {m['ll_gain_t_pct']:+.2f}% |"
        )
    return "\n".join(lines)


def _fmt_calibration_buckets(res: pd.DataFrame, title: str) -> str:
    if res.empty:
        return f"### {title}\n\n_No SGP rows to bucket._"
    bins = [(0.0, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50), (0.50, 1.01)]
    lines = [
        f"### {title}",
        "",
        "| t-Copula Bucket | N | Actual Hit | Indep Pred | Gauss Pred | t-Copula Pred | Indep Abs Err | t-Copula Abs Err |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for lo, hi in bins:
        sub = res[(res["p_t"] >= lo) & (res["p_t"] < hi)]
        if sub.empty:
            continue
        obs = float(sub["y"].mean())
        pi = float(sub["p_ind"].mean())
        pg = float(sub["p_gauss"].mean())
        pt = float(sub["p_t"].mean())
        hi_lab = min(hi, 1.0)
        lines.append(
            f"| {lo*100:.0f}%-{hi_lab*100:.0f}% | {len(sub)} | {obs*100:.1f}% | "
            f"{pi*100:.1f}% | {pg*100:.1f}% | {pt*100:.1f}% | "
            f"{abs(pi - obs)*100:.1f}pp | {abs(pt - obs)*100:.1f}pp |"
        )
    return "\n".join(lines)


def run_backtest(
    data_dir: str,
    shrink: float = 0.05,
    scramble_from: Optional[int] = None,
) -> str:
    """Run full walk-forward NFL copula backtest and return Markdown report."""
    games, pw = load_nfl_datasets(data_dir)
    panel = build_game_panel(games, pw, scramble_from=scramble_from)
    if panel.empty:
        return "# NFL Copula SGP Lab\n\nNo team-game rows built from the provided data directory."

    # Drop first 2 weeks of earliest season as EWMA warmup
    min_season = int(panel["season"].min())
    panel = panel[~((panel["season"] == min_season) & (panel["week"] <= 2))].reset_index(drop=True)

    # Walk-forward split 1: train <= 2024 -> val 2025
    tr24 = panel[panel["season"] <= 2024]
    va25 = panel[panel["season"] == 2025]
    # Walk-forward split 2: train <= 2025 -> holdout 2026
    tr25 = panel[panel["season"] <= 2025]
    ho26 = panel[panel["season"] == 2026]

    sections: List[str] = [
        "# NFL Correlated SGP Copula Lab (The Press)",
        "",
        "Walk-forward evaluation of empirical **Gaussian** and **Student-t** copulas on 8-dim standardized "
        "team-game residual vectors (`QB_pass_yds, WR1_rec_yds, WR2_rec_yds, TE1_rec_yds, RB1_rush_yds, "
        "RB1_rec_yds, team_margin, game_total`) with nearest-PSD correlation shrinkage.",
        "",
    ]

    if len(tr24) < 30:
        sections.append(f"Insufficient training team-games (`season <= 2024`: {len(tr24)} rows).")
        return "\n".join(sections)

    fit24 = fit_fold(tr24, shrink=shrink)
    g24: GaussianCopula = fit24["gauss"]  # type: ignore[assignment]
    t24: StudentTCopula = fit24["tcop"]  # type: ignore[assignment]
    rho_qb_wr1 = float(t24.R[DIM_IDX["QB_pass_yds"], DIM_IDX["WR1_rec_yds"]])
    lam_qb_wr1 = tail_dependence_t(rho_qb_wr1, t24.df)

    sections.extend([
        "### Walk-Forward Fit Summary (`season <= 2024` train)",
        "",
        "| Metric | Value |",
        "|---|---:|",
        f"| Train team-games (`<= 2024`) | {len(tr24)} |",
        f"| Validation team-games (`2025`) | {len(va25)} |",
        f"| Holdout team-games (`2026`) | {len(ho26)} |",
        f"| PSD Shrinkage (`lambda`) | {shrink:.2f} |",
        f"| Fitted Student-t `df` (profile MLE) | {t24.df:.2f} |",
        f"| Train Copula Log-Lik (Gaussian) | {g24.loglik:.1f} |",
        f"| Train Copula Log-Lik (Student-t) | {t24.loglik:.1f} ({t24.loglik - g24.loglik:+.1f}) |",
        f"| QB-WR1 Correlation (t-Copula) | {rho_qb_wr1:+.3f} (tail dep {lam_qb_wr1*100:.1f}%) |",
        "",
        _fmt_corr_table(t24.R, "Fitted 8x8 Correlation Matrix (Student-t Copula, `season <= 2024` Train)"),
        "",
    ])

    oos_std_parts: List[pd.DataFrame] = []
    oos_tail_parts: List[pd.DataFrame] = []

    if not va25.empty:
        res_va_std = evaluate_sgps(va25, fit24, z_shift=0.0)
        res_va_tail = evaluate_sgps(va25, fit24, z_shift=0.75)
        oos_std_parts.append(res_va_std)
        oos_tail_parts.append(res_va_tail)
        sections.extend([_fmt_sgp_table(res_va_std, "Validation (`2025`, trained `<= 2024`): Standard Lines"), ""])

    if not ho26.empty and len(tr25) >= 30:
        fit25 = fit_fold(tr25, shrink=shrink)
        t25: StudentTCopula = fit25["tcop"]  # type: ignore[assignment]
        res_ho_std = evaluate_sgps(ho26, fit25, z_shift=0.0)
        res_ho_tail = evaluate_sgps(ho26, fit25, z_shift=0.75)
        oos_std_parts.append(res_ho_std)
        oos_tail_parts.append(res_ho_tail)
        sections.extend([
            f"_Holdout `2026` expanding fit (`<= 2025`, n={len(tr25)}): Student-t `df = {t25.df:.2f}`._",
            "",
            _fmt_sgp_table(res_ho_std, "Holdout (`2026`, trained `<= 2025`): Standard Lines"),
            "",
        ])
    else:
        sections.extend(["### Holdout (`2026`)", "", "_No completed `2026` games available yet._", ""])

    if oos_std_parts:
        oos_std = pd.concat(oos_std_parts, ignore_index=True)
        sections.extend([
            _fmt_calibration_buckets(oos_std, "Pooled OOS (`2025-2026`) Calibration Buckets: Standard Lines"),
            "",
        ])
    if oos_tail_parts:
        oos_tail = pd.concat(oos_tail_parts, ignore_index=True)
        sections.extend([
            _fmt_sgp_table(oos_tail, "Pooled OOS (`2025-2026`) Alt-Line Tail Stress Test (+0.75 SD Player Milestones)"),
            "",
        ])

    return "\n".join(sections)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Walk-forward NFL SGP Copula Backtest (read-only lab)")
    parser.add_argument("data_dir", help="Directory containing games.csv and pw_<year>.csv / stats_player_week_<year>.csv")
    parser.add_argument("--shrink", type=float, default=0.05, help="Linear shrinkage toward identity before PSD projection")
    parser.add_argument("--scramble-from", type=int, default=0, help="Leakage test: scramble outcomes/stats from this season onward")
    args = parser.parse_args(argv)
    report = run_backtest(
        data_dir=args.data_dir,
        shrink=args.shrink,
        scramble_from=args.scramble_from if args.scramble_from > 0 else None,
    )
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
