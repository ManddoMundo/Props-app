# Offline checks for shadows.py (no network, no books, no key): python3 test_shadows.py
import gzip, json, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); os.environ["RELAY_PASS"] = "test-only"; os.environ["CBB_NOW"] = "2026-12-22T11:30"
import numpy as np, pandas as pd
import cbb, gline, shadows as S

NOW = pd.Timestamp("2026-12-22 11:30", tz="America/New_York")


def X(done=False, hs=80, as_=70):
    t = pd.Timestamp("2026-12-22 19:00", tz="America/New_York").tz_convert("UTC")
    return pd.DataFrame([dict(game_id=1, date=pd.Timestamp("2026-12-22"), h=10, a=20, hs=hs if done else np.nan, as_=as_ if done else np.nan, neutral=False, done=done, tip=t, hname="Alpha", aname="Beta",
                              hfull="Alpha State Aces", afull="Beta Bears", habbr="ALP", aabbr="BET", p=4.0, pt=150.0, raw_t=149.0, mmt=0.0)])


def fresh():
    t = tempfile.mkdtemp() + "/"; os.makedirs(t + "games"); os.makedirs(t + "cbb"); cbb.O = t; cbb.CB = t + "cbb/"; gline.O = t; return t


def trail(rows):
    """rows: [(file time, kind, [(book, total, over, under)])]"""
    d = tempfile.mkdtemp(); p = d + "/data/trail/"; os.makedirs(p); os.environ["FL_TRAIL"] = d
    for at, kind, q in rows:
        b = f"# bestbook {kind}\n# game: Beta Bears @ Alpha State Aces | g1 | 2026-12-22 19:00 ET\n" + "\n".join(f"{bk}|totals|game|{t}|{o}|{u}|0" for bk, t, o, u in q) + "\n"
        subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "200000", "-md", "sha256", "-salt", "-pass", "env:RELAY_PASS", "-out", p + f"CBB_{at}.txt.gz.enc"], input=gzip.compress(b.encode()), check=True)


def relay(sfx, pulled, hr_ml, others_ml, hr_t=145.5):
    L = [f"# relay pulled 2026-12-22 {pulled} ET, x, college game odds", "bookmaker_key|market_key|team|point|price", "# game: Beta Bears @ Alpha State Aces", "# tip: 2026-12-22 19:00 ET"]
    for bk in ("hardrockbet", "draftkings", "fanduel", "betmgm", "betrivers", "pinnacle"):
        h, a = hr_ml if bk == "hardrockbet" else others_ml; t = hr_t if bk == "hardrockbet" else 145.5
        L += [f"{bk}|h2h|Alpha State Aces||{h}", f"{bk}|h2h|Beta Bears||{a}", f"{bk}|spreads|Alpha State Aces|-4|-110", f"{bk}|spreads|Beta Bears|4|-110", f"{bk}|totals|Over|{t}|-110", f"{bk}|totals|Under|{t}|-110"]
    open(cbb.O + f"games/CBB_2026-12-22{sfx}.txt", "w").write("\n".join(L) + "\n")


