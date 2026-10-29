"""Print a development-only inventory of populated accounts.

This command deliberately prints account metadata, not password hashes or
recoverable credentials. Use the application's first-login flow or a
superuser temporary password when a password is missing.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from backend.config import settings
from backend.modules.identity.models import RoleAssignment, User, UserStatus
from backend.modules.identity.passwords import verify_password
from backend.modules.people.models import Person
from backend.platform.db import Database
from backend.platform.schema import require_current_schema
from backend.shared.time import as_utc

# These are the synthetic credentials intentionally used by the local bootstrap,
# seed, and E2E workflows. The database stores only password hashes, so the
# inventory can display a password only when one of these known candidates
# matches the stored hash.
KNOWN_DEV_PASSWORDS: dict[str, tuple[str, ...]] = {
    "admin": (
        "Smoke-Initial-2026!Aa",
        "Smoke-Final-2026!Bb",
        "Initial-Horse-Battery-9",
        "Second-Horse-Battery-10",
    ),
    "clerk.e2e": ("Clerk-Smoke-2026!Aa", "Clerk-Horse-Battery-11"),
    "teacher.e2e": ("Teacher-Smoke-2026!Aa", "Plain-Horse-Battery-12"),
}


def _password_display(user: User) -> str:
    if not user.password_hash:
        return "(none)"
    for candidate in KNOWN_DEV_PASSWORDS.get(user.login_id, ()):
        if verify_password(candidate, user.password_hash):
            return candidate
    return "(set; unknown)"


@dataclass(frozen=True)
class AccountRow:
    login_id: str
    email: str
    status: str
    password: str
    mfa_enabled: bool
    roles: str
    relationship: str
    last_login_at: str | None
    disabled_reason: str | None


def _relationship(person: Person | None) -> str:
    if person is None:
        return "—"
    relationships: list[str] = []
    if person.teacher is not None:
        relationships.append("Teacher")
    if person.student is not None:
        relationships.append("Student")
    if person.external_person is not None:
        relationships.append("External")
    return ", ".join(relationships) if relationships else "Staff"


def _status(user: User) -> str:
    if user.status == UserStatus.DISABLED.value:
        return "disabled"
    if user.status == UserStatus.PENDING_ACTIVATION.value or not user.password_hash:
        return "first-login"
    if user.must_change_password:
        return "password-change"
    return "active"


def _last_login(value: datetime | None) -> str | None:
    if value is None:
        return None
    return as_utc(value).strftime("%Y-%m-%d %H:%M")


def load_rows(database: Database) -> list[AccountRow]:
    with database.read_session() as session:
        users = list(
            session.scalars(
                select(User).options(selectinload(User.person)).order_by(User.login_id)
            ).all()
        )
        roles_by_user: dict[str, list[str]] = {}
        for user_id, role in session.execute(
            select(RoleAssignment.user_id, RoleAssignment.role).order_by(RoleAssignment.role)
        ).all():
            roles_by_user.setdefault(user_id, []).append(role)
        return [
            AccountRow(
                login_id=user.login_id,
                email=user.email,
                status=_status(user),
                password=_password_display(user),
                mfa_enabled=user.mfa_enabled,
                roles=", ".join(roles_by_user.get(user.id, [])) or "—",
                relationship=_relationship(user.person),
                last_login_at=_last_login(user.last_login_at),
                disabled_reason=user.disabled_reason,
            )
            for user in users
        ]


def _print_table(rows: list[AccountRow]) -> None:
    if not rows:
        print("No accounts are provisioned.")
        return
    headers = (
        "login_id",
        "email",
        "status",
        "password",
        "mfa",
        "roles",
        "relationship",
        "last_login",
        "disabled_reason",
    )
    values = [
        (
            row.login_id,
            row.email,
            row.status,
            row.password,
            "yes" if row.mfa_enabled else "no",
            row.roles,
            row.relationship,
            row.last_login_at or "—",
            row.disabled_reason or "—",
        )
        for row in rows
    ]
    widths = [len(header) for header in headers]
    for value_row in values:
        for index, value in enumerate(value_row):
            widths[index] = max(widths[index], len(value))
    print("".join(f"{header:<{widths[index]}}  " for index, header in enumerate(headers)))
    print("".join(f"{'-' * width}  " for width in widths))
    for value_row in values:
        print("".join(f"{value:<{widths[index]}}  " for index, value in enumerate(value_row)))
    print()
    print("First login or forgotten password: http://localhost:8080/forgot-password")
    print("Local email inbox: http://localhost:8025")
    print(
        "Only known synthetic development passwords are shown. Custom passwords "
        "appear as (set; unknown); password hashes are never printed."
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit machine-readable JSON instead of a table",
    )
    args = parser.parse_args(argv)

    if settings.environment not in {"development", "test"}:
        print("dev-accounts is restricted to development and test environments.", file=sys.stderr)
        return 2

    database = Database(settings.database_url)
    try:
        require_current_schema(database)
        rows = load_rows(database)
        if args.json:
            print(json.dumps([asdict(row) for row in rows], indent=2))
        else:
            _print_table(rows)
    finally:
        database.dispose()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
