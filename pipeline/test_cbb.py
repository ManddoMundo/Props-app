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
print("cbb checks passed")