def t_totals():
    t = fresh(); P = t + "cbb/tshadow.json"; S.next_totals = lambda M, b, J: {1: (150.0, 141.0)} if not M["X"].done.any() else {}
    trail([("2026-12-21_200000", "full", [("draftkings", 144.5, -110, -110)]), ("2026-12-22_111500", "full", [("draftkings", 145.5, -110, -110), ("hardrockbet", 146.5, -105, -115)])])
    S.totals_part(dict(X=X()), "2026-12-22", P, NOW, lambda *a: None); e = json.load(open(P))["games"]["1"]
    assert e["mkt"]["t"] == 144.5 and e["mkt"]["at"] == "2026-12-21 20:00" and e["hr"]["t"] == 146.5 and (e["hr"]["o"], e["hr"]["u"]) == (-105, -115) and e["src"] == "trail", e
    # later: the line and the model's number both move. What was logged stays; only the last line changes
    S.next_totals = lambda M, b, J: {1: (99.0, 99.0)}
    trail([("2026-12-21_200000", "full", [("draftkings", 144.5, -110, -110)]), ("2026-12-22_180000", "full", [("draftkings", 149.5, -110, -110), ("hardrockbet", 149.5, -110, -110)])])
    S.totals_part(dict(X=X()), "2026-12-22", P, NOW + pd.Timedelta(hours=6.6), lambda *a: None); f = json.load(open(P))["games"]["1"]
    assert f["hr"] == e["hr"] and f["mkt"] == e["mkt"] and f["last"] == 149.5
    # graded 80-70 = 150: shipped over 146.5 wins at -105 and the line moved 3 toward it; v2 under loses
    S.totals_part(dict(X=X(True)), "2026-12-23", P, NOW + pd.Timedelta(days=1), S.finals(X(True))); D = json.load(open(P)); a, b = S.tally(S.tot_lane(D, "ship", "hr")), S.tally(S.tot_lane(D, "v2", "hr"))
    assert (a["w"], a["l"], a["mv"]) == (1, 0, 3.0) and abs(a["u"] - 0.95) < .01 and (b["w"], b["l"], b["u"], b["mv"]) == (0, 1, -1.0, -3.0); assert len(S.totals_report(P)) == 8


def t_stale_trail():
    t = fresh(); P = t + "cbb/tshadow.json"; S.next_totals = lambda M, b, J: {1: (150.0, 141.0)}
    trail([("2026-12-22_080000", "full", [("hardrockbet", 146.5, -105, -115)])]); S.totals_part(dict(X=X()), "2026-12-22", P, NOW, lambda *a: None); e = json.load(open(P))["games"]["1"]
    assert e.get("hr") is None and e["mkt"]["t"] == 146.5            # an old price is a first line, never a price that could have been taken


def t_started_and_no_trail():
    t = fresh(); P = t + "cbb/tshadow.json"; S.next_totals = lambda M, b, J: {1: (150.0, 141.0)}; os.environ.pop("FL_TRAIL", None); relay("", "11:27", (-160, 140), (-160, 140))
    S.totals_part(dict(X=X()), "2026-12-22", P, NOW + pd.Timedelta(hours=8), lambda *a: None); assert not json.load(open(P))["games"]      # under way: never logged
    S.totals_part(dict(X=X()), "2026-12-22", P, NOW, lambda *a: None); assert json.load(open(P))["games"]["1"]["src"] == "relay"


def t_prices():
    t = fresh(); P = t + "cbb/gprice.json"; relay("", "11:27", (-150, 145), (-175, 150))      # Hard Rock's home price is short of the market's
    S.prices_part(dict(X=X()), "2026-12-22", P, NOW, lambda *a: None); D = json.load(open(P)); assert len(D["rows"]) == 1, D["rows"]; r = D["rows"][0]
    assert r["mkt"] == "h2h" and r["side"] == "H" and r["px"] == -150 and .02 <= r["ev"] <= .08 and len(D["chk"]) == 3, r
    S.prices_part(dict(X=X()), "2026-12-22", P, NOW, lambda *a: None); assert len(json.load(open(P))["rows"]) == 1      # a rerun adds nothing
    os.utime(cbb.O + "games/CBB_2026-12-22.txt", (1, 1)); relay("_pm", "18:00", (-200, 170), (-200, 170))
    S.prices_part(dict(X=X()), "2026-12-22", P, NOW + pd.Timedelta(hours=6.5), lambda *a: None); r = json.load(open(P))["rows"][0]; assert r["close"]["mv"] > 0 and r["close"]["clv"] > r["ev"] and r["px"] == -150
    S.prices_part(dict(X=X(True)), "2026-12-23", P, NOW + pd.Timedelta(days=1), S.finals(X(True))); r = json.load(open(P))["rows"][0]; assert r["w"] == 1 and abs(r["u"] - .6667) < .001; assert len(S.prices_report(P)) >= 7
    # a moneyline and a spread that disagree are a bad quote: nothing logged
    t = fresh(); relay("", "11:27", (150, -170), (160, -180)); S.prices_part(dict(X=X()), "2026-12-22", t + "cbb/gprice.json", NOW, lambda *a: None); assert not json.load(open(t + "cbb/gprice.json"))["rows"]


