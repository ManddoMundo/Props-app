"""Fair Line lab: the improvement-loop NFL model against the closing lines (project files 86 and 87). READ ONLY.
Prints counts and averages. Saves nothing, logs no pick, prints no player name and no price row.

Run: python3 nfl_loop_read.py <nfl_loop_pred.parquet> <folder of readable NFL_<day>.txt closing files> <games.csv>
The prediction file holds the frozen build's 50/50 number (new_*) and the shipped structure's (old_*) for every listed player,
each made from a fit on earlier seasons only.

Fixed before any price was opened:
  1. Miss of the books' middle line, the new number and the old number on the same player-games.
  2. Pull: how much of the gap between our number and the line the result follows (0 = the line is right, 1 = we are).
  3. Sides: our number 10% or more, and 20% or more, off the line; best price among the seven books at the most common line;
     flat one unit; t by game week.
Report only. File 56 closed price tests on 2025 and 2026, so nothing here can lift the NFL pause or open a lane. It answers one
question: is this model close enough to the books to be worth a shadow log on new games?
  WORTH A SHADOW LOG, for a market: pull above zero with t of 2.0 or more by game week in both seasons, and sides at 10% or more
  not below zero in either season. Anything else: the numbers get better on the page and no bet follows.
"""
import sys, os, re, unicodedata
import numpy as np, pandas as pd
BOOKS = ("hardrockbet", "draftkings", "fanduel", "betmgm", "williamhill_us", "betrivers", "fanatics")
MK = {"player_reception_yds": "rec_yds", "player_receptions": "rec", "player_rush_yds": "rush_yds", "player_pass_yds": "pass_yds"}
Y = {"rec_yds": "y_receiving_yards", "rec": "y_receptions", "rush_yds": "y_rushing_yards", "pass_yds": "y_passing_yards"}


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
        if len(p) != 6 or p[1] not in MK or p[0] not in BOOKS:
            continue
        try:
            line, ov, un = float(p[3]), float(p[4]), float(p[5])
        except ValueError:
            continue
        if ov and un:
            out.setdefault((norm(p[2]), MK[p[1]]), []).append((line, dec(ov), dec(un)))
    return out


def by_week(x, wk):
    w = x.groupby(wk).sum(); s = np.sqrt(((w - w.mean()) ** 2).sum())
    return float(w.sum() / s) if s > 0 else float("nan")


def pull(gap, res, wk):
    """slope through zero of (result - line) on (our number - line), sizes capped so one big game cannot carry it"""
    b = float((gap * res).sum() / (gap ** 2).sum()); e = gap * (res - b * gap)
    w = e.groupby(wk).sum(); return b, b / (np.sqrt((w ** 2).sum()) / (gap ** 2).sum())


def main():
    d = pd.read_parquet(sys.argv[1]); H = sys.argv[2].rstrip("/") + "/"
    g = pd.read_csv(sys.argv[3], low_memory=False); day = dict(zip(g.game_id, g.gameday))
    d = d[d.played & d.season.isin([2025, 2026])].copy(); d["day"] = d.game_id.map(day); d["k"] = d.name.map(norm)
    rows, quoted, hit = [], 0, 0
    for dy, x in d.groupby("day"):
        f = H + f"NFL_{dy}.txt"
        if not os.path.exists(f):
            continue
        q = read_day(f); x = x.drop_duplicates("k", keep=False).set_index("k"); quoted += len(q)
        for (nm, mk), v in q.items():
            if nm not in x.index or len(v) < 2:
                continue
            r = x.loc[nm]
            if not (r["new_" + mk] == r["new_" + mk]):      # outside the model's own relevance filter
                continue
            ln = [a[0] for a in v]; mid = float(np.median(ln)); c = {l: ln.count(l) for l in ln}
            line = sorted(c, key=lambda l: (-c[l], abs(l - mid), l))[0]; at = [a for a in v if a[0] == line]; hit += 1
            rows.append((r.season, r.week, mk, mid, line, max(a[1] for a in at), max(a[2] for a in at), r["new_" + mk], r["old_" + mk], r[Y[mk]]))
    t = pd.DataFrame(rows, columns=["season", "week", "mk", "mid", "line", "bo", "bu", "new", "old", "y"])
    print(f"player-props quoted {quoted}, scored {hit}")
    if not len(t):
        print("NO RESULT: the join found nothing"); sys.exit(1)
    t["wk"] = t.season * 100 + t.week; good = {}
    print("\n| Market | Season | Props | Books' line miss | New | Old | Overs hit | Pull, new (t) | Pull, old (t) |\n|---|---|---|---|---|---|---|---|---|")
    for (mk, s), x in t.groupby(["mk", "season"]):
        lim = .5 * x.line.clip(lower=1); res = (x.y - x.mid).clip(-3 * lim, 3 * lim)
        P = [pull((x[c] - x.mid).clip(-lim, lim), res, x.wk) for c in ("new", "old")]; z = x[x.y != x.line]
        print(f"| {mk} | {s} | {len(x)} | {(x.y-x.mid).abs().mean():.3f} | {(x.y-x.new).abs().mean():.3f} | {(x.y-x.old).abs().mean():.3f} | {100*(z.y>z.line).mean():.1f}% | {P[0][0]:.2f} ({P[0][1]:.2f}) | {P[1][0]:.2f} ({P[1][1]:.2f}) |")
        good[(mk, s)] = [P[0][1] >= 2]
    print("\n| Market | Season | Off by | Model | Record | Return a unit | t by week |\n|---|---|---|---|---|---|---|")
    for (mk, s), x in t.groupby(["mk", "season"]):
        for c in ("new", "old"):
            for th in (.10, .20):
                z = x[(x[c] - x.line).abs() >= th * x.line]; z = z[z.y != z.line]
                if not len(z):
                    continue
                ov = z[c] > z.line; w = np.where(ov, z.y > z.line, z.y < z.line); u = pd.Series(np.where(w, np.where(ov, z.bo, z.bu) - 1, -1.), index=z.index)
                print(f"| {mk} | {s} | {int(th*100)}%+ | {c} | {int(w.sum())}-{int((~w).sum())} | {100*u.mean():+.1f}% | {by_week(u, z.wk):.2f} |")
                if c == "new" and th == .10:
                    good[(mk, s)].append(u.mean() >= 0)
    print()
    for mk in Y:
        v = [a for (m, _), a in good.items() if m == mk]
        ok = len(v) == 2 and all(len(a) == 2 and all(a) for a in v)
        print(f"{mk}: {'WORTH A SHADOW LOG' if ok else 'no bet follows'}")


if __name__ == "__main__":
    main()
