#!/bin/bash
# Fair Line books, opening (v4.20.0). Called by site_job.sh open, from the repo root, with RELAY_PASS set.
# The books (bets, audit, priced lines) are one encrypted file. From v4.20.0 the live copy is on its own branch, `books`,
# which holds only the newest copy and is replaced at each save, so the repository stops growing by 12 MB a save.
# v4.22.4: main no longer carries a copy (the file is ignored there). The comparison below only runs if a copy is on disk,
# which now happens only in a checkout of an old commit.
#
# Order: the books branch if it exists, else main's copy. A run NEVER starts from an empty record: if the branch exists
# but cannot be fetched, or no copy can be opened, or what opens has no bet history, the run stops here.
# Leaves: the books unpacked under $P, /tmp/books_open.sha (sha256 of the file opened), /tmp/books_open.bets,
# /tmp/books_open.commit (the books branch commit, empty if main's copy was used).
set -eo pipefail
P=${P:-/home/claude/props}; R=$(pwd); MAIN="$R/state/state.tar.gz.enc"; PICK=/tmp/books_open.enc
OSSL="openssl enc -aes-256-cbc -pbkdf2 -iter 200000 -md sha256 -pass env:RELAY_PASS"
[ -n "$RELAY_PASS" ] || { echo "BOOKS NOT OPENED: RELAY_PASS is not set"; exit 1; }
rm -f /tmp/books_open.sha /tmp/books_open.bets /tmp/books_open.commit "$PICK"
set +e; git ls-remote --exit-code --heads origin books >/dev/null 2>&1; HAS=$?; set -e
SRC=""
if [ "$HAS" = "0" ]; then
  OKF=""
  for TRY in 1 2 3; do if git fetch -q --depth 1 origin books; then OKF=1; break; fi; sleep 5; done
  [ -n "$OKF" ] || { echo "BOOKS NOT OPENED: the books branch exists but could not be fetched. Nothing is run, so nothing can be lost."; exit 1; }
  C=$(git rev-parse FETCH_HEAD)
  git cat-file blob "$C:state/state.tar.gz.enc" > "$PICK" || { echo "BOOKS NOT OPENED: the books branch has no books file"; exit 1; }
  echo "$C" > /tmp/books_open.commit; SRC="the books branch"
  if [ -f "$MAIN" ]; then
    if cmp -s "$PICK" "$MAIN"; then echo "books: the books branch and main's copy are the same file"
    else echo "books: the books branch and main's copy DIFFER; the branch is used (it is saved first, so it is never the older one)"; fi
  fi
elif [ "$HAS" = "2" ]; then
  if [ -f "$MAIN" ]; then cp "$MAIN" "$PICK"; : > /tmp/books_open.commit; SRC="main's copy (no books branch yet)"
  elif [ -n "$ALLOW_EMPTY_BOOKS" ]; then echo "no saved books anywhere: starting empty because ALLOW_EMPTY_BOOKS is set"; exit 0
  else echo "BOOKS NOT OPENED: no books branch and no copy on main. A run never starts from an empty record."; exit 1; fi
else
  echo "BOOKS NOT OPENED: could not ask GitHub whether the books branch exists (exit $HAS). Nothing is run."; exit 1
fi
mkdir -p "$P"
$OSSL -d -in "$PICK" | tar -C "$P" -xzf - || { echo "BOOKS NOT OPENED: the file from $SRC would not decrypt or unpack"; exit 1; }
BETS=$(python3 -c "import json;print(len(json.load(open('$P/out/history.json'))['bets']))" 2>/dev/null || true)
case "$BETS" in ''|*[!0-9]*) echo "BOOKS NOT OPENED: the file from $SRC has no readable bet history"; exit 1;; esac
sha256sum "$PICK" | cut -d' ' -f1 > /tmp/books_open.sha; echo "$BETS" > /tmp/books_open.bets
echo "books unlocked from $SRC: $BETS bets on record"
