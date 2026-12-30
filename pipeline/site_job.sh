#!/bin/bash
# Fair Line daily job (v4.2.9). Runs inside GitHub Actions, from the repo root.
#   site_job.sh open   make the fixed work folders, install what the models need, unlock yesterday's books
#   site_job.sh run    run the day (kind comes from the relay step: early, midday, evening, close, lineups, or FORCE=build or FORCE=night), rebuild the app, lock the books
# The books (bets, audit, priced lines) are stored encrypted with RELAY_PASS because they hold sportsbook prices.
# v4.20.0: they live on the `books` branch (one commit, replaced at each save). books_open.sh opens them, this script writes
# the new file to state/state.tar.gz.enc at the end of a run, and the workflow's save step runs books_save.sh before main is saved.
set -eo pipefail
R=$(pwd); P=/home/claude/props; ENC="$R/state/state.tar.gz.enc"
OSSL="openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 -pass env:RELAY_PASS"
[ -n "$RELAY_PASS" ] || { echo "RELAY_PASS is not set"; exit 1; }
if [ "$1" = open ]; then
  [ -w /home/claude ] || { sudo mkdir -p /home/claude && sudo chown -R "$(id -u):$(id -g)" /home/claude; }
  mkdir -p $P/src $P/data $P/out/priced $P/out/lines $P/out/news $P/out/lineups $P/out/games $P/out/poly $P/out/sharps
  [ "$R/pipeline" -ef $P/src ] || cp -r "$R/pipeline/." $P/src/
  # v4.8.0: NBA tracking days (saved by the scheduled task on Armanddo's computer) for nba.py. No folder: the model runs as it did in 4.7.1.
  if [ -d "$R/data/tracking" ]; then mkdir -p $P/data/tracking && cp -r "$R/data/tracking/." $P/data/tracking/ && echo "tracking days: $(find $P/data/tracking -name '*.json.gz' | wc -l)"; fi
  [ -n "$SKIP_PIP" ] || python3 -m pip install -q --only-binary=:all: --require-hashes -r "$R/pipeline/requirements.txt"      # v4.34.0: exact versions with fingerprints
  # v4.20.0: the books open from their own branch (`books`), or from main's copy while the branch does not exist yet.
  # books_open.sh stops the run if the record cannot be opened whole. A run never starts from an empty record.
  rm -f /tmp/books_dirty
  P=$P bash "$R/pipeline/books_open.sh"
  exit 0
