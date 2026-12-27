"""The temporal split, by announcement date (Product FR-03; Modelling MD-03; Data VL-04).

2015 to 2021 train, 2022 validates, 2023 and 2024 test. Nothing is shuffled. The test years cannot
be loaded here: they are read once, by the final evaluation job (Product ML-02), which is
`read_test_once` below.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from sqlalchemy import Connection, Engine, text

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


def _fetch(conn: Connection, part: str, point: str, version: str) -> list[Row]:
    first, last = PARTS[part]
    found = conn.execute(
        text("SELECT e.event_id, e.announcement_date, e.sue, f.features, e.label_route FROM "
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
    routes = sorted({r.label_route for r in found})
    if len(routes) > 1:  # CE-05: the routes are never mixed in one set
        raise SplitError(f"the {part} events carry more than one label route: {routes}")
    rows = [Row(r[0], r[1], float(r[2]), r[3]["values"]) for r in found]
    check_part(rows, part)
    return rows


def load(engine: Engine, part: str, point: str, version: str) -> list[Row]:
    """The usable events of a part with their stored record at one point and version, in
    announcement order. A usable event without a record stops the load: none is left out
    silently."""
    if part == "test":
        raise TestSetSealed("the test years are read once, by the final evaluation (ML-02)")
    with engine.connect() as conn:
        return _fetch(conn, part, point, version)


class AlreadyRead(TestSetSealed):
    """The test years were read before; the log holds the one read (ML-02, MD-08)."""


def read_test_once(
    engine: Engine, version: str, model_version: str, job: str
) -> dict[str, list[Row]]:
    """THE one read of the test years, both prediction points, for the final evaluation job. The
    read is written to test_read_log in the same transaction, and the database allows one row
    only, so a second call is refused here and, if two race, by the unique index. Nothing is
    returned unless the log row was committed. Needs John's written approval before it is run on
    real data (implementation plan, Wave 3.4)."""
    with engine.begin() as conn:
        if conn.execute(text("SELECT 1 FROM test_read_log")).first():
            raise AlreadyRead("the test years were read once already (ML-02)")
        rows = {p: _fetch(conn, "test", p, version) for p in ("T0", "T1")}
        if not rows["T0"]:
            raise SplitError("no test event to read")
        conn.execute(
            text("INSERT INTO test_read_log (job, model_version, feature_set_version, row_count) "
                 "VALUES (:j, :m, :v, :n)"),
            {"j": job, "m": model_version, "v": version, "n": len(rows["T0"])},
        )  # fmt: skip
    return rows
