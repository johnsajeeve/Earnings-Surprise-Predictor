#!/usr/bin/env python3
"""No secret value is in an image (Deployment DP-06-AC2).

Reads the secret values of the .env file (names with PASSWORD, SECRET, TOKEN or KEY, value of 8 or
more characters) and looks for each one in the layer history and the baked-in environment of every
image named on the command line, or of every image of docker-compose.yml by default. Never prints
a value: it reports the image, the setting name and where it was found. Exit code 0 only if nothing
is found.

  python3 scripts/check_image_secrets.py [image ...]

Needs the Docker engine and the images built (docker compose build). Standard library only.
"""

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"PASSWORD|SECRET|TOKEN|KEY", re.I)
MIN_LENGTH = 8  # a shorter value would match by chance


def project_images() -> list[str]:
    """The images of every service in docker-compose.yml, as Compose names them."""
    out = subprocess.run(
        ["docker", "compose", "config", "--images"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    return sorted(set(out.split()))


def secret_values(env_text: str) -> dict[str, str]:
    """setting name -> value, for the settings that look like secrets and are set."""
    found = {}
    for line in env_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        value = value.strip().strip("'\"")
        if NAME.search(name) and len(value) >= MIN_LENGTH:
            found[name.strip()] = value
    return found


def leaks(secrets: dict[str, str], text: str) -> list[str]:
    """The names of the settings whose value is in the text."""
    return sorted(name for name, value in secrets.items() if value in text)


def image_text(image: str) -> dict[str, str]:
    history = subprocess.run(
        ["docker", "history", "--no-trunc", "--format", "{{.CreatedBy}}", image],
        capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    config = subprocess.run(
        ["docker", "inspect", "--format", "{{json .Config}}", image],
        capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    json.loads(config)  # a malformed answer is an error, not a pass
    return {"history": history, "config": config}


def main(argv: list[str]) -> int:
    env_file = ROOT / ".env"
    if not env_file.exists():
        print("no .env file: copy .env.example to .env first")
        return 2
    secrets = secret_values(env_file.read_text("utf-8"))
    if not secrets:
        print("no secret value of 8 or more characters in .env: nothing to look for")
        return 2
    images = argv or project_images()
    found = []
    for image in images:
        for where, text in image_text(image).items():
            for name in leaks(secrets, text):
                found.append(f"{image}: the value of {name} is in the {where}")
    print(f"looked for {len(secrets)} secret values in {len(images)} images")
    print("\n".join(found) if found else "PASS: no secret value in any image")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
