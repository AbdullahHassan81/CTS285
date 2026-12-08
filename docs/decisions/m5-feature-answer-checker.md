# M5 Feature Decision: Answer Checker with Retry (US-02, built on US-01)

**Application:** `m5-flask/assignment-2-answer-checker/` (the Assignment 1 Flask app, grown with this feature) · **Status:** implemented, tested, pushed
Sections 1–2 were committed before any feature code (commit `472911a`). Sections 3–8 record what happened.

**Analyst rule followed:** Question → Implementation/Evidence → Decision → Test Result → Evaluation → Revision → Next Question

## 1. Evidence that defined the feature (before coding)

| Item | Evidence |
|---|---|
| **Story** | **US-02: Retry after an incorrect response** (backlog priority 2, Readiness: Move Forward). *As a learner, I want another attempt after an incorrect answer so that I can try to solve the same problem without being shown the answer immediately.* It depends on **US-01: Immediate answer feedback** (priority 1), so the slice includes the answer check that US-02 retries. |
| **Requirements** | FR-01 (indicate correct/incorrect), FR-02 (another response after an incorrect answer, without revealing the answer after the first miss). `docs/requirements.md`, evidence E-01 |
| **Source** | DataMan manual, *Answer Checker (Operating Notes)* and *Please Try Me Out*: the learner enters the problem **and** the answer; a wrong answer shows EEE; a second wrong try shows EEE and then the problem with the correct result. Problems use one- or two-digit numbers; answers have 1–3 digits; no negative results; division answers are the whole-number part, with the remainder shown. |
| **Acceptance criteria tested** | From `docs/product-backlog.md`: **US-01 AC-1** Given a learner has entered an answer to a practice problem, when the answer is checked, then the system indicates whether it is correct or incorrect. **US-02 AC-1** Incorrect answer + an attempt remains → another attempt, answer **not** revealed. **US-02 AC-2** A new response to the same problem is checked. **US-02 AC-3** Two incorrect attempts → the correct result is displayed. |
| **Why this story connects to the ST-01 Flask work** | The M4 investigation's Behavior/State finding was the two-try rule: *record the try number before judging; "reveal" is gated on wrong **and** try 2.* The M4 New Complication moved try state out of the interface. The M5 ST-01 finding added a stale-form guard because a resent HTTP form counted a guess twice. For a two-try rule, that same failure would spend the learner's second try and reveal the answer. |
| **Existing logic reused** | The `GameStore` protocol and `InMemoryStore`; the pattern of logic returning outcome dicts; the `create_app(store=...)` factory; Post/Redirect/Get; the stale-form guard |
| **Route/interface change** | `GET /answer-checker`, `POST /answer-checker/problem`, `POST /answer-checker/answer`, and links between the two activities. ST-01 routes stay where they are |
| **State/data** | Play state per problem: a, operator, b, `try_count`, `status`. An Attempt per try with `try_number` (M4 data model). A Result when the problem ends. The correct answer is **computed**, not stored. |
| **Uncertainty to test** | **(a)** Can a second activity share the M5 store and cookie session **without changing `store.py`** and without disturbing a Number Guesser game in progress? **(b)** Does the M5 stale-form guard stop a resent wrong-answer form from spending try 2 and revealing the answer? |

## 2. Scope

**In:** enter a problem with +, −, ×, ÷ and one- or two-digit numbers; check the answer; EEE plus a retry on the first miss; EEE plus a reveal on the second miss; attempts and results saved at the store boundary.
**Out (deferred):** the score after 10 problems (FR-03, a separate story), the Memory Bank (FR-04), progress across sessions (US-03, which needs persistence and identity), and the timer.

## 3. What changed in each responsibility

| Layer | Change |
|---|---|
| **Flask** (`app.py`, `templates/answer_checker.html`) | Three new routes using the existing pattern: parse text → stale-form guard (`expected_try`) → call logic → Post/Redirect/Get. A new cookie key `checker_session_id` (see §5). A one-time `feedback` cue so EEE shows only on the page right after the miss. The template renders `problem_view()` and decides nothing. Navigation links on both pages |
| **Business logic** | New module `dataman/answer_checker.py` owns every Answer Checker rule (operand range, no negatives, division with remainder, 3-digit answer limit, the two-try rule, reveal, abandon). `dataman/logic.py` (ST-01) gained one 4-line ownership check in `game_view` (see §5). No M4 line changed |
| **State/data** | **`store.py` unchanged** (still byte-identical to M4), so uncertainty (a) is answered *yes* for the store. Answer Checker uses `create_session`, `save_attempt` and `save_result` as they are, and tags its play state `game: "answer_checker"`, because the store has no method that returns which game a session belongs to |

## 4. Feature result

