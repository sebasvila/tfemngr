"""Require external profiles to remain active.

Revision ID: 0012_external_profile_active
Revises: 0011_user_profiles
Create Date: 2026-10-30
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0012_external_profile_active"
down_revision: str | None = "0011_user_profiles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    connection = op.get_bind()
    # Earlier builds allowed External profiles to be archived. They have no
    # account and are always available as historical persons, so reactivate
    # them before enforcing the new invariant.
    connection.execute(
        sa.text("UPDATE external_person SET status = 'ACTIVE' WHERE status != 'ACTIVE'")
    )

    with op.batch_alter_table("external_person") as batch_op:
        batch_op.drop_constraint("ck_external_person_status", type_="check")
        batch_op.create_check_constraint(
            "ck_external_person_status",
            "status = 'ACTIVE'",
        )


def downgrade() -> None:
    with op.batch_alter_table("external_person") as batch_op:
        batch_op.drop_constraint("ck_external_person_status", type_="check")
        batch_op.create_check_constraint(
            "ck_external_person_status",
            "status IN ('ACTIVE', 'DISABLED')",
        )
