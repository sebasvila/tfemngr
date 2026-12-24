"""P3.4 lifecycle hooks, committee grant wiring, and exceptional reconciliation."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.audit.models import AuditEvent
from backend.modules.audit.service import record_audit
from backend.modules.committees.models import Committee
from backend.modules.dossier.grants import (
    active_committee_for_attempt,
    approved_submission_version,
    revoke_removed_grants_for_replacement,
    sync_grants_for_committee,
)
from backend.modules.dossier.notifications import (
    enqueue_attempt_expired_notifications,
    enqueue_dossier_available,
    enqueue_submission_approved,
    enqueue_submission_submitted,
)
from backend.modules.enrolment.lifecycle import (
    AttemptLifecycleNotifications as BaseAttemptLifecycleNotifications,
)
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.reviews.lifecycle import ApprovalLifecycleHook
from backend.modules.reviews.models import ExceptionalApproval
from backend.modules.scheduling import calendar as scheduling_calendar
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.submissions.lifecycle import SubmissionLifecycleHook
from backend.modules.submissions.models import SubmissionVersion
from backend.shared.domain import (
    ApprovalKind,
    DefenceAppointmentState,
)
from backend.shared.time import utc_now

_ACTIVE_APPOINTMENT_STATES = (
    DefenceAppointmentState.PROVISIONAL.value,
    DefenceAppointmentState.CONFIRMED.value,
)


class DossierApprovalHook(ApprovalLifecycleHook):
    """Synchronize grants and queue approval/dossier notifications in-transaction."""

    def __init__(
        self,
        *,
        timezone: str = "Europe/Andorra",
        max_attempts: int = 6,
    ) -> None:
        self.timezone = timezone
        self.max_attempts = max_attempts

    def on_approved(
        self,
        session: Session,
        *,
        attempt: ThesisAttempt,
        version: SubmissionVersion,
        approval_kind: ApprovalKind,
        exceptional_approval: ExceptionalApproval | None,
        actor_user_id: str | None,
        at: datetime,
        request_id: str | None = None,
        ip_address: str | None = None,
    ) -> None:
        del exceptional_approval
        committee = active_committee_for_attempt(session, attempt.id)
        if committee is not None:
            sync_grants_for_committee(
                session,
                attempt=attempt,
                version=version,
                committee=committee,
                actor_user_id=actor_user_id,
                at=at,
                reason=(
                    "EXCEPTIONAL_APPROVAL"
                    if approval_kind == ApprovalKind.EXCEPTIONAL
                    else "APPROVAL"
                ),
                request_id=request_id,
                ip_address=ip_address,
            )
        approved_people = enqueue_submission_approved(
            session,
            attempt=attempt,
            version=version,
            actor_user_id=actor_user_id,
            at=at,
            request_id=request_id,
            timezone=self.timezone,
            max_attempts=self.max_attempts,
        )
        if committee is not None:
            enqueue_dossier_available(
                session,
                attempt=attempt,
                version=version,
                committee=committee,
                actor_user_id=actor_user_id,
                request_id=request_id,
                timezone=self.timezone,
                max_attempts=self.max_attempts,
                skip_person_ids=approved_people,
            )


class SubmissionNotificationHook(SubmissionLifecycleHook):
    """Queue the approver review-pending message for each committed version."""

    def __init__(
        self,
        *,
        timezone: str = "Europe/Andorra",
        max_attempts: int = 6,
    ) -> None:
        self.timezone = timezone
        self.max_attempts = max_attempts

    def on_version_uploaded(
        self,
        session: Session,
        version: SubmissionVersion,
        previous_version_id: str | None,
        actor_user_id: str | None,
        at: datetime,
    ) -> None:
        enqueue_submission_submitted(
            session,
            version=version,
            previous_version_id=previous_version_id,
            actor_user_id=actor_user_id,
            at=at,
            timezone=self.timezone,
            max_attempts=self.max_attempts,
        )


class AttemptLifecycleNotifications(BaseAttemptLifecycleNotifications):
    """P3.4 expiry notification hook installed in the deadline worker."""

    def __init__(
        self,
        *,
        timezone: str = "Europe/Andorra",
        max_attempts: int = 6,
    ) -> None:
        self.timezone = timezone
        self.max_attempts = max_attempts

    def on_attempt_expired(
        self,
        session: Session,
        attempt: ThesisAttempt,
        cancelled_appointment_ids: list[str],
        effective_at: datetime,
        now: datetime,
        request_id: str | None = None,
    ) -> None:
        del now
        enqueue_attempt_expired_notifications(
            session,
            attempt=attempt,
            cancelled_appointment_ids=cancelled_appointment_ids,
            effective_at=effective_at,
            request_id=request_id,
            timezone=self.timezone,
            max_attempts=self.max_attempts,
        )


def sync_committee_activation_dossier(
    session: Session,
    *,
    attempt_id: str,
    committee: Committee,
    actor_user_id: str | None,
    at: datetime | None = None,
    request_id: str | None = None,
    ip_address: str | None = None,
    timezone: str = "Europe/Andorra",
    max_attempts: int = 6,
) -> None:
    """Grant/notify when an already-approved attempt gets a new active committee."""

    attempt = session.get(ThesisAttempt, attempt_id)
    if attempt is None:
        return
    approved = approved_submission_version(session, attempt)
    if approved is None:
        return
    _submission_id, version = approved
    sync_grants_for_committee(
        session,
        attempt=attempt,
        version=version,
        committee=committee,
        actor_user_id=actor_user_id,
        at=at or utc_now(),
        reason="COMMITTEE_CREATED",
        request_id=request_id,
        ip_address=ip_address,
    )
    enqueue_dossier_available(
        session,
        attempt=attempt,
        version=version,
        committee=committee,
        actor_user_id=actor_user_id,
        request_id=request_id,
        timezone=timezone,
        max_attempts=max_attempts,
    )


def sync_replacement_dossier_grants(
    session: Session,
    *,
    attempt_id: str,
    old_committee_id: str,
    new_committee: Committee,
    replacement_id: str,
    actor_user_id: str | None,
    at: datetime | None = None,
    request_id: str | None = None,
    ip_address: str | None = None,
) -> None:
    """Revoke removed members and grant new members after a replacement."""

    attempt = session.get(ThesisAttempt, attempt_id)
    if attempt is None:
        return
    approved = approved_submission_version(session, attempt)
    if approved is None:
        return
    _submission_id, version = approved
    now = at or utc_now()
    revoke_removed_grants_for_replacement(
        session,
        attempt=attempt,
        version=version,
        new_committee=new_committee,
        old_committee_id=old_committee_id,
        actor_user_id=actor_user_id,
        at=now,
        replacement_id=replacement_id,
        request_id=request_id,
        ip_address=ip_address,
    )
    sync_grants_for_committee(
        session,
        attempt=attempt,
        version=version,
        committee=new_committee,
        actor_user_id=actor_user_id,
        at=now,
        reason="COMMITTEE_REPLACEMENT",
        request_id=request_id,
        ip_address=ip_address,
        replacement_id=replacement_id,
    )


def reconcile_exceptional_approval(session: Session, attempt: ThesisAttempt) -> None:
    """Clear residual eligibility and reconcile active appointments after exception."""

    exception = session.scalar(
        select(ExceptionalApproval).where(ExceptionalApproval.attempt_id == attempt.id)
    )
    if exception is None:
        return
    now = utc_now()
    actor_user_id = exception.approved_by_user_id
    changed = False
    previous_eligible = attempt.additional_call_eligible_at
    if previous_eligible is not None:
        before_eligible = previous_eligible
        attempt.additional_call_eligible_at = None
        changed = True
        record_audit(
            session,
            action="submission.exceptional_approval.eligibility_cleared",
            entity_type="thesis_attempt",
            entity_id=attempt.id,
            actor_user_id=actor_user_id,
            before={"additional_call_eligible_at": before_eligible},
            after={"additional_call_eligible_at": None, "exceptional_approval_id": exception.id},
        )
    active_appointments = list(
        session.scalars(
            select(DefenceAppointment)
            .where(
                DefenceAppointment.attempt_id == attempt.id,
                DefenceAppointment.state.in_(_ACTIVE_APPOINTMENT_STATES),
            )
            .order_by(DefenceAppointment.id)
        ).all()
    )
    cancelled_ids: list[str] = []
    for appointment in active_appointments:
        before_state = appointment.state
        appointment.state = DefenceAppointmentState.CANCELLED.value
        appointment.cancelled_by_user_id = None
        appointment.cancelled_at = now
        appointment.cancel_reason = "EXCEPTIONAL_APPROVAL_RECONCILIATION"
        appointment.updated_at = now
        if before_state == DefenceAppointmentState.CONFIRMED.value:
            scheduling_calendar.record_defence_calendar_change(
                session,
                attempt_id=appointment.attempt_id,
                appointment_id=appointment.id,
                changed_at=now,
            )
        session.flush()
        cancelled_ids.append(appointment.id)
        changed = True
        record_audit(
            session,
            action="defence.appointment.cancelled_on_reconciliation",
            entity_type="defence_appointment",
            entity_id=appointment.id,
            actor_user_id=actor_user_id,
            reason="EXCEPTIONAL_APPROVAL_RECONCILIATION",
            before={"state": before_state},
            after={
                "state": appointment.state,
                "cancelled_at": now,
                "cancel_reason": appointment.cancel_reason,
                "attempt_id": attempt.id,
                "exceptional_approval_id": exception.id,
            },
        )
    if not changed:
        existing = session.scalar(
            select(AuditEvent.id)
            .where(
                AuditEvent.action == "submission.exceptional_approval.reconciled",
                AuditEvent.entity_id == exception.id,
            )
            .limit(1)
        )
        if existing is not None:
            return
    historical_cancelled_ids = list(
        session.scalars(
            select(DefenceAppointment.id)
            .where(
                DefenceAppointment.attempt_id == attempt.id,
                DefenceAppointment.state == DefenceAppointmentState.CANCELLED.value,
            )
            .order_by(DefenceAppointment.id)
        ).all()
    )
    all_cancelled_ids = sorted(set(historical_cancelled_ids) | set(cancelled_ids))
    record_audit(
        session,
        action="submission.exceptional_approval.reconciled",
        entity_type="exceptional_approval",
        entity_id=exception.id,
        actor_user_id=actor_user_id,
        reason=exception.reason,
        before={
            "previous_attempt_status": exception.previous_attempt_status,
            "additional_call_eligible_at": exception.previous_additional_call_eligible_at,
        },
        after={
            "attempt_id": attempt.id,
            "exceptional_approval_id": exception.id,
            "previous_attempt_status": exception.previous_attempt_status,
            "additional_call_eligible_at": attempt.additional_call_eligible_at,
            "cancelled_appointment_ids": all_cancelled_ids,
        },
    )


__all__ = [
    "AttemptLifecycleNotifications",
    "DossierApprovalHook",
    "SubmissionNotificationHook",
    "reconcile_exceptional_approval",
    "sync_committee_activation_dossier",
    "sync_replacement_dossier_grants",
]
