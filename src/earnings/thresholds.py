"""The freeze of the class cut-offs and the SUE clip limits (Data LB-06, VL-06; Product SRS-07;
Ingestion IG-19; decision C-73).

The values are computed from, and apply to, the training window 2015 to 2021. The record is
append-only: a change after the freeze is a new row saying why, and the newest row is in force.
Until a record exists, the label stage does not run for validation or test years.
"""

import hashlib
import json
import statistics as st
import sys
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path

from sqlalchemy import Engine, text

from earnings import eda
from earnings.runlog import run_record

FIRST_VALIDATION_DAY = date(2022, 1, 1)  # Product ML-01: 2022 validates, 2023 and 2024 test
CLIP_PERCENTILES = (1, 99)  # SRS-07
CODE_MODULES = ("label.py", "eda.py", "thresholds.py")  # what computes the values frozen


class NotFrozen(RuntimeError):
    """The label stage was asked for validation or test years before the freeze (IG-19)."""


@dataclass(frozen=True)
class Freeze:
    low: float
    high: float
    clip_low: float
    clip_high: float
    window_from: date
    window_to: date
    events: int
    code_version: str
    record: str
    frozen_at: datetime | None = None


def code_version() -> str:
    h = hashlib.sha256()
    for name in CODE_MODULES:
        h.update(name.encode())
        h.update((Path(__file__).parent / name).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def clip_limits(values: list[float]) -> tuple[float, float]:
    """The 1st and 99th percentiles of the training-window SUE distribution (SRS-07)."""
    cuts = st.quantiles(values, n=100, method="inclusive")
    return cuts[CLIP_PERCENTILES[0] - 1], cuts[CLIP_PERCENTILES[1] - 1]


def current(engine: Engine) -> Freeze | None:
    """The freeze in force: the newest record, or None."""
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT low, high, clip_low, clip_high, window_from, window_to, events, "
                 "code_version, record, frozen_at FROM threshold_freeze "
                 "ORDER BY freeze_id DESC LIMIT 1")
        ).one_or_none()  # fmt: skip
    return None if row is None else Freeze(**row._mapping)


def freeze(engine: Engine, low: float, high: float, record: str) -> tuple[Freeze, bool]:
    """Record the cut-offs, with the clip limits of the training window. Returns the record in
    force and whether a row was added. The same cut-offs and clip limits again add nothing; a
    different value adds a row, which needs its own record of why."""
    if not record.strip():
        raise ValueError("a freeze needs a record: the decision that sets or changes it")
    if not low <= high:
        raise ValueError("the lower cut-off is above the upper one")
    values = [s for _, s in eda.training_surprises(engine)]
    if len(values) < 2:
        raise LookupError("no usable events in the training window: build the training years first")
    clip_low, clip_high = clip_limits(values)
    before = current(engine)
    if before is not None:
        if (before.low, before.high, before.clip_low, before.clip_high) == (
            low, high, clip_low, clip_high,
        ):  # fmt: skip
            return before, False
        if record.strip() == before.record.strip():
            raise ValueError("a change after the freeze needs a new record of why (VL-06)")
    new = Freeze(low, high, clip_low, clip_high, eda.FIRST_DAY, eda.LAST_DAY, len(values),
                 code_version(), record.strip())  # fmt: skip
    row = {k: v for k, v in asdict(new).items() if k != "frozen_at"}
    with run_record(engine, "freeze-thresholds", "derived") as run:
        with engine.begin() as conn:
            conn.execute(
                text(f"INSERT INTO threshold_freeze ({', '.join(row)}) "
                     f"VALUES ({', '.join(':' + k for k in row)})"),
                row,
            )  # fmt: skip
        run.rows_written = 1
    stored = current(engine)
    assert stored is not None
    return stored, True


def main(argv: list[str]) -> int:
    """python -m earnings.thresholds freeze LOW HIGH "RECORD" | show"""
    from earnings.db import get_engine

    engine = get_engine("worker")
    if len(argv) == 5 and argv[1] == "freeze":
        record, added = freeze(engine, float(argv[2]), float(argv[3]), argv[4])
        print(json.dumps({"added": added, **asdict(record)}, indent=1, default=str))
    elif len(argv) == 2 and argv[1] == "show":
        found = current(engine)
        print(json.dumps(None if found is None else asdict(found), indent=1, default=str))
    else:
        print(main.__doc__)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
