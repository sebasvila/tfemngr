"""Introduce explicit Staff profiles and profile-backed effective roles.

Revision ID: 0011_user_profiles
Revises: 0010_teacher_role_name
Create Date: 2026-10-30
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import uuid4

import sqlalchemy as sa
from alembic import op

revision: str = "0011_user_profiles"
down_revision: str | None = "0010_teacher_role_name"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OPTIONAL_ROLES = (
    "SUPERUSER",
    "CLERK_ADMIN",
    "VICEDEAN",
    "DEGREE_COORDINATOR",
)
_STAFF_ROLES = ("SUPERUSER", "CLERK_ADMIN", "CLERK_PLAIN")
_TEACHER_ROLES = ("TEACHER", "VICEDEAN", "DEGREE_COORDINATOR")
_STATUS_VALUES = ("ACTIVE", "DISABLED")
_ACCOUNT_STATUS_VALUES = ("PENDING_FIRST_LOGIN", "ACTIVE", "DISABLED")


def _check(values: Sequence[str], column: str) -> str:
    quoted = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({quoted})"


def _login_base(email: str, person_id: str) -> str:
    local = email.strip().lower().split("@", 1)[0]
    cleaned = re.sub(r"[^a-z0-9._-]+", "-", local).strip("-._")
    return (cleaned or f"user-{person_id[:8]}")[:110]


def _unique_login(base: str, existing: set[str]) -> str:
    candidate = base
    suffix = 2
    while candidate in existing:
        tail = f"-{suffix}"
        candidate = f"{base[: 120 - len(tail)]}{tail}"
        suffix += 1
    existing.add(candidate)
    return candidate


def _scalar(connection: sa.Connection, statement: str, **params: object) -> int:
    return int(connection.execute(sa.text(statement), params).scalar_one() or 0)


def _preflight(connection: sa.Connection) -> None:
    problems: list[str] = []
    if _scalar(connection, "SELECT count(*) FROM person WHERE email IS NULL OR trim(email) = ''"):
        problems.append("persons without an email address")
    if _scalar(
        connection,
        "SELECT count(*) FROM external_person "
        "WHERE organisation IS NULL OR trim(organisation) = ''",
    ):
        problems.append("external profiles without an organisation")
    if _scalar(
        connection,
        "SELECT count(*) FROM person p JOIN auth_user u ON u.person_id = p.id "
        "JOIN external_person e ON e.person_id = p.id",
    ):
        problems.append("external persons that still have accounts")
    if _scalar(
        connection,
        "SELECT count(*) FROM person p "
        "WHERE EXISTS (SELECT 1 FROM external_person e WHERE e.person_id = p.id) "
        "AND (EXISTS (SELECT 1 FROM teacher t WHERE t.person_id = p.id) "
        "OR EXISTS (SELECT 1 FROM student st WHERE st.person_id = p.id))",
    ):
        problems.append("persons with an External profile and another profile")
    if _scalar(
        connection,
        "SELECT count(*) FROM auth_user u "
        "JOIN auth_role_assignment r ON r.user_id = u.id "
        "WHERE r.role = 'SUPERUSER' AND EXISTS "
        "(SELECT 1 FROM auth_role_assignment x WHERE x.user_id = u.id AND x.role = 'CLERK_ADMIN')",
    ):
        problems.append("staff profiles with both SUPERUSER and CLERK_ADMIN")
    if _scalar(
        connection,
        "SELECT count(*) FROM auth_user u "
        "JOIN auth_role_assignment r ON r.user_id = u.id "
        "WHERE r.role = 'VICEDEAN' AND EXISTS "
        "(SELECT 1 FROM auth_role_assignment x WHERE x.user_id = u.id "
        "AND x.role = 'DEGREE_COORDINATOR')",
    ):
        problems.append("teacher profiles with both VICEDEAN and DEGREE_COORDINATOR")
    if _scalar(
        connection,
        "SELECT count(*) FROM auth_user u "
        "JOIN auth_role_assignment r ON r.user_id = u.id "
        "WHERE r.role = 'DEGREE_COORDINATOR' "
        "AND NOT EXISTS (SELECT 1 FROM auth_role_assignment_scope s "
        "WHERE s.assignment_id = r.id)",
    ):
        problems.append("degree coordinators without degree scopes")
    if problems:
        raise RuntimeError(
            "0011_user_profiles preflight failed: "
            + "; ".join(problems)
            + ". Repair the data or apply an explicit remediation before migrating."
        )


def _create_missing_profiles(connection: sa.Connection, now: datetime) -> None:
    staff_rows = connection.execute(
        sa.text(
            "SELECT DISTINCT u.person_id FROM auth_user u "
            "JOIN auth_role_assignment r ON r.user_id = u.id "
            "WHERE r.role IN ('SUPERUSER', 'CLERK_ADMIN', 'CLERK_PLAIN') "
            "AND NOT EXISTS (SELECT 1 FROM staff s WHERE s.person_id = u.person_id)"
        )
    ).scalars()
    for person_id in staff_rows:
        connection.execute(
            sa.text(
                "INSERT INTO staff "
                "(id, person_id, position, organisational_unit, employee_id, status, "
                "version, created_at, updated_at) "
                "VALUES (:id, :person_id, NULL, NULL, NULL, 'ACTIVE', 1, :now, :now)"
            ),
            {"id": str(uuid4()), "person_id": person_id, "now": now},
        )

    teacher_rows = connection.execute(
        sa.text(
            "SELECT DISTINCT u.person_id FROM auth_user u "
            "JOIN auth_role_assignment r ON r.user_id = u.id "
            "WHERE r.role IN ('TEACHER', 'VICEDEAN', 'DEGREE_COORDINATOR') "
            "AND NOT EXISTS (SELECT 1 FROM teacher t WHERE t.person_id = u.person_id)"
        )
    ).scalars()
    for person_id in teacher_rows:
        connection.execute(
            sa.text(
                "INSERT INTO teacher "
                "(id, person_id, department, employee_id, full_time, status, version, "
                "created_at, updated_at) "
                "VALUES (:id, :person_id, NULL, NULL, 1, 'ACTIVE', 1, :now, :now)"
            ),
            {"id": str(uuid4()), "person_id": person_id, "now": now},
        )

    # Accounts created by the old account-only administration screen have no
    # profile. They are explicit Staff records after this migration.
    fallback_rows = connection.execute(
        sa.text(
            "SELECT u.person_id FROM auth_user u "
            "WHERE NOT EXISTS (SELECT 1 FROM staff s WHERE s.person_id = u.person_id) "
            "AND NOT EXISTS (SELECT 1 FROM teacher t WHERE t.person_id = u.person_id) "
            "AND NOT EXISTS (SELECT 1 FROM student st WHERE st.person_id = u.person_id)"
        )
    ).scalars()
    for person_id in fallback_rows:
        connection.execute(
            sa.text(
                "INSERT INTO staff "
                "(id, person_id, position, organisational_unit, employee_id, status, "
                "version, created_at, updated_at) "
                "VALUES (:id, :person_id, NULL, NULL, NULL, 'ACTIVE', 1, :now, :now)"
            ),
            {"id": str(uuid4()), "person_id": person_id, "now": now},
        )


def _create_missing_accounts(connection: sa.Connection, now: datetime) -> None:
    existing_logins = {
        str(value)
        for value in connection.execute(sa.text("SELECT login_id FROM auth_user")).scalars()
    }
    rows = connection.execute(
        sa.text(
            "SELECT p.id, p.email FROM person p "
            "WHERE NOT EXISTS (SELECT 1 FROM auth_user u WHERE u.person_id = p.id) "
            "AND EXISTS ("
            "  SELECT 1 FROM staff s WHERE s.person_id = p.id "
            "  UNION ALL SELECT 1 FROM teacher t WHERE t.person_id = p.id "
            "  UNION ALL SELECT 1 FROM student st WHERE st.person_id = p.id"
            ")"
        )
    ).all()
    for person_id, email in rows:
        login_id = _unique_login(_login_base(str(email), str(person_id)), existing_logins)
        connection.execute(
            sa.text(
                "INSERT INTO auth_user "
                "(id, person_id, login_id, locale, status, password_hash, "
                "must_change_password, mfa_enabled, failed_login_count, version, "
                "created_at, updated_at) "
                "VALUES (:id, :person_id, :login_id, 'ca', 'PENDING_FIRST_LOGIN', "
                "NULL, 0, 0, 0, 1, :now, :now)"
            ),
            {
                "id": str(uuid4()),
                "person_id": person_id,
                "login_id": login_id,
                "now": now,
            },
        )


def _validate_profileless_accounts(connection: sa.Connection) -> None:
    count = _scalar(
        connection,
        "SELECT count(*) FROM auth_user u "
        "WHERE NOT EXISTS (SELECT 1 FROM staff s WHERE s.person_id = u.person_id) "
        "AND NOT EXISTS (SELECT 1 FROM teacher t WHERE t.person_id = u.person_id) "
        "AND NOT EXISTS (SELECT 1 FROM student st WHERE st.person_id = u.person_id)",
    )
    if count:
        raise RuntimeError(
            "0011_user_profiles preflight failed: "
            f"{count} account(s) have no internal profile. Classify them explicitly."
        )


def _migrate_roles(connection: sa.Connection) -> None:
    connection.execute(
        sa.text(
            "UPDATE auth_role_assignment SET profile_type = CASE "
            "WHEN role IN ('SUPERUSER', 'CLERK_ADMIN') THEN 'STAFF' "
            "WHEN role IN ('VICEDEAN', 'DEGREE_COORDINATOR') THEN 'TEACHER' "
            "ELSE profile_type END"
        )
    )
    connection.execute(
        sa.text(
            "DELETE FROM auth_role_assignment WHERE role NOT IN ('SUPERUSER', 'CLERK_ADMIN', "
            "'VICEDEAN', 'DEGREE_COORDINATOR')"
        )
    )
    connection.execute(sa.text("DELETE FROM auth_role_assignment WHERE profile_type IS NULL"))
    connection.execute(
        sa.text("UPDATE auth_role_assignment SET profile_type = 'STAFF' WHERE role = 'SUPERUSER'")
    )
    connection.execute(
        sa.text("UPDATE auth_role_assignment SET profile_type = 'STAFF' WHERE role = 'CLERK_ADMIN'")
    )
    connection.execute(
        sa.text("UPDATE auth_role_assignment SET profile_type = 'TEACHER' WHERE role = 'VICEDEAN'")
    )
    connection.execute(
        sa.text(
            "UPDATE auth_role_assignment SET profile_type = 'TEACHER' "
            "WHERE role = 'DEGREE_COORDINATOR'"
        )
    )


def upgrade() -> None:
    connection = op.get_bind()
    now = datetime.now(UTC)
    _preflight(connection)

    op.create_table(
        "staff",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("person_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.String(length=120), nullable=True),
        sa.Column("organisational_unit", sa.String(length=160), nullable=True),
        sa.Column("employee_id", sa.String(length=80), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False, server_default="ACTIVE"),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["person_id"], ["person.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("person_id", name="uq_staff_person_id"),
        sa.UniqueConstraint("employee_id", name="uq_staff_employee_id"),
        sa.CheckConstraint(_check(_STATUS_VALUES, "status"), name="ck_staff_status"),
        sa.CheckConstraint("version >= 1", name="ck_staff_version"),
    )
    op.create_index("ix_staff_person_id", "staff", ["person_id"], unique=False)

    with op.batch_alter_table("teacher") as batch_op:
        batch_op.add_column(sa.Column("department", sa.String(length=160), nullable=True))
        batch_op.add_column(sa.Column("employee_id", sa.String(length=80), nullable=True))
        batch_op.create_unique_constraint("uq_teacher_employee_id", ["employee_id"])

    with op.batch_alter_table("student") as batch_op:
        batch_op.alter_column(
            "registrar_user_id",
            existing_type=sa.String(length=80),
            nullable=True,
        )

    _create_missing_profiles(connection, now)
    _create_missing_accounts(connection, now)
    _validate_profileless_accounts(connection)

    with op.batch_alter_table("auth_role_assignment") as batch_op:
        batch_op.add_column(sa.Column("profile_type", sa.String(length=16), nullable=True))
        batch_op.drop_constraint("uq_auth_role_assignment_user_role", type_="unique")

    _migrate_roles(connection)
    with op.batch_alter_table("auth_role_assignment") as batch_op:
        batch_op.create_unique_constraint(
            "uq_auth_role_assignment_user_profile_role",
            ["user_id", "profile_type", "role"],
        )
        batch_op.alter_column(
            "profile_type",
            existing_type=sa.String(length=16),
            nullable=False,
        )
        batch_op.drop_constraint("ck_auth_role_assignment_role", type_="check")
        batch_op.create_check_constraint(
            "ck_auth_role_assignment_role",
            _check(_OPTIONAL_ROLES, "role"),
        )
        batch_op.create_check_constraint(
            "ck_auth_role_assignment_profile_type",
            _check(("STAFF", "TEACHER"), "profile_type"),
        )

    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.drop_constraint("ck_auth_user_status", type_="check")
    op.execute(
        "UPDATE auth_user SET status = 'PENDING_FIRST_LOGIN' WHERE status = 'PENDING_ACTIVATION'"
    )
    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.alter_column(
            "status",
            existing_type=sa.String(length=24),
            server_default="PENDING_FIRST_LOGIN",
            nullable=False,
        )
        batch_op.create_check_constraint(
            "ck_auth_user_status",
            _check(_ACCOUNT_STATUS_VALUES, "status"),
        )

    with op.batch_alter_table("person") as batch_op:
        batch_op.alter_column(
            "email",
            existing_type=sa.String(length=320),
            nullable=False,
        )

    with op.batch_alter_table("external_person") as batch_op:
        batch_op.alter_column(
            "organisation",
            existing_type=sa.String(length=200),
            nullable=False,
        )


def downgrade() -> None:
    connection = op.get_bind()

    with op.batch_alter_table("external_person") as batch_op:
        batch_op.alter_column(
            "organisation",
            existing_type=sa.String(length=200),
            nullable=True,
        )

    with op.batch_alter_table("person") as batch_op:
        batch_op.alter_column(
            "email",
            existing_type=sa.String(length=320),
            nullable=True,
        )

    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.drop_constraint("ck_auth_user_status", type_="check")
    connection.execute(
        sa.text(
            "UPDATE auth_user SET status = 'PENDING_ACTIVATION' "
            "WHERE status = 'PENDING_FIRST_LOGIN'"
        )
    )
    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.alter_column(
            "status",
            existing_type=sa.String(length=24),
            server_default="PENDING_ACTIVATION",
            nullable=False,
        )
        batch_op.create_check_constraint(
            "ck_auth_user_status",
            _check(("PENDING_ACTIVATION", "ACTIVE", "DISABLED"), "status"),
        )

    with op.batch_alter_table("auth_role_assignment") as batch_op:
        batch_op.drop_constraint("ck_auth_role_assignment_role", type_="check")
        batch_op.drop_constraint(
            "ck_auth_role_assignment_profile_type",
            type_="check",
        )
        batch_op.drop_constraint(
            "uq_auth_role_assignment_user_profile_role",
            type_="unique",
        )
        batch_op.drop_column("profile_type")
        batch_op.create_unique_constraint(
            "uq_auth_role_assignment_user_role",
            ["user_id", "role"],
        )
        batch_op.create_check_constraint(
            "ck_auth_role_assignment_role",
            _check(
                (
                    "SUPERUSER",
                    "CLERK_ADMIN",
                    "CLERK_PLAIN",
                    "VICEDEAN",
                    "TEACHER",
                    "DEGREE_COORDINATOR",
                    "STUDENT",
                ),
                "role",
            ),
        )

    with op.batch_alter_table("student") as batch_op:
        batch_op.alter_column(
            "registrar_user_id",
            existing_type=sa.String(length=80),
            nullable=False,
        )

    with op.batch_alter_table("teacher") as batch_op:
        batch_op.drop_constraint("uq_teacher_employee_id", type_="unique")
        batch_op.drop_column("employee_id")
        batch_op.drop_column("department")

    op.drop_index("ix_staff_person_id", table_name="staff")
    op.drop_table("staff")
