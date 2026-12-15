#!/usr/bin/env python3
"""Fair Line widget feed (v4.24.0). Display only: reads the books, changes nothing in them.

  python3 widget_feed.py <out widget.json> [<summary.json>]

Writes one small public file (docs/widget.json) for the iPhone Home Screen widget, which cannot read
the full app page (too large). It holds what the Desk and the Record already show: the settled record,
the last results, the last nights, and the tickets of the latest day with picks. No new numbers:
wins, losses and units are counted the same way as `daily.py report` ("all").
"""
import json, os, sys, time

O = os.environ.get("FL_OUT", "/home/claude/props/out/")


def dec(a):
    return 1 + a / 100 if a > 0 else 1 + 100 / -a


def pl(b):
    return (dec(b["odds"]) - 1) * b["units"] if b["status"] == "won" else -b["units"] if b["status"] == "lost" else 0


def scratched(b):
    return b.get("status") == "void" and bool(b.get("scratch"))


def ticket(b):
    return {"name": b.get("name"), "team": b.get("team"), "opp": b.get("opp"), "gl": b.get("gl"), "lg": b.get("lg"),
            "mkt": b.get("mkt"), "side": b.get("side"), "line": b.get("line"), "odds": b.get("odds"), "book": b.get("book"),
            "p": round(b["p"], 4) if isinstance(b.get("p"), (int, float)) else None,
            "rating": b.get("rating"), "units": b.get("units"), "best": bool(b.get("best")),
            "status": b.get("status"), "result": b.get("result")}


def build(h, summary):
    B = h.get("bets", [])
    done = [b for b in B if b["status"] in ("won", "lost")]
    w = sum(b["status"] == "won" for b in done); l = len(done) - w
    risk = sum(b["units"] for b in done)
    units = sum(pl(b) for b in done)
    nights = {}
    for b in done:
        nights[b["date"]] = nights.get(b["date"], 0) + pl(b)
    live = [b for b in B if not b.get("superseded") and not scratched(b)]
    days = sorted({b["date"] for b in live})
    day = days[-1] if days else None
    picks = [b for b in live if b["date"] == day]
    picks.sort(key=lambda b: (b["status"] != "open", not b.get("best"), -(b.get("units") or 0)))
    return {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "date": summary.get("date"), "kind": summary.get("kind"), "version": summary.get("version"),
            "record": {"w": w, "l": l, "units": round(units, 2), "roi": round(units / risk, 4) if risk else None},
            "form": "".join("W" if b["status"] == "won" else "L" for b in done[-10:]),
            "nights": [{"d": d, "u": round(u, 2)} for d, u in sorted(nights.items())[-14:]],
            "open": sum(b["status"] == "open" for b in B),
            "day": day, "picks": [ticket(b) for b in picks[:12]]}


if __name__ == "__main__":
    out = sys.argv[1]
    summary = {}
    if len(sys.argv) > 2 and os.path.exists(sys.argv[2]):
        try: summary = json.load(open(sys.argv[2]))
        except Exception: summary = {}
    feed = build(json.load(open(O + "history.json")), summary)
    tmp = out + ".tmp"
    json.dump(feed, open(tmp, "w"), separators=(",", ":"))
    os.replace(tmp, out)
    print("widget feed:", feed["record"], "open", feed["open"], "day", feed["day"], "picks", len(feed["picks"]))
