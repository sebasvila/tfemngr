"""Add committee issue decisions and replacement execution semantics.

Revision ID: 0034_committee_issue_decisions
Revises: 0033_defence_call_issue_cutoff
Create Date: 2026-11-23
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0034_committee_issue_decisions"
down_revision: str | None = "0033_defence_call_issue_cutoff"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ISSUE_STATUSES = "'OPEN', 'REPLACEMENT_PENDING', 'RESOLVED', 'DISMISSED', 'WITHDRAWN'"
_LEGACY_ISSUE_STATUSES = "'OPEN', 'RESOLVED', 'DISMISSED', 'WITHDRAWN'"
_REPLACEMENT_STATUSES = "'PENDING', 'COMPLETED', 'REJECTED'"
_LEGACY_REPLACEMENT_STATUSES = "'PENDING', 'APPROVED', 'REJECTED'"


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    _upgrade_issue()
    _prepare_replacement_status_upgrade()
    op.execute("UPDATE committee_replacement SET status = 'COMPLETED' WHERE status = 'APPROVED'")
    _finish_replacement_status_upgrade()


def _upgrade_issue() -> None:
    if _sqlite():
        with op.batch_alter_table("committee_issue", recreate="always") as batch:
            batch.add_column(sa.Column("decided_by_user_id", sa.String(length=36), nullable=True))
            batch.add_column(sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True))
            batch.add_column(sa.Column("decision_reason", sa.Text(), nullable=True))
            batch.create_foreign_key(
                "fk_committee_issue_decided_by",
                "auth_user",
                ["decided_by_user_id"],
                ["id"],
                ondelete="SET NULL",
            )
            batch.alter_column(
                "status",
                existing_type=sa.String(length=16),
                type_=sa.String(length=24),
                existing_nullable=False,
            )
            batch.drop_constraint("ck_committee_issue_status", type_="check")
            batch.create_check_constraint(
                "ck_committee_issue_status",
                f"status IN ({_ISSUE_STATUSES})",
            )
    else:
        op.add_column(
            "committee_issue",
            sa.Column("decided_by_user_id", sa.String(length=36), nullable=True),
        )
        op.add_column(
            "committee_issue",
            sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.add_column(
            "committee_issue",
            sa.Column("decision_reason", sa.Text(), nullable=True),
        )
        op.create_foreign_key(
            "fk_committee_issue_decided_by",
            "committee_issue",
            "auth_user",
            ["decided_by_user_id"],
            ["id"],
            ondelete="SET NULL",
        )
        op.alter_column(
            "committee_issue",
            "status",
            existing_type=sa.String(length=16),
            type_=sa.String(length=24),
            existing_nullable=False,
        )
        op.drop_constraint(
            "ck_committee_issue_status",
            "committee_issue",
            type_="check",
        )
        op.create_check_constraint(
            "ck_committee_issue_status",
            "committee_issue",
            f"status IN ({_ISSUE_STATUSES})",
        )


def _prepare_replacement_status_upgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("committee_replacement", recreate="always") as batch:
            batch.alter_column(
                "approved_by_user_id",
                new_column_name="completed_by_user_id",
            )
            batch.alter_column(
                "approved_at",
                new_column_name="completed_at",
            )
            batch.drop_constraint("ck_committee_replacement_status", type_="check")
    else:
        op.drop_constraint(
            "ck_committee_replacement_status",
            "committee_replacement",
            type_="check",
        )
        op.alter_column(
            "committee_replacement",
            "approved_by_user_id",
            new_column_name="completed_by_user_id",
        )
        op.alter_column(
            "committee_replacement",
            "approved_at",
            new_column_name="completed_at",
        )


def _finish_replacement_status_upgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("committee_replacement", recreate="always") as batch:
            batch.create_check_constraint(
                "ck_committee_replacement_status",
                f"status IN ({_REPLACEMENT_STATUSES})",
            )
    else:
        op.create_check_constraint(
            "ck_committee_replacement_status",
            "committee_replacement",
            f"status IN ({_REPLACEMENT_STATUSES})",
        )


def downgrade() -> None:
    op.execute("UPDATE committee_issue SET status = 'OPEN' WHERE status = 'REPLACEMENT_PENDING'")
    _downgrade_issue()
    _prepare_replacement_status_downgrade()
    op.execute("UPDATE committee_replacement SET status = 'APPROVED' WHERE status = 'COMPLETED'")
    _finish_replacement_status_downgrade()


def _downgrade_issue() -> None:
    if _sqlite():
        with op.batch_alter_table("committee_issue", recreate="always") as batch:
            batch.drop_constraint(
                "fk_committee_issue_decided_by",
                type_="foreignkey",
            )
            batch.drop_constraint("ck_committee_issue_status", type_="check")
            batch.alter_column(
                "status",
                existing_type=sa.String(length=24),
                type_=sa.String(length=16),
                existing_nullable=False,
            )
            batch.create_check_constraint(
                "ck_committee_issue_status",
                f"status IN ({_LEGACY_ISSUE_STATUSES})",
            )
            batch.drop_column("decision_reason")
            batch.drop_column("decided_at")
            batch.drop_column("decided_by_user_id")
    else:
        op.drop_constraint(
            "fk_committee_issue_decided_by",
            "committee_issue",
            type_="foreignkey",
        )
        op.drop_constraint(
            "ck_committee_issue_status",
            "committee_issue",
            type_="check",
        )
        op.alter_column(
            "committee_issue",
            "status",
            existing_type=sa.String(length=24),
            type_=sa.String(length=16),
            existing_nullable=False,
        )
        op.create_check_constraint(
            "ck_committee_issue_status",
            "committee_issue",
            f"status IN ({_LEGACY_ISSUE_STATUSES})",
        )
        op.drop_column("committee_issue", "decision_reason")
        op.drop_column("committee_issue", "decided_at")
        op.drop_column("committee_issue", "decided_by_user_id")


def _prepare_replacement_status_downgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("committee_replacement", recreate="always") as batch:
            batch.alter_column(
                "completed_by_user_id",
                new_column_name="approved_by_user_id",
            )
            batch.alter_column(
                "completed_at",
                new_column_name="approved_at",
            )
            batch.drop_constraint("ck_committee_replacement_status", type_="check")
    else:
        op.drop_constraint(
            "ck_committee_replacement_status",
            "committee_replacement",
            type_="check",
        )
        op.alter_column(
            "committee_replacement",
            "completed_by_user_id",
            new_column_name="approved_by_user_id",
        )
        op.alter_column(
            "committee_replacement",
            "completed_at",
            new_column_name="approved_at",
        )


def _finish_replacement_status_downgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("committee_replacement", recreate="always") as batch:
            batch.create_check_constraint(
                "ck_committee_replacement_status",
                f"status IN ({_LEGACY_REPLACEMENT_STATUSES})",
            )
    else:
        op.create_check_constraint(
            "ck_committee_replacement_status",
            "committee_replacement",
            f"status IN ({_LEGACY_REPLACEMENT_STATUSES})",
        )
