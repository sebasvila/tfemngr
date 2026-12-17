"""CLI for the dedicated realistic-volume fixture profile."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from typing import Any

from sqlalchemy import select

from backend.cli.volume.builder import (
    VolumeError,
    _persona_accounts,
    apply_volume,
)
from backend.cli.volume.manifest import (
    load_volume_manifest,
    volume_manifest_path,
)
from backend.cli.volume.specs import (
    DEFAULT_SEED,
    MAX_SCALE,
    PASSWORD,
    VolumeSpec,
    anchor_today,
)
from backend.cli.volume.verify import run_volume_checks
from backend.config import Settings, settings
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.models import User
from backend.modules.people.models import Person
from backend.platform.crypto import decrypt_text
from backend.platform.db import Database
from backend.platform.schema import require_current_schema


def _guard(active: Settings) -> None:
    if active.environment not in {"development", "test"}:
        raise VolumeError(
            "The volume fixture is restricted to development and test environments; "
            f"current environment is {active.environment!r}."
        )


def _parse_anchor(value: str | None, active: Settings) -> date:
    if value is None:
        return anchor_today(active.timezone)
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise VolumeError("--anchor must be an ISO date, for example 2026-12-17.") from exc


def _manifest_spec(active: Settings) -> tuple[VolumeSpec, Any]:
    manifest = load_volume_manifest(active)
    if not manifest.anchor:
        raise VolumeError("No volume fixture manifest exists. Run `make volume-up` first.")
    try:
        anchor = date.fromisoformat(manifest.anchor)
    except ValueError as exc:
        raise VolumeError("The volume manifest has an invalid anchor date.") from exc
    return VolumeSpec(anchor=anchor, seed=manifest.seed, scale=manifest.scale), manifest


def _apply(args: argparse.Namespace, database: Database, active: Settings) -> int:
    anchor = _parse_anchor(args.anchor, active)
    if args.scale < 1 or args.scale > MAX_SCALE:
        raise VolumeError(f"--scale must be between 1 and {MAX_SCALE}.")
    manifest = apply_volume(
        database,
        active,
        anchor=anchor,
        seed=args.seed,
        scale=args.scale,
        dry_run=args.dry_run,
    )
    if args.dry_run:
        if args.json:
            print(
                json.dumps(
                    {
                        "dry_run": True,
                        "anchor": manifest.anchor,
                        "seed": manifest.seed,
                        "scale": manifest.scale,
                        "summary": manifest.summary,
                    },
                    indent=2,
                )
            )
        else:
            print(
                f"Dry run: would apply the volume fixture with anchor {manifest.anchor}, "
                f"seed {manifest.seed}, scale {manifest.scale}."
            )
            for key, value in sorted(manifest.summary.items()):
                print(f"  {key}: {value}")
        return 0
    if args.json:
        print(
            json.dumps(
                {
                    "anchor": manifest.anchor,
                    "seed": manifest.seed,
                    "scale": manifest.scale,
                    "schema_head": manifest.schema_head,
                    "summary": manifest.summary,
                    "ids": manifest.ids,
                },
                indent=2,
            )
        )
    else:
        print(
            f"Applied volume fixture with anchor {manifest.anchor}, seed {manifest.seed}, "
            f"scale {manifest.scale}."
        )
        for key, value in sorted(manifest.summary.items()):
            print(f"  {key}: {value}")
        print(f"Manifest: {volume_manifest_path(active)}")
        print("Accounts: run `python -m backend.cli.volume accounts`.")
    return 0


def _status(args: argparse.Namespace, database: Database, active: Settings) -> int:
    del database
    _spec, manifest = _manifest_spec(active)
    if args.json:
        print(
            json.dumps(
                {
                    "anchor": manifest.anchor,
                    "seed": manifest.seed,
                    "scale": manifest.scale,
                    "schema_head": manifest.schema_head,
                    "summary": manifest.summary,
                    "ids": manifest.ids,
                    "manifest": str(volume_manifest_path(active)),
                },
                indent=2,
            )
        )
    else:
        print(f"Volume fixture manifest: {volume_manifest_path(active)}")
        print(f"Anchor: {manifest.anchor}  Seed: {manifest.seed}  Scale: {manifest.scale}")
        print(f"Schema head: {manifest.schema_head or 'unknown'}")
        for key, value in sorted(manifest.summary.items()):
            print(f"  {key}: {value}")
    return 0


def _verify(args: argparse.Namespace, database: Database, active: Settings) -> int:
    spec, manifest = _manifest_spec(active)
    results = run_volume_checks(database, active, spec, manifest)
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


def _print_accounts(database: Database, active: Settings) -> None:
    spec, _manifest = _manifest_spec(active)
    print(f"Shared password: {PASSWORD}")
    print()
    print("login          roles                          locale  MFA")
    print("-" * 78)
    with database.read_session() as session:
        for account in sorted(_persona_accounts(spec), key=lambda item: item.login_id):
            user = session.scalar(select(User).where(User.login_id == account.login_id))
            if user is None:
                print(f"{account.login_id:<14} (missing)")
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
            print(f"{user.login_id:<14} {roles:<30} {user.locale:<7} {mfa}")
            person = session.scalar(select(Person).where(Person.id == user.person_id))
            if person is not None:
                print(f"{'':<14} {person.display_name} <{person.email}>")
    print()
    print("MFA is mandatory for voladmin and volclerkadmin.")


def _accounts(args: argparse.Namespace, database: Database, active: Settings) -> int:
    del args
    _print_accounts(database, active)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    apply_parser = subparsers.add_parser("apply", help="Apply the realistic volume fixture")
    apply_parser.add_argument("--anchor", help="ISO date used as the academic anchor")
    apply_parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    apply_parser.add_argument("--scale", type=int, default=1)
    apply_parser.add_argument("--dry-run", action="store_true")
    apply_parser.add_argument("--json", action="store_true")
    apply_parser.set_defaults(handler=_apply)

    status_parser = subparsers.add_parser("status", help="Show the volume manifest summary")
    status_parser.add_argument("--json", action="store_true")
    status_parser.set_defaults(handler=_status)

    verify_parser = subparsers.add_parser("verify", help="Verify volume fixture invariants")
    verify_parser.add_argument("--json", action="store_true")
    verify_parser.set_defaults(handler=_verify)

    accounts_parser = subparsers.add_parser("accounts", help="Print volume walk accounts")
    accounts_parser.set_defaults(handler=_accounts)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        _guard(settings)
    except VolumeError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    database = Database(settings.database_url)
    try:
        require_current_schema(database)
        return int(args.handler(args, database, settings))
    except VolumeError as exc:
        print(f"Volume fixture error: {exc}", file=sys.stderr)
        return 2
    finally:
        database.dispose()
