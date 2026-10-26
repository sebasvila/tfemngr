"""Application services for student, teacher, and external-person records."""

from __future__ import annotations

from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.roles import Permission
from backend.modules.identity.service import Actor, RequestContext
from backend.modules.people import repository
from backend.modules.people.models import ExternalPerson, Student, Teacher
from backend.modules.people.schemas import (
    ExternalPersonCreate,
    ExternalPersonList,
    ExternalPersonRead,
    StudentCreate,
    StudentList,
    StudentRead,
    TeacherCreate,
    TeacherList,
    TeacherRead,
)
from backend.modules.reference import repository as reference_repository
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.shared.domain import RecordStatus
from backend.shared.time import utc_now


def _conflict(detail: str) -> ProblemException:
    return ProblemException(status_code=409, code=ErrorCode.CONFLICT, detail=detail)


def _not_found(detail: str) -> ProblemException:
    return ProblemException(status_code=404, code=ErrorCode.NOT_FOUND, detail=detail)


def _stale() -> ProblemException:
    return ProblemException(
        status_code=409,
        code=ErrorCode.STALE_VERSION,
        detail="This record changed since it was loaded. Refresh and try again.",
    )


def _validation(field: str, message: str) -> ProblemException:
    return ProblemException(
        status_code=422,
        code=ErrorCode.VALIDATION_ERROR,
        detail="One or more people fields are invalid.",
        errors=[ProblemFieldError(field=field, message=message)],
    )


def _forbidden() -> ProblemException:
    return ProblemException(
        status_code=403,
        code=ErrorCode.NOT_AUTHORIZED,
        detail="You do not have permission to perform this action.",
    )


