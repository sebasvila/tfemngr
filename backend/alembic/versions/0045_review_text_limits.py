"""Update review text limits and truncate legacy over-limit content.

Revision ID: 0045_review_text_limits
Revises: 0044_co_advisor_and_oversight_access
Create Date: 2026-12-21
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0045_review_text_limits"
down_revision: str | None = "0044_co_advisor_and_oversight_access"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_CHECK_NOTES_MAX = 300
_EXCEPTIONAL_REASON_MAX = 300
_PRIVATE_NOTICE_MAX = 2500

_OLD_CHECK_NOTES = "notes IS NULL OR length(notes) <= 2000"
_NEW_CHECK_NOTES = f"notes IS NULL OR length(notes) <= {_CHECK_NOTES_MAX}"
_OLD_REASON = "length(trim(reason)) > 0 AND length(reason) <= 2000"
_NEW_REASON = f"length(trim(reason)) > 0 AND length(reason) <= {_EXCEPTIONAL_REASON_MAX}"
_OLD_NOTICE = "length(content) BETWEEN 1 AND 1000"
_NEW_NOTICE = f"length(content) BETWEEN 1 AND {_PRIVATE_NOTICE_MAX}"


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def _truncate_legacy_values() -> None:
    """Apply the owner-approved truncation before tightening the constraints."""

    op.execute(
        sa.text(
            "UPDATE check_result "
            f"SET notes = substr(notes, 1, {_CHECK_NOTES_MAX}) "
            f"WHERE notes IS NOT NULL AND length(notes) > {_CHECK_NOTES_MAX}"
        )
    )
    op.execute(
        sa.text(
            "UPDATE exceptional_approval "
            f"SET reason = substr(trim(reason), 1, {_EXCEPTIONAL_REASON_MAX}) "
            f"WHERE length(reason) > {_EXCEPTIONAL_REASON_MAX}"
        )
    )


def _alter_checks(
    *,
    check_notes: str,
    reason: str,
    notice: str,
) -> None:
    changes = (
        ("check_result", "ck_check_result_notes", check_notes),
        ("exceptional_approval", "ck_exceptional_approval_reason", reason),
        ("private_approver_notice", "ck_private_approver_notice_content", notice),
    )
    if _sqlite():
        for table_name, constraint_name, condition in changes:
            with op.batch_alter_table(table_name, recreate="always") as batch_op:
                batch_op.drop_constraint(constraint_name, type_="check")
                batch_op.create_check_constraint(constraint_name, condition)
    else:
        for table_name, constraint_name, condition in changes:
            op.drop_constraint(constraint_name, table_name, type_="check")
            op.create_check_constraint(constraint_name, table_name, condition)


def upgrade() -> None:
    _truncate_legacy_values()
    _alter_checks(
        check_notes=_NEW_CHECK_NOTES,
        reason=_NEW_REASON,
        notice=_NEW_NOTICE,
    )


def downgrade() -> None:
    # Truncation of legacy notes/reasons is intentionally irreversible. Restoring
    # the older private-notice ceiling may fail if notices longer than 1,000
    # characters were saved after this revision.
    _alter_checks(
        check_notes=_OLD_CHECK_NOTES,
        reason=_OLD_REASON,
        notice=_OLD_NOTICE,
    )
