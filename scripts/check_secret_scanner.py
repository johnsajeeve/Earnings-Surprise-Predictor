#!/usr/bin/env python3
"""The secret scanner fails on a planted key (Project-Wide SP-06-AC2).

Writes a synthetic token, made up at run time so no key-shaped text is ever committed, to a
temporary folder and runs the scanner that CI uses (the pinned gitleaks image) on it. Passes only if
the scanner reports a finding. A second run on an empty folder must be clean, so a scanner that
fails on everything does not pass either.

  python3 scripts/check_secret_scanner.py

Needs the Docker engine. Standard library only.
"""

import secrets
import string
import subprocess
import sys
import tempfile
from pathlib import Path

IMAGE = "zricethezav/gitleaks:v8.30.1"  # the version in .github/workflows/ci.yml


def scan(folder: str) -> int:
    return subprocess.run(
        ["docker", "run", "--rm", "-v", f"{folder}:/repo:ro", IMAGE,
         "dir", "--no-banner", "--redact", "/repo"],
        capture_output=True, text=True,
    ).returncode  # fmt: skip


def main() -> int:
    alphabet = string.ascii_letters + string.digits
    token = "ghp_" + "".join(secrets.choice(alphabet) for _ in range(36))  # GitHub token shape
    with tempfile.TemporaryDirectory() as clean, tempfile.TemporaryDirectory() as planted:
        Path(clean, "notes.txt").write_text("nothing secret here\n")
        Path(planted, "settings.txt").write_text(f"github_token = {token}\n")
        clean_code, planted_code = scan(clean), scan(planted)
    print(f"empty folder: exit {clean_code}; folder with a planted key: exit {planted_code}")
    ok = clean_code == 0 and planted_code != 0
    print("PASS: the scanner fails on a planted key and is quiet without one" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
