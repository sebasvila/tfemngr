"""Add call slot patterns, generated slots, and room blackouts.

Revision ID: 0023_slots_and_blackouts
Revises: 0022_rooms_scheduling_parameters
Create Date: 2026-11-18
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0023_slots_and_blackouts"
down_revision: str | None = "0022_rooms_scheduling_parameters"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "defence_slot_pattern",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("call_id", sa.String(length=36), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("slot_size_minutes", sa.Integer(), nullable=False),
        sa.Column(
            "excluded_dates_json",
            sa.Text(),
            server_default="[]",
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("start_time < end_time", name="ck_defence_slot_pattern_times"),
        sa.CheckConstraint("slot_size_minutes >= 1", name="ck_defence_slot_pattern_size"),
        sa.CheckConstraint("version >= 1", name="ck_defence_slot_pattern_version"),
        sa.ForeignKeyConstraint(
            ["call_id"],
            ["defence_call.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("call_id", name="uq_defence_slot_pattern_call"),
    )
    op.create_index(
        "ix_defence_slot_pattern_call_id",
        "defence_slot_pattern",
        ["call_id"],
    )

    op.create_table(
        "defence_slot",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("call_id", sa.String(length=36), nullable=False),
        sa.Column("pattern_id", sa.String(length=36), nullable=False),
        sa.Column("slot_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("start_time < end_time", name="ck_defence_slot_times"),
        sa.ForeignKeyConstraint(
            ["call_id"],
            ["defence_call.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["pattern_id"],
            ["defence_slot_pattern.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "call_id",
            "slot_date",
            "start_time",
            name="uq_defence_slot_call_datetime",
        ),
    )
    op.create_index("ix_defence_slot_call_id", "defence_slot", ["call_id"])
    op.create_index("ix_defence_slot_date", "defence_slot", ["slot_date"])

    op.create_table(
        "room_blackout",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("room_id", sa.String(length=36), nullable=False),
        sa.Column("call_id", sa.String(length=36), nullable=False),
        sa.Column("slot_id", sa.String(length=36), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["call_id"],
            ["defence_call.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["room_id"],
            ["room.id"],
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["slot_id"],
            ["defence_slot.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("room_id", "slot_id", name="uq_room_blackout_room_slot"),
    )
    op.create_index("ix_room_blackout_call_id", "room_blackout", ["call_id"])
    op.create_index("ix_room_blackout_slot_id", "room_blackout", ["slot_id"])


def downgrade() -> None:
    op.drop_index("ix_room_blackout_slot_id", table_name="room_blackout")
    op.drop_index("ix_room_blackout_call_id", table_name="room_blackout")
    op.drop_table("room_blackout")
    op.drop_index("ix_defence_slot_date", table_name="defence_slot")
    op.drop_index("ix_defence_slot_call_id", table_name="defence_slot")
    op.drop_table("defence_slot")
    op.drop_index("ix_defence_slot_pattern_call_id", table_name="defence_slot_pattern")
    op.drop_table("defence_slot_pattern")
