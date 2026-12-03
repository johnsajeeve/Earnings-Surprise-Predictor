"""Feature records for the test years (2023 and 2024), made only for the one test read that John
approved (decision C-79; Feature Engineering FE-30; Modelling MD-08).

The records are made by the same code as every other record, under the frozen feature-set version:
this module only chooses which events to build, so it is not one of the modules the version is
worked out from. It refuses unless the version now computed is the one the models were frozen with.

    python -m earnings.test_records FROZEN_DIR DECISION
"""

import json
import logging
import sys
from pathlib import Path
from typing import Any

from sqlalchemy import Engine

from earnings import batches, tune
from earnings import features as ft

LAST_TEST_YEAR = 2024


class RecordsError(RuntimeError):
    pass


def test_year_events(engine: Engine) -> list[int]:
    """The usable events of 2023 and 2024: those up to 2024 less those up to 2022."""
    earlier = set(ft.usable_events(engine, ft.LAST_YEAR_BEFORE_FREEZE))
    return [i for i in ft.usable_events(engine, LAST_TEST_YEAR) if i not in earlier]


def make(engine: Engine, frozen_dir: Path, decision: str) -> dict[str, Any]:
    if not decision.strip():
        raise RecordsError("the decision that approved the test read is required")
    frozen = json.loads((frozen_dir / tune.FROZEN_FILE).read_text("utf-8"))
    now = ft.feature_set_version()
    if now != frozen["feature_set_version"]:
        raise RecordsError(f"feature-set version {now} is not the frozen "
                           f"{frozen['feature_set_version']}: no test record is made")  # fmt: skip
    ids = test_year_events(engine)
    result = ft.store_many(engine, ids)
    return result | {"feature_set_version": now, "decision": decision}


def main(argv: list[str]) -> int:
    from earnings.db import get_engine
    from earnings.runlog import run_record

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    if len(argv) != 3:
        print(__doc__)
        return 2
    engine = get_engine("worker")
    with run_record(engine, "store-features-test-years", "derived") as run:
        result = make(engine, Path(argv[1]), argv[2])
        run.rows_read, run.rows_written = result["events"], result["new"] + result["changed"]
        batches.record_failures(engine, "store-features-test-years", run, result["errors"])
    print(json.dumps({k: v for k, v in result.items() if k != "errors"}, indent=1, default=str))
    return 1 if result["failed"] else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
