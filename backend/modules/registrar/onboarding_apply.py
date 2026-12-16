"""Apply student and teacher onboarding CSV batches."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.provisioning import provision_person_account
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Person, Student, Teacher
from backend.modules.people.topic_access import ensure_student_topic_request_access
from backend.modules.reference.models import Degree, KnowledgeArea
from backend.modules.registrar.csv_imports import ImportValidator
from backend.modules.registrar.import_service import register_apply_handler
from backend.modules.registrar.models import (
    CsvImportBatch,
    CsvImportRow,
    RegistrarEvent,
    RegistrarTask,
)
from backend.modules.registrar.service import (
    create_task_item_in_transaction,
    update_task_item_status,
)
from backend.modules.registrar.templates import (
    STUDENT_ONBOARDING_TEMPLATE,
    TEACHER_ONBOARDING_TEMPLATE,
    CsvTemplate,
)
from backend.shared.domain import (
    RecordStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskItemStatus,
    RegistrarTaskItemType,
    RegistrarTaskStatus,
    RegistrarTaskType,
)
from backend.shared.time import utc_now

STUDENT_ITEM_TYPE = RegistrarTaskItemType.STUDENT_ONBOARDING
TEACHER_ITEM_TYPE = RegistrarTaskItemType.TEACHER_ONBOARDING


class OnboardingApplyError(Exception):
    """An expected row failure during onboarding apply."""

    def __init__(self, code: str, field: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message


@dataclass(frozen=True)
class AppliedProfile:
    person: Person
    student: Student | None = None
    teacher: Teacher | None = None


ApplyProfile = Callable[[Session, dict[str, str | None]], AppliedProfile]


def _load_degree(session: Session, code: str) -> Degree:
    degree = session.scalar(select(Degree).where(Degree.code == code))
    if degree is None or degree.status != RecordStatus.ACTIVE.value:
        raise OnboardingApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "degree_code",
            "The degree does not exist or is not active.",
        )
    return degree


def _load_area(session: Session, code: str) -> KnowledgeArea:
    area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == code))
    if area is None or area.status != RecordStatus.ACTIVE.value:
        raise OnboardingApplyError(
            "ROW_UNKNOWN_REFERENCE",
            "area_codes",
            "A knowledge area does not exist or is not active.",
        )
    return area


def _split_codes(value: str | None) -> list[str]:
    if not value:
        return []
    return [part.strip() for part in value.split(";") if part.strip()]


def _person_for_row(
    session: Session,
    payload: dict[str, str | None],
    *,
    student: bool,
) -> Person:
    user_id = (payload.get("user_id") or "").strip()
    if not user_id:
        raise OnboardingApplyError("ROW_REQUIRED", "user_id", "user_id is required.")
    normalized_login = identity_repository.normalize_login_id(user_id)
    email = (payload.get("email") or "").strip().lower()
    user = identity_repository.get_user_by_login_id(session, user_id)
    by_email = people_repository.get_person_by_email(session, email)
    person = user.person if user is not None else by_email
    if person is None:
        person = Person(
            first_name=(payload.get("first_name") or "").strip(),
            last_name=(payload.get("last_name") or "").strip(),
            email=email,
            id_card_number=(payload.get("id_card_number") or "").strip() or None,
        )
        session.add(person)
        session.flush()
    else:
        person.first_name = (payload.get("first_name") or "").strip()
        person.last_name = (payload.get("last_name") or "").strip()
        person.email = email
        id_card = (payload.get("id_card_number") or "").strip() or None
        if id_card is not None:
            person.id_card_number = id_card
        if person.external_person is not None:
            raise OnboardingApplyError(
                "ROW_PROFILE_CONFLICT",
                "email",
                "An external-only person cannot receive this profile.",
            )
        if person.account is not None and person.account.login_id != normalized_login:
            raise OnboardingApplyError(
                "ROW_PROFILE_CONFLICT",
                "user_id",
                "The matched person has a different login ID.",
            )

    if student:
        reference = (payload.get("registrar_user_id") or "").strip()
        existing = people_repository.get_student_by_registrar_user_id(session, reference)
        if existing is not None and existing.person_id != person.id:
            raise OnboardingApplyError(
                "ROW_PROFILE_CONFLICT",
                "registrar_user_id",
                "The registrar user ID belongs to a different person.",
            )
        if person.student is not None and person.student.id != (existing.id if existing else None):
            raise OnboardingApplyError(
                "ROW_PROFILE_CONFLICT",
                "registrar_user_id",
                "The person already has a different student profile.",
            )
    else:
        employee_id = (payload.get("employee_id") or "").strip() or None
        existing_teacher = (
            session.scalar(select(Teacher).where(Teacher.employee_id == employee_id))
            if employee_id
            else None
        )
        if existing_teacher is not None and existing_teacher.person_id != person.id:
            raise OnboardingApplyError(
                "ROW_PROFILE_CONFLICT",
                "employee_id",
                "The employee ID belongs to a different person.",
            )
        expected_teacher_id = existing_teacher.id if existing_teacher else None
        if person.teacher is not None and person.teacher.id != expected_teacher_id:
            raise OnboardingApplyError(
                "ROW_PROFILE_CONFLICT",
                "employee_id",
                "The person already has a different teacher profile.",
            )

    return person


def _account_for(
    session: Session,
    settings: Settings,
    person: Person,
    payload: dict[str, str | None],
    *,
    actor: Actor,
    context: RequestContext,
) -> None:
    try:
        account, created = provision_person_account(
            session,
            person=person,
            settings=settings,
            grants={},
            actor_user_id=actor.user_id,
            request_id=context.request_id,
            preferred_login_id=payload.get("user_id"),
        )
    except ValueError as exc:
        raise OnboardingApplyError(
            "ROW_PROFILE_CONFLICT",
            "user_id",
            str(exc),
        ) from exc
    if created:
        record_audit(
            session,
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


def _apply_student(
    session: Session,
    settings: Settings,
    actor: Actor,
    context: RequestContext,
    payload: dict[str, str | None],
) -> AppliedProfile:
    person = _person_for_row(session, payload, student=True)
    degree = _load_degree(session, (payload.get("degree_code") or "").strip())
    student = people_repository.get_student_by_registrar_user_id(
        session,
        (payload.get("registrar_user_id") or "").strip(),
    )
    created = student is None
    if student is None:
        student = Student(
            person_id=person.id,
            registrar_user_id=(payload.get("registrar_user_id") or "").strip(),
            degree_id=degree.id,
            status=RecordStatus.ACTIVE.value,
        )
        session.add(student)
        session.flush()
    else:
        student.degree_id = degree.id
    ensure_student_topic_request_access(
        session,
        student_id=student.id,
        actor_id=actor.user_id,
    )
    _account_for(session, settings, person, payload, actor=actor, context=context)
    record_audit(
        session,
        action="people.student.created" if created else "people.student.updated",
        entity_type="student",
        entity_id=student.id,
        actor_user_id=actor.user_id,
        request_id=context.request_id,
        ip_address=context.ip_address,
        after={
            "person_id": person.id,
            "registrar_user_id": student.registrar_user_id,
            "degree_id": student.degree_id,
            "status": student.status,
        },
    )
    return AppliedProfile(person=person, student=student)


def _apply_teacher(
    session: Session,
    settings: Settings,
    actor: Actor,
    context: RequestContext,
    payload: dict[str, str | None],
) -> AppliedProfile:
    person = _person_for_row(session, payload, student=False)
    degree_codes = _split_codes(payload.get("degree_codes"))
    area_codes = _split_codes(payload.get("area_codes"))
    degree_ids = [_load_degree(session, code).id for code in degree_codes]
    area_ids = [_load_area(session, code).id for code in area_codes]
    employee_id = (payload.get("employee_id") or "").strip() or None
    teacher = (
        session.scalar(select(Teacher).where(Teacher.employee_id == employee_id))
        if employee_id
        else person.teacher
    )
    created = teacher is None
    if teacher is None:
        teacher = Teacher(
            person_id=person.id,
            department=(payload.get("department") or "").strip() or None,
            employee_id=employee_id,
            full_time=(payload.get("full_time") or "").strip().upper() == "YES",
            status=RecordStatus.ACTIVE.value,
        )
        session.add(teacher)
        session.flush()
    else:
        teacher.department = (payload.get("department") or "").strip() or None
        teacher.employee_id = employee_id
        teacher.full_time = (payload.get("full_time") or "").strip().upper() == "YES"
    people_repository.set_teacher_areas(session, teacher_id=teacher.id, area_ids=area_ids)
    people_repository.set_teacher_degrees(
        session,
        teacher_id=teacher.id,
        degree_ids=degree_ids,
    )
    _account_for(session, settings, person, payload, actor=actor, context=context)
    record_audit(
        session,
        action="people.teacher.created" if created else "people.teacher.updated",
        entity_type="teacher",
        entity_id=teacher.id,
        actor_user_id=actor.user_id,
        request_id=context.request_id,
        ip_address=context.ip_address,
        after={
            "person_id": person.id,
            "employee_id": teacher.employee_id,
            "full_time": teacher.full_time,
            "area_ids": sorted(area_ids),
            "degree_ids": sorted(degree_ids),
            "status": teacher.status,
        },
    )
    return AppliedProfile(person=person, teacher=teacher)


def _apply_batch(
    session: Session,
    settings: Settings,
    actor: Actor,
    batch: CsvImportBatch,
    context: RequestContext,
    *,
    template: CsvTemplate,
    item_type: RegistrarTaskItemType,
    event_type: RegistrarEventType,
    apply_profile: ApplyProfile,
) -> None:
    task = RegistrarTask(
        task_type=RegistrarTaskType.PEOPLE_IMPORT.value,
        status=RegistrarTaskStatus.PENDING.value,
        dedupe_key=f"csv-import:{batch.id}",
    )
    session.add(task)
    session.flush()
    batch.task_id = task.id
    record_audit(
        session,
        action="registrar.task.created",
        entity_type="registrar_task",
        entity_id=task.id,
        actor_user_id=actor.user_id,
        request_id=context.request_id,
        ip_address=context.ip_address,
        after={"batch_id": batch.id, "task_type": task.task_type},
    )

    rows = list(
        session.scalars(
            select(CsvImportRow)
            .where(CsvImportRow.batch_id == batch.id)
            .order_by(CsvImportRow.row_number)
        ).all()
    )
    validator = ImportValidator(session, template)
    applied = 0
    no_ops = 0
    failed = 0
    for row in rows:
        payload = json.loads(row.payload_json)
        item = None
        if row.external_reference:
            item = create_task_item_in_transaction(
                session,
                task,
                item_type=item_type,
                external_reference=row.external_reference,
                csv_row_id=row.id,
                thesis_id=row.thesis_id,
                student_id=row.student_id,
                teacher_id=row.teacher_id,
                person_id=row.person_id,
                term_id=row.term_id,
                call_id=row.call_id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
        if row.status == "INVALID":
            failed += 1
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.FAILED,
                    error_code=row.error_code,
                    error_message=row.error_message,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue
        if row.status == "NO_OP":
            no_ops += 1
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.NO_OP,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue

        outcome = validator.validate([(row.row_number, payload)])[0]
        if outcome.status == "INVALID":
            failed += 1
            row.status = "INVALID"
            row.error_code = outcome.error_code
            row.error_field = outcome.error_field
            row.error_message = outcome.error_message
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.FAILED,
                    error_code=outcome.error_code,
                    error_message=outcome.error_message,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue
        if outcome.status == "NO_OP":
            no_ops += 1
            row.status = "NO_OP"
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.NO_OP,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue

        try:
            profile = apply_profile(session, payload)
        except OnboardingApplyError as exc:
            failed += 1
            row.status = "INVALID"
            row.error_code = exc.code
            row.error_field = exc.field
            row.error_message = exc.message
            if item is not None:
                update_task_item_status(
                    session,
                    item,
                    status=RegistrarTaskItemStatus.FAILED,
                    error_code=exc.code,
                    error_message=exc.message,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            continue

        event = RegistrarEvent(
            task_id=task.id,
            item_id=item.id if item is not None else None,
            student_id=profile.student.id if profile.student is not None else None,
            teacher_id=profile.teacher.id if profile.teacher is not None else None,
            person_id=profile.person.id,
            event_type=event_type.value,
            status=RegistrarEventStatus.APPLIED.value,
            external_reference=row.external_reference or "",
            dedupe_key=f"csv:{template.id}:{row.external_reference or row.id}",
            created_by_user_id=actor.user_id,
            applied_at=utc_now(),
        )
        session.add(event)
        session.flush()
        row.status = "APPLIED"
        row.event_id = event.id
        row.person_id = profile.person.id
        if profile.student is not None:
            row.student_id = profile.student.id
        if profile.teacher is not None:
            row.teacher_id = profile.teacher.id
        if item is not None:
            item.event_id = event.id
            update_task_item_status(
                session,
                item,
                status=RegistrarTaskItemStatus.APPLIED,
                event_id=event.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
        applied += 1

    batch.applied_count = applied
    batch.valid_count = applied + no_ops
    batch.invalid_count = failed
    batch.status = "APPLIED"
    batch.applied_at = utc_now()
    task.completed_by_user_id = actor.user_id
    task.completed_at = utc_now()
    if applied or no_ops:
        task.status = RegistrarTaskStatus.COMPLETED.value
    elif failed:
        task.status = RegistrarTaskStatus.FAILED.value
    else:
        task.status = RegistrarTaskStatus.COMPLETED.value
    record_audit(
        session,
        action="registrar.import.applied",
        entity_type="csv_import_batch",
        entity_id=batch.id,
        actor_user_id=actor.user_id,
        request_id=context.request_id,
        ip_address=context.ip_address,
        after={
            "template_id": batch.template_id,
            "status": batch.status,
            "applied_count": applied,
            "no_op_count": no_ops,
            "failed_count": failed,
        },
    )


def apply_student_onboarding(
    session: Session,
    settings: Settings,
    actor: Actor,
    batch: CsvImportBatch,
    context: RequestContext,
) -> None:
    _apply_batch(
        session,
        settings,
        actor,
        batch,
        context,
        template=STUDENT_ONBOARDING_TEMPLATE,
        item_type=STUDENT_ITEM_TYPE,
        event_type=RegistrarEventType.STUDENT_ONBOARDED,
        apply_profile=lambda inner_session, payload: _apply_student(
            inner_session,
            settings,
            actor,
            context,
            payload,
        ),
    )


def apply_teacher_onboarding(
    session: Session,
    settings: Settings,
    actor: Actor,
    batch: CsvImportBatch,
    context: RequestContext,
) -> None:
    _apply_batch(
        session,
        settings,
        actor,
        batch,
        context,
        template=TEACHER_ONBOARDING_TEMPLATE,
        item_type=TEACHER_ITEM_TYPE,
        event_type=RegistrarEventType.TEACHER_ONBOARDED,
        apply_profile=lambda inner_session, payload: _apply_teacher(
            inner_session,
            settings,
            actor,
            context,
            payload,
        ),
    )


def register_onboarding_handlers() -> None:
    register_apply_handler(
        STUDENT_ONBOARDING_TEMPLATE.id,
        apply_student_onboarding,
    )
    register_apply_handler(
        TEACHER_ONBOARDING_TEMPLATE.id,
        apply_teacher_onboarding,
    )
