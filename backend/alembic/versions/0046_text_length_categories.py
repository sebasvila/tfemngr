"""Apply shared text-length categories and tighten text constraints.

Revision ID: 0046_text_length_categories
Revises: 0045_review_text_limits
Create Date: 2026-12-23
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0046_text_length_categories"
down_revision: str | None = "0045_review_text_limits"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# (column, old_length, new_length, nullable)
_COLUMN_CHANGES: dict[str, tuple[tuple[str, int, int, bool], ...]] = {
    "person": (
        ("first_name", 100, 32, False),
        ("last_name", 150, 32, False),
        ("id_card_number", 40, 32, True),
    ),
    "staff": (
        ("position", 120, 80, True),
        ("organisational_unit", 160, 80, True),
    ),
    "teacher": (("department", 160, 140, True),),
    "external_person": (("organisation", 200, 140, False),),
    "auth_user": (("login_id", 120, 80, False),),
    "academic_year": (("name", 200, 80, False),),
    "term": (("name", 200, 80, False),),
    "degree": (("name", 200, 140, False),),
    "knowledge_area": (("name", 200, 140, False),),
    "room": (("name", 200, 80, False),),
    "defence_call": (("name", 200, 80, False),),
    "room_blackout": (("reason", 500, 80, False),),
    "thesis_topic": (("title", 300, 140, False),),
    "thesis": (("title", 300, 140, False),),
    "thesis_degree": (("name", 200, 140, False),),
    "rubric": (("title", 200, 140, False),),
    "rubric_dimension": (("title", 200, 140, False),),
    "registrar_task": (
        ("student_name", 250, 140, True),
        ("title", 300, 140, True),
        ("approver_name", 250, 140, True),
    ),
    "registrar_task_item": (("external_reference", 200, 140, False),),
}

_TRUNCATIONS: tuple[tuple[str, str, int], ...] = (
    ("person", "first_name", 32),
    ("person", "last_name", 32),
    ("person", "id_card_number", 32),
    ("staff", "position", 80),
    ("staff", "organisational_unit", 80),
    ("teacher", "department", 140),
    ("external_person", "organisation", 140),
    ("external_person", "notes", 320),
    ("student_topic_request_access", "reason", 320),
    ("teacher_availability_exclusion", "private_note", 320),
    ("auth_user", "login_id", 80),
    ("academic_year", "name", 80),
    ("term", "name", 80),
    ("degree", "name", 140),
    ("knowledge_area", "name", 140),
    ("knowledge_area", "description", 320),
    ("room", "name", 80),
    ("defence_call", "name", 80),
    ("room_blackout", "reason", 80),
    ("thesis_topic", "title", 140),
    ("thesis_topic", "abstract", 2500),
    ("confidentiality_request", "justification", 2500),
    ("confidentiality_request", "decision_note", 320),
    ("thesis", "title", 140),
    ("thesis", "abstract", 2500),
    ("thesis_degree", "name", 140),
    ("rubric", "title", 140),
    ("rubric_dimension", "title", 140),
    ("rubric_dimension", "description", 320),
    ("check_result", "notes", 320),
    ("exceptional_approval", "reason", 320),
    ("registrar_task", "student_name", 140),
    ("registrar_task", "degree_codes", 32),
    ("registrar_task", "title", 140),
    ("registrar_task", "approver_name", 140),
    ("registrar_task", "notes", 320),
    ("registrar_task_item", "external_reference", 140),
    ("registrar_task_item", "error_message", 2500),
    ("registrar_event", "notes", 320),
    ("csv_import_batch", "error_message", 2500),
    ("csv_import_row", "error_message", 2500),
    ("eligibility_decision", "reason_text", 320),
    ("eligibility_decision", "correction_reason", 320),
    ("thesis_attempt", "late_reason", 320),
    ("thesis_attempt", "cancellation_reason", 320),
    ("committee_issue", "reason", 320),
    ("committee_issue", "decision_reason", 320),
    ("committee_replacement", "reason", 320),
    ("committee_replacement", "decision_reason", 320),
    ("scheduling_run", "error_message", 2500),
    ("defence_appointment", "cancel_reason", 320),
    ("outbox_event", "last_error", 2500),
)

_ADD_CHECKS: dict[str, tuple[tuple[str, str], ...]] = {
    "external_person": (("ck_external_person_notes", "notes IS NULL OR length(notes) <= 320"),),
    "student_topic_request_access": (
        (
            "ck_student_topic_request_access_reason",
            "length(trim(reason)) BETWEEN 3 AND 320",
        ),
    ),
    "teacher_availability_exclusion": (
        (
            "ck_teacher_availability_private_note",
            "private_note IS NULL OR length(private_note) <= 320",
        ),
    ),
    "knowledge_area": (
        (
            "ck_knowledge_area_description",
            "description IS NULL OR length(description) <= 320",
        ),
    ),
    "thesis_topic": (("ck_thesis_topic_abstract", "length(abstract) <= 2500"),),
    "confidentiality_request": (
        (
            "ck_confidentiality_request_justification",
            "length(trim(justification)) >= 10 AND length(justification) <= 2500",
        ),
        (
            "ck_confidentiality_request_decision_note",
            "decision_note IS NULL OR length(decision_note) <= 320",
        ),
    ),
    "thesis": (("ck_thesis_abstract", "length(abstract) <= 2500"),),
    "rubric_dimension": (
        (
            "ck_rubric_dimension_description",
            "length(description) <= 320",
        ),
    ),
    "registrar_task": (("ck_registrar_task_notes", "notes IS NULL OR length(notes) <= 320"),),
    "registrar_task_item": (
        (
            "ck_registrar_task_item_error_message",
            "error_message IS NULL OR length(error_message) <= 2500",
        ),
    ),
    "registrar_event": (("ck_registrar_event_notes", "notes IS NULL OR length(notes) <= 320"),),
    "csv_import_batch": (
        (
            "ck_csv_import_batch_error_message",
            "error_message IS NULL OR length(error_message) <= 2500",
        ),
    ),
    "csv_import_row": (
        (
            "ck_csv_import_row_error_message",
            "error_message IS NULL OR length(error_message) <= 2500",
        ),
    ),
    "eligibility_decision": (
        (
            "ck_eligibility_decision_reason_text",
            "reason_text IS NULL OR length(reason_text) <= 320",
        ),
        (
            "ck_eligibility_decision_correction_reason",
            "correction_reason IS NULL OR length(correction_reason) <= 320",
        ),
    ),
    "thesis_attempt": (
        (
            "ck_thesis_attempt_late_reason",
            "late_reason IS NULL OR length(late_reason) <= 320",
        ),
        (
            "ck_thesis_attempt_cancellation_reason",
            "cancellation_reason IS NULL OR length(cancellation_reason) <= 320",
        ),
    ),
    "committee_issue": (
        (
            "ck_committee_issue_reason",
            "reason IS NOT NULL AND length(trim(reason)) > 0 AND length(reason) <= 320",
        ),
        (
            "ck_committee_issue_decision_reason",
            "decision_reason IS NULL OR length(decision_reason) <= 320",
        ),
    ),
    "committee_replacement": (
        (
            "ck_committee_replacement_reason",
            "length(trim(reason)) > 0 AND length(reason) <= 320",
        ),
        (
            "ck_committee_replacement_decision_reason",
            "decision_reason IS NULL OR length(decision_reason) <= 320",
        ),
    ),
    "scheduling_run": (
        (
            "ck_scheduling_run_error_message",
            "error_message IS NULL OR length(error_message) <= 2500",
        ),
    ),
    "defence_appointment": (
        (
            "ck_defence_appointment_cancel_reason",
            "cancel_reason IS NULL OR length(cancel_reason) <= 320",
        ),
    ),
    "outbox_event": (
        (
            "ck_outbox_event_last_error",
            "last_error IS NULL OR length(last_error) <= 2500",
        ),
    ),
}

_REPLACE_CHECKS: dict[str, tuple[tuple[str, str, str], ...]] = {
    "check_result": (
        (
            "ck_check_result_notes",
            "notes IS NULL OR length(notes) <= 300",
            "notes IS NULL OR length(notes) <= 320",
        ),
    ),
    "exceptional_approval": (
        (
            "ck_exceptional_approval_reason",
            "length(trim(reason)) > 0 AND length(reason) <= 300",
            "length(trim(reason)) > 0 AND length(reason) <= 320",
        ),
    ),
    "registrar_task": (
        (
            "ck_registrar_task_inscription_fields",
            "task_type <> 'THESIS_INSCRIPTION' OR (thesis_id IS NOT NULL AND "
            "student_name IS NOT NULL AND degree_codes IS NOT NULL AND title IS NOT NULL "
            "AND modality IS NOT NULL AND credits IS NOT NULL AND approver_name IS NOT NULL)",
            "task_type <> 'THESIS_INSCRIPTION' OR (thesis_id IS NOT NULL AND "
            "student_name IS NOT NULL AND degree_code IS NOT NULL AND title IS NOT NULL "
            "AND modality IS NOT NULL AND credits IS NOT NULL AND approver_name IS NOT NULL)",
        ),
    ),
}


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def _assert_no_collisions() -> None:
    bind = op.get_bind()
    checks = (
        (
            "auth_user",
            "login_id",
            80,
            None,
            "auth_user.login_id",
        ),
        (
            "registrar_task_item",
            "external_reference",
            140,
            "task_id",
            "registrar_task_item.external_reference per task",
        ),
    )
    for table, column, limit, extra, label in checks:
        value = f"substr({column}, 1, {limit})"
        group = f"{extra}, {value}" if extra else value
        collisions = bind.execute(
            sa.text(
                f"SELECT count(*) FROM (SELECT {group} FROM {table} "
                f"GROUP BY {group} HAVING count(*) > 1) AS duplicate_groups"
            )
        ).scalar_one()
        if collisions:
            raise RuntimeError(
                f"Cannot reduce {label} to {limit} characters: truncation would "
                "create duplicate values. Resolve the duplicates and retry."
            )


def _truncate_all() -> None:
    # The access gate previously used an empty default; the new minimum-length
    # check requires the same descriptive default the service already supplies.
    op.execute(
        sa.text(
            "UPDATE student_topic_request_access "
            "SET reason = 'Initial topic-request access.' "
            "WHERE length(trim(reason)) < 3"
        )
    )
    op.execute(
        sa.text(
            "UPDATE admin_setting SET value = substr(value, 1, 140) "
            "WHERE key IN ('email.signature.ca', 'email.signature.en') "
            "AND length(value) > 140"
        )
    )
    for table, column, limit in _TRUNCATIONS:
        op.execute(
            sa.text(
                f"UPDATE {table} SET {column} = substr({column}, 1, {limit}) "
                f"WHERE {column} IS NOT NULL AND length({column}) > {limit}"
            )
        )


def _alter_table(
    table: str,
    *,
    columns: tuple[tuple[str, int, int, bool], ...] = (),
    rename_columns: tuple[tuple[str, str, int, int, bool], ...] = (),
    drop_checks: tuple[str, ...] = (),
    add_checks: tuple[tuple[str, str], ...] = (),
) -> None:
    if _sqlite():
        with op.batch_alter_table(table, recreate="always") as batch_op:
            for name, old_length, new_length, nullable in columns:
                batch_op.alter_column(
                    name,
                    existing_type=sa.String(length=old_length),
                    type_=sa.String(length=new_length),
                    existing_nullable=nullable,
                )
            for old_name, new_name, old_length, new_length, nullable in rename_columns:
                batch_op.alter_column(
                    old_name,
                    new_column_name=new_name,
                    existing_type=sa.String(length=old_length),
                    type_=sa.String(length=new_length),
                    existing_nullable=nullable,
                )
            for constraint_name in drop_checks:
                batch_op.drop_constraint(constraint_name, type_="check")
            for constraint_name, condition in add_checks:
                batch_op.create_check_constraint(constraint_name, condition)
    else:
        for name, old_length, new_length, nullable in columns:
            op.alter_column(
                table,
                name,
                existing_type=sa.String(length=old_length),
                type_=sa.String(length=new_length),
                existing_nullable=nullable,
            )
        for old_name, new_name, old_length, new_length, nullable in rename_columns:
            op.alter_column(
                table,
                old_name,
                new_column_name=new_name,
                existing_type=sa.String(length=old_length),
                type_=sa.String(length=new_length),
                existing_nullable=nullable,
            )
        for constraint_name in drop_checks:
            op.drop_constraint(constraint_name, table, type_="check")
        for constraint_name, condition in add_checks:
            op.create_check_constraint(constraint_name, table, condition)


def upgrade() -> None:
    _assert_no_collisions()
    _truncate_all()

    tables = set(_COLUMN_CHANGES) | set(_ADD_CHECKS) | set(_REPLACE_CHECKS)
    for table in sorted(tables):
        replace = _REPLACE_CHECKS.get(table, ())
        add_checks = list(_ADD_CHECKS.get(table, ()))
        add_checks.extend((name, new) for name, _old, new in replace)
        rename_columns = (
            (("degree_codes", "degree_code", 400, 32, True),) if table == "registrar_task" else ()
        )
        _alter_table(
            table,
            columns=_COLUMN_CHANGES.get(table, ()),
            rename_columns=rename_columns,
            drop_checks=tuple(name for name, _old, _new in replace),
            add_checks=tuple(add_checks),
        )


def downgrade() -> None:
    # Truncated content is intentionally irreversible. Restoring older widths is
    # safe, but the original values cannot be reconstructed.
    tables = set(_COLUMN_CHANGES) | set(_ADD_CHECKS) | set(_REPLACE_CHECKS)
    for table in sorted(tables, reverse=True):
        replace = _REPLACE_CHECKS.get(table, ())
        added_names = [name for name, _condition in _ADD_CHECKS.get(table, ())]
        added_names.extend(name for name, _old, _new in replace)
        old_checks = [(name, old) for name, old, _new in replace]
        reverse_columns = tuple(
            (name, new_length, old_length, nullable)
            for name, old_length, new_length, nullable in _COLUMN_CHANGES.get(table, ())
        )
        rename_columns: tuple[tuple[str, str, int, int, bool], ...] = (
            (("degree_code", "degree_codes", 32, 400, True),) if table == "registrar_task" else ()
        )
        _alter_table(
            table,
            columns=reverse_columns,
            rename_columns=rename_columns,
            drop_checks=tuple(added_names),
            add_checks=tuple(old_checks),
        )
