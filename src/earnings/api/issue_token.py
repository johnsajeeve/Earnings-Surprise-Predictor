"""Issue the owner's demo token (API and Serving SV-15). Run by the owner, inside the API container:

    docker compose run --rm --no-deps api python -m earnings.api.issue_token --hours 24

The lifetime has no default (decision C-80): it is stated each time. The token goes to standard
output only, to be put in the client's environment as API_TOKEN (SV-16). Nothing is logged.
"""

import argparse
import sys
from datetime import timedelta

from earnings.api import auth


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Issue the API's demo token.")
    parser.add_argument("--hours", type=float, required=True, help="lifetime in hours (no default)")
    args = parser.parse_args(argv)
    if not args.hours > 0:
        parser.error("--hours must be positive")
    try:
        token = auth.issue(auth.secret(), timedelta(hours=args.hours))
    except auth.NotConfigured as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(token)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
