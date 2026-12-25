"""Authorized dossier projection/downloads and sensitive access-log reads."""

from __future__ import annotations

from dataclasses import dataclass
from typing import BinaryIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.committees.models import Committee, CommitteeMember
from backend.modules.committees.policy import COMMITTEE_ROLES
from backend.modules.dossier.access import record_submission_access
from backend.modules.dossier.grants import (
    active_committee_for_attempt,
    approved_submission_version,
    committee_members,
    dossier_oversight_scope,
)
from backend.modules.dossier.models import SubmissionAccessGrant, SubmissionAccessLog
from backend.modules.dossier.schemas import (
    DossierAppointmentRead,
    DossierCommitteeMemberRead,
    DossierCommitteeRead,
    DossierPrivateNoticeRead,
    DossierRead,
    SubmissionAccessLogList,
    SubmissionAccessLogRead,
)
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.models import User
from backend.modules.identity.roles import Permission, Role
from backend.modules.people.models import Person, Student, Teacher
from backend.modules.reference.models import DefenceCall, DefenceSlot, Room, Term
from backend.modules.reviews import lifecycle as review_lifecycle
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.modules.submissions.schemas import (
    SubmissionFileRead,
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
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException
from backend.shared.domain import (
    CommitteeMemberRole,
    DefenceAppointmentState,
    DefenceCallKind,
    DegreeLevel,
    SubmissionAccessKind,
    SubmissionAccessRoleScope,
    SubmissionFileKind,
    SubmissionVersionStatus,
    ThesisDegreeKind,
)

_ACTIVE_APPOINTMENT_STATES = (
    DefenceAppointmentState.PROVISIONAL.value,
    DefenceAppointmentState.CONFIRMED.value,
)
_FILE_KIND_ORDER = {
    SubmissionFileKind.MANUSCRIPT: 0,
    SubmissionFileKind.AUXILIARY: 1,
}


@dataclass(frozen=True)
class DossierDownload:
    handle: BinaryIO
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    role_scope: str
    file_object_id: str
    access_grant_id: str | None


@dataclass(frozen=True)
class _DossierAuthorization:
    committee: Committee
    role_scope: SubmissionAccessRoleScope
    grant: SubmissionAccessGrant | None


def _problem(
    status_code: int,
    code: ErrorCode,
    detail: str,
) -> ProblemException:
    return ProblemException(status_code=status_code, code=code, detail=detail)


def _version_read(
    session: Session,
    version: SubmissionVersion,
    *,
    title_context: FileTitleContext | None = None,
) -> SubmissionVersionRead:
    files = list(
        session.scalars(
            select(FileObject).where(FileObject.submission_version_id == version.id)
        ).all()
    )
    ordered = sorted(
        files,
        key=lambda item: (_FILE_KIND_ORDER.get(SubmissionFileKind(item.file_kind), 99), item.id),
    )
    resolved_context = title_context or load_file_title_context(session, version.id)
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
                    resolved_context,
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


def content_disposition(filename: str) -> str:
    from urllib.parse import quote

    fallback = "".join(char for char in filename if char.isascii() and char not in {'"', "\\"})
    fallback = fallback.strip() or "download"
    encoded = quote(filename, safe="")
    return f"attachment; filename=\"{fallback}\"; filename*=UTF-8''{encoded}"


class DossierService:
    """Read-only dossier projection, dossier downloads, and access-log reader."""

    def __init__(
        self,
        database: Database,
        settings: Settings,
        *,
        storage: StoragePort | None = None,
    ) -> None:
        self.database = database
        self.settings = settings
        self.storage: StoragePort = storage or LocalContentAddressedStorage(settings.files_root)

    @staticmethod
    def _require_permission(actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _problem(
                403,
                ErrorCode.NOT_AUTHORIZED,
                "You do not have permission to perform this action.",
            )

    @staticmethod
    def _load_attempt(session: Session, attempt_id: str) -> ThesisAttempt:
        attempt = session.get(ThesisAttempt, attempt_id)
        if attempt is None:
            raise _problem(404, ErrorCode.NOT_FOUND, "The thesis attempt does not exist.")
        return attempt

    @staticmethod
    def _load_submission_version(
        session: Session,
        attempt: ThesisAttempt,
    ) -> tuple[Submission, SubmissionVersion]:
        approved = approved_submission_version(session, attempt)
        if approved is None:
            raise _problem(
                404,
                ErrorCode.SUBMISSION_DOSSIER_NOT_AVAILABLE,
                "The defence dossier is not available for this attempt.",
            )
        submission_id, version = approved
        submission = session.get(Submission, submission_id)
        if submission is None:
            raise _problem(
                404,
                ErrorCode.SUBMISSION_DOSSIER_NOT_AVAILABLE,
                "The defence dossier is not available for this attempt.",
            )
        return submission, version

    @staticmethod
    def _oversight_scope(
        session: Session,
        actor: Actor,
        attempt: ThesisAttempt,
    ) -> SubmissionAccessRoleScope | None:
        if Role.VICEDEAN in actor.roles:
            return SubmissionAccessRoleScope.VICEDEAN_OVERSIGHT
        if Role.DEGREE_COORDINATOR in actor.roles:
            thesis = session.get(Thesis, attempt.thesis_id)
            if thesis is None:
                raise _problem(404, ErrorCode.NOT_FOUND, "The thesis does not exist.")
            scope = dossier_oversight_scope(actor, thesis)
            if scope is None:
                raise _problem(403, ErrorCode.NOT_AUTHORIZED, "You cannot access this dossier.")
            return scope
        return None

    def _authorize(
        self,
        session: Session,
        actor: Actor,
        attempt: ThesisAttempt,
        version: SubmissionVersion,
    ) -> _DossierAuthorization:
        committee = active_committee_for_attempt(session, attempt.id)
        if committee is None:
            raise _problem(403, ErrorCode.NOT_AUTHORIZED, "You cannot access this dossier.")
        teacher = session.scalar(select(Teacher).where(Teacher.person_id == actor.user.person_id))
        if teacher is not None:
            member = session.scalar(
                select(CommitteeMember.id)
                .where(
                    CommitteeMember.committee_id == committee.id,
                    CommitteeMember.teacher_id == teacher.id,
                )
                .limit(1)
            )
            if member is not None:
                grant = session.scalar(
                    select(SubmissionAccessGrant).where(
                        SubmissionAccessGrant.attempt_id == attempt.id,
                        SubmissionAccessGrant.submission_version_id == version.id,
                        SubmissionAccessGrant.teacher_id == teacher.id,
                        SubmissionAccessGrant.revoked_at.is_(None),
                    )
                )
                if grant is not None:
                    return _DossierAuthorization(
                        committee=committee,
                        role_scope=SubmissionAccessRoleScope.CURRENT_COMMITTEE,
                        grant=grant,
                    )
        oversight_scope = self._oversight_scope(session, actor, attempt)
        if oversight_scope is not None:
            return _DossierAuthorization(
                committee=committee,
                role_scope=oversight_scope,
                grant=None,
            )
        raise _problem(403, ErrorCode.NOT_AUTHORIZED, "You cannot access this dossier.")

    def _projection(
        self,
        session: Session,
        attempt: ThesisAttempt,
        submission: Submission,
        version: SubmissionVersion,
        committee: Committee,
    ) -> DossierRead:
        thesis = session.get(Thesis, attempt.thesis_id)
        if thesis is None:
            raise _problem(404, ErrorCode.NOT_FOUND, "The thesis does not exist.")
        student = session.get(Student, attempt.student_id)
        student_display_name = student.person.display_name if student is not None else ""
        primary_degree = session.scalar(
            select(ThesisDegree).where(
                ThesisDegree.thesis_id == thesis.id,
                ThesisDegree.kind == ThesisDegreeKind.PRIMARY.value,
            )
        )
        if primary_degree is not None:
            primary_degree_code = primary_degree.code
            degree_level = DegreeLevel(primary_degree.level)
        else:
            raise _problem(404, ErrorCode.NOT_FOUND, "The thesis degree does not exist.")
        call = session.get(DefenceCall, attempt.call_id)
        term = session.get(Term, call.term_id) if call is not None else None
        if call is None or term is None:
            raise _problem(404, ErrorCode.NOT_FOUND, "The defence call does not exist.")

        members = committee_members(session, committee.id)
        teacher_ids = [member.teacher_id for member in members]
        teachers = (
            {
                teacher.id: teacher
                for teacher in session.scalars(
                    select(Teacher).where(Teacher.id.in_(teacher_ids))
                ).all()
            }
            if teacher_ids
            else {}
        )
        member_reads = [
            DossierCommitteeMemberRead(
                teacher_id=member.teacher_id,
                display_name=(
                    teachers[member.teacher_id].person.display_name
                    if member.teacher_id in teachers
                    else member.teacher_id
                ),
                role=CommitteeMemberRole(member.role),
            )
            for member in members
        ]
        member_reads.sort(key=lambda item: COMMITTEE_ROLES.index(item.role))

        appointment = session.scalar(
            select(DefenceAppointment)
            .where(
                DefenceAppointment.attempt_id == attempt.id,
                DefenceAppointment.state.in_(_ACTIVE_APPOINTMENT_STATES),
            )
            .order_by(DefenceAppointment.id)
            .limit(1)
        )
        appointment_read: DossierAppointmentRead | None = None
        if appointment is not None:
            slot = session.get(DefenceSlot, appointment.slot_id)
            room = session.get(Room, appointment.room_id)
            if slot is not None and room is not None:
                appointment_read = DossierAppointmentRead(
                    id=appointment.id,
                    state=DefenceAppointmentState(appointment.state),
                    slot_id=slot.id,
                    slot_date=slot.slot_date,
                    start_time=slot.start_time,
                    end_time=slot.end_time,
                    room_id=room.id,
                    room_code=room.code,
                    room_name=room.name,
                    confirmed_at=appointment.confirmed_at,
                )
        notice = review_lifecycle.get_frozen_private_notice(session, version.id)
        return DossierRead(
            attempt_id=attempt.id,
            thesis_id=thesis.id,
            thesis_title=thesis.title,
            student_id=attempt.student_id,
            student_display_name=student_display_name,
            primary_degree_code=primary_degree_code,
            degree_level=degree_level,
            credits=thesis.credits,
            call_id=call.id,
            call_code=call.code,
            call_name=call.name,
            call_kind=DefenceCallKind(call.kind),
            submission_deadline=call.submission_deadline,
            term_id=term.id,
            term_code=term.code,
            term_name=term.name,
            submission_id=submission.id,
            version=_version_read(
                session,
                version,
                title_context=FileTitleContext(
                    student_name=student_display_name,
                    thesis_title=thesis.title,
                    call_code=call.code,
                ),
            ),
            private_notice=(
                DossierPrivateNoticeRead(
                    content=notice.content,
                    frozen_at=notice.frozen_at,
                )
                if notice is not None and notice.frozen_at is not None
                else None
            ),
            committee=DossierCommitteeRead(id=committee.id, members=member_reads),
            appointment=appointment_read,
        )

    def get_dossier(
        self,
        actor: Actor,
        attempt_id: str,
        context: RequestContext,
    ) -> DossierRead:
        self._require_permission(actor, Permission.SUBMISSION_DOSSIER_READ)
        with self.database.write_session() as session:
            attempt = self._load_attempt(session, attempt_id)
            submission, version = self._load_submission_version(session, attempt)
            authorization = self._authorize(session, actor, attempt, version)
            read = self._projection(
                session,
                attempt,
                submission,
                version,
                authorization.committee,
            )
            grant_id = authorization.grant.id if authorization.grant is not None else None
            record_submission_access(
                session,
                actor_user_id=actor.user_id,
                attempt_id=attempt.id,
                submission_id=submission.id,
                submission_version_id=version.id,
                access_kind=SubmissionAccessKind.DOSSIER_VIEW,
                role_scope=authorization.role_scope,
                version_status=version.status,
                request_id=context.request_id,
                ip_address=context.ip_address,
                access_grant_id=grant_id,
            )
            record_audit(
                session,
                action="submission.dossier.viewed",
                entity_type="submission_version",
                entity_id=version.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "attempt_id": attempt.id,
                    "submission_id": submission.id,
                    "version_id": version.id,
                    "access_grant_id": grant_id,
                    "committee_id": authorization.committee.id,
                    "role_scope": authorization.role_scope.value,
                },
            )
            return read

    def get_dossier_for_appointment(
        self,
        actor: Actor,
        appointment_id: str,
        context: RequestContext,
    ) -> DossierRead:
        with self.database.read_session() as session:
            appointment = session.get(DefenceAppointment, appointment_id)
            if appointment is None:
                raise _problem(404, ErrorCode.NOT_FOUND, "The defence appointment does not exist.")
            attempt_id = appointment.attempt_id
        return self.get_dossier(actor, attempt_id, context)

    def _load_download_file(
        self,
        session: Session,
        version: SubmissionVersion,
        file_kind: SubmissionFileKind,
    ) -> FileObject:
        file_object = session.scalar(
            select(FileObject).where(
                FileObject.submission_version_id == version.id,
                FileObject.file_kind == file_kind.value,
            )
        )
        if file_object is None:
            raise _problem(404, ErrorCode.NOT_FOUND, "The dossier file does not exist.")
        return file_object

    def _check_storage(self, storage_key: str, expected_size: int) -> None:
        try:
            self.storage.check_object(
                storage_key,
                expected_size=expected_size,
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

    def download_file(
        self,
        actor: Actor,
        attempt_id: str,
        file_kind: SubmissionFileKind,
        context: RequestContext,
    ) -> DossierDownload:
        self._require_permission(actor, Permission.SUBMISSION_DOSSIER_DOWNLOAD)
        with self.database.read_session() as session:
            attempt = self._load_attempt(session, attempt_id)
            _submission, version = self._load_submission_version(session, attempt)
            authorization = self._authorize(session, actor, attempt, version)
            file_object = self._load_download_file(session, version, file_kind)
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
            version_id = version.id
            grant_id = authorization.grant.id if authorization.grant is not None else None
            role_scope = authorization.role_scope
        self._check_storage(storage_key, size_bytes)
        with self.database.write_session() as session:
            attempt = self._load_attempt(session, attempt_id)
            submission, version = self._load_submission_version(session, attempt)
            authorization = self._authorize(session, actor, attempt, version)
            file_object = self._load_download_file(session, version, file_kind)
            current_grant_id = authorization.grant.id if authorization.grant is not None else None
            if (
                file_object.id != file_object_id
                or version.id != version_id
                or current_grant_id != grant_id
                or authorization.role_scope != role_scope
            ):
                raise _problem(
                    409,
                    ErrorCode.STALE_VERSION,
                    "The dossier changed; refresh and try again.",
                )
            record_submission_access(
                session,
                actor_user_id=actor.user_id,
                attempt_id=attempt.id,
                submission_id=submission.id,
                submission_version_id=version.id,
                file_object_id=file_object.id,
                access_kind=SubmissionAccessKind.DOSSIER_FILE_DOWNLOAD,
                role_scope=authorization.role_scope,
                version_status=version.status,
                request_id=context.request_id,
                ip_address=context.ip_address,
                access_grant_id=current_grant_id,
            )
            record_audit(
                session,
                action="submission.dossier.file.downloaded",
                entity_type="file_object",
                entity_id=file_object.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "attempt_id": attempt.id,
                    "submission_id": submission.id,
                    "version_id": version.id,
                    "version_status": version.status,
                    "file_kind": file_kind.value,
                    "file_object_id": file_object.id,
                    "access_grant_id": current_grant_id,
                    "role_scope": authorization.role_scope.value,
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
        return DossierDownload(
            handle=handle,
            filename=filename,
            media_type=media_type,
            size_bytes=size_bytes,
            sha256=sha256,
            role_scope=role_scope.value,
            file_object_id=file_object_id,
            access_grant_id=grant_id,
        )

    def download_file_for_appointment(
        self,
        actor: Actor,
        appointment_id: str,
        file_kind: SubmissionFileKind,
        context: RequestContext,
    ) -> DossierDownload:
        with self.database.read_session() as session:
            appointment = session.get(DefenceAppointment, appointment_id)
            if appointment is None:
                raise _problem(404, ErrorCode.NOT_FOUND, "The defence appointment does not exist.")
            attempt_id = appointment.attempt_id
        return self.download_file(actor, attempt_id, file_kind, context)

    def list_access_log(
        self,
        actor: Actor,
        version_id: str,
        *,
        access_kind: SubmissionAccessKind | None,
        role_scope: SubmissionAccessRoleScope | None,
        limit: int,
        offset: int,
        context: RequestContext,
    ) -> SubmissionAccessLogList:
        self._require_permission(actor, Permission.SUBMISSION_ACCESS_LOG_READ)
        with self.database.read_session() as session:
            version = session.get(SubmissionVersion, version_id)
            if version is None:
                raise _problem(404, ErrorCode.NOT_FOUND, "The submission version does not exist.")
            filters = [SubmissionAccessLog.submission_version_id == version_id]
            if access_kind is not None:
                filters.append(SubmissionAccessLog.access_kind == access_kind.value)
            if role_scope is not None:
                filters.append(SubmissionAccessLog.role_scope == role_scope.value)
            total = int(
                session.scalar(
                    select(func.count()).select_from(SubmissionAccessLog).where(*filters)
                )
                or 0
            )
            rows = list(
                session.scalars(
                    select(SubmissionAccessLog)
                    .where(*filters)
                    .order_by(
                        SubmissionAccessLog.occurred_at.desc(),
                        SubmissionAccessLog.id.desc(),
                    )
                    .limit(limit)
                    .offset(offset)
                ).all()
            )
            file_ids = {row.file_object_id for row in rows if row.file_object_id is not None}
            files = (
                {
                    file.id: file
                    for file in session.scalars(
                        select(FileObject).where(FileObject.id.in_(file_ids))
                    ).all()
                }
                if file_ids
                else {}
            )
            title_context = load_file_title_context(session, version_id) if files else None
            actor_ids = {row.actor_user_id for row in rows if row.actor_user_id is not None}
            actor_names: dict[str, str] = {}
            if actor_ids:
                actor_rows = session.execute(
                    select(User.id, Person.first_name, Person.last_name)
                    .join(Person, Person.id == User.person_id)
                    .where(User.id.in_(actor_ids))
                ).all()
                actor_names = {
                    str(user_id): f"{first_name} {last_name}".strip()
                    for user_id, first_name, last_name in actor_rows
                }
            items = []
            for row in rows:
                file_row = files.get(row.file_object_id) if row.file_object_id else None
                items.append(
                    SubmissionAccessLogRead(
                        id=row.id,
                        occurred_at=row.occurred_at,
                        actor_user_id=row.actor_user_id,
                        actor_display_name=actor_names.get(row.actor_user_id)
                        if row.actor_user_id
                        else None,
                        access_kind=SubmissionAccessKind(row.access_kind),
                        role_scope=SubmissionAccessRoleScope(row.role_scope),
                        version_status=SubmissionVersionStatus(row.version_status),
                        file_object_id=row.file_object_id,
                        file_kind=(
                            SubmissionFileKind(file_row.file_kind) if file_row is not None else None
                        ),
                        original_filename=(
                            file_row.original_filename if file_row is not None else None
                        ),
                        display_filename=(
                            build_display_filename(
                                title_context,
                                version_number=version.version_number,
                                file_kind=SubmissionFileKind(file_row.file_kind),
                                original_filename=file_row.original_filename,
                            )
                            if file_row is not None and title_context is not None
                            else None
                        ),
                        access_grant_id=row.access_grant_id,
                        request_id=row.request_id,
                        ip_address=row.ip_address,
                    )
                )
            result = SubmissionAccessLogList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )
        with self.database.write_session() as session:
            record_audit(
                session,
                action="submission.access_log.viewed",
                entity_type="submission_version",
                entity_id=version_id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "version_id": version_id,
                    "access_kind": access_kind.value if access_kind is not None else None,
                    "role_scope": role_scope.value if role_scope is not None else None,
                    "limit": limit,
                    "offset": offset,
                },
            )
        return result


__all__ = [
    "DossierDownload",
    "DossierService",
    "content_disposition",
]
