#!/usr/bin/env python3
"""v4.18.0 checks on espn_box.py and the grader's use of it. No network: ESPN's answers are built here in the layout
the live feed uses (labels MIN, PTS, FG, 3PT, FT, REB, AST, ...). Run from pipeline/: python3 test_espn_box.py
It changes nothing and is not part of the daily job. Run it after any edit to espn_box.py or daily.nba_box."""
import copy, datetime, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import espn_box as eb

LAB = ["MIN", "PTS", "FG", "3PT", "FT", "REB", "AST", "TO", "STL", "BLK", "OREB", "DREB", "PF", "+/-"]


def line(aid, mn, pts, fg3, reb, ast, dnp=False):
    a = {"active": True, "athlete": {"id": str(aid), "displayName": f"P{aid}"}, "starter": False, "didNotPlay": dnp, "ejected": False}
    a["stats"] = [] if dnp else [str(mn), str(pts), "5-10", f"{fg3}-6", "2-2", str(reb), str(ast), "1", "0", "0", "1", str(max(reb - 1, 0)), "2", "+3"]
    return a


def summary(gid="900", final=True, n=9, base=1000, pts=12):
    """Two teams, n players with minutes each plus one who sat. Every player scores `pts`."""
    teams, comps = [], []
    for t, tid in enumerate(("7", "20")):
        ath = [line(base + t * 100 + i, 30 - i, pts, 2, 5 + i, 3 + i) for i in range(n)] + [line(base + t * 100 + 50, 0, 0, 0, 0, 0, dnp=True)]
        teams.append({"team": {"id": tid, "abbreviation": "AAA" if t == 0 else "BBB"}, "statistics": [{"names": LAB, "labels": LAB, "athletes": ath}]})
        comps.append({"id": tid, "homeAway": "home" if t else "away", "score": str(pts * n), "team": {"id": tid}})
    typ = {"id": "3", "name": "STATUS_FINAL", "state": "post", "completed": True, "detail": "Final"} if final else \
          {"id": "22", "name": "STATUS_END_PERIOD", "state": "in", "completed": False, "detail": "End of 1st Quarter"}
    return {"boxscore": {"players": teams}, "header": {"id": gid, "competitions": [{"status": {"type": typ}, "competitors": comps}]}}


class Parse(unittest.TestCase):
    def test_final_game(self):
        rows, why = eb.parse(summary(), "900")
        self.assertIsNone(why)
        self.assertEqual(len(rows), 18)                      # the two who sat have no row
        self.assertEqual(rows["1000"], dict(min=30.0, pts=12, reb=5, ast=3, fg3=2))
        self.assertEqual(rows["1103"], dict(min=27.0, pts=12, reb=8, ast=6, fg3=2))

    def test_in_progress_is_refused(self):
        # seen live on Dec 3: a summary frozen at "End of 1st Quarter" with real-looking stat lines in it
        rows, why = eb.parse(summary(final=False), "900")
        self.assertIsNone(rows); self.assertIn("not final yet", why); self.assertIn("End of 1st Quarter", why)

    def test_scheduled_with_no_players(self):
        js = summary(final=False); js["boxscore"] = {"teams": []}
        js["header"]["competitions"][0]["status"]["type"] = {"name": "STATUS_SCHEDULED", "state": "pre", "completed": False, "detail": "Wed, December 2nd at 9:00 PM EST"}
        self.assertIsNone(eb.parse(js, "900")[0])
        js["header"]["competitions"][0]["status"]["type"] = {"name": "STATUS_FINAL", "state": "post", "completed": True}
        rows, why = eb.parse(js, "900")                      # final on the header but the table is missing: still refused
        self.assertIsNone(rows); self.assertIn("no player table", why)

    def test_points_must_add_up(self):
        js = summary(); js["boxscore"]["players"][0]["statistics"][0]["athletes"][0]["stats"][1] = "10"
        rows, why = eb.parse(js, "900")
        self.assertIsNone(rows); self.assertIn("do not add up", why)

    def test_too_few_players(self):
        rows, why = eb.parse(summary(n=7), "900")
        self.assertIsNone(rows); self.assertIn("fewer than 16", why)

    def test_wrong_game_and_broken_answers(self):
        self.assertIn("another game", eb.parse(summary(gid="901"), "900")[1])
        for bad in ({}, {"header": {"id": "900"}}, {"header": {"id": "900", "competitions": []}}, []):
            self.assertIsNone(eb.parse(bad, "900")[0])

    def test_columns_found_by_name(self):
        # ESPN has moved columns before: read them by label, never by position
        js = summary(); order = ["MIN", "FG", "3PT", "FT", "OREB", "DREB", "REB", "AST", "STL", "BLK", "TO", "PF", "+/-", "PTS"]
        for t in js["boxscore"]["players"]:
            blk = t["statistics"][0]
            for a in blk["athletes"]:
                if a["stats"]:
                    a["stats"] = [a["stats"][LAB.index(c)] for c in order]
            blk["labels"] = blk["names"] = order
        rows, why = eb.parse(js, "900")
        self.assertIsNone(why); self.assertEqual(rows["1000"], dict(min=30.0, pts=12, reb=5, ast=3, fg3=2))

    def test_missing_column_is_refused(self):
        js = summary()
        for t in js["boxscore"]["players"]:
            t["statistics"][0]["labels"] = t["statistics"][0]["names"] = [("XYZ" if c == "AST" else c) for c in LAB]
        rows, why = eb.parse(js, "900")
        self.assertIsNone(rows); self.assertIn("layout", why)

    def test_bad_number_is_refused(self):
        js = summary(); js["boxscore"]["players"][1]["statistics"][0]["athletes"][2]["stats"][6] = "--"
        self.assertIsNone(eb.parse(js, "900")[0])

    def test_minutes_with_seconds(self):
        self.assertAlmostEqual(eb.minutes("34:30"), 34.5); self.assertEqual(eb.minutes("0"), 0.0); self.assertEqual(eb.minutes("12"), 12.0)


