# Fair Line combined fair price, shadow book (v4.2.9). TRACKING ONLY: it logs and grades paper sides in its own file and never
# touches history.json, the audit, the pick policy or the page. A failure here prints one line and the day goes on.
"""Why this exists (claude/17_COMBINED_FAIR_PRICE.md, 2026-11-28): four small things each tested real and none alone beat the house
cut: the other books beat any one book, Pinnacle's number is sharper, the model predicts a little of the market's move, and overs
are priced too high. Put into one fair number they were the best fair price tested, and plays under it were positive in two
samples (this season's morning prices and last season's close) without clearing the 95% bar in either. This file tracks the idea
live, on the real morning injury report, so it can be judged on fresh results.

Four fair prices are logged side by side so the record shows which part does the work:
  us    the other US sportsbooks only
  s     us with the over shift
  pm    us + Pinnacle + model
  all   us + Pinnacle + model, then the over shift
and each on two books of account: best (the best price at any of the seven sportsbooks) and hr (Hard Rock only).

Settings, all fixed from 2025-26 and not to be tuned on the shadow record:
  Pinnacle's weight 0.30 (only where Pinnacle is on the same line; where it is not posted its term is left out and the side is marked)
  the model's weight 0.10 (the desk's own centred projection from that day's priced file)
  over shift by market, on the logit of the over's chance: points -0.0278, rebounds -0.0438, assists -0.0605
Rules: NBA points, rebounds, assists. Same line only: the bet book and the other US books' middle line agree, so no price is carried
across lines. The bet book is left out of the US number; three or more other US books. A play is the best side for a player and
market worth 2% to 8% at a price of -160 to +150. Logged once, at the midday run. Flat one unit.

Commands:  python3 fairshadow.py log <date> | close <date> <label> <lines file> | grade | report
Files: reads out/priced/NBA_<date>.json and out/lines/NBA_<date>_today.txt; writes out/fshadow.json (saved with the books)."""
import sys, os, json, math, statistics
import daily
from daily import CFG, MK, dec, probs, implied_mean, parse, norm

LG = "NBA"
MARKETS = ("pts", "reb", "ast")
WP, WM = 0.30, 0.10
SHIFT = {"pts": -0.0278, "reb": -0.0438, "ast": -0.0605}
LO, HI, PX = 0.02, 0.08, (-160, 150)
MIN_OTHERS = 3
VARIANTS = ("us", "s", "pm", "all")
VOID_DAYS = 5


def path():
    return daily.O + "fshadow.json"


def book():
    if not os.path.exists(path()):
        return []
    return json.load(open(path()))      # v4.33.0: a damaged file stops the step. It used to read as empty, and the next save wrote the empty book over it


def save(S):
    tmp = path() + ".tmp"
    json.dump(S, open(tmp, "w"), separators=(",", ":"))
    os.replace(tmp, path())


def sane(x):
    if x.get("line") is None or x.get("o") is None or x.get("u") is None or not x["o"] or not x["u"]:
        return False
    return CFG["sane"][0] <= 1 / dec(x["o"]) + 1 / dec(x["u"]) <= CFG["sane"][1]


def fair_over(x):
    a, b = 1 / dec(x["o"]), 1 / dec(x["u"])
    return a / (a + b)


def shift(p, mkt):
    p = min(max(p, 1e-6), 1 - 1e-6)
    return 1 / (1 + math.exp(-(math.log(p / (1 - p)) + SHIFT[mkt])))


def quotes(files):
    """(player, market) -> {book: row} for the seven sportsbooks, and the same for Pinnacle."""
    us, pin = {}, {}
    for f in files:
        if not os.path.exists(f):
            continue
        for r in parse(f):
            if r["book"] in CFG["bet_books"] and MK[LG].get(r["market"]) in MARKETS and sane(r):
                us.setdefault((norm(r["player"]), MK[LG][r["market"]]), {})[r["book"]] = r
        for r in parse(f, ref=True):
            if r["book"] == "pinnacle" and MK[LG].get(r["market"]) in MARKETS and sane(r):
                pin[(norm(r["player"]), MK[LG][r["market"]])] = r
    return us, pin


