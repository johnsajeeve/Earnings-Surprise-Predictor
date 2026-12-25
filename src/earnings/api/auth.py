"""The single-owner demo token (API and Serving SV-15, SV-16; Product API-06; decision C-40, C-80).

Every path but /health needs `Authorization: Bearer <token>`, /metrics, the specification and the
documentation included. There is no user table and no login endpoint (Product NG4): the owner
issues a token with `python -m earnings.api.issue_token`, signed with API_TOKEN_SECRET from the
environment.
The algorithm is fixed here; a token with "none" or any other algorithm is refused. The lifetime
has no default: the owner states it each time a token is issued, and every token must carry an
expiry. The token and the secret are never logged and never returned.
"""

from datetime import UTC, datetime, timedelta

import jwt

from earnings.config import get_settings

ALGORITHM = "HS256"  # decision C-80
OPEN_PATHS = frozenset({"/health"})  # Product API-06
MIN_SECRET_BYTES = 32  # RFC 7518 3.2: an HS256 key at least as long as the hash (256 bits)
SUBJECT = "owner"
REQUIRED_CLAIMS = ["exp", "iat", "sub"]
MESSAGE = "Missing or invalid token."


class NotConfigured(Exception):
    """The server has no usable secret. Every protected request is refused (fail closed)."""


class BadToken(Exception):
    """The token is missing, expired, altered, or signed another way."""


def required(path: str) -> bool:
    return path not in OPEN_PATHS


def secret() -> bytes:
    value = get_settings().api_token_secret.encode("utf-8")
    if len(value) < MIN_SECRET_BYTES:
        raise NotConfigured(f"API_TOKEN_SECRET is unset or shorter than {MIN_SECRET_BYTES} bytes")
    return value


def issue(key: bytes, lifetime: timedelta, now: datetime | None = None) -> str:
    """A token for the owner that expires after `lifetime`, which has no default."""
    if lifetime <= timedelta(0):
        raise ValueError("the lifetime must be positive")
    if len(key) < MIN_SECRET_BYTES:
        raise NotConfigured(f"the secret is shorter than {MIN_SECRET_BYTES} bytes")
    now = now or datetime.now(UTC)
    claims = {"sub": SUBJECT, "iat": now, "exp": now + lifetime}
    return jwt.encode(claims, key, algorithm=ALGORITHM)


def verify(token: str, key: bytes) -> None:
    try:
        claims = jwt.decode(
            token, key, algorithms=[ALGORITHM], options={"require": REQUIRED_CLAIMS}
        )
    except jwt.InvalidTokenError as exc:  # expired, altered, other algorithm, claim missing
        raise BadToken(type(exc).__name__) from None
    if claims.get("sub") != SUBJECT:
        raise BadToken("subject")


def check(header: str | None) -> None:
    """Raises BadToken or NotConfigured; returns when the bearer token is good."""
    key = secret()
    scheme, _, token = (header or "").partition(" ")
    if scheme.lower() != "bearer" or not token.strip():
        raise BadToken("no bearer token")
    verify(token.strip(), key)
