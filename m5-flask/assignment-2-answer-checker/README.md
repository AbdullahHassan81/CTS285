# Module 5, Assignment 2: Grow the Flask App with One Connected Story

**Story implemented:** **US-02, Retry after an incorrect response**, built on **US-01, Immediate answer feedback**: the DataMan **Answer Checker**
**Starting point:** the Assignment 1 app ([`../assignment-1-minimal-app/`](../assignment-1-minimal-app/README.md)), ST-01 Number Guesser
**Implementation decision note:** [`docs/decisions/m5-feature-answer-checker.md`](../../docs/decisions/m5-feature-answer-checker.md)

This folder is the **whole app after the extension**: Number Guesser (unchanged behavior) plus the Answer Checker. The Assignment 2 work is described first; the Number Guesser base that it had to keep working is described further down.

| Assignment 2 item | Where |
|---|---|
| Feature routes | `app.py`, under the "US-01 / US-02: Answer Checker" section |
| Feature business logic | `dataman/answer_checker.py` |
| State/data | `dataman/store.py` (unchanged from M4). Answer Checker uses its own cookie key, `checker_session_id` |
| Feature tests (acceptance criteria) | `tests/test_flask_answer_checker.py`, `tests/test_answer_checker_logic.py` |
| Change-impact tests (Number Guesser still works) | `tests/test_change_impact.py` |
| Evidence | `evidence/answer-checker-live-run.txt`, `evidence/change-impact-pre-fix.txt`, `evidence/pytest-run.txt` |

## Run it in Codespaces

1. Open the repo in a Codespace. `.devcontainer/devcontainer.json` installs the requirements and forwards port 5000. If your Codespace was created before that file existed, run step 2 yourself.
2. In the terminal:
   ```bash
   cd m5-flask/assignment-2-answer-checker
   pip install -r requirements.txt
   python app.py
   ```
3. When Codespaces shows "Your application running on port 5000 is available", click **Open in Browser**. Number Guesser is at `/` and Answer Checker is at `/answer-checker` (each page links to the other).
4. Run the tests:
   ```bash
   python -m pytest -v
   ```

`FLASK_SECRET_KEY` is optional. Without it, the app makes a random key at startup. That's fine here, because games are kept in memory and don't survive a restart anyway.

## The feature: Answer Checker (US-01 → US-02)

The learner enters a problem and an answer. A wrong answer shows **EEE** and gives one more try without showing the answer. A second wrong answer shows **EEE** and then the problem with the correct result. Source: manual, *Answer Checker (Operating Notes)* and *Please Try Me Out*.

### Vertical slice

| Step | Where |
|---|---|
| User action | `templates/answer_checker.html`: problem form (a, sign, b) and answer form (answer + hidden `expected_try`) |
| Flask route and coordination | `app.py`: `GET /answer-checker`, `POST /answer-checker/problem`, `POST /answer-checker/answer`. Parse text, stale-form guard, call logic, Post/Redirect/Get. Cookie key `checker_session_id` |
| Logic (product rule) | `dataman/answer_checker.py`: `problem_error`, `correct_result`, `start_problem`, `submit_answer` (try number recorded **before** judging; reveal only on wrong **and** try 2), `abandon_problem`, `problem_view` |
| State / data | The same `GameStore`. One session per problem (`game: "answer_checker"`, a, op, b, `try_count`, `status`); an Attempt per try (`try_number`, `answer`, `correct`); a Result when the problem ends. **`store.py` is still byte-identical to M4.** The correct answer is computed, never stored |
| Response | EEE + "Try again" / EEE + correct result / right-answer flash, rendered from `problem_view()` |

### Traceability

| Requirement / story | Acceptance criterion (`docs/product-backlog.md`) | Feature test (through Flask) | Rule test (no Flask) |
|---|---|---|---|
| FR-01 / US-01 | AC-1: correctness is indicated | `test_us01_ac1_correct_answer_is_indicated` | `test_correct_answer_on_first_try` |
| FR-02 / US-02 | AC-1: wrong + an attempt remains → another attempt, answer not revealed | `test_us02_ac1_first_wrong_answer_gives_retry_without_revealing` | `test_first_wrong_answer_allows_retry_without_revealing` |
| FR-02 / US-02 | AC-2: the new response is checked | `test_us02_ac2_second_response_is_checked` | `test_second_try_is_checked_and_can_be_correct` |
| FR-02 / US-02 | AC-3: two wrong → correct result displayed | `test_us02_ac3_second_wrong_answer_reveals_correct_result` | `test_second_wrong_answer_reveals_correct_result` |
| M4 two-try sequence + M5 stale-form finding | A resent wrong answer must not spend try 2 | `test_resent_wrong_answer_form_does_not_spend_the_second_try` | — |

Live dev-server run of every row: `evidence/answer-checker-live-run.txt`.

### Change impact on ST-01

