# Tests for espn_scores.py and its two users (v4.19.0). Run: python3 pipeline/test_espn_scores.py   (calls nothing real)
import os, sys, json, tempfile, datetime, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = tempfile.mkdtemp() + "/"
os.environ["FL_ROOT"] = ROOT
os.makedirs(ROOT + "out/cbb"); os.makedirs(ROOT + "data")
sys.path.insert(0, HERE)
import pandas as pd
import espn_scores as es

n = 0


def ok(c, what):
    global n
    n += 1
    if not c:
        print("FAILED:", what); sys.exit(1)


def ev(gid, h, hs, a, as_, completed=True, state="post", detail="Final", extra=None):
    comps = [dict(homeAway="home", team=dict(id=str(h)), score=str(hs)), dict(homeAway="away", team=dict(id=str(a)), score=str(as_))]
    if extra:
        comps.append(extra)
    return dict(id=str(gid), competitions=[dict(status=dict(type=dict(completed=completed, state=state, detail=detail)), competitors=comps)])


# 1. Reading a scoreboard: only real finals are accepted.
done, wait = es.parse_board(dict(events=[
    ev(1, 10, 81, 20, 77), ev(2, 11, 60, 21, 60), ev(3, 12, 45, 22, 30, completed=False, state="in", detail="2nd Half"),
    ev(4, 13, 0, 23, 0, completed=True, state="post", detail="Postponed"), ev(5, 14, "x", 24, 70),
    ev(6, 15, 70, 25, 66, extra=dict(homeAway="home", team=dict(id="99"), score="1")), dict(id="7", competitions=[]), ev(8, 16, 90, 26, 71, state="in")]))
ok(done == {"1": dict(h=10, a=20, hs=81, **{"as": 77})}, "one true final accepted, with home and away the right way round")
ok(wait["2"].startswith("not a basketball final") and wait["4"].startswith("not a basketball final"), "a tie and a 0-0 are refused")
ok(wait["3"].startswith("not final yet") and wait["8"].startswith("not final yet"), "a game in progress is refused, whatever the completed flag says")
ok("could not be read" in wait["5"] and "could not be read" in wait["7"], "a score that is not a number, or no game block, is refused")
ok(wait["6"] == "not one home team and one away team", "three teams is refused")
ok(es.parse_board(None) == ({}, {}) and es.parse_board({"events": None}) == ({}, {}), "an empty answer is nothing, not an error")

# 2. The season files: NBA has Dec 1 finished, college has Dec 1 finished (six games). Dec 2 is in neither.
pd.DataFrame([dict(game_id=500, game_date="2026-12-01", home_away="home", team_score=110, opponent_team_score=101),
              dict(game_id=500, game_date="2026-12-01", home_away="away", team_score=101, opponent_team_score=110)]).to_parquet(ROOT + "data/nba_pb_2027.parquet")
pd.DataFrame([dict(game_id=900 + i, game_date="2026-12-01", status_type_completed=True, home_score=70 + i, away_score=60 + i) for i in range(6)] +
             [dict(game_id=950, game_date="2026-12-02", status_type_completed=False, home_score=None, away_score=None)]).to_parquet(ROOT + "data/cbb_sched_2027.parquet")
json.dump([dict(lg="NBA", id="501", date="2026-12-02", status="open"), dict(lg="NBA", id="500", date="2026-12-01", status="open"),
           dict(lg="NBA", id="502", date="2026-12-02", status="open"), dict(lg="NFL", id="x", date="2026-12-02", status="open"),
           dict(lg="NBA", id="400", date="2026-11-20", status="open"), dict(lg="NBA", id="503", date="2026-12-02", status="done")], open(ROOT + "out/gpicks.json", "w"))
json.dump(dict(v=1, games={"950": dict(date="2026-12-02", h=1, a=2, status="open"), "951": dict(date="2026-12-02", h=3, a=4, status="open"),
                           "952": dict(date="2026-12-03", h=5, a=6, status="open")}), open(ROOT + "out/cbb/paper.json", "w"))
NOW = datetime.datetime(2026, 12, 3, 4, 0)      # 11:00 PM Eastern on Dec 2
BOARD = {("NBA", "2026-12-01"): [ev(500, 1, 110, 2, 101)],
         ("NBA", "2026-12-02"): [ev(501, 3, 120, 4, 99), ev(502, 5, 50, 6, 48, completed=False, state="in", detail="Halftime")],
         ("CBB", "2026-12-01"): [ev(900 + i, 1, 70 + i, 2, 60 + i) for i in range(6)],
         ("CBB", "2026-12-02"): [ev(950, 1, 66, 2, 71), ev(951, 3, 80, 4, 70)]}
