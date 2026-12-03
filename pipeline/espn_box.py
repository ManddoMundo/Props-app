#!/usr/bin/env python3
"""v4.18.0 ESPN's own box score for NBA games the season file does not have yet, so last night's tickets can be graded
at the first run of the morning instead of waiting for the file.

Why: tickets and the audit are graded from data/nba_pb_<season>.parquet (sportsdataverse's copy of ESPN's box scores).
That copy is rebuilt once each morning, usually between 7:30 and 9:00 AM Eastern and sometimes later, so the 7:10 AM
run found nothing to grade. The tickets already carry ESPN's game id and ESPN's player id, so the same numbers can be
read from ESPN's game summary with no name matching.

What it does, once per run (run.sh calls it just before `daily.py grade`):
  1. Lists the NBA games that still need a result: open tickets, scratched tickets not yet confirmed, and priced sides
     of the last few days that the audit has not graded. Games already whole in the season file are left to the file.
  2. Proves the feed first: reads ESPN's summary for the newest game the file already has and compares every player.
     If the two do not agree, nothing from ESPN is used on this run.
  3. Reads each needed game. A game is accepted only when ALL of these hold:
       - ESPN's own status says the game is over (completed, state "post");
       - both teams have a player table with the MIN, PTS, REB, AST and 3PT columns;
       - each team's player points add up to that team's final score in the same answer;
       - at least 16 players have minutes (the rule daily.py already uses for a finished game).
     Anything else (still in progress, a frozen or partial table, a layout change) is refused and the game waits.
  4. Saves the accepted games in out/espn_box.json. daily.nba_box() adds them for games the file does not have.
     The season file always wins where it has the game. When the file catches up, the two are compared and the
     log says whether they agree.

It never prices, picks, stakes or changes a graded ticket. Any failure here leaves grading exactly as it was (the file).
Run: python3 espn_box.py            (the daily step)
     python3 espn_box.py show       (what is on file)"""
import datetime, glob, json, os, sys, time, urllib.request

P = "/home/claude/props/"
O, DATA = P + "out/", P + "data/"
CACHE = O + "espn_box.json"
URL = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event={}"
COLS = ("MIN", "PTS", "REB", "AST", "3PT")
MIN_PLAYED = 16          # players with minutes before a game counts as finished (same as daily.nba_box)
MAX_GAMES = 24           # most games asked for in one run
LOOK_BACK = 5            # days back a ticket or priced side is still worth asking about
KEEP_DAYS = 12           # days an accepted game stays in the cache
CHECK_MISS = 1           # players that may differ in the proof game before the feed is refused (a late stat correction)


def pid_key(x):
    """ESPN athlete id as the text the books use ('4431678.0'), without importing the desk."""
    try:
        return str(float(x))
    except (TypeError, ValueError):
        return str(x)


def minutes(s):
    s = str(s).strip()
    if ":" in s:
        a, b = s.split(":", 1)
        return float(a or 0) + float(b or 0) / 60
    return float(s)


def parse(js, gid):
    """(rows, None) for a finished game with a whole box score, else (None, the reason it was refused).
    rows: {athlete id: {min, pts, reb, ast, fg3}} for every player with a stat line."""
    try:
        head = js["header"]
        if str(head.get("id")) != str(gid):
            return None, "the answer is for another game"
        comp = head["competitions"][0]
        st = (comp.get("status") or {}).get("type") or {}
        if st.get("completed") is not True or st.get("state") != "post":
            return None, "not final yet (" + str(st.get("detail") or st.get("description") or st.get("name") or "no status") + ")"
        score = {}
        for c in comp.get("competitors") or []:
            tid = str(c.get("id") or (c.get("team") or {}).get("id"))
            score[tid] = int(str(c.get("score")))
        teams = (js.get("boxscore") or {}).get("players") or []
        if len(teams) != 2 or len(score) != 2:
            return None, "no player table for both teams"
        rows = {}
        for t in teams:
            tid = str((t.get("team") or {}).get("id"))
            if tid not in score:
                return None, "a team in the box score is not in the final score"
            blk = (t.get("statistics") or [{}])[0]
            lab = blk.get("labels") or blk.get("names") or []
            if any(c not in lab for c in COLS):
                return None, "box score layout not recognised"
            ix = {c: lab.index(c) for c in COLS}
            tot = 0
            for a in blk.get("athletes") or []:
                s = a.get("stats") or []
                if a.get("didNotPlay") or not s:
                    continue
                if len(s) != len(lab):
                    return None, "a stat line does not match the columns"
                aid = str((a.get("athlete") or {}).get("id") or "")
                if not aid:
                    return None, "a stat line has no player id"
                r = dict(min=round(minutes(s[ix["MIN"]]), 2), pts=int(s[ix["PTS"]]), reb=int(s[ix["REB"]]), ast=int(s[ix["AST"]]),
                         fg3=int(str(s[ix["3PT"]]).split("-")[0]))
                if min(r.values()) < 0:
                    return None, "a negative number in a stat line"
                rows[aid] = r; tot += r["pts"]
            if tot != score[tid]:
                return None, f"player points ({tot}) do not add up to the final score ({score[tid]})"
        if sum(1 for r in rows.values() if r["min"] > 0) < MIN_PLAYED:
            return None, "fewer than 16 players with minutes"
        return rows, None
    except (KeyError, IndexError, TypeError, ValueError, AttributeError) as e:
        return None, f"could not be read ({type(e).__name__})"


