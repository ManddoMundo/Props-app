# Test for sharps._pin_close_home (v4.17.1). Run: python3 pipeline/test_sharps_close.py   (reads nothing real)
import sys, os, tempfile, datetime
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gline, sharps

d = tempfile.mkdtemp() + "/"; os.makedirs(d + "games"); gline.O = d


def w(name, pulled, home, away):
    open(d + "games/" + name, "w").write(f"# relay pulled {pulled} ET, x, game odds\nbookmaker_key|market_key|team|point|price\n# game: SAC @ PHX\n"
                                         f"# tip: 2026-12-02 21:10 ET\npinnacle|h2h|PHX||{home}\npinnacle|h2h|SAC||{away}\n")


w("NBA_2026-12-02.txt", "2026-12-02 11:30", -300, 250)
w("NBA_2026-12-02_pm.txt", "2026-12-02 18:00", -340, 280)
w("NBA_2026-12-02_late.txt", "2026-12-02 21:30", -900, 600)      # pulled after the 9:10 PM start: must never be used as the close
at = lambda h, m: datetime.datetime(2026, 12, 2, h, m, tzinfo=gline.ET).timestamp()
f = lambda tip: sharps._pin_close_home("NBA", "2026-12-02", "SAC", "PHX", gline, tip)
pm, late, mid = f(at(21, 10)), f(None), f(at(17, 0))
assert 0.74 < pm < 0.77, pm                      # the 6:00 PM file, the last one before the start
assert late > 0.84, late                         # no start time known: the newest file, as before
assert 0.71 < mid < 0.74 and mid < pm, mid       # a 5:00 PM start: only the 11:30 AM file counts
assert f(at(11, 0)) is None                      # nothing was pulled before an 11:00 AM start
assert sharps._pin_close_home("NBA", "2026-12-02", "BOS", "MIA", gline, at(21, 10)) is None      # a game not in any file
assert sharps._pin_close_home("NBA", "2026-12-03", "SAC", "PHX", gline, at(21, 10)) is None      # no files that day
print("sharps close lookup: 6 checks passed")
