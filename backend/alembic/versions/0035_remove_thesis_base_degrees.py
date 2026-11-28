"""Remove base-degree snapshots from double-degree theses.

Revision ID: 0035_remove_thesis_base_degrees
Revises: 0034_committee_issue_decisions
Create Date: 2026-11-28
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0035_remove_thesis_base_degrees"
down_revision: str | None = "0034_committee_issue_decisions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # A double degree is the thesis's single primary degree. Base degrees are
    # reference configuration used for credits and teacher matching, not thesis
    # snapshots. Normalize existing registrar tasks before dropping the rows.
    op.execute(
        sa.text(
            """
            UPDATE registrar_task
            SET degree_codes = (
                SELECT td.code
                FROM thesis_degree AS td
                WHERE td.thesis_id = registrar_task.thesis_id
                  AND td.kind = 'PRIMARY'
                ORDER BY td.code
                LIMIT 1
            )
            WHERE task_type = 'THESIS_INSCRIPTION'
              AND thesis_id IS NOT NULL
              AND EXISTS (
                  SELECT 1
                  FROM thesis_degree AS td
                  WHERE td.thesis_id = registrar_task.thesis_id
                    AND td.kind = 'PRIMARY'
              )
            """
        )
    )
    op.execute(sa.text("DELETE FROM thesis_degree WHERE kind = 'BASE'"))


def downgrade() -> None:
    # The removed base snapshots were derived from reference data and cannot be
    # reconstructed exactly after the configuration may have changed. Restore
    # from a verified backup if the previous snapshot state is required.
    pass
