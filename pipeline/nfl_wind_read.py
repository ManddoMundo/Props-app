"""Fair Line lab: wind and NFL totals on the forecast (project file 65, test G2b). READ ONLY. No secrets, no prices of ours.

Rule, fixed in file 65 before this was run: outdoor games, the wind forecast made one day before kickoff between 10 and 19 mph
(Open-Meteo Previous Runs archive, GFS, at the stadium coordinates in weather.py, averaged over the four clock hours from
kickoff: the app's own wind number as it would have read the day before), the under at the closing total. Seasons 2021 on
in the plan; the archive turned out to hold day-before wind from 2024 on only, so that is what can be scored.
Pass: at least 150 games in the band, 52.4% or better with z of 2.0 or more, and 2024 and 2025 together not under 50%.

Run: python3 nfl_wind_read.py <folder holding games.csv>      (from the pipeline folder; it reads weather.py's stadium table)
"""
import os, sys, json, math, time, datetime, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import pandas as pd

D = sys.argv[1].rstrip("/") + "/"
import weather

API = os.environ.get("WIND_API", "https://previous-runs-api.open-meteo.com/v1/forecast")      # a test points this at a stand-in
VARS = ["wind_speed_10m", "wind_speed_10m_previous_day1", "wind_speed_10m_previous_day2"]


def fetch(lat, lon, start, end):
    """One stadium, one season's stretch of game days. Short requests: the free service counts a long one as many calls."""
    q = urllib.parse.urlencode(dict(latitude=lat, longitude=lon, start_date=start, end_date=end, hourly=",".join(VARS), models="gfs_seamless",
                                    wind_speed_unit="mph", timezone="America/New_York"))
    err = None
    for k in range(3):
        try:
            with urllib.request.urlopen(API + "?" + q, timeout=60) as r:
                h = json.load(r)["hourly"]
            return {v: dict(zip(h["time"], h.get(v) or [None] * len(h["time"]))) for v in VARS}
        except Exception as e:
            err = e; time.sleep(10 * (k + 1))
    print("forecast not read:", lat, lon, start, end, str(err)[:160], file=sys.stderr, flush=True); return None


def four(series, day, hhmm):
    k0 = datetime.datetime.fromisoformat(f"{day}T{str(hhmm).strip().split(':')[0].zfill(2)}:00")
    v = [series.get((k0 + datetime.timedelta(hours=i)).strftime("%Y-%m-%dT%H:00")) for i in range(4)]
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if len(v) >= 3 else None


def rec(x):
    y = x.tot - x.total_line; y = y[y != 0]; return int((y < 0).sum()), int((y > 0).sum())


def fmt(w, l):
    return "%d-%d (%s)" % (w, l, "no games" if w + l == 0 else "%.1f%%, z %.2f" % (100 * w / (w + l), (w - l) / math.sqrt(w + l)))


