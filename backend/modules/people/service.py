"""Application services for canonical people and their academic profiles."""

from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.models import AuditEvent
from backend.modules.audit.service import record_audit
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.models import User
from backend.modules.identity.provisioning import provision_person_account
from backend.modules.identity.roles import Permission, Role
from backend.modules.identity.service import clear_mfa_if_ineligible
from backend.modules.people import repository
from backend.modules.people.models import (
    ExternalPerson,
    Person,
    Student,
    StudentTopicRequestAccess,
    Teacher,
    TeacherAvailabilityExclusion,
)
from backend.modules.people.schemas import (
    ExternalPersonCreate,
    ExternalPersonList,
    ExternalPersonRead,
    StudentCreate,
    StudentList,
    StudentRead,
    StudentTopicRequestAccessHistoryRead,
    StudentTopicRequestAccessRead,
    StudentTopicRequestAccessUpdate,
    TeacherAvailabilityExclusionCreate,
    TeacherAvailabilityExclusionList,
    TeacherAvailabilityExclusionRead,
    TeacherCreate,
    TeacherList,
    TeacherRead,
)
from backend.modules.people.topic_access import ensure_student_topic_request_access
from backend.modules.reference import repository as reference_repository
from backend.modules.reference.models import DefenceCall, Term
from backend.platform.db import Database
from backend.platform.errors import ProblemException
from backend.platform.problems import (
    conflict as _conflict,
)
from backend.platform.problems import (
    forbidden as _forbidden,
)
from backend.platform.problems import (
    not_found as _not_found,
)
from backend.platform.problems import (
    stale as _stale,
)
from backend.platform.problems import (
    validation,
)
from backend.shared.domain import (
    RecordStatus,
    TeacherAvailabilityReason,
    TeacherAvailabilityStatus,
    TopicRequestAccessStatus,
)
from backend.shared.time import utc_now


