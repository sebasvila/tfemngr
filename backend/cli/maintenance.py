"""Retention CLI for expired sessions and single-use account tokens."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence

from backend.config import settings
from backend.modules.identity.retention import prune_auth_retention
from backend.modules.registrar.import_service import prune_abandoned_import_files
from backend.platform.db import Database
from backend.platform.logging import configure_logging

logger = logging.getLogger(__name__)


def _positive_days(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("retention days must be at least 1")
    return parsed


def _positive_hours(value: str) -> int:
    parsed = int(value)
    if parsed < 1:
        raise argparse.ArgumentTypeError("import hours must be at least 1")
    return parsed


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OficinaTFE maintenance")
    parser.add_argument("--database-url", default=settings.database_url)
    parser.add_argument(
        "--session-days",
        type=_positive_days,
        default=settings.session_retention_days,
        help="Delete sessions expired or revoked longer than this many days ago.",
    )
    parser.add_argument(
        "--token-days",
        type=_positive_days,
        default=settings.token_retention_days,
        help="Delete tokens expired or used longer than this many days ago.",
    )
    parser.add_argument(
        "--import-hours",
        type=_positive_hours,
        default=24,
        help="Discard validated import batches older than this many hours.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the authentication retention pass."""

    configure_logging(settings.log_level)
    args = _parser().parse_args(argv)
    database = Database(args.database_url)
    try:
        summary = prune_auth_retention(
            database,
            session_retention_days=args.session_days,
            token_retention_days=args.token_days,
        )
        imports = prune_abandoned_import_files(database, hours=args.import_hours)
    finally:
        database.dispose()
    logger.info(
        "maintenance records pruned",
        extra={
            "sessions": summary.sessions,
            "tokens": summary.tokens,
            "imports": imports,
            "total": summary.total + imports,
        },
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