asked = []


def get(lg, day):
    asked.append((lg, day))
    return dict(events=BOARD.get((lg, day), []))


def run(g=get, now=NOW):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        es.main(get=g, now=now)
    return buf.getvalue()


ok(es.wanted(NOW.date() - datetime.timedelta(days=1)) == {"NBA": {"501": "2026-12-02", "500": "2026-12-01", "502": "2026-12-02"},
                                                           "CBB": {"950": "2026-12-02", "951": "2026-12-02"}},
   "open picks of the last five days are wanted; old, graded, other-league and tomorrow's are not")
log = run()
ok("NBA check day 2026-12-01, ESPN and the season file agree on 1 of 1 finals" in log and "CBB check day 2026-12-01, ESPN and the season file agree on 6 of 6" in log, "the feed is proved first")
C = json.load(open(es.CACHE))
ok(set(C["NBA"]) == {"501"} and C["NBA"]["501"]["hs"] == 120 and C["NBA"]["501"]["as"] == 99, "the finished NBA game is on file; the one at halftime and the one the file has are not")
ok(set(C["CBB"]) == {"950", "951"} and C["CBB"]["950"] == dict(h=1, a=2, hs=66, day="2026-12-02", at="2026-12-03 04:00 UTC", **{"as": 71}), "both finished college games are on file")
ok("2 games asked for over 1 days, 1 final and on file, 1 waiting: 1 not final yet" in log, "the log says what waits and why")
ok(("NBA", "2026-12-01") in asked and ("CBB", "2026-12-03") not in asked, "the proof day is read; tomorrow's games are not asked for")

# 3. A second run asks only for what is still missing.
asked.clear(); log = run()
ok(("CBB", "2026-12-02") not in asked and "CBB nothing to ask for (2 finals on file ahead of the season file)" in log, "nothing is asked twice")

# 4. The proof fails: nothing from ESPN is used.
os.remove(es.CACHE)
bad = dict(BOARD); bad[("NBA", "2026-12-01")] = [ev(500, 1, 111, 2, 101)]
bad[("CBB", "2026-12-01")] = [ev(900 + i, 1, 70 + i + (i < 2), 2, 60 + i) for i in range(6)]
log = run(lambda lg, day: dict(events=bad.get((lg, day), [])))
C = json.load(open(es.CACHE))
ok("NBA check day 2026-12-01, ESPN and the season file agree on 0 of 1 finals: ESPN CHECK FAILED" in log and not C["NBA"], "one NBA score off refuses the NBA feed")
ok("agree on 4 of 6 finals: ESPN CHECK FAILED" in log and not C["CBB"], "two college scores off refuses the college feed")
one = dict(BOARD); one[("CBB", "2026-12-01")] = [ev(900 + i, 1, 70 + i + (i < 1), 2, 60 + i) for i in range(6)]
log = run(lambda lg, day: dict(events=one.get((lg, day), [])))
ok("agree on 5 of 6 finals" in log and "CHECK FAILED" not in log.split("CBB check day")[1].split("\n")[0], "one college score off is allowed (a late correction)")
thin = dict(BOARD); thin[("CBB", "2026-12-01")] = thin[("CBB", "2026-12-01")][:3]
os.remove(es.CACHE); log = run(lambda lg, day: dict(events=thin.get((lg, day), [])))
ok("CBB the season file has no finished day to prove the feed against" in log and not json.load(open(es.CACHE))["CBB"], "too few games to compare proves nothing, so nothing is used")


def down(lg, day):
    raise RuntimeError("timeout")


os.remove(es.CACHE); log = run(down)
ok("could not be reached for the check day" in log and not json.load(open(es.CACHE))["NBA"], "ESPN down: nothing used, no error")
run()

# 5. The file catches up: compared once.
pd.DataFrame([dict(game_id=500, game_date="2026-12-01", home_away="home", team_score=110, opponent_team_score=101),
              dict(game_id=501, game_date="2026-12-02", home_away="home", team_score=120, opponent_team_score=99)]).to_parquet(ROOT + "data/nba_pb_2027.parquet")
