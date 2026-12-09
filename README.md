# Earnings-Surprise-Predictor

LLM-Powered Earnings Surprise Predictor. A BSc Computer Science third year project (University of Manchester, 2026-27). The scope, requirements and decisions are in [docs/](docs/SSOT.md). Working rules are in [Deterministic_audit.md](Deterministic_audit.md).

## Run it

Needs Docker with Compose. One command from a clean checkout:

```
cp .env.example .env && docker compose up --build -d
```

Then check it:

```
curl http://localhost:8000/health
```

A healthy stack answers `200` with `"status": "ok"` for Postgres, Redis and the worker. Stop it with `docker compose down`. Add `-v` to also delete the database.

`SEC_USER_AGENT` (your contact for the SEC) is read from your shell environment and is never written to a file. Set it in `~/.bashrc` before running anything that calls SEC EDGAR.

## Checks

The commands CI runs, for use locally. Tools are pinned in `requirements-dev.txt` and run in a throwaway container, so nothing is installed on your machine:

```
python3 scripts/check_pins.py requirements.txt requirements.lock requirements-worker.txt requirements-worker.lock requirements-pending.txt requirements-dev.txt
docker run --rm -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD:/work" -w /work python:3.12.16-slim sh -c \
  'pip install -q --root-user-action=ignore -r requirements.txt -c requirements.lock -r requirements-dev.txt \
   && ruff check --no-cache . && ruff format --check --no-cache . && mypy --cache-dir=/tmp/mypycache'
docker compose run --rm --no-deps -v "$PWD/tests:/app/tests:ro" -v "$PWD/requirements-dev.txt:/app/requirements-dev.txt:ro" tests sh -c \
  'pip install --user -q -r requirements-dev.txt && python -m pytest -p no:cacheprovider tests'
docker compose run --rm --no-deps -v "$PWD/tests:/app/tests:ro" -v "$PWD/requirements-dev.txt:/app/requirements-dev.txt:ro" tests-worker sh -c \
  'pip install --user -q -r requirements-dev.txt && python -m pytest -p no:cacheprovider tests/test_sentence_models.py tests/test_model_packages.py tests/test_train.py tests/test_tune.py'
```

## Data and features: loading an empty database

In this order. The committed company list is used, so the universe does not need rebuilding (`python -m earnings.universe_build fetch` and `build OUT_DIR` rebuild it). The SEC steps need `SEC_USER_AGENT`. Each source has its own terms (`docs/THIRD_PARTY_NOTICES.md`), and the price source is for research use only.

```bash
LIST=/app/src/earnings/universe.csv
docker compose exec worker python -m earnings.universe_build load $LIST
docker compose exec worker python -m earnings.backfill $LIST      # SEC filings, EPS and fundamentals
docker compose exec worker python -m earnings.transcripts download
docker compose exec worker python -m earnings.transcripts load $LIST /tmp/transcripts
docker compose exec worker python -m earnings.prices load /tmp/prices
```

Then score, count, build events and features as below. The `eda` commands need events: on an empty database they stop with an error.

The worker has its own image with spaCy, PyTorch (CPU) and Transformers (`requirements-worker.txt`). To score the stored transcripts with FinBERT (non-commercial licence, downloaded once to the data volume; scoring all calls takes many hours and continues where it left off if stopped):

```bash
docker compose exec worker python -m earnings.finbert download
docker compose run -d --name earnings-scoring worker python -m earnings.finbert score
docker logs --tail 3 earnings-scoring
```

After scoring, count the words, hedge words, negations and forward guidance of each sentence. The Loughran and McDonald word list is free for academic research; it is downloaded to the data volume and never committed:

```bash
docker compose exec worker python -m earnings.linguistic download
docker compose exec worker python -m earnings.linguistic count
```

The stored calls can be labelled again by the current rules for speaker roles and for the start of the questions, followed by a re-marking of their sentences. Nothing is rescored:

```bash
docker compose exec worker python -m earnings.transcripts rerole
docker compose exec worker python -m earnings.finbert remark
```

