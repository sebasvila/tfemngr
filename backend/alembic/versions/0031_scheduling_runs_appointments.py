"""Add scheduling runs and defence appointments.

Revision ID: 0031_scheduling_runs_appointments
Revises: 0030_replacement_scope_and_targets
Create Date: 2026-11-20
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0031_scheduling_runs_appointments"
down_revision: str | None = "0030_replacement_scope_and_targets"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_RUN_SCOPES = "'CALL', 'SINGLE_ATTEMPT'"
_RUN_TRIGGERS = "'MAIN', 'LATE_ENROLMENT', 'ADDITIONAL_CALL'"
_RUN_STATUSES = "'PENDING', 'RUNNING', 'COMPLETED', 'INFEASIBLE', 'UNKNOWN', 'FAILED'"
_SOLVER_STATUSES = "'OPTIMAL', 'FEASIBLE', 'INFEASIBLE', 'UNKNOWN'"
_APPOINTMENT_STATES = "'PROVISIONAL', 'CONFIRMED', 'CANCELLED', 'SUPERSEDED'"
_APPOINTMENT_SOURCES = "'SCHEDULING_RUN', 'MANUAL_MOVE', 'MANUAL_RESCHEDULE', 'REPLACEMENT'"
_ACTIVE_RUN = "status IN ('PENDING', 'RUNNING')"
_ACTIVE_APPOINTMENT = "state IN ('PROVISIONAL', 'CONFIRMED')"


def upgrade() -> None:
    _create_scheduling_run()
    _create_defence_appointment()


def _create_scheduling_run() -> None:
    op.create_table(
        "scheduling_run",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("call_id", sa.String(length=36), nullable=False),
        sa.Column("term_id", sa.String(length=36), nullable=False),
        sa.Column("scope", sa.String(length=24), nullable=False),
        sa.Column("trigger", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("solver_status", sa.String(length=16), nullable=True),
        sa.Column("policy_version", sa.String(length=64), nullable=False),
        sa.Column("parameters_json", sa.Text(), nullable=False),
        sa.Column("targets_json", sa.Text(), nullable=False),
        sa.Column("slot_snapshot_json", sa.Text(), nullable=False),
        sa.Column("room_snapshot_json", sa.Text(), nullable=False),
        sa.Column("blackout_snapshot_json", sa.Text(), nullable=False),
        sa.Column("availability_snapshot_json", sa.Text(), nullable=False),
        sa.Column("fixed_appointments_snapshot_json", sa.Text(), nullable=False),
        sa.Column("plan_snapshot_json", sa.Text(), nullable=False),
        sa.Column("diagnostics_json", sa.Text(), nullable=False),
        sa.Column("target_count", sa.Integer(), nullable=False),
        sa.Column("assigned_count", sa.Integer(), nullable=False),
        sa.Column("created_count", sa.Integer(), nullable=False),
        sa.Column("changed_count", sa.Integer(), nullable=False),
        sa.Column("diagnostic_count", sa.Integer(), nullable=False),
        sa.Column("objective_value", sa.BigInteger(), nullable=True),
        sa.Column("input_fingerprint", sa.String(length=64), nullable=True),
        sa.Column("requested_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("claimed_by", sa.String(length=100), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("max_attempts", sa.Integer(), nullable=False),
        sa.Column("error_code", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"scope IN ({_RUN_SCOPES})",
            name="ck_scheduling_run_scope",
        ),
        sa.CheckConstraint(
            f"trigger IN ({_RUN_TRIGGERS})",
            name="ck_scheduling_run_trigger",
        ),
        sa.CheckConstraint(
            f"status IN ({_RUN_STATUSES})",
            name="ck_scheduling_run_status",
        ),
        sa.CheckConstraint(
            f"solver_status IS NULL OR solver_status IN ({_SOLVER_STATUSES})",
            name="ck_scheduling_run_solver_status",
        ),
        sa.CheckConstraint("target_count >= 0", name="ck_scheduling_run_target_count"),
        sa.CheckConstraint("assigned_count >= 0", name="ck_scheduling_run_assigned_count"),
        sa.CheckConstraint("created_count >= 0", name="ck_scheduling_run_created_count"),
        sa.CheckConstraint("changed_count >= 0", name="ck_scheduling_run_changed_count"),
        sa.CheckConstraint(
            "diagnostic_count >= 0",
            name="ck_scheduling_run_diagnostic_count",
        ),
        sa.CheckConstraint("attempts >= 0", name="ck_scheduling_run_attempts"),
        sa.CheckConstraint("max_attempts >= 1", name="ck_scheduling_run_max_attempts"),
        sa.CheckConstraint("version >= 1", name="ck_scheduling_run_version"),
        sa.ForeignKeyConstraint(
            ["call_id"],
            ["defence_call.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_scheduling_run_call_id", "scheduling_run", ["call_id"])
    op.create_index("ix_scheduling_run_term_id", "scheduling_run", ["term_id"])
    op.create_index("ix_scheduling_run_status", "scheduling_run", ["status"])
    op.create_index("ix_scheduling_run_created_at", "scheduling_run", ["created_at"])
    op.create_index(
        "uq_scheduling_run_active_call",
        "scheduling_run",
        ["call_id"],
        unique=True,
        sqlite_where=sa.text(_ACTIVE_RUN),
        postgresql_where=sa.text(_ACTIVE_RUN),
    )


def _create_defence_appointment() -> None:
    op.create_table(
        "defence_appointment",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("committee_id", sa.String(length=36), nullable=False),
        sa.Column("call_id", sa.String(length=36), nullable=False),
        sa.Column("slot_id", sa.String(length=36), nullable=False),
        sa.Column("room_id", sa.String(length=36), nullable=False),
        sa.Column("run_id", sa.String(length=36), nullable=True),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("source", sa.String(length=24), nullable=False),
        sa.Column("pinned", sa.Boolean(), nullable=False),
        sa.Column("confirmed_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancel_reason", sa.Text(), nullable=True),
        sa.Column("superseded_by_id", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"state IN ({_APPOINTMENT_STATES})",
            name="ck_defence_appointment_state",
        ),
        sa.CheckConstraint(
            f"source IN ({_APPOINTMENT_SOURCES})",
            name="ck_defence_appointment_source",
        ),
        sa.CheckConstraint("version >= 1", name="ck_defence_appointment_version"),
        sa.ForeignKeyConstraint(
            ["attempt_id"],
            ["thesis_attempt.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["committee_id"],
            ["committee.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["call_id"],
            ["defence_call.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["slot_id"],
            ["defence_slot.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["room_id"],
            ["room.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["scheduling_run.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["confirmed_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["cancelled_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["superseded_by_id"],
            ["defence_appointment.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_defence_appointment_attempt_id",
        "defence_appointment",
        ["attempt_id"],
    )
    op.create_index(
        "ix_defence_appointment_committee_id",
        "defence_appointment",
        ["committee_id"],
    )
    op.create_index(
        "ix_defence_appointment_call_id",
        "defence_appointment",
        ["call_id"],
    )
    op.create_index(
        "ix_defence_appointment_slot_id",
        "defence_appointment",
        ["slot_id"],
    )
    op.create_index(
        "ix_defence_appointment_room_id",
        "defence_appointment",
        ["room_id"],
    )
    op.create_index(
        "ix_defence_appointment_run_id",
        "defence_appointment",
        ["run_id"],
    )
    op.create_index(
        "ix_defence_appointment_state",
        "defence_appointment",
        ["state"],
    )
    op.create_index(
        "ix_defence_appointment_superseded_by_id",
        "defence_appointment",
        ["superseded_by_id"],
    )
    op.create_index(
        "uq_defence_appointment_active_attempt",
        "defence_appointment",
        ["attempt_id"],
        unique=True,
        sqlite_where=sa.text(_ACTIVE_APPOINTMENT),
        postgresql_where=sa.text(_ACTIVE_APPOINTMENT),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_defence_appointment_active_attempt",
        table_name="defence_appointment",
    )
    op.drop_index(
        "ix_defence_appointment_superseded_by_id",
        table_name="defence_appointment",
    )
    op.drop_index("ix_defence_appointment_state", table_name="defence_appointment")
    op.drop_index("ix_defence_appointment_run_id", table_name="defence_appointment")
    op.drop_index("ix_defence_appointment_room_id", table_name="defence_appointment")
    op.drop_index("ix_defence_appointment_slot_id", table_name="defence_appointment")
    op.drop_index("ix_defence_appointment_call_id", table_name="defence_appointment")
    op.drop_index(
        "ix_defence_appointment_committee_id",
        table_name="defence_appointment",
    )
    op.drop_index(
        "ix_defence_appointment_attempt_id",
        table_name="defence_appointment",
    )
    op.drop_table("defence_appointment")
    op.drop_index("uq_scheduling_run_active_call", table_name="scheduling_run")
    op.drop_index("ix_scheduling_run_created_at", table_name="scheduling_run")
    op.drop_index("ix_scheduling_run_status", table_name="scheduling_run")
    op.drop_index("ix_scheduling_run_term_id", table_name="scheduling_run")
    op.drop_index("ix_scheduling_run_call_id", table_name="scheduling_run")
    op.drop_table("scheduling_run")
