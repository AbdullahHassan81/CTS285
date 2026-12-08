"""FEATURE evidence: US-01 / US-02 acceptance criteria tested THROUGH Flask.

Path for every test: browser form -> Flask route -> answer_checker logic -> store -> page.
Source of the ACs: docs/product-backlog.md (US-01, US-02).
"""

import re

from app import create_app
from dataman.store import InMemoryStore


def make_client():
    store = InMemoryStore()
    app = create_app(store=store, config={"TESTING": True, "SECRET_KEY": "test-key"})
    return store, app.test_client()


def enter_problem(client, a, op, b):
    return client.post("/answer-checker/problem", data={"a": str(a), "op": op, "b": str(b)},
                       follow_redirects=True).get_data(as_text=True)


def answer(client, page, value):
    """Submit the answer form like a browser, including its hidden expected_try field."""
    form = {"answer": str(value)}
    form.update(dict(re.findall(r'name="(expected_try)" value="(\d+)"', page)))
    return client.post("/answer-checker/answer", data=form, follow_redirects=True).get_data(as_text=True)


def tries_left(page):
    return int(re.search(r'id="tries-left">(\d+)<', page).group(1))


# US-01 AC-1: correctness is indicated --------------------------------------
def test_us01_ac1_correct_answer_is_indicated():
    _, c = make_client()
    page = enter_problem(c, 9, "+", 4)                 # manual's example
    page = answer(c, page, 13)
    assert "Right!" in page
    assert "9 + 4 = 13" in page


# US-02 AC-1: wrong + an attempt remains -> another attempt, answer hidden ----
def test_us02_ac1_first_wrong_answer_gives_retry_without_revealing():
    _, c = make_client()
    page = enter_problem(c, 9, "+", 4)
    page = answer(c, page, 12)
    assert "EEE" in page and "Try again." in page
    assert tries_left(page) == 1
    assert "= 13" not in page and "13</" not in page    # correct answer not shown


# US-02 AC-2: the new response to the same problem is checked ----------------
def test_us02_ac2_second_response_is_checked():
    _, c = make_client()
    page = enter_problem(c, 9, "+", 4)
    page = answer(c, page, 12)
    page = answer(c, page, 13)
    assert "Right on your second try!" in page


# US-02 AC-3: two wrong -> correct result displayed --------------------------
def test_us02_ac3_second_wrong_answer_reveals_correct_result():
    store, c = make_client()
    page = enter_problem(c, 9, "+", 4)
    page = answer(c, page, 12)
    page = answer(c, page, 11)
    assert "EEE" in page and "The correct result is:" in page
    assert "9 + 4 = 13" in page
    sid = max(store._sessions)                           # test oracle
    assert [a["try_number"] for a in store.list_attempts(sid)] == [1, 2]


# Uncertainty (b): a resent wrong-answer form must not spend try 2 ------------
def test_resent_wrong_answer_form_does_not_spend_the_second_try():
    _, c = make_client()
    first_page = enter_problem(c, 9, "+", 4)
    page = answer(c, first_page, 12)                    # try 1, wrong
    page = answer(c, first_page, 12)                    # same form sent again
    assert "out of date" in page
    assert "tries you have left" in page and "range" not in page   # live-run defect, fixed
    assert "The correct result is:" not in page
    assert tries_left(page) == 1


# Manual rules reach the learner ------------------------------------------
def test_negative_subtraction_problem_is_refused_with_explanation():
    _, c = make_client()
    page = enter_problem(c, 7, "-", 8)                   # manual NOTE example
    assert "doesn&#39;t do negative numbers" in page
    assert 'name="answer"' not in page


def test_division_shows_whole_number_and_remainder():
    _, c = make_client()
    page = enter_problem(c, 17, "/", 5)
    assert "Enter the whole-number part" in page
    page = answer(c, page, 3)
    assert "17 ÷ 5 = 3 r 2" in page
