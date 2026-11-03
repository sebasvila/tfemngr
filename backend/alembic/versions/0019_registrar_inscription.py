"""Create registrar inscription tasks and events.

Revision ID: 0019_registrar_inscription
Revises: 0018_agreement_acceptance
Create Date: 2026-11-04
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0019_registrar_inscription"
down_revision: str | None = "0018_agreement_acceptance"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("thesis") as batch_op:
        batch_op.add_column(sa.Column("registrar_reference", sa.String(length=80), nullable=True))

    op.create_table(
        "registrar_task",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("task_type", sa.String(length=32), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("thesis_id", sa.String(length=36), nullable=False),
        sa.Column("student_registrar_user_id", sa.String(length=80), nullable=True),
        sa.Column("student_name", sa.String(length=250), nullable=False),
        sa.Column("degree_codes", sa.String(length=400), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("modality", sa.String(length=16), nullable=False),
        sa.Column("credits", sa.Integer(), nullable=False),
        sa.Column("approver_name", sa.String(length=250), nullable=False),
        sa.Column("confidentiality_status", sa.String(length=32), nullable=True),
        sa.Column("academic_year_id", sa.String(length=36), nullable=True),
        sa.Column("external_reference", sa.String(length=80), nullable=True),
        sa.Column("rejection_reason", sa.String(length=40), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("completed_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("dedupe_key", sa.String(length=200), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "task_type IN ('THESIS_INSCRIPTION')",
            name="ck_registrar_task_type",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'CLAIMED', 'COMPLETED', 'FAILED', 'CANCELLED')",
            name="ck_registrar_task_status",
        ),
        sa.CheckConstraint("modality IN ('A', 'B')", name="ck_registrar_task_modality"),
        sa.CheckConstraint(
            "rejection_reason IS NULL OR rejection_reason IN "
            "('STUDENT_NOT_ELIGIBLE', 'THESIS_DATA_MISMATCH', "
            "'ACADEMIC_YEAR_INVALID', 'OTHER')",
            name="ck_registrar_task_rejection_reason",
        ),
        sa.CheckConstraint("credits > 0", name="ck_registrar_task_credits"),
        sa.CheckConstraint("version >= 1", name="ck_registrar_task_version"),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_year.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["completed_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dedupe_key", name="uq_registrar_task_dedupe_key"),
    )
    op.create_index("ix_registrar_task_status", "registrar_task", ["status"])
    op.create_index("ix_registrar_task_thesis_id", "registrar_task", ["thesis_id"])
    op.create_index("ix_registrar_task_created_at", "registrar_task", ["created_at"])

    op.create_table(
        "registrar_event",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("task_id", sa.String(length=36), nullable=False),
        sa.Column("thesis_id", sa.String(length=36), nullable=False),
        sa.Column("event_type", sa.String(length=48), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("external_reference", sa.String(length=80), nullable=False),
        sa.Column("academic_year_id", sa.String(length=36), nullable=False),
        sa.Column("rejection_reason", sa.String(length=40), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("dedupe_key", sa.String(length=200), nullable=False),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "event_type IN ('THESIS_INSCRIPTION_CONFIRMED', 'THESIS_INSCRIPTION_REJECTED')",
            name="ck_registrar_event_type",
        ),
        sa.CheckConstraint(
            "status IN ('RECEIVED', 'APPLIED', 'REJECTED', 'RECONCILIATION')",
            name="ck_registrar_event_status",
        ),
        sa.CheckConstraint(
            "rejection_reason IS NULL OR rejection_reason IN "
            "('STUDENT_NOT_ELIGIBLE', 'THESIS_DATA_MISMATCH', "
            "'ACADEMIC_YEAR_INVALID', 'OTHER')",
            name="ck_registrar_event_rejection_reason",
        ),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_year.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["task_id"],
            ["registrar_task.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dedupe_key", name="uq_registrar_event_dedupe_key"),
        sa.UniqueConstraint("task_id", name="uq_registrar_event_task_id"),
    )
    op.create_index("ix_registrar_event_thesis_id", "registrar_event", ["thesis_id"])
    op.create_index("ix_registrar_event_status", "registrar_event", ["status"])
    op.create_index("ix_registrar_event_created_at", "registrar_event", ["created_at"])


def downgrade() -> None:
    op.drop_index("ix_registrar_event_created_at", table_name="registrar_event")
    op.drop_index("ix_registrar_event_status", table_name="registrar_event")
    op.drop_index("ix_registrar_event_thesis_id", table_name="registrar_event")
    op.drop_table("registrar_event")
    op.drop_index("ix_registrar_task_created_at", table_name="registrar_task")
    op.drop_index("ix_registrar_task_thesis_id", table_name="registrar_task")
    op.drop_index("ix_registrar_task_status", table_name="registrar_task")
    op.drop_table("registrar_task")
    with op.batch_alter_table("thesis") as batch_op:
        batch_op.drop_column("registrar_reference")
