"""Lab (research only; the desk is not changed). Should Kalshi's quotes go into the market number?
Kalshi posts every player prop as a ladder under the alternate market names (points at 9.5, 14.5, 19.5 ...), each rung with
both prices at about 2% hold. The desk reads only the main market names, so it has never seen one.
  live      v3.55: plain de-vig, median of every book's reading (Kalshi absent)
  k_exact   Kalshi added as one more book, only where one of its rungs sits on the other books' middle line
  k_near    Kalshi added as one more book, using its rung closest to an even price (de-vigged over chance 25% to 75%)
  k_half    the market number set halfway between the books' median and Kalshi's near-even rung
  k_solo    Kalshi's near-even rung alone wherever it quotes (is Kalshi sharper than the books together?)
Scored on NBA days with saved lines that carry Kalshi. Results come from the audit, or from the box score file for a day
the audit copy here does not hold yet. Pass rule, set before running: the market number must get better against results
(log loss at each bet-book quote) overall AND on the newest day, in at least 90% of game resamples overall.
Run: python3 kalshi_replay.py"""
import glob, json, os, re, sys
sys.path.insert(0, "/home/claude/props/src")
import numpy as np
import daily as D
from daily import CFG, MK, ALTK, dec, probs, implied_mean, parse, norm, eligible, centre

O = D.O; DATA, _ = D.load(); A = json.load(open(O + "audit.json")); BOX = D.nba_box()
VARS = ("live", "k_exact", "k_near", "k_half", "k_solo"); COMPUTED = ("large edge, check news", "no market check", "model far from market, check news")
sane = lambda o, u: o is not None and u is not None and CFG["sane"][0] <= 1 / dec(o) + 1 / dec(u) <= CFG["sane"][1]

