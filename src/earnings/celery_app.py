"""Celery application. Redis is the broker and the result store."""

from typing import Any

from celery import Celery
from celery.app.log import TaskFormatter
from celery.signals import after_setup_logger

from earnings.config import get_settings
from earnings.redelivery import RestoreUnacked
from earnings.schedule import beat_schedule
from earnings.tasking import VISIBILITY_TIMEOUT_SECONDS

_settings = get_settings()

celery_app = Celery(
    "earnings",
    broker=_settings.celery_broker_url,
    backend=_settings.celery_result_backend,
    include=["earnings.tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    # Retry the broker connection at start-up instead of exiting if Redis is slow.
    broker_connection_retry_on_startup=True,
    # A task that runs longer than this would be delivered a second time (Ingestion IG-04).
    broker_transport_options={"visibility_timeout": VISIBILITY_TIMEOUT_SECONDS},
    # One task at a time per process, so a killed worker holds few unacknowledged tasks (C-85).
    worker_prefetch_multiplier=1,
    # Scheduled jobs: only those listed in earnings/schedule.py run (Ingestion IG-05).
    # Beat is embedded in the worker (docker-compose.yml).
    beat_schedule=beat_schedule(_settings.yahoo_collection),
)

# Tasks left unacknowledged by a dead worker or a lost connection are put back (C-85).
celery_app.steps["consumer"].add(RestoreUnacked)


# Every worker log line carries the task id of the task that wrote it, also lines written by plain
# loggers inside task code (Deployment DP-09). Outside a task the fields read "???".
WORKER_LOG_FORMAT = (
    "[%(asctime)s: %(levelname)s/%(processName)s] %(task_name)s[%(task_id)s] %(message)s"
)


@after_setup_logger.connect
def put_task_id_in_log_lines(logger: Any, **_: Any) -> None:
    for handler in logger.handlers:
        handler.setFormatter(TaskFormatter(WORKER_LOG_FORMAT, use_color=False))
