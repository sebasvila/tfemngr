"""Create topic lifecycle and confidentiality tables.

Revision ID: 0016_topics
Revises: 0015_degree_double_degree
Create Date: 2026-11-03
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0016_topics"
down_revision: str | None = "0015_degree_double_degree"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "thesis_topic",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("owner_teacher_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=300), nullable=False),
        sa.Column("abstract", sa.Text(), nullable=False),
        sa.Column("modality", sa.String(length=16), nullable=False),
        sa.Column("main_area_id", sa.String(length=36), nullable=False),
        sa.Column("secondary_area_id", sa.String(length=36), nullable=True),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="DRAFT",
            nullable=False,
        ),
        sa.Column("last_interest_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "modality IN ('A', 'B')",
            name="ck_thesis_topic_modality",
        ),
        sa.CheckConstraint(
            "status IN ('DRAFT', 'CONFIDENTIALITY_APPROVAL', 'OPEN', 'ASSIGNED')",
            name="ck_thesis_topic_status",
        ),
        sa.CheckConstraint("version >= 1", name="ck_thesis_topic_version"),
        sa.ForeignKeyConstraint(
            ["main_area_id"],
            ["knowledge_area.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["owner_teacher_id"],
            ["teacher.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["secondary_area_id"],
            ["knowledge_area.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_thesis_topic_owner_id", "thesis_topic", ["owner_teacher_id"])
    op.create_index("ix_thesis_topic_status", "thesis_topic", ["status"])

    op.create_table(
        "thesis_topic_degree",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("topic_id", sa.String(length=36), nullable=False),
        sa.Column("degree_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["degree_id"],
            ["degree.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["thesis_topic.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("topic_id", "degree_id", name="uq_thesis_topic_degree"),
    )
    op.create_index(
        "ix_thesis_topic_degree_degree_id",
        "thesis_topic_degree",
        ["degree_id"],
    )

    op.create_table(
        "thesis_topic_coadvisor",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("topic_id", sa.String(length=36), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=True),
        sa.Column("external_person_id", sa.String(length=36), nullable=True),
        sa.CheckConstraint(
            "(teacher_id IS NOT NULL AND external_person_id IS NULL) OR "
            "(teacher_id IS NULL AND external_person_id IS NOT NULL)",
            name="ck_thesis_topic_coadvisor_one_person",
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
            ["topic_id"],
            ["thesis_topic.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("topic_id", name="uq_thesis_topic_coadvisor"),
    )

    op.create_table(
        "thesis_topic_external_advisor",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("topic_id", sa.String(length=36), nullable=False),
        sa.Column("external_person_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(
            ["external_person_id"],
            ["external_person.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["thesis_topic.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("topic_id", name="uq_thesis_topic_external_advisor"),
    )

    op.create_table(
        "confidentiality_request",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("topic_id", sa.String(length=36), nullable=False),
        sa.Column("reason", sa.String(length=40), nullable=False),
        sa.Column("justification", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("requested_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("decided_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("decision_note", sa.Text(), nullable=True),
        sa.Column("window_months", sa.Integer(), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "reason IN ('NON_ANONYMIZABLE_PERSONAL_DATA', "
            "'CONFIDENTIAL_INDUSTRY_CONTRACT', 'INVENTION_OR_PATENT')",
            name="ck_confidentiality_request_reason",
        ),
        sa.CheckConstraint(
            "status IN ('PENDING', 'APPROVED', 'REJECTED', 'WITHDRAWN')",
            name="ck_confidentiality_request_status",
        ),
        sa.CheckConstraint("window_months > 0", name="ck_confidentiality_request_window"),
        sa.CheckConstraint("version >= 1", name="ck_confidentiality_request_version"),
        sa.ForeignKeyConstraint(
            ["decided_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["requested_by_user_id"],
            ["auth_user.id"],
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["topic_id"],
            ["thesis_topic.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("topic_id", name="uq_confidentiality_request_topic"),
    )


def downgrade() -> None:
    op.drop_table("confidentiality_request")
    op.drop_table("thesis_topic_external_advisor")
    op.drop_table("thesis_topic_coadvisor")
    op.drop_index("ix_thesis_topic_degree_degree_id", table_name="thesis_topic_degree")
    op.drop_table("thesis_topic_degree")
    op.drop_index("ix_thesis_topic_status", table_name="thesis_topic")
    op.drop_index("ix_thesis_topic_owner_id", table_name="thesis_topic")
    op.drop_table("thesis_topic")
