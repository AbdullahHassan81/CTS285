# M5 Implementation Finding: ST-01 in Flask

**Product slice:** ST-01, Guess the Secret Number Using Range Hints
**Acceptance criterion tested (AC-1):** *Given* the system has picked a secret number between 9 and 100, *when* the learner enters a guess, *then* the system displays two numbers and the secret number is between them. (Source: `docs/m4-investigation-brief.md`, "Trace to Product Work")
**Implementation:** `m5-flask/assignment-1-minimal-app/` · **Carried forward from:** `m4-prototype/m4-prototype/`

## Finding in one sentence

Flask **confirmed** that the M4 rules and store boundary are reusable: they ran unchanged and AC-1 holds through HTTP. It also **exposed** a design assumption that no longer holds: M4's "current game and current range" lived in the text loop's local variables. Every Flask request starts without them, so the logic layer needed a read operation (`logic.game_view()`), and the routes had to treat a repeated request as a different thing from a new guess.

## 1. What Flask confirmed

| M4 decision | Evidence in Flask |
|---|---|
| Rules belong in `logic.py`, not the interface | `logic.py`'s existing functions are unchanged (diff vs M4: 0 lines removed). The routes call `start_game`, `submit_guess`, `abandon_game` and the new `game_view`, and never compare a guess to the secret. `test_logic_and_store_do_not_import_flask` checks the real import statements |
| The store is a replaceable boundary | `store.py` is byte-identical to M4 (`cmp`, commit `0156ce3`). `create_app(store=...)` takes the store from outside, and every route test injects a fresh `InMemoryStore` |
| The range rule satisfies AC-1 | `test_ac1_secret_between_displayed_numbers_for_every_secret`: 1,200 games played **through the routes**, covering every secret 10–99, with sensible and careless guesses. Every rendered page has `low < secret < high` |
| The complete path behaves like M4 | `test_ac1_complete_user_path_secret_37` and the live dev-server run (`m5-flask/assignment-1-minimal-app/evidence/ac1-live-run.txt`) both show the M4 README path: 9…100 → 9…50 → 25…50 → "200 can't be the secret" → "Please type a whole number" → 30…50 → found, **4 tries** (200 and abc not counted) |
| The secret stays hidden (M4 revision 4) | `test_secret_never_reaches_the_browser_before_it_is_found` checks both the HTML and the signed cookie |
| Quitting keeps attempts (M4 early-close rule) | `test_new_game_mid_game_keeps_the_abandoned_attempts`: "New secret number" mid-game marks the old game `abandoned` and keeps guesses `[60, 20]` |
| All 11 M4 logic tests | Pass with no edits (`m5-flask/assignment-1-minimal-app/evidence/pytest-run.txt`) |

## 2. What Flask exposed

I first ported the M4 loop as directly as I could (commit `aca9d78`). The route kept the displayed range in the cookie the way the loop kept it in local variables, and rendered the page straight from the POST. I then wrote tests for two things that can't happen in a text loop and committed them as strict `xfail` (commit `fc65dc7`). Both failed (`m5-flask/assignment-1-minimal-app/evidence/pre-fix-failures.txt`):

| Test | Observed | Expected | Classification |
|---|---|---|---|
| `test_resubmitted_form_does_not_count_a_second_guess` | `assert 2 == 1`: one learner guess, sent twice (refresh / back button / double click), was counted as two tries | 1 try | **A design assumption that no longer holds.** In M4, one `input()` call meant exactly one guess. Over HTTP, the same request can arrive more than once. `logic.submit_guess` did exactly what it was designed to do. The mistake was the assumption that every request is a new learner action |
| `test_cookie_from_before_a_restart_starts_a_fresh_game` | `KeyError: 'no session 1'` from `logic.submit_guess` → HTTP 500 | A working page and a new game | **A state/data problem**, with a coding defect in the route. The in-memory store is lost on restart, but the browser keeps its cookie, so the two sides of the state boundary can disagree. Logic correctly refused an unknown session; the route didn't handle that case |

How I separated an implementation failure from a design/state problem: in both cases, the logic layer's own tests still passed and the logic returned what M4 specified. The failure only appeared once HTTP was involved, so the cause is in the interface's assumptions about state, not in the rule. I also hit one failure that was neither. My first boundary test flagged the word "Flask" in a `logic.py` *docstring* as if it were an import. That was a defect in my test, not in the code, so I rewrote the test to check real import statements with `ast`.

One more piece of evidence decided which M4 prototype to carry forward. The repo has two. `st01-prototype/store.py` keeps **one** global game. Simulating two browsers in one process (`m5-flask/assignment-1-minimal-app/evidence/st01-global-store-check.txt`): browser B's new game replaced browser A's, and A's correct guess of 27 was scored against B's secret of 17 (`found: False`). `m4-prototype/m4-prototype/` keys every game by `session_id`, and `test_two_browsers_play_two_separate_games` passes with it. That's the version I carried forward.

## 3. What I revised (commit `d6f7c9b`)

- **Logic: added `game_view(store, session_id)`.** The text loop never needed to ask "what is the current range?", because it already had it. A Flask page load does need to ask. If the route read the store directly, it would get the secret, so the read stays in logic. `game_view` hides the secret until the game is solved and returns `None` for an unknown session. This is an **addition only**: 27 lines added, 0 changed. Five new tests (`tests/test_game_view.py`) cover it, including one that checks it doesn't change state.
- **Routes: Post/Redirect/Get.** Every page is rendered from `logic.game_view()`. The cookie now holds only `session_id` and a one-time message, not the range. `test_guess_uses_post_redirect_get` checks the `302`.
- **Routes: stale-form guard.** The form carries `expected_guess` (the guess count when the page was drawn). If it doesn't match the current count, the route refuses the request *before* calling logic and tells the learner. Where this lives: it's about the reliability of HTTP, not about Number Guesser's rules, so it belongs in the route. The rule that decides what counts as a try stays in `logic.submit_guess`. The live run shows a resent `guess=30` refused with the count staying at 3.
- **Routes: an unknown session starts a new game** with a message explaining that the earlier game was lost, instead of a 500.

After the revision, both former `xfail` tests pass as ordinary tests. **26 passed** in total.

## 4. Remaining uncertainty

- **One process, one store.** `InMemoryStore` lives inside one Python process. The dev server is fine, but a production server with several workers (`gunicorn -w 2`) would give each worker its own store. A learner's second guess could then land in a worker that has never seen their game. I haven't run this; it follows from where the store lives.
- **Rejected guesses** (like 200) are still not recorded (M4 open question, unchanged by Flask).
- **Learner identity:** a game belongs to a browser cookie, not to a learner.

## 5. Next question / next action

**Next question:** When the store becomes persistent so a game survives a restart and works across worker processes, what should own the game: the browser cookie, or a learner identity? The backlog already says US-03 (preserve progress between sessions) depends on the unresolved identity/session approach. M5 shows that the cookie-only answer breaks as soon as the server restarts.

**Next action:** Implement a `SqliteStore` with the same `GameStore` methods, and inject it through `create_app(store=...)`. Run the existing 26 tests against it unchanged, then rerun the restart test, which should then *keep* the game instead of starting a new one. If any test outside `store.py` has to change, that shows where the boundary is still leaking.
