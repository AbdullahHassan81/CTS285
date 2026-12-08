"""Flask interface for ST-01: Guess the Secret Number Using Range Hints.

This file replaces the M4 text loop (m4-prototype/m4-prototype/app.py).
It is the Flask entry point and owns only request/response work:
    * reading form fields and turning text into a number
    * remembering WHICH game this browser is playing (session_id in the cookie)
    * Post/Redirect/Get, and refusing a stale (re-sent) form
    * calling dataman.logic and rendering what it returns

It never compares a guess to the secret, never changes the range, and never
sees the secret until logic reports the game solved. Those rules stay in
dataman/logic.py.

Run (Codespaces or local), from this folder:
    pip install -r requirements.txt
    python app.py                 # http://127.0.0.1:5000 (Codespaces forwards port 5000)
"""

import os
import secrets

from flask import Flask, redirect, render_template, request, session, url_for

from dataman import logic
from dataman.store import InMemoryStore

MSG_NOT_A_NUMBER = "Please type a whole number."
MSG_STALE_FORM = "That page was out of date, so nothing was counted. Here is your current range."
MSG_GAME_LOST = ("Your earlier game was lost when the server restarted "
                 "(this prototype keeps games in memory). I picked a new secret number.")
MSG_GAME_OVER = "This game is already over. Start a new one."


def create_app(store=None, config=None):
    """App factory. Tests pass their own store, which proves the store boundary
    is replaceable from outside the interface."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(16)
    if config:
        app.config.update(config)

    # Data/state boundary: ONE store per running app, held on the server.
    # The browser cookie holds only session_id and a one-time message.
    app.extensions["dataman_store"] = store if store is not None else InMemoryStore()

    def get_store():
        return app.extensions["dataman_store"]

    def start_new_game():
        game = logic.start_game(get_store())
        session["session_id"] = game["session_id"]
        return logic.game_view(get_store(), game["session_id"])

    def current_game():
        """Return (view, lost). lost=True when the cookie points at a game the
        store no longer has (server restart)."""
        sid = session.get("session_id")
        view = logic.game_view(get_store(), sid) if sid is not None else None
        if view is not None:
            return view, False
        return start_new_game(), sid is not None

    def flash_message(text):
        session["message"] = text

    @app.get("/")
    def index():
        view, lost = current_game()
        message = MSG_GAME_LOST if lost else session.pop("message", None)
        return render_template("index.html", view=view, message=message)

    @app.post("/new")
    def new():
        sid = session.get("session_id")
        if sid is not None and logic.game_view(get_store(), sid) is not None:
            logic.abandon_game(get_store(), sid)   # M4 rule: quitting keeps saved attempts
        start_new_game()
        session.pop("message", None)
        return redirect(url_for("index"))

    @app.post("/guess")
    def guess():
        view, lost = current_game()
        if lost:
            flash_message(MSG_GAME_LOST)          # this guess belonged to the lost game
            return redirect(url_for("index"))

        # Same form sent twice (refresh, back button, double click): the page the
        # learner typed into was rendered at an older guess count. HTTP concern,
        # so it is handled here and logic.submit_guess is never called.
        expected = request.form.get("expected_guess")
        if expected is not None and expected != str(view["guess_count"]):
            flash_message(MSG_STALE_FORM)
            return redirect(url_for("index"))

        text = request.form.get("guess", "").strip()
        try:
            number = int(text)                     # text -> number is input handling
        except ValueError:
            flash_message(MSG_NOT_A_NUMBER)
            return redirect(url_for("index"))

        result = logic.submit_guess(get_store(), view["session_id"], number)

        if result["outcome"] == "rejected":
            flash_message(f"{number} can't be the secret. It is between "
                          f"{result['low']} and {result['high']}.")
        elif result["outcome"] == "game_over":
            flash_message(MSG_GAME_OVER)
        # "hint" and "correct" need no message: GET / reads the new state from logic.
        return redirect(url_for("index"))          # Post/Redirect/Get

    return app


app = create_app()

if __name__ == "__main__":
    # 0.0.0.0 so the Codespaces port forward can reach it.
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
