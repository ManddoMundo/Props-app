#!/usr/bin/env python3
"""v4.19.0 Final scores straight from ESPN's scoreboard, for game picks and college paper picks whose game is over
but is not in the season files yet.

Why: NBA tickets have been graded from ESPN's own box score since v4.18.0 (espn_box.py). Two other records still waited
on files that are rebuilt on someone else's clock:
  - NBA game picks (out/gpicks.json) wait for data/nba_pb_<season>.parquet, rebuilt once each morning.
  - College paper picks (out/cbb/paper.json) wait for data/cbb_sched_<season>.parquet, which has run a day or more
    behind: at 10:30 PM on Dec 3, 2026 all 59 college games of Dec 2 were still open.
Both records already carry ESPN's game number (and the college one ESPN's team numbers), so a final score can be read
from ESPN's scoreboard for that day with no name matching.

What it does, once per run (run.sh calls it after espn_box.py, before anything is graded):
  1. Lists the games that still need a final: open NBA game picks and open college paper games of the last few days.
     Games the season file already has as finished are left to the file.
  2. Proves the feed first, league by league: reads ESPN's scoreboard for the newest day the season file has finished
     games for, and compares every game both have. NBA: every score must match. College: at most one game may differ
     and at least five must be compared. If the proof fails, nothing from ESPN is used for that league on this run.
  3. Reads the scoreboard for each day that has a needed game. A game is accepted only when ALL of these hold:
       - ESPN's own status says the game is over (completed, state "post");
       - there are exactly two teams, one home and one away, each with a whole-number score;
       - the two scores are not equal and both are at least 20 (a basketball final).
     Anything else (in progress, postponed, a layout change) is refused and the game waits.
  4. Saves the accepted finals in out/espn_scores.json. daily.cmd_gpicks and cbb.paper_grade use them only for games
     the season file does not have as finished. The file always wins where it has the game. When the file catches up
     the two are compared once and the log says whether they agree.

It never prices, picks or stakes, and it never changes a pick that is already graded. Any failure here leaves grading
exactly as it was (the files).
Run: python3 espn_scores.py          (the daily step)
     python3 espn_scores.py show     (what is on file)"""
import datetime, glob, json, os, sys, time, urllib.request

P = os.environ.get("FL_ROOT", "/home/claude/props/")
O, DATA = P + "out/", P + "data/"
CACHE = O + "espn_scores.json"
PATHS = {"NBA": "basketball/nba", "CBB": "basketball/mens-college-basketball"}
URL = "https://site.api.espn.com/apis/site/v2/sports/{}/scoreboard?dates={}&limit=500{}"
LOOK_BACK = 5            # days back an open pick is still worth asking about
KEEP_DAYS = 12           # days an accepted final stays in the cache
MAX_DAYS = 8             # most scoreboard days asked for in one run, per league
PROOF_MIN = {"NBA": 1, "CBB": 5}      # games that must be compared before the feed is trusted
PROOF_MISS = {"NBA": 0, "CBB": 1}     # games that may differ (a late score correction in a small-college game)
MIN_SCORE = 20


def parse_board(js):
    """({game id: {h, a, hs, as}} for finished games, {game id: why} for the rest) from one scoreboard answer."""
    done, wait = {}, {}
    for ev in (js or {}).get("events") or []:
        gid = str(ev.get("id") or "")
        if not gid:
            continue
        try:
            comp = (ev.get("competitions") or [])[0]
            st = (comp.get("status") or ev.get("status") or {}).get("type") or {}
            if st.get("completed") is not True or st.get("state") != "post":
                wait[gid] = "not final yet (" + str(st.get("detail") or st.get("description") or st.get("name") or "no status") + ")"
                continue
            side = {}
            for c in comp.get("competitors") or []:
                side[str(c.get("homeAway"))] = (int(str((c.get("team") or {}).get("id") or c.get("id"))), int(str(c.get("score"))))
            if set(side) != {"home", "away"} or len(comp.get("competitors") or []) != 2:
                wait[gid] = "not one home team and one away team"
                continue
            (h, hs), (a, as_) = side["home"], side["away"]
            if hs == as_ or min(hs, as_) < MIN_SCORE:
                wait[gid] = f"not a basketball final ({as_}-{hs})"
                continue
            done[gid] = dict(h=h, a=a, hs=hs, **{"as": as_})
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e:
            wait[gid] = f"could not be read ({type(e).__name__})"
    return done, wait


