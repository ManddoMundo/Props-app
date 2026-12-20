# Offline checks for cbb.py (no network, no books needed): python3 test_cbb.py
import os, sys, json, tempfile, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import cbb

def t_settle():
    assert cbb._settle("h", -3.5, -110, 7) == (1, 100 / 110)          # home -3.5 wins by 7
    assert cbb._settle("h", -3.5, -110, 3) == (0, -1.0)
    assert cbb._settle("a", -3.5, 120, 3) == (1, 1.2)                 # away +3.5 loses by 3: covers
    assert cbb._settle("a", -3.0, -105, 3) == (None, 0.0)             # push
    assert cbb._settle("h", 6.5, None, -6)[0] == 1                    # home +6.5 loses by 6: covers; no price means -110

def t_names():
    assert cbb.norm("San José State Spartans") == cbb.norm("San Jose St Spartans")
    assert cbb._sim("Saint Mary's Gaels", "St. Mary's Gaels") == 1.0
    assert cbb._sim("Duke Blue Devils", "Florida Gators") < 0.6

def _X(neutral=False, p=4.0):
    tip = pd.Timestamp("2026-12-05 19:00", tz=cbb.ET).tz_convert("UTC")
    return pd.DataFrame([dict(game_id=1, date=pd.Timestamp("2026-12-05"), h=10, a=20, hs=np.nan, as_=np.nan, neutral=neutral, done=False, tip=tip,
                              hname="Alpha", aname="Beta", hfull="Alpha State Aces", afull="Beta Bears", p=p, pt=140.0)])

def _file(d, home, away, hline, sfx="", pulled="11:30", books=("hardrockbet", "draftkings", "fanduel")):
    os.makedirs(cbb.O + "games", exist_ok=True); L = [f"# relay pulled 2026-12-05 {pulled} ET, midday, college game odds", "bookmaker_key|market_key|team|point|price", f"# game: {away} @ {home}", "# tip: 2026-12-05 19:00 ET"]
    for b in books:
        L += [f"{b}|spreads|{home}|{hline}|-108", f"{b}|spreads|{away}|{-hline}|-112", f"{b}|totals|Over|141.5|-110", f"{b}|totals|Under|141.5|-110", f"{b}|h2h|{home}||-160", f"{b}|h2h|{away}||135"]
    open(cbb.O + f"games/CBB_{d}{sfx}.txt", "w").write("\n".join(L) + "\n")

def t_paper():
    tmp = tempfile.mkdtemp(); cbb.O = tmp + "/"; cbb.CB = tmp + "/cbb/"; d = "2026-12-05"
    # 1. home listed as home: model +4, line -1.0 -> gap +3 -> pick home at -108
    os.environ["CBB_NOW"] = "2026-12-05T11:32"; _file(d, "Alpha St Aces", "Beta Bears", -1.0)
    pap = cbb.paper_log(d, dict(X=_X())); e = pap["games"]["1"]; assert e["pick"] == "h" and e["price"] == -108 and e["first"]["line"] == -1.0, e
    # 2. a later pull moves the line to -2.5: first stays, last moves, pick unchanged
    os.environ["CBB_NOW"] = "2026-12-05T18:02"; _file(d, "Alpha St Aces", "Beta Bears", -2.5, "_pm", "18:00")
    pap = cbb.paper_log(d, dict(X=_X())); e = pap["games"]["1"]; assert e["first"]["line"] == -1.0 and e["last"]["line"] == -2.5 and e["pick"] == "h"
    # 3. after tip nothing changes
    os.environ["CBB_NOW"] = "2026-12-05T19:30"; _file(d, "Alpha St Aces", "Beta Bears", -9.0, "_late", "19:25")
    pap = cbb.paper_log(d, dict(X=_X())); assert pap["games"]["1"]["last"]["line"] == -2.5
    # 4. grade: home wins by 2 -> covers -1.0 (win), does not cover the -2.5 close; move toward the pick = +1.5
    X = _X(); X.loc[0, ["hs", "as_", "done"]] = [72, 70, True]
    pap, n = cbb.paper_grade(dict(X=X)); e = pap["games"]["1"]; assert n == 1 and e["won"] == 1 and abs(e["units"] - 100 / 108) < 1e-9 and e["move"] == 1.5, e
    assert e.get("cpick") is None            # at the close the gap is 4 - 2.5 = 1.5, under the rule
    s = cbb.paper_summary(pap); assert s["am"]["w"] == 1 and s["am"]["toward"] == 1 and s["close"]["w"] == 0
    # 5. neutral site: line logged, never a pick. Teams listed the other way round: the home side is still worked out
    tmp = tempfile.mkdtemp(); cbb.O = tmp + "/"; cbb.CB = tmp + "/cbb/"; os.environ["CBB_NOW"] = "2026-12-05T11:32"
    _file(d, "Beta Bears", "Alpha State Aces", 6.0)      # relay calls Beta the home side at +6.0, so Alpha (our home) is -6.0
    pap = cbb.paper_log(d, dict(X=_X(neutral=True, p=1.0))); e = pap["games"]["1"]; assert e["pick"] is None and e["first"]["line"] == -6.0, e
    # 6. no Hard Rock line: consensus is logged, no pick
    tmp = tempfile.mkdtemp(); cbb.O = tmp + "/"; cbb.CB = tmp + "/cbb/"
    _file(d, "Alpha State Aces", "Beta Bears", -1.0, books=("draftkings", "fanduel"))
    pap = cbb.paper_log(d, dict(X=_X())); e = pap["games"]["1"]; assert e["pick"] is None and e["first"]["book"] == "consensus"
    # 7. November: no picks (the rule starts in December)
    tmp = tempfile.mkdtemp(); cbb.O = tmp + "/"; cbb.CB = tmp + "/cbb/"; os.environ["CBB_NOW"] = "2026-11-20T11:32"; X = _X(); X["date"] = pd.Timestamp("2026-11-20"); X["tip"] = pd.Timestamp("2026-11-20 19:00", tz=cbb.ET).tz_convert("UTC")
    _file("2026-11-20", "Alpha State Aces", "Beta Bears", -1.0)
    txt = open(cbb.O + "games/CBB_2026-11-20.txt").read().replace("2026-12-05", "2026-11-20"); open(cbb.O + "games/CBB_2026-11-20.txt", "w").write(txt)
    pap = cbb.paper_log("2026-11-20", dict(X=X)); assert pap["games"]["1"]["pick"] is None

