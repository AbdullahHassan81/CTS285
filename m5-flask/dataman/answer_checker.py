"""Business logic for US-01/US-02: Answer Checker with one retry.

Source: DataMan manual, "Answer Checker (Operating Notes)" and "Please Try Me Out".
Design source: m4-design-investigation-record.md, Behavior/State:
    record the try number BEFORE judging; reveal only on "wrong AND try 2".

Like dataman/logic.py, nothing here prints, reads input, or imports Flask.
Every function returns plain dicts. State goes through the same GameStore
boundary as ST-01 (dataman/store.py, unchanged).
"""

from typing import Optional

from dataman.store import GameStore

GAME_NAME = "answer_checker"
MAX_TRIES = 2                 # manual: "If after two tries the answer entered is still wrong..."
MAX_OPERAND = 99              # manual: "only accept problems with one or two digit numbers"
MAX_ANSWER = 999              # manual: "Answers can be one, two, or three digits"
OPERATORS = ("+", "-", "*", "/")

STATUS_AWAITING = "awaiting_answer"
STATUS_CORRECT = "correct"
STATUS_REVEALED = "revealed"
STATUS_ABANDONED = "abandoned"


# ---------------------------------------------------------------------------
# Pure rules
# ---------------------------------------------------------------------------
def problem_error(a: int, op: str, b: int) -> Optional[str]:
    """Return why DataMan would not accept this problem, or None if it is fine."""
    if op not in OPERATORS:
        return "unknown_operator"
    for n in (a, b):
        if not isinstance(n, int) or isinstance(n, bool) or not 0 <= n <= MAX_OPERAND:
            return "operand_out_of_range"
    if op == "-" and a < b:
        return "negative_result"          # manual NOTE: no negative answers
    if op == "/" and b == 0:
        return "divide_by_zero"           # manual is silent; see decision note Q-AC-1
    if correct_result(a, op, b)["answer"] > MAX_ANSWER:
        return "answer_too_long"          # e.g. 99 x 99 = 9801; see decision note Q-AC-2
    return None


def correct_result(a: int, op: str, b: int) -> dict:
    """The correct answer. For division: whole-number part plus the remainder."""
    if op == "+":
        return {"answer": a + b, "remainder": None}
    if op == "-":
        return {"answer": a - b, "remainder": None}
    if op == "*":
        return {"answer": a * b, "remainder": None}
    return {"answer": a // b, "remainder": a % b}


def is_valid_answer(answer: int) -> bool:
    """An answer the learner could actually enter: 0..999, whole number."""
    return isinstance(answer, int) and not isinstance(answer, bool) and 0 <= answer <= MAX_ANSWER


# ---------------------------------------------------------------------------
# Use-case operations (store boundary in, plain data out)
# ---------------------------------------------------------------------------
def start_problem(store: GameStore, a: int, op: str, b: int) -> dict:
    """Begin checking one learner-entered problem. One problem = one session."""
    error = problem_error(a, op, b)
    if error:
        return {"outcome": "problem_rejected", "reason": error}
    play_state = {"game": GAME_NAME, "a": a, "op": op, "b": b,
                  "try_count": 0, "status": STATUS_AWAITING}
    session_id = store.create_session(GAME_NAME, play_state)
    return {"outcome": "problem_accepted", "session_id": session_id}


def submit_answer(store: GameStore, session_id: int, answer: int) -> dict:
    """Check one answer. Outcomes:
        "answer_rejected" - cannot be entered (not 0..999); not counted as a try
        "correct"         - right on this try
        "retry"           - wrong, a try remains: EEE, answer NOT revealed (US-02 AC-1)
        "reveal"          - wrong on the last try: EEE + correct result (US-02 AC-3)
        "problem_over"    - this problem already ended; nothing changes
    """
    state = _load(store, session_id)
    if state["status"] != STATUS_AWAITING:
        return {"outcome": "problem_over", "status": state["status"]}
    if not is_valid_answer(answer):
        return {"outcome": "answer_rejected", "reason": "answer_out_of_range"}

    # M4 sequence repair: record the try number BEFORE judging.
    state["try_count"] += 1
    try_number = state["try_count"]
    result = correct_result(state["a"], state["op"], state["b"])
    correct = answer == result["answer"]

    store.save_attempt(session_id, {"try_number": try_number, "answer": answer,
                                    "correct": correct})
    if correct:
        outcome, state["status"] = "correct", STATUS_CORRECT
    elif try_number >= MAX_TRIES:
        outcome, state["status"] = "reveal", STATUS_REVEALED
    else:
        outcome = "retry"
    store.save_play_state(session_id, state)

    if state["status"] != STATUS_AWAITING:
        store.save_result(session_id, {"game": GAME_NAME, "status": state["status"],
                                       "tries": try_number, "problem": _problem(state)})

    response = {"outcome": outcome, "try_number": try_number}
    if outcome in ("correct", "reveal"):
        response.update(result)
    return response


def abandon_problem(store: GameStore, session_id: int) -> dict:
    """Learner moves on before finishing. Saved attempts are kept (M4 early-close rule)."""
    state = _load(store, session_id)
    if state["status"] == STATUS_AWAITING:
        state["status"] = STATUS_ABANDONED
        store.save_play_state(session_id, state)
        store.save_result(session_id, {"game": GAME_NAME, "status": STATUS_ABANDONED,
                                       "tries": state["try_count"], "problem": _problem(state)})
    return {"status": state["status"]}


def problem_view(store: GameStore, session_id: int) -> Optional[dict]:
    """Read-only view for any interface. The correct result is included only once
    the problem has ended (correct or revealed). None if the session is unknown
    or does not belong to Answer Checker."""
    state = store.get_play_state(session_id)
    if state is None or state.get("game") != GAME_NAME:
        return None
    view = {"session_id": session_id, "a": state["a"], "op": state["op"], "b": state["b"],
            "try_count": state["try_count"], "tries_left": MAX_TRIES - state["try_count"],
            "status": state["status"]}
    if state["status"] in (STATUS_CORRECT, STATUS_REVEALED):
        view.update(correct_result(state["a"], state["op"], state["b"]))
    return view


# ---------------------------------------------------------------------------
def _load(store: GameStore, session_id: int) -> dict:
    state = store.get_play_state(session_id)
    if state is None or state.get("game") != GAME_NAME:
        raise KeyError(f"no answer checker problem {session_id}")
    return state


def _problem(state: dict) -> dict:
    return {"a": state["a"], "op": state["op"], "b": state["b"]}
