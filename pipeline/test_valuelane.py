# Offline checks for valuelane.py (no network, no books, no key): python3 test_valuelane.py
import json, os, tempfile
os.environ["FL_OUT"] = tempfile.mkdtemp() + "/"
import valuelane as V


def pull(kind, rows, start="2026-12-31 19:00", gid="g1"): return f"# x {kind}\nhead\n# game: BOS @ NY | {gid} | {start}\n" + "\n".join(rows)


def q(b, o, u, l="7.5", m="player_rebounds", n="Al Horford"): return f"{b}|{m}|{n}|{l}|{o}|{u}|1"


def run(P, S=None, lg="NBA"):
    S = S or {"since": V.SINCE, "last": {}, "rows": {}}; V.walk(S, lg, sorted(P), P.get); return S


N = lambda t: f"NBA_2026-12-31_{t}.txt.gz.enc"
# exchanges say the under is 57%: -110 is worth 8.8%, still there at the next pull
base = [q("novig", 130, -135), q("prophetx", 128, -133), q("draftkings", -110, -110)]
S = run({N("120000"): pull("full", base), N("121500"): pull("delta", [q("fanduel", -115, -105)])}); r = S["rows"]
assert list(r) == ["B|g1|player_rebounds|Al Horford"]; a = r["B|g1|player_rebounds|Al Horford"]
assert (a["b"], a["s"], a["px"], a["fill"]) == ("draftkings", 1, -110, 1) and .05 < a["v"] < .15, a
# one side only: a better price later does not replace it, and a second pass over the same pulls adds nothing
k = json.dumps(S["rows"], sort_keys=True); run({N("120000"): pull("full", base), N("121500"): pull("delta", [q("fanduel", -115, -105)])}, S); assert json.dumps(S["rows"], sort_keys=True) == k
# gone at the next pull: not filled, and never logged again
S = run({N("120000"): pull("full", base), N("121500"): pull("delta", [q("draftkings", 105, -130)]), N("123000"): pull("delta", [q("draftkings", -110, -110)])}); assert len(S["rows"]) == 1 and list(S["rows"].values())[0]["fill"] == 0
# worse price at the next pull but the same line: not filled; better price: filled
S = run({N("120000"): pull("full", base), N("121500"): pull("delta", [q("draftkings", -112, -108)])}); assert list(S["rows"].values())[0]["fill"] == 1
# split across two runs gives the same log as one run
P = {N("120000"): pull("full", base), N("121500"): pull("delta", [q("draftkings", -105, -115)]), N("183000"): pull("delta", [q("novig", 140, -145), q("prophetx", 138, -143)])}; one = run(P); two = run(dict(list(P.items())[:1])); run(P, two); assert one["rows"] == two["rows"], (one, two)
c = list(one["rows"].values())[0]["c"]; assert c["X"] > .57
# Hard Rock goes to both its own lane (3%+) and the any-book lane (5%+)
S = run({N("120000"): pull("full", base[:2] + [q("hardrockbet", -110, -110)])}); assert sorted(x[0] for x in S["rows"]) == ["B", "C"]
S = run({N("120000"): pull("full", base[:2] + [q("hardrockbet", -110, -115)])}); assert [x[0] for x in S["rows"]][0] in "BC"
# never: a different line, a price outside the window, a value too good to be true, a started game, a game before the first day, a market off the list
for rows, st in (([base[0], q("draftkings", -110, -110, "8.5")], "2026-12-31 19:00"), (base[:2] + [q("draftkings", -300, 220)], "2026-12-31 19:00"), (base[:2] + [q("draftkings", -145, 120)], "2026-12-31 19:00"),
                 (base, "2026-12-31 11:00"), (base, "2026-12-30 19:00"), ([x.replace("player_rebounds", "player_blocks") for x in base], "2026-12-31 19:00"), ([base[2]], "2026-12-31 19:00")):
    assert not run({N("100000") if st < "2026-12-31" else N("120000"): pull("full", rows, st)})["rows"], rows
# NFL goes to lane A, never B
F = [x.replace("player_rebounds", "player_receptions") for x in base]; assert [x[0] for x in run({"NFL_2026-12-31_120000.txt.gz.enc": pull("full", F)}, lg="NFL")["rows"]] == ["A"]
# grading: under 7.5 with 6 wins, a push has no result, no line of his after a week is void
S = run({N("120000"): pull("full", base), N("121500"): pull("delta", [])}); g = lambda y: (lambda lg, days: ({("2026-12-31", "al horford"): {"player_rebounds": y}} if y is not None else {}, set()))
import copy
for y, w in ((6.0, 1), (9.0, 0), (7.5, None)): T = copy.deepcopy(S); V.grade(T, "2027-01-01", g(y)); assert list(T["rows"].values())[0]["w"] == w
T = copy.deepcopy(S); V.grade(T, "2027-01-02", g(None)); assert "w" not in list(T["rows"].values())[0]; V.grade(T, "2027-01-08", g(None)); assert list(T["rows"].values())[0].get("void")
# the report and its read point
T = copy.deepcopy(S); V.grade(T, "2027-01-01", g(6.0)); assert any("1-0" in x for x in V.report(T)) and "1 of 200" in "".join(V.report(T))
b = list(T["rows"].values())[0]; b.update(c={"X": .60}, o={"X": .57}); T["rows"] = {str(i): dict(b, d=f"2027-01-{1 + i % 20:02d}", w=int(i % 5 < 3)) for i in range(220)}; z = "".join(V.report(T)); assert "READ: PASS" in z or "READ: FAIL" in z
src = open(V.HERE + "valuelane.py").read(); assert "history.json" not in src.split('"""', 2)[2] and "import daily" not in src
print("valuelane: all pass")
