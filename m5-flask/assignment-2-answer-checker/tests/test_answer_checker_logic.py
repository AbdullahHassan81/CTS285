"""Answer Checker rules (US-01, US-02) tested with no Flask involved."""

import pytest

from dataman import answer_checker as ac
from dataman.store import InMemoryStore


def new_problem(a=9, op="+", b=4):
    store = InMemoryStore()
    sid = ac.start_problem(store, a, op, b)["session_id"]
    return store, sid


# --- US-01 AC-1: correct / incorrect is indicated ----------------------------
def test_correct_answer_on_first_try():
    store, sid = new_problem()                       # manual example: 9 + 4 = 13
    r = ac.submit_answer(store, sid, 13)
    assert r == {"outcome": "correct", "try_number": 1, "answer": 13, "remainder": None}


# --- US-02 AC-1: wrong + a try remains -> retry, answer NOT revealed ----------
def test_first_wrong_answer_allows_retry_without_revealing():
    store, sid = new_problem()
    r = ac.submit_answer(store, sid, 12)
    assert r == {"outcome": "retry", "try_number": 1}
    assert "answer" not in ac.problem_view(store, sid)


# --- US-02 AC-2: the new response to the same problem is checked -------------
def test_second_try_is_checked_and_can_be_correct():
    store, sid = new_problem()
    ac.submit_answer(store, sid, 12)
    r = ac.submit_answer(store, sid, 13)
    assert r["outcome"] == "correct" and r["try_number"] == 2


# --- US-02 AC-3: two wrong tries -> correct result shown ----------------------
def test_second_wrong_answer_reveals_correct_result():
    store, sid = new_problem()
    ac.submit_answer(store, sid, 12)
    r = ac.submit_answer(store, sid, 11)
    assert r == {"outcome": "reveal", "try_number": 2, "answer": 13, "remainder": None}


def test_no_answers_accepted_after_problem_ends():
    store, sid = new_problem()
    ac.submit_answer(store, sid, 12)
    ac.submit_answer(store, sid, 11)
    assert ac.submit_answer(store, sid, 13)["outcome"] == "problem_over"


# --- State / data ---------------------------------------------------------
def test_each_try_saved_as_attempt_with_try_number_and_result_saved():
    store, sid = new_problem()
    ac.submit_answer(store, sid, 12)
    ac.submit_answer(store, sid, 11)
    attempts = store.list_attempts(sid)
    assert [(a["try_number"], a["answer"], a["correct"]) for a in attempts] == [(1, 12, False), (2, 11, False)]
    assert store.get_result(sid)["status"] == "revealed"
    assert store.get_result(sid)["tries"] == 2


def test_unenterable_answer_is_rejected_and_not_counted():
    store, sid = new_problem()
    for bad in (-1, 1000):
        assert ac.submit_answer(store, sid, bad)["outcome"] == "answer_rejected"
    assert ac.problem_view(store, sid)["try_count"] == 0
    assert store.list_attempts(sid) == []


def test_abandon_keeps_attempts():
    store, sid = new_problem()
    ac.submit_answer(store, sid, 12)
    ac.abandon_problem(store, sid)
    assert store.get_result(sid)["status"] == "abandoned"
    assert len(store.list_attempts(sid)) == 1


# --- Problem rules from the manual ------------------------------------------
@pytest.mark.parametrize("a,op,b,reason", [
    (7, "-", 8, "negative_result"),       # manual NOTE example
    (100, "+", 1, "operand_out_of_range"),
    (5, "/", 0, "divide_by_zero"),
    (99, "*", 99, "answer_too_long"),
    (3, "^", 2, "unknown_operator"),
])
def test_problems_dataman_would_not_accept(a, op, b, reason):
    assert ac.start_problem(InMemoryStore(), a, op, b) == {"outcome": "problem_rejected", "reason": reason}


def test_division_answer_is_whole_number_with_remainder():
    store, sid = new_problem(17, "/", 5)
    r = ac.submit_answer(store, sid, 3)
    assert r["outcome"] == "correct" and r["remainder"] == 2


def test_view_of_other_game_session_is_none():
    from dataman import logic
    store = InMemoryStore()
    guesser_sid = logic.start_game(store, secret=37)["session_id"]
    assert ac.problem_view(store, guesser_sid) is None
    with pytest.raises(KeyError):
        ac.submit_answer(store, guesser_sid, 13)
