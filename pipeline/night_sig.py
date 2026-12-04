# Fair Line night check (v4.19.0). Prints one line: how many tickets, game picks and college paper picks are settled.
# site_job.sh prints it before and after grading on a night run. If the two lines are the same, nothing finished since the
# last save, and the run stops there without rebuilding or saving, so the repository only grows when a result came in.
# Reads the books, changes nothing.
import json, os, sys

O = os.environ.get("FL_OUT", "/home/claude/props/out/")


def load(name, default):
    try:
        return json.load(open(O + name))
    except Exception:
        return default


def main():
    bets = load("history.json", {}).get("bets") or []
    gp = load("gpicks.json", [])
    cb = (load("cbb/paper.json", {}) or {}).get("games") or {}
    t = sum(1 for b in bets if b.get("status") not in (None, "open"))
    g = sum(1 for b in gp if isinstance(b, dict) and b.get("status") not in (None, "open"))
    c = sum(1 for b in cb.values() if isinstance(b, dict) and b.get("status") not in (None, "open"))
    o = sum(1 for b in bets if b.get("status") == "open")
    print(f"settled: tickets {t}, game picks {g}, college {c} | open tickets {o}")


if __name__ == "__main__":
    main()
