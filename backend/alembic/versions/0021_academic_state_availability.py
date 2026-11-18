"""Add student academic state and teacher availability exclusions.

Revision ID: 0021_academic_state_availability
Revises: 0020_topic_request_closed_reason
Create Date: 2026-11-18
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from backend.shared.ids import new_uuid7_str
from backend.shared.time import utc_now

revision: str = "0021_academic_state_availability"
down_revision: str | None = "0020_topic_request_closed_reason"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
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

    op.create_table(
        "teacher_availability_exclusion",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=False),
        sa.Column("term_id", sa.String(length=36), nullable=False),
        sa.Column("defence_call_id", sa.String(length=36), nullable=True),
        sa.Column("reason_category", sa.String(length=24), nullable=False),
        sa.Column("private_note", sa.Text(), nullable=True),
        sa.Column(
            "capacity_factor",
            sa.Numeric(precision=3, scale=2),
            server_default=sa.text("1.00"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="ACTIVE",
            nullable=False,
        ),
        sa.Column("created_by", sa.String(length=36), nullable=True),
        sa.Column("approved_by", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "reason_category IN ('LEAVE', 'SABBATICAL', 'REDUCED_LOAD', 'OTHER')",
            name="ck_teacher_availability_reason",
        ),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'CANCELLED')",
            name="ck_teacher_availability_status",
        ),
        sa.CheckConstraint(
            "capacity_factor >= 0 AND capacity_factor <= 1",
            name="ck_teacher_availability_capacity",
        ),
        sa.CheckConstraint("version >= 1", name="ck_teacher_availability_version"),
        sa.ForeignKeyConstraint(
            ["defence_call_id"],
            ["defence_call.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["teacher_id"],
            ["teacher.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_teacher_availability_teacher_id",
        "teacher_availability_exclusion",
        ["teacher_id"],
    )
    op.create_index(
        "ix_teacher_availability_term_id",
        "teacher_availability_exclusion",
        ["term_id"],
    )
    op.create_index(
        "ix_teacher_availability_call_id",
        "teacher_availability_exclusion",
        ["defence_call_id"],
    )
    op.create_index(
        "ix_teacher_availability_status",
        "teacher_availability_exclusion",
        ["status"],
    )

    bind = op.get_bind()
    now = utc_now()
    student_ids = bind.execute(sa.text("SELECT id FROM student")).scalars().all()
    for student_id in student_ids:
        bind.execute(
            sa.text(
                "INSERT INTO student_academic_state ("
                "id, student_id, state, reason, effective_at, "
                "created_by, updated_by, version, created_at, updated_at"
                ") VALUES ("
                ":id, :student_id, 'ENROLLED', :reason, :effective_at, "
                "NULL, NULL, 1, :created_at, :updated_at"
                ")"
            ),
            {
                "id": new_uuid7_str(),
                "student_id": student_id,
                "reason": "Migrated from Phase 1; default academic state.",
                "effective_at": now,
                "created_at": now,
                "updated_at": now,
            },
        )


def downgrade() -> None:
    op.drop_index(
        "ix_teacher_availability_status",
        table_name="teacher_availability_exclusion",
    )
    op.drop_index(
        "ix_teacher_availability_call_id",
        table_name="teacher_availability_exclusion",
    )
    op.drop_index(
        "ix_teacher_availability_term_id",
        table_name="teacher_availability_exclusion",
    )
    op.drop_index(
        "ix_teacher_availability_teacher_id",
        table_name="teacher_availability_exclusion",
    )
    op.drop_table("teacher_availability_exclusion")
    op.drop_index(
        "ix_student_academic_state_state",
        table_name="student_academic_state",
    )
    op.drop_table("student_academic_state")
