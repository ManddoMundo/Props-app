"""Lab (project file 94). Grades and reads the sides trail_scan.py kept. Prints counts and averages only.
Usage: python3 trail_read.py <folder with pickles> <half: look|confirm> [rules.json]"""
import sys, os, pickle, math, json, datetime
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import norm
P, HALF = sys.argv[1:3]; D = os.environ.get("FL_DATA", "/home/claude/props/data/"); rng = np.random.default_rng(94)
LO, HI = ("2026-12-02", "2026-12-15") if HALF == "look" else ("2026-12-16", "2026-12-29")
dec = lambda a: 1 + (a / 100 if a > 0 else 100 / -a); num = lambda s: pd.to_numeric(s, errors="coerce")


def results():
    R, G = {}, {}
    b = pd.read_parquet(D + "nba_pb_2027.parquet"); b = b[num(b.minutes).fillna(0) > 0]
    for r in b.itertuples():
        p, q, a = float(r.points), float(r.rebounds), float(r.assists); z = dict(player_points=p, player_rebounds=q, player_assists=a, player_threes=float(r.three_point_field_goals_made), player_points_rebounds_assists=p + q + a, player_points_rebounds=p + q, player_points_assists=p + a, player_rebounds_assists=q + a)
        R[("NBA", str(r.game_date)[:10], norm(r.athlete_display_name))] = z; G[("NBA", str(r.game_date)[:10], r.team_abbreviation)] = (float(r.team_score), float(r.opponent_team_score))
    g = pd.read_csv(D + "nfl_games.csv"); g = g[(g.season == 2026) & g.home_score.notna()]; wk = {}
    for r in g.itertuples():
        for t, x, y in ((r.home_team, r.home_score, r.away_score), (r.away_team, r.away_score, r.home_score)): G[("NFL", r.gameday, t)] = (x, y); wk[(r.week, t)] = r.gameday
    n = pd.read_csv(D + "nfl_pw_2026.csv", low_memory=False); tc = "team" if "team" in n else "recent_team"
    for r in n.itertuples():
        d = wk.get((r.week, getattr(r, tc)))
        if d: R[("NFL", d, norm(r.player_display_name))] = dict(player_pass_yds=r.passing_yards, player_pass_attempts=r.attempts, player_pass_completions=r.completions, player_pass_tds=r.passing_tds, player_rush_yds=r.rushing_yards, player_rush_attempts=r.carries, player_receptions=r.receptions, player_reception_yds=r.receiving_yards)
    c = pd.read_parquet(D + "cbb_pbox_2027.parquet"); c = c[num(c.minutes).fillna(0) > 0]
    for r in c.itertuples(): R[("CBB", str(r.game_date)[:10], norm(r.athlete_display_name))] = dict(player_points=float(r.points), player_rebounds=float(r.rebounds), player_assists=float(r.assists), player_threes=float(r.three_point_field_goals_made))
    return R, G


def cbb_scores(F):
    """{trail game: (away score, home score) in the trail's own order} by tip time and name."""
    import shadows
    s = pd.read_parquet(D + "cbb_sched_2027.parquet"); c = lambda a, b=None: s[a] if a in s else s[b]
    X = pd.DataFrame(dict(tip=pd.to_datetime(c("date"), utc=True, errors="coerce"), date=pd.to_datetime(c("game_date")), habbr=c("home_abbreviation"), hname=c("home_location"), hfull=c("home_display_name"),
                          aabbr=c("away_abbreviation"), aname=c("away_location"), afull=c("away_display_name"), hs=num(c("home_score")), as_=num(c("away_score")), done=c("status_type_completed").astype(bool)))
    X = X[X.done & (X.date >= "2026-12-01")].fillna({"habbr": "", "hname": "", "hfull": "", "aabbr": "", "aname": "", "afull": ""})
    Gm = {r.gid: dict(label=r.label, st=r.st) for r in F.drop_duplicates("gid").itertuples()}; T = shadows.tie_trail(Gm, X); out = {}; import cbb
    for g, r in T.items():
        h = Gm[g]["label"].partition(" @ ")[2]; k = lambda a, b, f: max(cbb._sim(h, a or "x"), cbb._sim(h, f or "x"), 1.0 if cbb.norm(h) == cbb.norm(b or "x") else 0)
        same = k(r.hname, r.habbr, r.hfull) >= k(r.aname, r.aabbr, r.afull); out[g] = (r.as_, r.hs) if same else (r.hs, r.as_)
    print(f"college games tied to a final score: {len(out)} of {len(Gm)}"); return out