def fetch(lg, day):
    url = URL.format(PATHS[lg], day.replace("-", ""), "&groups=50" if lg == "CBB" else "")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    last = None
    for i in range(2):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)
        except Exception as e:      # one more try, a few seconds later
            last = e; time.sleep(3)
    raise RuntimeError(f"{type(last).__name__}: {last}")


def file_finals(lg):
    """{game id: {hs, as, day}} for games the season file has as finished."""
    import pandas as pd
    out = {}
    if lg == "NBA":
        f = sorted(glob.glob(DATA + "nba_pb_*.parquet"))[-1]
        b = pd.read_parquet(f, columns=["game_id", "game_date", "home_away", "team_score", "opponent_team_score"]).drop_duplicates(["game_id", "home_away"])
        b = b[(b.home_away == "home") & b.team_score.notna() & b.opponent_team_score.notna()]
        for g, d, hs, as_ in zip(b.game_id.astype("int64").astype(str), b.game_date.astype(str), b.team_score, b.opponent_team_score):
            out[g] = dict(hs=int(hs), day=d[:10], **{"as": int(as_)})
    else:
        f = sorted(glob.glob(DATA + "cbb_sched_*.parquet"))[-1]
        s = pd.read_parquet(f, columns=["game_id", "game_date", "status_type_completed", "home_score", "away_score"]).drop_duplicates("game_id")
        s = s[s.status_type_completed == True]
        hs = pd.to_numeric(s.home_score, errors="coerce"); as_ = pd.to_numeric(s.away_score, errors="coerce")
        for g, d, x, y in zip(s.game_id.astype("int64").astype(str), s.game_date.astype(str), hs, as_):
            if x == x and y == y:
                out[g] = dict(hs=int(x), day=d[:10], **{"as": int(y)})
    return out


def load(name, default):
    try:
        return json.load(open(O + name))
    except Exception:
        return default


def wanted(today):
    """{league: {game id: day}} for open picks of the last few days. A game dated after today cannot be over."""
    lo = (today - datetime.timedelta(days=LOOK_BACK)).isoformat(); hi = today.isoformat()
    need = {"NBA": {}, "CBB": {}}
    for x in load("gpicks.json", []):
        if isinstance(x, dict) and x.get("lg") == "NBA" and x.get("status") == "open" and lo <= str(x.get("date", "")) <= hi:
            need["NBA"][str(x["id"])] = str(x["date"])
    for k, e in ((load("cbb/paper.json", {}) or {}).get("games") or {}).items():
        if isinstance(e, dict) and e.get("status") == "open" and lo <= str(e.get("date", "")) <= hi:
            need["CBB"][str(k)] = str(e["date"])
    return need


def prove(lg, have, get=fetch):
    """True when ESPN's scoreboard and the season file agree on the newest finished day the file has. Prints the result."""
    days = sorted({e["day"] for e in have.values()})
    for day in reversed(days[-3:]):      # the newest day, then the one before if the newest is too thin to prove anything
        try:
            done, _ = parse_board(get(lg, day))
        except Exception as e:
            print(f"espn scores: {lg} ESPN could not be reached for the check day ({e}), grading waits for the season file")
            return False
        both = [g for g in done if g in have]
        if len(both) < PROOF_MIN[lg]:
            continue
        diff = [g for g in both if (done[g]["hs"], done[g]["as"]) != (have[g]["hs"], have[g]["as"])]
        ok = len(diff) <= PROOF_MISS[lg]
        print(f"espn scores: {lg} check day {day}, ESPN and the season file agree on {len(both) - len(diff)} of {len(both)} finals" +
              ("" if ok else f": ESPN CHECK FAILED (games {', '.join(diff[:5])}), nothing from ESPN is used for {lg} on this run"))
        return ok
    print(f"espn scores: {lg} the season file has no finished day to prove the feed against, nothing from ESPN is used for {lg} on this run")
    return False


