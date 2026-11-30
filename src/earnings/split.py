"""The temporal split, by announcement date (Product FR-03; Modelling MD-03; Data VL-04).

2015 to 2021 train, 2022 validates, 2023 and 2024 test. Nothing is shuffled. The test years cannot
be loaded here: they are read once, by the final evaluation job (Product ML-02), which is not
built.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from sqlalchemy import Engine, text

from earnings import eda

PARTS: dict[str, tuple[date, date]] = {
    "train": (eda.FIRST_DAY, eda.LAST_DAY),
    "validation": (date(2022, 1, 1), date(2022, 12, 31)),
    "test": (date(2023, 1, 1), date(2024, 12, 31)),
}


class SplitError(ValueError):
    """A row is on the wrong side of a boundary, or a part is incomplete."""


class TestSetSealed(RuntimeError):
    """The test years were asked for. Only the one final evaluation may read them."""

    __test__ = False  # not a test class


@dataclass(frozen=True)
class Row:
    event_id: int
    announced: date
    sue: float
    values: dict[str, float | None]


def part_of(day: date) -> str | None:
    return next((name for name, (a, b) in PARTS.items() if a <= day <= b), None)


def check_part(rows: Sequence[Row], part: str) -> None:
    """Every row is announced inside the part; the others are named (FR-03-AC1)."""
    first, last = PARTS[part]
    wrong = [r for r in rows if not first <= r.announced <= last]
    if wrong:
        named = ", ".join(f"event {r.event_id} announced {r.announced}" for r in wrong[:10])
        raise SplitError(f"{len(wrong)} {part} rows are outside {first} to {last}: {named}")


def load(engine: Engine, part: str, point: str, version: str) -> list[Row]:
    """The usable events of a part with their stored record at one point and version, in
    announcement order. A usable event without a record stops the load: none is left out
    silently."""
    if part == "test":
        raise TestSetSealed("the test years are read once, by the final evaluation (ML-02)")
    first, last = PARTS[part]
    with engine.connect() as conn:
        found = conn.execute(
            text("SELECT e.event_id, e.announcement_date, e.sue, f.features FROM "
                 "earnings_event e LEFT JOIN feature_vector f ON f.event_id = e.event_id AND "
                 "f.prediction_point = :p AND f.feature_set_version = :v WHERE "
                 "e.status = 'included' AND e.sue IS NOT NULL AND e.announcement_date "
                 "BETWEEN :a AND :b ORDER BY e.announcement_date, e.event_id"),
            {"p": point, "v": version, "a": first, "b": last},
        ).all()  # fmt: skip
    missing = [r.event_id for r in found if r.features is None]
    if missing:
        raise SplitError(
            f"{len(missing)} {part} events have no {point} record under version {version}, "
            f"for example {missing[:5]}"
        )
    rows = [Row(r[0], r[1], float(r[2]), r[3]["values"]) for r in found]
    check_part(rows, part)
    return rows
