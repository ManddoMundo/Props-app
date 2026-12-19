# Fair Line lab: the college props read and the first-line replay (v4.27.0). Hand-run from Actions ("CBB lab read").
# READ ONLY. It opens the books and the BestBook trail, counts, prints a report and saves nothing. It prices nothing for the
# desk, logs no pick and changes no file. Only counts and averages are printed: no book price and no row leaves the books.
#
#   python3 cbb_lab_read.py props            the planned read of the college props shadow book (project docs 33, 35, 61)
#   python3 cbb_lab_read.py first            the game model against the first line the trail ever saw, Dec 2 on (project doc 61)
#   python3 cbb_lab_read.py all              both
# Needs: the books unpacked under /home/claude/props (site_job.sh open), this season's three college files in data/, and for
# "first" the bb-trail branch checked out at $FL_TRAIL (default ./trail) with RELAY_PASS set.
import os, sys, json, gzip, math, subprocess, datetime, collections
import numpy as np, pandas as pd

P = "/home/claude/props/"; CB = P + "out/cbb/"
SPORTSBOOKS = ("hardrockbet", "draftkings", "fanduel", "betmgm", "betrivers", "fanatics", "pinnacle")
OUT = {}


def dec(a): a = float(a); return 1 + (a / 100 if a > 0 else 100 / -a)
def imp(a): return 1 / dec(a)


def rec(R, won="won", u="u"):
    n = len(R); w = sum(1 for e in R if e[won]); units = float(sum(e[u] for e in R))
    us = [e[u] for e in R]; sd = float(np.std(us, ddof=1)) if n > 1 else 0.0
    return dict(n=n, w=w, l=n - w, units=round(units, 2), roi=round(100 * units / n, 1) if n else None, t=round(units / n / (sd / math.sqrt(n)), 2) if n > 1 and sd > 0 else None)


def row(label, r):
    if not r["n"]: return f"| {label} | 0-0 | | | | |"
    return f"| {label} | {r['w']}-{r['l']} | {100 * r['w'] / r['n']:.1f}% | {r['units']:+.2f} | {r['roi']:+.1f}% | {r['t'] if r['t'] is not None else ''} |"


HEAD = "| Slice | Record | Win rate | Units | Return a bet | t |\n|---|---|---|---|---|---|"


def table(title, rows):
    print(f"\n### {title}\n\n{HEAD}"); [print(row(a, b)) for a, b in rows]


