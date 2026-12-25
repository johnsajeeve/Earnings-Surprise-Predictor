#!/usr/bin/env python3
"""Database dump and a tested restore (Deployment DP-04, Project-Wide DO-04).

  python3 scripts/db_backup.py dump [--project NAME] [--files "-f a.yml -f b.yml"]
  python3 scripts/db_backup.py restore DUMP_FILE --scratch DB_NAME [--project NAME] [--keep]

`dump` writes backups/earnings-YYYYMMDD-HHMMSS.dump (git-ignored) and, beside it, the row count of
every table at the time of the dump. `restore` loads a dump into a new scratch database in the same
server, compares the row count of every table with the recorded counts and drops the scratch
database. It refuses the live database's name and any name that does not end in `_restore`.
Exit code 0 only if every count matches. Standard library and the Docker engine only.
"""

import argparse
import json
import re
import shlex
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKUPS = ROOT / "backups"
COUNTS_SQL = (
    "SELECT table_name, (xpath('/row/c/text()', query_to_xml(format('SELECT count(*) AS c FROM "
    "%I', table_name), false, true, '')))[1]::text FROM information_schema.tables WHERE "
    "table_schema = 'public' AND table_type = 'BASE TABLE' ORDER BY 1"
)
SCRATCH_NAME = re.compile(r"[a-z][a-z0-9_]*_restore")


def compose(
    project: str | None, files: str, *args: str, stdin=None, stdout=None
) -> subprocess.CompletedProcess:
    base = ["docker", "compose"] + (["-p", project] if project else []) + shlex.split(files)
    return subprocess.run([*base, *args], cwd=ROOT, stdin=stdin, stdout=stdout or subprocess.PIPE,
                          stderr=subprocess.PIPE, check=False)  # fmt: skip


def psql(project: str | None, files: str, database: str, sql: str) -> str:
    script = f'psql -U "$POSTGRES_USER" -d {database} -v ON_ERROR_STOP=1 -tA -F"|" -c "$SQL"'
    done = compose(project, files, "exec", "-T", "-e", f"SQL={sql}", "db", "sh", "-c", script)
    if done.returncode:
        raise RuntimeError(done.stderr.decode()[-500:])
    return done.stdout.decode()


def counts(project: str | None, files: str, database: str) -> dict[str, int]:
    out = psql(project, files, database, COUNTS_SQL)
    return {n: int(c) for n, c in (line.split("|") for line in out.splitlines() if line)}


def live_database(project: str | None, files: str) -> str:
    done = compose(project, files, "exec", "-T", "db", "sh", "-c", 'printf %s "$POSTGRES_DB"')
    return done.stdout.decode().strip()


def dump(project: str | None, files: str) -> Path:
    BACKUPS.mkdir(exist_ok=True)
    database = live_database(project, files)
    path = BACKUPS / f"earnings-{datetime.now(UTC):%Y%m%d-%H%M%S}.dump"
    before = counts(project, files, database)
    with open(path, "wb") as handle:
        done = compose(project, files, "exec", "-T", "db", "sh", "-c",
                       f'pg_dump -U "$POSTGRES_USER" -Fc {database}', stdout=handle)  # fmt: skip
    if done.returncode:
        path.unlink(missing_ok=True)
        raise RuntimeError(done.stderr.decode()[-500:])
    path.with_suffix(".counts.json").write_text(json.dumps(before, indent=1))
    return path


def restore(project: str | None, files: str, dump_file: Path, scratch: str, keep: bool) -> dict:
    if not SCRATCH_NAME.fullmatch(scratch) or scratch == live_database(project, files):
        raise SystemExit(
            f"refused: the scratch database name must end in _restore, got {scratch!r}"
        )
    expected = json.loads(dump_file.with_suffix(".counts.json").read_text())
    psql(project, files, "postgres", f"DROP DATABASE IF EXISTS {scratch}")
    psql(project, files, "postgres", f"CREATE DATABASE {scratch}")
    try:
        with open(dump_file, "rb") as handle:
            done = compose(project, files, "exec", "-T", "db", "sh", "-c",
                           f'pg_restore -U "$POSTGRES_USER" -d {scratch} --no-owner '
                           "--no-privileges",
                           stdin=handle)  # fmt: skip
        if done.returncode:
            raise RuntimeError(done.stderr.decode()[-500:])
        found = counts(project, files, scratch)
    finally:
        if not keep:
            psql(project, files, "postgres", f"DROP DATABASE IF EXISTS {scratch}")
    differ = {t: (expected.get(t), found.get(t)) for t in sorted(expected | found)
              if expected.get(t) != found.get(t)}  # fmt: skip
    return {"dump": dump_file.name, "date_utc": datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S"),
            "tables": len(expected), "rows": sum(expected.values()), "differences": differ,
            "scratch_database_dropped": not keep,
            "match": not differ and bool(expected)}  # fmt: skip


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["dump", "restore"])
    parser.add_argument("dump_file", nargs="?")
    parser.add_argument("--project")
    parser.add_argument("--files", default="")
    parser.add_argument("--scratch")
    parser.add_argument("--keep", action="store_true")
    args = parser.parse_args(argv)
    if args.command == "dump":
        print(dump(args.project, args.files))
        return 0
    if not (args.dump_file and args.scratch):
        parser.error("restore needs DUMP_FILE and --scratch")
    result = restore(args.project, args.files, Path(args.dump_file), args.scratch, args.keep)
    print(json.dumps(result, indent=1))
    return 0 if result["match"] else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
