# BestBook price trail for Fair Line (v4.16.0). Runs inside GitHub Actions, started from Claude's schedule or by hand.
# It pulls prices from the BestBook API every few minutes and saves what changed, so there is a record of each line from
# the first price seen to the last one before the game starts.
#
# TRACKING ONLY. Nothing here prices a side, picks a bet, grades anything or touches the desk, the books or the app.
# The daily job (relay_pull.py, site_job.sh, daily.py) does not read these files.
#
# Secrets BESTBOOK_KEY and RELAY_PASS come from the repository's Actions secrets. Neither is printed or written.
# Every data file is gzipped and then encrypted with RELAY_PASS, the same way as the relay's files.
# bb_status.json is plain and holds only times, counts and error messages.
#
# Files, all on the bb-trail branch (never on main, so the app's page is not rebuilt by a pull):
#   data/trail/<LG>_<date>_<HHMMSS>.txt.gz.enc   one per pull that found a change. <date> and the time are US Eastern.
#   bb_status.json
# A file's first line says full or delta. The first pull of a day for a league is full: every price on the board.
# Later pulls are delta: only prices that are new, changed or gone since the pull before. To get the board at any minute,
# read the day's files in name order and apply them one after another (replay() below does exactly that).
# Rows:  book|market|subject|line|yes|no|since
#   book and market use The Odds API's names where it has one (hardrockbet, player_reception_yds, h2h, spreads, totals),
#   so a trail file and a relay file can be laid side by side.
#   subject is the player for a prop, the team laying points for a spread, "-" for a total or a moneyline.
#   yes is Over (props, totals), the listed team (spreads) or the away team (moneyline). no is the other side.
#   since is when the book last changed that price, in seconds since 1970 UTC, as BestBook reports it.
#   A row with both prices empty means the book took that line down.
# Names (v4.16.1): BestBook and The Odds API spell some players differently (Cameron Ward and Cam Ward, Kyle Pitts Sr. and
#   Kyle Pitts). Every player is written the way the relay's own files spell him, so the two feeds line up row for row.
#   resolve() below has the rules. A "# name: <BestBook's spelling> => <written as>" line under the game records each
#   change, so nothing is lost. Players the relay's files have never listed keep BestBook's spelling and are counted in
#   bb_status.json under names.
import os, re, sys, json, gzip, math, time, shutil, tempfile, datetime, subprocess, unicodedata, urllib.request, urllib.parse, urllib.error
from zoneinfo import ZoneInfo

KEY = os.environ.get("BESTBOOK_KEY", "").strip()
PASS = os.environ.get("RELAY_PASS", "").strip()
API = (os.environ.get("BB_API") or "https://api.bestbook.app").rstrip("/")
OUT = os.environ.get("BB_OUT") or "trail"            # the checked-out bb-trail branch
MINUTES = float(os.environ.get("BB_MINUTES") or 0)   # how long to keep pulling; 0 is one pull
EVERY = max(2.0, float(os.environ.get("BB_EVERY") or 15))
LEAGUES = [x.strip().upper() for x in (os.environ.get("BB_LEAGUES") or "NBA,NFL,CBB").split(",") if x.strip()]
PUSH = os.environ.get("BB_PUSH", "1") != "0"
RELAY = os.environ.get("BB_RELAY") or "data"         # the relay's encrypted files, in the main checkout
POOL_DAYS = 21                                       # how far back the relay's files are read for spellings
ET = ZoneInfo("America/New_York")
UTC = datetime.timezone.utc

# BestBook's ids on the left, the names the rest of Fair Line already uses on the right.
BOOK = {"hr": "hardrockbet", "dk": "draftkings", "fd": "fanduel", "mgm": "betmgm", "brs": "betrivers", "fan": "fanatics",
        "pin": "pinnacle", "novig": "novig", "kalshi": "kalshi", "polymarket": "polymarket", "px": "prophetx"}