def day(date, lg="NBA"):
    L = DATA[lg]; pr = json.load(open(O + f"priced/{lg}_{date}.json")); base = {}
    for b in pr: base.setdefault((norm(b["name"]), b["mkt"]), []).append(b)
    wd = {}
    for b in pr:
        if b.get("mm") is None: continue
        den = b["cen"] * b["mu"] - b["mm"]
        if abs(den) >= 0.4: wd.setdefault(b["mkt"], []).append((b["muf"] - b["mm"]) / den)
    wd = {k: float(np.clip(np.median(v), 0, 1)) for k, v in wd.items()}
    quotes, lad = {}, {}
    for r in parse(O + f"lines/{lg}_{date}.txt"):
        if r["book"] == "kalshi":
            mkt = ALTK[lg].get(r["market"]) or MK[lg].get(r["market"])
            if mkt and r["line"] is not None and sane(r["o"], r["u"]): lad.setdefault((norm(r["player"]), mkt), []).append(r)
        else:
            quotes.setdefault((norm(r["player"]), r["market"]), {})[r["book"]] = r
    rows = []
    for (nm, market), books in quotes.items():
        mkt = MK[lg].get(market)
        if not mkt or mkt == "any_td" or (nm, mkt) not in base or mkt not in L["model"]["disp"] or len({b["pid"] for b in base[(nm, mkt)]}) != 1: continue
        good = {bk: x for bk, x in books.items() if x["line"] is not None and sane(x["o"], x["u"])}
        bet = {bk: x for bk, x in good.items() if bk in CFG["bet_books"]}
        if not bet: continue
        dv = lambda x: (1 / dec(x["o"])) / (1 / dec(x["o"]) + 1 / dec(x["u"]))
        imp = {bk: implied_mean(L, lg, mkt, x["line"], dv(x)) for bk, x in good.items()}
        mid = float(np.median([x["line"] for x in good.values()])); k = {}
        z = lad.get((nm, mkt), [])
        ex = [x for x in z if x["line"] == mid]
        if ex: k["k_exact"] = implied_mean(L, lg, mkt, ex[0]["line"], dv(ex[0]))
        nr = sorted([x for x in z if 0.25 <= dv(x) <= 0.75], key=lambda x: abs(dv(x) - 0.5))
        if nr: k["k_near"] = implied_mean(L, lg, mkt, nr[0]["line"], dv(nr[0]))
        rows.append(dict(b=base[(nm, mkt)][0], bs=base[(nm, mkt)], mkt=mkt, bet=bet, imp=imp, k=k, khas=bool(z)))
    out = {}
    for v in VARS:
        allimp = lambda x: dict(x["imp"], **({"kalshi": x["k"][v]} if v in x["k"] else {}))
        def mmf(x):      # k_half: halfway between the books' median and Kalshi's near-even rung; k_solo: Kalshi alone where it quotes
            m0 = float(np.median(list(allimp(x).values())))
            if v in ("k_half", "k_solo") and "k_near" in x["k"]: return x["k"]["k_near"] if v == "k_solo" else 0.5 * m0 + 0.5 * x["k"]["k_near"]
            return m0
        cen = {}
        for mkt in {x["mkt"] for x in rows}:
            z = [(x["b"]["mu"], mmf(x), len(allimp(x)) - 1) for x in rows if x["mkt"] == mkt]
            cen[mkt] = centre([(mu, m) for mu, m, n in z if n >= CFG["min_books"]] or [(mu, m) for mu, m, n in z])
        sides = []
        for x in rows:
            b, mkt = x["b"], x["mkt"]; mu = b["mu"]; c0 = cen[mkt]; w = wd.get(mkt, CFG["cal_w0"]); im = allimp(x)
            mm = mmf(x); nb = len(im) - 1; muf = mm + w * (c0 * mu - mm)
            a = A.get(b["id"] + "|Over") or A.get(b["id"] + "|Under")
            res = a["result"] if a else (D.nba_actual(BOX, b) if lg == "NBA" else None)
            cb = b["conf"] / (0.85 if "large edge, check news" in b["flags"] else 1.0); flags0 = [f for f in b["flags"] if f not in COMPUTED]; best = {}
            for bk, r in x["bet"].items():
                pov, pun, _ = probs(L, lg, mkt, muf, r["line"]); povc, punc, _ = probs(L, lg, mkt, c0 * mu, r["line"]); a_, b_, _ = probs(L, lg, mkt, mm, r["line"]); pm = a_ / (a_ + b_)
                for side, pw, pl, pwc, plc, odds in (("Over", pov, pun, povc, punc, r["o"]), ("Under", pun, pov, punc, povc, r["u"])):
                    pn = pw / (pw + pl); be = 1 / dec(odds); edge = pn - be; ev = pw * (dec(odds) - 1) - pl; c = cb * (0.85 if edge >= .10 else 1.0)
                    win = None if (res is None or res == r["line"]) else int((res > r["line"]) == (side == "Over"))
                    rec = dict(id=b["id"], pid=b["pid"], game=b["game"], lg=lg, date=date, name=b["name"], mkt=mkt, side=side, line=r["line"], odds=int(odds), book=bk, p=pn, edge=edge, ev=ev,
                               adj=ev * (c if ev > 0 else 1), edgec=pwc / (pwc + plc) - be, nb=nb, n=b["n"], mn=b.get("mn"), flags=flags0, win=win, pmk=pm if side == "Over" else 1 - pm,
                               used=v in x["k"], khas=x["khas"], knear="k_near" in x["k"])
                    kk = (rec["adj"], ev, bk == CFG["book"])
                    if side not in best or kk > best[side][0]: best[side] = (kk, rec)
                    sides.append(rec)
            x.setdefault("best", {})[v] = {s: t[1] for s, t in best.items()}
        out[v] = sides
    return rows, out

def pick(z):
    pool = sorted([b for b in z if eligible(b)], key=lambda b: -b["adj"]); picks, pg, seen = [], {}, set()
    for b in pool:
        if b["pid"] in seen or pg.get(b["game"], 0) >= CFG["max_per_game"]: continue
        seen.add(b["pid"]); pg[b["game"]] = pg.get(b["game"], 0) + 1; picks.append(b)
        if len(picks) == CFG["max_picks"]: break
    return pool, picks
