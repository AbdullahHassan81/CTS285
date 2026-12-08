"""Tests for logic.game_view(), the one function added to the logic layer in M5.
Runs with no Flask involved."""

from dataman import logic
from dataman.store import InMemoryStore


def test_view_of_game_in_progress_hides_the_secret():
    store = InMemoryStore()
    sid = logic.start_game(store, secret=37)["session_id"]
    logic.submit_guess(store, sid, 50)
    view = logic.game_view(store, sid)
    assert view == {"session_id": sid, "low": 9, "high": 50,
                    "guess_count": 1, "status": "in_progress"}


def test_view_of_solved_game_reveals_secret_and_tries():
    store = InMemoryStore()
    sid = logic.start_game(store, secret=37)["session_id"]
    logic.submit_guess(store, sid, 50)
    logic.submit_guess(store, sid, 37)
    view = logic.game_view(store, sid)
    assert view["status"] == "solved"
    assert view["secret"] == 37 and view["guess_count"] == 2


def test_view_of_abandoned_game_still_hides_the_secret():
    store = InMemoryStore()
    sid = logic.start_game(store, secret=37)["session_id"]
    logic.abandon_game(store, sid)
    assert "secret" not in logic.game_view(store, sid)


def test_unknown_session_returns_none():
    assert logic.game_view(InMemoryStore(), 999) is None


def test_view_does_not_change_state():
    store = InMemoryStore()
    sid = logic.start_game(store, secret=37)["session_id"]
    before = store.get_play_state(sid)
    logic.game_view(store, sid)
    logic.game_view(store, sid)
    assert store.get_play_state(sid) == before
