"""Add submission, submission version, and file metadata tables.

Revision ID: 0041_submission_storage_versioning
Revises: 0040_term_enrolment_lifecycle
Create Date: 2026-12-20
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0041_submission_storage_versioning"
down_revision: str | None = "0040_term_enrolment_lifecycle"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SUBMISSION_STATUSES = "'OPEN', 'LOCKED'"
_VERSION_STATUSES = "'ACTIVE', 'SUPERSEDED'"
_FILE_KINDS = "'MANUSCRIPT', 'AUXILIARY'"
_ACTIVE_VERSION = "status = 'ACTIVE'"
_APPROVED_VERSION = "approved_at IS NOT NULL"


def upgrade() -> None:
    op.create_table(
        "submission",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="OPEN", nullable=False),
        sa.Column("locked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("locked_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN ({_SUBMISSION_STATUSES})",
            name="ck_submission_status",
        ),
        sa.CheckConstraint(
            "(status = 'OPEN' AND locked_at IS NULL) OR "
            "(status = 'LOCKED' AND locked_at IS NOT NULL)",
            name="ck_submission_status_lock",
        ),
        sa.CheckConstraint("version >= 1", name="ck_submission_version"),
        sa.ForeignKeyConstraint(
            ["attempt_id"],
            ["thesis_attempt.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["locked_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", name="uq_submission_attempt"),
    )
    op.create_index("ix_submission_status", "submission", ["status"])

    op.create_table(
        "submission_version",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("submission_id", sa.String(length=36), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="ACTIVE", nullable=False),
        sa.Column("uploaded_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("upload_idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("upload_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("superseded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            f"status IN ({_VERSION_STATUSES})",
            name="ck_submission_version_status",
        ),
        sa.CheckConstraint(
            "version_number >= 1",
            name="ck_submission_version_number",
        ),
        sa.CheckConstraint(
            "status <> 'SUPERSEDED' OR superseded_at IS NOT NULL",
            name="ck_submission_version_superseded_at",
        ),
        sa.ForeignKeyConstraint(
            ["submission_id"],
            ["submission.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "submission_id",
            "version_number",
            name="uq_submission_version_number",
        ),
        sa.UniqueConstraint(
            "uploaded_by_user_id",
            "upload_idempotency_key",
            name="uq_submission_version_idempotency",
        ),
    )
    op.create_index(
        "uq_submission_version_active",
        "submission_version",
        ["submission_id"],
        unique=True,
        sqlite_where=sa.text(_ACTIVE_VERSION),
        postgresql_where=sa.text(_ACTIVE_VERSION),
    )
    op.create_index(
        "uq_submission_version_approved",
        "submission_version",
        ["submission_id"],
        unique=True,
        sqlite_where=sa.text(_APPROVED_VERSION),
        postgresql_where=sa.text(_APPROVED_VERSION),
    )
    op.create_index(
        "ix_submission_version_submission_id",
        "submission_version",
        ["submission_id"],
    )
    op.create_index(
        "ix_submission_version_submission_status",
        "submission_version",
        ["submission_id", "status"],
    )
    op.create_index(
        "ix_submission_version_approved_at",
        "submission_version",
        ["approved_at"],
    )

    op.create_table(
        "file_object",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("submission_version_id", sa.String(length=36), nullable=False),
        sa.Column("file_kind", sa.String(length=16), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("media_type", sa.String(length=100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("storage_key", sa.String(length=255), nullable=False),
        sa.Column("uploaded_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"file_kind IN ({_FILE_KINDS})",
            name="ck_file_object_kind",
        ),
        sa.CheckConstraint("size_bytes > 0", name="ck_file_object_size"),
        sa.CheckConstraint("length(sha256) = 64", name="ck_file_object_sha256"),
        sa.ForeignKeyConstraint(
            ["submission_version_id"],
            ["submission_version.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["uploaded_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "submission_version_id",
            "file_kind",
            name="uq_file_object_version_kind",
        ),
    )
    op.create_index(
        "ix_file_object_submission_version_id",
        "file_object",
        ["submission_version_id"],
    )
    op.create_index("ix_file_object_sha256", "file_object", ["sha256"])
    op.create_index("ix_file_object_storage_key", "file_object", ["storage_key"])


def downgrade() -> None:
    op.drop_index("ix_file_object_storage_key", table_name="file_object")
    op.drop_index("ix_file_object_sha256", table_name="file_object")
    op.drop_index("ix_file_object_submission_version_id", table_name="file_object")
    op.drop_table("file_object")
    op.drop_index(
        "ix_submission_version_approved_at",
        table_name="submission_version",
    )
    op.drop_index(
        "ix_submission_version_submission_status",
        table_name="submission_version",
    )
    op.drop_index(
        "ix_submission_version_submission_id",
        table_name="submission_version",
    )
    op.drop_index(
        "uq_submission_version_approved",
        table_name="submission_version",
    )
    op.drop_index(
        "uq_submission_version_active",
        table_name="submission_version",
    )
    op.drop_table("submission_version")
    op.drop_index("ix_submission_status", table_name="submission")
    op.drop_table("submission")
