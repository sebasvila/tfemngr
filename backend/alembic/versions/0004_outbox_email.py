"""Create the transactional outbox and email delivery tables.

Revision ID: 0004_outbox_email
Revises: 0003_reference_people
Create Date: 2026-10-26
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004_outbox_email"
down_revision: str | None = "0003_reference_people"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OUTBOX_STATUS = "('PENDING', 'CLAIMED', 'COMPLETED', 'DEAD_LETTER')"
_DELIVERY_STATUS = "('SENT', 'FAILED')"


def upgrade() -> None:
    op.create_table(
        "outbox_event",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("event_type", sa.String(length=80), nullable=False),
        sa.Column(
            "schema_version",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column("aggregate_type", sa.String(length=80), nullable=False),
        sa.Column("aggregate_id", sa.String(length=36), nullable=False),
        sa.Column("dedupe_key", sa.String(length=200), nullable=False),
        sa.Column("payload_json", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=16),
            server_default="PENDING",
            nullable=False,
        ),
        sa.Column("attempts", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("max_attempts", sa.Integer(), server_default=sa.text("6"), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("claimed_by", sa.String(length=100), nullable=True),
        sa.Column("lease_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN {_OUTBOX_STATUS}",
            name="ck_outbox_event_status",
        ),
        sa.CheckConstraint("schema_version >= 1", name="ck_outbox_event_schema_version"),
        sa.CheckConstraint("attempts >= 0", name="ck_outbox_event_attempts"),
        sa.CheckConstraint("max_attempts >= 1", name="ck_outbox_event_max_attempts"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("dedupe_key", name="uq_outbox_event_dedupe_key"),
    )
    op.create_index(
        "ix_outbox_event_status_available",
        "outbox_event",
        ["status", "available_at"],
    )
    op.create_index(
        "ix_outbox_event_aggregate",
        "outbox_event",
        ["aggregate_type", "aggregate_id"],
    )
    op.create_index("ix_outbox_event_created_at", "outbox_event", ["created_at"])

    op.create_table(
        "email_delivery",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("outbox_event_id", sa.String(length=36), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("recipient", sa.String(length=320), nullable=False),
        sa.Column("template_key", sa.String(length=80), nullable=False),
        sa.Column("template_version", sa.Integer(), nullable=False),
        sa.Column("locale", sa.String(length=8), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("provider_message_id", sa.String(length=255), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            f"status IN {_DELIVERY_STATUS}",
            name="ck_email_delivery_status",
        ),
        sa.CheckConstraint("attempt >= 1", name="ck_email_delivery_attempt"),
        sa.CheckConstraint(
            "template_version >= 1",
            name="ck_email_delivery_template_version",
        ),
        sa.ForeignKeyConstraint(
            ["outbox_event_id"],
            ["outbox_event.id"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "outbox_event_id",
            "attempt",
            name="uq_email_delivery_event_attempt",
        ),
    )
    op.create_index("ix_email_delivery_status", "email_delivery", ["status"])
    op.create_index("ix_email_delivery_created_at", "email_delivery", ["created_at"])

    _create_audit_append_only_guards()


def _create_audit_append_only_guards() -> None:
    """Make audit rows immutable at the database boundary where supported."""

    dialect = op.get_bind().dialect.name
    if dialect == "sqlite":
        op.execute(
            """
            CREATE TRIGGER trg_audit_event_no_update
            BEFORE UPDATE ON audit_event
            BEGIN
                SELECT RAISE(ABORT, 'audit_event is append-only');
            END
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_audit_event_no_delete
            BEFORE DELETE ON audit_event
            BEGIN
                SELECT RAISE(ABORT, 'audit_event is append-only');
            END
            """
        )
    elif dialect == "postgresql":
        op.execute(
            """
            CREATE FUNCTION tfemngr_audit_event_immutable() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'audit_event is append-only';
            END;
            $$ LANGUAGE plpgsql
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_audit_event_no_update
            BEFORE UPDATE ON audit_event
            FOR EACH ROW EXECUTE FUNCTION tfemngr_audit_event_immutable()
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_audit_event_no_delete
            BEFORE DELETE ON audit_event
            FOR EACH ROW EXECUTE FUNCTION tfemngr_audit_event_immutable()
            """
        )


def _drop_audit_append_only_guards() -> None:
    dialect = op.get_bind().dialect.name
    if dialect == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS trg_audit_event_no_delete")
        op.execute("DROP TRIGGER IF EXISTS trg_audit_event_no_update")
    elif dialect == "postgresql":
        op.execute("DROP TRIGGER IF EXISTS trg_audit_event_no_delete ON audit_event")
        op.execute("DROP TRIGGER IF EXISTS trg_audit_event_no_update ON audit_event")
        op.execute("DROP FUNCTION IF EXISTS tfemngr_audit_event_immutable()")


def downgrade() -> None:
    _drop_audit_append_only_guards()
    op.drop_index("ix_email_delivery_created_at", table_name="email_delivery")
    op.drop_index("ix_email_delivery_status", table_name="email_delivery")
    op.drop_table("email_delivery")
    op.drop_index("ix_outbox_event_created_at", table_name="outbox_event")
    op.drop_index("ix_outbox_event_aggregate", table_name="outbox_event")
    op.drop_index("ix_outbox_event_status_available", table_name="outbox_event")
    op.drop_table("outbox_event")