def _clean_text(value: str, field: str = "name") -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise _validation(field, "This field is required.")
    return cleaned


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _clean_identifier(value: str, field: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise _validation(field, "This field is required.")
    return cleaned


def _email(value: str) -> str:
    cleaned = value.strip().lower()
    if not cleaned:
        raise _validation("email", "This field is required.")
    return cleaned


def _require_change(changes: dict[str, Any], name: str) -> None:
    if name in changes and changes[name] is None:
        raise _validation(name, "This field is required and cannot be cleared.")


def _status_value(value: RecordStatus | str) -> str:
    return RecordStatus(value).value


def _unique_ids(values: list[str]) -> list[str]:
    return sorted(set(values))


def _teacher_read(
    value: Teacher,
    *,
    area_ids: list[str],
    degree_ids: list[str],
) -> TeacherRead:
    return TeacherRead(
        id=value.id,
        user_id=value.user_id,
        first_name=value.first_name,
        last_name=value.last_name,
        email=value.email,
        full_time=value.full_time,
        area_ids=area_ids,
        degree_ids=degree_ids,
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _student_read(value: Student) -> StudentRead:
    return StudentRead(
        id=value.id,
        user_id=value.user_id,
        first_name=value.first_name,
        last_name=value.last_name,
        email=value.email,
        id_card_number=value.id_card_number,
        registrar_reference=value.registrar_reference,
        degree_id=value.degree_id,
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _external_person_read(value: ExternalPerson) -> ExternalPersonRead:
    return ExternalPersonRead(
        id=value.id,
        first_name=value.first_name,
        last_name=value.last_name,
        email=value.email,
        organisation=value.organisation,
        notes=value.notes,
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _teacher_snapshot(
    value: Teacher,
    *,
    area_ids: list[str],
    degree_ids: list[str],
) -> dict[str, Any]:
    return {
        "user_id": value.user_id,
        "first_name": value.first_name,
        "last_name": value.last_name,
        "email": value.email,
        "full_time": value.full_time,
        "area_ids": sorted(area_ids),
        "degree_ids": sorted(degree_ids),
        "status": value.status,
        "version": value.version,
    }


def _student_snapshot(value: Student) -> dict[str, Any]:
    return {
        "user_id": value.user_id,
        "first_name": value.first_name,
        "last_name": value.last_name,
        "email": value.email,
        "id_card_number": value.id_card_number,
        "registrar_reference": value.registrar_reference,
        "degree_id": value.degree_id,
        "status": value.status,
        "version": value.version,
    }


def _external_person_snapshot(value: ExternalPerson) -> dict[str, Any]:
    return {
        "first_name": value.first_name,
        "last_name": value.last_name,
        "email": value.email,
        "organisation": value.organisation,
        "notes": value.notes,
        "status": value.status,
        "version": value.version,
    }


def _validate_areas(
    db_session: Session,
    area_ids: list[str],
) -> list[str]:
    unique = _unique_ids(area_ids)
    for area_id in unique:
        area = reference_repository.get_knowledge_area(db_session, area_id)
        if area is None:
            raise _validation("area_ids", "One or more knowledge areas do not exist.")
        if area.status != RecordStatus.ACTIVE.value:
            raise _validation("area_ids", f"Knowledge area {area.code} is disabled.")
    return unique


def _validate_degrees(
    db_session: Session,
    degree_ids: list[str],
) -> list[str]:
    unique = _unique_ids(degree_ids)
    for degree_id in unique:
        degree = reference_repository.get_degree(db_session, degree_id)
        if degree is None:
            raise _validation("degree_ids", "One or more degrees do not exist.")
        if degree.status != RecordStatus.ACTIVE.value:
            raise _validation("degree_ids", f"Degree {degree.code} is disabled.")
    return unique


def _validate_degree(
    db_session: Session,
    degree_id: str,
) -> None:
    degree = reference_repository.get_degree(db_session, degree_id)
    if degree is None:
        raise _validation("degree_id", "The degree does not exist.")
    if degree.status != RecordStatus.ACTIVE.value:
        raise _validation("degree_id", f"Degree {degree.code} is disabled.")


def _validate_user_link(
    db_session: Session,
    *,
    user_id: str | None,
    email: str,
    exclude_student_id: str | None = None,
    exclude_teacher_id: str | None = None,
) -> None:
    if user_id is None:
        return
    user = identity_repository.get_user(db_session, user_id)
    if user is None:
        raise _validation("user_id", "The linked account does not exist.")
    if user.status == "DISABLED":
        raise _validation("user_id", "A disabled account cannot be linked to a person.")
    if user.email != email:
        raise _validation(
            "user_id",
            "The profile email must match the linked account email.",
        )
    if repository.linked_profile_exists(
        db_session,
        user_id=user_id,
        exclude_student_id=exclude_student_id,
        exclude_teacher_id=exclude_teacher_id,
    ):
        raise _conflict("This account is already linked to another person record.")


def _ensure_profile_email_available(
    db_session: Session,
    *,
    email: str,
    exclude_student_id: str | None = None,
    exclude_teacher_id: str | None = None,
) -> None:
    student = repository.get_student_by_email(db_session, email)
    if student is not None and student.id != exclude_student_id:
        raise _conflict("A student with this email address already exists.")
    teacher = repository.get_teacher_by_email(db_session, email)
    if teacher is not None and teacher.id != exclude_teacher_id:
        raise _conflict("A teacher with this email address already exists.")


class PeopleService:
    """Manage people records without a generic delete operation."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def _require(self, actor: Actor, permission: Permission) -> None:
        if not actor.has(permission):
            raise _forbidden()

    # Teachers -----------------------------------------------------------

    def list_teachers(
        self,
        actor: Actor,
        *,
        search: str | None,
        status: RecordStatus | None,
        area_id: str | None,
        degree_id: str | None,
        limit: int,
        offset: int,
    ) -> TeacherList:
        self._require(actor, Permission.PEOPLE_READ)
        with self.database.read_session() as db_session:
            rows, total = repository.list_teachers(
                db_session,
                search=search,
                status=status,
                area_id=area_id,
                degree_id=degree_id,
                limit=limit,
                offset=offset,
            )
            teacher_ids = [row.id for row in rows]
            area_map = repository.area_ids_for_teachers(db_session, teacher_ids)
            degree_map = repository.degree_ids_for_teachers(db_session, teacher_ids)
            return TeacherList(
                items=[
                    _teacher_read(
                        row,
                        area_ids=area_map.get(row.id, []),
                        degree_ids=degree_map.get(row.id, []),
                    )
                    for row in rows
                ],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_teacher(self, actor: Actor, teacher_id: str) -> TeacherRead:
        self._require(actor, Permission.PEOPLE_READ)
        with self.database.read_session() as db_session:
            row = repository.get_teacher(db_session, teacher_id)
            if row is None:
                raise _not_found("The teacher does not exist.")
            area_map = repository.area_ids_for_teachers(db_session, [row.id])
            degree_map = repository.degree_ids_for_teachers(db_session, [row.id])
            return _teacher_read(
                row,
                area_ids=area_map.get(row.id, []),
                degree_ids=degree_map.get(row.id, []),
            )

    def create_teacher(
        self,
        actor: Actor,
        payload: TeacherCreate,
        context: RequestContext,
    ) -> TeacherRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        email = _email(str(payload.email))
        try:
            with self.database.write_session() as db_session:
                _ensure_profile_email_available(db_session, email=email)
                area_ids = _validate_areas(db_session, payload.area_ids)
                degree_ids = _validate_degrees(db_session, payload.degree_ids)
                _validate_user_link(
                    db_session,
                    user_id=payload.user_id,
                    email=email,
                )
                row = Teacher(
                    user_id=payload.user_id,
                    first_name=_clean_text(payload.first_name),
                    last_name=_clean_text(payload.last_name),
                    email=email,
                    full_time=payload.full_time,
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                repository.set_teacher_areas(db_session, teacher_id=row.id, area_ids=area_ids)
                repository.set_teacher_degrees(
                    db_session,
                    teacher_id=row.id,
                    degree_ids=degree_ids,
                )
                db_session.flush()
                record_audit(
                    db_session,
                    action="people.teacher.created",
                    entity_type="teacher",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after=_teacher_snapshot(
                        row,
                        area_ids=area_ids,
                        degree_ids=degree_ids,
                    ),
                )
                return _teacher_read(row, area_ids=area_ids, degree_ids=degree_ids)
        except IntegrityError as exc:
            raise _conflict("A teacher with this email address already exists.") from exc

    def update_teacher(
        self,
        actor: Actor,
        *,
        teacher_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> TeacherRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        try:
            with self.database.write_session() as db_session:
                row = repository.get_teacher(db_session, teacher_id)
                if row is None:
                    raise _not_found("The teacher does not exist.")
                if row.version != version:
                    raise _stale()
                for field in ("first_name", "last_name", "email", "full_time", "status"):
                    _require_change(changes, field)

                current_area_map = repository.area_ids_for_teachers(db_session, [row.id])
                current_degree_map = repository.degree_ids_for_teachers(db_session, [row.id])
                current_area_ids = current_area_map.get(row.id, [])
                current_degree_ids = current_degree_map.get(row.id, [])

                email = _email(str(changes["email"])) if "email" in changes else row.email
                if "email" in changes:
                    _ensure_profile_email_available(
                        db_session,
                        email=email,
                        exclude_teacher_id=row.id,
                    )
                area_ids = current_area_ids
                if "area_ids" in changes:
                    area_ids = _validate_areas(db_session, changes["area_ids"] or [])
                degree_ids = current_degree_ids
                if "degree_ids" in changes:
                    degree_ids = _validate_degrees(db_session, changes["degree_ids"] or [])
                linked_user_id = changes.get("user_id", row.user_id)
                if "user_id" in changes or "email" in changes:
                    _validate_user_link(
                        db_session,
                        user_id=linked_user_id,
                        email=email,
                        exclude_teacher_id=row.id,
                    )

                before = _teacher_snapshot(
                    row,
                    area_ids=current_area_ids,
                    degree_ids=current_degree_ids,
                )
                if "first_name" in changes:
                    row.first_name = _clean_text(changes["first_name"])
                if "last_name" in changes:
                    row.last_name = _clean_text(changes["last_name"])
                row.email = email
                if "full_time" in changes:
                    row.full_time = bool(changes["full_time"])
                if "user_id" in changes:
                    row.user_id = linked_user_id
                if "status" in changes:
                    row.status = _status_value(changes["status"])
                if "area_ids" in changes:
                    repository.set_teacher_areas(
                        db_session,
                        teacher_id=row.id,
                        area_ids=area_ids,
                    )
                if "degree_ids" in changes:
                    repository.set_teacher_degrees(
                        db_session,
                        teacher_id=row.id,
                        degree_ids=degree_ids,
                    )
                row.updated_at = utc_now()
                db_session.flush()
                record_audit(
                    db_session,
                    action="people.teacher.updated",
                    entity_type="teacher",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after=_teacher_snapshot(
                        row,
                        area_ids=area_ids,
                        degree_ids=degree_ids,
                    ),
                )
                return _teacher_read(row, area_ids=area_ids, degree_ids=degree_ids)
        except IntegrityError as exc:
            raise _conflict("A teacher with this email address already exists.") from exc

    # Students -----------------------------------------------------------

    def list_students(
        self,
        actor: Actor,
        *,
        search: str | None,
        status: RecordStatus | None,
        degree_id: str | None,
        limit: int,
        offset: int,
    ) -> StudentList:
        self._require(actor, Permission.PEOPLE_READ)
        with self.database.read_session() as db_session:
            rows, total = repository.list_students(
                db_session,
                search=search,
                status=status,
                degree_id=degree_id,
                limit=limit,
                offset=offset,
            )
            return StudentList(
                items=[_student_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_student(self, actor: Actor, student_id: str) -> StudentRead:
        self._require(actor, Permission.PEOPLE_READ)
        with self.database.read_session() as db_session:
            row = repository.get_student(db_session, student_id)
            if row is None:
                raise _not_found("The student does not exist.")
            return _student_read(row)

    def create_student(
        self,
        actor: Actor,
        payload: StudentCreate,
        context: RequestContext,
    ) -> StudentRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        email = _email(str(payload.email))
        try:
            with self.database.write_session() as db_session:
                _ensure_profile_email_available(db_session, email=email)
                _validate_degree(db_session, payload.degree_id)
                if repository.get_student_by_id_card(
                    db_session,
                    payload.id_card_number.strip(),
                ):
                    raise _conflict("A student with this ID-card number already exists.")
                if repository.get_student_by_registrar_reference(
                    db_session,
                    payload.registrar_reference.strip(),
                ):
                    raise _conflict("A student with this registrar reference already exists.")
                _validate_user_link(
                    db_session,
                    user_id=payload.user_id,
                    email=email,
                )
                row = Student(
                    user_id=payload.user_id,
                    first_name=_clean_text(payload.first_name),
                    last_name=_clean_text(payload.last_name),
                    email=email,
                    id_card_number=_clean_identifier(payload.id_card_number, "id_card_number"),
                    registrar_reference=_clean_identifier(
                        payload.registrar_reference,
                        "registrar_reference",
                    ),
                    degree_id=payload.degree_id,
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                record_audit(
                    db_session,
                    action="people.student.created",
                    entity_type="student",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after=_student_snapshot(row),
                )
                return _student_read(row)
        except IntegrityError as exc:
            raise _conflict("A student with the same email or identifier already exists.") from exc

    def update_student(
        self,
        actor: Actor,
        *,
        student_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> StudentRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        try:
            with self.database.write_session() as db_session:
                row = repository.get_student(db_session, student_id)
                if row is None:
                    raise _not_found("The student does not exist.")
                if row.version != version:
                    raise _stale()
                for field in (
                    "first_name",
                    "last_name",
                    "email",
                    "id_card_number",
                    "registrar_reference",
                    "degree_id",
                    "status",
                ):
                    _require_change(changes, field)
                email = _email(str(changes["email"])) if "email" in changes else row.email
                if "email" in changes:
                    _ensure_profile_email_available(
                        db_session,
                        email=email,
                        exclude_student_id=row.id,
                    )
                id_card_number = (
                    _clean_identifier(str(changes["id_card_number"]), "id_card_number")
                    if "id_card_number" in changes
                    else row.id_card_number
                )
                if "id_card_number" in changes:
                    existing = repository.get_student_by_id_card(db_session, id_card_number)
                    if existing is not None and existing.id != row.id:
                        raise _conflict("A student with this ID-card number already exists.")
                registrar_reference = (
                    _clean_identifier(str(changes["registrar_reference"]), "registrar_reference")
                    if "registrar_reference" in changes
                    else row.registrar_reference
                )
                if "registrar_reference" in changes:
                    existing = repository.get_student_by_registrar_reference(
                        db_session,
                        registrar_reference,
                    )
                    if existing is not None and existing.id != row.id:
                        raise _conflict("A student with this registrar reference already exists.")
                degree_id = changes.get("degree_id", row.degree_id)
                if "degree_id" in changes:
                    _validate_degree(db_session, degree_id)
                linked_user_id = changes.get("user_id", row.user_id)
                if "user_id" in changes or "email" in changes:
                    _validate_user_link(
                        db_session,
                        user_id=linked_user_id,
                        email=email,
                        exclude_student_id=row.id,
                    )

                before = _student_snapshot(row)
                if "first_name" in changes:
                    row.first_name = _clean_text(changes["first_name"])
                if "last_name" in changes:
                    row.last_name = _clean_text(changes["last_name"])
                row.email = email
                row.id_card_number = id_card_number
                row.registrar_reference = registrar_reference
                row.degree_id = degree_id
                if "user_id" in changes:
                    row.user_id = linked_user_id
                if "status" in changes:
                    row.status = _status_value(changes["status"])
                row.updated_at = utc_now()
                db_session.flush()
                record_audit(
                    db_session,
                    action="people.student.updated",
                    entity_type="student",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after=_student_snapshot(row),
                )
                return _student_read(row)
        except IntegrityError as exc:
            raise _conflict("A student with the same email or identifier already exists.") from exc

    # External persons ---------------------------------------------------

    def list_external_persons(
        self,
        actor: Actor,
        *,
        search: str | None,
        status: RecordStatus | None,
        limit: int,
        offset: int,
    ) -> ExternalPersonList:
        self._require(actor, Permission.PEOPLE_READ)
        with self.database.read_session() as db_session:
            rows, total = repository.list_external_persons(
                db_session,
                search=search,
                status=status,
                limit=limit,
                offset=offset,
            )
            return ExternalPersonList(
                items=[_external_person_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_external_person(self, actor: Actor, person_id: str) -> ExternalPersonRead:
        self._require(actor, Permission.PEOPLE_READ)
        with self.database.read_session() as db_session:
            row = repository.get_external_person(db_session, person_id)
            if row is None:
                raise _not_found("The external person does not exist.")
            return _external_person_read(row)

    def create_external_person(
        self,
        actor: Actor,
        payload: ExternalPersonCreate,
        context: RequestContext,
    ) -> ExternalPersonRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        with self.database.write_session() as db_session:
            row = ExternalPerson(
                first_name=_clean_text(payload.first_name),
                last_name=_clean_text(payload.last_name),
                email=_email(str(payload.email)) if payload.email else None,
                organisation=_clean_optional(payload.organisation),
                notes=_clean_optional(payload.notes),
                status=_status_value(payload.status),
            )
            db_session.add(row)
            db_session.flush()
            record_audit(
                db_session,
                action="people.external_person.created",
                entity_type="external_person",
                entity_id=row.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after=_external_person_snapshot(row),
            )
            return _external_person_read(row)

    def update_external_person(
        self,
        actor: Actor,
        *,
        person_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> ExternalPersonRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        with self.database.write_session() as db_session:
            row = repository.get_external_person(db_session, person_id)
            if row is None:
                raise _not_found("The external person does not exist.")
            if row.version != version:
                raise _stale()
            for field in ("first_name", "last_name", "status"):
                _require_change(changes, field)
            before = _external_person_snapshot(row)
            if "first_name" in changes:
                row.first_name = _clean_text(changes["first_name"])
            if "last_name" in changes:
                row.last_name = _clean_text(changes["last_name"])
            if "email" in changes:
                row.email = _email(str(changes["email"])) if changes["email"] else None
            if "organisation" in changes:
                row.organisation = _clean_optional(changes["organisation"])
            if "notes" in changes:
                row.notes = _clean_optional(changes["notes"])
            if "status" in changes:
                row.status = _status_value(changes["status"])
            row.updated_at = utc_now()
            db_session.flush()
            record_audit(
                db_session,
                action="people.external_person.updated",
                entity_type="external_person",
                entity_id=row.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after=_external_person_snapshot(row),
            )
            return _external_person_read(row)
