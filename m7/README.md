# Module 7: Final Flask Program (DataMan)

The final DataMan Flask program, carried over from the Flask Starter in `m6/` (Station 6).

## Working features

| Page | Feature |
|---|---|
| `/` | Home page with links to each feature |
| `/practice` | Answer a problem (7 × 8). A wrong first answer gets "Not yet. Try again."; a second miss shows the answer. A page refresh does not spend a try |
| `/report` | Curator report: the result label and every attempt |
| `/bank` | Memory Bank: add problems to a set; the 11th problem is refused |

## Run it (Codespaces)

```bash
cd m7
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app app run --debug --host=0.0.0.0
```

Open the forwarded port. To run the tests: `python -m pytest -q` (9 passed).

## Files

| File | Job |
|---|---|
| `app.py` | Flask routes |
| `templates/` | The four pages |
| `dataman/logic.py` | Business rules (two tries, 10-problem limit, report labels) |
| `dataman/store.py` | Data layer (saves to `dataman_store.json`) |
| `tests/test_logic.py` | Tests of the rules |
