#!/bin/bash
# Fair Line books, saving (v4.20.0). Called by the workflow's save step, from the repo root, BEFORE main is saved,
# with RELAY_PASS set. It puts the encrypted books on the `books` branch as a single commit that replaces the last one.
#
# What keeps the record safe:
#   1. The new file is opened and read before it replaces anything. It must decrypt, unpack and hold a bet history.
#   2. It must hold at least as many bets as the copy this run opened. Bets are never deleted (a bet that is replaced is
#      marked, not removed), so fewer bets means something is wrong, and the save is refused.
#   3. The copy being replaced is kept first: on `books-prev` (always), and on `books-yesterday` when the day has changed.
#      Once a day it is also attached to the release `books-backup` as books-<day>.tar.gz.enc; the newest 14 are kept.
#   4. After the push the branch is read back and must be the commit just made.
#   5. (v4.22.3) Only a run that wrote a new books file saves one, and only over the copy that run opened.
# If any of 1, 2 or 4 fails this exits 1 and the workflow saves nothing to main either, so the app and the books cannot
# drift apart. Nothing readable is written: the file is the same encrypted file the job has always saved.
set -eo pipefail
R=$(pwd); P=${P:-/home/claude/props}; ENC="$R/state/state.tar.gz.enc"
OSSL="openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 -pass env:RELAY_PASS"
[ -f "$ENC" ] || { echo "books: no books file in this run, nothing to save"; exit 0; }
# v4.22.3: only a run that locked a new books file may save. site_job.sh leaves /tmp/books_dirty right after it writes the file.
# Without this, a run that ended early (a night check with nothing to grade, nothing to build) or failed before the books were
# locked still had main's checked-out copy at this path. If that copy was older than the books branch and held the same number
# of bets, it passed check 2 and replaced the newer books.
[ -f /tmp/books_dirty ] || { echo "books: this run did not lock a new books file (it ended early or stopped before the books were written), nothing to save"; exit 0; }
[ -n "$RELAY_PASS" ] || { echo "BOOKS SAVE FAILED: RELAY_PASS is not set"; exit 1; }
NEW=$(sha256sum "$ENC" | cut -d' ' -f1); OPENED=$(cat /tmp/books_open.sha 2>/dev/null || true); OLDC=$(cat /tmp/books_open.commit 2>/dev/null || true)
if [ -n "$OPENED" ] && [ "$NEW" = "$OPENED" ] && [ -n "$OLDC" ]; then echo "books: unchanged since they were opened, nothing to save"; exit 0; fi
# 1. open and read the new file
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
$OSSL -d -in "$ENC" | tar -C "$T" -xzf - out/history.json 2>/dev/null || { echo "BOOKS SAVE REFUSED: the new books file does not decrypt and unpack"; exit 1; }
read -r BETS SETTLED < <(python3 -c "
import json; b=json.load(open('$T/out/history.json'))['bets']
print(len(b), sum(1 for x in b if x.get('status') not in (None,'open')))" 2>/dev/null) || true
case "$BETS" in ''|*[!0-9]*) echo "BOOKS SAVE REFUSED: the new books file has no readable bet history"; exit 1;; esac
# 2. never fewer bets than the copy this run opened
WAS=$(cat /tmp/books_open.bets 2>/dev/null || echo 0); case "$WAS" in ''|*[!0-9]*) WAS=0;; esac
if [ "$BETS" -lt "$WAS" ]; then echo "BOOKS SAVE REFUSED: the new books hold $BETS bets and the copy opened held $WAS. Bets are never deleted, so nothing is saved."; exit 1; fi
DAY=$(TZ=America/New_York date +%F); NOW=$(date -u +%Y-%m-%dT%H:%MZ)
git config user.name >/dev/null 2>&1 || { git config user.name "fair-line"; git config user.email "fair-line@users.noreply.github.com"; }
# 3. keep the copy being replaced
if [ -n "$OLDC" ] && git cat-file -e "$OLDC^{commit}" 2>/dev/null; then
  git push -q -f origin "$OLDC:refs/heads/books-prev" && echo "books: the copy being replaced is kept on books-prev" || echo "books: NOTE books-prev could not be updated"
  ODAY=$(git cat-file blob "$OLDC:BOOKS.json" 2>/dev/null | python3 -c "import json,sys;print(json.load(sys.stdin).get('day',''))" 2>/dev/null || true)
  if [ -n "$ODAY" ] && [ "$ODAY" != "$DAY" ]; then
    git push -q -f origin "$OLDC:refs/heads/books-yesterday" && echo "books: the last copy of $ODAY is kept on books-yesterday" || echo "books: NOTE books-yesterday could not be updated"
    if [ -n "$GH_TOKEN" ] && command -v gh >/dev/null 2>&1; then      # the daily backup outside the branches; never fatal
      ( set +e
        git cat-file blob "$OLDC:state/state.tar.gz.enc" > "$T/books-$ODAY.tar.gz.enc"
        gh release view books-backup >/dev/null 2>&1 || gh release create books-backup --title "Books backups" --notes "One encrypted copy of the books per day, the newest 14. Made by the daily job (pipeline/books_save.sh). Not a software release." >/dev/null 2>&1
        if gh release upload books-backup "$T/books-$ODAY.tar.gz.enc" --clobber >/dev/null 2>&1; then echo "books: daily backup books-$ODAY.tar.gz.enc attached to the books-backup release"
          gh release view books-backup --json assets --jq '.assets[].name' 2>/dev/null | grep '^books-20' | sort | head -n -14 | while read -r A; do gh release delete-asset books-backup "$A" -y >/dev/null 2>&1 && echo "books: old backup $A removed"; done
        else echo "books: NOTE the daily backup could not be attached to the release (the branches still hold yesterday's copy)"; fi ) || true
    fi
  fi