log = run()
ok("NBA game 501 is now in the season file, the two agree" in log, "agreement is logged when the file catches up")
ok("is now in the season file" not in run(), "and only once")

# 6. Game picks: an ESPN final is added only where the file has none.
import importlib
os.environ["FL_OUT"] = ROOT + "out/"
F = es.finals("NBA")
ok(F["501"]["hs"] == 120 and es.finals("XYZ") == {}, "finals() hands the graders what is on file")

# 7. College grading: ESPN final used only when the team numbers are this game's.
try:
    import cbb
except Exception as e:
    cbb = None; print("  (cbb.py not importable here, college grading check skipped:", type(e).__name__, ")")
if cbb is not None:
    pap = dict(v=1, games={"950": dict(date="2026-12-02", h=1, a=2, neutral=False, p=3.0, first=dict(line=-2.5, book="hardrockbet"), last=dict(line=-2.5, book="hardrockbet"), pick="a", price=-110, status="open"),
                           "951": dict(date="2026-12-02", h=9, a=4, neutral=False, p=1.0, first=dict(line=-1.5, book="x"), last=dict(line=-1.5, book="x"), pick=None, price=None, status="open"),
                           "960": dict(date="2026-12-02", h=7, a=8, neutral=False, p=1.0, first=dict(line=-1.5, book="x"), last=dict(line=-1.5, book="x"), pick=None, price=None, status="open")})
    saved = {}
    cbb.paper_load = lambda: pap
    cbb._wj = lambda p, o: saved.update(o=o)
    X = pd.DataFrame([dict(game_id=950, done=False, hs=float("nan"), as_=float("nan")), dict(game_id=960, done=True, hs=70.0, as_=60.0)])
    buf = io.StringIO()
    os.environ["CBB_NOW"] = "2026-12-03T09:00"      # v4.29.1: the test games are dated Dec 2; without a fixed clock the 5-day void rule failed this check from Dec 8 on
    with contextlib.redirect_stdout(buf):
        _, k = cbb.paper_grade(dict(X=X))
    os.environ.pop("CBB_NOW", None)
    g = pap["games"]
    ok(g["950"]["status"] == "done" and g["950"]["final"] == [71, 66] and g["950"]["m"] == -5.0 and g["950"]["src"] == "espn" and g["950"]["won"] == 1,
       "a college game the file has not finished is graded from ESPN's final (away won by 5, away +2.5 wins)")
    ok(g["951"]["status"] == "open", "an ESPN final whose team numbers are not this game's is not used")
    ok(g["960"]["status"] == "done" and g["960"]["final"] == [60, 70] and "src" not in g["960"], "a game the file has is graded from the file, as before")
    ok(k == 2 and "1 finals taken from ESPN" in buf.getvalue(), "the log says how many came from ESPN")
    # v4.29.1: a neutral-court game whose home and away the schedule swapped after the line was logged is graded for the club it was logged with
    pap = dict(v=1, games={"970": dict(date="2026-12-02", h=11, a=12, neutral=True, p=5.0, first=dict(line=-4.5, book="hardrockbet"), last=dict(line=-4.5, book="hardrockbet"), pick="h", price=-110, status="open"),
                           "971": dict(date="2026-12-02", h=21, a=22, neutral=False, p=5.0, first=dict(line=-4.5, book="hardrockbet"), last=dict(line=-4.5, book="hardrockbet"), pick="h", price=-110, status="open")})
    X = pd.DataFrame([dict(game_id=970, done=True, h=12, a=11, hs=60.0, as_=70.0), dict(game_id=971, done=True, h=21, a=22, hs=60.0, as_=70.0)])
    os.environ["CBB_NOW"] = "2026-12-03T09:00"
    with contextlib.redirect_stdout(io.StringIO()):
        cbb.paper_grade(dict(X=X))
    os.environ.pop("CBB_NOW", None)
    g = pap["games"]
    ok(g["970"]["m"] == 10.0 and g["970"]["final"] == [60, 70] and g["970"]["won"] == 1, "a game the schedule turned round is scored for the home club the line was logged with (won by 10, -4.5 covers)")
    ok(g["971"]["m"] == -10.0 and g["971"]["final"] == [70, 60] and g["971"]["won"] == 0, "a game the schedule did not turn round is scored as before")
print(f"espn_scores: {n} checks passed")
