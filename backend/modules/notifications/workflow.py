"""Phase 1 workflow notifications written through the transactional outbox."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.identity.models import RoleAssignment, User
from backend.modules.identity.roles import Role
from backend.modules.notifications.contracts import EmailLocale
from backend.modules.notifications.models import OutboxEvent
from backend.modules.notifications.service import enqueue_email_in_transaction
from backend.modules.notifications.templates import EmailTemplate
from backend.modules.people.models import ExternalPerson, Person, Student, Teacher


@dataclass(frozen=True)
class Recipient:
    person_id: str
    email: str
    locale: EmailLocale


def _locale_for_person(person: Person) -> EmailLocale:
    account = person.account
    if account is None:
        return EmailLocale.CA
    try:
        return EmailLocale(account.locale)
    except ValueError:
        return EmailLocale.CA


def recipient_for_person(session: Session, person_id: str) -> Recipient | None:
    person = session.get(Person, person_id)
    if person is None or not person.email:
        return None
    return Recipient(
        person_id=person.id,
        email=person.email,
        locale=_locale_for_person(person),
    )


def person_id_for_user(session: Session, user_id: str | None) -> str | None:
    """Resolve the canonical person behind an authenticated user, when present."""

    if not user_id:
        return None
    user = session.get(User, user_id)
    return user.person_id if user is not None else None


def recipient_for_teacher(session: Session, teacher_id: str) -> Recipient | None:
    teacher = session.get(Teacher, teacher_id)
    if teacher is None:
        return None
    return recipient_for_person(session, teacher.person_id)


def recipient_for_student(session: Session, student_id: str) -> Recipient | None:
    student = session.get(Student, student_id)
    if student is None:
        return None
    return recipient_for_person(session, student.person_id)


def recipient_for_external(
    session: Session,
    external_person_id: str,
) -> Recipient | None:
    external = session.get(ExternalPerson, external_person_id)
    if external is None:
        return None
    return recipient_for_person(session, external.person_id)


def vice_dean_recipients(session: Session) -> list[Recipient]:
    users = session.scalars(
        select(User)
        .join(RoleAssignment, RoleAssignment.user_id == User.id)
        .where(
            RoleAssignment.role == Role.VICEDEAN.value,
            User.status == "ACTIVE",
        )
        .distinct()
    ).all()
    recipients: list[Recipient] = []
    for user in users:
        person = session.get(Person, user.person_id)
        if person is not None and person.email:
            recipients.append(
                Recipient(
                    person_id=person.id,
                    email=person.email,
                    locale=_locale_for_person(person),
                )
            )
    return recipients


def notify(
    session: Session,
    *,
    recipient: Recipient | None,
    template: EmailTemplate,
    variables: dict[str, Any],
    dedupe_key: str,
    aggregate_type: str,
    aggregate_id: str,
    request_id: str | None,
    exclude_person_id: str | None = None,
    max_attempts: int = 6,
) -> OutboxEvent | None:
    """Write an email intent in the caller's transaction.

    Workflow notifications never go to the person who performed the action.
    Security/account notifications do not use this helper and are unaffected.
    """

    if recipient is None:
        return None
    if exclude_person_id is not None and recipient.person_id == exclude_person_id:
        return None
    event, _ = enqueue_email_in_transaction(
        session,
        recipient=recipient.email,
        locale=recipient.locale,
        template_key=template.key,
        template_version=template.version,
        variables={
            **{key: str(value) for key, value in variables.items()},
            "recipient": recipient.email,
        },
        dedupe_key=dedupe_key,
        max_attempts=max_attempts,
        request_id=request_id,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
    )
    return event


def notify_teacher(
    session: Session,
    *,
    teacher_id: str,
    template: EmailTemplate,
    variables: dict[str, Any],
    dedupe_key: str,
    aggregate_type: str,
    aggregate_id: str,
    request_id: str | None,
    exclude_person_id: str | None = None,
) -> OutboxEvent | None:
    return notify(
        session,
        recipient=recipient_for_teacher(session, teacher_id),
        template=template,
        variables=variables,
        dedupe_key=dedupe_key,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        request_id=request_id,
        exclude_person_id=exclude_person_id,
    )


def notify_student(
    session: Session,
    *,
    student_id: str,
    template: EmailTemplate,
    variables: dict[str, Any],
    dedupe_key: str,
    aggregate_type: str,
    aggregate_id: str,
    request_id: str | None,
    exclude_person_id: str | None = None,
) -> OutboxEvent | None:
    return notify(
        session,
        recipient=recipient_for_student(session, student_id),
        template=template,
        variables=variables,
        dedupe_key=dedupe_key,
        aggregate_type=aggregate_type,
        aggregate_id=aggregate_id,
        request_id=request_id,
        exclude_person_id=exclude_person_id,
    )
