"""Track authenticated acceptance actors on thesis agreements.

Revision ID: 0018_agreement_acceptance
Revises: 0017_requests_theses
Create Date: 2026-11-04
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0018_agreement_acceptance"
down_revision: str | None = "0017_requests_theses"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("thesis_agreement") as batch_op:
        batch_op.add_column(
            sa.Column("student_accepted_by_user_id", sa.String(length=36), nullable=True)
        )
        batch_op.add_column(
            sa.Column("approver_accepted_by_user_id", sa.String(length=36), nullable=True)
        )
        batch_op.add_column(
            sa.Column("student_accepted_thesis_version", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("approver_accepted_thesis_version", sa.Integer(), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_thesis_agreement_student_acceptor",
            "auth_user",
            ["student_accepted_by_user_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            "fk_thesis_agreement_approver_acceptor",
            "auth_user",
            ["approver_accepted_by_user_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    with op.batch_alter_table("thesis_agreement") as batch_op:
        batch_op.drop_constraint(
            "fk_thesis_agreement_approver_acceptor",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_thesis_agreement_student_acceptor",
            type_="foreignkey",
        )
        batch_op.drop_column("approver_accepted_thesis_version")
        batch_op.drop_column("student_accepted_thesis_version")
        batch_op.drop_column("approver_accepted_by_user_id")
        batch_op.drop_column("student_accepted_by_user_id")