fi
# the new single commit: the books file and a small plain note (counts and times only)
VER=$(cat "$R/pipeline/VERSION" 2>/dev/null | tr -d '\n' || true)
printf '{"saved_utc": "%s", "day": "%s", "version": "%s", "bets": %s, "settled": %s, "sha256": "%s", "bytes": %s}\n' "$NOW" "$DAY" "$VER" "$BETS" "${SETTLED:-0}" "$NEW" "$(stat -c %s "$ENC")" > "$T/BOOKS.json"
B1=$(git hash-object -w "$ENC"); B2=$(git hash-object -w "$T/BOOKS.json")
ST=$(printf '100644 blob %s\tstate.tar.gz.enc\n' "$B1" | git mktree)
TR=$(printf '100644 blob %s\tBOOKS.json\n040000 tree %s\tstate\n' "$B2" "$ST" | git mktree)
C=$(git commit-tree "$TR" -m "books $NOW ($BETS bets)")
OKP=""
# v4.22.3: replace the books only if the branch still holds the commit this run opened. If something else saved in between,
# the push is refused and this run saves nothing, instead of overwriting books it never read.
if [ -n "$OLDC" ]; then LEASE="--force-with-lease=refs/heads/books:$OLDC"; else LEASE="-f"; fi
for TRY in 1 2 3; do if git push -q $LEASE origin "$C:refs/heads/books"; then OKP=1; break; fi; sleep 4; done
[ -n "$OKP" ] || { echo "BOOKS SAVE FAILED: the books branch could not be updated. Nothing is saved to main either."; exit 1; }
# 4. read it back
GOT=$(git ls-remote --heads origin books | cut -f1)
[ "$GOT" = "$C" ] || { echo "BOOKS SAVE FAILED: the books branch does not hold the commit just made ($GOT, expected $C)"; exit 1; }
echo "$C" > /tmp/books_open.commit; echo "$NEW" > /tmp/books_open.sha; echo "$BETS" > /tmp/books_open.bets
echo "books saved to the books branch: $BETS bets, $SETTLED settled, $(( $(stat -c %s "$ENC") / 1048576 )) MB"
