"""/metrics: request counts, a latency histogram and error counts in the Prometheus text format
(API and Serving SV-11; Product NFR-12). Labelled by route template, never by the raw path, so a
ticker never becomes a label (Project-Wide SP-05). Written without a new package."""

import threading
from collections import defaultdict

BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0)  # seconds

_lock = threading.Lock()
_requests: dict[tuple[str, str, str], int] = defaultdict(int)  # (method, route, status)
_errors: dict[tuple[str, str], int] = defaultdict(int)  # (method, route) for status >= 500
_hist: dict[tuple[str, str], list[int]] = {}  # (method, route) -> counts per bucket, then +Inf
_sums: dict[tuple[str, str], float] = defaultdict(float)


def observe(method: str, route: str, status: int, seconds: float) -> None:
    key = (method, route)
    with _lock:
        _requests[(method, route, str(status))] += 1
        if status >= 500:
            _errors[key] += 1
        counts = _hist.setdefault(key, [0] * (len(BUCKETS) + 1))
        for i, edge in enumerate(BUCKETS):
            if seconds <= edge:
                counts[i] += 1
        counts[-1] += 1
        _sums[key] += seconds


def _labels(**pairs: str) -> str:
    return "{" + ",".join(f'{k}="{v}"' for k, v in pairs.items()) + "}"


def render() -> str:
    lines = ["# TYPE api_requests_total counter"]
    with _lock:
        for (method, route, status), n in sorted(_requests.items()):
            lines.append(
                f"api_requests_total{_labels(method=method, route=route, status=status)} {n}"
            )
        lines.append("# TYPE api_errors_total counter")
        for (method, route), n in sorted(_errors.items()):
            lines.append(f"api_errors_total{_labels(method=method, route=route)} {n}")
        lines.append("# TYPE api_request_seconds histogram")
        for (method, route), counts in sorted(_hist.items()):
            for edge, n in zip((*map(str, BUCKETS), "+Inf"), counts, strict=True):
                lines.append(
                    f"api_request_seconds_bucket{_labels(method=method, route=route, le=edge)} {n}"
                )
            lines.append(
                f"api_request_seconds_count{_labels(method=method, route=route)} {counts[-1]}"
            )
            lines.append(f"api_request_seconds_sum{_labels(method=method, route=route)} "
                         f"{_sums[(method, route)]:.6f}")  # fmt: skip
    return "\n".join(lines) + "\n"


def reset() -> None:
    with _lock:
        _requests.clear()
        _errors.clear()
        _hist.clear()
        _sums.clear()
