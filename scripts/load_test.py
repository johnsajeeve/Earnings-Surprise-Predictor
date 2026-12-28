"""Load test of the prediction endpoint (Project-Wide EQ-05, Product NFR-01). Standard library only.

Run INSIDE the scratch stack's api container, so the client addresses can be chosen (the rate limit
is per client address, SV-10):

  docker compose -p earnings-ops -f docker-compose.yml -f ops/compose.ops.yml exec -T \
    -e TICKER=XXXX -e MODE=spread api python - < scripts/load_test.py

MODE=spread  100 requests at the same moment, each from its own address (127.0.0.2 to 127.0.0.101),
             so the rate limit does not decide the result. This is the latency measurement.
MODE=single  100 requests at the same moment from one address. 60 are allowed a minute (C-79), so
             this shows the limit working under load, and its latency.
The token is made from the container's own API_TOKEN_SECRET (1 hour). Prints one JSON report.
The client runs in the same container as the server, so it takes some of the same CPU: the
figures are slightly pessimistic for the server. The data behind them is SYNTHETIC
(scripts/ops_seed_synthetic.py).
"""

import http.client
import json
import math
import os
import threading
import time
from datetime import timedelta

from earnings.api import auth

REQUESTS = int(os.environ.get("REQUESTS", "100"))
MODE = os.environ["MODE"]
TICKER = os.environ["TICKER"]
TOKEN = auth.issue(auth.secret(), timedelta(hours=1))
results: list[tuple[int, float]] = []
lock = threading.Lock()
start = threading.Barrier(REQUESTS)


def one(index: int) -> None:
    source = "127.0.0.2" if MODE == "single" else f"127.0.0.{index + 2}"
    conn = http.client.HTTPConnection("127.0.0.1", 8000, timeout=30, source_address=(source, 0))
    conn.connect()
    start.wait()
    t0 = time.perf_counter()
    conn.request("GET", f"/v1/predictions/{TICKER}", headers={"Authorization": f"Bearer {TOKEN}"})
    response = conn.getresponse()
    response.read()
    elapsed = (time.perf_counter() - t0) * 1000
    with lock:
        results.append((response.status, elapsed))
    conn.close()


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return round(ordered[max(0, math.ceil(share * len(ordered)) - 1)], 1)


warm = http.client.HTTPConnection("127.0.0.1", 8000, timeout=30, source_address=("127.0.0.250", 0))
warm.request("GET", f"/v1/predictions/{TICKER}", headers={"Authorization": f"Bearer {TOKEN}"})
warm_status = (
    warm.getresponse().status
)  # one request first, so the first-use cost is not in the test
threads = [threading.Thread(target=one, args=(i,)) for i in range(REQUESTS)]
for t in threads:
    t.start()
for t in threads:
    t.join()
statuses: dict[str, int] = {}
for status, _ in results:
    statuses[str(status)] = statuses.get(str(status), 0) + 1
served = [ms for status, ms in results if status == 200]
print(json.dumps({
    "mode": MODE, "ticker": TICKER, "requests": REQUESTS, "completed": len(results),
    "warm_up_status": warm_status, "statuses": statuses,
    "all_ms": {"p50": percentile([m for _, m in results], 0.5),
               "p95": percentile([m for _, m in results], 0.95),
               "max": percentile([m for _, m in results], 1.0)},
    "status_200_ms": ({"p50": percentile(served, 0.5), "p95": percentile(served, 0.95),
                       "max": percentile(served, 1.0)} if served else None),
    "target_p95_ms": 500,
}, indent=1))  # fmt: skip
