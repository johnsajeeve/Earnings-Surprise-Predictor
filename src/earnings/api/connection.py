"""The API's database connection for one request (API and Serving SV-02, SV-03; Product NFR-01)."""

from collections.abc import AsyncIterator
from typing import Any, cast

from sqlalchemy import Connection

from earnings.db import get_engine


class LazyConnection:
    """A connection of the read-only API role that is taken from the pool on first use.

    A request must not hold a pooled connection while it waits for a worker thread to run its
    route. Taken at the start, 100 requests at once held the 10 connections while the threads they
    needed were all blocked waiting for a connection: most requests waited out the 10 second pool
    timeout and failed with 503 (load test, Wave 7.3). Taken here, a connection is acquired inside
    the thread that runs the route and released when the route ends, from the event loop."""

    def __init__(self) -> None:
        self._conn: Connection | None = None

    def _get(self) -> Connection:
        if self._conn is None:
            self._conn = get_engine("api").connect()
        return self._conn

    def execute(self, *args: Any, **kwargs: Any) -> Any:
        return self._get().execute(*args, **kwargs)

    def commit(self) -> None:
        if self._conn is not None:
            self._conn.commit()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None


async def connection() -> AsyncIterator[Connection]:
    """The connection of the request: opened when the route first uses it, closed when it ends.
    This is an async dependency on purpose: its clean-up then runs on the event loop and does not
    need one of the 40 worker threads, which can all be waiting for a connection at that moment."""
    lazy = LazyConnection()
    try:
        yield cast(Connection, lazy)
    finally:
        lazy.close()
