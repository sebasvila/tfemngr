"""Operator-only bounded backfill for pre-Phase-3 expired deadlines."""

from __future__ import annotations

import argparse
import getpass
import json
import os
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta

from backend.config import settings
from backend.modules.enrolment.deadlines import (
    BackfillError,
    apply_backfill,
    dry_run_backfill,
)
from backend.platform.db import Database
from backend.platform.logging import configure_logging


def _utc_datetime(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an ISO-8601 UTC timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != timedelta(0):
        raise argparse.ArgumentTypeError("must be a timezone-aware UTC timestamp")
    return parsed.astimezone(UTC)


def _bounded_limit(value: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("limit must be an integer") from exc
    if parsed < 1 or parsed > 1000:
        raise argparse.ArgumentTypeError("limit must be between 1 and 1000")
    return parsed


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OficinaTFE deadline backfill")
    parser.add_argument("--database-url", default=settings.database_url)
    subparsers = parser.add_subparsers(dest="command", required=True)
    backfill = subparsers.add_parser(
        "backfill",
        help="Report or apply pre-cutover expired deadlines.",
    )
    backfill.add_argument("--before", required=True, type=_utc_datetime)
    mode = backfill.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Report without writing.")
    mode.add_argument("--apply", action="store_true", help="Apply the bounded backfill.")
    backfill.add_argument(
        "--confirm-apply",
        action="store_true",
        help="Confirm the explicit owner-approved backfill execution.",
    )
    backfill.add_argument("--limit", type=_bounded_limit, default=100)
    scope = backfill.add_mutually_exclusive_group()
    scope.add_argument("--call-code")
    scope.add_argument("--term-code")
    backfill.add_argument(
        "--operator",
        default=(os.environ.get("TFEM_OPERATOR") or os.environ.get("USER") or getpass.getuser()),
        help="Operator identifier recorded in the apply audit event.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the deadline backfill CLI."""

    configure_logging(settings.log_level)
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command != "backfill":
        parser.print_help()
        return 2
    if args.apply and not args.confirm_apply:
        parser.error("--apply requires --confirm-apply")
    if args.dry_run and args.confirm_apply:
        parser.error("--confirm-apply is only valid with --apply")
    database = Database(args.database_url)
    try:
        if args.apply:
            report = apply_backfill(
                database,
                before=args.before,
                limit=args.limit,
                call_code=args.call_code,
                term_code=args.term_code,
                operator=args.operator,
                environment=settings.environment,
            )
        else:
            report = dry_run_backfill(
                database,
                before=args.before,
                limit=args.limit,
                call_code=args.call_code,
                term_code=args.term_code,
            )
    except BackfillError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    finally:
        database.dispose()
    print(json.dumps(report, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
