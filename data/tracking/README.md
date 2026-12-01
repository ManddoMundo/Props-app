# NBA tracking stats (touches, potential assists, rebound chances)

One file per game day: `<season>/<date>.json.gz`. Inside: `{v, season, date, source, tables: {Passing, Rebounding, Possessions}}`,
each table as `{headers, rows}` exactly as NBA.com's `leaguedashptstats` returns it (one row per player, that day only).

Where it comes from: NBA.com does not answer cloud servers, so the daily job cannot fetch this. A scheduled task on
Armanddo's computer runs `fairline_tracking_daily.py` each morning and saves any new day here. 2024-25, 2025-26 and
2026-27 to Nov 29, 2026 were loaded once from his first pull.

Nothing in the pipeline reads these yet. The lab test that led here is `claude/22_ADVANCED_STATS_TEST.md` in the Fair Line project:
assists per potential assist and rebounds per chance improved the NBA assists and rebounds projections on seasons the fit never saw.
