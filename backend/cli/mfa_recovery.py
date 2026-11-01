"""Host-only break-glass MFA recovery for a lone superuser.

This command is not an HTTP endpoint and must never be exposed as one. It is a
last-resort incident procedure when the only active superuser has lost the
authenticator device. Normal MFA reset must be performed by another superuser
through the administration UI.
"""

from __future__ import annotations

import argparse
import getpass
import sys

from backend.config import settings
from backend.modules.identity import repository
from backend.modules.identity.break_glass import (
    BreakGlassMfaError,
    BreakGlassMfaPlan,
    inspect_break_glass_mfa,
    reset_mfa_break_glass,
)
from backend.platform.db import Database
from backend.platform.logging import configure_logging
from backend.platform.schema import SchemaMismatchError, require_current_schema


def _print_plan(plan: BreakGlassMfaPlan) -> None:
    print("Break-glass MFA recovery target")
    print(f"  Login ID:          {plan.login_id}")
    print(f"  Account:           {plan.display_name} ({plan.user_id})")
    print(f"  Account status:    {plan.status}")
    print(f"  MFA enabled:       {'yes' if plan.mfa_enabled else 'no'}")
    print(f"  Pending MFA key:   {'yes' if plan.mfa_secret_present else 'no'}")
    print(f"  MFA required:      {'yes' if plan.mfa_required else 'no'}")
    print(f"  Active sessions:   {plan.active_sessions}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Host-only MFA reset for the only active superuser. "
            "Use the administration UI whenever another superuser can reset MFA."
        )
    )
    parser.add_argument(
        "--login-id",
        required=True,
        help="Corporate login ID of the target superuser.",
    )
    parser.add_argument(
        "--reason",
        required=True,
        help="Incident/ticket reference and reason; stored in the audit event.",
    )
    parser.add_argument(
        "--confirm-login-id",
        default=None,
        help="Repeat the exact login ID to execute the reset. Omit for a dry run.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and print the recovery plan without changing state.",
    )
    arguments = parser.parse_args(argv)

    normalized_login = repository.normalize_login_id(arguments.login_id)
    confirmation = (
        repository.normalize_login_id(arguments.confirm_login_id)
        if arguments.confirm_login_id
        else None
    )
    if not arguments.dry_run:
        if confirmation is None:
            print(
                "Refusing to change state: pass --confirm-login-id with the same login ID "
                "after checking the dry run.",
                file=sys.stderr,
            )
            return 2
        if confirmation != normalized_login:
            print(
                "Refusing to change state: --confirm-login-id does not match --login-id.",
                file=sys.stderr,
            )
            return 2

    configure_logging(settings.log_level)
    database = Database(settings.database_url)
    try:
        require_current_schema(database)
        if arguments.dry_run:
            plan = inspect_break_glass_mfa(database, login_id=normalized_login)
            _print_plan(plan)
            print("DRY RUN: no account, session, or audit data was changed.")
            return 0

        result = reset_mfa_break_glass(
            database,
            login_id=normalized_login,
            reason=arguments.reason,
            operator=getpass.getuser(),
        )
        _print_plan(result.plan)
        print(f"Sessions revoked: {result.sessions_revoked}")
        print(f"Audit event: {result.audit_event_id}")
        print(
            "MFA material was cleared. MFA remains required; the next sign-in must "
            "complete the MFA setup flow with a new authenticator."
        )
        return 0
    except BreakGlassMfaError as exc:
        print(f"Break-glass MFA recovery refused: {exc}", file=sys.stderr)
        return 2
    except SchemaMismatchError as exc:
        print(f"Break-glass MFA recovery stopped: {exc}", file=sys.stderr)
        return 2
    finally:
        database.dispose()


if __name__ == "__main__":
    raise SystemExit(main())