# ------------------------------------------------------------------------------------------------ the props read
def props_read():
    import cbb_pl
    S = json.load(open(CB + "pshadow.json")); A = list(S["rows"].values()); R = [e for e in A if e["st"] == "done"]
    st = collections.Counter(e["st"] for e in A)
    print(f"## College props shadow book: the read\n\nSince {S.get('since')}. Rows: {len(A)} ({dict(st)}). Graded {len(R)}. Pick rule: model {int(100 * cbb_pl.PICK_GAP)}% or more above the books on its own side.")
    sg = cbb_pl.sgap; PK = [e for e in R if cbb_pl.is_pick(e)]
    table("Every graded line, the model's side at the price logged", [("All lines", rec(R)), ("Hard Rock posted the line", rec([e for e in R if e["hr"]])), ("Line from another book", rec([e for e in R if not e["hr"]])),
                                                                     ("Model side over", rec([e for e in R if e["sd"] == "o"])), ("Model side under", rec([e for e in R if e["sd"] == "u"]))]
          + [(f"{mk}", rec([e for e in R if e["mk"] == mk])) for mk in ("pts", "reb", "ast", "fg3")])
    table("The pick rule", [("All picks", rec(PK)), ("Overs", rec([e for e in PK if e["sd"] == "o"])), ("Unders", rec([e for e in PK if e["sd"] == "u"])),
                            ("At Hard Rock's line and price", rec([e for e in PK if e["hr"]])), ("Other books", rec([e for e in PK if not e["hr"]]))]
          + [(mk, rec([e for e in PK if e["mk"] == mk])) for mk in ("pts", "reb", "ast", "fg3")]
          + [(f"{mk} {sd}", rec([e for e in PK if e["mk"] == mk and e["sd"] == s])) for mk in ("pts", "reb", "ast", "fg3") for s, sd in (("o", "over"), ("u", "under"))]
          + [(f"logged at the {k} pull", rec([e for e in PK if e.get("run") == k])) for k in ("midday", "evening")]
          + [(f"week of {a}", rec([e for e in PK if a <= e["d"] <= b])) for a, b in (("2026-12-01", "2026-12-07"), ("2026-12-08", "2026-12-14"), ("2026-12-15", "2026-12-21"), ("2026-12-22", "2026-12-28"))])
    GB = ((-1, 0), (0, .05), (.05, .10), (.10, .15), (.15, .20), (.20, .30), (.30, 1.01))
    nm = lambda lo, hi: "books above the model" if lo < 0 else f"{int(lo * 100)}% to {int(hi * 100)}%" if hi <= 1 else f"{int(lo * 100)}%+"
    table("By gap (model's chance for its side minus the books')", [(nm(lo, hi), rec([e for e in R if lo <= sg(e) < hi])) for lo, hi in GB])
    table("By gap, overs", [(nm(lo, hi), rec([e for e in R if e["sd"] == "o" and lo <= sg(e) < hi])) for lo, hi in GB])
    table("By gap, unders", [(nm(lo, hi), rec([e for e in R if e["sd"] == "u" and lo <= sg(e) < hi])) for lo, hi in GB])
    table("By gap, Hard Rock lines only", [(nm(lo, hi), rec([e for e in R if e["hr"] and lo <= sg(e) < hi])) for lo, hi in GB])
    PB = ((-10000, -150, "-150 or shorter"), (-150, -125, "-149 to -126"), (-125, -110, "-125 to -111"), (-110, 100, "-110 to -100"), (100, 10000, "even money or longer"))
    table("Picks by the price logged", [(nmb, rec([e for e in PK if lo <= e["px"] < hi])) for lo, hi, nmb in PB])
    # blind under: how often the player finished under the line, whatever the model said
    ur = lambda Z: (sum(1 for e in Z if not e["over"]), len(Z))
    print("\n### Blind under (share of graded lines that finished under)\n\n| Lines | Under | Of | Share |\n|---|---|---|---|")
    for lab, Z in (("All graded lines", R), ("Pick lines", PK), ("Pick lines, model side over", [e for e in PK if e["sd"] == "o"]), ("Pick lines, model side under", [e for e in PK if e["sd"] == "u"]), ("Hard Rock lines", [e for e in R if e["hr"]])) + tuple((mk, [e for e in R if e["mk"] == mk]) for mk in ("pts", "reb", "ast", "fg3")):
        a, b = ur(Z); print(f"| {lab} | {a} | {b} | {100 * a / b:.1f}% |" if b else f"| {lab} | 0 | 0 | |")
    print("\n### Are the stated over chances honest\n\n| Model said over | Came in over | Books said (no vig) | Lines |\n|---|---|---|---|")
    for lo, hi in ((0, .2), (.2, .3), (.3, .4), (.4, .45), (.45, .5), (.5, .55), (.55, .6), (.6, .7), (.7, 1.01)):
        Z = [e for e in R if lo <= e["po"] < hi]
        if Z: print(f"| {100 * np.mean([e['po'] for e in Z]):.1f}% | {100 * np.mean([e['over'] for e in Z]):.1f}% | {100 * np.mean([e['nv'] for e in Z]):.1f}% | {len(Z)} |")
    print("\n### Average miss and lean, by stat (push and void rows left out)\n\n| Stat | Lines | Model miss | Line miss | Player minus model | Player minus line |\n|---|---|---|---|---|---|")
    for mk in ("pts", "reb", "ast", "fg3"):
        Z = [e for e in R if e["mk"] == mk]
        if Z: print(f"| {mk} | {len(Z)} | {np.mean([abs(e['y'] - e['mu']) for e in Z]):.3f} | {np.mean([abs(e['y'] - e['l']) for e in Z]):.3f} | {np.mean([e['y'] - e['mu'] for e in Z]):+.3f} | {np.mean([e['y'] - e['l'] for e in Z]):+.3f} |")
    days = sorted({e["d"] for e in PK}); print(f"\nPick days: {len(days)}. Picks a day: median {int(np.median([sum(1 for e in PK if e['d'] == d) for d in days])) if days else 0}, most {max([sum(1 for e in PK if e['d'] == d) for d in days]) if days else 0}. Open picks now: {sum(1 for e in A if e['st'] == 'open' and cbb_pl.is_pick(e))}.")
    # candidate P2 (project doc 61): pull the stated over chance toward the books' with one factor. The factor is fitted on rows logged
    # through Dec 18, 2026 and never refitted; rows logged from Dec 20 on are the forward test. Pass: 500 or more new rows and a lower log loss.
    ll = lambda Z, f: float(np.mean([-(math.log(min(max(e["nv"] + f * (e["po"] - e["nv"]), 1e-4), 1 - 1e-4)) if e["over"] else math.log(min(max(1 - e["nv"] - f * (e["po"] - e["nv"]), 1e-4), 1 - 1e-4))) for e in Z])) if Z else float("nan")
    FIT = [e for e in R if e["d"] <= "2026-12-18"]; NEW = [e for e in R if e["d"] >= "2026-12-20"]
    grid = [i / 20 for i in range(0, 31)]; fbest = min(grid, key=lambda f: ll(FIT, f)) if FIT else 1.0
    print(f"\n### Candidate P2: honest chances\n\nFactor fitted on the {len(FIT)} rows through Dec 18: {fbest:.2f} (1.00 is the model as it is, 0.00 is the books' own chance). Log loss on those rows: model {ll(FIT, 1.0):.4f}, with the factor {ll(FIT, fbest):.4f}, books alone {ll(FIT, 0.0):.4f}.")
    print(f"Forward test, rows logged from Dec 20: {len(NEW)} graded. " + (f"Log loss: model {ll(NEW, 1.0):.4f}, with the factor {ll(NEW, fbest):.4f}, books alone {ll(NEW, 0.0):.4f}. " + ("Enough rows to read: " + ("PASS" if ll(NEW, fbest) < ll(NEW, 1.0) else "FAIL") if len(NEW) >= 500 else "Not enough rows yet (500 needed).") if NEW else "None yet."))
    OUT["p2"] = dict(f=fbest, fit_n=len(FIT), new_n=len(NEW), ll_fit=[ll(FIT, 1.0), ll(FIT, fbest), ll(FIT, 0.0)], ll_new=[ll(NEW, 1.0), ll(NEW, fbest), ll(NEW, 0.0)] if NEW else None)
    OUT["props"] = dict(all=rec(R), picks=rec(PK), picks_o=rec([e for e in PK if e["sd"] == "o"]), picks_u=rec([e for e in PK if e["sd"] == "u"]), picks_hr=rec([e for e in PK if e["hr"]]))