def fetch(gid):
    req = urllib.request.Request(URL.format(gid), headers={"User-Agent": "Mozilla/5.0", "Cache-Control": "no-cache"})
    last = None
    for i in range(2):
        try:
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.load(r)
        except Exception as e:      # one more try, a few seconds later
            last = e; time.sleep(3)
    raise RuntimeError(f"{type(last).__name__}: {last}")


def file_box():
    """({game id: {player key: {pts, reb, ast, fg3}}} for players with minutes, newest whole game id) from the season file."""
    import pandas as pd
    f = sorted(glob.glob(DATA + "nba_pb_*.parquet"))[-1]
    d = pd.read_parquet(f, columns=["game_id", "game_date", "athlete_id", "minutes", "points", "rebounds", "assists", "three_point_field_goals_made"])
    d = d[pd.to_numeric(d.minutes, errors="coerce").fillna(0) > 0]
    gid = d.game_id.astype("int64").astype(str)
    st = d[["points", "rebounds", "assists", "three_point_field_goals_made"]].apply(pd.to_numeric, errors="coerce").fillna(0).astype(int)
    box = {}
    for g, a, pt, rb, ast, f3 in zip(gid, d.athlete_id, st.points, st.rebounds, st.assists, st.three_point_field_goals_made):
        box.setdefault(g, {})[pid_key(a)] = dict(pts=int(pt), reb=int(rb), ast=int(ast), fg3=int(f3))
    whole = {g: v for g, v in box.items() if len(v) >= MIN_PLAYED}
    newest = None
    if whole:
        dd = pd.DataFrame({"g": gid, "d": d.game_date.astype(str)})
        dd = dd[dd.g.isin(whole)].sort_values(["d", "g"])
        newest = dd.g.iloc[-1]
    return whole, newest


def compare(rows, frow):
    """Players that differ between ESPN's rows and the file's rows for one game (both: players with minutes)."""
    e = {pid_key(a): {k: r[k] for k in ("pts", "reb", "ast", "fg3")} for a, r in rows.items() if r["min"] > 0}
    return sorted(k for k in set(e) | set(frow) if e.get(k) != frow.get(k))


def wanted(today, early=False):
    """(NBA game ids that still need a result, ticket games first then newest day first; the set that carry a ticket)."""
    lo = (today - datetime.timedelta(days=LOOK_BACK)).isoformat(); hi = today.isoformat()
    need, tick = {}, set()
    hp = O + "history.json"
    if os.path.exists(hp):
        with open(hp) as f:
            H = json.load(f)
        for b in H.get("bets", []):
            if b.get("lg") != "NBA" or not b.get("game") or not (lo <= str(b.get("date", "")) <= hi):
                continue
            back = b.get("status") == "void" and bool(b.get("scratch")) and not b["scratch"].get("final")
            if b.get("status") == "open" or back:
                need[str(b["game"])] = b["date"]; tick.add(str(b["game"]))
    A = {}
    if os.path.exists(O + "audit.json"):
        with open(O + "audit.json") as f:
            A = json.load(f)
    for f in sorted(glob.glob(O + "priced/NBA_*.json")):
        day = os.path.basename(f)[4:14]
        if not (lo <= day <= hi):
            continue
        try:
            with open(f) as fh:
                priced = json.load(fh)
            for b in priced:
                if b.get("game") and (b["id"] + "|" + b["side"]) not in A:
                    need.setdefault(str(b["game"]), b.get("date", day))
        except (ValueError, KeyError, TypeError):
            continue
    if early:      # before mid afternoon Eastern no game dated today can be over
        need = {g: d for g, d in need.items() if str(d) < hi}; tick = {g for g in tick if g in need}
    # tickets first, then the newest days
    return sorted(need, key=lambda g: (g not in tick, -int(str(need[g]).replace("-", "") or 0), g)), tick