Events and labels. Without a record of the frozen class thresholds, a full build refuses to run for 2022 onwards. On a new database, build the training years, freeze, then build everything:

```bash
docker compose exec worker python -m earnings.events build --training-only
docker compose exec worker python -m earnings.thresholds freeze -0.25 0.25 "decision C-73"
docker compose exec worker python -m earnings.events build
docker compose exec worker python -m earnings.thresholds show
```

Feature records for events up to 2021, and the figures for the class thresholds and the feature report:

```bash
docker compose exec worker python -m earnings.features store
docker compose exec worker python -m earnings.eda thresholds /tmp/thresholds.json
docker compose exec worker python -m earnings.eda report /tmp/features.json
```

The EDA notebook (`notebooks/eda.ipynb`) reads the stored data and needs the development tools:

```bash
docker compose run --rm --no-deps -v "$PWD:/repo" -w /repo -e PYTHONPATH=/repo/src tests sh -c \
  'pip install --user -q -r requirements-dev.txt && ~/.local/bin/jupyter execute notebooks/eda.ipynb --output=/tmp/eda-run.ipynb'
```

`python -m earnings.tune OUT_DIR` runs the approved search (`src/earnings/tuning_plan.json`) in the worker image, saves and calibrates the chosen models and freezes them in `OUT_DIR/frozen.json`. It counts every fit in `OUT_DIR/variants.jsonl`, so use one folder. Feature records for 2022 exist (version `7bf08536c7c497a3`), and it has not been run on real data.

`python -m earnings.train CONFIG.json OUT_DIR` trains one model from a configuration file in the worker image (training rows only; every value must be stated, none has a default). No configuration for real data is committed, and no model has been trained on it.

`python -m earnings.replay NAME_replay` rebuilds 30 stored records on a copy of the database whose name ends in `_replay`; it deletes rows there and refuses any other database.

The tests that call the live services need the stack running (`docker compose up -d --wait`).

### Requirement, test and code matrix

Every test names the requirement check it exercises with `@pytest.mark.req("FR-01-AC1")`, and the project files it exercises with `@pytest.mark.code("src/...")`. `scripts/test_matrix.py` turns those markers into one matrix that can be followed in any direction. It needs only Python.

```
python3 scripts/test_matrix.py build     # writes audits/test_matrix.json and .md (generated, committed)
python3 scripts/test_matrix.py verify    # every check has a test, and no check changed since its tests were reviewed
python3 scripts/test_matrix.py trace FR-01-AC1        # from a check to its tests and code
python3 scripts/test_matrix.py trace src/earnings/api/middleware.py   # from code to tests and checks
python3 scripts/test_matrix.py accept FR-01           # after reviewing the tests for FR-01
```

`tests/requirement_checks.lock` holds the wording of each check the tests were reviewed against. If a requirement is reworded, or checks are inserted or reordered, `verify` fails until the tests are reviewed and `accept` is run. To add measured results, which are not committed (run inside the test container shown under Checks, which has these tools):

```
python -m coverage run -m pytest -p no:cacheprovider tests --junitxml=test-results/junit.xml
python -m coverage json --show-contexts -o test-results/coverage.json
python3 scripts/test_matrix.py results --junit test-results/junit.xml --coverage test-results/coverage.json
```

The report gives PASS, FAIL, BLOCKED or NOT TESTED for each check, and the files each test really executed beside the files its markers declare. A PASS means a test passed, not that the requirement is satisfied.

## Dependencies

Every dependency is pinned to an exact version (Project-Wide EQ-04), and the image build fails if one is not.

- `requirements.txt`: what the code uses now.
- `requirements.lock`: every package including transitive ones, used as a constraints file by the Dockerfile.
- `requirements-pending.txt`: pinned packages for later steps. Not installed.
- `requirements-dev.txt`: test, lint, type and security tools. Not in the image.

## Audit

See [audits/](audits/): the audit report and the generated requirements traceability file.
