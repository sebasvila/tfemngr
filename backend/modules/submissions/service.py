"""Submission upload, version reads, authorized downloads, and lifecycle hooks."""

from __future__ import annotations

import hashlib
import json
import logging
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import BinaryIO
from urllib.parse import quote

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified
from sqlalchemy.orm.exc import StaleDataError
from starlette.datastructures import UploadFile as StarletteUploadFile

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.dossier.access import record_submission_access
from backend.modules.enrolment.lifecycle import LifecycleError, mark_under_review
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission, Role
from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import DefenceCall
from backend.modules.submissions import lifecycle as submission_lifecycle
from backend.modules.submissions.cleanup import (
    log_capacity_warnings,
    storage_usage,
)
from backend.modules.submissions.lifecycle import SubmissionLifecycleHook
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.modules.submissions.schemas import (
    SubmissionFileRead,
    SubmissionRead,
    SubmissionUploadResultRead,
    SubmissionVersionList,
    SubmissionVersionRead,
)
from backend.modules.submissions.storage import (
    LocalContentAddressedStorage,
    StorageError,
    StorageIntegrityError,
    StoragePort,
)
from backend.modules.submissions.titles import (
    FileTitleContext,
    build_display_filename,
    load_file_title_context,
)
from backend.modules.submissions.validation import (
    FileInspectionContext,
    FileInspectionError,
    FileInspectionPort,
    FileValidationError,
    NoInspectionPort,
    validate_file_content,
    validate_file_identity,
)
from backend.modules.theses.models import ThesisSupervisor
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.shared.domain import (
    SubmissionAccessKind,
    SubmissionAccessRoleScope,
    SubmissionFileKind,
    SubmissionStatus,
    SubmissionVersionStatus,
    ThesisAttemptStatus,
    ThesisSupervisorRole,
)
from backend.shared.time import as_utc, utc_now

logger = logging.getLogger(__name__)

_CHUNK_SIZE = 1024 * 1024
_IDEMPOTENCY_RE = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")
_KIND_ORDER = {
    SubmissionFileKind.MANUSCRIPT: 0,
    SubmissionFileKind.AUXILIARY: 1,
}
_OPERATIONAL_ROLES = frozenset({Role.SUPERUSER, Role.CLERK_ADMIN, Role.CLERK_PLAIN, Role.VICEDEAN})
_METADATA_PERMISSIONS = frozenset(
    {
        Permission.SUBMISSION_READ_SELF,
        Permission.SUBMISSION_APPROVER_READ,
        Permission.SUBMISSION_CO_ADVISOR_READ,
        Permission.SUBMISSION_OPERATIONAL_READ,
    }
)
_DOWNLOAD_PERMISSIONS = frozenset(
    {
        Permission.SUBMISSION_DOWNLOAD_SELF,
        Permission.SUBMISSION_APPROVER_READ,
        Permission.SUBMISSION_CO_ADVISOR_READ,
    }
)


@dataclass(frozen=True)
class _PendingFile:
    kind: SubmissionFileKind
    filename: str
    media_type: str
    family: str
    size_bytes: int
    sha256: str
    temp_path: Path


@dataclass(frozen=True)
class _UploadPrecheck:
    attempt_id: str
    thesis_id: str
    deadline: datetime
    previous_version_id: str | None
    existing_idempotency_key: bool


@dataclass(frozen=True)
class DownloadResult:
    handle: BinaryIO
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    role_scope: str
    file_object_id: str


def _problem(
    status_code: int,
    code: ErrorCode,
    detail: str,
    *,
    field: str | None = None,
    message: str | None = None,
) -> ProblemException:
    errors = (
        [ProblemFieldError(field=field, message=message or detail)] if field is not None else []
    )
    return ProblemException(
        status_code=status_code,
        code=code,
        detail=detail,
        errors=errors,
    )


def _validation_problem(exc: FileValidationError) -> ProblemException:
    return _problem(
        exc.status_code,
        ErrorCode(exc.code),
        exc.message,
        field=exc.field,
        message=exc.message,
    )


def _file_read(
    value: FileObject,
    *,
    title_context: FileTitleContext,
    version_number: int,
) -> SubmissionFileRead:
    file_kind = SubmissionFileKind(value.file_kind)
    return SubmissionFileRead(
        id=value.id,
        file_kind=file_kind,
        original_filename=value.original_filename,
        display_filename=build_display_filename(
            title_context,
            version_number=version_number,
            file_kind=file_kind,
            original_filename=value.original_filename,
        ),
        media_type=value.media_type,
        size_bytes=value.size_bytes,
        sha256=value.sha256,
        created_at=value.created_at,
    )


def _version_read(
    session: Session,
    value: SubmissionVersion,
    files: list[FileObject],
    *,
    title_context: FileTitleContext | None = None,
) -> SubmissionVersionRead:
    ordered = sorted(
        files,
        key=lambda item: (_KIND_ORDER.get(SubmissionFileKind(item.file_kind), 99), item.id),
    )
    resolved_context = title_context or load_file_title_context(session, value.id)
    return SubmissionVersionRead(
        id=value.id,
        submission_id=value.submission_id,
        version_number=value.version_number,
        status=SubmissionVersionStatus(value.status),
        uploaded_by_user_id=value.uploaded_by_user_id,
        created_at=value.created_at,
        superseded_at=value.superseded_at,
        approved_at=value.approved_at,
        files=[
            _file_read(
                item,
                title_context=resolved_context,
                version_number=value.version_number,
            )
            for item in ordered
        ],
    )


