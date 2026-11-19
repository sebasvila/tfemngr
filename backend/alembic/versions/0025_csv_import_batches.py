"""Add registrar CSV import batches and rows.

Revision ID: 0025_csv_import_batches
Revises: 0024_registrar_task_items
Create Date: 2026-11-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0025_csv_import_batches"
down_revision: str | None = "0024_registrar_task_items"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_BATCH_STATUSES = "'VALIDATED', 'APPLIED', 'FAILED', 'DISCARDED', 'REJECTED'"
_ROW_STATUSES = "'VALID', 'INVALID', 'APPLIED', 'NO_OP'"


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    op.create_table(
        "csv_import_batch",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("template_id", sa.String(length=64), nullable=False),
        sa.Column(
            "status",
            sa.String(length=24),
            server_default="VALIDATED",
            nullable=False,
        ),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("checksum", sa.String(length=64), nullable=False),
        sa.Column("file_size", sa.Integer(), nullable=False),
        sa.Column("row_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("valid_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("invalid_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("applied_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("uploaded_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("task_id", sa.String(length=36), nullable=True),
        sa.Column("raw_file_path", sa.String(length=500), nullable=True),
        sa.Column("error_code", sa.String(length=32), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            f"status IN ({_BATCH_STATUSES})",
            name="ck_csv_import_batch_status",
        ),
        sa.CheckConstraint("file_size >= 0", name="ck_csv_import_batch_file_size"),
        sa.CheckConstraint("version >= 1", name="ck_csv_import_batch_version"),
        sa.ForeignKeyConstraint(
            ["uploaded_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["task_id"],
            ["registrar_task.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "template_id",
            "checksum",
            name="uq_csv_import_batch_template_checksum",
        ),
    )
    op.create_index(
        "ix_csv_import_batch_template_id",
        "csv_import_batch",
        ["template_id"],
    )
    op.create_index("ix_csv_import_batch_status", "csv_import_batch", ["status"])
    op.create_index("ix_csv_import_batch_checksum", "csv_import_batch", ["checksum"])
    op.create_index(
        "ix_csv_import_batch_created_at",
        "csv_import_batch",
        ["created_at"],
    )

    op.create_table(
        "csv_import_row",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("batch_id", sa.String(length=36), nullable=False),
        sa.Column("row_number", sa.Integer(), nullable=False),
        sa.Column("external_reference", sa.String(length=80), nullable=True),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="VALID", nullable=False),
        sa.Column("error_code", sa.String(length=32), nullable=True),
        sa.Column("error_field", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("thesis_id", sa.String(length=36), nullable=True),
        sa.Column("student_id", sa.String(length=36), nullable=True),
        sa.Column("teacher_id", sa.String(length=36), nullable=True),
        sa.Column("person_id", sa.String(length=36), nullable=True),
        sa.Column("term_id", sa.String(length=36), nullable=True),
        sa.Column("call_id", sa.String(length=36), nullable=True),
        sa.Column("event_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN ({_ROW_STATUSES})",
            name="ck_csv_import_row_status",
        ),
        sa.ForeignKeyConstraint(
            ["batch_id"],
            ["csv_import_batch.id"],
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
            "batch_id",
            "row_number",
            name="uq_csv_import_row_number",
        ),
    )
    op.create_index("ix_csv_import_row_batch_id", "csv_import_row", ["batch_id"])
    op.create_index("ix_csv_import_row_status", "csv_import_row", ["status"])
    op.create_index(
        "ix_csv_import_row_external_reference",
        "csv_import_row",
        ["external_reference"],
    )
    op.create_index("ix_csv_import_row_thesis_id", "csv_import_row", ["thesis_id"])
    op.create_index("ix_csv_import_row_student_id", "csv_import_row", ["student_id"])
    op.create_index("ix_csv_import_row_teacher_id", "csv_import_row", ["teacher_id"])
    op.create_index("ix_csv_import_row_person_id", "csv_import_row", ["person_id"])
    op.create_index("ix_csv_import_row_term_id", "csv_import_row", ["term_id"])
    op.create_index("ix_csv_import_row_call_id", "csv_import_row", ["call_id"])

    if _sqlite():
        with op.batch_alter_table("registrar_task_item", recreate="always") as batch_op:
            batch_op.create_foreign_key(
                "fk_registrar_task_item_csv_row_id",
                "csv_import_row",
                ["csv_row_id"],
                ["id"],
                ondelete="SET NULL",
            )
    else:
        op.create_foreign_key(
            "fk_registrar_task_item_csv_row_id",
            "registrar_task_item",
            "csv_import_row",
            ["csv_row_id"],
            ["id"],
            ondelete="SET NULL",
        )
    op.create_index(
        "ix_registrar_task_item_csv_row_id",
        "registrar_task_item",
        ["csv_row_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_registrar_task_item_csv_row_id",
        table_name="registrar_task_item",
    )
    if _sqlite():
        with op.batch_alter_table("registrar_task_item", recreate="always") as batch_op:
            batch_op.drop_constraint(
                "fk_registrar_task_item_csv_row_id",
                type_="foreignkey",
            )
    else:
        op.drop_constraint(
            "fk_registrar_task_item_csv_row_id",
            "registrar_task_item",
            type_="foreignkey",
        )

    op.drop_index("ix_csv_import_row_call_id", table_name="csv_import_row")
    op.drop_index("ix_csv_import_row_term_id", table_name="csv_import_row")
    op.drop_index("ix_csv_import_row_person_id", table_name="csv_import_row")
    op.drop_index("ix_csv_import_row_teacher_id", table_name="csv_import_row")
    op.drop_index("ix_csv_import_row_student_id", table_name="csv_import_row")
    op.drop_index("ix_csv_import_row_thesis_id", table_name="csv_import_row")
    op.drop_index(
        "ix_csv_import_row_external_reference",
        table_name="csv_import_row",
    )
    op.drop_index("ix_csv_import_row_status", table_name="csv_import_row")
    op.drop_index("ix_csv_import_row_batch_id", table_name="csv_import_row")
    op.drop_table("csv_import_row")
    op.drop_index(
        "ix_csv_import_batch_created_at",
        table_name="csv_import_batch",
    )
    op.drop_index("ix_csv_import_batch_checksum", table_name="csv_import_batch")
    op.drop_index("ix_csv_import_batch_status", table_name="csv_import_batch")
    op.drop_index(
        "ix_csv_import_batch_template_id",
        table_name="csv_import_batch",
    )
    op.drop_table("csv_import_batch")
