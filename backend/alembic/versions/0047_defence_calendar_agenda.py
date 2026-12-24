"""Add stable per-defence calendar event identity and monotonic revision state.

Revision ID: 0047_defence_calendar_agenda
Revises: 0046_text_length_categories
Create Date: 2026-12-24
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime

import sqlalchemy as sa
from alembic import op

from backend.shared.ids import new_uuid7_str

revision: str = "0047_defence_calendar_agenda"
down_revision: str | None = "0046_text_length_categories"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _utc(value: object) -> datetime:
    if isinstance(value, datetime):
        parsed = value
    else:
        parsed = datetime.fromisoformat(str(value).replace(" ", "T"))
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _event_key(attempt_id: str) -> str:
    return f"defence-{attempt_id}@tfemngr"


def upgrade() -> None:
    op.create_table(
        "defence_calendar_event",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("attempt_id", sa.String(length=36), nullable=False),
        sa.Column("event_key", sa.String(length=64), nullable=False),
        sa.Column("revision", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("last_modified_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("revision >= 1", name="ck_defence_calendar_event_revision"),
        sa.ForeignKeyConstraint(["attempt_id"], ["thesis_attempt.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("attempt_id", name="uq_defence_calendar_event_attempt"),
        sa.UniqueConstraint("event_key", name="uq_defence_calendar_event_key"),
    )
    op.create_index(
        "ix_defence_calendar_event_modified",
        "defence_calendar_event",
        ["last_modified_at"],
    )

    op.create_table(
        "defence_calendar_participant",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("event_id", sa.String(length=36), nullable=False),
        sa.Column("teacher_id", sa.String(length=36), nullable=False),
        sa.Column("last_appointment_id", sa.String(length=36), nullable=True),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("removed_revision", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "removed_revision IS NULL OR removed_revision >= 1",
            name="ck_defence_calendar_participant_removed_revision",
        ),
        sa.CheckConstraint(
            "(removed_at IS NULL AND removed_revision IS NULL) OR "
            "(removed_at IS NOT NULL AND removed_revision IS NOT NULL)",
            name="ck_defence_calendar_participant_removal",
        ),
        sa.ForeignKeyConstraint(
            ["event_id"],
            ["defence_calendar_event.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(["teacher_id"], ["teacher.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(
            ["last_appointment_id"],
            ["defence_appointment.id"],
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "event_id",
            "teacher_id",
            name="uq_defence_calendar_participant_teacher",
        ),
    )
    op.create_index(
        "ix_defence_calendar_participant_teacher",
        "defence_calendar_participant",
        ["teacher_id"],
    )
    op.create_index(
        "ix_defence_calendar_participant_removed_at",
        "defence_calendar_participant",
        ["removed_at"],
    )
    op.create_index(
        "ix_defence_calendar_participant_last_appointment",
        "defence_calendar_participant",
        ["last_appointment_id"],
    )

    connection = op.get_bind()
    appointments = (
        connection.execute(
            sa.text(
                "SELECT id, attempt_id, committee_id, state, created_at, updated_at "
                "FROM defence_appointment ORDER BY attempt_id, created_at, id"
            )
        )
        .mappings()
        .all()
    )
    latest_by_attempt: dict[str, dict[str, object]] = {}
    for row in appointments:
        latest_by_attempt[str(row["attempt_id"])] = dict(row)
    for attempt_id, latest in latest_by_attempt.items():
        if latest["state"] not in ("CONFIRMED", "CANCELLED"):
            continue
        modified = _utc(latest["updated_at"] or latest["created_at"])
        event_id = new_uuid7_str()
        connection.execute(
            sa.text(
                "INSERT INTO defence_calendar_event "
                "(id, attempt_id, event_key, revision, last_modified_at, created_at, updated_at) "
                "VALUES (:id, :attempt_id, :event_key, 1, :modified, :modified, :modified)"
            ),
            {
                "id": event_id,
                "attempt_id": attempt_id,
                "event_key": _event_key(attempt_id),
                "modified": modified,
            },
        )
        teacher_ids = set(
            connection.execute(
                sa.text(
                    "SELECT teacher_id FROM committee_member WHERE committee_id = :committee_id"
                ),
                {"committee_id": latest["committee_id"]},
            ).scalars()
        )
        thesis_row = connection.execute(
            sa.text("SELECT thesis_id FROM thesis_attempt WHERE id = :attempt_id"),
            {"attempt_id": attempt_id},
        ).first()
        if thesis_row is not None:
            teacher_ids.update(
                teacher_id
                for teacher_id in connection.execute(
                    sa.text(
                        "SELECT teacher_id FROM thesis_supervisor "
                        "WHERE thesis_id = :thesis_id AND teacher_id IS NOT NULL"
                    ),
                    {"thesis_id": thesis_row[0]},
                ).scalars()
                if teacher_id is not None
            )
        for teacher_id in sorted(str(value) for value in teacher_ids if value is not None):
            connection.execute(
                sa.text(
                    "INSERT INTO defence_calendar_participant "
                    "(id, event_id, teacher_id, last_appointment_id, removed_at, "
                    "removed_revision, created_at, updated_at) "
                    "VALUES (:id, :event_id, :teacher_id, :appointment_id, NULL, NULL, "
                    ":modified, :modified)"
                ),
                {
                    "id": new_uuid7_str(),
                    "event_id": event_id,
                    "teacher_id": teacher_id,
                    "appointment_id": latest["id"],
                    "modified": modified,
                },
            )


def downgrade() -> None:
    op.drop_index(
        "ix_defence_calendar_participant_last_appointment",
        table_name="defence_calendar_participant",
    )
    op.drop_index(
        "ix_defence_calendar_participant_removed_at",
        table_name="defence_calendar_participant",
    )
    op.drop_index(
        "ix_defence_calendar_participant_teacher",
        table_name="defence_calendar_participant",
    )
    op.drop_table("defence_calendar_participant")
    op.drop_index(
        "ix_defence_calendar_event_modified",
        table_name="defence_calendar_event",
    )
    op.drop_table("defence_calendar_event")
