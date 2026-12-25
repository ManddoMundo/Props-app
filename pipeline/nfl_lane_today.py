"""Fair Line lab: the open NFL sides the books-only lane has already filed (project files 68 and 87). READ ONLY.
Prints rows exactly as daily.py filed them, plus the lane's record on games after its rule was set (Dec 19, 2026). Chooses nothing.
Run: python3 nfl_lane_today.py <shadow.json>
"""
import sys, json, datetime, os, glob, re
from zoneinfo import ZoneInfo
dec = lambda a: 1 + (a / 100.0 if a > 0 else 100.0 / -a)
day = datetime.datetime.now(ZoneInfo("America/New_York")).strftime("%Y-%m-%d")
M = [r for r in json.load(open(sys.argv[1])).get("market", {}).values() if r["lg"] == "NFL" and not r.get("est") and r.get("edge", -1) >= .01]
f = [r for r in M if r.get("win") in (0, 1) and r["date"] >= "2026-12-19"]; w = sum(r["win"] for r in f)
print(f"New games since the rule was set (Dec 19): {w}-{len(f) - w}, {sum(dec(r['odds']) - 1 if r['win'] else -1 for r in f):+.2f} units")
have = {k for k in json.load(open(sys.argv[1])).get("market", {})}; new = []
# priced today but not filed yet (the shadow step files them on its next run): the lane's own function decides, nothing here does
from daily import market_ticket
for f in sorted(glob.glob(os.path.dirname(os.path.abspath(sys.argv[1])) + "/priced/NFL_*.json")):
    if not re.search(r"NFL_\d{4}-\d\d-\d\d\.json$", f): continue
    for b in json.load(open(f)):
        k = b.get("id", "") + "|" + b.get("side", "")
        if b["date"] < day or k in have or not b.get("ver"): continue
        mk = market_ticket(b.get("mk"))
        if mk and mk["edge"] >= .01:
            new.append(dict(date=b["date"], lg="NFL", name=b["name"], team=b.get("team"), mkt=b["mkt"], side=b["side"], line=mk["line"], odds=mk["odds"], book=mk["book"], p=mk["p"], edge=mk["edge"], n=mk["n"], desk="next run", q=int("questionable" in b.get("flags", []))))
print("priced, filing on the next run:", len(new)); M += new
o = sorted((r for r in M if r.get("win") is None and r["date"] >= day), key=lambda r: (r["date"], -r["edge"]))
print(f"\nOpen sides filed: {len(o)}\n\n| Day | Player | Side | Line | Market | Price | Book | Fair chance | Edge | Books | Desk | Questionable |\n|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in o:
    print(f"| {r['date']} | {r['name']} ({r.get('team')}) | {r['side']} | {r['line']} | {r['mkt']} | {r['odds']} | {r['book']} | {100 * r['p']:.1f}% | {100 * r['edge']:.1f} | {r.get('n')} | {r.get('desk')} | {'yes' if r.get('q') else ''} |")
