"""Add the call-scoped committee issue cutoff.

Revision ID: 0033_defence_call_issue_cutoff
Revises: 0032_post_scheduling_replacement_links
Create Date: 2026-11-21
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0033_defence_call_issue_cutoff"
down_revision: str | None = "0032_post_scheduling_replacement_links"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("defence_call", recreate="always") as batch:
            batch.add_column(
                sa.Column(
                    "issue_cutoff_weeks",
                    sa.Integer(),
                    server_default="2",
                    nullable=False,
                )
            )
            batch.create_check_constraint(
                "ck_defence_call_issue_cutoff_weeks",
                "issue_cutoff_weeks >= 0 AND issue_cutoff_weeks <= 52",
            )
    else:
        op.add_column(
            "defence_call",
            sa.Column(
                "issue_cutoff_weeks",
                sa.Integer(),
                server_default="2",
                nullable=False,
            ),
        )
        op.create_check_constraint(
            "ck_defence_call_issue_cutoff_weeks",
            "defence_call",
            "issue_cutoff_weeks >= 0 AND issue_cutoff_weeks <= 52",
        )


def downgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("defence_call", recreate="always") as batch:
            batch.drop_constraint(
                "ck_defence_call_issue_cutoff_weeks",
                type_="check",
            )
            batch.drop_column("issue_cutoff_weeks")
    else:
        op.drop_constraint(
            "ck_defence_call_issue_cutoff_weeks",
            "defence_call",
            type_="check",
        )
        op.drop_column("defence_call", "issue_cutoff_weeks")
