"""Add direct registrar events and row-level inscription task links.

Revision ID: 0036_registrar_singular_actions
Revises: 0035_remove_thesis_base_degrees
Create Date: 2026-11-29
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0036_registrar_singular_actions"
down_revision: str | None = "0035_remove_thesis_base_degrees"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_EVENT_TYPES = (
    "'THESIS_INSCRIPTION_CONFIRMED', 'THESIS_INSCRIPTION_REJECTED', "
    "'ELIGIBILITY_RECORDED', 'ELIGIBILITY_CORRECTED', 'ENROLMENT_CONFIRMED', "
    "'ENROLMENT_REACTIVATED', 'ENROLMENT_CANCELLED', 'STUDENT_ONBOARDED', "
    "'TEACHER_ONBOARDED'"
)
_OLD_EVENT_TYPES = (
    "'THESIS_INSCRIPTION_CONFIRMED', 'THESIS_INSCRIPTION_REJECTED', "
    "'ELIGIBILITY_RECORDED', 'ENROLMENT_CONFIRMED', 'STUDENT_ONBOARDED', "
    "'TEACHER_ONBOARDED'"
)


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    _alter_registrar_event()
    _alter_csv_import_row()


def _alter_registrar_event() -> None:
    if _sqlite():
        with op.batch_alter_table("registrar_event", recreate="always") as batch_op:
            batch_op.alter_column(
                "task_id",
                existing_type=sa.String(length=36),
                nullable=True,
            )
            batch_op.drop_constraint("ck_registrar_event_type", type_="check")
            batch_op.create_check_constraint(
                "ck_registrar_event_type",
                f"event_type IN ({_EVENT_TYPES})",
            )
    else:
        op.alter_column(
            "registrar_event",
            "task_id",
            existing_type=sa.String(length=36),
            nullable=True,
        )
        op.drop_constraint("ck_registrar_event_type", "registrar_event", type_="check")
        op.create_check_constraint(
            "ck_registrar_event_type",
            "registrar_event",
            f"event_type IN ({_EVENT_TYPES})",
        )


def _alter_csv_import_row() -> None:
    if _sqlite():
        with op.batch_alter_table("csv_import_row", recreate="always") as batch_op:
            batch_op.add_column(sa.Column("task_id", sa.String(length=36), nullable=True))
            batch_op.create_foreign_key(
                "fk_csv_import_row_task_id",
                "registrar_task",
                ["task_id"],
                ["id"],
                ondelete="SET NULL",
            )
    else:
        op.add_column(
            "csv_import_row",
            sa.Column("task_id", sa.String(length=36), nullable=True),
        )
        op.create_foreign_key(
            "fk_csv_import_row_task_id",
            "csv_import_row",
            "registrar_task",
            ["task_id"],
            ["id"],
            ondelete="SET NULL",
        )
    op.create_index(
        "ix_csv_import_row_task_id",
        "csv_import_row",
        ["task_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_csv_import_row_task_id", table_name="csv_import_row")
    if _sqlite():
        with op.batch_alter_table("csv_import_row", recreate="always") as batch_op:
            batch_op.drop_constraint(
                "fk_csv_import_row_task_id",
                type_="foreignkey",
            )
            batch_op.drop_column("task_id")
    else:
        op.drop_constraint(
            "fk_csv_import_row_task_id",
            "csv_import_row",
            type_="foreignkey",
        )
        op.drop_column("csv_import_row", "task_id")

    if _sqlite():
        with op.batch_alter_table("registrar_event", recreate="always") as batch_op:
            batch_op.alter_column(
                "task_id",
                existing_type=sa.String(length=36),
                nullable=False,
            )
            batch_op.drop_constraint("ck_registrar_event_type", type_="check")
            batch_op.create_check_constraint(
                "ck_registrar_event_type",
                f"event_type IN ({_OLD_EVENT_TYPES})",
            )
    else:
        op.alter_column(
            "registrar_event",
            "task_id",
            existing_type=sa.String(length=36),
            nullable=False,
        )
        op.drop_constraint("ck_registrar_event_type", "registrar_event", type_="check")
        op.create_check_constraint(
            "ck_registrar_event_type",
            "registrar_event",
            f"event_type IN ({_OLD_EVENT_TYPES})",
        )
