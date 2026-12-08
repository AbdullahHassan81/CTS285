"""CHANGE-IMPACT evidence: did adding Answer Checker weaken ST-01?

The ST-01 tests in test_flask_ac.py still pass, but each of them uses only one
activity. A real learner can use BOTH in the same browser (same cookie,
same store). These tests rerun ST-01 behavior that worked before the
extension, with Answer Checker activity in between.
"""

import re

import pytest

from app import create_app
from dataman import logic
from dataman.store import InMemoryStore

RANGE_RE = re.compile(r'id="low">(\d+)</span>.*?id="high">(\d+)</span>', re.S)


def make_client():
    store = InMemoryStore()
    app = create_app(store=store, config={"TESTING": True, "SECRET_KEY": "test-key"})
    return store, app.test_client()


def guess(client, page, value):
    form = {"guess": str(value)}
    form.update(dict(re.findall(r'name="(expected_guess)" value="(\d+)"', page)))
    return client.post("/guess", data=form, follow_redirects=True).get_data(as_text=True)


def check(client, page, value):
    form = {"answer": str(value)}
    form.update(dict(re.findall(r'name="(expected_try)" value="(\d+)"', page)))
    return client.post("/answer-checker/answer", data=form, follow_redirects=True).get_data(as_text=True)


@pytest.fixture
def secret_37(monkeypatch):
    monkeypatch.setattr(logic, "pick_secret", lambda rng: 37)


def test_number_guesser_game_survives_a_visit_to_answer_checker(secret_37):
    """Previously working ST-01 behavior: the range narrows and the game continues."""
    store, c = make_client()
    page = c.get("/").get_data(as_text=True)
    page = guess(c, page, 50)
    assert RANGE_RE.search(page).groups() == ("9", "50")

    # Learner switches to Answer Checker and works one problem.
    ac_page = c.post("/answer-checker/problem", data={"a": "9", "op": "+", "b": "4"},
                     follow_redirects=True).get_data(as_text=True)
    check(c, ac_page, 13)

    # Back to Number Guesser: same game, same range, guess count still 1.
    back = c.get("/")
    assert back.status_code == 200
    page = back.get_data(as_text=True)
    assert RANGE_RE.search(page).groups() == ("9", "50")
    assert 'id="count">1<' in page
    page = guess(c, page, 25)
    assert RANGE_RE.search(page).groups() == ("25", "50")


def test_answer_checker_problem_survives_a_visit_to_number_guesser():
    store, c = make_client()
    ac_page = c.post("/answer-checker/problem", data={"a": "9", "op": "+", "b": "4"},
                     follow_redirects=True).get_data(as_text=True)
    check(c, ac_page, 12)                              # try 1 wrong

    c.get("/")                                         # visit Number Guesser

    page = c.get("/answer-checker").get_data(as_text=True)
    assert "9 + 4 =" in page and 'id="tries-left">1<' in page


def test_ac1_still_holds_when_answer_checker_problems_are_interleaved(secret_37):
    """ST-01 AC-1 rerun with an Answer Checker problem between every guess."""
    store, c = make_client()
    page = c.get("/").get_data(as_text=True)
    for g in (50, 20, 45, 30, 40, 35, 38, 36):
        c.post("/answer-checker/problem", data={"a": "6", "op": "*", "b": "7"})
        page = c.get("/").get_data(as_text=True)
        page = guess(c, page, g)
        low, high = map(int, RANGE_RE.search(page).groups())
        assert low < 37 < high
    page = guess(c, page, 37)
    assert "The secret was <strong>37</strong>" in page
    assert 'id="tries">9<' in page


def test_game_view_refuses_another_activitys_session():
    """The boundary half of the fix: logic will not read a non-guesser session."""
    from dataman import answer_checker
    store = InMemoryStore()
    sid = answer_checker.start_problem(store, 9, "+", 4)["session_id"]
    assert logic.game_view(store, sid) is None
