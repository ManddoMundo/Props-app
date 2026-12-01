# NBA tracking stats (touches, potential assists, rebound chances)

One file per game day: `<season>/<date>.json.gz`. Inside: `{v, season, date, source, tables: {Passing, Rebounding, Possessions}}`,
each table as `{headers, rows}` exactly as NBA.com's `leaguedashptstats` returns it (one row per player, that day only).

Where it comes from: NBA.com does not answer cloud servers, so the daily job cannot fetch this. A scheduled task on
Armanddo's computer runs `fairline_tracking_daily.py` each morning and saves any new day here. 2024-25, 2025-26 and
2026-27 to Nov 29, 2026 were loaded once from his first pull.

Since v4.8.0 `pipeline/nba.py` reads these through `pipeline/track.py`: assists per potential assist and touches per minute
go into each player's assists rate. Rebounds per chance was tested and left out. If these files fall more than 10 days
behind the box scores the factors switch off until they catch up. Test write-up: `claude/22_ADVANCED_STATS_TEST.md` in the Fair Line project.

Play-in and playoff days: the PC script asks NBA.com for them after the last regular-season day (v2 of the script, Dec 1 2026)
and marks those files with `season_type`. Past seasons' postseason days are added once with `--playoffs`. The model counts
those games, so without them the files fall behind every April and the assists factors switch off until October.
