"""Create academic reference data and people tables.

Revision ID: 0003_reference_people
Revises: 0002_identity
Create Date: 2026-10-26
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_reference_people"
down_revision: str | None = "0002_identity"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_STATUS = "('ACTIVE', 'DISABLED')"
_LEVELS = "('UNDERGRADUATE', 'MASTER')"
_CALL_KINDS = "('ORDINARY', 'ADDITIONAL')"


def upgrade() -> None:
    op.create_table(
        "academic_year",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="ACTIVE", nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"status IN {_STATUS}", name="ck_academic_year_status"),
        sa.CheckConstraint("starts_on < ends_on", name="ck_academic_year_dates"),
        sa.CheckConstraint("version >= 1", name="ck_academic_year_version"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_academic_year_code"),
    )
    op.create_index(
        "ix_academic_year_dates",
        "academic_year",
        ["starts_on", "ends_on"],
    )

    op.create_table(
        "term",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("academic_year_id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("sequence", sa.Integer(), nullable=False),
        sa.Column("starts_on", sa.Date(), nullable=False),
        sa.Column("ends_on", sa.Date(), nullable=False),
        sa.Column("inscription_deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("enrolment_opens_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("enrolment_closes_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="ACTIVE", nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"status IN {_STATUS}", name="ck_term_status"),
        sa.CheckConstraint("sequence >= 1", name="ck_term_sequence"),
        sa.CheckConstraint("starts_on < ends_on", name="ck_term_dates"),
        sa.CheckConstraint(
            "enrolment_opens_at < enrolment_closes_at",
            name="ck_term_enrolment_window",
        ),
        sa.CheckConstraint("version >= 1", name="ck_term_version"),
        sa.ForeignKeyConstraint(
            ["academic_year_id"],
            ["academic_year.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("academic_year_id", "code", name="uq_term_year_code"),
        sa.UniqueConstraint("academic_year_id", "sequence", name="uq_term_year_sequence"),
    )
    op.create_index("ix_term_academic_year_id", "term", ["academic_year_id"])
    op.create_index("ix_term_dates", "term", ["starts_on", "ends_on"])

    op.create_table(
        "degree",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("level", sa.String(length=24), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="ACTIVE", nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"level IN {_LEVELS}", name="ck_degree_level"),
        sa.CheckConstraint(f"status IN {_STATUS}", name="ck_degree_status"),
        sa.CheckConstraint("version >= 1", name="ck_degree_version"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_degree_code"),
    )
    op.create_index("ix_degree_level", "degree", ["level"])

    op.create_table(
        "knowledge_area",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=16), server_default="ACTIVE", nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"status IN {_STATUS}", name="ck_knowledge_area_status"),
        sa.CheckConstraint("version >= 1", name="ck_knowledge_area_version"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_knowledge_area_code"),
    )

    op.create_table(
        "defence_call",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("term_id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("kind", sa.String(length=24), nullable=False),
        sa.Column("submission_deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("defence_starts_on", sa.Date(), nullable=False),
        sa.Column("defence_ends_on", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="ACTIVE", nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"status IN {_STATUS}", name="ck_defence_call_status"),
        sa.CheckConstraint(f"kind IN {_CALL_KINDS}", name="ck_defence_call_kind"),
        sa.CheckConstraint(
            "defence_starts_on <= defence_ends_on",
            name="ck_defence_call_dates",
        ),
        sa.CheckConstraint("version >= 1", name="ck_defence_call_version"),
        sa.ForeignKeyConstraint(["term_id"], ["term.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("term_id", "code", name="uq_defence_call_term_code"),
    )
    op.create_index("ix_defence_call_term_id", "defence_call", ["term_id"])
    op.create_index(
        "ix_defence_call_deadline",
        "defence_call",
        ["submission_deadline"],
    )

    op.create_table(
        "teacher",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("full_time", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="ACTIVE", nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"status IN {_STATUS}", name="ck_teacher_status"),
        sa.CheckConstraint("version >= 1", name="ck_teacher_version"),
        sa.ForeignKeyConstraint(["user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_teacher_email"),
        sa.UniqueConstraint("user_id", name="uq_teacher_user_id"),
    )
    op.create_index("ix_teacher_name", "teacher", ["last_name", "first_name"])
    op.create_index("ix_teacher_full_time", "teacher", ["full_time"])

    op.create_table(
        "student",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=True),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("id_card_number", sa.String(length=40), nullable=False),
        sa.Column("registrar_reference", sa.String(length=80), nullable=False),
        sa.Column("degree_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="ACTIVE", nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"status IN {_STATUS}", name="ck_student_status"),
        sa.CheckConstraint("version >= 1", name="ck_student_version"),
        sa.ForeignKeyConstraint(["degree_id"], ["degree.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email", name="uq_student_email"),
        sa.UniqueConstraint("id_card_number", name="uq_student_id_card_number"),
        sa.UniqueConstraint(
            "registrar_reference",
            name="uq_student_registrar_reference",
        ),
        sa.UniqueConstraint("user_id", name="uq_student_user_id"),
    )
    op.create_index("ix_student_degree_id", "student", ["degree_id"])
    op.create_index("ix_student_name", "student", ["last_name", "first_name"])

    op.create_table(
        "teacher_area",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=False),
        sa.Column("area_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["area_id"], ["knowledge_area.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["teacher_id"], ["teacher.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("teacher_id", "area_id", name="uq_teacher_area"),
    )
    op.create_index("ix_teacher_area_area_id", "teacher_area", ["area_id"])

    op.create_table(
        "teacher_degree",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=False),
        sa.Column("degree_id", sa.String(length=36), nullable=False),
        sa.ForeignKeyConstraint(["degree_id"], ["degree.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["teacher_id"], ["teacher.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("teacher_id", "degree_id", name="uq_teacher_degree"),
    )
    op.create_index("ix_teacher_degree_degree_id", "teacher_degree", ["degree_id"])

    op.create_table(
        "external_person",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("first_name", sa.String(length=100), nullable=False),
        sa.Column("last_name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=True),
        sa.Column("organisation", sa.String(length=200), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=16), server_default="ACTIVE", nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"status IN {_STATUS}", name="ck_external_person_status"),
        sa.CheckConstraint("version >= 1", name="ck_external_person_version"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_external_person_name",
        "external_person",
        ["last_name", "first_name"],
    )
    op.create_index("ix_external_person_email", "external_person", ["email"])


def downgrade() -> None:
    op.drop_index("ix_external_person_email", table_name="external_person")
    op.drop_index("ix_external_person_name", table_name="external_person")
    op.drop_table("external_person")
    op.drop_index("ix_teacher_degree_degree_id", table_name="teacher_degree")
    op.drop_table("teacher_degree")
    op.drop_index("ix_teacher_area_area_id", table_name="teacher_area")
    op.drop_table("teacher_area")
    op.drop_index("ix_student_name", table_name="student")
    op.drop_index("ix_student_degree_id", table_name="student")
    op.drop_table("student")
    op.drop_index("ix_teacher_full_time", table_name="teacher")
    op.drop_index("ix_teacher_name", table_name="teacher")
    op.drop_table("teacher")
    op.drop_index("ix_defence_call_deadline", table_name="defence_call")
    op.drop_index("ix_defence_call_term_id", table_name="defence_call")
    op.drop_table("defence_call")
    op.drop_table("knowledge_area")
    op.drop_index("ix_degree_level", table_name="degree")
    op.drop_table("degree")
    op.drop_index("ix_term_dates", table_name="term")
    op.drop_index("ix_term_academic_year_id", table_name="term")
    op.drop_table("term")
    op.drop_index("ix_academic_year_dates", table_name="academic_year")
    op.drop_table("academic_year")
