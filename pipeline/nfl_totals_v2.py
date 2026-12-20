"""NFL Totals v2 + Fixed-Outdoor Wind + Wong Teaser Shadow Bench (READ-ONLY).

Drop-in quantitative research bench for Fair Line (ManddoMundo/Props-app).
Nothing here modifies production files, prices live markets, or writes to books.

CLI:
    python3 nfl_totals_v2.py <nfl_public_dir> [--out <parquet_or_json>]
                             [--forecast-wind <csv>] [--scramble-from <season>]

Reads from <nfl_public_dir>:
  - games.csv (fallback: nfl_games.csv)
  - pbp_<y>.parquet (2006-2026 / 2015-2026; fallback: nfl_play_by_play_<y>.parquet)
  - roster_<y>.parquet (optional; fallback: nfl_roster_<y>.parquet, rosters_<y>.parquet)
  - inj_<y>.parquet (optional; fallback: nfl_injuries_<y>.parquet)
  - nfelo_games.csv (optional; opening spreads and totals, matching nfl_gbench.py)
  - forecast_wind.csv (optional, or passed via --forecast-wind)

Part 1 - NFL Totals v2 Walk-Forward Model (2015-2025 evaluated, 2026 held out):
  Strictly causal features updated ONLY after each game completes:
    1. Baseline Pts total (exact games.py Pts class reproduction)
    2. Garbage-time-filtered (0.05 <= wp <= 0.95) opponent-adjusted Pass/Rush EPA sums
    3. Neutral-script Pace (plays/game & seconds/play) and PROE sums
    4. Red-Zone TD conversion rate regression vs causal league mean
    5. Roster-pruned Early QB + Week 1 usual QB level (Variant F discipline; zero ghost QBs)
    6. Roof & non-linear FORECAST wind x pass-rate interaction on strictly fixed outdoor stadiums
       (forecast file only; with no forecast file the two wind inputs are zero. Measured wind is never an input)
       (explicitly excluding retractable-roof "open" post-hoc censoring)
    7. Lagged market total memory walked strictly from prior games' closing totals
  Ridge fitted walk-forward (train < S) with inner-CV alpha selection whose scaler and mean
  are computed strictly on inner_tr (fixing nfl_gbench.py's inner-CV scaler leak).

Part 2 - Pre-Registered 6-Point Wong Teaser Shadow Bench (2015-2026):
  Classic 2-team 6-point Wong Teaser legs:
    - Favorites -8.5 to -7.5 teased to -2.5 to -1.5
    - Underdogs +1.5 to +2.5 teased to +7.5 to +8.5
  Evaluated across All vs Low-Total (<= 44.0), Closer vs Opener, ties=push vs ties=lose,
  implied 2-leg breakeven and flat ROI across -110/-115/-120/-125, seasons profitable,
  and week-clustered t-stats.
"""

from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import sys
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

import numpy as np
import pandas as pd
import pyarrow.parquet as pq


# ---------------------------------------------------------------------------
# Constants (fixed pre-registration; untuned)
# ---------------------------------------------------------------------------

NORM: Dict[str, str] = {"OAK": "LV", "SD": "LAC", "STL": "LA"}

# Exact shipped NFL Pts parameters from games.py
PTS_NFL: Dict[str, float] = dict(k=0.03, rev=0.4, hfa=1.6, mu=22.0, mr=0.004)

# Opponent-adjusted EPA & plays speeds (aligned with nfl_gbench.py)
K_FAST: float = 0.12
K_SLOW: float = 0.04
REV_EPA: float = 0.35
K_MU: float = 0.005

# Neutral pace / PROE / pass-rate online speeds
K_PLAYS: float = 0.12
REV_PLAYS: float = 0.35
PLAYS_PRIOR: float = 62.0

K_SPP: float = 0.15
REV_SPP: float = 0.35
SPP_PRIOR: float = 27.5

K_PROE: float = 0.15
REV_PROE: float = 0.35
PROE_PRIOR: float = 0.0

K_PR: float = 0.15
REV_PR: float = 0.35
PR_PRIOR: float = 0.58

# Red-Zone TD conversion rate regression parameters
RZ_DECAY: float = 0.90
RZ_OFF: float = 0.35
RZ_PRIOR_N: float = 15.0
RZ_LG_INIT_TD: float = 56.0
RZ_LG_INIT_TR: float = 100.0

# Quarterback parameters (matching nfl_gbench.py)
QB_PRIOR_N: float = 200.0
QB_PRIOR: float = -0.05
QB_DECAY: float = 0.985
QB_OFF: float = 0.80
TQ_A: float = 0.15

# Lagged Market Total Memory parameters (walked strictly from earlier games' closing totals)
K_MM_TOT: float = 0.25
REV_MM_TOT: float = 0.30
K_MM_MU: float = 0.01
MM_TOT_INIT: float = 44.0

# Garbage-time and neutral-script win-probability bounds
GT_WP_LO: float = 0.05
GT_WP_HI: float = 0.95
NEU_WP_LO: float = 0.20
NEU_WP_HI: float = 0.80

# Non-linear wind threshold (mph)
WIND_THRESHOLD_MPH: float = 12.0

# Walk-forward defaults
FIRST_TRAIN_DEFAULT: int = 2007
FIRST_TEST_DEFAULT: int = 2015
LAST_TEST_DEFAULT: int = 2025
HOLDOUT_SEASON: int = 2026
ALPHAS: Tuple[float, ...] = (1.0, 10.0, 30.0, 100.0, 300.0, 1000.0)
BE_110: float = 110.0 / 210.0

FEATS: List[str] = [
    "pt_base",
    "pf_sum",
    "ps_sum",
    "rf_sum",
    "rs_sum",
    "pace_plays_sum",
    "pace_spp_avg",
    "proe_sum",
    "rz_reg_sum",
    "qb_sum",
    "qgap_sum",
    "is_dome_closed",
    "is_fixed_outdoor",
    "wind_excess",
    "wind_x_pass",
    "mm_tot",
]

# ---------------------------------------------------------------------------
# Stadium Classification (strict fixed-outdoor vs retractable vs dome)
# Derived from weather.py SD table + historical 2005-2026 nflverse stadium_ids
# ---------------------------------------------------------------------------

RETRACTABLE_STADIUMS = frozenset({
    "ATL97",  # Mercedes-Benz Stadium (ATL)
    "DAL00",  # AT&T Stadium (DAL)
    "HOU00",  # NRG / Reliant Stadium (HOU)
    "IND00",  # Lucas Oil Stadium (IND)
    "PHO00",  # State Farm Stadium (ARI)
    "FRA00",  # Deutsche Bank Park (Frankfurt)
    "MAD01",  # Santiago Bernabeu (Madrid)
    "TOR00",  # Rogers Centre (Toronto)
})

DOME_STADIUMS = frozenset({
    "DET00",  # Ford Field (DET)
    "MIN01",  # U.S. Bank Stadium (MIN)
    "MIN00",  # Metrodome (MIN, pre-2014)
    "NOR00",  # Caesars Superdome (NO)
    "VEG00",  # Allegiant Stadium (LV)
    "LAX01",  # SoFi Stadium (LAR/LAC, fixed canopy)
    "ATL00",  # Georgia Dome (ATL, pre-2017)
    "IND99",  # RCA Dome (IND, pre-2008)
    "STL00",  # Edward Jones Dome (STL, pre-2016)
    "SAN00",  # Alamodome (2005 NO home games)
})

FIXED_OUTDOOR_STADIUMS = frozenset({
    # Active & recent NFL outdoor stadiums (from weather.py)
    "BAL00", "BOS00", "BUF00", "BUF01", "CAR00", "CHI98", "CIN00", "CLE00",
    "DEN00", "GNB00", "JAX00", "KAN00", "MIA00", "NAS00", "NYC01", "PHI00",
    "PIT00", "SEA00", "SFO01", "TAM00", "WAS00",
    # International outdoor venues
    "LON00", "LON01", "LON02", "MEX00", "MUN01", "BER00", "SAO00", "RIO00",
    "MEL00", "PAR00", "DUB00",
    # Historical fixed-outdoor stadiums (2005-2020)
    "NYC00",  # Giants Stadium
    "OAK00",  # Oakland Coliseum
    "SDG00",  # Qualcomm Stadium
    "SFO00",  # Candlestick Park
    "LAX00",  # LA Memorial Coliseum
    "LAX99",  # Dignity Health Sports Park / StubHub Center
    "MIN98",  # TCF Bank Stadium (2014-2015 outdoors)
    "PHO99",  # Sun Devil Stadium (2005 ARI)
    "NOR99",  # Tiger Stadium (2005 NO)
    "DAL99",  # Texas Stadium (open roof hole, pre-2009)
})

# Clubs whose modern home venues have retractable roofs or fixed domes
RETRACTABLE_HOME_TEAMS = frozenset({"DAL", "ATL", "HOU", "IND", "ARI"})
DOME_HOME_TEAMS = frozenset({"DET", "MIN", "NO", "LV"})


def classify_venue(
    stadium_id: Optional[str],
    roof: Optional[str],
    home_team: Optional[str] = None,
    neutral: bool = False,
) -> Dict[str, Any]:
    """Classify a game venue strictly into fixed_outdoor, retractable, or dome.

    Explicitly prevents post-hoc censoring of retractable-roof games recorded with
    roof == "open": DAL/ATL/HOU/IND/ARI retractable venues are NEVER classified as
    fixed_outdoor regardless of whether roof == "open" or "closed".
    """
    sid = None if (stadium_id is None or (isinstance(stadium_id, float) and math.isnan(stadium_id))) else str(stadium_id).strip()
    if sid is not None and (sid == "" or sid.lower() == "nan"):
        sid = None
    rf = None if (roof is None or (isinstance(roof, float) and math.isnan(roof))) else str(roof).strip().lower()
    if rf is not None and (rf == "" or rf == "nan"):
        rf = None
    ht = None if (home_team is None or (isinstance(home_team, float) and math.isnan(home_team))) else NORM.get(str(home_team).strip(), str(home_team).strip())

    venue_type = "unknown"
    if sid in RETRACTABLE_STADIUMS:
        venue_type = "retractable"
    elif sid in DOME_STADIUMS:
        venue_type = "dome"
    elif sid in FIXED_OUTDOOR_STADIUMS:
        venue_type = "fixed_outdoor"
    else:
        # Fallback when stadium_id is absent or unrecognized
        if rf in ("open", "closed"):
            # In nflverse, roof == "open" or "closed" exclusively denotes a retractable roof
            venue_type = "retractable"
        elif rf == "dome":
            venue_type = "dome"
        elif not neutral and ht in RETRACTABLE_HOME_TEAMS:
            venue_type = "retractable"
        elif not neutral and ht in DOME_HOME_TEAMS:
            venue_type = "dome"
        elif rf == "outdoors":
            venue_type = "fixed_outdoor"

    # Fixed outdoor requires venue_type == "fixed_outdoor" and roof not explicitly dome/closed/open
    is_fixed_outdoor = (venue_type == "fixed_outdoor") and (rf not in ("dome", "closed", "open"))
    is_retractable = venue_type == "retractable"
    is_dome_closed = (venue_type == "dome") or (rf in ("dome", "closed"))
    return {
        "venue_type": venue_type,
        "is_fixed_outdoor": bool(is_fixed_outdoor),
        "is_retractable": bool(is_retractable),
        "is_dome_closed": bool(is_dome_closed),
    }


def is_fixed_outdoor_venue(
    stadium_id: Optional[str],
    roof: Optional[str],
    home_team: Optional[str] = None,
    neutral: bool = False,
) -> bool:
    """Convenience predicate returning True iff venue is strictly a fixed outdoor stadium."""
    return classify_venue(stadium_id, roof, home_team, neutral)["is_fixed_outdoor"]


# ---------------------------------------------------------------------------
# Online Causal State Trackers
# ---------------------------------------------------------------------------

class Pts:
    """Exact reproduction of games.py's shipped Pts total/margin rating model."""

    def __init__(self, cfg: Optional[Dict[str, float]] = None):
        c = dict(PTS_NFL if cfg is None else cfg)
        self.c = c
        self.O: Dict[str, float] = {}
        self.D: Dict[str, float] = {}
        self.last: Dict[str, int] = {}
        self.mu: float = float(c["mu"])

    def pre(self, t: str, season: int) -> None:
        self.O.setdefault(t, 0.0)
        self.D.setdefault(t, 0.0)
        if self.last.get(t) not in (None, season):
            self.O[t] *= 1.0 - self.c["rev"]
            self.D[t] *= 1.0 - self.c["rev"]
        self.last[t] = season

    def proj(self, h: str, a: str, neutral: bool = False) -> Tuple[float, float]:
        e = 0.0 if neutral else self.c["hfa"] / 2.0
        return (
            self.mu + self.O[h] + self.D[a] + e,
            self.mu + self.O[a] + self.D[h] - e,
        )

    def update(self, h: str, a: str, sh: float, sa: float, neutral: bool = False) -> None:
        ph, pa = self.proj(h, a, neutral)
        k = self.c["k"]
        eh, ea = sh - ph, sa - pa
        self.O[h] += k * eh
        self.D[a] += k * eh
        self.O[a] += k * ea
        self.D[h] += k * ea
        self.mu += self.c["mr"] * (eh + ea) / 2.0


