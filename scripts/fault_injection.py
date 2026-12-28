#!/usr/bin/env python3
"""Fault-injection run (Project-Wide EQ-06, Ingestion IG-01).

Starts a throwaway Compose project (earnings-fault: own network and volumes, no host ports, no
scheduler, synthetic rows only), queues 20 units of a test-only task, injects one fault part-way,
lets the stack recover and compares the rows with a clean run. Your running stack is not touched.

  python3 scripts/fault_injection.py [all|clean|worker|database|redis] [--keep]

Needs the Docker engine and a .env file (cp .env.example .env). Standard library only. Exit code 0
only if every scenario run passed. Results go to audits/evidence/wave-7.1-fault-results.json.
"""

import hashlib
import json
import subprocess
import sys
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "earnings-fault"
FILES = ["-f", "docker-compose.yml", "-f", "tests/fault/compose.fault.yml"]
UNITS = 20  # tasks queued per scenario
FAULT_AFTER_SECONDS = 3  # the fault comes while the first tasks are still running
RECOVERY_LIMIT_SECONDS = 60  # after the fault is over (approved with the Wave 7.1 brief)
OUTAGE_SECONDS = 10  # how long Redis stays down
RESULTS = ROOT / "audits" / "evidence" / "wave-7.1-fault-results.json"
SQL = 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1 -tA'
TABLE = (
    "CREATE TABLE IF NOT EXISTS fault_probe (run text NOT NULL, unit integer NOT NULL, "
    "attempts integer NOT NULL DEFAULT 1, PRIMARY KEY (run, unit)); "
    "GRANT SELECT, INSERT, UPDATE ON fault_probe TO earnings_worker;"
)


def compose(*args: str, check: bool = True, timeout: int = 300) -> str:
    done = subprocess.run(
        ["docker", "compose", "-p", PROJECT, *FILES, *args],
        cwd=ROOT, capture_output=True, text=True, timeout=timeout,
    )  # fmt: skip
    if check and done.returncode:
        raise RuntimeError(f"docker compose {' '.join(args)} failed: {done.stderr[-600:]}")
    return done.stdout


def query(statement: str) -> str:
    return compose("exec", "-T", "db", "sh", "-c", f'{SQL} -c "{statement}"').strip()


def rows(run: str) -> dict[int, int]:
    """unit -> attempts for this run. Empty if the database cannot be asked right now."""
    try:
        out = query(f"SELECT unit, attempts FROM fault_probe WHERE run = '{run}' ORDER BY unit")
    except (RuntimeError, subprocess.TimeoutExpired):
        return {}
    return {int(u): int(a) for u, a in (line.split("|") for line in out.splitlines() if line)}


def digest(units) -> str:
    return hashlib.sha256(",".join(str(u) for u in sorted(units)).encode()).hexdigest()[:16]


def setup() -> None:
    compose("down", "-v", "--remove-orphans", check=False)
    compose("up", "-d", "--wait", "db", "redis")
    compose("run", "--rm", "migrate")
    query(TABLE)
    compose("up", "-d", "--wait", "worker", timeout=600)


def queue(run: str) -> None:
    compose("exec", "-T", "worker", "python", "-m", "fault_tasks", "queue", run, str(UNITS))


def wait_for_rows(run: str, limit: int) -> float:
    """Seconds until every unit has a row, or -1 when the limit passes first."""
    start = time.monotonic()
    while time.monotonic() - start < limit:
        if len(rows(run)) == UNITS:
            return round(time.monotonic() - start, 1)
        time.sleep(2)
    return -1.0


def fault(kind: str) -> None:
    """Inject the fault and bring the service back. Returns when the service is up again."""
    time.sleep(FAULT_AFTER_SECONDS)
    if kind == "worker":
        compose("kill", "worker")  # SIGKILL: the worker gets no chance to hand its tasks back
        compose("up", "-d", "--wait", "worker", timeout=600)
    elif kind == "database":
        compose("restart", "db")
        compose("up", "-d", "--wait", "db")
    elif kind == "redis":
        compose("stop", "redis")
        time.sleep(OUTAGE_SECONDS)
        compose("start", "redis")
        compose("up", "-d", "--wait", "redis")
    # "clean": nothing is injected


def scenario(kind: str) -> dict:
    run = f"{kind}-{uuid.uuid4().hex[:8]}"
    queue(run)
    fault(kind)
    took = wait_for_rows(run, RECOVERY_LIMIT_SECONDS)
    found = rows(run)
    expected = set(range(UNITS))
    result = {
        "scenario": kind,
        "run": run,
        "recovered_in_seconds": took,
        "limit_seconds": RECOVERY_LIMIT_SECONDS,
        "rows": len(found),
        "missing_units": sorted(expected - set(found)),
        "unexpected_units": sorted(set(found) - expected),
        "units_run_more_than_once": sorted(u for u, a in found.items() if a > 1),
        "table_hash": digest(found),
        "clean_hash": digest(expected),
    }
    result["pass"] = (
        took >= 0 and not result["missing_units"] and not result["unexpected_units"]
        and result["table_hash"] == result["clean_hash"]
    )  # fmt: skip
    return result


def main(argv: list[str]) -> int:
    names = [a for a in argv if not a.startswith("--")] or ["all"]
    kinds = ["clean", "worker", "database", "redis"] if names == ["all"] else names
    results = []
    started = datetime.now(UTC).isoformat(timespec="seconds")
    setup()
    try:
        for kind in kinds:
            print(f"-- {kind}", flush=True)
            results.append(scenario(kind))
            print(json.dumps(results[-1]), flush=True)
    finally:
        if "--keep" not in argv:
            compose("down", "-v", "--remove-orphans", check=False)
    RESULTS.write_text(
        json.dumps({"started": started, "units": UNITS, "results": results}, indent=1) + "\n"
    )
    failed = [r["scenario"] for r in results if not r["pass"]]
    print("FAIL: " + ", ".join(failed) if failed else "PASS: every scenario recovered")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
