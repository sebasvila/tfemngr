"""Allow the thesis inscription correction event.

Revision ID: 0038_inscription_correction_event
Revises: 0037_standing_eligibility
Create Date: 2026-11-30
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0038_inscription_correction_event"
down_revision: str | None = "0037_standing_eligibility"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_EVENT_TYPES = (
    "'THESIS_INSCRIPTION_CONFIRMED', 'THESIS_INSCRIPTION_REJECTED', "
    "'THESIS_INSCRIPTION_CORRECTED', 'ELIGIBILITY_RECORDED', "
    "'ELIGIBILITY_CORRECTED', 'ENROLMENT_CONFIRMED', "
    "'ENROLMENT_REACTIVATED', 'ENROLMENT_CANCELLED', 'STUDENT_ONBOARDED', "
    "'TEACHER_ONBOARDED'"
)
_OLD_EVENT_TYPES = (
    "'THESIS_INSCRIPTION_CONFIRMED', 'THESIS_INSCRIPTION_REJECTED', "
    "'ELIGIBILITY_RECORDED', 'ELIGIBILITY_CORRECTED', 'ENROLMENT_CONFIRMED', "
    "'ENROLMENT_REACTIVATED', 'ENROLMENT_CANCELLED', 'STUDENT_ONBOARDED', "
    "'TEACHER_ONBOARDED'"
)


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def _alter(check: str) -> None:
    if _sqlite():
        with op.batch_alter_table("registrar_event", recreate="always") as batch_op:
            batch_op.drop_constraint("ck_registrar_event_type", type_="check")
            batch_op.create_check_constraint("ck_registrar_event_type", check)
    else:
        op.drop_constraint("ck_registrar_event_type", "registrar_event", type_="check")
        op.create_check_constraint("ck_registrar_event_type", "registrar_event", check)


def upgrade() -> None:
    _alter(f"event_type IN ({_EVENT_TYPES})")


def downgrade() -> None:
    _alter(f"event_type IN ({_OLD_EVENT_TYPES})")