`tests/test_change_impact.py` reruns ST-01 behavior that worked before (range narrows, the game continues, AC-1 holds) with Answer Checker used **in the same browser** in between. On the first version of the feature, all three failed: `KeyError: 'low'` and HTTP 500 on `GET /` (`evidence/change-impact-pre-fix.txt`). That was fixed in commit `067a88b`, and the details are in the decision note.

## Number Guesser base (carried over from Assignment 1)

These sections are carried over from Assignment 1 so this folder stands on its own. The only Number Guesser code changes in Assignment 2 were a 4-line ownership check in `logic.game_view` and a navigation link (see the decision note, §5).

### Where each responsibility lives

| Responsibility | File | Owns | Does not do |
|---|---|---|---|
| **Flask entry point and routes** | `app.py` | `create_app()` factory; `GET /` renders the current game; `POST /guess` turns text into a number, refuses a stale or resent form, calls logic, redirects (Post/Redirect/Get); `POST /new` abandons the unfinished game and starts a new one | Compare a guess to the secret, change the range, count guesses, see the secret before it is found |
| **Page** | `templates/index.html` | Shows whatever `logic.game_view()` returned | Make any decision |
| **Business logic** (reusable) | `dataman/logic.py` | Picks the secret (10–99), narrows the range (never widens it), keeps the invariant `low < secret < high`, counts guesses, decides solved/abandoned, hides the secret until solved | Import Flask, print, read input (checked by `test_logic_and_store_do_not_import_flask`) |
| **Data/state boundary** | `dataman/store.py` | `GameStore` protocol plus `InMemoryStore`: sessions, play state, attempts, results | Make any decision. It is byte-identical to M4 |

#### The data/state boundary at this stage

- **Server side:** one `InMemoryStore` per running app (`app.extensions["dataman_store"]`). It holds the secret, low, high, guess count, status, every attempt and the result.
- **Browser cookie (signed):** only `session_id`, plus a one-time message after a redirect. No secret, no range (checked by `test_secret_never_reaches_the_browser_before_it_is_found`).
- **Replaceable:** `create_app(store=...)` takes any object with the `GameStore` methods. The tests inject a fresh store each time. A JSON or SQLite store can plug in here later without changing `logic.py` or the routes.
- **Deliberate limit:** a restart loses all games. If the browser still holds an old `session_id`, the app says so and starts a new game instead of crashing.

### What changed from Module 4, and why

| File | Change | Evidence that forced it |
|---|---|---|
| `dataman/store.py` | None (byte-identical) | `cmp` in commit `0156ce3` |
| `tests/test_logic.py` | None (byte-identical); all 11 M4 tests still pass | `evidence/pytest-run.txt` |
| `dataman/logic.py` | **Added** `game_view()` (27 lines), then a 4-line ownership check in it when Answer Checker was added. No M4 line changed (diff vs M4: 0 removed, 31 added) | M4's API had no way to ask for the current state; the text loop kept it in local variables (see the finding). The ownership check came from the change-impact failure (see the feature decision note) |
| `app.py` | Rewritten: text loop → Flask routes | The interface change this module is about |

### Traceability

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

### Results

`python -m pytest -v` → **52 passed**: 26 ST-01 tests (11 M4 logic tests unchanged, 5 `game_view`, 10 Flask route), 15 Answer Checker logic tests, 7 Answer Checker Flask feature tests, and 4 change-impact tests. Full output: `evidence/pytest-run.txt`.

### Still stubbed or unresolved

- **Persistence:** in memory only, one process. Running with several worker processes (for example `gunicorn -w 2`) would split games across separate stores. This is the next design question (see the finding).
- **Learner identity:** a game belongs to a browser cookie, not to a learner. US-03 (preserve progress between sessions) still depends on the unresolved identity/session decision.
- **Rejected guesses** (like 200) are still not saved (M4 open question, unchanged).
- **The light show** is a line of text.

## Files

```
assignment-2-answer-checker/
  app.py                     Flask entry point + routes (interface layer)
  templates/index.html       Number Guesser page; renders logic.game_view()
  templates/answer_checker.html  Answer Checker page; renders answer_checker.problem_view()
  dataman/logic.py           ST-01 business rules (M4 + game_view)
  dataman/answer_checker.py  US-01/US-02 business rules
  dataman/store.py           GameStore protocol + InMemoryStore (unchanged from M4)
  tests/test_logic.py        M4 logic tests (unchanged)
  tests/test_game_view.py    tests for the one M5 logic addition
  tests/test_flask_ac.py     ST-01 AC-1 and state tests through the Flask routes
  tests/test_answer_checker_logic.py   US-01/US-02 rules, no Flask
  tests/test_flask_answer_checker.py   US-01/US-02 ACs through Flask (feature evidence)
  tests/test_change_impact.py          ST-01 rerun with Answer Checker in between (change-impact evidence)
  evidence/                  live runs, test output, pre-fix failures, st01 store check
  requirements.txt
  prompts.md                 AI use disclosure
```
