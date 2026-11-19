"""Extend the registrar bus with generic tasks and typed items.

Revision ID: 0024_registrar_task_items
Revises: 0023_slots_and_blackouts
Create Date: 2026-11-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0024_registrar_task_items"
down_revision: str | None = "0023_slots_and_blackouts"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TASK_TYPES = (
    "'THESIS_INSCRIPTION', 'ELIGIBILITY_IMPORT', 'ENROLMENT_IMPORT', "
    "'PEOPLE_IMPORT', 'RECONCILIATION'"
)
_OLD_TASK_TYPES = "'THESIS_INSCRIPTION'"
_ITEM_TYPES = (
    "'ELIGIBILITY_RESULT', 'ENROLMENT_CONFIRMATION', 'LATE_ENROLMENT', "
    "'STUDENT_ONBOARDING', 'TEACHER_ONBOARDING', 'RECONCILIATION'"
)
_ITEM_STATUSES = "'PENDING', 'APPLIED', 'NO_OP', 'FAILED', 'SKIPPED', 'CANCELLED'"
_EVENT_TYPES = (
    "'THESIS_INSCRIPTION_CONFIRMED', 'THESIS_INSCRIPTION_REJECTED', "
    "'ELIGIBILITY_RECORDED', 'ENROLMENT_CONFIRMED', 'STUDENT_ONBOARDED', "
    "'TEACHER_ONBOARDED'"
)
_OLD_EVENT_TYPES = "'THESIS_INSCRIPTION_CONFIRMED', 'THESIS_INSCRIPTION_REJECTED'"
_INSCRIPTION_FIELDS = (
    "task_type <> 'THESIS_INSCRIPTION' OR ("
    "thesis_id IS NOT NULL AND student_name IS NOT NULL "
    "AND degree_codes IS NOT NULL AND title IS NOT NULL "
    "AND modality IS NOT NULL AND credits IS NOT NULL "
    "AND approver_name IS NOT NULL)"
)


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    op.create_table(
        "registrar_task_item",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("task_id", sa.String(length=36), nullable=False),
        sa.Column("item_type", sa.String(length=32), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("external_reference", sa.String(length=80), nullable=False),
        sa.Column("csv_row_id", sa.String(length=36), nullable=True),
        sa.Column("event_id", sa.String(length=36), nullable=True),
        sa.Column("thesis_id", sa.String(length=36), nullable=True),
        sa.Column("student_id", sa.String(length=36), nullable=True),
        sa.Column("teacher_id", sa.String(length=36), nullable=True),
        sa.Column("person_id", sa.String(length=36), nullable=True),
        sa.Column("term_id", sa.String(length=36), nullable=True),
        sa.Column("call_id", sa.String(length=36), nullable=True),
        sa.Column("error_code", sa.String(length=32), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"item_type IN ({_ITEM_TYPES})",
            name="ck_registrar_task_item_type",
        ),
        sa.CheckConstraint(
            f"status IN ({_ITEM_STATUSES})",
            name="ck_registrar_task_item_status",
        ),
        sa.CheckConstraint("version >= 1", name="ck_registrar_task_item_version"),
        sa.ForeignKeyConstraint(
            ["task_id"],
            ["registrar_task.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["teacher_id"],
            ["teacher.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["person_id"],
            ["person.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["call_id"],
            ["defence_call.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "task_id",
            "external_reference",
            name="uq_registrar_task_item_external_reference",
        ),
    )
    op.create_index("ix_registrar_task_item_task_id", "registrar_task_item", ["task_id"])
    op.create_index("ix_registrar_task_item_status", "registrar_task_item", ["status"])
    op.create_index("ix_registrar_task_item_type", "registrar_task_item", ["item_type"])
    op.create_index(
        "ix_registrar_task_item_external_reference",
        "registrar_task_item",
        ["external_reference"],
    )
    op.create_index("ix_registrar_task_item_thesis_id", "registrar_task_item", ["thesis_id"])
    op.create_index("ix_registrar_task_item_student_id", "registrar_task_item", ["student_id"])
    op.create_index("ix_registrar_task_item_teacher_id", "registrar_task_item", ["teacher_id"])
    op.create_index("ix_registrar_task_item_person_id", "registrar_task_item", ["person_id"])
    op.create_index("ix_registrar_task_item_term_id", "registrar_task_item", ["term_id"])
    op.create_index("ix_registrar_task_item_call_id", "registrar_task_item", ["call_id"])

    _make_task_generic()
    _extend_event()


def _make_task_generic() -> None:
    nullable_columns = (
        ("thesis_id", sa.String(length=36)),
        ("student_name", sa.String(length=250)),
        ("degree_codes", sa.String(length=400)),
        ("title", sa.String(length=300)),
        ("modality", sa.String(length=16)),
        ("credits", sa.Integer()),
        ("approver_name", sa.String(length=250)),
    )
    if _sqlite():
        with op.batch_alter_table("registrar_task", recreate="always") as batch_op:
            for name, type_ in nullable_columns:
                batch_op.alter_column(
                    name,
                    existing_type=type_,
                    nullable=True,
                )
            batch_op.drop_constraint("ck_registrar_task_type", type_="check")
            batch_op.create_check_constraint(
                "ck_registrar_task_type",
                f"task_type IN ({_TASK_TYPES})",
            )
            batch_op.create_check_constraint(
                "ck_registrar_task_inscription_fields",
                _INSCRIPTION_FIELDS,
            )
    else:
        for name, type_ in nullable_columns:
            op.alter_column(
                "registrar_task",
                name,
                existing_type=type_,
                nullable=True,
            )
        op.drop_constraint("ck_registrar_task_type", "registrar_task", type_="check")
        op.create_check_constraint(
            "ck_registrar_task_type",
            "registrar_task",
            f"task_type IN ({_TASK_TYPES})",
        )
        op.create_check_constraint(
            "ck_registrar_task_inscription_fields",
            "registrar_task",
            _INSCRIPTION_FIELDS,
        )


def _extend_event() -> None:
    if _sqlite():
        with op.batch_alter_table("registrar_event", recreate="always") as batch_op:
            batch_op.drop_constraint("uq_registrar_event_task_id", type_="unique")
            batch_op.alter_column(
                "thesis_id",
                existing_type=sa.String(length=36),
                nullable=True,
            )
            batch_op.alter_column(
                "academic_year_id",
                existing_type=sa.String(length=36),
                nullable=True,
            )
            batch_op.add_column(sa.Column("item_id", sa.String(length=36), nullable=True))
            batch_op.add_column(sa.Column("student_id", sa.String(length=36), nullable=True))
            batch_op.add_column(sa.Column("teacher_id", sa.String(length=36), nullable=True))
            batch_op.add_column(sa.Column("person_id", sa.String(length=36), nullable=True))
            batch_op.drop_constraint("ck_registrar_event_type", type_="check")
            batch_op.create_check_constraint(
                "ck_registrar_event_type",
                f"event_type IN ({_EVENT_TYPES})",
            )
            batch_op.create_foreign_key(
                "fk_registrar_event_item_id",
                "registrar_task_item",
                ["item_id"],
                ["id"],
                ondelete="RESTRICT",
            )
            batch_op.create_foreign_key(
                "fk_registrar_event_student_id",
                "student",
                ["student_id"],
                ["id"],
                ondelete="RESTRICT",
            )
            batch_op.create_foreign_key(
                "fk_registrar_event_teacher_id",
                "teacher",
                ["teacher_id"],
                ["id"],
                ondelete="RESTRICT",
            )
            batch_op.create_foreign_key(
                "fk_registrar_event_person_id",
                "person",
                ["person_id"],
                ["id"],
                ondelete="RESTRICT",
            )
    else:
        op.drop_constraint("uq_registrar_event_task_id", "registrar_event", type_="unique")
        op.alter_column(
            "registrar_event",
            "thesis_id",
            existing_type=sa.String(length=36),
            nullable=True,
        )
        op.alter_column(
            "registrar_event",
            "academic_year_id",
            existing_type=sa.String(length=36),
            nullable=True,
        )
        op.add_column(
            "registrar_event",
            sa.Column("item_id", sa.String(length=36), nullable=True),
        )
        op.add_column(
            "registrar_event",
            sa.Column("student_id", sa.String(length=36), nullable=True),
        )
        op.add_column(
            "registrar_event",
            sa.Column("teacher_id", sa.String(length=36), nullable=True),
        )
        op.add_column(
            "registrar_event",
            sa.Column("person_id", sa.String(length=36), nullable=True),
        )
        op.drop_constraint("ck_registrar_event_type", "registrar_event", type_="check")
        op.create_check_constraint(
            "ck_registrar_event_type",
            "registrar_event",
            f"event_type IN ({_EVENT_TYPES})",
        )
        op.create_foreign_key(
            "fk_registrar_event_item_id",
            "registrar_event",
            "registrar_task_item",
            ["item_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        op.create_foreign_key(
            "fk_registrar_event_student_id",
            "registrar_event",
            "student",
            ["student_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        op.create_foreign_key(
            "fk_registrar_event_teacher_id",
            "registrar_event",
            "teacher",
            ["teacher_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        op.create_foreign_key(
            "fk_registrar_event_person_id",
            "registrar_event",
            "person",
            ["person_id"],
            ["id"],
            ondelete="RESTRICT",
        )

    op.create_index("ix_registrar_event_task_id", "registrar_event", ["task_id"])
    op.create_index("ix_registrar_event_item_id", "registrar_event", ["item_id"])
    op.create_index("ix_registrar_event_student_id", "registrar_event", ["student_id"])
    op.create_index("ix_registrar_event_teacher_id", "registrar_event", ["teacher_id"])
    op.create_index("ix_registrar_event_person_id", "registrar_event", ["person_id"])


def downgrade() -> None:
    op.drop_index("ix_registrar_event_person_id", table_name="registrar_event")
    op.drop_index("ix_registrar_event_teacher_id", table_name="registrar_event")
    op.drop_index("ix_registrar_event_student_id", table_name="registrar_event")
    op.drop_index("ix_registrar_event_item_id", table_name="registrar_event")
    op.drop_index("ix_registrar_event_task_id", table_name="registrar_event")

    if _sqlite():
        with op.batch_alter_table("registrar_event", recreate="always") as batch_op:
            batch_op.drop_constraint("fk_registrar_event_person_id", type_="foreignkey")
            batch_op.drop_constraint("fk_registrar_event_teacher_id", type_="foreignkey")
            batch_op.drop_constraint("fk_registrar_event_student_id", type_="foreignkey")
            batch_op.drop_constraint("fk_registrar_event_item_id", type_="foreignkey")
            batch_op.drop_constraint("ck_registrar_event_type", type_="check")
            batch_op.create_check_constraint(
                "ck_registrar_event_type",
                f"event_type IN ({_OLD_EVENT_TYPES})",
            )
            batch_op.drop_column("person_id")
            batch_op.drop_column("teacher_id")
            batch_op.drop_column("student_id")
            batch_op.drop_column("item_id")
            batch_op.alter_column(
                "academic_year_id",
                existing_type=sa.String(length=36),
                nullable=False,
            )
            batch_op.alter_column(
                "thesis_id",
                existing_type=sa.String(length=36),
                nullable=False,
            )
            batch_op.create_unique_constraint(
                "uq_registrar_event_task_id",
                ["task_id"],
            )
    else:
        op.drop_constraint("fk_registrar_event_person_id", "registrar_event", type_="foreignkey")
        op.drop_constraint("fk_registrar_event_teacher_id", "registrar_event", type_="foreignkey")
        op.drop_constraint("fk_registrar_event_student_id", "registrar_event", type_="foreignkey")
        op.drop_constraint("fk_registrar_event_item_id", "registrar_event", type_="foreignkey")
        op.drop_constraint("ck_registrar_event_type", "registrar_event", type_="check")
        op.create_check_constraint(
            "ck_registrar_event_type",
            "registrar_event",
            f"event_type IN ({_OLD_EVENT_TYPES})",
        )
        op.drop_column("registrar_event", "person_id")
        op.drop_column("registrar_event", "teacher_id")
        op.drop_column("registrar_event", "student_id")
        op.drop_column("registrar_event", "item_id")
        op.alter_column(
            "registrar_event",
            "academic_year_id",
            existing_type=sa.String(length=36),
            nullable=False,
        )
        op.alter_column(
            "registrar_event",
            "thesis_id",
            existing_type=sa.String(length=36),
            nullable=False,
        )
        op.create_unique_constraint(
            "uq_registrar_event_task_id",
            "registrar_event",
            ["task_id"],
        )

    if _sqlite():
        with op.batch_alter_table("registrar_task", recreate="always") as batch_op:
            batch_op.drop_constraint(
                "ck_registrar_task_inscription_fields",
                type_="check",
            )
            batch_op.drop_constraint("ck_registrar_task_type", type_="check")
            batch_op.create_check_constraint(
                "ck_registrar_task_type",
                f"task_type IN ({_OLD_TASK_TYPES})",
            )
            for name, type_ in (
                ("thesis_id", sa.String(length=36)),
                ("student_name", sa.String(length=250)),
                ("degree_codes", sa.String(length=400)),
                ("title", sa.String(length=300)),
                ("modality", sa.String(length=16)),
                ("credits", sa.Integer()),
                ("approver_name", sa.String(length=250)),
            ):
                batch_op.alter_column(
                    name,
                    existing_type=type_,
                    nullable=False,
                )
    else:
        op.drop_constraint(
            "ck_registrar_task_inscription_fields",
            "registrar_task",
            type_="check",
        )
        op.drop_constraint("ck_registrar_task_type", "registrar_task", type_="check")
        op.create_check_constraint(
            "ck_registrar_task_type",
            "registrar_task",
            f"task_type IN ({_OLD_TASK_TYPES})",
        )
        for name, type_ in (
            ("thesis_id", sa.String(length=36)),
            ("student_name", sa.String(length=250)),
            ("degree_codes", sa.String(length=400)),
            ("title", sa.String(length=300)),
            ("modality", sa.String(length=16)),
            ("credits", sa.Integer()),
            ("approver_name", sa.String(length=250)),
        ):
            op.alter_column(
                "registrar_task",
                name,
                existing_type=type_,
                nullable=False,
            )

    op.drop_index("ix_registrar_task_item_call_id", table_name="registrar_task_item")
    op.drop_index("ix_registrar_task_item_term_id", table_name="registrar_task_item")
    op.drop_index("ix_registrar_task_item_person_id", table_name="registrar_task_item")
    op.drop_index("ix_registrar_task_item_teacher_id", table_name="registrar_task_item")
    op.drop_index("ix_registrar_task_item_student_id", table_name="registrar_task_item")
    op.drop_index("ix_registrar_task_item_thesis_id", table_name="registrar_task_item")
    op.drop_index(
        "ix_registrar_task_item_external_reference",
        table_name="registrar_task_item",
    )
    op.drop_index("ix_registrar_task_item_type", table_name="registrar_task_item")
    op.drop_index("ix_registrar_task_item_status", table_name="registrar_task_item")
    op.drop_index("ix_registrar_task_item_task_id", table_name="registrar_task_item")
    op.drop_table("registrar_task_item")
