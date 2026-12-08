"""Fault injection (Project-Wide EQ-06; Ingestion IG-01).

The three tests drive the Docker engine through scripts/fault_injection.py, so they can only run
on a host that has Docker and where FAULT_INJECTION=1 is set. In any other run they are skipped and
reported NOT TESTED (NEEDS ENVIRONMENT), never as passed. The recorded host run is in
audits/evidence/wave-7.1.md. The throwaway stack is separate from the running one.
"""

import importlib.util
import os
import shutil

import pytest

from requirement_support import ROOT, not_tested


def _script():
    path = ROOT / "scripts" / "fault_injection.py"
    spec = importlib.util.spec_from_file_location("fault_injection", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def stack():
    if os.environ.get("FAULT_INJECTION") != "1" or not shutil.which("docker"):
        not_tested("NEEDS ENVIRONMENT", "set FAULT_INJECTION=1 on a host with Docker")
    module = _script()
    module.setup()
    yield module
    module.compose("down", "-v", "--remove-orphans", check=False)


@pytest.mark.req("EQ-06-AC1")
@pytest.mark.code("scripts/fault_injection.py", "tests/fault_tasks.py", "src/earnings/tasking.py")
@pytest.mark.xfail(
    strict=True,
    reason="NOT MET: after a worker kill 8 of 20 tasks, and after a Redis outage 6 of 20, stay "
    "unacked until the 4 hour visibility timeout (IG-04); the database restart passes. "
    "audits/evidence/wave-7.1.md",
)
def test_a_killed_worker_a_restarted_database_and_an_unavailable_redis_each_recover_cleanly(stack):
    clean = stack.scenario("clean")  # the control: the stack and the probe work with no fault
    assert clean["pass"], clean
    results = {kind: stack.scenario(kind) for kind in ("worker", "database", "redis")}
    failed = {kind: r for kind, r in results.items() if not r["pass"]}
    assert failed == {}, failed