fi
# v4.33.0: the engine check, one copy for every kind of run. It stops the run when check.js crashes, when either league's line is
# not there, when a number is off by 1e-2 or more (or is not a number), or when more than 5 players could not be checked.
# Before, a crash was skipped over, and one unchecked NFL player pushed the NBA result out of the two lines that were read.
engine_check(){
  node check.js > /tmp/check_job.log || { echo "ENGINE CHECK FAILED: check.js crashed"; exit 1; }
  grep -E 'worst row|not checked' /tmp/check_job.log || true
  python3 -c "
import re, sys
t = open('/tmp/check_job.log').read(); v = [float(x) for x in re.findall(r'(?:NFL|NBA) checked \\d+ worst rel diff ([0-9.e+-]+)', t)]
miss = sum(int(x) for x in re.findall(r'not checked (?:NFL|NBA) (\\d+)', t)); print('engine check', v)
ok = len(v) == 2 and max(v) < 1e-2 and miss <= 5
if not ok: print('ENGINE CHECK FAILED: nothing is published')
sys.exit(0 if ok else 1)"
}
# v4.33.0: today's games out of a lines file. No games today is normal; a crash is not, and now says so instead of reading as "no lines".
today_lines(){      # date, lines file, output file, league
  local rc=0; python3 daily.py today "$1" "$2" "$3" || rc=$?
  if [ "$rc" = 3 ]; then return 1; fi
  if [ "$rc" != 0 ]; then echo "TODAY STEP FAILED for $4: its lines could not be read"; NOTE="$NOTE $4: the lines could not be read."; return 1; fi
  grep -qE '^(hardrockbet|draftkings|fanduel|betmgm|williamhill_us|betrivers|fanatics)\|' "$3"
}
KIND=$(cat /tmp/relay_kind 2>/dev/null || echo none); [ -n "$FORCE" ] && KIND=$FORCE
D=$(TZ=America/New_York date +%F); cd $P/src; NOTE=""
case "$KIND" in
  early|midday|build)
    # v3.19: lineup news from today's injury report on every run, lines or not (NFL news used to wait for a game day's lines)
    for LG in NBA NFL; do L=$P/out/lines/${LG}_$D.txt; N=$P/out/news/${LG}_$D.txt; [ "$KIND" = midday ] || L=/nonexistent
      if [ -f "$L" ] || [ -f "$N" ]; then python3 daily.py news $D $LG "$([ -f "$N" ] && echo "$N" || echo -)" $([ -f "$L" ] && echo "$L"); fi; done
    bash run.sh
    [ "$KIND" = early ] && NOTE="Morning refresh. Lines and picks come with the late morning run."
    engine_check
    if [ "$KIND" = midday ]; then for LG in NBA NFL; do L=$P/out/lines/${LG}_$D.txt; T=$P/out/lines/${LG}_${D}_today.txt
      if [ -f "$L" ] && today_lines $D "$L" "$T" $LG; then python3 daily.py lines $D $LG "$T"; python3 daily.py pick $D $LG; python3 daily.py confident $D $LG "$T" || echo "CONFIDENT LANE FAILED for $LG"
      else NOTE="$NOTE $LG: no Hard Rock lines for games today."; fi; done
      python3 daily.py fill $D || echo "FILL STEP FAILED"
      python3 games.py && python3 daily.py gpicks $D log || echo "GAME PICKS STEP FAILED"
      # v4.11.0 college paper test: the first line seen for each college game today, with a paper pick where the rule fires. Tracking only.
      timeout 300 python3 cbb.py picks $D || echo "COLLEGE PAPER PICKS FAILED"
      # v4.2 game price lane (shadow, bounded wall-clock timeout so a stalled external API can never kill the daily job)
      timeout 180 python3 sharps.py pull $D || echo "POLYMARKET STEP FAILED"
      timeout 60 python3 gline.py log $D || echo "GAME PRICE LANE FAILED"
      # v4.2.9 combined fair price, shadow book (tracking only: its own file, never the bets). Logged once, from the midday prices.
      timeout 180 python3 fairshadow.py log $D || echo "FAIR SHADOW FAILED"; fi ;;
  evening)      # v3.17: about 6 PM. Fresh injuries into the model, closing numbers for the midday bets, then a second look under the same rules
    for LG in NBA NFL; do L=$P/out/lines/${LG}_${D}_pm.txt; N=$P/out/news/${LG}_$D.txt
      if [ -f "$L" ] || [ -f "$N" ]; then python3 daily.py news $D $LG "$([ -f "$N" ] && echo "$N" || echo -)" $([ -f "$L" ] && echo "$L"); fi; done
    bash run.sh
    engine_check
    # v3.37: a ticket on a player now ruled out is voided here, before the second look, so its slot goes to the next side that clears the bar
    for LG in NBA NFL; do python3 daily.py scratch $D $LG || echo "SCRATCH STEP FAILED for $LG"; done
    for LG in NBA NFL; do L=$P/out/lines/${LG}_${D}_pm.txt; T=$P/out/lines/${LG}_${D}_pm_today.txt
      if [ -f "$L" ]; then python3 daily.py close $D $LG "$(TZ=America/New_York date '+%-I:%M %p ET'), evening" "$L" || true; fi
      if [ -f "$L" ] && today_lines $D "$L" "$T" $LG; then FL_RUN=pm python3 daily.py lines $D $LG "$T" && python3 daily.py evening $D $LG || echo "EVENING PASS FAILED for $LG"
      else NOTE="$NOTE $LG: no evening Hard Rock lines for games still to come."; fi; done
    python3 games.py || echo "GAME MODEL STEP FAILED"
    timeout 180 python3 sharps.py pull $D || echo "POLYMARKET STEP FAILED"
    timeout 60 python3 gline.py close $D || echo "GAME PRICE LANE FAILED"       # v4.2: bounded closing numbers
    timeout 300 python3 cbb.py close $D || echo "COLLEGE CLOSE STEP FAILED"      # v4.11.0: later college lines for the paper test (and first lines for games that had none at midday)
    # v4.2.9: a later price for the shadow book's open sides
    F=$P/out/lines/NBA_${D}_pm_today.txt; if [ -f "$F" ]; then timeout 120 python3 fairshadow.py close $D "$(TZ=America/New_York date '+%-I:%M %p ET'), evening" "$F" || echo "FAIR SHADOW CLOSE FAILED"; fi ;;
  night)
    # v4.19.0: the night check, started from Claude's schedule every hour from about 9:40 PM to 2:40 AM Eastern. No credits,
    # no lines, no picks: it only grades what has finished (ESPN's box score for NBA tickets, final scores for game picks and
    # college) and rebuilds the app. If nothing finished since the last save it stops here and saves nothing, so the
    # repository grows only when a result came in.
    BEFORE=$(python3 night_sig.py); echo "night check, before: $BEFORE"
    bash run.sh
    engine_check
    AFTER=$(python3 night_sig.py); echo "night check, after:  $AFTER"
    if [ "$BEFORE" = "$AFTER" ]; then echo "night check: nothing new was settled; the app is left as it is and nothing is saved"; exit 0; fi
    echo "night check: results came in; rebuilding the app"
    NOTE="Night update: results settled as games finished." ;;
  close|lineups)
    # v3.24/v3.39: close (Sunday ~12:30 PM) and lineups (~6:40 and ~9:15 PM): fresh injuries, NBA starting lineups, late prices.
    fresh(){ [ -f "$1" ] && [ -n "$(find "$1" -mmin -25)" ]; }
    for LG in NBA NFL; do for F in $P/out/lines/${LG}_${D}_close*.txt; do
      if [ -f "$F" ]; then python3 daily.py close $D $LG "$(TZ=America/New_York date '+%-I:%M %p ET'), relay" "$F" || true; fi; done; done
    for LG in NBA NFL; do N=$P/out/news/${LG}_$D.txt; F=$P/out/lines/${LG}_${D}_late.txt; L=$P/out/lines/${LG}_${D}_pm.txt; [ -f "$L" ] || L=$P/out/lines/${LG}_$D.txt
      if [ -f "$N" ]; then if fresh "$F"; then python3 daily.py news $D $LG "$N" "$F"; else FL_NEWS=late python3 daily.py news $D $LG "$N" $([ -f "$L" ] && echo "$L"); fi; fi; done
    bash run.sh
    engine_check
    for LG in NBA NFL; do python3 daily.py scratch $D $LG || echo "SCRATCH STEP FAILED for $LG"; done
    for LG in NBA NFL; do F=$P/out/lines/${LG}_${D}_late.txt; L=$P/out/lines/${LG}_${D}_pm.txt; [ -f "$L" ] || L=$P/out/lines/${LG}_$D.txt; T=$P/out/lines/${LG}_${D}_late_today.txt
      if fresh "$F"; then
        python3 daily.py close $D $LG "$(TZ=America/New_York date '+%-I:%M %p ET'), late" "$F" || true
        if today_lines $D "$F" "$T" $LG; then FL_RUN=late python3 daily.py lines $D $LG "$T" && python3 daily.py evening $D $LG late || echo "LATE PASS FAILED for $LG"; fi
      elif [ -f "$L" ] && today_lines $D "$L" "$T" $LG; then FL_RUN=late python3 daily.py lines $D $LG "$T" || echo "LATE PRICING FAILED for $LG"; fi; done
    # v4.2: capture real pre-kickoff Sunday NFL closes (12:30 PM) and late NBA pre-tip closes (6:40 / 9:15 PM) + final Polymarket trades
    timeout 180 python3 sharps.py pull $D || echo "POLYMARKET STEP FAILED"
    timeout 60 python3 gline.py close $D || echo "GAME PRICE LANE CLOSE FAILED"
    timeout 300 python3 cbb.py close $D || echo "COLLEGE CLOSE STEP FAILED"      # v4.11.0
    # v4.2.9: the shadow book's open sides against the late prices, only when a late pull is fresh
    F=$P/out/lines/NBA_${D}_late_today.txt; if fresh "$P/out/lines/NBA_${D}_late.txt" && [ -f "$F" ]; then timeout 120 python3 fairshadow.py close $D "$(TZ=America/New_York date '+%-I:%M %p ET'), late" "$F" || echo "FAIR SHADOW CLOSE FAILED"; fi ;;
  *) echo "nothing to build ($KIND)"; exit 0 ;;
