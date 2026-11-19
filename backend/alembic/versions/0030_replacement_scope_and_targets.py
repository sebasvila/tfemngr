"""Add replacement scope, target member, requested teacher, and decision reason.

Revision ID: 0030_replacement_scope_and_targets
Revises: 0029_committee_issues_replacements
Create Date: 2026-11-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0030_replacement_scope_and_targets"
down_revision: str | None = "0029_committee_issues_replacements"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SCOPES = "'SINGLE_MEMBER', 'FULL_COMMITTEE'"


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("committee_replacement", recreate="always") as batch:
            batch.add_column(
                sa.Column(
                    "scope",
                    sa.String(length=24),
                    server_default="SINGLE_MEMBER",
                    nullable=False,
                )
            )
            batch.add_column(
                sa.Column("replaced_committee_member_id", sa.String(length=36), nullable=True)
            )
            batch.add_column(sa.Column("requested_teacher_id", sa.String(length=36), nullable=True))
            batch.add_column(sa.Column("decision_reason", sa.Text(), nullable=True))
            batch.create_check_constraint(
                "ck_committee_replacement_scope",
                f"scope IN ({_SCOPES})",
            )
            batch.create_foreign_key(
                "fk_committee_replacement_replaced_member",
                "committee_member",
                ["replaced_committee_member_id"],
                ["id"],
                ondelete="SET NULL",
            )
            batch.create_foreign_key(
                "fk_committee_replacement_requested_teacher",
                "teacher",
                ["requested_teacher_id"],
                ["id"],
                ondelete="SET NULL",
            )
    else:
        op.add_column(
            "committee_replacement",
            sa.Column(
                "scope",
                sa.String(length=24),
                server_default="SINGLE_MEMBER",
                nullable=False,
            ),
        )
        op.add_column(
            "committee_replacement",
            sa.Column("replaced_committee_member_id", sa.String(length=36), nullable=True),
        )
        op.add_column(
            "committee_replacement",
            sa.Column("requested_teacher_id", sa.String(length=36), nullable=True),
        )
        op.add_column(
            "committee_replacement",
            sa.Column("decision_reason", sa.Text(), nullable=True),
        )
        op.create_check_constraint(
            "ck_committee_replacement_scope",
            "committee_replacement",
            f"scope IN ({_SCOPES})",
        )
        op.create_foreign_key(
            "fk_committee_replacement_replaced_member",
            "committee_replacement",
            "committee_member",
            ["replaced_committee_member_id"],
            ["id"],
            ondelete="SET NULL",
        )
        op.create_foreign_key(
            "fk_committee_replacement_requested_teacher",
            "committee_replacement",
            "teacher",
            ["requested_teacher_id"],
            ["id"],
            ondelete="SET NULL",
        )
    op.create_index(
        "ix_committee_replacement_scope",
        "committee_replacement",
        ["scope"],
    )
    op.create_index(
        "ix_committee_replacement_replaced_member_id",
        "committee_replacement",
        ["replaced_committee_member_id"],
    )
    op.create_index(
        "ix_committee_replacement_requested_teacher_id",
        "committee_replacement",
        ["requested_teacher_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_committee_replacement_requested_teacher_id",
        table_name="committee_replacement",
    )
    op.drop_index(
        "ix_committee_replacement_replaced_member_id",
        table_name="committee_replacement",
    )
    op.drop_index(
        "ix_committee_replacement_scope",
        table_name="committee_replacement",
    )
    if _sqlite():
        with op.batch_alter_table("committee_replacement", recreate="always") as batch:
            batch.drop_constraint(
                "fk_committee_replacement_requested_teacher",
                type_="foreignkey",
            )
            batch.drop_constraint(
                "fk_committee_replacement_replaced_member",
                type_="foreignkey",
            )
            batch.drop_constraint(
                "ck_committee_replacement_scope",
                type_="check",
            )
            batch.drop_column("decision_reason")
            batch.drop_column("requested_teacher_id")
            batch.drop_column("replaced_committee_member_id")
            batch.drop_column("scope")
    else:
        op.drop_constraint(
            "fk_committee_replacement_requested_teacher",
            "committee_replacement",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_committee_replacement_replaced_member",
            "committee_replacement",
            type_="foreignkey",
        )
        op.drop_constraint(
            "ck_committee_replacement_scope",
            "committee_replacement",
            type_="check",
        )
        op.drop_column("committee_replacement", "decision_reason")
        op.drop_column("committee_replacement", "requested_teacher_id")
        op.drop_column("committee_replacement", "replaced_committee_member_id")
        op.drop_column("committee_replacement", "scope")
