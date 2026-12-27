#!/usr/bin/env python3
"""v3.52 quick checks on the desk's sums: the player id key, the de-vig, pushes on whole-number lines, the implied
projection, the pick guards and the NBA box score lookup. No data files needed; runs in under a second.
Run from pipeline/: python3 test_fairline.py
It changes nothing and is not part of the daily job. Run it after any edit to daily.py or common.py."""
import math, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common, daily

L = {"model": {"disp": {"pts": [1.8, 0.1], "reb": [1.5, 0.0], "ast": [1.2, 0.0]}}}


class Desk(unittest.TestCase):
    def test_player_id_key(self):
        # the books hold ids as the text of a float; a whole number, a float and either as text must all land there
        for x in (4066261, 4066261.0, "4066261", "4066261.0"):
            self.assertEqual(common.pid_str(x), "4066261.0")
        self.assertEqual(common.pid_str("00-0036900"), "00-0036900")      # NFL ids pass through
        self.assertEqual(common.pid_str(None), "")

    def test_power_devig(self):
        self.assertAlmostEqual(daily.power_fair(-110, -110), 0.5, places=4)
        a, b = 1 / daily.dec(-400), 1 / daily.dec(300)
        pf = daily.power_fair(-400, 300)
        self.assertGreater(pf, a / (a + b))      # the power method gives the favourite more than the plain split
        self.assertTrue(0.76 < pf < 0.80)

    def test_whole_line_push(self):
        ov, un, push = daily.probs(L, "NBA", "pts", 20.0, 20.0)
        self.assertGreater(push, 0.02)
        self.assertAlmostEqual(ov + un + push, 1.0, places=6)
        ov2, un2, push2 = daily.probs(L, "NBA", "pts", 20.0, 20.5)
        self.assertEqual(push2, 0.0)
        self.assertAlmostEqual(ov2 + un2, 1.0, places=6)
        self.assertAlmostEqual(ov2, ov, places=6)      # over 20.5 and over 20 both need 21 or more

    def test_implied_mean_round_trip(self):
        for mu in (5.5, 18.2, 27.4):
            line = math.floor(mu) + 0.5
            ov, un, _ = daily.probs(L, "NBA", "pts", mu, line)
            self.assertAlmostEqual(daily.implied_mean(L, "NBA", "pts", line, ov / (ov + un)), mu, delta=0.05)

    def test_pick_guards(self):
        base = dict(lg="NBA", mkt="pts", odds=-110, n=20, mn=30.0, flags=[], nb=3, edge=0.05, edgec=0.18, adj=0.04)
        self.assertTrue(daily.eligible(base))
        self.assertFalse(daily.eligible(dict(base, lg="NFL", mkt="rec_yds")))      # NFL: paused since v3.54 (and holds at 12 points)
        self.assertFalse(daily.eligible(dict(base, edgec=0.26)))                   # NBA holds at 25
        self.assertFalse(daily.eligible(dict(base, edge=0.13)))                    # the edge ceiling is 12 in both leagues
        self.assertTrue(daily.eligible(dict(base, mkt="fg3")))                     # v4.36.0: threes are a pick market
        self.assertFalse(daily.eligible(dict(base, mkt="pra")))                    # a market on trial
        self.assertFalse(daily.eligible(dict(base, flags=["questionable"])))
        self.assertFalse(daily.eligible(dict(base, nb=1)))                         # no market check
        self.assertFalse(daily.eligible(dict(base, mn=18.0)))

    def test_calibration_cap(self):
        self.assertLessEqual(daily.CFG["cal_w_max"], 0.45)

    def test_side_shift_fit(self):
        # v4.25.0: overs that hit more often than the desk number says give a positive shift, a fair book gives about 0,
        # and refitting on rows that already carry the shift lands on the same answer (it does not chase itself)
        import numpy as np
        def rows(true_add, sh=0.0, n=3000):
            rng = np.random.default_rng(3); out = []      # the same draws every call, so the refit compares like with like
            for _ in range(n):
                muf = float(rng.uniform(2, 7)); line = float(np.floor(muf) + 0.5)
                y = rng.negative_binomial(*(lambda mu: (float(common.nb_k(mu, 1.2, 0.0)), float(common.nb_k(mu, 1.2, 0.0)) / (float(common.nb_k(mu, 1.2, 0.0)) + mu)))(muf + true_add))
                out.append(dict(side="Over", muf=round(muf + sh, 2), mm=muf, win=int(y > line), nb=3, line=line, **({"sh": sh} if sh else {})))
            return out
        up = daily.side_fit(L, "ast", rows(0.3))["sh"]
        self.assertGreater(up, 0.08)
        self.assertLessEqual(up, daily.CFG["side_max"])
        self.assertLess(abs(daily.side_fit(L, "ast", rows(0.0))["sh"]), 0.06)
        self.assertLess(abs(daily.side_fit(L, "ast", rows(0.3, sh=0.12))["sh"] - up), 0.02)
        self.assertEqual(daily.side_fit(L, "ast", rows(0.3, n=20))["sh"], 0.0)      # too few graded lines: no shift
        # the array chance matches probs() on half and whole lines
        for mu, line in ((3.4, 2.5), (3.4, 3.0), (6.1, 5.5)):
            ov, un, _ = daily.probs(L, "NBA", "ast", mu, line)
            self.assertAlmostEqual(float(daily.over_chance(L, "ast", mu, line)), ov / (ov + un), places=6)

    def test_stakes_v426(self):
        # v4.26.0: no edge play above one unit and no extra for the day's best bet; leans and the confident lane as before
        for rating, u in (("AAA", 1.0), ("AA", 1.0), ("A", 0.75), ("BBB", 0.5)):
            self.assertEqual(daily.stake_units(dict(rating=rating, lane="edge")), u)
            self.assertEqual(daily.stake_units(dict(rating=rating, lane="edge", best=True)), u)
        self.assertEqual(daily.stake_units(dict(rating="AAA", lean=True)), 0.25)
        self.assertEqual(daily.stake_units(dict(lane="confident", edge=0.03, p=0.82, rating="AAA")), 2.0)
        self.assertEqual(daily.stake_units(dict(lane="confident", edge=0.016, p=0.75, rating="AAA")), 1.0)
        self.assertEqual(daily.CFG["max_units"], 2.0)      # the page still says no bet over 2 units: true for the confident lane

    def test_side_shift_is_off(self):
        # v4.26.0: the assists shift failed its recheck (project file 59). Off means no market is listed.
        self.assertEqual(daily.CFG["side_shift"], {})

    def test_proof_sums(self):
        # the t statistic by hand: values 1, 2, 3, 4 have mean 2.5, sd 1.2910, t = 2.5 / (1.2910 / 2) = 3.873
        m, s, t = daily.t_stat([1, 2, 3, 4])
        self.assertAlmostEqual(m, 2.5); self.assertAlmostEqual(s, 1.29099, places=4); self.assertAlmostEqual(t, 3.87298, places=4)
        self.assertIsNone(daily.t_stat([0.01])[2]); self.assertIsNone(daily.t_stat([2, 2, 2])[2])
        # the guide's table (z 2.33, spread 0.45): 3 cents about 1,200 trades, 5 cents about 440, 10 cents about 110
        self.assertEqual(daily.bets_needed(2.33, 0.45, 0.03), 1222)
        self.assertEqual(daily.bets_needed(2.33, 0.45, 0.05), 440)
        self.assertEqual(daily.bets_needed(2.33, 0.45, 0.10), 110)
        self.assertIsNone(daily.bets_needed(3.0, 0.09, -0.01))
        # the drawdown run: days that never lose have no drop; one losing day in ten gives one; the same seed gives the same answer
        self.assertEqual(daily.drawdown_run([5.0] * 10)["dd_95"], 0.0)
        r = daily.drawdown_run([10.0] * 9 + [-50.0]); self.assertGreaterEqual(r["dd_95"], 50.0); self.assertGreater(r["med"], 0)
        self.assertEqual(r, daily.drawdown_run([10.0] * 9 + [-50.0]))
        self.assertIsNone(daily.drawdown_run([1.0, -1.0]))

    def test_nba_box_lookup(self):
        box = dict(ok=True, games={"401"}, rows={("401", "77.0"): dict(pts=20, reb=5, ast=7, fg3=2, pra=32, pr=25, pa=27, ra=12)})
        t = dict(game="401", pid="77.0", mkt="pra", tag="11-20")
        self.assertEqual(daily.nba_actual(box, t), 32)
        self.assertEqual(daily.nba_actual(box, dict(t, pid=77)), 32)               # id type does not matter
        self.assertIsNone(daily.nba_actual(box, dict(t, pid="78.0")))              # no minutes: no result, the ticket voids

    def test_lineup_reader(self):
        # v3.54: the nba.com file lists five starters with a position, then the whole dressed roster again with the
        # position blank, then the inactives. Only the rows with a position are starters.
        import tempfile
        d = tempfile.mkdtemp() + "/"
        five = [("A One", "PG"), ("B Two", "SG"), ("C Three", "SF"), ("D Four", "PF"), ("E Five", "C")]
        rows = ["Source: nba.com daily lineups", "| team | player | pos | lineup | roster |", "|---|---|---|---|---|"]
        for team, st in (("PHI", "Expected"), ("BOS", "Confirmed")):
            rows += [f"| {team} | {n} | {p} | {st} | Active |" for n, p in five]
            rows += [f"| {team} | {n} |  | Confirmed | Active |" for n, _ in five]
            rows += [f"| {team} | Bench {i} |  | Confirmed | Active |" for i in range(8)]
            rows += [f"| {team} | Hurt Guy |  | Confirmed | Inactive |"]
        open(d + "NBA_2026-11-25.txt", "w").write("\n".join(rows))
        lu = common.load_lineups("NBA", "2026-11-25", d)
        self.assertEqual(set(lu), {"PHI", "BOS"})
        self.assertEqual(lu["PHI"]["start"], {common.norm(n) for n, _ in five})
        self.assertEqual(lu["PHI"]["inactive"], {"hurt guy"})
        self.assertFalse(lu["PHI"]["confirmed"])      # starters still "Expected"
        self.assertTrue(lu["BOS"]["confirmed"])
        self.assertEqual(common.load_lineups("NBA", "2026-11-26", d), {})      # no file for the day: nothing is set

    def test_nfl_model_paused(self):
        # v3.54: the desk prices the NFL off the other books alone; the fitted weight is still learned and filed
        import json, tempfile
        d = tempfile.mkdtemp() + "/"
        A = {}
        for i in range(60):
            for lg, mkt in (("NFL", "rec_yds"), ("NBA", "ast")):
                for side in ("Over", "Under"):
                    A[f"2026-11-2{i % 3}|{lg}|p{i}|{mkt}|{side}"] = dict(side=side, lg=lg, mkt=mkt, date=f"2026-11-2{i % 3}", mu=30.0 + i % 7, mm=28.0 + i % 5,
                                                                    line=27.5, odds=-110, win=i % 2, result=20 + (i * 7) % 25, ver="1.7", nb=3)
        json.dump(A, open(d + "audit.json", "w"))
        old = daily.O; daily.O = d; daily._CAL.clear()
        try:
            cal = dict(daily.calib({"NFL": {"model": {"disp": {"rec_yds": [-4.2, 1.2]}}}, "NBA": {"model": {"disp": {"ast": [1.5, 0.9]}}}}))
        finally:
            daily.O = old; daily._CAL.clear()
        self.assertEqual(cal["NFL|rec_yds"]["w"], 0.0)
        self.assertTrue(cal["NFL|rec_yds"]["paused"])
        self.assertIn("w_fit", cal["NFL|rec_yds"])
        self.assertNotIn("paused", cal["NBA|ast"])
        self.assertTrue(all(v["w"] == 0.0 for k, v in cal.items() if k.startswith("NFL")))
        ok = dict(lg="NFL", mkt="rec_yds", odds=-110, n=20, mn=None, flags=[], nb=3, edge=0.05, edgec=0.05, adj=0.04)
        self.assertFalse(daily.eligible(ok))                         # a paused league is never bet
        self.assertEqual(daily.pass_reason(ok)[0], "PAUSED")

    def test_paused_league_gets_no_leans(self):
        # v3.55: v3.54 paused the NFL in the pick guard but the lean filler has its own guard and still logged NFL leans.
        # The same priced side must be logged when the league is live (so this test cannot pass by accident) and not when paused.
        import io, json, tempfile, contextlib
        from unittest import mock
        side = dict(id="2026-11-26|NFL|00-1|rec_yds", pid="00-1", game="g1", lg="NFL", date="2026-11-26", tag="11-26", name="Test Player", team="AAA", opp="BBB",
                    mkt="rec_yds", side="Under", line=9.5, odds=-110, book="hardrockbet", p=0.545, edge=0.021, ev=0.04, adj=0.03, edgec=0.03, nb=3, n=20, mn=None,
                    flags=[], mu=8.0, be=0.524, conf=0.8, units=0.25, usd=6.25)
        def fill(paused):
            d = tempfile.mkdtemp() + "/"; os.makedirs(d + "priced"); json.dump([side], open(d + "priced/NFL_2026-11-26.json", "w"))
            old = daily.O; daily.O = d
            try:
                with mock.patch.dict(daily.CFG, {"model_pause": ("NFL",) if paused else ()}), mock.patch.object(daily, "cmd_explain", lambda *a: None), \
                     mock.patch.object(daily, "put_stake", lambda h, b: True), contextlib.redirect_stdout(io.StringIO()):
                    daily.cmd_fill("2026-11-26")
                return json.load(open(d + "history.json"))["bets"] if os.path.exists(d + "history.json") else []
            finally:
                daily.O = old
        self.assertEqual(len(fill(paused=False)), 1)
        self.assertEqual(fill(paused=True), [])


    def test_nfl_tag_v431(self):
        # v4.31.0: the season half of the tag comes from the slate file. Every 2026 pick keeps the tag it had ("26W15").
        self.assertEqual(daily.nfl_tag({"label": "Week 15", "data_through": "2026 Week 14"}, "2026-12-20"), "26W15")
        self.assertEqual(daily.nfl_tag({"label": "Week 19", "data_through": "2026 Week 18"}, "2027-01-16"), "26W19")      # January is still the 2026 season
        self.assertEqual(daily.nfl_tag({"label": "Week 2", "data_through": "2027 Week 1"}, "2027-09-19"), "27W2")
        self.assertEqual(daily.nfl_tag({"label": "Week 3", "season": 2027, "data_through": ""}, "2027-09-26"), "27W3")
        self.assertEqual(daily.nfl_tag({"label": "Week 20"}, "2027-01-24"), "26W20")       # no year in the file: January to June belong to the season before
        self.assertEqual(daily.nfl_tag({"label": "Week 1"}, "2027-09-12"), "27W1")

    def test_moved_quarterback_one_club(self):
        # v4.35.1: Daniel Jones, cut by IND and starting for ATL, was active on both and the engine check stopped the day
        import contextlib, io, nfl
        rows = [dict(player_id="J", team="IND"), dict(player_id="R", team="IND"), dict(player_id="J", team="ATL"), dict(player_id="B", team="ATL")]
        self.assertEqual([(r["player_id"], r["team"]) for r in nfl.one_club(rows, {"J": "ATL"})], [("R", "IND"), ("J", "ATL"), ("B", "ATL")])
        self.assertEqual(nfl.one_club(rows[1:], {}), rows[1:])      # nobody moved: nothing changes
        with contextlib.redirect_stdout(io.StringIO()) as o:
            self.assertEqual(len(nfl.one_club(rows, {})), 3)      # v4.35.2: a move nothing caught still leaves him on one club
        self.assertIn("ONE CLUB GUARD", o.getvalue())

    def test_moved_clubs(self):
        # v4.35.2: cut, traded or signed elsewhere, any position
        f = common.moved_clubs; S = ["CIN@IND", "TB@ATL", "BUF@DEN"]
        one = lambda games, ros=None, wk=11: f({"J": ("joe x", "IND", wk)}, S, {"joe x": games} if games else {}, {"J": ros} if ros else {})
        self.assertEqual(one([]), {})                                              # nothing known: stays
        self.assertEqual(one(["CIN@IND"], ("ATL", "ACT", 15)), {})                 # books have him in his club's game: stays, whatever the file says
        self.assertEqual(one(["TB@ATL"]), {"J": ""})                               # quoted elsewhere: off the old club
        self.assertEqual(one(["TB@ATL"], ("ATL", "ACT", 15)), {"J": "ATL"})        # and the file says where
        self.assertEqual(one(["TB@ATL"], ("IND", "ACT", 15)), {"J": ""})           # the file lags the books
        self.assertEqual(one([], ("ATL", "DEV", 13)), {"J": "ATL"})                # signed, no quote yet
        self.assertEqual(one([], ("IND", "CUT", 12)), {"J": ""})                   # cut, no new club
        self.assertEqual(one([], ("IND", "RES", 12)), {})                          # injured reserve is not a move
        self.assertEqual(one([], ("ATL", "ACT", 9)), {})                           # a file older than his last game says nothing
        self.assertEqual(one(["XX@YY"]), {})                                       # a game that is not on the slate says nothing
        two = {"A": ("josh allen", "BUF", 15), "B": ("josh allen", "IND", 15)}      # same name: the quote is the other man's
        self.assertEqual(f(two, S, {"josh allen": ["BUF@DEN"]}), {})

    def test_form_memory(self):
        # v4.36.0: a first game for a new club cuts the points, threes and minutes history; rebounds and assists rates do not notice
        import nba
        P = {"G": dict(pts=.5, reb=.1, ast=.1, fg3=.05)}; SP = {"G": dict(v2=.25, v3=.15, vf=.1, p2=.5, p3=.35, pf=.8)}
        row = dict(pid="1", starter=True, min=30.0, pts=30, reb=5, ast=6, fg3=3, a2=15.0, m2=9.0, a3=8.0, m3=3.0, fa=4.0, fm=3.0)
        def feat(clubs):
            S = nba.State(P, dict(pts=110., reb=44., ast=26., fg3=12.), SP)
            for i, t in enumerate(clubs): S.update(2027, t, "OPP", [dict(row, gd=f"2026-11-{i + 1:02d}", min=30.0 if i < 10 else 15.0)])
            return S.player_feat("1", "G")
        stay, move = feat(["AAA"] * 11), feat(["AAA"] * 10 + ["BBB"])
        self.assertLess(move["m"], stay["m"])                       # the 15 minutes at the new club count for more
        self.assertNotAlmostEqual(move["r_pts"], stay["r_pts"], places=3)
        self.assertEqual((move["r_reb"], move["r_ast"]), (stay["r_reb"], stay["r_ast"]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