esac
python3 build.py; python3 site.py
mkdir -p "$R/docs" "$R/state"; cp -r $P/site/docs/. "$R/docs/"
python3 daily.py report > "$R/state/report.txt" 2>/dev/null || true
# v4.2.5: read-only what-if. Only prints when today's midday board was repriced after the pick was made (a rerun on a fuller pull).
for LG in NBA NFL; do python3 daily.py repick "$D" $LG >> "$R/state/report.txt" 2>/dev/null || true; done
python3 daily.py summary "$D" "$KIND" "$NOTE" > "$R/state/summary.json"
# v4.2: append game price lane & wallet board reports (stderr printed to job log, never fatal) and update summary counts
timeout 60 python3 gline.py report >> "$R/state/report.txt" || echo "GAME PRICE REPORT FAILED"      # v4.13.0: each on its own line, so one failing is no longer hidden by the other passing
timeout 60 python3 sharps.py report >> "$R/state/report.txt" || echo "WALLET BOARD REPORT FAILED"
# v4.2.9: grade the combined fair price shadow book and add it to the report (tracking only, never fatal)
timeout 120 python3 fairshadow.py grade || echo "FAIR SHADOW GRADE FAILED"
timeout 60 python3 fairshadow.py report >> "$R/state/report.txt" || echo "FAIR SHADOW REPORT FAILED"
timeout 60 python3 cbb.py report >> "$R/state/report.txt" || echo "COLLEGE REPORT FAILED"      # v4.11.0
# v4.32.0: shadow logs (shadows.py): college totals at the first line, college game prices, NFL teaser legs and (v4.35.0) NFL totals. Tracking only, own files, never fatal.
# The BestBook trail is read from its own branch into /tmp (yesterday's and today's college files only). Without it the totals part uses the relay's pull.
rm -rf /tmp/fl_trail; Y=$(TZ=America/New_York date -d yesterday +%F)
( set +e; export GIT_TERMINAL_PROMPT=0
  timeout 120 git clone -q --depth 1 --filter=blob:none --no-checkout --single-branch -b bb-trail "https://github.com/${GITHUB_REPOSITORY:-ManddoMundo/Props-app}.git" /tmp/fl_trail \
  && cd /tmp/fl_trail && git sparse-checkout set --no-cone "/data/trail/CBB_$Y*" "/data/trail/CBB_$D*" && timeout 120 git checkout -q ) || echo "SHADOW TRAIL NOT READ: the totals log uses the relay's pull"
