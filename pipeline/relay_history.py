# Fair Line history pull (v4.24.2). Runs inside GitHub Actions, by hand only (Actions, "Fair Line history", Run workflow).
# Pulls the closing player prop lines for games already played from The Odds API's historical endpoint, one snapshot
# per game taken ten minutes before the start, and saves one encrypted file per league and day in data/history.
# It keeps to a credit cap and leaves a reserve for the daily job, and it picks up where it stopped: a day already
# saved is never pulled again. Secrets ODDS_API_KEY and RELAY_PASS come from the repository's Actions secrets.
# Neither is printed or written. history_status.json holds counts and dates only.
# v4.2.6: reaches back through last season (2025-26) as well as this one, pulls a day's games four at a time, waits and
# retries when the API says slow down, and stops cleanly after MINUTES so the daily job is never kept waiting long.
# v4.2.7: WHAT chooses the job. "close" is the closing props above. "morning" is the same props as they stood at 11:30 AM
# Eastern on game day, the time the desk bets (files end _am). "games" is moneylines, spreads and totals, at 11:30 AM and
# again ten minutes before each start time (files under data/history/games). Each job keeps its own list of finished days.
# v4.24.2: "early" is NFL props as they stood earlier in the week: EARLY_HOURS before kickoff (72 by default) for games
# played Saturday to Monday, 30 hours before for games played Tuesday to Friday, when props go up later. Files end _e72
# (or _e<hours>). The closes are already on file, so the pair shows how far each line moved and which way. This job never
# takes the account below EARLY_FLOOR credits (30,000), whatever reserve is typed in: the daily job needs them to the reset.
import os, sys, json, time, shutil, tempfile, datetime, subprocess, threading, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
from zoneinfo import ZoneInfo

KEY = os.environ.get("ODDS_API_KEY", "").strip()
PASS = os.environ.get("RELAY_PASS", "").strip()
CAP = int(float(os.environ.get("CAP") or 95000))            # most credits this run may spend
RESERVE = int(float(os.environ.get("RESERVE") or 5000))     # stop when the account has this many left (the daily job needs them)
LEAGUES = [x for x in (os.environ.get("LEAGUES") or "NFL,NBA").upper().replace(" ", "").split(",") if x in ("NFL", "NBA")]
SEASONS = [x for x in (os.environ.get("SEASONS") or "this,last").lower().replace(" ", "").split(",") if x in ("this", "last")] or ["this"]
WHAT = [x for x in (os.environ.get("WHAT") or "close").lower().replace(" ", "").split(",") if x in ("close", "morning", "games", "early")] or ["close"]
AM_LEAGUES = [x for x in (os.environ.get("AM_LEAGUES") or "NBA").upper().replace(" ", "").split(",") if x in ("NFL", "NBA")]      # morning props: the NFL desk is paused
EARLY_H = max(12, min(168, int(float(os.environ.get("EARLY_HOURS") or 72))))      # hours before kickoff for the early snapshot
EARLY_FLOOR = int(float(os.environ.get("EARLY_FLOOR") or 30000))                                         # the early job stops when the account is down to this
EARLY_BOOK = f"early{EARLY_H}"
JOB = "close"                                               # the job running now; budget_left() reads it
GBOOKS = ["hardrockbet", "draftkings", "fanduel", "betmgm", "williamhill_us", "betrivers", "fanatics", "pinnacle", "novig", "kalshi"]      # the daily job's ten, same cost as one
MINUTES = float(os.environ.get("MINUTES") or 40)            # stop cleanly after this long; run it again to carry on
WORKERS = 4                                                 # games of one day pulled at the same time
# first and last day of each season, playoffs included. "this" has no last day: it runs to yesterday.
WINDOWS = {"this": {"NFL": (os.environ.get("SINCE_NFL") or "2026-09-09", None), "NBA": (os.environ.get("SINCE_NBA") or "2026-10-20", None)},
           "last": {"NFL": ("2025-09-04", "2026-02-08"), "NBA": ("2025-10-21", "2026-06-30")}}
