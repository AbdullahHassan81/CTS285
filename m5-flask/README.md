# Module 5: DataMan in Flask

One folder per assignment. Each folder is a complete app that runs and tests on its own.

| Folder | Assignment | What it is | Write-up |
|---|---|---|---|
| [`assignment-1-minimal-app/`](assignment-1-minimal-app/README.md) | **Build Your Minimal Flask Application** | ST-01 Number Guesser moved from the M4 text prototype into Flask. Exactly as submitted (commit `788c22c`) | [`docs/decisions/m5-implementation-finding.md`](../docs/decisions/m5-implementation-finding.md) |
| [`assignment-2-answer-checker/`](assignment-2-answer-checker/README.md) | **Grow the app with one connected story** | The Assignment 1 app plus the Answer Checker (US-02 retry, built on US-01 answer feedback) | [`docs/decisions/m5-feature-answer-checker.md`](../docs/decisions/m5-feature-answer-checker.md) |

## Run either one (Codespaces or local)

```bash
cd m5-flask/assignment-1-minimal-app      # or: cd m5-flask/assignment-2-answer-checker
pip install -r requirements.txt
python app.py                              # port 5000
python -m pytest -v                        # 26 passed (assignment 1) / 52 passed (assignment 2)
```

Run one app at a time, since both use port 5000. Run `pytest` from inside the folder.

## Git history

Assignment 1 is commits `0156ce3` to `c9812d6` (plus `788c22c`). Assignment 2 is commits `472911a` to `defa7b2`. Both were built in a single `m5-flask/` folder and split into these two folders afterwards, so `git log --follow` on an Assignment 2 file shows its full history.
