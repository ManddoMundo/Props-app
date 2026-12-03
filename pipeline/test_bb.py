# Tests for bb_pull.py (v4.16.0). Run: python3 pipeline/test_bb.py
# A stand-in server plays BestBook on this machine, in the shape its reference page documents. Nothing here calls the real service.
import os, sys, json, gzip, time, tempfile, threading, datetime, subprocess, importlib, io, contextlib
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
KEY = "bb_testkey_0123456789"
UTC = datetime.timezone.utc


def iso(hours):
    return (datetime.datetime.now(UTC) + datetime.timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def px(book, side, american, since=1796000000000, **kw):
    d = dict(line="x", book=book, side=side, american=american, decimal=1.9, prob=0.52, fee=None, size=None, book_ts=since, since=since)
    d.update(kw)
    return d


class World:
    """What the stand-in server answers. Tests change it between pulls."""
    def __init__(self):
        self.calls, self.refuse_filter, self.busy, self.down, self.refuse_code = [], False, 0, set(), 400
        self.events = {
            "nba": [dict(id="nba:G1", league="nba", date="2026-12-03", start=iso(5), away=dict(id="BOS", name="Celtics"), home=dict(id="MIA", name="Heat")),
                    dict(id="nba:OLD", league="nba", date="2026-12-03", start=iso(-1), away=dict(id="LAL", name="Lakers"), home=dict(id="DEN", name="Nuggets")),
                    dict(id="nba:FAR", league="nba", date="2026-12-09", start=iso(150), away=dict(id="NY", name="Knicks"), home=dict(id="CHI", name="Bulls"))],
            "nfl": [dict(id="nfl:2026-12-06-ATL-MIN", league="nfl", date="2026-12-06", start=iso(80), away=dict(id="ATL", name="Falcons"), home=dict(id="MIN", name="Vikings"))],
            "cbb": [],
        }
        self.lines = {
            "nba:G1": [
                dict(id="a", event="nba:G1", type="player_points", period="full", team=None, player=dict(id="p1", name="Jayson Tatum", team="BOS"), line=27.5,
                     outcomes=[], prices=[px("hr", "yes", -115), px("hr", "no", -105), px("dk", "yes", -110), px("dk", "no", -110), px("zzz", "yes", 100)]),
                dict(id="b", event="nba:G1", type="player_points", period="full", team=None, player=dict(id="p1", name="Jayson Tatum", team="BOS"), line=29.5,
                     outcomes=[], prices=[px("hr", "yes", 130)]),
                dict(id="c", event="nba:G1", type="player_points", period="1q", team=None, player=dict(id="p1", name="Jayson Tatum", team="BOS"), line=7.5,
                     outcomes=[], prices=[px("hr", "yes", -110), px("hr", "no", -110)]),
                dict(id="d", event="nba:G1", type="spread", period="full", team="BOS", player=None, line=-4.5, outcomes=[], prices=[px("pin", "yes", -108), px("pin", "no", -102)]),
                dict(id="e", event="nba:G1", type="total", period="full", team=None, player=None, line=224.0, outcomes=[], prices=[px("kalshi", "yes", -104, size=900, fee=0.01)]),
                dict(id="f", event="nba:G1", type="moneyline", period="full", team=None, player=None, line=None, outcomes=[], prices=[px("hr", "yes", -180), px("hr", "no", 150)]),
                dict(id="g", event="nba:G1", type="player_steals", period="full", team=None, player=dict(id="p1", name="Jayson Tatum", team="BOS"), line=1.5,
                     outcomes=[], prices=[px("hr", "yes", -110)]),
            ],
            "nfl:2026-12-06-ATL-MIN": [
                dict(id="h", event="x", type="player_rec_yds", period="full", team=None, player=dict(id="p2", name="Justin Jefferson", team="MIN"), line=84.5,
                     outcomes=[], prices=[px("fd", "yes", -114), px("fd", "no", -114)]),
                dict(id="i", event="x", type="player_tds", period="full", team=None, player=dict(id="p2", name="Justin Jefferson", team="MIN"), line=0.5,
                     outcomes=[], prices=[px("mgm", "yes", 105)]),
            ] + [dict(id="n%d" % i, event="x", type="player_tds", period="full", team=None, player=dict(id="q%d" % i, name=nm, team="ATL"), line=0.5,
                      outcomes=[], prices=[px("fd", "yes", 300 + i)])
                 for i, nm in enumerate(["Kyle Pitts Sr.", "Benjamin Yurosek", "Kenneth Gainwell", "Marcus Morris", "ATL Defense", "Zed Newman",
                                         "Albert Brown", "D.J. Moore", "Kevin Concepcion", "Reginald Virgil"])],
        }


W = World()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, obj, headers=None):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        path, _, q = self.path.partition("?")
        W.calls.append(self.path)
        if self.headers.get("X-API-Key") != KEY:
            return self.send(401, {"error": "unrecognised key"})
        if W.busy:
            W.busy -= 1
            return self.send(429, {"error": "slow down"}, {"Retry-After": "0"})
        if path == "/v1/leagues":
            return self.send(200, {"leagues": [{"id": "nfl", "name": "NFL", "games": 1}, {"id": "nba", "name": "NBA", "games": 3},
                                               {"id": "cbb", "name": "College basketball", "games": 0}, {"id": "nhl", "name": "NHL", "games": 4}]})
        if path == "/v1/events":
            lg = q.split("league=")[1].split("&")[0]
            return self.send(200, {"events": W.events.get(lg, [])})
        if path.startswith("/v1/events/") and path.endswith("/lines"):
            gid = path[len("/v1/events/"):-len("/lines")].replace("%3A", ":")
            if gid in W.down:
                return self.send(503, {"error": "starting"})
            if q and W.refuse_filter:
                return self.send(W.refuse_code, {"error": "unknown book"})
            if gid not in W.lines:
                return self.send(404, {"error": "no such game"})
            return self.send(200, {"seq": 5, "live": True, "event": {"id": gid}, "lines": W.lines[gid]})
        self.send(404, {"error": "no such path"})


