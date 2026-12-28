"""The clock the polling reads. One function, so a test can move time without sleeping."""

import time


def now() -> float:
    return time.monotonic()
