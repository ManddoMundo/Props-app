#!/usr/bin/env python3
"""Comprehensive unit & integration tests for nfl_dist_bt.py.

Covers:
  1. Hurdle-Gamma & Hurdle-Shifted-NB CDF monotonicity, boundary behavior (L <= 0, large L),
     and exact implied_mean() round-trip (|P(Y > line | implied_mean(line, p)) - p| < 1e-6).
  2. Multi-Quantile GBDT non-crossing CDF rearrangement, probability bounds [0, 1],
     smooth tail extrapolation, and implied_mean() round-trip.
  3. Strict causality / future-scramble test: scrambling 2026 stats/scores/lines changes ZERO
     2025 features or model predictions across all 4 models (plus within-season week causality).
  4. Feature-engineering invariants: HB->RB snap zero games, fixed-outdoor wind, RB-only carry
     redistribution (no linear WR upward boost), backup QB non-dilution, offseason team decay.
  5. End-to-end synthetic walk-forward benchmark verifying all 4 models, all 5 markets, both
     closing-line and synthetic-line modes, CLI entrypoint, and clean Markdown without NaN/Inf.

Run:
  PYTHONDONTWRITEBYTECODE=1 python test_nfl_dist.py
"""
from __future__ import annotations

import io
import math
import os
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

import nfl_dist_bt as bt


