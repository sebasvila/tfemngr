"""Add committee runs, committees, and member snapshots.

Revision ID: 0027_committee_engine
Revises: 0026_eligibility_attempts_term_outcomes
Create Date: 2026-11-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0027_committee_engine"
down_revision: str | None = "0026_eligibility_attempts_term_outcomes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SCOPES = "'CALL', 'SINGLE_ATTEMPT'"
_TRIGGERS = "'MAIN', 'LATE_ENROLMENT', 'ADDITIONAL_CALL'"
_RUN_STATUSES = "'PENDING', 'RUNNING', 'COMPLETED', 'PARTIAL', 'FAILED'"
_COMMITTEE_STATUSES = "'ACTIVE', 'SUPERSEDED', 'CANCELLED'"
_ROLES = "'PRESIDENT', 'FIRST_VOCAL', 'SECOND_VOCAL'"
_ACTIVE_COMMITTEE = "status = 'ACTIVE'"


def upgrade() -> None:
    op.create_table(
        "committee_run",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("call_id", sa.String(length=36), nullable=False),
        sa.Column("term_id", sa.String(length=36), nullable=False),
        sa.Column("scope", sa.String(length=24), nullable=False),
        sa.Column("trigger", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("policy_version", sa.String(length=64), nullable=False),
        sa.Column("parameters_json", sa.Text(), nullable=False),
        sa.Column("service_snapshot_json", sa.Text(), nullable=False),
        sa.Column("availability_snapshot_json", sa.Text(), nullable=False),
        sa.Column("diagnostics_json", sa.Text(), nullable=False),
        sa.Column("requested_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"scope IN ({_SCOPES})", name="ck_committee_run_scope"),
        sa.CheckConstraint(f"trigger IN ({_TRIGGERS})", name="ck_committee_run_trigger"),
        sa.CheckConstraint(f"status IN ({_RUN_STATUSES})", name="ck_committee_run_status"),
        sa.CheckConstraint("version >= 1", name="ck_committee_run_version"),
        sa.ForeignKeyConstraint(
            ["call_id"],
            ["defence_call.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_committee_run_call_id", "committee_run", ["call_id"])
    op.create_index("ix_committee_run_term_id", "committee_run", ["term_id"])
    op.create_index("ix_committee_run_status", "committee_run", ["status"])
    op.create_index("ix_committee_run_created_at", "committee_run", ["created_at"])

    op.create_table(
        "committee",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("run_id", sa.String(length=36), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("term_id", sa.String(length=36), nullable=False),
        sa.Column("call_id", sa.String(length=36), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="ACTIVE",
            nullable=False,
        ),
        sa.Column("policy_version", sa.String(length=64), nullable=False),
        sa.Column("reused_from_committee_id", sa.String(length=36), nullable=True),
        sa.Column("superseded_by_id", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN ({_COMMITTEE_STATUSES})",
            name="ck_committee_status",
        ),
        sa.CheckConstraint("version >= 1", name="ck_committee_version"),
        sa.ForeignKeyConstraint(
            ["attempt_id"],
            ["thesis_attempt.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["call_id"],
            ["defence_call.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["reused_from_committee_id"],
            ["committee.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["committee_run.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["superseded_by_id"],
            ["committee.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("run_id", "attempt_id", name="uq_committee_run_attempt"),
    )
    op.create_index("ix_committee_run_id", "committee", ["run_id"])
    op.create_index("ix_committee_attempt_id", "committee", ["attempt_id"])
    op.create_index("ix_committee_term_id", "committee", ["term_id"])
    op.create_index("ix_committee_call_id", "committee", ["call_id"])
    op.create_index("ix_committee_status", "committee", ["status"])
    op.create_index(
        "ix_committee_reused_from_committee_id",
        "committee",
        ["reused_from_committee_id"],
    )
    op.create_index(
        "ix_committee_superseded_by_id",
        "committee",
        ["superseded_by_id"],
    )
    op.create_index(
        "uq_committee_active_attempt",
        "committee",
        ["attempt_id"],
        unique=True,
        sqlite_where=sa.text(_ACTIVE_COMMITTEE),
        postgresql_where=sa.text(_ACTIVE_COMMITTEE),
    )

    op.create_table(
        "committee_member",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("committee_id", sa.String(length=36), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=24), nullable=False),
        sa.Column("full_time_snapshot", sa.Boolean(), nullable=False),
        sa.Column("area_ids_snapshot", sa.Text(), nullable=False),
        sa.Column("degree_ids_snapshot", sa.Text(), nullable=False),
        sa.Column(
            "service_count_snapshot",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column(
            "weighted_load_snapshot",
            sa.Numeric(precision=12, scale=6),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("rule_trace_json", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"role IN ({_ROLES})", name="ck_committee_member_role"),
        sa.CheckConstraint(
            "service_count_snapshot >= 0",
            name="ck_committee_member_service_count",
        ),
        sa.CheckConstraint("version >= 1", name="ck_committee_member_version"),
        sa.ForeignKeyConstraint(
            ["committee_id"],
            ["committee.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["teacher_id"],
            ["teacher.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("committee_id", "role", name="uq_committee_member_role"),
        sa.UniqueConstraint(
            "committee_id",
            "teacher_id",
            name="uq_committee_member_teacher",
        ),
    )
    op.create_index(
        "ix_committee_member_committee_id",
        "committee_member",
        ["committee_id"],
    )
    op.create_index(
        "ix_committee_member_teacher_id",
        "committee_member",
        ["teacher_id"],
    )
    op.create_index("ix_committee_member_role", "committee_member", ["role"])


def downgrade() -> None:
    op.drop_index("ix_committee_member_role", table_name="committee_member")
    op.drop_index("ix_committee_member_teacher_id", table_name="committee_member")
    op.drop_index("ix_committee_member_committee_id", table_name="committee_member")
    op.drop_table("committee_member")

    op.drop_index("uq_committee_active_attempt", table_name="committee")
    op.drop_index("ix_committee_superseded_by_id", table_name="committee")
    op.drop_index("ix_committee_reused_from_committee_id", table_name="committee")
    op.drop_index("ix_committee_status", table_name="committee")
    op.drop_index("ix_committee_call_id", table_name="committee")
    op.drop_index("ix_committee_term_id", table_name="committee")
    op.drop_index("ix_committee_attempt_id", table_name="committee")
    op.drop_index("ix_committee_run_id", table_name="committee")
    op.drop_table("committee")

    op.drop_index("ix_committee_run_created_at", table_name="committee_run")
    op.drop_index("ix_committee_run_status", table_name="committee_run")
    op.drop_index("ix_committee_run_term_id", table_name="committee_run")
    op.drop_index("ix_committee_run_call_id", table_name="committee_run")
    op.drop_table("committee_run")
