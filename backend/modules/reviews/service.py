"""Application service for P3.3 checks, evaluation schemes, reviews, and approvals."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from backend.modules.audit.service import record_audit
from backend.modules.dossier.access import record_submission_access
from backend.modules.enrolment.lifecycle import (
    LifecycleError,
    ReconciliationHook,
)
from backend.modules.enrolment.lifecycle import (
    approve_exceptional as enrolment_approve_exceptional,
)
from backend.modules.enrolment.lifecycle import (
    approve_normal as enrolment_approve_normal,
)
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.models import User
from backend.modules.identity.roles import Permission, Role
from backend.modules.people.models import Person, Student, Teacher
from backend.modules.reference.models import DefenceCall, Degree
from backend.modules.reviews import lifecycle as review_lifecycle
from backend.modules.reviews.eligibility import (
    exceptional_attempt_status_allowed,
    later_attempt_exists,
)
from backend.modules.reviews.lifecycle import ApprovalLifecycleHook
from backend.modules.reviews.limits import (
    CHECK_NOTES_MAX_CHARS,
    EXCEPTIONAL_REASON_MAX_CHARS,
    PRIVATE_NOTICE_MAX_CHARS,
)
from backend.modules.reviews.models import (
    CheckResult,
    Evaluation,
    EvaluationScheme,
    ExceptionalApproval,
    PrivateApproverNotice,
    Rubric,
    RubricDimension,
)
from backend.modules.reviews.policy import (
    ScoreValidationError,
    build_snapshot,
    calculate_score_hundredths,
    dump_scores,
    dump_snapshot,
    parse_score_hundredths,
    parse_stored_scores,
    score_to_string,
)
from backend.modules.reviews.schemas import (
    AdvisorEvaluationRead,
    AdvisorEvaluationSave,
    AdvisorEvaluationSubmit,
    AdvisorRubricInput,
    ApprovalResultRead,
    ApproverReviewRead,
    ApproverSubmissionList,
    ApproverSubmissionRead,
    CheckDeclarationUpsert,
    CheckResultRead,
    EvaluationDimensionRead,
    EvaluationSchemeActivate,
    EvaluationSchemeCreate,
    EvaluationSchemeList,
    EvaluationSchemeRead,
    EvaluationSchemeSummaryRead,
    EvaluationSchemeUpdate,
    EvaluationScoreInput,
    ExceptionalApprovalRead,
    ExceptionalApprovalRequest,
    ExceptionalReviewRead,
    NormalApprovalRequest,
    PrivateApproverNoticeRead,
    PrivateNoticeUpdate,
    PrivateNoticeUpdateRead,
    RubricDimensionRead,
    RubricRead,
)
from backend.modules.submissions import lifecycle as submission_lifecycle
from backend.modules.submissions.lifecycle import SubmissionLifecycleError
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.modules.submissions.schemas import (
    SubmissionFileRead,
    SubmissionVersionRead,
)
from backend.modules.submissions.titles import (
    build_display_filename,
    load_file_title_context,
)
from backend.modules.theses.models import Thesis, ThesisSupervisor
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.shared.domain import (
    ApprovalKind,
    CheckOutcome,
    DegreeLevel,
    EvaluationSchemeStatus,
    EvaluationStatus,
    ExceptionalApprovalReasonCategory,
    ReviewRecordingMode,
    RubricKind,
    SubmissionAccessKind,
    SubmissionAccessRoleScope,
    SubmissionCheckType,
    SubmissionFileKind,
    SubmissionStatus,
    SubmissionVersionStatus,
    ThesisAttemptStatus,
    ThesisSupervisorRole,
)
from backend.shared.text_limits import LINE_MAX_CHARS, PARAGRAPH_MAX_CHARS
from backend.shared.time import as_utc, utc_now

_REQUIRED_CHECKS: tuple[tuple[SubmissionCheckType, CheckOutcome], ...] = (
    (SubmissionCheckType.PLAGIARISM, CheckOutcome.NO_ISSUE),
    (SubmissionCheckType.FORMAT, CheckOutcome.PASSED),
)
_EXPECTED_CHECK_OUTCOME = dict(_REQUIRED_CHECKS)
_KIND_ORDER = {
    SubmissionFileKind.MANUSCRIPT: 0,
    SubmissionFileKind.AUXILIARY: 1,
}
_RUBRIC_KIND_ORDER = {
    RubricKind.ADVISOR: 0,
    RubricKind.COMMITTEE_MEMBER: 1,
}
_APPROVER_SUPERVISOR_ROLES = (
    ThesisSupervisorRole.ADVISOR.value,
    ThesisSupervisorRole.TUTOR.value,
)


def _problem(
    status_code: int,
    code: ErrorCode,
    detail: str,
    *,
    field: str | None = None,
    message: str | None = None,
    errors: list[ProblemFieldError] | None = None,
) -> ProblemException:
    if errors is None and field is not None:
        errors = [ProblemFieldError(field=field, message=message or detail)]
    return ProblemException(
        status_code=status_code,
        code=code,
        detail=detail,
        errors=errors or [],
    )


def _validation(field: str, message: str, *, detail: str | None = None) -> ProblemException:
    return _problem(
        422,
        ErrorCode.VALIDATION_ERROR,
        detail or message,
        field=field,
        message=message,
    )


def _stale(
    detail: str = "This record changed since it was loaded. Refresh and try again.",
) -> ProblemException:
    return _problem(409, ErrorCode.STALE_VERSION, detail)


def _forbidden(
    detail: str = "You do not have permission to perform this action.",
) -> ProblemException:
    return _problem(403, ErrorCode.NOT_AUTHORIZED, detail)


def _not_found(detail: str = "The requested resource does not exist.") -> ProblemException:
    return _problem(404, ErrorCode.NOT_FOUND, detail)


def _normalize_text(value: str) -> str:
    return value.strip()


def _normalize_notice_content(value: str) -> str:
    normalized = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    if any(
        (ord(char) < 32 and char not in {"\n", "\t"}) or ord(char) == 127 for char in normalized
    ):
        raise _validation(
            "body.content",
            "The private notice contains unsupported characters.",
        )
    if len(normalized) > PRIVATE_NOTICE_MAX_CHARS:
        raise _validation(
            "body.content",
            f"The private notice must be at most {PRIVATE_NOTICE_MAX_CHARS:,} characters.",
        )
    return normalized


def _normalize_notes(value: str | None, *, field: str = "body.notes") -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > CHECK_NOTES_MAX_CHARS:
        raise _validation(
            field,
            f"The notes must be at most {CHECK_NOTES_MAX_CHARS} characters.",
        )
    return cleaned


def _version_read(session: Session, version: SubmissionVersion) -> SubmissionVersionRead:
    files = list(
        session.scalars(
            select(FileObject).where(FileObject.submission_version_id == version.id)
        ).all()
    )
    ordered = sorted(
        files,
        key=lambda item: (_KIND_ORDER.get(SubmissionFileKind(item.file_kind), 99), item.id),
    )
    title_context = load_file_title_context(session, version.id)
    return SubmissionVersionRead(
        id=version.id,
        submission_id=version.submission_id,
        version_number=version.version_number,
        status=SubmissionVersionStatus(version.status),
        uploaded_by_user_id=version.uploaded_by_user_id,
        created_at=version.created_at,
        superseded_at=version.superseded_at,
        approved_at=version.approved_at,
        files=[
            SubmissionFileRead(
                id=item.id,
                file_kind=SubmissionFileKind(item.file_kind),
                original_filename=item.original_filename,
                display_filename=build_display_filename(
                    title_context,
                    version_number=version.version_number,
                    file_kind=SubmissionFileKind(item.file_kind),
                    original_filename=item.original_filename,
                ),
                media_type=item.media_type,
                size_bytes=item.size_bytes,
                sha256=item.sha256,
                created_at=item.created_at,
            )
            for item in ordered
        ],
    )


def _check_read(row: CheckResult) -> CheckResultRead:
    return CheckResultRead(
        id=row.id,
        submission_version_id=row.submission_version_id,
        check_type=SubmissionCheckType(row.check_type),
        outcome=CheckOutcome(row.outcome),
        notes=row.notes,
        recorded_by_user_id=row.recorded_by_user_id,
        recorded_at=row.recorded_at,
        recording_mode=ReviewRecordingMode(row.recording_mode),
        exceptional_approval_id=row.exceptional_approval_id,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _notice_read(row: PrivateApproverNotice) -> PrivateApproverNoticeRead:
    return PrivateApproverNoticeRead(
        id=row.id,
        submission_version_id=row.submission_version_id,
        content=row.content,
        created_by_user_id=row.created_by_user_id,
        updated_by_user_id=row.updated_by_user_id,
        recording_mode=ReviewRecordingMode(row.recording_mode),
        exceptional_approval_id=row.exceptional_approval_id,
        frozen_at=row.frozen_at,
        frozen_by_user_id=row.frozen_by_user_id,
        version=row.version,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _exception_read(row: ExceptionalApproval) -> ExceptionalApprovalRead:
    return ExceptionalApprovalRead(
        id=row.id,
        attempt_id=row.attempt_id,
        submission_version_id=row.submission_version_id,
        approved_by_user_id=row.approved_by_user_id,
        original_approver_teacher_id=row.original_approver_teacher_id,
        reason_category=ExceptionalApprovalReasonCategory(row.reason_category),
        reason=row.reason,
        previous_attempt_status=row.previous_attempt_status,
        previous_additional_call_eligible_at=row.previous_additional_call_eligible_at,
        submission_deadline=row.submission_deadline,
        deadline_override=row.deadline_override,
        approved_at=row.approved_at,
        created_at=row.created_at,
    )


def _dimension_read(dimension: RubricDimension) -> RubricDimensionRead:
    return RubricDimensionRead(
        id=dimension.id,
        position=dimension.position,
        title=dimension.title,
        description=dimension.description,
        weight_percent=dimension.weight_percent,
    )


@dataclass
class _ReviewWriteContext:
    version: SubmissionVersion
    submission: Submission
    attempt: ThesisAttempt
    call: DefenceCall
    thesis: Thesis
    level: DegreeLevel
    teacher: Teacher
    now: datetime


@dataclass
class _RawVersionContext:
    version: SubmissionVersion
    submission: Submission
    attempt: ThesisAttempt
    call: DefenceCall
    thesis: Thesis


class ReviewService:
    """Application boundary for P3.3 scheme administration and approver review."""

    def __init__(
        self,
        database: Database,
        *,
        approval_hook: ApprovalLifecycleHook | None = None,
        reconciliation_hook: ReconciliationHook | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.database = database
        self.approval_hook: ApprovalLifecycleHook = approval_hook or ApprovalLifecycleHook()
        self.reconciliation_hook = reconciliation_hook
        self._clock = clock

    def _now(self) -> datetime:
        return as_utc((self._clock or utc_now)())

    @staticmethod
    def _require_permission(actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _forbidden()

    @staticmethod
    def _require_vice(actor: Actor) -> None:
        if (
            Role.VICEDEAN not in actor.roles
            or Permission.SUBMISSION_EXCEPTIONAL_APPROVAL not in actor.permissions
        ):
            raise _forbidden("Only the vice-dean can use exceptional approval.")

    @staticmethod
    def _load_attempt_for_update(session: Session, attempt_id: str) -> ThesisAttempt | None:
        statement = select(ThesisAttempt).where(ThesisAttempt.id == attempt_id)
        if session.get_bind().dialect.name == "postgresql":
            statement = statement.with_for_update()
        return session.scalar(statement)

    @staticmethod
    def _current_approver_teacher(
        session: Session,
        actor: Actor,
        attempt: ThesisAttempt,
    ) -> Teacher | None:
        teacher = session.scalar(select(Teacher).where(Teacher.person_id == actor.user.person_id))
        if teacher is None:
            return None
        link = session.scalar(
            select(ThesisSupervisor.id)
            .where(
                ThesisSupervisor.thesis_id == attempt.thesis_id,
                ThesisSupervisor.teacher_id == teacher.id,
                ThesisSupervisor.role.in_(_APPROVER_SUPERVISOR_ROLES),
            )
            .limit(1)
        )
        return teacher if link is not None else None

    @staticmethod
    def _approver_for_attempt(
        session: Session,
        attempt: ThesisAttempt,
    ) -> tuple[Teacher | None, str | None]:
        teacher = session.scalar(
            select(Teacher)
            .join(ThesisSupervisor, ThesisSupervisor.teacher_id == Teacher.id)
            .where(
                ThesisSupervisor.thesis_id == attempt.thesis_id,
                ThesisSupervisor.role.in_(_APPROVER_SUPERVISOR_ROLES),
                ThesisSupervisor.teacher_id.is_not(None),
            )
            .order_by(ThesisSupervisor.role, ThesisSupervisor.id)
            .limit(1)
        )
        if teacher is None:
            return None, None
        user_id = session.scalar(select(User.id).where(User.person_id == teacher.person_id))
        return teacher, user_id

    @staticmethod
    def _thesis_level(session: Session, thesis: Thesis) -> DegreeLevel:
        degree = session.get(Degree, thesis.degree_id)
        if degree is None:
            raise _problem(
                409, ErrorCode.ATTEMPT_TRANSITION_INVALID, "The thesis degree does not exist."
            )
        return DegreeLevel(degree.level)

    @staticmethod
    def _resolve_version_ids(session: Session, version_id: str) -> tuple[str, str] | None:
        row = session.execute(
            select(SubmissionVersion.submission_id, Submission.attempt_id)
            .join(Submission, Submission.id == SubmissionVersion.submission_id)
            .where(SubmissionVersion.id == version_id)
        ).first()
        if row is None:
            return None
        return str(row[0]), str(row[1])

    def _load_raw_version_context(
        self,
        session: Session,
        version_id: str,
    ) -> _RawVersionContext:
        row = session.execute(
            select(SubmissionVersion.submission_id, Submission.attempt_id)
            .join(Submission, Submission.id == SubmissionVersion.submission_id)
            .where(SubmissionVersion.id == version_id)
        ).first()
        if row is None:
            raise _not_found("The submission version does not exist.")
        version = session.get(SubmissionVersion, version_id)
        submission = session.get(Submission, str(row[0]))
        attempt = session.get(ThesisAttempt, str(row[1]))
        if version is None or submission is None or attempt is None:
            raise _not_found("The submission version does not exist.")
        call = session.get(DefenceCall, attempt.call_id)
        thesis = session.get(Thesis, attempt.thesis_id)
        if call is None or thesis is None:
            raise _not_found("The thesis attempt context does not exist.")
        return _RawVersionContext(
            version=version,
            submission=submission,
            attempt=attempt,
            call=call,
            thesis=thesis,
        )

    def _lock_version_context(
        self,
        session: Session,
        version_id: str,
    ) -> _RawVersionContext:
        ids = self._resolve_version_ids(session, version_id)
        if ids is None:
            raise _not_found("The submission version does not exist.")
        submission_id, attempt_id = ids
        attempt = self._load_attempt_for_update(session, attempt_id)
        if attempt is None:
            raise _not_found("The thesis attempt does not exist.")
        version = session.get(SubmissionVersion, version_id)
        submission = session.get(Submission, submission_id)
        if version is None or submission is None:
            raise _not_found("The submission version does not exist.")
        call = session.get(DefenceCall, attempt.call_id)
        thesis = session.get(Thesis, attempt.thesis_id)
        if call is None or thesis is None:
            raise _not_found("The thesis attempt context does not exist.")
        return _RawVersionContext(
            version=version,
            submission=submission,
            attempt=attempt,
            call=call,
            thesis=thesis,
        )

    def _lock_review_write(
        self,
        session: Session,
        actor: Actor,
        version_id: str,
        permission: Permission,
        *,
        deadline_code: ErrorCode = ErrorCode.SUBMISSION_DEADLINE_PASSED,
    ) -> _ReviewWriteContext:
        self._require_permission(actor, permission)
        raw = self._lock_version_context(session, version_id)
        teacher = self._current_approver_teacher(session, actor, raw.attempt)
        if teacher is None:
            raise _forbidden("You cannot review this submission.")
        if raw.submission.status == SubmissionStatus.LOCKED.value:
            raise _problem(409, ErrorCode.SUBMISSION_LOCKED, "The submission is locked.")
        if raw.version.status != SubmissionVersionStatus.ACTIVE.value:
            raise _problem(
                409,
                ErrorCode.SUBMISSION_VERSION_NOT_ACTIVE,
                "The submission version is not active.",
            )
        if raw.attempt.status != ThesisAttemptStatus.UNDER_REVIEW.value:
            raise _problem(
                409,
                ErrorCode.ATTEMPT_TRANSITION_INVALID,
                "Only an attempt under review can be reviewed.",
            )
        now = self._now()
        if now >= as_utc(raw.call.submission_deadline):
            raise _problem(
                409,
                deadline_code,
                "The submission deadline has passed.",
            )
        return _ReviewWriteContext(
            version=raw.version,
            submission=raw.submission,
            attempt=raw.attempt,
            call=raw.call,
            thesis=raw.thesis,
            level=self._thesis_level(session, raw.thesis),
            teacher=teacher,
            now=now,
        )

    def _load_rubric(
        self, session: Session, rubric_id: str
    ) -> tuple[Rubric, list[RubricDimension]]:
        rubric = session.get(Rubric, rubric_id)
        if rubric is None:
            raise _problem(500, ErrorCode.INTERNAL_ERROR, "The rubric is missing.")
        dimensions = list(
            session.scalars(
                select(RubricDimension)
                .where(RubricDimension.rubric_id == rubric.id)
                .order_by(RubricDimension.position, RubricDimension.id)
            ).all()
        )
        return rubric, dimensions

    def _rubric_for_scheme(
        self,
        session: Session,
        scheme_id: str,
        kind: RubricKind = RubricKind.ADVISOR,
    ) -> Rubric | None:
        return session.scalar(
            select(Rubric).where(
                Rubric.evaluation_scheme_id == scheme_id,
                Rubric.kind == kind.value,
            )
        )

    def _active_scheme_for_level(
        self,
        session: Session,
        level: DegreeLevel,
    ) -> EvaluationScheme | None:
        return session.scalar(
            select(EvaluationScheme).where(
                EvaluationScheme.level == level.value,
                EvaluationScheme.status == EvaluationSchemeStatus.ACTIVE.value,
            )
        )

    def _scheme_read(self, session: Session, scheme: EvaluationScheme) -> EvaluationSchemeRead:
        rubrics = list(
            session.scalars(
                select(Rubric)
                .where(Rubric.evaluation_scheme_id == scheme.id)
                .order_by(Rubric.kind, Rubric.id)
            ).all()
        )
        rubric_reads: list[RubricRead] = []
        advisor_title = ""
        advisor_count = 0
        advisor_read: RubricRead | None = None
        committee_read: RubricRead | None = None
        for rubric in sorted(
            rubrics, key=lambda row: _RUBRIC_KIND_ORDER.get(RubricKind(row.kind), 99)
        ):
            dimensions = list(
                session.scalars(
                    select(RubricDimension)
                    .where(RubricDimension.rubric_id == rubric.id)
                    .order_by(RubricDimension.position, RubricDimension.id)
                ).all()
            )
            read = RubricRead(
                id=rubric.id,
                kind=RubricKind(rubric.kind),
                title=rubric.title,
                version=rubric.version,
                dimensions=[_dimension_read(item) for item in dimensions],
            )
            rubric_reads.append(read)
            if read.kind is RubricKind.ADVISOR:
                advisor_title = read.title
                advisor_count = len(read.dimensions)
                advisor_read = read
            elif read.kind is RubricKind.COMMITTEE_MEMBER:
                committee_read = read
        del rubric_reads
        if advisor_read is None:
            raise _problem(500, ErrorCode.INTERNAL_ERROR, "The advisor rubric is missing.")
        return EvaluationSchemeRead(
            id=scheme.id,
            level=DegreeLevel(scheme.level),
            version_number=scheme.version_number,
            status=EvaluationSchemeStatus(scheme.status),
            advisor_rubric_title=advisor_title,
            advisor_dimension_count=advisor_count,
            version=scheme.version,
            created_at=scheme.created_at,
            updated_at=scheme.updated_at,
            activated_at=scheme.activated_at,
            retired_at=scheme.retired_at,
            created_by_user_id=scheme.created_by_user_id,
            activated_by_user_id=scheme.activated_by_user_id,
            retired_by_user_id=scheme.retired_by_user_id,
            advisor_weight_percent=scheme.advisor_weight_percent,
            committee_weight_percent=scheme.committee_weight_percent,
            honors_threshold=scheme.honors_threshold,
            rounding_rule=scheme.rounding_rule,
            advisor_rubric=advisor_read,
            committee_rubric=committee_read,
        )

    def _scheme_summaries(
        self,
        session: Session,
        schemes: list[EvaluationScheme],
    ) -> list[EvaluationSchemeSummaryRead]:
        if not schemes:
            return []
        scheme_ids = [scheme.id for scheme in schemes]
        rubrics = {
            rubric.evaluation_scheme_id: rubric
            for rubric in session.scalars(
                select(Rubric).where(
                    Rubric.evaluation_scheme_id.in_(scheme_ids),
                    Rubric.kind == RubricKind.ADVISOR.value,
                )
            ).all()
        }
        rubric_ids = [rubric.id for rubric in rubrics.values()]
        counts: dict[str, int] = {}
        if rubric_ids:
            counts = {
                str(row[0]): int(row[1])
                for row in session.execute(
                    select(RubricDimension.rubric_id, func.count())
                    .where(RubricDimension.rubric_id.in_(rubric_ids))
                    .group_by(RubricDimension.rubric_id)
                ).all()
            }
        summaries: list[EvaluationSchemeSummaryRead] = []
        for scheme in schemes:
            rubric = rubrics.get(scheme.id)
            if rubric is None:
                raise _problem(500, ErrorCode.INTERNAL_ERROR, "The advisor rubric is missing.")
            summaries.append(
                EvaluationSchemeSummaryRead(
                    id=scheme.id,
                    level=DegreeLevel(scheme.level),
                    version_number=scheme.version_number,
                    status=EvaluationSchemeStatus(scheme.status),
                    advisor_rubric_title=rubric.title,
                    advisor_dimension_count=counts.get(rubric.id, 0),
                    version=scheme.version,
                    created_at=scheme.created_at,
                    updated_at=scheme.updated_at,
                    activated_at=scheme.activated_at,
                    retired_at=scheme.retired_at,
                )
            )
        return summaries

    def _validate_rubric_input(
        self,
        rubric: AdvisorRubricInput,
    ) -> tuple[str, list[dict[str, Any]]]:
        errors: list[ProblemFieldError] = []
        title = _normalize_text(rubric.title)
        if not title:
            errors.append(
                ProblemFieldError(
                    field="body.advisor_rubric.title",
                    message="The rubric title is required.",
                )
            )
        elif len(title) > LINE_MAX_CHARS:
            errors.append(
                ProblemFieldError(
                    field="body.advisor_rubric.title",
                    message=f"The rubric title must be at most {LINE_MAX_CHARS} characters.",
                )
            )
        dimensions = rubric.dimensions
        if not dimensions:
            errors.append(
                ProblemFieldError(
                    field="body.advisor_rubric.dimensions",
                    message="At least one dimension is required.",
                )
            )
        elif len(dimensions) > 20:
            errors.append(
                ProblemFieldError(
                    field="body.advisor_rubric.dimensions",
                    message="A rubric may have at most 20 dimensions.",
                )
            )
        normalized_titles: set[str] = set()
        normalized: list[dict[str, Any]] = []
        for index, item in enumerate(dimensions):
            base = f"body.advisor_rubric.dimensions[{index}]"
            item_title = _normalize_text(item.title)
            item_description = _normalize_text(item.description)
            if not item_title:
                errors.append(
                    ProblemFieldError(field=f"{base}.title", message="The title is required.")
                )
            elif len(item_title) > LINE_MAX_CHARS:
                errors.append(
                    ProblemFieldError(
                        field=f"{base}.title",
                        message=f"The title must be at most {LINE_MAX_CHARS} characters.",
                    )
                )
            else:
                key = " ".join(item_title.split()).casefold()
                if key in normalized_titles:
                    errors.append(
                        ProblemFieldError(
                            field=f"{base}.title",
                            message="Dimension titles must be unique.",
                        )
                    )
                normalized_titles.add(key)
            if not item_description:
                errors.append(
                    ProblemFieldError(
                        field=f"{base}.description",
                        message="The description is required.",
                    )
                )
            elif len(item_description) > PARAGRAPH_MAX_CHARS:
                errors.append(
                    ProblemFieldError(
                        field=f"{base}.description",
                        message=(
                            f"The description must be at most {PARAGRAPH_MAX_CHARS} characters."
                        ),
                    )
                )
            if item.weight_percent < 1 or item.weight_percent > 100:
                errors.append(
                    ProblemFieldError(
                        field=f"{base}.weight_percent",
                        message="The weight must be an integer between 1 and 100.",
                    )
                )
            normalized.append(
                {
                    "title": item_title,
                    "description": item_description,
                    "weight_percent": item.weight_percent,
                }
            )
        if normalized and sum(item["weight_percent"] for item in normalized) != 100:
            errors.append(
                ProblemFieldError(
                    field="body.advisor_rubric.dimensions",
                    message="The dimension weights must sum to 100.",
                )
            )
        if errors:
            raise _problem(
                422,
                ErrorCode.VALIDATION_ERROR,
                "One or more fields are invalid.",
                errors=errors,
            )
        return title, normalized

    def _rubric_data_from_scheme(
        self,
        session: Session,
        scheme: EvaluationScheme,
    ) -> tuple[str, list[dict[str, Any]]]:
        rubric = self._rubric_for_scheme(session, scheme.id)
        if rubric is None:
            raise _problem(500, ErrorCode.INTERNAL_ERROR, "The advisor rubric is missing.")
        dimensions = list(
            session.scalars(
                select(RubricDimension)
                .where(RubricDimension.rubric_id == rubric.id)
                .order_by(RubricDimension.position, RubricDimension.id)
            ).all()
        )
        return rubric.title, [
            {
                "title": item.title,
                "description": item.description,
                "weight_percent": item.weight_percent,
            }
            for item in dimensions
        ]

    @staticmethod
    def _rubric_json(title: str, dimensions: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "title": title,
            "dimensions": [
                {
                    "position": index,
                    "title": item["title"],
                    "description": item["description"],
                    "weight_percent": item["weight_percent"],
                }
                for index, item in enumerate(dimensions, start=1)
            ],
        }

    def list_schemes(
        self,
        actor: Actor,
        *,
        level: DegreeLevel | None,
        status: EvaluationSchemeStatus | None,
        limit: int,
        offset: int,
    ) -> EvaluationSchemeList:
        self._require_permission(actor, Permission.EVALUATION_SCHEME_READ)
        with self.database.read_session() as session:
            filters = []
            if level is not None:
                filters.append(EvaluationScheme.level == level.value)
            if status is not None:
                filters.append(EvaluationScheme.status == status.value)
            total = int(
                session.scalar(select(func.count()).select_from(EvaluationScheme).where(*filters))
                or 0
            )
            schemes = list(
                session.scalars(
                    select(EvaluationScheme)
                    .where(*filters)
                    .order_by(
                        EvaluationScheme.level.asc(),
                        EvaluationScheme.version_number.desc(),
                        EvaluationScheme.id.desc(),
                    )
                    .limit(limit)
                    .offset(offset)
                ).all()
            )
            return EvaluationSchemeList(
                items=self._scheme_summaries(session, schemes),
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_scheme(self, actor: Actor, scheme_id: str) -> EvaluationSchemeRead:
        self._require_permission(actor, Permission.EVALUATION_SCHEME_READ)
        with self.database.read_session() as session:
            scheme = session.get(EvaluationScheme, scheme_id)
            if scheme is None:
                raise _not_found("The evaluation scheme does not exist.")
            return self._scheme_read(session, scheme)

    def create_scheme(
        self,
        actor: Actor,
        payload: EvaluationSchemeCreate,
        context: RequestContext,
    ) -> EvaluationSchemeRead:
        self._require_permission(actor, Permission.EVALUATION_SCHEME_WRITE)
        if (payload.copy_from_scheme_id is None) == (payload.advisor_rubric is None):
            raise _validation(
                "body.copy_from_scheme_id",
                "Provide exactly one of advisor_rubric or copy_from_scheme_id.",
            )
        try:
            with self.database.write_session() as session:
                if payload.copy_from_scheme_id is not None:
                    source = session.get(EvaluationScheme, payload.copy_from_scheme_id)
                    if source is None:
                        raise _not_found("The source evaluation scheme does not exist.")
                    if source.level != payload.level.value:
                        raise _validation(
                            "body.copy_from_scheme_id",
                            "The source scheme must be for the same degree level.",
                        )
                    rubric_title, dimensions = self._rubric_data_from_scheme(session, source)
                else:
                    assert payload.advisor_rubric is not None
                    rubric_title, dimensions = self._validate_rubric_input(payload.advisor_rubric)
                current_max = int(
                    session.scalar(
                        select(func.max(EvaluationScheme.version_number)).where(
                            EvaluationScheme.level == payload.level.value
                        )
                    )
                    or 0
                )
                now = self._now()
                scheme = EvaluationScheme(
                    level=payload.level.value,
                    version_number=current_max + 1,
                    status=EvaluationSchemeStatus.DRAFT.value,
                    version=1,
                    created_by_user_id=actor.user_id,
                    created_at=now,
                    updated_at=now,
                )
                session.add(scheme)
                session.flush()
                rubric = Rubric(
                    evaluation_scheme_id=scheme.id,
                    kind=RubricKind.ADVISOR.value,
                    title=rubric_title,
                    version=1,
                    created_at=now,
                    updated_at=now,
                )
                session.add(rubric)
                session.flush()
                for position, item in enumerate(dimensions, start=1):
                    session.add(
                        RubricDimension(
                            rubric_id=rubric.id,
                            position=position,
                            title=item["title"],
                            description=item["description"],
                            weight_percent=item["weight_percent"],
                            created_at=now,
                            updated_at=now,
                        )
                    )
                session.flush()
                record_audit(
                    session,
                    action="evaluation_scheme.created",
                    entity_type="evaluation_scheme",
                    entity_id=scheme.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={
                        "id": scheme.id,
                        "level": scheme.level,
                        "version_number": scheme.version_number,
                        "status": scheme.status,
                        "advisor_rubric": self._rubric_json(rubric_title, dimensions),
                    },
                )
                return self._scheme_read(session, scheme)
        except ProblemException:
            raise
        except (IntegrityError, StaleDataError) as exc:
            raise _stale("The evaluation scheme changed; refresh and retry.") from exc

    def update_scheme(
        self,
        actor: Actor,
        scheme_id: str,
        payload: EvaluationSchemeUpdate,
        context: RequestContext,
    ) -> EvaluationSchemeRead:
        self._require_permission(actor, Permission.EVALUATION_SCHEME_WRITE)
        rubric_title, dimensions = self._validate_rubric_input(payload.advisor_rubric)
        try:
            with self.database.write_session() as session:
                scheme = session.get(EvaluationScheme, scheme_id)
                if scheme is None:
                    raise _not_found("The evaluation scheme does not exist.")
                if scheme.version != payload.version:
                    raise _stale()
                if scheme.status != EvaluationSchemeStatus.DRAFT.value:
                    raise _problem(
                        409,
                        ErrorCode.EVALUATION_SCHEME_NOT_EDITABLE,
                        "Only a draft evaluation scheme can be changed.",
                    )
                rubric = self._rubric_for_scheme(session, scheme.id)
                if rubric is None:
                    raise _problem(500, ErrorCode.INTERNAL_ERROR, "The advisor rubric is missing.")
                old_title, old_dimensions = self._rubric_data_from_scheme(session, scheme)
                before = {"advisor_rubric": self._rubric_json(old_title, old_dimensions)}
                now = self._now()
                rubric.title = rubric_title
                rubric.updated_at = now
                existing_dimensions = list(
                    session.scalars(
                        select(RubricDimension).where(RubricDimension.rubric_id == rubric.id)
                    ).all()
                )
                for dimension in existing_dimensions:
                    session.delete(dimension)
                session.flush()
                for position, item in enumerate(dimensions, start=1):
                    session.add(
                        RubricDimension(
                            rubric_id=rubric.id,
                            position=position,
                            title=item["title"],
                            description=item["description"],
                            weight_percent=item["weight_percent"],
                            created_at=now,
                            updated_at=now,
                        )
                    )
                scheme.updated_at = now
                session.flush()
                record_audit(
                    session,
                    action="evaluation_scheme.updated",
                    entity_type="evaluation_scheme",
                    entity_id=scheme.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after={
                        "advisor_rubric": self._rubric_json(rubric_title, dimensions),
                        "version": scheme.version,
                    },
                )
                return self._scheme_read(session, scheme)
        except ProblemException:
            raise
        except (IntegrityError, StaleDataError) as exc:
            raise _stale("The evaluation scheme changed; refresh and retry.") from exc

    def activate_scheme(
        self,
        actor: Actor,
        scheme_id: str,
        payload: EvaluationSchemeActivate,
        context: RequestContext,
    ) -> EvaluationSchemeRead:
        self._require_permission(actor, Permission.EVALUATION_SCHEME_WRITE)
        try:
            with self.database.write_session() as session:
                scheme = session.get(EvaluationScheme, scheme_id)
                if scheme is None:
                    raise _not_found("The evaluation scheme does not exist.")
                if scheme.version != payload.version:
                    raise _stale()
                if scheme.status != EvaluationSchemeStatus.DRAFT.value:
                    raise _problem(
                        409,
                        ErrorCode.EVALUATION_SCHEME_NOT_EDITABLE,
                        "Only a draft evaluation scheme can be activated.",
                    )
                rubric_title, dimensions = self._rubric_data_from_scheme(session, scheme)
                if not rubric_title or not dimensions:
                    raise _problem(
                        409,
                        ErrorCode.EVALUATION_SCHEME_INCOMPLETE,
                        "The evaluation scheme is incomplete.",
                    )
                if sum(item["weight_percent"] for item in dimensions) != 100:
                    raise _problem(
                        409,
                        ErrorCode.EVALUATION_SCHEME_INCOMPLETE,
                        "The dimension weights must sum to 100.",
                    )
                now = self._now()
                active = session.scalar(
                    select(EvaluationScheme).where(
                        EvaluationScheme.level == scheme.level,
                        EvaluationScheme.status == EvaluationSchemeStatus.ACTIVE.value,
                    )
                )
                if active is not None and active.id != scheme.id:
                    active.status = EvaluationSchemeStatus.RETIRED.value
                    active.retired_at = now
                    active.retired_by_user_id = actor.user_id
                    active.updated_at = now
                    session.flush()
                    record_audit(
                        session,
                        action="evaluation_scheme.retired",
                        entity_type="evaluation_scheme",
                        entity_id=active.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        before={"status": EvaluationSchemeStatus.ACTIVE.value},
                        after={
                            "status": active.status,
                            "retired_at": active.retired_at,
                            "replaced_by_scheme_id": scheme.id,
                        },
                    )
                scheme.status = EvaluationSchemeStatus.ACTIVE.value
                scheme.activated_at = now
                scheme.activated_by_user_id = actor.user_id
                scheme.updated_at = now
                session.flush()
                record_audit(
                    session,
                    action="evaluation_scheme.activated",
                    entity_type="evaluation_scheme",
                    entity_id=scheme.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before={"status": EvaluationSchemeStatus.DRAFT.value},
                    after={
                        "status": scheme.status,
                        "activated_at": scheme.activated_at,
                        "level": scheme.level,
                        "version_number": scheme.version_number,
                    },
                )
                return self._scheme_read(session, scheme)
        except ProblemException:
            raise
        except (IntegrityError, StaleDataError) as exc:
            raise _stale("The evaluation scheme changed; refresh and retry.") from exc

    def _normalize_submitted_scores(
        self,
        dimensions: list[RubricDimension],
        inputs: list[EvaluationScoreInput],
    ) -> dict[str, int]:
        by_id = {dimension.id: dimension for dimension in dimensions}
        result: dict[str, int] = {}
        errors: list[ProblemFieldError] = []
        for index, item in enumerate(inputs):
            base = f"body.scores[{index}]"
            if item.dimension_id in result:
                errors.append(
                    ProblemFieldError(
                        field=f"{base}.dimension_id",
                        message="A dimension can only be scored once.",
                    )
                )
                continue
            if item.dimension_id not in by_id:
                errors.append(
                    ProblemFieldError(
                        field=f"{base}.dimension_id",
                        message="The dimension does not belong to the bound rubric.",
                    )
                )
                continue
            try:
                result[item.dimension_id] = parse_score_hundredths(item.score)
            except ScoreValidationError as exc:
                errors.append(
                    ProblemFieldError(
                        field=f"{base}.score",
                        message=str(exc),
                    )
                )
        if errors:
            raise _problem(
                422,
                ErrorCode.VALIDATION_ERROR,
                "One or more scores are invalid.",
                errors=errors,
            )
        return result

    def _evaluation_read(
        self,
        session: Session,
        evaluation: Evaluation,
    ) -> AdvisorEvaluationRead:
        scheme = session.get(EvaluationScheme, evaluation.evaluation_scheme_id)
        _rubric, dimensions = self._load_rubric(session, evaluation.rubric_id)
        if scheme is None:
            raise _problem(500, ErrorCode.INTERNAL_ERROR, "The evaluation scheme is missing.")
        try:
            scores = parse_stored_scores(evaluation.scores_json)
        except ScoreValidationError:
            scores = {}
        return AdvisorEvaluationRead(
            id=evaluation.id,
            submission_version_id=evaluation.submission_version_id,
            evaluation_scheme_id=evaluation.evaluation_scheme_id,
            scheme_level=DegreeLevel(scheme.level),
            scheme_version_number=scheme.version_number,
            rubric_id=evaluation.rubric_id,
            status=EvaluationStatus(evaluation.status),
            dimensions=[
                EvaluationDimensionRead(
                    dimension_id=dimension.id,
                    position=dimension.position,
                    title=dimension.title,
                    description=dimension.description,
                    weight_percent=dimension.weight_percent,
                    score=(
                        score_to_string(scores[dimension.id]) if dimension.id in scores else None
                    ),
                )
                for dimension in dimensions
            ],
            score=(
                score_to_string(evaluation.computed_score_hundredths)
                if evaluation.computed_score_hundredths is not None
                else None
            ),
            created_by_user_id=evaluation.created_by_user_id,
            updated_by_user_id=evaluation.updated_by_user_id,
            completed_by_user_id=evaluation.completed_by_user_id,
            frozen_by_user_id=evaluation.frozen_by_user_id,
            exceptional_approval_id=evaluation.exceptional_approval_id,
            version=evaluation.version,
            completed_at=evaluation.completed_at,
            frozen_at=evaluation.frozen_at,
            created_at=evaluation.created_at,
            updated_at=evaluation.updated_at,
        )

    @staticmethod
    def _valid_check_row(
        row: CheckResult | None,
        check_type: SubmissionCheckType,
        outcome: CheckOutcome,
        user_id: str | None,
    ) -> bool:
        if row is None or user_id is None:
            return False
        return (
            row.check_type == check_type.value
            and row.outcome == outcome.value
            and row.recording_mode == ReviewRecordingMode.NORMAL.value
            and row.recorded_by_user_id == user_id
        )

    def _check_rows_by_type(
        self,
        session: Session,
        version_id: str,
    ) -> dict[SubmissionCheckType, CheckResult]:
        rows = review_lifecycle.get_check_results(session, version_id)
        result: dict[SubmissionCheckType, CheckResult] = {}
        for row in rows:
            try:
                result[SubmissionCheckType(row.check_type)] = row
            except ValueError:
                continue
        return result

    def _evaluation_usable(
        self,
        session: Session,
        evaluation: Evaluation,
        level: DegreeLevel,
        *,
        expected_user_id: str | None = None,
    ) -> tuple[EvaluationScheme, Rubric, list[RubricDimension], dict[str, int]] | None:
        if evaluation.status != EvaluationStatus.COMPLETED.value:
            return None
        if expected_user_id is not None and evaluation.completed_by_user_id != expected_user_id:
            return None
        scheme = session.get(EvaluationScheme, evaluation.evaluation_scheme_id)
        if scheme is None or scheme.level != level.value:
            return None
        rubric, dimensions = self._load_rubric(session, evaluation.rubric_id)
        if (
            rubric.kind != RubricKind.ADVISOR.value
            or rubric.evaluation_scheme_id != scheme.id
            or not dimensions
        ):
            return None
        try:
            scores = parse_stored_scores(evaluation.scores_json)
            computed = calculate_score_hundredths(scores, dimensions)
        except ScoreValidationError:
            return None
        if evaluation.computed_score_hundredths != computed:
            return None
        return scheme, rubric, dimensions, scores

    def _freeze_evaluation(
        self,
        session: Session,
        evaluation: Evaluation,
        scheme: EvaluationScheme,
        rubric: Rubric,
        dimensions: list[RubricDimension],
        scores: dict[str, int],
        *,
        actor_user_id: str,
        now: datetime,
        exceptional_approval_id: str | None,
        context: RequestContext,
    ) -> None:
        computed = calculate_score_hundredths(scores, dimensions)
        snapshot = build_snapshot(
            scheme=scheme,
            rubric=rubric,
            dimensions=dimensions,
            scores=scores,
        )
        before = {
            "status": evaluation.status,
            "version": evaluation.version,
        }
        evaluation.status = EvaluationStatus.FROZEN.value
        evaluation.scores_json = dump_scores(scores)
        evaluation.computed_score_hundredths = computed
        evaluation.snapshot_json = dump_snapshot(snapshot)
        evaluation.frozen_at = now
        evaluation.frozen_by_user_id = actor_user_id
        evaluation.exceptional_approval_id = exceptional_approval_id
        evaluation.updated_at = now
        session.flush()
        record_audit(
            session,
            action="submission.evaluation.frozen",
            entity_type="evaluation",
            entity_id=evaluation.id,
            actor_user_id=actor_user_id,
            request_id=context.request_id,
            ip_address=context.ip_address,
            before=before,
            after={
                "evaluation_id": evaluation.id,
                "version": evaluation.version,
                "score": score_to_string(computed),
                "exceptional_approval_id": exceptional_approval_id,
            },
        )

    def _freeze_notice(
        self,
        session: Session,
        notice: PrivateApproverNotice,
        *,
        actor_user_id: str,
        now: datetime,
        exceptional_approval_id: str | None,
        context: RequestContext,
    ) -> None:
        before = {
            "frozen_at": notice.frozen_at,
            "version": notice.version,
        }
        notice.frozen_at = now
        notice.frozen_by_user_id = actor_user_id
        notice.exceptional_approval_id = exceptional_approval_id
        notice.updated_at = now
        session.flush()
        record_audit(
            session,
            action="submission.private_notice.frozen",
            entity_type="private_approver_notice",
            entity_id=notice.id,
            actor_user_id=actor_user_id,
            request_id=context.request_id,
            ip_address=context.ip_address,
            before=before,
            after={
                "notice_id": notice.id,
                "version": notice.version,
                "exceptional_approval_id": exceptional_approval_id,
            },
        )

    def upsert_check(
        self,
        actor: Actor,
        version_id: str,
        payload: CheckDeclarationUpsert,
        context: RequestContext,
    ) -> CheckResultRead:
        try:
            with self.database.write_session() as session:
                ctx = self._lock_review_write(
                    session,
                    actor,
                    version_id,
                    Permission.CHECK_RECORD,
                )
                expected_outcome = _EXPECTED_CHECK_OUTCOME[payload.check_type]
                if payload.outcome is not expected_outcome:
                    raise _validation(
                        "body.outcome",
                        "The check outcome is not valid for this check type.",
                    )
                notes = _normalize_notes(payload.notes)
                existing = session.scalar(
                    select(CheckResult).where(
                        CheckResult.submission_version_id == ctx.version.id,
                        CheckResult.check_type == payload.check_type.value,
                    )
                )
                if existing is None:
                    if payload.expected_version is not None:
                        raise _stale()
                    row = CheckResult(
                        submission_version_id=ctx.version.id,
                        check_type=payload.check_type.value,
                        outcome=payload.outcome.value,
                        notes=notes,
                        recorded_by_user_id=actor.user_id,
                        recorded_at=ctx.now,
                        recording_mode=ReviewRecordingMode.NORMAL.value,
                        exceptional_approval_id=None,
                        version=1,
                        created_at=ctx.now,
                        updated_at=ctx.now,
                    )
                    session.add(row)
                    session.flush()
                    action = "submission.check.recorded"
                    before = None
                else:
                    if (
                        payload.expected_version is None
                        or existing.version != payload.expected_version
                    ):
                        raise _stale()
                    before = {
                        "outcome": existing.outcome,
                        "notes": existing.notes,
                        "recorded_by_user_id": existing.recorded_by_user_id,
                    }
                    row = existing
                    row.outcome = payload.outcome.value
                    row.notes = notes
                    row.recorded_by_user_id = actor.user_id
                    row.recorded_at = ctx.now
                    row.recording_mode = ReviewRecordingMode.NORMAL.value
                    row.exceptional_approval_id = None
                    row.updated_at = ctx.now
                    session.flush()
                    action = "submission.check.updated"
                record_audit(
                    session,
                    action=action,
                    entity_type="check_result",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after={
                        "submission_version_id": row.submission_version_id,
                        "check_type": row.check_type,
                        "outcome": row.outcome,
                        "notes": row.notes,
                        "recording_mode": row.recording_mode,
                        "version": row.version,
                    },
                )
                return _check_read(row)
        except ProblemException:
            raise
        except (IntegrityError, StaleDataError) as exc:
            raise _stale("The check declaration changed; refresh and retry.") from exc

    def save_evaluation(
        self,
        actor: Actor,
        version_id: str,
        payload: AdvisorEvaluationSave,
        context: RequestContext,
    ) -> AdvisorEvaluationRead:
        try:
            with self.database.write_session() as session:
                ctx = self._lock_review_write(
                    session,
                    actor,
                    version_id,
                    Permission.SUBMISSION_REVIEW,
                )
                existing = review_lifecycle.get_advisor_evaluation(session, ctx.version.id)
                audit_before: dict[str, Any] | None = None
                audit_after: dict[str, Any]
                if existing is None:
                    if payload.expected_version is not None:
                        raise _stale()
                    scheme = self._active_scheme_for_level(session, ctx.level)
                    if scheme is None:
                        raise _problem(
                            409,
                            ErrorCode.NO_ACTIVE_EVALUATION_SCHEME,
                            "No active evaluation scheme exists for this degree level.",
                        )
                    rubric = self._rubric_for_scheme(session, scheme.id)
                    if rubric is None:
                        raise _problem(
                            500, ErrorCode.INTERNAL_ERROR, "The advisor rubric is missing."
                        )
                    _rubric, dimensions = self._load_rubric(session, rubric.id)
                    scores = self._normalize_submitted_scores(dimensions, payload.scores)
                    evaluation = Evaluation(
                        submission_version_id=ctx.version.id,
                        evaluation_scheme_id=scheme.id,
                        rubric_id=rubric.id,
                        status=EvaluationStatus.DRAFT.value,
                        scores_json=dump_scores(scores),
                        created_by_user_id=actor.user_id,
                        updated_by_user_id=actor.user_id,
                        version=1,
                        created_at=ctx.now,
                        updated_at=ctx.now,
                    )
                    session.add(evaluation)
                    session.flush()
                    audit_after = {
                        "submission_version_id": ctx.version.id,
                        "evaluation_id": evaluation.id,
                        "evaluation_scheme_id": scheme.id,
                        "scores": scores,
                    }
                else:
                    if (
                        payload.expected_version is None
                        or existing.version != payload.expected_version
                    ):
                        raise _stale()
                    if existing.status == EvaluationStatus.FROZEN.value:
                        raise _problem(
                            409, ErrorCode.SUBMISSION_LOCKED, "The submission is locked."
                        )
                    scheme = session.get(EvaluationScheme, existing.evaluation_scheme_id)
                    rubric, dimensions = self._load_rubric(session, existing.rubric_id)
                    if scheme is None:
                        raise _problem(
                            500, ErrorCode.INTERNAL_ERROR, "The evaluation scheme is missing."
                        )
                    scores = self._normalize_submitted_scores(dimensions, payload.scores)
                    try:
                        old_scores = parse_stored_scores(existing.scores_json)
                    except ScoreValidationError:
                        old_scores = {}
                    audit_before = {
                        "status": existing.status,
                        "scores": old_scores,
                        "version": existing.version,
                    }
                    evaluation = existing
                    evaluation.scores_json = dump_scores(scores)
                    evaluation.status = EvaluationStatus.DRAFT.value
                    evaluation.computed_score_hundredths = None
                    evaluation.snapshot_json = None
                    evaluation.completed_at = None
                    evaluation.completed_by_user_id = None
                    evaluation.frozen_at = None
                    evaluation.frozen_by_user_id = None
                    evaluation.exceptional_approval_id = None
                    evaluation.updated_by_user_id = actor.user_id
                    evaluation.updated_at = ctx.now
                    session.flush()
                    audit_after = {
                        "submission_version_id": ctx.version.id,
                        "evaluation_id": evaluation.id,
                        "evaluation_scheme_id": evaluation.evaluation_scheme_id,
                        "scores": scores,
                        "version": evaluation.version,
                    }
                record_audit(
                    session,
                    action="submission.evaluation.saved",
                    entity_type="evaluation",
                    entity_id=evaluation.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=audit_before,
                    after=audit_after,
                )
                return self._evaluation_read(session, evaluation)
        except ProblemException:
            raise
        except (IntegrityError, StaleDataError) as exc:
            raise _stale("The evaluation changed; refresh and retry.") from exc

    def submit_evaluation(
        self,
        actor: Actor,
        version_id: str,
        payload: AdvisorEvaluationSubmit,
        context: RequestContext,
    ) -> AdvisorEvaluationRead:
        try:
            with self.database.write_session() as session:
                ctx = self._lock_review_write(
                    session,
                    actor,
                    version_id,
                    Permission.SUBMISSION_REVIEW,
                )
                evaluation = review_lifecycle.get_advisor_evaluation(session, ctx.version.id)
                if evaluation is None:
                    raise _problem(
                        409,
                        ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                        "An advisor evaluation is required.",
                        field="body.evaluation",
                        message="An advisor evaluation is required.",
                    )
                if evaluation.version != payload.expected_version:
                    raise _stale()
                if evaluation.status == EvaluationStatus.FROZEN.value:
                    raise _problem(409, ErrorCode.SUBMISSION_LOCKED, "The submission is locked.")
                if evaluation.status == EvaluationStatus.COMPLETED.value:
                    return self._evaluation_read(session, evaluation)
                scheme = session.get(EvaluationScheme, evaluation.evaluation_scheme_id)
                _rubric, dimensions = self._load_rubric(session, evaluation.rubric_id)
                if scheme is None:
                    raise _problem(
                        500, ErrorCode.INTERNAL_ERROR, "The evaluation scheme is missing."
                    )
                try:
                    scores = parse_stored_scores(evaluation.scores_json)
                except ScoreValidationError as exc:
                    raise _problem(
                        409,
                        ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                        "The evaluation scores are invalid.",
                        field="body.scores",
                        message="The evaluation scores are invalid.",
                    ) from exc
                if set(scores.keys()) != {dimension.id for dimension in dimensions}:
                    raise _problem(
                        409,
                        ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                        "Every rubric dimension must be scored.",
                        field="body.scores",
                        message="Every rubric dimension must be scored.",
                    )
                try:
                    computed = calculate_score_hundredths(scores, dimensions)
                except ScoreValidationError as exc:
                    raise _problem(
                        409,
                        ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                        str(exc),
                        field="body.scores",
                        message=str(exc),
                    ) from exc
                before = {
                    "status": evaluation.status,
                    "version": evaluation.version,
                }
                evaluation.status = EvaluationStatus.COMPLETED.value
                evaluation.computed_score_hundredths = computed
                evaluation.completed_at = ctx.now
                evaluation.completed_by_user_id = actor.user_id
                evaluation.updated_by_user_id = actor.user_id
                evaluation.updated_at = ctx.now
                session.flush()
                record_audit(
                    session,
                    action="submission.evaluation.submitted",
                    entity_type="evaluation",
                    entity_id=evaluation.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after={
                        "evaluation_id": evaluation.id,
                        "version": evaluation.version,
                        "score": score_to_string(computed),
                        "scores": scores,
                    },
                )
                return self._evaluation_read(session, evaluation)
        except ProblemException:
            raise
        except (IntegrityError, StaleDataError) as exc:
            raise _stale("The evaluation changed; refresh and retry.") from exc

    def update_private_notice(
        self,
        actor: Actor,
        version_id: str,
        payload: PrivateNoticeUpdate,
        context: RequestContext,
    ) -> PrivateNoticeUpdateRead:
        try:
            with self.database.write_session() as session:
                ctx = self._lock_review_write(
                    session,
                    actor,
                    version_id,
                    Permission.SUBMISSION_REVIEW,
                )
                notice = review_lifecycle.get_private_notice(session, ctx.version.id)
                if notice is not None and notice.frozen_at is not None:
                    raise _problem(409, ErrorCode.SUBMISSION_LOCKED, "The submission is locked.")
                if notice is None:
                    if payload.expected_version is not None:
                        raise _stale()
                elif payload.expected_version is None or notice.version != payload.expected_version:
                    raise _stale()
                content: str | None = None
                if payload.content is not None:
                    normalized = _normalize_notice_content(payload.content)
                    content = normalized or None
                if content is None:
                    if notice is None:
                        return PrivateNoticeUpdateRead(notice=None)
                    old_content = notice.content
                    old_id = notice.id
                    session.delete(notice)
                    session.flush()
                    record_audit(
                        session,
                        action="submission.private_notice.cleared",
                        entity_type="private_approver_notice",
                        entity_id=old_id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        before={"content": old_content},
                        after={"submission_version_id": ctx.version.id},
                    )
                    return PrivateNoticeUpdateRead(notice=None)
                if notice is None:
                    notice = PrivateApproverNotice(
                        submission_version_id=ctx.version.id,
                        content=content,
                        created_by_user_id=actor.user_id,
                        updated_by_user_id=actor.user_id,
                        recording_mode=ReviewRecordingMode.NORMAL.value,
                        exceptional_approval_id=None,
                        version=1,
                        created_at=ctx.now,
                        updated_at=ctx.now,
                    )
                    session.add(notice)
                    session.flush()
                    before = None
                else:
                    before = {"content": notice.content, "version": notice.version}
                    notice.content = content
                    notice.updated_by_user_id = actor.user_id
                    notice.recording_mode = ReviewRecordingMode.NORMAL.value
                    notice.exceptional_approval_id = None
                    notice.updated_at = ctx.now
                    session.flush()
                record_audit(
                    session,
                    action="submission.private_notice.saved",
                    entity_type="private_approver_notice",
                    entity_id=notice.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after={
                        "submission_version_id": notice.submission_version_id,
                        "content": notice.content,
                        "version": notice.version,
                    },
                )
                return PrivateNoticeUpdateRead(notice=_notice_read(notice))
        except ProblemException:
            raise
        except (IntegrityError, StaleDataError) as exc:
            raise _stale("The private notice changed; refresh and retry.") from exc

    def list_approver_submissions(
        self,
        actor: Actor,
        *,
        call_id: str | None,
        limit: int,
        offset: int,
    ) -> ApproverSubmissionList:
        self._require_permission(actor, Permission.SUBMISSION_APPROVER_READ)
        now = self._now()
        with self.database.read_session() as session:
            teacher = session.scalar(
                select(Teacher).where(Teacher.person_id == actor.user.person_id)
            )
            if teacher is None:
                return ApproverSubmissionList(items=[], total=0, limit=limit, offset=offset)
            conditions = [
                ThesisSupervisor.teacher_id == teacher.id,
                ThesisSupervisor.role.in_(_APPROVER_SUPERVISOR_ROLES),
                ThesisAttempt.status == ThesisAttemptStatus.UNDER_REVIEW.value,
                Submission.status == SubmissionStatus.OPEN.value,
                SubmissionVersion.status == SubmissionVersionStatus.ACTIVE.value,
                DefenceCall.submission_deadline > now,
            ]
            if call_id is not None:
                conditions.append(ThesisAttempt.call_id == call_id)
            base = (
                select(ThesisAttempt.id, DefenceCall.submission_deadline)
                .join(ThesisSupervisor, ThesisSupervisor.thesis_id == ThesisAttempt.thesis_id)
                .join(Submission, Submission.attempt_id == ThesisAttempt.id)
                .join(SubmissionVersion, SubmissionVersion.submission_id == Submission.id)
                .join(DefenceCall, DefenceCall.id == ThesisAttempt.call_id)
                .where(*conditions)
                .distinct()
            )
            total = int(session.scalar(select(func.count()).select_from(base.subquery())) or 0)
            id_rows = session.execute(
                base.order_by(DefenceCall.submission_deadline.asc(), ThesisAttempt.id.asc())
                .limit(limit)
                .offset(offset)
            ).all()
            page_ids = [str(row[0]) for row in id_rows]
            if not page_ids:
                return ApproverSubmissionList(
                    items=[],
                    total=total,
                    limit=limit,
                    offset=offset,
                )
            rows = session.execute(
                select(
                    ThesisAttempt,
                    Thesis,
                    Degree,
                    DefenceCall,
                    Submission,
                    SubmissionVersion,
                    Person,
                )
                .join(Thesis, Thesis.id == ThesisAttempt.thesis_id)
                .join(Degree, Degree.id == Thesis.degree_id)
                .join(DefenceCall, DefenceCall.id == ThesisAttempt.call_id)
                .join(Submission, Submission.attempt_id == ThesisAttempt.id)
                .join(
                    SubmissionVersion,
                    SubmissionVersion.submission_id == Submission.id,
                )
                .join(Student, Student.id == ThesisAttempt.student_id)
                .join(Person, Person.id == Student.person_id)
                .where(
                    ThesisAttempt.id.in_(page_ids),
                    SubmissionVersion.status == SubmissionVersionStatus.ACTIVE.value,
                )
                .order_by(DefenceCall.submission_deadline.asc(), ThesisAttempt.id.asc())
            ).all()
            version_ids = [str(row[5].id) for row in rows]
            checks_by_version: dict[str, dict[SubmissionCheckType, CheckResult]] = {}
            if version_ids:
                for check in session.scalars(
                    select(CheckResult).where(CheckResult.submission_version_id.in_(version_ids))
                ).all():
                    try:
                        checks_by_version.setdefault(check.submission_version_id, {})[
                            SubmissionCheckType(check.check_type)
                        ] = check
                    except ValueError:
                        continue
                evaluations = {
                    evaluation.submission_version_id: evaluation
                    for evaluation in session.scalars(
                        select(Evaluation).where(Evaluation.submission_version_id.in_(version_ids))
                    ).all()
                }
                notice_versions = set(
                    session.scalars(
                        select(PrivateApproverNotice.submission_version_id).where(
                            PrivateApproverNotice.submission_version_id.in_(version_ids)
                        )
                    ).all()
                )
            else:
                evaluations = {}
                notice_versions = set()
            items: list[ApproverSubmissionRead] = []
            for row in rows:
                attempt, thesis, degree, call, submission, version, person = row
                version_checks = checks_by_version.get(version.id, {})
                checks_complete = all(
                    self._valid_check_row(
                        version_checks.get(check_type),
                        check_type,
                        outcome,
                        actor.user_id,
                    )
                    for check_type, outcome in _REQUIRED_CHECKS
                )
                evaluation = evaluations.get(version.id)
                items.append(
                    ApproverSubmissionRead(
                        attempt_id=attempt.id,
                        submission_id=submission.id,
                        submission_version_id=version.id,
                        version_number=version.version_number,
                        thesis_id=thesis.id,
                        thesis_title=thesis.title,
                        student_id=attempt.student_id,
                        student_display_name=person.display_name,
                        degree_code=degree.code,
                        degree_level=DegreeLevel(degree.level),
                        call_id=call.id,
                        call_code=call.code,
                        call_kind=call.kind,
                        submission_deadline=call.submission_deadline,
                        checks_complete=checks_complete,
                        evaluation_status=(
                            EvaluationStatus(evaluation.status) if evaluation is not None else None
                        ),
                        private_notice_present=version.id in notice_versions,
                    )
                )
            return ApproverSubmissionList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_review_context(
        self,
        actor: Actor,
        version_id: str,
        context: RequestContext,
    ) -> ApproverReviewRead:
        self._require_permission(actor, Permission.SUBMISSION_REVIEW)
        with self.database.read_session() as session:
            raw = self._load_raw_version_context(session, version_id)
            teacher = self._current_approver_teacher(session, actor, raw.attempt)
            if teacher is None:
                raise _forbidden("You cannot review this submission.")
            level = self._thesis_level(session, raw.thesis)
            checks_rows = review_lifecycle.get_check_results(session, raw.version.id)
            checks_by_type = self._check_rows_by_type(session, raw.version.id)
            evaluation = review_lifecycle.get_advisor_evaluation(session, raw.version.id)
            notice = review_lifecycle.get_private_notice(session, raw.version.id)
            now = self._now()
            can_edit = (
                raw.submission.status == SubmissionStatus.OPEN.value
                and raw.version.status == SubmissionVersionStatus.ACTIVE.value
                and raw.attempt.status == ThesisAttemptStatus.UNDER_REVIEW.value
                and now < as_utc(raw.call.submission_deadline)
            )
            checks_ok = all(
                self._valid_check_row(
                    checks_by_type.get(check_type),
                    check_type,
                    outcome,
                    actor.user_id,
                )
                for check_type, outcome in _REQUIRED_CHECKS
            )
            evaluation_ok = (
                evaluation is not None
                and self._evaluation_usable(
                    session,
                    evaluation,
                    level,
                    expected_user_id=actor.user_id,
                )
                is not None
            )
            read = ApproverReviewRead(
                attempt_id=raw.attempt.id,
                submission_id=raw.submission.id,
                attempt_status=ThesisAttemptStatus(raw.attempt.status),
                submission_status=SubmissionStatus(raw.submission.status),
                submission_deadline=raw.call.submission_deadline,
                version=_version_read(session, raw.version),
                checks=[_check_read(row) for row in checks_rows],
                evaluation=(
                    self._evaluation_read(session, evaluation) if evaluation is not None else None
                ),
                private_notice=_notice_read(notice) if notice is not None else None,
                can_edit=can_edit,
                can_approve=can_edit and checks_ok and evaluation_ok,
            )
            version_status = raw.version.status
            audit_payload = {
                "attempt_id": raw.attempt.id,
                "submission_id": raw.submission.id,
                "version_id": raw.version.id,
                "role_scope": "current_approver",
            }
        with self.database.write_session() as session:
            record_submission_access(
                session,
                actor_user_id=actor.user_id,
                attempt_id=audit_payload["attempt_id"],
                submission_id=audit_payload["submission_id"],
                submission_version_id=audit_payload["version_id"],
                access_kind=SubmissionAccessKind.REVIEW_VIEW,
                role_scope=SubmissionAccessRoleScope.CURRENT_APPROVER,
                version_status=version_status,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
            record_audit(
                session,
                action="submission.review.viewed",
                entity_type="submission_version",
                entity_id=version_id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after=audit_payload,
            )
        return read

    def _has_later_attempt(self, session: Session, attempt: ThesisAttempt) -> bool:
        rows = list(
            session.scalars(
                select(ThesisAttempt).where(
                    ThesisAttempt.thesis_id == attempt.thesis_id,
                    ThesisAttempt.term_id == attempt.term_id,
                )
            ).all()
        )
        return later_attempt_exists(attempt, rows)

    def _exceptional_context(
        self,
        session: Session,
        version_id: str,
        *,
        now: datetime,
    ) -> tuple[
        _RawVersionContext,
        DegreeLevel,
        Teacher | None,
        str | None,
        dict[SubmissionCheckType, CheckResult],
        list[SubmissionCheckType],
        Evaluation | None,
        PrivateApproverNotice | None,
    ]:
        raw = self._load_raw_version_context(session, version_id)
        if (
            not exceptional_attempt_status_allowed(raw.attempt.status)
            or raw.version.status != SubmissionVersionStatus.ACTIVE.value
            or raw.submission.status != SubmissionStatus.OPEN.value
        ):
            raise _problem(
                409,
                ErrorCode.EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE,
                "The attempt is not eligible for exceptional approval.",
            )
        if self._has_later_attempt(session, raw.attempt):
            raise _problem(
                409,
                ErrorCode.EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS,
                "A later attempt exists for this thesis and term; target that attempt instead.",
            )
        level = self._thesis_level(session, raw.thesis)
        teacher, current_user_id = self._approver_for_attempt(session, raw.attempt)
        checks_by_type = self._check_rows_by_type(session, raw.version.id)
        missing = [
            check_type
            for check_type, outcome in _REQUIRED_CHECKS
            if not self._valid_check_row(
                checks_by_type.get(check_type),
                check_type,
                outcome,
                current_user_id,
            )
        ]
        evaluation = review_lifecycle.get_advisor_evaluation(session, raw.version.id)
        notice = review_lifecycle.get_private_notice(session, raw.version.id)
        return (
            raw,
            level,
            teacher,
            current_user_id,
            checks_by_type,
            missing,
            evaluation,
            notice,
        )

    def get_exceptional_review_context(
        self,
        actor: Actor,
        version_id: str,
        context: RequestContext,
    ) -> ExceptionalReviewRead:
        self._require_vice(actor)
        now = self._now()
        with self.database.read_session() as session:
            (
                raw,
                level,
                teacher,
                current_user_id,
                _checks_by_type,
                missing,
                evaluation,
                notice,
            ) = self._exceptional_context(session, version_id, now=now)
            checks_rows = review_lifecycle.get_check_results(session, raw.version.id)
            evaluation_read = (
                self._evaluation_read(session, evaluation) if evaluation is not None else None
            )
            evaluation_reusable = (
                evaluation is not None
                and current_user_id is not None
                and self._evaluation_usable(
                    session,
                    evaluation,
                    level,
                    expected_user_id=current_user_id,
                )
                is not None
            )
            notice_read = _notice_read(notice) if notice is not None else None
            read = ExceptionalReviewRead(
                attempt_id=raw.attempt.id,
                attempt_status=ThesisAttemptStatus(raw.attempt.status),
                attempt_version=raw.attempt.version,
                submission_id=raw.submission.id,
                version=_version_read(session, raw.version),
                submission_deadline=raw.call.submission_deadline,
                deadline_override=now >= as_utc(raw.call.submission_deadline),
                checks=[_check_read(row) for row in checks_rows],
                missing_check_types=missing,
                evaluation=evaluation_read,
                evaluation_reusable=evaluation_reusable,
                private_notice=notice_read,
                private_notice_reusable=notice is not None and notice.frozen_at is None,
                original_approver_teacher_id=teacher.id if teacher is not None else None,
                original_approver_display_name=(
                    teacher.person.display_name if teacher is not None else None
                ),
                can_approve=True,
            )
            version_status = raw.version.status
            audit_payload = {
                "attempt_id": raw.attempt.id,
                "submission_id": raw.submission.id,
                "version_id": raw.version.id,
                "role_scope": "vicdean_exceptional",
            }
        with self.database.write_session() as session:
            record_submission_access(
                session,
                actor_user_id=actor.user_id,
                attempt_id=audit_payload["attempt_id"],
                submission_id=audit_payload["submission_id"],
                submission_version_id=audit_payload["version_id"],
                access_kind=SubmissionAccessKind.EXCEPTIONAL_REVIEW_VIEW,
                role_scope=SubmissionAccessRoleScope.VICEDEAN_EXCEPTIONAL,
                version_status=version_status,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
            record_audit(
                session,
                action="submission.exceptional_review.viewed",
                entity_type="submission_version",
                entity_id=version_id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after=audit_payload,
            )
        return read

    def _approval_result(
        self,
        session: Session,
        *,
        attempt: ThesisAttempt,
        version: SubmissionVersion,
        approval_kind: ApprovalKind,
        previous_status: str,
        exceptional: ExceptionalApproval | None,
    ) -> ApprovalResultRead:
        checks = review_lifecycle.get_check_results(session, version.id)
        evaluation = review_lifecycle.get_advisor_evaluation(session, version.id)
        notice = review_lifecycle.get_private_notice(session, version.id)
        if evaluation is None:
            raise _problem(500, ErrorCode.INTERNAL_ERROR, "The evaluation is missing.")
        submission = session.get(Submission, version.submission_id)
        if submission is None:
            raise _problem(500, ErrorCode.INTERNAL_ERROR, "The submission is missing.")
        return ApprovalResultRead(
            submission_id=submission.id,
            attempt_id=attempt.id,
            version_id=version.id,
            approval_kind=approval_kind,
            approved_at=attempt.approved_at or version.approved_at or as_utc(utc_now()),
            previous_attempt_status=previous_status,
            attempt_status=ThesisAttemptStatus(attempt.status),
            submission_status=SubmissionStatus(submission.status),
            version=_version_read(session, version),
            checks=[_check_read(row) for row in checks],
            evaluation=self._evaluation_read(session, evaluation),
            private_notice=_notice_read(notice) if notice is not None else None,
            exceptional_approval=_exception_read(exceptional) if exceptional is not None else None,
        )

    def approve_normal(
        self,
        actor: Actor,
        version_id: str,
        payload: NormalApprovalRequest,
        context: RequestContext,
    ) -> ApprovalResultRead:
        self._require_permission(actor, Permission.SUBMISSION_APPROVE)
        try:
            with self.database.write_session() as session:
                ctx = self._lock_review_write(
                    session,
                    actor,
                    version_id,
                    Permission.SUBMISSION_APPROVE,
                    deadline_code=ErrorCode.APPROVAL_DEADLINE_PASSED,
                )
                if ctx.attempt.version != payload.expected_attempt_version:
                    raise _stale()
                checks_by_type = self._check_rows_by_type(session, ctx.version.id)
                errors: list[ProblemFieldError] = []
                for check_type, outcome in _REQUIRED_CHECKS:
                    row = checks_by_type.get(check_type)
                    if row is None:
                        label = (
                            "plagiarism"
                            if check_type is SubmissionCheckType.PLAGIARISM
                            else "format"
                        )
                        errors.append(
                            ProblemFieldError(
                                field=f"checks.{check_type.value}",
                                message=f"The {label} declaration is required.",
                            )
                        )
                    elif not self._valid_check_row(row, check_type, outcome, actor.user_id):
                        errors.append(
                            ProblemFieldError(
                                field=f"checks.{check_type.value}",
                                message="The check declaration is not valid.",
                            )
                        )
                evaluation = review_lifecycle.get_advisor_evaluation(session, ctx.version.id)
                evaluation_data = (
                    self._evaluation_usable(
                        session,
                        evaluation,
                        ctx.level,
                        expected_user_id=actor.user_id,
                    )
                    if evaluation is not None
                    and evaluation.status == EvaluationStatus.COMPLETED.value
                    else None
                )
                if evaluation is None or evaluation_data is None:
                    errors.append(
                        ProblemFieldError(
                            field="body.evaluation",
                            message="A completed advisor evaluation is required.",
                        )
                    )
                if errors or evaluation is None or evaluation_data is None:
                    raise _problem(
                        409,
                        ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                        "The submission review is not complete.",
                        errors=errors,
                    )
                scheme, rubric, dimensions, scores = evaluation_data
                previous_status = ctx.attempt.status
                self._freeze_evaluation(
                    session,
                    evaluation,
                    scheme,
                    rubric,
                    dimensions,
                    scores,
                    actor_user_id=actor.user_id,
                    now=ctx.now,
                    exceptional_approval_id=None,
                    context=context,
                )
                notice = review_lifecycle.get_private_notice(session, ctx.version.id)
                if notice is not None:
                    self._freeze_notice(
                        session,
                        notice,
                        actor_user_id=actor.user_id,
                        now=ctx.now,
                        exceptional_approval_id=None,
                        context=context,
                    )
                try:
                    submission_lifecycle.lock_submission_for_approval(
                        session,
                        attempt_id=ctx.attempt.id,
                        version_id=ctx.version.id,
                        at=ctx.now,
                        actor_user_id=actor.user_id,
                    )
                except SubmissionLifecycleError as exc:
                    code = (
                        ErrorCode.SUBMISSION_LOCKED
                        if exc.code == "SUBMISSION_LOCKED"
                        else ErrorCode.SUBMISSION_VALIDATION_FAILED
                    )
                    raise _problem(409, code, exc.message) from exc
                try:
                    enrolment_approve_normal(
                        session,
                        ctx.attempt.id,
                        at=ctx.now,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                    )
                except LifecycleError as exc:
                    if exc.code == "APPROVAL_DEADLINE_PASSED":
                        raise _problem(
                            409, ErrorCode.APPROVAL_DEADLINE_PASSED, exc.message
                        ) from exc
                    if exc.code == "STALE_ATTEMPT":
                        raise _stale() from exc
                    raise _problem(409, ErrorCode.ATTEMPT_TRANSITION_INVALID, exc.message) from exc
                record_audit(
                    session,
                    action="submission.version.approved",
                    entity_type="submission_version",
                    entity_id=ctx.version.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={
                        "attempt_id": ctx.attempt.id,
                        "submission_id": ctx.submission.id,
                        "version_id": ctx.version.id,
                        "approval_kind": ApprovalKind.NORMAL.value,
                        "previous_attempt_status": previous_status,
                        "approved_at": ctx.now,
                        "check_result_ids": [row.id for row in checks_by_type.values()],
                        "evaluation_id": evaluation.id,
                        "evaluation_score": score_to_string(
                            int(evaluation.computed_score_hundredths or 0)
                        ),
                        "private_notice_id": notice.id if notice is not None else None,
                    },
                )
                self.approval_hook.on_approved(
                    session,
                    attempt=ctx.attempt,
                    version=ctx.version,
                    approval_kind=ApprovalKind.NORMAL,
                    exceptional_approval=None,
                    actor_user_id=actor.user_id,
                    at=ctx.now,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
                return self._approval_result(
                    session,
                    attempt=ctx.attempt,
                    version=ctx.version,
                    approval_kind=ApprovalKind.NORMAL,
                    previous_status=previous_status,
                    exceptional=None,
                )
        except ProblemException:
            raise
        except (IntegrityError, StaleDataError) as exc:
            raise _stale("The submission review changed; refresh and retry.") from exc

    def approve_exceptional(
        self,
        actor: Actor,
        version_id: str,
        payload: ExceptionalApprovalRequest,
        context: RequestContext,
    ) -> ApprovalResultRead:
        self._require_vice(actor)
        try:
            with self.database.write_session() as session:
                raw = self._lock_version_context(session, version_id)
                if raw.attempt.version != payload.expected_attempt_version:
                    raise _stale()
                if (
                    raw.attempt.status
                    not in {
                        ThesisAttemptStatus.UNDER_REVIEW.value,
                        ThesisAttemptStatus.EXPIRED.value,
                    }
                    or raw.version.status != SubmissionVersionStatus.ACTIVE.value
                    or raw.submission.status != SubmissionStatus.OPEN.value
                ):
                    raise _problem(
                        409,
                        ErrorCode.EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE,
                        "The attempt is not eligible for exceptional approval.",
                    )
                if self._has_later_attempt(session, raw.attempt):
                    raise _problem(
                        409,
                        ErrorCode.EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS,
                        (
                            "A later attempt exists for this thesis and term; "
                            "target that attempt instead."
                        ),
                    )
                reason = payload.reason.strip()
                if not reason:
                    raise _validation(
                        "body.reason", "A reason is required for exceptional approval."
                    )
                if len(reason) > EXCEPTIONAL_REASON_MAX_CHARS:
                    raise _validation(
                        "body.reason",
                        f"The reason must be at most {EXCEPTIONAL_REASON_MAX_CHARS} characters.",
                    )
                now = self._now()
                level = self._thesis_level(session, raw.thesis)
                teacher, current_user_id = self._approver_for_attempt(session, raw.attempt)
                previous_status = raw.attempt.status
                previous_eligible = raw.attempt.additional_call_eligible_at
                deadline = as_utc(raw.call.submission_deadline)
                deadline_override = now >= deadline
                exception = ExceptionalApproval(
                    attempt_id=raw.attempt.id,
                    submission_version_id=raw.version.id,
                    approved_by_user_id=actor.user_id,
                    original_approver_teacher_id=teacher.id if teacher is not None else None,
                    reason_category=payload.reason_category.value,
                    reason=reason,
                    previous_attempt_status=previous_status,
                    previous_additional_call_eligible_at=previous_eligible,
                    submission_deadline=deadline,
                    deadline_override=deadline_override,
                    approved_at=now,
                    created_at=now,
                )
                session.add(exception)
                session.flush()

                checks_by_type = self._check_rows_by_type(session, raw.version.id)
                valid_existing = {
                    check_type
                    for check_type, outcome in _REQUIRED_CHECKS
                    if self._valid_check_row(
                        checks_by_type.get(check_type),
                        check_type,
                        outcome,
                        current_user_id,
                    )
                }
                missing_types = [
                    check_type
                    for check_type, _outcome in _REQUIRED_CHECKS
                    if check_type not in valid_existing
                ]
                input_checks: dict[SubmissionCheckType, tuple[CheckOutcome, str | None]] = {}
                errors: list[ProblemFieldError] = []
                for index, item in enumerate(payload.checks):
                    base = f"body.checks[{index}]"
                    if item.check_type in input_checks:
                        errors.append(
                            ProblemFieldError(
                                field=f"{base}.check_type",
                                message="Only one declaration per check type is allowed.",
                            )
                        )
                        continue
                    expected = _EXPECTED_CHECK_OUTCOME[item.check_type]
                    if item.outcome is not expected:
                        errors.append(
                            ProblemFieldError(
                                field=f"{base}.outcome",
                                message="The check outcome is not valid for this check type.",
                            )
                        )
                        continue
                    try:
                        notes = _normalize_notes(item.notes, field=f"{base}.notes")
                    except ProblemException as exc:
                        if exc.errors:
                            errors.extend(
                                ProblemFieldError(
                                    field=item_error.field, message=item_error.message
                                )
                                for item_error in exc.errors
                            )
                        continue
                    input_checks[item.check_type] = (item.outcome, notes)
                if errors:
                    raise _problem(
                        422,
                        ErrorCode.VALIDATION_ERROR,
                        "One or more check declarations are invalid.",
                        errors=errors,
                    )
                for check_type in input_checks:
                    if check_type in valid_existing:
                        raise _problem(
                            409,
                            ErrorCode.REVIEW_RECORD_ALREADY_EXISTS,
                            "A valid check declaration already exists for this version.",
                        )
                missing_errors = []
                for check_type in missing_types:
                    if check_type not in input_checks:
                        label = (
                            "plagiarism"
                            if check_type is SubmissionCheckType.PLAGIARISM
                            else "format"
                        )
                        missing_errors.append(
                            ProblemFieldError(
                                field=f"checks.{check_type.value}",
                                message=f"The {label} declaration is required.",
                            )
                        )
                if missing_errors:
                    raise _problem(
                        409,
                        ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                        "The submission review is not complete.",
                        errors=missing_errors,
                    )
                reused_check_ids: list[str] = []
                created_check_ids: list[str] = []
                for check_type, _outcome in _REQUIRED_CHECKS:
                    if check_type in valid_existing:
                        row = checks_by_type.get(check_type)
                        assert row is not None
                        row.exceptional_approval_id = exception.id
                        row.updated_at = now
                        session.flush()
                        reused_check_ids.append(row.id)
                        continue
                    supplied_outcome, notes = input_checks[check_type]
                    row = checks_by_type.get(check_type)
                    if row is not None:
                        before = {
                            "outcome": row.outcome,
                            "notes": row.notes,
                            "recorded_by_user_id": row.recorded_by_user_id,
                            "recording_mode": row.recording_mode,
                        }
                        row.outcome = supplied_outcome.value
                        row.notes = notes
                        row.recorded_by_user_id = actor.user_id
                        row.recorded_at = now
                        row.recording_mode = ReviewRecordingMode.EXCEPTIONAL.value
                        row.exceptional_approval_id = exception.id
                        row.updated_at = now
                        session.flush()
                        created_check_ids.append(row.id)
                        action = "submission.check.updated"
                    else:
                        before = None
                        row = CheckResult(
                            submission_version_id=raw.version.id,
                            check_type=check_type.value,
                            outcome=supplied_outcome.value,
                            notes=notes,
                            recorded_by_user_id=actor.user_id,
                            recorded_at=now,
                            recording_mode=ReviewRecordingMode.EXCEPTIONAL.value,
                            exceptional_approval_id=exception.id,
                            version=1,
                            created_at=now,
                            updated_at=now,
                        )
                        session.add(row)
                        session.flush()
                        created_check_ids.append(row.id)
                        action = "submission.check.recorded"
                    record_audit(
                        session,
                        action=action,
                        entity_type="check_result",
                        entity_id=row.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        reason=reason,
                        before=before,
                        after={
                            "submission_version_id": row.submission_version_id,
                            "check_type": row.check_type,
                            "outcome": row.outcome,
                            "notes": row.notes,
                            "recording_mode": row.recording_mode,
                            "exceptional_approval_id": exception.id,
                            "exception_reason": reason,
                        },
                    )
                checks_by_type = self._check_rows_by_type(session, raw.version.id)

                evaluation = review_lifecycle.get_advisor_evaluation(session, raw.version.id)
                reusable_data = (
                    self._evaluation_usable(
                        session,
                        evaluation,
                        level,
                        expected_user_id=current_user_id,
                    )
                    if evaluation is not None and current_user_id is not None
                    else None
                )
                scheme: EvaluationScheme
                rubric: Rubric
                dimensions: list[RubricDimension]
                scores: dict[str, int]
                if reusable_data is not None:
                    if payload.evaluation is not None:
                        raise _problem(
                            409,
                            ErrorCode.REVIEW_RECORD_ALREADY_EXISTS,
                            "A completed advisor evaluation already exists for this version.",
                        )
                    scheme, rubric, dimensions, scores = reusable_data
                    assert evaluation is not None
                else:
                    if payload.evaluation is None:
                        raise _problem(
                            409,
                            ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                            "A complete advisor evaluation is required.",
                            field="body.evaluation",
                            message="A complete advisor evaluation is required.",
                        )
                    if evaluation is not None:
                        bound_scheme = session.get(
                            EvaluationScheme,
                            evaluation.evaluation_scheme_id,
                        )
                        if bound_scheme is None:
                            raise _problem(
                                500,
                                ErrorCode.INTERNAL_ERROR,
                                "The evaluation scheme is missing.",
                            )
                        scheme = bound_scheme
                        rubric, dimensions = self._load_rubric(
                            session,
                            evaluation.rubric_id,
                        )
                    else:
                        active_scheme = self._active_scheme_for_level(session, level)
                        if active_scheme is None:
                            raise _problem(
                                409,
                                ErrorCode.NO_ACTIVE_EVALUATION_SCHEME,
                                "No active evaluation scheme exists for this degree level.",
                            )
                        scheme = active_scheme
                        advisor_rubric = self._rubric_for_scheme(session, scheme.id)
                        if advisor_rubric is None:
                            raise _problem(
                                500,
                                ErrorCode.INTERNAL_ERROR,
                                "The advisor rubric is missing.",
                            )
                        rubric, dimensions = self._load_rubric(session, advisor_rubric.id)
                    scores = self._normalize_submitted_scores(
                        dimensions,
                        payload.evaluation.scores,
                    )
                    if set(scores.keys()) != {item.id for item in dimensions}:
                        raise _problem(
                            409,
                            ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                            "Every rubric dimension must be scored.",
                            field="body.evaluation",
                            message="Every rubric dimension must be scored.",
                        )
                    try:
                        computed = calculate_score_hundredths(scores, dimensions)
                    except ScoreValidationError as exc:
                        raise _problem(
                            409,
                            ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                            str(exc),
                            field="body.evaluation",
                            message=str(exc),
                        ) from exc
                    if evaluation is None:
                        evaluation_before: dict[str, Any] | None = None
                        evaluation = Evaluation(
                            submission_version_id=raw.version.id,
                            evaluation_scheme_id=scheme.id,
                            rubric_id=rubric.id,
                            status=EvaluationStatus.COMPLETED.value,
                            scores_json=dump_scores(scores),
                            computed_score_hundredths=computed,
                            created_by_user_id=actor.user_id,
                            updated_by_user_id=actor.user_id,
                            completed_by_user_id=actor.user_id,
                            completed_at=now,
                            exceptional_approval_id=exception.id,
                            version=1,
                            created_at=now,
                            updated_at=now,
                        )
                        session.add(evaluation)
                        session.flush()
                    else:
                        evaluation_before = {
                            "status": evaluation.status,
                            "scores": evaluation.scores_json,
                            "version": evaluation.version,
                        }
                        evaluation.evaluation_scheme_id = scheme.id
                        evaluation.rubric_id = rubric.id
                        evaluation.status = EvaluationStatus.COMPLETED.value
                        evaluation.scores_json = dump_scores(scores)
                        evaluation.computed_score_hundredths = computed
                        evaluation.snapshot_json = None
                        evaluation.completed_at = now
                        evaluation.completed_by_user_id = actor.user_id
                        evaluation.updated_by_user_id = actor.user_id
                        evaluation.frozen_at = None
                        evaluation.frozen_by_user_id = None
                        evaluation.exceptional_approval_id = exception.id
                        evaluation.updated_at = now
                        session.flush()
                    record_audit(
                        session,
                        action="submission.evaluation.submitted",
                        entity_type="evaluation",
                        entity_id=evaluation.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        reason=reason,
                        before=evaluation_before,
                        after={
                            "evaluation_id": evaluation.id,
                            "version": evaluation.version,
                            "score": score_to_string(computed),
                            "scores": scores,
                            "exceptional_approval_id": exception.id,
                            "exception_reason": reason,
                        },
                    )
                if evaluation.status != EvaluationStatus.COMPLETED.value:
                    raise _problem(
                        409,
                        ErrorCode.SUBMISSION_REVIEW_INCOMPLETE,
                        "A completed advisor evaluation is required.",
                        field="body.evaluation",
                        message="A completed advisor evaluation is required.",
                    )

                notice = review_lifecycle.get_private_notice(session, raw.version.id)
                if notice is not None:
                    if payload.private_notice is not None:
                        raise _problem(
                            409,
                            ErrorCode.PRIVATE_NOTICE_EXISTS,
                            "A private notice draft already exists for this version.",
                        )
                    notice.exceptional_approval_id = exception.id
                    notice.updated_at = now
                    session.flush()
                elif payload.private_notice is not None:
                    content = _normalize_notice_content(payload.private_notice)
                    if content:
                        notice = PrivateApproverNotice(
                            submission_version_id=raw.version.id,
                            content=content,
                            created_by_user_id=actor.user_id,
                            updated_by_user_id=actor.user_id,
                            recording_mode=ReviewRecordingMode.EXCEPTIONAL.value,
                            exceptional_approval_id=exception.id,
                            version=1,
                            created_at=now,
                            updated_at=now,
                        )
                        session.add(notice)
                        session.flush()
                        record_audit(
                            session,
                            action="submission.private_notice.saved",
                            entity_type="private_approver_notice",
                            entity_id=notice.id,
                            actor_user_id=actor.user_id,
                            request_id=context.request_id,
                            ip_address=context.ip_address,
                            reason=reason,
                            after={
                                "submission_version_id": notice.submission_version_id,
                                "content": notice.content,
                                "version": notice.version,
                                "recording_mode": notice.recording_mode,
                                "exceptional_approval_id": exception.id,
                                "exception_reason": reason,
                            },
                        )
                self._freeze_evaluation(
                    session,
                    evaluation,
                    scheme,
                    rubric,
                    dimensions,
                    scores,
                    actor_user_id=actor.user_id,
                    now=now,
                    exceptional_approval_id=exception.id,
                    context=context,
                )
                if notice is not None:
                    self._freeze_notice(
                        session,
                        notice,
                        actor_user_id=actor.user_id,
                        now=now,
                        exceptional_approval_id=exception.id,
                        context=context,
                    )
                try:
                    submission_lifecycle.lock_submission_for_approval(
                        session,
                        attempt_id=raw.attempt.id,
                        version_id=raw.version.id,
                        at=now,
                        actor_user_id=actor.user_id,
                    )
                except SubmissionLifecycleError as exc:
                    code = (
                        ErrorCode.SUBMISSION_LOCKED
                        if exc.code == "SUBMISSION_LOCKED"
                        else ErrorCode.SUBMISSION_VALIDATION_FAILED
                    )
                    raise _problem(409, code, exc.message) from exc
                try:
                    enrolment_approve_exceptional(
                        session,
                        raw.attempt.id,
                        at=now,
                        actor=actor,
                        reason=reason,
                        exceptional_record=exception,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        reconciliation_hook=self.reconciliation_hook,
                    )
                except LifecycleError as exc:
                    if exc.code == "NOT_AUTHORIZED":
                        raise _forbidden(exc.message) from exc
                    if exc.code == "VALIDATION_ERROR":
                        raise _validation("body.reason", exc.message) from exc
                    if exc.code == "EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS":
                        raise _problem(
                            409,
                            ErrorCode.EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS,
                            exc.message,
                        ) from exc
                    if exc.code == "STALE_ATTEMPT":
                        raise _stale() from exc
                    raise _problem(
                        409,
                        ErrorCode.ATTEMPT_TRANSITION_INVALID,
                        exc.message,
                    ) from exc
                record_audit(
                    session,
                    action="submission.exceptional_approval.recorded",
                    entity_type="exceptional_approval",
                    entity_id=exception.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    reason=reason,
                    after={
                        "attempt_id": raw.attempt.id,
                        "submission_version_id": raw.version.id,
                        "reason_category": exception.reason_category,
                        "reason": reason,
                        "previous_attempt_status": previous_status,
                        "previous_additional_call_eligible_at": previous_eligible,
                        "submission_deadline": deadline,
                        "deadline_override": deadline_override,
                        "original_approver_teacher_id": exception.original_approver_teacher_id,
                        "reused_check_result_ids": reused_check_ids,
                        "created_check_result_ids": created_check_ids,
                        "evaluation_id": evaluation.id,
                        "private_notice_id": notice.id if notice is not None else None,
                    },
                )
                record_audit(
                    session,
                    action="submission.version.approved",
                    entity_type="submission_version",
                    entity_id=raw.version.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    reason=reason,
                    after={
                        "attempt_id": raw.attempt.id,
                        "submission_id": raw.submission.id,
                        "version_id": raw.version.id,
                        "approval_kind": ApprovalKind.EXCEPTIONAL.value,
                        "exceptional_approval_id": exception.id,
                        "previous_attempt_status": previous_status,
                        "deadline_override": deadline_override,
                        "approved_at": now,
                        "check_result_ids": [row.id for row in checks_by_type.values()],
                        "evaluation_id": evaluation.id,
                        "evaluation_score": score_to_string(
                            int(evaluation.computed_score_hundredths or 0)
                        ),
                        "private_notice_id": notice.id if notice is not None else None,
                    },
                )
                self.approval_hook.on_approved(
                    session,
                    attempt=raw.attempt,
                    version=raw.version,
                    approval_kind=ApprovalKind.EXCEPTIONAL,
                    exceptional_approval=exception,
                    actor_user_id=actor.user_id,
                    at=now,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
                return self._approval_result(
                    session,
                    attempt=raw.attempt,
                    version=raw.version,
                    approval_kind=ApprovalKind.EXCEPTIONAL,
                    previous_status=previous_status,
                    exceptional=exception,
                )
        except ProblemException:
            raise
        except (IntegrityError, StaleDataError) as exc:
            raise _stale("The submission review changed; refresh and retry.") from exc
