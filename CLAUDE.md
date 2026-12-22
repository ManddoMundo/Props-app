# Fair Line (Props-app)

Prop and game research app. GitHub Actions runs the day; the app is served from `docs/`.
How each part works: `pipeline/RUNBOOK.md`. Read only the section for the part you are changing.
Why something changed: `pipeline/CHANGELOG.md`. Search it, do not read it whole.

## Never
- Change, drop or rewrite a past bet, the paper records, the bankroll or the unit size.
- Place a real bet, or hand pick, add or override a pick. Zero picks is a valid day.
- Write a key, token or the relay passphrase into any file, log or commit. Command line only.
- Put readable odds data inside the repository folder. Only `.enc` files go in.
- Tune a model or a rule on the data it is scored on.
- Remove the helpline line from the page footer.

## Changing a model or a pick rule
- Write the test and its keep or reject rule before building the change. If it fails, leave things as they are and say so.
- Projection model: must hold or improve the walk-forward backtest on seasons it was not fitted on.
- Pick policy: needs at least 200 graded sides behind it.
- One or two model or policy changes a week at most.
- NBA, NFL and college are separate models with their own settings. Do not carry a weight from one to another.
- Python and `engine.js` stay in step on how a mean is computed. `node check.js` worst rel diff must be under 1e-2.
- Shadow and paper lanes are tracking only. When one meets its promotion test, tell Armanddo and stop.

## Checking your work
- Run the tests for what you changed, once. Run the wider set once before a release.
- Do not re-run passing tests, or benchmark a change that touches no model, price or pick, unless asked.
- Backtests and replays required above are not optional. For those, and for anything touching the books or grading, check as much as you need to.
- For a page change, look at it before handing it over: folded and unfolded iPhone Duo, a regular iPhone, Fold 7 and desktop. Armanddo should not be the one to find a display mistake.

| Changed | Run (from `pipeline/`) |
|---|---|
| `daily.py`, `common.py` | `python3 test_fairline.py` |
| `nba.py`, `nfl.py`, `engine.js` | `node check.js` (needs a built `out/`, see the runbook) |
| `gline.py`, `sharps.py` | `python3 test_gline.py` |
| `cbb.py` | `python3 test_cbb.py` |
| `nfl_v2.py` | `python3 test_nfl_v2.py` |
| `bb_pull.py` | `python3 test_bb.py` |
| `espn_box.py`, `espn_scores.py` | `python3 test_espn_box.py`, `python3 test_espn_scores.py` |
| `relay_pull.py` | `python3 test_relay.py` |
| `site_job.sh`, books scripts | `python3 test_guards.py` |
| Any rule on what may be bet | `python3 pause_check.py` must print PASS |

## Page work
- Fit the existing look. An audit is corrections, not a redesign, unless asked.
- A large visual change is shown as a preview first.
- Motion stays on transform and opacity and does nothing under Reduce Motion. The effects layer has its own rules in the runbook.
- New on-screen text needs a Spanish entry in `i18n.js`. Betting terms stay in English.
- No periods in headings or titles.

## Working with Armanddo
- Do what was asked. List other work worth doing at the end and leave it alone.
- Look closely at every screenshot and file he sends. If one does not fit its purpose, say so and ask before working around it.
- Review Gemini's packages and audits on their merits. Do independent thinking: confirm each finding in the code before acting on it, and do not drop a sound change only because another model objects.
- Plain, concise language. No em dashes.
- Before long work, say in a sentence or two what you plan to do. Update him when you start a major part, change the plan or launch something slow.
- Bump `pipeline/VERSION` and add a CHANGELOG entry for every release.
- Push only when he has said to in this conversation.
