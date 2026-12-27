"""The one door from the dashboard to the API (Frontend UX-01, UX-02).

Every call has a timeout and every failure becomes one of the Section 12 messages. A raw exception,
a stack trace or an API response body is never passed to the page. This module imports nothing from
`earnings`: the dashboard is a client of the API only.
"""

import logging
import os
import re
from dataclasses import dataclass, field
from typing import Any

import requests

log = logging.getLogger("dashboard.client")

READ_TIMEOUT_SECONDS = 10.0  # decision C-84 (D-39)
JOB_TIMEOUT_SECONDS = 5.0  # starting a job; the API answers within 0.5 s (FR-19)
MODELS = ("full", "tabular", "majority", "previous", "consensus")  # the API's names (EP-07)
TICKER = re.compile(r"^[A-Za-z0-9.\-]{1,10}$")  # the API's rule (Product FR-20), kept in step

# Product Section 12. The text is fixed; nothing from the API's own message is shown.
NO_TRANSCRIPT = "No transcript available for this ticker."  # ER-01
UNKNOWN_TICKER = "Ticker not in universe."  # ER-02
BAD_TICKER = "Invalid ticker format."  # ER-03
RATE_LIMITED = "Too many requests. Try again shortly."  # ER-05
UNAVAILABLE = "Service temporarily unavailable."  # ER-13, ER-14
NO_EXPLANATION = "No explanation has been requested yet."
NO_REPORT = "No evaluation report is stored for this model."


@dataclass(frozen=True)
class Reply:
    """Either `data` (the API's JSON) or `message` (what the user sees), never both."""

    data: dict[str, Any] | None = None
    message: str | None = None
    kind: str = "ok"  # ok, no_transcript, unknown_ticker, bad_ticker, rate_limited, unavailable
    retry_after: int | None = None
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return self.data is not None


def valid_ticker(raw: str) -> bool:
    return bool(TICKER.fullmatch(raw.strip()))


class ApiClient:
    def __init__(self, base_url: str, token: str, session: Any = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token
        self.session = session or requests.Session()

    def _get(self, path: str, timeout: float = READ_TIMEOUT_SECONDS, method: str = "get") -> Reply:
        try:
            r = getattr(self.session, method)(
                self.base_url + path,
                headers={"Authorization": f"Bearer {self.token}"},
                timeout=timeout,
            )
        except requests.RequestException as exc:  # a timeout, a refused connection, anything else
            log.warning("api call failed: %s", type(exc).__name__)  # the class only
            return Reply(message=UNAVAILABLE, kind="unavailable")
        return self._map(r)

    @staticmethod
    def _map(r: Any) -> Reply:
        status = r.status_code
        if status in (200, 202):
            try:
                data = r.json()
            except ValueError:
                return Reply(message=UNAVAILABLE, kind="unavailable")
            if not isinstance(data, dict):
                return Reply(message=UNAVAILABLE, kind="unavailable")
            return Reply(data=data)
        try:
            code = str(r.json().get("code", ""))
        except (ValueError, AttributeError):
            code = ""
        log.warning("api answered %s %s", status, code)
        if status == 404 and code == "no_transcript":
            return Reply(message=NO_TRANSCRIPT, kind="no_transcript")
        if status == 404 and code == "unknown_ticker":
            return Reply(message=UNKNOWN_TICKER, kind="unknown_ticker")
        if status == 404 and code == "no_explanation":
            return Reply(message=NO_EXPLANATION, kind="no_explanation")
        if status == 404 and code == "no_report":
            return Reply(message=NO_REPORT, kind="no_report")
        if status == 422:
            return Reply(message=BAD_TICKER, kind="bad_ticker")
        if status == 429:
            try:
                wait = int(r.headers.get("Retry-After", ""))
            except (TypeError, ValueError):
                wait = None
            return Reply(message=RATE_LIMITED, kind="rate_limited", retry_after=wait)
        # 401, 403, 5xx and anything unexpected: the user gets the one 503 message. The cause is
        # in the log of the API and in this log, not on the page.
        return Reply(message=UNAVAILABLE, kind="unavailable")

    def prediction(self, ticker: str) -> Reply:
        """EP-01. The ticker is checked here first, so a bad one never leaves the dashboard."""
        if not valid_ticker(ticker):
            return Reply(message=BAD_TICKER, kind="bad_ticker")
        return self._get(f"/v1/predictions/{ticker.strip().upper()}")

    def explanation(self, ticker: str) -> Reply:
        """EP-03: the explanation of the latest prediction, in whatever state its job is in."""
        if not valid_ticker(ticker):
            return Reply(message=BAD_TICKER, kind="bad_ticker")
        return self._get(f"/v1/predictions/{ticker.strip().upper()}/explanation")

    def start_job(self, ticker: str) -> Reply:
        """EP-04: start (or find) the explanation job."""
        if not valid_ticker(ticker):
            return Reply(message=BAD_TICKER, kind="bad_ticker")
        path = f"/v1/predictions/{ticker.strip().upper()}/explanation/jobs"
        return self._get(path, JOB_TIMEOUT_SECONDS, method="post")

    def history(self, ticker: str, page: int = 1, page_size: int = 20) -> Reply:
        """EP-06: past predictions with the realised outcome."""
        if not valid_ticker(ticker):
            return Reply(message=BAD_TICKER, kind="bad_ticker")
        base = f"/v1/predictions/{ticker.strip().upper()}/history"
        return self._get(f"{base}?page={int(page)}&page_size={int(page_size)}")

    def evaluation(self, model: str) -> Reply:
        """EP-07: the stored report rows of one model."""
        if model not in MODELS:
            return Reply(message=UNAVAILABLE, kind="unavailable")
        return self._get(f"/v1/evaluation/metrics?model={model}")

    def health(self) -> Reply:
        """The service health, for the ER-04 note. A failure here never hides the prediction."""
        return self._get("/health")


def from_environment() -> ApiClient:
    return ApiClient(
        os.environ.get("API_BASE_URL", "http://api:8000"), os.environ.get("API_TOKEN", "")
    )