def main():
    g = pd.read_csv(D + "games.csv", low_memory=False)
    FROM = int(os.environ.get("WIND_FROM", 2024))      # the day-before archive holds wind from 2024 on (the first run found none for 2021 and 2022)
    g = g[(g.season >= FROM) & g.result.notna() & g.total_line.notna() & g.roof.isin(["outdoors", "open"]) & g.gametime.notna()].copy()
    g["tot"] = g.home_score + g.away_score
    yday = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    T0, CAP = time.time(), float(os.environ.get("WIND_MINUTES", 30)) * 60
    rows, nosd, failed, skipped = [], 0, 0, 0
    g["sid"] = g.stadium_id.astype(str)
    span = g.groupby(["sid", "season"]).gameday.agg(["min", "max"])
    keys = [k for k in span.index if k[0] in weather.SD]

    def one(key):
        if time.time() - T0 > CAP:
            return key, "late"
        lo, hi = span.loc[key, "min"], min((datetime.date.fromisoformat(span.loc[key, "max"]) + datetime.timedelta(days=1)).isoformat(), yday)
        out = fetch(weather.SD[key[0]][3], weather.SD[key[0]][4], lo, hi)
        print("read", key, "ok" if out else "FAILED", round(time.time() - T0), "s", file=sys.stderr, flush=True)
        return key, out

    with ThreadPoolExecutor(max_workers=4) as ex:      # the archive answers some stretches slowly: four at a time
        cache = dict(ex.map(one, keys))
    for r in g.itertuples():
        if r.sid not in weather.SD:
            nosd += 1; continue
        s = cache.get((r.sid, int(r.season)))
        if s == "late":
            skipped += 1; continue
        if s is None:
            failed += 1; continue
        rows.append(dict(season=int(r.season), week=int(r.week), tot=r.tot, total_line=r.total_line, measured=None if pd.isna(r.wind) else float(r.wind),
                         d1=four(s[VARS[1]], r.gameday, r.gametime), d2=four(s[VARS[2]], r.gameday, r.gametime), d0=four(s[VARS[0]], r.gameday, r.gametime)))
    d = pd.DataFrame(rows)
    print("# NFL lab read: test G2b, wind and totals on the forecast\n")
    if d.empty:
        print("No forecast was read. NOT SCORED."); return
    print(f"Outdoor games {FROM} on with a closing total: {len(g)}. No stadium coordinates: {nosd}. Forecast request failed: {failed}. Not reached before the time cap: {skipped}. With a day-before forecast: {int(d.d1.notna().sum())}; two days before: {int(d.d2.notna().sum())}; newest run: {int(d.d0.notna().sum())}; a measured wind on file: {int(d.measured.notna().sum())}.")
    print("Day-before forecasts by season:", d[d.d1.notna()].groupby("season").size().to_dict(), "\n")
    b = d[d.d1.notna() & d.measured.notna()]
    if len(b) > 10:
        print(f"- Forecast against measured, {len(b)} games: forecast averages {b.d1.mean():.1f} mph, measured {b.measured.mean():.1f}; they move together {b.d1.corr(b.measured):.2f} (1.0 is perfectly). Measured 10 to 19: {int(((b.measured >= 10) & (b.measured <= 19)).sum())} games; forecast 10 to 19: {int(((b.d1 >= 10) & (b.d1 < 20)).sum())}; both: {int(((b.measured >= 10) & (b.measured <= 19) & (b.d1 >= 10) & (b.d1 < 20)).sum())}.")
    band = lambda c: d[d[c].notna() & (d[c] >= 10) & (d[c] < 20)]
    p = band("d1"); w, l = rec(p)
    print("\n## The rule: day-before forecast 10 to 19 mph, under at the closing total")
    print("- All seasons:", fmt(w, l))
    for S in sorted(d.season.unique()):
        print(f"  - {S}: {fmt(*rec(p[p.season == S]))}")
    w2, l2 = rec(p[p.season.isin([2024, 2025])])
    print("- 2024 and 2025 together:", fmt(w2, l2))
    for lab, lo, hi in (("under 5", 0, 5), ("5 to 9", 5, 10), ("10 to 14", 10, 15), ("15 to 19", 15, 20), ("20 and up", 20, 99)):
        x = d[d.d1.notna() & (d.d1 >= lo) & (d.d1 < hi)]; print(f"  - forecast {lab}: {fmt(*rec(x))}")
    print("\n## Reported beside it")
    print("- Two days before, 10 to 19:", fmt(*rec(band("d2"))))
    print("- Newest model run for the hour, 10 to 19:", fmt(*rec(band("d0"))))
    m = d[d.measured.notna() & (d.measured >= 10) & (d.measured <= 19)]
    print("- Measured wind 10 to 19 on these same seasons:", fmt(*rec(m)))
    both = d[d.d1.notna() & d.measured.notna() & (d.d1 >= 10) & (d.d1 < 20) & (d.measured >= 10) & (d.measured <= 19)]
    fo = d[d.d1.notna() & d.measured.notna() & (d.d1 >= 10) & (d.d1 < 20) & ~((d.measured >= 10) & (d.measured <= 19))]
    mo = d[d.d1.notna() & d.measured.notna() & ~((d.d1 >= 10) & (d.d1 < 20)) & (d.measured >= 10) & (d.measured <= 19)]
    print(f"- Forecast and measured both in the band: {fmt(*rec(both))} | forecast only: {fmt(*rec(fo))} | measured only: {fmt(*rec(mo))}")
    print("- Every outdoor game with a forecast:", fmt(*rec(d[d.d1.notna()])))
    print("\n## Verdict under file 65")
    n = w + l
    if n < 150:
        print(f"NOT SETTLED: {n} games in the band (needs 150).")
    else:
        z = (w - l) / math.sqrt(n); ok = w / n >= 110 / 210 and z >= 2.0 and (w2 + l2 == 0 or w2 >= l2)
        print(f"{'PASS' if ok else 'FAIL'}: {fmt(w, l)}; needs 52.4% and z 2.0; 2024 and 2025 together {fmt(w2, l2)} (must not be under 50%).")


if __name__ == "__main__":
    main()
