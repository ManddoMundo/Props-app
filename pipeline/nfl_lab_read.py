"""Fair Line lab: the NFL read (project file 65, test P1). READ ONLY. Prints counts and averages, saves nothing, logs no pick.

P1, a rule taken whole from an outside project (sevroauasmo/nfl-betting-lab): when a WR, TE or RB is a surprise game-day
scratch (inactive, not listed Out or Doubtful, 10% or more of his club's targets over his previous 3 games), bet the under
on each remaining teammate's receptions and receiving yards. Scored on the closing files (ten minutes before each game,
which is after the inactive list), seven sportsbooks.

Pass, fixed in file 65 before anything was scored: 60 or more triggered club-games, pooled return above zero in 90% or
more of club-game resamples, and above zero in each season. A pass earns a shadow log. It does not lift the NFL pause.

Run:  python3 nfl_lab_read.py <data dir> <folder of readable NFL_<day>.txt closing files>
The data dir holds games.csv and, for 2024 to 2026, pw_<y>.csv, roster_<y>.parquet and inj_<y>.parquet (nfl_p1_triggers.py lists them).
"""
import sys, os, re, glob, unicodedata
import numpy as np, pandas as pd

D = sys.argv[1].rstrip("/") + "/"; H = sys.argv[2].rstrip("/") + "/"
sys.argv = [sys.argv[0], D]
import nfl_p1_triggers as T

