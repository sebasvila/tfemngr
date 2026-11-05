"""Registrar task creation, clerk completion, and event application."""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.identity.roles import Permission
from backend.modules.identity.service import Actor, RequestContext
from backend.modules.notifications.templates import (
    REGISTRAR_CONFIRMED_TEMPLATE,
    REGISTRAR_REJECTED_TEMPLATE,
)
from backend.modules.notifications.workflow import (
    Recipient,
    notify,
    notify_student,
    notify_teacher,
    recipient_for_external,
    recipient_for_student,
    recipient_for_teacher,
)
from backend.modules.registrar import repository
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask
from backend.modules.registrar.schemas import (
    RegistrarEventRead,
    RegistrarTaskComplete,
    RegistrarTaskDetail,
    RegistrarTaskList,
    RegistrarTaskRead,
)
from backend.modules.theses import repository as theses_repository
from backend.modules.theses.models import Thesis
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.shared.domain import (
    ConfidentialityStatus,
    RecordStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarOutcome,
    RegistrarRejectionReason,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisModality,
    ThesisStatus,
    ThesisTopicStatus,
    TopicRequestStatus,
)
from backend.shared.time import utc_now


def _forbidden() -> ProblemException:
    return ProblemException(
        status_code=403,
        code=ErrorCode.NOT_AUTHORIZED,
        detail="You do not have permission to perform this action.",
    )


def _not_found(detail: str) -> ProblemException:
    return ProblemException(status_code=404, code=ErrorCode.NOT_FOUND, detail=detail)


def _conflict(detail: str) -> ProblemException:
    return ProblemException(status_code=409, code=ErrorCode.CONFLICT, detail=detail)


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
        detail=message,
        errors=[ProblemFieldError(field=field, message=message)],
    )


_REJECTION_REASON_TEXT: dict[RegistrarRejectionReason, dict[str, str]] = {
    RegistrarRejectionReason.STUDENT_NOT_ELIGIBLE: {
        "ca": "l'estudiant no és elegible",
        "en": "the student is not eligible",
    },
    RegistrarRejectionReason.THESIS_DATA_MISMATCH: {
        "ca": "les dades del treball no coincideixen",
        "en": "the thesis data does not match",
    },
    RegistrarRejectionReason.ACADEMIC_YEAR_INVALID: {
        "ca": "l'any acadèmic no és vàlid",
        "en": "the academic year is invalid",
    },
    RegistrarRejectionReason.OTHER: {
        "ca": "un altre motiu",
        "en": "another reason",
    },
}


def _rejection_reason_text(
    reason: RegistrarRejectionReason,
    locale: str,
) -> str:
    labels = _REJECTION_REASON_TEXT[reason]
    return labels.get(locale, labels["en"])


def _thesis_recipients(session: Session, thesis: Thesis) -> list[Recipient]:
    recipients: dict[str, Recipient] = {}

    def add(recipient: Recipient | None) -> None:
        if recipient is not None:
            recipients.setdefault(recipient.person_id, recipient)

    add(recipient_for_student(session, thesis.student_id))
    for link in repository.thesis_supervisors(session, thesis.id):
        if link.teacher_id is not None:
            add(recipient_for_teacher(session, link.teacher_id))
        elif link.external_person_id is not None:
            add(recipient_for_external(session, link.external_person_id))
    topic = session.get(ThesisTopic, thesis.source_topic_id)
    if topic is not None:
        add(recipient_for_teacher(session, topic.owner_teacher_id))
    return list(recipients.values())


