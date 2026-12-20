#!/usr/bin/env python3
"""Unit and integration tests for pipeline/nfl_copula_bt.py.

Run:
  PYTHONDONTWRITEBYTECODE=1 python test_nfl_copula.py
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import nfl_copula_bt as C


def _make_synthetic_nfl(
    seasons=(2023, 2024, 2025, 2026),
    weeks_per_season=12,
    n_teams=8,
    seed=42,
):
    """Build a synthetic multi-season NFL dataset with realistic correlated heavy-tailed shocks."""
    rng = np.random.default_rng(seed)
    teams = [f"T{i:02d}" for i in range(n_teams)]

    # True latent 8D correlation structure matching DIMS order:
    # [QB_py, WR1, WR2, TE1, RB_ru, RB_re, margin, total]
    R_true = np.array(
        [
            [1.00, 0.62, 0.45, 0.40, -0.15, 0.25, 0.15, 0.55],
            [0.62, 1.00, 0.15, 0.10, -0.10, 0.05, 0.05, 0.35],
            [0.45, 0.15, 1.00, 0.08, -0.08, 0.05, 0.05, 0.28],
            [0.40, 0.10, 0.08, 1.00, -0.05, 0.05, 0.05, 0.25],
            [-0.15, -0.10, -0.08, -0.05, 1.00, 0.05, 0.48, 0.10],
            [0.25, 0.05, 0.05, 0.05, 0.05, 1.00, -0.15, 0.18],
            [0.15, 0.05, 0.05, 0.05, 0.48, -0.15, 1.00, 0.00],
            [0.55, 0.35, 0.28, 0.25, 0.10, 0.18, 0.00, 1.00],
        ],
        dtype=float,
    )
    R_true = C.nearest_psd_corr(R_true, shrink=0.0)
    L = np.linalg.cholesky(R_true)
    df_true = 5.0

    # Fixed rosters per team so EWMAs stabilize cleanly
    roster = {}
    for tm in teams:
        roster[tm] = [
            (f"{tm}_QB1", f"SynthQB_{tm}", "QB", 34.0, 240.0, 0.0, 0.0, 0.0, 0.0),
            (f"{tm}_WR1", f"SynthWR1_{tm}", "WR", 0.0, 0.0, 9.0, 72.0, 0.0, 0.0),
            (f"{tm}_WR2", f"SynthWR2_{tm}", "WR", 0.0, 0.0, 6.0, 46.0, 0.0, 0.0),
            (f"{tm}_TE1", f"SynthTE1_{tm}", "TE", 0.0, 0.0, 5.5, 42.0, 0.0, 0.0),
            (f"{tm}_RB1", f"SynthRB1_{tm}", "RB", 0.0, 0.0, 3.5, 22.0, 16.0, 68.0),
        ]

    game_rows = []
    pw_by_season = {s: [] for s in seasons}

    for s in seasons:
        for w in range(1, weeks_per_season + 1):
            perm = rng.permutation(teams)
            for idx in range(0, n_teams, 2):
                home, away = str(perm[idx]), str(perm[idx + 1])
                gid = f"{s}_{w:02d}_{away}_{home}"
                spread = float(rng.choice([-6.5, -3.5, -1.5, 1.5, 3.5, 6.5]))
                tline = float(rng.choice([41.5, 44.5, 47.5, 50.5]))

                # Shared heavy-tailed Student-t shock for home side, mirrored margin/total for away
                scale_h = np.sqrt(df_true / rng.chisquare(df_true))
                zh = (L @ rng.standard_normal(8)) * scale_h
                scale_a = np.sqrt(df_true / rng.chisquare(df_true))
                za = (L @ rng.standard_normal(8)) * scale_a
                # Tie away margin and total to the same game outcome
                home_margin = spread + 13.0 * zh[6]
                game_total = max(14.0, tline + 13.0 * zh[7])
                home_score = max(0.0, round(0.5 * (game_total + home_margin)))
                away_score = max(0.0, round(0.5 * (game_total - home_margin)))
                if home_score == away_score:
                    home_score += 3.0

                game_rows.append(
                    {
                        "game_id": gid,
                        "season": s,
                        "week": w,
                        "gameday": f"{s}-10-{w:02d}",
                        "gametime": "13:00",
                        "home_team": home,
                        "away_team": away,
                        "home_score": home_score,
                        "away_score": away_score,
                        "spread_line": spread,
                        "total_line": tline,
                    }
                )

                for tm, zvec in ((home, zh), (away, za)):
                    # For away team, align RB/QB shocks partly with actual away margin & total
                    if tm == away:
                        z_tot = (home_score + away_score - tline) / 13.0
                        z_mgn = ((away_score - home_score) - (-spread)) / 13.0
                        zvec[0] = 0.55 * z_tot + 0.83 * zvec[0]
                        zvec[1] = 0.62 * zvec[0] + 0.78 * rng.standard_normal()
                        zvec[4] = 0.48 * z_mgn + 0.87 * zvec[4]

                    qb, wr1, wr2, te1, rb1 = roster[tm]
                    vals = [
                        (qb, max(60.0, qb[4] + 62.0 * zvec[0]), max(12.0, qb[3] + 5.0 * zvec[0]), 0.0, 0.0, 0.0, 0.0),
                        (wr1, 0.0, 0.0, max(0.0, wr1[6] + 34.0 * zvec[1]), max(1.0, wr1[5] + 2.0 * zvec[1]), 0.0, 0.0),
                        (wr2, 0.0, 0.0, max(0.0, wr2[6] + 24.0 * zvec[2]), max(1.0, wr2[5] + 1.5 * zvec[2]), 0.0, 0.0),
                        (te1, 0.0, 0.0, max(0.0, te1[6] + 22.0 * zvec[3]), max(1.0, te1[5] + 1.5 * zvec[3]), 0.0, 0.0),
                        (rb1, 0.0, 0.0, max(0.0, rb1[6] + 16.0 * zvec[5]), max(0.0, rb1[5] + 1.2 * zvec[5]),
                         max(0.0, rb1[8] + 32.0 * zvec[4]), max(3.0, rb1[7] + 4.0 * zvec[4])),
                    ]
                    for info, py, att, recy, tgt, ruy, car in vals:
                        pw_by_season[s].append(
                            {
                                "game_id": gid,
                                "season": s,
                                "week": w,
                                "team": tm,
                                "player_id": info[0],
                                "player_display_name": info[1],
                                "position": info[2],
                                "passing_yards": round(py, 1),
                                "attempts": round(att, 1),
                                "receiving_yards": round(recy, 1),
                                "targets": round(tgt, 1),
                                "rushing_yards": round(ruy, 1),
                                "carries": round(car, 1),
                            }
                        )

    games_df = pd.DataFrame(game_rows)
    pw_dfs = {s: pd.DataFrame(rows) for s, rows in pw_by_season.items()}
    return games_df, pw_dfs


class TestNFLCopula(unittest.TestCase):
    def test_nearest_psd_corr(self):
        # Indefinite matrix: eigenvalue = 1 - 1.8 = -0.8
        bad = np.array(
            [
                [1.0, 0.9, 0.9],
                [0.9, 1.0, -0.9],
                [0.9, -0.9, 1.0],
            ]
        )
        self.assertLess(np.linalg.eigvalsh(bad)[0], 0.0)
        fixed = C.nearest_psd_corr(bad, shrink=0.05, min_eig=1e-4)
        self.assertTrue(np.allclose(fixed, fixed.T, atol=1e-12))
        self.assertTrue(np.allclose(np.diag(fixed), 1.0, atol=1e-12))
        self.assertGreaterEqual(np.linalg.eigvalsh(fixed)[0], 1e-4 - 1e-9)
        off = fixed[~np.eye(3, dtype=bool)]
        self.assertTrue(np.all(np.abs(off) < 1.0))

        # Matrix containing NaNs
        with_nan = np.array([[1.0, np.nan, 0.4], [np.nan, 1.0, 0.3], [0.4, 0.3, 1.0]])
        fixed_nan = C.nearest_psd_corr(with_nan, shrink=0.05)
        self.assertTrue(np.all(np.isfinite(fixed_nan)))
        self.assertGreater(np.linalg.eigvalsh(fixed_nan)[0], 0.0)

        # Already valid PD matrix with shrink=0 stays unchanged
        good = np.array([[1.0, 0.4, 0.2], [0.4, 1.0, 0.3], [0.2, 0.3, 1.0]])
        same = C.nearest_psd_corr(good, shrink=0.0)
        self.assertTrue(np.allclose(same, good, atol=1e-10))

    def test_copula_independence_lift_and_tails(self):
        I2 = np.eye(2)
        I3 = np.eye(3)

        # 1) Exact independence when rho = 0 (Gaussian for all marginals; Student-t at median & df -> inf)
        for probs in ([0.5, 0.5], [0.25, 0.70], [0.15, 0.35]):
            pg = C.joint_prob_gaussian(probs, I2)
            self.assertAlmostEqual(pg, float(np.prod(probs)), places=6)
            pt_inf = C.joint_prob_t(probs, I2, df=np.inf)
            self.assertAlmostEqual(pt_inf, float(np.prod(probs)), places=6)

        p3 = [0.20, 0.40, 0.65]
        self.assertAlmostEqual(C.joint_prob_gaussian(p3, I3), float(np.prod(p3)), places=6)
        self.assertAlmostEqual(C.joint_prob_t([0.5, 0.5], I2, df=5.0), 0.25, places=4)

        # 2) Positive lift when rho > 0 (aligned legs) and negative lift when signs oppose
        R_pos = np.array([[1.0, 0.55], [0.55, 1.0]])
        p_ind = 0.45 * 0.40
        pg_pos = C.joint_prob_gaussian([0.45, 0.40], R_pos, signs=[1, 1])
        pt_pos = C.joint_prob_t([0.45, 0.40], R_pos, df=5.0, signs=[1, 1])
        self.assertGreater(pg_pos, p_ind + 0.05)
        self.assertGreater(pt_pos, p_ind + 0.05)

        pg_opp = C.joint_prob_gaussian([0.45, 0.40], R_pos, signs=[1, -1])
        pt_opp = C.joint_prob_t([0.45, 0.40], R_pos, df=5.0, signs=[1, -1])
        self.assertLess(pg_opp, p_ind - 0.04)
        self.assertLess(pt_opp, p_ind - 0.04)

        # 3) Stronger tail dependence for Student-t vs Gaussian in extreme tails
        R_tail = np.array([[1.0, 0.50], [0.50, 1.0]])
        for tail_p in ([0.10, 0.10], [0.05, 0.05]):
            pg_t = C.joint_prob_gaussian(tail_p, R_tail, signs=[1, 1])
            pt_t = C.joint_prob_t(tail_p, R_tail, df=4.0, signs=[1, 1])
            self.assertGreater(pt_t, pg_t)
            self.assertGreater(pg_t, float(np.prod(tail_p)))

        lam4 = C.tail_dependence_t(0.50, 4.0)
        lam12 = C.tail_dependence_t(0.50, 12.0)
        lam50 = C.tail_dependence_t(0.50, 50.0)
        self.assertGreater(lam4, lam12)
        self.assertGreater(lam12, lam50)
        self.assertGreater(lam50, 0.0)
        self.assertEqual(C.tail_dependence_t(0.50, np.inf), 0.0)

    def test_student_t_fit_recovers_df_and_corr(self):
        rng = np.random.default_rng(123)
        R_true = np.array(
            [
                [1.0, 0.65, 0.40, 0.25],
                [0.65, 1.0, 0.35, 0.20],
                [0.40, 0.35, 1.0, 0.15],
                [0.25, 0.20, 0.15, 1.0],
            ]
        )
        df_true = 4.5
        n = 1200
        L = np.linalg.cholesky(R_true)
        Z = rng.standard_normal((n, 4)) @ L.T
        W = rng.chisquare(df_true, size=n)[:, None]
        T = Z / np.sqrt(W / df_true)
        U = stats.t.cdf(T, df=df_true)

        g_fit = C.GaussianCopula.fit(U, shrink=0.02)
        t_fit = C.StudentTCopula.fit(U, shrink=0.02)

        self.assertGreaterEqual(t_fit.df, 2.5)
        self.assertLessEqual(t_fit.df, 9.0)
        self.assertGreater(t_fit.loglik, g_fit.loglik)
        self.assertLess(float(np.max(np.abs(t_fit.R - R_true))), 0.12)

    def test_future_scramble_no_leak(self):
        games_df, pw_dfs = _make_synthetic_nfl(seasons=(2023, 2024, 2025, 2026), weeks_per_season=10, n_teams=6, seed=99)
        pw_all = pd.concat(list(pw_dfs.values()), ignore_index=True)

        p_clean = C.build_game_panel(games_df, pw_all, scramble_from=None)
        p_scram = C.build_game_panel(games_df, pw_all, scramble_from=2025, scramble_seed=19)

        pre_clean = p_clean[p_clean["season"] < 2025].reset_index(drop=True)
        pre_scram = p_scram[p_scram["season"] < 2025].reset_index(drop=True)

        num_cols = [c for c in pre_clean.columns if c.startswith(("y_", "mu_", "sd_", "z_"))]
        for col in num_cols:
            a = pre_clean[col].to_numpy(dtype=float)
            b = pre_scram[col].to_numpy(dtype=float)
            self.assertTrue(
                np.allclose(a, b, atol=0.0, rtol=0.0, equal_nan=True),
                f"Leakage detected in column {col} before scramble season 2025",
            )

        # Verify post-scramble seasons actually changed
        post_clean = p_clean[p_clean["season"] >= 2025]["y_team_margin"].to_numpy(dtype=float)
        post_scram = p_scram[p_scram["season"] >= 2025]["y_team_margin"].to_numpy(dtype=float)
        self.assertFalse(np.allclose(post_clean, post_scram, equal_nan=True))

        # Verify fitted 2024 training fold is bit-for-bit invariant to future scrambling
        f1 = C.fit_fold(pre_clean, shrink=0.05)
        f2 = C.fit_fold(pre_scram, shrink=0.05)
        self.assertTrue(np.allclose(f1["gauss"].R, f2["gauss"].R, atol=0.0))
        self.assertTrue(np.allclose(f1["tcop"].R, f2["tcop"].R, atol=0.0))
        self.assertEqual(f1["tcop"].df, f2["tcop"].df)

    def test_end_to_end_synthetic_cli(self):
        games_df, pw_dfs = _make_synthetic_nfl(seasons=(2023, 2024, 2025, 2026), weeks_per_season=14, n_teams=8, seed=2026)

        with tempfile.TemporaryDirectory() as tmp:
            games_df.to_csv(os.path.join(tmp, "games.csv"), index=False)
            for s, df in pw_dfs.items():
                df.to_csv(os.path.join(tmp, f"pw_{s}.csv"), index=False)

            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
            proc = subprocess.run(
                [sys.executable, os.path.join(HERE, "nfl_copula_bt.py"), tmp],
                capture_output=True,
                text=True,
                env=env,
                timeout=90,
            )
            self.assertEqual(proc.returncode, 0, f"CLI failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
            out = proc.stdout

            # Verify expected aggregate Markdown tables are printed
            self.assertIn("# NFL Correlated SGP Copula Lab (The Press)", out)
            self.assertIn("Walk-Forward Fit Summary", out)
            self.assertIn("Fitted 8x8 Correlation Matrix", out)
            self.assertIn("Validation (`2025`, trained `<= 2024`)", out)
            self.assertIn("Holdout (`2026`, trained `<= 2025`)", out)
            self.assertIn("Calibration Buckets", out)
            self.assertIn("Alt-Line Tail Stress Test", out)
            self.assertIn("Passing: QB pass_yds Over + WR1 rec_yds Over", out)
            self.assertIn("3-Leg Pass: QB + WR1 + WR2 Over", out)

            # Privacy / lab charter: never print raw player names
            self.assertNotIn("SynthQB_", out)
            self.assertNotIn("SynthWR1_", out)

            # Verify out-of-sample copula beats naive independence on the correlated synthetic dataset
            panel = C.build_game_panel(games_df, pd.concat(list(pw_dfs.values()), ignore_index=True))
            panel = panel[~((panel["season"] == 2023) & (panel["week"] <= 2))]
            fit24 = C.fit_fold(panel[panel["season"] <= 2024], shrink=0.05)
            eval25 = C.evaluate_sgps(panel[panel["season"] == 2025], fit24, z_shift=0.0)
            m = C._metrics(eval25)
            self.assertLess(m["ll_gauss"], m["ll_ind"])
            self.assertLess(m["ll_t"], m["ll_ind"])
            self.assertLess(m["brier_t"], m["brier_ind"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