def _files_for_versions(
    session: Session,
    version_ids: list[str],
) -> dict[str, list[FileObject]]:
    if not version_ids:
        return {}
    result: dict[str, list[FileObject]] = {version_id: [] for version_id in version_ids}
    for row in session.scalars(
        select(FileObject).where(FileObject.submission_version_id.in_(set(version_ids)))
    ).all():
        result.setdefault(row.submission_version_id, []).append(row)
    return result


def _fingerprint(
    *,
    attempt_id: str,
    expected_active_version_id: str | None,
    files: list[_PendingFile],
) -> str:
    payload = {
        "attempt_id": attempt_id,
        "expected_active_version_id": expected_active_version_id or "",
        "files": [
            {
                "kind": item.kind.value,
                "filename": item.filename,
                "media_type": item.media_type,
                "size_bytes": item.size_bytes,
                "sha256": item.sha256,
            }
            for item in sorted(files, key=lambda row: _KIND_ORDER[row.kind])
        ],
    }
    canonical = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _normalize_expected(value: str | None) -> str | None:
    text = (value or "").strip()
    return text or None


def content_disposition(filename: str) -> str:
    fallback = "".join(char for char in filename if char.isascii() and char not in {'"', "\\"})
    fallback = fallback.strip() or "download"
    encoded = quote(filename, safe="")
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{encoded}"


