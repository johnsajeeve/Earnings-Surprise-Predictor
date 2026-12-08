"""Tasks left unacknowledged by a dead consumer are put back (Ingestion IG-01; Project-Wide EQ-06).

Uses the stack's Redis on database 15, which nothing else uses, and empties it afterwards.
Messages are synthetic.
"""

import pytest
from kombu import Connection

from earnings.celery_app import celery_app
from earnings.config import get_settings
from earnings.redelivery import RestoreUnacked, restore_unacked

TEST_DB = "15"


@pytest.fixture
def broker():
    base = get_settings().celery_broker_url.rsplit("/", 1)[0]
    url = f"{base}/{TEST_DB}"
    with Connection(url) as connection:
        client = connection.default_channel.client
        assert client.connection_pool.connection_kwargs["db"] == int(TEST_DB)
        client.flushdb()
        yield connection, client
        client.flushdb()


@pytest.mark.req("IG-01", "EQ-06")
@pytest.mark.code("src/earnings/redelivery.py")
def test_a_message_delivered_and_never_acknowledged_goes_back_to_its_queue(broker):
    connection, client = broker
    with connection.SimpleQueue("synthetic_queue") as queue:
        queue.put({"unit": 1})
        queue.put({"unit": 2})
        first = queue.get(block=True, timeout=5)  # delivered, not acknowledged
        assert first.payload == {"unit": 1}
        assert client.hlen("unacked") == 1 and client.llen("synthetic_queue") == 1
        assert restore_unacked(connection) == 1
        assert client.hlen("unacked") == 0 and client.llen("synthetic_queue") == 2
        # the restored message comes first again, and is marked as delivered before
        again = queue.get(block=True, timeout=5)
        assert again.payload == {"unit": 1} and again.delivery_info["redelivered"] is True
        again.ack()


@pytest.mark.req("IG-01", "EQ-06")
@pytest.mark.code("src/earnings/redelivery.py")
def test_with_nothing_unacknowledged_nothing_is_changed(broker):
    connection, client = broker
    with connection.SimpleQueue("synthetic_queue") as queue:
        queue.put({"unit": 1})
    assert restore_unacked(connection) == 0
    assert client.llen("synthetic_queue") == 1


@pytest.mark.req("IG-01", "EQ-06")
@pytest.mark.code("src/earnings/celery_app.py", "src/earnings/redelivery.py")
def test_the_worker_takes_one_task_at_a_time_and_restores_unacknowledged_ones_when_it_starts():
    assert celery_app.conf.worker_prefetch_multiplier == 1
    assert RestoreUnacked in celery_app.steps["consumer"]
