"""Retries for jobs run by hand over many items: the feature stages (Feature Engineering FE-29;
Ingestion IG-02, IG-03; Product PL-01, PL-02).

The rule is the one queued tasks follow (decision C-45): three retries with growing, jittered
waits, then a dead-letter row. Here the waits come between passes over the failed items, so a batch
in which everything fails waits three times in all, not three times for each item.
"""

import logging
import random
import time
from collections.abc import Callable
from typing import Any

from sqlalchemy import Engine, text

from earnings.tasking import BACKOFF_MAX_SECONDS, BACKOFF_SECONDS, MAX_RETRIES, args_hash

log = logging.getLogger(__name__)


def wait_before(retry: int) -> float:
    """The wait before a retry (1, 2, 3): a random share of a doubling, capped time."""
    return random.uniform(0, min(BACKOFF_SECONDS * 2 ** (retry - 1), BACKOFF_MAX_SECONDS))


def with_retries(
    ids: list[int],
    work: Callable[[int], Any],
    done: Callable[[int, Any], None],
    sleep: Callable[[float], None] | None = None,
) -> dict[int, str]:
    """Run `work` on every id. A failure never stops the others. Failed ids are tried again, up to
    three more times. `done` gets each result. Returns the ids that never worked, each with the
    class of its last error."""
    left, errors = list(ids), dict[int, str]()
    for attempt in range(MAX_RETRIES + 1):
        if not left:
            break
        if attempt:
            (sleep or time.sleep)(wait_before(attempt))
        failed = []
        for item in left:
            try:
                result = work(item)
            except Exception as exc:  # noqa: BLE001  one failing item must not stop the others
                log.error("failed for %s (attempt %d): %s: %s", item, attempt + 1,
                          type(exc).__name__, exc)  # fmt: skip
                errors[item] = type(exc).__name__
                failed.append(item)
            else:
                errors.pop(item, None)
                done(item, result)
        left = failed
    return {item: errors[item] for item in left}


def record_failures(engine: Engine, job: str, run: Any, failed: dict[int, str]) -> None:
    """A dead-letter row for each item that never worked, and the run marked failed (IG-03)."""
    if not failed:
        return
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO dead_letter (task_name, args_hash, error_class, attempt_count, "
                 "run_id) VALUES (:name, :hash, :error, :attempts, :run)"),
            [{"name": job, "hash": args_hash([item], {}), "error": error,
              "attempts": MAX_RETRIES + 1, "run": run.run_id} for item, error in failed.items()],
        )  # fmt: skip
    run.fail(f"{len(failed)} items failed")
