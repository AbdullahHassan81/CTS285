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

from dataman import answer_checker, logic
from dataman.store import InMemoryStore

MSG_NOT_A_NUMBER = "Please type a whole number."
MSG_STALE_FORM = "That page was out of date, so nothing was counted. Here is your current range."
MSG_GAME_LOST = ("Your earlier game was lost when the server restarted "
                 "(this prototype keeps games in memory). I picked a new secret number.")
MSG_GAME_OVER = "This game is already over. Start a new one."
MSG_STALE_ANSWER = ("That page was out of date, so nothing was counted. "
                    "Here is your problem and the tries you have left.")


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

    # ------------------------------------------------------------------
    # US-01 / US-02: Answer Checker. Same pattern: parse, guard, call logic, PRG.
    # ------------------------------------------------------------------
    # Each activity keeps its own game. Number Guesser keeps the key it already
    # had ("session_id"); Answer Checker gets its own key so starting a problem
    # can never overwrite a guesser game (see m5-feature-answer-checker.md).
    def current_problem():
        sid = session.get(CHECKER_KEY)
        return answer_checker.problem_view(get_store(), sid) if sid is not None else None

    @app.get("/answer-checker")
    def answer_checker_page():
        return render_template("answer_checker.html", view=current_problem(),
                               message=session.pop("message", None),
                               feedback=session.pop("feedback", None),
                               operators=OPERATOR_LABELS)

    @app.post("/answer-checker/problem")
    def answer_checker_problem():
        view = current_problem()
        if view is not None:
            answer_checker.abandon_problem(get_store(), view["session_id"])  # moving on keeps attempts
        op = request.form.get("op", "")
        try:
            a = int(request.form.get("a", "").strip())
            b = int(request.form.get("b", "").strip())
        except ValueError:
            flash_message("Please type whole numbers for the problem.")
            return redirect(url_for("answer_checker_page"))

        result = answer_checker.start_problem(get_store(), a, op, b)
        if result["outcome"] == "problem_rejected":
            session.pop(CHECKER_KEY, None)
            flash_message(PROBLEM_REJECTED_MESSAGES.get(result["reason"], "DataMan can't take that problem."))
        else:
            session[CHECKER_KEY] = result["session_id"]
        return redirect(url_for("answer_checker_page"))

    @app.post("/answer-checker/answer")
    def answer_checker_answer():
        view = current_problem()
        if view is None:
            flash_message("Enter a problem first.")
            return redirect(url_for("answer_checker_page"))

        # Same stale-form guard as ST-01: a resent wrong answer must not spend try 2.
        expected = request.form.get("expected_try")
        if expected is not None and expected != str(view["try_count"]):
            flash_message(MSG_STALE_ANSWER)
            return redirect(url_for("answer_checker_page"))

        try:
            answer = int(request.form.get("answer", "").strip())
        except ValueError:
            flash_message("Please type a whole number.")
            return redirect(url_for("answer_checker_page"))

        result = answer_checker.submit_answer(get_store(), view["session_id"], answer)
        if result["outcome"] == "answer_rejected":
            flash_message("DataMan answers are whole numbers from 0 to 999.")
        elif result["outcome"] in ("retry", "reveal", "correct"):
            session["feedback"] = result["outcome"]   # one-time display cue (EEE / flash)
        elif result["outcome"] == "problem_over":
            flash_message("That problem is finished. Enter a new one.")
        return redirect(url_for("answer_checker_page"))

    return app


CHECKER_KEY = "checker_session_id"
OPERATOR_LABELS = {"+": "+", "-": "−", "*": "×", "/": "÷"}
PROBLEM_REJECTED_MESSAGES = {
    "negative_result": "DataMan doesn't do negative numbers. The second number can't be bigger than the first.",
    "operand_out_of_range": "DataMan only takes one- or two-digit numbers (0 to 99).",
    "divide_by_zero": "DataMan can't divide by 0.",
    "answer_too_long": "The answer to that problem has more than three digits, which DataMan can't show.",
    "unknown_operator": "Choose +, −, × or ÷.",
}


app = create_app()

if __name__ == "__main__":
    # 0.0.0.0 so the Codespaces port forward can reach it.
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=True)
