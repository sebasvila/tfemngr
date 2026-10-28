"""Introduce enablement metadata for the person-centric account model.

Revision ID: 0009_user_management_model
Revises: 0008_mfa_policy
Create Date: 2026-10-28
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0009_user_management_model"
down_revision: str | None = "0008_mfa_policy"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _login_base(email: str, person_id: str) -> str:
    local = email.strip().lower().split("@", 1)[0]
    cleaned = re.sub(r"[^a-z0-9._-]+", "-", local).strip("-._")
    return (cleaned or f"user-{person_id[:8]}")[:110]


def _unique_login_id(base: str, existing: set[str]) -> str:
    candidate = base
    suffix = 2
    while candidate in existing:
        tail = f"-{suffix}"
        candidate = f"{base[: 120 - len(tail)]}{tail}"
        suffix += 1
    return candidate


def upgrade() -> None:
    op.add_column("auth_user", sa.Column("disabled_reason", sa.String(length=32), nullable=True))
    op.add_column(
        "auth_user",
        sa.Column("disabled_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "auth_user",
        sa.Column("access_expires_at", sa.DateTime(timezone=True), nullable=True),
    )

    connection = op.get_bind()
    now = datetime.now(UTC)
    connection.execute(
        sa.text(
            "UPDATE auth_user SET disabled_reason = 'ADMINISTRATIVE', "
            "disabled_at = updated_at WHERE status = 'DISABLED'"
        )
    )

    existing_logins = {
        str(value)
        for value in connection.execute(sa.text("SELECT login_id FROM auth_user")).scalars()
    }
    person_rows = connection.execute(
        sa.text(
            "SELECT p.id, p.email FROM person p "
            "LEFT JOIN auth_user u ON u.person_id = p.id "
            "LEFT JOIN external_person e ON e.person_id = p.id "
            "WHERE u.id IS NULL AND e.person_id IS NULL AND p.email IS NOT NULL"
        )
    ).all()
    for person_id, email in person_rows:
        base = _login_base(str(email), str(person_id))
        login_id = _unique_login_id(base, existing_logins)
        existing_logins.add(login_id)
        user_id = str(uuid4())
        connection.execute(
            sa.text(
                "INSERT INTO auth_user "
                "(id, person_id, login_id, locale, status, password_hash, "
                "must_change_password, mfa_enabled, failed_login_count, version, "
                "created_at, updated_at) "
                "VALUES (:id, :person_id, :login_id, :locale, 'PENDING_ACTIVATION', "
                "NULL, 0, 0, 0, 1, :now, :now)"
            ),
            {
                "id": user_id,
                "person_id": person_id,
                "login_id": login_id,
                "locale": "ca",
                "now": now,
            },
        )
        role_rows = connection.execute(
            sa.text(
                "SELECT 'PLAIN' AS role FROM teacher WHERE person_id = :person_id "
                "UNION ALL "
                "SELECT 'STUDENT' AS role FROM student WHERE person_id = :person_id"
            ),
            {"person_id": person_id},
        ).all()
        for row in role_rows:
            connection.execute(
                sa.text(
                    "INSERT INTO auth_role_assignment "
                    "(id, user_id, role, granted_by_id, granted_at) "
                    "VALUES (:id, :user_id, :role, NULL, :now)"
                ),
                {
                    "id": str(uuid4()),
                    "user_id": user_id,
                    "role": row.role,
                    "now": now,
                },
            )

    # Existing accounts with a teacher/student profile receive the automatic
    # workspace role as part of the same policy.
    linked_rows = connection.execute(
        sa.text(
            "SELECT u.id, 'PLAIN' AS role FROM auth_user u "
            "JOIN teacher t ON t.person_id = u.person_id "
            "UNION ALL "
            "SELECT u.id, 'STUDENT' AS role FROM auth_user u "
            "JOIN student s ON s.person_id = u.person_id"
        )
    ).all()
    for user_id, role in linked_rows:
        exists = connection.execute(
            sa.text("SELECT 1 FROM auth_role_assignment WHERE user_id = :user_id AND role = :role"),
            {"user_id": user_id, "role": role},
        ).first()
        if exists is None:
            connection.execute(
                sa.text(
                    "INSERT INTO auth_role_assignment "
                    "(id, user_id, role, granted_by_id, granted_at) "
                    "VALUES (:id, :user_id, :role, NULL, :now)"
                ),
                {
                    "id": str(uuid4()),
                    "user_id": user_id,
                    "role": role,
                    "now": now,
                },
            )


def downgrade() -> None:
    # Accounts and role assignments created by the backfill remain; removing
    # them could destroy access that administrators have since relied on.
    op.drop_column("auth_user", "access_expires_at")
    op.drop_column("auth_user", "disabled_at")
    op.drop_column("auth_user", "disabled_reason")
