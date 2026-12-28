#!/usr/bin/env python3
"""Run one runbook step and add a dated record of it (Deployment DP-05, Project-Wide DO-04, DO-01).

  python3 scripts/run_step.py RUN_FILE.jsonl STEP_NAME [--limit-seconds N] -- COMMAND [ARG ...]

Runs COMMAND, then appends one line to RUN_FILE: the step name, the UTC date and time, the command,
the exit code, the seconds it took, the time limit if one was given and whether it was met, and the
last lines of output. The output is shown as it arrives. Nothing is edited afterwards: a step that
failed has a record that says so. Exit code is the command's. Standard library only.
"""

import argparse
import json
import subprocess
import sys
import time
from collections import deque
from datetime import UTC, datetime


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("record_file")
    parser.add_argument("step")
    parser.add_argument("--limit-seconds", type=float)
    if "--" not in argv:
        parser.error("give the command after --")
    split = argv.index("--")
    args = parser.parse_args(argv[:split])
    command = argv[split + 1 :]
    if not command:
        parser.error("give the command after --")
    started, clock = datetime.now(UTC), time.monotonic()
    tail: deque[str] = deque(maxlen=12)
    proc = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert proc.stdout is not None
    for line in proc.stdout:
        sys.stdout.write(line)
        tail.append(line.rstrip()[:300])
    code = proc.wait()
    seconds = round(time.monotonic() - clock, 1)
    record = {
        "step": args.step, "started_utc": started.strftime("%Y-%m-%d %H:%M:%S"),
        "command": " ".join(command), "exit_code": code, "seconds": seconds,
        "limit_seconds": args.limit_seconds,
        "within_limit": None if args.limit_seconds is None else seconds <= args.limit_seconds,
        "result": "ok" if code == 0 else "FAILED", "output_tail": list(tail),
    }  # fmt: skip
    with open(args.record_file, "a") as handle:
        handle.write(json.dumps(record) + "\n")
    return code


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
