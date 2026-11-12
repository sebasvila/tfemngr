"""Discard optional roles attached to disabled profiles.

Revision ID: 0014_discard_disabled_profile_roles
Revises: 0013_mfa_account_requirement
Create Date: 2026-11-01
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0014_discard_disabled_profile_roles"
down_revision: str | None = "0013_mfa_account_requirement"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Optional responsibilities are no longer retainable across profile
    # disablement. Remove legacy rows before the application starts relying on
    # the new invariant. Scopes are removed explicitly so the migration does
    # not depend on SQLite foreign-key cascade behavior.
    op.execute(
        sa.text(
            """
            DELETE FROM auth_role_assignment_scope
            WHERE assignment_id IN (
                SELECT a.id
                FROM auth_role_assignment AS a
                JOIN auth_user AS u ON u.id = a.user_id
                WHERE a.role IN (
                    'SUPERUSER', 'CLERK_ADMIN', 'VICEDEAN', 'DEGREE_COORDINATOR'
                )
                AND (
                    (
                        a.profile_type = 'STAFF'
                        AND NOT EXISTS (
                            SELECT 1
                            FROM staff AS s
                            WHERE s.person_id = u.person_id
                              AND s.status = 'ACTIVE'
                        )
                    )
                    OR (
                        a.profile_type = 'TEACHER'
                        AND NOT EXISTS (
                            SELECT 1
                            FROM teacher AS t
                            WHERE t.person_id = u.person_id
                              AND t.status = 'ACTIVE'
                        )
                    )
                )
            )
            """
        )
    )
    op.execute(
        sa.text(
            """
            DELETE FROM auth_role_assignment
            WHERE role IN (
                'SUPERUSER', 'CLERK_ADMIN', 'VICEDEAN', 'DEGREE_COORDINATOR'
            )
            AND (
                (
                    profile_type = 'STAFF'
                    AND NOT EXISTS (
                        SELECT 1
                        FROM auth_user AS u
                        JOIN staff AS s ON s.person_id = u.person_id
                        WHERE u.id = auth_role_assignment.user_id
                          AND s.status = 'ACTIVE'
                    )
                )
                OR (
                    profile_type = 'TEACHER'
                    AND NOT EXISTS (
                        SELECT 1
                        FROM auth_user AS u
                        JOIN teacher AS t ON t.person_id = u.person_id
                        WHERE u.id = auth_role_assignment.user_id
                          AND t.status = 'ACTIVE'
                    )
                )
            )
            """
        )
    )

    # Accounts left with no active Staff or Teacher profile are student-only or
    # roleless. They are outside MFA, so legacy enrolment must not survive the
    # role cleanup.
    op.execute(
        sa.text(
            """
            UPDATE auth_session
            SET revoked_at = CURRENT_TIMESTAMP
            WHERE revoked_at IS NULL
              AND user_id IN (
                  SELECT u.id
                  FROM auth_user AS u
                  WHERE NOT EXISTS (
                      SELECT 1
                      FROM staff AS s
                      WHERE s.person_id = u.person_id
                        AND s.status = 'ACTIVE'
                  )
                  AND NOT EXISTS (
                      SELECT 1
                      FROM teacher AS t
                      WHERE t.person_id = u.person_id
                        AND t.status = 'ACTIVE'
                  )
              )
            """
        )
    )
    op.execute(
        sa.text(
            """
            UPDATE auth_user
            SET mfa_enabled = false,
                mfa_required = false,
                mfa_secret_encrypted = NULL,
                mfa_confirmed_at = NULL,
                failed_login_count = 0,
                locked_until = NULL,
                updated_at = CURRENT_TIMESTAMP
            WHERE NOT EXISTS (
                SELECT 1
                FROM staff AS s
                WHERE s.person_id = auth_user.person_id
                  AND s.status = 'ACTIVE'
            )
            AND NOT EXISTS (
                SELECT 1
                FROM teacher AS t
                WHERE t.person_id = auth_user.person_id
                  AND t.status = 'ACTIVE'
            )
            """
        )
    )


def downgrade() -> None:
    # The old retained assignments cannot be reconstructed safely from the
    # deliberately destructive policy change. Restore from a verified backup
    # if the previous state is required.
    pass