def _task_read(session: Session, task: RegistrarTask) -> RegistrarTaskRead:
    thesis = repository.get_thesis(session, task.thesis_id)
    year = (
        repository.get_academic_year(session, task.academic_year_id)
        if task.academic_year_id is not None
        else None
    )
    return RegistrarTaskRead(
        id=task.id,
        task_type=RegistrarTaskType(task.task_type),
        status=RegistrarTaskStatus(task.status),
        thesis_id=task.thesis_id,
        thesis_status=ThesisStatus(thesis.status) if thesis is not None else ThesisStatus.DRAFT,
        student_registrar_user_id=task.student_registrar_user_id,
        student_name=task.student_name,
        degree_codes=task.degree_codes.split(",") if task.degree_codes else [],
        title=task.title,
        modality=ThesisModality(task.modality),
        credits=task.credits,
        approver_name=task.approver_name,
        confidentiality_status=(
            ConfidentialityStatus(task.confidentiality_status)
            if task.confidentiality_status is not None
            else None
        ),
        academic_year_id=task.academic_year_id,
        academic_year_code=year.code if year is not None else None,
        external_reference=task.external_reference,
        rejection_reason=(
            RegistrarRejectionReason(task.rejection_reason)
            if task.rejection_reason is not None
            else None
        ),
        notes=task.notes,
        completed_by_user_id=task.completed_by_user_id,
        completed_at=task.completed_at,
        version=task.version,
        created_at=task.created_at,
        updated_at=task.updated_at,
    )


def _event_read(event: RegistrarEvent) -> RegistrarEventRead:
    return RegistrarEventRead(
        id=event.id,
        task_id=event.task_id,
        thesis_id=event.thesis_id,
        event_type=RegistrarEventType(event.event_type),
        status=RegistrarEventStatus(event.status),
        external_reference=event.external_reference,
        academic_year_id=event.academic_year_id,
        rejection_reason=(
            RegistrarRejectionReason(event.rejection_reason)
            if event.rejection_reason is not None
            else None
        ),
        notes=event.notes,
        created_by_user_id=event.created_by_user_id,
        created_at=event.created_at,
        applied_at=event.applied_at,
    )


def _task_detail(session: Session, task: RegistrarTask) -> RegistrarTaskDetail:
    base = _task_read(session, task)
    return RegistrarTaskDetail(
        **base.model_dump(),
        events=[_event_read(event) for event in repository.list_events_for_task(session, task.id)],
    )


def create_inscription_task_in_transaction(
    session: Session,
    thesis: Thesis,
    *,
    actor_user_id: str | None,
    request_id: str | None,
    ip_address: str | None,
) -> RegistrarTask:
    """Create the durable inscription task in the caller's transaction."""

    dedupe_key = f"thesis-inscription:{thesis.id}"
    existing = repository.get_task_by_dedupe_key(session, dedupe_key)
    if existing is not None:
        return existing

    student = repository.get_student(session, thesis.student_id)
    if student is None:
        raise _validation("student_id", "The thesis student no longer exists.")
    degree_codes = repository.thesis_degree_codes(session, thesis.id)
    if not degree_codes:
        raise _validation("degree_id", "The thesis has no degree snapshot.")
    approver_name = repository.thesis_approver_name(session, thesis)
    if not approver_name:
        raise _validation("approver", "The thesis has no advisor or tutor snapshot.")
    year = repository.current_academic_year(session, utc_now().date())
    confidentiality = repository.thesis_confidentiality_status(session, thesis)

    task = RegistrarTask(
        task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
        status=RegistrarTaskStatus.PENDING.value,
        thesis_id=thesis.id,
        student_registrar_user_id=student.registrar_user_id,
        student_name=student.person.display_name,
        degree_codes=",".join(degree_codes),
        title=thesis.title,
        modality=thesis.modality,
        credits=thesis.credits,
        approver_name=approver_name,
        confidentiality_status=confidentiality.value if confidentiality is not None else None,
        academic_year_id=year.id if year is not None else None,
        dedupe_key=dedupe_key,
    )
    session.add(task)
    session.flush()
    record_audit(
        session,
        action="registrar.task.created",
        entity_type="registrar_task",
        entity_id=task.id,
        actor_user_id=actor_user_id,
        request_id=request_id,
        ip_address=ip_address,
        after={
            "thesis_id": thesis.id,
            "task_type": task.task_type,
            "academic_year_id": task.academic_year_id,
        },
    )
    return task