def grade(lg, raw, R, G):
    F = pd.DataFrame(raw["rows"]); F["gid"] = [k[0] for k in F.k]; F["mkt"] = [k[1] for k in F.k]; F["sub"] = [k[2] for k in F.k]; F["day"] = F.st.str[:10]
    F = F[(F.day >= LO) & (F.day <= HI)].copy(); F["fam"] = np.where(F.mkt.isin(["h2h", "spreads", "totals"]), "game", "prop")
    F["ln"] = num(F.line); sc = cbb_scores(F[F.fam == "game"]) if lg == "CBB" and (F.fam == "game").any() else {}
    z = F[F.mkt == "spreads"]; vote = [0, 0]
    for r in z.itertuples():
        a, _, h = r.label.partition(" @ "); f = raw["fav"].get(r.gid)
        if f is None or abs(f - .5) < .08 or r.sub not in (a, h): continue
        vote[1] += 1; vote[0] += (r.ln < 0) == ((f > .5) == (r.sub == a))
    signed = vote[1] == 0 or vote[0] / vote[1] > .8; res = []
    if vote[1]: print(f"{lg}: spread rows read as {'signed' if signed else 'points laid'} ({vote[0]} of {vote[1]} fit the moneyline)")
    for r in F.itertuples():
        w = None
        if r.fam == "prop":
            x = R.get((lg, r.day, norm(r.sub))); y = x.get(r.mkt) if x else None
            if y is not None and y == y and y != r.ln: w = float((y > r.ln) == (r.s == 0))
        else:
            a, _, h = r.label.partition(" @ "); q = sc.get(r.gid) if lg == "CBB" else G.get((lg, r.day, a))
            if q and q[0] == q[0]:
                aw, hm = q
                if r.mkt == "h2h": w = float((aw > hm) == (r.s == 0)) if aw != hm else None
                elif r.mkt == "totals": w = float((aw + hm > r.ln) == (r.s == 0)) if aw + hm != r.ln else None
                elif r.sub in (a, h):
                    m = (aw - hm if r.sub == a else hm - aw) + (r.ln if signed else -abs(r.ln)); w = float((m > 0) == (r.s == 0)) if m else None
        res.append(w)
    F["w"] = res; F["pl"] = [np.nan if w is None else (dec(p) - 1 if w else -1.0) for w, p in zip(res, F.px)]
    ref = lambda c, k: c.get("P", c.get("C" if k != "C" else "C", c.get("X")))
    F["cf"] = [ref(c, k) for c, k in zip(F.cl, F.lead)]; F["of"] = [(a.get("P") if "P" in c else a.get("C") if "C" in c else a.get("X")) for a, c in zip(F["all"], F.cl)]
    F["clv"] = [np.nan if f is None else f * dec(p) - 1 for f, p in zip(F.cf, F.px)]; F["mv"] = [np.nan if f is None or o is None else f - o for f, o in zip(F.cf, F.of)]
    F["agree"] = [len(a) >= 2 and min(a.values()) * dec(p) > 1.0 for a, p in zip(F["all"], F.px)]
    F["cv"] = [a["C"] * dec(p) - 1 if "C" in a else np.nan for a, p in zip(F["all"], F.px)]; F["pv"] = [a["P"] * dec(p) - 1 if "P" in a else np.nan for a, p in zip(F["all"], F.px)]
    F["lnd"] = [np.nan if m is None or m2 is None else (m2 - m) * (1 if z == 0 else -1) for m, m2, z in zip(F.ml, F.ml2, F.s)]
    F["off"] = [np.nan if m is None else (m - l) * (1 if z == 0 else -1) for m, l, z in zip(F.ml, F.ln, F.s)]
    F["hrs"] = (F.start - F.t) / 3600; F["lg"] = lg; return F


def tday(v, d):
    q = pd.DataFrame(dict(v=v, d=d)).dropna()
    if len(q) < 10: return np.nan, np.nan, len(q)
    g = q.groupby("d").v.agg(["sum", "count"]); m = q.v.mean(); se = math.sqrt(((g["sum"] - m * g["count"]) ** 2).sum()) / len(q); return m, m / se if se else np.nan, len(q)