ET = ZoneInfo("America/New_York")
UTC = datetime.timezone.utc
NOW = datetime.datetime.now(UTC)
API = "https://api.the-odds-api.com/v4/historical/sports/"
SPORT = {"NBA": "basketball_nba", "NFL": "americanfootball_nfl"}
# v4.2.8: Pinnacle takes Polymarket's place, the same ten the daily job has pulled since v3.49. Ten books cost the same as one.
BOOKS = ["hardrockbet", "draftkings", "fanduel", "betmgm", "williamhill_us", "betrivers", "fanatics", "pinnacle", "novig", "kalshi"]
# before this season the exchanges had no props in the feed, so their two places go to Pinnacle. Still ten or fewer: same cost.
BOOKS_OLD = BOOKS[:7] + ["pinnacle", "novig"] + (["prophetx"] if os.environ.get("OLD_PROPHETX") else [])      # v4.37.0: still ten books, the same cost
SEVEN_ONLY = False                                          # set if the API refuses a book name: fall back to the seven sportsbooks
T0 = time.time()
LOCK = threading.Lock()


def books_for(day):
    b = BOOKS if day >= "2026-09-01" else BOOKS_OLD
    return b[:7] if SEVEN_ONLY else b
# the markets the desk picks from, plus the two the simulator most needs checked (receptions, threes): 10 credits each a game
MARKETS = {"NFL": ["player_pass_yds", "player_rush_yds", "player_reception_yds", "player_receptions"],
           "NBA": ["player_points", "player_rebounds", "player_assists", "player_threes"]}
CODE = {"NBA": {"hawks": "ATL", "celtics": "BOS", "nets": "BKN", "hornets": "CHA", "bulls": "CHI", "cavaliers": "CLE", "mavericks": "DAL",
                "nuggets": "DEN", "pistons": "DET", "warriors": "GS", "rockets": "HOU", "pacers": "IND", "clippers": "LAC", "lakers": "LAL",
                "grizzlies": "MEM", "heat": "MIA", "bucks": "MIL", "timberwolves": "MIN", "pelicans": "NO", "knicks": "NY", "thunder": "OKC",
                "magic": "ORL", "76ers": "PHI", "suns": "PHX", "blazers": "POR", "kings": "SAC", "spurs": "SA", "raptors": "TOR",
                "jazz": "UTAH", "wizards": "WSH"},
        "NFL": {"cardinals": "ARI", "falcons": "ATL", "ravens": "BAL", "bills": "BUF", "panthers": "CAR", "bears": "CHI", "bengals": "CIN",
                "browns": "CLE", "cowboys": "DAL", "broncos": "DEN", "lions": "DET", "packers": "GB", "texans": "HOU", "colts": "IND",
                "jaguars": "JAX", "chiefs": "KC", "rams": "LA", "chargers": "LAC", "raiders": "LV", "dolphins": "MIA", "vikings": "MIN",
                "patriots": "NE", "saints": "NO", "giants": "NYG", "jets": "NYJ", "eagles": "PHI", "steelers": "PIT", "seahawks": "SEA",
                "49ers": "SF", "buccaneers": "TB", "titans": "TEN", "commanders": "WAS"}}

try:
    ST = json.load(open("history_status.json"))
except Exception:
    ST = {}
ST.setdefault("days", {})          # "NFL_2026-11-15": {games, rows, credits}; a day with no games is recorded with games 0
ST.setdefault("am", {})            # the same, for the morning props
ST.setdefault("games", {})         # the same, for game lines
ST.setdefault(EARLY_BOOK, {})      # the same, for the early-week NFL props (one list per number of hours)
errors, notes, spent = [], [], 0
remaining = None


def finish(code=0):
    ST.update(updated_utc=datetime.datetime.now(UTC).strftime("%Y-%m-%d %H:%M"), last_spent=spent, remaining=remaining, errors=errors[-20:], notes=notes[-20:])
    json.dump(ST, open("history_status.json", "w"), indent=1)
    done = [k for k, v in ST["days"].items() if v.get("games")]
    print(f"history: credits spent {spent}, remaining {remaining}, days with lines saved so far {len(done)}, games {sum(ST['days'][k]['games'] for k in done)}, errors {len(errors)}")
    print(f"history: morning props days {sum(1 for v in ST['am'].values() if v.get('games'))}, game line days {sum(1 for v in ST['games'].values() if v.get('games'))}")
    ee = [v for v in ST[EARLY_BOOK].values() if v.get("games")]
    print(f"history: early props ({EARLY_H}h) days {len(ee)}, games {sum(v['games'] for v in ee)}, rows {sum(v.get('rows', 0) for v in ee)}, Hard Rock rows {sum(v.get('hr', 0) for v in ee)}")
    for x in errors[-20:] + notes[-20:]:
        print(" -", x)
    sys.exit(code)


