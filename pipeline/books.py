"""Market grades: every book's quote on every prop in the latest lines pull, set against the consensus of the books.
Display only. The desk's picks come from daily.py and are untouched by this file.

For each prop the books quote, each book's line and two prices are turned into the projection they imply (on the model's
own curve, as daily.py does). The consensus is the median of the other books' implied projections (Hard Rock left out, so
Hard Rock is graded against everyone else). Each book's over and under is then priced at that consensus: its edge is the
consensus chance minus the price's break-even. Hard Rock's better side gets a letter.

Writes out/books.json: {lg: {asof, file, props: {"lg|game|pid|mkt": {...}}}}. Called from build.py; never fatal."""
import glob, json, os, re, time
import numpy as np
from daily import MK, CFG, dec, probs, implied_mean, parse
from common import norm

O = "/home/claude/props/out/"
GRADES = [(0.02, "A"), (0.0, "B"), (-0.025, "C"), (-0.05, "D")]      # Hard Rock's best side, edge against the consensus


def latest(lg):
    """The newest full pull for a league (not the opening or closing snapshots), if it is under 36 hours old."""
    ov = dict(x.split("=", 1) for x in os.environ.get("FL_LINES", "").split(",") if "=" in x)
    if lg in ov:
        return ov[lg]
    fs = [f for f in glob.glob(O + f"lines/{lg}_*.txt") if re.search(r"_\d{4}-\d\d-\d\d(_today)?\.txt$", f)]
    fs = [f for f in fs if time.time() - os.path.getmtime(f) < 36 * 3600]
    if not fs:
        return None
    full = [f for f in fs if not f.endswith("_today.txt")]
    return max(full or fs, key=os.path.getmtime)


def file_games(path):
    """{(player key, market, book): (AWAY, HOME)} from the `# game: AWAY @ HOME` markers in a lines file. Empty when the file has none."""
    out, game = {}, None
    for ln in open(path):
        if ln.startswith("# game:"):
            ah = [x.strip() for x in ln.split(":", 1)[1].split("@")]
            game = tuple(ah) if len(ah) == 2 else None; continue
        c = [x.strip() for x in (ln.strip().strip("|") if ln.strip().startswith("|") else ln.strip()).split("|")]
        if game and len(c) >= 6 and c[0] not in ("bookmaker_key", ""):
            out[(norm(c[2]), c[1], c[0])] = game
    return out


def grade(e):
    return next((g for t, g in GRADES if e >= t), "F")


