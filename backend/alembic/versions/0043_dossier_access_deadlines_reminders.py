"""Add dossier access grants and append-only sensitive access log.

Revision ID: 0043_dossier_access_deadlines_reminders
Revises: 0042_checks_advisor_evaluation
Create Date: 2026-12-20
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

import sqlalchemy as sa
from alembic import op

from backend.shared.ids import new_uuid7_str
from backend.shared.time import as_utc

revision: str = "0043_dossier_access_deadlines_reminders"
down_revision: str | None = "0042_checks_advisor_evaluation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_REVOCATION_REASONS = "'COMMITTEE_REPLACEMENT'"
_ACCESS_KINDS = (
    "'FILE_DOWNLOAD', 'REVIEW_VIEW', 'EXCEPTIONAL_REVIEW_VIEW', "
    "'DOSSIER_VIEW', 'DOSSIER_FILE_DOWNLOAD'"
)
_ROLE_SCOPES = "'student_owner', 'current_approver', 'current_committee', 'vicdean_exceptional'"
_VERSION_STATUSES = "'ACTIVE', 'SUPERSEDED'"
_ACTIVE_GRANT = "revoked_at IS NULL"


def upgrade() -> None:
    op.create_table(
        "submission_access_grant",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("submission_version_id", sa.String(length=36), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=False),
        sa.Column("source_committee_id", sa.String(length=36), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("granted_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("revocation_reason", sa.String(length=32), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"revocation_reason IS NULL OR revocation_reason IN ({_REVOCATION_REASONS})",
            name="ck_submission_access_grant_reason",
        ),
        sa.CheckConstraint(
            "(revoked_at IS NULL AND revocation_reason IS NULL AND revoked_by_user_id IS NULL) "
            "OR (revoked_at IS NOT NULL AND revocation_reason IS NOT NULL)",
            name="ck_submission_access_grant_revocation",
        ),
        sa.CheckConstraint("version >= 1", name="ck_submission_access_grant_version"),
        sa.ForeignKeyConstraint(["attempt_id"], ["thesis_attempt.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["submission_version_id"],
            ["submission_version.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["teacher_id"], ["teacher.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["source_committee_id"],
            ["committee.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["granted_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["revoked_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_submission_access_grant_active",
        "submission_access_grant",
        ["submission_version_id", "teacher_id"],
        unique=True,
        sqlite_where=sa.text(_ACTIVE_GRANT),
        postgresql_where=sa.text(_ACTIVE_GRANT),
    )
    op.create_index(
        "ix_submission_access_grant_attempt_id",
        "submission_access_grant",
        ["attempt_id"],
    )
    op.create_index(
        "ix_submission_access_grant_submission_version_id",
        "submission_access_grant",
        ["submission_version_id"],
    )
    op.create_index(
        "ix_submission_access_grant_teacher_id",
        "submission_access_grant",
        ["teacher_id"],
    )
    op.create_index(
        "ix_submission_access_grant_source_committee_id",
        "submission_access_grant",
        ["source_committee_id"],
    )
    op.create_index(
        "ix_submission_access_grant_revoked_at",
        "submission_access_grant",
        ["revoked_at"],
    )

    op.create_table(
        "submission_access_log",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("actor_user_id", sa.String(length=36), nullable=True),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("submission_id", sa.String(length=36), nullable=False),
        sa.Column("submission_version_id", sa.String(length=36), nullable=False),
        sa.Column("file_object_id", sa.String(length=36), nullable=True),
        sa.Column("access_grant_id", sa.String(length=36), nullable=True),
        sa.Column("access_kind", sa.String(length=32), nullable=False),
        sa.Column("role_scope", sa.String(length=32), nullable=False),
        sa.Column("version_status", sa.String(length=16), nullable=False),
        sa.Column("request_id", sa.String(length=128), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.CheckConstraint(
            f"access_kind IN ({_ACCESS_KINDS})",
            name="ck_submission_access_log_kind",
        ),
        sa.CheckConstraint(
            f"role_scope IN ({_ROLE_SCOPES})",
            name="ck_submission_access_log_role_scope",
        ),
        sa.CheckConstraint(
            f"version_status IN ({_VERSION_STATUSES})",
            name="ck_submission_access_log_version_status",
        ),
        sa.CheckConstraint(
            "(access_kind IN ('FILE_DOWNLOAD', 'DOSSIER_FILE_DOWNLOAD') "
            "AND file_object_id IS NOT NULL) OR "
            "(access_kind IN ('REVIEW_VIEW', 'EXCEPTIONAL_REVIEW_VIEW', 'DOSSIER_VIEW') "
            "AND file_object_id IS NULL)",
            name="ck_submission_access_log_file_linkage",
        ),
        sa.CheckConstraint(
            "(access_kind IN ('DOSSIER_VIEW', 'DOSSIER_FILE_DOWNLOAD') "
            "AND access_grant_id IS NOT NULL) OR "
            "(access_kind IN ('FILE_DOWNLOAD', 'REVIEW_VIEW', 'EXCEPTIONAL_REVIEW_VIEW') "
            "AND access_grant_id IS NULL)",
            name="ck_submission_access_log_grant_linkage",
        ),
        sa.ForeignKeyConstraint(["actor_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["attempt_id"], ["thesis_attempt.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["submission_id"], ["submission.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["submission_version_id"],
            ["submission_version.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["file_object_id"], ["file_object.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["access_grant_id"],
            ["submission_access_grant.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_submission_access_log_version_occurred",
        "submission_access_log",
        ["submission_version_id", "occurred_at", "id"],
    )
    op.create_index(
        "ix_submission_access_log_attempt_occurred",
        "submission_access_log",
        ["attempt_id", "occurred_at"],
    )
    op.create_index(
        "ix_submission_access_log_actor_occurred",
        "submission_access_log",
        ["actor_user_id", "occurred_at"],
    )
    op.create_index(
        "ix_submission_access_log_grant_occurred",
        "submission_access_log",
        ["access_grant_id", "occurred_at"],
    )
    op.create_index(
        "ix_submission_access_log_file_occurred",
        "submission_access_log",
        ["file_object_id", "occurred_at"],
    )
    _create_access_log_guards()
    _backfill_grants()


def _parse_timestamp(value: object) -> datetime:
    if isinstance(value, datetime):
        return as_utc(value)
    parsed = datetime.fromisoformat(str(value))
    return as_utc(parsed)


def _backfill_grants() -> None:
    bind = op.get_bind()
    rows = bind.execute(
        sa.text(
            "SELECT sv.id AS version_id, s.attempt_id AS attempt_id, "
            "s.locked_by_user_id AS granted_by_user_id, sv.approved_at AS approved_at, "
            "c.id AS committee_id, cm.teacher_id AS teacher_id "
            "FROM submission s "
            "JOIN submission_version sv ON sv.submission_id = s.id "
            "JOIN committee c ON c.attempt_id = s.attempt_id AND c.status = 'ACTIVE' "
            "JOIN committee_member cm ON cm.committee_id = c.id "
            "WHERE sv.status = 'ACTIVE' AND sv.approved_at IS NOT NULL "
            "ORDER BY sv.id, c.id, cm.role, cm.teacher_id"
        )
    ).mappings()
    grant_table = sa.table(
        "submission_access_grant",
        sa.column("id", sa.String),
        sa.column("attempt_id", sa.String),
        sa.column("submission_version_id", sa.String),
        sa.column("teacher_id", sa.String),
        sa.column("source_committee_id", sa.String),
        sa.column("granted_at", sa.DateTime(timezone=True)),
        sa.column("granted_by_user_id", sa.String),
        sa.column("revoked_at", sa.DateTime(timezone=True)),
        sa.column("revoked_by_user_id", sa.String),
        sa.column("revocation_reason", sa.String),
        sa.column("version", sa.Integer),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    inserts: list[dict[str, object]] = []
    for row in rows:
        approved_at = _parse_timestamp(row["approved_at"])
        inserts.append(
            {
                "id": new_uuid7_str(),
                "attempt_id": row["attempt_id"],
                "submission_version_id": row["version_id"],
                "teacher_id": row["teacher_id"],
                "source_committee_id": row["committee_id"],
                "granted_at": approved_at,
                "granted_by_user_id": row["granted_by_user_id"],
                "revoked_at": None,
                "revoked_by_user_id": None,
                "revocation_reason": None,
                "version": 1,
                "created_at": approved_at,
                "updated_at": approved_at,
            }
        )
    if inserts:
        bind.execute(grant_table.insert(), inserts)


def _create_access_log_guards() -> None:
    dialect = op.get_bind().dialect.name
    if dialect == "sqlite":
        op.execute(
            """
            CREATE TRIGGER trg_submission_access_log_no_update
            BEFORE UPDATE ON submission_access_log
            BEGIN
                SELECT RAISE(ABORT, 'submission_access_log is append-only');
            END
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_submission_access_log_no_delete
            BEFORE DELETE ON submission_access_log
            BEGIN
                SELECT RAISE(ABORT, 'submission_access_log is append-only');
            END
            """
        )
    elif dialect == "postgresql":
        op.execute(
            """
            CREATE FUNCTION tfemngr_submission_access_log_immutable() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'submission_access_log is append-only';
            END;
            $$ LANGUAGE plpgsql
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_submission_access_log_no_update
            BEFORE UPDATE ON submission_access_log
            FOR EACH ROW EXECUTE FUNCTION tfemngr_submission_access_log_immutable()
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_submission_access_log_no_delete
            BEFORE DELETE ON submission_access_log
            FOR EACH ROW EXECUTE FUNCTION tfemngr_submission_access_log_immutable()
            """
        )


def _drop_access_log_guards() -> None:
    dialect = op.get_bind().dialect.name
    if dialect == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS trg_submission_access_log_no_delete")
        op.execute("DROP TRIGGER IF EXISTS trg_submission_access_log_no_update")
    elif dialect == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS trg_submission_access_log_no_delete ON submission_access_log"
        )
        op.execute(
            "DROP TRIGGER IF EXISTS trg_submission_access_log_no_update ON submission_access_log"
        )
        op.execute("DROP FUNCTION IF EXISTS tfemngr_submission_access_log_immutable()")


def downgrade() -> None:
    _drop_access_log_guards()
    op.drop_index(
        "ix_submission_access_log_file_occurred",
        table_name="submission_access_log",
    )
    op.drop_index(
        "ix_submission_access_log_grant_occurred",
        table_name="submission_access_log",
    )
    op.drop_index(
        "ix_submission_access_log_actor_occurred",
        table_name="submission_access_log",
    )
    op.drop_index(
        "ix_submission_access_log_attempt_occurred",
        table_name="submission_access_log",
    )
    op.drop_index(
        "ix_submission_access_log_version_occurred",
        table_name="submission_access_log",
    )
    op.drop_table("submission_access_log")
    op.drop_index(
        "ix_submission_access_grant_revoked_at",
        table_name="submission_access_grant",
    )
    op.drop_index(
        "ix_submission_access_grant_source_committee_id",
        table_name="submission_access_grant",
    )
    op.drop_index(
        "ix_submission_access_grant_teacher_id",
        table_name="submission_access_grant",
    )
    op.drop_index(
        "ix_submission_access_grant_submission_version_id",
        table_name="submission_access_grant",
    )
    op.drop_index(
        "ix_submission_access_grant_attempt_id",
        table_name="submission_access_grant",
    )
    op.drop_index(
        "uq_submission_access_grant_active",
        table_name="submission_access_grant",
    )
    op.drop_table("submission_access_grant")