class Rate:
    """Opponent-adjusted rate tracker (EPA/play or plays/game) with season regression."""

    def __init__(self, k: float, rev: float = REV_EPA, mu_init: float = 0.0, k_mu: float = K_MU):
        self.k = float(k)
        self.rev = float(rev)
        self.k_mu = float(k_mu)
        self.O: Dict[str, float] = {}
        self.Df: Dict[str, float] = {}
        self.mu: float = float(mu_init)
        self.last: Dict[str, int] = {}

    def pre(self, t: str, season: int) -> None:
        self.O.setdefault(t, 0.0)
        self.Df.setdefault(t, 0.0)
        if self.last.get(t) not in (None, season):
            self.O[t] *= 1.0 - self.rev
            self.Df[t] *= 1.0 - self.rev
        self.last[t] = season

    def total_sum(self, h: str, a: str) -> float:
        """Combined expected rate across both offenses vs their respective defenses."""
        return (self.mu + self.O[h] + self.Df[a]) + (self.mu + self.O[a] + self.Df[h])

    def update(self, off: str, de: str, x: float) -> None:
        e = x - (self.mu + self.O[off] + self.Df[de])
        self.O[off] += self.k * e
        self.Df[de] += self.k * e
        self.mu += self.k_mu * e


class TeamEMA:
    """Strictly causal team-level exponential moving average with season mean reversion."""

    def __init__(self, k: float, rev: float, prior: float):
        self.k = float(k)
        self.rev = float(rev)
        self.prior = float(prior)
        self.val: Dict[str, float] = {}
        self.last: Dict[str, int] = {}

    def pre(self, t: str, season: int) -> None:
        self.val.setdefault(t, self.prior)
        if self.last.get(t) not in (None, season):
            self.val[t] = self.prior + (self.val[t] - self.prior) * (1.0 - self.rev)
        self.last[t] = season

    def get(self, t: str) -> float:
        return self.val.get(t, self.prior)

    def update(self, t: str, x: float) -> None:
        self.val[t] = self.val.get(t, self.prior) + self.k * (x - self.val.get(t, self.prior))


class RedZoneTracker:
    """Strictly causal Red-Zone TD conversion rate regression tracker.

    Tracks decayed offensive RZ TDs/trips, defensive RZ TDs allowed/trips faced, and
    running causal league-mean RZ TD%. Returns the empirical-Bayes smoothed excess above
    league mean so Ridge can price RZ luck regression back toward the mean.
    """

    def __init__(
        self,
        decay: float = RZ_DECAY,
        off_keep: float = RZ_OFF,
        prior_n: float = RZ_PRIOR_N,
    ):
        self.decay = float(decay)
        self.off_keep = float(off_keep)
        self.prior_n = float(prior_n)
        self.off_td: Dict[str, float] = {}
        self.off_tr: Dict[str, float] = {}
        self.def_td: Dict[str, float] = {}
        self.def_tr: Dict[str, float] = {}
        self.last: Dict[str, int] = {}
        self.lg_td: float = RZ_LG_INIT_TD
        self.lg_tr: float = RZ_LG_INIT_TR

    @property
    def league_mean(self) -> float:
        return self.lg_td / self.lg_tr if self.lg_tr > 0 else 0.56

    def pre(self, t: str, season: int) -> None:
        self.off_td.setdefault(t, 0.0)
        self.off_tr.setdefault(t, 0.0)
        self.def_td.setdefault(t, 0.0)
        self.def_tr.setdefault(t, 0.0)
        if self.last.get(t) not in (None, season):
            self.off_td[t] *= self.off_keep
            self.off_tr[t] *= self.off_keep
            self.def_td[t] *= self.off_keep
            self.def_tr[t] *= self.off_keep
        self.last[t] = season

    def off_rate(self, t: str) -> float:
        mu = self.league_mean
        return (self.off_td.get(t, 0.0) + self.prior_n * mu) / (self.off_tr.get(t, 0.0) + self.prior_n)

    def def_rate(self, t: str) -> float:
        mu = self.league_mean
        return (self.def_td.get(t, 0.0) + self.prior_n * mu) / (self.def_tr.get(t, 0.0) + self.prior_n)

    def reg_sum(self, h: str, a: str) -> float:
        """Combined excess RZ TD% above causal league mean across both matchups."""
        mu = self.league_mean
        return (
            (self.off_rate(h) - mu)
            + (self.def_rate(a) - mu)
            + (self.off_rate(a) - mu)
            + (self.def_rate(h) - mu)
        )

    def update(self, off: str, de: str, rz_tds: float, rz_trips: float) -> None:
        if rz_trips <= 0:
            return
        self.off_td[off] = self.off_td.get(off, 0.0) * self.decay + rz_tds
        self.off_tr[off] = self.off_tr.get(off, 0.0) * self.decay + rz_trips
        self.def_td[de] = self.def_td.get(de, 0.0) * self.decay + rz_tds
        self.def_tr[de] = self.def_tr.get(de, 0.0) * self.decay + rz_trips
        self.lg_td = self.lg_td * 0.998 + rz_tds
        self.lg_tr = self.lg_tr * 0.998 + rz_trips


class MarketTotalMemory:
    """Lagged team-level closing total memory walked strictly from earlier games."""

    def __init__(self, k: float = K_MM_TOT, rev: float = REV_MM_TOT, k_mu: float = K_MM_MU, mu_init: float = MM_TOT_INIT):
        self.k = float(k)
        self.rev = float(rev)
        self.k_mu = float(k_mu)
        self.T: Dict[str, float] = {}
        self.last: Dict[str, int] = {}
        self.mu: float = float(mu_init)

    def pre(self, t: str, season: int) -> None:
        self.T.setdefault(t, 0.0)
        if self.last.get(t) not in (None, season):
            self.T[t] *= 1.0 - self.rev
        self.last[t] = season

    def proj(self, h: str, a: str) -> float:
        return self.mu + self.T[h] + self.T[a]

    def update(self, h: str, a: str, closing_total: float) -> None:
        e = closing_total - self.proj(h, a)
        self.T[h] += self.k * e / 2.0
        self.T[a] += self.k * e / 2.0
        self.mu += self.k_mu * e


# ---------------------------------------------------------------------------
# PBP Summarization (Garbage-Time WP Filter, Pace, PROE, Red Zone, QB)
# ---------------------------------------------------------------------------

PBP_WANT_COLS: Tuple[str, ...] = (
    "game_id", "season", "week", "play_id", "posteam", "defteam",
    "epa", "qb_dropback", "rush", "pass", "qb_kneel", "qb_spike",
    "two_point_attempt", "id", "passer_player_id",
    "wp", "qtr", "game_seconds_remaining", "half_seconds_remaining",
    "xpass", "pass_oe", "drive", "fixed_drive", "yardline_100",
    "touchdown", "td_team", "pass_touchdown", "rush_touchdown",
)


