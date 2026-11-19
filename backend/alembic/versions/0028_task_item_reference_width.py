"""Widen registrar task item external references.

Committee reconciliation items use a run-scoped reference of the form
``committee-run:{run_id}:attempt:{attempt_id}``, which is longer than the
original 80-character column.

Revision ID: 0028_task_item_reference_width
Revises: 0027_committee_engine
Create Date: 2026-11-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0028_task_item_reference_width"
down_revision: str | None = "0027_committee_engine"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("registrar_task_item") as batch:
        batch.alter_column(
            "external_reference",
            existing_type=sa.String(length=80),
            type_=sa.String(length=200),
            existing_nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("registrar_task_item") as batch:
        batch.alter_column(
            "external_reference",
            existing_type=sa.String(length=200),
            type_=sa.String(length=80),
            existing_nullable=False,
        )
