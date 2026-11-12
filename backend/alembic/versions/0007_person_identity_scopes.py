"""Introduce canonical people, corporate login IDs, and scoped roles.

Revision ID: 0007_person_identity_scopes
Revises: 0006_outbox_request_id
Create Date: 2026-10-27
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

from backend.shared.ids import new_uuid7_str

revision: str = "0007_person_identity_scopes"
down_revision: str | None = "0006_outbox_request_id"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _normalize_email(value: str | None) -> str | None:
    if value is None:
        return None
    normalized = value.strip().lower()
    return normalized or None


def _split_name(display_name: str) -> tuple[str, str]:
    parts = display_name.strip().split(maxsplit=1)
    if not parts:
        return "Unknown", "Unknown"
    return parts[0], parts[1] if len(parts) > 1 else "Unknown"


def _login_id(local_part: str, used: set[str]) -> str:
    candidate = local_part or "user"
    suffix = 2
    while candidate in used:
        candidate = f"{local_part or 'user'}-{suffix}"
        suffix += 1
    used.add(candidate)
    return candidate


def _now() -> datetime:
    return datetime.now(UTC)


def _create_person(
    conn: sa.Connection,
    people: dict[str, str],
    *,
    key: str,
    first_name: str,
    last_name: str,
    email: str | None,
    id_card_number: str | None = None,
) -> str:
    existing = people.get(key)
    if existing is not None:
        if id_card_number:
            conn.execute(
                sa.text(
                    "UPDATE person SET id_card_number = COALESCE(id_card_number, :id_card) "
                    "WHERE id = :id"
                ),
                {"id": existing, "id_card": id_card_number},
            )
        return existing

    person_id = new_uuid7_str()
    now = _now()
    conn.execute(
        sa.text(
            "INSERT INTO person "
            "(id, first_name, last_name, email, id_card_number, version, created_at, updated_at) "
            "VALUES (:id, :first_name, :last_name, :email, :id_card, 1, :created_at, :updated_at)"
        ),
        {
            "id": person_id,
            "first_name": first_name,
            "last_name": last_name,
            "email": email,
            "id_card": id_card_number,
            "created_at": now,
            "updated_at": now,
        },
    )
    people[key] = person_id
    return person_id


def _backfill_people(conn: sa.Connection) -> None:
    people: dict[str, str] = {}
    account_person: dict[str, str] = {}
    student_person: dict[str, str] = {}
    teacher_person: dict[str, str] = {}
    external_person: dict[str, str] = {}

    account_rows = conn.execute(
        sa.text("SELECT id, email, display_name FROM auth_user ORDER BY id")
    ).mappings()
    for row in account_rows:
        email = _normalize_email(row["email"])
        key = email or f"account:{row['id']}"
        first_name, last_name = _split_name(row["display_name"] or "")
        person_id = _create_person(
            conn,
            people,
            key=key,
            first_name=first_name,
            last_name=last_name,
            email=email,
        )
        account_person[row["id"]] = person_id

    student_rows = conn.execute(
        sa.text(
            "SELECT id, user_id, first_name, last_name, email, id_card_number "
            "FROM student ORDER BY id"
        )
    ).mappings()
    for row in student_rows:
        email = _normalize_email(row["email"])
        key = email or f"student:{row['id']}"
        person_id = _create_person(
            conn,
            people,
            key=key,
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=email,
            id_card_number=row["id_card_number"],
        )
        student_person[row["id"]] = person_id
        if row["user_id"] and row["user_id"] not in account_person:
            account_person[row["user_id"]] = person_id

    teacher_rows = conn.execute(
        sa.text("SELECT id, user_id, first_name, last_name, email FROM teacher ORDER BY id")
    ).mappings()
    for row in teacher_rows:
        email = _normalize_email(row["email"])
        key = email or f"teacher:{row['id']}"
        person_id = _create_person(
            conn,
            people,
            key=key,
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=email,
        )
        teacher_person[row["id"]] = person_id
        if row["user_id"] and row["user_id"] not in account_person:
            account_person[row["user_id"]] = person_id

    external_rows = conn.execute(
        sa.text("SELECT id, first_name, last_name, email FROM external_person ORDER BY id")
    ).mappings()
    for row in external_rows:
        email = _normalize_email(row["email"])
        key = email or f"external:{row['id']}"
        person_id = _create_person(
            conn,
            people,
            key=key,
            first_name=row["first_name"],
            last_name=row["last_name"],
            email=email,
        )
        external_person[row["id"]] = person_id

    used_logins: set[str] = set()
    for row in conn.execute(sa.text("SELECT id, email FROM auth_user ORDER BY id")).mappings():
        email = _normalize_email(row["email"]) or "user"
        local = email.split("@", 1)[0]
        login_id = _login_id(local, used_logins)
        conn.execute(
            sa.text(
                "UPDATE auth_user SET person_id = :person_id, login_id = :login_id "
                "WHERE id = :user_id"
            ),
            {
                "person_id": account_person[row["id"]],
                "login_id": login_id,
                "user_id": row["id"],
            },
        )

    for student_id, person_id in student_person.items():
        conn.execute(
            sa.text("UPDATE student SET person_id = :person_id WHERE id = :id"),
            {"person_id": person_id, "id": student_id},
        )
    for teacher_id, person_id in teacher_person.items():
        conn.execute(
            sa.text("UPDATE teacher SET person_id = :person_id WHERE id = :id"),
            {"person_id": person_id, "id": teacher_id},
        )
    for external_id, person_id in external_person.items():
        conn.execute(
            sa.text("UPDATE external_person SET person_id = :person_id WHERE id = :id"),
            {"person_id": person_id, "id": external_id},
        )


def upgrade() -> None:
    op.create_table(
        "person",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("id_card_number", sa.String(length=40), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_person_email"),
        sa.CheckConstraint("version >= 1", name="ck_person_version"),
    )
    op.create_index("ix_person_email", "person", ["email"], unique=False)
    op.create_index("ix_person_name", "person", ["last_name", "first_name"], unique=False)

    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.add_column(sa.Column("person_id", sa.String(length=36), nullable=True))
        batch_op.add_column(sa.Column("login_id", sa.String(length=120), nullable=True))

    for table in ("student", "teacher", "external_person"):
        with op.batch_alter_table(table) as batch_op:
            batch_op.add_column(sa.Column("person_id", sa.String(length=36), nullable=True))

    op.create_table(
        "auth_role_assignment_scope",
        sa.Column("assignment_id", sa.String(length=36), nullable=False),
        sa.Column("degree_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["assignment_id"], ["auth_role_assignment.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["degree_id"], ["degree.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("assignment_id", "degree_id"),
    )
    op.create_index(
        "ix_auth_role_assignment_scope_degree_id",
        "auth_role_assignment_scope",
        ["degree_id"],
        unique=False,
    )

    _backfill_people(op.get_bind())

    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.drop_constraint("uq_auth_user_email", type_="unique")
        batch_op.drop_column("email")
        batch_op.drop_column("display_name")
        batch_op.alter_column("person_id", nullable=False)
        batch_op.alter_column("login_id", nullable=False)
        batch_op.create_unique_constraint("uq_auth_user_person_id", ["person_id"])
        batch_op.create_unique_constraint("uq_auth_user_login_id", ["login_id"])
        batch_op.create_foreign_key(
            "fk_auth_user_person_id", "person", ["person_id"], ["id"], ondelete="RESTRICT"
        )
    op.create_index("ix_auth_user_login_id", "auth_user", ["login_id"], unique=False)

    op.drop_index("ix_student_name", table_name="student")
    with op.batch_alter_table("student") as batch_op:
        batch_op.drop_constraint("uq_student_user_id", type_="unique")
        batch_op.drop_constraint("uq_student_email", type_="unique")
        batch_op.drop_constraint("uq_student_id_card_number", type_="unique")
        batch_op.drop_constraint("uq_student_registrar_reference", type_="unique")
        batch_op.drop_column("user_id")
        batch_op.drop_column("first_name")
        batch_op.drop_column("last_name")
        batch_op.drop_column("email")
        batch_op.drop_column("id_card_number")
        batch_op.alter_column("registrar_reference", new_column_name="registrar_user_id")
        batch_op.alter_column("person_id", nullable=False)
        batch_op.create_unique_constraint("uq_student_person_id", ["person_id"])
        batch_op.create_unique_constraint("uq_student_registrar_user_id", ["registrar_user_id"])
        batch_op.create_foreign_key(
            "fk_student_person_id", "person", ["person_id"], ["id"], ondelete="RESTRICT"
        )
    if op.get_bind().dialect.name == "sqlite":
        # SQLite batch mode loses the constraint created in the rename batch.
        with op.batch_alter_table("student") as batch_op:
            batch_op.create_unique_constraint(
                "uq_student_registrar_user_id",
                ["registrar_user_id"],
            )
    op.create_index("ix_student_person_id", "student", ["person_id"], unique=False)

    op.drop_index("ix_teacher_name", table_name="teacher")
    with op.batch_alter_table("teacher") as batch_op:
        batch_op.drop_constraint("uq_teacher_user_id", type_="unique")
        batch_op.drop_constraint("uq_teacher_email", type_="unique")
        batch_op.drop_column("user_id")
        batch_op.drop_column("first_name")
        batch_op.drop_column("last_name")
        batch_op.drop_column("email")
        batch_op.alter_column("person_id", nullable=False)
        batch_op.create_unique_constraint("uq_teacher_person_id", ["person_id"])
        batch_op.create_foreign_key(
            "fk_teacher_person_id", "person", ["person_id"], ["id"], ondelete="RESTRICT"
        )
    op.create_index("ix_teacher_person_id", "teacher", ["person_id"], unique=False)

    op.drop_index("ix_external_person_email", table_name="external_person")
    op.drop_index("ix_external_person_name", table_name="external_person")
    with op.batch_alter_table("external_person") as batch_op:
        batch_op.drop_column("first_name")
        batch_op.drop_column("last_name")
        batch_op.drop_column("email")
        batch_op.alter_column("person_id", nullable=False)
        batch_op.create_unique_constraint("uq_external_person_person_id", ["person_id"])
        batch_op.create_foreign_key(
            "fk_external_person_person_id",
            "person",
            ["person_id"],
            ["id"],
            ondelete="RESTRICT",
        )
    op.create_index(
        "ix_external_person_person_id",
        "external_person",
        ["person_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_auth_user_login_id", table_name="auth_user")
    op.drop_index("ix_external_person_person_id", table_name="external_person")
    op.drop_index("ix_teacher_person_id", table_name="teacher")
    op.drop_index("ix_student_person_id", table_name="student")
    with op.batch_alter_table("external_person") as batch_op:
        batch_op.add_column(sa.Column("first_name", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("last_name", sa.String(length=150), nullable=True))
        batch_op.add_column(sa.Column("email", sa.String(length=320), nullable=True))
    op.execute(
        "UPDATE external_person SET "
        "first_name = (SELECT first_name FROM person WHERE person.id = external_person.person_id), "
        "last_name = (SELECT last_name FROM person WHERE person.id = external_person.person_id), "
        "email = (SELECT email FROM person WHERE person.id = external_person.person_id)"
    )
    with op.batch_alter_table("external_person") as batch_op:
        batch_op.drop_constraint("fk_external_person_person_id", type_="foreignkey")
        batch_op.drop_constraint("uq_external_person_person_id", type_="unique")
        batch_op.drop_column("person_id")
    op.create_index("ix_external_person_name", "external_person", ["last_name", "first_name"])
    op.create_index("ix_external_person_email", "external_person", ["email"])

    with op.batch_alter_table("teacher") as batch_op:
        batch_op.add_column(sa.Column("first_name", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("last_name", sa.String(length=150), nullable=True))
        batch_op.add_column(sa.Column("email", sa.String(length=320), nullable=True))
        batch_op.add_column(sa.Column("user_id", sa.String(length=36), nullable=True))
    op.execute(
        "UPDATE teacher SET "
        "first_name = (SELECT first_name FROM person WHERE person.id = teacher.person_id), "
        "last_name = (SELECT last_name FROM person WHERE person.id = teacher.person_id), "
        "email = (SELECT email FROM person WHERE person.id = teacher.person_id), "
        "user_id = (SELECT id FROM auth_user WHERE auth_user.person_id = teacher.person_id)"
    )
    with op.batch_alter_table("teacher") as batch_op:
        batch_op.drop_constraint("fk_teacher_person_id", type_="foreignkey")
        batch_op.drop_constraint("uq_teacher_person_id", type_="unique")
        batch_op.drop_column("person_id")
    op.create_index("ix_teacher_name", "teacher", ["last_name", "first_name"])

    with op.batch_alter_table("student") as batch_op:
        batch_op.add_column(sa.Column("first_name", sa.String(length=100), nullable=True))
        batch_op.add_column(sa.Column("last_name", sa.String(length=150), nullable=True))
        batch_op.add_column(sa.Column("email", sa.String(length=320), nullable=True))
        batch_op.add_column(sa.Column("id_card_number", sa.String(length=40), nullable=True))
        batch_op.add_column(sa.Column("user_id", sa.String(length=36), nullable=True))
    op.execute(
        "UPDATE student SET "
        "first_name = (SELECT first_name FROM person WHERE person.id = student.person_id), "
        "last_name = (SELECT last_name FROM person WHERE person.id = student.person_id), "
        "email = (SELECT email FROM person WHERE person.id = student.person_id), "
        "id_card_number = (SELECT id_card_number FROM person WHERE person.id = student.person_id), "
        "user_id = (SELECT id FROM auth_user WHERE auth_user.person_id = student.person_id)"
    )
    with op.batch_alter_table("student") as batch_op:
        batch_op.drop_constraint("fk_student_person_id", type_="foreignkey")
        batch_op.drop_constraint("uq_student_person_id", type_="unique")
        batch_op.drop_constraint("uq_student_registrar_user_id", type_="unique")
        batch_op.alter_column(
            "registrar_user_id",
            new_column_name="registrar_reference",
        )
        batch_op.drop_column("person_id")
    op.create_index("ix_student_name", "student", ["last_name", "first_name"])

    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.add_column(sa.Column("email", sa.String(length=320), nullable=True))
        batch_op.add_column(sa.Column("display_name", sa.String(length=200), nullable=True))
    op.execute(
        "UPDATE auth_user SET "
        "email = (SELECT email FROM person WHERE person.id = auth_user.person_id), "
        "display_name = (SELECT first_name || ' ' || last_name FROM person "
        "WHERE person.id = auth_user.person_id)"
    )
    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.drop_constraint("fk_auth_user_person_id", type_="foreignkey")
        batch_op.drop_constraint("uq_auth_user_person_id", type_="unique")
        batch_op.drop_constraint("uq_auth_user_login_id", type_="unique")
        batch_op.drop_column("person_id")
        batch_op.drop_column("login_id")

    op.drop_index(
        "ix_auth_role_assignment_scope_degree_id",
        table_name="auth_role_assignment_scope",
    )
    op.drop_table("auth_role_assignment_scope")
    op.drop_index("ix_person_name", table_name="person")
    op.drop_index("ix_person_email", table_name="person")
    op.drop_table("person")
