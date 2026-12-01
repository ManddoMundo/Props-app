# Fair Line: one-off cost check for college player props (v4.13.1). Run by hand from the "CBB props cost check" workflow.
# Asks The Odds API which books post college player props, for which games, and what a pull costs. It saves nothing to the
# books and makes no picks. The key comes from the ODDS_API_KEY secret and is never printed; errors never show the request.
# Spend is capped by SPEND_CAP credits (a game with no props costs nothing; a game with props costs one credit per market).
import os, sys, json, datetime, urllib.request, urllib.parse, urllib.error
from zoneinfo import ZoneInfo

KEY = os.environ.get("ODDS_API_KEY", "").strip()
API = "https://api.the-odds-api.com/v4/sports/basketball_ncaab/"
BOOKS = ["hardrockbet", "draftkings", "fanduel", "betmgm", "williamhill_us", "betrivers", "fanatics", "pinnacle", "novig", "kalshi"]
MARKETS = ["player_points", "player_rebounds", "player_assists", "player_threes"]
MAX_GAMES = max(1, min(int(os.environ.get("MAX_GAMES") or 8), 60))
SPEND_CAP = max(4, min(int(os.environ.get("SPEND_CAP") or 32), 40))
HOURS = max(2, min(int(os.environ.get("HOURS") or 30), 36))
ET = ZoneInfo("America/New_York")


def get(url, params):
    req = urllib.request.Request(url + "?" + urllib.parse.urlencode(params), headers={"User-Agent": "lines-relay"})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            return json.load(r), r.headers
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code} {e.read().decode('utf8', 'replace')[:160]}") from None
    except Exception as e:
        raise RuntimeError(type(e).__name__) from None


def ranks():
    """Team short name -> power rank, from the College page's own file, to choose which games to sample."""
    try:
        d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "docs", "research", "cbb.json")))
        return sorted(((t["n"].lower(), t["rk"]) for t in d["teams"]), key=lambda x: -len(x[0]))
    except Exception:
        return []


def rank_of(name, R):
    n = name.lower().replace(" st ", " state ").replace("int'l", "international")      # the feed writes Florida St; the ratings file writes Florida State
    return next((rk for t, rk in R if n == t or n.startswith(t + " ")), 999)


def main():
    out = []; say = lambda s="": (out.append(s), print(s))
    if not KEY:
        say("COST CHECK FAILED: the ODDS_API_KEY secret is not set"); return 1
    now = datetime.datetime.now(ET)
    try:
        evs, h = get(API + "events", {"apiKey": KEY, "dateFormat": "iso"})          # the list of games is free
    except RuntimeError as e:
        say(f"COST CHECK FAILED: could not list games ({e})"); return 1
    start = lambda e: datetime.datetime.fromisoformat(e["commence_time"].replace("Z", "+00:00")).astimezone(ET)
    up = [e for e in evs if 0 < (start(e) - now).total_seconds() < HOURS * 3600]
    R = ranks()
    for e in up:
        e["_rk"] = min(rank_of(e["home_team"], R), rank_of(e["away_team"], R))
    up.sort(key=lambda e: (e["_rk"], e["commence_time"]))
    pick = up[:MAX_GAMES]              # best games first, by the model's own ranking
    say(f"# College player props: cost check, {now:%Y-%m-%d %H:%M} ET")
    say(f"Games in the next {HOURS} hours: {len(up)}. Asked, best first: up to {len(pick)}, stopping at {SPEND_CAP} credits. Markets asked: points, rebounds, assists, threes. Books asked: {len(BOOKS)}.")
    say()
    spent = 0; remaining = None; tot = {}; with_props = 0; hr_games = 0
    asked = 0
    for e in pick:
        if spent + len(MARKETS) > SPEND_CAP:
            say(f"(stopped: the next game could pass the {SPEND_CAP} credit cap)"); break
        asked += 1
        try:
            j, h = get(API + "events/" + e["id"] + "/odds", {"apiKey": KEY, "bookmakers": ",".join(BOOKS), "markets": ",".join(MARKETS), "oddsFormat": "american", "dateFormat": "iso"})
        except RuntimeError as x:
            say(f"- {e['away_team']} at {e['home_team']}: request failed ({x})"); continue
        try:
            c = int(float(h.get("x-requests-last"))); remaining = int(float(h.get("x-requests-remaining")))
        except Exception:
            c = 0
        spent += c
        per = {}
        for b in j.get("bookmakers", []):
            for m in b.get("markets", []):
                players = {o.get("description") for o in m.get("outcomes", []) if o.get("description")}
                per.setdefault(b["key"], {})[m["key"].replace("player_", "")] = len(players)
        if per: with_props += 1
        if "hardrockbet" in per: hr_games += 1
        for bk, ms in per.items():
            t = tot.setdefault(bk, {"games": 0, "lines": 0}); t["games"] += 1; t["lines"] += sum(ms.values())
        rk = "" if e["_rk"] >= 999 else f" (best rank {e['_rk']})"
        say(f"- {e['away_team']} at {e['home_team']}{rk}, {start(e):%a %H:%M} ET: {c} credits, " + ("no book has props" if not per else "; ".join(f"{bk} " + ",".join(f"{k} {v}" for k, v in sorted(ms.items())) for bk, ms in sorted(per.items()))))
    say()
    say(f"Credits spent on this check: {spent}" + ("" if remaining is None else f". Credits left this month: {remaining}"))
    say(f"Games with any props: {with_props} of {asked}. Games with Hard Rock props: {hr_games} of {asked}.")
    for bk, t in sorted(tot.items(), key=lambda kv: -kv[1]["lines"]):
        say(f"- {bk}: props on {t['games']} of {asked} games, {t['lines']} player lines")
    say("A game with no props posted costs nothing. A game with props costs one credit per market that comes back.")
    s = os.environ.get("GITHUB_STEP_SUMMARY")
    if s:
        open(s, "a").write("\n".join(out) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
