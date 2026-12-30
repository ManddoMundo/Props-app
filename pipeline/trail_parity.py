"""Lab: valuelane.py (day by day, in pieces) against trail_scan.py (one walk). Prints counts only, no results. Usage: python3 trail_parity.py <trail folder> <folder with pickles>"""
import os, sys, pickle, time
os.environ["FL_VALUE_SINCE"] = "2026-12-22"
import valuelane as V
T, P = sys.argv[1:3]
for lg, ln in (("NFL", "A"), ("NBA", "B")):
    fs = sorted(f for f in os.listdir(T) if f.startswith(lg + "_") and f.endswith(".enc") and "2026-12-20" <= f[4:14] <= "2026-12-27"); S = {"since": V.SINCE, "last": {}, "rows": {}}; days = sorted({f[4:14] for f in fs}); t0 = time.time(); c = {}
    def ld(f):
        if f not in c: c[f] = V.read(os.path.join(T, f))
        return c[f]
    one = []
    for d in days:
        for cut in ("12", "19", "99"):
            last = S["last"].get(lg); a = time.time(); V.walk(S, lg, [f for f in fs if f[4:14] >= (last or d)[:10] and f[4:17] <= f"{d}_{cut}"], ld); one.append(time.time() - a)
    mine = {k[2:]: r for k, r in S["rows"].items() if r["ln"] == ln}; raw = pickle.load(open(f"{P}/{lg}.pkl", "rb"))["rows"]
    b = {"|".join(w["k"]): w for w in raw if w["lead"] == "X" and w["th"] == .05 and w["stale"] == 0 and w["k"][1] in V.MK and "2026-12-22" <= w["st"][:10] <= "2026-12-27"}
    mine = {k: r for k, r in mine.items() if r["d"] <= "2026-12-27"}; both = set(mine) & set(b); s = sum(mine[k]["s"] == b[k]["s"] and str(mine[k]["l"]) == str(b[k]["line"]) for k in both)
    q = [k for k in both if mine[k]["b"] == b[k]["book"] and mine[k]["t"] == b[k]["t"]]; f = sum(bool(mine[k]["fill"]) == bool(b[k]["fill"]) for k in q)
    print(f"{lg}: lane {len(mine)}, one walk {len(b)}, in both {len(both)}, same side and line {s}, same book and minute {len(q)}, same fill {f} of those; with a close {sum(bool(mine[k].get('c')) for k in both)} against {sum(bool(b[k].get('cl')) for k in both)}; slowest step {max(one):.0f}s, all {time.time() - t0:.0f}s")
