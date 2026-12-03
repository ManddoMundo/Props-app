# Fair Line lab: past college basketball lines from The Odds API's archive (v4.14.2). Run by hand from the "CBB history" workflow.
# It saves raw lines to data/cbb/hist/ on the side branch cbb-lab. It changes no model, makes no pick and is not part of the daily job.
# The key comes from the ODDS_API_KEY secret and is never printed; errors never show the request.
#   probe    three small calls: what an archive call really costs, and whether Hard Rock is in the archive for each season
#   spreads  one morning snapshot of every game's spread for each day from START to END (about 10 credits a day)
#   props    points, rebounds, assists and threes for the games of every STEP-th day from START to END, read an hour before tip
# Every mode stops at CAP credits and skips days already saved, so a run can be repeated to carry on.
# v4.17.0: every file is saved encrypted with RELAY_PASS (<name>.json.gz.enc), like the relay's files. The cbb-lab branch is
# public and these are The Odds API's lines. To read one: openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 -md sha256
# -pass env:RELAY_PASS -in FILE | gunzip. Any readable file left from before is encrypted at the start of a run.
import os, sys, json, gzip, shutil, tempfile, datetime, subprocess, urllib.request, urllib.parse, urllib.error
from zoneinfo import ZoneInfo

KEY = os.environ.get("ODDS_API_KEY", "").strip()
H = "https://api.the-odds-api.com/v4/historical/sports/basketball_ncaab/"
BOOKS = ["hardrockbet", "draftkings", "fanduel", "betmgm", "williamhill_us", "betrivers", "fanatics", "pinnacle", "espnbet", "bovada"]
PROPS = "player_points,player_rebounds,player_assists,player_threes"
ET = ZoneInfo("America/New_York"); UTC = datetime.timezone.utc
OUT = "data/cbb/hist/"
CAP = int(os.environ.get("CAP") or 300); spent = 0; left = None


def get(url, params):
    global spent, left
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers={"User-Agent": "lines-relay"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            j = json.load(r); h = r.headers
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf8', 'replace')[:160]
        raise RuntimeError(f"HTTP {e.code} {body.replace(KEY, '***') if KEY else body}") from None
    except Exception as e:
        raise RuntimeError(type(e).__name__) from None
    try:
        c = int(float(h.get("x-requests-last"))); left = int(float(h.get("x-requests-remaining")))
    except Exception:
        c = 0
    spent += c
    return j, c


def _seal(src, dest):
    """Encrypt the file at src to dest. dest appears only when it is whole."""
    tmp = dest + ".part"
    try:
        subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-salt", "-pass", "env:RELAY_PASS",
                        "-in", src, "-out", tmp], check=True)
        if os.path.getsize(tmp) < 32:
            raise RuntimeError("encrypted file is empty")
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def put(obj, p):
    """Save obj as p + '.enc'. The readable copy is written outside the repository and removed either way."""
    d = tempfile.mkdtemp(prefix="cbbhist_")
    try:
        t = os.path.join(d, os.path.basename(p))
        with gzip.open(t, "wt") as f:
            json.dump(obj, f, separators=(",", ":"))
        _seal(t, p + ".enc")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def have(p):
    return os.path.exists(p + ".enc") or os.path.exists(p)


def seal_old():
    """Encrypt any readable history file left from before v4.17.0, then remove the readable copy."""
    n = 0
    if os.path.isdir(OUT):
        for f in sorted(os.listdir(OUT)):
            if f.endswith(".json.gz"):
                _seal(OUT + f, OUT + f + ".enc"); os.remove(OUT + f); n += 1
    if n:
        print(f"encrypted {n} files saved before v4.17.0")


def iso(d): return d.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
def days(a, b, step=1):
    d = datetime.date.fromisoformat(a); e = datetime.date.fromisoformat(b)
    while d <= e:
        yield d; d += datetime.timedelta(days=step)


def slim_spreads(ev):
    """One game from a spreads snapshot: {id, t, h, a, b: {book: [home point, home price, away price, last update]}}."""
    o = dict(id=ev.get("id"), t=ev.get("commence_time"), h=ev.get("home_team"), a=ev.get("away_team"), b={})
    for bk in ev.get("bookmakers") or []:
        for m in bk.get("markets") or []:
            if m.get("key") != "spreads": continue
            d = {x.get("name"): x for x in m.get("outcomes") or []}
            if o["h"] in d and o["a"] in d and d[o["h"]].get("point") is not None:
                o["b"][bk["key"]] = [d[o["h"]]["point"], d[o["h"]].get("price"), d[o["a"]].get("price"), m.get("last_update") or bk.get("last_update")]
    return o


def spreads_day(d, hour=11, minute=30):
    t = datetime.datetime(d.year, d.month, d.day, hour, minute, tzinfo=ET)
    j, c = get(H + "odds", {"apiKey": KEY, "bookmakers": ",".join(BOOKS), "markets": "spreads", "oddsFormat": "american", "dateFormat": "iso", "date": iso(t)})
    evs = [slim_spreads(e) for e in (j.get("data") or [])]
    end = t + datetime.timedelta(hours=20)
    evs = [e for e in evs if e["t"] and t < datetime.datetime.fromisoformat(e["t"].replace("Z", "+00:00")) <= end]      # that day's games only
    return dict(day=str(d), asked=iso(t), snap=j.get("timestamp"), games=evs), c