All four acceptance criteria pass through Flask (`tests/test_flask_answer_checker.py`) and at the rule level without Flask (`tests/test_answer_checker_logic.py`). The live dev-server run (`m5-flask/assignment-2-answer-checker/evidence/answer-checker-live-run.txt`) shows the full path:

```
POST problem 9 + 4                   -> 9 + 4 =        Tries left: 2
POST answer 12 (try 1, wrong)        -> EEE Try again.  9 + 4 =   Tries left: 1     [US-02 AC-1]
RESEND the try-1 form                -> "out of date, nothing was counted"  Tries left: 1
POST answer 11 (try 2, wrong)        -> EEE  The correct result is: 9 + 4 = 13    [US-02 AC-2, AC-3]
POST answer 42 to 6 × 7              -> 6 × 7 = 42  − − − − − − ⬡ Right!          [US-01 AC-1]
POST problem 7 − 8                   -> "DataMan doesn't do negative numbers..."  (manual NOTE example)
```

Uncertainty (b) is answered *yes*: the guard from the ST-01 finding carried over and protected the second try (`test_resent_wrong_answer_form_does_not_spend_the_second_try`).

## 5. Change-impact result (the meaningful consequence)

After the first version (commit `ab52810`), **all 48 tests passed**, including the 26 ST-01 tests. Each of those tests used only one activity, though. `tests/test_change_impact.py` reruns ST-01 behavior that worked before, with Answer Checker used **in the same browser** in between. All three tests failed (commit `495e22b`, `m5-flask/assignment-2-answer-checker/evidence/change-impact-pre-fix.txt`):

```
KeyError: 'low'   (dataman/logic.py, game_view)
GET / (back to Number Guesser) -> 500
```

| Question | Answer |
|---|---|
| What happened | Starting an Answer Checker problem wrote its session ID into the same cookie key, `session_id`, that Number Guesser used. Going back to `/` loaded an Answer Checker problem as if it were a guesser game. The guesser game in progress was also lost from the browser |
| Classification | **State/data problem**, together with a **weak responsibility boundary**. It was not a rule defect: both logic modules passed their own tests. State: one cookie slot was holding two independent games. Boundary: `logic.game_view` assumed any session ID was a Number Guesser game, while `answer_checker.problem_view` already checked which game a session belonged to |
| Revision (commit `067a88b`) | **State:** Answer Checker uses its own key, `checker_session_id`; Number Guesser **keeps** `session_id`, so existing cookies, routes and tests did not change. **Boundary:** `game_view` returns `None` for a session that isn't a Number Guesser game. Both are needed: the ownership check alone stops the crash, but the guesser game would still be replaced and the learner would see the wrong "server restarted" message; the separate key keeps the game |
| After | All three change-impact tests pass as normal tests; ST-01 AC-1 holds with an Answer Checker problem between every guess; the live run shows guesser game 9…50 surviving the switch and finishing in 2 tries. **52 passed** |

A second, smaller result came from the live run. A resent Answer Checker form was refused correctly, but the learner was told "Here is your current **range**." That's a **coding defect**: the Number Guesser message was reused. It was fixed in its own commit with a test asserting the right wording.

## 6. Design decision made because of §5

The 1977 device runs one activity at a time: pressing ON returns to Answer Checker and the current game is gone. I **did not** copy that. In a browser, moving between pages or tabs is normal, and silently losing a guesser game would break the M4 early-close rule (history must survive a quit). **Decision:** each activity keeps its own current game. Starting a new Answer Checker problem abandons only the previous *problem*, and its attempts are kept.

## 7. Kept / revised / deferred / new questions

- **Kept:** `store.py` (unchanged), the ST-01 routes and cookie key, Post/Redirect/Get, the stale-form guard, the M4 two-try sequence.
- **Revised:** `logic.game_view` (ownership check); the per-activity cookie key; the Answer Checker stale-form message.
- **Deferred:** the score after 10 problems (FR-03), which needs a *set* of problems; persistence across sessions (US-03), which still depends on the in-memory store and identity decision recorded in the ST-01 finding. In-memory is the supported state boundary for this module, so no database was added.
- **Source questions (documented, not guessed):**
  - **Q-AC-1:** The manual doesn't say what DataMan does with ÷ 0. Implemented: the problem is refused.
  - **Q-AC-2:** Two-digit operands allow 99 × 99 = 9801, but answers are limited to three digits. Implemented: refuse problems whose answer needs four digits. The original device's behavior is unknown.
- **Next question:** The store can't tell you which game a session belongs to. Each logic module now checks a `game` tag inside the play state. When a persistent store replaces `InMemoryStore`, should "which game is this session" become a store method (`get_session_game`) so the check lives at the boundary instead of being copied into every activity? Two activities already needed it; a third (Memory Bank) would make three copies.
