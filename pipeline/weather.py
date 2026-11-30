"""Kickoff weather for this week's NFL games (v4.3.0). Display and tracking only: nothing here feeds the model or a pick.

For every game left in the week it writes one entry to out/weather.json, keyed by game id:
  indoors (fixed dome):          {roof, stadium, city}
  outdoors:                      the same plus temp, feel, wind, gust, rain, precip, code, cond, tone, sev, hours, asof
  retractable or covered roof:   the same forecast with out=1 (the weather outside the building, in case the roof is open)

The forecast is Open-Meteo's hourly forecast (free, no key) at the stadium, read over the four clock hours from kickoff
(kickoff to kickoff + 3). Temperature, feels-like and wind are the average of those hours; gusts and the chance of rain are
the highest of them; precip is the total in inches. The label (cond) and the tint (tone) come from the fixed rules in
label() below, so the same numbers always read the same way.

The keys wind and temp keep their v3.12 meaning, so the Games tab's wind note and the game pick log read them as before.
A failed download keeps the game's last entry; if every download fails the last file is left as it was."""
import json, os, sys, datetime, urllib.request, urllib.parse
import pandas as pd

D = "/home/claude/props/data/"
O = "/home/claude/props/out/"
API = os.environ.get("WEATHER_API", "https://api.open-meteo.com/v1/forecast")      # the test harness points this at a stand-in