BOOKS = ("hardrockbet", "draftkings", "fanduel", "betmgm", "williamhill_us", "betrivers", "fanatics")
MK = {"player_receptions": "rec", "player_reception_yds": "rec_yds"}
STAT = {"rec": "receptions", "rec_yds": "receiving_yards"}
POS = ("WR", "TE", "RB")
N_BOOT = 1000
TEST_END = "2026-11-26"      # the last game day in the Dec 19 test (project file 67)
FWD_FROM = "2026-12-20"      # the first game day after the rule was adopted here


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[.'\-]", " ", s); s = re.sub(r"\b(jr|sr|ii|iii|iv|v)\b", " ", s)
    return " ".join(s.split())


def dec(a):
    return 1 + (a / 100.0 if a > 0 else 100.0 / -a)


def read_day(path):
    """{(player name as the books spell it, market): [(book, line, over, under), ...]} for one closing file."""
    out = {}
    for ln in open(path, encoding="utf-8", errors="replace"):
        p = ln.rstrip("\n").split("|")
        if len(p) != 6 or p[1] not in MK:
            continue
        try:
            line, ov, un = float(p[3]), float(p[4]), float(p[5])
        except ValueError:
            continue
        if ov == 0 or un == 0:
            continue
        out.setdefault((norm(p[2]), MK[p[1]]), []).append((p[0], line, ov, un))
    return out


def price(q):
    """From one player's quotes: the line most of the seven books hang, the fair over chance there, the best under price
    there, and Hard Rock's own line and under price."""
    q7 = [x for x in q if x[0] in BOOKS]
    if len(q7) < 2:
        return None
    lines = [x[1] for x in q7]; med = float(np.median(lines))
    cnt = {}
    for l in lines:
        cnt[l] = cnt.get(l, 0) + 1
    line = sorted(cnt, key=lambda l: (-cnt[l], abs(l - med), l))[0]
    at = [x for x in q7 if x[1] == line]
    fair = float(np.mean([(1 / dec(x[2])) / (1 / dec(x[2]) + 1 / dec(x[3])) for x in at]))
    hr = next((x for x in q7 if x[0] == "hardrockbet"), None); nv = next((x for x in q if x[0] == "novig" and x[1] == line), None)
    return dict(line=line, n_at=len(at), fair_over=fair, best_under=max(dec(x[3]) for x in at), hr=None if hr is None else (hr[1], dec(hr[3])),
                novig=None if nv is None else dec(nv[3]))


def main():
    g = pd.read_csv(D + "games.csv", low_memory=False)
    rows, unmatched, seen = [], 0, 0
    trig = {}
    for S in (2025, 2026):
        for sh in (0.10, 0.15):
            t = T.triggers(S, sh)
            for r in t.itertuples():
                trig.setdefault((S, r.week, r.team), dict(ids=set(), share={}, wk1=False))
                e = trig[(S, r.week, r.team)]; e["ids"].add(r.gsis_id); e["share"][r.gsis_id] = max(e["share"].get(r.gsis_id, 0), r.share); e["wk1"] |= r.weeks_since == 99
        pw = pd.read_csv(D + f"pw_{S}.csv", low_memory=False)
        pw = pw[pw.position.isin(POS)][["player_id", "player_display_name", "position", "week", "team", "receptions", "receiving_yards"]]
        gs = g[g.season == S]
        for day, gd in gs.groupby("gameday"):
            f = H + f"NFL_{day}.txt"
            if not os.path.exists(f):
                continue
            Q = read_day(f); wk = int(gd.week.iloc[0]); teams = set(gd.home_team) | set(gd.away_team)
            px = pw[(pw.week == wk) & pw.team.isin(teams)]
            names = {}
            for r in px.itertuples():
                names.setdefault(norm(r.player_display_name), []).append(r)
            for (nm, mk), q in Q.items():
                seen += 1
                c = names.get(nm)
                if not c or len(c) != 1:
                    unmatched += 1; continue
                r = c[0]; p = price(q)
                if p is None:
                    continue
                e = trig.get((S, wk, r.team))
                if e and r.player_id in e["ids"]:
                    continue
                act = float(getattr(r, STAT[mk]) or 0)
                rows.append(dict(season=S, week=wk, day=str(day), team=r.team, cg=f"{S}_{wk}_{r.team}", mk=mk, line=p["line"], act=act, fair_over=p["fair_over"], best_under=p["best_under"],
                                 hr_line=None if p["hr"] is None else p["hr"][0], hr_under=None if p["hr"] is None else p["hr"][1], novig=p["novig"],
                                 trig10=bool(e and max(e["share"].values()) >= 0.10), trig15=bool(e and max(e["share"].values()) >= 0.15), wk1=bool(e and e["wk1"])))
    d = pd.DataFrame(rows)
    if d.empty:
        print("no rows: no closing file matched a game day"); return
    d = d[d.act != d.line].copy(); d["over"] = (d.act > d.line).astype(int); d["ret"] = np.where(d.over == 0, d.best_under - 1, -1.0)
    every = d; d = every[every.day <= TEST_END]      # the Dec 19 test is frozen on its own games; later games are counted apart, below
    print("# NFL lab read: test P1, surprise scratches and teammates' receiving unders\n")
    print(f"Closing files read for {d.groupby('season').week.nunique().to_dict()} weeks by season. Book rows seen {seen}, not matched to one player {unmatched} ({100 * unmatched / max(seen, 1):.1f}%). Pushes left out.\n")

    def block(name, x):
        if x.empty:
            print(f"- {name}: none"); return None
        cg = x.cg.nunique(); rng = np.random.default_rng(11); ids = x.cg.unique(); by = {k: v.ret.to_numpy() for k, v in x.groupby("cg")}
        bs = [float(np.concatenate([by[k] for k in rng.choice(ids, len(ids))]).mean()) for _ in range(N_BOOT)]
        print(f"- {name}: {cg} club-games, {len(x)} props | overs hit {100 * x.over.mean():.1f}% against a fair {100 * x.fair_over.mean():.1f}% | under at the best book {int((x.over == 0).sum())}-{int(x.over.sum())}, "
              f"{100 * x.ret.mean():+.1f}% a unit (95% range {100 * np.percentile(bs, 2.5):+.1f}% to {100 * np.percentile(bs, 97.5):+.1f}%, above zero in {100 * np.mean(np.array(bs) > 0):.0f}% of resamples)")
        return cg, float(x.ret.mean()), float(np.mean(np.array(bs) > 0))

    print("## Every receiving prop on file (the normal under lean)")
    base = d[~d.trig10]
    block("No trigger, both markets", base)
    for mk in ("rec", "rec_yds"):
        block(f"No trigger, {mk}", base[base.mk == mk])
    print("\n## P1 as written: 10% or more of targets")
    t = d[d.trig10]; p = block("Triggered club-games, both markets", t)
    for mk in ("rec", "rec_yds"):
        block(f"  {mk}", t[t.mk == mk])
    seas = {}
    for S in (2025, 2026):
        r = block(f"  season {S}", t[t.season == S]); seas[S] = r
    block("  leaving out week 1 triggers whose last game was a season earlier", t[~t.wk1])
    if len(t):
        gap = (t.over.mean() - t.fair_over.mean()) - (base.over.mean() - base.fair_over.mean())
        print(f"- Overs against fair, triggered minus the rest: {100 * gap:+.1f} points")
        h = t[t.hr_line.notna()].copy()
        if len(h):
            h = h[h.act != h.hr_line]; hr = np.where(h.act < h.hr_line, h.hr_under - 1, -1.0)
            print(f"- At Hard Rock's own line and price: {int((hr > 0).sum())}-{int((hr < 0).sum())}, {100 * hr.mean():+.1f}% a unit")
        nv = t[t.novig.notna()]
        if len(nv):
            r = np.where(nv.over == 0, nv.novig - 1, -1.0); print(f"- At Novig where it listed the same line: {int((r > 0).sum())}-{int((r < 0).sum())}, {100 * r.mean():+.1f}% a unit")
    print("\n## Reported only: 15% or more of targets")
    block("Triggered club-games, both markets", d[d.trig15])
    print("\n## Verdict under file 65")
    if p is None:
        print("No triggered props. NOT SCORED.")
    else:
        ok = p[0] >= 60 and p[2] >= 0.90 and all(seas[S] is not None and seas[S][1] > 0 for S in seas)
        print(f"{'PASS' if ok else 'FAIL'}: club-games {p[0]} (needs 60), above zero in {100 * p[2]:.0f}% of resamples (needs 90%), by season "
              + ", ".join(f"{S} {'none' if seas[S] is None else '%+.1f%%' % (100 * seas[S][1])}" for S in seas) + " (each needs to be above zero).")
    print(f"\n## New games: the shadow count (games after {TEST_END}, none of them in the test above)")
    nw = every[every.day > TEST_END]
    if nw.empty:
        print("- No closing file after the test window yet.")
    else:
        print(f"- Game days on file after the test window: {nw.day.nunique()}, last {nw.day.max()}")
        block("No trigger, both markets", nw[~nw.trig10])
        r = block("Triggered club-games (10% of targets), both markets", nw[nw.trig10])
        block("  of those, games from " + FWD_FROM + " on (after the rule was adopted here)", nw[nw.trig10 & (nw.day >= FWD_FROM)])
        block("Reported only: 15% of targets", nw[nw.trig15])
        x = nw[nw.trig10]
        if r is not None:
            gap = 100 * (x.fair_over.mean() - x.over.mean())
            if r[0] < 40:
                print(f"- Read point: 40 new club-games. So far {r[0]}. No verdict yet.")
            else:
                print(f"- Read point reached ({r[0]} club-games). Rule from file 67: above zero in 80% of resamples and overs at least 2 points under fair. "
                      f"Now: {100 * r[2]:.0f}% of resamples, overs {gap:+.1f} points under fair, return {100 * r[1]:+.1f}%. "
                      + ("CANDIDATE for the paper record: take it to Armanddo." if r[2] >= 0.80 and gap >= 2 else "DROPPED." if r[1] <= 0 else "NOT MET: keep counting to 80 club-games, then read once more."))
    print("\nA teammate who dressed and has no stat line is left out, not graded as zero, which works against the under. The rule's authors back tested 2023 to 2026, so these are the same games with our prices.")


if __name__ == "__main__":
    main()