class SubmissionService:
    """Application boundary for student submissions, reads, and downloads."""

    def __init__(
        self,
        database: Database,
        settings: Settings,
        *,
        storage: StoragePort | None = None,
        inspection: FileInspectionPort | None = None,
        hook: SubmissionLifecycleHook | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.database = database
        self.settings = settings
        self.storage: StoragePort = storage or LocalContentAddressedStorage(settings.files_root)
        self.inspection: FileInspectionPort = inspection or NoInspectionPort()
        self.hook: SubmissionLifecycleHook = hook or SubmissionLifecycleHook()
        self._clock = clock

    def _now(self) -> datetime:
        return as_utc((self._clock or utc_now)())

    @staticmethod
    def _require_permission(actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _problem(
                403,
                ErrorCode.NOT_AUTHORIZED,
                "You do not have permission to perform this action.",
            )

    @staticmethod
    def _require_metadata_actor(actor: Actor) -> None:
        if not (actor.permissions & _METADATA_PERMISSIONS):
            raise _problem(
                403,
                ErrorCode.NOT_AUTHORIZED,
                "You cannot read this submission.",
            )

    @staticmethod
    def _require_download_actor(actor: Actor) -> None:
        if actor.roles & _OPERATIONAL_ROLES:
            raise _problem(
                403,
                ErrorCode.NOT_AUTHORIZED,
                "You cannot download this file.",
            )
        if not (actor.permissions & _DOWNLOAD_PERMISSIONS):
            raise _problem(
                403,
                ErrorCode.NOT_AUTHORIZED,
                "You cannot download this file.",
            )

    @staticmethod
    def _student_owner(session: Session, actor: Actor, attempt: ThesisAttempt) -> bool:
        student = session.get(Student, attempt.student_id)
        return student is not None and student.person_id == actor.user.person_id

    @staticmethod
    def _supervisor_roles(session: Session, actor: Actor, attempt: ThesisAttempt) -> set[str]:
        rows = session.scalars(
            select(ThesisSupervisor.role)
            .join(Teacher, Teacher.id == ThesisSupervisor.teacher_id)
            .where(
                ThesisSupervisor.thesis_id == attempt.thesis_id,
                Teacher.person_id == actor.user.person_id,
                ThesisSupervisor.teacher_id.is_not(None),
                ThesisSupervisor.role.in_(
                    [
                        ThesisSupervisorRole.ADVISOR.value,
                        ThesisSupervisorRole.TUTOR.value,
                        ThesisSupervisorRole.CO_ADVISOR.value,
                    ]
                ),
            )
        ).all()
        return set(rows)

    def _metadata_scopes(
        self,
        session: Session,
        actor: Actor,
        attempt: ThesisAttempt,
    ) -> list[str]:
        scopes: list[str] = []
        if Permission.SUBMISSION_READ_SELF in actor.permissions and self._student_owner(
            session, actor, attempt
        ):
            scopes.append("student_owner")
        supervisor_roles = (
            self._supervisor_roles(session, actor, attempt)
            if actor.permissions
            & {Permission.SUBMISSION_APPROVER_READ, Permission.SUBMISSION_CO_ADVISOR_READ}
            else set()
        )
        if Permission.SUBMISSION_APPROVER_READ in actor.permissions and supervisor_roles & {
            ThesisSupervisorRole.ADVISOR.value,
            ThesisSupervisorRole.TUTOR.value,
        }:
            scopes.append("current_approver")
        if (
            Permission.SUBMISSION_CO_ADVISOR_READ in actor.permissions
            and ThesisSupervisorRole.CO_ADVISOR.value in supervisor_roles
        ):
            scopes.append("co_advisor")
        if Permission.SUBMISSION_OPERATIONAL_READ in actor.permissions:
            scopes.append("operational")
        if not scopes:
            raise _problem(
                403,
                ErrorCode.NOT_AUTHORIZED,
                "You cannot read this submission.",
            )
        return scopes

    def _download_scope(
        self,
        session: Session,
        actor: Actor,
        attempt: ThesisAttempt,
    ) -> str:
        if actor.roles & _OPERATIONAL_ROLES:
            raise _problem(
                403,
                ErrorCode.NOT_AUTHORIZED,
                "You cannot download this file.",
            )
        if Permission.SUBMISSION_DOWNLOAD_SELF in actor.permissions and self._student_owner(
            session, actor, attempt
        ):
            return "student_owner"
        supervisor_roles = (
            self._supervisor_roles(session, actor, attempt)
            if actor.permissions
            & {Permission.SUBMISSION_APPROVER_READ, Permission.SUBMISSION_CO_ADVISOR_READ}
            else set()
        )
        if Permission.SUBMISSION_APPROVER_READ in actor.permissions and supervisor_roles & {
            ThesisSupervisorRole.ADVISOR.value,
            ThesisSupervisorRole.TUTOR.value,
        }:
            return "current_approver"
        if (
            Permission.SUBMISSION_CO_ADVISOR_READ in actor.permissions
            and ThesisSupervisorRole.CO_ADVISOR.value in supervisor_roles
        ):
            return "co_advisor"
        raise _problem(
            403,
            ErrorCode.NOT_AUTHORIZED,
            "You cannot download this file.",
        )

    @staticmethod
    def _idempotency_replay(
        session: Session,
        *,
        actor_user_id: str,
        idempotency_key: str,
        fingerprint: str,
        attempt_id: str,
    ) -> SubmissionUploadResultRead | None:
        existing = session.scalar(
            select(SubmissionVersion).where(
                SubmissionVersion.uploaded_by_user_id == actor_user_id,
                SubmissionVersion.upload_idempotency_key == idempotency_key,
            )
        )
        if existing is None:
            return None
        submission = session.get(Submission, existing.submission_id)
        if (
            existing.upload_fingerprint == fingerprint
            and submission is not None
            and submission.attempt_id == attempt_id
        ):
            files = list(
                session.scalars(
                    select(FileObject).where(FileObject.submission_version_id == existing.id)
                ).all()
            )
            return SubmissionUploadResultRead(
                version=_version_read(session, existing, files),
                replayed=True,
            )
        raise _problem(
            409,
            ErrorCode.IDEMPOTENCY_KEY_CONFLICT,
            "The idempotency key was already used for a different upload.",
        )

    @staticmethod
    def _content_matches_active(
        session: Session,
        active: SubmissionVersion,
        files: list[_PendingFile],
    ) -> bool:
        active_files = submission_lifecycle.get_version_files(session, active.id)
        incoming = {item.kind: item for item in files}
        if set(active_files.keys()) != set(incoming.keys()):
            return False
        for kind, pending in incoming.items():
            stored = active_files[kind]
            if (
                stored.sha256 != pending.sha256
                or stored.size_bytes != pending.size_bytes
                or stored.media_type != pending.media_type
            ):
                return False
        return True

    def _dedupe_replay(
        self,
        *,
        attempt_id: str,
        expected_active_version_id: str | None,
        files: list[_PendingFile],
    ) -> SubmissionUploadResultRead | None:
        if expected_active_version_id is None:
            return None
        with self.database.read_session() as session:
            submission = submission_lifecycle.get_submission_for_attempt(session, attempt_id)
            if submission is None:
                return None
            active = submission_lifecycle.get_active_version(session, submission.id)
            if active is None or active.id != expected_active_version_id:
                return None
            if not self._content_matches_active(session, active, files):
                return None
            stored_files = list(
                session.scalars(
                    select(FileObject).where(FileObject.submission_version_id == active.id)
                ).all()
            )
            return SubmissionUploadResultRead(
                version=_version_read(session, active, stored_files),
                replayed=True,
            )

    def _validate_shape(
        self,
        *,
        attempt_id: str,
        file_parts: list[tuple[str, StarletteUploadFile]],
        expected_active_version_id: str | None,
        idempotency_key: str | None,
    ) -> tuple[str, StarletteUploadFile, StarletteUploadFile | None, str | None]:
        if idempotency_key is None or not idempotency_key.strip():
            raise _problem(
                422,
                ErrorCode.VALIDATION_ERROR,
                "Idempotency-Key is required.",
                field="header.Idempotency-Key",
                message="Idempotency-Key is required.",
            )
        if not _IDEMPOTENCY_RE.fullmatch(idempotency_key):
            raise _problem(
                422,
                ErrorCode.VALIDATION_ERROR,
                "Idempotency-Key is invalid.",
                field="header.Idempotency-Key",
                message="Idempotency-Key is invalid.",
            )
        by_key: dict[str, list[StarletteUploadFile]] = {}
        for key, upload in file_parts:
            by_key.setdefault(key, []).append(upload)
        unknown = sorted(key for key in by_key if key not in {"manuscript", "auxiliary"})
        if unknown:
            raise _problem(
                422,
                ErrorCode.SUBMISSION_VALIDATION_FAILED,
                "Unexpected file part.",
                field=f"body.{unknown[0]}",
                message="Unexpected file part.",
            )
        manuscripts = by_key.get("manuscript", [])
        auxiliaries = by_key.get("auxiliary", [])
        if len(manuscripts) > 1:
            raise _problem(
                422,
                ErrorCode.SUBMISSION_VALIDATION_FAILED,
                "Only one manuscript file is allowed.",
                field="body.manuscript",
                message="Only one manuscript file is allowed.",
            )
        if len(auxiliaries) > 1:
            raise _problem(
                422,
                ErrorCode.SUBMISSION_VALIDATION_FAILED,
                "Only one auxiliary file is allowed.",
                field="body.auxiliary",
                message="Only one auxiliary file is allowed.",
            )
        if not manuscripts:
            raise _problem(
                422,
                ErrorCode.SUBMISSION_VALIDATION_FAILED,
                "A manuscript PDF is required.",
                field="body.manuscript",
                message="A manuscript PDF is required.",
            )
        del attempt_id
        return (
            idempotency_key,
            manuscripts[0],
            auxiliaries[0] if auxiliaries else None,
            _normalize_expected(expected_active_version_id),
        )

    def _precheck_upload(
        self,
        actor: Actor,
        *,
        attempt_id: str,
        expected_active_version_id: str | None,
        idempotency_key: str,
    ) -> _UploadPrecheck:
        with self.database.read_session() as session:
            attempt = session.get(ThesisAttempt, attempt_id)
            if attempt is None:
                raise _problem(404, ErrorCode.NOT_FOUND, "The thesis attempt does not exist.")
            if not self._student_owner(session, actor, attempt):
                raise _problem(
                    403,
                    ErrorCode.NOT_AUTHORIZED,
                    "You cannot upload a submission for this attempt.",
                )
            call = session.get(DefenceCall, attempt.call_id)
            if call is None:
                raise _problem(404, ErrorCode.NOT_FOUND, "The defence call does not exist.")
            deadline = as_utc(call.submission_deadline)
            existing_key = session.scalar(
                select(SubmissionVersion.id).where(
                    SubmissionVersion.uploaded_by_user_id == actor.user_id,
                    SubmissionVersion.upload_idempotency_key == idempotency_key,
                )
            )
            submission = submission_lifecycle.get_submission_for_attempt(session, attempt.id)
            active = (
                submission_lifecycle.get_active_version(session, submission.id)
                if submission is not None
                else None
            )
            if existing_key is not None:
                return _UploadPrecheck(
                    attempt_id=attempt.id,
                    thesis_id=attempt.thesis_id,
                    deadline=deadline,
                    previous_version_id=active.id if active is not None else None,
                    existing_idempotency_key=True,
                )
            if submission is not None and submission.status == SubmissionStatus.LOCKED.value:
                raise _problem(
                    409,
                    ErrorCode.SUBMISSION_LOCKED,
                    "The submission is locked.",
                )
            if attempt.status not in {
                ThesisAttemptStatus.ENROLLED.value,
                ThesisAttemptStatus.UNDER_REVIEW.value,
            }:
                raise _problem(
                    409,
                    ErrorCode.ATTEMPT_NOT_SUBMITTABLE,
                    "The attempt is not open for submission.",
                )
            now = self._now()
            if now >= deadline:
                raise _problem(
                    409,
                    ErrorCode.SUBMISSION_DEADLINE_PASSED,
                    "The submission deadline has passed.",
                )
            if attempt.status == ThesisAttemptStatus.ENROLLED.value:
                if active is not None or expected_active_version_id is not None:
                    raise _problem(
                        409,
                        ErrorCode.STALE_VERSION,
                        "The active submission version changed; refresh and retry.",
                    )
                previous_version_id = None
            else:
                if active is None:
                    raise _problem(
                        409,
                        ErrorCode.STALE_VERSION,
                        "The active submission version changed; refresh and retry.",
                    )
                if expected_active_version_id is None:
                    raise _problem(
                        422,
                        ErrorCode.VALIDATION_ERROR,
                        "The active version must be specified.",
                        field="body.expected_active_version_id",
                        message="The active version must be specified.",
                    )
                if expected_active_version_id != active.id:
                    raise _problem(
                        409,
                        ErrorCode.STALE_VERSION,
                        "The active submission version changed; refresh and retry.",
                    )
                previous_version_id = active.id
            return _UploadPrecheck(
                attempt_id=attempt.id,
                thesis_id=attempt.thesis_id,
                deadline=deadline,
                previous_version_id=previous_version_id,
                existing_idempotency_key=False,
            )

    async def _stage_part(
        self,
        kind: SubmissionFileKind,
        upload: StarletteUploadFile,
        *,
        attempt_id: str,
        thesis_id: str,
        temp_paths: list[Path],
    ) -> _PendingFile:
        field = f"body.{kind.value.lower()}"
        try:
            filename, media_type, family = validate_file_identity(
                kind,
                filename=upload.filename,
                media_type=upload.content_type,
            )
        except FileValidationError as exc:
            raise _validation_problem(exc) from exc
        limit = (
            self.settings.submission_manuscript_max_bytes
            if kind is SubmissionFileKind.MANUSCRIPT
            else self.settings.submission_auxiliary_max_bytes
        )
        try:
            temp_path = self.storage.create_temp_path()
        except (StorageError, OSError) as exc:
            raise _problem(
                503,
                ErrorCode.SUBMISSION_STORAGE_UNAVAILABLE,
                "The file could not be stored. Try again later.",
            ) from exc
        temp_paths.append(temp_path)
        digest = hashlib.sha256()
        size_bytes = 0
        try:
            with temp_path.open("wb") as handle:
                while True:
                    chunk = await upload.read(_CHUNK_SIZE)
                    if not chunk:
                        break
                    if not isinstance(chunk, bytes):
                        chunk = bytes(chunk)
                    size_bytes += len(chunk)
                    if size_bytes > limit:
                        raise _problem(
                            413,
                            ErrorCode.SUBMISSION_FILE_TOO_LARGE,
                            "The file exceeds the configured size limit.",
                            field=field,
                            message="The file exceeds the configured size limit.",
                        )
                    digest.update(chunk)
                    handle.write(chunk)
        except ProblemException:
            raise
        except (StorageError, OSError) as exc:
            raise _problem(
                503,
                ErrorCode.SUBMISSION_STORAGE_UNAVAILABLE,
                "The file could not be stored. Try again later.",
            ) from exc
        if size_bytes == 0:
            raise _problem(
                422,
                ErrorCode.SUBMISSION_VALIDATION_FAILED,
                "The file is empty.",
                field=field,
                message="The file is empty.",
            )
        del attempt_id, thesis_id
        return _PendingFile(
            kind=kind,
            filename=filename,
            media_type=media_type,
            family=family,
            size_bytes=size_bytes,
            sha256=digest.hexdigest(),
            temp_path=temp_path,
        )

    def _validate_content(self, files: list[_PendingFile], attempt_id: str, thesis_id: str) -> None:
        for item in files:
            try:
                validate_file_content(
                    item.kind,
                    family=item.family,
                    temp_path=item.temp_path,
                    size_bytes=item.size_bytes,
                )
            except FileValidationError as exc:
                raise _validation_problem(exc) from exc
        for item in files:
            field = f"body.{item.kind.value.lower()}"
            try:
                self.inspection.inspect(
                    FileInspectionContext(
                        kind=item.kind,
                        filename=item.filename,
                        media_type=item.media_type,
                        size_bytes=item.size_bytes,
                        sha256=item.sha256,
                        temp_path=item.temp_path,
                        attempt_id=attempt_id,
                        thesis_id=thesis_id,
                    )
                )
            except FileInspectionError as exc:
                raise _problem(
                    422,
                    ErrorCode.SUBMISSION_VALIDATION_FAILED,
                    exc.message,
                    field=field,
                    message=exc.message,
                ) from exc
            except Exception as exc:
                logger.exception(
                    "submission file inspection failed",
                    extra={"attempt_id": attempt_id, "file_kind": item.kind.value},
                )
                raise _problem(
                    422,
                    ErrorCode.SUBMISSION_VALIDATION_FAILED,
                    "The file could not be inspected.",
                    field=field,
                    message="The file could not be inspected.",
                ) from exc

    def _finalize_files(
        self,
        files: list[_PendingFile],
        attempt_id: str,
    ) -> dict[SubmissionFileKind, str]:
        finalized: dict[SubmissionFileKind, str] = {}
        try:
            for item in files:
                finalized[item.kind] = self.storage.finalize(
                    item.temp_path,
                    sha256=item.sha256,
                    size_bytes=item.size_bytes,
                )
        except (StorageError, OSError) as exc:
            logger.exception(
                "submission file storage finalize failed",
                extra={"attempt_id": attempt_id},
            )
            raise _problem(
                503,
                ErrorCode.SUBMISSION_STORAGE_UNAVAILABLE,
                "The file could not be stored. Try again later.",
            ) from exc
        return finalized

    def _load_attempt_for_update(
        self,
        session: Session,
        attempt_id: str,
    ) -> ThesisAttempt | None:
        statement = select(ThesisAttempt).where(ThesisAttempt.id == attempt_id)
        if session.get_bind().dialect.name == "postgresql":
            statement = statement.with_for_update()
        return session.scalar(statement)

    def _commit_upload(
        self,
        actor: Actor,
        *,
        attempt_id: str,
        expected_active_version_id: str | None,
        idempotency_key: str,
        fingerprint: str,
        files: list[_PendingFile],
        finalized: dict[SubmissionFileKind, str],
        context: RequestContext,
    ) -> tuple[SubmissionUploadResultRead, dict[str, int]]:
        try:
            with self.database.write_session() as session:
                replay = self._idempotency_replay(
                    session,
                    actor_user_id=actor.user_id,
                    idempotency_key=idempotency_key,
                    fingerprint=fingerprint,
                    attempt_id=attempt_id,
                )
                if replay is not None:
                    return replay, {}
                attempt = self._load_attempt_for_update(session, attempt_id)
                if attempt is None:
                    raise _problem(
                        404,
                        ErrorCode.NOT_FOUND,
                        "The thesis attempt does not exist.",
                    )
                if not self._student_owner(session, actor, attempt):
                    raise _problem(
                        403,
                        ErrorCode.NOT_AUTHORIZED,
                        "You cannot upload a submission for this attempt.",
                    )
                call = session.get(DefenceCall, attempt.call_id)
                if call is None:
                    raise _problem(
                        404,
                        ErrorCode.NOT_FOUND,
                        "The defence call does not exist.",
                    )
                now = self._now()
                submission = submission_lifecycle.get_submission_for_attempt(session, attempt.id)
                active = (
                    submission_lifecycle.get_active_version(session, submission.id)
                    if submission is not None
                    else None
                )
                if submission is not None and submission.status == SubmissionStatus.LOCKED.value:
                    raise _problem(
                        409,
                        ErrorCode.SUBMISSION_LOCKED,
                        "The submission is locked.",
                    )
                if attempt.status not in {
                    ThesisAttemptStatus.ENROLLED.value,
                    ThesisAttemptStatus.UNDER_REVIEW.value,
                }:
                    raise _problem(
                        409,
                        ErrorCode.ATTEMPT_NOT_SUBMITTABLE,
                        "The attempt is not open for submission.",
                    )
                if now >= as_utc(call.submission_deadline):
                    raise _problem(
                        409,
                        ErrorCode.SUBMISSION_DEADLINE_PASSED,
                        "The submission deadline has passed.",
                    )
                first_upload = active is None
                if first_upload:
                    if (
                        attempt.status != ThesisAttemptStatus.ENROLLED.value
                        or expected_active_version_id is not None
                    ):
                        raise _problem(
                            409,
                            ErrorCode.STALE_VERSION,
                            "The active submission version changed; refresh and retry.",
                        )
                else:
                    assert active is not None
                    if (
                        attempt.status != ThesisAttemptStatus.UNDER_REVIEW.value
                        or expected_active_version_id is None
                        or expected_active_version_id != active.id
                    ):
                        raise _problem(
                            409,
                            ErrorCode.STALE_VERSION,
                            "The active submission version changed; refresh and retry.",
                        )
                if active is not None and self._content_matches_active(session, active, files):
                    stored_files = list(
                        session.scalars(
                            select(FileObject).where(FileObject.submission_version_id == active.id)
                        ).all()
                    )
                    return (
                        SubmissionUploadResultRead(
                            version=_version_read(session, active, stored_files),
                            replayed=True,
                        ),
                        {},
                    )
                for item in files:
                    limit = (
                        self.settings.submission_manuscript_max_bytes
                        if item.kind is SubmissionFileKind.MANUSCRIPT
                        else self.settings.submission_auxiliary_max_bytes
                    )
                    if item.size_bytes > limit:
                        raise _problem(
                            413,
                            ErrorCode.SUBMISSION_FILE_TOO_LARGE,
                            "The file exceeds the configured size limit.",
                            field=f"body.{item.kind.value.lower()}",
                            message="The file exceeds the configured size limit.",
                        )
                previous_version_id = active.id if active is not None else None
                if first_upload:
                    submission = Submission(
                        attempt_id=attempt.id,
                        status=SubmissionStatus.OPEN.value,
                        created_at=now,
                        updated_at=now,
                    )
                    session.add(submission)
                    session.flush()
                    version_number = 1
                else:
                    assert submission is not None and active is not None
                    active.status = SubmissionVersionStatus.SUPERSEDED.value
                    active.superseded_at = now
                    session.flush()
                    submission.updated_at = now
                    flag_modified(submission, "updated_at")
                    session.flush()
                    version_number = active.version_number + 1
                version = SubmissionVersion(
                    submission_id=submission.id,
                    version_number=version_number,
                    status=SubmissionVersionStatus.ACTIVE.value,
                    uploaded_by_user_id=actor.user_id,
                    upload_idempotency_key=idempotency_key,
                    upload_fingerprint=fingerprint,
                    created_at=now,
                )
                session.add(version)
                session.flush()
                file_rows: list[FileObject] = []
                for item in sorted(files, key=lambda row: _KIND_ORDER[row.kind]):
                    row = FileObject(
                        submission_version_id=version.id,
                        file_kind=item.kind.value,
                        original_filename=item.filename,
                        media_type=item.media_type,
                        size_bytes=item.size_bytes,
                        sha256=item.sha256,
                        storage_key=finalized[item.kind],
                        uploaded_by_user_id=actor.user_id,
                        created_at=now,
                    )
                    session.add(row)
                    file_rows.append(row)
                session.flush()
                if first_upload:
                    try:
                        mark_under_review(session, attempt.id, at=now)
                    except LifecycleError as exc:
                        if exc.code == "STALE_ATTEMPT":
                            raise _problem(
                                409,
                                ErrorCode.STALE_VERSION,
                                "The submission changed; refresh and retry.",
                            ) from exc
                        raise _problem(
                            409,
                            ErrorCode.ATTEMPT_NOT_SUBMITTABLE,
                            "The attempt is not open for submission.",
                        ) from exc
                record_audit(
                    session,
                    action="submission.version.uploaded",
                    entity_type="submission_version",
                    entity_id=version.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={
                        "attempt_id": attempt.id,
                        "submission_id": submission.id,
                        "version_id": version.id,
                        "version_number": version.version_number,
                        "previous_version_id": previous_version_id,
                        "replayed": False,
                        "files": [
                            {
                                "file_object_id": row.id,
                                "file_kind": row.file_kind,
                                "original_filename": row.original_filename,
                                "media_type": row.media_type,
                                "size_bytes": row.size_bytes,
                                "sha256": row.sha256,
                            }
                            for row in file_rows
                        ],
                    },
                )
                self.hook.on_version_uploaded(
                    session,
                    version,
                    previous_version_id,
                    actor.user_id,
                    now,
                )
                usage = storage_usage(session)
                result = SubmissionUploadResultRead(
                    version=_version_read(session, version, file_rows),
                    replayed=False,
                )
                return result, usage
        except ProblemException:
            raise
        except (StaleDataError, IntegrityError) as exc:
            with self.database.read_session() as session:
                replay = self._idempotency_replay(
                    session,
                    actor_user_id=actor.user_id,
                    idempotency_key=idempotency_key,
                    fingerprint=fingerprint,
                    attempt_id=attempt_id,
                )
                if replay is not None:
                    return replay, {}
            message = str(getattr(exc, "orig", exc)).lower()
            if (
                "upload_idempotency_key" in message
                or "uq_submission_version_idempotency" in message
            ):
                raise _problem(
                    409,
                    ErrorCode.IDEMPOTENCY_KEY_CONFLICT,
                    "The idempotency key was already used for a different upload.",
                ) from exc
            raise _problem(
                409,
                ErrorCode.STALE_VERSION,
                "The submission changed; refresh and retry.",
            ) from exc

    async def upload_submission(
        self,
        actor: Actor,
        attempt_id: str,
        *,
        file_parts: list[tuple[str, StarletteUploadFile]],
        expected_active_version_id: str | None,
        idempotency_key: str | None,
        context: RequestContext,
    ) -> SubmissionUploadResultRead:
        self._require_permission(actor, Permission.SUBMISSION_UPLOAD)
        key, manuscript_upload, auxiliary_upload, expected = self._validate_shape(
            attempt_id=attempt_id,
            file_parts=file_parts,
            expected_active_version_id=expected_active_version_id,
            idempotency_key=idempotency_key,
        )
        precheck = self._precheck_upload(
            actor,
            attempt_id=attempt_id,
            expected_active_version_id=expected,
            idempotency_key=key,
        )
        pending: list[_PendingFile] = []
        temp_paths: list[Path] = []
        try:
            pending.append(
                await self._stage_part(
                    SubmissionFileKind.MANUSCRIPT,
                    manuscript_upload,
                    attempt_id=attempt_id,
                    thesis_id=precheck.thesis_id,
                    temp_paths=temp_paths,
                )
            )
            if auxiliary_upload is not None:
                pending.append(
                    await self._stage_part(
                        SubmissionFileKind.AUXILIARY,
                        auxiliary_upload,
                        attempt_id=attempt_id,
                        thesis_id=precheck.thesis_id,
                        temp_paths=temp_paths,
                    )
                )
            fingerprint = _fingerprint(
                attempt_id=attempt_id,
                expected_active_version_id=expected,
                files=pending,
            )
            with self.database.read_session() as session:
                replay = self._idempotency_replay(
                    session,
                    actor_user_id=actor.user_id,
                    idempotency_key=key,
                    fingerprint=fingerprint,
                    attempt_id=attempt_id,
                )
            if replay is not None:
                return replay
            dedupe = self._dedupe_replay(
                attempt_id=attempt_id,
                expected_active_version_id=expected,
                files=pending,
            )
            if dedupe is not None:
                return dedupe
            self._validate_content(pending, attempt_id, precheck.thesis_id)
            finalized = self._finalize_files(pending, attempt_id)
            result, usage = self._commit_upload(
                actor,
                attempt_id=attempt_id,
                expected_active_version_id=expected,
                idempotency_key=key,
                fingerprint=fingerprint,
                files=pending,
                finalized=finalized,
                context=context,
            )
            if usage:
                log_capacity_warnings(self.settings, usage)
            return result
        finally:
            for temp_path in temp_paths:
                try:
                    self.storage.remove_temp(temp_path)
                except Exception:
                    logger.exception(
                        "submission temporary file cleanup failed",
                        extra={"attempt_id": attempt_id},
                    )

    async def upload(
        self,
        actor: Actor,
        attempt_id: str,
        *,
        file_parts: list[tuple[str, StarletteUploadFile]],
        expected_active_version_id: str | None = None,
        idempotency_key: str | None = None,
        context: RequestContext,
    ) -> SubmissionUploadResultRead:
        return await self.upload_submission(
            actor,
            attempt_id,
            file_parts=file_parts,
            expected_active_version_id=expected_active_version_id,
            idempotency_key=idempotency_key,
            context=context,
        )

    def _submission_read(self, session: Session, submission: Submission) -> SubmissionRead:
        active = submission_lifecycle.get_active_version(session, submission.id)
        active_read = None
        if active is not None:
            files = list(
                session.scalars(
                    select(FileObject).where(FileObject.submission_version_id == active.id)
                ).all()
            )
            active_read = _version_read(session, active, files)
        version_count = int(
            session.scalar(
                select(func.count())
                .select_from(SubmissionVersion)
                .where(SubmissionVersion.submission_id == submission.id)
            )
            or 0
        )
        return SubmissionRead(
            id=submission.id,
            attempt_id=submission.attempt_id,
            status=SubmissionStatus(submission.status),
            locked_at=submission.locked_at,
            version=submission.version,
            active_version=active_read,
            version_count=version_count,
            created_at=submission.created_at,
            updated_at=submission.updated_at,
        )

    def get_submission_for_attempt(
        self,
        actor: Actor,
        attempt_id: str,
    ) -> SubmissionRead:
        self._require_metadata_actor(actor)
        with self.database.read_session() as session:
            attempt = session.get(ThesisAttempt, attempt_id)
            if attempt is None:
                raise _problem(404, ErrorCode.NOT_FOUND, "The thesis attempt does not exist.")
            self._metadata_scopes(session, actor, attempt)
            submission = submission_lifecycle.get_submission_for_attempt(session, attempt.id)
            if submission is None:
                raise _problem(404, ErrorCode.NOT_FOUND, "The attempt has no submission yet.")
            return self._submission_read(session, submission)

    def _load_submission_context(
        self,
        session: Session,
        actor: Actor,
        submission_id: str,
    ) -> tuple[Submission, ThesisAttempt]:
        self._require_metadata_actor(actor)
        submission = session.get(Submission, submission_id)
        if submission is None:
            raise _problem(404, ErrorCode.NOT_FOUND, "The submission does not exist.")
        attempt = session.get(ThesisAttempt, submission.attempt_id)
        if attempt is None:
            raise _problem(404, ErrorCode.NOT_FOUND, "The thesis attempt does not exist.")
        self._metadata_scopes(session, actor, attempt)
        return submission, attempt

    def get_submission(self, actor: Actor, submission_id: str) -> SubmissionRead:
        with self.database.read_session() as session:
            submission, _attempt = self._load_submission_context(session, actor, submission_id)
            return self._submission_read(session, submission)

    def list_versions(
        self,
        actor: Actor,
        submission_id: str,
        *,
        limit: int,
        offset: int,
    ) -> SubmissionVersionList:
        with self.database.read_session() as session:
            submission, _attempt = self._load_submission_context(session, actor, submission_id)
            total = int(
                session.scalar(
                    select(func.count())
                    .select_from(SubmissionVersion)
                    .where(SubmissionVersion.submission_id == submission.id)
                )
                or 0
            )
            rows = list(
                session.scalars(
                    select(SubmissionVersion)
                    .where(SubmissionVersion.submission_id == submission.id)
                    .order_by(
                        SubmissionVersion.version_number.desc(),
                        SubmissionVersion.id.desc(),
                    )
                    .limit(limit)
                    .offset(offset)
                ).all()
            )
            files = _files_for_versions(session, [row.id for row in rows])
            title_context = load_file_title_context(session, rows[0].id) if rows else None
            return SubmissionVersionList(
                items=[
                    _version_read(
                        session,
                        row,
                        files.get(row.id, []),
                        title_context=title_context,
                    )
                    for row in rows
                ],
                total=total,
                limit=limit,
                offset=offset,
            )

    def _load_version_context(
        self,
        session: Session,
        actor: Actor,
        version_id: str,
        *,
        for_download: bool = False,
    ) -> tuple[SubmissionVersion, Submission, ThesisAttempt, str | None]:
        if for_download:
            self._require_download_actor(actor)
        else:
            self._require_metadata_actor(actor)
        version = session.get(SubmissionVersion, version_id)
        if version is None:
            raise _problem(404, ErrorCode.NOT_FOUND, "The submission version does not exist.")
        submission = session.get(Submission, version.submission_id)
        if submission is None:
            raise _problem(404, ErrorCode.NOT_FOUND, "The submission does not exist.")
        attempt = session.get(ThesisAttempt, submission.attempt_id)
        if attempt is None:
            raise _problem(404, ErrorCode.NOT_FOUND, "The thesis attempt does not exist.")
        if for_download:
            role_scope = self._download_scope(session, actor, attempt)
        else:
            self._metadata_scopes(session, actor, attempt)
            role_scope = None
        return version, submission, attempt, role_scope

    def get_version(self, actor: Actor, version_id: str) -> SubmissionVersionRead:
        with self.database.read_session() as session:
            version, _submission, _attempt, _scope = self._load_version_context(
                session, actor, version_id
            )
            files = list(
                session.scalars(
                    select(FileObject).where(FileObject.submission_version_id == version.id)
                ).all()
            )
            return _version_read(session, version, files)

    def download_file(
        self,
        actor: Actor,
        version_id: str,
        file_kind: SubmissionFileKind,
        context: RequestContext,
    ) -> DownloadResult:
        with self.database.read_session() as session:
            version, submission, attempt, role_scope = self._load_version_context(
                session, actor, version_id, for_download=True
            )
            file_object = session.scalar(
                select(FileObject).where(
                    FileObject.submission_version_id == version.id,
                    FileObject.file_kind == file_kind.value,
                )
            )
            if file_object is None:
                raise _problem(404, ErrorCode.NOT_FOUND, "The submission file does not exist.")
            assert role_scope is not None
            title_context = load_file_title_context(session, version.id)
            storage_key = file_object.storage_key
            file_object_id = file_object.id
            filename = build_display_filename(
                title_context,
                version_number=version.version_number,
                file_kind=file_kind,
                original_filename=file_object.original_filename,
            )
            media_type = file_object.media_type
            size_bytes = file_object.size_bytes
            sha256 = file_object.sha256
            attempt_id = attempt.id
            submission_id = submission.id
            loaded_version_id = version.id
            version_status = version.status
            loaded_file_kind = file_object.file_kind
        try:
            self.storage.check_object(
                storage_key,
                expected_size=size_bytes,
            )
        except StorageIntegrityError as exc:
            raise _problem(
                500,
                ErrorCode.SUBMISSION_FILE_INTEGRITY_ERROR,
                "The stored file is missing or damaged.",
            ) from exc
        except (StorageError, OSError) as exc:
            raise _problem(
                503,
                ErrorCode.SUBMISSION_STORAGE_UNAVAILABLE,
                "The stored file is temporarily unavailable.",
            ) from exc
        with self.database.write_session() as session:
            record_submission_access(
                session,
                actor_user_id=actor.user_id,
                attempt_id=attempt_id,
                submission_id=submission_id,
                submission_version_id=loaded_version_id,
                file_object_id=file_object_id,
                access_kind=SubmissionAccessKind.FILE_DOWNLOAD,
                role_scope=SubmissionAccessRoleScope(role_scope),
                version_status=version_status,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
            record_audit(
                session,
                action="submission.file.downloaded",
                entity_type="file_object",
                entity_id=file_object_id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "attempt_id": attempt_id,
                    "submission_id": submission_id,
                    "version_id": loaded_version_id,
                    "version_status": version_status,
                    "file_kind": loaded_file_kind,
                    "role_scope": role_scope,
                },
            )
        try:
            handle = self.storage.open_read(storage_key)
        except StorageIntegrityError as exc:
            raise _problem(
                500,
                ErrorCode.SUBMISSION_FILE_INTEGRITY_ERROR,
                "The stored file is missing or damaged.",
            ) from exc
        except (StorageError, OSError) as exc:
            raise _problem(
                503,
                ErrorCode.SUBMISSION_STORAGE_UNAVAILABLE,
                "The stored file is temporarily unavailable.",
            ) from exc
        return DownloadResult(
            handle=handle,
            filename=filename,
            media_type=media_type,
            size_bytes=size_bytes,
            sha256=sha256,
            role_scope=role_scope,
            file_object_id=file_object_id,
        )


__all__ = [
    "DownloadResult",
    "SubmissionService",
    "content_disposition",
]