GAME = {"moneyline": "h2h", "spread": "spreads", "total": "totals"}
PROP = {"NBA": {"player_points": "player_points", "player_rebounds": "player_rebounds", "player_assists": "player_assists",
                "player_threes": "player_threes", "player_points_rebounds_assists": "player_points_rebounds_assists",
                "player_points_rebounds": "player_points_rebounds", "player_points_assists": "player_points_assists",
                "player_rebounds_assists": "player_rebounds_assists"},
        "NFL": {"player_pass_yds": "player_pass_yds", "player_pass_attempts": "player_pass_attempts",
                "player_pass_completions": "player_pass_completions", "player_pass_tds": "player_pass_tds",
                "player_rush_yds": "player_rush_yds", "player_rush_attempts": "player_rush_attempts",
                "player_receptions": "player_receptions", "player_rec_yds": "player_reception_yds", "player_tds": "player_anytime_td"},
        "CBB": {"player_points": "player_points", "player_rebounds": "player_rebounds", "player_assists": "player_assists",
                "player_threes": "player_threes"}}
# How far ahead a game may start and still be pulled. NFL lines are up all week; NBA and college the day before.
AHEAD_H = {"NBA": 40, "NFL": 192, "CBB": 30}
LG_WORDS = {"NBA": ["nba"], "NFL": ["nfl"], "CBB": ["cbb", "ncaab", "ncaamb", "college basketball", "ncaa basketball", "ncaa men"]}

# Team codes: BestBook's on the left, the relay's on the right, only where they differ.
TEAMFIX = {"NFL": {"LAR": "LA", "WSH": "WAS", "JAC": "JAX", "LVR": "LV"},
           "NBA": {"WAS": "WSH", "GSW": "GS", "NOP": "NO", "NYK": "NY", "SAS": "SA", "UTA": "UTAH", "PHO": "PHX", "BRK": "BKN", "CHO": "CHA"},
           "CBB": {}}
# NFL team code to the last word of the team's name, for "ATL Defense" and "Atlanta Falcons Defense".
NFL_NICK = {"ARI": "cardinals", "ATL": "falcons", "BAL": "ravens", "BUF": "bills", "CAR": "panthers", "CHI": "bears", "CIN": "bengals",
            "CLE": "browns", "DAL": "cowboys", "DEN": "broncos", "DET": "lions", "GB": "packers", "HOU": "texans", "IND": "colts",
            "JAX": "jaguars", "KC": "chiefs", "LA": "rams", "LAC": "chargers", "LV": "raiders", "MIA": "dolphins", "MIN": "vikings",
            "NE": "patriots", "NO": "saints", "NYG": "giants", "NYJ": "jets", "PHI": "eagles", "PIT": "steelers", "SEA": "seahawks",
            "SF": "49ers", "TB": "buccaneers", "TEN": "titans", "WAS": "commanders"}
# First names that are the same man where neither is the start of the other. Pairs where one starts the other
# (Cam and Cameron, Pat and Patrick) need no entry.
NICK = {frozenset(x) for x in (("kenny", "kenneth"), ("reggie", "reginald"), ("mike", "michael"), ("nick", "nicholas"), ("bobby", "robert"),
                               ("rob", "robert"), ("bill", "william"), ("billy", "william"), ("tony", "anthony"), ("dave", "david"),
                               ("joe", "joseph"), ("joey", "joseph"), ("nate", "nathan"), ("nate", "nathaniel"), ("drew", "andrew"),
                               ("andy", "andrew"), ("tom", "thomas"), ("tommy", "thomas"), ("jim", "james"), ("jimmy", "james"),
                               ("johnny", "john"), ("jon", "jonathan"), ("matty", "matthew"), ("danny", "daniel"), ("ronnie", "ronald"),
                               ("ricky", "richard"), ("rich", "richard"), ("eddie", "edward"), ("ed", "edward"), ("teddy", "theodore"),
                               ("freddie", "frederick"), ("vinny", "vincent"), ("manny", "emmanuel"), ("zeke", "ezekiel"), ("gabe", "gabriel"),
                               ("mo", "mohamed"), ("mo", "moritz"), ("herb", "herbert"), ("larry", "lawrence"), ("jake", "jacob"),
                               ("ty", "tyrese"), ("trey", "tre"), ("demario", "mario"))}
