# M5 Feature Decision: Answer Checker with Retry (US-02, built on US-01)

**Status:** planning (before code). Sections 1–2 were committed before any feature code was written.
**Application:** `m5-flask/` (the same Flask app as ST-01)

## 1. Evidence that defines the feature (before coding)

| Item | Evidence |
|---|---|
| **Story** | **US-02: Retry after an incorrect response** (backlog priority 2, Readiness: Move Forward). *As a learner, I want another attempt after an incorrect answer so that I can try to solve the same problem without being shown the answer immediately.* It depends on **US-01: Immediate answer feedback** (priority 1), so the slice includes the answer check that US-02 retries. |
| **Requirements** | FR-01 (indicate correct/incorrect), FR-02 (another response after an incorrect answer, without revealing the answer after the first miss). `docs/requirements.md`, evidence E-01 |
| **Source** | DataMan manual, *Answer Checker (Operating Notes)* and *Please Try Me Out*: the learner enters the problem **and** the answer; a wrong answer shows EEE; a second wrong try shows EEE and then the problem with the correct result. Problems use one- or two-digit numbers; answers have 1–3 digits; no negative results; division answers are the whole-number part, with the remainder shown. |
| **Acceptance criteria tested** | From `docs/product-backlog.md`: **US-01 AC-1** Given a learner has entered an answer to a practice problem, when the answer is checked, then the system indicates whether it is correct or incorrect. **US-02 AC-1** Incorrect answer + an attempt remains → another attempt, answer **not** revealed. **US-02 AC-2** A new response to the same problem is checked. **US-02 AC-3** Two incorrect attempts → the correct result is displayed. |
| **Why this story connects to the ST-01 Flask work** | The M4 investigation's Behavior/State finding was the two-try rule: *record the try number before judging; "reveal" is gated on wrong **and** try 2.* The M4 New Complication moved try state out of the interface. The M5 ST-01 finding added a stale-form guard because a resent HTTP form counted a guess twice. For a two-try rule, that same failure would spend the learner's second try and reveal the answer. |
| **Existing logic reused** | The `GameStore` protocol and `InMemoryStore` (`create_session`, `get_play_state`, `save_play_state`, `save_attempt`, `list_attempts`, `save_result`); the pattern of logic returning outcome dicts; the `create_app(store=...)` factory; Post/Redirect/Get; the stale-form guard |
| **Route/interface change** | New page `GET /answer-checker`; `POST /answer-checker/problem` (enter a problem); `POST /answer-checker/answer` (submit an answer). Navigation links between the two activities. ST-01 routes stay where they are |
| **State/data** | New play state per problem: the problem (a, operator, b), `try_count`, `status`. Each answer is saved as its own Attempt with `try_number` (M4 data model). A Result is saved when the problem ends. The correct answer is **computed** from the problem, not stored, so there is no separate secret to leak. |
| **Uncertainty to test** | **(a)** Can a second activity share the M5 store and cookie session **without changing `store.py`** and without disturbing a Number Guesser game in progress? **(b)** Does the M5 stale-form guard stop a resent wrong-answer form from spending try 2 and revealing the answer? |

## 2. Scope

**In:** enter a problem with +, −, ×, ÷ and one- or two-digit numbers; check the answer; EEE plus a retry on the first miss; EEE plus a reveal on the second miss; attempts and results saved at the store boundary.
**Out (deferred):** the score after 10 problems (FR-03, a separate story), the Memory Bank (FR-04), progress across sessions (US-03, which needs persistence and identity), and the timer.
