"""Feature replay (Data VL-02): rebuild stored feature records from a copy of the database in which
everything dated on or after each event's cutoff has been removed. A record that comes out
differently was built from something it could not have known.

It deletes rows, so it runs only on a database whose name says it is a copy for this (`_replay`) or
a test database (`_test`), through the owner's connection. The events of a company are taken latest
first, so what is removed for one event is also gone for the earlier ones.

Not covered: the split list of a company is read from its stored SEC facts and price factors,
filtered to splits that took effect before the day; the stored payload itself is not cut back.
"""

import json
import random
import sys
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from sqlalchemy import Engine, create_engine, text

from earnings import events as ev
from earnings import features as ft
from earnings import finbert as fb
from earnings import prices

ALLOWED_SUFFIXES = ("_replay", "_test")


class NotACopy(RuntimeError):
    """Replay was pointed at a database it may not delete from."""


def require_copy(engine: Engine) -> str:
    with engine.connect() as conn:
        name = str(conn.execute(text("SELECT current_database()")).scalar_one())
    if not name.endswith(ALLOWED_SUFFIXES):
        raise NotACopy(f"replay deletes rows: refusing the database {name}")
    return name


def remove_from_the_cutoff(
    owner: Engine, event_id: int, company_id: str, day: date, session: date, keep_call: int | None
) -> None:
    """Delete the company's rows dated on or after the cutoff: facts filed from `day`, prices and
    factors from `session`, other events announced or filed from `day`, and the sentences of calls
    from `day` except `keep_call` (the event's own, which a T1 record may read). The event's own
    label is blanked: it is what is being predicted."""
    require_copy(owner)
    values = {"c": company_id, "d": day, "s": session, "e": event_id, "k": keep_call or -1}
    statements = (
        "DELETE FROM feature_vector WHERE event_id IN (SELECT event_id FROM earnings_event "
        "WHERE company_id = :c AND event_id <> :e AND (announcement_date >= :d OR "
        "eps_filed_at >= :d))",
        "DELETE FROM earnings_event WHERE company_id = :c AND event_id <> :e AND "
        "(announcement_date >= :d OR eps_filed_at >= :d)",
        "UPDATE earnings_event SET sue = NULL, sue_reason = 'blanked for replay' "
        "WHERE event_id = :e",
        "DELETE FROM eps_history WHERE company_id = :c AND filed_at >= :d",
        "DELETE FROM fundamentals_filing WHERE company_id = :c AND filed_at >= :d",
        "DELETE FROM price_daily WHERE company_id = :c AND price_date >= :s",
        "DELETE FROM adjustment_factor WHERE company_id = :c AND ex_date >= :s",
        "DELETE FROM transcript_sentence WHERE transcript_id <> :k AND transcript_id IN "
        "(SELECT transcript_id FROM transcript WHERE company_id = :c AND call_date >= :d)",
    )
    with owner.begin() as conn:
        for statement in statements:
            conn.execute(text(statement), values)


@dataclass
class Result:
    events: int = 0
    records: int = 0
    mismatches: list[dict[str, Any]] = field(default_factory=list)


def _differences(stored: dict[str, Any], rebuilt: dict[str, Any]) -> list[str]:
    out = []
    for part in ("values", "reasons", "as_of"):
        a, b = stored.get(part, {}), rebuilt.get(part, {})
        out += [f"{part}.{k}" for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]
    return out


def replay(
    owner: Engine, reader: Engine, event_ids: list[int], revision: str = fb.REVISION
) -> Result:
    """Rebuild the stored records of these events on a cut-back copy and list what differs."""
    require_copy(owner)
    require_copy(reader)
    version = ft.feature_set_version()
    plan = []
    for event_id in event_ids:
        with reader.connect() as conn:
            company, own = conn.execute(
                text("SELECT company_id, transcript_id FROM earnings_event WHERE event_id = :e"),
                {"e": event_id},
            ).one()
            stored: dict[str, Any] = {
                r.prediction_point: r.features
                for r in conn.execute(
                    text("SELECT prediction_point, features FROM feature_vector WHERE "
                         "event_id = :e AND feature_set_version = :v"),
                    {"e": event_id, "v": version},
                )
            }  # fmt: skip
        if set(stored) != set(ft.POINTS):
            raise LookupError(f"event {event_id} has no stored records under version {version}")
        plan.append((company, ev.cutoff_day(reader, event_id), event_id, own, stored,
                     prices.session_of_cutoff(reader, event_id)))  # fmt: skip
    result = Result()
    for company, day, event_id, own, stored, session in sorted(
        plan, key=lambda p: (p[0], p[1], p[2]), reverse=True
    ):
        # T1 may read the event's own call; T0 is rebuilt after that call is gone too
        for point, keep in (("T1", own), ("T0", None)):
            remove_from_the_cutoff(owner, event_id, company, day, session, keep)
            try:
                rebuilt = ft.stored_form(ft.build(reader, event_id, point, revision))
                changed = _differences(stored[point], json.loads(json.dumps(rebuilt)))
            except Exception as exc:  # noqa: BLE001  a record that cannot be rebuilt is a mismatch
                changed = [f"could not be rebuilt: {type(exc).__name__}: {exc}"[:200]]
            result.records += 1
            if changed:
                result.mismatches.append({"event": event_id, "point": point, "differs": changed})
        result.events += 1
    return result


def main(argv: list[str]) -> int:
    """python -m earnings.replay DATABASE_COPY [HOW_MANY] [SEED]"""
    import os

    from earnings.config import get_settings

    if len(argv) < 2:
        print(main.__doc__)
        return 2
    name, count = argv[1], int(argv[2]) if len(argv) > 2 else 30
    seed = int(argv[3]) if len(argv) > 3 else 2002
    settings = get_settings()
    reader = create_engine(settings.database_url_for("worker", name))
    owner = create_engine(
        reader.url.set(username=os.environ["POSTGRES_USER"],
                       password=os.environ["POSTGRES_PASSWORD"])
    )  # fmt: skip
    require_copy(owner)
    with reader.connect() as conn:
        stored = list(
            conn.execute(
                text("SELECT DISTINCT event_id FROM feature_vector WHERE feature_set_version = :v "
                     "ORDER BY 1"),
                {"v": ft.feature_set_version()},
            ).scalars()
        )  # fmt: skip
    chosen = sorted(random.Random(seed).sample(stored, min(count, len(stored))))
    result = replay(owner, reader, chosen)
    print(json.dumps({"database": name, "seed": seed, "events": result.events,
                      "records": result.records, "mismatches": result.mismatches,
                      "event_ids": chosen,
                      "feature_set_version": ft.feature_set_version()}, indent=1))  # fmt: skip
    return 1 if result.mismatches or not result.events else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
