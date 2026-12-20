"""Bounded, idempotent student and approver submission deadline reminders."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.dossier.formatting import format_school_datetime
from backend.modules.dossier.notifications import current_approver_teacher_id
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.notifications import repository as notification_repository
from backend.modules.notifications.templates import (
    SUBMISSION_DEADLINE_REMINDER_TEMPLATE,
    SUBMISSION_REVIEW_REMINDER_TEMPLATE,
)
from backend.modules.notifications.workflow import (
    notify,
    recipient_for_student,
    recipient_for_teacher,
)
from backend.modules.reference.models import DefenceCall
from backend.modules.submissions.models import Submission, SubmissionVersion
from backend.modules.theses.models import Thesis
from backend.platform.db import Database
from backend.shared.domain import (
    SubmissionStatus,
    SubmissionVersionStatus,
    ThesisAttemptStatus,
)
from backend.shared.time import as_utc, utc_now

logger = logging.getLogger(__name__)


@dataclass(frozen=True, init=False)
class ReminderPolicy:
    """Configured lead times and batch bound for submission reminders."""

    student_first_lead_days: int = 7
    student_second_lead_days: int = 2
    approver_wait_days: int = 5
    approver_lead_days: int = 2
    batch_size: int = 100

    def __init__(
        self,
        student_first_lead_days: int | None = None,
        student_second_lead_days: int | None = None,
        approver_wait_days: int | None = None,
        approver_lead_days: int | None = None,
        batch_size: int | None = None,
        **aliases: int,
    ) -> None:
        long_names = {
            "reminder_student_first_lead_days": "student_first_lead_days",
            "reminder_student_second_lead_days": "student_second_lead_days",
            "reminder_approver_wait_days": "approver_wait_days",
            "reminder_approver_lead_days": "approver_lead_days",
            "reminder_batch_size": "batch_size",
        }
        provided = {
            "student_first_lead_days": student_first_lead_days,
            "student_second_lead_days": student_second_lead_days,
            "approver_wait_days": approver_wait_days,
            "approver_lead_days": approver_lead_days,
            "batch_size": batch_size,
        }
        for alias, field_name in long_names.items():
            if alias not in aliases:
                continue
            if provided[field_name] is not None:
                raise TypeError(f"ReminderPolicy got both {field_name} and {alias}.")
            provided[field_name] = aliases.pop(alias)
        if aliases:
            unknown = ", ".join(sorted(aliases))
            raise TypeError(f"Unexpected ReminderPolicy arguments: {unknown}")
        defaults = {
            "student_first_lead_days": 7,
            "student_second_lead_days": 2,
            "approver_wait_days": 5,
            "approver_lead_days": 2,
            "batch_size": 100,
        }
        for field_name, default in defaults.items():
            value = provided[field_name]
            object.__setattr__(self, field_name, default if value is None else value)
        self._validate()

    def _validate(self) -> None:
        if self.student_first_lead_days < 1:
            raise ValueError("The student first reminder lead must be at least 1 day.")
        if self.student_second_lead_days < 1:
            raise ValueError("The student second reminder lead must be at least 1 day.")
        if self.student_second_lead_days >= self.student_first_lead_days:
            raise ValueError(
                "The second student reminder lead must be shorter than the first lead."
            )
        if self.approver_wait_days < 1:
            raise ValueError("The approver wait reminder must be at least 1 day.")
        if self.approver_lead_days < 1:
            raise ValueError("The approver deadline reminder must be at least 1 day.")
        if self.batch_size < 1 or self.batch_size > 1000:
            raise ValueError("The reminder batch size must be between 1 and 1000.")

    @classmethod
    def from_settings(cls, settings: Settings) -> ReminderPolicy:
        return cls(
            student_first_lead_days=settings.reminder_student_first_lead_days,
            student_second_lead_days=settings.reminder_student_second_lead_days,
            approver_wait_days=settings.reminder_approver_wait_days,
            approver_lead_days=settings.reminder_approver_lead_days,
            batch_size=settings.reminder_batch_size,
        )

    @property
    def reminder_student_first_lead_days(self) -> int:
        return self.student_first_lead_days

    @property
    def reminder_student_second_lead_days(self) -> int:
        return self.student_second_lead_days

    @property
    def reminder_approver_wait_days(self) -> int:
        return self.approver_wait_days

    @property
    def reminder_approver_lead_days(self) -> int:
        return self.approver_lead_days

    @property
    def reminder_batch_size(self) -> int:
        return self.batch_size


@dataclass(frozen=True)
class ReminderRunSummary:
    scanned_student: int = 0
    scanned_approver: int = 0
    student_enqueued: int = 0
    approver_enqueued: int = 0

    @property
    def total(self) -> int:
        return self.student_enqueued + self.approver_enqueued

    @property
    def student_reminders(self) -> int:
        return self.student_enqueued

    @property
    def approver_reminders(self) -> int:
        return self.approver_enqueued


def _student_candidates(
    session: Session,
    *,
    now: datetime,
    policy: ReminderPolicy,
) -> list[str]:
    maximum_lead = max(policy.student_first_lead_days, policy.student_second_lead_days)
    rows = session.execute(
        select(ThesisAttempt.id)
        .join(DefenceCall, DefenceCall.id == ThesisAttempt.call_id)
        .where(
            ThesisAttempt.status.in_(
                (
                    ThesisAttemptStatus.ENROLLED.value,
                    ThesisAttemptStatus.UNDER_REVIEW.value,
                )
            ),
            DefenceCall.submission_deadline > now,
            DefenceCall.submission_deadline <= now + timedelta(days=maximum_lead),
        )
        .order_by(DefenceCall.submission_deadline, ThesisAttempt.id)
        .limit(policy.batch_size)
    ).all()
    return [str(row[0]) for row in rows]


def _approver_candidates(
    session: Session,
    *,
    now: datetime,
    policy: ReminderPolicy,
) -> list[str]:
    rows = session.execute(
        select(SubmissionVersion.id)
        .join(Submission, Submission.id == SubmissionVersion.submission_id)
        .join(ThesisAttempt, ThesisAttempt.id == Submission.attempt_id)
        .join(DefenceCall, DefenceCall.id == ThesisAttempt.call_id)
        .where(
            ThesisAttempt.status == ThesisAttemptStatus.UNDER_REVIEW.value,
            Submission.status == SubmissionStatus.OPEN.value,
            SubmissionVersion.status == SubmissionVersionStatus.ACTIVE.value,
            DefenceCall.submission_deadline > now,
            or_(
                SubmissionVersion.created_at <= now - timedelta(days=policy.approver_wait_days),
                DefenceCall.submission_deadline <= now + timedelta(days=policy.approver_lead_days),
            ),
        )
        .order_by(DefenceCall.submission_deadline, SubmissionVersion.id)
        .limit(policy.batch_size)
    ).all()
    return [str(row[0]) for row in rows]


class ReminderWorker:
    """Derive and enqueue due submission reminders in bounded write transactions."""

    def __init__(
        self,
        database: Database,
        *,
        policy: ReminderPolicy | None = None,
        settings: Settings | None = None,
        timezone: str = "Europe/Andorra",
        max_attempts: int = 6,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self.database = database
        if settings is not None:
            self.policy = policy or ReminderPolicy.from_settings(settings)
            self.timezone = settings.timezone
            self.max_attempts = settings.outbox_max_attempts
        else:
            self.policy = policy or ReminderPolicy()
            self.timezone = timezone
            self.max_attempts = max_attempts
        self._clock = clock

    def _enqueue_student(
        self,
        session: Session,
        *,
        attempt_id: str,
        now: datetime,
    ) -> bool:
        attempt = session.get(ThesisAttempt, attempt_id)
        if attempt is None or attempt.status not in {
            ThesisAttemptStatus.ENROLLED.value,
            ThesisAttemptStatus.UNDER_REVIEW.value,
        }:
            return False
        call = session.get(DefenceCall, attempt.call_id)
        if call is None:
            return False
        deadline = as_utc(call.submission_deadline)
        if now >= deadline:
            return False
        remaining = deadline - now
        leads = sorted(
            {
                self.policy.student_first_lead_days,
                self.policy.student_second_lead_days,
            }
        )
        applicable = [lead for lead in leads if remaining <= timedelta(days=lead)]
        if not applicable:
            return False
        chosen_lead = min(applicable)
        dedupe_key = (
            f"submission-deadline-reminder:{attempt.id}:{deadline.isoformat()}:{chosen_lead}d"
        )
        if notification_repository.get_event_by_dedupe_key(session, dedupe_key) is not None:
            return False
        recipient = recipient_for_student(session, attempt.student_id)
        if recipient is None:
            return False
        thesis = session.get(Thesis, attempt.thesis_id)
        if thesis is None:
            return False
        notify(
            session,
            recipient=recipient,
            template=SUBMISSION_DEADLINE_REMINDER_TEMPLATE,
            variables={
                "thesis_title": thesis.title,
                "call_name": call.name,
                "submission_deadline": format_school_datetime(deadline, self.timezone),
            },
            dedupe_key=dedupe_key,
            aggregate_type="thesis_attempt",
            aggregate_id=attempt.id,
            request_id=None,
            max_attempts=self.max_attempts,
        )
        return True

    def _enqueue_approver(
        self,
        session: Session,
        *,
        version_id: str,
        now: datetime,
    ) -> bool:
        version = session.get(SubmissionVersion, version_id)
        if version is None or version.status != SubmissionVersionStatus.ACTIVE.value:
            return False
        submission = session.get(Submission, version.submission_id)
        if submission is None or submission.status != SubmissionStatus.OPEN.value:
            return False
        attempt = session.get(ThesisAttempt, submission.attempt_id)
        if attempt is None or attempt.status != ThesisAttemptStatus.UNDER_REVIEW.value:
            return False
        call = session.get(DefenceCall, attempt.call_id)
        if call is None:
            return False
        deadline = as_utc(call.submission_deadline)
        if now >= deadline:
            return False
        wait_due = now >= as_utc(version.created_at) + timedelta(
            days=self.policy.approver_wait_days
        )
        lead_due = now >= deadline - timedelta(days=self.policy.approver_lead_days)
        if not (wait_due or lead_due):
            return False
        dedupe_key = f"submission-review-reminder:{version.id}:{deadline.isoformat()}"
        if notification_repository.get_event_by_dedupe_key(session, dedupe_key) is not None:
            return False
        teacher_id = current_approver_teacher_id(session, attempt)
        if teacher_id is None:
            return False
        recipient = recipient_for_teacher(session, teacher_id)
        if recipient is None:
            return False
        thesis = session.get(Thesis, attempt.thesis_id)
        if thesis is None:
            return False
        notify(
            session,
            recipient=recipient,
            template=SUBMISSION_REVIEW_REMINDER_TEMPLATE,
            variables={
                "thesis_title": thesis.title,
                "call_name": call.name,
                "submission_deadline": format_school_datetime(deadline, self.timezone),
            },
            dedupe_key=dedupe_key,
            aggregate_type="submission_version",
            aggregate_id=version.id,
            request_id=None,
            max_attempts=self.max_attempts,
        )
        return True

    def process_once(self, *, now: datetime | None = None) -> ReminderRunSummary:
        current = as_utc(now) if now is not None else as_utc(self._clock())
        with self.database.read_session() as session:
            student_ids = _student_candidates(
                session,
                now=current,
                policy=self.policy,
            )
            approver_ids = _approver_candidates(
                session,
                now=current,
                policy=self.policy,
            )
        student_enqueued = 0
        for attempt_id in student_ids:
            try:
                with self.database.write_session() as session:
                    if self._enqueue_student(
                        session,
                        attempt_id=attempt_id,
                        now=current,
                    ):
                        student_enqueued += 1
            except Exception:
                logger.exception(
                    "student reminder failed",
                    extra={"attempt_id": attempt_id},
                )
        approver_enqueued = 0
        for version_id in approver_ids:
            try:
                with self.database.write_session() as session:
                    if self._enqueue_approver(
                        session,
                        version_id=version_id,
                        now=current,
                    ):
                        approver_enqueued += 1
            except Exception:
                logger.exception(
                    "approver reminder failed",
                    extra={"version_id": version_id},
                )
        return ReminderRunSummary(
            scanned_student=len(student_ids),
            scanned_approver=len(approver_ids),
            student_enqueued=student_enqueued,
            approver_enqueued=approver_enqueued,
        )

    def run_once(self, *, now: datetime | None = None) -> ReminderRunSummary:
        return self.process_once(now=now)


SubmissionReminderWorker = ReminderWorker


def enqueue_due_reminders(
    database: Database,
    *,
    policy: ReminderPolicy | None = None,
    settings: Settings | None = None,
    timezone: str = "Europe/Andorra",
    now: datetime | None = None,
    max_attempts: int = 6,
) -> ReminderRunSummary:
    worker = ReminderWorker(
        database,
        policy=policy,
        settings=settings,
        timezone=timezone,
        max_attempts=max_attempts,
    )
    return worker.process_once(now=now)


__all__ = [
    "ReminderPolicy",
    "ReminderRunSummary",
    "ReminderWorker",
    "SubmissionReminderWorker",
    "enqueue_due_reminders",
]
