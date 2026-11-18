"""Add rooms and per-call scheduling parameters.

Revision ID: 0022_rooms_scheduling_parameters
Revises: 0021_academic_state_availability
Create Date: 2026-11-18
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0022_rooms_scheduling_parameters"
down_revision: str | None = "0021_academic_state_availability"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def upgrade() -> None:
    op.create_table(
        "room",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column(
            "concurrent_defences",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="ACTIVE",
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('ACTIVE', 'DISABLED')",
            name="ck_room_status",
        ),
        sa.CheckConstraint(
            "concurrent_defences >= 1",
            name="ck_room_concurrent_defences",
        ),
        sa.CheckConstraint("version >= 1", name="ck_room_version"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_room_code"),
    )
    op.create_index("ix_room_status", "room", ["status"])

    if _sqlite():
        with op.batch_alter_table("defence_call", recreate="always") as batch_op:
            batch_op.add_column(sa.Column("consecutive_service_limit", sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column("max_simultaneous_defences", sa.Integer(), nullable=True))
            batch_op.add_column(sa.Column("solver_time_limit_seconds", sa.Integer(), nullable=True))
            batch_op.create_check_constraint(
                "ck_defence_call_k",
                "consecutive_service_limit IS NULL OR consecutive_service_limit >= 1",
            )
            batch_op.create_check_constraint(
                "ck_defence_call_simultaneous",
                "max_simultaneous_defences IS NULL OR max_simultaneous_defences >= 1",
            )
            batch_op.create_check_constraint(
                "ck_defence_call_solver_time",
                "solver_time_limit_seconds IS NULL OR solver_time_limit_seconds >= 1",
            )
    else:
        op.add_column(
            "defence_call",
            sa.Column("consecutive_service_limit", sa.Integer(), nullable=True),
        )
        op.add_column(
            "defence_call",
            sa.Column("max_simultaneous_defences", sa.Integer(), nullable=True),
        )
        op.add_column(
            "defence_call",
            sa.Column("solver_time_limit_seconds", sa.Integer(), nullable=True),
        )
        op.create_check_constraint(
            "ck_defence_call_k",
            "defence_call",
            "consecutive_service_limit IS NULL OR consecutive_service_limit >= 1",
        )
        op.create_check_constraint(
            "ck_defence_call_simultaneous",
            "defence_call",
            "max_simultaneous_defences IS NULL OR max_simultaneous_defences >= 1",
        )
        op.create_check_constraint(
            "ck_defence_call_solver_time",
            "defence_call",
            "solver_time_limit_seconds IS NULL OR solver_time_limit_seconds >= 1",
        )


def downgrade() -> None:
    if _sqlite():
        with op.batch_alter_table("defence_call", recreate="always") as batch_op:
            batch_op.drop_constraint("ck_defence_call_solver_time", type_="check")
            batch_op.drop_constraint("ck_defence_call_simultaneous", type_="check")
            batch_op.drop_constraint("ck_defence_call_k", type_="check")
            batch_op.drop_column("solver_time_limit_seconds")
            batch_op.drop_column("max_simultaneous_defences")
            batch_op.drop_column("consecutive_service_limit")
    else:
        op.drop_constraint(
            "ck_defence_call_solver_time",
            "defence_call",
            type_="check",
        )
        op.drop_constraint(
            "ck_defence_call_simultaneous",
            "defence_call",
            type_="check",
        )
        op.drop_constraint("ck_defence_call_k", "defence_call", type_="check")
        op.drop_column("defence_call", "solver_time_limit_seconds")
        op.drop_column("defence_call", "max_simultaneous_defences")
        op.drop_column("defence_call", "consecutive_service_limit")
    op.drop_index("ix_room_status", table_name="room")
    op.drop_table("room")