def get(url, params):
    """JSON and headers. Errors carry the status and the API's own message, never the request URL."""
    global remaining, spent
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers={"User-Agent": "fair-line-history"})
    for wait in (2, 5, 12, None):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                j, h = json.load(r), r.headers
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode('utf8', 'replace')[:200]
            _k = os.environ.get("ODDS_API_KEY", "").strip()
            msg = msg.replace(_k, "***") if _k else msg      # v4.17.0: the key can never ride along in an error
            # 429 with a "too frequent" message means slow down, not out of credits: wait and try again
            if e.code == 429 and wait is not None and "quota" not in msg.lower():
                time.sleep(wait)
                continue
            raise RuntimeError(f"HTTP {e.code} {msg}") from None
        except Exception as e:
            if wait is not None and wait <= 5:
                time.sleep(wait)
                continue
            raise RuntimeError(type(e).__name__) from None
    with LOCK:
        try:
            r_now = int(float(h.get("x-requests-remaining")))
            remaining = r_now if remaining is None else min(remaining, r_now)
            spent += int(float(h.get("x-requests-last") or 0))
        except Exception:
            pass
    return j


def code(lg, team):
    w = str(team).lower().split()
    return CODE[lg].get(w[-1], str(team)) if w else str(team)


def fmt(x, price=False):
    if x is None:
        return ""
    return str(int(round(x))) if price else str(x)


def dec_(a):
    return 1 + (a / 100.0 if a > 0 else 100.0 / -a)


def rows_for(ev):
    """One row per book, market and player: bookmaker|market|player|line|over|under. The same shape the daily relay saves.
    If a book lists more than one line for a player, the one priced closest to even is kept."""
    out = []
    for bk in ev.get("bookmakers") or []:
        for m in bk.get("markets") or []:
            by = {}
            for o in m.get("outcomes") or []:
                nm = " ".join(str(o.get("description") or "").replace("|", "/").split())
                if nm:
                    by.setdefault((nm, o.get("point")), {})[str(o.get("name") or "").lower()] = o.get("price")
            best = {}
            for (nm, pt), d in by.items():
                ov, un = d.get("over"), d.get("under")
                # v4.2.8: balance is judged on implied chance. On raw American prices +100 and -130 look 230 apart, so a
                # lopsided alternate line could be kept over the main one.
                bal = abs(1 / dec_(ov) - 1 / dec_(un)) if ov not in (None, 0) and un not in (None, 0) else 1e9
                if nm not in best or bal < best[nm][0]:
                    best[nm] = (bal, pt, ov, un)
            for nm, (_, pt, ov, un) in sorted(best.items()):
                out.append("|".join([bk.get("key", ""), m.get("key", ""), nm, fmt(pt), fmt(ov, True), fmt(un, True)]))
    return out


