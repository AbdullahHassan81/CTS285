"""Flask interface for ST-01: Guess the Secret Number Using Range Hints.

This file replaces the M4 text loop (m4-prototype/m4-prototype/app.py).
It is the Flask entry point and owns only request/response work:
    * reading form fields and turning text into a number
    * remembering WHICH game this browser is playing (session_id in the cookie)
    * calling dataman.logic and rendering what it returns

It never compares a guess to the secret, never changes the range, and never
sees the secret until logic reports a correct guess. Those rules stay in
dataman/logic.py, which is unchanged from Module 4.

Run (Codespaces or local):
    pip install -r requirements.txt
    python app.py                 # http://127.0.0.1:5000 (Codespaces forwards port 5000)
"""

import os
import secrets

from flask import Flask, redirect, render_template, request, session, url_for

from dataman import logic
from dataman.store import InMemoryStore


def create_app(store=None, config=None):
    """App factory. Tests pass their own store, which proves the store boundary
    is replaceable from outside the interface."""
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY") or secrets.token_hex(16)
    if config:
        app.config.update(config)

    # Data/state boundary: ONE store object per running app, held on the server.
    # The browser cookie only carries a session_id and the range to display.
    app.extensions["dataman_store"] = store if store is not None else InMemoryStore()

    def get_store():
        return app.extensions["dataman_store"]

    def new_game():
        game = logic.start_game(get_store())
        session["session_id"] = game["session_id"]
        # Like the M4 loop's local variables: remember what to show next.
        session["view"] = {"low": game["low"], "high": game["high"]}
        session["message"] = None

    @app.get("/")
    def index():
        if "session_id" not in session:
            new_game()
        return render_template("index.html", view=session["view"],
                               message=session.get("message"), result=None)

    @app.post("/new")
    def new():
        new_game()
        return redirect(url_for("index"))

    @app.post("/guess")
    def guess():
        if "session_id" not in session:
            new_game()
        text = request.form.get("guess", "").strip()
        try:
            number = int(text)
        except ValueError:
            return render_template("index.html", view=session["view"],
                                   message="Please type a whole number.", result=None)

        result = logic.submit_guess(get_store(), session["session_id"], number)

        if result["outcome"] == "hint":
            session["view"] = {"low": result["low"], "high": result["high"]}
            message = None
        elif result["outcome"] == "rejected":
            message = (f"{number} can't be the secret. It is between "
                       f"{result['low']} and {result['high']}.")
        elif result["outcome"] == "correct":
            return render_template("index.html", view=session["view"],
                                   message=None, result=result)
        else:  # game_over
            message = "This game is already over. Start a new one."

        return render_template("index.html", view=session["view"],
                               message=message, result=None)

    return app


app = create_app()

if __name__ == "__main__":
    # 0.0.0.0 so the Codespaces port forward can reach it.
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
