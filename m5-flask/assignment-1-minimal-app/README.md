# Module 5, Assignment 1: Build Your Minimal Flask Application (ST-01)

> This folder is the app **exactly as it was submitted for Assignment 1** (commit `788c22c`). The grown app with the Answer Checker feature is in [`../assignment-2-answer-checker/`](../assignment-2-answer-checker/README.md).

**Product slice:** ST-01, Guess the Secret Number Using Range Hints (DataMan Number Guesser)
**Carried forward from:** `m4-prototype/m4-prototype/` (Module 4 three-layer text prototype)
**Implementation finding:** [`docs/decisions/m5-implementation-finding.md`](../../docs/decisions/m5-implementation-finding.md)

This is not the full DataMan app. It moves the one slice tested in Module 4 into Flask and checks that the behavior, the layer boundaries and the acceptance criterion still hold.

## Run it in Codespaces

1. Open the repo in a Codespace. `.devcontainer/devcontainer.json` installs the requirements and forwards port 5000. If your Codespace was created before that file existed, run step 2 yourself.
2. In the terminal:
   ```bash
   cd m5-flask/assignment-1-minimal-app
   pip install -r requirements.txt
   python app.py
   ```
3. When Codespaces shows "Your application running on port 5000 is available", click **Open in Browser**.
4. Run the tests:
   ```bash
   python -m pytest -v
   ```

`FLASK_SECRET_KEY` is optional. Without it, the app makes a random key at startup. That's fine here, because games are kept in memory and don't survive a restart anyway.

## Where each responsibility lives

| Responsibility | File | Owns | Does not do |
|---|---|---|---|
| **Flask entry point and routes** | `app.py` | `create_app()` factory; `GET /` renders the current game; `POST /guess` turns text into a number, refuses a stale or resent form, calls logic, redirects (Post/Redirect/Get); `POST /new` abandons the unfinished game and starts a new one | Compare a guess to the secret, change the range, count guesses, see the secret before it is found |
| **Page** | `templates/index.html` | Shows whatever `logic.game_view()` returned | Make any decision |
| **Business logic** (reusable) | `dataman/logic.py` | Picks the secret (10–99), narrows the range (never widens it), keeps the invariant `low < secret < high`, counts guesses, decides solved/abandoned, hides the secret until solved | Import Flask, print, read input (checked by `test_logic_and_store_do_not_import_flask`) |
| **Data/state boundary** | `dataman/store.py` | `GameStore` protocol plus `InMemoryStore`: sessions, play state, attempts, results | Make any decision. It is byte-identical to M4 |

### The data/state boundary at this stage

- **Server side:** one `InMemoryStore` per running app (`app.extensions["dataman_store"]`). It holds the secret, low, high, guess count, status, every attempt and the result.
- **Browser cookie (signed):** only `session_id`, plus a one-time message after a redirect. No secret, no range (checked by `test_secret_never_reaches_the_browser_before_it_is_found`).
- **Replaceable:** `create_app(store=...)` takes any object with the `GameStore` methods. The tests inject a fresh store each time. A JSON or SQLite store can plug in here later without changing `logic.py` or the routes.
- **Deliberate limit:** a restart loses all games. If the browser still holds an old `session_id`, the app says so and starts a new game instead of crashing.

## What changed from Module 4, and why

| File | Change | Evidence that forced it |
|---|---|---|
| `dataman/store.py` | None (byte-identical) | `cmp` in commit `0156ce3` |
| `tests/test_logic.py` | None (byte-identical); all 11 M4 tests still pass | `evidence/pytest-run.txt` |
| `dataman/logic.py` | **Added** `game_view()`. No existing line changed (diff: 0 removed, 27 added) | M4's API had no way to ask for the current state. The text loop kept it in local variables. See the finding |
| `app.py` | Rewritten: text loop → Flask routes | The interface change this module is about |

## Traceability

| Link | Where |
|---|---|
| Story/slice | ST-01, Guess the Secret Number Using Range Hints (`docs/m4-investigation-brief.md`, `m4-design-investigation-record.md`) |
| Acceptance criterion **AC-1** | *Given* the system has picked a secret number between 9 and 100, *when* the learner enters a guess, *then* the system displays two numbers and the secret number is between them. (`docs/m4-investigation-brief.md` → "Trace to Product Work") |
| M4 range rule (carried forward unchanged) | "Between" is strict (secret 10–99, first display 9…100); the range narrows to the guess; bounds only move inward: `logic.update_range()` |
| AC-1 rule test (M4, unchanged) | `tests/test_logic.py::AcceptanceCriterionTest::test_secret_always_between_shown_numbers` |
| **AC-1 through Flask, one complete path** | `tests/test_flask_ac.py::test_ac1_complete_user_path_secret_37`: same path as the M4 README (50, 25, 200, abc, 30, 37 → 9…100, 9…50, 25…50, rejected, rejected, 30…50, found in 4) |
| **AC-1 through Flask, every secret** | `tests/test_flask_ac.py::test_ac1_secret_between_displayed_numbers_for_every_secret`: 1,200 HTTP games covering every secret 10–99, checked on every rendered page |
| **AC-1 on the live dev server** | `evidence/ac1-live-run.txt` |
| M4 "early close" rule, now through the browser | `test_new_game_mid_game_keeps_the_abandoned_attempts` |
| M4 Next Question ("a session that was never finished") | Unfinished games are `abandoned` with their attempts kept; a game lost to a restart is reported to the learner |

## Results

`python -m pytest -v` → **26 passed** (11 M4 logic tests unchanged, 5 `game_view` tests, 10 Flask route tests). Full output: `evidence/pytest-run.txt`.

## Still stubbed or unresolved

- **Persistence:** in memory only, one process. Running with several worker processes (for example `gunicorn -w 2`) would split games across separate stores. This is the next design question (see the finding).
- **Learner identity:** a game belongs to a browser cookie, not to a learner. US-03 (preserve progress between sessions) still depends on the unresolved identity/session decision.
- **Rejected guesses** (like 200) are still not saved (M4 open question, unchanged).
- **The light show** is a line of text.

## Files

```
assignment-1-minimal-app/
  app.py                     Flask entry point + routes (interface layer)
  templates/index.html       page; renders logic.game_view()
  dataman/logic.py           business rules (M4 + game_view)
  dataman/store.py           GameStore protocol + InMemoryStore (unchanged from M4)
  tests/test_logic.py        M4 logic tests (unchanged)
  tests/test_game_view.py    tests for the one M5 logic addition
  tests/test_flask_ac.py     AC-1 and state tests through the Flask routes
  evidence/                  live run, test output, pre-fix failures, st01 store check
  requirements.txt
  prompts.md                 AI use disclosure
```