for f in (t_settle, t_names, t_paper): f(); print("ok", f.__name__)
def t_grades():
    """v4.30.0: a college prop pick's grade and paper stake come from its gap; the staked record counts only picks logged with a stake."""
    import cbb_pl
    assert cbb_pl.grade_of(0.09) == (None, None) and cbb_pl.grade_of(0.10) == ("A", 0.5) and cbb_pl.grade_of(0.1499) == ("A", 0.5)
    assert cbb_pl.grade_of(0.15) == ("AA", 0.75) and cbb_pl.grade_of(0.1999) == ("AA", 0.75) and cbb_pl.grade_of(0.20) == ("AAA", 1.0) and cbb_pl.grade_of(0.4) == ("AAA", 1.0)
    row = lambda d, po, nv, sd, st, won=None, u=None, **k: dict(d=d, g=1, pid=7, nm="A Player", mk="pts", l=12.5, bk="draftkings", hr=False, mu=9.0, po=po, nv=nv, sd=sd, px=-110, st=st, won=won, u=u, **k)
    S = dict(since="2026-12-01", rows={
        "old": row("2026-12-18", 0.30, 0.52, "u", "done", True, 0.9),                                # logged before grades: gap 22, flat only
        "new1": row("2026-12-20", 0.28, 0.50, "u", "done", True, 0.8, gr="AAA", su=1.0),
        "new2": row("2026-12-20", 0.33, 0.50, "u", "done", False, -1.0, gr="AA", su=0.75),
        "new3": row("2026-12-20", 0.38, 0.50, "u", "open", gr="A", su=0.5),
        "nopick": row("2026-12-20", 0.45, 0.50, "u", "done", True, 0.9)})                           # gap 5: not a pick, never graded
    R = [e for e in S["rows"].values() if e["st"] == "done"]; o = cbb_pl.pick_summary(S, R)
    assert (o["w"], o["l"]) == (2, 1) and o["unit"] == 25.0, o
    assert o["stk"] == dict(w=1, l=1, units=0.05, risk=1.75, since="2026-12-20", open=1), o["stk"]
    G = {x["g"]: x for x in o["grades"]}
    assert G["AAA"]["flat"] == dict(w=2, l=0, units=1.7) and G["AAA"]["stk"] == dict(w=1, l=0, units=0.8, risk=1.0), G["AAA"]
    assert G["AA"]["flat"] == dict(w=0, l=1, units=-1.0) and G["AA"]["stk"] == dict(w=0, l=1, units=-0.75, risk=0.75), G["AA"]
    assert G["A"]["flat"] == dict(w=0, l=0, units=0.0) and G["A"]["stk"]["w"] + G["A"]["stk"]["l"] == 0, G["A"]
    P = {r["k"]: r for r in cbb_pl.pick_rows(S, {})}
    assert set(P) == {"old", "new1", "new2", "new3"} and P["old"]["gr"] == "AAA" and P["old"]["su"] is None and P["new2"]["gr"] == "AA" and P["new2"]["su"] == 0.75 and P["new3"]["su"] == 0.5
    assert cbb_pl.pick_summary(dict(since=None, rows={}), [])["stk"]["since"] is None      # an empty book does not break the page file
    print("ok t_grades")


t_grades()
print("cbb checks passed")