def run():
    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    tmp = tempfile.mkdtemp()
    # The relay's own files, as the main checkout holds them: the spellings the trail must line up with.
    relay = tempfile.mkdtemp()
    os.makedirs(os.path.join(relay, "lines"))
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=-5))).strftime("%Y-%m-%d")
    old = (datetime.datetime.now(UTC) - datetime.timedelta(days=40)).strftime("%Y-%m-%d")

    def relay_file(name, text):
        p = os.path.join(relay, "lines", name)
        with open(p, "w") as f:
            f.write(text)
        subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-salt", "-pass", "pass:test-pass",
                        "-in", p, "-out", p + ".enc"], check=True)
        os.remove(p)

    row = lambda n, b="fanduel": f"{b}|player_anytime_td|{n}||300|"
    relay_file(f"NFL_{today}.txt", "\n".join(["# relay pulled", "bookmaker_key|market_key|player|line|over_price|under_price", "# game: ATL @ MIN",
        row("Justin Jefferson"), row("Kyle Pitts"), row("Kyle Pitts", "draftkings"), row("Kyle Pitts Sr", "betmgm"), row("Ben Yurosek"),
        row("Markieff Morris"), row("Atlanta Falcons Defense"), row("Atlanta Falcons D/ST", "betmgm"), row("Alb Brown"), row("Albe Brown"),
        row("DJ Moore"), row("KC Concepcion"), row("Reggie Virgil"), row("San Francisco 49ers Defense"),
        "# game: LAC @ TB", row("Kenny Gainwell")]) + "\n")
    relay_file(f"NFL_{old}.txt", "# game: ATL @ MIN\n" + row("Zed Newman") + "\n")      # too old to count
    os.environ.update(BESTBOOK_KEY=KEY, RELAY_PASS="test-pass", BB_API=f"http://127.0.0.1:{srv.server_port}", BB_OUT=tmp, BB_PUSH="0", BB_RELAY=relay,
                      BB_MINUTES="0", BB_LEAGUES="NBA,NFL,CBB")
    bb = importlib.import_module("bb_pull")
    real_sleep = time.sleep
    bb.time.sleep = lambda s: real_sleep(min(s, 0.01))     # no real waiting in tests
    n = 0

    def ok(cond, what):
        nonlocal n
        n += 1
        if not cond:
            print("FAILED:", what)
            sys.exit(1)

    def files(lg):
        d = bb.trail_dir()
        return sorted(f for f in os.listdir(d) if f.startswith(lg + "_")) if os.path.isdir(d) else []

    def pull():
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            st_day = {}
            ids = bb.league_ids()
            for lg in bb.LEAGUES:
                if lg in ids:
                    bb.pull_league(lg, ids[lg], states.setdefault(lg, {}), st_day)
            bb.write_status(st_day, bb.now_et())
        return st_day, out.getvalue()

    states = {}
    ok(bb.league_ids() == {"NBA": "nba", "NFL": "nfl", "CBB": "cbb"}, "league ids read from the leagues list")

    # 1. First pull of the day is full.
    st, log = pull()
    f = files("NBA")
    ok(len(f) == 1, "one NBA file after the first pull")
    text = bb.decrypt(os.path.join(bb.trail_dir(), f[0]))
    ok(text.startswith("# bestbook trail NBA pulled ") and ", full\n" in text, "first file says full")
    rows = [r for r in text.split("\n") if r and not r.startswith("#")][1:]
    ok("hardrockbet|player_points|Jayson Tatum|27.5|-115|-105|1796000000" in rows, "main line row, both sides, book renamed")
    ok("hardrockbet|player_points|Jayson Tatum|29.5|130||1796000000" in rows, "one-sided alternate line kept")
    ok("pinnacle|spreads|BOS|-4.5|-108|-102|1796000000" in rows, "spread carries the team laying points")
    ok("kalshi|totals|-|224|-104||1796000000" in rows, "total, whole-number line written without .0")
    ok("hardrockbet|h2h|-||-180|150|1796000000" in rows, "moneyline has an empty line")
    ok(not any("|7.5|" in r for r in rows), "first-quarter line left out")
    ok(not any(r.startswith("zzz") for r in rows) and not any("steals" in r for r in rows), "unknown book and untracked market left out")
    ok("nba:OLD" not in text and "nba:FAR" not in text, "started game and far-off game left out")
    ok("# game: BOS @ MIA | nba:G1 | " in text, "game header")
    nf = bb.decrypt(os.path.join(bb.trail_dir(), files("NFL")[0]))
    ok("fanduel|player_reception_yds|Justin Jefferson|84.5|-114|-114|" in nf and "betmgm|player_anytime_td|Justin Jefferson|0.5|105||" in nf,
       "NFL market names mapped to the relay's")
    ok(files("CBB") == [], "no file for a league with no games")

    # 1b. Names are written the way the relay spells them, and only when it is safe to say it is the same man.
    td = {r.split("|")[2] for r in nf.split("\n") if "|player_anytime_td|" in r}
    ok("Kyle Pitts" in td and "Kyle Pitts Sr." not in td, "a suffix is dropped to the relay's most common spelling")
    ok("DJ Moore" in td and "D.J. Moore" not in td, "dots do not matter")
    ok("Ben Yurosek" in td and "Benjamin Yurosek" not in td, "long first name matched to the relay's short one (same game)")
    ok("Reggie Virgil" in td and "Reginald Virgil" not in td, "nickname pair matched")
    ok("KC Concepcion" in td and "Kevin Concepcion" not in td, "one-off alias")
    ok("Atlanta Falcons Defense" in td and "ATL Defense" not in td, "team defense written the relay's way")
    ok("Kenneth Gainwell" in td and "Kenny Gainwell" not in td, "no match when the relay lists that name with other teams")
    ok("Marcus Morris" in td and "Markieff Morris" not in td, "different first names are never merged")
    ok("Albert Brown" in td, "two possible matches: left alone")
    ok("Zed Newman" in td, "a player the relay has not listed lately keeps BestBook's spelling")
    ok("# name: Benjamin Yurosek => Ben Yurosek" in nf and "# name: ATL Defense => Atlanta Falcons Defense" in nf, "each rewrite is recorded under the game")
    ok("# name: Justin Jefferson" not in nf, "no record when nothing changed")
    ok(bb.resolve("NFL", "SF Defense", ("SF", "NYG")) == "San Francisco 49ers Defense", "a team name with digits in it still matches")
    ok(bb.resolve("NFL", "Jefferson, Justin", ("ATL", "MIN")) == "Justin Jefferson", "a Last, First name is turned round and matched")
    ok(bb.resolve("NFL", "Nobody, Zeke", ("ATL", "MIN")) == "Zeke Nobody", "and turned round even when the relay has never listed him")
    ok(bb.resolve("NFL", "Kyle Pitts, Sr.", ("ATL", "MIN")) == "Kyle Pitts", "a comma before a suffix is not a Last, First name")
    for z in ("Jefferson, Justin", "Nobody, Zeke", "Kyle Pitts, Sr."): bb.RENAMED["NFL"].pop(z, None)
    bb.NEW["NFL"].discard("Zeke Nobody")
    bb.NEW["NFL"].discard("SF Defense"); bb.RENAMED["NFL"].pop("SF Defense", None)
    nmst = st["NFL"]["last"]["names"]
    ok(nmst["rewritten"] == 6 and nmst["new_list"] == ["Albert Brown", "Kenneth Gainwell", "Marcus Morris", "Zed Newman"], "status counts the rewrites and lists the new names")
    try:
        import common
        for x in ["Kyle Pitts Sr.", "D.J. Moore", "Tre' Harris", "Ja'Marr Chase", "Amon-Ra St. Brown", "Nikola Jokić", "Marvin Harrison Jr", "Efton Chism III"]:
            ok(bb.nkey(x) == common.norm(x), "name key matches the desk's for " + x)
    except ImportError:
        pass
    ok(st["NBA"]["last"]["on_board"] == 6 and st["NBA"]["last"]["kind"] == "full", "status counts")

    # 2. Nothing moved: no new file.
    real_sleep(1.1)
    st, log = pull()
    ok(len(files("NBA")) == 1 and st["NBA"]["last"]["changed"] == 0, "no file when nothing moved")

    # 3. One price moves, one line comes down, one line is new: a delta with exactly those.
    W.lines["nba:G1"][0]["prices"][0] = px("hr", "yes", -125, since=1796000600000)
    del W.lines["nba:G1"][1]
    W.lines["nba:G1"].append(dict(id="n", event="nba:G1", type="player_assists", period="full", team=None, player=dict(id="p1", name="Jayson Tatum", team="BOS"),
                                  line=5.5, outcomes=[], prices=[px("dk", "yes", -120), px("dk", "no", -100)]))
    real_sleep(1.1)
    st, log = pull()
    f = files("NBA")
    ok(len(f) == 2, "a second file after a move")
    text = bb.decrypt(os.path.join(bb.trail_dir(), f[1]))
    rows = [r for r in text.split("\n") if r and not r.startswith("#")][1:]
    ok(", delta\n" in text, "second file says delta")
    ok(sorted(rows) == sorted(["hardrockbet|player_points|Jayson Tatum|27.5|-125|-105|1796000600",
                               "hardrockbet|player_points|Jayson Tatum|29.5|||0",
                               "draftkings|player_assists|Jayson Tatum|5.5|-120|-100|1796000000"]), "delta holds the move, the removal and the new line only")

    # 4. Replaying the files gives the same board the run holds in memory. A new run picks up from the files.
    day = bb.now_et().strftime("%Y-%m-%d")
    ok(bb.replay("NBA", day)["nba:G1"] == states["NBA"]["games"]["nba:G1"], "replay matches the live board")
    states.clear()
    real_sleep(1.1)
    st, log = pull()
    ok(len(files("NBA")) == 2 and st["NBA"]["last"]["kind"] == "delta", "a fresh run reads the day's files and saves nothing new")
    first = f[0][len("NBA_" + day) + 1:][:6]
    ok(bb.replay("NBA", day, upto=first)["nba:G1"]["hardrockbet|player_points|Jayson Tatum|27.5"][0] == "-115", "replay can stop at an earlier pull")

    # 5. The API refuses the book filter: the pull falls back to asking for everything and filters here.
    W.refuse_filter = True
    W.lines["nba:G1"][0]["prices"][0] = px("hr", "yes", -130, since=1796001200000)
    real_sleep(1.1)
    st, log = pull()
    ok(len(files("NBA")) == 3 and st["NBA"]["last"]["changed"] == 1, "fallback without the filter still saves the move")
    W.refuse_code = 422
    W.lines["nba:G1"][0]["prices"][0] = px("hr", "yes", -131, since=1796001300000)
    real_sleep(1.1)
    st, log = pull()
    ok(st["NBA"]["last"]["changed"] == 1, "a 422 on the filter falls back the same way")
    W.refuse_filter, W.refuse_code = False, 400

    # 6. A game's call fails: nothing is read as taken down, the error is noted, the other league still saves.
    W.down.add("nba:G1")
    W.lines["nfl:2026-12-06-ATL-MIN"][0]["prices"][0] = px("fd", "yes", -118)
    del bb.errors[:]
    real_sleep(1.1)
    st, log = pull()
    ok(len(files("NBA")) == 4 and len(files("NFL")) == 2, "failed game saves nothing; other league saved its move")
    ok(any("NBA BOS @ MIA: HTTP 503" in e for e in bb.errors), "the failure is in the error list")
    ok(len(states["NBA"]["games"]["nba:G1"]) == 6, "the last good board is kept for the failed game")
    W.down.clear()

    # 7. Too many requests: waits and tries again.
    W.busy = 2
    del bb.errors[:]
    real_sleep(1.1)
    st, log = pull()
    ok(not bb.errors, "a 429 is retried, not reported")

    # 8. The key and the passphrase are in no file and no output.
    blob = log
    for root, _, fs in os.walk(tmp):
        for x in fs:
            with open(os.path.join(root, x), "rb") as fh:
                blob += fh.read().decode("latin1")
    ok(KEY not in blob and "test-pass" not in blob, "key and passphrase never written")
    s = json.load(open(os.path.join(tmp, "bb_status.json")))
    ok(set(s) == {"updated_utc", "et", "run_started_et", "requests", "every_minutes", "run_minutes", "leagues", "errors", "notes", "save_failures"}, "status file fields")
    ok("-115" not in json.dumps(s) and "27.5" not in json.dumps(s), "status holds counts and names only, no lines or prices")

    # 8b. Only encrypted files are ever in the folder that gets saved, even when the encrypt step fails.
    ok(all(x.endswith(".enc") for x in os.listdir(bb.trail_dir())), "nothing readable in the trail folder")
    real_run = bb.subprocess.run
    def boom(cmd, **kw):
        if cmd[:2] == ["openssl", "enc"] and "-d" not in cmd:
            raise subprocess.CalledProcessError(1, cmd)
        return real_run(cmd, **kw)
    bb.subprocess.run = boom
    before_boom = sorted(os.listdir(bb.trail_dir()))
    W.lines["nba:G1"][0]["prices"][0] = px("hr", "yes", -135, since=1796002400000)
    try:
        pull()
    except Exception:
        pass
    bb.subprocess.run = real_run
    ok(all(x.endswith(".enc") for x in os.listdir(bb.trail_dir())), "a failed encrypt leaves nothing readable behind")

    # 8c. Price handling (v4.16.3): an empty or impossible price never wipes a good one; of several, the best for the bettor is kept.
    j = {"lines": [dict(type="player_points", period="full", team=None, player=dict(name="Jayson Tatum"), line=27.5, prices=[
        px("hr", "yes", -115), px("hr", "yes", None), px("hr", "no", float("inf")), px("hr", "no", -105), px("hr", "no", 50),
        px("kalshi", "yes", -120), px("kalshi", "yes", -108), px("kalshi", "yes", -112), px("dk", "yes", "x"), px("dk", "no", True)])]}
    b, _ = bb.board("NBA", j)
    ok(b["hardrockbet|player_points|Jayson Tatum|27.5"][:2] == ("-115", "-105"), "missing, infinite and impossible prices are skipped")
    ok(b["kalshi|player_points|Jayson Tatum|27.5"][0] == "-108", "the best of several listed prices is kept")
    ok(not any(k.startswith("draftkings") for k in b), "a book with no usable price writes no row")
    # 8d. Team codes are written the relay's way in spreads and game headers.
    b, _ = bb.board("NFL", {"lines": [dict(type="spread", period="full", team="LAR", player=None, line=-3.5, prices=[px("hr", "yes", -110)])]})
    ok("hardrockbet|spreads|LA|-3.5" in b, "spread team code LAR is written LA")
    ok(bb.game_teams("NBA", dict(away=dict(id="GSW"), home=dict(id="NYK"))) == ("GS", "NY") and bb.fix_team("CBB", "Duke") == "Duke", "team codes mapped, others untouched")
    # 8e. A failed encrypt adds no file at all, readable or broken.
    ok(before_boom == sorted(os.listdir(bb.trail_dir())), "a failed encrypt adds nothing to the trail folder")
    # 8f. A refused save brings in what is on the branch and goes through; a save that cannot go through is remembered.
    g = tempfile.mkdtemp()
    def sh(cmd, cwd):
        return subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True, env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                              "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_GLOBAL": "/dev/null"})
    os.environ.update(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t", GIT_CONFIG_GLOBAL="/dev/null")
    sh("git init -q --bare o.git && git init -q a && cd a && git checkout -q -b bb-trail && echo 1 > one && git add -A && git commit -q -m 1 && git remote add origin ../o.git && git push -q origin bb-trail", g)
    sh("git clone -q -b bb-trail o.git b && cd b && echo 2 > two && git add -A && git commit -q -m 2 && git push -q origin bb-trail", g)
    keep = (bb.OUT, bb.PUSH)
    bb.OUT, bb.PUSH = os.path.join(g, "a"), True
    open(os.path.join(g, "a", "three"), "w").write("3")
    ok(bb.push("three") is True and not bb.PUSH_FAILS, "a refused save is retried on top of the branch and goes through")
    ok(sh("git --git-dir=o.git ls-tree --name-only bb-trail", g).stdout.split() == ["one", "three", "two"], "both sides' files are on the branch")
    sh("git remote set-url origin /nonexistent.git", os.path.join(g, "a"))
    open(os.path.join(g, "a", "four"), "w").write("4")
    ok(bb.push("four") is False and len(bb.PUSH_FAILS) == 1, "a save that cannot go through returns False and is remembered")
    bb.OUT, bb.PUSH = keep
    del bb.errors[:]

    # 9. A wrong key is a clear error without the key in it.
    bb.KEY = "bb_wrong"
    try:
        bb.get("/v1/leagues")
        ok(False, "wrong key should raise")
    except RuntimeError as x:
        ok("HTTP 401" in str(x) and "bb_wrong" not in str(x), "wrong key gives HTTP 401 and no key in the message")
    bb.KEY = KEY

    # 10. No key: the run stops with a plain message and a red mark.
    r = subprocess.run([sys.executable, os.path.join(HERE, "bb_pull.py")], capture_output=True, text=True,
                       env={**os.environ, "BESTBOOK_KEY": "", "BB_OUT": tempfile.mkdtemp()})
    ok(r.returncode == 1 and "BESTBOOK_KEY is not set" in r.stdout, "no key stops the run with a clear line")

    # 11. The whole script, as the workflow runs it: one pull, exit 0.
    r = subprocess.run([sys.executable, os.path.join(HERE, "bb_pull.py")], capture_output=True, text=True, env={**os.environ, "BB_OUT": tempfile.mkdtemp()})
    ok(r.returncode == 0 and "trail NBA full: 1 games, 6 prices on the board, 6 saved" in r.stdout and "trail done:" in r.stdout, "end to end run")
    ok(KEY not in r.stdout + r.stderr, "key not in the run log")

    print(f"bb_pull: {n} checks passed")


if __name__ == "__main__":
    run()
