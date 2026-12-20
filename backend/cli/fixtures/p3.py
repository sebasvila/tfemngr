"""Service-first P3.2–P3.4 helpers for Phase 3 human fixture scenarios."""

from __future__ import annotations

import asyncio
from decimal import Decimal
from io import BytesIO
from typing import Any

from sqlalchemy import select
from starlette.datastructures import Headers, UploadFile

from backend.cli.fixtures.context import FixtureContext, FixtureError, actor_for
from backend.cli.fixtures.files import SyntheticFile, synthetic_auxiliary_zip, synthetic_pdf
from backend.modules.dossier.hooks import AttemptLifecycleNotifications
from backend.modules.enrolment.lifecycle import expire_attempt
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.reference.models import DefenceCall
from backend.modules.reviews.models import (
    EvaluationScheme,
    PrivateApproverNotice,
    Rubric,
    RubricDimension,
)
from backend.modules.reviews.schemas import (
    AdvisorEvaluationRead,
    AdvisorEvaluationSave,
    AdvisorEvaluationSubmit,
    ApprovalResultRead,
    CheckDeclarationUpsert,
    CheckResultRead,
    EvaluationScoreInput,
    NormalApprovalRequest,
    PrivateNoticeUpdate,
    PrivateNoticeUpdateRead,
)
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.modules.submissions.schemas import SubmissionUploadResultRead
from backend.modules.theses.models import ThesisDegree
from backend.shared.domain import (
    CheckOutcome,
    SubmissionCheckType,
    SubmissionFileKind,
)


def _upload_part(part_name: str, file: SyntheticFile) -> tuple[str, UploadFile]:
    upload = UploadFile(
        file=BytesIO(file.content),
        size=len(file.content),
        filename=file.filename,
        headers=Headers({"content-type": file.media_type}),
    )
    return part_name, upload


def upload_fixture_version(
    context: FixtureContext,
    *,
    attempt_id: str,
    actor_login: str,
    key: str,
    auxiliary: bool = False,
    expected_active_version_id: str | None = None,
    idempotency_key: str | None = None,
) -> SubmissionUploadResultRead:
    manuscript = synthetic_pdf(key)
    file_parts = [_upload_part("manuscript", manuscript)]
    if auxiliary:
        file_parts.append(_upload_part("auxiliary", synthetic_auxiliary_zip(key)))
    actor = actor_for(context, actor_login)
    return asyncio.run(
        context.submissions.upload_submission(
            actor,
            attempt_id,
            file_parts=file_parts,
            expected_active_version_id=expected_active_version_id,
            idempotency_key=idempotency_key or f"fixture-{key}",
            context=context.request,
        )
    )


def _active_advisor_dimensions(
    context: FixtureContext,
    *,
    thesis_id: str,
) -> list[RubricDimension]:
    with context.database.read_session() as session:
        primary = session.scalar(
            select(ThesisDegree).where(
                ThesisDegree.thesis_id == thesis_id,
                ThesisDegree.kind == "PRIMARY",
            )
        )
        if primary is None:
            raise FixtureError("The thesis primary degree snapshot is missing.")
        scheme = session.scalar(
            select(EvaluationScheme).where(
                EvaluationScheme.level == primary.level,
                EvaluationScheme.status == "ACTIVE",
            )
        )
        if scheme is None:
            raise FixtureError("No active evaluation scheme exists for the thesis level.")
        rubric = session.scalar(
            select(Rubric).where(
                Rubric.evaluation_scheme_id == scheme.id,
                Rubric.kind == "ADVISOR",
            )
        )
        if rubric is None:
            raise FixtureError("The active evaluation scheme has no advisor rubric.")
        return list(
            session.scalars(
                select(RubricDimension)
                .where(RubricDimension.rubric_id == rubric.id)
                .order_by(RubricDimension.position)
            ).all()
        )


def record_fixture_check(
    context: FixtureContext,
    *,
    version_id: str,
    check_type: SubmissionCheckType,
    actor_login: str = "teacher1",
) -> CheckResultRead:
    outcome = (
        CheckOutcome.NO_ISSUE
        if check_type is SubmissionCheckType.PLAGIARISM
        else CheckOutcome.PASSED
    )
    return context.reviews.upsert_check(
        actor_for(context, actor_login),
        version_id,
        CheckDeclarationUpsert(check_type=check_type, outcome=outcome),
        context.request,
    )


def save_fixture_evaluation_draft(
    context: FixtureContext,
    *,
    version_id: str,
    thesis_id: str,
    actor_login: str = "teacher1",
    score: str = "8.50",
) -> AdvisorEvaluationRead:
    dimensions = _active_advisor_dimensions(context, thesis_id=thesis_id)
    return context.reviews.save_evaluation(
        actor_for(context, actor_login),
        version_id,
        AdvisorEvaluationSave(
            scores=[
                EvaluationScoreInput(dimension_id=dimension.id, score=Decimal(score))
                for dimension in dimensions
            ]
        ),
        context.request,
    )


def complete_fixture_evaluation(
    context: FixtureContext,
    *,
    version_id: str,
    thesis_id: str,
    actor_login: str = "teacher1",
    score: str = "8.50",
) -> AdvisorEvaluationRead:
    saved = save_fixture_evaluation_draft(
        context,
        version_id=version_id,
        thesis_id=thesis_id,
        actor_login=actor_login,
        score=score,
    )
    return context.reviews.submit_evaluation(
        actor_for(context, actor_login),
        version_id,
        AdvisorEvaluationSubmit(expected_version=saved.version),
        context.request,
    )