# One-off spellings no rule can reach. Keys are name keys (nkey): BestBook's on the left, the relay's on the right.
ALIAS = {"NFL": {"kevin concepcion": "kc concepcion", "chigoziem okonokwo": "chig okonkwo"}, "NBA": {}, "CBB": {}}

errors, notes = [], []
reqs = 0
POOL, RES, NEW, RENAMED = {}, {}, {}, {}


def nkey(s):
    """The name key. Must stay the same as common.norm, which the desk uses to match a book's name to a player."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z ]", "", s.replace("-", " "))
    return " ".join(t for t in s.split() if t not in ("jr", "sr", "ii", "iii", "iv", "v"))


def load_pool(lg, today):
    """Every spelling the relay's files have used in the last three weeks: {name key: [most common spelling, teams he was listed with]}."""
    pool = {}
    cut = (today - datetime.timedelta(days=POOL_DAYS)).isoformat()
    for sub in ["lines"] + (["cprops"] if lg == "CBB" else []):
        d = os.path.join(RELAY, sub)
        if not os.path.isdir(d):
            continue
        for f in sorted(os.listdir(d)):
            if not (f.startswith(lg + "_") and f.endswith(".txt.enc")) or f[len(lg) + 1:][:10] < cut:
                continue
            try:
                text = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-pass", "env:RELAY_PASS",
                                       "-in", os.path.join(d, f)], capture_output=True, check=True).stdout.decode("utf8", "replace")
            except Exception:
                continue
            teams = set()
            for row in text.split("\n"):
                if row.startswith("# game: "):
                    teams = {t.strip() for t in row[8:].split(" @ ")}
                    continue
                c = row.split("|")
                if len(c) < 6 or not c[1].startswith("player_") or not c[2].strip():
                    continue
                e = pool.setdefault(nkey(c[2]), [{}, set()])
                e[0][c[2].strip()] = e[0].get(c[2].strip(), 0) + 1
                e[1] |= teams
    return {k: [max(v[0], key=lambda n: (v[0][n], n)), v[1]] for k, v in pool.items() if k}


def same_first(a, b):
    if a == b:
        return False
    lo, hi = sorted((a, b), key=len)
    return (len(lo) >= 3 and hi.startswith(lo)) or frozenset((a, b)) in NICK


def resolve(lg, raw, teams):
    """How a player is written in the trail. teams is the two relay team codes of the game he is listed in.
    1. The relay has used this name (same key, so Jr., Sr., III, dots and apostrophes do not matter): the relay's spelling.
    2. A one-off in ALIAS.
    3. Same last name, a first name that is a short or long form of the other (Cam, Cameron; Kenny, Kenneth), listed by the
       relay with one of these two teams, and exactly one such player: the relay's spelling.
    4. A team defense: the relay's "<City Team> Defense".
    Anything else keeps BestBook's spelling and is counted as new. A wrong match is worse than a missed one, so 3 never guesses."""
    ck = (raw, tuple(sorted(teams)))
    hit = RES.setdefault(lg, {}).get(ck)
    if hit:
        return hit
    pool = POOL.get(lg) or {}
    # v4.18.1: one feed lists college players as "Burton, Markus". Turn that into "Markus Burton" before anything else, so
    # the name lines up with the relay's and is readable even when the relay has never listed him.
    flipped = None
    if raw.count(",") == 1:
        last, first = [x.strip() for x in raw.split(",")]
        if last and first and nkey(first) not in ("jr", "sr", "ii", "iii", "iv", "v", ""):
            flipped = f"{first} {last}"
    k = nkey(flipped or raw)
    out = None
    if k in pool:
        out = pool[k][0]
    elif ALIAS[lg].get(k) in pool:
        out = pool[ALIAS[lg][k]][0]
    elif lg == "NFL" and k.endswith(" defense") and len(k.split()) == 2:
        nick = NFL_NICK.get(TEAMFIX["NFL"].get(k.split()[0].upper(), k.split()[0].upper()))
        c = [x for x in pool if nick and x.endswith(" " + nkey(nick) + " defense")]      # nkey: "49ers" is "ers" in a name key
        out = pool[c[0]][0] if len(c) == 1 else None
    else:
        t = k.split()
        if len(t) >= 2:
            c = [x for x in pool if x.split()[1:] == t[1:] and same_first(t[0], x.split()[0]) and (pool[x][1] & set(teams))]
            out = pool[c[0]][0] if len(c) == 1 else None
    if out is None:
        out = flipped or raw
        NEW.setdefault(lg, set()).add(out)
        if flipped:
            RENAMED.setdefault(lg, {})[raw] = out
    elif out != raw:
        RENAMED.setdefault(lg, {})[raw] = out
    RES[lg][ck] = out
    return out


