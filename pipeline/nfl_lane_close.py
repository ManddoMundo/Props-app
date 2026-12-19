"""Fair Line lab: the NFL books-only lane against the closing files (project file 68, NFL part). READ ONLY.

The daily job has a closing number for few NFL sides, because its evening pull comes after most kickoffs. The history job's
closing files (ten minutes before each game, seven sportsbooks) fill that in after the fact.

For each NFL side the lane filed (edge of 1 point or more, not a rebuilt row):
  line move   the books' middle closing line against the line the side was filed at: toward the side, against it, or the same
  the move    where two or more books still hang the filed line at the close: their fair chance of the filed side then, minus
              the fair chance at filing. No curve is used, so only same-line sides can be read this way.
Reading, fixed before the run (file 68): the move with t of 2.0 or more by day means the market confirmed the sides; -2.0 or
less means it moved against them; in between, or fewer than 40 same-line sides, nothing can be said yet.

The first cut compared the filed line with the closing middle line. That is not a move: the lane files at the book whose
line is furthest out, so the closing middle sits on the good side of it by construction. The honest measure, added before
any verdict was taken, is the books' middle line at the midday pull against their middle line at the close.

Run: python3 nfl_lane_close.py <shadow.json> <folder of readable NFL_<day>.txt closing files> [folder of readable midday line files]
"""
import sys, os, re, json, math, unicodedata
import numpy as np

BOOKS = ("hardrockbet", "draftkings", "fanduel", "betmgm", "williamhill_us", "betrivers", "fanatics")
MK = {"pass_yds": "player_pass_yds", "rush_yds": "player_rush_yds", "rec_yds": "player_reception_yds", "rec": "player_receptions"}
MIN_EDGE = 0.01


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'\-]", " ", s); s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", " ", s)
    return " ".join(s.split())


def dec(a):
    return 1 + (a / 100.0 if a > 0 else 100.0 / -a)


def read_day(path):
    out = {}
    for ln in open(path, encoding="utf-8", errors="replace"):
        p = ln.rstrip("\n").split("|")
        if len(p) != 6 or p[0] not in BOOKS:
            continue
        try:
            line, ov, un = float(p[3]), float(p[4]), float(p[5])
        except ValueError:
            continue
        if ov and un:
            out.setdefault((norm(p[2]), p[1]), []).append((p[0], line, ov, un))
    return out


def t_day(rows, key):
    v = np.array([key(r) for r in rows], float); m = float(v.mean()); days = {}
    for r, x in zip(rows, v):
        days.setdefault(r["date"], []).append(x - m)
    s = np.array([sum(d) for d in days.values()])
    se = math.sqrt(float((s ** 2).sum())) / len(v) * math.sqrt(len(s) / max(len(s) - 1, 1)) if len(s) > 1 else float("nan")
    return m, (m / se if se == se and se > 0 else float("nan")), len(days)


def rec(rows):
    g = [r for r in rows if r.get("win") in (0, 1)]
    if not g:
        return "none graded"
    w = sum(r["win"] for r in g); u = sum((dec(r["odds"]) - 1) if r["win"] else -1.0 for r in g)
    return f"{w}-{len(g) - w}, {100 * u / len(g):+.1f}% a unit"