# ------------------------------------------------------------------------------------------------ the first-line replay
def decrypt(path):
    r = subprocess.run(["openssl", "enc", "-d", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-pass", "env:RELAY_PASS", "-in", path], capture_output=True, check=True)
    return gzip.decompress(r.stdout).decode("utf8")


def main_line(lines):
    """Of one book's lines in one market for one game ({(subject, line): (yes, no)}), the one priced nearest to even."""
    best = None
    for (sub, ln), (y, n) in lines.items():
        if not y or not n: continue
        try: d = abs(imp(y) - imp(n)); L = float(ln)
        except Exception: continue
        if best is None or d < best[0]: best = (d, sub, L, int(float(y)), int(float(n)))
    return best[1:] if best else None


def trail_scan(tdir, d0, d1):
    """Walk the college trail in time order. For every game: the first and the last main line each book showed, with times."""
    from zoneinfo import ZoneInfo
    ET = ZoneInfo("America/New_York")
    files = sorted(f for f in os.listdir(tdir) if f.startswith("CBB_") and f.endswith(".txt.gz.enc") and d0 <= f[4:14] <= d1)
    G = {}; state = {}; bad = 0
    for f in files:
        ts = datetime.datetime.strptime(f[4:14] + f[15:21], "%Y-%m-%d%H%M%S").replace(tzinfo=ET)
        try: text = decrypt(os.path.join(tdir, f))
        except Exception: bad += 1; state = {}; continue
        head, _, body = text.partition("\n")
        if " full" in head: state = {}
        gid = None; touched = set()
        for r in body.split("\n"):
            if r.startswith("# game: "):
                parts = r[8:].split(" | "); gid = parts[1] if len(parts) > 1 else r[8:]
                g = G.setdefault(gid, dict(label=parts[0], st=parts[2] if len(parts) > 2 else "", first={}, last={}, seen=ts)); touched.add(gid); state.setdefault(gid, {}); continue
            if not r or r.startswith("#") or gid is None: continue
            c = r.split("|")
            if len(c) != 7 or c[1] not in ("spreads", "totals") or c[0] not in SPORTSBOOKS: continue
            d = state[gid].setdefault((c[1], c[0]), {})
            if not c[4] and not c[5]: d.pop((c[2], c[3]), None)
            else: d[(c[2], c[3])] = (c[4], c[5])
        for gid in touched if " full" not in head else list(state):
            g = G.get(gid)
            if g is None: continue
            try: start = datetime.datetime.strptime(g["st"][:16], "%Y-%m-%d %H:%M").replace(tzinfo=ET)
            except Exception: start = None
            if start is not None and ts >= start: continue
            for (mk, bk), lines in state.get(gid, {}).items():
                m = main_line(lines)
                if not m: continue
                g["first"].setdefault((mk, bk), m + (ts,)); g["last"][(mk, bk)] = m + (ts,)
    return G, len(files), bad


def first_read():
    import cbb
    tdir = os.path.join(os.environ.get("FL_TRAIL") or "trail", "data", "trail")
    today = cbb.now_et().date(); d0 = os.environ.get("FL_FROM") or "2026-12-02"; d1 = str(today)
    G, nf, bad = trail_scan(tdir, d0, d1)
    M = cbb.model(); X = M["X"]; D = X[X.done & (X.date >= pd.Timestamp(d0))].copy()
    print(f"\n## The game model against the first line the trail saw\n\nTrail files read: {nf} ({bad} unreadable), {d0} to {d1}. Trail games: {len(G)}. Finished Division I games in the window: {len(D)}.")
    # tie each trail game to a schedule game: tip time within 45 minutes, both teams by abbreviation or by name
    key = lambda s: cbb.norm(s).replace(" ", "")
    rowsX = [(r, r.tip.tz_convert("America/New_York") if r.tip == r.tip else None) for r in D.itertuples()]
    matched = {}; miss = 0; ex = []
    for gid, g in G.items():
        a, _, h = g["label"].partition(" @ ")
        try: st = pd.Timestamp(g["st"][:16], tz="America/New_York") if len(g["st"]) >= 16 and ":" in g["st"][:16] else None      # a start with no clock time is matched by its day
        except Exception: st = None
        best, bs, flip = None, 0.0, False
        for r, tip in rowsX:
            if st is not None and tip is not None and abs((tip - st).total_seconds()) > 45 * 60: continue
            if st is None and str(r.date.date()) != g["st"][:10]: continue
            sim = lambda nm, ab, loc, full: 1.0 if key(nm) in (key(ab), key(loc), key(full)) else max(cbb._sim(nm, loc), cbb._sim(nm, full))
            s1 = min(sim(h, r.habbr, r.hname, r.hfull), sim(a, r.aabbr, r.aname, r.afull)); s2 = min(sim(h, r.aabbr, r.aname, r.afull), sim(a, r.habbr, r.hname, r.hfull))
            if max(s1, s2) > bs: best, bs, flip = r, max(s1, s2), s2 > s1
        if best is None or bs < 0.82:
            miss += 1
            if len(ex) < 6 and g["st"][:10] < str(today): ex.append(f"{g['label']} ({g['st']}, best {bs:.2f})")
            continue
        matched[gid] = (best, flip)
    todo = sum(1 for g in G.values() if g["st"][:10] >= str(today))
    print(f"Trail games tied to a finished schedule game: {len(matched)}. Not tied: {miss}, of which {todo} are today's or later (not finished). The rest are non Division I opponents or names too different." + (f" Examples not tied: {'; '.join(ex)}." if ex else ""))
    if not matched: print("Nothing to score."); return
    closes = cbb.load_lines()
    # which way round is a spread row written? Test both readings against ESPN's closing number.
    def home_spread(m, home_nm, away_nm, how):
        sub, L = m[0], m[1]; is_home = key(sub) == key(home_nm); is_away = key(sub) == key(away_nm)
        if not (is_home or is_away): return None
        if how == "signed": return L if is_home else -L
        return -abs(L) if is_home else abs(L)
    agree = {"signed": [0, 0], "laid": [0, 0]}; nosub = 0
    for gid, (r, flip) in matched.items():
        g = G[gid]; a, _, h = g["label"].partition(" @ "); home_nm, away_nm = (a, h) if flip else (h, a)
        m = g["last"].get(("spreads", "hardrockbet")) or next((v for (mk, bk), v in g["last"].items() if mk == "spreads"), None); c = (closes.get(int(r.game_id)) or {}).get("s")
        if not m or c is None: continue
        for how in agree:
            hs = home_spread(m, home_nm, away_nm, how)
            if hs is None: nosub += 1; break
            agree[how][1] += 1; agree[how][0] += abs(hs - float(c)) <= 2.5
    how = max(agree, key=lambda k: agree[k][0] / max(agree[k][1], 1))
    print(f"Spread rows read as \"{how}\" ({agree[how][0]} of {agree[how][1]} within 2.5 points of ESPN's closing number; the other reading {agree['laid' if how == 'signed' else 'signed'][0]} of {agree['laid' if how == 'signed' else 'signed'][1]}). Rows whose team matched neither side: {nosub}.")
    if agree[how][1] and agree[how][0] / agree[how][1] < 0.85: print("WARNING: under 85% agreement. Treat the spread tables below as unverified.")

    def settle(side, hs, px, m):
        v = (m + hs) if side == "h" else -(m + hs)
        if v == 0: return None, 0.0
        return (1, dec(px) - 1) if v > 0 else (0, -1.0)

    def lane(pick_of, label, thr_list, books):
        """pick_of(g, r, flip) -> (home spread, price home, price away, time first seen, home spread at the last pull before tip) or None."""
        rows = []
        for gid, (r, flip) in matched.items():
            if r.neutral: continue
            q = pick_of(G[gid], r, flip)
            if not q: continue
            hs, ph, pa, ts, last = q; gap = float(r.p) + hs; side = "h" if gap > 0 else "a"; m = float(r.hs - r.as_)
            won, u = settle(side, hs, ph if side == "h" else pa, m)
            if won is None: continue
            cl = (closes.get(int(r.game_id)) or {}).get("s"); mv = None
            if last is not None: mv = (hs - last) if side == "h" else (last - hs)      # points the line moved toward the pick by the last pull
            wonc = None
            if cl is not None:
                wc, _ = settle(side, float(cl), -110, m); wonc = wc
            tip = r.tip.tz_convert("America/New_York") if r.tip == r.tip else None
            hrs = (tip - pd.Timestamp(ts)).total_seconds() / 3600 if tip is not None else None
            rows.append(dict(gap=abs(gap), won=won, u=u, mv=mv, wonc=wonc, hrs=hrs, fav=(side == "h") == (hs < 0), d=str(r.date.date())))
        tab = [(f"Every home-court game, model side", rec(rows))]
        for t in thr_list: tab.append((f"Model {t}+ points off", rec([e for e in rows if e["gap"] >= t])))
        Z = [e for e in rows if e["gap"] >= 2.0]
        tab += [("2+ off, pick on the favourite", rec([e for e in Z if e["fav"]])), ("2+ off, pick on the underdog", rec([e for e in Z if not e["fav"]]))]
        for lo, hi, nmh in ((12, 1e9, "first seen 12+ hours before tip"), (6, 12, "6 to 12 hours"), (3, 6, "3 to 6 hours"), (0, 3, "under 3 hours")):
            tab.append((f"2+ off, {nmh}", rec([e for e in Z if e["hrs"] is not None and lo <= e["hrs"] < hi])))
        table(label, tab)
        mvz = [e["mv"] for e in Z if e["mv"] is not None]; moved = [x for x in mvz if x != 0]
        zc = [e for e in Z if e["wonc"] is not None]
        print(f"\n2+ off picks: line moved on {len(moved)} of {len(mvz)}, toward the pick on {sum(1 for x in moved if x > 0)}, average move {np.mean(mvz) if mvz else 0:+.2f} points. Same picks at ESPN's closing number: {sum(e['wonc'] == 1 for e in zc)}-{sum(e['wonc'] == 0 for e in zc)}. Median hours before tip when first seen: {np.median([e['hrs'] for e in Z if e['hrs'] is not None]) if Z else 0:.1f}.")
        return rows

    def hr_first(g, r, flip):
        a, _, h = g["label"].partition(" @ "); home_nm, away_nm = (a, h) if flip else (h, a)
        f = g["first"].get(("spreads", "hardrockbet")); l = g["last"].get(("spreads", "hardrockbet"))
        if not f: return None
        hs = home_spread(f, home_nm, away_nm, how)
        if hs is None: return None
        sub_home = key(f[0]) == key(home_nm); ph, pa = (f[2], f[3]) if sub_home else (f[3], f[2])
        return hs, ph, pa, f[4], home_spread(l, home_nm, away_nm, how) if l else None

    def mkt_first(g, r, flip):
        a, _, h = g["label"].partition(" @ "); home_nm, away_nm = (a, h) if flip else (h, a)
        F = [(v, bk) for (mk, bk), v in g["first"].items() if mk == "spreads"]
        if not F: return None
        t0 = min(v[4] for v, _ in F); now = [v for v, _ in F if (v[4] - t0).total_seconds() <= 20 * 60]
        hss = [home_spread(v, home_nm, away_nm, how) for v in now]; hss = [x for x in hss if x is not None]
        if not hss: return None
        L = [home_spread(v, home_nm, away_nm, how) for (mk, bk), v in g["last"].items() if mk == "spreads"]; L = [x for x in L if x is not None]
        return float(np.median(hss)), -110, -110, t0, float(np.median(L)) if L else None

    r1 = lane(hr_first, "Spreads at Hard Rock's first line (its own price)", (1.0, 2.0, 3.0, 4.0), ("hardrockbet",))
    r2 = lane(mkt_first, "Spreads at the market's first line (earliest book or books, priced at -110)", (1.0, 2.0, 3.0, 4.0), SPORTSBOOKS)

    # totals, model side at the first total seen (exploratory; doc 29's rule was 3.0+ off)
    def tot_lane(books, label):
        rows = []
        for gid, (r, flip) in matched.items():
            g = G[gid]; F = [(v, bk) for (mk, bk), v in g["first"].items() if mk == "totals" and bk in books]
            if not F or not (r.pt == r.pt): continue
            t0 = min(v[4] for v, _ in F); now = [v for v, _ in F if (v[4] - t0).total_seconds() <= 20 * 60]; T = float(np.median([v[1] for v in now]))
            gap = float(r.pt) - T; tot = float(r.hs + r.as_)
            if tot == T or gap == 0: continue
            over = gap > 0; px = now[0][2] if over else now[0][3]
            if len(books) > 1: px = -110
            won = (tot > T) == over; rows.append(dict(gap=abs(gap), won=won, u=(dec(px) - 1) if won else -1.0, over=over))
        table(label, [("Every game, model side", rec(rows))] + [(f"Model {t}+ points off", rec([e for e in rows if e["gap"] >= t])) for t in (2.0, 3.0, 4.0, 6.0)]
              + [("3+ off, model says over", rec([e for e in rows if e["gap"] >= 3 and e["over"]])), ("3+ off, model says under", rec([e for e in rows if e["gap"] >= 3 and not e["over"]]))])
        return rows
    t1 = tot_lane(("hardrockbet",), "Totals at Hard Rock's first total (its own price)")
    t2 = tot_lane(SPORTSBOOKS, "Totals at the market's first total (priced at -110)")
    OUT["first"] = dict(hr2=rec([e for e in r1 if e["gap"] >= 2]), mkt2=rec([e for e in r2 if e["gap"] >= 2]), hr_all=rec(r1), mkt_all=rec(r2), tot_hr3=rec([e for e in t1 if e["gap"] >= 3]), tot_mkt3=rec([e for e in t2 if e["gap"] >= 3]))
    print("\nNotes: a replay, not a live record. The model's number for a game uses every game played before that game's day, so a line first seen the day before is matched with a number that already knows that day's other results (a small head start). Hard Rock's first line is the first one the 15-minute trail saw, which can be later than the moment it was posted.")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    for name, fn in (("props", props_read), ("first", first_read)):
        if what in (name, "all"):
            try: fn()
            except Exception as e:
                import traceback; print(f"\n{name.upper()} READ FAILED: {type(e).__name__}: {str(e)[:300]}"); traceback.print_exc(limit=6, file=sys.stdout)
    print("\nLAB_JSON " + json.dumps(OUT, separators=(",", ":")))