def line(F, lab):
    n0 = len(F); F = F[F.fill == True]; q = F[F.pl.notna()]
    if len(q) < 15: return f"| {lab} | {n0} | {len(q)} | too few | | | | | |"
    g = q.groupby("day").pl.agg(["sum", "count"]).values; ix = rng.integers(0, len(g), (3000, len(g))); b = g[ix, 0].sum(1) / g[ix, 1].sum(1); w = int(q.w.sum()); c, tc, nc = tday(F.clv, F.day); m, tm, _ = tday(F.mv, F.day)
    return f"| {lab} | {n0} | {len(q)} | {w}-{len(q) - w} | {q.pl.mean():+.1%} | {np.mean(b > 0):.0%} | {q.pl.sum():+.1f} | {c:+.2%} (t {tc:+.1f}, {nc}) | {m:+.2%} (t {tm:+.1f}) |"


def boot(q, by):
    g = q.groupby(by).pl.agg(["sum", "count"]).values; ix = rng.integers(0, len(g), (4000, len(g))); b = g[ix, 0].sum(1) / g[ix, 1].sum(1); return f"{np.mean(b > 0):.0%} above zero over {len(g)}, 5% low {np.percentile(b, 5):+.1%}"


def firm(A):
    """After the confirm read: how firm is it. Describes, does not choose."""
    for F in A:
        if F.lg.iloc[0] == "CBB": continue
        for nm, z in (("all", F), ("unders", F[F.s == 1]), ("overs", F[F.s == 0])):
            q = z[(z.fam == "prop") & (z.lead == "X") & (z.th == .05) & (z.stale == 0) & (z.fill == True) & z.pl.notna()].copy(); lg = F.lg.iloc[0]
            if len(q) < 20: continue
            q["one"] = q.day + q["sub"]; q["be"] = [1 / dec(p) for p in q.px]; print(f"\n## How firm: {lg} props, exchanges 5%+, {nm}\n")
            print(f"- {len(q)} sides, {q.pl.mean():+.1%}. By day: {boot(q, 'day')}. By game: {boot(q, 'gid')}. By player: {boot(q, 'one')}")
            print(f"- exchanges said {q.p.mean():.1%}, needed {q.be.mean():.1%}, won {q.w.mean():.1%}")
            f = q.sort_values("t").drop_duplicates("one"); print(f"- first side only for each player: {len(f)}, {int(f.w.sum())}-{len(f) - int(f.w.sum())}, {f.pl.mean():+.1%}. By game: {boot(f, 'gid')}")
            d = q.groupby("day").pl.agg(["sum", "count"]); b = d["sum"].idxmax(); r = q[q.day != b]; print(f"- without the best day ({b}, {d.loc[b, 'sum']:+.1f} on {int(d.loc[b, 'count'])}): {len(r)}, {r.pl.mean():+.1%}")
            g = q.groupby("gid").pl.sum().sort_values(ascending=False); r = q[~q.gid.isin(g.index[:3])]; print(f"- without the best 3 games ({g.iloc[:3].sum():+.1f}): {len(r)}, {r.pl.mean():+.1%}")
            c = q[q.clv.notna()]; r = q[q.clv.isna()]; print(f"- has a closing price: {len(c)}, {c.pl.mean():+.1%}; none: {len(r)}, {r.pl.mean():+.1%}")
            if lg == "NFL": print("- days: " + "; ".join(f"{i[5:]} {int(v['count'])} for {v['sum']:+.1f}" for i, v in d.iterrows()))
            print("- markets: " + "; ".join(f"{i[7:]} {len(v)} {v.pl.mean():+.0%}" for i, v in q.groupby("mkt"))); print("- books: " + "; ".join(f"{i} {len(v)} {v.pl.mean():+.0%}" for i, v in q.groupby("book")))


def ctrl(A):
    print("\n# Control: is it only the under, and Hard Rock alone")
    for F in A:
        lg = F.lg.iloc[0]; z = F[(F.fam == ("game" if lg == "CBB" else "prop")) & (F.lead == "X") & (F.stale == 0)]; print(f"\n## {lg}\n" + HEAD); b = z[z.th == 0]
        for s, n in ((1, "under / other side"), (0, "over / listed side")):
            for lo, hi in ((0, .02), (.02, .05), (.05, 1)):
                y = z[(z.th == .05) & (z.s == s)] if lo == .05 else b[(b.v >= lo) & (b.v < hi) & (b.s == s)]; print(line(y, f"{n}, first value {lo:.0%} to {hi:.0%}" if hi < 1 else f"{n}, 5%+"))
        for th in (0, .01, .02, .03, .05): print(line(z[(z.th == th) & (z.book == "hardrockbet")], f"Hard Rock {th:.0%}+"))
        for th in (0, .02): print(line(F[(F.fam == "prop") & (F.lead == "P") & (F.stale == 0) & (F.th == th) & (F.s == 1)], f"Pinnacle leader, unders {th:.0%}+"))