def save(lg, day, body, kind="close"):
    sub = "data/history/games" if kind.startswith("g") else "data/history"
    os.makedirs(sub, exist_ok=True)
    p = f"{sub}/{lg}_{day}{'_am' if kind in ('am', 'gam') else f'_e{EARLY_H}' if kind == 'early' else ''}.txt"
    what = {"close": "closing snapshot ten minutes before the start", "am": "morning snapshot, 11:30 AM Eastern on game day (90 minutes before an early start)",
            "early": f"early snapshot, {EARLY_H} hours before the start (30 hours for games played Tuesday to Friday)",
            "g": "game odds, closing snapshot ten minutes before each start", "gam": "game odds, morning snapshot, 11:30 AM Eastern on game day"}[kind]
    head = "bookmaker_key|market_key|team|point|price" if kind.startswith("g") else "bookmaker_key|market_key|player|line|over_price|under_price"
    # v4.17.0: the readable copy is written in a temporary folder outside the repository and only the finished encrypted
    # file is moved in. The save step adds everything in the folder, so a readable file must never be in it.
    tmp = tempfile.mkdtemp(prefix="hist_")
    try:
        t = os.path.join(tmp, os.path.basename(p))
        with open(t, "w") as f:
            f.write(f"# history pulled {NOW:%Y-%m-%d %H:%M} UTC, {what}, books: {','.join(GBOOKS if kind.startswith('g') else books_for(day))}\n"
                    + head + "\n" + "\n".join(body) + "\n")
        subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-salt", "-pass", "env:RELAY_PASS",
                        "-in", t, "-out", t + ".enc"], check=True)
        if os.path.getsize(t + ".enc") < 32:
            raise RuntimeError("encrypted file is empty")
        shutil.move(t + ".enc", p + ".enc")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def z(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def budget_left():
    res = max(RESERVE, EARLY_FLOOR) if JOB == "early" else RESERVE
    return min(CAP - spent, (remaining - res) if remaining is not None else CAP - spent)


def early_when(t):
    """The early snapshot for a game starting at t: EARLY_H hours before for Saturday to Monday games, 30 hours before for
    Tuesday to Friday games (Thursday night, Thanksgiving, Black Friday), whose props are not up three days ahead."""
    wd = t.astimezone(ET).weekday()            # Monday is 0
    return t - datetime.timedelta(hours=EARLY_H if wd in (5, 6, 0) else min(EARLY_H, 30))


def morning(day, first_tip):
    """11:30 AM Eastern on the game day, the time the desk bets; 90 minutes before the first start when that is earlier."""
    t = datetime.datetime.fromisoformat(day + "T11:30:00").replace(tzinfo=ET).astimezone(UTC)
    return min(t, first_tip - datetime.timedelta(minutes=90))


def fatal_err(x):
    return "HTTP 401" in str(x) or "HTTP 429" in str(x) or "quota" in str(x).lower()


def fetch_game(lg, day, e, am=False, early=False):
    """One game's props, at the close, (am) in the morning, or (early) earlier in the week. Returns (event, tip, label, rows, fatal, snapshot time):
    fatal means stop the run (bad key or out of credits)."""
    global SEVEN_ONLY
    t = datetime.datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00"))
    label = f"{code(lg, e.get('away_team'))} @ {code(lg, e.get('home_team'))}"
    ev, fatal, snap = None, False, ""
    when = early_when(t) if early else morning(day, t) if am else t - datetime.timedelta(minutes=10)
    for attempt in (1, 2):
        bk = books_for(day)
        try:
            j = get(API + SPORT[lg] + "/events/" + e["id"] + "/odds", {"apiKey": KEY, "date": z(when), "bookmakers": ",".join(bk),
                                                                       "markets": ",".join(MARKETS[lg]), "oddsFormat": "american", "dateFormat": "iso"}) or {}
            ev, snap = j.get("data") or {}, str(j.get("timestamp") or "")
            break
        except RuntimeError as x:
            if attempt == 1 and "bookmaker" in str(x).lower() and len(bk) > 7 and not os.environ.get("OLD_PROPHETX"):
                SEVEN_ONLY = True
                continue
            with LOCK:
                errors.append(f"{lg} {day} {label}: {x}")
            fatal = fatal_err(x)
            break
    return e, t, label, (rows_for(ev) if ev else []), fatal, snap


def events(lg, day):
    """The day's games in start order, or None on an error (already noted). A day runs from 5 or 6 AM Eastern."""
    d0 = datetime.datetime.fromisoformat(day + "T10:00:00+00:00")
    j = get(API + SPORT[lg] + "/events", {"apiKey": KEY, "date": z(d0), "dateFormat": "iso",
                                          "commenceTimeFrom": z(d0), "commenceTimeTo": z(d0 + datetime.timedelta(hours=24) - datetime.timedelta(seconds=1))})
    return sorted(j.get("data") or [], key=lambda e: e.get("commence_time", ""))


def game_rows(lg, e):
    """bookmaker|market|team|point|price, the shape the daily job saves for game lines."""
    rows = []
    for bk in e.get("bookmakers") or []:
        for m in bk.get("markets") or []:
            for o in m.get("outcomes") or []:
                nm = o.get("name") or ""
                px = fmt(o.get("price"), True)
                if px:
                    rows.append("|".join([bk.get("key", ""), m.get("key", ""), code(lg, nm) if m.get("key") != "totals" else nm, fmt(o.get("point")), px]))
    return rows


def pull_games_day(lg, day):
    """Game lines for one day: a morning snapshot and one ten minutes before each start time. Every game on the board comes
    back in one answer, so a snapshot costs 30 credits however many games it holds.
    v4.2.8: a game is matched to its snapshot by its id, not by its start time, so a start that moves a few minutes during
    the day is not lost. Games that start before 1 PM Eastern get their own earlier morning snapshot instead of dragging
    the whole day's morning back. A day with a failed snapshot is tried once more on the next run before it is closed."""
    d0 = datetime.datetime.fromisoformat(day + "T10:00:00+00:00")
    if d0 + datetime.timedelta(hours=30) > NOW:
        return True
    k = f"{lg}_{day}"
    if ST["days"].get(k, {"games": 1}).get("games") == 0 and ST["days"][k].get("listed", 0) == 0:
        ST["games"][k] = dict(games=0, rows=0, credits=0)      # the props job already found no games that day
        return True
    try:
        evs = events(lg, day)
    except RuntimeError as x:
        errors.append(f"{lg} {day} events: {x}")
        return not fatal_err(x)
    if not evs:
        ST["games"][k] = dict(games=0, rows=0, credits=0)
        return True
    tip = {e["id"]: datetime.datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00")) for e in evs}
    plan = {}                                    # (kind, snapshot time) -> the ids that snapshot answers for
    for i, t in tip.items():
        plan.setdefault(("am", morning(day, t)), set()).add(i)
        plan.setdefault(("close", t - datetime.timedelta(minutes=10)), set()).add(i)
    need = len(plan) * 30
    if need > budget_left():
        notes.append(f"{lg} {day} game lines: stopped before this day, it needs about {need} credits and {max(budget_left(), 0)} are left under the cap and reserve")
        return False

    def one(item):
        (kind, when), ids = item
        books = GBOOKS
        for attempt in (1, 2):
            try:
                j = get(API + SPORT[lg] + "/odds", {"apiKey": KEY, "date": z(when), "bookmakers": ",".join(books), "markets": "h2h,spreads,totals", "oddsFormat": "american", "dateFormat": "iso",
                                                    "commenceTimeFrom": z(d0 - datetime.timedelta(hours=2)), "commenceTimeTo": z(d0 + datetime.timedelta(hours=26))}) or {}
                return kind, [e for e in (j.get("data") or []) if isinstance(e, dict) and e.get("id") in ids], "", False
            except RuntimeError as x:
                if attempt == 1 and "bookmaker" in str(x).lower():
                    books = GBOOKS[:7]
                    continue
                return kind, [], str(x), fatal_err(x)

    before = spent
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        got = list(ex.map(one, sorted(plan.items(), key=lambda kv: (kv[0][1], kv[0][0]))))
    if any(g[3] for g in got):
        errors.append(f"{lg} {day} game lines: {next(g[2] for g in got if g[3])}")
        return False
    failed = [g[2] for g in got if g[2]]
    if failed:
        tries = ST.setdefault("games_try", {}); tries[k] = tries.get(k, 0) + 1
        errors.append(f"{lg} {day} game lines: {len(failed)} of {len(got)} snapshots failed ({failed[0][:80]})")
        if tries[k] < 2:
            return True                          # nothing saved and the day is not closed: the next run pulls it whole again
    out = {"am": [], "close": []}
    for kind, data, _, _ in got:
        for e in sorted(data, key=lambda e: e.get("commence_time", "")):
            rows = game_rows(lg, e)
            if rows:
                t = tip[e["id"]]                 # the start time listed that morning; the game is matched by id
                out[kind] += [f"# game: {code(lg, e.get('away_team'))} @ {code(lg, e.get('home_team'))}", f"# tip: {t.astimezone(ET):%Y-%m-%d %H:%M} ET"] + rows
    if out["close"]:
        save(lg, day, out["close"], "g")
    if out["am"]:
        save(lg, day, out["am"], "gam")
    n = lambda b: sum(1 for x in b if x.startswith("# game:"))
    ST["games"][k] = dict(games=n(out["close"]), am_games=n(out["am"]), rows=len(out["close"]) + len(out["am"]) - 2 * (n(out["close"]) + n(out["am"])),
                          credits=spent - before, listed=len(evs), hr=sum(1 for r in out["close"] if r.startswith("hardrockbet|")), **({"failed": len(failed)} if failed else {}))
    return True


def pull_day(lg, day, am=False, early=False):
    """True if the day was finished (saved, or no games), False if the run should stop."""
    book = ST[EARLY_BOOK if early else "am" if am else "days"]
    if (am or early) and ST["days"].get(f"{lg}_{day}", {"games": 1}).get("games") == 0 and ST["days"][f"{lg}_{day}"].get("listed", 0) == 0:
        book[f"{lg}_{day}"] = dict(games=0, rows=0, credits=0)      # the closing job already found no games that day
        return True
    d0 = datetime.datetime.fromisoformat(day + "T10:00:00+00:00")       # 5 or 6 AM Eastern: before any game of that day
    if d0 + datetime.timedelta(hours=30) > NOW:                         # not all played yet
        return True
    try:
        j = get(API + SPORT[lg] + "/events", {"apiKey": KEY, "date": z(d0), "dateFormat": "iso",
                                              "commenceTimeFrom": z(d0), "commenceTimeTo": z(d0 + datetime.timedelta(hours=24) - datetime.timedelta(seconds=1))})
    except RuntimeError as x:
        errors.append(f"{lg} {day} events: {x}")
        return "HTTP 401" not in str(x) and "HTTP 429" not in str(x) and "quota" not in str(x).lower()
    evs = sorted(j.get("data") or [], key=lambda e: e.get("commence_time", ""))
    if not evs:
        book[f"{lg}_{day}"] = dict(games=0, rows=0, credits=0)
        return True
    need = len(evs) * len(MARKETS[lg]) * 10
    if need > budget_left():
        notes.append(f"{lg} {day}: stopped before this day, it needs about {need} credits and {max(budget_left(), 0)} are left under the cap and reserve")
        return False
    body, rows_n, hr_n, before, fatal = [], 0, 0, spent, False
    with ThreadPoolExecutor(max_workers=WORKERS) as ex:
        got = list(ex.map(lambda e: fetch_game(lg, day, e, am, early), evs))       # results come back in tip order
    for e, t, label, rows, bad, snap in got:
        fatal = fatal or bad
        if rows:
            body += [f"# game: {label}", f"# tip: {t.astimezone(ET):%Y-%m-%d %H:%M} ET"] + ([f"# snap: {snap}"] if (am or early) and snap else []) + rows
            rows_n += len(rows)
            hr_n += sum(1 for r in rows if r.startswith("hardrockbet|"))
    games = sum(1 for b in body if b.startswith("# game:"))
    if fatal:
        # a bad key or no credits part way through a day: save nothing for it, so the day is pulled whole next time
        return False
    if body:
        save(lg, day, body, "early" if early else "am" if am else "close")
    book[f"{lg}_{day}"] = dict(games=games, rows=rows_n, credits=spent - before, listed=len(evs), hr=hr_n)
    return True


if not KEY or not PASS:
    errors.append("Missing secret: add ODDS_API_KEY and RELAY_PASS under Settings, Secrets and variables, Actions")
    finish(1)
today = NOW.astimezone(ET).date()
yesterday = today - datetime.timedelta(days=1)
stop = False
JOBS = {"close": ("days", lambda lg, day: pull_day(lg, day), LEAGUES, "closing props"),
        "morning": ("am", lambda lg, day: pull_day(lg, day, True), [x for x in LEAGUES if x in AM_LEAGUES], "morning props"),
        "games": ("games", pull_games_day, LEAGUES, "game lines"),
        "early": (EARLY_BOOK, lambda lg, day: pull_day(lg, day, early=True), [x for x in LEAGUES if x == "NFL"], f"early props ({EARLY_H}h)")}
for what in WHAT:                                # each job in the order asked for
    book, fn, leagues, name = JOBS[what]
    JOB = what
    for season in SEASONS:                       # this season first, then last season, newest day first
        for lg in leagues:
            first, last = WINDOWS[season][lg]
            first = datetime.date.fromisoformat(first)
            d = min(datetime.date.fromisoformat(last), yesterday) if last else yesterday
            while d >= first and not stop:
                k = f"{lg}_{d.isoformat()}"
                # football is played Thursday to Monday; skipping the other days saves the one credit a look costs
                if k not in ST[book] and not (lg == "NFL" and d.weekday() in (1, 2)):
                    if (time.time() - T0) / 60 >= MINUTES:
                        notes.append(f"{lg} {name}: stopped at {d} after {MINUTES:g} minutes, with days still to pull. Run it again to carry on.")
                        stop = True
                        break
                    if budget_left() < 50:
                        notes.append(f"{lg} {name}: stopped at {d}, the cap of {CAP} or the reserve of {max(RESERVE, EARLY_FLOOR) if JOB == 'early' else RESERVE} was reached")
                        stop = True
                        break
                    if not fn(lg, d.isoformat()):
                        stop = True
                        break
                    if len(errors) >= 6:
                        notes.append("Stopped after six errors. Nothing was lost: run it again once the cause is fixed.")
                        stop = True
                        break
                d -= datetime.timedelta(days=1)
            if stop:
                break
        if stop:
            break
    if stop:
        break
    notes.append(f"{name}: every day in the seasons asked for is saved.")
finish(0)
