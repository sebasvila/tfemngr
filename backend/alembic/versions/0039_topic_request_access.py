"""Reduce student academic state to a topic-request access gate.

Revision ID: 0039_topic_request_access
Revises: 0038_inscription_correction_event
Create Date: 2026-12-16
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0039_topic_request_access"
down_revision: str | None = "0038_inscription_correction_event"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "student_topic_request_access",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="ALLOWED",
            nullable=False,
        ),
        sa.Column("reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('ALLOWED', 'BLOCKED')",
            name="ck_student_topic_request_access_status",
        ),
        sa.CheckConstraint(
            "version >= 1",
            name="ck_student_topic_request_access_version",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "student_id",
            name="uq_student_topic_request_access_student",
        ),
    )
    op.create_index(
        "ix_student_topic_request_access_status",
        "student_topic_request_access",
        ["status"],
    )
    op.get_bind().execute(
        sa.text(
            "INSERT INTO student_topic_request_access ("
            "id, student_id, status, reason, effective_at, "
            "created_by, updated_by, version, created_at, updated_at"
            ") SELECT "
            "id, student_id, "
            "CASE WHEN state IN ('SUSPENDED', 'ON_LEAVE', 'GRADUATED', 'NOT_ELIGIBLE') "
            "THEN 'BLOCKED' ELSE 'ALLOWED' END, "
            "reason, effective_at, created_by, updated_by, version, "
            "created_at, updated_at "
            "FROM student_academic_state"
        )
    )
    op.drop_index(
        "ix_student_academic_state_state",
        table_name="student_academic_state",
    )
    op.drop_table("student_academic_state")


def downgrade() -> None:
    op.create_table(
        "student_academic_state",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column(
            "state",
            sa.String(length=32),
            server_default="ENROLLED",
            nullable=False,
        ),
        sa.Column("reason", sa.Text(), nullable=False, server_default=""),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("updated_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "state IN ("
            "'ENROLLED', 'TFE_PENDING_ENROLMENT', 'SUSPENDED', "
            "'ON_LEAVE', 'GRADUATED', 'NOT_ELIGIBLE'"
            ")",
            name="ck_student_academic_state_state",
        ),
        sa.CheckConstraint("version >= 1", name="ck_student_academic_state_version"),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "student_id",
            name="uq_student_academic_state_student",
        ),
    )
    op.create_index(
        "ix_student_academic_state_state",
        "student_academic_state",
        ["state"],
    )
    op.get_bind().execute(
        sa.text(
            "INSERT INTO student_academic_state ("
            "id, student_id, state, reason, effective_at, "
            "created_by, updated_by, version, created_at, updated_at"
            ") SELECT "
            "id, student_id, "
            "CASE WHEN status = 'BLOCKED' THEN 'SUSPENDED' ELSE 'ENROLLED' END, "
            "reason, effective_at, created_by, updated_by, version, "
            "created_at, updated_at "
            "FROM student_topic_request_access"
        )
    )
    op.drop_index(
        "ix_student_topic_request_access_status",
        table_name="student_topic_request_access",
    )
    op.drop_table("student_topic_request_access")