HEAD = "| | Seen | Filled and graded | Record | Return | Above zero | Units | Value at the close | Market's move |\n|---|---|---|---|---|---|---|---|---|"
NM = dict(P="Pinnacle", X="exchanges", C="other books")


def main():
    R, G = results(); A = []
    for lg in ("NBA", "NFL", "CBB"):
        f = f"{P}/{lg}.pkl"
        if os.path.exists(f):
            x = grade(lg, pickle.load(open(f, "rb")), R, G); A.append(x); y = x[(x.th == 0) & (x.stale == 0)]; print(f"{lg}: {len(x)} rows, graded {y.w.notna().mean():.0%}, filled {np.mean(y.fill == True):.0%}, with a close {y.cf.notna().mean():.0%}")
    F = pd.concat(A)
    if len(sys.argv) > 3:
        for nm, q in json.load(open(sys.argv[3])).items(): print("\n## " + nm + f"\n`{q}`\n" + HEAD); z = F.query(q); print(line(z, "all")); print(line(z[z.book == "hardrockbet"], "Hard Rock")); print(line(z[z.day < sorted(z.day.unique())[len(z.day.unique()) // 2]], "first half of these days")) if len(z) else None; print(line(z[z.s == 0], "over / listed side")); print(line(z[z.s == 1], "under / other side"))
        firm(A); ctrl(A)
        return
    for lg in ("NBA", "NFL", "CBB"):
        for fam in ("prop", "game"):
            z = F[(F.lg == lg) & (F.fam == fam)]
            if len(z) < 50: continue
            print(f"\n## {lg} {fam}s, half: {HALF}\n" + HEAD)
            for ld in "PXC":
                for th in (0.0, .01, .02, .03, .05):
                    for sl in (0, 1): print(line(z[(z.lead == ld) & (z.th == th) & (z.stale == sl)], f"{NM[ld]} {th:.0%}+{' stale' if sl else ''}"))
            for ld, th0 in (("P", .02), ("X", .03), ("X", .05), ("C", .02)):
                y = z[(z.lead == ld) & (z.th == th0) & (z.stale == 0)]; print(f"\n{NM[ld]} {th0:.0%}+, cut\n" + HEAD)
                if len(y) < 30: continue
                print(line(y[y.day <= "2026-12-08"], "Dec 2 to 8")); print(line(y[y.day > "2026-12-08"], "Dec 9 to 15"))
                print(line(y[y.cv >= 0], "other books see value too")); print(line(y[y.cv < 0], "other books see none")); print(line(y[y.cv.isna()], "under 3 other books on the line"))
                print(line(y[y.pv >= 0], "Pinnacle sees value too")); print(line(y[y.pv < 0], "Pinnacle sees none"))
                print(line(y[y.off.abs() < .01], "main line")); print(line(y[y.off >= .5], "easier than the main line")); print(line(y[y.off <= -.5], "harder than the main line"))
                print(line(y[y.px < -130], "price under -130")); print(line(y[(y.px >= -130) & (y.px <= -100)], "-130 to -100")); print(line(y[y.px > 0], "plus money"))
                v = y[(y.fill == True) & y.lnd.notna()]; print(f"| middle line after: toward {int((v.lnd > 0).sum())}, against {int((v.lnd < 0).sum())}, same {int((v.lnd == 0).sum())} | | | | | | | | |")
                for b in sorted(y.book.unique()): print(line(y[y.book == b], b))
                for a, b in ((0, 2), (2, 6), (6, 12), (12, 200)): print(line(y[(y.hrs >= a) & (y.hrs < b)], f"{a} to {b} hours out"))
                for m in sorted(y.mkt.unique()): print(line(y[y.mkt == m], m))
                print(line(y[y.s == 0], "over / listed side")); print(line(y[y.s == 1], "under / other side"))
                print(line(y[y.agree], "every leader agrees"))


if __name__ == "__main__": main()