def over_chance(L, mkt, mu, line):
    ov, un, _ = probs(L, LG, mkt, mu, line)
    return ov / (ov + un) if ov + un > 0 else 0.5      # v4.13.1: a line the curve puts all on a push no longer divides by zero


def cmd_log(date):
    D, _ = daily.load(); L = D[LG]
    pf = daily.O + f"priced/{LG}_{date}.json"; lf = daily.O + f"lines/{LG}_{date}_today.txt"
    if not (os.path.exists(pf) and os.path.exists(lf)):
        print(f"fair shadow: no priced file or lines file for {date}, nothing logged"); return
    model = {}                                   # (player, market) -> the desk's centred projection and who the player is
    for b in json.load(open(pf)):
        if b.get("lg") == LG and b.get("mkt") in MARKETS and b.get("mu") and b.get("date") == date:
            model.setdefault((norm(b["name"]), b["mkt"]), dict(cmu=float(b.get("cen") or 1.0) * float(b["mu"]), pid=b["pid"], name=b["name"], game=str(b["game"]), gl=b.get("gl")))
    us, pin = quotes([lf])
    S = book(); have = {x["id"] for x in S}; asof = next((ln[2:].split(", books")[0].strip() for ln in open(lf) if ln.startswith("# relay")), date)
    new = seen = 0
    for (nm, mkt), books in us.items():
        m = model.get((nm, mkt))
        if not m:
            continue
        imp = {bk: implied_mean(L, LG, mkt, x["line"], fair_over(x)) for bk, x in books.items()}
        cands = {v: [] for v in VARIANTS}
        for bk, x in books.items():
            oth = [k for k in books if k != bk]
            if len(oth) < MIN_OTHERS or statistics.median(books[k]["line"] for k in oth) != x["line"]:
                continue
            mm = statistics.median(imp[k] for k in oth)
            pq = pin.get((nm, mkt)); has_pin = bool(pq and pq["line"] == x["line"])
            ppin = implied_mean(L, LG, mkt, pq["line"], fair_over(pq)) if has_pin else mm
            p = {"us": over_chance(L, mkt, mm, x["line"])}
            p["pm"] = over_chance(L, mkt, mm + WP * (ppin - mm) + WM * (m["cmu"] - mm), x["line"])
            p["s"], p["all"] = shift(p["us"], mkt), shift(p["pm"], mkt)
            seen += 1
            for v in VARIANTS:
                for side, po, odds in (("Over", p[v], x["o"]), ("Under", 1 - p[v], x["u"])):
                    val = po * dec(odds) - 1
                    if LO <= val <= HI and PX[0] <= odds <= PX[1]:
                        cands[v].append(dict(book=bk, side=side, line=x["line"], odds=odds, p=round(po, 4), val=round(val, 4), pin=has_pin, n_o=len(oth)))
        for v in VARIANTS:
            for scope, cs in (("best", cands[v]), ("hr", [c for c in cands[v] if c["book"] == "hardrockbet"])):
                i = f"{date}|{LG}|{m['pid']}|{mkt}|{v}|{scope}"
                if not cs or i in have:
                    continue
                c = max(cs, key=lambda c: (c["val"], c["book"] == "hardrockbet"))
                S.append(dict(id=i, date=date, lg=LG, game=m["game"], gl=m["gl"], pid=m["pid"], name=m["name"], mkt=mkt, var=v, scope=scope, asof=asof, status="open", **c))
                have.add(i); new += 1
    save(S)
    print(f"fair shadow {date}: {seen} same-line quotes priced, {new} sides logged ({sum(1 for x in S if x['date'] == date and x['var'] == 'all' and x['scope'] == 'best')} under the full price, {sum(1 for x in S if x['date'] == date and x['var'] == 'all' and x['scope'] == 'hr')} of them at Hard Rock)")


