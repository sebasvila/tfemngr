"""Make official eligibility a standing thesis decision.

Revision ID: 0037_standing_eligibility
Revises: 0036_registrar_singular_actions
Create Date: 2026-11-30
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0037_standing_eligibility"
down_revision: str | None = "0036_registrar_singular_actions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def _remove_term_scope() -> None:
    bind = op.get_bind()
    rows = list(
        bind.execute(
            sa.text(
                "SELECT thesis_id, id FROM eligibility_decision "
                "WHERE superseded_by_id IS NULL "
                "ORDER BY thesis_id, decided_at DESC, id DESC"
            )
        ).mappings()
    )
    current: dict[str, str] = {}
    for row in rows:
        thesis_id = str(row["thesis_id"])
        decision_id = str(row["id"])
        keep = current.get(thesis_id)
        if keep is None:
            current[thesis_id] = decision_id
            continue
        bind.execute(
            sa.text(
                "UPDATE eligibility_decision "
                "SET superseded_by_id = :keep, "
                "correction_reason = :reason "
                "WHERE id = :decision_id"
            ),
            {
                "keep": keep,
                "reason": "Superseded by the standing eligibility migration.",
                "decision_id": decision_id,
            },
        )

    op.drop_index("ix_eligibility_decision_term_id", table_name="eligibility_decision")
    if _sqlite():
        with op.batch_alter_table("eligibility_decision", recreate="always") as batch_op:
            batch_op.drop_column("term_id")
    else:
        op.drop_column("eligibility_decision", "term_id")


def upgrade() -> None:
    _remove_term_scope()


def downgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("eligibility_decision", recreate="always") as batch_op:
            batch_op.add_column(sa.Column("term_id", sa.String(length=36), nullable=True))
    else:
        op.add_column(
            "eligibility_decision",
            sa.Column("term_id", sa.String(length=36), nullable=True),
        )
    op.create_index(
        "ix_eligibility_decision_term_id",
        "eligibility_decision",
        ["term_id"],
    )
