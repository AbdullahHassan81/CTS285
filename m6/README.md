# Module 6: Flask Starter (Flask 5A, Stations 1–6)

The Module 4 DataMan text menu, rebuilt as a Flask web app one menu choice at a time, following the six Module 5A stations. Each station is one commit.

**Starting point:** the course template `algocratic2026/cts285-m4-template` (commit `b865f5f`), added unchanged in commit `e1ba10b`.

## What changed and what did not

| File | Status |
|---|---|
| `app.py` | **New.** The Flask web app (final version is Station 6) |
| `menu.py` | The old text menu (`app.py` from the template), renamed in Station 1 and still working |
| `templates/home.html`, `practice.html`, `report.html`, `bank.html` | **New** |
| `requirements.txt` | Added `Flask>=3.0,<4.0` |
| `.gitignore` | Added `.venv/` |
| `dataman/logic.py`, `dataman/store.py`, `tests/test_logic.py` | **Unchanged** since the template commit |

The template's Module 4 bonus files (`NOTES.md`, `check.py`, `checks/`, `exercise/`) were removed because they aren't part of this assignment. Nothing in the app, the menu or the tests used them.

## Stations (one commit each)

| Commit | Station | What it adds |
|---|---|---|
| `742a524` | Station 1: Hello, route | Flask installed, `app.py` → `menu.py`, new `app.py` with one route |
| `a3b6063` | Station 2: Report page | `/report`, `render_template`, `JsonFileStore` shared with `menu.py` |
| `049aae5` | Station 3: Practice with GET and POST | `/practice` form; the `while` loop is gone |
| `466bd9f` | Station 4: Memory Bank route reports SetFull | `/bank`; the 10-problem rule stays in `logic.py` |
| `a49ecb4` | Station 5: Home page replaces the text menu | `home.html` with `url_for` links, "Back to menu" links |
| `c37fef7` | Station 6: Redirect after POST so refresh is safe | Post/Redirect/Get, `flash()`, `get_flashed_messages()` |

## Run it (Codespaces)

From this folder:

```bash
cd m6
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app app run --debug --host=0.0.0.0
```

Open the forwarded port. In a second terminal (run `source .venv/bin/activate` first):

```bash
python -m pytest -q            # 9 passed
python menu.py --store json    # the old text menu, same store file
```

Don't run `menu.py` and the server at the same time: each saves its whole copy of `dataman_store.json`, so whichever saves last erases the other's changes.

## Debrief proof: the library did not change

```
$ git log --oneline -- m6/dataman m6/tests
e1ba10b M6: add the Module 4 course template as the 5A starting point

$ git diff --stat e1ba10b -- m6/dataman m6/tests
(no output)
```

Only the commit that added the template touched the library or the tests. No station commit did.

## Checks run before each station commit

Each station's "Check" box was run before its commit, along with `python -m pytest -q` (9 passed every time). Highlights:

- **Station 2:** attempts made in `menu.py` (55, then 56) appear on `/report` as "second-try success". Two interfaces, one store.
- **Station 3:** `abc` → "Enter a whole number." (still Try 1); 55 → "Not yet. Try again." (Try 2); 56 → "Correct." and the form is gone. Resending the 55 form also reproduced the refresh defect ("The answer is 56.").
- **Station 4:** P1–P10 are added; P11 → "Refused: set-1 already holds 10 problems"; `menu.py` refuses P12 the same way.
- **Station 6:** a wrong answer now returns a 302 redirect; a refresh shows Try 2 with no message and no resend; `/report` lists one attempt.

Each station's `app.py` and templates were also compared with the course reference code for that station, and all of them match exactly.