def cmd_close(date, label, files):
    """The other US books' price on the same line, later in the day. No curve: only books still on the bet's line count."""
    us, _ = quotes(files); S = book(); n = 0
    for x in S:
        if x["status"] != "open" or x["date"] != date:
            continue
        books = us.get((norm(x["name"]), x["mkt"]), {})
        oth = [fair_over(r) for bk, r in books.items() if bk != x["book"] and r["line"] == x["line"]]
        if len(oth) < MIN_OTHERS:
            continue
        po = statistics.median(oth); pc = po if x["side"] == "Over" else 1 - po
        ps = shift(po, x["mkt"]); pcs = ps if x["side"] == "Over" else 1 - ps
        own = books.get(x["book"])
        x["close"] = dict(label=label, n=len(oth), p=round(pc, 4), clv=round(pc * dec(x["odds"]) - 1, 4), clv_s=round(pcs * dec(x["odds"]) - 1, 4),
                          own=None if not own or own["line"] != x["line"] else (own["o"] if x["side"] == "Over" else own["u"]))
        n += 1
    save(S)
    print(f"fair shadow close {date} ({label}): {n} open sides given a closing number")


def cmd_grade():
    import datetime
    S = book(); box = daily.nba_box(); n = v = 0
    if not box:
        print("fair shadow grade: box scores not readable, nothing graded"); return
    from zoneinfo import ZoneInfo
    today = datetime.datetime.now(ZoneInfo("America/New_York")).date()      # v4.13.1: the Eastern day, not the server's. v4.17.0: by the real clock, so it stays right when daylight time starts
    for x in S:
        if x["status"] != "open":
            continue
        y = daily.nba_actual(box, x)
        if y is None:
            old = (today - datetime.date.fromisoformat(x["date"])).days
            if str(x["game"]) in box["games"] or old > VOID_DAYS:
                x["status"] = "void"; v += 1                    # the game is final and he did not play, or no score ever came
            continue
        x["y"] = y
        if y == x["line"]:
            x["status"], x["pnl"] = "push", 0.0
        else:
            win = (y > x["line"]) == (x["side"] == "Over")
            x["status"], x["pnl"] = ("won" if win else "lost"), round(dec(x["odds"]) - 1 if win else -1.0, 4)
        n += 1
    save(S)
    print(f"fair shadow grade: {n} graded, {v} voided, {sum(1 for x in S if x['status'] == 'open')} still open")


def cmd_report():
    S = book()
    if not S:
        return
    NAMES = {"us": "US books only", "s": "+ over shift", "pm": "+ Pinnacle + model", "all": "+ all three"}
    print("\nCOMBINED FAIR PRICE, SHADOW BOOK (tracking only; settings fixed from 2025-26; judge at 200 graded sides under the full price)")
    print(f"days logged: {len({x['date'] for x in S})}, first {min(x['date'] for x in S)}, last {max(x['date'] for x in S)}")
    for scope, lab in (("best", "Best price at any of the seven books"), ("hr", "Hard Rock only")):
        print(lab)
        for v in VARIANTS:
            z = [x for x in S if x["var"] == v and x["scope"] == scope]; g = [x for x in z if x["status"] in ("won", "lost", "push")]
            c = [x["close"]["clv"] for x in z if x.get("close")]; d = [x for x in g if x["status"] != "push"]
            if not z:
                print(f"  {NAMES[v]:20s} no sides yet"); continue
            line = f"  {NAMES[v]:20s} logged {len(z):4d} ({sum(1 for x in z if x['side'] == 'Under')} unders)  graded {len(g):4d}"
            if d:
                line += f"  won {sum(1 for x in d if x['status'] == 'won') / len(d):.1%}  return {sum(x['pnl'] for x in g) / len(g):+.1%} a unit ({sum(x['pnl'] for x in g):+.1f} units)"
            if c:
                line += f"  | against the later price on {len(c)}: {sum(c) / len(c):+.2%}, beat it {sum(1 for k in c if k > 0) / len(c):.0%}"
            print(line)
    z = [x for x in S if x["var"] == "all" and x["scope"] == "best"]
    if z:
        bk = {}
        for x in z:
            bk[x["book"]] = bk.get(x["book"], 0) + 1
        print("  where the full-price sides were: " + ", ".join(f"{k} {n}" for k, n in sorted(bk.items(), key=lambda t: -t[1])))
        print(f"  with Pinnacle on the line: {sum(1 for x in z if x.get('pin'))} of {len(z)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        print(__doc__); sys.exit(0)
    if a[0] == "log": cmd_log(a[1])
    elif a[0] == "close": cmd_close(a[1], a[2], a[3:])
    elif a[0] == "grade": cmd_grade()
    elif a[0] == "report": cmd_report()
    else: print(__doc__)