def now_et():
    return datetime.datetime.now(ET)


def get(path, params=None, tries=4):
    """JSON from the API. Errors carry the status and the API's own message, never the key."""
    global reqs
    url = API + path + ("?" + urllib.parse.urlencode(params) if params else "")
    last = "no answer"
    for n in range(tries):
        req = urllib.request.Request(url, headers={"X-API-Key": KEY, "User-Agent": "fair-line-trail", "Accept": "application/json"})
        reqs += 1
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf8", "replace")[:200].replace(KEY, "***") if KEY else ""
            last = f"HTTP {e.code} {body}".strip()
            if e.code == 429:
                try:
                    wait = min(30.0, float(e.headers.get("Retry-After") or 2))
                except ValueError:
                    wait = 2.0
                time.sleep(wait)
                continue
            if e.code in (500, 502, 503, 504):
                time.sleep(3 + 2 * n)
                continue
            raise RuntimeError(last) from None
        except Exception as e:
            last = type(e).__name__
            time.sleep(2 + 2 * n)
    raise RuntimeError(last)


def items(j, *names):
    """The list inside an answer, whether the answer is the list itself or an object that wraps it."""
    if isinstance(j, list):
        return j
    if isinstance(j, dict):
        for k in names + ("data", "items", "results"):
            if isinstance(j.get(k), list):
                return j[k]
        for v in j.values():
            if isinstance(v, list):
                return v
    return []


def league_ids():
    """Fair Line's league names to BestBook's ids, read from /v1/leagues."""
    out = {}
    for row in items(get("/v1/leagues"), "leagues"):
        if not isinstance(row, dict):
            continue
        lid = str(row.get("id") or "")
        text = (lid + " " + str(row.get("name") or "")).lower()
        for lg, words in LG_WORDS.items():
            if lg in out:
                continue
            if lid.lower() in words or any(w in text for w in words if " " in w):
                out[lg] = lid
    return out


def start_of(ev):
    s = ev.get("start")
    if not s:
        return None
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(UTC)
    except ValueError:
        return None


def wanted(lg, evs, now):
    """Games that have not started and start within the league's window, soonest first."""
    out = []
    for ev in evs:
        if not isinstance(ev, dict) or not ev.get("id"):
            continue
        st = start_of(ev)
        if st is None:
            # No start time posted: keep it only if its game day is today or tomorrow (US Eastern).
            d = str(ev.get("date") or "")
            today = now.astimezone(ET).date()
            if d not in (today.isoformat(), (today + datetime.timedelta(days=1)).isoformat()):
                continue
            out.append((datetime.datetime.max.replace(tzinfo=UTC), ev))
            continue
        if now < st <= now + datetime.timedelta(hours=AHEAD_H[lg]):
            out.append((st, ev))
    out.sort(key=lambda x: x[0])
    return out