FL_TRAIL=/tmp/fl_trail timeout 420 python3 shadows.py run "$D" || echo "SHADOW LOGS FAILED (tracking only; nothing else is affected)"
timeout 60 python3 shadows.py report >> "$R/state/report.txt" || echo "SHADOW REPORT FAILED"
# v4.37.0: exchange value lanes (valuelane.py). Tracking only, its own file, never fatal. NBA and NFL pulls of yesterday and today come from the same trail copy.
( set +e; export GIT_TERMINAL_PROMPT=0; cd /tmp/fl_trail && git sparse-checkout set --no-cone "/data/trail/NBA_$Y*" "/data/trail/NBA_$D*" "/data/trail/NFL_$Y*" "/data/trail/NFL_$D*" && timeout 150 git checkout -q ) || echo "VALUE LANES: trail not read this run"
FL_TRAIL=/tmp/fl_trail FL_VALUE_SECONDS=150 timeout 240 python3 valuelane.py run "$D" || echo "VALUE LANES FAILED (tracking only; nothing else is affected)"
timeout 60 python3 valuelane.py report >> "$R/state/report.txt" || echo "VALUE LANES REPORT FAILED"
timeout 60 python3 gline.py summary "$R/state/summary.json" || echo "GAME PRICE SUMMARY FAILED"
# v4.24.3: a small public file for the iPhone Home Screen widget (record, last results, latest tickets). Display only, reads the books and never changes them, never fatal.
timeout 60 python3 widget_feed.py "$R/docs/widget.json" "$R/state/summary.json" || echo "WIDGET FEED FAILED"
# v4.2: prune all daily state files including out/poly and out/sharps/<date>.json so encrypted state stays bounded
find $P/out/priced -name '*.json' -mtime +21 -delete 2>/dev/null || true
find $P/out/lines $P/out/news $P/out/lineups -name '*.txt' -mtime +6 -delete 2>/dev/null || true
find $P/out/games -name '*.txt' -mtime +30 -delete 2>/dev/null || true
find $P/out/poly -name '*.txt' -mtime +14 -delete 2>/dev/null || true
# v4.17.0: the confident-plays candidate lists are written once and never read again (the picks themselves live in history.json).
# They had grown to 24 MB of the saved books. College prop pulls are kept two weeks like the other pulls.
find $P/out/conf -name '*.json' -mtime +7 -delete 2>/dev/null || true
find $P/out/cprops -name '*.txt' -mtime +14 -delete 2>/dev/null || true
find $P/out/sharps -maxdepth 1 -name '20*.json' -mtime +14 -delete 2>/dev/null || true
# v4.2: atomic encrypted state write (never truncates $ENC in-place)
tar -C $P --exclude='out/index.html' -czf - out | $OSSL -salt -out "$ENC.tmp" && mv "$ENC.tmp" "$ENC"
: > /tmp/books_dirty      # v4.22.3: tells books_save.sh this run locked a new books file (see that script)
echo "built $KIND for $D:"; cat "$R/state/summary.json"
