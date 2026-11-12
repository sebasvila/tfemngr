"""Add the global clerk MFA policy and clear exempt-role MFA.

Revision ID: 0008_mfa_policy
Revises: 0007_person_identity_scopes
Create Date: 2026-10-28
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

revision: str = "0008_mfa_policy"
down_revision: str | None = "0007_person_identity_scopes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "auth_mfa_policy",
        sa.Column("audience", sa.String(length=32), nullable=False),
        sa.Column("required", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("version", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("updated_by_id", sa.String(length=36), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["updated_by_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.CheckConstraint("audience IN ('CLERKS')", name="ck_auth_mfa_policy_audience"),
        sa.CheckConstraint("version >= 1", name="ck_auth_mfa_policy_version"),
        sa.PrimaryKeyConstraint("audience"),
    )
    op.execute(
        sa.text(
            "INSERT INTO auth_mfa_policy (audience, required, version, updated_at) "
            "VALUES ('CLERKS', false, 1, :updated_at)"
        ).bindparams(updated_at=datetime.now(UTC))
    )

    # Teachers and students never use MFA. Users with only those roles lose
    # any existing TOTP material; mixed-role users with a clerk-cohort role
    # keep their MFA state and follow the clerk policy.
    op.execute(
        sa.text(
            "UPDATE auth_user SET "
            "mfa_enabled = false, mfa_secret_encrypted = NULL, mfa_confirmed_at = NULL "
            "WHERE id IN ("
            "  SELECT user_id FROM auth_role_assignment "
            "  GROUP BY user_id "
            "  HAVING SUM(CASE WHEN role IN ('PLAIN', 'STUDENT') THEN 1 ELSE 0 END) > 0 "
            "     AND SUM(CASE WHEN role NOT IN ('PLAIN', 'STUDENT') THEN 1 ELSE 0 END) = 0"
            ")"
        )
    )


def downgrade() -> None:
    # Cleared MFA secrets cannot be restored. Downgrade is intentionally
    # configuration-only.
    op.drop_table("auth_mfa_policy")