def team(t):
    if isinstance(t, dict):
        return str(t.get("id") or t.get("name") or "?")
    return str(t or "?")


def num(x):
    if x is None or isinstance(x, bool):
        return ""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return ""
    if not math.isfinite(v):
        return ""
    return str(int(v)) if v == int(v) else str(v)


def price(x):
    """American odds as text. Empty for anything that is not a real price (missing, not a number, infinite, between -100 and 100)."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return ""
    if isinstance(x, bool) or not math.isfinite(v) or -100 < v < 100:
        return ""
    return str(int(round(v)))


def clean(s):
    return str(s or "").replace("|", "/").replace("\n", " ").strip()


def board(lg, j, teams=()):
    """One game's answer as {key: (yes, no, since)}. key is book|market|subject|line. Full game only, known books and markets only.
    Also returns the names it rewrote, {BestBook's spelling: written as}."""
    out, names = {}, {}
    types = dict(GAME)
    types.update(PROP[lg])
    for ln in items(j, "lines"):
        if not isinstance(ln, dict) or ln.get("type") not in types:
            continue
        if str(ln.get("period") or "full") != "full":
            continue
        mk = types[ln["type"]]
        pl = ln.get("player")
        if ln["type"] in GAME:
            subject = clean(fix_team(lg, ln.get("team"))) if ln["type"] == "spread" and ln.get("team") else "-"
        else:
            rawname = clean(pl.get("name") if isinstance(pl, dict) else pl)
            if not rawname:
                continue
            subject = clean(resolve(lg, rawname, teams))
            if subject != rawname:
                names[rawname] = subject
        line = num(ln.get("line"))
        for p in ln.get("prices") or []:
            if not isinstance(p, dict) or p.get("book") not in BOOK or p.get("side") not in ("yes", "no"):
                continue
            a = price(p.get("american"))
            if not a:
                continue        # v4.16.3: an entry with no usable price never wipes one already read
            k = f"{BOOK[p['book']]}|{mk}|{subject}|{line}"
            y, n, s = out.get(k, ("", "", 0))
            # v4.16.3: if a book or exchange lists the same side more than once (several depths), keep the best price for the bettor.
            cur = y if p["side"] == "yes" else n
            if cur and int(cur) >= int(a):
                continue
            try:
                v = float(p.get("since") or 0)
                s = max(s, int(v / 1000 if v > 1e11 else v))      # milliseconds as documented; seconds are taken as they are
            except (TypeError, ValueError, OverflowError):
                pass
            out[k] = (a, n, s) if p["side"] == "yes" else (y, a, s)
    return {k: v for k, v in out.items() if v[0] or v[1]}, names


def fix_team(lg, t):
    """A team code the way the relay writes it (LA, not LAR). Anything that is not a known code passes through unchanged."""
    c = team(t)
    return TEAMFIX[lg].get(c.upper(), c)


def game_teams(lg, ev):
    return tuple(fix_team(lg, ev.get(x)).upper() for x in ("away", "home"))


def pull_game(lg, ev):
    """Prices for one game. Asks for only the books and markets Fair Line tracks; if the API refuses the filter, asks for everything."""
    types = ",".join(list(GAME) + list(PROP[lg]))
    path = "/v1/events/" + urllib.parse.quote(str(ev["id"]), safe=":") + "/lines"
    try:
        return board(lg, get(path, {"types": types, "books": ",".join(BOOK)}), game_teams(lg, ev))
    except RuntimeError as x:
        if not str(x).startswith(("HTTP 400", "HTTP 422")):
            raise
    return board(lg, get(path), game_teams(lg, ev))


def trail_dir():
    return os.path.join(OUT, "data", "trail")


def decrypt(path):
    r = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-pass", "env:RELAY_PASS",
                        "-in", path], capture_output=True, check=True)
    return gzip.decompress(r.stdout).decode("utf8")


