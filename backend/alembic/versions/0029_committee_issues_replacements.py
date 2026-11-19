"""Add committee issues, replacements, and the replacement run trigger.

Revision ID: 0029_committee_issues_replacements
Revises: 0028_task_item_reference_width
Create Date: 2026-11-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0029_committee_issues_replacements"
down_revision: str | None = "0028_task_item_reference_width"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_TRIGGERS = "'MAIN', 'LATE_ENROLMENT', 'ADDITIONAL_CALL', 'REPLACEMENT'"
_ISSUE_STATUSES = "'OPEN', 'RESOLVED', 'DISMISSED', 'WITHDRAWN'"
_REPLACEMENT_STATUSES = "'PENDING', 'APPROVED', 'REJECTED'"
_REPLACEMENT_MODES = "'PRE_SCHEDULING', 'POST_SCHEDULING_FIXED', 'POST_SCHEDULING_MOVABLE'"


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    _add_replacement_trigger()
    _create_committee_issue()
    _create_committee_replacement()


def _add_replacement_trigger() -> None:
    if _sqlite():
        with op.batch_alter_table("committee_run", recreate="always") as batch_op:
            batch_op.drop_constraint("ck_committee_run_trigger", type_="check")
            batch_op.create_check_constraint(
                "ck_committee_run_trigger",
                f"trigger IN ({_TRIGGERS})",
            )
    else:
        op.drop_constraint(
            "ck_committee_run_trigger",
            "committee_run",
            type_="check",
        )
        op.create_check_constraint(
            "ck_committee_run_trigger",
            "committee_run",
            f"trigger IN ({_TRIGGERS})",
        )


def _create_committee_issue() -> None:
    op.create_table(
        "committee_issue",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("committee_id", sa.String(length=36), nullable=False),
        sa.Column("committee_member_id", sa.String(length=36), nullable=True),
        sa.Column("teacher_id", sa.String(length=36), nullable=False),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="OPEN",
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN ({_ISSUE_STATUSES})",
            name="ck_committee_issue_status",
        ),
        sa.CheckConstraint("version >= 1", name="ck_committee_issue_version"),
        sa.ForeignKeyConstraint(
            ["committee_id"],
            ["committee.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["committee_member_id"],
            ["committee_member.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["teacher_id"],
            ["teacher.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_committee_issue_committee_id", "committee_issue", ["committee_id"])
    op.create_index(
        "ix_committee_issue_committee_member_id",
        "committee_issue",
        ["committee_member_id"],
    )
    op.create_index("ix_committee_issue_teacher_id", "committee_issue", ["teacher_id"])
    op.create_index("ix_committee_issue_status", "committee_issue", ["status"])
    op.create_index("ix_committee_issue_created_at", "committee_issue", ["created_at"])


def _create_committee_replacement() -> None:
    op.create_table(
        "committee_replacement",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("issue_id", sa.String(length=36), nullable=True),
        sa.Column("old_committee_id", sa.String(length=36), nullable=False),
        sa.Column("new_committee_id", sa.String(length=36), nullable=True),
        sa.Column("run_id", sa.String(length=36), nullable=True),
        sa.Column(
            "mode",
            sa.String(length=32),
            server_default="PRE_SCHEDULING",
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("requested_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("approved_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revalidation_json", sa.Text(), nullable=False),
        sa.Column("diagnostics_json", sa.Text(), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"mode IN ({_REPLACEMENT_MODES})",
            name="ck_committee_replacement_mode",
        ),
        sa.CheckConstraint(
            f"status IN ({_REPLACEMENT_STATUSES})",
            name="ck_committee_replacement_status",
        ),
        sa.CheckConstraint("version >= 1", name="ck_committee_replacement_version"),
        sa.ForeignKeyConstraint(
            ["approved_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["issue_id"],
            ["committee_issue.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["new_committee_id"],
            ["committee.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["old_committee_id"],
            ["committee.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["committee_run.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_committee_replacement_issue_id",
        "committee_replacement",
        ["issue_id"],
    )
    op.create_index(
        "ix_committee_replacement_old_committee_id",
        "committee_replacement",
        ["old_committee_id"],
    )
    op.create_index(
        "ix_committee_replacement_new_committee_id",
        "committee_replacement",
        ["new_committee_id"],
    )
    op.create_index(
        "ix_committee_replacement_run_id",
        "committee_replacement",
        ["run_id"],
    )
    op.create_index(
        "ix_committee_replacement_status",
        "committee_replacement",
        ["status"],
    )
    op.create_index(
        "ix_committee_replacement_created_at",
        "committee_replacement",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_committee_replacement_created_at",
        table_name="committee_replacement",
    )
    op.drop_index(
        "ix_committee_replacement_status",
        table_name="committee_replacement",
    )
    op.drop_index(
        "ix_committee_replacement_run_id",
        table_name="committee_replacement",
    )
    op.drop_index(
        "ix_committee_replacement_new_committee_id",
        table_name="committee_replacement",
    )
    op.drop_index(
        "ix_committee_replacement_old_committee_id",
        table_name="committee_replacement",
    )
    op.drop_index(
        "ix_committee_replacement_issue_id",
        table_name="committee_replacement",
    )
    op.drop_table("committee_replacement")

    op.drop_index("ix_committee_issue_created_at", table_name="committee_issue")
    op.drop_index("ix_committee_issue_status", table_name="committee_issue")
    op.drop_index("ix_committee_issue_teacher_id", table_name="committee_issue")
    op.drop_index(
        "ix_committee_issue_committee_member_id",
        table_name="committee_issue",
    )
    op.drop_index("ix_committee_issue_committee_id", table_name="committee_issue")
    op.drop_table("committee_issue")

    if _sqlite():
        with op.batch_alter_table("committee_run", recreate="always") as batch_op:
            batch_op.drop_constraint("ck_committee_run_trigger", type_="check")
            batch_op.create_check_constraint(
                "ck_committee_run_trigger",
                "trigger IN ('MAIN', 'LATE_ENROLMENT', 'ADDITIONAL_CALL')",
            )
    else:
        op.drop_constraint(
            "ck_committee_run_trigger",
            "committee_run",
            type_="check",
        )
        op.create_check_constraint(
            "ck_committee_run_trigger",
            "committee_run",
            "trigger IN ('MAIN', 'LATE_ENROLMENT', 'ADDITIONAL_CALL')",
        )
