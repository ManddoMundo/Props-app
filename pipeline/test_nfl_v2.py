#!/usr/bin/env python3
"""v4.31.0 quick checks on the live half of the NFL game model (nfl_v2.py) with a made-up three-club state file.
No data files needed. Run from pipeline/: python3 test_nfl_v2.py
It changes nothing and is not part of the daily job. Run it after any edit to nfl_v2.py or nfl_gbench.py's write_state.
The real release gate is the lab one (RUNBOOK, "NFL game model v2"): the bench's number and this file's number must
match on every played game of the season."""
import gzip, json, os, sys, tempfile, types, unittest
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nfl_v2

FEATS = ["elo", "pts", "pf", "ps", "rf", "rs", "qb", "qgap", "rest", "div", "hm", "mm"]
CONST = dict(K_FAST=0.12, K_SLOW=0.04, REV_EPA=0.35, K_MU=0.005, QB_PRIOR_N=200.0, QB_PRIOR=-0.05, QB_DECAY=0.985, QB_OFF=0.80, TQ_A=0.15, K_MM=0.30, REV_MM=0.25, K_H=0.01)


def state(**over):
    rate = lambda: dict(k=0.1, O={"AAA": 0.0, "BBB": 0.0}, Df={"AAA": 0.0, "BBB": 0.0}, mu=0.0, last={"AAA": 2026, "BBB": 2026})
    st = dict(season=2026, feats=FEATS, scale=[1.0] * 12, beta=[0, 0, 0, 0, 0, 0, 10.0, 0, 0, 0, 0, 0], const=CONST,      # only the quarterback term counts: 10 points per unit
              rates={n: rate() for n in ("pf", "ps", "rf", "rs")},
              qn={"star": 60.0, "backup": -40.0, "other": 0.0}, qd={"star": 400.0, "backup": 400.0, "other": 400.0}, qlast={"star": 2026, "backup": 2026, "other": 2026},
              tq={"AAA": 0.09, "BBB": -0.02}, lastqb={"AAA": "star", "BBB": "other"}, passers={"AAA": ["star", "backup"], "BBB": ["other"]},
              MR={"AAA": 0.0, "BBB": 0.0}, mlast={"AAA": 2026, "BBB": 2026}, H=0.0, hist={"2025_01_BBB_AAA": 3.25}, hist_open={"2025_01_BBB_AAA": 2.75})
    st.update(over); return st


def game(week, gid="2026_05_BBB_AAA", season=2026):
    return types.SimpleNamespace(season=season, week=week, game_id=gid, home_team="AAA", away_team="BBB", location="Home", home_qb_id="star", away_qb_id="other",
                                 home_rest=7, away_rest=7, div_game=0, spread_line=3.0, result=None)


class V2Live(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(); self.D = self.tmp + "/"
        pd.DataFrame(dict(game_id=["x"], posteam=["AAA"], defteam=["BBB"], epa=[0.1], qb_dropback=[1], rush=[0], qb_kneel=[0], qb_spike=[0], two_point_attempt=[0], id=["star"])
                     ).assign(**{"pass": [1]}).to_parquet(self.D + "nfl_play_by_play_2026.parquet")
        pd.DataFrame(dict(season=[2026], week=[5], gsis_id=["star"], report_status=["Out"])).to_parquet(self.D + "nfl_injuries_2026.parquet")

    def make(self, **over):
        p = self.D + "state.json.gz"
        with gzip.open(p, "wt") as f:
            json.dump(state(**over), f)
        return nfl_v2.V2(self.D, state=p)

    def q(self, V, i):
        return V._qpeek(i, 2026)

    def test_report_moves_the_live_number_not_the_move_card(self):
        V = self.make(ver="2.1", wk1_usual=True); r = game(5)      # the star is Out in week 5: the live number uses the backup
        live = V.margin(r, 0.0, 0.0); opened = V.margin_open(r)
        self.assertAlmostEqual(live, 10 * (self.q(V, "backup") - self.q(V, "other")), places=9)
        self.assertAlmostEqual(opened, 10 * (self.q(V, "star") - self.q(V, "other")), places=9)      # no report: last game's starter
        self.assertLess(live, opened)

    def test_week_one_reads_each_club_at_its_usual_level(self):
        V = self.make(ver="2.1", wk1_usual=True); r = game(1, gid="2026_01_BBB_AAA")
        self.assertAlmostEqual(V.margin(r, 0.0, 0.0), 10 * (0.09 - (-0.02)), places=9)
        self.assertAlmostEqual(V.margin_open(r), 10 * (0.09 - (-0.02)), places=9)

    def test_an_old_state_file_is_served_as_before(self):
        V = self.make(); r = game(1, gid="2026_01_BBB_AAA")      # no ver, no wk1_usual, as written before v4.31.0
        self.assertEqual(V.ver, "2.0"); self.assertFalse(V.wk1_usual)
        self.assertAlmostEqual(V.margin(r, 0.0, 0.0), 10 * (self.q(V, "star") - self.q(V, "other")), places=9)      # week 1 = last game's starter, the v2 rule
        V2 = self.make(hist_open=None); self.assertIsNone(V2.margin_open(game(1, gid="2025_01_BBB_AAA", season=2025)))

    def test_frozen_seasons_and_later_seasons(self):
        V = self.make(ver="2.1", wk1_usual=True)
        old = game(1, gid="2025_01_BBB_AAA", season=2025); new = game(1, gid="2027_01_BBB_AAA", season=2027)
        self.assertEqual(V.margin(old, 0.0, 0.0), 3.25); self.assertEqual(V.margin_open(old), 2.75)
        self.assertIsNone(V.margin(new, 0.0, 0.0)); self.assertIsNone(V.margin_open(new))      # a later season needs a new state file

    def test_update_carries_on(self):
        V = self.make(ver="2.1", wk1_usual=True); r = game(5); V.margin(r, 0.0, 0.0); r.result = 7.0
        V.update(r); self.assertEqual(V.lastqb["AAA"], "star"); self.assertNotIn(r.game_id, V._pre)


if __name__ == "__main__":
    unittest.main(verbosity=1)
