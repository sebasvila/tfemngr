"""Add degree kind, TFE credits, and double-degree base links.

Revision ID: 0015_degree_double_degree
Revises: 0014_discard_disabled_profile_roles
Create Date: 2026-11-03
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0015_degree_double_degree"
down_revision: str | None = "0014_discard_disabled_profile_roles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Existing degrees are single degrees. Their TFE credits are intentionally
    # left null: the current data has no authoritative credit value, and the
    # degree administration work package must collect it before DDST/topic
    # workflows can use the degree.
    with op.batch_alter_table("degree") as batch_op:
        batch_op.add_column(
            sa.Column(
                "kind",
                sa.String(length=16),
                server_default=sa.text("'SINGLE'"),
                nullable=False,
            )
        )
        batch_op.add_column(sa.Column("tfe_credits", sa.Integer(), nullable=True))
        batch_op.create_check_constraint(
            "ck_degree_kind",
            "kind IN ('SINGLE', 'DOUBLE')",
        )
        batch_op.create_check_constraint(
            "ck_degree_tfe_credits",
            "tfe_credits IS NULL OR tfe_credits > 0",
        )

    op.create_table(
        "double_degree_base",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("double_degree_id", sa.String(length=36), nullable=False),
        sa.Column("base_degree_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "position IN (1, 2)",
            name="ck_double_degree_base_position",
        ),
        sa.CheckConstraint(
            "double_degree_id <> base_degree_id",
            name="ck_double_degree_base_distinct",
        ),
        sa.ForeignKeyConstraint(
            ["base_degree_id"],
            ["degree.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["double_degree_id"],
            ["degree.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "double_degree_id",
            "base_degree_id",
            name="uq_double_degree_base_pair",
        ),
        sa.UniqueConstraint(
            "double_degree_id",
            "position",
            name="uq_double_degree_base_position",
        ),
    )
    op.create_index(
        "ix_double_degree_base_base_degree_id",
        "double_degree_base",
        ["base_degree_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_double_degree_base_base_degree_id",
        table_name="double_degree_base",
    )
    op.drop_table("double_degree_base")

    with op.batch_alter_table("degree") as batch_op:
        batch_op.drop_constraint("ck_degree_tfe_credits", type_="check")
        batch_op.drop_constraint("ck_degree_kind", type_="check")
        batch_op.drop_column("tfe_credits")
        batch_op.drop_column("kind")
