"""Put back the tasks that a dead consumer left unacknowledged (Ingestion IG-01, IG-04; C-85).

Redis redelivers an unacknowledged task only after the visibility timeout, which is 4 hours so that
a long task is not delivered twice (IG-04). A worker killed mid-task, or a Redis that went away for
a while, therefore left tasks waiting for hours (Wave 7.1 fault run). This step restores every
unacknowledged message when the worker's consumer starts, and again after each reconnection.
A task that was still running is then run a second time: safe, because every task is idempotent
(Project-Wide EQ-07). It assumes one worker service, as docker-compose.yml has.
"""

import logging

from celery import bootsteps
from kombu import Connection

logger = logging.getLogger(__name__)


def restore_unacked(connection: Connection) -> int:
    """Move every unacknowledged message back to its queue, as kombu does after the timeout.

    Returns how many.

    Takes the connection, not the app: the broker address in the environment overrides an app's own,
    and a test must never reach the live queue."""
    # A connection of its own: the consumer's one is in the worker's event loop, where a command
    # does not return its answer straight away.
    with connection.clone() as own:
        channel = own.default_channel
        qos = channel.qos
        client = channel.client
        tags = client.hkeys(qos.unacked_key)
        for tag in tags:
            qos.restore_by_tag(tag, client)
    return len(tags)


class RestoreUnacked(bootsteps.StartStopStep):
    """Consumer step: runs each time the consumer (re)starts, once its connection is up."""

    requires = {"celery.worker.consumer.connection:Connection"}

    def start(self, parent) -> None:  # type: ignore[no-untyped-def]
        restored = restore_unacked(parent.connection)
        if restored:
            logger.warning(
                "Put back %d unacknowledged task(s) left by an earlier consumer", restored
            )
