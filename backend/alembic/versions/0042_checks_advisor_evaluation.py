"""Add checks, evaluation schemes, advisor reviews, and exceptional approval.

Revision ID: 0042_checks_advisor_evaluation
Revises: 0041_submission_storage_versioning
Create Date: 2026-12-20
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import cast

import sqlalchemy as sa
from alembic import op

from backend.shared.ids import new_uuid7_str
from backend.shared.time import utc_now

revision: str = "0042_checks_advisor_evaluation"
down_revision: str | None = "0041_submission_storage_versioning"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_SCHEME_STATUSES = "'DRAFT', 'ACTIVE', 'RETIRED'"
_RUBRIC_KINDS = "'ADVISOR', 'COMMITTEE_MEMBER'"
_CHECK_TYPES = "'PLAGIARISM', 'FORMAT'"
_CHECK_OUTCOMES = "'PASSED', 'NO_ISSUE'"
_RECORDING_MODES = "'NORMAL', 'EXCEPTIONAL'"
_EVALUATION_STATUSES = "'DRAFT', 'COMPLETED', 'FROZEN'"
_REASON_CATEGORIES = (
    "'APPROVER_UNAVAILABLE', 'CONFLICT_OF_INTEREST', 'ADMINISTRATIVE_CONTINGENCY', 'OTHER'"
)
_PREVIOUS_ATTEMPT_STATUSES = "'UNDER_REVIEW', 'EXPIRED'"
_ACTIVE_SCHEME = "status = 'ACTIVE'"

_SEED_RUBRICS: dict[str, dict[str, object]] = {
    "UNDERGRADUATE": {
        "title": "Undergraduate advisor rubric",
        "dimensions": [
            (
                "Problem definition and objectives",
                (
                    "Defines the problem, scope, and objectives clearly and relates them "
                    "to the project context."
                ),
                15,
            ),
            (
                "Methodology and technical work",
                "Applies an appropriate methodology and demonstrates sound technical execution.",
                25,
            ),
            (
                "Results and analysis",
                "Presents verifiable results and analyses them critically against the objectives.",
                20,
            ),
            (
                "Conclusions and contribution",
                (
                    "Draws justified conclusions and explains the contribution and "
                    "limitations of the work."
                ),
                15,
            ),
            (
                "Autonomy and professional competence",
                (
                    "Shows initiative, planning, independence, and professional "
                    "responsibility throughout the project."
                ),
                15,
            ),
            (
                "Written report",
                "Communicates the work in a clear, structured, and coherent written report.",
                10,
            ),
        ],
    },
    "MASTER": {
        "title": "Master advisor rubric",
        "dimensions": [
            (
                "Problem contextualisation and objectives",
                (
                    "Situates the problem in the state of the art and formulates "
                    "precise, relevant objectives."
                ),
                15,
            ),
            (
                "Methodology and technical rigour",
                "Designs and justifies a rigorous methodology and applies it with technical depth.",
                30,
            ),
            (
                "Results, validation, and analysis",
                (
                    "Validates and interprets results rigorously, including limitations "
                    "and uncertainty."
                ),
                20,
            ),
            (
                "Contribution and impact",
                "Articulates the original contribution, its significance, and potential impact.",
                15,
            ),
            (
                "Autonomy and project management",
                (
                    "Plans and manages the project independently, making sound decisions "
                    "and communicating progress."
                ),
                10,
            ),
            (
                "Written report and communication",
                "Presents the work in a rigorous, clear, and well-structured written report.",
                10,
            ),
        ],
    },
}


def upgrade() -> None:
    op.create_table(
        "evaluation_scheme",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("level", sa.String(length=24), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="DRAFT", nullable=False),
        sa.Column("advisor_weight_percent", sa.Integer(), nullable=True),
        sa.Column("committee_weight_percent", sa.Integer(), nullable=True),
        sa.Column("honors_threshold", sa.Numeric(4, 2), nullable=True),
        sa.Column("rounding_rule", sa.String(length=16), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("activated_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("retired_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("activated_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("retired_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            f"status IN ({_SCHEME_STATUSES})",
            name="ck_evaluation_scheme_status",
        ),
        sa.CheckConstraint(
            "(status = 'DRAFT' AND activated_at IS NULL AND retired_at IS NULL) OR "
            "(status = 'ACTIVE' AND activated_at IS NOT NULL AND retired_at IS NULL) OR "
            "(status = 'RETIRED' AND activated_at IS NOT NULL AND retired_at IS NOT NULL)",
            name="ck_evaluation_scheme_status_times",
        ),
        sa.CheckConstraint(
            "version_number >= 1",
            name="ck_evaluation_scheme_version_number",
        ),
        sa.CheckConstraint("version >= 1", name="ck_evaluation_scheme_version"),
        sa.CheckConstraint(
            "advisor_weight_percent IS NULL OR (advisor_weight_percent BETWEEN 0 AND 100)",
            name="ck_evaluation_scheme_advisor_weight",
        ),
        sa.CheckConstraint(
            "committee_weight_percent IS NULL OR (committee_weight_percent BETWEEN 0 AND 100)",
            name="ck_evaluation_scheme_committee_weight",
        ),
        sa.CheckConstraint(
            "honors_threshold IS NULL OR (honors_threshold >= 0 AND honors_threshold <= 10)",
            name="ck_evaluation_scheme_honors_threshold",
        ),
        sa.CheckConstraint(
            "rounding_rule IS NULL OR rounding_rule IN ('HALF_UP', 'HALF_EVEN')",
            name="ck_evaluation_scheme_rounding_rule",
        ),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["activated_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["retired_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "level",
            "version_number",
            name="uq_evaluation_scheme_level_version",
        ),
    )
    op.create_index(
        "uq_evaluation_scheme_active_level",
        "evaluation_scheme",
        ["level"],
        unique=True,
        sqlite_where=sa.text(_ACTIVE_SCHEME),
        postgresql_where=sa.text(_ACTIVE_SCHEME),
    )
    op.create_index("ix_evaluation_scheme_level", "evaluation_scheme", ["level"])
    op.create_index("ix_evaluation_scheme_status", "evaluation_scheme", ["status"])

    op.create_table(
        "rubric",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("evaluation_scheme_id", sa.String(length=36), nullable=False),
        sa.Column("kind", sa.String(length=24), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"kind IN ({_RUBRIC_KINDS})", name="ck_rubric_kind"),
        sa.CheckConstraint("version >= 1", name="ck_rubric_version"),
        sa.ForeignKeyConstraint(
            ["evaluation_scheme_id"],
            ["evaluation_scheme.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "evaluation_scheme_id",
            "kind",
            name="uq_rubric_scheme_kind",
        ),
    )
    op.create_index("ix_rubric_evaluation_scheme_id", "rubric", ["evaluation_scheme_id"])

    op.create_table(
        "rubric_dimension",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("rubric_id", sa.String(length=36), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("weight_percent", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("position >= 1", name="ck_rubric_dimension_position"),
        sa.CheckConstraint(
            "weight_percent BETWEEN 1 AND 100",
            name="ck_rubric_dimension_weight",
        ),
        sa.ForeignKeyConstraint(["rubric_id"], ["rubric.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "rubric_id",
            "position",
            name="uq_rubric_dimension_position",
        ),
    )
    op.create_index("ix_rubric_dimension_rubric_id", "rubric_dimension", ["rubric_id"])

    op.create_table(
        "exceptional_approval",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("submission_version_id", sa.String(length=36), nullable=False),
        sa.Column("approved_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("original_approver_teacher_id", sa.String(length=36), nullable=True),
        sa.Column("reason_category", sa.String(length=40), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("previous_attempt_status", sa.String(length=32), nullable=False),
        sa.Column(
            "previous_additional_call_eligible_at",
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column("submission_deadline", sa.DateTime(timezone=True), nullable=False),
        sa.Column("deadline_override", sa.Boolean(), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"reason_category IN ({_REASON_CATEGORIES})",
            name="ck_exceptional_approval_reason_category",
        ),
        sa.CheckConstraint(
            "length(trim(reason)) > 0 AND length(reason) <= 2000",
            name="ck_exceptional_approval_reason",
        ),
        sa.CheckConstraint(
            f"previous_attempt_status IN ({_PREVIOUS_ATTEMPT_STATUSES})",
            name="ck_exceptional_approval_previous_status",
        ),
        sa.ForeignKeyConstraint(["attempt_id"], ["thesis_attempt.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["submission_version_id"],
            ["submission_version.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["approved_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["original_approver_teacher_id"],
            ["teacher.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", name="uq_exceptional_approval_attempt"),
        sa.UniqueConstraint(
            "submission_version_id",
            name="uq_exceptional_approval_version",
        ),
    )
    op.create_index(
        "ix_exceptional_approval_attempt_id",
        "exceptional_approval",
        ["attempt_id"],
    )
    op.create_index(
        "ix_exceptional_approval_submission_version_id",
        "exceptional_approval",
        ["submission_version_id"],
    )
    op.create_index(
        "ix_exceptional_approval_approved_at",
        "exceptional_approval",
        ["approved_at"],
    )

    op.create_table(
        "check_result",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("submission_version_id", sa.String(length=36), nullable=False),
        sa.Column("check_type", sa.String(length=24), nullable=False),
        sa.Column("outcome", sa.String(length=16), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("recorded_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "recording_mode",
            sa.String(length=16),
            server_default="NORMAL",
            nullable=False,
        ),
        sa.Column("exceptional_approval_id", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(f"check_type IN ({_CHECK_TYPES})", name="ck_check_result_type"),
        sa.CheckConstraint(f"outcome IN ({_CHECK_OUTCOMES})", name="ck_check_result_outcome"),
        sa.CheckConstraint(
            "(check_type = 'PLAGIARISM' AND outcome = 'NO_ISSUE') OR "
            "(check_type = 'FORMAT' AND outcome = 'PASSED')",
            name="ck_check_result_type_outcome",
        ),
        sa.CheckConstraint(
            "notes IS NULL OR length(notes) <= 2000",
            name="ck_check_result_notes",
        ),
        sa.CheckConstraint(
            f"recording_mode IN ({_RECORDING_MODES})",
            name="ck_check_result_recording_mode",
        ),
        sa.CheckConstraint(
            "recording_mode <> 'EXCEPTIONAL' OR exceptional_approval_id IS NOT NULL",
            name="ck_check_result_exception",
        ),
        sa.CheckConstraint("version >= 1", name="ck_check_result_version"),
        sa.ForeignKeyConstraint(
            ["submission_version_id"],
            ["submission_version.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["recorded_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["exceptional_approval_id"],
            ["exceptional_approval.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "submission_version_id",
            "check_type",
            name="uq_check_result_version_type",
        ),
    )
    op.create_index(
        "ix_check_result_submission_version_id",
        "check_result",
        ["submission_version_id"],
    )
    op.create_index(
        "ix_check_result_exceptional_approval_id",
        "check_result",
        ["exceptional_approval_id"],
    )

    op.create_table(
        "evaluation",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("submission_version_id", sa.String(length=36), nullable=False),
        sa.Column("evaluation_scheme_id", sa.String(length=36), nullable=False),
        sa.Column("rubric_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=16), server_default="DRAFT", nullable=False),
        sa.Column("scores_json", sa.Text(), server_default="{}", nullable=False),
        sa.Column("computed_score_hundredths", sa.Integer(), nullable=True),
        sa.Column("snapshot_json", sa.Text(), nullable=True),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("updated_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("completed_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("frozen_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("exceptional_approval_id", sa.String(length=36), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("frozen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN ({_EVALUATION_STATUSES})",
            name="ck_evaluation_status",
        ),
        sa.CheckConstraint(
            "computed_score_hundredths IS NULL OR (computed_score_hundredths BETWEEN 0 AND 1000)",
            name="ck_evaluation_computed_score",
        ),
        sa.CheckConstraint(
            "status = 'DRAFT' OR computed_score_hundredths IS NOT NULL",
            name="ck_evaluation_completed_score",
        ),
        sa.CheckConstraint(
            "status = 'DRAFT' OR completed_at IS NOT NULL",
            name="ck_evaluation_completed_at",
        ),
        sa.CheckConstraint(
            "status <> 'FROZEN' OR (snapshot_json IS NOT NULL AND frozen_at IS NOT NULL)",
            name="ck_evaluation_frozen_snapshot",
        ),
        sa.CheckConstraint("version >= 1", name="ck_evaluation_version"),
        sa.ForeignKeyConstraint(
            ["submission_version_id"],
            ["submission_version.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["evaluation_scheme_id"],
            ["evaluation_scheme.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["rubric_id"], ["rubric.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["completed_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["frozen_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["exceptional_approval_id"],
            ["exceptional_approval.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "submission_version_id",
            name="uq_evaluation_submission_version",
        ),
    )
    op.create_index(
        "ix_evaluation_evaluation_scheme_id",
        "evaluation",
        ["evaluation_scheme_id"],
    )
    op.create_index("ix_evaluation_rubric_id", "evaluation", ["rubric_id"])
    op.create_index("ix_evaluation_status", "evaluation", ["status"])
    op.create_index(
        "ix_evaluation_exceptional_approval_id",
        "evaluation",
        ["exceptional_approval_id"],
    )

    op.create_table(
        "private_approver_notice",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("submission_version_id", sa.String(length=36), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("created_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("updated_by_user_id", sa.String(length=36), nullable=True),
        sa.Column(
            "recording_mode",
            sa.String(length=16),
            server_default="NORMAL",
            nullable=False,
        ),
        sa.Column("exceptional_approval_id", sa.String(length=36), nullable=True),
        sa.Column("frozen_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("frozen_by_user_id", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "length(content) BETWEEN 1 AND 1000",
            name="ck_private_approver_notice_content",
        ),
        sa.CheckConstraint(
            f"recording_mode IN ({_RECORDING_MODES})",
            name="ck_private_approver_notice_recording_mode",
        ),
        sa.CheckConstraint(
            "recording_mode <> 'EXCEPTIONAL' OR exceptional_approval_id IS NOT NULL",
            name="ck_private_approver_notice_exception",
        ),
        sa.CheckConstraint("version >= 1", name="ck_private_approver_notice_version"),
        sa.ForeignKeyConstraint(
            ["submission_version_id"],
            ["submission_version.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["created_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["updated_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(
            ["exceptional_approval_id"],
            ["exceptional_approval.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(["frozen_by_user_id"], ["auth_user.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "submission_version_id",
            name="uq_private_approver_notice_version",
        ),
    )
    op.create_index(
        "ix_private_approver_notice_submission_version_id",
        "private_approver_notice",
        ["submission_version_id"],
    )
    op.create_index(
        "ix_private_approver_notice_exceptional_approval_id",
        "private_approver_notice",
        ["exceptional_approval_id"],
    )

    _seed_schemes()


def _seed_schemes() -> None:
    timestamp = utc_now()
    scheme_table = sa.table(
        "evaluation_scheme",
        sa.column("id", sa.String),
        sa.column("level", sa.String),
        sa.column("version_number", sa.Integer),
        sa.column("status", sa.String),
        sa.column("advisor_weight_percent", sa.Integer),
        sa.column("committee_weight_percent", sa.Integer),
        sa.column("honors_threshold", sa.Numeric),
        sa.column("rounding_rule", sa.String),
        sa.column("version", sa.Integer),
        sa.column("created_by_user_id", sa.String),
        sa.column("activated_by_user_id", sa.String),
        sa.column("retired_by_user_id", sa.String),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
        sa.column("activated_at", sa.DateTime(timezone=True)),
        sa.column("retired_at", sa.DateTime(timezone=True)),
    )
    rubric_table = sa.table(
        "rubric",
        sa.column("id", sa.String),
        sa.column("evaluation_scheme_id", sa.String),
        sa.column("kind", sa.String),
        sa.column("title", sa.String),
        sa.column("version", sa.Integer),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    dimension_table = sa.table(
        "rubric_dimension",
        sa.column("id", sa.String),
        sa.column("rubric_id", sa.String),
        sa.column("position", sa.Integer),
        sa.column("title", sa.String),
        sa.column("description", sa.Text),
        sa.column("weight_percent", sa.Integer),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )

    scheme_rows = []
    rubric_rows = []
    dimension_rows = []
    for level, data in _SEED_RUBRICS.items():
        dimensions = cast(list[tuple[str, str, int]], data["dimensions"])
        scheme_id = new_uuid7_str()
        rubric_id = new_uuid7_str()
        scheme_rows.append(
            {
                "id": scheme_id,
                "level": level,
                "version_number": 1,
                "status": "ACTIVE",
                "advisor_weight_percent": None,
                "committee_weight_percent": None,
                "honors_threshold": None,
                "rounding_rule": None,
                "version": 1,
                "created_by_user_id": None,
                "activated_by_user_id": None,
                "retired_by_user_id": None,
                "created_at": timestamp,
                "updated_at": timestamp,
                "activated_at": timestamp,
                "retired_at": None,
            }
        )
        rubric_rows.append(
            {
                "id": rubric_id,
                "evaluation_scheme_id": scheme_id,
                "kind": "ADVISOR",
                "title": data["title"],
                "version": 1,
                "created_at": timestamp,
                "updated_at": timestamp,
            }
        )
        for position, (title, description, weight) in enumerate(dimensions, start=1):
            dimension_rows.append(
                {
                    "id": new_uuid7_str(),
                    "rubric_id": rubric_id,
                    "position": position,
                    "title": title,
                    "description": description,
                    "weight_percent": weight,
                    "created_at": timestamp,
                    "updated_at": timestamp,
                }
            )
    op.bulk_insert(scheme_table, scheme_rows)
    op.bulk_insert(rubric_table, rubric_rows)
    op.bulk_insert(dimension_table, dimension_rows)


def downgrade() -> None:
    op.drop_index(
        "ix_private_approver_notice_exceptional_approval_id",
        table_name="private_approver_notice",
    )
    op.drop_index(
        "ix_private_approver_notice_submission_version_id",
        table_name="private_approver_notice",
    )
    op.drop_table("private_approver_notice")
    op.drop_index("ix_evaluation_exceptional_approval_id", table_name="evaluation")
    op.drop_index("ix_evaluation_status", table_name="evaluation")
    op.drop_index("ix_evaluation_rubric_id", table_name="evaluation")
    op.drop_index("ix_evaluation_evaluation_scheme_id", table_name="evaluation")
    op.drop_table("evaluation")
    op.drop_index(
        "ix_check_result_exceptional_approval_id",
        table_name="check_result",
    )
    op.drop_index(
        "ix_check_result_submission_version_id",
        table_name="check_result",
    )
    op.drop_table("check_result")
    op.drop_index(
        "ix_exceptional_approval_approved_at",
        table_name="exceptional_approval",
    )
    op.drop_index(
        "ix_exceptional_approval_submission_version_id",
        table_name="exceptional_approval",
    )
    op.drop_index(
        "ix_exceptional_approval_attempt_id",
        table_name="exceptional_approval",
    )
    op.drop_table("exceptional_approval")
    op.drop_index("ix_rubric_dimension_rubric_id", table_name="rubric_dimension")
    op.drop_table("rubric_dimension")
    op.drop_index("ix_rubric_evaluation_scheme_id", table_name="rubric")
    op.drop_table("rubric")
    op.drop_index("ix_evaluation_scheme_status", table_name="evaluation_scheme")
    op.drop_index("ix_evaluation_scheme_level", table_name="evaluation_scheme")
    op.drop_index("uq_evaluation_scheme_active_level", table_name="evaluation_scheme")
    op.drop_table("evaluation_scheme")
