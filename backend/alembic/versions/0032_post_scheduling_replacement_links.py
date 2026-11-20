"""Add post-scheduling replacement appointment links.

Revision ID: 0032_post_scheduling_replacement_links
Revises: 0031_scheduling_runs_appointments
Create Date: 2026-11-20
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0032_post_scheduling_replacement_links"
down_revision: str | None = "0031_scheduling_runs_appointments"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("committee_replacement", recreate="always") as batch:
            batch.add_column(sa.Column("old_appointment_id", sa.String(length=36), nullable=True))
            batch.add_column(sa.Column("new_appointment_id", sa.String(length=36), nullable=True))
            batch.create_foreign_key(
                "fk_committee_replacement_old_appointment",
                "defence_appointment",
                ["old_appointment_id"],
                ["id"],
                ondelete="SET NULL",
            )
            batch.create_foreign_key(
                "fk_committee_replacement_new_appointment",
                "defence_appointment",
                ["new_appointment_id"],
                ["id"],
                ondelete="SET NULL",
            )
    else:
        op.add_column(
            "committee_replacement",
            sa.Column("old_appointment_id", sa.String(length=36), nullable=True),
        )
        op.add_column(
            "committee_replacement",
            sa.Column("new_appointment_id", sa.String(length=36), nullable=True),
        )
        op.create_foreign_key(
            "fk_committee_replacement_old_appointment",
            "committee_replacement",
            "defence_appointment",
            ["old_appointment_id"],
            ["id"],
            ondelete="SET NULL",
        )
        op.create_foreign_key(
            "fk_committee_replacement_new_appointment",
            "committee_replacement",
            "defence_appointment",
            ["new_appointment_id"],
            ["id"],
            ondelete="SET NULL",
        )
    op.create_index(
        "ix_committee_replacement_old_appointment_id",
        "committee_replacement",
        ["old_appointment_id"],
    )
    op.create_index(
        "ix_committee_replacement_new_appointment_id",
        "committee_replacement",
        ["new_appointment_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_committee_replacement_new_appointment_id",
        table_name="committee_replacement",
    )
    op.drop_index(
        "ix_committee_replacement_old_appointment_id",
        table_name="committee_replacement",
    )
    if _sqlite():
        with op.batch_alter_table("committee_replacement", recreate="always") as batch:
            batch.drop_constraint(
                "fk_committee_replacement_new_appointment",
                type_="foreignkey",
            )
            batch.drop_constraint(
                "fk_committee_replacement_old_appointment",
                type_="foreignkey",
            )
            batch.drop_column("new_appointment_id")
            batch.drop_column("old_appointment_id")
    else:
        op.drop_constraint(
            "fk_committee_replacement_new_appointment",
            "committee_replacement",
            type_="foreignkey",
        )
        op.drop_constraint(
            "fk_committee_replacement_old_appointment",
            "committee_replacement",
            type_="foreignkey",
        )
        op.drop_column("committee_replacement", "new_appointment_id")
        op.drop_column("committee_replacement", "old_appointment_id")