def load_cache():
    try:
        with open(CACHE) as f:
            C = json.load(f)
        return C if isinstance(C.get("games"), dict) else {"games": {}}
    except (OSError, ValueError, AttributeError):
        return {"games": {}}


def main():
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    et = now - datetime.timedelta(hours=5)                   # Eastern, near enough for a list of days
    today = et.date()
    C = load_cache(); G = C["games"]
    try:
        whole, newest = file_box()
    except Exception as e:
        print("espn box: the season file could not be read, nothing from ESPN is used on this run:", e); return
    # games the file now has: compare once, then they are the file's
    for g, e in G.items():
        if g in whole and not e.get("checked"):
            diff = compare(e["rows"], whole[g]); e["checked"] = True; e["diff"] = len(diff)
            print(f"espn box: game {g} is now in the season file, " + ("the two agree on every player" if not diff else f"THEY DIFFER on {len(diff)} players: {', '.join(diff[:6])}"))
    need, tick = wanted(today, early=et.hour < 15)
    ask = [g for g in need if g not in whole and g not in G][:MAX_GAMES]
    if not ask:
        print(f"espn box: nothing to ask for ({len([g for g in G if g not in whole])} games on file ahead of the season file)")
    else:
        ok = False
        if newest is None:
            print("espn box: the season file has no finished game to prove the feed against, nothing from ESPN is used on this run")
        else:
            try:
                rows, why = parse(fetch(newest), newest)
                if rows is None:
                    print(f"espn box: ESPN CHECK FAILED on game {newest} ({why}), nothing from ESPN is used on this run")
                else:
                    diff = compare(rows, whole[newest]); ok = len(diff) <= CHECK_MISS
                    print(f"espn box: check game {newest}, ESPN and the season file agree on {len(whole[newest]) - len(diff)} of {len(whole[newest])} players" +
                          ("" if ok else ": ESPN CHECK FAILED, nothing from ESPN is used on this run"))
            except Exception as e:
                print(f"espn box: ESPN could not be reached for the check game ({e}), grading waits for the season file")
        got = 0; waits = {}
        if ok:
            for g in ask:
                try:
                    rows, why = parse(fetch(g), g)
                except Exception as e:
                    rows, why = None, f"not fetched ({e})"
                if rows is None:
                    waits[why] = waits.get(why, 0) + 1
                    if g in tick:
                        print(f"espn box: game {g} (open ticket) waits: {why}")
                    continue
                G[g] = dict(at=now.strftime("%Y-%m-%d %H:%M UTC"), rows=rows); got += 1
                print(f"espn box: game {g} final, {sum(1 for r in rows.values() if r['min'] > 0)} players with minutes" + (" (open ticket)" if g in tick else ""))
            print(f"espn box: {len(ask)} games asked for, {got} final and on file, {sum(waits.values())} waiting" +
                  ("" if not waits else ": " + "; ".join(f"{n} {w}" for w, n in sorted(waits.items(), key=lambda x: -x[1]))))
    cut = (now - datetime.timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")
    C["games"] = {g: e for g, e in G.items() if str(e.get("at", ""))[:10] >= cut}
    C["updated"] = now.strftime("%Y-%m-%d %H:%M UTC")
    os.makedirs(O, exist_ok=True)
    with open(CACHE + ".tmp", "w") as f:
        json.dump(C, f)
    os.replace(CACHE + ".tmp", CACHE)


def show():
    C = load_cache()
    print(f"espn box cache, updated {C.get('updated', 'never')}: {len(C['games'])} games")
    for g, e in sorted(C["games"].items()):
        print(f"  {g}  saved {e.get('at')}  players with minutes {sum(1 for r in e['rows'].values() if r['min'] > 0)}" +
              ("" if not e.get("checked") else ("  agrees with the file" if not e.get("diff") else f"  differs from the file on {e['diff']} players")))


if __name__ == "__main__":
    show() if sys.argv[1:2] == ["show"] else main()
