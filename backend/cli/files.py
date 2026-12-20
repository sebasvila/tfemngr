"""Operational CLI for submission file storage status, verification, and cleanup."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from backend.config import settings
from backend.modules.submissions.cleanup import (
    prune_submission_storage,
    submission_storage_status,
    verify_submission_storage,
)
from backend.modules.submissions.storage import LocalContentAddressedStorage
from backend.platform.db import Database
from backend.platform.logging import configure_logging


def _add_common_options(parser: argparse.ArgumentParser, *, suppress_defaults: bool) -> None:
    default_database = argparse.SUPPRESS if suppress_defaults else settings.database_url
    default_files = argparse.SUPPRESS if suppress_defaults else settings.files_root
    parser.add_argument("--database-url", default=default_database)
    parser.add_argument(
        "--files-root",
        "--files",
        dest="files_root",
        default=default_files,
    )


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="OficinaTFE submission files")
    _add_common_options(parser, suppress_defaults=False)
    subparsers = parser.add_subparsers(dest="command", required=True)
    for name in ("status", "verify", "cleanup"):
        command = subparsers.add_parser(name)
        _add_common_options(command, suppress_defaults=True)
        if name == "cleanup":
            command.add_argument(
                "--apply",
                action="store_true",
                help="Apply cleanup; without this flag cleanup is a dry run.",
            )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the submission files CLI."""

    configure_logging(settings.log_level)
    args = _parser().parse_args(argv)
    database_url = getattr(args, "database_url", settings.database_url)
    files_root = getattr(args, "files_root", settings.files_root)
    effective_settings = settings.model_copy(update={"files_root": files_root})
    storage = LocalContentAddressedStorage(files_root)
    database = Database(database_url)
    try:
        if args.command == "status":
            status_report = submission_storage_status(
                database,
                effective_settings,
                storage=storage,
            )
            print(json.dumps(status_report, ensure_ascii=False, sort_keys=True, default=str))
            return 0
        if args.command == "verify":
            verify_report = verify_submission_storage(
                database,
                effective_settings,
                storage=storage,
            )
            print(
                json.dumps(
                    verify_report.as_dict(),
                    ensure_ascii=False,
                    sort_keys=True,
                    default=str,
                )
            )
            return 0 if verify_report.ok else 1
        if args.command == "cleanup":
            summary = prune_submission_storage(
                database,
                effective_settings,
                storage=storage,
                apply=args.apply,
            )
            cleanup_report = {
                "mode": "apply" if args.apply else "dry-run",
                "temp_candidates": summary.temp_candidates,
                "orphan_candidates": summary.orphan_candidates,
                "temp_removed": summary.temp_removed,
                "orphan_removed": summary.orphan_removed,
                "temp_total_eligible": summary.temp_total_eligible,
                "orphan_total_eligible": summary.orphan_total_eligible,
                "removed": summary.total,
            }
            print(
                json.dumps(
                    cleanup_report,
                    ensure_ascii=False,
                    sort_keys=True,
                    default=str,
                )
            )
            return 0
    except Exception as exc:
        print(f"submission file operation failed: {exc}", file=sys.stderr)
        return 2
    finally:
        database.dispose()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