def rec(z):
    z = [b for b in z if b["win"] is not None]
    if not z: return "0-0"
    w = sum(b["win"] for b in z); return f"{w}-{len(z) - w} ({sum((dec(b['odds']) - 1) if b['win'] else -1 for b in z):+.2f}u)"
ll = lambda p, y: -(y * np.log(np.clip(p, 1e-4, 1 - 1e-4)) + (1 - y) * np.log(1 - np.clip(p, 1e-4, 1 - 1e-4)))

if __name__ == "__main__":
    allq = {v: [] for v in VARS}; pools = {v: [] for v in VARS}; pk = {v: [] for v in VARS}; days = []
    for f in sorted(glob.glob(O + "lines/NBA_*.txt")):
        m = re.search(r"/NBA_(\d{4}-\d\d-\d\d)\.txt$", f)
        if not m or "kalshi" not in open(f).readline() or not os.path.exists(O + f"priced/NBA_{m.group(1)}.json"): continue
        rows, out = day(m.group(1)); days.append(m.group(1))
        print(f"NBA {m.group(1)}: {len(rows)} props, Kalshi ladder on {sum(x['khas'] for x in rows)}, exact-line rung on {sum('k_exact' in x['k'] for x in rows)}, near-even rung on {sum('k_near' in x['k'] for x in rows)}")
        for v in VARS:
            allq[v] += out[v]; a, b = pick([s for x in rows for s in x["best"][v].values()]); pools[v] += a; pk[v] += b
    def score(label, sel):
        ref = {(b["id"], b["book"]): b for b in allq["live"] if b["side"] == "Over" and b["win"] is not None and b["nb"] >= CFG["min_books"] and sel(b)}
        s = f"  {label:<26} n {len(ref):5d} |"
        for v in VARS[1:]:
            key = {(b["id"], b["book"]): b for b in allq[v] if b["side"] == "Over" and b["win"] is not None}; common = [k for k in ref if k in key]
            if len(common) < 80: s += f" {v}: too few"; continue
            d1 = np.array([ll(key[k]["pmk"], key[k]["win"]) - ll(ref[k]["pmk"], ref[k]["win"]) for k in common]); d2 = np.array([ll(key[k]["p"], key[k]["win"]) - ll(ref[k]["p"], ref[k]["win"]) for k in common])
            g = np.array([ref[k]["game"] for k in common]); ug = np.unique(g); idx = {u: np.where(g == u)[0] for u in ug}; rng = np.random.default_rng(7)
            bs = np.array([[d[np.concatenate([idx[u] for u in rng.choice(ug, len(ug))])].mean() for d in (d1, d2)] for _ in range(1000)])
            s += f" {v}: market {d1.mean() * 1000:+.3f} ({np.mean(bs[:, 0] < 0):.0%}), desk number {d2.mean() * 1000:+.3f} ({np.mean(bs[:, 1] < 0):.0%}) |"
        print(s)
    print("\nchange in log loss against live, x1000 (negative = better; in brackets, share of game resamples where it is better)")
    score("all quotes", lambda b: True); score("pts reb ast", lambda b: b["mkt"] in ("pts", "reb", "ast")); score("props Kalshi quotes", lambda b: b["khas"])
    score("  of those, pts reb ast", lambda b: b["khas"] and b["mkt"] in ("pts", "reb", "ast"))
    for d in days: score(d + (" (fresh day)" if d == days[-1] else ""), lambda b, d=d: b["date"] == d)
    for k in ("pts", "reb", "ast", "fg3"): score(k, lambda b, k=k: b["mkt"] == k)
    print("\nwhat the pick rules would have done:")
    live = {(b["id"], b["side"]) for b in pk["live"]}
    for v in VARS:
        mine = {(b["id"], b["side"]) for b in pk[v]}; hr = [b for b in pools[v] if b["book"] == CFG["book"]]
        print(f"  {v:<8} cleared {len(pools[v]):3d} {rec(pools[v]):<16} picked {len(pk[v]):3d} {rec(pk[v]):<15} same picks as live {len(mine & live)} of {len(live)}   cleared at Hard Rock {len(hr)} {rec(hr)}")