def save_fixture_notice(
    context: FixtureContext,
    *,
    version_id: str,
    content: str,
    actor_login: str = "teacher1",
    expected_version: int | None = None,
) -> PrivateNoticeUpdateRead:
    return context.reviews.update_private_notice(
        actor_for(context, actor_login),
        version_id,
        PrivateNoticeUpdate(content=content, expected_version=expected_version),
        context.request,
    )


def approve_fixture_version(
    context: FixtureContext,
    *,
    attempt_id: str,
    version_id: str,
    actor_login: str = "teacher1",
) -> ApprovalResultRead:
    with context.database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        if attempt is None:
            raise FixtureError("The thesis attempt does not exist for approval.")
        attempt_version = attempt.version
    return context.reviews.approve_normal(
        actor_for(context, actor_login),
        version_id,
        NormalApprovalRequest(expected_attempt_version=attempt_version),
        context.request,
    )


def prepare_ready_review(
    context: FixtureContext,
    *,
    attempt_id: str,
    version_id: str,
    thesis_id: str,
    checks: tuple[SubmissionCheckType, ...],
    complete_evaluation: bool,
    notice: str | None = None,
    actor_login: str = "teacher1",
) -> None:
    for check_type in checks:
        record_fixture_check(
            context,
            version_id=version_id,
            check_type=check_type,
            actor_login=actor_login,
        )
    if complete_evaluation:
        complete_fixture_evaluation(
            context,
            version_id=version_id,
            thesis_id=thesis_id,
            actor_login=actor_login,
        )
    else:
        save_fixture_evaluation_draft(
            context,
            version_id=version_id,
            thesis_id=thesis_id,
            actor_login=actor_login,
        )
    if notice is not None:
        save_fixture_notice(context, version_id=version_id, content=notice, actor_login=actor_login)


def expire_fixture_attempt(context: FixtureContext, *, attempt_id: str) -> None:
    """Expire one fixture attempt at its call deadline using the real lifecycle."""

    notifications = AttemptLifecycleNotifications(
        timezone=context.settings.timezone,
        max_attempts=context.settings.outbox_max_attempts,
    )
    with context.database.write_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        if attempt is None:
            raise FixtureError("The thesis attempt does not exist for expiry.")
        if attempt.status == "EXPIRED":
            return
        call = session.get(DefenceCall, attempt.call_id)
        if call is None:
            raise FixtureError("The defence call for the attempt is missing.")
        deadline = call.submission_deadline
        changed = expire_attempt(
            session,
            attempt,
            call=call,
            effective_at=deadline,
            now=deadline,
            expiry_reason="SUBMISSION_DEADLINE_PASSED",
            appointment_cancel_reason="SUBMISSION_DEADLINE_EXPIRED",
            notification_hook=notifications.on_attempt_expired,
            request_id=context.request.request_id,
        )
        if not changed:
            raise FixtureError("The fixture attempt could not be expired.")


def fixture_submission_ids(context: FixtureContext, *, attempt_id: str) -> dict[str, str]:
    with context.database.read_session() as session:
        submission = session.scalar(select(Submission).where(Submission.attempt_id == attempt_id))
        if submission is None:
            raise FixtureError("The fixture submission is missing.")
        versions = list(
            session.scalars(
                select(SubmissionVersion)
                .where(SubmissionVersion.submission_id == submission.id)
                .order_by(SubmissionVersion.version_number)
            ).all()
        )
        active = next((row for row in versions if row.status == "ACTIVE"), None)
        if active is None:
            raise FixtureError("The fixture submission has no active version.")
        files = {
            row.file_kind: row
            for row in session.scalars(
                select(FileObject).where(FileObject.submission_version_id == active.id)
            ).all()
        }
        notice = session.scalar(
            select(PrivateApproverNotice).where(
                PrivateApproverNotice.submission_version_id == active.id
            )
        )
    ids: dict[str, str] = {
        "submission": submission.id,
        "version": active.id,
        "active_version": active.id,
    }
    if SubmissionFileKind.MANUSCRIPT.value in files:
        ids["manuscript_file"] = files[SubmissionFileKind.MANUSCRIPT.value].id
    if SubmissionFileKind.AUXILIARY.value in files:
        ids["auxiliary_file"] = files[SubmissionFileKind.AUXILIARY.value].id
    if len(versions) > 1:
        ids["superseded_version"] = versions[0].id
    if notice is not None:
        ids["private_notice"] = notice.id
    return ids


def fixture_file_manifest(context: FixtureContext, *, version_id: str) -> dict[str, Any]:
    with context.database.read_session() as session:
        rows = list(
            session.scalars(
                select(FileObject).where(FileObject.submission_version_id == version_id)
            ).all()
        )
    return {
        "files": [
            {
                "id": row.id,
                "kind": row.file_kind,
                "filename": row.original_filename,
                "sha256": row.sha256,
                "size_bytes": row.size_bytes,
                "storage_key": row.storage_key,
            }
            for row in rows
        ]
    }


__all__ = [
    "approve_fixture_version",
    "complete_fixture_evaluation",
    "expire_fixture_attempt",
    "fixture_file_manifest",
    "fixture_submission_ids",
    "prepare_ready_review",
    "record_fixture_check",
    "save_fixture_evaluation_draft",
    "save_fixture_notice",
    "upload_fixture_version",
]