def t_flip():
    g = S.finals(X(True)); assert g(1, 10, 20) == (80, 70) and g(1, 20, 10) == (70, 80) and g(1, 10, 99) is None and g(2, 10, 20) is None


def t_teasers():
    assert S.leg_of(2.0) == [("h", "dog", 2.0)] and S.leg_of(-2.5) == [("a", "dog", 2.5)] and S.leg_of(8.0) == [("a", "fav", -8.0)] and S.leg_of(3.0) == [] and S.leg_of(-1.0) == []
    P = fresh() + "nfl.json"; G = lambda l: ([dict(id="g", day="2026-12-27", home="MIA", away="GB", q={"hardrockbet": {"spreads": {"MIA": (l, -110), "GB": (-l, -110)}}})], "2026-12-22 11:27 ET")
    S.teaser_part("2026-12-22", P, NOW, res={}, games=G(3.0)); S.teaser_part("2026-12-27", P, NOW, res={}, games=G(2.5)); e = json.load(open(P))["games"]["g"]; assert e["first"]["l"] == 3.0 and e["last"]["l"] == 2.5
    for m, w in ((-8, 1), (-9, 0)):
        S.wj(P, dict(json.load(open(P)), games={"g": dict(e)})); S.teaser_part("2026-12-28", P, NOW, res={("NFL", "g"): (float(m), 41.0)}, games=([], None)); D = json.load(open(P)); assert S.legs(D, "last", "dog") == [w] and S.legs(D, "first", "dog") == []
    assert len(S.teaser_report(P)) == 5


def t_nfl_totals():
    P = fresh() + "nt.json"; G = lambda l, o=-110, u=-110: ([dict(id="g", day="2026-12-27", home="MIA", away="GB", q={"hardrockbet": {"totals": {"Over": (l, o), "Under": (l, u)}}, "fanduel": {"totals": {"Over": (l, -110), "Under": (l, -110)}}})], "2026-12-22 11:27 ET")
    S.nfltot_part("2026-12-22", P, NOW, res={}, games=G(44.5), pts={}, model="nfl_tot"); assert not json.load(open(P))["games"]            # no number of ours yet: not logged
    S.nfltot_part("2026-12-22", P, NOW, res={}, games=G(44.5, -105, -115), pts={"g": 47.0}, model="nfl_tot"); S.nfltot_part("2026-12-27", P, NOW, res={}, games=G(46.0), pts={"g": 40.0}, model="nfl_tot")
    e = json.load(open(P))["games"]["g"]; assert (e["t"], e["o"], e["pt"], e["last"]) == (44.5, -105, 47.0, 46.0), e                  # line, price and number frozen at the first sight
    S.nfltot_part("2026-12-28", P, NOW, res={("NFL", "g"): (3.0, 50.0)}, games=([], None), pts={}, model="nfl_tot"); D = json.load(open(P)); a, b = S.nfltot_lane(D)[0], S.nfltot_lane(D, True)[0]
    assert (a["s"], a["w"], a["mv"]) == ("o", 1, 1.5) and abs(a["u"] - 100 / 105) < 1e-9 and (b["s"], b["w"], b["u"]) == ("u", 0, -1.0)
    D["games"]["g"]["m"] = "points"; assert S.nfltot_lane(D) == []            # the fallback model is never counted
    assert len(S.nfltot_report(P)) == 4


def t_unreadable_log():
    t = fresh(); P = t + "cbb/tshadow.json"; open(P, "w").write("{broken"); os.environ.pop("FL_TRAIL", None)
    try: S.totals_part(dict(X=X()), "2026-12-22", P, NOW, lambda *a: None); raise SystemExit("an unreadable log was replaced")
    except json.JSONDecodeError: assert open(P).read() == "{broken"


for f in (t_totals, t_stale_trail, t_started_and_no_trail, t_prices, t_flip, t_teasers, t_nfl_totals, t_unreadable_log): f(); print("ok", f.__name__)