def generate_synthetic_nfl_dir(
    root_dir: str,
    seed: int = 123,
    seasons: Tuple[int, ...] = (2023, 2024, 2025, 2026),
    weeks_per_season: int = 12,
    n_teams: int = 8,
    scramble_season: int | None = None,
    scramble_week: Tuple[int, int] | None = None,
) -> Tuple[str, str]:
    """Create a realistic synthetic NFL public dataset + closing lines directory.

    Includes:
      - games.csv (with roof outdoors/dome, wind, temp, spread_line, total_line, home_qb_id/name)
      - pw_<y>.csv (with QB, RB, WR, TE stats, receiving_air_yards, passing_epa, passing_cpoe)
      - snaps_<y>.csv (with HB and FB position labels + zero-stat snap games!)
      - players.parquet (gsis_id, pfr_id, position)
      - inj_<y>.parquet (pre-game Out listings for RBs and WRs)
      - ftn_<y>.parquet and participation_<y>.parquet (optional charting tables)
      - close_dir/close_lines.csv (closing prop lines for 2025 and 2026)
    """
    rng = np.random.default_rng(seed)
    pub_dir = os.path.join(root_dir, "public")
    close_dir = os.path.join(root_dir, "close")
    os.makedirs(pub_dir, exist_ok=True)
    os.makedirs(close_dir, exist_ok=True)

    teams = [f"TM{i:02d}" for i in range(n_teams)]
    team_roof = {t: ("dome" if i % 3 == 0 else "outdoors") for i, t in enumerate(teams)}
    team_off_skill = {t: rng.normal(0.0, 0.12) for t in teams}
    team_def_pass = {t: rng.normal(0.0, 0.10) for t in teams}
    team_def_rush = {t: rng.normal(0.0, 0.10) for t in teams}

    # Build roster per team: QB1, QB2 (backup), RB1, RB2 (labeled HB in snaps!), WR1, WR2, WR3, TE1
    players_meta: List[Dict[str, object]] = []
    team_rosters: Dict[str, List[Dict[str, object]]] = {}
    for ti, t in enumerate(teams):
        specs = [
            ("QB1", "QB", "QB", 0.0, 0.10, 1.0, 7.2),
            ("QB2", "QB", "QB", 0.0, 0.01, 0.0, 6.0),
            ("RB1", "RB", "RB", 0.09, 0.58, 0.0, 4.5),
            ("RB2", "RB", "HB", 0.07, 0.28, 0.0, 4.2),
            ("WR1", "WR", "WR", 0.27, 0.02, 0.0, 12.8),
            ("WR2", "WR", "WR", 0.20, 0.01, 0.0, 11.5),
            ("WR3", "WR", "WR", 0.12, 0.00, 0.0, 10.5),
            ("TE1", "TE", "TE", 0.17, 0.00, 0.0, 10.2),
        ]
        roster = []
        for idx_p, (role, pos_pw, pos_sn, t_sh, c_sh, a_sh, eff) in enumerate(specs):
            gsis = f"00-00{ti:02d}{idx_p:03d}"
            pfr = f"PFR{ti:02d}{idx_p:03d}"
            nm = f"{t} {role} Player"
            rec = dict(
                gsis_id=gsis, pfr_id=pfr, name=nm, team=t, role=role,
                pos_pw=pos_pw, pos_sn=pos_sn, t_sh=t_sh, c_sh=c_sh, a_sh=a_sh, eff=eff,
            )
            roster.append(rec)
            players_meta.append(dict(gsis_id=gsis, pfr_id=pfr, display_name=nm, position=pos_pw))
        team_rosters[t] = roster

    pd.DataFrame(players_meta).to_parquet(os.path.join(pub_dir, "players.parquet"), index=False)

    games_rows: List[Dict[str, object]] = []
    close_rows: List[Dict[str, object]] = []

    for se in seasons:
        pw_rows: List[Dict[str, object]] = []
        snap_rows: List[Dict[str, object]] = []
        inj_rows: List[Dict[str, object]] = []
        ftn_rows: List[Dict[str, object]] = []
        part_rows: List[Dict[str, object]] = []

        for wk in range(1, weeks_per_season + 1):
            # Round-robin pairings
            perm = teams[wk % n_teams:] + teams[:wk % n_teams]
            pairs = [(perm[i], perm[n_teams - 1 - i]) for i in range(n_teams // 2)]
            gameday = f"{se}-{(9 + (wk - 1) // 4):02d}-{1 + ((wk - 1) % 4) * 7:02d}"

            for gi, (home, away) in enumerate(pairs):
                gid = f"{se}_{wk:02d}_{away}_{home}"
                roof = team_roof[home]
                wind = float(rng.uniform(14.0, 24.0)) if (roof == "dome" and gi == 0) else (
                    float(rng.uniform(2.0, 22.0)) if roof == "outdoors" else float(rng.uniform(0.0, 10.0))
                )
                temp = float(rng.uniform(28.0, 78.0))
                spread = float(round(rng.normal(2.0, 5.5), 1))
                total = float(round(rng.normal(45.0, 4.5), 1))
                h_score = int(max(3, round(total / 2.0 + spread / 2.0 + rng.normal(0, 7))))
                a_score = int(max(3, round(total / 2.0 - spread / 2.0 + rng.normal(0, 7))))

                h_qb1 = team_rosters[home][0]
                a_qb1 = team_rosters[away][0]

                is_scr_game = (scramble_season is not None and se == scramble_season) or (
                    scramble_week is not None and (se, wk) == scramble_week
                )
                if is_scr_game:
                    scr_rng = np.random.default_rng(99991 + se * 100 + wk * 10 + gi)
                    h_score = int(scr_rng.integers(0, 60))
                    a_score = int(scr_rng.integers(0, 60))
                    spread = float(scr_rng.uniform(-14.0, 14.0))
                    total = float(scr_rng.uniform(33.0, 58.0))
                    wind = float(scr_rng.uniform(0.0, 30.0))

                games_rows.append(dict(
                    game_id=gid, season=se, week=wk, game_type="REG", gameday=gameday,
                    home_team=home, away_team=away, home_score=h_score, away_score=a_score,
                    spread_line=spread, total_line=total, roof=roof, wind=wind, temp=temp,
                    location="Home", home_qb_id=h_qb1["gsis_id"], home_qb_name=h_qb1["name"],
                    away_qb_id=a_qb1["gsis_id"], away_qb_name=a_qb1["name"],
                ))

                for tm, opp, is_h in ((home, away, True), (away, home, False)):
                    ip = total / 2.0 + (spread / 2.0 if is_h else -spread / 2.0)
                    wind_pen = max(0.0, (wind - 10.0) * 0.01) if roof == "outdoors" else 0.0
                    tm_pa = max(18, int(round(33.0 + 0.35 * (ip - 22.0) - 0.3 * (spread if is_h else -spread) + rng.normal(0, 4.5))))
                    tm_car = max(12, int(round(26.0 + 0.25 * (ip - 22.0) + 0.35 * (spread if is_h else -spread) + rng.normal(0, 4.0))))
                    tm_snaps = tm_pa + tm_car + 4

                    # Optional FTN + Participation rows
                    ftn_rows.append(dict(
                        nflverse_game_id=gid, posteam=tm,
                        is_play_action=float(np.clip(0.22 + rng.normal(0, 0.05), 0.05, 0.45)),
                        is_motion=float(np.clip(0.45 + rng.normal(0, 0.08), 0.15, 0.80)),
                        n_blitzers=int(5 if rng.random() < 0.28 else 4),
                        n_defense_box=float(np.clip(6.4 + rng.normal(0, 0.4), 5.0, 8.0)),
                    ))
                    part_rows.append(dict(
                        nflverse_game_id=gid, possession_team=tm,
                        offense_personnel="1 RB, 1 TE, 3 WR" if rng.random() < 0.65 else "2 RB, 1 TE, 2 WR",
                        defenders_in_box=float(np.clip(6.4 + rng.normal(0, 0.4), 5.0, 8.0)),
                    ))

                    # Inject deterministic periodic RB1 and WR1 injuries for testing RB-only redistribution
                    rb1_out = (wk % 5 == 0 and tm in (teams[0], teams[1]))
                    wr1_out = (wk % 6 == 0 and tm in (teams[2], teams[3]))

                    roster = team_rosters[tm]
                    for p in roster:
                        role = str(p["role"])
                        if rb1_out and role == "RB1":
                            inj_rows.append(dict(
                                season=se, week=wk, team=tm, gsis_id=p["gsis_id"],
                                full_name=p["name"], report_status="Out",
                            ))
                            continue
                        if wr1_out and role == "WR1":
                            inj_rows.append(dict(
                                season=se, week=wk, team=tm, gsis_id=p["gsis_id"],
                                full_name=p["name"], report_status="Out",
                            ))
                            continue

                        # Backup QB occasionally takes 1 kneel-down snap (must not dilute QB1!)
                        if role == "QB2":
                            if wk % 3 == 0:
                                snap_rows.append(dict(
                                    game_id=gid, season=se, week=wk, game_type="REG",
                                    team=tm, opponent=opp, pfr_player_id=p["pfr_id"],
                                    player=p["name"], position="QB", offense_snaps=2, offense_pct=2.0 / tm_snaps,
                                ))
                            continue

                        # Simulate realistic zero-inflated Gamma yardage + count outcomes
                        comp = att = pyd = ptd = car = ryd = rutd = rec = tgt = recyd = rtd = 0.0
                        air_yd = 0.0
                        pass_epa = np.nan
                        pass_cpoe = np.nan
                        sacks = 0.0

                        if role == "QB1":
                            att = float(tm_pa)
                            cp = float(np.clip(0.65 + team_off_skill[tm] * 0.2 - team_def_pass[opp] * 0.1 - wind_pen, 0.48, 0.80))
                            comp = float(rng.binomial(int(att), cp))
                            ypa_mu = float(p["eff"]) * (1.0 + team_off_skill[tm] + team_def_pass[opp] - wind_pen)
                            mu_pyd = max(40.0, att * ypa_mu)
                            # Gamma with shape ~ 12 (realistic QB pass yardage CV ~ 0.28)
                            pyd = float(round(rng.gamma(shape=12.0, scale=mu_pyd / 12.0)))
                            ptd = float(rng.poisson(max(0.4, 0.048 * att)))
                            car = float(rng.poisson(3.2))
                            ryd = float(round(rng.gamma(shape=2.5, scale=max(3.0, car * 5.2) / 2.5))) if car > 0 else 0.0
                            pass_epa = float(rng.normal(0.05 * att, 5.0))
                            pass_cpoe = float(rng.normal(1.0, 6.0))
                            sacks = float(rng.poisson(2.2))
                            sn_pct = 0.97
                        else:
                            t_sh = float(p["t_sh"])
                            c_sh = float(p["c_sh"])
                            if rb1_out and role == "RB2":
                                c_sh = min(0.80, c_sh + 0.42)
                                sn_pct = 0.78
                            elif role == "RB1":
                                sn_pct = 0.65
                            elif role == "RB2":
                                sn_pct = 0.32
                            elif role in ("WR1", "WR2"):
                                sn_pct = 0.85
                            elif role == "TE1":
                                sn_pct = 0.75
                            else:
                                sn_pct = 0.55

                            mu_tgt_true = tm_pa * 0.95 * t_sh * (1.0 + team_def_pass[opp] - wind_pen)
                            mu_car_true = tm_car * c_sh * (1.0 + team_def_rush[opp])

                            # Zero-inflated targets/receptions and Gamma positive receiving yards
                            if mu_tgt_true > 0.2:
                                p_active_rec = float(1.0 / (1.0 + math.exp(-(mu_tgt_true - 1.2) * 0.9)))
                                if rng.random() < p_active_rec:
                                    tgt = float(max(1, rng.poisson(mu_tgt_true)))
                                    cr_p = 0.72 if p["pos_pw"] in ("RB", "TE") else 0.64
                                    rec = float(rng.binomial(int(tgt), cr_p))
                                    if rec > 0:
                                        mu_ryd_pos = rec * float(p["eff"]) * (1.0 + team_off_skill[tm] + team_def_pass[opp] - wind_pen)
                                        # Positive receiving yards follow Gamma(shape=3.5) - chunkier & less skewed than NB k=1!
                                        shape_g = max(2.2, 1.5 + 0.6 * rec)
                                        recyd = float(round(rng.gamma(shape=shape_g, scale=mu_ryd_pos / shape_g)))
                                        air_yd = float(round(tgt * rng.uniform(5.0, 14.0)))
                                        rtd = float(rng.binomial(int(rec), 0.08))
                            if mu_car_true > 0.2:
                                p_active_rush = float(1.0 / (1.0 + math.exp(-(mu_car_true - 1.5) * 0.7)))
                                if rng.random() < p_active_rush:
                                    car = float(max(1, rng.poisson(mu_car_true)))
                                    mu_ruyd_pos = car * float(p["eff"]) * (1.0 + team_off_skill[tm] + team_def_rush[opp])
                                    shape_r = max(2.5, 1.5 + 0.25 * car)
                                    ryd = float(round(rng.gamma(shape=shape_r, scale=mu_ruyd_pos / shape_r)))
                                    rutd = float(rng.binomial(int(car), 0.04))

                        off_sn = max(1, int(round(tm_snaps * sn_pct)))

                        if is_scr_game:
                            scr_rng2 = np.random.default_rng(77777 + se * 1000 + wk * 37 + hash(p["gsis_id"]) % 997)
                            pyd = float(scr_rng2.uniform(0, 450)) if role == "QB1" else 0.0
                            recyd = float(scr_rng2.uniform(0, 180))
                            ryd = float(scr_rng2.uniform(0, 150))
                            rec = float(scr_rng2.integers(0, 12))
                            tgt = float(max(rec, scr_rng2.integers(0, 15)))
                            car = float(scr_rng2.integers(0, 25))
                            off_sn = int(scr_rng2.integers(5, 80))
                            sn_pct = off_sn / 80.0

                        snap_rows.append(dict(
                            game_id=gid, season=se, week=wk, game_type="REG",
                            team=tm, opponent=opp, pfr_player_id=p["pfr_id"],
                            player=p["name"], position=p["pos_sn"],
                            offense_snaps=off_sn, offense_pct=round(sn_pct, 3),
                        ))

                        # Omit zero-stat rows from pw (just like nflverse!) so zero_games() reconstructs them from snaps
                        has_any_stat = (att + car + tgt + rec + pyd + ryd + recyd) > 0
                        if has_any_stat:
                            pw_rows.append(dict(
                                player_id=p["gsis_id"], player_display_name=p["name"],
                                position=p["pos_pw"], season=se, week=wk, season_type="REG",
                                game_id=gid, team=tm, opponent_team=opp,
                                completions=comp, attempts=att, passing_yards=pyd, passing_tds=ptd,
                                carries=car, rushing_yards=ryd, rushing_tds=rutd,
                                receptions=rec, targets=tgt, receiving_yards=recyd, receiving_tds=rtd,
                                receiving_air_yards=air_yd, passing_epa=pass_epa,
                                passing_cpoe=pass_cpoe, sacks=sacks,
                            ))

                        # Emit synthetic closing lines for 2025 & 2026
                        if se >= 2025:
                            if role == "QB1":
                                ln_p = max(120.5, math.floor(tm_pa * float(p["eff"]) * 0.96) + 0.5)
                                close_rows.append(dict(
                                    game_id=gid, season=se, week=wk, player_id=p["gsis_id"],
                                    player=p["name"], market="player_pass_yds", line=ln_p, over=-110, under=-110,
                                ))
                            if role in ("WR1", "WR2", "TE1"):
                                mu_t = tm_pa * 0.95 * float(p["t_sh"])
                                ln_ry = max(14.5, math.floor(mu_t * 0.65 * float(p["eff"]) * 0.88) + 0.5)
                                ln_rc = max(1.5, math.floor(mu_t * 0.65 * 0.92) + 0.5)
                                close_rows.append(dict(
                                    game_id=gid, season=se, week=wk, player_id=p["gsis_id"],
                                    player=p["name"], market="player_reception_yds", line=ln_ry, over=-110, under=-110,
                                ))
                                close_rows.append(dict(
                                    game_id=gid, season=se, week=wk, player_id=p["gsis_id"],
                                    player=p["name"], market="player_receptions", line=ln_rc, over=-110, under=-110,
                                ))
                            if role in ("RB1", "RB2"):
                                mu_c = tm_car * float(p["c_sh"])
                                if mu_c >= 4.0:
                                    ln_ru = max(18.5, math.floor(mu_c * float(p["eff"]) * 0.88) + 0.5)
                                    ln_ca = max(4.5, math.floor(mu_c * 0.92) + 0.5)
                                    close_rows.append(dict(
                                        game_id=gid, season=se, week=wk, player_id=p["gsis_id"],
                                        player=p["name"], market="player_rush_yds", line=ln_ru, over=-110, under=-110,
                                    ))
                                    close_rows.append(dict(
                                        game_id=gid, season=se, week=wk, player_id=p["gsis_id"],
                                        player=p["name"], market="player_rush_attempts", line=ln_ca, over=-110, under=-110,
                                    ))

        pd.DataFrame(pw_rows).to_csv(os.path.join(pub_dir, f"pw_{se}.csv"), index=False)
        pd.DataFrame(snap_rows).to_csv(os.path.join(pub_dir, f"snaps_{se}.csv"), index=False)
        pd.DataFrame(inj_rows).to_parquet(os.path.join(pub_dir, f"inj_{se}.parquet"), index=False)
        pd.DataFrame(ftn_rows).to_parquet(os.path.join(pub_dir, f"ftn_{se}.parquet"), index=False)
        pd.DataFrame(part_rows).to_parquet(os.path.join(pub_dir, f"participation_{se}.parquet"), index=False)

    pd.DataFrame(games_rows).to_csv(os.path.join(pub_dir, "games.csv"), index=False)
    pd.DataFrame(close_rows).to_csv(os.path.join(close_dir, "close_lines.csv"), index=False)
    return pub_dir, close_dir


class TestHurdleDistModel(unittest.TestCase):
    """Test 1: Hurdle-Gamma and Hurdle-Shifted-NB CDF monotonicity, boundaries, and implied_mean round-trip."""

    def test_hurdle_gamma_cdf_boundaries_and_roundtrip(self) -> None:
        rng = np.random.default_rng(42)
        n = 1200
        x0 = rng.normal(0.0, 1.0, size=n)
        x1 = rng.normal(0.0, 1.0, size=n)
        mu_pos_true = np.exp(3.6 + 0.45 * x0 + 0.15 * x1)
        pi_true = 1.0 / (1.0 + np.exp(-(1.4 + 0.9 * x0)))
        is_pos = rng.random(n) < pi_true
        alpha_true = 3.2
        y = np.where(is_pos, rng.gamma(shape=alpha_true, scale=mu_pos_true / alpha_true), 0.0)
        X = np.column_stack([np.log(mu_pos_true), x0, x1])
        mu_base = pi_true * mu_pos_true

        mdl = bt.HurdleDistModel("rec_yds")
        mdl.fit(X, mu_base, y)

        # Verify c1 in [0, 1] (required for stochastic dominance / monotonicity)
        self.assertGreaterEqual(mdl.c1, 0.0)
        self.assertLessEqual(mdl.c1, 1.0)

        # CDF monotonicity and boundary behavior on test slice
        X_sub = X[:25]
        mu_sub = mu_base[:25]
        pi_hat, _ = mdl.predict_parts(X_sub)

        # L < 0 -> cdf == 0.0, prob_over == 1.0
        np.testing.assert_allclose(mdl.cdf(X_sub, mu_sub, -5.0), 0.0, atol=1e-12)
        np.testing.assert_allclose(mdl.prob_over(X_sub, mu_sub, -0.5), 1.0, atol=1e-12)

        # L == 0 -> cdf == 1 - pi, prob_over == pi
        np.testing.assert_allclose(mdl.cdf(X_sub, mu_sub, 0.0), 1.0 - pi_hat, atol=1e-12)
        np.testing.assert_allclose(mdl.prob_over(X_sub, mu_sub, 0.0), pi_hat, atol=1e-12)

        # Large L -> cdf -> 1.0, prob_over -> 0.0
        self.assertTrue(np.all(mdl.cdf(X_sub, mu_sub, 10000.0) > 0.999999))
        self.assertTrue(np.all(mdl.prob_over(X_sub, mu_sub, 10000.0) < 1e-6))

        # Monotonicity across fine grid
        grid = [-2.0, -0.01, 0.0, 0.5, 5.5, 15.5, 30.5, 55.5, 90.5, 150.5, 400.0]
        cdfs = np.column_stack([mdl.cdf(X_sub, mu_sub, ln) for ln in grid])
        self.assertTrue(np.all(np.diff(cdfs, axis=1) >= -1e-12), "Hurdle-Gamma CDF must be non-decreasing")
        self.assertTrue(np.all((cdfs >= 0.0) & (cdfs <= 1.0)), "Hurdle-Gamma CDF must lie in [0, 1]")

        # Exact implied_mean() round-trip check: |prob_over(line, implied_mean(line, p)) - p| < 1e-6
        for line in (12.5, 27.5, 45.5, 75.5, 120.5):
            for p_target in (0.20, 0.35, 0.50, 0.65, 0.80):
                mu_imp = mdl.implied_mean(line, p_target)
                self.assertTrue(math.isfinite(mu_imp) and mu_imp > 0.0)
                p_back = mdl.prob_over_at_mean(mu_imp, line)
                self.assertLess(abs(p_back - p_target), 1e-6,
                                f"Round-trip failed for line={line}, p={p_target}: got {p_back}")

            # Fixed-pi round-trip check (p_target < pi)
            for p_target in (0.25, 0.50, 0.70):
                mu_imp_fixed = mdl.implied_mean(line, p_target, pi=0.90)
                p_back_fixed = mdl.prob_over_at_mean(mu_imp_fixed, line, pi=0.90)
                self.assertLess(abs(p_back_fixed - p_target), 1e-6)

        # Verify Hurdle-Gamma fixes NB k~1 median bias on zero-inflated Gamma data
        base_nb = bt.BaselineNBModel("rec_yds").fit(X, mu_base, y)
        q50_nb = base_nb.quantiles(X, mu_base)[:, 4]
        q50_hg = mdl.quantiles(X, mu_base)[:, 4]
        med_err_nb = abs(float(np.mean(y > q50_nb)) - 0.50)
        med_err_hg = abs(float(np.mean(y > q50_hg)) - 0.50)
        self.assertLess(med_err_hg, 0.03, f"Hurdle-Gamma median calibration off: {med_err_hg:.3f}")
        self.assertLess(med_err_hg, med_err_nb + 0.01)

    def test_hurdle_shifted_nb_counts_roundtrip(self) -> None:
        rng = np.random.default_rng(77)
        n = 1000
        x0 = rng.normal(0.0, 1.0, size=n)
        m_true = np.exp(1.2 + 0.4 * x0)
        pi_true = 1.0 / (1.0 + np.exp(-(1.5 + 0.8 * x0)))
        is_pos = rng.random(n) < pi_true
        k_true = 5.0
        w = rng.negative_binomial(k_true, k_true / (k_true + m_true))
        y = np.where(is_pos, 1.0 + w, 0.0)
        X = np.column_stack([np.log(1.0 + m_true), x0])
        mu_base = pi_true * (1.0 + m_true)

        mdl = bt.HurdleDistModel("rec")
        mdl.fit(X, mu_base, y)
        self.assertFalse(mdl.is_yardage)

        # CDF monotonicity and boundaries
        grid = [-1.0, 0.0, 0.5, 1.5, 3.5, 5.5, 8.5, 15.5, 40.5]
        cdfs = np.column_stack([mdl.cdf(X[:20], mu_base[:20], ln) for ln in grid])
        self.assertTrue(np.all(np.diff(cdfs, axis=1) >= -1e-12))
        self.assertTrue(np.all((cdfs >= 0.0) & (cdfs <= 1.0)))

        # Round-trip check for count lines
        for line in (1.5, 3.5, 5.5, 8.5):
            for p_target in (0.30, 0.50, 0.70):
                mu_imp = mdl.implied_mean(line, p_target)
                p_back = mdl.prob_over_at_mean(mu_imp, line)
                self.assertLess(abs(p_back - p_target), 1e-6)


class TestMultiQuantileGBDT(unittest.TestCase):
    """Test 2: Multi-Quantile GBDT non-crossing CDF rearrangement & probability bounds [0, 1]."""

    def test_non_crossing_and_bounds(self) -> None:
        rng = np.random.default_rng(101)
        n = 600
        X = rng.normal(0.0, 1.0, size=(n, 5))
        mu_true = np.exp(3.3 + 0.5 * X[:, 0] - 0.3 * X[:, 1])
        is_pos = rng.random(n) < (1.0 / (1.0 + np.exp(-(1.0 + X[:, 0]))))
        y = np.where(is_pos, rng.gamma(2.5, mu_true / 2.5), 0.0)

        mdl = bt.MultiQuantileGBDTModel("rec_yds", max_iter=60, random_state=42)
        mdl.fit(X[:450], mu_true[:450], y[:450])

        X_te = X[450:]
        mu_te = mu_true[450:]
        q_mat = mdl.quantiles(X_te, mu_te)
        self.assertEqual(q_mat.shape, (150, len(bt.QUANTILES)))
        # Strict non-negativity and non-crossing
        self.assertTrue(np.all(q_mat >= 0.0))
        self.assertTrue(np.all(np.diff(q_mat, axis=1) >= -1e-12), "Quantiles must never cross!")

        # CDF monotonicity, probability bounds [0, 1], and tail extrapolation
        grid = [-5.0, 0.0, 0.5, 5.5, 15.5, 30.5, 60.5, 120.5, 250.5, 1000.0]
        cdfs = np.column_stack([mdl.cdf(X_te, mu_te, ln) for ln in grid])
        povs = np.column_stack([mdl.prob_over(X_te, mu_te, ln) for ln in grid])
        self.assertTrue(np.all((cdfs >= 0.0) & (cdfs <= 1.0)))
        self.assertTrue(np.all((povs >= 0.0) & (povs <= 1.0)))
        np.testing.assert_allclose(cdfs + povs, 1.0, atol=1e-12)
        self.assertTrue(np.all(np.diff(cdfs, axis=1) >= -1e-12), "MQ-GBDT CDF must be non-decreasing")
        np.testing.assert_allclose(cdfs[:, 0], 0.0, atol=1e-12)
        self.assertTrue(np.all(cdfs[:, -1] > 0.999))

        # Round-trip implied_mean check
        for line in (20.5, 45.5, 80.5):
            for p_target in (0.30, 0.50, 0.70):
                mu_imp = mdl.implied_mean(line, p_target)
                p_back = mdl.prob_over_at_mean(mu_imp, line)
                self.assertLess(abs(p_back - p_target), 1e-6)


class TestCausalityAndFeatureInvariants(unittest.TestCase):
    """Tests 3 & 4: Strict future-scramble causality + feature engineering invariants."""

    def test_future_scramble_2026_zero_change_in_2025(self) -> None:
        tmp_a = tempfile.mkdtemp(prefix="nfl_causal_a_")
        tmp_b = tempfile.mkdtemp(prefix="nfl_causal_b_")
        try:
            pub_a, _ = generate_synthetic_nfl_dir(tmp_a, seed=2025, weeks_per_season=8, n_teams=6, scramble_season=None)
            pub_b, _ = generate_synthetic_nfl_dir(tmp_b, seed=2025, weeks_per_season=8, n_teams=6, scramble_season=2026)

            data_a = bt.load_public_data(pub_a)
            data_b = bt.load_public_data(pub_b)

            # Confirm 2026 raw stats are actually different between A and B
            pw_a_26 = data_a["pw"][data_a["pw"]["season"] == 2026]
            pw_b_26 = data_b["pw"][data_b["pw"]["season"] == 2026]
            self.assertFalse(
                np.allclose(pw_a_26["receiving_yards"].values[:50], pw_b_26["receiving_yards"].values[:50]),
                "Test setup bug: 2026 was not scrambled!",
            )

            df_a, _ = bt.build_walkforward_dataset(data_a, train_max_season=2024)
            df_b, _ = bt.build_walkforward_dataset(data_b, train_max_season=2024)

            df_a_25 = df_a[df_a["season"] == 2025].sort_values(["game_id", "player_id"]).reset_index(drop=True)
            df_b_25 = df_b[df_b["season"] == 2025].sort_values(["game_id", "player_id"]).reset_index(drop=True)
            self.assertEqual(len(df_a_25), len(df_b_25))

            # Every numeric feature column in 2025 must be bit-for-bit identical!
            feat_cols = sorted(set(sum(bt.UPG_FEATURES_BY_MKT.values(), [])))
            for col in feat_cols:
                if col in df_a_25.columns:
                    np.testing.assert_allclose(
                        df_a_25[col].values.astype(float),
                        df_b_25[col].values.astype(float),
                        atol=0.0, rtol=0.0, equal_nan=True,
                        err_msg=f"LEAKAGE DETECTED in 2025 feature '{col}' after scrambling 2026!",
                    )

            # All 4 trained models must produce identical 2025 predictions across rec_yds and rush_yds!
            for mkt in ("rec_yds", "rush_yds", "pass_yds"):
                col_y, fcol, mn = bt.STATS[mkt]
                fcols = [c for c in bt.UPG_FEATURES_BY_MKT[mkt] if c in df_a.columns]
                elig_a = df_a["is_train"] & (df_a[fcol] >= mn)
                elig_b = df_b["is_train"] & (df_b[fcol] >= mn)
                te_a = df_a[(df_a["season"] == 2025) & (df_a[fcol] >= mn)].sort_values(["game_id", "player_id"])
                te_b = df_b[(df_b["season"] == 2025) & (df_b[fcol] >= mn)].sort_values(["game_id", "player_id"])
                if mkt == "pass_yds":
                    elig_a = elig_a & (df_a["pos"] == "QB")
                    elig_b = elig_b & (df_b["pos"] == "QB")
                    te_a = te_a[te_a["pos"] == "QB"]
                    te_b = te_b[te_b["pos"] == "QB"]

                for cls in (bt.BaselineNBModel, bt.HurdleDistModel, bt.MultiQuantileGBDTModel, bt.LineCalibratedNBModel):
                    kw = {"max_iter": 40, "random_state": 42} if cls is bt.MultiQuantileGBDTModel else {}
                    ma = cls(mkt, **kw).fit(
                        df_a.loc[elig_a, fcols].values.astype(float),
                        df_a.loc[elig_a, "mu_base_" + mkt].values.astype(float),
                        df_a.loc[elig_a, col_y].values.astype(float),
                    )
                    mb = cls(mkt, **kw).fit(
                        df_b.loc[elig_b, fcols].values.astype(float),
                        df_b.loc[elig_b, "mu_base_" + mkt].values.astype(float),
                        df_b.loc[elig_b, col_y].values.astype(float),
                    )
                    pa = ma.prob_over(te_a[fcols].values.astype(float), te_a["mu_base_" + mkt].values.astype(float), 35.5)
                    pb = mb.prob_over(te_b[fcols].values.astype(float), te_b["mu_base_" + mkt].values.astype(float), 35.5)
                    np.testing.assert_allclose(
                        pa, pb, atol=0.0, rtol=0.0,
                        err_msg=f"LEAKAGE DETECTED in 2025 {cls.name} predictions on {mkt}!",
                    )
        finally:
            shutil.rmtree(tmp_a, ignore_errors=True)
            shutil.rmtree(tmp_b, ignore_errors=True)

    def test_within_season_causality_and_feature_invariants(self) -> None:
        tmp_a = tempfile.mkdtemp(prefix="nfl_inv_a_")
        tmp_b = tempfile.mkdtemp(prefix="nfl_inv_b_")
        try:
            pub_a, _ = generate_synthetic_nfl_dir(tmp_a, seed=303, weeks_per_season=8, n_teams=6, scramble_week=None)
            pub_b, _ = generate_synthetic_nfl_dir(tmp_b, seed=303, weeks_per_season=8, n_teams=6, scramble_week=(2025, 6))

            data_a = bt.load_public_data(pub_a)
            data_b = bt.load_public_data(pub_b)
            df_a, _ = bt.build_walkforward_dataset(data_a, train_max_season=2024)
            df_b, _ = bt.build_walkforward_dataset(data_b, train_max_season=2024)

            # Scrambling 2025 Week 6 must change ZERO features in 2025 Weeks 1..5
            w_pre_a = df_a[(df_a["season"] == 2025) & (df_a["week"] <= 5)].sort_values(["game_id", "player_id"])
            w_pre_b = df_b[(df_b["season"] == 2025) & (df_b["week"] <= 5)].sort_values(["game_id", "player_id"])
            for col in ("ts", "cs", "wopr", "snap_pct_fast", "def_pos_rec_yd_mult", "mu_upg_rec_yds"):
                np.testing.assert_allclose(w_pre_a[col].values, w_pre_b[col].values, atol=0.0, rtol=0.0)

            # Invariant 1: HB from snaps is normalized to RB (no stray HB pos) and zero games exist
            self.assertNotIn("HB", set(df_a["pos"].unique()))
            self.assertGreater(int((df_a["zf"] == 1).sum()), 0, "Expected zero-stat snap games (zf=1)")

            # Invariant 2: Fixed-outdoor wind rule (dome games always have wind_eff == 0.0)
            dome_rows = df_a[df_a["is_outdoor"] == 0.0]
            self.assertGreater(len(dome_rows), 0)
            np.testing.assert_allclose(dome_rows["wind_eff"].values, 0.0, atol=1e-12)
            outdoor_rows = df_a[df_a["is_outdoor"] == 1.0]
            self.assertGreater(float(outdoor_rows["wind_eff"].max()), 5.0)

            # Invariant 3: RB-only carry redistribution when RB1 is Out (week 5 on TM00/TM01)
            rb2_out_wk = df_a[(df_a["season"] == 2025) & (df_a["week"] == 5) & (df_a["team"] == "TM00") & (df_a["pos"] == "RB")]
            self.assertGreater(len(rb2_out_wk), 0)
            self.assertTrue((rb2_out_wk["rb_out_cs"] > 0.0).all(), "RB2 should see positive rb_out_cs when RB1 is Out")
            self.assertTrue((rb2_out_wk["cs_rb_adj"] > rb2_out_wk["cs"]).all(), "RB2 should get upward carry redistribution")

            # WR must NOT receive rb_out_cs or linear St ** -0.8 upward boost in ts_upg
            wr_out_wk = df_a[(df_a["season"] == 2025) & (df_a["week"] == 6) & (df_a["team"] == "TM02") & (df_a["pos"] == "WR")]
            self.assertGreater(len(wr_out_wk), 0)
            np.testing.assert_allclose(wr_out_wk["rb_out_cs"].values, 0.0, atol=1e-12)
            # ts_upg is strictly 0.5*ts + 0.5*ts_snap (no St ** -0.8 scaling!)
            np.testing.assert_allclose(
                wr_out_wk["ts_upg"].values,
                0.5 * wr_out_wk["ts"].values + 0.5 * wr_out_wk["ts_snap"].values,
                atol=1e-12,
            )

            # Invariant 4: Backup QB appearance does NOT dilute starter QB1 asn_clean
            qb1_rows = df_a[(df_a["pos"] == "QB") & (df_a["is_qb1"] == 1.0)]
            self.assertGreater(len(qb1_rows), 0)
            np.testing.assert_allclose(qb1_rows["asn_clean"].values, 0.985, atol=1e-12)
        finally:
            shutil.rmtree(tmp_a, ignore_errors=True)
            shutil.rmtree(tmp_b, ignore_errors=True)


class TestEndToEndWalkForwardBenchmark(unittest.TestCase):
    """Test 5: Full end-to-end synthetic walk-forward benchmark & CLI Markdown output."""

    def test_end_to_end_with_and_without_close_dir(self) -> None:
        tmp_dir = tempfile.mkdtemp(prefix="nfl_e2e_")
        try:
            pub_dir, close_dir = generate_synthetic_nfl_dir(tmp_dir, seed=777, weeks_per_season=10, n_teams=8)

            # 1. With closing lines directory
            data = bt.load_public_data(pub_dir)
            close_df = bt.load_closing_lines(close_dir, data["games"])
            self.assertGreater(len(close_df), 100)

            full_df, _ = bt.build_walkforward_dataset(data, train_max_season=2024)
            results = bt.run_benchmark(
                full_df, close_df=close_df, train_max_season=2024, eval_seasons=(2025, 2026), gbdt_max_iter=50
            )
            md = bt.format_markdown_report(results)

            # Verify all 5 markets, both seasons, all 4 models evaluated cleanly without NaN/Inf
            self.assertEqual(set(results["markets"].keys()), set(bt.MARKETS))
            for mkt in bt.MARKETS:
                mdat = results["markets"][mkt]
                for se in (2025, 2026):
                    self.assertIn(se, mdat["seasons"])
                    sdat = mdat["seasons"][se]
                    self.assertEqual(sdat["line_source"], "closing")
                    for mname in ("Baseline NB", "D1 Hurdle", "D2 MQ-GBDT", "D3 Line-NB"):
                        m = sdat["models"][mname]
                        for k in ("logloss", "brier", "pinball", "crps", "over_median", "cover80", "imp_distortion", "rt_max_err", "ll_tstat"):
                            self.assertTrue(math.isfinite(m[k]), f"Non-finite {k} for {mkt} {se} {mname}: {m[k]}")
                        self.assertLess(m["rt_max_err"], 1e-6, f"Round-trip error too high for {mkt} {se} {mname}")

            # Clean Markdown checks: no NaN, no Inf, no em dash
            self.assertNotIn("nan", md.lower())
            self.assertNotIn("inf", md.lower())
            self.assertNotIn("\u2014", md)
            for mkt in bt.MARKETS:
                self.assertIn(f"## Market: `{mkt}`", md)

            # 2. Without closing lines directory (synthetic median-anchored lines via CLI main)
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = bt.main([pub_dir])
            self.assertEqual(rc, 0)
            cli_out = buf.getvalue()
            self.assertIn("# NFL Distributional Prop Benchmark Report", cli_out)
            self.assertIn("(lines: synthetic)", cli_out)
            self.assertNotIn("nan", cli_out.lower())
            self.assertNotIn("\u2014", cli_out)
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
