#!/usr/bin/env python3
"""Peak memory of each service of a Compose project while a command runs (Deployment DP-02).

  python3 scripts/measure_memory.py PROJECT OUT.json [--interval 5] -- COMMAND [ARG ...]
  python3 scripts/measure_memory.py limits RESULT.json [RESULT.json ...]

Samples `docker stats` every INTERVAL seconds until COMMAND ends, keeps the highest reading of each
service and writes them with the command's exit code and duration. `limits` turns result files into
the memory limit of each service: highest peak x 1.25, rounded up to 128 MiB, total under 8 GiB
(decision C-87). The reading is what Docker
reports as memory use (it leaves out the page cache). Standard library only. Exit code is the
command's.
"""

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import UTC, datetime

UNITS = {
    "B": 1,
    "KiB": 1024,
    "MiB": 1024**2,
    "GiB": 1024**3,
    "kB": 1000,
    "MB": 1000**2,
    "GB": 1000**3,
}


def to_bytes(text: str) -> int:
    """'244.2MiB' -> bytes."""
    found = re.fullmatch(r"\s*([\d.]+)\s*([A-Za-z]+)\s*", text)
    if not found or found.group(2) not in UNITS:
        raise ValueError(f"unreadable memory value: {text!r}")
    return int(float(found.group(1)) * UNITS[found.group(2)])


def sample(project: str) -> dict[str, int]:
    """service -> bytes in use now, for the running containers of the project. A one-off
    container (`docker compose run`) is listed as "service (run)"."""
    listing = subprocess.run(
        ["docker", "ps", "--filter", f"label=com.docker.compose.project={project}", "--format",
         '{{.ID}}|{{.Label "com.docker.compose.service"}}|{{.Label "com.docker.compose.oneoff"}}'],
        capture_output=True, text=True, check=True,
    ).stdout.splitlines()  # fmt: skip
    names = {}
    for line in listing:
        cid, service, oneoff = line.split("|")
        names[cid] = service + (" (run)" if oneoff == "True" else "")
    if not names:
        return {}
    out = subprocess.run(
        ["docker", "stats", "--no-stream", "--format", "{{.ID}}|{{.MemUsage}}", *names],
        capture_output=True, text=True,
    )  # fmt: skip
    found: dict[str, int] = {}
    for line in out.stdout.splitlines():
        cid, usage = line.split("|")
        if cid in names:
            found[names[cid]] = to_bytes(usage.split("/")[0])
    return found


HEADROOM, STEP_MIB, TOTAL_LIMIT_MIB = 1.25, 128, 8 * 1024  # decision C-87


def limit_mib(peak_mib: float) -> int:
    """Measured peak x 1.25, rounded up to the next 128 MiB (decision C-87)."""
    steps = -(-peak_mib * HEADROOM // STEP_MIB)
    return int(steps * STEP_MIB)


def limits(files: list[str]) -> dict:
    """The highest peak of each service over the given result files, and the limit that follows.
    A "service (run)" reading belongs to the service of the same name: it is a one-off container
    started from the same service definition, so the limit applies to it too."""
    peak: dict[str, float] = {}
    for name in files:
        with open(name) as handle:
            for service, mib in json.load(handle)["peak_mib"].items():
                key = service.removesuffix(" (run)")
                peak[key] = max(peak.get(key, 0.0), mib)
    table = {s: {"peak_mib": p, "limit_mib": limit_mib(p)} for s, p in sorted(peak.items())}
    total = sum(row["limit_mib"] for row in table.values())
    return {"services": table, "total_limit_mib": total, "total_ceiling_mib": TOTAL_LIMIT_MIB,
            "within_ceiling": total <= TOTAL_LIMIT_MIB}  # fmt: skip


def oom_killed(project: str) -> list[str]:
    """Containers of the project (stopped ones too) that Docker records as killed for memory."""
    ids = subprocess.run(
        ["docker", "ps", "-aq", "--filter", f"label=com.docker.compose.project={project}"],
        capture_output=True, text=True, check=True,
    ).stdout.split()  # fmt: skip
    if not ids:
        return []
    out = subprocess.run(
        ["docker", "inspect", "--format", "{{.Name}} {{.State.OOMKilled}}", *ids],
        capture_output=True, text=True, check=True,
    ).stdout.splitlines()  # fmt: skip
    return [line.split()[0].lstrip("/") for line in out if line.endswith("true")]


def main(argv: list[str]) -> int:
    if argv[:1] == ["limits"]:
        print(json.dumps(limits(argv[1:]), indent=1))
        return 0
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    parser.add_argument("out")
    parser.add_argument("--interval", type=float, default=5.0)
    if "--" not in argv:
        parser.error("give the command to run after --")
    split = argv.index("--")
    args = parser.parse_args(argv[:split])
    command = argv[split + 1 :]
    if not command:
        parser.error("give the command to run after --")
    peaks: dict[str, int] = {}
    samples = 0
    started, clock = datetime.now(UTC), time.monotonic()
    proc = subprocess.Popen(command)
    while True:
        for service, used in sample(args.project).items():
            peaks[service] = max(peaks.get(service, 0), used)
        samples += 1
        try:
            proc.wait(timeout=args.interval)
            break
        except subprocess.TimeoutExpired:
            continue
    record = {
        "project": args.project, "command": command, "started": started.isoformat(),
        "seconds": round(time.monotonic() - clock, 1), "samples": samples,
        "interval_seconds": args.interval, "exit_code": proc.returncode,
        "oom_killed": oom_killed(args.project),
        "peak_mib": {s: round(b / 1024**2, 1) for s, b in sorted(peaks.items())},
    }  # fmt: skip
    with open(args.out, "w") as handle:
        json.dump(record, handle, indent=1)
    print(json.dumps(record["peak_mib"]), file=sys.stderr)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
