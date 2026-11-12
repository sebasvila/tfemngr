"""Record why a topic request was closed without an owner decision.

Revision ID: 0020_topic_request_closed_reason
Revises: 0019_registrar_inscription
Create Date: 2026-11-07
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020_topic_request_closed_reason"
down_revision: str | None = "0019_registrar_inscription"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("topic_request", recreate="always") as batch_op:
            batch_op.add_column(sa.Column("closed_reason", sa.String(length=40), nullable=True))
            batch_op.create_check_constraint(
                "ck_topic_request_closed_reason",
                "closed_reason IS NULL OR closed_reason IN ('TOPIC_ASSIGNED_OTHER')",
            )
    else:
        op.add_column(
            "topic_request",
            sa.Column("closed_reason", sa.String(length=40), nullable=True),
        )
        op.create_check_constraint(
            "ck_topic_request_closed_reason",
            "topic_request",
            "closed_reason IS NULL OR closed_reason IN ('TOPIC_ASSIGNED_OTHER')",
        )
    op.execute(
        sa.text(
            "UPDATE topic_request "
            "SET status = 'CANCELLED', closed_reason = 'TOPIC_ASSIGNED_OTHER' "
            "WHERE status = 'PENDING' AND topic_id IN "
            "(SELECT id FROM thesis_topic WHERE status = 'ASSIGNED')"
        )
    )


def downgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("topic_request", recreate="always") as batch_op:
            batch_op.drop_constraint("ck_topic_request_closed_reason", type_="check")
            batch_op.drop_column("closed_reason")
    else:
        op.drop_constraint(
            "ck_topic_request_closed_reason",
            "topic_request",
            type_="check",
        )
        op.drop_column("topic_request", "closed_reason")
