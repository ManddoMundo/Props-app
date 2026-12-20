"""Comprehensive unit & integration tests for nfl_totals_v2.py.

Covers:
  1. Garbage-time WP filter (0.05 <= wp <= 0.95), neutral pace, PROE, and Red-Zone regression math.
  2. Strict causality / future-scramble check (scrambling 2020+ games & PBP moves ZERO 2015-2019
     features or predictions), Variant F ghost-QB roster pruning + Week 1 usual QB level,
     and leak-free inner-CV scaling + week-clustered t-stat math.
  3. Fixed-outdoor vs retractable-roof filtering (DAL/ATL/HOU/IND/ARI NEVER fixed outdoor even
     when roof == "open").
  4. 6-point Wong Teaser leg qualification, teaser line arithmetic (-8.0 -> -2.0, +2.0 -> +8.0),
     exact push handling (ties=push vs ties=lose), low-total filter, and 2-leg breakeven math.
  5. End-to-end synthetic multi-season CLI test verifying exit 0, Parquet & JSON outputs, and
     clean Markdown report.

Run:
    PYTHONDONTWRITEBYTECODE=1 python test_nfl_totals_v2.py
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import nfl_totals_v2 as TV2


# ---------------------------------------------------------------------------
# Synthetic Multi-Season Fixture Generator (2011-2026)
# ---------------------------------------------------------------------------

SYNTH_TEAMS: List[Tuple[str, str, str]] = [
    # (team_abbr, stadium_id, roof_type)
    ("BUF", "BUF00", "outdoors"),
    ("CHI", "CHI98", "outdoors"),
    ("GB",  "GNB00", "outdoors"),
    ("KC",  "KAN00", "outdoors"),
    ("DAL", "DAL00", "retractable"),
    ("ATL", "ATL97", "retractable"),
    ("HOU", "HOU00", "retractable"),
    ("IND", "IND00", "retractable"),
    ("ARI", "PHO00", "retractable"),
    ("DET", "DET00", "dome"),
    ("NO",  "NOR00", "dome"),
    ("PHI", "PHI00", "outdoors"),
]


def make_synthetic_nfl_dir(root_dir: str, start_season: int = 2011, end_season: int = 2026, seed: int = 42) -> None:
    """Create a realistic synthetic NFL public data directory with games, PBP, rosters, injuries, nfelo, and forecast wind."""
    rng = np.random.default_rng(seed)
    games_rows: List[Dict] = []
    nfelo_rows: List[Dict] = []
    fcst_rows: List[Dict] = []

    team_off = {t: float(rng.normal(0.0, 2.5)) for t, _, _ in SYNTH_TEAMS}
    team_def = {t: float(rng.normal(0.0, 2.5)) for t, _, _ in SYNTH_TEAMS}
    team_pace = {t: float(rng.uniform(25.0, 30.0)) for t, _, _ in SYNTH_TEAMS}
    team_proe = {t: float(rng.uniform(-0.06, 0.08)) for t, _, _ in SYNTH_TEAMS}

    spread_pool = [-8.5, -8.0, -7.5, -3.5, -2.5, -2.0, -1.5, 1.5, 2.0, 2.5, 3.5, 7.5, 8.0, 8.5]

    for season in range(start_season, end_season + 1):
        # Slightly drift team strength each year
        for t in team_off:
            team_off[t] = 0.65 * team_off[t] + float(rng.normal(0.0, 1.5))
            team_def[t] = 0.65 * team_def[t] + float(rng.normal(0.0, 1.5))

        pbp_rows: List[Dict] = []
        roster_rows: List[Dict] = []
        inj_rows: List[Dict] = []

        # Active QBs for this season
        qb_starter = {t: f"QB_{t}_{season // 3}" for t, _, _ in SYNTH_TEAMS}
        qb_backup = {t: f"BAK_{t}_{season // 3}" for t, _, _ in SYNTH_TEAMS}
        for t, _, _ in SYNTH_TEAMS:
            roster_rows.append(dict(season=season, team=t, gsis_id=qb_starter[t], position="QB"))
            roster_rows.append(dict(season=season, team=t, gsis_id=qb_backup[t], position="QB"))

        n_weeks = 8 if season < 2026 else 4
        for wk in range(1, n_weeks + 1):
            order = list(SYNTH_TEAMS)
            rng.shuffle(order)
            pairs = [(order[i], order[i + 1]) for i in range(0, len(order), 2)]
            for idx_g, (home_info, away_info) in enumerate(pairs):
                h, h_sid, h_rtype = home_info
                a, _, _ = away_info
                gid = f"{season}_{wk:02d}_{a}_{h}"
                day_dt = pd.Timestamp(f"{season}-09-07") + pd.Timedelta(days=7 * (wk - 1) + (1 if idx_g == 0 else 0))
                wd = "Monday" if idx_g == 0 else "Sunday"

                if h_rtype == "outdoors":
                    roof = "outdoors"
                    wind = float(np.round(rng.uniform(2.0, 22.0), 1))
                elif h_rtype == "retractable":
                    roof = "open" if rng.random() < 0.35 else "closed"
                    wind = float(np.round(rng.uniform(10.0, 18.0), 1)) if roof == "open" else np.nan
                else:
                    roof = "dome"
                    wind = np.nan

                # Occasional Week 3 QB injury
                h_qb = qb_starter[h]
                a_qb = qb_starter[a]
                if wk == 3 and idx_g == 1:
                    inj_rows.append(dict(season=season, week=wk, gsis_id=qb_starter[h], report_status="Out"))
                    h_qb = qb_backup[h]

                wind_drag = -0.35 * max(0.0, wind - 12.0) if (h_rtype == "outdoors" and np.isfinite(wind)) else 0.0
                dome_boost = 1.8 if roof in ("dome", "closed") else 0.0
                qb_drag = -3.0 if h_qb == qb_backup[h] else 0.0

                true_tot = 44.0 + 0.5 * (team_off[h] + team_def[a] + team_off[a] + team_def[h]) + wind_drag + dome_boost + qb_drag
                tot_line = round(float(true_tot + rng.normal(0.0, 2.2)) * 2.0) / 2.0
                tot_open = round(float(tot_line + rng.normal(0.0, 1.0)) * 2.0) / 2.0

                spr_close = float(spread_pool[int(rng.integers(0, len(spread_pool)))])
                spr_open = float(spread_pool[int(rng.integers(0, len(spread_pool)))])

                actual_tot = max(10, int(round(true_tot + rng.normal(0.0, 10.5))))
                actual_margin = int(round(spr_close + rng.normal(0.0, 11.0)))
                hs = max(0, int(round((actual_tot + actual_margin) / 2.0)))
                as_ = max(0, int(actual_tot - hs))
                res = float(hs - as_)

                games_rows.append(
                    dict(
                        game_id=gid,
                        season=season,
                        week=wk,
                        game_type="REG",
                        gameday=day_dt.strftime("%Y-%m-%d"),
                        gametime="13:00",
                        weekday=wd,
                        home_team=h,
                        away_team=a,
                        home_score=hs,
                        away_score=as_,
                        result=res,
                        total=float(hs + as_),
                        spread_line=spr_close,
                        total_line=tot_line,
                        location="Home",
                        roof=roof,
                        wind=wind,
                        temp=60.0 if h_rtype == "outdoors" else np.nan,
                        stadium_id=h_sid,
                        home_qb_id=h_qb,
                        away_qb_id=a_qb,
                        home_rest=7,
                        away_rest=7,
                        div_game=0,
                    )
                )
                nfelo_rows.append(
                    dict(
                        game_id=gid,
                        home_line_open=-spr_open,
                        home_line_close=-spr_close,
                        total_line_open=tot_open,
                        total_line_close=tot_line,
                    )
                )
                if h_rtype == "outdoors" and np.isfinite(wind):
                    fcst_rows.append(dict(game_id=gid, wind_forecast=round(max(0.0, wind + float(rng.normal(0.0, 1.5))), 1)))

                # Synthetic PBP: 24 plays per offense per game (fast to generate, rich enough for every feature)
                play_id = 1
                for off, de, qid in ((h, a, h_qb), (a, h, a_qb)):
                    gsr = 3550.0
                    spp_t = team_pace[off]
                    proe_t = team_proe[off]
                    base_epa = 0.03 * (team_off[off] + team_def[de])
                    for drv in range(1, 5):
                        rz_drive = (drv <= 2)
                        rz_scored = rz_drive and (rng.random() < 0.56)
                        for p_i in range(6):
                            is_gt = (drv == 4 and p_i == 5)
                            wp_val = 0.98 if is_gt else float(rng.uniform(0.25, 0.75))
                            xpass = 0.56
                            is_pass = int(rng.random() < np.clip(xpass + proe_t, 0.2, 0.85))
                            epa_val = float(base_epa + rng.normal(0.0, 0.6))
                            yl100 = 15.0 if (rz_drive and p_i >= 4) else 55.0
                            is_td = int(rz_scored and p_i == 5)
                            pbp_rows.append(
                                dict(
                                    game_id=gid,
                                    season=season,
                                    week=wk,
                                    play_id=play_id,
                                    posteam=off,
                                    defteam=de,
                                    epa=epa_val,
                                    qb_dropback=is_pass,
                                    rush=1 - is_pass,
                                    **{"pass": is_pass},
                                    qb_kneel=0,
                                    qb_spike=0,
                                    two_point_attempt=0,
                                    id=qid if is_pass else None,
                                    wp=wp_val,
                                    qtr=min(4, drv),
                                    game_seconds_remaining=gsr,
                                    half_seconds_remaining=900.0,
                                    xpass=xpass,
                                    fixed_drive=drv,
                                    yardline_100=yl100,
                                    touchdown=is_td,
                                    td_team=off if is_td else None,
                                    pass_touchdown=is_td if is_pass else 0,
                                    rush_touchdown=is_td if not is_pass else 0,
                                )
                            )
                            gsr -= spp_t
                            play_id += 1

        pd.DataFrame(pbp_rows).to_parquet(os.path.join(root_dir, f"pbp_{season}.parquet"), index=False)
        pd.DataFrame(roster_rows).to_parquet(os.path.join(root_dir, f"roster_{season}.parquet"), index=False)
        if inj_rows:
            pd.DataFrame(inj_rows).to_parquet(os.path.join(root_dir, f"inj_{season}.parquet"), index=False)

    pd.DataFrame(games_rows).to_csv(os.path.join(root_dir, "games.csv"), index=False)
    pd.DataFrame(nfelo_rows).to_csv(os.path.join(root_dir, "nfelo_games.csv"), index=False)
    pd.DataFrame(fcst_rows).to_csv(os.path.join(root_dir, "forecast_wind.csv"), index=False)


# ---------------------------------------------------------------------------
# Test Suites
# ---------------------------------------------------------------------------

class TestPBPAndFeatureMath(unittest.TestCase):
    """Test 1: Garbage-time WP filter, neutral pace, PROE, and Red-Zone regression math."""

    def test_garbage_time_filter_pace_proe_and_rz(self):
        rows = [
            # Drive 1: 3 neutral plays (0.20 <= wp <= 0.80, half_sec > 120), dt = 30s, 24s -> mean 27.0s
            # Pass/xpass: (1 - 0.50 = +0.50), (0 - 0.60 = -0.60), (1 - 0.40 = +0.60) -> proe_sum = +0.50, n = 3
            dict(game_id="G1", season=2022, week=1, play_id=1, posteam="KC", defteam="BUF",
                 epa=0.5, qb_dropback=1, rush=0, **{"pass": 1}, qb_kneel=0, qb_spike=0, two_point_attempt=0,
                 id="QB1", wp=0.50, qtr=1, game_seconds_remaining=3500.0, half_seconds_remaining=1700.0,
                 xpass=0.50, fixed_drive=1, yardline_100=50.0, touchdown=0, pass_touchdown=0, rush_touchdown=0),
            dict(game_id="G1", season=2022, week=1, play_id=2, posteam="KC", defteam="BUF",
                 epa=-0.2, qb_dropback=0, rush=1, **{"pass": 0}, qb_kneel=0, qb_spike=0, two_point_attempt=0,
                 id=None, wp=0.55, qtr=1, game_seconds_remaining=3470.0, half_seconds_remaining=1670.0,
                 xpass=0.60, fixed_drive=1, yardline_100=18.0, touchdown=0, pass_touchdown=0, rush_touchdown=0),
            dict(game_id="G1", season=2022, week=1, play_id=3, posteam="KC", defteam="BUF",
                 epa=1.5, qb_dropback=1, rush=0, **{"pass": 1}, qb_kneel=0, qb_spike=0, two_point_attempt=0,
                 id="QB1", wp=0.60, qtr=1, game_seconds_remaining=3446.0, half_seconds_remaining=1646.0,
                 xpass=0.40, fixed_drive=1, yardline_100=10.0, touchdown=1, pass_touchdown=1, rush_touchdown=0),

            # Drive 2: Boundary WP (0.05 and 0.95 MUST be included in GT EPA, excluded from neutral 0.20..0.80)
            # Also enters RZ (yardline_100 <= 20) and fails to score TD
            dict(game_id="G1", season=2022, week=1, play_id=4, posteam="KC", defteam="BUF",
                 epa=0.4, qb_dropback=1, rush=0, **{"pass": 1}, qb_kneel=0, qb_spike=0, two_point_attempt=0,
                 id="QB1", wp=0.05, qtr=2, game_seconds_remaining=2000.0, half_seconds_remaining=200.0,
                 xpass=0.80, fixed_drive=2, yardline_100=15.0, touchdown=0, pass_touchdown=0, rush_touchdown=0),
            dict(game_id="G1", season=2022, week=1, play_id=5, posteam="KC", defteam="BUF",
                 epa=0.1, qb_dropback=0, rush=1, **{"pass": 0}, qb_kneel=0, qb_spike=0, two_point_attempt=0,
                 id=None, wp=0.95, qtr=2, game_seconds_remaining=1980.0, half_seconds_remaining=180.0,
                 xpass=0.20, fixed_drive=2, yardline_100=12.0, touchdown=0, pass_touchdown=0, rush_touchdown=0),

            # Drive 3: 2-minute drill (half_seconds_remaining <= 120) -> included in GT EPA, excluded from neutral pace/PROE
            # Also scores RZ TD
            dict(game_id="G1", season=2022, week=1, play_id=6, posteam="KC", defteam="BUF",
                 epa=0.6, qb_dropback=1, rush=0, **{"pass": 1}, qb_kneel=0, qb_spike=0, two_point_attempt=0,
                 id="QB1", wp=0.50, qtr=2, game_seconds_remaining=1900.0, half_seconds_remaining=100.0,
                 xpass=0.90, fixed_drive=3, yardline_100=19.0, touchdown=0, pass_touchdown=0, rush_touchdown=0),
            dict(game_id="G1", season=2022, week=1, play_id=7, posteam="KC", defteam="BUF",
                 epa=1.0, qb_dropback=0, rush=1, **{"pass": 0}, qb_kneel=0, qb_spike=0, two_point_attempt=0,
                 id=None, wp=0.55, qtr=2, game_seconds_remaining=1890.0, half_seconds_remaining=90.0,
                 xpass=0.85, fixed_drive=3, yardline_100=5.0, touchdown=1, pass_touchdown=0, rush_touchdown=1),

            # Garbage time plays (wp < 0.05 and wp > 0.95) with giant fake EPA MUST BE EXCLUDED from GT EPA & RZ!
            dict(game_id="G1", season=2022, week=1, play_id=8, posteam="KC", defteam="BUF",
                 epa=100.0, qb_dropback=1, rush=0, **{"pass": 1}, qb_kneel=0, qb_spike=0, two_point_attempt=0,
                 id="QB1", wp=0.04, qtr=4, game_seconds_remaining=300.0, half_seconds_remaining=300.0,
                 xpass=0.90, fixed_drive=4, yardline_100=10.0, touchdown=1, pass_touchdown=1, rush_touchdown=0),
            dict(game_id="G1", season=2022, week=1, play_id=9, posteam="KC", defteam="BUF",
                 epa=-100.0, qb_dropback=0, rush=1, **{"pass": 0}, qb_kneel=0, qb_spike=0, two_point_attempt=0,
                 id=None, wp=0.96, qtr=4, game_seconds_remaining=250.0, half_seconds_remaining=250.0,
                 xpass=0.10, fixed_drive=5, yardline_100=10.0, touchdown=0, pass_touchdown=0, rush_touchdown=0),

            # Kneel, spike, two-point attempt MUST BE EXCLUDED completely!
            dict(game_id="G1", season=2022, week=1, play_id=10, posteam="KC", defteam="BUF",
                 epa=-5.0, qb_dropback=0, rush=1, **{"pass": 0}, qb_kneel=1, qb_spike=0, two_point_attempt=0,
                 id=None, wp=0.50, qtr=4, game_seconds_remaining=200.0, half_seconds_remaining=200.0,
                 xpass=0.10, fixed_drive=6, yardline_100=50.0, touchdown=0, pass_touchdown=0, rush_touchdown=0),
            dict(game_id="G1", season=2022, week=1, play_id=11, posteam="KC", defteam="BUF",
                 epa=-5.0, qb_dropback=1, rush=0, **{"pass": 1}, qb_kneel=0, qb_spike=1, two_point_attempt=0,
                 id="QB1", wp=0.50, qtr=4, game_seconds_remaining=190.0, half_seconds_remaining=190.0,
                 xpass=0.90, fixed_drive=6, yardline_100=50.0, touchdown=0, pass_touchdown=0, rush_touchdown=0),
            dict(game_id="G1", season=2022, week=1, play_id=12, posteam="KC", defteam="BUF",
                 epa=2.0, qb_dropback=1, rush=0, **{"pass": 1}, qb_kneel=0, qb_spike=0, two_point_attempt=1,
                 id="QB1", wp=0.50, qtr=4, game_seconds_remaining=180.0, half_seconds_remaining=180.0,
                 xpass=0.50, fixed_drive=6, yardline_100=2.0, touchdown=0, pass_touchdown=0, rush_touchdown=0),
        ]
        t_df, q_df = TV2.summarize_pbp_df(pd.DataFrame(rows))
        self.assertEqual(len(t_df), 1)
        r = t_df.iloc[0]

        # 9 valid scrimmage plays total (excluding kneel, spike, 2pt)
        self.assertEqual(int(r.tot_plays), 9)

        # Garbage-time filtered (0.05 <= wp <= 0.95): plays 1..7 only (4 dropbacks, 3 rushes)
        self.assertEqual(int(r.db_gt), 4)
        self.assertAlmostEqual(float(r.epa_db_gt), 0.5 + 1.5 + 0.4 + 0.6, places=9)
        self.assertEqual(int(r.ru_gt), 3)
        self.assertAlmostEqual(float(r.epa_ru_gt), -0.2 + 0.1 + 1.0, places=9)

        # Neutral-script pace: only plays 2 & 3 on Drive 1 have valid neutral predecessor (30s and 24s)
        self.assertEqual(int(r.spp_n), 2)
        self.assertAlmostEqual(float(r.spp_sum / r.spp_n), 27.0, places=9)

        # Neutral-script PROE: plays 1, 2, 3 only -> (1-0.5)+(0-0.6)+(1-0.4) = +0.5
        self.assertEqual(int(r.proe_n), 3)
        self.assertAlmostEqual(float(r.proe_sum), 0.50, places=9)

        # Red-Zone trips (garbage-time filtered): Drives 1 (TD), 2 (no TD), 3 (TD) -> 3 trips, 2 TDs
        self.assertEqual(int(r.rz_trips), 3)
        self.assertEqual(int(r.rz_tds), 2)

        # QB dropbacks exclude garbage-time play 8 (+100 EPA)
        self.assertEqual(len(q_df), 1)
        self.assertEqual(int(q_df.iloc[0].db), 4)
        self.assertAlmostEqual(float(q_df.iloc[0].epa), 3.0, places=9)

    def test_red_zone_regression_tracker_direction_and_shrinkage(self):
        rz = TV2.RedZoneTracker()
        rz.pre("HOT", 2022)
        rz.pre("COLD", 2022)
        # Before any games, excess above league mean is identically 0
        self.assertAlmostEqual(rz.reg_sum("HOT", "COLD"), 0.0, places=12)

        # HOT converts 10/10 RZ trips against COLD (and COLD converts 0/10 against HOT)
        rz.update("HOT", "COLD", rz_tds=10.0, rz_trips=10.0)
        rz.update("COLD", "HOT", rz_tds=0.0, rz_trips=10.0)

        mu = rz.league_mean
        self.assertGreater(rz.off_rate("HOT"), mu)
        self.assertLess(rz.off_rate("COLD"), mu)
        self.assertGreater(rz.def_rate("COLD"), mu)
        self.assertLess(rz.def_rate("HOT"), mu)

        # Matchup of a hot offense (HOT2) vs a leaky defense (LEAK) has strongly positive RZ excess
        rz.pre("HOT2", 2022)
        rz.pre("LEAK", 2022)
        rz.update("HOT2", "LEAK", rz_tds=8.0, rz_trips=8.0)
        self.assertGreater(rz.reg_sum("HOT2", "LEAK"), 0.25)

        # Season transition pulls rates closer to league mean
        pre_rate = rz.off_rate("HOT")
        rz.pre("HOT", 2023)
        post_rate = rz.off_rate("HOT")
        self.assertLess(abs(post_rate - rz.league_mean), abs(pre_rate - rz.league_mean))


class TestCausalityAndVariantF(unittest.TestCase):
    """Test 2: Strict causality / future-scramble check, ghost-QB pruning, and week-clustered t-stat."""

    def test_future_scramble_2020_plus_moves_zero_2015_2019_features_or_predictions(self):
        with tempfile.TemporaryDirectory() as tmp1, tempfile.TemporaryDirectory() as tmp2:
            make_synthetic_nfl_dir(tmp1, start_season=2011, end_season=2026, seed=101)
            make_synthetic_nfl_dir(tmp2, start_season=2011, end_season=2026, seed=101)

            # Corrupt/scramble ALL 2020+ games.csv scores/lines AND ALL 2020+ pbp parquet files on disk
            g2_path = os.path.join(tmp2, "games.csv")
            g2 = pd.read_csv(g2_path)
            rng = np.random.default_rng(999)
            m20 = g2["season"] >= 2020
            idx = g2.index[m20].to_numpy()
            perm = rng.permutation(idx)
            for col in ("home_score", "away_score", "result", "total", "total_line", "spread_line"):
                g2.loc[idx, col] = g2.loc[perm, col].to_numpy()
            # Also add a large shift to 2020+ totals so 2020+ predictions MUST change
            g2.loc[m20, "home_score"] = g2.loc[m20, "home_score"] + 14
            g2.loc[m20, "total"] = g2.loc[m20, "home_score"] + g2.loc[m20, "away_score"]
            g2.to_csv(g2_path, index=False)

            for yr in range(2020, 2027):
                p_path = os.path.join(tmp2, f"pbp_{yr}.parquet")
                p = pd.read_parquet(p_path)
                p["epa"] = -p["epa"] + 2.5
                p["xpass"] = np.clip(1.0 - p["xpass"], 0.05, 0.95)
                p.to_parquet(p_path, index=False)

            res1 = TV2.run_pipeline(tmp1, first_train=2011, first_test=2015, last_test=2025)
            res2 = TV2.run_pipeline(tmp2, first_train=2011, first_test=2015, last_test=2025)

            df1 = res1["df"]
            df2 = res2["df"]

            pre1 = df1[(df1["season"] >= 2015) & (df1["season"] <= 2019)].reset_index(drop=True)
            pre2 = df2[(df2["season"] >= 2015) & (df2["season"] <= 2019)].reset_index(drop=True)
            self.assertGreater(len(pre1), 50)

            check_cols = TV2.FEATS + ["pt_v2"]
            for col in check_cols:
                a1 = pre1[col].to_numpy(dtype=float)
                a2 = pre2[col].to_numpy(dtype=float)
                max_diff = float(np.nanmax(np.abs(a1 - a2)))
                self.assertEqual(max_diff, 0.0, f"Causality leak in column '{col}': max_diff={max_diff}")

            # Verify 2021+ predictions actually changed after scrambling 2020+ (non-vacuous test)
            post1 = df1[df1["season"] >= 2021]["pt_v2"].to_numpy(dtype=float)
            post2 = df2[df2["season"] >= 2021]["pt_v2"].to_numpy(dtype=float)
            self.assertGreater(float(np.nanmax(np.abs(post1 - post2))), 0.5)

    def test_variant_f_ghost_qb_pruning_and_week1_usual_qb(self):
        # Season 2021: BUF has QB_GHOST (great EPA) who retires before 2022, and QB_BAK on roster in 2022.
        # Season 2022 Week 1: BUF uses usual QB level (qgap == 0).
        # Season 2022 Week 2: QB_NEW is Out -> must pick QB_BAK (on roster), NEVER QB_GHOST!
        games = pd.DataFrame([
            dict(game_id="2021_01_KC_BUF", season=2021, week=1, game_type="REG", gameday="2021-09-12", gametime="13:00",
                 weekday="Sunday", home_team="BUF", away_team="KC", home_score=31, away_score=24, result=7.0, total=55.0,
                 spread_line=3.0, total_line=48.0, location="Home", roof="outdoors", wind=5.0, stadium_id="BUF00",
                 home_qb_id="QB_GHOST", away_qb_id="QB_KC"),
            dict(game_id="2021_02_KC_BUF", season=2021, week=2, game_type="REG", gameday="2021-09-19", gametime="13:00",
                 weekday="Sunday", home_team="BUF", away_team="KC", home_score=24, away_score=20, result=4.0, total=44.0,
                 spread_line=2.0, total_line=46.0, location="Home", roof="outdoors", wind=5.0, stadium_id="BUF00",
                 home_qb_id="QB_GHOST", away_qb_id="QB_KC"),
            dict(game_id="2022_01_KC_BUF", season=2022, week=1, game_type="REG", gameday="2022-09-11", gametime="13:00",
                 weekday="Sunday", home_team="BUF", away_team="KC", home_score=27, away_score=21, result=6.0, total=48.0,
                 spread_line=2.5, total_line=47.0, location="Home", roof="outdoors", wind=5.0, stadium_id="BUF00",
                 home_qb_id="QB_NEW", away_qb_id="QB_KC"),
            dict(game_id="2022_02_KC_BUF", season=2022, week=2, game_type="REG", gameday="2022-09-18", gametime="13:00",
                 weekday="Sunday", home_team="BUF", away_team="KC", home_score=17, away_score=24, result=-7.0, total=41.0,
                 spread_line=-1.0, total_line=43.0, location="Home", roof="outdoors", wind=5.0, stadium_id="BUF00",
                 home_qb_id="QB_BAK", away_qb_id="QB_KC"),
        ])
        team_pbp = pd.DataFrame([
            dict(game_id="2021_01_KC_BUF", season=2021, week=1, posteam="BUF", defteam="KC", tot_plays=60, db_gt=30, epa_db_gt=12.0, ru_gt=30, epa_ru_gt=0.0, spp_sum=0, spp_n=0, proe_sum=0, proe_n=0, rz_trips=0, rz_tds=0),
            dict(game_id="2021_02_KC_BUF", season=2021, week=2, posteam="BUF", defteam="KC", tot_plays=60, db_gt=30, epa_db_gt=6.0, ru_gt=30, epa_ru_gt=0.0, spp_sum=0, spp_n=0, proe_sum=0, proe_n=0, rz_trips=0, rz_tds=0),
            dict(game_id="2022_01_KC_BUF", season=2022, week=1, posteam="BUF", defteam="KC", tot_plays=60, db_gt=30, epa_db_gt=5.0, ru_gt=30, epa_ru_gt=0.0, spp_sum=0, spp_n=0, proe_sum=0, proe_n=0, rz_trips=0, rz_tds=0),
        ])
        qb_pbp = pd.DataFrame([
            dict(game_id="2021_01_KC_BUF", season=2021, week=1, posteam="BUF", defteam="KC", id="QB_GHOST", db=30, epa=12.0),
            dict(game_id="2021_02_KC_BUF", season=2021, week=2, posteam="BUF", defteam="KC", id="QB_BAK", db=8, epa=-2.0),
            dict(game_id="2021_02_KC_BUF", season=2021, week=2, posteam="BUF", defteam="KC", id="QB_GHOST", db=22, epa=8.0),
            dict(game_id="2022_01_KC_BUF", season=2022, week=1, posteam="BUF", defteam="KC", id="QB_NEW", db=30, epa=5.0),
        ])
        # 2022 roster: QB_GHOST is GONE! Only QB_NEW and QB_BAK are on BUF.
        season_rosters = {
            (2022, "BUF"): {"QB_NEW", "QB_BAK"},
            (2022, "KC"): {"QB_KC"},
        }
        # 2022 Week 2: QB_NEW is Out!
        inj_set = {(2022, 2, "QB_NEW")}

        df = TV2.build_totals_dataset(games, team_pbp, qb_pbp, inj_set=inj_set, season_rosters=season_rosters)

        # 2022 Week 1: uses usual QB level (early_qb_h is NA/None, qgap_sum == 0.0)
        wk1 = df[df["gid"] == "2022_01_KC_BUF"].iloc[0]
        self.assertTrue(pd.isna(wk1["early_qb_h"]))
        self.assertAlmostEqual(float(wk1["qgap_sum"]), 0.0, places=12)

        # 2022 Week 2: QB_NEW is Out, QB_GHOST is pruned -> MUST choose QB_BAK (NOT QB_GHOST!)
        wk2 = df[df["gid"] == "2022_02_KC_BUF"].iloc[0]
        self.assertEqual(wk2["early_qb_h"], "QB_BAK")
        self.assertNotEqual(wk2["early_qb_h"], "QB_GHOST")

    def test_week_clustered_t_stat_exact_identities(self):
        # With singleton clusters, CR1 cluster-robust t MUST equal standard 1-sample t-stat
        x = np.array([1.2, -0.5, 2.3, 0.8, -0.1, 1.7, 0.4, 1.9], dtype=float)
        clusters_single = [(2020, i) for i in range(len(x))]
        t_cl = TV2.week_clustered_t(x, clusters_single)
        t_std = float(np.mean(x) / (np.std(x, ddof=1) / math.sqrt(len(x))))
        self.assertAlmostEqual(t_cl, t_std, places=10)

        # With positive within-cluster correlation (duplicating each observation within its cluster),
        # clustered t MUST stay identical (not artificially inflated by sqrt(2) like naive t!)
        x_dup = np.repeat(x, 2)
        cl_dup = [c for c in clusters_single for _ in range(2)]
        t_cl_dup = TV2.week_clustered_t(x_dup, cl_dup)
        self.assertAlmostEqual(t_cl_dup, t_cl, places=10)

    def test_pts_baseline_exact_parity_with_games_py(self):
        pp = TV2.Pts(TV2.PTS_NFL)
        pp.pre("BUF", 2023)
        pp.pre("KC", 2023)
        ph, pa = pp.proj("BUF", "KC", neutral=False)
        self.assertAlmostEqual(ph, 22.8, places=12)
        self.assertAlmostEqual(pa, 21.2, places=12)
        self.assertAlmostEqual(ph + pa, 44.0, places=12)
        pp.update("BUF", "KC", 27.0, 20.0, neutral=False)
        self.assertAlmostEqual(pp.O["BUF"], 0.03 * 4.2, places=12)
        self.assertAlmostEqual(pp.D["KC"], 0.03 * 4.2, places=12)
        self.assertAlmostEqual(pp.O["KC"], 0.03 * (-1.2), places=12)
        self.assertAlmostEqual(pp.D["BUF"], 0.03 * (-1.2), places=12)
        self.assertAlmostEqual(pp.mu, 22.0 + 0.004 * 1.5, places=12)
        # Season reversion: multiply O and D by (1 - 0.4) = 0.6
        pp.pre("BUF", 2024)
        self.assertAlmostEqual(pp.O["BUF"], 0.6 * 0.03 * 4.2, places=12)

    def test_inner_cv_scaler_uses_only_inner_tr(self):
        # Verify inner-CV standardization strictly uses inner_tr (no leak from inner_va).
        rng = np.random.default_rng(123)
        rows = []
        for s in range(2011, 2016):
            for i in range(20):
                x1 = float(rng.normal(0.0, 1.0))
                # Season 2014 (in inner_va for test season 2015) has shifted x2 scale
                x2 = float(rng.normal(50.0, 10.0)) if s == 2014 else float(rng.normal(0.0, 1.0))
                y = 44.0 + 2.0 * x1 + float(rng.normal(0.0, 0.2))
                rows.append(dict(season=s, week=(i % 4) + 1, tot=y, f1=x1, f2=x2))
        df = pd.DataFrame(rows)
        out, logs = TV2.fit_predict_totals(df, feats=["f1", "f2"], first_train=2011, first_test=2015, alphas=(1.0, 100.0))
        self.assertEqual(len(logs), 1)
        # Independently compute inner-CV MAE using ONLY inner_tr (2011) scaler
        tr = df[df["season"] < 2015]
        inner_tr = tr[tr["season"] < 2012]
        inner_va = tr[tr["season"] >= 2012]
        mu_in, sc_in = TV2._standardize_fit(inner_tr[["f1", "f2"]].to_numpy(dtype=float))
        y_in_mu = float(inner_tr["tot"].mean())
        X_in_tr = (inner_tr[["f1", "f2"]].to_numpy(dtype=float) - mu_in) / sc_in
        X_in_va = (inner_va[["f1", "f2"]].to_numpy(dtype=float) - mu_in) / sc_in
        maes = {}
        for a in (1.0, 100.0):
            b = TV2._ridge_fit(X_in_tr, inner_tr["tot"].to_numpy(dtype=float) - y_in_mu, a)
            maes[a] = float(np.mean(np.abs(inner_va["tot"].to_numpy(dtype=float) - (y_in_mu + X_in_va @ b))))
        expected_alpha = min(maes, key=maes.get)
        self.assertEqual(logs[0]["alpha"], expected_alpha)
        self.assertTrue(out[out["season"] == 2015]["pt_v2"].notna().all())


class TestFixedOutdoorVsRetractable(unittest.TestCase):
    """Test 3: Fixed-outdoor vs retractable-roof filtering (DAL/ATL/HOU/IND/ARI)."""

    def test_retractable_clubs_never_fixed_outdoor_even_when_open(self):
        retractable_cases = [
            ("DAL", "DAL00"),
            ("ATL", "ATL97"),
            ("HOU", "HOU00"),
            ("IND", "IND00"),
            ("ARI", "PHO00"),
        ]
        for team, sid in retractable_cases:
            for roof_val in ("open", "closed", "outdoors", None):
                # With known stadium_id
                v1 = TV2.classify_venue(sid, roof_val, home_team=team, neutral=False)
                self.assertFalse(v1["is_fixed_outdoor"], f"{team}/{sid} roof={roof_val} must NOT be fixed outdoor")
                self.assertTrue(v1["is_retractable"], f"{team}/{sid} must be retractable")
                # Even without stadium_id
                v2 = TV2.classify_venue(None, roof_val, home_team=team, neutral=False)
                self.assertFalse(v2["is_fixed_outdoor"], f"{team}/None roof={roof_val} must NOT be fixed outdoor")

        # Unknown stadium with roof == "open" is STILL never fixed outdoor
        self.assertFalse(TV2.is_fixed_outdoor_venue("UNK99", "open", home_team="BUF"))

    def test_fixed_outdoor_wind_interaction_and_zero_on_retractable_open(self):
        games = pd.DataFrame([
            # Fixed outdoor BUF with 20 mph wind -> wind_excess = 8.0
            dict(game_id="G_BUF", season=2023, week=1, game_type="REG", gameday="2023-09-10", gametime="13:00",
                 weekday="Sunday", home_team="BUF", away_team="KC", home_score=20, away_score=17, result=3.0, total=37.0,
                 spread_line=1.0, total_line=46.0, location="Home", roof="outdoors", wind=20.0, stadium_id="BUF00",
                 home_qb_id="Q1", away_qb_id="Q2"),
            # Fixed outdoor CHI with 10 mph wind (below 12 mph threshold) -> wind_excess = 0.0
            dict(game_id="G_CHI", season=2023, week=1, game_type="REG", gameday="2023-09-10", gametime="13:00",
                 weekday="Sunday", home_team="CHI", away_team="GB", home_score=21, away_score=20, result=1.0, total=41.0,
                 spread_line=-1.0, total_line=42.0, location="Home", roof="outdoors", wind=10.0, stadium_id="CHI98",
                 home_qb_id="Q3", away_qb_id="Q4"),
            # Retractable DAL with roof="open" and 22 mph wind -> MUST have is_fixed_outdoor=0, wind_excess=0, wind_x_pass=0
            dict(game_id="G_DAL", season=2023, week=1, game_type="REG", gameday="2023-09-10", gametime="13:00",
                 weekday="Sunday", home_team="DAL", away_team="PHI", home_score=28, away_score=24, result=4.0, total=52.0,
                 spread_line=2.0, total_line=49.0, location="Home", roof="open", wind=22.0, stadium_id="DAL00",
                 home_qb_id="Q5", away_qb_id="Q6"),
            # Fixed dome DET -> is_dome_closed=1, is_fixed_outdoor=0, wind_excess=0
            dict(game_id="G_DET", season=2023, week=1, game_type="REG", gameday="2023-09-10", gametime="13:00",
                 weekday="Sunday", home_team="DET", away_team="NO", home_score=31, away_score=28, result=3.0, total=59.0,
                 spread_line=3.0, total_line=50.0, location="Home", roof="dome", wind=np.nan, stadium_id="DET00",
                 home_qb_id="Q7", away_qb_id="Q8"),
        ])
        empty_t, empty_q = TV2.summarize_pbp_df(pd.DataFrame())
        # Dec 20, 2026 audit: wind enters the model from the forecast only. Measured wind alone must leave both inputs at zero.
        meas_only = TV2.build_totals_dataset(games, empty_t, empty_q).set_index("gid")
        self.assertAlmostEqual(meas_only.loc["G_BUF", "wind_excess"], 0.0, places=9)
        self.assertAlmostEqual(meas_only.loc["G_BUF", "wind_x_pass"], 0.0, places=9)
        self.assertAlmostEqual(meas_only.loc["G_BUF", "wind"], 20.0, places=9)
        fc = {"G_BUF": 20.0, "G_CHI": 10.0, "G_DAL": 22.0}
        df = TV2.build_totals_dataset(games, empty_t, empty_q, forecast_wind=fc).set_index("gid")

        self.assertEqual(df.loc["G_BUF", "is_fixed_outdoor"], 1.0)
        self.assertEqual(df.loc["G_BUF", "is_dome_closed"], 0.0)
        self.assertAlmostEqual(df.loc["G_BUF", "wind_excess"], 8.0, places=9)
        self.assertAlmostEqual(df.loc["G_BUF", "wind_x_pass"], 8.0 * TV2.PR_PRIOR, places=9)

        self.assertEqual(df.loc["G_CHI", "is_fixed_outdoor"], 1.0)
        self.assertAlmostEqual(df.loc["G_CHI", "wind_excess"], 0.0, places=9)
        self.assertAlmostEqual(df.loc["G_CHI", "wind_x_pass"], 0.0, places=9)

        self.assertEqual(df.loc["G_DAL", "is_fixed_outdoor"], 0.0)
        self.assertEqual(df.loc["G_DAL", "is_retractable"], 1)
        self.assertAlmostEqual(df.loc["G_DAL", "wind_excess"], 0.0, places=9)
        self.assertAlmostEqual(df.loc["G_DAL", "wind_x_pass"], 0.0, places=9)

        self.assertEqual(df.loc["G_DET", "is_dome_closed"], 1.0)
        self.assertEqual(df.loc["G_DET", "is_fixed_outdoor"], 0.0)
        self.assertAlmostEqual(df.loc["G_DET", "wind_excess"], 0.0, places=9)


class TestWongTeaserBench(unittest.TestCase):
    """Test 4: Wong teaser leg qualification, teaser line arithmetic, push handling, and breakeven math."""

    def test_wong_qualification_and_line_arithmetic(self):
        # Home favorite -8.0 (spread_line = +8.0) -> teased to -2.0
        q_win = TV2.qualify_wong_leg(+8.0, +3.0)
        self.assertEqual((q_win["side"], q_win["role"], q_win["orig_spread"], q_win["teased_spread"], q_win["outcome"]),
                         ("home", "fav", -8.0, -2.0, "win"))
        q_push = TV2.qualify_wong_leg(+8.0, +2.0)
        self.assertEqual(q_push["outcome"], "push")
        q_loss = TV2.qualify_wong_leg(+8.0, +1.0)
        self.assertEqual(q_loss["outcome"], "loss")

        # Home underdog +2.0 (spread_line = -2.0) -> teased to +8.0
        d_win = TV2.qualify_wong_leg(-2.0, -7.0)
        self.assertEqual((d_win["side"], d_win["role"], d_win["orig_spread"], d_win["teased_spread"], d_win["outcome"]),
                         ("home", "dog", +2.0, +8.0, "win"))
        d_push = TV2.qualify_wong_leg(-2.0, -8.0)
        self.assertEqual(d_push["outcome"], "push")
        d_loss = TV2.qualify_wong_leg(-2.0, -9.0)
        self.assertEqual(d_loss["outcome"], "loss")

        # Away favorite -7.5 (spread_line = -7.5) -> teased to -1.5
        af_win = TV2.qualify_wong_leg(-7.5, -2.0)
        self.assertEqual((af_win["side"], af_win["role"], af_win["orig_spread"], af_win["teased_spread"], af_win["outcome"]),
                         ("away", "fav", -7.5, -1.5, "win"))
        af_loss = TV2.qualify_wong_leg(-7.5, -1.0)
        self.assertEqual(af_loss["outcome"], "loss")

        # Away underdog +2.5 (spread_line = +2.5) -> teased to +8.5
        ad_win = TV2.qualify_wong_leg(+2.5, +8.0)
        self.assertEqual((ad_win["side"], ad_win["role"], ad_win["orig_spread"], ad_win["teased_spread"], ad_win["outcome"]),
                         ("away", "dog", +2.5, +8.5, "win"))
        ad_loss = TV2.qualify_wong_leg(+2.5, +9.0)
        self.assertEqual(ad_loss["outcome"], "loss")

        # Non-qualifying spreads must return None
        for bad_spr in (0.0, 0.5, 1.0, -1.0, 3.0, -3.0, 6.5, -6.5, 7.0, -7.0, 9.0, -9.0, 10.5, -10.5):
            self.assertIsNone(TV2.qualify_wong_leg(bad_spr, 3.0), f"spread {bad_spr} should NOT qualify")

    def test_wong_breakeven_and_push_roi_math(self):
        # Exact mathematical 2-leg breakeven per leg: sqrt(|A| / (|A| + 100))
        expected = {
            -110: math.sqrt(110.0 / 210.0),  # 0.72374686...
            -115: math.sqrt(115.0 / 215.0),  # 0.73135745...
            -120: math.sqrt(120.0 / 220.0),  # 0.73854895...
            -125: math.sqrt(125.0 / 225.0),  # 0.74535599...
        }
        for px, exp_be in expected.items():
            be = TV2.wong_breakeven(px)
            self.assertAlmostEqual(be, exp_be, places=12)
            # At zero pushes and exact breakeven win rate, BOTH rules give ROI == 0.0
            self.assertAlmostEqual(TV2.wong_roi_from_rates(be, 0.0, px, ties_push=True), 0.0, places=12)
            self.assertAlmostEqual(TV2.wong_roi_from_rates(be, 0.0, px, ties_push=False), 0.0, places=12)

        # With pushes present: ties=push strictly beats ties=lose and matches exact formula
        pw, pp = 0.72, 0.05
        b = 100.0 / 120.0
        roi_push = TV2.wong_roi_from_rates(pw, pp, -120, ties_push=True)
        roi_lose = TV2.wong_roi_from_rates(pw, pp, -120, ties_push=False)
        self.assertAlmostEqual(roi_push, pw * pw * b - (1.0 - (pw + pp) ** 2), places=12)
        self.assertAlmostEqual(roi_lose, pw * pw * (1.0 + b) - 1.0, places=12)
        self.assertGreater(roi_push, roi_lose)

    def test_wong_low_total_filter(self):
        df = pd.DataFrame([
            dict(season=2022, week=1, gid="G1", spr=+8.0, tl=43.5, res=+3.0),   # fav win, low total (<=44)
            dict(season=2022, week=1, gid="G2", spr=+8.0, tl=44.0, res=+2.0),   # fav push, low total (<=44 boundary!)
            dict(season=2022, week=1, gid="G3", spr=-2.0, tl=44.5, res=-9.0),   # dog loss, high total (>44)
            dict(season=2022, week=2, gid="G4", spr=+3.5, tl=40.0, res=+7.0),   # non-qualifying spread
        ])
        all_legs = TV2.extract_wong_legs(df, "spr", "tl", low_total_cap=None)
        low_legs = TV2.extract_wong_legs(df, "spr", "tl", low_total_cap=44.0)
        self.assertEqual(len(all_legs), 3)
        self.assertEqual(len(low_legs), 2)
        self.assertEqual(set(low_legs["gid"]), {"G1", "G2"})
        s_low = TV2.evaluate_wong_slice(low_legs)
        self.assertEqual((s_low["w"], s_low["l"], s_low["p"]), (1, 0, 1))
        self.assertAlmostEqual(s_low["push_pct"], 0.50, places=9)
        self.assertAlmostEqual(s_low["win_pct_excl_push"], 1.00, places=9)
        self.assertAlmostEqual(s_low["win_pct_incl_push"], 0.50, places=9)


class TestEndToEndCLI(unittest.TestCase):
    """Test 5: End-to-end synthetic multi-season CLI test."""

    def test_cli_runs_cleanly_with_parquet_and_json_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            data_dir = os.path.join(tmp, "nfl_public")
            os.makedirs(data_dir, exist_ok=True)
            make_synthetic_nfl_dir(data_dir, start_season=2011, end_season=2026, seed=7)

            pq_out = os.path.join(tmp, "out", "totals_v2.parquet")
            js_out = os.path.join(tmp, "out", "totals_v2.json")
            fcst_csv = os.path.join(data_dir, "forecast_wind.csv")
            script = os.path.join(HERE, "nfl_totals_v2.py")

            env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")

            # Run 1: Parquet output + forecast wind
            p1 = subprocess.run(
                [sys.executable, script, data_dir, "--out", pq_out, "--forecast-wind", fcst_csv, "--first-train", "2011"],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(p1.returncode, 0, f"CLI failed (parquet):\nSTDERR:\n{p1.stderr}\nSTDOUT:\n{p1.stdout}")
            self.assertTrue(os.path.exists(pq_out))
            out_df = pd.read_parquet(pq_out)
            self.assertIn("pt_v2", out_df.columns)
            self.assertIn("pt_base", out_df.columns)
            self.assertTrue(out_df[out_df["season"] >= 2015]["pt_v2"].notna().all())

            # Verify crisp Markdown sections & clean style (no em dashes)
            md = p1.stdout
            self.assertIn("## Pre-Registered Verdict Summary", md)
            self.assertIn("## Part 1: NFL Totals v2 Walk-Forward Evaluation", md)
            self.assertIn("### Fixed-Outdoor Wind Unders", md)
            self.assertIn("## Part 2: Pre-Registered 6-Point Wong Teaser Shadow Bench", md)
            self.assertIn("2026 Holdout", md)
            self.assertIn("10-19 mph (Forecast)", md)
            self.assertNotIn("\u2014", md)  # Zero em dashes

            # Run 2: JSON output
            p2 = subprocess.run(
                [sys.executable, script, data_dir, "--out", js_out, "--first-train", "2011"],
                capture_output=True,
                text=True,
                env=env,
                check=False,
            )
            self.assertEqual(p2.returncode, 0, f"CLI failed (json):\nSTDERR:\n{p2.stderr}")
            self.assertTrue(os.path.exists(js_out))
            with open(js_out, "r", encoding="utf-8") as f:
                payload = json.load(f)
            self.assertIn("verdicts", payload)
            self.assertIn("totals", payload)
            self.assertIn("wong_primary", payload)
            self.assertGreaterEqual(len(payload["verdicts"]), 7)


if __name__ == "__main__":
    unittest.main(verbosity=2)