def build(D):
    res = {}
    for lg in ("NBA", "NFL"):
        f = latest(lg)
        if not f:
            continue
        L = D[lg]
        head = open(f).readline().strip()
        # v3.27: a team can have two games on the slate (the NBA board runs three days). The pull is for one day, so tie each
        # team to its game on the file's date, else to its next game. Before, the last game won, and tonight's lines were filed
        # under a game two days out (the hit rates then listed the player twice).
        gday = {g["id"]: g.get("day") for g in L["games"]}
        fd = re.search(r"_(\d{4}-\d\d-\d\d)", os.path.basename(f))
        sides = {}
        for s in L["sides"]:
            if s["team"] not in sides or (fd and gday.get(s["game"]) == fd.group(1) and gday.get(sides[s["team"]]["game"]) != fd.group(1)):
                sides[s["team"]] = s
        byname = {}
        for p in L["players"]:
            if p["team"] in sides:
                byname.setdefault(norm(p["name"]), []).append(p)
        # v4.13.0: a quote belongs to the game the file filed it under. Before, any file under 36 hours old was attached to the
        # team's next game, so Monday night's Week 12 props showed under that team's Week 13 game until the next pull.
        fg = file_games(f); slate = {}
        for g in L["games"]:
            slate.setdefault((g["away"], g["home"]), []).append(g)
        def game_of(nm, market, book):
            """The slate game this quote was filed under: None if the file has no markers (old files), False if its game is not on the slate."""
            if not fg: return None
            m = fg.get((nm, market, book)); c = slate.get(m) if m else None
            if not c: return False
            return next((g for g in c if fd and g.get("day") == fd.group(1)), c[0])
        quotes, stale = {}, 0
        for r in parse(f):
            g = game_of(norm(r["player"]), r["market"], r["book"])
            if g is False:
                stale += 1; continue
            quotes.setdefault((norm(r["player"]), r["market"]), {})[r["book"]] = dict(r, _g=g["id"] if g else None)
        props, miss = {}, 0
        for (nm, market), books in quotes.items():
            mkt = MK[lg].get(market); c = byname.get(nm, [])
            if not mkt or len(c) != 1:
                miss += 1; continue
            p = c[0]; s = sides[p["team"]]
            gid = next((x["_g"] for x in books.values() if x.get("_g")), None) or s["game"]
            bin_ = mkt == "any_td"

            def imp(x):          # what one book's quote implies: a mean (counts) or a yes chance (anytime TD)
                if x["o"] is None:
                    return None
                if bin_:
                    po = 1 / dec(x["o"])
                    return po / (po + 1 / dec(x["u"])) if x["u"] is not None else po * 0.93      # one-way TD price: take out a typical margin
                if x["line"] is None or x["u"] is None:
                    return None
                po, pu = 1 / dec(x["o"]), 1 / dec(x["u"])
                return implied_mean(L, lg, mkt, x["line"], po / (po + pu))
            if not bin_:      # v3.22: drop stale or one-sided quotes (an exchange's Under at 1.01): both sides must add to 1.00 to 1.12
                books = {bk: x for bk, x in books.items() if x["o"] is not None and x["u"] is not None and CFG["sane"][0] <= 1 / dec(x["o"]) + 1 / dec(x["u"]) <= CFG["sane"][1]}
                if not books:
                    continue
            ims = {bk: imp(x) for bk, x in books.items()}
            others = [v for bk, v in ims.items() if bk != CFG["book"] and v is not None]
            allv = [v for v in ims.values() if v is not None]
            if not allv:
                continue
            cons = float(np.median(others)) if len(others) >= 2 else None
            lines = [x["line"] for x in books.values() if x["line"] is not None]
            q = []
            for bk, x in sorted(books.items(), key=lambda kv: (kv[0] != CFG["book"], kv[0])):
                eo = eu = None
                if cons is not None and x["o"] is not None:
                    if bin_:
                        eo = cons - 1 / dec(x["o"])
                        if x["u"] is not None: eu = (1 - cons) - 1 / dec(x["u"])
                    elif x["line"] is not None:
                        ov, un, _ = probs(L, lg, mkt, cons, x["line"])
                        # v3.52: on a whole-number line part of the chance is a push. Grade each side on its chance of
                        # winning given the bet is settled, the way the desk prices it; before, the push share was
                        # taken off both sides, so every book looked worse on a whole-number line than on a half.
                        den = ov + un
                        if den > 0:
                            eo = ov / den - 1 / dec(x["o"])
                            if x["u"] is not None: eu = un / den - 1 / dec(x["u"])
                q.append([bk, x["line"], int(x["o"]) if x["o"] is not None else None, int(x["u"]) if x["u"] is not None else None,
                          None if eo is None else round(eo, 4), None if eu is None else round(eu, 4), None if ims[bk] is None else round(ims[bk], 3)])
            row = dict(q=q, nb=len(books), ml=float(np.median(lines)) if lines and not bin_ else None, cm=None if cons is None else round(cons, 3))
            hr = books.get(CFG["book"])
            if hr is not None and cons is not None:
                h = next(z for z in q if z[0] == CFG["book"])
                sd = [(e, nm_) for e, nm_ in ((h[4], "Over" if not bin_ else "Yes"), (h[5], "Under" if not bin_ else "No")) if e is not None]
                if sd:
                    e, side = max(sd)
                    row.update(g=grade(e), gs=side, ge=round(e, 4))
                    hm = ims[CFG["book"]]
                    if hm is not None and not bin_:
                        row["off"] = bool(abs(hm - cons) / max(cons, 0.5) > 0.08 or (row["ml"] is not None and abs((hr["line"] or 0) - row["ml"]) >= 1.5))
            props[f'{lg}|{gid}|{p["id"]}|{mkt}'] = row
        res[lg] = dict(asof=head.replace("# relay pulled ", "").split(",")[0], file=os.path.basename(f), props=props)
        print(f"books: {lg} {len(props)} props from {os.path.basename(f)}, {sum('g' in v for v in props.values())} graded at Hard Rock, {miss} unmatched" + (f", {stale} quotes left out (their game is not on this slate)" if stale else ""))
    return res


if __name__ == "__main__":
    D = json.load(open(O + "data.json"))
    json.dump(build(D), open(O + "books.json", "w"), separators=(",", ":"))