def main():
    S = json.load(open(sys.argv[1])); H = sys.argv[2].rstrip("/") + "/"
    L0 = sys.argv[3].rstrip("/") + "/" if len(sys.argv) > 3 else None      # the midday line files the sides were filed from
    mk = [r for r in S.get("market", {}).values() if r.get("lg") == "NFL" and not r.get("est") and r.get("edge", -1) >= MIN_EDGE]
    print("# NFL books-only lane against the closing files\n")
    print(f"NFL sides filed: {len(mk)} ({sum(r.get('win') in (0, 1) for r in mk)} graded, {rec(mk)}).")
    cache, nofile, nomkt, noquote, rows = {}, 0, 0, 0, []
    for r in mk:
        if r["mkt"] not in MK:
            nomkt += 1; continue
        f = H + f"NFL_{r['date']}.txt"
        if f not in cache:
            cache[f] = read_day(f) if os.path.exists(f) else None
        if cache[f] is None:
            nofile += 1; continue
        q = cache[f].get((norm(r["name"]), MK[r["mkt"]]))
        if not q:
            noquote += 1; continue
        under = r["side"] == "Under"; med = float(np.median([x[1] for x in q]))
        r = dict(r); r["lm"] = (r["line"] - med) if under else (med - r["line"])      # above zero: the closing line moved toward the filed side
        at = [x for x in q if x[1] == r["line"]]
        if len(at) >= 2:
            fo = float(np.mean([(1 / dec(x[2])) / (1 / dec(x[2]) + 1 / dec(x[3])) for x in at]))
            r["fc"] = 1 - fo if under else fo; r["mv"] = r["fc"] - r["p"]; r["clv2"] = dec(r["odds"]) * r["fc"] - 1
        if L0:
            f0 = L0 + f"NFL_{r['date']}.txt"
            if f0 not in cache:
                cache[f0] = read_day(f0) if os.path.exists(f0) else None
            q0 = (cache[f0] or {}).get((norm(r["name"]), MK[r["mkt"]]))
            if q0:
                m0 = float(np.median([x[1] for x in q0])); r["l0"] = m0
                r["lm2"] = ((m0 - med) if under else (med - m0)) / max(m0, 1.0)      # the books' middle line, filing to close, as a share of the line; above zero is toward the side
                if m0 == med:
                    fa = lambda qq: float(np.mean([(1 / dec(x[2])) / (1 / dec(x[2]) + 1 / dec(x[3])) for x in qq if x[1] == med]))
                    if sum(x[1] == med for x in q0) >= 2 and sum(x[1] == med for x in q) >= 2:
                        a, b = fa(q0), fa(q); r["mv2"] = (a - b) if under else (b - a)
        rows.append(r)
    print(f"Not in the closing files' four markets: {nomkt}. No closing file for the day: {nofile}. Player not quoted at the close: {noquote}. Read: {len(rows)}.\n")
    if not rows:
        print("Nothing to read."); return
    tw = [r for r in rows if r["lm"] > 0]; ag = [r for r in rows if r["lm"] < 0]; sm = [r for r in rows if r["lm"] == 0]
    print("## The closing middle line against the line the side was filed at (built in: the lane files off-market lines; not a move)")
    print(f"- Filed line still better than the closing middle: {len(tw)} ({rec(tw)})")
    print(f"- Closing middle went through the filed line: {len(ag)} ({rec(ag)})")
    print(f"- Same line: {len(sm)} ({rec(sm)})")
    for side in ("Under", "Over"):
        z = [r for r in rows if (r["side"] == "Under") == (side == "Under")]
        print(f"  - {side}s: better {sum(r['lm'] > 0 for r in z)}, through {sum(r['lm'] < 0 for r in z)}, same {sum(r['lm'] == 0 for r in z)} ({rec(z)})")
    c = [r for r in rows if "mv" in r]
    print("\n## The move, where the filed line still hangs at the close")
    if len(c) < 40:
        print(f"Same-line sides: {len(c)}. Fewer than 40: nothing can be said yet."); v = "CANNOT BE READ YET"
    else:
        mm, mt, nd = t_day(c, lambda r: r["mv"]); cm, ct, _ = t_day(c, lambda r: r["clv2"]); vm = float(np.mean([dec(r["odds"]) * r["p"] - 1 for r in c]))
        print(f"- Same-line sides: {len(c)} on {nd} days ({rec(c)}).")
        print(f"- The fair chance of the filed side went {100 * mm:+.2f} points from filing to the close (t {mt:.2f}); toward on {sum(r['mv'] > 0 for r in c)}, against on {sum(r['mv'] < 0 for r in c)}.")
        print(f"- Worth {100 * vm:+.2f}% at filing and {100 * cm:+.2f}% at the close (t {ct:.2f}); beat the close on {sum(r['clv2'] > 0 for r in c)} of {len(c)}.")
        print(f"- Sides the market moved toward: {rec([r for r in c if r['mv'] > 0])} | against: {rec([r for r in c if r['mv'] < 0])}")
        v = "THE MARKET CONFIRMED THE SIDES" if mt >= 2.0 else "THE MARKET MOVED AGAINST THE SIDES" if mt <= -2.0 else "NO CLEAR MOVE EITHER WAY"
    z = [r for r in rows if "lm2" in r]
    if L0:
        print("\n## The market's own move: the books' middle line at the midday pull against their middle line at the close")
        if len(z) < 40:
            print(f"Sides with both: {len(z)}. Fewer than 40: nothing can be said yet.")
        else:
            lm, lt, nd = t_day(z, lambda r: r["lm2"]); up = [r for r in z if r["lm2"] > 0]; dn = [r for r in z if r["lm2"] < 0]; fl = [r for r in z if r["lm2"] == 0]
            print(f"- Sides with both: {len(z)} on {nd} days ({rec(z)}). The filed line was off the books' middle line at filing on {sum(r['line'] != r['l0'] for r in z)} of them.")
            print(f"- The middle line moved toward the side on {len(up)} ({rec(up)}), against on {len(dn)} ({rec(dn)}), and did not move on {len(fl)} ({rec(fl)}).")
            print(f"- Average move {100 * lm:+.2f}% of the line toward the side (t {lt:.2f} by day).")
            k = [r for r in z if "mv2" in r]
            if len(k) >= 10:
                km, kt, _ = t_day(k, lambda r: r["mv2"]); print(f"- Where the middle line did not move, the fair chance of the side went {100 * km:+.2f} points (t {kt:.2f}) on {len(k)}.")
            for side in ("Under", "Over"):
                y = [r for r in z if (r["side"] == "Under") == (side == "Under")]
                print(f"  - {side}s: toward {sum(r['lm2'] > 0 for r in y)}, against {sum(r['lm2'] < 0 for r in y)}, no move {sum(r['lm2'] == 0 for r in y)}")
            v = "THE MARKET CONFIRMED THE SIDES" if lt >= 2.0 else "THE MARKET MOVED AGAINST THE SIDES" if lt <= -2.0 else "NO CLEAR MOVE EITHER WAY"
            v += " (read on the middle line's move, t %.2f)" % lt
    print("\n## Reading under file 68\n" + v + ".")


if __name__ == "__main__":
    main()
