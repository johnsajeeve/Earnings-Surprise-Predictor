"""Per-client rate limit, the counter held in Redis (API and Serving SV-10; Product API-07, ER-05;
values of decision C-79).

60 requests a minute per client. /health and /metrics are not limited. If Redis cannot be reached
the request is let through and a warning is logged, so the demo stays up (C-79). The client key is
a hash of the client address: the address itself is never stored or logged (Project-Wide SP-05).
"""

import hashlib
import logging
from collections.abc import Callable

import redis

from earnings.config import get_settings
from earnings.limits import RedisSlidingWindowLimiter

logger = logging.getLogger("earnings.request")
LIMIT, WINDOW_SECONDS = 60, 60.0  # decision C-79
UNLIMITED = ("/health", "/metrics")
MESSAGE = "Too many requests. Try again shortly."  # Product ER-05

_client: "redis.Redis | None" = None


def _redis() -> "redis.Redis":
    global _client
    if _client is None:
        _client = redis.Redis.from_url(get_settings().celery_broker_url, socket_connect_timeout=1,
                                       socket_timeout=1)  # fmt: skip
    return _client


def client_key(address: str) -> str:
    return "api-rate:" + hashlib.sha256(address.encode()).hexdigest()[:24]


def wait_for(address: str) -> float:
    """0 when the request may go ahead, else the seconds until a slot frees."""
    limiter = RedisSlidingWindowLimiter(_redis(), client_key(address), LIMIT, WINDOW_SECONDS)
    return limiter.try_acquire()


Check = Callable[[str], float]


def decide(path: str, address: str, check: Check | None = None) -> float:
    """The wait for this request: 0 to let it through. Redis down lets it through, with a
    warning."""
    if path in UNLIMITED:
        return 0.0
    try:
        return (check or wait_for)(address)
    except redis.RedisError as exc:
        logger.warning("warning=rate_limit_unavailable type=%s request_let_through=true",
                       type(exc).__name__)  # fmt: skip
        return 0.0