# every stadium in the schedule file, by its stadium id: name, place, roof, latitude, longitude.
# roof: outdoors, dome (fixed, closed), retractable (can open), covered (a roof over the field with open sides).
SD = {
    "ATL97": ("Mercedes-Benz Stadium", "Atlanta, GA", "retractable", 33.755, -84.401),
    "BAL00": ("M&T Bank Stadium", "Baltimore, MD", "outdoors", 39.278, -76.623),
    "BOS00": ("Gillette Stadium", "Foxborough, MA", "outdoors", 42.091, -71.264),
    "BUF00": ("Highmark Stadium", "Orchard Park, NY", "outdoors", 42.774, -78.787),
    "BUF01": ("Highmark Stadium", "Orchard Park, NY", "outdoors", 42.774, -78.787),
    "CAR00": ("Bank of America Stadium", "Charlotte, NC", "outdoors", 35.226, -80.853),
    "CHI98": ("Soldier Field", "Chicago, IL", "outdoors", 41.862, -87.617),
    "CIN00": ("Paycor Stadium", "Cincinnati, OH", "outdoors", 39.095, -84.516),
    "CLE00": ("Huntington Bank Field", "Cleveland, OH", "outdoors", 41.506, -81.699),
    "DAL00": ("AT&T Stadium", "Arlington, TX", "retractable", 32.748, -97.093),
    "DEN00": ("Empower Field at Mile High", "Denver, CO", "outdoors", 39.744, -105.020),
    "DET00": ("Ford Field", "Detroit, MI", "dome", 42.340, -83.046),
    "GNB00": ("Lambeau Field", "Green Bay, WI", "outdoors", 44.501, -88.062),
    "HOU00": ("NRG Stadium", "Houston, TX", "retractable", 29.685, -95.411),
    "IND00": ("Lucas Oil Stadium", "Indianapolis, IN", "retractable", 39.760, -86.164),
    "JAX00": ("EverBank Stadium", "Jacksonville, FL", "outdoors", 30.324, -81.637),
    "KAN00": ("GEHA Field at Arrowhead Stadium", "Kansas City, MO", "outdoors", 39.049, -94.484),
    "LAX01": ("SoFi Stadium", "Inglewood, CA", "covered", 33.953, -118.339),
    "MIA00": ("Hard Rock Stadium", "Miami Gardens, FL", "outdoors", 25.958, -80.239),
    "MIN01": ("U.S. Bank Stadium", "Minneapolis, MN", "dome", 44.974, -93.258),
    "NAS00": ("Nissan Stadium", "Nashville, TN", "outdoors", 36.166, -86.771),
    "NOR00": ("Caesars Superdome", "New Orleans, LA", "dome", 29.951, -90.081),
    "NYC01": ("MetLife Stadium", "East Rutherford, NJ", "outdoors", 40.813, -74.074),
    "PHI00": ("Lincoln Financial Field", "Philadelphia, PA", "outdoors", 39.901, -75.168),
    "PHO00": ("State Farm Stadium", "Glendale, AZ", "retractable", 33.528, -112.263),
    "PIT00": ("Acrisure Stadium", "Pittsburgh, PA", "outdoors", 40.447, -80.016),
    "SEA00": ("Lumen Field", "Seattle, WA", "outdoors", 47.595, -122.332),
    "SFO01": ("Levi's Stadium", "Santa Clara, CA", "outdoors", 37.403, -121.970),
    "TAM00": ("Raymond James Stadium", "Tampa, FL", "outdoors", 27.976, -82.503),
    "VEG00": ("Allegiant Stadium", "Las Vegas, NV", "dome", 36.091, -115.184),
    "WAS00": ("Northwest Stadium", "Landover, MD", "outdoors", 38.908, -76.864),
    # games abroad
    "LON00": ("Wembley Stadium", "London", "outdoors", 51.556, -0.280),
    "LON02": ("Tottenham Hotspur Stadium", "London", "outdoors", 51.604, -0.066),
    "MEX00": ("Estadio Banorte", "Mexico City", "outdoors", 19.303, -99.150),
    "MUN01": ("Allianz Arena", "Munich", "outdoors", 48.219, 11.625),
    "FRA00": ("Deutsche Bank Park", "Frankfurt", "retractable", 50.069, 8.645),
    "BER00": ("Olympiastadion", "Berlin", "outdoors", 52.515, 13.239),
    "MAD01": ("Santiago Bernabeu", "Madrid", "retractable", 40.453, -3.688),
    "SAO00": ("Neo Quimica Arena", "Sao Paulo", "outdoors", -23.545, -46.474),
    "RIO00": ("Maracana", "Rio de Janeiro", "outdoors", -22.912, -43.230),
    "MEL00": ("Melbourne Cricket Ground", "Melbourne", "outdoors", -37.820, 144.983),
    "PAR00": ("Stade de France", "Saint-Denis", "outdoors", 48.924, 2.360),
    "DUB00": ("Croke Park", "Dublin", "outdoors", 53.361, -6.251),
}
SNOW = {71, 73, 75, 77, 85, 86}
THUNDER = {95, 96, 99}
SKY = {0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast", 45: "Fog", 48: "Fog"}


def label(temp, wind, gust, rain, precip, codes):
    """The fixed rules. Returns (cond, tone, sev).
    Wet:   thunder or snow in any hour with a 30%+ chance; Rain at 60%+ (Heavy rain at 0.30 in or more); Showers possible at 30 to 59%.
    Wind:  Very windy at 20+ mph sustained or 35+ gusts; Windy at 15+ or 25+ gusts; Breezy at 10+ (the tested 10 mph mark).
    Temp:  Frigid at 20 F or lower; Freezing at 32 F or lower; Hot at 90 F or higher.
    tone:  wet (rain 60%+, snow, thunder) > wind (15+ or gusts 25+) > watch (wind 10+, rain 30%+ or freezing) > ok.
    sev ranks the week's games from worst to mildest; it is only an ordering, not a forecast."""
    rain = rain or 0; gust = gust or 0; precip = precip or 0
    cs = {int(c) for c in codes if c is not None}
    thunder = bool(cs & THUNDER) and rain >= 30
    snow = bool(cs & SNOW) and rain >= 30
    parts = []
    if thunder: parts.append("Thunderstorms")
    elif snow: parts.append("Heavy snow" if cs & {75, 86} else "Snow")
    elif rain >= 60: parts.append("Heavy rain" if precip >= 0.30 else "Rain")
    elif rain >= 30: parts.append("Showers possible")
    if wind >= 20 or gust >= 35: parts.append("Very windy")
    elif wind >= 15 or gust >= 25: parts.append("Windy")
    elif wind >= 10: parts.append("Breezy")
    if temp is not None:
        if temp <= 20: parts.append("Frigid")
        elif temp <= 32: parts.append("Freezing")
        elif temp >= 90: parts.append("Hot")
    if not parts:
        worst = max(cs) if cs else None
        parts.append(SKY.get(worst, "Dry"))
    cond = parts[0] + "".join(", " + p.lower() for p in parts[1:])
    if thunder or snow or rain >= 60: tone = "wet"
    elif wind >= 15 or gust >= 25: tone = "wind"
    elif wind >= 10 or rain >= 30 or (temp is not None and temp <= 32): tone = "watch"
    else: tone = "ok"
    sev = max(0, wind - 8) * 1.5 + max(0, gust - 20) * 0.5 + (rain / 8 if rain >= 30 else 0) + (6 if snow else 0) + (4 if thunder else 0)
    if temp is not None: sev += max(0, 32 - temp) / 4
    return cond, tone, round(sev, 1)


def forecast(lat, lon, day, hhmm):
    """The four clock hours from kickoff (Eastern time, as the schedule file gives it) at one place."""
    k0 = datetime.datetime.fromisoformat(f"{day}T{str(hhmm).strip().split(':')[0].zfill(2)}:00")      # v4.5.3: an hour written without its leading zero ("9:30") is read too
    end = (k0 + datetime.timedelta(hours=3)).date().isoformat()
    q = urllib.parse.urlencode(dict(latitude=lat, longitude=lon, wind_speed_unit="mph", temperature_unit="fahrenheit", precipitation_unit="inch",
                                    hourly="temperature_2m,apparent_temperature,wind_speed_10m,wind_gusts_10m,precipitation_probability,precipitation,weather_code",
                                    timezone="America/New_York", start_date=day, end_date=end))
    with urllib.request.urlopen(API + "?" + q, timeout=30) as r:
        h = json.load(r)["hourly"]
    want = {(k0 + datetime.timedelta(hours=i)).strftime("%Y-%m-%dT%H:00") for i in range(4)}
    idx = [i for i, t in enumerate(h["time"]) if t in want]
    col = lambda k: [h[k][i] for i in idx if h.get(k) and h[k][i] is not None]
    w, t = col("wind_speed_10m"), col("temperature_2m")
    if not w or not t:
        return None
    f, g, pp, pr, cd = col("apparent_temperature"), col("wind_gusts_10m"), col("precipitation_probability"), col("precipitation"), col("weather_code")
    avg = lambda a: sum(a) / len(a)
    out = dict(wind=round(avg(w), 1), temp=round(avg(t)), feel=round(avg(f)) if f else None, gust=round(max(g)) if g else None,
               rain=round(max(pp)) if pp else None, precip=round(sum(pr), 2) if pr else None, code=int(max(cd)) if cd else None)
    out["cond"], out["tone"], out["sev"] = label(out["temp"], out["wind"], out["gust"], out["rain"], out["precip"], cd)
    g2 = lambda k, i: h[k][i] if h.get(k) and h[k][i] is not None else None
    out["hours"] = [[int(h["time"][i][11:13]), None if g2("temperature_2m", i) is None else round(g2("temperature_2m", i)),
                     None if g2("wind_speed_10m", i) is None else round(g2("wind_speed_10m", i)),
                     None if g2("wind_gusts_10m", i) is None else round(g2("wind_gusts_10m", i)),
                     None if g2("precipitation_probability", i) is None else round(g2("precipitation_probability", i))] for i in idx]
    return out


def place(r):
    """Stadium name, place, roof and coordinates for one schedule row. An unknown stadium keeps the file's own name and roof."""
    sid = None if pd.isna(r.stadium_id) else str(r.stadium_id)
    if sid in SD:
        n, c, roof, la, lo = SD[sid]
        return dict(stadium=n, city=c, roof=roof), (la, lo)
    roof = None if pd.isna(r.roof) else ("dome" if r.roof in ("dome", "closed") else "retractable" if r.roof == "open" else "outdoors")
    return dict(stadium=None if pd.isna(r.stadium) else str(r.stadium), city=None, roof=roof or "unknown"), None


def venue(w, roof, neutral):
    """What games.py puts on each game card. roof and the wind and temp keys mean what they did before v4.3.0
    (wind and temp only for a game played outdoors); wx carries the whole entry for the weather report."""
    w = w or None
    real = (w or {}).get("roof") or "outdoors"      # an entry written before v4.3.0 has no roof key and was always outdoors
    od = bool(w) and real == "outdoors" and w.get("wind") is not None
    return dict(roof="neutral" if neutral else (roof or "retractable"), wind=w["wind"] if od else None, temp=w.get("temp") if od else None, wx=w)


def main():
    g = pd.read_csv(D + "nfl_games.csv", low_memory=False)
    up = g[(g.season == g.season.max()) & g.result.isna()]
    if up.empty:
        print("weather: no games ahead"); return
    up = up[up.week == up.week.min()]
    old = json.load(open(O + "weather.json")) if os.path.exists(O + "weather.json") else {}
    now = datetime.datetime.now(datetime.timezone.utc); today = now.date(); stamp = now.strftime("%Y-%m-%dT%H:%MZ")
    out, n, asked, bad, err = {}, 0, 0, 0, ""
    for r in up.itertuples():
        e, ll = place(r)
        if e["roof"] in ("outdoors", "retractable", "covered") and ll and not pd.isna(r.gametime):
            try:
                day = datetime.date.fromisoformat(str(r.gameday))
                if -1 <= (day - today).days <= 14:
                    asked += 1
                    f = forecast(ll[0], ll[1], str(r.gameday), str(r.gametime))
                    if f:
                        e.update(f); e["asof"] = stamp; n += 1
                        if e["roof"] != "outdoors": e["out"] = 1
                    else:
                        raise ValueError("no hours returned")
            except Exception as x:
                bad += 1; err = str(x)[:80]
                prev = old.get(r.game_id) or {}
                if prev.get("wind") is not None:      # keep the last forecast for this game, with its own time on it
                    keep = {k: v for k, v in prev.items() if k not in ("stadium", "city", "roof")}
                    # v4.5.3: an entry saved before v4.3.0 has no label, tint or rank; fill all three from its own numbers, and mark a roofed building as before
                    lb = label(prev.get("temp"), prev["wind"], prev.get("gust") or 0, prev.get("rain") or 0, prev.get("precip") or 0, [])
                    for k, v in zip(("cond", "tone", "sev"), lb): keep.setdefault(k, v)
                    e.update(keep)
                    if e["roof"] != "outdoors": e["out"] = 1
        out[r.game_id] = e
    if asked and not n:
        print(f"weather: all {asked} forecasts failed ({err}), the last file stays"); return
    json.dump(out, open(O + "weather.json", "w"), separators=(",", ":"))
    print(f"weather: {len(out)} games, {n} with a forecast" + (f", {bad} failed ({err})" if bad else ""))


if __name__ == "__main__":
    main()