def apply(state, text):
    """Apply one trail file to state, {game id: {key: (yes, no, since)}}."""
    gid = None
    full = " full" in text.split("\n", 1)[0]
    if full:
        state.clear()
    for row in text.split("\n")[1:]:
        if row.startswith("# game: "):
            gid = row.split(" | ")[1] if " | " in row else row[8:]
            state.setdefault(gid, {})
            continue
        if not row or row.startswith("#") or gid is None:
            continue
        c = row.split("|")
        if len(c) != 7:
            continue
        k = "|".join(c[:4])
        if not c[4] and not c[5]:
            state[gid].pop(k, None)
        else:
            state[gid][k] = (c[4], c[5], int(c[6] or 0))
    return state


def replay(lg, day, upto=None):
    """The board for a league as the day's files leave it. upto is an HHMMSS string to stop at, for looking back."""
    state = {}
    d = trail_dir()
    if not os.path.isdir(d):
        return state
    for f in sorted(os.listdir(d)):
        if not (f.startswith(f"{lg}_{day}_") and f.endswith(".txt.gz.enc")):
            continue
        if upto and f[len(lg) + len(day) + 2:][:6] > upto:
            break
        try:
            apply(state, decrypt(os.path.join(d, f)))
        except Exception as x:
            notes.append(f"{lg}: could not read {f} ({type(x).__name__}); the next pull is saved in full")
            return {}
    return state


