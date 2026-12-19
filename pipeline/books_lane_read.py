"""Fair Line lab: the books-only lane against the standing proof test (project file 68). READ ONLY.
Reads out/shadow.json (the "market" rows daily.py files and grades). Prints counts and averages, saves nothing, logs no pick.

Rows: sides filed by the plain split (edge of 1 point or more), priced the v3.45 way (not the rebuilt older rows), won or lost.
Verdicts, fixed in file 68 before this was run:
  PROVEN      the standing test passes (closing line value t 3.0 or more on 200+ tracked sides, flat return not below zero)
              and the fair chance moved toward the filed side between filing and the close with t of 2.0 or more
  PRICE HELD  the standing test passes and the move is not different from zero
  NOT PROVEN  the standing test fails, or the fair chance moved against the filed side with t of -2.0 or less
Every t is counted by day, because sides on one night move together.

Run: python3 books_lane_read.py <shadow.json>
"""
import sys, json, math
import numpy as np

MIN_EDGE = 0.01


def dec(a):
    return 1 + (a / 100.0 if a > 0 else 100.0 / -a)


def t_day(rows, key):
    """Average over sides, and a t that treats each day as one draw: the day sums are resampled around the average."""
    v = np.array([key(r) for r in rows], float); m = float(v.mean()); days = {}
    for r, x in zip(rows, v):
        days.setdefault(r["date"], []).append(x - m)
    s = np.array([sum(d) for d in days.values()]); n = len(v)
    se = math.sqrt(float((s ** 2).sum())) / n * math.sqrt(len(s) / max(len(s) - 1, 1)) if len(s) > 1 else float("nan")
    return m, (m / se if se and se == se and se > 0 else float("nan")), len(days)


def ret(r):
    return dec(r["odds"]) - 1 if r["win"] else -1.0


def line(rows, label):
    if not rows:
        print(f"- {label}: none"); return
    w = sum(r["win"] for r in rows); m, t, nd = t_day(rows, ret)
    c = [r for r in rows if r.get("clv") is not None]
    cl = ""
    if len(c) >= 5:
        cm, ct, _ = t_day(c, lambda r: r["clv"]); cl = f" | against the close {100 * cm:+.2f}% on {len(c)} (t {ct:.2f}), beat it {sum(r['clv'] > 0 for r in c)}"
    print(f"- {label}: {w}-{len(rows) - w} ({100 * w / len(rows):.1f}%), books said {100 * np.mean([r['p'] for r in rows]):.1f}%, break-even {100 * np.mean([1 / dec(r['odds']) for r in rows]):.1f}%, "
          f"return {100 * m:+.1f}% a unit (t {t:.2f}, {nd} days){cl}")


