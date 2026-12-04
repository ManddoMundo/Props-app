# Tests for the v4.17.0 changes to relay_pull.py. Run: python3 pipeline/test_relay.py   (calls nothing real)
import os, sys, json, tempfile, threading, subprocess, importlib, importlib.util
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = "oddskey_0123456789abcdef"


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        b = json.dumps({"message": f"bad request for apiKey={KEY}"}).encode()
        self.send_response(401); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)


def ev(*books):
    return {"bookmakers": [{"key": k, "markets": [{"key": m, "outcomes": [
        {"name": side, "description": pl, "point": pt, "price": px} for pl, pt, o, u in rows for side, px in (("Over", o), ("Under", u)) if px is not None]}
        for m, rows in mk.items()]} for k, mk in books]}


def run():
    n = 0

    def ok(c, what):
        nonlocal n
        n += 1
        if not c:
            print("FAILED:", what); sys.exit(1)

    work = tempfile.mkdtemp(); os.chdir(work)
    os.environ.update(ODDS_API_KEY=KEY, RELAY_PASS="test-pass", MODE="none")
    os.environ.pop("RELAY_PLAIN", None)
    sys.path.insert(0, HERE)
    rp = importlib.import_module("relay_pull")
    rp._load_st()

    # 1. Where the two rules agree, the saved line is what it always was.
    e = ev(("hardrockbet", {"player_points": [("A One", 24.5, -115, -115)]}),
           ("kalshi", {"player_points": [("A One", 22.5, -260, 200), ("A One", 24.5, -130, -105), ("A One", 25.5, 100, -125), ("B Two", 9.5, -110, None)]}),
           ("draftkings", {"player_points_alternate": [("A One", 29.5, 250, None), ("A One", 19.5, -400, None)],
                           "player_anytime_td": []}))
    rows = rp.rows_for(e)
    ok("hardrockbet|player_points|A One|24.5|-115|-115" in rows, "a single line is saved as it is")
    ok("kalshi|player_points|A One|24.5|-130|-105" in rows and not any(r.startswith("kalshi|player_points|A One|25.5") for r in rows),
       "of several lines, the most balanced one is saved (both rules agree here)")
    ok("kalshi|player_points|B Two|9.5|-110|" in rows, "a one-sided line is kept")
    ok(sum(r.startswith("draftkings|player_points_alternate|A One") for r in rows) == 2, "alternate lines all kept")
    # 2. The count: one player had several lines; the implied-chance rule would pick the same one here (-130/-105 is 0.053 apart, +100/-125 is 0.056).
    ok(rp.MAINCHK["multi"] == 1 and rp.MAINCHK["differ"] == 0 and rp.MAINCHK["players"] == 3, "the check counts players with several lines")
    e2 = ev(("novig", {"player_rebounds": [("C Three", 7.5, 100, -128), ("C Three", 8.5, -160, -102)]}))
    rows2 = rp.rows_for(e2)
    ok("novig|player_rebounds|C Three|7.5|100|-128" in rows2 and not any("|8.5|" in r for r in rows2),
       "v4.18.2: implied chance decides. 7.5 at +100/-128 (0.06 apart) is saved, not 8.5 at -160/-102 (0.11 apart)")
    ok(rp.MAINCHK["differ"] == 1 and rp.MAINCHK["by_book"] == {"novig": 1}, "and the check records one row where the old rule would have saved another line")
    e3 = ev(("fanduel", {"player_assists": [("D Four", 5.5, -110, -110), ("D Four", 6.5, 135, None), ("D Four", 4.5, None, 150)]}))
    ok(rp.rows_for(e3) == ["fanduel|player_assists|D Four|5.5|-110|-110"], "a two-sided line always beats a one-sided one")
    e4 = ev(("draftkings", {"player_anytime_td": [("E Five", None, 150, None)]}))
    ok(len(rp.rows_for(e4)) == 1 and rp.rows_for(e4)[0].startswith("draftkings|player_anytime_td|E Five||"), "a market with no line is unchanged")

    # 3. A saved file: only the encrypted file is in the folder, and it opens to the right text.
    rp.KIND = "midday"
    rp.save("lines", "NBA", "NBA_test", "# head", ["a|b|c|1|2|3"], rows=1)
    ok(os.listdir("data/lines") == ["NBA_test.txt.enc"], "only the encrypted file is in the folder")
    out = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-pass", "env:RELAY_PASS",
                          "-in", "data/lines/NBA_test.txt.enc"], capture_output=True, text=True).stdout
    ok(out == "# head\na|b|c|1|2|3\n", "it decrypts to exactly what was written")
    ok(rp.ST["files"][-1]["path"] == "data/lines/NBA_test.txt.enc" and rp.ST["files"][-1]["rows"] == 1, "status entry as before")
    # 4. The working copy for the rest of the job still lands outside the repository when asked for.
    plain = tempfile.mkdtemp(); os.environ["RELAY_PLAIN"] = plain
    rp.save("lines", "NBA", "NBA_test2", "# head", ["x"], rows=1)
    ok(open(plain + "/lines/NBA_test2.txt").read() == "# head\nx\n", "the job's working copy is written outside the repository")
    os.environ.pop("RELAY_PLAIN")
    # 5. The encrypt step fails: nothing readable and nothing half-made is left behind.
    before = sorted(os.listdir("data/lines")); real = rp.subprocess.run

    def boom(cmd, **kw):
        raise subprocess.CalledProcessError(1, cmd)
    rp.subprocess.run = boom
    try:
        rp.save("lines", "NBA", "NBA_test3", "# head", ["secret row"], rows=1); ok(False, "a failed encrypt must raise")
    except subprocess.CalledProcessError:
        pass
    rp.subprocess.run = real
    ok(sorted(os.listdir("data/lines")) == before, "a failed encrypt adds nothing to the folder")
    left = [f for r, _, fs in os.walk(work) for f in fs if not f.endswith(".enc")]
    ok(left == [], "no readable file anywhere under the repository folder")

    # 6. The key never rides along in an error.
    srv = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        rp.get(f"http://127.0.0.1:{srv.server_port}/x", {"apiKey": KEY}); ok(False, "should raise")
    except RuntimeError as x:
        ok("HTTP 401" in str(x) and KEY not in str(x) and "***" in str(x), "the key is masked in an error message")

    # 7. The book list is not shortened for later games by one refused call.
    calls = []

    def fake_get(url, params):
        calls.append(params.get("bookmakers", ""))
        if url.endswith("/events"):
            return [{"id": "g1", "commence_time": (rp.NOW + rp.datetime.timedelta(hours=3)).isoformat(), "away_team": "Boston Celtics", "home_team": "Miami Heat"},
                    {"id": "g2", "commence_time": (rp.NOW + rp.datetime.timedelta(hours=4)).isoformat(), "away_team": "Los Angeles Lakers", "home_team": "Denver Nuggets"}], {}
        if "/g1/" in url and params["bookmakers"].count(",") == 9:
            raise RuntimeError("HTTP 422 invalid bookmaker")
        return e, {"x-requests-last": "1"}
    rp.NOW = rp.NOW.replace(hour=12, minute=0); rp.TODAY = rp.NOW.strftime("%Y-%m-%d")      # noon, so both games are today whatever the real hour
    rp.get = fake_get; rp.TIER = "full"; rp.CAP = 999; rp.KIND = "evening"
    rp.pull_lines("NBA")
    ok(calls[1].count(",") == 9 and calls[2].count(",") == 6 and calls[3].count(",") == 9, "game one falls back to seven books; game two is asked for all ten again")
    ok(rp.BOOKS[-1] == "kalshi" and len(rp.BOOKS) == 10, "the full list is untouched")
    ok(any("shorter book list" in x for x in rp.notes), "the fallback is noted")
    ok(os.path.exists("data/lines/NBA_" + rp.TODAY + "_pm.txt.enc"), "the pull saved its file")
    print(f"relay_pull: {n} checks passed")


if __name__ == "__main__":
    run()
