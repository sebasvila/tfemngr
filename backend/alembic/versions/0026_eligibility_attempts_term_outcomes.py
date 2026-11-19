"""Add call enrolment windows, eligibility decisions, attempts, and term outcomes.

Revision ID: 0026_eligibility_attempts_term_outcomes
Revises: 0025_csv_import_batches
Create Date: 2026-11-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0026_eligibility_attempts_term_outcomes"
down_revision: str | None = "0025_csv_import_batches"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ELIGIBILITY_RESULTS = "'ELIGIBLE', 'NOT_ELIGIBLE'"
_ELIGIBILITY_SOURCES = "'REGISTRAR_RESULT', 'REGISTRAR_ENROLMENT_RECONCILIATION'"
_ATTEMPT_STATUSES = (
    "'ENROLLED', 'UNDER_REVIEW', 'APPROVED_FOR_DEFENCE', 'DEFENDED', "
    "'EXPIRED', 'CLOSED', 'CANCELLED'"
)
_ATTEMPT_SOURCES = "'ORDINARY', 'LATE_ORDINARY', 'ADDITIONAL'"
_ACTIVE_ATTEMPTS = "status IN ('ENROLLED', 'UNDER_REVIEW', 'APPROVED_FOR_DEFENCE', 'DEFENDED')"
_TEM_OUTCOMES = "'PENDING', 'EVALUATED', 'NO_DEFENCE', 'ADMINISTRATIVE_EXCEPTION'"


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    _add_call_enrolment_windows()
    _create_eligibility_decision()
    _create_thesis_attempt()
    _create_term_outcome()


def _add_call_enrolment_windows() -> None:
    if _sqlite():
        with op.batch_alter_table("defence_call", recreate="always") as batch_op:
            batch_op.add_column(
                sa.Column("enrolment_opens_at", sa.DateTime(timezone=True), nullable=True)
            )
            batch_op.add_column(
                sa.Column("enrolment_closes_at", sa.DateTime(timezone=True), nullable=True)
            )
    else:
        op.add_column(
            "defence_call",
            sa.Column("enrolment_opens_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.add_column(
            "defence_call",
            sa.Column("enrolment_closes_at", sa.DateTime(timezone=True), nullable=True),
        )

    op.execute(
        sa.text(
            "UPDATE defence_call SET "
            "enrolment_opens_at = ("
            "SELECT term.enrolment_opens_at FROM term WHERE term.id = defence_call.term_id"
            "), "
            "enrolment_closes_at = ("
            "SELECT term.enrolment_closes_at FROM term WHERE term.id = defence_call.term_id"
            ")"
        )
    )

    if _sqlite():
        with op.batch_alter_table("defence_call", recreate="always") as batch_op:
            batch_op.alter_column(
                "enrolment_opens_at",
                existing_type=sa.DateTime(timezone=True),
                nullable=False,
            )
            batch_op.alter_column(
                "enrolment_closes_at",
                existing_type=sa.DateTime(timezone=True),
                nullable=False,
            )
            batch_op.create_check_constraint(
                "ck_defence_call_enrolment_window",
                "enrolment_opens_at < enrolment_closes_at",
            )
    else:
        op.alter_column(
            "defence_call",
            "enrolment_opens_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
        )
        op.alter_column(
            "defence_call",
            "enrolment_closes_at",
            existing_type=sa.DateTime(timezone=True),
            nullable=False,
        )
        op.create_check_constraint(
            "ck_defence_call_enrolment_window",
            "defence_call",
            "enrolment_opens_at < enrolment_closes_at",
        )
    op.create_index(
        "ix_defence_call_enrolment_window",
        "defence_call",
        ["enrolment_opens_at", "enrolment_closes_at"],
    )


def _create_eligibility_decision() -> None:
    op.create_table(
        "eligibility_decision",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("thesis_id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column("term_id", sa.String(length=36), nullable=False),
        sa.Column("result", sa.String(length=16), nullable=False),
        sa.Column("source", sa.String(length=48), nullable=False),
        sa.Column("reason_code", sa.String(length=40), nullable=True),
        sa.Column("reason_text", sa.Text(), nullable=True),
        sa.Column("external_reference", sa.String(length=80), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("event_id", sa.String(length=36), nullable=True),
        sa.Column("reconciliation_event_id", sa.String(length=36), nullable=True),
        sa.Column("superseded_by_id", sa.String(length=36), nullable=True),
        sa.Column("correction_reason", sa.Text(), nullable=True),
        sa.Column("student_visible", sa.Boolean(), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"result IN ({_ELIGIBILITY_RESULTS})",
            name="ck_eligibility_decision_result",
        ),
        sa.CheckConstraint(
            f"source IN ({_ELIGIBILITY_SOURCES})",
            name="ck_eligibility_decision_source",
        ),
        sa.CheckConstraint("version >= 1", name="ck_eligibility_decision_version"),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["registrar_event.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["reconciliation_event_id"],
            ["registrar_event.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["superseded_by_id"],
            ["eligibility_decision.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "external_reference",
            name="uq_eligibility_decision_external_reference",
        ),
    )
    op.create_index(
        "ix_eligibility_decision_thesis_id",
        "eligibility_decision",
        ["thesis_id"],
    )
    op.create_index(
        "ix_eligibility_decision_student_id",
        "eligibility_decision",
        ["student_id"],
    )
    op.create_index(
        "ix_eligibility_decision_term_id",
        "eligibility_decision",
        ["term_id"],
    )
    op.create_index(
        "ix_eligibility_decision_result",
        "eligibility_decision",
        ["result"],
    )
    op.create_index(
        "ix_eligibility_decision_superseded_by_id",
        "eligibility_decision",
        ["superseded_by_id"],
    )


def _create_thesis_attempt() -> None:
    op.create_table(
        "thesis_attempt",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("thesis_id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column("term_id", sa.String(length=36), nullable=False),
        sa.Column("call_id", sa.String(length=36), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="ENROLLED",
            nullable=False,
        ),
        sa.Column("academic_record_reference", sa.String(length=120), nullable=True),
        sa.Column("enrolment_source", sa.String(length=24), nullable=False),
        sa.Column("enrolment_confirmed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("registrar_event_id", sa.String(length=36), nullable=False),
        sa.Column("late_reason", sa.Text(), nullable=True),
        sa.Column("late_confirmation_reference", sa.String(length=80), nullable=True),
        sa.Column("additional_call_eligible_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancellation_reason", sa.Text(), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN ({_ATTEMPT_STATUSES})",
            name="ck_thesis_attempt_status",
        ),
        sa.CheckConstraint(
            f"enrolment_source IN ({_ATTEMPT_SOURCES})",
            name="ck_thesis_attempt_enrolment_source",
        ),
        sa.CheckConstraint("version >= 1", name="ck_thesis_attempt_version"),
        sa.ForeignKeyConstraint(
            ["call_id"],
            ["defence_call.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["registrar_event_id"],
            ["registrar_event.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "thesis_id",
            "term_id",
            "call_id",
            name="uq_thesis_attempt_thesis_term_call",
        ),
    )
    op.create_index("ix_thesis_attempt_thesis_id", "thesis_attempt", ["thesis_id"])
    op.create_index("ix_thesis_attempt_student_id", "thesis_attempt", ["student_id"])
    op.create_index("ix_thesis_attempt_term_id", "thesis_attempt", ["term_id"])
    op.create_index("ix_thesis_attempt_call_id", "thesis_attempt", ["call_id"])
    op.create_index("ix_thesis_attempt_status", "thesis_attempt", ["status"])
    op.create_index(
        "uq_thesis_attempt_active",
        "thesis_attempt",
        ["thesis_id", "term_id"],
        unique=True,
        sqlite_where=sa.text(_ACTIVE_ATTEMPTS),
        postgresql_where=sa.text(_ACTIVE_ATTEMPTS),
    )


def _create_term_outcome() -> None:
    op.create_table(
        "thesis_term_outcome",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("thesis_id", sa.String(length=36), nullable=False),
        sa.Column("term_id", sa.String(length=36), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("source_event_id", sa.String(length=36), nullable=True),
        sa.Column("source_attempt_id", sa.String(length=36), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("actor_user_id", sa.String(length=36), nullable=True),
        sa.Column("notification_reference", sa.String(length=200), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN ({_TEM_OUTCOMES})",
            name="ck_thesis_term_outcome_status",
        ),
        sa.CheckConstraint("version >= 1", name="ck_thesis_term_outcome_version"),
        sa.ForeignKeyConstraint(
            ["actor_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_attempt_id"],
            ["thesis_attempt.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["source_event_id"],
            ["registrar_event.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "thesis_id",
            "term_id",
            name="uq_thesis_term_outcome_scope",
        ),
    )
    op.create_index(
        "ix_thesis_term_outcome_thesis_id",
        "thesis_term_outcome",
        ["thesis_id"],
    )
    op.create_index(
        "ix_thesis_term_outcome_term_id",
        "thesis_term_outcome",
        ["term_id"],
    )
    op.create_index(
        "ix_thesis_term_outcome_status",
        "thesis_term_outcome",
        ["status"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_thesis_term_outcome_status",
        table_name="thesis_term_outcome",
    )
    op.drop_index(
        "ix_thesis_term_outcome_term_id",
        table_name="thesis_term_outcome",
    )
    op.drop_index(
        "ix_thesis_term_outcome_thesis_id",
        table_name="thesis_term_outcome",
    )
    op.drop_table("thesis_term_outcome")

    op.drop_index("uq_thesis_attempt_active", table_name="thesis_attempt")
    op.drop_index("ix_thesis_attempt_status", table_name="thesis_attempt")
    op.drop_index("ix_thesis_attempt_call_id", table_name="thesis_attempt")
    op.drop_index("ix_thesis_attempt_term_id", table_name="thesis_attempt")
    op.drop_index("ix_thesis_attempt_student_id", table_name="thesis_attempt")
    op.drop_index("ix_thesis_attempt_thesis_id", table_name="thesis_attempt")
    op.drop_table("thesis_attempt")

    op.drop_index(
        "ix_eligibility_decision_superseded_by_id",
        table_name="eligibility_decision",
    )
    op.drop_index(
        "ix_eligibility_decision_result",
        table_name="eligibility_decision",
    )
    op.drop_index(
        "ix_eligibility_decision_term_id",
        table_name="eligibility_decision",
    )
    op.drop_index(
        "ix_eligibility_decision_student_id",
        table_name="eligibility_decision",
    )
    op.drop_index(
        "ix_eligibility_decision_thesis_id",
        table_name="eligibility_decision",
    )
    op.drop_table("eligibility_decision")

    op.drop_index(
        "ix_defence_call_enrolment_window",
        table_name="defence_call",
    )
    if _sqlite():
        with op.batch_alter_table("defence_call", recreate="always") as batch_op:
            batch_op.drop_constraint(
                "ck_defence_call_enrolment_window",
                type_="check",
            )
            batch_op.drop_column("enrolment_closes_at")
            batch_op.drop_column("enrolment_opens_at")
    else:
        op.drop_constraint(
            "ck_defence_call_enrolment_window",
            "defence_call",
            type_="check",
        )
        op.drop_column("defence_call", "enrolment_closes_at")
        op.drop_column("defence_call", "enrolment_opens_at")