class Flow(unittest.TestCase):
    """The whole step against a made-up season file: game 800 is in the file, game 900 (open ticket) is not."""
    def setUp(self):
        import pandas as pd
        self.d = tempfile.mkdtemp() + "/"
        os.makedirs(self.d + "out/priced"); os.makedirs(self.d + "data")
        self.old = (eb.O, eb.DATA, eb.CACHE, eb.fetch)
        eb.O, eb.DATA, eb.CACHE = self.d + "out/", self.d + "data/", self.d + "out/espn_box.json"
        self.s800 = summary(gid="800", base=2000, pts=10)
        r800, _ = eb.parse(self.s800, "800")
        pd.DataFrame([dict(game_id=800, game_date="2026-12-01", athlete_id=int(a), minutes=r["min"], points=r["pts"], rebounds=r["reb"],
                           assists=r["ast"], three_point_field_goals_made=r["fg3"]) for a, r in r800.items()]).to_parquet(self.d + "data/nba_pb_2027.parquet")
        today = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=5)).date()
        self.yday = (today - datetime.timedelta(days=1)).isoformat()
        bet = dict(id=f"{self.yday}|NBA|1003.0|ast", date=self.yday, lg="NBA", game="900", pid="1003.0", mkt="ast", side="Over", line=4.5, status="open")
        json.dump({"bets": [bet, dict(bet, id="x", game="700", date="2026-01-01")]}, open(self.d + "out/history.json", "w"))
        self.net = {"800": self.s800, "900": summary(gid="900")}; self.calls = []
        def fake(g):
            self.calls.append(g)
            if g not in self.net: raise RuntimeError("HTTP 404")
            return copy.deepcopy(self.net[g])
        eb.fetch = fake

    def tearDown(self):
        eb.O, eb.DATA, eb.CACHE, eb.fetch = self.old

    def cache(self):
        return json.load(open(eb.CACHE))["games"]

    def test_ticket_game_is_saved_and_graded(self):
        eb.main()
        self.assertEqual(self.calls, ["800", "900"])          # the proof game first, then the ticket's game; the old ticket is not asked for
        self.assertEqual(set(self.cache()), {"900"})
        import daily
        rows, games = {}, {"800"}
        self.assertEqual(daily.espn_ahead(rows, games, eb.CACHE), 1)
        self.assertIn("900", games)
        box = dict(ok=True, rows=rows, games=games)
        t = dict(game="900", pid="1003.0", mkt="ast")
        self.assertEqual(daily.nba_actual(box, t), 6)                       # 3 + i for player 1003
        self.assertEqual(daily.nba_actual(box, dict(t, mkt="pra")), 12 + 8 + 6)
        self.assertIsNone(daily.nba_actual(box, dict(t, pid="1050.0")))     # he sat: no row, and the game is in `games`, so the ticket voids
        eb.main()
        self.assertEqual(self.calls, ["800", "900"])          # nothing left to ask for: no second call

    def test_not_final_waits(self):
        self.net["900"] = summary(gid="900", final=False)
        eb.main()
        self.assertEqual(self.cache(), {})
        import daily
        rows, games = {}, {"800"}
        self.assertEqual(daily.espn_ahead(rows, games, eb.CACHE), 0)
        self.assertEqual(rows, {})

    def test_failed_check_uses_nothing(self):
        for a in self.net["800"]["boxscore"]["players"][0]["statistics"][0]["athletes"][:3]:
            a["stats"][5] = "40"                              # three players' rebounds disagree with the file
        eb.main()
        self.assertEqual(self.calls, ["800"])                 # the needed game is never even asked for
        self.assertEqual(self.cache(), {})

    def test_one_correction_is_tolerated(self):
        self.net["800"]["boxscore"]["players"][0]["statistics"][0]["athletes"][0]["stats"][5] = "40"
        eb.main()
        self.assertEqual(set(self.cache()), {"900"})

    def test_unreachable_changes_nothing(self):
        def down(g): raise RuntimeError("URLError: blocked")
        eb.fetch = down
        eb.main()                                             # must not raise
        self.assertEqual(self.cache(), {})

    def test_file_wins_and_is_compared(self):
        import pandas as pd
        eb.main()
        r900, _ = eb.parse(self.net["900"], "900"); r800, _ = eb.parse(self.s800, "800")
        allr = [("800", "2026-12-01", r800), ("900", self.yday, r900)]
        pd.DataFrame([dict(game_id=int(g), game_date=d, athlete_id=int(a), minutes=r["min"], points=r["pts"] + (1 if (g, a) == ("900", "1003") else 0), rebounds=r["reb"],
                           assists=r["ast"], three_point_field_goals_made=r["fg3"]) for g, d, rr in allr for a, r in rr.items()]).to_parquet(self.d + "data/nba_pb_2027.parquet")
        eb.main()
        e = self.cache()["900"]
        self.assertTrue(e["checked"]); self.assertEqual(e["diff"], 1)      # the file now has the game: compared once, the difference is logged
        import daily
        rows, games = {("900", "1003.0"): dict(pts=13)}, {"800", "900"}
        self.assertEqual(daily.espn_ahead(rows, games, eb.CACHE), 0)
        self.assertEqual(rows[("900", "1003.0")], dict(pts=13))            # the season file's number stands


if __name__ == "__main__":
    unittest.main(verbosity=1)