def main():
    S = json.load(open(sys.argv[1]))
    LG = sys.argv[2].upper() if len(sys.argv) > 2 and sys.argv[2].strip() else None      # one league only, when asked
    mk = [r for r in S.get("market", {}).values() if r.get("win") in (0, 1) and not r.get("est") and r.get("edge", -1) >= MIN_EDGE and (LG is None or r["lg"] == LG)]
    print("# Books-only lane: the standing proof test" + (f", {LG} only" if LG else "") + "\n")
    if len(mk) < 20:
        print("Too few rows to read:", len(mk)); return
    ds = sorted({r["date"] for r in mk})
    print(f"Sides filed and graded: {len(mk)}, {ds[0]} to {ds[-1]}, {len(ds)} days. Average edge at filing {100 * np.mean([r['edge'] for r in mk]):.2f} points.\n")
    print("## Results")
    line(mk, "All filed")
    half = ds[len(ds) // 2]
    line([r for r in mk if r["date"] < half], f"First half of the days (before {half})"); line([r for r in mk if r["date"] >= half], f"Second half (from {half})")
    for lg in sorted({r["lg"] for r in mk}):
        line([r for r in mk if r["lg"] == lg], lg)
    line([r for r in mk if r["side"] == "Under"], "Unders"); line([r for r in mk if r["side"] != "Under"], "Overs")
    line([r for r in mk if not r.get("q")], "Not questionable"); line([r for r in mk if r.get("q")], "Questionable")
    for m in sorted({r["mkt"] for r in mk}):
        line([r for r in mk if r["mkt"] == m and r["side"] == "Under"], m + " unders"); line([r for r in mk if r["mkt"] == m and r["side"] != "Under"], m + " overs")
    if LG:
        for d in ds:
            z = [r for r in mk if r["date"] == d]; w = sum(r["win"] for r in z); u = sum(r["side"] == "Under" for r in z)
            print(f"  - {d}: {w}-{len(z) - w}, {u} unders and {len(z) - u} overs, {sum(ret(r) for r in z):+.2f} units")
    for b in sorted({r.get("book") or "?" for r in mk}, key=lambda b: -sum(1 for r in mk if (r.get("book") or "?") == b)):
        line([r for r in mk if (r.get("book") or "?") == b], "at " + b)
    for lo, hi in ((.01, .02), (.02, .03), (.03, 1)):
        line([r for r in mk if lo <= r["edge"] < hi], f"edge {100 * lo:.0f} to {100 * hi:.0f}" if hi < 1 else "edge 3 and up")
    fm, ft, _ = t_day(mk, ret)
    h1 = [r for r in mk if r["date"] < half]; h2 = [r for r in mk if r["date"] >= half]
    both = all(np.mean([ret(r) for r in h]) >= 0 for h in (h1, h2) if h)

    c = [r for r in mk if r.get("clv") is not None]
    print("\n## Against the close")
    if len(c) < 20:
        print("Too few sides with a closing number:", len(c)); print("\n## Verdict under file 68\nNOT PROVEN: no closing numbers to test."); return
    cm, ct, cd = t_day(c, lambda r: r["clv"])
    fv = lambda r: dec(r["odds"]) * r["p"] - 1                       # what the side was worth at filing, against the books' fair chance then
    mv = lambda r: (r["clv"] + 1) / dec(r["odds"]) - r["p"]          # closing fair chance minus the filing fair chance, for the filed side
    vm, _, _ = t_day(c, fv); mm, mt, _ = t_day(c, mv)
    print(f"- Sides with a closing number: {len(c)} of {len(mk)}, {cd} days.")
    print(f"- Closing line value: {100 * cm:+.2f}% average, t {ct:.2f} by day, beat the close on {sum(r['clv'] > 0 for r in c)} of {len(c)}.")
    print(f"- Built in: the same sides were worth {100 * vm:+.2f}% at filing. So {100 * (cm - vm):+.2f}% is what the market added or took away after filing.")
    print(f"- The move: the fair chance of the filed side went {100 * mm:+.2f} points from filing to the close (t {mt:.2f}); toward the side on {sum(mv(r) > 0 for r in c)}, against on {sum(mv(r) < 0 for r in c)}.")
    pc = [r for r in mk if r.get("pclv") is not None]
    if len(pc) >= 20:
        pm, pt, _ = t_day(pc, lambda r: r["pclv"]); print(f"- Against Pinnacle's close: {100 * pm:+.2f}% on {len(pc)} (t {pt:.2f}), beat it {sum(r['pclv'] > 0 for r in pc)}.")
    for lab, z in (("first half", [r for r in c if r["date"] < half]), ("second half", [r for r in c if r["date"] >= half])):
        if len(z) >= 10:
            a, b_, _ = t_day(z, mv); print(f"  - {lab}: move {100 * a:+.2f} points (t {b_:.2f}) on {len(z)}")
    w = [r for r in c if mv(r) > 0]; l = [r for r in c if mv(r) < 0]
    line(w, "Sides the market then moved toward"); line(l, "Sides the market then moved against")

    print("\n## Verdict under file 68")
    standing = ct >= 3.0 and len(c) >= 200 and fm >= 0
    if not standing or mt <= -2.0:
        v = "NOT PROVEN"
    elif mt >= 2.0:
        v = "PROVEN"
    else:
        v = "PRICE HELD"
    print(f"{v}: standing test {'passes' if standing else 'fails'} (closing line value t {ct:.2f} on {len(c)} tracked, needs 3.0 on 200; flat return {100 * fm:+.1f}% a unit, t {ft:.2f}); "
          f"the move after filing has t {mt:.2f} (needs 2.0 to count as the market confirming the side). "
          f"Both halves of the days at or above zero: {'yes' if both else 'no'}.")


if __name__ == "__main__":
    main()
