"""Command line interface.

Exit codes: 0 = ok or disabled, 1 = stale/missing, 2 = usage error.
With --transition-only, output is printed only when the status changed,
which is what you want from cron: silence means nothing new happened.
"""

from __future__ import annotations

import argparse
import json
import sys

from .core import check_heartbeat


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="heartbeat-watchdog",
        description="Check a heartbeat file and report stale/recovered transitions.",
    )
    parser.add_argument("heartbeat", help="path to the heartbeat file")
    parser.add_argument(
        "--max-age",
        type=float,
        default=1800,
        help="seconds before the heartbeat counts as stale (default: 1800)",
    )
    parser.add_argument("--state", help="file remembering the previous status")
    parser.add_argument(
        "--disable-flag",
        help="while this file exists, checks report 'disabled' and exit 0",
    )
    parser.add_argument("--json", action="store_true", help="print JSON")
    parser.add_argument(
        "--transition-only",
        action="store_true",
        help="print only when the status changed (requires --state)",
    )
    args = parser.parse_args(argv)

    if args.transition_only and not args.state:
        parser.error("--transition-only requires --state")

    result = check_heartbeat(
        args.heartbeat,
        max_age_seconds=args.max_age,
        state_path=args.state,
        disable_path=args.disable_flag,
    )

    if not args.transition_only or result.transition:
        if args.json:
            print(json.dumps(result.to_dict()))
        else:
            prefix = f"{result.transition}: " if result.transition else ""
            print(prefix + result.message)

    return 0 if result.status in {"ok", "disabled"} else 1


if __name__ == "__main__":
    sys.exit(main())
