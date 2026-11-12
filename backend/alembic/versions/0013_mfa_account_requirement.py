"""Move MFA requirement from the global clerk policy to individual accounts.

Revision ID: 0013_mfa_account_requirement
Revises: 0012_external_profile_active
Create Date: 2026-11-01
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0013_mfa_account_requirement"
down_revision: str | None = "0012_external_profile_active"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "auth_user",
        sa.Column(
            "mfa_required",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    # Preserve existing protection. Enrolled accounts stay required; current
    # superusers and clerk administrators stay mandatory. If the old global
    # clerk policy was enabled, staff and optional teacher-cohort accounts
    # also start as required and can be relaxed explicitly by a superuser.
    op.execute(
        sa.text(
            """
            UPDATE auth_user
            SET mfa_required = true
            WHERE mfa_enabled = true
               OR id IN (
                    SELECT user_id
                    FROM auth_role_assignment
                    WHERE role IN ('SUPERUSER', 'CLERK_ADMIN')
               )
               OR (
                    (SELECT required FROM auth_mfa_policy WHERE audience = 'CLERKS') = true
                    AND (
                        id IN (
                            SELECT u.id
                            FROM auth_user u
                            JOIN person p ON p.id = u.person_id
                            JOIN staff s ON s.person_id = p.id
                            WHERE s.status = 'ACTIVE'
                        )
                        OR id IN (
                            SELECT user_id
                            FROM auth_role_assignment
                            WHERE role IN ('VICEDEAN', 'DEGREE_COORDINATOR')
                        )
                    )
               )
            """
        )
    )
    op.drop_table("auth_mfa_policy")


def downgrade() -> None:
    # Recreate the historical policy table. The per-account requirement is
    # intentionally not discarded so a downgrade/upgrade cycle cannot silently
    # remove MFA protection.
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
            "VALUES ('CLERKS', false, 1, CURRENT_TIMESTAMP)"
        )
    )
    op.drop_column("auth_user", "mfa_required")
