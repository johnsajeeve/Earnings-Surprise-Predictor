"""A test-only task for the fault-injection run (Project-Wide EQ-06). Never imported by src/.

It is mounted into the throwaway fault stack's worker. It uses the project's real task base
(late acknowledgement, retries, idempotent write), so it tests what every real task relies on.
Rows are synthetic: a run name and a unit number, nothing else.
"""

import sys
import time

from sqlalchemy import text

from earnings.celery_app import celery_app
from earnings.db import get_engine
from earnings.tasking import IdempotentTask

SECONDS = 2.0


@celery_app.task(base=IdempotentTask, bind=True, name="fault.write")
def write(self, run: str, unit: int) -> None:
    """Take a moment, then store one row. Run again, it adds one to `attempts` and nothing else."""
    time.sleep(SECONDS)
    with get_engine("worker").begin() as conn:
        conn.execute(
            text(
                "INSERT INTO fault_probe (run, unit) VALUES (:r, :u) "
                "ON CONFLICT (run, unit) DO UPDATE SET attempts = fault_probe.attempts + 1"
            ),
            {"r": run, "u": unit},
        )


if __name__ == "__main__":  # python -m fault_tasks queue RUN COUNT
    _, command, run, count = sys.argv
    assert command == "queue"
    for unit in range(int(count)):
        write.delay(run, unit)
