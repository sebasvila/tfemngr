"""Rename the teaching role from PLAIN to TEACHER.

Revision ID: 0010_teacher_role_name
Revises: 0009_user_management_model
Create Date: 2026-10-29
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0010_teacher_role_name"
down_revision: str | None = "0009_user_management_model"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD_ROLES = (
    "SUPERUSER",
    "CLERK_ADMIN",
    "CLERK_PLAIN",
    "VICEDEAN",
    "PLAIN",
    "DEGREE_COORDINATOR",
    "STUDENT",
)
_NEW_ROLES = (
    "SUPERUSER",
    "CLERK_ADMIN",
    "CLERK_PLAIN",
    "VICEDEAN",
    "TEACHER",
    "DEGREE_COORDINATOR",
    "STUDENT",
)


def _role_check(values: Sequence[str]) -> str:
    quoted = ", ".join(f"'{value}'" for value in values)
    return f"role IN ({quoted})"


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def _drop_role_check() -> None:
    if _sqlite():
        with op.batch_alter_table("auth_role_assignment", recreate="always") as batch:
            batch.drop_constraint("ck_auth_role_assignment_role", type_="check")
    else:
        op.drop_constraint(
            "ck_auth_role_assignment_role",
            "auth_role_assignment",
            type_="check",
        )


def _create_role_check(values: Sequence[str]) -> None:
    if _sqlite():
        with op.batch_alter_table("auth_role_assignment", recreate="always") as batch:
            batch.create_check_constraint(
                "ck_auth_role_assignment_role",
                _role_check(values),
            )
    else:
        op.create_check_constraint(
            "ck_auth_role_assignment_role",
            "auth_role_assignment",
            _role_check(values),
        )


def upgrade() -> None:
    _drop_role_check()
    op.execute("UPDATE auth_role_assignment SET role = 'TEACHER' WHERE role = 'PLAIN'")
    _create_role_check(_NEW_ROLES)


def downgrade() -> None:
    _drop_role_check()
    op.execute("UPDATE auth_role_assignment SET role = 'PLAIN' WHERE role = 'TEACHER'")
    _create_role_check(_OLD_ROLES)
