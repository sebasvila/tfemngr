"""Application services for canonical people and their academic profiles."""

from __future__ import annotations

from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.provisioning import provision_person_account
from backend.modules.identity.roles import Permission, Role
from backend.modules.identity.service import Actor, RequestContext
from backend.modules.people import repository
from backend.modules.people.models import ExternalPerson, Person, Student, Teacher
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


def _person_fields(person: Person) -> dict[str, Any]:
    return {
        "person_id": person.id,
        "first_name": person.first_name,
        "last_name": person.last_name,
        "email": person.email,
        "id_card_number": person.id_card_number,
    }


def _account_id(person: Person) -> str | None:
    return person.account.id if person.account is not None else None


def _teacher_read(
    value: Teacher,
    *,
    area_ids: list[str],
    degree_ids: list[str],
) -> TeacherRead:
    return TeacherRead(
        id=value.id,
        **_person_fields(value.person),
        user_id=_account_id(value.person),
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
        **_person_fields(value.person),
        user_id=_account_id(value.person),
        registrar_user_id=value.registrar_user_id,
        degree_id=value.degree_id,
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _external_person_read(value: ExternalPerson) -> ExternalPersonRead:
    return ExternalPersonRead(
        id=value.id,
        **_person_fields(value.person),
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
        **_person_fields(value.person),
        "user_id": _account_id(value.person),
        "full_time": value.full_time,
        "area_ids": sorted(area_ids),
        "degree_ids": sorted(degree_ids),
        "status": value.status,
        "version": value.version,
    }


def _student_snapshot(value: Student) -> dict[str, Any]:
    return {
        **_person_fields(value.person),
        "user_id": _account_id(value.person),
        "registrar_user_id": value.registrar_user_id,
        "degree_id": value.degree_id,
        "status": value.status,
        "version": value.version,
    }


def _external_person_snapshot(value: ExternalPerson) -> dict[str, Any]:
    return {
        **_person_fields(value.person),
        "organisation": value.organisation,
        "notes": value.notes,
        "status": value.status,
        "version": value.version,
    }


def _validate_areas(db_session: Session, area_ids: list[str]) -> list[str]:
    unique = _unique_ids(area_ids)
    for area_id in unique:
        area = reference_repository.get_knowledge_area(db_session, area_id)
        if area is None:
            raise _validation("area_ids", "One or more knowledge areas do not exist.")
        if area.status != RecordStatus.ACTIVE.value:
            raise _validation("area_ids", f"Knowledge area {area.code} is disabled.")
    return unique


def _validate_degrees(db_session: Session, degree_ids: list[str]) -> list[str]:
    unique = _unique_ids(degree_ids)
    for degree_id in unique:
        degree = reference_repository.get_degree(db_session, degree_id)
        if degree is None:
            raise _validation("degree_ids", "One or more degrees do not exist.")
        if degree.status != RecordStatus.ACTIVE.value:
            raise _validation("degree_ids", f"Degree {degree.code} is disabled.")
    return unique


def _validate_degree(db_session: Session, degree_id: str) -> None:
    degree = reference_repository.get_degree(db_session, degree_id)
    if degree is None:
        raise _validation("degree_id", "The degree does not exist.")
    if degree.status != RecordStatus.ACTIVE.value:
        raise _validation("degree_id", f"Degree {degree.code} is disabled.")


def _ensure_email_available(
    db_session: Session,
    *,
    email: str,
    person_id: str | None = None,
) -> None:
    person = repository.get_person_by_email(db_session, email)
    if person is not None and person.id != person_id:
        raise _conflict("A person with this email address already exists.")


def _resolve_person(
    db_session: Session,
    *,
    user_id: str | None,
    first_name: str,
    last_name: str,
    email: str,
    id_card_number: str | None,
) -> Person:
    """Resolve the account person or the matching onboarding person.

    A profile may be created before the account exists. Later account creation
    attaches to the same person by email; this helper prevents a second person
    from being created when an account person already exists.
    """

    clean_first = _clean_text(first_name, "first_name")
    clean_last = _clean_text(last_name, "last_name")
    clean_card = _clean_optional(id_card_number)

    if user_id is not None:
        user = identity_repository.get_user(db_session, user_id)
        if user is None:
            raise _validation("user_id", "The linked account does not exist.")
        if user.status == "DISABLED":
            raise _validation("user_id", "A disabled account cannot be linked to a person.")
        person = user.person
        if person.email != email:
            raise _validation("user_id", "The profile email must match the linked account email.")
        if clean_card and person.id_card_number and person.id_card_number != clean_card:
            raise _validation("id_card_number", "The profile ID card must match the account.")
        person.first_name = clean_first
        person.last_name = clean_last
        if clean_card is not None:
            person.id_card_number = clean_card
        return person

    onboarding_person = repository.get_person_by_email(db_session, email)
    if onboarding_person is None:
        onboarding_person = Person(
            first_name=clean_first,
            last_name=clean_last,
            email=email,
            id_card_number=clean_card,
        )
        db_session.add(onboarding_person)
        db_session.flush()
        return onboarding_person

    # Existing onboarding person: refresh the supplied identity fields.
    onboarding_person.first_name = clean_first
    onboarding_person.last_name = clean_last
    if clean_card is not None:
        onboarding_person.id_card_number = clean_card
    return onboarding_person


def permission_is_external_with_account(person: Person) -> bool:
    """Return whether an external-person profile improperly has an account."""

    return person.account is not None and person.external_person is not None


def _ensure_profile_free(
    person: Person,
    *,
    profile: str,
) -> None:
    if profile == "student" and person.student is not None:
        raise _conflict("This person already has a student profile.")
    if profile == "teacher" and person.teacher is not None:
        raise _conflict("This person already has a teacher profile.")
    if profile == "external" and person.external_person is not None:
        raise _conflict("This person already has an external-person profile.")


class PeopleService:
    """Manage people records without a generic delete operation."""

    def __init__(self, database: Database, settings: Settings) -> None:
        self.database = database
        self.settings = settings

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
                area_ids = _validate_areas(db_session, payload.area_ids)
                degree_ids = _validate_degrees(db_session, payload.degree_ids)
                person = _resolve_person(
                    db_session,
                    user_id=payload.user_id,
                    first_name=payload.first_name,
                    last_name=payload.last_name,
                    email=email,
                    id_card_number=payload.id_card_number,
                )
                _ensure_profile_free(person, profile="teacher")
                row = Teacher(
                    person_id=person.id,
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
                try:
                    provision_person_account(
                        db_session,
                        person=person,
                        settings=self.settings,
                        grants={Role.TEACHER: set()},
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                    )
                except ValueError as exc:
                    raise _conflict(str(exc)) from exc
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
            raise _conflict("A person with this email address already exists.") from exc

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
                person = row.person
                email = _email(str(changes["email"])) if "email" in changes else str(person.email)
                if "email" in changes:
                    _ensure_email_available(db_session, email=email, person_id=person.id)
                area_ids = current_area_ids
                if "area_ids" in changes:
                    area_ids = _validate_areas(db_session, changes["area_ids"] or [])
                degree_ids = current_degree_ids
                if "degree_ids" in changes:
                    degree_ids = _validate_degrees(db_session, changes["degree_ids"] or [])

                if "user_id" in changes and changes["user_id"] is not None:
                    linked_user = identity_repository.get_user(db_session, changes["user_id"])
                    if linked_user is None:
                        raise _validation("user_id", "The linked account does not exist.")
                    if linked_user.person.email != email:
                        raise _validation(
                            "user_id",
                            "The profile email must match the linked account email.",
                        )
                    if linked_user.person.id != person.id:
                        _ensure_profile_free(linked_user.person, profile="teacher")
                        row.person_id = linked_user.person.id
                        person = linked_user.person

                before = _teacher_snapshot(
                    row,
                    area_ids=current_area_ids,
                    degree_ids=current_degree_ids,
                )
                if "first_name" in changes:
                    person.first_name = _clean_text(changes["first_name"], "first_name")
                if "last_name" in changes:
                    person.last_name = _clean_text(changes["last_name"], "last_name")
                if email != person.email:
                    person.email = email
                if "id_card_number" in changes:
                    person.id_card_number = _clean_optional(changes["id_card_number"])
                if "full_time" in changes:
                    row.full_time = bool(changes["full_time"])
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
                person.updated_at = utc_now()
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
            raise _conflict("A person with this email address already exists.") from exc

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
                _validate_degree(db_session, payload.degree_id)
                registrar = _clean_identifier(payload.registrar_user_id, "registrar_user_id")
                if repository.get_student_by_registrar_user_id(db_session, registrar):
                    raise _conflict("A student with this registrar user ID already exists.")
                person = _resolve_person(
                    db_session,
                    user_id=payload.user_id,
                    first_name=payload.first_name,
                    last_name=payload.last_name,
                    email=email,
                    id_card_number=payload.id_card_number,
                )
                _ensure_profile_free(person, profile="student")
                row = Student(
                    person_id=person.id,
                    registrar_user_id=registrar,
                    degree_id=payload.degree_id,
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                try:
                    provision_person_account(
                        db_session,
                        person=person,
                        settings=self.settings,
                        grants={Role.STUDENT: set()},
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                    )
                except ValueError as exc:
                    raise _conflict(str(exc)) from exc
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
            raise _conflict("A person or student with the same identifier already exists.") from exc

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
                    "registrar_user_id",
                    "degree_id",
                    "status",
                ):
                    _require_change(changes, field)
                person = row.person
                email = _email(str(changes["email"])) if "email" in changes else str(person.email)
                if "email" in changes:
                    _ensure_email_available(db_session, email=email, person_id=person.id)
                registrar = (
                    _clean_identifier(
                        str(changes["registrar_user_id"]),
                        "registrar_user_id",
                    )
                    if "registrar_user_id" in changes
                    else row.registrar_user_id
                )
                if "registrar_user_id" in changes:
                    existing = repository.get_student_by_registrar_user_id(db_session, registrar)
                    if existing is not None and existing.id != row.id:
                        raise _conflict("A student with this registrar user ID already exists.")
                degree_id = changes.get("degree_id", row.degree_id)
                if "degree_id" in changes:
                    _validate_degree(db_session, degree_id)
                if "user_id" in changes and changes["user_id"] is not None:
                    linked_user = identity_repository.get_user(db_session, changes["user_id"])
                    if linked_user is None:
                        raise _validation("user_id", "The linked account does not exist.")
                    if linked_user.person.email != email:
                        raise _validation(
                            "user_id",
                            "The profile email must match the linked account email.",
                        )
                    if linked_user.person.id != person.id:
                        _ensure_profile_free(linked_user.person, profile="student")
                        row.person_id = linked_user.person.id
                        person = linked_user.person

                before = _student_snapshot(row)
                if "first_name" in changes:
                    person.first_name = _clean_text(changes["first_name"], "first_name")
                if "last_name" in changes:
                    person.last_name = _clean_text(changes["last_name"], "last_name")
                if email != person.email:
                    person.email = email
                if "id_card_number" in changes:
                    person.id_card_number = _clean_optional(changes["id_card_number"])
                row.registrar_user_id = registrar
                row.degree_id = degree_id
                if "status" in changes:
                    row.status = _status_value(changes["status"])
                person.updated_at = utc_now()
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
            raise _conflict("A person or student with the same identifier already exists.") from exc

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
        try:
            with self.database.write_session() as db_session:
                email = _email(str(payload.email)) if payload.email else None
                if email:
                    _ensure_email_available(db_session, email=email)
                person = (
                    _resolve_person(
                        db_session,
                        user_id=None,
                        first_name=payload.first_name,
                        last_name=payload.last_name,
                        email=email,
                        id_card_number=payload.id_card_number,
                    )
                    if email
                    else Person(
                        first_name=_clean_text(payload.first_name, "first_name"),
                        last_name=_clean_text(payload.last_name, "last_name"),
                        email=None,
                        id_card_number=_clean_optional(payload.id_card_number),
                    )
                )
                if email is None:
                    db_session.add(person)
                    db_session.flush()
                if person.account is not None:
                    raise _conflict("An external person cannot be linked to an account.")
                _ensure_profile_free(person, profile="external")
                row = ExternalPerson(
                    person_id=person.id,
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
        except IntegrityError as exc:
            raise _conflict("A person with this email address already exists.") from exc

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
        try:
            with self.database.write_session() as db_session:
                row = repository.get_external_person(db_session, person_id)
                if row is None:
                    raise _not_found("The external person does not exist.")
                if row.version != version:
                    raise _stale()
                for field in ("first_name", "last_name", "status"):
                    _require_change(changes, field)
                person = row.person
                if permission_is_external_with_account(person):  # pragma: no cover - defensive
                    raise _conflict("An external person cannot be linked to an account.")
                if "email" in changes:
                    email = _email(str(changes["email"])) if changes["email"] else None
                    if email:
                        _ensure_email_available(db_session, email=email, person_id=person.id)
                    person.email = email
                before = _external_person_snapshot(row)
                if "first_name" in changes:
                    person.first_name = _clean_text(changes["first_name"], "first_name")
                if "last_name" in changes:
                    person.last_name = _clean_text(changes["last_name"], "last_name")
                if "id_card_number" in changes:
                    person.id_card_number = _clean_optional(changes["id_card_number"])
                if "organisation" in changes:
                    row.organisation = _clean_optional(changes["organisation"])
                if "notes" in changes:
                    row.notes = _clean_optional(changes["notes"])
                if "status" in changes:
                    row.status = _status_value(changes["status"])
                person.updated_at = utc_now()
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
        except IntegrityError as exc:
            raise _conflict("A person with this email address already exists.") from exc
