"""Add the persisted interface locale to accounts.

Revision ID: 0005_user_locale
Revises: 0004_outbox_email
Create Date: 2026-10-26
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_user_locale"
down_revision: str | None = "0004_outbox_email"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_LOCALES = "('ca', 'en')"


def upgrade() -> None:
    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.add_column(
            sa.Column(
                "locale",
                sa.String(length=8),
                server_default="ca",
                nullable=False,
            )
        )
        batch_op.create_check_constraint("ck_auth_user_locale", f"locale IN {_LOCALES}")


def downgrade() -> None:
    with op.batch_alter_table("auth_user") as batch_op:
        batch_op.drop_constraint("ck_auth_user_locale", type_="check")
        batch_op.drop_column("locale")
