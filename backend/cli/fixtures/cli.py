"""CLI for the P2.9 human fixture tool."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from sqlalchemy import select

from backend.cli.fixtures.context import FixtureError, build_context
from backend.cli.fixtures.levels import apply_levels
from backend.cli.fixtures.manifest import load_manifest
from backend.cli.fixtures.scenarios import apply_scenario
from backend.cli.fixtures.specs import MFA_LOGINS, PASSWORD, PERSONAS, anchor_today
from backend.cli.fixtures.verify import run_checks, status_lines
from backend.cli.fixtures.workflows import SCENARIO_REGISTRY
from backend.config import Settings, settings
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.models import User
from backend.platform.crypto import decrypt_text
from backend.platform.db import Database
from backend.platform.schema import require_current_schema


def _guard(active: Settings) -> None:
    if active.environment not in {"development", "test"}:
        raise FixtureError(
            "The human fixture tool is restricted to development and test environments; "
            f"current environment is {active.environment!r}."
        )


def _anchor(value: str | None, active: Settings) -> date:
    if value is None:
        return anchor_today(active.timezone)
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise FixtureError("--anchor must be an ISO date, for example 2026-11-21.") from exc


def _print_accounts(database: Database, active: Settings) -> None:
    print(f"Shared password: {PASSWORD}")
    print()
    print("login        password        roles                          locale  MFA")
    print("-" * 84)
    with database.read_session() as session:
        for persona in PERSONAS:
            if persona.external_organisation is not None:
                print(f"{persona.login_id:<12} {persona.email:<28} external (no account)")
                continue
            user = session.scalar(select(User).where(User.login_id == persona.login_id))
            if user is None:
                print(f"{persona.login_id:<12} (missing)")
                continue
            roles = ", ".join(
                sorted(role.value for role in identity_repository.roles_for_user(session, user.id))
            )
            mfa = "disabled"
            if user.mfa_enabled and user.mfa_secret_encrypted:
                mfa = decrypt_text(
                    user.mfa_secret_encrypted,
                    secret_key=active.secret_key.get_secret_value(),
                )
            print(f"{user.login_id:<12} {PASSWORD:<15} {roles:<30} {user.locale:<7} {mfa}")
    print()
    print("MFA is required for: " + ", ".join(sorted(MFA_LOGINS)))


def _apply(args: argparse.Namespace, database: Database, active: Settings) -> int:
    anchor = _anchor(args.anchor, active)
    if args.scenario is None and args.level is None:
        raise FixtureError("Choose --level or --scenario.")
    if args.dry_run:
        target = (
            f"scenario {args.scenario}" if args.scenario is not None else f"levels 0–{args.level}"
        )
        print(f"Dry run: would apply {target} with anchor {anchor.isoformat()}.")
        return 0
    context = build_context(
        database,
        active,
        actor_login=args.actor_login,
        anchor=anchor,
    )
    ids: dict[str, str] = {}
    if args.level is not None:
        ids.update(apply_levels(context, args.level))
    if args.scenario is not None:
        ids.update(apply_scenario(context, args.scenario))
    manifest = load_manifest(active)
    target = f"scenario {args.scenario}" if args.scenario is not None else f"levels 0–{args.level}"
    if args.json:
        print(
            json.dumps(
                {"anchor": anchor.isoformat(), "levels": manifest.levels, "ids": ids},
                indent=2,
            )
        )
    else:
        print(f"Applied {target} with anchor {anchor.isoformat()}.")
        print(f"Manifest: {Path(active.runtime_dir) / 'fixtures' / 'manifest.json'}")
        print("Accounts: run `python -m backend.cli.fixtures accounts`.")
    return 0


def _status(args: argparse.Namespace, database: Database, active: Settings) -> int:
    context = build_context(
        database,
        active,
        actor_login=args.actor_login,
        anchor=_anchor(args.anchor, active),
    )
    lines = status_lines(context)
    if args.json:
        print(json.dumps({"lines": lines}, indent=2))
    else:
        print("\n".join(lines))
    return 0


def _verify(args: argparse.Namespace, database: Database, active: Settings) -> int:
    context = build_context(
        database,
        active,
        actor_login=args.actor_login,
        anchor=_anchor(args.anchor, active),
    )
    results = run_checks(context)
    failed = [result for result in results if not result.ok]
    if args.json:
        print(
            json.dumps(
                [
                    {"name": result.name, "ok": result.ok, "detail": result.detail}
                    for result in results
                ],
                indent=2,
            )
        )
    else:
        for result in results:
            marker = "ok  " if result.ok else "FAIL"
            suffix = f" {result.detail}" if result.detail else ""
            print(f"{marker} {result.name}{suffix}")
        print(f"\n{len(results) - len(failed)}/{len(results)} checks passed.")
    return 1 if failed else 0


def _accounts(args: argparse.Namespace, database: Database, active: Settings) -> int:
    del args
    _print_accounts(database, active)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    apply_parser = subparsers.add_parser("apply", help="Apply fixture levels or a scenario")
    target = apply_parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--level", type=int, choices=(0, 1, 2))
    target.add_argument(
        "--scenario",
        choices=("ordinary-single", *sorted(SCENARIO_REGISTRY)),
    )
    apply_parser.add_argument("--anchor", help="ISO date used as the fixture anchor")
    apply_parser.add_argument("--actor-login", default="admin")
    apply_parser.add_argument("--dry-run", action="store_true")
    apply_parser.add_argument("--json", action="store_true")
    apply_parser.set_defaults(handler=_apply)

    status_parser = subparsers.add_parser("status", help="Show fixture status and checks")
    status_parser.add_argument("--anchor", help="ISO date used as the fixture anchor")
    status_parser.add_argument("--actor-login", default="admin")
    status_parser.add_argument("--json", action="store_true")
    status_parser.set_defaults(handler=_status)

    verify_parser = subparsers.add_parser("verify", help="Verify the fixture catalogue")
    verify_parser.add_argument("--anchor", help="ISO date used as the fixture anchor")
    verify_parser.add_argument("--actor-login", default="admin")
    verify_parser.add_argument("--json", action="store_true")
    verify_parser.set_defaults(handler=_verify)

    accounts_parser = subparsers.add_parser("accounts", help="Print fixture accounts")
    accounts_parser.set_defaults(handler=_accounts)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        _guard(settings)
    except FixtureError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    database = Database(settings.database_url)
    try:
        require_current_schema(database)
        return int(args.handler(args, database, settings))
    except FixtureError as exc:
        print(f"Fixture error: {exc}", file=sys.stderr)
        return 2
    finally:
        database.dispose()
