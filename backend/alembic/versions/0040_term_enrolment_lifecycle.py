"""Add the TermEnrolment aggregate and Phase 3 attempt lifecycle fields.

Revision ID: 0040_term_enrolment_lifecycle
Revises: 0039_topic_request_access
Create Date: 2026-12-19
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

from backend.shared.ids import new_uuid7_str
from backend.shared.time import utc_now

revision: str = "0040_term_enrolment_lifecycle"
down_revision: str | None = "0039_topic_request_access"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_ENROLMENT_STATUSES = "'ACTIVE', 'CLOSED', 'EXPIRED', 'CANCELLED'"
_ACTIVE_ATTEMPT_STATUSES = "('ENROLLED', 'UNDER_REVIEW', 'APPROVED_FOR_DEFENCE', 'DEFENDED')"
_ACTIVE_TERM_ENROLMENT = "status = 'ACTIVE'"
_CUTOVER_KEY = "phase3.deadline_cutover_at"


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def _create_term_enrolment() -> None:
    op.create_table(
        "term_enrolment",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("student_id", sa.String(length=36), nullable=False),
        sa.Column("thesis_id", sa.String(length=36), nullable=False),
        sa.Column("term_id", sa.String(length=36), nullable=False),
        sa.Column(
            "status",
            sa.String(length=24),
            server_default="ACTIVE",
            nullable=False,
        ),
        sa.Column("terminal_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("terminal_reason", sa.Text(), nullable=True),
        sa.Column("replaced_from_enrolment_id", sa.String(length=36), nullable=True),
        sa.Column("replaced_by_enrolment_id", sa.String(length=36), nullable=True),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN ({_ENROLMENT_STATUSES})",
            name="ck_term_enrolment_status",
        ),
        sa.CheckConstraint("version >= 1", name="ck_term_enrolment_version"),
        sa.ForeignKeyConstraint(
            ["replaced_from_enrolment_id"],
            ["term_enrolment.id"],
            name="fk_term_enrolment_replaced_from",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["replaced_by_enrolment_id"],
            ["term_enrolment.id"],
            name="fk_term_enrolment_replaced_by",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["student_id"],
            ["student.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["term_id"],
            ["term.id"],
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["thesis_id"],
            ["thesis.id"],
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_term_enrolment_student_id", "term_enrolment", ["student_id"])
    op.create_index("ix_term_enrolment_thesis_id", "term_enrolment", ["thesis_id"])
    op.create_index("ix_term_enrolment_term_id", "term_enrolment", ["term_id"])
    op.create_index("ix_term_enrolment_status", "term_enrolment", ["status"])
    op.create_index(
        "ix_term_enrolment_replaced_by_id",
        "term_enrolment",
        ["replaced_by_enrolment_id"],
    )
    op.create_index(
        "uq_term_enrolment_replaced_from",
        "term_enrolment",
        ["replaced_from_enrolment_id"],
        unique=True,
    )


def _add_nullable_columns() -> None:
    attempt_columns = [
        sa.Column("term_enrolment_id", sa.String(length=36), nullable=True),
        sa.Column("submitted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expired_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expiry_reason", sa.Text(), nullable=True),
        sa.Column("defended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("close_reason", sa.Text(), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
    ]
    outcome_column = sa.Column("term_enrolment_id", sa.String(length=36), nullable=True)
    if _sqlite():
        with op.batch_alter_table("thesis_attempt", recreate="always") as batch_op:
            for column in attempt_columns:
                batch_op.add_column(column)  # type: ignore[arg-type]
            batch_op.create_foreign_key(
                "fk_thesis_attempt_term_enrolment_id",
                "term_enrolment",
                ["term_enrolment_id"],
                ["id"],
                ondelete="RESTRICT",
            )
        with op.batch_alter_table("thesis_term_outcome", recreate="always") as batch_op:
            batch_op.add_column(outcome_column)
            batch_op.create_foreign_key(
                "fk_thesis_term_outcome_term_enrolment_id",
                "term_enrolment",
                ["term_enrolment_id"],
                ["id"],
                ondelete="RESTRICT",
            )
    else:
        for column in attempt_columns:
            op.add_column("thesis_attempt", column)  # type: ignore[arg-type]
        op.create_foreign_key(
            "fk_thesis_attempt_term_enrolment_id",
            "thesis_attempt",
            "term_enrolment",
            ["term_enrolment_id"],
            ["id"],
            ondelete="RESTRICT",
        )
        op.add_column("thesis_term_outcome", outcome_column)
        op.create_foreign_key(
            "fk_thesis_term_outcome_term_enrolment_id",
            "thesis_term_outcome",
            "term_enrolment",
            ["term_enrolment_id"],
            ["id"],
            ondelete="RESTRICT",
        )


def _status_for_group(statuses: set[str]) -> str:
    if statuses & {"ENROLLED", "UNDER_REVIEW", "APPROVED_FOR_DEFENCE", "DEFENDED"}:
        return "ACTIVE"
    if "CLOSED" in statuses:
        return "CLOSED"
    if "CANCELLED" in statuses:
        return "CANCELLED"
    return "EXPIRED"


def _preflight() -> None:
    bind = op.get_bind()
    inconsistent = list(
        bind.execute(
            sa.text(
                "SELECT a.id, a.student_id, a.thesis_id, a.term_id, a.call_id, "
                "t.id AS thesis_row, s.id AS student_row, tm.id AS term_row, "
                "c.id AS call_row, t.student_id AS thesis_student_id, "
                "c.term_id AS call_term_id "
                "FROM thesis_attempt a "
                "LEFT JOIN thesis t ON t.id = a.thesis_id "
                "LEFT JOIN student s ON s.id = a.student_id "
                "LEFT JOIN term tm ON tm.id = a.term_id "
                "LEFT JOIN defence_call c ON c.id = a.call_id "
                "WHERE t.id IS NULL OR s.id IS NULL OR tm.id IS NULL "
                "OR c.id IS NULL OR t.student_id != a.student_id "
                "OR c.term_id != a.term_id "
                "ORDER BY a.id"
            )
        ).mappings()
    )
    conflicts: list[str] = []
    for row in inconsistent:
        missing: list[str] = []
        if row["thesis_row"] is None:
            missing.append("thesis missing")
        if row["student_row"] is None:
            missing.append("student missing")
        if row["term_row"] is None:
            missing.append("term missing")
        if row["call_row"] is None:
            missing.append("call missing")
        if (
            row["thesis_row"] is not None
            and row["student_row"] is not None
            and str(row["thesis_student_id"]) != str(row["student_id"])
        ):
            missing.append(
                f"thesis student {row['thesis_student_id']} does not match attempt "
                f"student {row['student_id']}"
            )
        if (
            row["call_row"] is not None
            and row["term_row"] is not None
            and str(row["call_term_id"]) != str(row["term_id"])
        ):
            missing.append(
                f"call term {row['call_term_id']} does not match attempt term {row['term_id']}"
            )
        conflicts.append(f"attempt {row['id']}: " + ", ".join(missing))
    if conflicts:
        raise RuntimeError(
            "Cannot backfill TermEnrolment; resolve inconsistent Phase 2 attempts: "
            + "; ".join(conflicts)
        )

    rows = list(
        bind.execute(
            sa.text(
                "SELECT id, student_id, thesis_id, term_id, status "
                "FROM thesis_attempt ORDER BY student_id, thesis_id, term_id, created_at, id"
            )
        ).mappings()
    )
    active_groups: dict[str, dict[tuple[str, str, str], list[str]]] = {}
    group_statuses: dict[tuple[str, str, str], set[str]] = {}
    for row in rows:
        key = (str(row["student_id"]), str(row["thesis_id"]), str(row["term_id"]))
        group_statuses.setdefault(key, set()).add(str(row["status"]))
    for key, statuses in group_statuses.items():
        if statuses & {"ENROLLED", "UNDER_REVIEW", "APPROVED_FOR_DEFENCE", "DEFENDED"}:
            attempt_ids = [
                str(row["id"])
                for row in rows
                if (
                    str(row["student_id"]),
                    str(row["thesis_id"]),
                    str(row["term_id"]),
                )
                == key
            ]
            active_groups.setdefault(key[0], {})[key] = attempt_ids
    conflict_entries = [
        f"student {student_id}: "
        + ", ".join(
            f"{(thesis_id, term_id)} attempts {attempt_ids}"
            for (_, thesis_id, term_id), attempt_ids in groups.items()
        )
        for student_id, groups in active_groups.items()
        if len(groups) > 1
    ]
    if conflict_entries:
        raise RuntimeError(
            "Cannot enforce one ACTIVE TermEnrolment per student; resolve these Phase 2 "
            "attempts through an owner-approved correction before upgrading: "
            + "; ".join(conflict_entries)
        )


def _backfill() -> None:
    bind = op.get_bind()
    now = utc_now()
    attempts = list(
        bind.execute(
            sa.text(
                "SELECT a.id, a.student_id, a.thesis_id, a.term_id, a.call_id, "
                "a.status, a.created_at, a.updated_at, a.cancellation_reason, "
                "c.submission_deadline, c.term_id AS call_term_id, "
                "t.student_id AS thesis_student_id "
                "FROM thesis_attempt a "
                "JOIN defence_call c ON c.id = a.call_id "
                "JOIN thesis t ON t.id = a.thesis_id "
                "ORDER BY a.student_id, a.thesis_id, a.term_id, a.created_at, a.id"
            )
        ).mappings()
    )

    groups: dict[tuple[str, str, str], list[dict[str, object]]] = {}
    for row in attempts:
        key = (str(row["student_id"]), str(row["thesis_id"]), str(row["term_id"]))
        groups.setdefault(key, []).append(dict(row))

    active_by_student: dict[str, list[tuple[str, str, str]]] = {}
    enrolments: dict[tuple[str, str, str], str] = {}
    for key, rows in groups.items():
        status = _status_for_group({str(row["status"]) for row in rows})
        enrolment_id = new_uuid7_str()
        enrolments[key] = enrolment_id
        if status == "ACTIVE":
            active_by_student.setdefault(key[0], []).append(key)
        terminal_at = None
        terminal_reason = None
        if status != "ACTIVE":
            terminal_at = max(row["updated_at"] for row in rows)  # type: ignore[type-var]
            terminal_reason = "PHASE2_BACKFILL"
        created_at = min(row["created_at"] for row in rows)  # type: ignore[type-var]
        updated_at = max(row["updated_at"] for row in rows)  # type: ignore[type-var]
        bind.execute(
            sa.text(
                "INSERT INTO term_enrolment ("
                "id, student_id, thesis_id, term_id, status, terminal_at, terminal_reason, "
                "replaced_from_enrolment_id, replaced_by_enrolment_id, version, "
                "created_at, updated_at"
                ") VALUES ("
                ":id, :student_id, :thesis_id, :term_id, :status, :terminal_at, "
                ":terminal_reason, NULL, NULL, 1, :created_at, :updated_at"
                ")"
            ),
            {
                "id": enrolment_id,
                "student_id": key[0],
                "thesis_id": key[1],
                "term_id": key[2],
                "status": status,
                "terminal_at": terminal_at,
                "terminal_reason": terminal_reason,
                "created_at": created_at,
                "updated_at": updated_at,
            },
        )

    conflicts = [
        f"student {student_id}: active enrollment groups {keys}"
        for student_id, keys in active_by_student.items()
        if len(keys) > 1
    ]
    if conflicts:
        raise RuntimeError(
            "Cannot enforce one ACTIVE TermEnrolment per student; resolve these Phase 2 "
            "attempts before upgrading: " + "; ".join(conflicts)
        )

    for key, group_rows in groups.items():
        enrolment_id = enrolments[key]
        for attempt_row in group_rows:
            expired_at = (
                attempt_row["submission_deadline"] if attempt_row["status"] == "EXPIRED" else None
            )
            expiry_reason = "PHASE2_BACKFILL" if attempt_row["status"] == "EXPIRED" else None
            cancelled_at = (
                attempt_row["updated_at"] if attempt_row["status"] == "CANCELLED" else None
            )
            bind.execute(
                sa.text(
                    "UPDATE thesis_attempt SET "
                    "term_enrolment_id = :enrolment_id, "
                    "expired_at = :expired_at, expiry_reason = :expiry_reason, "
                    "cancelled_at = :cancelled_at "
                    "WHERE id = :id"
                ),
                {
                    "enrolment_id": enrolment_id,
                    "expired_at": expired_at,
                    "expiry_reason": expiry_reason,
                    "cancelled_at": cancelled_at,
                    "id": attempt_row["id"],
                },
            )

    outcomes = list(
        bind.execute(
            sa.text(
                "SELECT o.id, o.thesis_id, o.term_id, t.student_id "
                "FROM thesis_term_outcome o JOIN thesis t ON t.id = o.thesis_id"
            )
        ).mappings()
    )
    for outcome in outcomes:
        key = (str(outcome["student_id"]), str(outcome["thesis_id"]), str(outcome["term_id"]))
        candidates = list(
            bind.execute(
                sa.text(
                    "SELECT id, status, created_at FROM term_enrolment "
                    "WHERE student_id = :student_id AND thesis_id = :thesis_id "
                    "AND term_id = :term_id ORDER BY created_at DESC, id DESC"
                ),
                {"student_id": key[0], "thesis_id": key[1], "term_id": key[2]},
            ).mappings()
        )
        if not candidates:
            continue
        active = [row for row in candidates if row["status"] == "ACTIVE"]
        chosen = active[0] if active else candidates[0]
        bind.execute(
            sa.text(
                "UPDATE thesis_term_outcome SET term_enrolment_id = :enrolment_id WHERE id = :id"
            ),
            {"enrolment_id": chosen["id"], "id": outcome["id"]},
        )

    existing = bind.execute(
        sa.text("SELECT id FROM admin_setting WHERE key = :key"),
        {"key": _CUTOVER_KEY},
    ).scalar_one_or_none()
    if existing is None:
        bind.execute(
            sa.text(
                "INSERT INTO admin_setting ("
                "id, key, value, description, version, created_at, updated_at"
                ") VALUES ("
                ":id, :key, :value, :description, 1, :created_at, :updated_at"
                ")"
            ),
            {
                "id": new_uuid7_str(),
                "key": _CUTOVER_KEY,
                "value": now.isoformat(),
                "description": "Phase 3 deadline worker cutover (UTC).",
                "created_at": now,
                "updated_at": now,
            },
        )

    op.create_index(
        "uq_term_enrolment_active_student",
        "term_enrolment",
        ["student_id"],
        unique=True,
        sqlite_where=sa.text(_ACTIVE_TERM_ENROLMENT),
        postgresql_where=sa.text(_ACTIVE_TERM_ENROLMENT),
    )


def _tighten_and_index() -> None:
    if _sqlite():
        with op.batch_alter_table("thesis_attempt", recreate="always") as batch_op:
            batch_op.alter_column(
                "term_enrolment_id",
                existing_type=sa.String(length=36),
                nullable=False,
            )
    else:
        op.alter_column(
            "thesis_attempt",
            "term_enrolment_id",
            existing_type=sa.String(length=36),
            nullable=False,
        )
    op.create_index(
        "ix_thesis_attempt_term_enrolment_id",
        "thesis_attempt",
        ["term_enrolment_id"],
    )
    op.create_index(
        "ix_thesis_term_outcome_term_enrolment_id",
        "thesis_term_outcome",
        ["term_enrolment_id"],
    )


def upgrade() -> None:
    _preflight()
    _create_term_enrolment()
    _add_nullable_columns()
    _backfill()
    _tighten_and_index()


def downgrade() -> None:
    op.drop_index(
        "ix_thesis_term_outcome_term_enrolment_id",
        table_name="thesis_term_outcome",
    )
    op.drop_index(
        "ix_thesis_attempt_term_enrolment_id",
        table_name="thesis_attempt",
    )
    if _sqlite():
        with op.batch_alter_table("thesis_term_outcome", recreate="always") as batch_op:
            batch_op.drop_constraint(
                "fk_thesis_term_outcome_term_enrolment_id",
                type_="foreignkey",
            )
            batch_op.drop_column("term_enrolment_id")
        with op.batch_alter_table("thesis_attempt", recreate="always") as batch_op:
            batch_op.drop_constraint(
                "fk_thesis_attempt_term_enrolment_id",
                type_="foreignkey",
            )
            for column in (
                "term_enrolment_id",
                "submitted_at",
                "approved_at",
                "expired_at",
                "expiry_reason",
                "defended_at",
                "closed_at",
                "close_reason",
                "cancelled_at",
            ):
                batch_op.drop_column(column)
    else:
        op.drop_constraint(
            "fk_thesis_term_outcome_term_enrolment_id",
            "thesis_term_outcome",
            type_="foreignkey",
        )
        op.drop_column("thesis_term_outcome", "term_enrolment_id")
        op.drop_constraint(
            "fk_thesis_attempt_term_enrolment_id",
            "thesis_attempt",
            type_="foreignkey",
        )
        for column in (
            "term_enrolment_id",
            "submitted_at",
            "approved_at",
            "expired_at",
            "expiry_reason",
            "defended_at",
            "closed_at",
            "close_reason",
            "cancelled_at",
        ):
            op.drop_column("thesis_attempt", column)
    op.drop_index("uq_term_enrolment_active_student", table_name="term_enrolment")
    op.drop_index("uq_term_enrolment_replaced_from", table_name="term_enrolment")
    op.drop_index("ix_term_enrolment_replaced_by_id", table_name="term_enrolment")
    op.drop_index("ix_term_enrolment_status", table_name="term_enrolment")
    op.drop_index("ix_term_enrolment_term_id", table_name="term_enrolment")
    op.drop_index("ix_term_enrolment_thesis_id", table_name="term_enrolment")
    op.drop_index("ix_term_enrolment_student_id", table_name="term_enrolment")
    op.drop_table("term_enrolment")
    op.get_bind().execute(
        sa.text("DELETE FROM admin_setting WHERE key = :key"),
        {"key": _CUTOVER_KEY},
    )
