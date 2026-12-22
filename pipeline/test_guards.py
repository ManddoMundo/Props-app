"""v4.33.0 checks for the daily job's guards. Run: python3 test_guards.py   (reads and writes only a temporary folder)"""
import json, os, re, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
import cbb_pl, daily
n = 0


def ok(c, what):
    global n; n += 1
    if not c: print("FAILED:", what); sys.exit(1)


# 1. a prop line of zero or less is never read
T = tempfile.mkdtemp() + "/"; os.makedirs(T + "cprops"); mk = next(iter(cbb_pl.MKT))
open(T + "cprops/CBB_2026-12-12.txt", "w").write(f"# relay pulled 2026-12-12 11:30 ET\n# game: A @ B\n# tip: 2026-12-12 19:00 ET\nfanduel|{mk}|One Man|-0.5|-136|+106\nfanduel|{mk}|Two Man|0|-110|-110\nfanduel|{mk}|Three Man|12.5|-110|-110\n")
q = cbb_pl.read_props(T, "2026-12-12")[2][0]["q"]; ok(len(q) == 1 and list(q.values())[0]["fanduel"][0] == 12.5, "only the 12.5 line is kept")

# 2. NFL snap counts without the stats file are not a result of zero
b = dict(pid="x", game="g1", name="Test Man", mkt="rec_yds", tag="26W15", lg="NFL")
box = dict(rows={}, snaps={("g1", daily.norm("Test Man"))}, games=set(), snap_games={"g1"})
ok(daily.nfl_actual(box, b) is None, "no grade before the stats land"); box["games"] = {"g1"}; ok(daily.nfl_actual(box, b) == 0, "a real zero once they have")

# 3. a failed run gives its slot back, and nothing else
W = tempfile.mkdtemp(); g = lambda *a: subprocess.run(["git", "-C", W, "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
g("init", "-q"); json.dump({"done": {"early": "d1"}}, open(W + "/status.json", "w")); g("add", "-A"); g("commit", "-qm", "x")
json.dump({"done": {"early": "d1", "midday": "d1"}, "files": [1]}, open(W + "/status.json", "w")); subprocess.run([sys.executable, H + "/reopen_slot.py"], cwd=W, check=True, capture_output=True)
s = json.load(open(W + "/status.json")); ok(s["done"] == {"early": "d1"} and s["files"] == [1], "slot reopened, the rest kept")

# 4. the engine check stops on a crash, a wrong number, a missing league and too many unchecked players
fn = re.search(r"^engine_check\(\)\{.*?^\}", open(H + "/site_job.sh").read(), re.S | re.M).group(0)
def gate(js):
    d = tempfile.mkdtemp(); open(d + "/check.js", "w").write(js)
    return subprocess.run(["bash", "-c", "set -eo pipefail\n" + fn.replace("/tmp/check_job.log", d + "/log") + "\nengine_check\necho GO"], cwd=d, capture_output=True, text=True).stdout.strip().endswith("GO")
L = lambda a, b, m=0: f"console.log('NFL checked 9 worst rel diff {a}');console.log('NBA checked 9 worst rel diff {b}');" + (f"console.log('not checked NFL {m} players');" if m else "")
ok(gate(L("1e-4", "2e-4")), "a clean check goes on"); ok(gate(L("1e-4", "2e-4", 1)), "one unchecked player goes on")
ok(not gate(L("1e-4", "3.3e-1", 1)), "a wrong NBA number stops the run"); ok(not gate(L("1e-4", "2e-4", 6)), "six unchecked players stop it")
ok(not gate("console.log('NFL checked 9 worst rel diff 1e-4')"), "a missing league stops it"); ok(not gate("throw 1"), "a crash stops it")

# 5. v4.34.0: "Out" on the injury report scratches a ticket only before the tip; the inactive list always does
import contextlib, datetime, io
from zoneinfo import ZoneInfo
T = tempfile.mkdtemp() + "/"; daily.O = T; daily.NEWS = T + "news.json"; now = datetime.datetime.now(ZoneInfo("America/New_York")); bet = dict(id="i", date="2026-12-21", lg="NBA", game="g1", pid="1", name="Test Man", team="ORL", mkt="pts", side="Over", line=9.5, odds=-110, status="open")
def scratch(mins, firm, inactive):
    t = now + datetime.timedelta(minutes=mins); daily.load = lambda: ({"NBA": {"games": [dict(id="g1", day=t.strftime("%Y-%m-%d"), time=t.strftime("%H:%M"))]}}, {})
    json.dump({"NBA": {"date": bet["date"], "out_firm": ["test man"] if firm else []}}, open(daily.NEWS, "w")); json.dump({"bets": [dict(bet)], "days": []}, open(T + "history.json", "w"))
    daily.load_lineups = lambda *a, **k: {"ORL": {"inactive": ["test man"]}} if inactive else {}
    with contextlib.redirect_stdout(io.StringIO()): daily.cmd_scratch(bet["date"], "NBA")
    return json.load(open(T + "history.json"))["bets"][0]["status"]
ok(scratch(60, True, False) == "void", "Out before the tip scratches"); ok(scratch(-30, True, False) == "open", "Out after the tip does not"); ok(scratch(-30, False, True) == "void", "the inactive list still does")

# 6. v4.34.0: the closing number leaves out the quotes the pricing leaves out
open(T + "l.txt", "w").write("fanduel|player_points|One Man|10.5|-110|-110\nnovig|player_points|One Man|10.5|+150|+140\n")
ok(list(daily._quotes([T + "l.txt"])[("one man", "player_points")]) == ["fanduel"], "a stale exchange quote is dropped")
print("guards:", n, "checks passed")