def save(lg, now, kind, games, rows):
    """Write one trail file. The readable copy and the half-made encrypted copy both live in a temporary folder outside the
    repository; the finished encrypted file is moved in only after the encrypt step succeeds (v4.16.2, v4.16.3). So a failure
    can leave neither a readable file nor a broken one where the next save would pick it up."""
    os.makedirs(trail_dir(), exist_ok=True)
    name = f"{lg}_{now:%Y-%m-%d}_{now:%H%M%S}.txt.gz"
    head = f"# bestbook trail {lg} pulled {now:%Y-%m-%d %H:%M:%S} ET, {kind}\nbook|market|subject|line|yes|no|since"
    body = []
    for gid, label, st, rs, names in games:
        if rs:
            body += [f"# game: {label} | {gid} | {st}"] + [f"# name: {a} => {b}" for a, b in sorted(names.items())] + rs
    tmp = tempfile.mkdtemp(prefix="bbtrail_")
    try:
        p = os.path.join(tmp, name)
        with gzip.open(p, "wt", encoding="utf8", compresslevel=9) as f:
            f.write(head + "\n" + "\n".join(body) + "\n")
        subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-salt", "-pass", "env:RELAY_PASS",
                        "-in", p, "-out", p + ".enc"], check=True)
        if os.path.getsize(p + ".enc") < 32:
            raise RuntimeError("encrypted file is empty")
        shutil.move(p + ".enc", os.path.join(trail_dir(), name + ".enc"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return name + ".enc", rows


def pull_league(lg, lid, state, st_day):
    """One pull for one league. Returns the start times of the games on the board, for the pull just before each start."""
    now_u = datetime.datetime.now(UTC)
    now = now_u.astimezone(ET)
    day = now.strftime("%Y-%m-%d")
    try:
        evs = wanted(lg, items(get("/v1/events", {"league": lid}), "events"), now_u)
    except RuntimeError as x:
        errors.append(f"{lg} games: {x}")
        return []
    if state.get("day") != day:
        try:
            POOL[lg] = load_pool(lg, now.date())      # once a day: the relay's spellings, for resolve()
        except Exception as x:
            POOL[lg] = {}
            notes.append(f"{lg}: the relay's names could not be read ({type(x).__name__}); BestBook's spellings are kept")
        RES.pop(lg, None); NEW.pop(lg, None); RENAMED.pop(lg, None)
        state.clear()
        state.update(day=day, games=replay(lg, day), first=not os.path.isdir(trail_dir()) or not any(
            f.startswith(f"{lg}_{day}_") for f in os.listdir(trail_dir())))
    old = state["games"]
    kind = "full" if state.get("first") or not old else "delta"
    new, out, books, changed, total, failed = {}, [], {}, 0, 0, 0
    for st, ev in evs:
        gid = str(ev["id"])
        label = f"{clean(fix_team(lg, ev.get('away')))} @ {clean(fix_team(lg, ev.get('home')))}"
        when = st.astimezone(ET).strftime("%Y-%m-%d %H:%M ET") if st.year < 9000 else str(ev.get("date") or "")
        try:
            b, names = pull_game(lg, ev)
        except RuntimeError as x:
            failed += 1
            if failed <= 3:
                errors.append(f"{lg} {label}: {x}")
            if gid in old:
                new[gid] = old[gid]      # keep the last board for this game, so a failed call is not read as every line coming down
            continue
        new[gid] = b
        total += len(b)
        prev = {} if kind == "full" else old.get(gid, {})
        rs = []
        for k in sorted(b):
            if kind == "full" or prev.get(k, ("", ""))[:2] != b[k][:2]:
                rs.append(f"{k}|{b[k][0]}|{b[k][1]}|{b[k][2]}")
                books[k.split("|", 1)[0]] = books.get(k.split("|", 1)[0], 0) + 1
        for k in sorted(prev):
            if k not in b:
                rs.append(f"{k}|||0")
        changed += len(rs)
        out.append((gid, label, when, rs, {a: w for a, w in names.items() if any(f"|{w}|" in r for r in rs)}))
    if failed > 3:
        errors.append(f"{lg}: {failed} games failed on this pull")
    info = dict(et=now.strftime("%Y-%m-%d %H:%M:%S"), kind=kind, games=len(evs), on_board=total, changed=changed, books=books, file=None)
    # Names: how many spellings the relay's files know, how many of BestBook's were rewritten to match, and the players the
    # relay's files have not listed in three weeks (kept as BestBook spells them).
    unseen = sorted(NEW.get(lg, ()))
    info["names"] = dict(relay_known=len(POOL.get(lg) or {}), rewritten=len(RENAMED.get(lg, {})), new=len(unseen), new_list=unseen[:60])
    if changed or (kind == "full" and total):
        info["file"], _ = save(lg, now, kind, out, changed)
        state["first"] = False
    state["games"] = new
    d = st_day.setdefault(lg, dict(pulls=0, files=0, changed=0))
    d["pulls"] += 1
    d["files"] += 1 if info["file"] else 0
    d["changed"] += changed
    d["last"] = info
    print(f"trail {lg} {kind}: {len(evs)} games, {total} prices on the board, {changed} saved"
          + (f", {failed} games failed" if failed else "")
          + f" | names: {len(RENAMED.get(lg, {}))} rewritten to the relay's spelling, {len(unseen)} not in the relay's files")
    return [st for st, _ in evs if st.year < 9000]


def git(*a, check=True):
    return subprocess.run(["git", "-C", OUT] + list(a), check=check, capture_output=True, text=True)


PUSH_FAILS = []      # kept for the whole run; errors[] is cleared every pull


def push(msg):
    """Save to the bb-trail branch. Returns True when the branch on GitHub has this run's files.
    v4.16.3: if the push is refused, bring in whatever is on the branch and try again; a failure is remembered for the
    whole run, written to bb_status.json, and turns the run red if the last save of the run did not go through."""
    if not PUSH:
        return True
    git("add", "-A", ".")
    if git("diff", "--cached", "--quiet", check=False).returncode != 0:
        git("commit", "-q", "-m", msg)
    r = None
    for n in range(4):
        r = git("push", "-q", "origin", "HEAD:bb-trail", check=False)
        if r.returncode == 0:
            return True
        time.sleep(3 + 3 * n)
        if git("fetch", "-q", "--depth", "50", "origin", "bb-trail", check=False).returncode == 0:
            if git("rebase", "-q", "FETCH_HEAD", check=False).returncode != 0:
                git("rebase", "--abort", check=False)
    why = (r.stderr or "").strip()[-160:] if r is not None else ""
    PUSH_FAILS.append(f"{now_et():%H:%M} ET: {why or 'push refused'}")
    errors.append("could not save to the bb-trail branch: " + why)
    return False


def write_status(st_day, started):
    now = now_et()
    st = dict(updated_utc=datetime.datetime.now(UTC).strftime("%Y-%m-%d %H:%M"), et=now.strftime("%Y-%m-%d %H:%M"),
              run_started_et=started.strftime("%Y-%m-%d %H:%M"), requests=reqs, every_minutes=EVERY, run_minutes=MINUTES,
              leagues=st_day, errors=errors[-20:], notes=notes[-20:], save_failures=PUSH_FAILS[-10:])
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "bb_status.json"), "w", encoding="utf8") as f:
        json.dump(st, f, indent=1)


