"""Frozen P3.3 lifecycle interfaces consumed by P3.4 and Phase 4."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.reviews.models import (
    CheckResult,
    Evaluation,
    ExceptionalApproval,
    PrivateApproverNotice,
)
from backend.modules.submissions.models import SubmissionVersion
from backend.shared.domain import (
    ApprovalKind,
    EvaluationStatus,
    SubmissionCheckType,
)


class ApprovalLifecycleHook:
    """No-op approval hook boundary; P3.4 installs dossier/access/notifications."""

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
        del (
            session,
            attempt,
            version,
            approval_kind,
            exceptional_approval,
            actor_user_id,
            at,
            request_id,
            ip_address,
        )
        return None


_CHECK_ORDER = {
    SubmissionCheckType.PLAGIARISM.value: 0,
    SubmissionCheckType.FORMAT.value: 1,
}


def get_check_results(session: Session, version_id: str) -> list[CheckResult]:
    rows = list(
        session.scalars(
            select(CheckResult).where(CheckResult.submission_version_id == version_id)
        ).all()
    )
    return sorted(rows, key=lambda row: (_CHECK_ORDER.get(row.check_type, 99), row.id))


def get_advisor_evaluation(session: Session, version_id: str) -> Evaluation | None:
    return session.scalar(select(Evaluation).where(Evaluation.submission_version_id == version_id))


def get_frozen_advisor_evaluation(session: Session, version_id: str) -> Evaluation | None:
    return session.scalar(
        select(Evaluation).where(
            Evaluation.submission_version_id == version_id,
            Evaluation.status == EvaluationStatus.FROZEN.value,
            Evaluation.snapshot_json.is_not(None),
        )
    )


def get_private_notice(session: Session, version_id: str) -> PrivateApproverNotice | None:
    return session.scalar(
        select(PrivateApproverNotice).where(
            PrivateApproverNotice.submission_version_id == version_id
        )
    )


def get_frozen_private_notice(
    session: Session,
    version_id: str,
) -> PrivateApproverNotice | None:
    return session.scalar(
        select(PrivateApproverNotice).where(
            PrivateApproverNotice.submission_version_id == version_id,
            PrivateApproverNotice.frozen_at.is_not(None),
        )
    )


def get_exceptional_approval(session: Session, version_id: str) -> ExceptionalApproval | None:
    return session.scalar(
        select(ExceptionalApproval).where(ExceptionalApproval.submission_version_id == version_id)
    )


__all__ = [
    "ApprovalLifecycleHook",
    "get_advisor_evaluation",
    "get_check_results",
    "get_exceptional_approval",
    "get_frozen_advisor_evaluation",
    "get_frozen_private_notice",
    "get_private_notice",
]