def rows_props(j):
    out = []
    for bk in (j.get("data") or {}).get("bookmakers") or []:
        for m in bk.get("markets") or []:
            by = {}
            for o in m.get("outcomes") or []:
                nm = " ".join(str(o.get("description") or "").split())
                if nm: by.setdefault((nm, o.get("point")), {})[str(o.get("name") or "").lower()] = o.get("price")
            for (nm, pt), d in by.items():
                if "over" in d and "under" in d and pt is not None: out.append([bk["key"], m["key"].replace("player_", ""), nm, pt, d["over"], d["under"]])
    return out


def probe():
    print("# CBB history probe")
    for day in ("2023-12-09", "2024-12-07", "2025-12-06"):
        try:
            r, c = spreads_day(datetime.date.fromisoformat(day))
        except RuntimeError as e:
            print(f"- {day}: spreads call failed ({e})"); continue
        n = len(r["games"]); bk = {}
        for g in r["games"]:
            for b in g["b"]: bk[b] = bk.get(b, 0) + 1
        print(f"- {day} spreads at 11:30 AM ET: {c} credits, snapshot {r['snap']}, {n} games that day, books: " + ", ".join(f"{b} {k}" for b, k in sorted(bk.items(), key=lambda kv: -kv[1])))
    d = datetime.date(2025, 12, 6); t = datetime.datetime(d.year, d.month, d.day, 11, 30, tzinfo=ET)
    try:
        j, c = get(H + "events", {"apiKey": KEY, "dateFormat": "iso", "date": iso(t)})
        evs = sorted((e for e in j.get("data") or [] if e.get("commence_time", "") > iso(t)), key=lambda e: e["commence_time"])
        print(f"- 2025-12-06 list of games: {c} credits, {len(evs)} games ahead")
        tried = 0
        for e in evs[:60]:
            if tried >= 3: break
            tip = datetime.datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00"))
            if (tip - t).total_seconds() > 14 * 3600: break
            jj, cc = get(H + f"events/{e['id']}/odds", {"apiKey": KEY, "bookmakers": ",".join(BOOKS), "markets": PROPS, "oddsFormat": "american", "dateFormat": "iso", "date": iso(tip - datetime.timedelta(minutes=60))})
            rows = rows_props(jj)
            if rows or tried == 0:
                tried += 1; bks = sorted({r[0] for r in rows})
                print(f"- props, {e['away_team']} at {e['home_team']}, an hour before tip: {cc} credits, {len(rows)} lines, books: {', '.join(bks) or 'none'}")
    except RuntimeError as e:
        print(f"- props probe failed ({e})")


def run_spreads(a, b):
    os.makedirs(OUT, exist_ok=True); n = 0
    for d in days(a, b):
        p = OUT + f"spreads_{d}.json.gz"
        if have(p): continue
        if spent + 10 > CAP: print(f"stopped at the cap, next day {d}"); break
        try:
            r, c = spreads_day(d)
        except RuntimeError as e:
            print(f"{d}: failed ({e})"); continue
        put(r, p); n += 1
        if n % 20 == 1: print(f"{d}: {len(r['games'])} games, {sum('hardrockbet' in g['b'] for g in r['games'])} with Hard Rock, {c} credits")
    print(f"spreads: {n} days saved")


def run_props(a, b, step):
    os.makedirs(OUT, exist_ok=True); nd = ng = nl = 0
    for d in days(a, b, step):
        p = OUT + f"props_{d}.json.gz"
        if have(p): continue
        if spent + 45 > CAP: print(f"stopped at the cap, next day {d}"); break
        t = datetime.datetime(d.year, d.month, d.day, 11, 30, tzinfo=ET)
        try:
            j, _ = get(H + "events", {"apiKey": KEY, "dateFormat": "iso", "date": iso(t)})
        except RuntimeError as e:
            print(f"{d}: list failed ({e})"); continue
        evs = sorted((e for e in j.get("data") or [] if iso(t) < e.get("commence_time", "") <= iso(t + datetime.timedelta(hours=14))), key=lambda e: e["commence_time"])
        games = []; full = True
        for e in evs:
            if spent + 45 > CAP: full = False; break
            tip = datetime.datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00"))
            try:
                jj, c = get(H + f"events/{e['id']}/odds", {"apiKey": KEY, "bookmakers": ",".join(BOOKS), "markets": PROPS, "oddsFormat": "american", "dateFormat": "iso", "date": iso(tip - datetime.timedelta(minutes=60))})
            except RuntimeError:
                continue
            rows = rows_props(jj)
            if rows: games.append(dict(id=e["id"], t=e["commence_time"], h=e["home_team"], a=e["away_team"], snap=jj.get("timestamp"), rows=rows)); nl += len(rows)
        if full or games:
            put(dict(day=str(d), n_listed=len(evs), complete=full, games=games), p); nd += 1; ng += len(games)
            print(f"{d}: {len(evs)} games listed, {len(games)} with props, running total {spent} credits")
    print(f"props: {nd} days saved, {ng} games, {nl} lines")


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode in ("spreads", "props", "seal"):
        if not os.environ.get("RELAY_PASS", "").strip():
            print("NOT STARTED: RELAY_PASS is not set, and history files are only ever saved encrypted"); sys.exit(1)
        seal_old()
    if mode == "seal": sys.exit(0)      # encrypt what is there and stop: no key needed, no credits spent
    if not KEY: print("FAILED: the ODDS_API_KEY secret is not set"); sys.exit(1)
    if mode == "probe": probe()
    elif mode == "spreads": run_spreads(sys.argv[2], sys.argv[3])
    elif mode == "props": run_props(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 3)
    print(f"credits spent this run: {spent}" + ("" if left is None else f", left this month: {left}"))
