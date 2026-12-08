"""ST-01 acceptance tests run THROUGH Flask (test client -> routes -> logic -> store).

AC-1 (docs/m4-investigation-brief.md, "Trace to Product Work"):
    Given the system has picked a secret number between 9 and 100,
    when the learner enters a guess,
    then the system displays two numbers and the secret number is between them.

The M4 tests in test_logic.py prove the RULE. These tests prove the rule still
reaches the learner once HTTP, cookies and HTML sit in between.

Run from m5-flask/assignment-2-answer-checker/:   python -m pytest -v
"""

import random
import re

import pytest

from app import create_app
from dataman import logic
from dataman.store import InMemoryStore

RANGE_RE = re.compile(r'id="low">(\d+)</span>.*?id="high">(\d+)</span>', re.S)


def make_client(store=None, secret_key="test-key"):
    store = store if store is not None else InMemoryStore()
    app = create_app(store=store, config={"TESTING": True, "SECRET_KEY": secret_key})
    return app, store, app.test_client()


def shown_range(html):
    m = RANGE_RE.search(html)
    assert m, "page did not display two numbers"
    return int(m.group(1)), int(m.group(2))


def submit(client, page, guess):
    """Submit the guess form the way a browser would: include its hidden field."""
    form = {"guess": guess}
    form.update(dict(re.findall(r'name="(expected_guess)" value="(\d+)"', page)))
    return client.post("/guess", data=form, follow_redirects=True).get_data(as_text=True)


def session_id_of(client):
    with client.session_transaction() as s:
        return s["session_id"]


def secret_of(client, store):
    # Test oracle only: the test may look inside the store; the browser may not.
    return store.get_play_state(session_id_of(client))["secret"]


@pytest.fixture
def secret_37(monkeypatch):
    monkeypatch.setattr(logic, "pick_secret", lambda rng: 37)


# ---------------------------------------------------------------------------
# AC-1
# ---------------------------------------------------------------------------
def test_ac1_complete_user_path_secret_37(secret_37):
    """The same path recorded in the M4 README, now through the browser routes."""
    _, _, client = make_client()

    page = client.get("/").get_data(as_text=True)
    assert shown_range(page) == (9, 100)

    page = submit(client, page, "50")
    assert shown_range(page) == (9, 50)

    page = submit(client, page, "25")
    assert shown_range(page) == (25, 50)

    page = submit(client, page, "200")
    assert "200 can&#39;t be the secret" in page
    assert shown_range(page) == (25, 50)

    page = submit(client, page, "abc")
    assert "Please type a whole number." in page
    assert shown_range(page) == (25, 50)

    page = submit(client, page, "30")
    assert shown_range(page) == (30, 50)

    page = submit(client, page, "37")
    assert "The secret was <strong>37</strong>" in page
    assert 'id="tries">4<' in page          # 200 and abc were not counted


def test_ac1_secret_between_displayed_numbers_for_every_secret():
    """Play many full games through HTTP with sensible and careless guesses.
    After every displayed range, check low < secret < high. Covers all secrets 10..99."""
    rng = random.Random(285)
    seen = set()
    for _ in range(1200):
        _, store, client = make_client()
        page = client.get("/").get_data(as_text=True)
        low, high = shown_range(page)
        secret = secret_of(client, store)
        seen.add(secret)
        assert low < secret < high
        for _ in range(200):
            guess = rng.randint(0, 110) if rng.random() < 0.2 else rng.randint(low + 1, high - 1)
            page = submit(client, page, str(guess))
            if "The secret was" in page:
                break
            low, high = shown_range(page)
            assert low < secret < high, f"secret {secret} shown as {low}..{high}"
        else:
            pytest.fail(f"game with secret {secret} never finished")
    assert seen == set(range(10, 100))


# ---------------------------------------------------------------------------
# State / data boundary
# ---------------------------------------------------------------------------
def test_secret_never_reaches_the_browser_before_it_is_found(secret_37):
    app, _, client = make_client()
    page = client.get("/").get_data(as_text=True)
    page += client.post("/guess", data={"guess": "60"}, follow_redirects=True).get_data(as_text=True)
    assert ">37<" not in page
    with client.session_transaction() as s:       # what the signed cookie holds
        assert "37" not in str(dict(s))
        assert "secret" not in str(dict(s))


def test_two_browsers_play_two_separate_games():
    app, store, a = make_client()
    b = app.test_client()                          # same app, same store, new browser
    a.get("/")
    b.get("/")
    assert session_id_of(a) != session_id_of(b)
    a.post("/guess", data={"guess": "50"})
    assert store.get_play_state(session_id_of(b))["guess_count"] == 0


def test_logic_and_store_do_not_import_flask():
    """Check real import statements (not comments/docstrings) in the reusable layers."""
    import ast
    import inspect
    from dataman import store as store_module
    for module in (logic, store_module):
        tree = ast.parse(inspect.getsource(module))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(a.name.split(".")[0] for a in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        assert "flask" not in imported, f"{module.__name__} imports flask"


# ---------------------------------------------------------------------------
# HTTP situations the M4 text loop could never produce
# ---------------------------------------------------------------------------
def test_resubmitted_form_does_not_count_a_second_guess(secret_37):
    """Browser refresh / back-and-resubmit sends the same POST again. The learner
    made one guess, so the try count must stay at one."""
    _, store, client = make_client()
    page = client.get("/").get_data(as_text=True)
    form = {"guess": "50"}
    form.update(dict(re.findall(r'name="(expected_guess)" value="(\d+)"', page)))
    client.post("/guess", data=form)
    client.post("/guess", data=form)               # same request again
    assert store.get_play_state(session_id_of(client))["guess_count"] == 1


def test_cookie_from_before_a_restart_starts_a_fresh_game():
    """In-memory state is lost on restart, but the browser keeps its cookie."""
    _, _, before = make_client(secret_key="same-key")
    before.get("/")
    before.post("/guess", data={"guess": "50"})
    with before.session_transaction() as s:
        old_cookie = dict(s)

    _, new_store, after = make_client(secret_key="same-key")   # "restarted" server
    with after.session_transaction() as s:
        s.update(old_cookie)
    page_response = after.get("/")
    guess_response = after.post("/guess", data={"guess": "40"}, follow_redirects=True)
    assert page_response.status_code == 200
    assert guess_response.status_code == 200
    assert shown_range(page_response.get_data(as_text=True)) == (9, 100)
    assert new_store.get_play_state(session_id_of(after)) is not None


def test_resubmitted_form_tells_the_learner_and_keeps_the_range(secret_37):
    _, _, client = make_client()
    page = client.get("/").get_data(as_text=True)
    after_first = submit(client, page, "50")
    after_resend = submit(client, page, "50")       # old page's form sent again
    assert shown_range(after_first) == shown_range(after_resend) == (9, 50)
    assert "out of date" in after_resend


def test_guess_uses_post_redirect_get():
    _, _, client = make_client()
    client.get("/")
    response = client.post("/guess", data={"guess": "50", "expected_guess": "0"})
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/")


def test_new_game_mid_game_keeps_the_abandoned_attempts(secret_37):
    """M4's 'early close' rule, now reached through the browser."""
    _, store, client = make_client()
    page = client.get("/").get_data(as_text=True)
    page = submit(client, page, "60")
    submit(client, page, "20")
    old_sid = session_id_of(client)
    client.post("/new")
    review = logic.session_review(store, old_sid)
    assert review["result"]["status"] == "abandoned"
    assert [a["guess"] for a in review["attempts"]] == [60, 20]
    assert session_id_of(client) != old_sid
