"""Create topic requests, theses, supervisor snapshots, and agreements.

Revision ID: 0017_requests_theses
Revises: 0016_topics
Create Date: 2026-11-04
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017_requests_theses"
down_revision: str | None = "0016_topics"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "topic_request",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("topic_id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column("degree_id", sa.String(length=36), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('PENDING', 'ACCEPTED', 'REJECTED', 'CANCELLED')",
            name="ck_topic_request_status",
        ),
        sa.CheckConstraint("version >= 1", name="ck_topic_request_version"),
        sa.ForeignKeyConstraint(
            ["degree_id"],
            ["degree.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["thesis_topic.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "topic_id",
            "student_id",
            name="uq_topic_request_student_topic",
        ),
    )
    op.create_index("ix_topic_request_topic_id", "topic_request", ["topic_id"])
    op.create_index("ix_topic_request_student_id", "topic_request", ["student_id"])
    op.create_index(
        "uq_topic_request_student_pending",
        "topic_request",
        ["student_id"],
        unique=True,
        sqlite_where=sa.text("status = 'PENDING'"),
        postgresql_where=sa.text("status = 'PENDING'"),
    )

    op.create_table(
        "thesis",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column("source_topic_id", sa.String(length=36), nullable=False),
        sa.Column("degree_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("abstract", sa.Text(), nullable=False),
        sa.Column("modality", sa.String(length=16), nullable=False),
        sa.Column("main_area_id", sa.String(length=36), nullable=False),
        sa.Column("secondary_area_id", sa.String(length=36), nullable=True),
        sa.Column("credits", sa.Integer(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="DRAFT",
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('DRAFT', 'AGREED', 'PENDING_REGISTRAR_INSCRIPTION', "
            "'INSCRIBED', 'REGISTRAR_INSCRIPTION_REJECTED', 'CANCELLED')",
            name="ck_thesis_status",
        ),
        sa.CheckConstraint("modality IN ('A', 'B')", name="ck_thesis_modality"),
        sa.CheckConstraint("credits > 0", name="ck_thesis_credits"),
        sa.CheckConstraint("version >= 1", name="ck_thesis_version"),
        sa.ForeignKeyConstraint(
            ["degree_id"],
            ["degree.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["main_area_id"],
            ["knowledge_area.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["secondary_area_id"],
            ["knowledge_area.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_topic_id"],
            ["thesis_topic.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_thesis_student_id", "thesis", ["student_id"])
    op.create_index("ix_thesis_source_topic_id", "thesis", ["source_topic_id"])
    op.create_index("ix_thesis_status", "thesis", ["status"])

    op.create_table(
        "thesis_degree",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("thesis_id", sa.String(length=36), nullable=False),
        sa.Column("degree_id", sa.String(length=36), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("level", sa.String(length=24), nullable=False),
        sa.Column("tfe_credits", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "kind IN ('PRIMARY', 'BASE')",
            name="ck_thesis_degree_kind",
        ),
        sa.ForeignKeyConstraint(
            ["degree_id"],
            ["degree.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "thesis_id",
            "degree_id",
            "kind",
            name="uq_thesis_degree",
        ),
    )
    op.create_index("ix_thesis_degree_thesis_id", "thesis_degree", ["thesis_id"])

    op.create_table(
        "thesis_supervisor",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("thesis_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=True),
        sa.Column("external_person_id", sa.String(length=36), nullable=True),
        sa.CheckConstraint(
            "role IN ('ADVISOR', 'CO_ADVISOR', 'TUTOR')",
            name="ck_thesis_supervisor_role",
        ),
        sa.CheckConstraint(
            "(teacher_id IS NOT NULL AND external_person_id IS NULL) OR "
            "(teacher_id IS NULL AND external_person_id IS NOT NULL)",
            name="ck_thesis_supervisor_one_person",
        ),
        sa.ForeignKeyConstraint(
            ["external_person_id"],
            ["external_person.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["teacher_id"],
            ["teacher.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("thesis_id", "role", name="uq_thesis_supervisor_role"),
    )

    op.create_table(
        "thesis_agreement",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("thesis_id", sa.String(length=36), nullable=False),
        sa.Column("student_accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approver_accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("version >= 1", name="ck_thesis_agreement_version"),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("thesis_id", name="uq_thesis_agreement_thesis"),
    )


def downgrade() -> None:
    op.drop_table("thesis_agreement")
    op.drop_table("thesis_supervisor")
    op.drop_table("thesis_degree")
    op.drop_index("ix_thesis_status", table_name="thesis")
    op.drop_index("ix_thesis_source_topic_id", table_name="thesis")
    op.drop_index("ix_thesis_student_id", table_name="thesis")
    op.drop_table("thesis")
    op.drop_index("uq_topic_request_student_pending", table_name="topic_request")
    op.drop_index("ix_topic_request_student_id", table_name="topic_request")
    op.drop_index("ix_topic_request_topic_id", table_name="topic_request")
    op.drop_table("topic_request")