def summarize_pbp_df(p: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Summarize play-by-play DataFrame into team-game and QB-game tables.

    Computes strictly per-game aggregates:
      - Total scrimmage plays (tot_plays)
      - Garbage-time-filtered (0.05 <= wp <= 0.95) dropbacks, pass EPA, rushes, rush EPA
      - Neutral-script (0.20 <= wp <= 0.80, qtr <= 4, half_sec > 120) sec/play & PROE
      - Red-Zone trips & TDs (yardline_100 <= 20, garbage-time filtered)
      - QB dropbacks & EPA (garbage-time filtered)
    """
    if p is None or p.empty:
        return (
            pd.DataFrame(columns=[
                "game_id", "season", "week", "posteam", "defteam",
                "tot_plays", "db_gt", "epa_db_gt", "ru_gt", "epa_ru_gt",
                "spp_sum", "spp_n", "proe_sum", "proe_n", "rz_trips", "rz_tds",
            ]),
            pd.DataFrame(columns=["game_id", "season", "week", "posteam", "defteam", "id", "db", "epa"]),
        )

    df = p.copy()
    mask = df["epa"].notna() & df["posteam"].notna() & df["defteam"].notna()
    for col in ("qb_kneel", "qb_spike", "two_point_attempt"):
        if col in df.columns:
            mask &= df[col].fillna(0) != 1
    if "pass" in df.columns and "rush" in df.columns:
        mask &= (df["pass"].fillna(0) == 1) | (df["rush"].fillna(0) == 1)
    df = df.loc[mask].copy()
    if df.empty:
        return summarize_pbp_df(pd.DataFrame())

    df["posteam"] = df["posteam"].astype(str).replace(NORM)
    df["defteam"] = df["defteam"].astype(str).replace(NORM)

    if "qb_dropback" in df.columns:
        df["_db"] = (df["qb_dropback"].fillna(0) == 1).astype(int)
    elif "pass" in df.columns:
        df["_db"] = (df["pass"].fillna(0) == 1).astype(int)
    else:
        df["_db"] = 0
    df["_ru"] = 1 - df["_db"]

    # Total valid scrimmage plays per team-game
    tot = df.groupby(["game_id", "season", "week", "posteam", "defteam"], as_index=False).agg(
        tot_plays=("_db", "size")
    )

    # Garbage-time WP filter (0.05 <= wp <= 0.95)
    if "wp" in df.columns:
        gt_mask = df["wp"].notna() & (df["wp"] >= GT_WP_LO) & (df["wp"] <= GT_WP_HI)
    else:
        gt_mask = pd.Series(True, index=df.index)
    df_gt = df.loc[gt_mask].copy()
    df_gt["_epa_db"] = df_gt["epa"] * df_gt["_db"]
    df_gt["_epa_ru"] = df_gt["epa"] * df_gt["_ru"]

    gt_agg = df_gt.groupby(["game_id", "posteam"], as_index=False).agg(
        db_gt=("_db", "sum"),
        epa_db_gt=("_epa_db", "sum"),
        ru_gt=("_ru", "sum"),
        epa_ru_gt=("_epa_ru", "sum"),
    )

    # Neutral-script mask: 0.20 <= wp <= 0.80, regulation (qtr <= 4), outside 2-min drill
    neu_mask = pd.Series(True, index=df.index)
    if "wp" in df.columns:
        neu_mask &= df["wp"].notna() & (df["wp"] >= NEU_WP_LO) & (df["wp"] <= NEU_WP_HI)
    if "qtr" in df.columns:
        neu_mask &= df["qtr"].fillna(1) <= 4
    if "half_seconds_remaining" in df.columns:
        neu_mask &= df["half_seconds_remaining"].fillna(900) > 120

    # PROE on neutral-script plays
    proe_agg = pd.DataFrame(columns=["game_id", "posteam", "proe_sum", "proe_n"])
    if "xpass" in df.columns or "pass_oe" in df.columns:
        p_neu = df.loc[neu_mask].copy()
        if "xpass" in p_neu.columns:
            p_neu["_proe"] = np.where(
                p_neu["xpass"].notna(),
                (p_neu["pass"].fillna(0) == 1).astype(float) - p_neu["xpass"].astype(float),
                np.nan,
            )
            if "pass_oe" in p_neu.columns:
                p_neu["_proe"] = p_neu["_proe"].fillna(p_neu["pass_oe"].astype(float) / 100.0)
        else:
            p_neu["_proe"] = p_neu["pass_oe"].astype(float) / 100.0
        p_neu = p_neu[p_neu["_proe"].notna()]
        if not p_neu.empty:
            proe_agg = p_neu.groupby(["game_id", "posteam"], as_index=False).agg(
                proe_sum=("_proe", "sum"),
                proe_n=("_proe", "size"),
            )

    # Neutral-script seconds per play (within same game, posteam, drive, quarter)
    spp_agg = pd.DataFrame(columns=["game_id", "posteam", "spp_sum", "spp_n"])
    if "game_seconds_remaining" in df.columns:
        drive_col = "fixed_drive" if "fixed_drive" in df.columns else ("drive" if "drive" in df.columns else None)
        sp_df = df.copy()
        sp_df["_neu"] = neu_mask.to_numpy()
        sort_cols = ["game_id", "posteam"]
        if drive_col is not None:
            sort_cols.append(drive_col)
        if "qtr" in sp_df.columns:
            sort_cols.append("qtr")
        if "play_id" in sp_df.columns:
            sort_cols.append("play_id")
        else:
            sp_df["_ord"] = np.arange(len(sp_df))
            sort_cols.append("_ord")
        sp_df = sp_df.sort_values(sort_cols, kind="mergesort")
        grp_cols = ["game_id", "posteam"]
        if drive_col is not None:
            grp_cols.append(drive_col)
        if "qtr" in sp_df.columns:
            grp_cols.append("qtr")
        prev_gsr = sp_df.groupby(grp_cols)["game_seconds_remaining"].shift(1)
        dt = prev_gsr - sp_df["game_seconds_remaining"]
        valid_dt = sp_df["_neu"] & dt.notna() & (dt >= 5.0) & (dt <= 50.0)
        sp_valid = sp_df.loc[valid_dt, ["game_id", "posteam"]].copy()
        sp_valid["_dt"] = dt.loc[valid_dt].to_numpy(dtype=float)
        if not sp_valid.empty:
            spp_agg = sp_valid.groupby(["game_id", "posteam"], as_index=False).agg(
                spp_sum=("_dt", "sum"),
                spp_n=("_dt", "size"),
            )

    # Red-Zone trips & TDs (yardline_100 <= 20, garbage-time filtered)
    rz_agg = pd.DataFrame(columns=["game_id", "posteam", "rz_trips", "rz_tds"])
    if "yardline_100" in df_gt.columns:
        rz_df = df_gt[df_gt["yardline_100"].notna() & (df_gt["yardline_100"] <= 20)].copy()
        if not rz_df.empty:
            if "pass_touchdown" in rz_df.columns or "rush_touchdown" in rz_df.columns:
                ptd = rz_df["pass_touchdown"].fillna(0) == 1 if "pass_touchdown" in rz_df.columns else False
                rtd = rz_df["rush_touchdown"].fillna(0) == 1 if "rush_touchdown" in rz_df.columns else False
                rz_df["_off_td"] = (ptd | rtd).astype(int)
            elif "touchdown" in rz_df.columns and "td_team" in rz_df.columns:
                td_tm = rz_df["td_team"].astype(str).replace(NORM)
                rz_df["_off_td"] = ((rz_df["touchdown"].fillna(0) == 1) & (td_tm == rz_df["posteam"])).astype(int)
            elif "touchdown" in rz_df.columns:
                rz_df["_off_td"] = (rz_df["touchdown"].fillna(0) == 1).astype(int)
            else:
                rz_df["_off_td"] = 0

            drive_col = "fixed_drive" if "fixed_drive" in rz_df.columns else ("drive" if "drive" in rz_df.columns else None)
            if drive_col is not None:
                drv = rz_df.groupby(["game_id", "posteam", drive_col], as_index=False).agg(
                    td=("_off_td", "max")
                )
                rz_agg = drv.groupby(["game_id", "posteam"], as_index=False).agg(
                    rz_trips=("td", "size"),
                    rz_tds=("td", "sum"),
                )
            else:
                rz_agg = rz_df.groupby(["game_id", "posteam"], as_index=False).agg(
                    rz_trips=("_off_td", "size"),
                    rz_tds=("_off_td", "sum"),
                )

    team_df = (
        tot.merge(gt_agg, on=["game_id", "posteam"], how="left")
        .merge(spp_agg, on=["game_id", "posteam"], how="left")
        .merge(proe_agg, on=["game_id", "posteam"], how="left")
        .merge(rz_agg, on=["game_id", "posteam"], how="left")
    )
    for col in ("db_gt", "epa_db_gt", "ru_gt", "epa_ru_gt", "spp_sum", "spp_n", "proe_sum", "proe_n", "rz_trips", "rz_tds"):
        team_df[col] = team_df[col].fillna(0.0)

    # QB-game table (garbage-time filtered dropbacks)
    qb_id_col = "id" if "id" in df_gt.columns else ("passer_player_id" if "passer_player_id" in df_gt.columns else None)
    if qb_id_col is not None:
        q_src = df_gt[(df_gt["_db"] == 1) & df_gt[qb_id_col].notna()].copy()
        if not q_src.empty:
            q_src["_qid"] = q_src[qb_id_col].astype(str)
            qb_df = q_src.groupby(["game_id", "season", "week", "posteam", "defteam", "_qid"], as_index=False).agg(
                db=("_db", "sum"),
                epa=("epa", "sum"),
            ).rename(columns={"_qid": "id"})
        else:
            qb_df = pd.DataFrame(columns=["game_id", "season", "week", "posteam", "defteam", "id", "db", "epa"])
    else:
        qb_df = pd.DataFrame(columns=["game_id", "season", "week", "posteam", "defteam", "id", "db", "epa"])

    return team_df, qb_df


# ---------------------------------------------------------------------------
# Data Loaders
# ---------------------------------------------------------------------------

def _first_existing(data_dir: str, candidates: Sequence[str]) -> Optional[str]:
    for name in candidates:
        path = os.path.join(data_dir, name)
        if os.path.exists(path):
            return path
    return None


def load_games(data_dir: str) -> pd.DataFrame:
    path = _first_existing(data_dir, ("games.csv", "nfl_games.csv"))
    if path is None:
        raise FileNotFoundError(f"Could not find games.csv or nfl_games.csv in {data_dir}")
    g = pd.read_csv(path, low_memory=False)
    g = g[g["season"] >= 2005].copy()
    if "gametime" not in g.columns:
        g["gametime"] = "13:00"
    if "gameday" not in g.columns:
        g["gameday"] = g["season"].astype(str) + "-09-10"
    g["gametime"] = g["gametime"].fillna("13:00").astype(str)
    g = g.sort_values(["season", "week", "gameday", "gametime", "game_id"]).reset_index(drop=True)
    return g


def load_pbp_summaries(data_dir: str, seasons: Iterable[int]) -> Tuple[pd.DataFrame, pd.DataFrame]:
    t_parts: List[pd.DataFrame] = []
    q_parts: List[pd.DataFrame] = []
    for y in sorted(set(int(s) for s in seasons)):
        path = _first_existing(data_dir, (f"pbp_{y}.parquet", f"nfl_play_by_play_{y}.parquet"))
        if path is None:
            continue
        schema_cols = set(pq.read_schema(path).names)
        use_cols = [c for c in PBP_WANT_COLS if c in schema_cols]
        if "game_id" not in use_cols or "epa" not in use_cols:
            continue
        p = pd.read_parquet(path, columns=use_cols)
        if "season" not in p.columns:
            p["season"] = y
        if "week" not in p.columns:
            p["week"] = 1
        t_df, q_df = summarize_pbp_df(p)
        if not t_df.empty:
            t_parts.append(t_df)
        if not q_df.empty:
            q_parts.append(q_df)
    team_all = pd.concat(t_parts, ignore_index=True) if t_parts else summarize_pbp_df(pd.DataFrame())[0]
    qb_all = pd.concat(q_parts, ignore_index=True) if q_parts else summarize_pbp_df(pd.DataFrame())[1]
    return team_all, qb_all


def load_injuries(data_dir: str, seasons: Iterable[int]) -> set:
    """Set of (season, week, gsis_id) listed Out or Doubtful."""
    out = set()
    for y in sorted(set(int(s) for s in seasons)):
        path = _first_existing(data_dir, (f"inj_{y}.parquet", f"nfl_injuries_{y}.parquet"))
        if path is None:
            continue
        try:
            schema_cols = set(pq.read_schema(path).names)
            cols = [c for c in ("season", "week", "gsis_id", "report_status") if c in schema_cols]
            if not {"week", "gsis_id", "report_status"}.issubset(cols):
                continue
            df = pd.read_parquet(path, columns=cols)
            if "season" not in df.columns:
                df["season"] = y
            df = df[df["report_status"].isin(["Out", "Doubtful"]) & df["gsis_id"].notna()]
            out |= set(zip(df["season"].astype(int), df["week"].astype(int), df["gsis_id"].astype(str)))
        except Exception:
            continue
    return out


def load_rosters(data_dir: str, seasons: Iterable[int]) -> Tuple[Dict[Tuple[int, str], set], Dict[Tuple[int, int, str], set]]:
    """Load roster_<y>.parquet for Variant F ghost-QB pruning.

    Returns:
      - season_rosters: {(season, team): set(gsis_id)}
      - weekly_rosters: {(season, week, team): set(gsis_id)} (when week column exists)
    """
    season_rosters: Dict[Tuple[int, str], set] = {}
    weekly_rosters: Dict[Tuple[int, int, str], set] = {}
    for y in sorted(set(int(s) for s in seasons)):
        path = _first_existing(data_dir, (f"roster_{y}.parquet", f"rosters_{y}.parquet", f"nfl_roster_{y}.parquet"))
        if path is None:
            continue
        try:
            schema_cols = set(pq.read_schema(path).names)
            id_col = "gsis_id" if "gsis_id" in schema_cols else ("player_id" if "player_id" in schema_cols else None)
            tm_col = "team" if "team" in schema_cols else ("team_abbr" if "team_abbr" in schema_cols else None)
            if id_col is None or tm_col is None:
                continue
            cols = [id_col, tm_col]
            if "season" in schema_cols:
                cols.append("season")
            if "week" in schema_cols:
                cols.append("week")
            df = pd.read_parquet(path, columns=cols)
            df = df[df[id_col].notna() & df[tm_col].notna()].copy()
            if "season" not in df.columns:
                df["season"] = y
            df["_tm"] = df[tm_col].astype(str).replace(NORM)
            df["_id"] = df[id_col].astype(str)
            for (s_val, tm), grp in df.groupby(["season", "_tm"]):
                season_rosters.setdefault((int(s_val), tm), set()).update(grp["_id"].tolist())
            if "week" in df.columns:
                df_w = df[df["week"].notna()]
                for (s_val, wk, tm), grp in df_w.groupby(["season", "week", "_tm"]):
                    weekly_rosters.setdefault((int(s_val), int(wk), tm), set()).update(grp["_id"].tolist())
        except Exception:
            continue
    return season_rosters, weekly_rosters


def load_nfelo(data_dir: str) -> Optional[pd.DataFrame]:
    path = _first_existing(data_dir, ("nfelo_games.csv",))
    if path is None:
        return None
    n = pd.read_csv(path, low_memory=False)
    if "game_id" not in n.columns:
        return None
    k = n["game_id"].astype(str).str.split("_", expand=True)
    if k.shape[1] < 4:
        return None
    n["key"] = k[0] + "_" + k[1].str.zfill(2) + "_" + k[2].replace(NORM) + "_" + k[3].replace(NORM)
    n = n.drop_duplicates("key").set_index("key")
    return n


def load_forecast_wind(path_or_dir: Optional[str]) -> Dict[str, float]:
    """Optional forecast wind CSV mapping game_id -> forecast wind mph."""
    if not path_or_dir:
        return {}
    path = path_or_dir
    if os.path.isdir(path):
        found = _first_existing(path, ("forecast_wind.csv", "wind_forecast.csv"))
        if found is None:
            return {}
        path = found
    if not os.path.exists(path):
        return {}
    df = pd.read_csv(path, low_memory=False)
    if "game_id" not in df.columns:
        return {}
    wcol = next((c for c in ("wind_forecast", "d1", "forecast_wind", "wind_mph", "wind") if c in df.columns), None)
    if wcol is None:
        return {}
    out: Dict[str, float] = {}
    for r in df.itertuples():
        val = getattr(r, wcol)
        if pd.notna(val):
            out[str(r.game_id)] = float(val)
    return out


def apply_future_scramble(
    games_df: pd.DataFrame,
    team_pbp: pd.DataFrame,
    qb_pbp: pd.DataFrame,
    scramble_from: int,
    seed: int = 7,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Leakage test helper: scramble all outcomes, closing lines, and PBP from scramble_from onward."""
    g = games_df.copy()
    t = team_pbp.copy()
    q = qb_pbp.copy()
    rng = np.random.default_rng(seed)

    m = (g["season"] >= scramble_from) & g["result"].notna()
    idx = g.index[m].to_numpy()
    if len(idx) > 1:
        perm = rng.permutation(idx)
        for col in ("home_score", "away_score", "result", "total", "total_line", "spread_line"):
            if col in g.columns:
                g.loc[idx, col] = g.loc[perm, col].to_numpy()

    if not t.empty and "season" in t.columns:
        i2 = t.index[t["season"] >= scramble_from].to_numpy()
        if len(i2) > 1:
            p2 = rng.permutation(i2)
            t_cols = [c for c in ("tot_plays", "db_gt", "epa_db_gt", "ru_gt", "epa_ru_gt",
                                  "spp_sum", "spp_n", "proe_sum", "proe_n", "rz_trips", "rz_tds") if c in t.columns]
            t.loc[i2, t_cols] = t.loc[p2, t_cols].to_numpy()

    if not q.empty and "season" in q.columns:
        i3 = q.index[q["season"] >= scramble_from].to_numpy()
        if len(i3) > 1:
            p3 = rng.permutation(i3)
            q_cols = [c for c in ("db", "epa") if c in q.columns]
            q.loc[i3, q_cols] = q.loc[p3, q_cols].to_numpy()

    return g, t, q


# ---------------------------------------------------------------------------
# Strictly Causal Feature Builder
# ---------------------------------------------------------------------------

def _safe_float(val: Any) -> Optional[float]:
    if val is None or pd.isna(val):
        return None
    f = float(val)
    return f if math.isfinite(f) else None


def _safe_str(val: Any) -> Optional[str]:
    if val is None or pd.isna(val):
        return None
    s = str(val).strip()
    return s if s and s.lower() != "nan" else None


def build_totals_dataset(
    games_df: pd.DataFrame,
    team_pbp: pd.DataFrame,
    qb_pbp: pd.DataFrame,
    inj_set: Optional[set] = None,
    season_rosters: Optional[Dict[Tuple[int, str], set]] = None,
    weekly_rosters: Optional[Dict[Tuple[int, int, str], set]] = None,
    nfelo_df: Optional[pd.DataFrame] = None,
    forecast_wind: Optional[Dict[str, float]] = None,
) -> pd.DataFrame:
    """Walk all games chronologically, constructing strictly causal pre-game totals features."""
    inj_set = inj_set or set()
    season_rosters = season_rosters or {}
    weekly_rosters = weekly_rosters or {}
    forecast_wind = forecast_wind or {}

    pp = Pts(PTS_NFL)
    R = {
        "pf": Rate(K_FAST, REV_EPA, 0.0, K_MU),
        "ps": Rate(K_SLOW, REV_EPA, 0.0, K_MU),
        "rf": Rate(K_FAST, REV_EPA, 0.0, K_MU),
        "rs": Rate(K_SLOW, REV_EPA, 0.0, K_MU),
    }
    plays_rate = Rate(K_PLAYS, REV_PLAYS, PLAYS_PRIOR, K_MU)
    spp_ema = TeamEMA(K_SPP, REV_SPP, SPP_PRIOR)
    proe_ema = TeamEMA(K_PROE, REV_PROE, PROE_PRIOR)
    pr_ema = TeamEMA(K_PR, REV_PR, PR_PRIOR)
    rz_trk = RedZoneTracker()
    mt_mem = MarketTotalMemory()

    # Index PBP summaries by (game_id, normalized posteam)
    TG = {(str(r.game_id), NORM.get(str(r.posteam), str(r.posteam))): r for r in team_pbp.itertuples()}
    QG: Dict[Tuple[str, str], List[Any]] = {}
    for r in qb_pbp.itertuples():
        QG.setdefault((str(r.game_id), NORM.get(str(r.posteam), str(r.posteam))), []).append(r)

    # QB state (Variant F discipline: roster-pruned passers + Week 1 usual QB level)
    qn: Dict[str, float] = {}
    qd: Dict[str, float] = {}
    qlast: Dict[str, int] = {}
    tq: Dict[str, float] = {}
    lastqb: Dict[str, str] = {}
    passers: Dict[str, List[str]] = {}
    lastday: Dict[str, datetime.date] = {}
    lastwd: Dict[str, str] = {}

    def active_roster(tm: str, s: int, wk: int) -> Optional[set]:
        if (s, wk, tm) in weekly_rosters:
            return weekly_rosters[(s, wk, tm)]
        if (s, tm) in season_rosters:
            return season_rosters[(s, tm)]
        return None

    def qrate(pid: Optional[str], s: int) -> float:
        if pid is None:
            return QB_PRIOR
        if pid in qlast and qlast[pid] != s:
            qn[pid] *= QB_OFF
            qd[pid] *= QB_OFF
            qlast[pid] = s
        return (qn.get(pid, 0.0) + QB_PRIOR * QB_PRIOR_N) / (qd.get(pid, 0.0) + QB_PRIOR_N)

    def qpeek(pid: Optional[str], s: int) -> float:
        if pid is None:
            return QB_PRIOR
        k = QB_OFF if (pid in qlast and qlast[pid] != s) else 1.0
        return (qn.get(pid, 0.0) * k + QB_PRIOR * QB_PRIOR_N) / (qd.get(pid, 0.0) * k + QB_PRIOR_N)

    def early_qb_rating(tm: str, s: int, wk: int) -> Tuple[Optional[str], float, float]:
        """Variant F early QB resolution:
        - Prune passers against roster_<y> so departed/retired ghost QBs are never selected.
        - Week 1 uses the club's usual QB level tq[tm] (strictly causal prior-season baseline).
        - Weeks 2+: use roster-verified lastqb unless Out/Doubtful, then roster-verified healthy passer.
        Returns (chosen_qb_id, early_qb_rating, usual_qb_level).
        """
        ros = active_roster(tm, s, wk)
        if ros is not None and tm in passers:
            passers[tm] = [x for x in passers[tm] if x in ros]
        g0 = lastqb.get(tm)
        if ros is not None and g0 is not None and g0 not in ros:
            g0 = None

        th = tq.get(tm, qpeek(g0, s) if g0 is not None else QB_PRIOR)

        if wk == 1:
            return None, th, th

        if g0 is not None and (s, wk, g0) not in inj_set:
            return g0, qpeek(g0, s), th

        cand = next(
            (x for x in passers.get(tm, []) if x != g0 and (s, wk, x) not in inj_set and (ros is None or x in ros)),
            None,
        )
        return cand, qpeek(cand, s), th

    rows: List[Dict[str, Any]] = []
    for r in games_df.itertuples():
        s = int(r.season)
        wk = int(r.week)
        gid = str(r.game_id)
        h0, a0 = str(r.home_team), str(r.away_team)
        h, a = NORM.get(h0, h0), NORM.get(a0, a0)
        neu = getattr(r, "location", "Home") == "Neutral"

        # Pre-game season regression & initialization
        pp.pre(h0, s)
        pp.pre(a0, s)
        ph, pa = pp.proj(h0, a0, neu)
        pt_base = ph + pa

        for x in R.values():
            x.pre(h, s)
            x.pre(a, s)
        plays_rate.pre(h, s)
        plays_rate.pre(a, s)
        spp_ema.pre(h, s)
        spp_ema.pre(a, s)
        proe_ema.pre(h, s)
        proe_ema.pre(a, s)
        pr_ema.pre(h, s)
        pr_ema.pre(a, s)
        rz_trk.pre(h, s)
        rz_trk.pre(a, s)
        mt_mem.pre(h, s)
        mt_mem.pre(a, s)

        day_str = str(getattr(r, "gameday", f"{s}-09-10"))[:10]
        day = datetime.date.fromisoformat(day_str)
        wd = _safe_str(getattr(r, "weekday", None)) or "Sunday"
        mnf = any(lastwd.get(tm) == "Monday" and (day - lastday[tm]).days <= 8 for tm in (h, a))

        # QB pre-game features (Variant F early + diagnostic kickoff)
        qh = _safe_str(getattr(r, "home_qb_id", None))
        qa = _safe_str(getattr(r, "away_qb_id", None))
        eh, rh_early, th = early_qb_rating(h, s, wk)
        ea, ra_early, ta = early_qb_rating(a, s, wk)

        # Venue, roof & wind (strictly fixed outdoor only for wind interaction)
        sid = _safe_str(getattr(r, "stadium_id", None))
        roof_raw = _safe_str(getattr(r, "roof", None))
        vinfo = classify_venue(sid, roof_raw, home_team=h, neutral=neu)
        wind_meas = _safe_float(getattr(r, "wind", None))
        wind_fcst = forecast_wind.get(gid)
        # Dec 20, 2026 audit (project file 74): the model input is the FORECAST only. Wind measured at the game is not known
        # before kickoff; it stays in the `wind` column for the reported unders table and is never a model feature.
        wind_used = wind_fcst
        is_fixed_od = 1.0 if vinfo["is_fixed_outdoor"] else 0.0
        is_dome_cl = 1.0 if vinfo["is_dome_closed"] else 0.0
        wind_eff = float(wind_used) if (vinfo["is_fixed_outdoor"] and wind_used is not None) else 0.0
        wind_excess = max(0.0, wind_eff - WIND_THRESHOLD_MPH)
        comb_pr = 0.5 * (pr_ema.get(h) + pr_ema.get(a))
        wind_x_pass = wind_excess * comb_pr

        # Outcomes & market lines (recorded for evaluation ONLY; never fed to current game's features)
        res = _safe_float(getattr(r, "result", None))
        hs = _safe_float(getattr(r, "home_score", None))
        as_ = _safe_float(getattr(r, "away_score", None))
        if res is None and hs is not None and as_ is not None:
            res = hs - as_
        tot = (hs + as_) if (hs is not None and as_ is not None) else _safe_float(getattr(r, "total", None))
        spr = _safe_float(getattr(r, "spread_line", None))
        tl = _safe_float(getattr(r, "total_line", None))

        rows.append(
            dict(
                # Identifiers & metadata
                season=s,
                week=wk,
                gid=gid,
                gt=_safe_str(getattr(r, "game_type", None)) or "REG",
                day=day_str,
                wd=wd,
                home=h,
                away=a,
                neutral=int(neu),
                mnf=int(mnf),
                # Outcomes & market lines
                res=res,
                tot=tot,
                spr=spr,
                tl=tl,
                # Venue & wind metadata
                stadium_id=sid,
                roof=roof_raw,
                venue_type=vinfo["venue_type"],
                is_retractable=int(vinfo["is_retractable"]),
                wind=wind_meas,
                wind_fcst=wind_fcst,
                temp=_safe_float(getattr(r, "temp", None)),
                # QB metadata
                early_qb_h=eh,
                early_qb_a=ea,
                comb_pass_rate=comb_pr,
                # Model feature vector (FEATS - strictly causal)
                pt_base=pt_base,
                pf_sum=R["pf"].total_sum(h, a),
                ps_sum=R["ps"].total_sum(h, a),
                rf_sum=R["rf"].total_sum(h, a),
                rs_sum=R["rs"].total_sum(h, a),
                pace_plays_sum=plays_rate.total_sum(h, a),
                pace_spp_avg=0.5 * (spp_ema.get(h) + spp_ema.get(a)),
                proe_sum=proe_ema.get(h) + proe_ema.get(a),
                rz_reg_sum=rz_trk.reg_sum(h, a),
                qb_sum=rh_early + ra_early,
                qgap_sum=(rh_early - th) + (ra_early - ta),
                is_dome_closed=is_dome_cl,
                is_fixed_outdoor=is_fixed_od,
                wind_excess=wind_excess,
                wind_x_pass=wind_x_pass,
                mm_tot=mt_mem.proj(h, a),
            )
        )

        # ---- Everything below happens strictly AFTER the game completes ----
        if res is None or hs is None or as_ is None:
            continue

        # Update kickoff QB ratings for tq tracking before updating from this game's PBP
        rh_kick, ra_kick = qrate(qh, s), qrate(qa, s)

        pp.update(h0, a0, hs, as_, neu)

        for off, de in ((h, a), (a, h)):
            b = TG.get((gid, off))
            if b is not None:
                if b.db_gt >= 5:
                    R["pf"].update(off, de, b.epa_db_gt / b.db_gt)
                if b.ru_gt >= 5:
                    R["rf"].update(off, de, b.epa_ru_gt / b.ru_gt)
                exp_pass = R["ps"].mu + R["ps"].Df[de]
                for z in sorted(QG.get((gid, off), []), key=lambda z: z.db):
                    if z.db >= 5:
                        passers[off] = [z.id] + [x for x in passers.get(off, []) if x != z.id]
                    if z.id in qlast and qlast[z.id] != s:
                        qn[z.id] *= QB_OFF
                        qd[z.id] *= QB_OFF
                    qn[z.id] = qn.get(z.id, 0.0) * QB_DECAY + (z.epa - z.db * exp_pass)
                    qd[z.id] = qd.get(z.id, 0.0) * QB_DECAY + z.db
                    qlast[z.id] = s
                if b.db_gt >= 5:
                    R["ps"].update(off, de, b.epa_db_gt / b.db_gt)
                if b.ru_gt >= 5:
                    R["rs"].update(off, de, b.epa_ru_gt / b.ru_gt)
                if b.tot_plays >= 20:
                    plays_rate.update(off, de, float(b.tot_plays))
                if b.spp_n >= 5:
                    spp_ema.update(off, float(b.spp_sum / b.spp_n))
                if b.proe_n >= 5:
                    proe_ema.update(off, float(b.proe_sum / b.proe_n))
                gt_tot = b.db_gt + b.ru_gt
                if gt_tot >= 15:
                    pr_ema.update(off, float(b.db_gt / gt_tot))
                if b.rz_trips > 0:
                    rz_trk.update(off, de, float(b.rz_tds), float(b.rz_trips))

        for tm, qi, rr in ((h, qh, rh_kick), (a, qa, ra_kick)):
            if qi is not None:
                tq[tm] = rr if tm not in tq else tq[tm] + TQ_A * (rr - tq[tm])
                lastqb[tm] = qi
            lastday[tm] = day
            lastwd[tm] = wd

        if tl is not None:
            mt_mem.update(h, a, tl)

    d = pd.DataFrame(rows)

    # Merge optional nfelo opening lines (strictly matching nfl_gbench.py conventions)
    d["op"] = np.nan
    d["cl_nf"] = np.nan
    d["top"] = np.nan
    d["tcl_nf"] = np.nan
    if nfelo_df is not None and not d.empty:
        d["key"] = d["season"].astype(str) + "_" + d["week"].map(lambda w: f"{int(w):02d}") + "_" + d["away"] + "_" + d["home"]
        if "home_line_open" in nfelo_df.columns:
            d["op"] = -d["key"].map(nfelo_df["home_line_open"])
        if "home_line_close" in nfelo_df.columns:
            d["cl_nf"] = -d["key"].map(nfelo_df["home_line_close"])
        if "total_line_open" in nfelo_df.columns:
            d["top"] = d["key"].map(nfelo_df["total_line_open"])
        if "total_line_close" in nfelo_df.columns:
            d["tcl_nf"] = d["key"].map(nfelo_df["total_line_close"])

    return d


# ---------------------------------------------------------------------------
# Walk-Forward Ridge Regression (Leak-Free Inner-CV Scaler)
# ---------------------------------------------------------------------------

def _ridge_fit(X_std: np.ndarray, y_centered: np.ndarray, alpha: float) -> np.ndarray:
    p = X_std.shape[1]
    return np.linalg.solve(X_std.T @ X_std + alpha * np.eye(p), X_std.T @ y_centered)


def _standardize_fit(X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    mu = np.mean(X, axis=0)
    sc = np.std(X, axis=0, ddof=0)
    sc = np.where(np.isfinite(sc) & (sc > 1e-12), sc, 1.0)
    return mu, sc


def fit_predict_totals(
    d: pd.DataFrame,
    feats: Sequence[str] = FEATS,
    first_train: int = FIRST_TRAIN_DEFAULT,
    first_test: int = FIRST_TEST_DEFAULT,
    alphas: Sequence[float] = ALPHAS,
) -> Tuple[pd.DataFrame, List[Dict[str, Any]]]:
    """Strictly walk-forward Ridge with unpenalized intercept and leak-free inner-CV scaling.

    For each test season S >= first_test:
      - Training window is strictly [first_train, S - 1] with observed totals.
      - Inner validation uses the last 3 training seasons (or last 1 if fewer than 4 seasons),
        with feature mean & std computed ONLY on inner_tr (zero inner-CV scaler leak).
      - Refits on full training window using its own mean & std, predicts season S once.
    """
    out = d.copy()
    out["pt_v2"] = np.nan
    feat_list = list(feats)
    logs: List[Dict[str, Any]] = []

    test_seasons = sorted(int(s) for s in out["season"].unique() if int(s) >= first_test)
    for S in test_seasons:
        tr = out[(out["season"] >= first_train) & (out["season"] < S) & out["tot"].notna()]
        if len(tr) < 10:
            continue
        assert int(tr["season"].max()) < S, "Walk-forward causality violation!"

        tr_seasons = sorted(int(x) for x in tr["season"].unique())
        best_alpha = float(alphas[len(alphas) // 2])
        if len(tr_seasons) >= 2:
            n_val = 3 if len(tr_seasons) >= 4 else 1
            cut = tr_seasons[-n_val]
            inner_tr = tr[tr["season"] < cut]
            inner_va = tr[tr["season"] >= cut]
            if len(inner_tr) >= 10 and len(inner_va) >= 5:
                X_in_tr_raw = inner_tr[feat_list].to_numpy(dtype=float)
                y_in_tr = inner_tr["tot"].to_numpy(dtype=float)
                X_in_va_raw = inner_va[feat_list].to_numpy(dtype=float)
                y_in_va = inner_va["tot"].to_numpy(dtype=float)

                # Scaler & centering computed STRICTLY on inner_tr (no leak from inner_va!)
                mu_in, sc_in = _standardize_fit(X_in_tr_raw)
                y_in_mu = float(np.mean(y_in_tr))
                X_in_tr = (X_in_tr_raw - mu_in) / sc_in
                X_in_va = (X_in_va_raw - mu_in) / sc_in

                best_mae = float("inf")
                for a in alphas:
                    b = _ridge_fit(X_in_tr, y_in_tr - y_in_mu, float(a))
                    pred_va = y_in_mu + X_in_va @ b
                    mae = float(np.mean(np.abs(y_in_va - pred_va)))
                    if mae < best_mae:
                        best_mae = mae
                        best_alpha = float(a)

        X_tr_raw = tr[feat_list].to_numpy(dtype=float)
        y_tr = tr["tot"].to_numpy(dtype=float)
        mu_tr, sc_tr = _standardize_fit(X_tr_raw)
        y_tr_mu = float(np.mean(y_tr))
        b_full = _ridge_fit((X_tr_raw - mu_tr) / sc_tr, y_tr - y_tr_mu, best_alpha)

        te_mask = out["season"] == S
        X_te_raw = out.loc[te_mask, feat_list].to_numpy(dtype=float)
        out.loc[te_mask, "pt_v2"] = y_tr_mu + ((X_te_raw - mu_tr) / sc_tr) @ b_full

        weights_raw = {k: round(float(w), 4) for k, w in zip(feat_list, b_full / sc_tr)}
        logs.append(
            dict(
                season=S,
                n_train=int(len(tr)),
                train_min=int(tr["season"].min()),
                train_max=int(tr["season"].max()),
                alpha=best_alpha,
                intercept_mean=round(y_tr_mu, 3),
                weights_std={k: round(float(w), 4) for k, w in zip(feat_list, b_full)},
                weights_raw=weights_raw,
            )
        )

    return out, logs


# ---------------------------------------------------------------------------
# Statistical Helpers (Week-Clustered t-Stats & Records)
# ---------------------------------------------------------------------------

def week_clustered_t(values: np.ndarray, clusters: Sequence[Any]) -> float:
    """Cluster-robust (CR1) t-statistic for mean(values) != 0, clustered by (season, week)."""
    v = np.asarray(values, dtype=float)
    cl_all = list(clusters)
    valid = np.isfinite(v)
    v = v[valid]
    cl = [c for c, ok in zip(cl_all, valid) if ok]
    n = len(v)
    if n < 2:
        return float("nan")
    mean_v = float(np.mean(v))
    resid = v - mean_v
    # Sum residuals by cluster
    cluster_sums: Dict[Any, float] = {}
    for r_val, c_key in zip(resid, cl):
        cluster_sums[c_key] = cluster_sums.get(c_key, 0.0) + float(r_val)
    c_cnt = len(cluster_sums)
    if c_cnt < 2:
        return float("nan")
    ss = sum(s * s for s in cluster_sums.values())
    var_mean = (c_cnt / (c_cnt - 1.0)) * ss / (n * n)
    if var_mean <= 0.0 or not math.isfinite(var_mean):
        return float("nan")
    return mean_v / math.sqrt(var_mean)


def z_vs_50(w: int, l: int) -> float:
    return (w - l) / math.sqrt(w + l) if (w + l) > 0 else float("nan")


def flat_roi_110(w: int, l: int) -> float:
    n = w + l
    if n == 0:
        return float("nan")
    return (w * (100.0 / 110.0) - l) / n


def _cluster_keys(df: pd.DataFrame) -> List[Tuple[int, int]]:
    return list(zip(df["season"].astype(int), df["week"].astype(int)))


def eval_ou_slice(
    df: pd.DataFrame,
    pred_col: str,
    line_col: str,
    min_gap: float = 2.0,
    exclude_mnf: bool = True,
    close_col: Optional[str] = "tl",
) -> Dict[str, Any]:
    """Evaluate O/U record, flat -110 ROI, week-clustered t-stat vs breakeven, and CLV."""
    m = df[pred_col].notna() & df[line_col].notna() & df["tot"].notna()
    if exclude_mnf and "mnf" in df.columns:
        m &= df["mnf"] == 0
    sub = df.loc[m].copy()
    if sub.empty:
        return dict(n_all=0, w=0, l=0, p=0, pct=float("nan"), z=float("nan"), t_cl=float("nan"),
                    roi=float("nan"), seasons_50plus=0, seasons_total=0, recent_w=0, recent_l=0,
                    clv_avg=float("nan"), clv_t=float("nan"))

    gap = sub[pred_col] - sub[line_col]
    sub = sub.loc[gap.abs() >= min_gap].copy()
    if sub.empty:
        return dict(n_all=0, w=0, l=0, p=0, pct=float("nan"), z=float("nan"), t_cl=float("nan"),
                    roi=float("nan"), seasons_50plus=0, seasons_total=0, recent_w=0, recent_l=0,
                    clv_avg=float("nan"), clv_t=float("nan"))

    pick_over = (sub[pred_col] > sub[line_col]).to_numpy()
    diff = (sub["tot"] - sub[line_col]).to_numpy(dtype=float)
    is_push = np.abs(diff) < 1e-9
    decided = ~is_push
    wins_arr = (pick_over[decided] == (diff[decided] > 0)).astype(float)
    w = int(wins_arr.sum())
    l = int(len(wins_arr) - w)
    p_cnt = int(is_push.sum())

    dec_df = sub.loc[decided]
    t_cl = week_clustered_t(wins_arr - BE_110, _cluster_keys(dec_df)) if len(wins_arr) >= 2 else float("nan")

    # Seasons at 50%+ & 2019-2025 slice
    s_ok = 0
    s_tot = 0
    rec_w = 0
    rec_l = 0
    by_season: Dict[int, Tuple[int, int]] = {}
    for S, grp in dec_df.groupby("season"):
        sg = grp[pred_col] > grp[line_col]
        sd = grp["tot"] - grp[line_col]
        sw = int((sg == (sd > 0)).sum())
        sl = int(len(grp) - sw)
        by_season[int(S)] = (sw, sl)
        if sw + sl > 0:
            s_tot += 1
            if sw >= sl:
                s_ok += 1
        if 2019 <= int(S) <= 2025:
            rec_w += sw
            rec_l += sl

    # CLV (movement from line_col toward close_col in picked direction)
    clv_avg = float("nan")
    clv_t = float("nan")
    if close_col and close_col in sub.columns and close_col != line_col:
        cl_sub = sub[sub[close_col].notna()].copy()
        if not cl_sub.empty:
            mv = (cl_sub[close_col] - cl_sub[line_col]).to_numpy(dtype=float) * np.where(
                (cl_sub[pred_col] > cl_sub[line_col]).to_numpy(), 1.0, -1.0
            )
            clv_avg = float(np.mean(mv))
            clv_t = week_clustered_t(mv, _cluster_keys(cl_sub))

    return dict(
        n_all=int(len(sub)),
        w=w,
        l=l,
        p=p_cnt,
        pct=(w / (w + l)) if (w + l) > 0 else float("nan"),
        z=z_vs_50(w, l),
        t_cl=t_cl,
        roi=flat_roi_110(w, l),
        seasons_50plus=s_ok,
        seasons_total=s_tot,
        recent_w=rec_w,
        recent_l=rec_l,
        recent_pct=(rec_w / (rec_w + rec_l)) if (rec_w + rec_l) > 0 else float("nan"),
        clv_avg=clv_avg,
        clv_t=clv_t,
        by_season=by_season,
    )


def eval_under_slice(df: pd.DataFrame, line_col: str = "tl") -> Dict[str, Any]:
    """Evaluate blind Under record, ROI, week-clustered t-stat vs -110 breakeven."""
    sub = df[df[line_col].notna() & df["tot"].notna()].copy()
    if sub.empty:
        return dict(n_all=0, w=0, l=0, p=0, pct=float("nan"), z=float("nan"), t_cl=float("nan"),
                    roi=float("nan"), seasons_50plus=0, seasons_total=0, recent_w=0, recent_l=0,
                    recent_pct=float("nan"))
    diff = (sub["tot"] - sub[line_col]).to_numpy(dtype=float)
    is_push = np.abs(diff) < 1e-9
    decided = ~is_push
    wins_arr = (diff[decided] < 0).astype(float)
    w = int(wins_arr.sum())
    l = int(len(wins_arr) - w)
    p_cnt = int(is_push.sum())
    dec_df = sub.loc[decided]
    t_cl = week_clustered_t(wins_arr - BE_110, _cluster_keys(dec_df)) if len(wins_arr) >= 2 else float("nan")

    s_ok = 0
    s_tot = 0
    rec_w = 0
    rec_l = 0
    for S, grp in dec_df.groupby("season"):
        sd = grp["tot"] - grp[line_col]
        sw = int((sd < 0).sum())
        sl = int((sd > 0).sum())
        if sw + sl > 0:
            s_tot += 1
            if sw >= sl:
                s_ok += 1
        if 2019 <= int(S) <= 2025:
            rec_w += sw
            rec_l += sl

    return dict(
        n_all=int(len(sub)),
        w=w,
        l=l,
        p=p_cnt,
        pct=(w / (w + l)) if (w + l) > 0 else float("nan"),
        z=z_vs_50(w, l),
        t_cl=t_cl,
        roi=flat_roi_110(w, l),
        seasons_50plus=s_ok,
        seasons_total=s_tot,
        recent_w=rec_w,
        recent_l=rec_l,
        recent_pct=(rec_w / (rec_w + rec_l)) if (rec_w + rec_l) > 0 else float("nan"),
    )


# ---------------------------------------------------------------------------
# Part 2: Pre-Registered 6-Point Wong Teaser Shadow Bench
# ---------------------------------------------------------------------------

WONG_PRICE_TIERS: Tuple[int, ...] = (-110, -115, -120, -125)


def wong_breakeven(american_odds: int) -> float:
    """Exact implied per-leg win probability to break even on a 2-leg teaser at American odds.

    For negative American odds -A, net payout is b = 100 / A, total return is 1 + b = (A + 100) / A.
    Breakeven satisfies p^2 * (1 + b) = 1 => p = sqrt(A / (A + 100)).
    """
    if american_odds >= 0:
        dec_ret = 1.0 + american_odds / 100.0
    else:
        dec_ret = 1.0 + 100.0 / abs(american_odds)
    return math.sqrt(1.0 / dec_ret)


def wong_roi_from_rates(p_win: float, p_push: float, american_odds: int, ties_push: bool = True) -> float:
    """Exact expected flat ROI per 1 unit risked on a 2-leg teaser given leg (p_win, p_push).

    - ties_push=True (standard Vegas/Circa rule):
        Win+Win pays +b; Win+Push or Push+Push refunds 0; any Loss pays -1.
        ROI = p_win^2 * b - (1 - (p_win + p_push)^2)
    - ties_push=False (ties=lose rule):
        Win+Win pays +b; anything else pays -1.
        ROI = p_win^2 * (1 + b) - 1
    """
    b = (american_odds / 100.0) if american_odds > 0 else (100.0 / abs(american_odds))
    if ties_push:
        return (p_win ** 2) * b - (1.0 - (p_win + p_push) ** 2)
    return (p_win ** 2) * (1.0 + b) - 1.0


def qualify_wong_leg(
    spread_home_margin: Optional[float],
    result_home_margin: Optional[float],
    teaser_pts: float = 6.0,
) -> Optional[Dict[str, Any]]:
    """Test whether a game qualifies as a classic 6-point Wong Teaser leg.

    Convention (matching nflverse games.csv and nfl_gbench.py):
      - spread_home_margin > 0 means HOME is favored by that many points
        (so home betting spread = -spread_home_margin, away betting spread = +spread_home_margin).
      - result_home_margin = home_score - away_score.

    Qualification windows (strictly classic Wong):
      - Favorite: team betting spread in [-8.5, -7.5] -> teased to [-2.5, -1.5]
      - Underdog: team betting spread in [+1.5, +2.5] -> teased to [+7.5, +8.5]

    Returns None if not qualifying, else dict with side, role, orig_spread, teased_spread,
    and outcome ('win', 'loss', 'push', or None if result is missing).
    """
    if spread_home_margin is None or not math.isfinite(spread_home_margin):
        return None
    home_bet_spread = -float(spread_home_margin)
    away_bet_spread = float(spread_home_margin)

    side = None
    role = None
    orig_spread = None
    team_margin = None

    eps = 1e-9
    if -8.5 - eps <= home_bet_spread <= -7.5 + eps:
        side, role, orig_spread = "home", "fav", home_bet_spread
        team_margin = None if result_home_margin is None else float(result_home_margin)
    elif 1.5 - eps <= home_bet_spread <= 2.5 + eps:
        side, role, orig_spread = "home", "dog", home_bet_spread
        team_margin = None if result_home_margin is None else float(result_home_margin)
    elif -8.5 - eps <= away_bet_spread <= -7.5 + eps:
        side, role, orig_spread = "away", "fav", away_bet_spread
        team_margin = None if result_home_margin is None else -float(result_home_margin)
    elif 1.5 - eps <= away_bet_spread <= 2.5 + eps:
        side, role, orig_spread = "away", "dog", away_bet_spread
        team_margin = None if result_home_margin is None else -float(result_home_margin)
    else:
        return None

    teased_spread = orig_spread + float(teaser_pts)
    outcome = None
    if team_margin is not None and math.isfinite(team_margin):
        cover_margin = team_margin + teased_spread
        if abs(cover_margin) < 1e-9:
            outcome = "push"
        elif cover_margin > 0:
            outcome = "win"
        else:
            outcome = "loss"

    return {
        "side": side,
        "role": role,
        "orig_spread": round(orig_spread, 2),
        "teased_spread": round(teased_spread, 2),
        "outcome": outcome,
    }


def _same_week_pair_roi(legs_df: pd.DataFrame, american_odds: int, ties_push: bool) -> Tuple[int, float]:
    """Realized flat ROI over all C(k, 2) same-week 2-leg teaser combinations."""
    b = 100.0 / abs(american_odds)
    n_pairs = 0
    pnl_sum = 0.0
    for (_, _), grp in legs_df.groupby(["season", "week"]):
        outs = grp["outcome"].tolist()
        k = len(outs)
        if k < 2:
            continue
        for i in range(k):
            for j in range(i + 1, k):
                o1, o2 = outs[i], outs[j]
                n_pairs += 1
                if o1 == "win" and o2 == "win":
                    pnl_sum += b
                elif ties_push and ("loss" not in (o1, o2)):
                    pnl_sum += 0.0
                else:
                    pnl_sum -= 1.0
    return n_pairs, (pnl_sum / n_pairs if n_pairs > 0 else float("nan"))


def evaluate_wong_slice(legs_df: pd.DataFrame) -> Dict[str, Any]:
    """Compute complete Wong Teaser shadow bench metrics for a DataFrame of qualifying legs."""
    n = len(legs_df)
    if n == 0:
        return dict(
            n=0, w=0, l=0, p=0,
            win_pct_excl_push=float("nan"),
            win_pct_incl_push=float("nan"),
            push_pct=float("nan"),
            tiers={},
            seasons_profitable_110=0,
            seasons_profitable_120=0,
            seasons_total=0,
            t_cl_110_push=float("nan"),
            t_cl_120_push=float("nan"),
            t_cl_110_lose=float("nan"),
            t_cl_120_lose=float("nan"),
        )

    w = int((legs_df["outcome"] == "win").sum())
    l = int((legs_df["outcome"] == "loss").sum())
    p = int((legs_df["outcome"] == "push").sum())
    p_win = w / n
    p_push = p / n
    win_excl = w / (w + l) if (w + l) > 0 else float("nan")

    # Week-clustered t-stats against -110 and -120 breakeven
    be_110 = wong_breakeven(-110)
    be_120 = wong_breakeven(-120)
    non_push = legs_df[legs_df["outcome"] != "push"]
    y_excl = (non_push["outcome"] == "win").astype(float).to_numpy()
    y_incl = (legs_df["outcome"] == "win").astype(float).to_numpy()

    t_cl_110_push = week_clustered_t(y_excl - be_110, _cluster_keys(non_push)) if len(y_excl) >= 2 else float("nan")
    t_cl_120_push = week_clustered_t(y_excl - be_120, _cluster_keys(non_push)) if len(y_excl) >= 2 else float("nan")
    t_cl_110_lose = week_clustered_t(y_incl - be_110, _cluster_keys(legs_df)) if n >= 2 else float("nan")
    t_cl_120_lose = week_clustered_t(y_incl - be_120, _cluster_keys(legs_df)) if n >= 2 else float("nan")

    tiers: Dict[int, Dict[str, Any]] = {}
    for px in WONG_PRICE_TIERS:
        be = wong_breakeven(px)
        roi_push = wong_roi_from_rates(p_win, p_push, px, ties_push=True)
        roi_lose = wong_roi_from_rates(p_win, p_push, px, ties_push=False)
        n_pairs, pair_roi_push = _same_week_pair_roi(legs_df, px, ties_push=True)
        _, pair_roi_lose = _same_week_pair_roi(legs_df, px, ties_push=False)
        tiers[px] = dict(
            breakeven=be,
            roi_ties_push=roi_push,
            roi_ties_lose=roi_lose,
            n_pairs=n_pairs,
            pair_roi_ties_push=pair_roi_push,
            pair_roi_ties_lose=pair_roi_lose,
        )

    s_prof_110 = 0
    s_prof_120 = 0
    s_tot = 0
    for _, grp in legs_df.groupby("season"):
        gn = len(grp)
        if gn == 0:
            continue
        s_tot += 1
        gw = int((grp["outcome"] == "win").sum()) / gn
        gp = int((grp["outcome"] == "push").sum()) / gn
        if wong_roi_from_rates(gw, gp, -110, ties_push=True) > 0:
            s_prof_110 += 1
        if wong_roi_from_rates(gw, gp, -120, ties_push=True) > 0:
            s_prof_120 += 1

    return dict(
        n=n,
        w=w,
        l=l,
        p=p,
        win_pct_excl_push=win_excl,
        win_pct_incl_push=p_win,
        push_pct=p_push,
        tiers=tiers,
        seasons_profitable_110=s_prof_110,
        seasons_profitable_120=s_prof_120,
        seasons_total=s_tot,
        t_cl_110_push=t_cl_110_push,
        t_cl_120_push=t_cl_120_push,
        t_cl_110_lose=t_cl_110_lose,
        t_cl_120_lose=t_cl_120_lose,
    )


def extract_wong_legs(
    df: pd.DataFrame,
    line_col: str,
    total_col: str,
    low_total_cap: Optional[float] = None,
    role_filter: Optional[str] = None,
) -> pd.DataFrame:
    """Extract all settled qualifying 6-point Wong Teaser legs from a games DataFrame."""
    rows: List[Dict[str, Any]] = []
    if line_col not in df.columns:
        return pd.DataFrame(columns=["season", "week", "gid", "side", "role", "orig_spread", "teased_spread", "total_line", "outcome"])
    for r in df.itertuples():
        res = _safe_float(getattr(r, "res", None))
        spr = _safe_float(getattr(r, line_col, None))
        tl = _safe_float(getattr(r, total_col, None)) if total_col in df.columns else None
        if res is None or spr is None:
            continue
        if low_total_cap is not None:
            if tl is None or tl > low_total_cap + 1e-9:
                continue
        q = qualify_wong_leg(spr, res, teaser_pts=6.0)
        if q is None or q["outcome"] is None:
            continue
        if role_filter is not None and q["role"] != role_filter:
            continue
        rows.append(
            dict(
                season=int(r.season),
                week=int(r.week),
                gid=str(r.gid),
                side=q["side"],
                role=q["role"],
                orig_spread=q["orig_spread"],
                teased_spread=q["teased_spread"],
                total_line=tl,
                outcome=q["outcome"],
            )
        )
    return pd.DataFrame(rows)


def evaluate_wong_bench(
    d: pd.DataFrame,
    start_season: int = 2015,
    end_season: int = 2025,
    low_total_cap: float = 44.0,
) -> Dict[str, Dict[str, Any]]:
    """Run the full pre-registered Wong Teaser Shadow Bench across all splits."""
    sub = d[(d["season"] >= start_season) & (d["season"] <= end_season) & d["res"].notna()].copy()
    specs = [
        ("closer_all", "spr", "tl", None, None),
        ("closer_low_total", "spr", "tl", low_total_cap, None),
        ("closer_fav", "spr", "tl", None, "fav"),
        ("closer_dog", "spr", "tl", None, "dog"),
        ("opener_all", "op", "top", None, None),
        ("opener_low_total", "op", "top", low_total_cap, None),
    ]
    out: Dict[str, Dict[str, Any]] = {}
    for name, lcol, tcol, cap, role in specs:
        legs = extract_wong_legs(sub, lcol, tcol, low_total_cap=cap, role_filter=role)
        out[name] = evaluate_wong_slice(legs)
    return out


# ---------------------------------------------------------------------------
# Full Evaluation & Pre-Registered Verdict Table
# ---------------------------------------------------------------------------

def evaluate_totals_model(d: pd.DataFrame, start_season: int = 2015, end_season: int = 2025) -> Dict[str, Any]:
    """Head-to-head accuracy, O/U edge, and Fixed-Outdoor Wind evaluation."""
    t = d[(d["season"] >= start_season) & (d["season"] <= end_season) & d["tot"].notna()].copy()
    m = t["pt_v2"].notna() & t["pt_base"].notna()
    te = t.loc[m].copy()

    def _mae(frame: pd.DataFrame, col: str) -> float:
        x = frame[frame[col].notna()]
        return float(np.mean(np.abs(x["tot"] - x[col]))) if len(x) else float("nan")

    def _rmse(frame: pd.DataFrame, col: str) -> float:
        x = frame[frame[col].notna()]
        return float(np.sqrt(np.mean((x["tot"] - x[col]) ** 2))) if len(x) else float("nan")

    mae_v2 = _mae(te, "pt_v2")
    mae_base = _mae(te, "pt_base")
    mae_close = _mae(te, "tl")
    mae_open = _mae(te, "top")
    te_open = te[te["top"].notna()]
    n_open = int(len(te_open))
    mae_close_open = _mae(te_open, "tl")
    mae_v2_open = _mae(te_open, "pt_v2")

    # Week-clustered t-stat for MAE improvement (positive = v2 beats baseline Pts)
    mae_gain = np.abs(te["tot"] - te["pt_base"]).to_numpy(dtype=float) - np.abs(te["tot"] - te["pt_v2"]).to_numpy(dtype=float)
    t_mae_gain = week_clustered_t(mae_gain, _cluster_keys(te)) if len(te) >= 2 else float("nan")

    # Seasons won (v2 MAE < baseline Pts MAE)
    seasons_won = 0
    seasons_eval = 0
    by_season_mae: List[Dict[str, Any]] = []
    for S, grp in te.groupby("season"):
        m_b = _mae(grp, "pt_base")
        m_v = _mae(grp, "pt_v2")
        m_c = _mae(grp, "tl")
        seasons_eval += 1
        if m_v < m_b:
            seasons_won += 1
        by_season_mae.append(dict(season=int(S), n=int(len(grp)), mae_base=m_b, mae_v2=m_v, mae_close=m_c))

    # O/U records at 2+ pt opener & closer gaps (mnf == 0)
    ou_v2_open = eval_ou_slice(te, "pt_v2", "top", min_gap=2.0, exclude_mnf=True, close_col="tl")
    ou_v2_close = eval_ou_slice(te, "pt_v2", "tl", min_gap=2.0, exclude_mnf=True, close_col=None)
    ou_base_open = eval_ou_slice(te, "pt_base", "top", min_gap=2.0, exclude_mnf=True, close_col="tl")
    ou_base_close = eval_ou_slice(te, "pt_base", "tl", min_gap=2.0, exclude_mnf=True, close_col=None)

    # Fixed-Outdoor Wind Unders (strictly is_fixed_outdoor == 1; excludes retractable roofs!)
    fixed_od = t[(t["is_fixed_outdoor"] == 1.0) & t["wind"].notna() & t["tl"].notna()].copy()
    wind_10_19 = eval_under_slice(fixed_od[(fixed_od["wind"] >= 10.0) & (fixed_od["wind"] <= 19.0)], "tl")
    wind_15_plus = eval_under_slice(fixed_od[fixed_od["wind"] >= 15.0], "tl")
    wind_10_19_open = eval_under_slice(fixed_od[(fixed_od["wind"] >= 10.0) & (fixed_od["wind"] <= 19.0)], "top")
    wind_15_plus_open = eval_under_slice(fixed_od[fixed_od["wind"] >= 15.0], "top")

    # Wind bands on fixed-outdoor stadiums
    wind_bands: Dict[str, Dict[str, Any]] = {}
    for lab, lo, hi in (("0-4 mph", 0.0, 4.99), ("5-9 mph", 5.0, 9.99), ("10-14 mph", 10.0, 14.99), ("15-19 mph", 15.0, 19.99), ("20+ mph", 20.0, 999.0)):
        wind_bands[lab] = eval_under_slice(fixed_od[(fixed_od["wind"] >= lo) & (fixed_od["wind"] <= hi)], "tl")

    # Retractable "open" comparison (shows censored sample excluded from fixed outdoor)
    retract_open = t[(t["is_retractable"] == 1) & (t["roof"].astype(str).str.lower() == "open") & t["tl"].notna()]
    retract_open_under = eval_under_slice(retract_open, "tl")

    # Optional forecast wind evaluation on fixed-outdoor stadiums
    fcst_od = t[(t["is_fixed_outdoor"] == 1.0) & t["wind_fcst"].notna() & t["tl"].notna()].copy()
    fcst_10_19 = eval_under_slice(fcst_od[(fcst_od["wind_fcst"] >= 10.0) & (fcst_od["wind_fcst"] < 20.0)], "tl") if not fcst_od.empty else None
    fcst_15_plus = eval_under_slice(fcst_od[fcst_od["wind_fcst"] >= 15.0], "tl") if not fcst_od.empty else None

    return dict(
        n=int(len(te)),
        mae_base=mae_base,
        mae_v2=mae_v2,
        mae_open=mae_open,
        n_open=n_open,
        mae_close_open=mae_close_open,
        mae_v2_open=mae_v2_open,
        mae_close=mae_close,
        rmse_base=_rmse(te, "pt_base"),
        rmse_v2=_rmse(te, "pt_v2"),
        rmse_close=_rmse(te, "tl"),
        mae_gain_avg=float(np.mean(mae_gain)) if len(mae_gain) else float("nan"),
        t_mae_gain=t_mae_gain,
        seasons_won=seasons_won,
        seasons_eval=seasons_eval,
        by_season_mae=by_season_mae,
        ou_v2_open=ou_v2_open,
        ou_v2_close=ou_v2_close,
        ou_base_open=ou_base_open,
        ou_base_close=ou_base_close,
        fixed_outdoor_n=int(len(fixed_od)),
        wind_10_19=wind_10_19,
        wind_15_plus=wind_15_plus,
        wind_10_19_open=wind_10_19_open,
        wind_15_plus_open=wind_15_plus_open,
        wind_bands=wind_bands,
        retract_open_under=retract_open_under,
        fcst_10_19=fcst_10_19,
        fcst_15_plus=fcst_15_plus,
    )


def build_verdicts(tot_res: Dict[str, Any], wong_res: Dict[str, Dict[str, Any]]) -> List[Dict[str, str]]:
    """Pre-registered PASS / FAIL / NOT SETTLED verdict table."""
    verdicts: List[Dict[str, str]] = []

    def _fmt_pct(v: float) -> str:
        return "n/a" if not math.isfinite(v) else f"{100.0 * v:.2f}%"

    def _fmt_num(v: float, dp: int = 2) -> str:
        return "n/a" if not math.isfinite(v) else f"{v:+.{dp}f}"

    # Gate T0: Accuracy vs shipped Pts
    t0_n = tot_res["n"]
    if t0_n < 100:
        t0_v = "NOT SETTLED"
    else:
        need_s = max(1, math.ceil(tot_res["seasons_eval"] * (7.0 / 11.0)))
        ok = (
            math.isfinite(tot_res["mae_v2"])
            and math.isfinite(tot_res["mae_base"])
            and tot_res["mae_v2"] < tot_res["mae_base"]
            and tot_res["seasons_won"] >= need_s
            and math.isfinite(tot_res["t_mae_gain"])
            and tot_res["t_mae_gain"] >= 1.65
        )
        t0_v = "PASS" if ok else "FAIL"
    verdicts.append(dict(
        gate="T0: Totals v2 MAE vs Pts",
        rule="MAE < Pts, >=7/11 seasons, cl-t >= 1.65",
        observed=f"v2 {tot_res['mae_v2']:.3f} vs Pts {tot_res['mae_base']:.3f} ({tot_res['seasons_won']}/{tot_res['seasons_eval']} s, cl-t {_fmt_num(tot_res['t_mae_gain'])})" if math.isfinite(tot_res["mae_v2"]) else "n/a",
        verdict=t0_v,
    ))

    # Gate T1a / T1b: Totals v2 2+ pt O/U at Opener & Closer
    for gate_nm, key in (("T1a: Totals v2 2+ pt vs Opener (mnf=0)", "ou_v2_open"),
                         ("T1b: Totals v2 2+ pt vs Closer (mnf=0)", "ou_v2_close")):
        r = tot_res[key]
        dec_n = r["w"] + r["l"]
        if dec_n < 150:
            v = "NOT SETTLED"
        else:
            need_s = max(1, math.ceil(r["seasons_total"] * (8.0 / 11.0)))
            ok = (
                r["pct"] >= BE_110
                and math.isfinite(r["t_cl"]) and r["t_cl"] >= 2.0
                and r["seasons_50plus"] >= need_s
                and (r["recent_w"] + r["recent_l"] == 0 or r["recent_pct"] >= BE_110)
            )
            v = "PASS" if ok else "FAIL"
        verdicts.append(dict(
            gate=gate_nm,
            rule="N>=150, >=52.38%, cl-t>=2.0, 8/11 s, 19-25>=52.38%",
            observed=f"{r['w']}-{r['l']} ({_fmt_pct(r['pct'])}, cl-t {_fmt_num(r['t_cl'])}, {r['seasons_50plus']}/{r['seasons_total']} s)",
            verdict=v,
        ))

    # Gate W1 / W2: Fixed-Outdoor Wind Unders
    for gate_nm, key, min_n in (("W1: Fixed-Outdoor Wind 10-19 mph Under (MEASURED wind: a lead, not a bet)", "wind_10_19", 150),
                                ("W2: Fixed-Outdoor Wind 15+ mph Under (MEASURED wind: a lead, not a bet)", "wind_15_plus", 100)):
        r = tot_res[key]
        dec_n = r["w"] + r["l"]
        if dec_n < min_n:
            v = "NOT SETTLED"
        else:
            need_s = max(1, math.ceil(r["seasons_total"] * (8.0 / 11.0))) if min_n >= 150 else 0
            ok = (
                r["pct"] >= BE_110
                and math.isfinite(r["t_cl"]) and r["t_cl"] >= 2.0
                and (need_s == 0 or r["seasons_50plus"] >= need_s)
                and (r["recent_w"] + r["recent_l"] == 0 or r["recent_pct"] >= BE_110)
            )
            v = "PASS" if ok else "FAIL"
        verdicts.append(dict(
            gate=gate_nm,
            rule=f"N>={min_n}, >=52.38%, cl-t>=2.0, 19-25>=52.38%",
            observed=f"{r['w']}-{r['l']} ({_fmt_pct(r['pct'])}, cl-t {_fmt_num(r['t_cl'])}, {r['seasons_50plus']}/{r['seasons_total']} s)",
            verdict=v,
        ))

    # Gate WT1 / WT2 / WT3: 6-Point Wong Teasers (@ -120, ties=push)
    be120 = wong_breakeven(-120)
    for gate_nm, key, min_n in (("WT1: Wong Teaser Closer All (-120, ties=push)", "closer_all", 150),
                                ("WT2: Wong Teaser Closer Low-Tot<=44 (-120)", "closer_low_total", 100),
                                ("WT3: Wong Teaser Opener All (-120, ties=push)", "opener_all", 150)):
        r = wong_res[key]
        if r["n"] < min_n:
            v = "NOT SETTLED"
            obs = f"{r['w']}-{r['l']}-{r['p']} (N={r['n']})"
        else:
            t120 = r["tiers"][-120]
            ok = (
                t120["roi_ties_push"] > 0.0
                and r["win_pct_excl_push"] >= be120
                and math.isfinite(r["t_cl_120_push"]) and r["t_cl_120_push"] >= 1.65
            )
            v = "PASS" if ok else "FAIL"
            obs = (
                f"{r['w']}-{r['l']}-{r['p']} ({_fmt_pct(r['win_pct_excl_push'])} excl-P, "
                f"ROI {_fmt_pct(t120['roi_ties_push'])}, cl-t {_fmt_num(r['t_cl_120_push'])})"
            )
        verdicts.append(dict(
            gate=gate_nm,
            rule=f"N>={min_n}, leg>={100*be120:.2f}%, ROI>0%, cl-t>=1.65",
            observed=obs,
            verdict=v,
        ))

    return verdicts


# ---------------------------------------------------------------------------
# Crisp Markdown Report Formatter
# ---------------------------------------------------------------------------

def _fp(v: float, dp: int = 2) -> str:
    return "n/a" if (v is None or not math.isfinite(v)) else f"{100.0 * v:.{dp}f}%"


def _fn(v: float, dp: int = 2, signed: bool = False) -> str:
    if v is None or not math.isfinite(v):
        return "n/a"
    return f"{v:+.{dp}f}" if signed else f"{v:.{dp}f}"


def format_markdown_report(
    tot_res: Dict[str, Any],
    wong_primary: Dict[str, Dict[str, Any]],
    wong_full: Dict[str, Dict[str, Any]],
    holdout_tot: Optional[Dict[str, Any]],
    holdout_wong: Optional[Dict[str, Dict[str, Any]]],
    verdicts: List[Dict[str, str]],
    fold_logs: List[Dict[str, Any]],
    eval_span: Tuple[int, int] = (2015, 2025),
) -> str:
    lines: List[str] = []
    s0, s1 = eval_span
    lines.append(f"# NFL Totals v2 + Fixed-Outdoor Wind + Wong Teaser Shadow Bench ({s0}-{s1}, {HOLDOUT_SEASON} Holdout)")
    lines.append("")

    # Verdict Table
    lines.append("## Pre-Registered Verdict Summary")
    lines.append("")
    lines.append("| Gate | Pre-Registered Rule | Observed | Verdict |")
    lines.append("| --- | --- | --- | --- |")
    for v in verdicts:
        lines.append(f"| {v['gate']} | {v['rule']} | {v['observed']} | **{v['verdict']}** |")
    lines.append("")

    # Part 1A: Accuracy
    lines.append(f"## Part 1: NFL Totals v2 Walk-Forward Evaluation ({s0}-{s1})")
    lines.append("")
    lines.append(f"Games evaluated: **{tot_res['n']}** | Seasons won vs shipped `Pts`: **{tot_res['seasons_won']} of {tot_res['seasons_eval']}** | MAE gain: **{_fn(tot_res['mae_gain_avg'], 3, True)} pts** (week-clustered t = **{_fn(tot_res['t_mae_gain'], 2, True)}**)")
    lines.append("")
    lines.append("| Model / Benchmark | MAE | RMSE |")
    lines.append("| --- | ---: | ---: |")
    lines.append(f"| Shipped `Pts` Baseline | {_fn(tot_res['mae_base'], 3)} | {_fn(tot_res['rmse_base'], 3)} |")
    lines.append(f"| **NFL Totals v2 (Early QB + Fixed-Outdoor Wind + RZ/Pace/PROE + MM)** | **{_fn(tot_res['mae_v2'], 3)}** | **{_fn(tot_res['rmse_v2'], 3)}** |")
    lines.append(f"| Opening Total (`nfelo`), only the {tot_res.get('n_open', 0)} games with an opener on file (on those games: close {_fn(tot_res.get('mae_close_open', float('nan')), 3)}, v2 {_fn(tot_res.get('mae_v2_open', float('nan')), 3)}) | {_fn(tot_res['mae_open'], 3)} | n/a |")
    lines.append(f"| Closing Total (`games.csv`) | {_fn(tot_res['mae_close'], 3)} | {_fn(tot_res['rmse_close'], 3)} |")
    lines.append("")

    # Part 1B: O/U 2+ pt edges (mnf == 0)
    lines.append("### O/U Record at 2.0+ Point Gaps (Excluding Monday Carryover `mnf == 0`)")
    lines.append("")
    lines.append("| Strategy | W-L-P | Win% | Flat -110 ROI | cl-t (vs BE) | Seasons >=50% | 2019-2025 | Avg CLV (cl-t) |")
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | --- | --- |")
    for label, key in (
        ("Totals v2 vs Opener (2+ pt)", "ou_v2_open"),
        ("Totals v2 vs Closer (2+ pt)", "ou_v2_close"),
        ("Shipped Pts vs Opener (2+ pt)", "ou_base_open"),
        ("Shipped Pts vs Closer (2+ pt)", "ou_base_close"),
    ):
        r = tot_res[key]
        clv_txt = f"{_fn(r['clv_avg'], 2, True)} ({_fn(r['clv_t'], 2, True)})" if math.isfinite(r["clv_avg"]) else "n/a"
        rec_txt = f"{r['recent_w']}-{r['recent_l']} ({_fp(r['recent_pct'], 1)})"
        lines.append(
            f"| {label} | {r['w']}-{r['l']}-{r['p']} | {_fp(r['pct'], 2)} | {_fp(r['roi'], 2)} | "
            f"{_fn(r['t_cl'], 2, True)} | {r['seasons_50plus']}/{r['seasons_total']} | {rec_txt} | {clv_txt} |"
        )
    lines.append("")

    # Part 1C: Fixed-Outdoor Wind Unders
    lines.append("### Fixed-Outdoor Wind Unders (Strictly `is_fixed_outdoor == 1`; Excludes Retractable Roofs)")
    lines.append("")
    lines.append(f"Fixed-outdoor games with measured wind & closing total: **{tot_res['fixed_outdoor_n']}** | Excluded retractable-roof `open` games: **{tot_res['retract_open_under']['n_all']}** (Under {tot_res['retract_open_under']['w']}-{tot_res['retract_open_under']['l']}, {_fp(tot_res['retract_open_under']['pct'], 1)})")
    lines.append("")
    lines.append("| Wind Bucket (Fixed-Outdoor Only) | Line | W-L-P | Under% | Flat -110 ROI | cl-t (vs BE) | Seasons >=50% | 2019-2025 |")
    lines.append("| --- | --- | --- | ---: | ---: | ---: | ---: | --- |")
    for label, line_nm, r in (
        ("10-19 mph (Measured)", "Close", tot_res["wind_10_19"]),
        ("15+ mph (Measured)", "Close", tot_res["wind_15_plus"]),
        ("10-19 mph (Measured)", "Open", tot_res["wind_10_19_open"]),
        ("15+ mph (Measured)", "Open", tot_res["wind_15_plus_open"]),
    ):
        rec_txt = f"{r['recent_w']}-{r['recent_l']} ({_fp(r['recent_pct'], 1)})"
        lines.append(
            f"| {label} | {line_nm} | {r['w']}-{r['l']}-{r['p']} | {_fp(r['pct'], 2)} | {_fp(r['roi'], 2)} | "
            f"{_fn(r['t_cl'], 2, True)} | {r['seasons_50plus']}/{r['seasons_total']} | {rec_txt} |"
        )
    if tot_res.get("fcst_10_19") is not None:
        for label, r in (("10-19 mph (Forecast)", tot_res["fcst_10_19"]), ("15+ mph (Forecast)", tot_res["fcst_15_plus"])):
            rec_txt = f"{r['recent_w']}-{r['recent_l']} ({_fp(r['recent_pct'], 1)})"
            lines.append(
                f"| {label} | Close | {r['w']}-{r['l']}-{r['p']} | {_fp(r['pct'], 2)} | {_fp(r['roi'], 2)} | "
                f"{_fn(r['t_cl'], 2, True)} | {r['seasons_50plus']}/{r['seasons_total']} | {rec_txt} |"
            )
    lines.append("")

    # Part 2: Wong Teaser Shadow Bench
    lines.append(f"## Part 2: Pre-Registered 6-Point Wong Teaser Shadow Bench ({s0}-{HOLDOUT_SEASON})")
    lines.append("")
    be_line = ", ".join(f"`{px}`: **{100.0 * wong_breakeven(px):.2f}%**" for px in WONG_PRICE_TIERS)
    lines.append(f"Implied 2-leg per-leg breakeven: {be_line}")
    lines.append("")
    lines.append(f"### Primary Window ({s0}-{s1})")
    lines.append("")
    lines.append("| Split | Legs (W-L-P) | Leg Win% (Excl P) | Leg Win% (Incl P) | Push% | ROI -110 (P / L) | ROI -115 (P / L) | ROI -120 (P / L) | ROI -125 (P / L) | Seasons Prof (-120) | cl-t vs -120 |")
    lines.append("| --- | --- | ---: | ---: | ---: | --- | --- | --- | --- | ---: | ---: |")
    split_labels = [
        ("closer_all", "Closer: All Qualifying"),
        ("closer_low_total", "Closer: Low Total (<=44.0)"),
        ("closer_fav", "Closer: Favorites (-8.5 to -7.5)"),
        ("closer_dog", "Closer: Underdogs (+1.5 to +2.5)"),
        ("opener_all", "Opener: All Qualifying"),
        ("opener_low_total", "Opener: Low Total (<=44.0)"),
    ]
    for key, label in split_labels:
        r = wong_primary[key]
        if r["n"] == 0:
            lines.append(f"| {label} | 0-0-0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 0/0 | n/a |")
            continue
        t_cells = []
        for px in WONG_PRICE_TIERS:
            ti = r["tiers"][px]
            t_cells.append(f"{_fp(ti['roi_ties_push'], 1)} / {_fp(ti['roi_ties_lose'], 1)}")
        lines.append(
            f"| {label} | {r['w']}-{r['l']}-{r['p']} | {_fp(r['win_pct_excl_push'], 2)} | {_fp(r['win_pct_incl_push'], 2)} | "
            f"{_fp(r['push_pct'], 2)} | {' | '.join(t_cells)} | {r['seasons_profitable_120']}/{r['seasons_total']} | "
            f"{_fn(r['t_cl_120_push'], 2, True)} |"
        )
    lines.append("")

    # Full 2015-2026 shadow bench note if holdout games exist
    if holdout_tot and holdout_tot["n"] > 0:
        lines.append(f"### {HOLDOUT_SEASON} Holdout (Scored Once; Excluded From Verdicts)")
        lines.append("")
        lines.append(
            f"- Totals MAE ({holdout_tot['n']} games): `Pts` {_fn(holdout_tot['mae_base'], 3)}, "
            f"**Totals v2 {_fn(holdout_tot['mae_v2'], 3)}**, Close {_fn(holdout_tot['mae_close'], 3)}"
        )
        if holdout_wong:
            hw = holdout_wong["closer_all"]
            lines.append(
                f"- Wong Teaser Closer All ({HOLDOUT_SEASON}): {hw['w']}-{hw['l']}-{hw['p']} "
                f"({_fp(hw['win_pct_excl_push'], 2)} excl-push)"
            )
            fw = wong_full["closer_all"]
            if fw["n"] > 0:
                lines.append(
                    f"- Combined {s0}-{HOLDOUT_SEASON} Wong Teaser Closer All: {fw['w']}-{fw['l']}-{fw['p']} "
                    f"({_fp(fw['win_pct_excl_push'], 2)} excl-push, ROI -120 ties=push {_fp(fw['tiers'][-120]['roi_ties_push'], 2)})"
                )
        lines.append("")

    if fold_logs:
        last_fold = fold_logs[-1]
        lines.append(f"### Latest Walk-Forward Fold ({last_fold['season']}, alpha={last_fold['alpha']}, train={last_fold['train_min']}-{last_fold['train_max']}, n={last_fold['n_train']})")
        lines.append("")
        lines.append("Standardized Ridge weights (points per 1 SD):")
        w_str = ", ".join(f"`{k}`: {v:+.3f}" for k, v in last_fold["weights_std"].items())
        lines.append(f"- {w_str}")
        lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# End-to-End Runner & CLI
# ---------------------------------------------------------------------------

def run_pipeline(
    data_dir: str,
    out_path: Optional[str] = None,
    forecast_wind_path: Optional[str] = None,
    scramble_from: int = 0,
    first_train: int = FIRST_TRAIN_DEFAULT,
    first_test: int = FIRST_TEST_DEFAULT,
    last_test: int = LAST_TEST_DEFAULT,
) -> Dict[str, Any]:
    games_df = load_games(data_dir)
    seasons = sorted(int(s) for s in games_df["season"].unique())
    team_pbp, qb_pbp = load_pbp_summaries(data_dir, seasons)
    inj_set = load_injuries(data_dir, seasons)
    season_rosters, weekly_rosters = load_rosters(data_dir, seasons)
    nfelo_df = load_nfelo(data_dir)
    fcst_wind = load_forecast_wind(forecast_wind_path or data_dir)

    if scramble_from and scramble_from > 0:
        games_df, team_pbp, qb_pbp = apply_future_scramble(games_df, team_pbp, qb_pbp, scramble_from=scramble_from)

    df = build_totals_dataset(
        games_df=games_df,
        team_pbp=team_pbp,
        qb_pbp=qb_pbp,
        inj_set=inj_set,
        season_rosters=season_rosters,
        weekly_rosters=weekly_rosters,
        nfelo_df=nfelo_df,
        forecast_wind=fcst_wind,
    )

    # Adapt first_train automatically only if games_df starts later than FIRST_TRAIN_DEFAULT
    eff_first_train = max(first_train, int(df["season"].min())) if not df.empty else first_train
    df, fold_logs = fit_predict_totals(df, feats=FEATS, first_train=eff_first_train, first_test=first_test)

    tot_res = evaluate_totals_model(df, start_season=first_test, end_season=last_test)
    wong_primary = evaluate_wong_bench(df, start_season=first_test, end_season=last_test)
    wong_full = evaluate_wong_bench(df, start_season=first_test, end_season=HOLDOUT_SEASON)

    hold_df = df[df["season"] == HOLDOUT_SEASON]
    holdout_tot = evaluate_totals_model(df, start_season=HOLDOUT_SEASON, end_season=HOLDOUT_SEASON) if not hold_df.empty else None
    holdout_wong = evaluate_wong_bench(df, start_season=HOLDOUT_SEASON, end_season=HOLDOUT_SEASON) if not hold_df.empty else None

    verdicts = build_verdicts(tot_res, wong_primary)
    report_md = format_markdown_report(
        tot_res=tot_res,
        wong_primary=wong_primary,
        wong_full=wong_full,
        holdout_tot=holdout_tot,
        holdout_wong=holdout_wong,
        verdicts=verdicts,
        fold_logs=fold_logs,
        eval_span=(first_test, last_test),
    )

    if out_path:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        low = out_path.lower()
        if low.endswith(".parquet"):
            df.to_parquet(out_path, index=False)
        elif low.endswith(".csv"):
            df.to_csv(out_path, index=False)
        elif low.endswith(".json"):
            payload = dict(
                verdicts=verdicts,
                totals=tot_res,
                wong_primary=wong_primary,
                wong_full=wong_full,
                holdout_totals=holdout_tot,
                holdout_wong=holdout_wong,
                folds=fold_logs,
            )
            with open(out_path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, default=_json_default)
        else:
            df.to_parquet(out_path, index=False)

    return dict(
        df=df,
        folds=fold_logs,
        totals=tot_res,
        wong_primary=wong_primary,
        wong_full=wong_full,
        holdout_totals=holdout_tot,
        holdout_wong=holdout_wong,
        verdicts=verdicts,
        markdown=report_md,
    )


def _json_default(obj: Any) -> Any:
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.floating,)):
        return None if not math.isfinite(float(obj)) else float(obj)
    if isinstance(obj, float) and not math.isfinite(obj):
        return None
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return str(obj)


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="NFL Totals v2 + Fixed-Outdoor Wind + Wong Teaser Shadow Bench (READ-ONLY)")
    ap.add_argument("nfl_public_dir", help="Directory holding games.csv, pbp_<y>.parquet, roster_<y>.parquet, inj_<y>.parquet, etc.")
    ap.add_argument("--out", default=None, help="Optional output path (.parquet, .json, or .csv)")
    ap.add_argument("--forecast-wind", default=None, help="Optional forecast wind CSV path")
    ap.add_argument("--scramble-from", type=int, default=0, help="Optional leakage-test scramble season")
    ap.add_argument("--first-train", type=int, default=FIRST_TRAIN_DEFAULT, help="First training season (default 2007)")
    ap.add_argument("--first-test", type=int, default=FIRST_TEST_DEFAULT, help="First evaluated test season (default 2015)")
    ap.add_argument("--last-test", type=int, default=LAST_TEST_DEFAULT, help="Last evaluated test season (default 2025)")
    return ap.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    res = run_pipeline(
        data_dir=args.nfl_public_dir,
        out_path=args.out,
        forecast_wind_path=args.forecast_wind,
        scramble_from=args.scramble_from,
        first_train=args.first_train,
        first_test=args.first_test,
        last_test=args.last_test,
    )
    print(res["markdown"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