def keep(C, now):
    C["updated"] = now.strftime("%Y-%m-%d %H:%M UTC")
    os.makedirs(O, exist_ok=True)
    with open(CACHE + ".tmp", "w") as f:
        json.dump(C, f)
    os.replace(CACHE + ".tmp", CACHE)


def main(get=fetch, now=None):
    now = now or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    today = (now - datetime.timedelta(hours=5)).date()      # Eastern, near enough for a list of days
    C = load("espn_scores.json", {})
    C = C if isinstance(C, dict) else {}
    need = wanted(today)
    for lg in ("NBA", "CBB"):
        G = C.setdefault(lg, {})
        try:
            have = file_finals(lg)
        except Exception as e:
            print(f"espn scores: {lg} season file could not be read, nothing from ESPN is used for {lg} on this run:", e)
            continue
        for g, e in G.items():      # games the file now has: compare once, then they are the file's
            if g in have and not e.get("checked"):
                same = (e["hs"], e["as"]) == (have[g]["hs"], have[g]["as"]); e["checked"] = True; e["agrees"] = same
                print(f"espn scores: {lg} game {g} is now in the season file, " + ("the two agree" if same else
                      f"THEY DIFFER: ESPN {e['as']}-{e['hs']}, file {have[g]['as']}-{have[g]['hs']}"))
        cut = (now - datetime.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
        G = C[lg] = {g: e for g, e in G.items() if str(e.get("at", ""))[:10] >= cut}
        ask = {g: d for g, d in need[lg].items() if g not in have and g not in G}
        if not ask:
            print(f"espn scores: {lg} nothing to ask for ({sum(1 for g in G if g not in have)} finals on file ahead of the season file)")
            continue
        if not prove(lg, have, get):
            continue
        got = 0; waits = {}; days = sorted(set(ask.values()))[-MAX_DAYS:]
        for day in days:
            try:
                done, wait = parse_board(get(lg, day))
            except Exception as e:
                print(f"espn scores: {lg} {day} not fetched ({e})"); continue
            for g in [g for g, d in ask.items() if d == day]:
                if g in done:
                    G[g] = dict(done[g], day=day, at=now.strftime("%Y-%m-%d %H:%M UTC")); got += 1
                else:
                    w = wait.get(g, "not on ESPN's scoreboard for that day"); waits[w.split(" (")[0]] = waits.get(w.split(" (")[0], 0) + 1
        print(f"espn scores: {lg} {len(ask)} games asked for over {len(days)} days, {got} final and on file, {sum(waits.values())} waiting" +
              ("" if not waits else ": " + "; ".join(f"{n} {w}" for w, n in sorted(waits.items(), key=lambda x: -x[1]))))
        keep(C, now)      # v4.33.0: saved after each league, so a slow second league cannot lose the first one's finals
    keep(C, now)


def finals(lg):
    """{game id: {h, a, hs, as}} on file for a league. Used by the graders; empty when there is no file."""
    C = load("espn_scores.json", {})
    G = C.get(lg) if isinstance(C, dict) else None
    return G if isinstance(G, dict) else {}


def show():
    C = load("espn_scores.json", {})
    print(f"espn scores cache, updated {C.get('updated', 'never')}")
    for lg in ("NBA", "CBB"):
        G = C.get(lg) or {}
        print(f"  {lg}: {len(G)} finals")
        for g, e in sorted(G.items())[-12:]:
            print(f"    {g}  {e.get('day')}  away {e['as']}, home {e['hs']}  saved {e.get('at')}" +
                  ("" if not e.get("checked") else ("  agrees with the file" if e.get("agrees") else "  DIFFERS from the file")))


if __name__ == "__main__":
    show() if sys.argv[1:2] == ["show"] else main()