def main():
    started = now_et()
    st_day = {}
    if not KEY or not PASS:
        errors.append("BESTBOOK_KEY is not set in the repository's Actions secrets" if not KEY else "RELAY_PASS is not set")
        print("TRAIL NOT STARTED:", errors[-1])
        write_status(st_day, started)
        push("trail not started")
        sys.exit(1)
    try:
        ids = league_ids()
    except RuntimeError as x:
        errors.append(f"leagues: {x}")
        print("TRAIL FAILED: could not reach BestBook:", x)
        write_status(st_day, started)
        push("trail failed")
        sys.exit(1)
    missing = [lg for lg in LEAGUES if lg not in ids]
    if missing:
        notes.append("BestBook lists no league for: " + ", ".join(missing))
    print("leagues:", ", ".join(f"{lg}={ids[lg]}" for lg in LEAGUES if lg in ids) or "none")
    states = {lg: {} for lg in LEAGUES}
    end = time.time() + MINUTES * 60
    done_pre = set()
    good = 0
    saved = True
    while True:
        t0 = time.time()
        del errors[:]
        starts = []
        for lg in LEAGUES:
            if lg in ids:
                try:
                    starts += pull_league(lg, ids[lg], states[lg], st_day)
                except Exception as x:      # one league failing must not stop the others or the run
                    errors.append(f"{lg}: {type(x).__name__} {str(x)[:120]}")
        good += 0 if errors else 1
        write_status(st_day, started)
        saved = push(f"trail {now_et():%Y-%m-%d %H:%M} ET")
        if not saved:
            print("SAVE FAILED: this pull is not on the bb-trail branch yet; the next pull tries again with everything")
        for x in errors:
            print(" -", x)
        nxt = t0 + EVERY * 60
        # One extra pull about two minutes before each start time, so the last price saved is close to the closing price.
        for st in sorted(set(starts)):
            pre = st.timestamp() - 120
            if time.time() + 45 < pre < nxt - 45 and pre not in done_pre:
                done_pre.add(pre)
                nxt = pre
                break
        if nxt > end:
            break
        time.sleep(max(1.0, nxt - time.time()))
    print(f"trail done: {reqs} requests, {sum(d['pulls'] for d in st_day.values())} league pulls, "
          f"{sum(d['files'] for d in st_day.values())} files, {sum(d['changed'] for d in st_day.values())} price changes saved")
    if not saved:      # one more try, so a blip on the very last pull does not lose it
        write_status(st_day, started)
        saved = push(f"trail {now_et():%Y-%m-%d %H:%M} ET (final)")
    if not saved:
        print("TRAIL FAILED: the last save did not reach the bb-trail branch")
        sys.exit(1)
    # Red when no pull in the whole run came back clean, or when the last save failed (above). One bad pull among good ones
    # is in bb_status.json, not a failed run.
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    main()