def _validation(field: str, message: str) -> ProblemException:
    return validation(
        field,
        message,
        detail="One or more people fields are invalid.",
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


def _grants_json(grants: dict[Role, frozenset[str]]) -> list[dict[str, object]]:
    return [
        {"role": role.value, "degree_ids": sorted(scopes)}
        for role, scopes in sorted(grants.items(), key=lambda item: item[0].value)
    ]


def _active_internal_profile_count(person: Person) -> int:
    count = 0
    if person.staff is not None and person.staff.status == RecordStatus.ACTIVE.value:
        count += 1
    if person.teacher is not None and person.teacher.status == RecordStatus.ACTIVE.value:
        count += 1
    if person.student is not None and person.student.status == RecordStatus.ACTIVE.value:
        count += 1
    return count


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
        department=value.department,
        employee_id=value.employee_id,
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
        "department": value.department,
        "employee_id": value.employee_id,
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


def _user_display_names(session: Session, user_ids: set[str]) -> dict[str, str]:
    if not user_ids:
        return {}
    users = session.scalars(select(User).where(User.id.in_(user_ids))).all()
    return {user.id: user.person.display_name for user in users}


def _topic_request_access_snapshot(value: StudentTopicRequestAccess) -> dict[str, Any]:
    return {
        "student_id": value.student_id,
        "status": value.status,
        "reason": value.reason,
        "effective_at": value.effective_at.isoformat(),
        "version": value.version,
    }


def _topic_request_access_read(
    session: Session,
    value: StudentTopicRequestAccess,
) -> StudentTopicRequestAccessRead:
    events = session.scalars(
        select(AuditEvent)
        .where(
            AuditEvent.entity_type == "student_topic_request_access",
            AuditEvent.entity_id == value.id,
        )
        .order_by(AuditEvent.occurred_at.desc(), AuditEvent.id.desc())
    ).all()
    user_ids = {event.actor_user_id for event in events if event.actor_user_id is not None}
    if value.updated_by is not None:
        user_ids.add(value.updated_by)
    names = _user_display_names(session, user_ids)
    history: list[StudentTopicRequestAccessHistoryRead] = []
    for event in events:
        after = json.loads(event.after_json) if event.after_json else {}
        raw_status = after.get("status")
        if not isinstance(raw_status, str):
            continue
        try:
            status = TopicRequestAccessStatus(raw_status)
        except ValueError:
            continue
        history.append(
            StudentTopicRequestAccessHistoryRead(
                status=status,
                reason=str(after.get("reason") or ""),
                changed_at=event.occurred_at,
                changed_by_name=(
                    names.get(event.actor_user_id) if event.actor_user_id is not None else None
                ),
            )
        )
    return StudentTopicRequestAccessRead(
        student_id=value.student_id,
        status=TopicRequestAccessStatus(value.status),
        reason=value.reason,
        effective_at=value.effective_at,
        created_by=value.created_by,
        updated_by=value.updated_by,
        updated_by_name=names.get(value.updated_by) if value.updated_by is not None else None,
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
        history=history,
    )


def _capacity_factor_for(
    reason: TeacherAvailabilityReason,
    supplied: Decimal | None,
    *,
    current: Decimal | None = None,
) -> Decimal:
    if supplied is not None:
        return supplied.quantize(Decimal("0.01"))
    if reason in {TeacherAvailabilityReason.LEAVE, TeacherAvailabilityReason.SABBATICAL}:
        return Decimal("0.00")
    if current is not None:
        return current
    raise _validation(
        "capacity_factor",
        "A capacity factor is required for reduced load and other exclusions.",
    )


def _availability_snapshot(value: TeacherAvailabilityExclusion) -> dict[str, Any]:
    """Audit snapshot without the restricted private note."""

    return {
        "teacher_id": value.teacher_id,
        "term_id": value.term_id,
        "defence_call_id": value.defence_call_id,
        "reason_category": value.reason_category,
        "capacity_factor": str(value.capacity_factor),
        "status": value.status,
        "version": value.version,
    }


def _availability_read(
    value: TeacherAvailabilityExclusion,
    *,
    teacher: Teacher,
    term: Term,
    defence_call: DefenceCall | None,
    include_private_note: bool,
) -> TeacherAvailabilityExclusionRead:
    return TeacherAvailabilityExclusionRead(
        id=value.id,
        teacher_id=value.teacher_id,
        teacher_first_name=teacher.person.first_name,
        teacher_last_name=teacher.person.last_name,
        term_id=value.term_id,
        term_code=term.code,
        defence_call_id=value.defence_call_id,
        defence_call_code=defence_call.code if defence_call is not None else None,
        reason_category=TeacherAvailabilityReason(value.reason_category),
        private_note=value.private_note if include_private_note else None,
        capacity_factor=value.capacity_factor,
        status=TeacherAvailabilityStatus(value.status),
        created_by=value.created_by,
        approved_by=value.approved_by,
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _availability_overlap(
    db_session: Session,
    *,
    teacher_id: str,
    term_id: str,
    defence_call_id: str | None,
    new_call: DefenceCall | None,
) -> bool:
    """Return whether an active exclusion overlaps the requested period."""

    existing = repository.list_active_teacher_availability(
        db_session,
        teacher_id=teacher_id,
        term_id=term_id,
    )
    if not existing:
        return False
    if defence_call_id is None:
        return True
    if new_call is None:
        return True
    for row in existing:
        if row.defence_call_id is None:
            return True
        if row.defence_call_id == defence_call_id:
            return True
        other_call = reference_repository.get_defence_call(
            db_session,
            row.defence_call_id,
        )
        if other_call is None:
            continue
        if (
            new_call.defence_starts_on <= other_call.defence_ends_on
            and other_call.defence_starts_on <= new_call.defence_ends_on
        ):
            return True
    return False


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
        if degree.kind != "SINGLE":
            raise _validation("degree_ids", "Select single degrees only.")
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
    if profile in {"student", "teacher"} and person.external_person is not None:
        raise _conflict(
            "An External-only person cannot receive an internal profile; "
            "create a new internal person instead."
        )
    if profile == "external" and any(
        value is not None for value in (person.staff, person.teacher, person.student)
    ):
        raise _conflict("An External profile cannot be added to an internal person.")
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
                if (
                    payload.status is RecordStatus.DISABLED
                    and _active_internal_profile_count(person) == 0
                ):
                    raise _validation(
                        "status",
                        "At least one internal profile must remain active.",
                    )
                row = Teacher(
                    person_id=person.id,
                    department=_clean_optional(payload.department),
                    employee_id=_clean_optional(payload.employee_id),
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
                    account, created = provision_person_account(
                        db_session,
                        person=person,
                        settings=self.settings,
                        grants={},
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                    )
                except ValueError as exc:
                    raise _conflict(str(exc)) from exc
                if created:
                    record_audit(
                        db_session,
                        action="user.created",
                        entity_type="user",
                        entity_id=account.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        after={
                            "login_id": account.login_id,
                            "person_id": account.person_id,
                            "status": account.status,
                        },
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
                if "department" in changes:
                    row.department = _clean_optional(changes["department"])
                if "employee_id" in changes:
                    row.employee_id = _clean_optional(changes["employee_id"])
                if "full_time" in changes:
                    row.full_time = bool(changes["full_time"])
                removed_role_grants: dict[Role, frozenset[str]] = {}
                mfa_cleared = False
                if "status" in changes:
                    new_status = _status_value(changes["status"])
                    if (
                        new_status == RecordStatus.DISABLED.value
                        and row.status == RecordStatus.ACTIVE.value
                        and _active_internal_profile_count(person) <= 1
                    ):
                        raise _conflict(
                            "The last enabled internal profile cannot be disabled; "
                            "disable the account instead."
                        )
                    if new_status != row.status:
                        row.status = new_status
                        if row.person.account is not None:
                            identity_repository.revoke_user_sessions(
                                db_session, user_id=row.person.account.id
                            )
                            removed_role_grants = identity_repository.delete_roles_for_profile(
                                db_session,
                                user_id=row.person.account.id,
                                profile_type="TEACHER",
                            )
                            db_session.flush()
                            mfa_cleared = clear_mfa_if_ineligible(db_session, row.person.account)
                            row.person.account.updated_at = utc_now()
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
                    after={
                        **_teacher_snapshot(
                            row,
                            area_ids=area_ids,
                            degree_ids=degree_ids,
                        ),
                        "removed_role_grants": _grants_json(removed_role_grants),
                        "mfa_cleared": mfa_cleared,
                    },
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
                registrar = (
                    _clean_identifier(payload.registrar_user_id, "registrar_user_id")
                    if payload.registrar_user_id
                    else None
                )
                if registrar and repository.get_student_by_registrar_user_id(db_session, registrar):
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
                if (
                    payload.status is RecordStatus.DISABLED
                    and _active_internal_profile_count(person) == 0
                ):
                    raise _validation(
                        "status",
                        "At least one internal profile must remain active.",
                    )
                row = Student(
                    person_id=person.id,
                    registrar_user_id=registrar,
                    degree_id=payload.degree_id,
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                ensure_student_topic_request_access(
                    db_session,
                    student_id=row.id,
                    actor_id=actor.user_id,
                )
                try:
                    account, created = provision_person_account(
                        db_session,
                        person=person,
                        settings=self.settings,
                        grants={},
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                    )
                except ValueError as exc:
                    raise _conflict(str(exc)) from exc
                if created:
                    record_audit(
                        db_session,
                        action="user.created",
                        entity_type="user",
                        entity_id=account.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        after={
                            "login_id": account.login_id,
                            "person_id": account.person_id,
                            "status": account.status,
                        },
                    )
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
                    "degree_id",
                    "status",
                ):
                    _require_change(changes, field)
                person = row.person
                email = _email(str(changes["email"])) if "email" in changes else str(person.email)
                if "email" in changes:
                    _ensure_email_available(db_session, email=email, person_id=person.id)
                registrar = (
                    (
                        _clean_identifier(
                            str(changes["registrar_user_id"]),
                            "registrar_user_id",
                        )
                        if changes["registrar_user_id"]
                        else None
                    )
                    if "registrar_user_id" in changes
                    else row.registrar_user_id
                )
                if registrar and "registrar_user_id" in changes:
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
                    new_status = _status_value(changes["status"])
                    if (
                        new_status == RecordStatus.DISABLED.value
                        and row.status == RecordStatus.ACTIVE.value
                        and _active_internal_profile_count(person) <= 1
                    ):
                        raise _conflict(
                            "The last enabled internal profile cannot be disabled; "
                            "disable the account instead."
                        )
                    row.status = new_status
                    if row.person.account is not None:
                        identity_repository.revoke_user_sessions(
                            db_session, user_id=row.person.account.id
                        )
                        clear_mfa_if_ineligible(db_session, row.person.account)
                        row.person.account.updated_at = utc_now()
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
        if payload.status is not RecordStatus.ACTIVE:
            raise _validation(
                "status",
                "External profiles are always active and cannot be disabled.",
            )
        try:
            with self.database.write_session() as db_session:
                email = _email(str(payload.email))
                _ensure_email_available(db_session, email=email)
                person = _resolve_person(
                    db_session,
                    user_id=None,
                    first_name=payload.first_name,
                    last_name=payload.last_name,
                    email=email,
                    id_card_number=payload.id_card_number,
                )
                if person.account is not None:
                    raise _conflict("An external person cannot be linked to an account.")
                _ensure_profile_free(person, profile="external")
                row = ExternalPerson(
                    person_id=person.id,
                    organisation=_clean_identifier(payload.organisation, "organisation"),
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
                for field in ("first_name", "last_name", "email", "organisation", "status"):
                    _require_change(changes, field)
                person = row.person
                if permission_is_external_with_account(person):  # pragma: no cover - defensive
                    raise _conflict("An external person cannot be linked to an account.")
                if "email" in changes:
                    email = _email(str(changes["email"]))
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
                    row.organisation = _clean_identifier(changes["organisation"], "organisation")
                if "notes" in changes:
                    row.notes = _clean_optional(changes["notes"])
                if "status" in changes:
                    new_status = _status_value(changes["status"])
                    if new_status != RecordStatus.ACTIVE.value:
                        raise _validation(
                            "status",
                            "External profiles are always active and cannot be disabled.",
                        )
                    row.status = new_status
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

    # Student topic-request access ---------------------------------------

    def get_student_topic_request_access(
        self,
        actor: Actor,
        student_id: str,
    ) -> StudentTopicRequestAccessRead:
        self._require(actor, Permission.PEOPLE_READ)
        with self.database.read_session() as db_session:
            student = repository.get_student(db_session, student_id)
            if student is None:
                raise _not_found("The student does not exist.")
            access = repository.get_student_topic_request_access(db_session, student_id)
            if access is None:
                raise _not_found("The student's topic-request access is not initialized.")
            return _topic_request_access_read(db_session, access)

    def update_student_topic_request_access(
        self,
        actor: Actor,
        *,
        student_id: str,
        payload: StudentTopicRequestAccessUpdate,
        context: RequestContext,
    ) -> StudentTopicRequestAccessRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        with self.database.write_session() as db_session:
            student = repository.get_student(db_session, student_id)
            if student is None:
                raise _not_found("The student does not exist.")
            access = repository.get_student_topic_request_access(db_session, student_id)
            if access is None:
                raise _not_found("The student's topic-request access is not initialized.")
            if access.version != payload.version:
                raise _stale()

            before = _topic_request_access_snapshot(access)
            reason = payload.reason.strip()
            if len(reason) < 3:
                raise _validation("reason", "A reason is required.")
            access.status = payload.status.value
            access.reason = reason
            access.effective_at = utc_now()
            access.updated_by = actor.user_id
            access.updated_at = utc_now()
            db_session.flush()
            record_audit(
                db_session,
                action="people.student.topic_request_access.updated",
                entity_type="student_topic_request_access",
                entity_id=access.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after=_topic_request_access_snapshot(access),
                reason=reason,
            )
            db_session.flush()
            return _topic_request_access_read(db_session, access)

    # Teacher availability -----------------------------------------------

    def _is_availability_admin(self, actor: Actor) -> bool:
        return actor.is_superuser or bool(
            actor.roles & {Role.CLERK_ADMIN, Role.CLERK_PLAIN, Role.VICEDEAN}
        )

    def _can_view_availability_note(self, actor: Actor, teacher: Teacher) -> bool:
        if actor.is_superuser or Role.CLERK_ADMIN in actor.roles or Role.VICEDEAN in actor.roles:
            return True
        return actor.user.person_id == teacher.person_id

    def _availability_row(
        self,
        db_session: Session,
        row: TeacherAvailabilityExclusion,
        actor: Actor,
    ) -> TeacherAvailabilityExclusionRead:
        teacher = repository.get_teacher(db_session, row.teacher_id)
        term = reference_repository.get_term(db_session, row.term_id)
        if teacher is None or term is None:
            raise _not_found("The availability exclusion scope does not exist.")
        call = (
            reference_repository.get_defence_call(db_session, row.defence_call_id)
            if row.defence_call_id is not None
            else None
        )
        return _availability_read(
            row,
            teacher=teacher,
            term=term,
            defence_call=call,
            include_private_note=self._can_view_availability_note(actor, teacher),
        )

    def list_teacher_availability(
        self,
        actor: Actor,
        *,
        teacher_id: str | None,
        term_id: str | None,
        defence_call_id: str | None,
        status: TeacherAvailabilityStatus | None,
        limit: int,
        offset: int,
    ) -> TeacherAvailabilityExclusionList:
        self._require(actor, Permission.TEACHER_AVAILABILITY_READ)
        with self.database.read_session() as db_session:
            if not self._is_availability_admin(actor):
                teacher = repository.get_teacher_by_person_id(
                    db_session,
                    actor.user.person_id,
                )
                if teacher is None or teacher.status != RecordStatus.ACTIVE.value:
                    raise _forbidden("An active Teacher profile is required.")
                if teacher_id is not None and teacher_id != teacher.id:
                    raise _forbidden("Teachers can only read their own exclusions.")
                teacher_id = teacher.id
            rows, total = repository.list_teacher_availability(
                db_session,
                teacher_id=teacher_id,
                term_id=term_id,
                defence_call_id=defence_call_id,
                status=status,
                limit=limit,
                offset=offset,
            )
            return TeacherAvailabilityExclusionList(
                items=[self._availability_row(db_session, row, actor) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_teacher_availability(
        self,
        actor: Actor,
        exclusion_id: str,
    ) -> TeacherAvailabilityExclusionRead:
        self._require(actor, Permission.TEACHER_AVAILABILITY_READ)
        with self.database.read_session() as db_session:
            row = repository.get_teacher_availability(db_session, exclusion_id)
            if row is None:
                raise _not_found("The availability exclusion does not exist.")
            if not self._is_availability_admin(actor):
                teacher = repository.get_teacher_by_person_id(
                    db_session,
                    actor.user.person_id,
                )
                if teacher is None or row.teacher_id != teacher.id:
                    raise _forbidden("Teachers can only read their own exclusions.")
            return self._availability_row(db_session, row, actor)

    def list_my_teacher_availability(
        self,
        actor: Actor,
        *,
        current_only: bool = True,
    ) -> TeacherAvailabilityExclusionList:
        self._require(actor, Permission.TEACHER_AVAILABILITY_READ)
        with self.database.read_session() as db_session:
            teacher = repository.get_teacher_by_person_id(db_session, actor.user.person_id)
            if teacher is None or teacher.status != RecordStatus.ACTIVE.value:
                raise _forbidden("An active Teacher profile is required.")
            rows, total = repository.list_teacher_availability(
                db_session,
                teacher_id=teacher.id,
                term_id=None,
                defence_call_id=None,
                status=None,
                limit=100,
                offset=0,
            )
            if current_only:
                today = datetime.now(ZoneInfo(self.settings.timezone)).date()
                current: list[Any] = []
                for row in rows:
                    if row.status != RecordStatus.ACTIVE.value:
                        continue
                    term = reference_repository.get_term(db_session, row.term_id)
                    if term is None or term.ends_on < today:
                        continue
                    if row.defence_call_id is not None:
                        call = reference_repository.get_defence_call(
                            db_session,
                            row.defence_call_id,
                        )
                        if call is None or call.defence_ends_on < today:
                            continue
                    current.append(row)
                rows = current
                total = len(current)
            return TeacherAvailabilityExclusionList(
                items=[self._availability_row(db_session, row, actor) for row in rows],
                total=total,
                limit=100,
                offset=0,
            )

    def create_teacher_availability(
        self,
        actor: Actor,
        payload: TeacherAvailabilityExclusionCreate,
        context: RequestContext,
    ) -> TeacherAvailabilityExclusionRead:
        self._require(actor, Permission.TEACHER_AVAILABILITY_WRITE)
        with self.database.write_session() as db_session:
            teacher = repository.get_teacher(db_session, payload.teacher_id)
            if teacher is None:
                raise _validation("teacher_id", "The teacher does not exist.")
            if teacher.status != RecordStatus.ACTIVE.value:
                raise _validation("teacher_id", "The teacher is not active.")
            term = reference_repository.get_term(db_session, payload.term_id)
            if term is None:
                raise _validation("term_id", "The term does not exist.")
            if term.status != RecordStatus.ACTIVE.value:
                raise _validation("term_id", "The term is not active.")
            new_call: DefenceCall | None = None
            if payload.defence_call_id is not None:
                new_call = reference_repository.get_defence_call(
                    db_session,
                    payload.defence_call_id,
                )
                if new_call is None:
                    raise _validation("defence_call_id", "The defence call does not exist.")
                if new_call.status != RecordStatus.ACTIVE.value:
                    raise _validation("defence_call_id", "The defence call is not active.")
                if new_call.term_id != term.id:
                    raise _validation(
                        "defence_call_id",
                        "The defence call does not belong to the selected term.",
                    )
            if _availability_overlap(
                db_session,
                teacher_id=teacher.id,
                term_id=term.id,
                defence_call_id=payload.defence_call_id,
                new_call=new_call,
            ):
                raise _conflict(
                    "The teacher already has an active availability exclusion "
                    "that overlaps this period."
                )
            reason = TeacherAvailabilityReason(payload.reason_category)
            factor = _capacity_factor_for(reason, payload.capacity_factor)
            row = TeacherAvailabilityExclusion(
                teacher_id=teacher.id,
                term_id=term.id,
                defence_call_id=payload.defence_call_id,
                reason_category=reason.value,
                private_note=_clean_optional(payload.private_note),
                capacity_factor=factor,
                status=TeacherAvailabilityStatus.ACTIVE.value,
                created_by=actor.user_id,
                approved_by=actor.user_id,
            )
            db_session.add(row)
            db_session.flush()
            record_audit(
                db_session,
                action="people.teacher_availability.created",
                entity_type="teacher_availability_exclusion",
                entity_id=row.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after=_availability_snapshot(row),
            )
            return self._availability_row(db_session, row, actor)

    def update_teacher_availability(
        self,
        actor: Actor,
        *,
        exclusion_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> TeacherAvailabilityExclusionRead:
        self._require(actor, Permission.TEACHER_AVAILABILITY_WRITE)
        with self.database.write_session() as db_session:
            row = repository.get_teacher_availability(db_session, exclusion_id)
            if row is None:
                raise _not_found("The availability exclusion does not exist.")
            if row.version != version:
                raise _stale()

            before = _availability_snapshot(row)
            current_reason = TeacherAvailabilityReason(row.reason_category)
            requested_reason = (
                TeacherAvailabilityReason(changes["reason_category"])
                if "reason_category" in changes
                else current_reason
            )
            if "reason_category" in changes:
                row.reason_category = requested_reason.value
            if "private_note" in changes:
                row.private_note = _clean_optional(changes["private_note"])
            if "capacity_factor" in changes or "reason_category" in changes:
                supplied = changes.get("capacity_factor")
                row.capacity_factor = _capacity_factor_for(
                    requested_reason,
                    supplied,
                    current=row.capacity_factor if requested_reason == current_reason else None,
                )
            if "status" in changes:
                row.status = TeacherAvailabilityStatus(changes["status"]).value
            row.updated_at = utc_now()
            db_session.flush()
            record_audit(
                db_session,
                action="people.teacher_availability.updated",
                entity_type="teacher_availability_exclusion",
                entity_id=row.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after=_availability_snapshot(row),
            )
            return self._availability_row(db_session, row, actor)