class RegistrarService:
    """Clerk-facing queries and transactional registrar completion."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def _require(self, actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _forbidden()

    def list_tasks(
        self,
        actor: Actor,
        *,
        status: RegistrarTaskStatus | None,
        task_type: RegistrarTaskType | None,
        limit: int,
        offset: int,
    ) -> RegistrarTaskList:
        self._require(actor, Permission.REGISTRAR_TASK_READ)
        with self.database.read_session() as session:
            rows, total = repository.list_tasks(
                session,
                status=status,
                task_type=task_type,
                limit=limit,
                offset=offset,
            )
            return RegistrarTaskList(
                items=[_task_read(session, row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_task(self, actor: Actor, task_id: str) -> RegistrarTaskDetail:
        self._require(actor, Permission.REGISTRAR_TASK_READ)
        with self.database.read_session() as session:
            task = repository.get_task(session, task_id)
            if task is None:
                raise _not_found("The registrar task does not exist.")
            return _task_detail(session, task)

    def complete_task(
        self,
        actor: Actor,
        task_id: str,
        payload: RegistrarTaskComplete,
        context: RequestContext,
    ) -> RegistrarTaskDetail:
        self._require(actor, Permission.REGISTRAR_TASK_COMPLETE)
        with self.database.write_session() as session:
            task = repository.get_task(session, task_id)
            if task is None:
                raise _not_found("The registrar task does not exist.")

            if task.status != RegistrarTaskStatus.PENDING.value:
                if (
                    task.status == RegistrarTaskStatus.COMPLETED.value
                    and payload.outcome is RegistrarOutcome.CONFIRMED
                    and task.external_reference == payload.external_reference
                ):
                    return _task_detail(session, task)
                if (
                    task.status == RegistrarTaskStatus.FAILED.value
                    and payload.outcome is RegistrarOutcome.REJECTED
                    and task.external_reference == payload.external_reference
                ):
                    return _task_detail(session, task)
                if task.status == RegistrarTaskStatus.CANCELLED.value:
                    return self._record_reconciliation(
                        session,
                        actor,
                        task,
                        payload,
                        context,
                    )
                if task.status == RegistrarTaskStatus.FAILED.value:
                    raise _conflict("This registrar task was rejected; reopen a correction first.")
                raise _conflict("This registrar task is no longer pending.")

            if task.version != payload.version:
                raise _stale()

            thesis = repository.get_thesis(session, task.thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            if thesis.status == ThesisStatus.CANCELLED.value:
                return self._record_reconciliation(
                    session,
                    actor,
                    task,
                    payload,
                    context,
                )
            if thesis.status != ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value:
                raise _conflict("The thesis is not pending registrar inscription.")

            year = repository.get_academic_year(session, payload.academic_year_id)
            if year is None:
                raise _not_found("The academic year does not exist.")
            if year.status != RecordStatus.ACTIVE.value:
                raise _validation(
                    "academic_year_id",
                    "The selected academic year is not active.",
                )
            external_reference = payload.external_reference.strip()
            if not external_reference:
                raise _validation(
                    "external_reference",
                    "The registrar reference is required.",
                )
            notes = (payload.notes or "").strip() or None
            rejection_reason = payload.rejection_reason
            if payload.outcome is RegistrarOutcome.REJECTED and rejection_reason is None:
                raise _validation("rejection_reason", "The rejection reason is required.")
            now = utc_now()

            thesis.registrar_reference = (
                external_reference
                if payload.outcome is RegistrarOutcome.CONFIRMED
                else thesis.registrar_reference
            )
            if payload.outcome is RegistrarOutcome.CONFIRMED:
                task.status = RegistrarTaskStatus.COMPLETED.value
                task.rejection_reason = None
                thesis.status = ThesisStatus.INSCRIBED.value
                event_type = RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED
                event_status = RegistrarEventStatus.APPLIED
            else:
                task.status = RegistrarTaskStatus.FAILED.value
                assert rejection_reason is not None
                task.rejection_reason = rejection_reason.value
                thesis.status = ThesisStatus.CANCELLED.value
                event_type = RegistrarEventType.THESIS_INSCRIPTION_REJECTED
                event_status = RegistrarEventStatus.REJECTED

            task.academic_year_id = year.id
            task.external_reference = external_reference
            task.notes = notes
            task.completed_by_user_id = actor.user_id
            task.completed_at = now

            event = RegistrarEvent(
                task_id=task.id,
                thesis_id=thesis.id,
                event_type=event_type.value,
                status=event_status.value,
                external_reference=external_reference,
                academic_year_id=year.id,
                rejection_reason=task.rejection_reason,
                notes=notes,
                dedupe_key=f"thesis-inscription-event:{task.id}:{external_reference}",
                created_by_user_id=actor.user_id,
                applied_at=now,
            )
            session.add(event)
            session.flush()
            topic = session.get(ThesisTopic, thesis.source_topic_id)
            request = None
            if payload.outcome is RegistrarOutcome.REJECTED:
                if topic is not None:
                    topic.status = ThesisTopicStatus.OPEN.value
                    topic.last_interest_at = now
                    topic.updated_at = now
                request = theses_repository.accepted_request_for_topic(
                    session,
                    thesis.source_topic_id,
                    thesis.student_id,
                )
                if request is not None:
                    request.status = TopicRequestStatus.PENDING.value
                session.flush()
            record_audit(
                session,
                action="registrar.task.completed",
                entity_type="registrar_task",
                entity_id=task.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "thesis_id": thesis.id,
                    "thesis_status": thesis.status,
                    "event_id": event.id,
                    "event_status": event.status,
                    "external_reference": external_reference,
                    "academic_year_id": year.id,
                    "rejection_reason": task.rejection_reason,
                    "topic_status": topic.status if topic is not None else None,
                    "request_status": request.status if request is not None else None,
                },
            )
            if payload.outcome is RegistrarOutcome.CONFIRMED:
                notify_student(
                    session,
                    student_id=thesis.student_id,
                    template=REGISTRAR_CONFIRMED_TEMPLATE,
                    variables={"title": thesis.title},
                    dedupe_key=f"registrar-confirmed:{task.id}:student",
                    aggregate_type="thesis",
                    aggregate_id=thesis.id,
                    request_id=context.request_id,
                    exclude_person_id=actor.user.person_id,
                )
                if topic is not None:
                    notify_teacher(
                        session,
                        teacher_id=topic.owner_teacher_id,
                        template=REGISTRAR_CONFIRMED_TEMPLATE,
                        variables={"title": thesis.title},
                        dedupe_key=f"registrar-confirmed:{task.id}:approver",
                        aggregate_type="thesis",
                        aggregate_id=thesis.id,
                        request_id=context.request_id,
                        exclude_person_id=actor.user.person_id,
                    )
            else:
                assert rejection_reason is not None
                for recipient in _thesis_recipients(session, thesis):
                    notify(
                        session,
                        recipient=recipient,
                        template=REGISTRAR_REJECTED_TEMPLATE,
                        variables={
                            "title": thesis.title,
                            "reason": _rejection_reason_text(
                                rejection_reason,
                                recipient.locale.value,
                            ),
                            "notes": notes or "",
                        },
                        dedupe_key=(f"registrar-rejected:{task.id}:{recipient.person_id}"),
                        aggregate_type="thesis",
                        aggregate_id=thesis.id,
                        request_id=context.request_id,
                        exclude_person_id=actor.user.person_id,
                    )
            return _task_detail(session, task)

    def reopen_task(
        self,
        actor: Actor,
        task_id: str,
        context: RequestContext,
    ) -> RegistrarTaskDetail:
        """Create a fresh inscription task after a registrar rejection."""

        self._require(actor, Permission.REGISTRAR_TASK_CORRECT)
        with self.database.write_session() as session:
            old_task = repository.get_task(session, task_id)
            if old_task is None:
                raise _not_found("The registrar task does not exist.")
            if old_task.status != RegistrarTaskStatus.FAILED.value:
                raise _conflict("Only a failed registrar task can be reopened.")
            thesis = repository.get_thesis(session, old_task.thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            if thesis.status != ThesisStatus.REGISTRAR_INSCRIPTION_REJECTED.value:
                raise _conflict("The thesis is not in a rejected registrar state.")
            if repository.pending_task_for_thesis(session, thesis.id) is not None:
                raise _conflict("The thesis already has a pending registrar task.")

            task = RegistrarTask(
                task_type=old_task.task_type,
                status=RegistrarTaskStatus.PENDING.value,
                thesis_id=thesis.id,
                student_registrar_user_id=old_task.student_registrar_user_id,
                student_name=old_task.student_name,
                degree_codes=old_task.degree_codes,
                title=old_task.title,
                modality=old_task.modality,
                credits=old_task.credits,
                approver_name=old_task.approver_name,
                confidentiality_status=old_task.confidentiality_status,
                academic_year_id=old_task.academic_year_id,
                dedupe_key=f"thesis-inscription:{thesis.id}:correction:{old_task.id}",
            )
            session.add(task)
            thesis.status = ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value
            thesis.registrar_reference = None
            try:
                session.flush()
            except IntegrityError as exc:
                raise _conflict("The registrar task was already reopened.") from exc
            record_audit(
                session,
                action="registrar.task.reopened",
                entity_type="registrar_task",
                entity_id=task.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before={"task_id": old_task.id, "status": old_task.status},
                after={
                    "task_id": task.id,
                    "thesis_id": thesis.id,
                    "thesis_status": thesis.status,
                },
            )
            return _task_detail(session, task)

    def _record_reconciliation(
        self,
        session: Session,
        actor: Actor,
        task: RegistrarTask,
        payload: RegistrarTaskComplete,
        context: RequestContext,
    ) -> RegistrarTaskDetail:
        """Preserve a late registrar fact without resurrecting a cancelled thesis."""

        existing = repository.get_event_for_task(session, task.id)
        if existing is not None:
            return _task_detail(session, task)
        if payload.version != task.version:
            raise _stale()
        year = repository.get_academic_year(session, payload.academic_year_id)
        if year is None:
            raise _not_found("The academic year does not exist.")
        external_reference = payload.external_reference.strip()
        if not external_reference:
            raise _validation(
                "external_reference",
                "The registrar reference is required.",
            )
        event = RegistrarEvent(
            task_id=task.id,
            thesis_id=task.thesis_id,
            event_type=(
                RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value
                if payload.outcome is RegistrarOutcome.CONFIRMED
                else RegistrarEventType.THESIS_INSCRIPTION_REJECTED.value
            ),
            status=RegistrarEventStatus.RECONCILIATION.value,
            external_reference=external_reference,
            academic_year_id=year.id,
            rejection_reason=(
                payload.rejection_reason.value if payload.rejection_reason is not None else None
            ),
            notes=(payload.notes or "").strip() or None,
            dedupe_key=f"thesis-inscription-event:{task.id}:{external_reference}",
            created_by_user_id=actor.user_id,
            applied_at=utc_now(),
        )
        task.status = RegistrarTaskStatus.CANCELLED.value
        session.add(event)
        session.flush()
        record_audit(
            session,
            action="registrar.event.reconciliation",
            entity_type="registrar_event",
            entity_id=event.id,
            actor_user_id=actor.user_id,
            request_id=context.request_id,
            ip_address=context.ip_address,
            after={
                "task_id": task.id,
                "thesis_id": task.thesis_id,
                "event_type": event.event_type,
                "external_reference": external_reference,
            },
        )
        return _task_detail(session, task)
