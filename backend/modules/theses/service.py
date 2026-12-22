"""Application services for topic requests and thesis creation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.admin import repository as admin_repository
from backend.modules.audit.service import record_audit
from backend.modules.committees.models import Committee, CommitteeMember
from backend.modules.dossier.grants import dossier_oversight_scope
from backend.modules.enrolment.models import ACTIVE_ATTEMPT_STATUSES, ThesisAttempt
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.models import User
from backend.modules.identity.overview import overview_access
from backend.modules.identity.roles import Permission, Role
from backend.modules.notifications.templates import (
    AGREEMENT_ADVISOR_ACCEPTED_TEMPLATE,
    AGREEMENT_STUDENT_ACCEPTED_TEMPLATE,
    AGREEMENT_STUDENT_WITHDRAWN_TEMPLATE,
    AGREEMENT_TUTOR_ACCEPTED_TEMPLATE,
    THESIS_AGREED_TEMPLATE,
    THESIS_DRAFT_REJECTED_TEMPLATE,
    TOPIC_REQUEST_ACCEPTED_TEMPLATE,
    TOPIC_REQUEST_ASSIGNED_OTHER_TEMPLATE,
    TOPIC_REQUEST_RECEIVED_TEMPLATE,
    TOPIC_REQUEST_REJECTED_TEMPLATE,
    TOPIC_REQUEST_REOPENED_TEMPLATE,
    TOPIC_REQUEST_WITHDRAWN_TEMPLATE,
)
from backend.modules.notifications.workflow import (
    notify_student,
    notify_teacher,
)
from backend.modules.people import repository as people_repository
from backend.modules.people.models import ExternalPerson, Person, Student, Teacher
from backend.modules.people.topic_access import require_topic_request_access
from backend.modules.reference import repository as reference_repository
from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    DefenceSlot,
    Degree,
    KnowledgeArea,
    Room,
    Term,
)
from backend.modules.registrar import repository as registrar_repository
from backend.modules.registrar.models import RegistrarEvent
from backend.modules.registrar.service import create_inscription_task_in_transaction
from backend.modules.reviews.eligibility import (
    exceptional_attempt_status_allowed,
    later_attempt_exists,
)
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.submissions.models import Submission, SubmissionVersion
from backend.modules.theses import repository
from backend.modules.theses.models import (
    Thesis,
    ThesisAgreement,
    ThesisDegree,
    ThesisSupervisor,
    TopicRequest,
)
from backend.modules.theses.schemas import (
    RequestListWorkspace,
    ThesisAgreementRead,
    ThesisAppointmentHistoryRead,
    ThesisAreaRead,
    ThesisAttemptHistoryRead,
    ThesisCommitteeMemberRead,
    ThesisCommitteeRead,
    ThesisDefenceRead,
    ThesisDegreeRead,
    ThesisEnrolmentRead,
    ThesisOverviewCallOptionRead,
    ThesisOverviewCommitteeRead,
    ThesisOverviewList,
    ThesisOverviewRead,
    ThesisOverviewSupervisorRead,
    ThesisProgressScope,
    ThesisRead,
    ThesisRegistrarRejectionRead,
    ThesisSupervisorRead,
    ThesisYourRoleRead,
    TopicRequestList,
    TopicRequestRead,
)
from backend.modules.topics import repository as topics_repository
from backend.modules.topics.models import ConfidentialityRequest, ThesisTopic
from backend.modules.topics.schemas import OverviewConfidentialityFilter
from backend.platform.db import Database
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
    validation as _validation,
)
from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeStatus,
    ConfidentialityStatus,
    DefenceAppointmentState,
    DefenceCallKind,
    DegreeKind,
    RecordStatus,
    RegistrarRejectionReason,
    SubmissionStatus,
    SubmissionVersionStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisModality,
    ThesisStatus,
    ThesisSupervisorRole,
    ThesisTopicStatus,
    ThesisVisibleState,
    TopicRequestClosedReason,
    TopicRequestStatus,
)
from backend.shared.time import utc_now


def _approver_teacher_id(session: Session, thesis_id: str) -> str | None:
    link = session.scalar(
        select(ThesisSupervisor).where(
            ThesisSupervisor.thesis_id == thesis_id,
            ThesisSupervisor.role.in_(
                [
                    ThesisSupervisorRole.ADVISOR.value,
                    ThesisSupervisorRole.TUTOR.value,
                ]
            ),
            ThesisSupervisor.teacher_id.is_not(None),
        )
    )
    return link.teacher_id if link is not None else None


_AGREEMENT_ROLES = {ThesisSupervisorRole.ADVISOR, ThesisSupervisorRole.TUTOR}


def _degree_credits(session: Session, degree: Degree) -> int:
    if degree.kind == DegreeKind.SINGLE.value:
        if degree.tfe_credits is None:
            raise _validation("degree_id", "The thesis degree needs TFE credits.")
        return degree.tfe_credits
    bases = reference_repository.base_degrees_for_double_degree(session, degree.id)
    if len(bases) != 2 or any(base.tfe_credits is None for base in bases):
        raise _validation("degree_id", "The double degree needs two configured base degrees.")
    return sum(base.tfe_credits or 0 for base in bases)


@dataclass(frozen=True)
class TopicRequestReadContext:
    """Batched data used by the topic-request lists."""

    topics: dict[str, ThesisTopic]
    degrees: dict[str, Degree]
    theses: dict[tuple[str, str], Thesis]
    students: dict[str, Student]
    rejections: dict[str, RegistrarEvent]


@dataclass(frozen=True)
class ThesisReadContext:
    """Batched data used by the single-thesis read model."""

    supervisors: list[ThesisSupervisor]
    teachers: dict[str, Teacher]
    external_persons: dict[str, ExternalPerson]
    agreement: ThesisAgreement | None
    student_person_id: str
    student_name: str
    student_email: str
    areas: dict[str, KnowledgeArea]
    confirmation: RegistrarEvent | None
    rejection: RegistrarEvent | None
    attempts: list[ThesisAttempt]
    current_attempt: ThesisAttempt | None
    degrees: list[ThesisDegree]
    committee: Committee | None
    committee_members: list[CommitteeMember]
    appointments: list[DefenceAppointment]
    calls: dict[str, DefenceCall]
    terms: dict[str, Term]
    academic_years: dict[str, AcademicYear]
    slots: dict[str, DefenceSlot]
    rooms: dict[str, Room]
    actor_teacher: Teacher | None


@dataclass(frozen=True)
class ThesisOverviewContext:
    """Batched data used by the thesis progress and oversight lists."""

    supervisors: dict[str, list[ThesisSupervisor]]
    teachers: dict[str, Teacher]
    external_persons: dict[str, ExternalPerson]
    confirmations: dict[str, RegistrarEvent]
    topics: dict[str, ThesisTopic]
    topic_owners: dict[str, Teacher]
    confidentiality: dict[str, ConfidentialityRequest]
    agreements: dict[str, ThesisAgreement]
    degrees: dict[str, list[ThesisDegree]]
    students: dict[str, Student]
    attempts: dict[str, ThesisAttempt]
    attempts_by_thesis: dict[str, list[ThesisAttempt]]
    committees: dict[str, Committee]
    committee_member_counts: dict[str, int]
    defences: dict[str, DefenceAppointment]
    slots: dict[str, DefenceSlot]
    rooms: dict[str, Room]
    calls: dict[str, DefenceCall]
    terms: dict[str, Term]
    academic_years: dict[str, AcademicYear]
    defended_retention_days: int


def _visible_state(
    thesis: Thesis,
    agreement: ThesisAgreement | None,
    attempt: ThesisAttempt | None,
) -> ThesisVisibleState:
    """Derive the one teacher-facing state used by the list and detail."""

    if thesis.status in (
        ThesisStatus.CANCELLED.value,
        ThesisStatus.REGISTRAR_INSCRIPTION_REJECTED.value,
    ):
        return ThesisVisibleState.CLOSED
    if attempt is not None:
        status = ThesisAttemptStatus(attempt.status)
        if status is ThesisAttemptStatus.DEFENDED:
            return ThesisVisibleState.DEFENDED
        if status is ThesisAttemptStatus.UNDER_REVIEW:
            return ThesisVisibleState.UNDER_REVIEW
        if status is ThesisAttemptStatus.APPROVED_FOR_DEFENCE:
            return ThesisVisibleState.APPROVED_FOR_DEFENCE
        if status is ThesisAttemptStatus.ENROLLED:
            return ThesisVisibleState.SUBMISSION_PENDING
        return ThesisVisibleState.CLOSED
    if thesis.status == ThesisStatus.INSCRIBED.value:
        return ThesisVisibleState.ENROLMENT_PENDING
    if thesis.status in (
        ThesisStatus.AGREED.value,
        ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value,
    ):
        return ThesisVisibleState.AWAITING_INSCRIPTION
    if thesis.status == ThesisStatus.DRAFT.value:
        if agreement is not None and agreement.student_accepted_at is not None:
            return ThesisVisibleState.AWAITING_INSCRIPTION
        return ThesisVisibleState.STUDENT_AGREEMENT_PENDING
    return ThesisVisibleState.CLOSED


class ThesisService:
    """Student requests, owner decisions, and thesis snapshots."""

    def __init__(self, database: Database, *, timezone: str = "Europe/Andorra") -> None:
        self.database = database
        self.timezone = timezone

    def _today(self) -> date:
        return datetime.now(ZoneInfo(self.timezone)).date()

    def _require(self, actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _forbidden("You do not have permission to perform this action.")

    def _student(self, session: Session, actor: Actor) -> Student:
        student = repository.student_for_person(session, actor.user.person_id)
        if student is None or student.status != RecordStatus.ACTIVE.value:
            raise _forbidden("An active Student profile is required.")
        return student

    def _active_teacher(self, session: Session, actor: Actor) -> Teacher:
        teacher = session.scalar(select(Teacher).where(Teacher.person_id == actor.user.person_id))
        if teacher is None or teacher.status != RecordStatus.ACTIVE.value:
            raise _forbidden("An active Teacher profile is required.")
        return teacher

    def _request_context(
        self,
        session: Session,
        requests: list[TopicRequest],
    ) -> TopicRequestReadContext:
        if not requests:
            return TopicRequestReadContext(
                topics={},
                degrees={},
                theses={},
                students={},
                rejections={},
            )
        topics = topics_repository.topics_by_ids(
            session,
            [request.topic_id for request in requests],
        )
        theses = repository.latest_theses_for_topic_students(
            session,
            [(request.topic_id, request.student_id) for request in requests],
        )
        rejected_thesis_ids = [
            thesis.id for thesis in theses.values() if thesis.status == ThesisStatus.CANCELLED.value
        ]
        return TopicRequestReadContext(
            topics=topics,
            degrees=reference_repository.degrees_by_ids(
                session,
                [request.degree_id for request in requests],
            ),
            theses=theses,
            students=people_repository.students_by_ids(
                session,
                [request.student_id for request in requests],
            ),
            rejections=registrar_repository.latest_rejections_for_theses(
                session,
                rejected_thesis_ids,
            ),
        )

    def _request_read(
        self,
        session: Session,
        request: TopicRequest,
        context: TopicRequestReadContext | None = None,
    ) -> TopicRequestRead:
        context = context if context is not None else self._request_context(session, [request])
        topic = context.topics.get(request.topic_id)
        if topic is None:
            raise _not_found("The topic does not exist.")
        degree = context.degrees.get(request.degree_id)
        thesis = context.theses.get((request.topic_id, request.student_id))
        thesis_registrar_rejection = (
            thesis is not None
            and thesis.status == ThesisStatus.CANCELLED.value
            and thesis.id in context.rejections
        )
        student = context.students.get(request.student_id)
        return TopicRequestRead(
            id=request.id,
            topic_id=request.topic_id,
            topic_title=topic.title,
            student_id=request.student_id,
            student_name=(
                student.person.display_name if student is not None else request.student_id
            ),
            student_short_name=(
                student.person.short_name if student is not None else request.student_id
            ),
            student_email=student.person.email if student is not None else "",
            degree_id=request.degree_id,
            degree_code=degree.code if degree is not None else request.degree_id,
            status=TopicRequestStatus(request.status),
            closed_reason=(
                TopicRequestClosedReason(request.closed_reason)
                if request.closed_reason is not None
                else None
            ),
            topic_status=ThesisTopicStatus(topic.status),
            thesis_id=thesis.id if thesis is not None else None,
            thesis_status=ThesisStatus(thesis.status) if thesis is not None else None,
            thesis_registrar_rejection=thesis_registrar_rejection,
            version=request.version,
            created_at=request.created_at,
            updated_at=request.updated_at,
        )

    def _request_reads(
        self,
        session: Session,
        requests: list[TopicRequest],
    ) -> list[TopicRequestRead]:
        if not requests:
            return []
        context = self._request_context(session, requests)
        return [self._request_read(session, request, context) for request in requests]

    def _thesis_context(
        self,
        session: Session,
        thesis: Thesis,
        actor: Actor,
        *,
        student: Student | None = None,
        student_person: Person | None = None,
        actor_teacher: Teacher | None = None,
        actor_teacher_known: bool = False,
    ) -> ThesisReadContext:
        supervisors = repository.thesis_supervisors(session, thesis.id)
        attempts_desc = list(
            session.scalars(
                select(ThesisAttempt)
                .where(ThesisAttempt.thesis_id == thesis.id)
                .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
            ).all()
        )
        current_attempt = next(
            (attempt for attempt in attempts_desc if attempt.status in ACTIVE_ATTEMPT_STATUSES),
            attempts_desc[0] if attempts_desc else None,
        )
        attempts = list(reversed(attempts_desc))

        committee: Committee | None = None
        committee_members: list[CommitteeMember] = []
        if current_attempt is not None:
            committee_rows = session.execute(
                select(Committee, CommitteeMember)
                .outerjoin(
                    CommitteeMember,
                    CommitteeMember.committee_id == Committee.id,
                )
                .where(
                    Committee.attempt_id == current_attempt.id,
                    Committee.status == CommitteeStatus.ACTIVE.value,
                )
                .order_by(
                    Committee.created_at.desc(),
                    Committee.id.desc(),
                    CommitteeMember.role,
                    CommitteeMember.id,
                )
            ).all()
            if committee_rows:
                committee = committee_rows[0][0]
                committee_members = [
                    member
                    for stored_committee, member in committee_rows
                    if stored_committee.id == committee.id and member is not None
                ]
                committee_members.sort(
                    key=lambda member: (
                        list(CommitteeMemberRole).index(CommitteeMemberRole(member.role)),
                        member.id,
                    )
                )

        teacher_ids = [link.teacher_id for link in supervisors if link.teacher_id is not None]
        teacher_ids.extend(member.teacher_id for member in committee_members)
        teachers = people_repository.teachers_by_ids(session, teacher_ids)
        external_persons = people_repository.external_persons_by_ids(
            session,
            [
                link.external_person_id
                for link in supervisors
                if link.external_person_id is not None
            ],
        )
        agreement = repository.agreement_for_thesis(session, thesis.id)

        if student is None:
            student_row = session.execute(
                select(Student, Person)
                .join(Person, Person.id == Student.person_id)
                .where(Student.id == thesis.student_id)
            ).first()
            if student_row is not None:
                student = student_row[0]
                student_person = student_row[1]
        if student is not None:
            person = student_person if student_person is not None else student.person
            student_person_id = student.person_id
            student_name = person.display_name
            student_email = person.email
        else:
            student_person_id = ""
            student_name = thesis.student_id
            student_email = ""

        area_ids = [thesis.main_area_id]
        if thesis.secondary_area_id is not None:
            area_ids.append(thesis.secondary_area_id)
        areas = reference_repository.areas_by_ids(session, area_ids)
        confirmation, rejection = registrar_repository.latest_confirmation_and_rejection_for_thesis(
            session,
            thesis.id,
        )
        degrees = repository.thesis_degrees(session, thesis.id)

        appointments: list[DefenceAppointment] = []
        calls: dict[str, DefenceCall] = {}
        slots: dict[str, DefenceSlot] = {}
        rooms: dict[str, Room] = {}
        if attempts:
            appointment_attempt_ids = [attempt.id for attempt in attempts]
            appointment_rows = session.execute(
                select(DefenceAppointment, DefenceSlot, Room, DefenceCall)
                .outerjoin(DefenceSlot, DefenceSlot.id == DefenceAppointment.slot_id)
                .outerjoin(Room, Room.id == DefenceAppointment.room_id)
                .outerjoin(DefenceCall, DefenceCall.id == DefenceAppointment.call_id)
                .where(DefenceAppointment.attempt_id.in_(appointment_attempt_ids))
                .order_by(
                    DefenceAppointment.created_at.asc(),
                    DefenceAppointment.id.asc(),
                )
            ).all()
            for appointment, slot, room, call in appointment_rows:
                appointments.append(appointment)
                if slot is not None:
                    slots[slot.id] = slot
                if room is not None:
                    rooms[room.id] = room
                if call is not None:
                    calls[call.id] = call
        missing_call_ids = {attempt.call_id for attempt in attempts} - calls.keys()
        if missing_call_ids:
            for call in session.scalars(
                select(DefenceCall).where(DefenceCall.id.in_(missing_call_ids))
            ).all():
                calls[call.id] = call
        terms: dict[str, Term] = {}
        academic_years: dict[str, AcademicYear] = {}
        term_ids = {call.term_id for call in calls.values()}
        if term_ids:
            for term in session.scalars(select(Term).where(Term.id.in_(term_ids))).all():
                terms[term.id] = term
        year_ids = {term.academic_year_id for term in terms.values()}
        if year_ids:
            for year in session.scalars(
                select(AcademicYear).where(AcademicYear.id.in_(year_ids))
            ).all():
                academic_years[year.id] = year
        resolved_actor_teacher = (
            actor_teacher
            if actor_teacher_known
            else session.scalar(select(Teacher).where(Teacher.person_id == actor.user.person_id))
        )
        return ThesisReadContext(
            supervisors=supervisors,
            teachers=teachers,
            external_persons=external_persons,
            agreement=agreement,
            student_person_id=student_person_id,
            student_name=student_name,
            student_email=student_email,
            areas=areas,
            confirmation=confirmation,
            rejection=rejection,
            attempts=attempts,
            current_attempt=current_attempt,
            degrees=degrees,
            committee=committee,
            committee_members=committee_members,
            appointments=appointments,
            calls=calls,
            terms=terms,
            academic_years=academic_years,
            slots=slots,
            rooms=rooms,
            actor_teacher=resolved_actor_teacher,
        )

    @staticmethod
    def _your_role(context: ThesisReadContext) -> ThesisYourRoleRead | None:
        teacher = context.actor_teacher
        if teacher is None:
            return None
        for link in context.supervisors:
            if link.teacher_id != teacher.id:
                continue
            role = ThesisSupervisorRole(link.role)
            return ThesisYourRoleRead(role=role, can_act=role in _AGREEMENT_ROLES)
        return None

    @staticmethod
    def _enrolment_read(context: ThesisReadContext) -> ThesisEnrolmentRead | None:
        attempt = context.current_attempt
        if attempt is None:
            return None
        call = context.calls.get(attempt.call_id)
        if call is None:
            return None
        term = context.terms.get(call.term_id)
        if term is None:
            return None
        academic_year = context.academic_years.get(term.academic_year_id)
        if academic_year is None:
            return None
        return ThesisEnrolmentRead(
            attempt_id=attempt.id,
            source=ThesisAttemptEnrolmentSource(attempt.enrolment_source),
            enrolment_confirmed_at=attempt.enrolment_confirmed_at,
            call_code=call.code,
            call_name=call.name,
            call_kind=DefenceCallKind(call.kind),
            term_code=term.code,
            term_name=term.name,
            academic_year_code=academic_year.code,
        )

    @staticmethod
    def _committee_read(context: ThesisReadContext) -> ThesisCommitteeRead | None:
        committee = context.committee
        if committee is None:
            return None
        reads: list[ThesisCommitteeMemberRead] = []
        for member in context.committee_members:
            teacher = context.teachers.get(member.teacher_id)
            reads.append(
                ThesisCommitteeMemberRead(
                    member_id=member.id,
                    teacher_id=member.teacher_id,
                    display_name=(
                        teacher.person.display_name if teacher is not None else member.teacher_id
                    ),
                    role=CommitteeMemberRole(member.role),
                )
            )
        return ThesisCommitteeRead(
            id=committee.id,
            status=CommitteeStatus(committee.status),
            created_at=committee.created_at,
            members=reads,
        )

    @staticmethod
    def _defence_read(
        context: ThesisReadContext,
        *,
        include_provisional: bool,
    ) -> ThesisDefenceRead | None:
        attempt = context.current_attempt
        if attempt is None:
            return None
        states = [DefenceAppointmentState.CONFIRMED.value]
        if include_provisional:
            states.append(DefenceAppointmentState.PROVISIONAL.value)
        matching = [
            appointment
            for appointment in context.appointments
            if appointment.attempt_id == attempt.id and appointment.state in states
        ]
        if not matching:
            return None
        appointment = matching[-1]
        slot = context.slots.get(appointment.slot_id)
        room = context.rooms.get(appointment.room_id)
        call = context.calls.get(appointment.call_id)
        if slot is None or room is None or call is None:
            return None
        return ThesisDefenceRead(
            id=appointment.id,
            state=DefenceAppointmentState(appointment.state),
            slot_date=slot.slot_date,
            start_time=slot.start_time,
            end_time=slot.end_time,
            room_code=room.code,
            room_name=room.name,
            call_code=call.code,
            call_name=call.name,
            confirmed_at=appointment.confirmed_at,
        )

    @staticmethod
    def _attempt_history_reads(
        context: ThesisReadContext,
    ) -> list[ThesisAttemptHistoryRead]:
        """Return the durable attempt and appointment history for a thesis."""

        if not context.attempts:
            return []
        appointments_by_attempt: dict[str, list[ThesisAppointmentHistoryRead]] = {}
        for appointment in context.appointments:
            slot = context.slots.get(appointment.slot_id)
            room = context.rooms.get(appointment.room_id)
            call = context.calls.get(appointment.call_id)
            if slot is None or room is None or call is None:
                continue
            appointments_by_attempt.setdefault(appointment.attempt_id, []).append(
                ThesisAppointmentHistoryRead(
                    id=appointment.id,
                    state=DefenceAppointmentState(appointment.state),
                    slot_date=slot.slot_date,
                    start_time=slot.start_time,
                    end_time=slot.end_time,
                    room_code=room.code,
                    room_name=room.name,
                    call_code=call.code,
                    call_name=call.name,
                    confirmed_at=appointment.confirmed_at,
                    cancelled_at=appointment.cancelled_at,
                    cancel_reason=appointment.cancel_reason,
                    superseded_by_id=appointment.superseded_by_id,
                )
            )

        reads: list[ThesisAttemptHistoryRead] = []
        for attempt in context.attempts:
            call = context.calls.get(attempt.call_id)
            if call is None:
                continue
            reads.append(
                ThesisAttemptHistoryRead(
                    id=attempt.id,
                    term_enrolment_id=attempt.term_enrolment_id,
                    call_id=attempt.call_id,
                    call_code=call.code,
                    call_name=call.name,
                    call_kind=DefenceCallKind(call.kind),
                    status=ThesisAttemptStatus(attempt.status),
                    enrolment_source=ThesisAttemptEnrolmentSource(attempt.enrolment_source),
                    enrolment_confirmed_at=attempt.enrolment_confirmed_at,
                    additional_call_eligible_at=attempt.additional_call_eligible_at,
                    cancellation_reason=attempt.cancellation_reason,
                    submitted_at=attempt.submitted_at,
                    approved_at=attempt.approved_at,
                    expired_at=attempt.expired_at,
                    expiry_reason=attempt.expiry_reason,
                    defended_at=attempt.defended_at,
                    closed_at=attempt.closed_at,
                    close_reason=attempt.close_reason,
                    cancelled_at=attempt.cancelled_at,
                    appointments=appointments_by_attempt.get(attempt.id, []),
                )
            )
        return reads

    def _thesis_read(
        self,
        session: Session,
        thesis: Thesis,
        actor: Actor,
        *,
        student: Student | None = None,
        student_person: Person | None = None,
        actor_teacher: Teacher | None = None,
        actor_teacher_known: bool = False,
    ) -> ThesisRead:
        context = self._thesis_context(
            session,
            thesis,
            actor,
            student=student,
            student_person=student_person,
            actor_teacher=actor_teacher,
            actor_teacher_known=actor_teacher_known,
        )
        supervisors: list[ThesisSupervisorRead] = []
        for link in context.supervisors:
            if link.teacher_id is not None:
                teacher = context.teachers.get(link.teacher_id)
                display_name = (
                    teacher.person.display_name if teacher is not None else link.teacher_id
                )
                organisation = None
                email = teacher.person.email if teacher is not None else None
            else:
                external = (
                    context.external_persons.get(link.external_person_id)
                    if link.external_person_id is not None
                    else None
                )
                display_name = (
                    external.person.display_name
                    if external is not None
                    else (link.external_person_id or "")
                )
                organisation = external.organisation if external is not None else None
                email = external.person.email if external is not None else None
            supervisors.append(
                ThesisSupervisorRead(
                    role=ThesisSupervisorRole(link.role),
                    teacher_id=link.teacher_id,
                    external_person_id=link.external_person_id,
                    display_name=display_name or "",
                    organisation=organisation,
                    email=email,
                )
            )
        main_area = context.areas.get(thesis.main_area_id)
        if main_area is None:
            raise _conflict("The thesis main area no longer exists.")
        secondary_area = (
            context.areas.get(thesis.secondary_area_id)
            if thesis.secondary_area_id is not None
            else None
        )
        include_provisional = Role.STUDENT not in actor.roles
        attempt = context.current_attempt
        return ThesisRead(
            your_role=self._your_role(context),
            id=thesis.id,
            student_id=thesis.student_id,
            student_person_id=context.student_person_id,
            student_name=context.student_name,
            student_email=context.student_email,
            source_topic_id=thesis.source_topic_id,
            degree_id=thesis.degree_id,
            status=ThesisStatus(thesis.status),
            title=thesis.title,
            abstract=thesis.abstract,
            modality=ThesisModality(thesis.modality),
            main_area_id=thesis.main_area_id,
            main_area=ThesisAreaRead(
                id=main_area.id,
                code=main_area.code,
                name=main_area.name,
            ),
            secondary_area_id=thesis.secondary_area_id,
            secondary_area=(
                ThesisAreaRead(
                    id=secondary_area.id,
                    code=secondary_area.code,
                    name=secondary_area.name,
                )
                if secondary_area is not None
                else None
            ),
            credits=thesis.credits,
            registrar_reference=thesis.registrar_reference,
            degrees=[
                ThesisDegreeRead(
                    degree_id=row.degree_id,
                    kind=ThesisDegreeKind(row.kind),
                    code=row.code,
                    name=row.name,
                    level=row.level,
                    tfe_credits=row.tfe_credits,
                )
                for row in context.degrees
                if row.kind == ThesisDegreeKind.PRIMARY.value
            ],
            supervisors=supervisors,
            visible_state=_visible_state(thesis, context.agreement, attempt),
            agreement=(
                ThesisAgreementRead(
                    id=context.agreement.id,
                    student_accepted_at=context.agreement.student_accepted_at,
                    approver_accepted_at=context.agreement.approver_accepted_at,
                    student_accepted_by_user_id=context.agreement.student_accepted_by_user_id,
                    approver_accepted_by_user_id=context.agreement.approver_accepted_by_user_id,
                    student_accepted_thesis_version=(
                        context.agreement.student_accepted_thesis_version
                    ),
                    approver_accepted_thesis_version=(
                        context.agreement.approver_accepted_thesis_version
                    ),
                    version=context.agreement.version,
                )
                if context.agreement is not None
                else None
            ),
            registrar_confirmed_at=(
                context.confirmation.applied_at or context.confirmation.created_at
                if context.confirmation is not None
                else None
            ),
            registrar_rejection=(
                ThesisRegistrarRejectionRead(
                    reason=RegistrarRejectionReason(context.rejection.rejection_reason),
                    notes=context.rejection.notes,
                    external_reference=context.rejection.external_reference,
                    rejected_at=(context.rejection.applied_at or context.rejection.created_at),
                )
                if context.rejection is not None and context.rejection.rejection_reason is not None
                else None
            ),
            enrolment=self._enrolment_read(context),
            committee=self._committee_read(context),
            defence=self._defence_read(
                context,
                include_provisional=include_provisional,
            ),
            attempts=self._attempt_history_reads(context),
            version=thesis.version,
            created_at=thesis.created_at,
            updated_at=thesis.updated_at,
        )

    def create_request(
        self,
        actor: Actor,
        *,
        topic_id: str,
        context: RequestContext,
    ) -> TopicRequestRead:
        self._require(actor, Permission.TOPIC_REQUEST)
        try:
            with self.database.write_session() as session:
                student = self._student(session, actor)
                require_topic_request_access(session, student_id=student.id)
                degree = repository.degree_by_id(session, student.degree_id)
                if degree is None or degree.status != RecordStatus.ACTIVE.value:
                    raise _validation(
                        "degree_id",
                        "The student's degree is not active.",
                    )
                topic = topics_repository.get_topic(session, topic_id)
                if topic is None:
                    raise _not_found("The topic does not exist.")
                if topic.status != ThesisTopicStatus.OPEN.value:
                    raise _conflict("Only published topics accept requests.")
                if student.degree_id not in topics_repository.topic_degree_ids(session, topic.id):
                    raise _validation(
                        "topic_id",
                        "This topic is not offered to your degree.",
                    )
                active_request = repository.active_request_for_student(session, student.id)
                if active_request is not None:
                    raise _conflict(
                        "You already have an active topic request or an assigned thesis."
                    )
                previous_request = repository.request_for_student_topic(
                    session,
                    student.id,
                    topic.id,
                )
                if previous_request is not None:
                    if (
                        previous_request.status != TopicRequestStatus.CANCELLED.value
                        or previous_request.closed_reason
                        != TopicRequestClosedReason.TOPIC_ASSIGNED_OTHER.value
                    ):
                        raise _conflict("You have already requested this topic.")
                    previous_request.status = TopicRequestStatus.PENDING.value
                    previous_request.closed_reason = None
                    previous_request.degree_id = student.degree_id
                    previous_request.updated_at = utc_now()
                    topic.last_interest_at = utc_now()
                    session.flush()
                    record_audit(
                        session,
                        action="topics.request.reopened",
                        entity_type="topic_request",
                        entity_id=previous_request.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        after={"topic_id": topic.id, "degree_id": student.degree_id},
                    )
                    notify_teacher(
                        session,
                        teacher_id=topic.owner_teacher_id,
                        template=TOPIC_REQUEST_RECEIVED_TEMPLATE,
                        variables={
                            "title": topic.title,
                            "student": student.person.display_name,
                        },
                        dedupe_key=(
                            f"topic-request-received:{previous_request.id}:"
                            f"reopened:{previous_request.version}"
                        ),
                        aggregate_type="topic_request",
                        aggregate_id=previous_request.id,
                        request_id=context.request_id,
                        exclude_person_id=actor.user.person_id,
                    )
                    return self._request_read(session, previous_request)
                request = TopicRequest(
                    topic_id=topic.id,
                    student_id=student.id,
                    degree_id=student.degree_id,
                )
                session.add(request)
                topic.last_interest_at = utc_now()
                session.flush()
                record_audit(
                    session,
                    action="topics.request.created",
                    entity_type="topic_request",
                    entity_id=request.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={"topic_id": topic.id, "degree_id": student.degree_id},
                )
                notify_teacher(
                    session,
                    teacher_id=topic.owner_teacher_id,
                    template=TOPIC_REQUEST_RECEIVED_TEMPLATE,
                    variables={
                        "title": topic.title,
                        "student": student.person.display_name,
                    },
                    dedupe_key=f"topic-request-received:{request.id}",
                    aggregate_type="topic_request",
                    aggregate_id=request.id,
                    request_id=context.request_id,
                    exclude_person_id=actor.user.person_id,
                )
                return self._request_read(session, request)
        except IntegrityError as exc:
            raise _conflict("An active request already exists for this student.") from exc

    def list_requests(
        self,
        actor: Actor,
        *,
        topic_id: str | None,
        workspace: RequestListWorkspace | None,
        status: TopicRequestStatus | None,
        topic_status: ThesisTopicStatus | None = None,
        active_only: bool = False,
        limit: int,
        offset: int,
    ) -> TopicRequestList:
        self._require(actor, Permission.TOPIC_READ)
        with self.database.read_session() as session:
            elevated = any(
                role.value in {"VICEDEAN", "CLERK_ADMIN", "CLERK_PLAIN"} for role in actor.roles
            )
            topic_ids: list[str] | None = None
            student_id: str | None = None
            if workspace is RequestListWorkspace.STUDENT:
                if not any(role.value == "STUDENT" for role in actor.roles):
                    raise _forbidden("The Student workspace is not available for this account.")
                student = self._student(session, actor)
                student_id = student.id
            elif workspace is RequestListWorkspace.TEACHER:
                teacher = session.scalar(
                    select(Teacher).where(Teacher.person_id == actor.user.person_id)
                )
                if teacher is None:
                    raise _forbidden("The Teacher workspace is not available for this account.")
                if topic_id is not None:
                    topic = topics_repository.get_topic(session, topic_id)
                    if topic is None:
                        raise _not_found("The topic does not exist.")
                    if topic.owner_teacher_id != teacher.id:
                        raise _forbidden("Only the topic owner can see these requests.")
                    topic_ids = [topic_id]
                else:
                    topic_ids = repository.topic_ids_for_owner(session, teacher.id)
            elif not actor.is_superuser and not elevated:
                teacher = session.scalar(
                    select(Teacher).where(Teacher.person_id == actor.user.person_id)
                )
                if teacher is not None:
                    if topic_id is not None:
                        topic = topics_repository.get_topic(session, topic_id)
                        if topic is None:
                            raise _not_found("The topic does not exist.")
                        if topic.owner_teacher_id != teacher.id:
                            raise _forbidden("Only the topic owner can see these requests.")
                        topic_ids = [topic_id]
                    else:
                        topic_ids = repository.topic_ids_for_owner(session, teacher.id)
                elif any(role.value == "STUDENT" for role in actor.roles):
                    student = self._student(session, actor)
                    student_id = student.id
                else:
                    raise _forbidden("An active Teacher or Student profile is required.")
            rows, total = repository.list_requests(
                session,
                topic_id=topic_id,
                topic_ids=topic_ids,
                student_id=student_id,
                status=status,
                topic_status=topic_status,
                active_only=active_only,
                limit=limit,
                offset=offset,
            )
            return TopicRequestList(
                items=self._request_reads(session, rows),
                total=total,
                limit=limit,
                offset=offset,
            )

    def accept_request(
        self,
        actor: Actor,
        *,
        request_id: str,
        context: RequestContext,
    ) -> ThesisRead:
        self._require(actor, Permission.TOPIC_DECIDE)
        try:
            with self.database.write_session() as session:
                request = repository.get_request(session, request_id)
                if request is None:
                    raise _not_found("The topic request does not exist.")
                teacher = self._active_teacher(session, actor)
                topic = topics_repository.get_topic(session, request.topic_id)
                if topic is None:
                    raise _not_found("The topic does not exist.")
                if topic.owner_teacher_id != teacher.id:
                    raise _forbidden("Only the topic owner can accept requests.")
                if topic.status != ThesisTopicStatus.OPEN.value:
                    raise _conflict("The topic is not published.")
                if request.status != TopicRequestStatus.PENDING.value:
                    raise _conflict("This request is no longer pending.")
                student = session.get(Student, request.student_id)
                if student is None or student.status != RecordStatus.ACTIVE.value:
                    raise _validation("student_id", "The student is not active.")
                degree = repository.degree_by_id(session, request.degree_id)
                if degree is None or degree.status != RecordStatus.ACTIVE.value:
                    raise _validation("degree_id", "The requested degree is not active.")
                if request.degree_id != student.degree_id:
                    raise _validation("degree_id", "The request degree does not match the student.")

                thesis = self._create_thesis(
                    session,
                    topic=topic,
                    request=request,
                    student=student,
                    degree=degree,
                    approver_user_id=actor.user_id,
                )
                request.status = TopicRequestStatus.ACCEPTED.value
                topic.status = ThesisTopicStatus.ASSIGNED.value
                other_requests = [
                    other
                    for other in repository.pending_requests_for_topic(session, topic.id)
                    if other.id != request.id
                ]
                for other in other_requests:
                    other.status = TopicRequestStatus.CANCELLED.value
                    other.closed_reason = TopicRequestClosedReason.TOPIC_ASSIGNED_OTHER.value
                    other.updated_at = utc_now()
                session.flush()
                record_audit(
                    session,
                    action="topics.request.accepted",
                    entity_type="topic_request",
                    entity_id=request.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={"thesis_id": thesis.id, "topic_id": topic.id},
                )
                notify_student(
                    session,
                    student_id=student.id,
                    template=TOPIC_REQUEST_ACCEPTED_TEMPLATE,
                    variables={"title": topic.title},
                    dedupe_key=f"topic-request-accepted:{request.id}",
                    aggregate_type="topic_request",
                    aggregate_id=request.id,
                    request_id=context.request_id,
                    exclude_person_id=actor.user.person_id,
                )
                for other in other_requests:
                    record_audit(
                        session,
                        action="topics.request.closed_assigned_other",
                        entity_type="topic_request",
                        entity_id=other.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        after={
                            "topic_id": topic.id,
                            "accepted_request_id": request.id,
                            "status": other.status,
                            "closed_reason": other.closed_reason,
                        },
                    )
                    notify_student(
                        session,
                        student_id=other.student_id,
                        template=TOPIC_REQUEST_ASSIGNED_OTHER_TEMPLATE,
                        variables={"title": topic.title},
                        dedupe_key=f"topic-request-assigned-other:{other.id}",
                        aggregate_type="topic_request",
                        aggregate_id=other.id,
                        request_id=context.request_id,
                        exclude_person_id=actor.user.person_id,
                    )
                return self._thesis_read(session, thesis, actor)
        except IntegrityError as exc:
            raise _conflict("The request could not be accepted.") from exc

    def _create_thesis(
        self,
        session: Session,
        *,
        topic: ThesisTopic,
        request: TopicRequest,
        student: Student,
        degree: Degree,
        approver_user_id: str,
    ) -> Thesis:
        credits = _degree_credits(session, degree)
        thesis = Thesis(
            student_id=student.id,
            source_topic_id=topic.id,
            degree_id=degree.id,
            title=topic.title,
            abstract=topic.abstract,
            modality=topic.modality,
            main_area_id=topic.main_area_id,
            secondary_area_id=topic.secondary_area_id,
            credits=credits,
            status=ThesisStatus.DRAFT.value,
        )
        session.add(thesis)
        session.flush()

        session.add(
            ThesisDegree(
                thesis_id=thesis.id,
                degree_id=degree.id,
                kind=ThesisDegreeKind.PRIMARY.value,
                code=degree.code,
                name=degree.name,
                level=degree.level,
                tfe_credits=credits,
            )
        )

        owner = session.get(Teacher, topic.owner_teacher_id)
        if owner is None:
            raise _validation("topic_id", "The topic owner no longer exists.")
        if topic.modality == ThesisModality.A.value:
            session.add(
                ThesisSupervisor(
                    thesis_id=thesis.id,
                    role=ThesisSupervisorRole.ADVISOR.value,
                    teacher_id=owner.id,
                )
            )
            coadvisor, _ = topics_repository.coadvisor_for_topic(session, topic.id)
            if coadvisor is not None:
                session.add(
                    ThesisSupervisor(
                        thesis_id=thesis.id,
                        role=ThesisSupervisorRole.CO_ADVISOR.value,
                        teacher_id=coadvisor.teacher_id,
                        external_person_id=coadvisor.external_person_id,
                    )
                )
        else:
            session.add(
                ThesisSupervisor(
                    thesis_id=thesis.id,
                    role=ThesisSupervisorRole.TUTOR.value,
                    teacher_id=owner.id,
                )
            )
            external = topics_repository.external_advisor_for_topic(session, topic.id)
            if external is None:
                raise _validation(
                    "external_advisor_id",
                    "A modality B thesis needs an external advisor.",
                )
            session.add(
                ThesisSupervisor(
                    thesis_id=thesis.id,
                    role=ThesisSupervisorRole.ADVISOR.value,
                    external_person_id=external.id,
                )
            )
        session.add(
            ThesisAgreement(
                thesis_id=thesis.id,
                approver_accepted_at=thesis.created_at,
                approver_accepted_by_user_id=approver_user_id,
                approver_accepted_thesis_version=thesis.version,
            )
        )
        return thesis

    def reject_request(
        self,
        actor: Actor,
        *,
        request_id: str,
        context: RequestContext,
    ) -> TopicRequestRead:
        self._require(actor, Permission.TOPIC_DECIDE)
        with self.database.write_session() as session:
            request = repository.get_request(session, request_id)
            if request is None:
                raise _not_found("The topic request does not exist.")
            teacher = self._active_teacher(session, actor)
            topic = topics_repository.get_topic(session, request.topic_id)
            if topic is None:
                raise _not_found("The topic does not exist.")
            if topic.owner_teacher_id != teacher.id:
                raise _forbidden("Only the topic owner can reject requests.")
            if request.status != TopicRequestStatus.PENDING.value:
                raise _conflict("This request is no longer pending.")
            request.status = TopicRequestStatus.REJECTED.value
            session.flush()
            record_audit(
                session,
                action="topics.request.rejected",
                entity_type="topic_request",
                entity_id=request.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"status": request.status},
            )
            notify_student(
                session,
                student_id=request.student_id,
                template=TOPIC_REQUEST_REJECTED_TEMPLATE,
                variables={"title": topic.title},
                dedupe_key=f"topic-request-rejected:{request.id}",
                aggregate_type="topic_request",
                aggregate_id=request.id,
                request_id=context.request_id,
                exclude_person_id=actor.user.person_id,
            )
            return self._request_read(session, request)

    def withdraw_request(
        self,
        actor: Actor,
        *,
        request_id: str,
        context: RequestContext,
    ) -> TopicRequestRead:
        self._require(actor, Permission.TOPIC_REQUEST)
        with self.database.write_session() as session:
            request = repository.get_request(session, request_id)
            if request is None:
                raise _not_found("The topic request does not exist.")
            student = self._student(session, actor)
            if request.student_id != student.id:
                raise _forbidden("Only the requesting student can withdraw this request.")
            if request.status != TopicRequestStatus.PENDING.value:
                raise _conflict("Only a pending request can be withdrawn.")
            topic = topics_repository.get_topic(session, request.topic_id)
            if topic is None:
                raise _not_found("The topic does not exist.")
            request.status = TopicRequestStatus.CANCELLED.value
            session.flush()
            record_audit(
                session,
                action="topics.request.withdrawn",
                entity_type="topic_request",
                entity_id=request.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"status": request.status},
            )
            notify_teacher(
                session,
                teacher_id=topic.owner_teacher_id,
                template=TOPIC_REQUEST_WITHDRAWN_TEMPLATE,
                variables={
                    "title": topic.title,
                    "student": student.person.display_name,
                },
                dedupe_key=f"topic-request-withdrawn:{request.id}",
                aggregate_type="topic_request",
                aggregate_id=request.id,
                request_id=context.request_id,
                exclude_person_id=actor.user.person_id,
            )
            return self._request_read(session, request)

    def reject_draft_thesis(
        self,
        actor: Actor,
        *,
        thesis_id: str,
        context: RequestContext,
    ) -> None:
        self._require(actor, Permission.THESIS_ACCEPT)
        with self.database.write_session() as session:
            thesis = repository.get_thesis(session, thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            student = repository.student_for_person(session, actor.user.person_id)
            if student is None or thesis.student_id != student.id:
                raise _forbidden("Only the student can reject this thesis draft.")
            if thesis.status != ThesisStatus.DRAFT.value:
                raise _conflict("Only a DRAFT thesis can be rejected.")
            agreement = repository.agreement_for_thesis(session, thesis.id)
            if agreement is None:
                raise _conflict("The thesis has no agreement record.")
            if agreement.student_accepted_at is not None:
                raise _conflict("The student has already accepted this thesis.")
            topic = topics_repository.get_topic(session, thesis.source_topic_id)
            if topic is None:
                raise _not_found("The topic does not exist.")
            if topic.status != ThesisTopicStatus.ASSIGNED.value:
                raise _conflict("The topic is not assigned to this thesis.")
            request = repository.accepted_request_for_topic(
                session,
                topic.id,
                student.id,
            )
            if request is None:
                raise _conflict("The accepted topic request no longer exists.")

            student_name = repository.student_name(session, student.id)
            request_id = request.id
            thesis_title = thesis.title
            topic_id = topic.id
            session.delete(thesis)
            request.status = TopicRequestStatus.REJECTED.value
            topic.status = ThesisTopicStatus.OPEN.value
            topic.last_interest_at = utc_now()
            topic.updated_at = utc_now()
            session.flush()
            notify_teacher(
                session,
                teacher_id=topic.owner_teacher_id,
                template=THESIS_DRAFT_REJECTED_TEMPLATE,
                variables={"title": thesis_title, "student": student_name},
                dedupe_key=f"thesis-draft-rejected:{thesis_id}",
                aggregate_type="thesis",
                aggregate_id=thesis_id,
                request_id=context.request_id,
                exclude_person_id=actor.user.person_id,
            )
            for interested in repository.assigned_other_closed_requests_for_topic(
                session,
                topic.id,
            ):
                notify_student(
                    session,
                    student_id=interested.student_id,
                    template=TOPIC_REQUEST_REOPENED_TEMPLATE,
                    variables={"title": thesis_title},
                    dedupe_key=(
                        f"topic-request-reopened:{interested.id}:draft-rejected:{thesis_id}"
                    ),
                    aggregate_type="topic_request",
                    aggregate_id=interested.id,
                    request_id=context.request_id,
                    exclude_person_id=actor.user.person_id,
                )
            record_audit(
                session,
                action="theses.draft.rejected",
                entity_type="thesis",
                entity_id=thesis_id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "topic_id": topic_id,
                    "request_id": request_id,
                    "request_status": request.status,
                    "student_id": student.id,
                    "topic_status": topic.status,
                },
            )

    def accept_agreement(
        self,
        actor: Actor,
        *,
        thesis_id: str,
        context: RequestContext,
    ) -> ThesisRead:
        self._require(actor, Permission.THESIS_ACCEPT)
        with self.database.write_session() as session:
            thesis = repository.get_thesis(session, thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            if thesis.status != ThesisStatus.DRAFT.value:
                raise _conflict("Only a DRAFT thesis can be accepted.")
            agreement = repository.agreement_for_thesis(session, thesis.id)
            if agreement is None:
                raise _conflict("The thesis has no agreement record.")

            student = repository.student_for_person(session, actor.user.person_id)
            teacher = session.scalar(
                select(Teacher).where(Teacher.person_id == actor.user.person_id)
            )
            now = utc_now()
            if student is not None and thesis.student_id == student.id:
                if student.status != RecordStatus.ACTIVE.value:
                    raise _forbidden("The student profile is not active.")
                if agreement.student_accepted_at is not None:
                    raise _conflict("The student has already accepted this agreement.")
                agreement.student_accepted_at = now
                agreement.student_accepted_by_user_id = actor.user_id
                agreement.student_accepted_thesis_version = thesis.version
                if agreement.approver_accepted_at is None:
                    owner_teacher_id = _approver_teacher_id(session, thesis.id)
                    owner = (
                        session.get(Teacher, owner_teacher_id)
                        if owner_teacher_id is not None
                        else None
                    )
                    owner_user = (
                        session.scalar(select(User).where(User.person_id == owner.person_id))
                        if owner is not None
                        else None
                    )
                    agreement.approver_accepted_at = thesis.created_at
                    agreement.approver_accepted_by_user_id = (
                        owner_user.id if owner_user is not None else None
                    )
                    agreement.approver_accepted_thesis_version = thesis.version
                actor_role = "student"
            elif teacher is not None and teacher.status == RecordStatus.ACTIVE.value:
                supervisor = session.scalar(
                    select(ThesisSupervisor).where(
                        ThesisSupervisor.thesis_id == thesis.id,
                        ThesisSupervisor.teacher_id == teacher.id,
                        ThesisSupervisor.role.in_(
                            [
                                ThesisSupervisorRole.ADVISOR.value,
                                ThesisSupervisorRole.TUTOR.value,
                            ]
                        ),
                    )
                )
                if supervisor is None:
                    raise _forbidden("Only the advisor or tutor can accept this agreement.")
                if agreement.approver_accepted_at is not None:
                    raise _conflict("The approver has already accepted this agreement.")
                agreement.approver_accepted_at = now
                agreement.approver_accepted_by_user_id = actor.user_id
                agreement.approver_accepted_thesis_version = thesis.version
                actor_role = supervisor.role.lower()
            else:
                raise _forbidden("Only the student or approver can accept this agreement.")

            approver_teacher_id = _approver_teacher_id(session, thesis.id)
            registrar_task = None
            if (
                agreement.student_accepted_at is not None
                and agreement.approver_accepted_at is not None
            ):
                thesis.status = ThesisStatus.AGREED.value
                registrar_task = create_inscription_task_in_transaction(
                    session,
                    thesis,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
                thesis.status = ThesisStatus.PENDING_REGISTRAR_INSCRIPTION.value
                if actor_role == "student":
                    if approver_teacher_id is not None:
                        notify_teacher(
                            session,
                            teacher_id=approver_teacher_id,
                            template=THESIS_AGREED_TEMPLATE,
                            variables={"title": thesis.title},
                            dedupe_key=f"thesis-agreed:{thesis.id}:approver",
                            aggregate_type="thesis",
                            aggregate_id=thesis.id,
                            request_id=context.request_id,
                            exclude_person_id=actor.user.person_id,
                        )
                else:
                    notify_student(
                        session,
                        student_id=thesis.student_id,
                        template=THESIS_AGREED_TEMPLATE,
                        variables={"title": thesis.title},
                        dedupe_key=f"thesis-agreed:{thesis.id}:student",
                        aggregate_type="thesis",
                        aggregate_id=thesis.id,
                        request_id=context.request_id,
                        exclude_person_id=actor.user.person_id,
                    )
            elif actor_role == "student":
                if approver_teacher_id is not None:
                    notify_teacher(
                        session,
                        teacher_id=approver_teacher_id,
                        template=AGREEMENT_STUDENT_ACCEPTED_TEMPLATE,
                        variables={"title": thesis.title},
                        dedupe_key=(
                            f"agreement-student-accepted:{agreement.id}:{now.isoformat()}:approver"
                        ),
                        aggregate_type="thesis",
                        aggregate_id=thesis.id,
                        request_id=context.request_id,
                        exclude_person_id=actor.user.person_id,
                    )
            else:
                template = (
                    AGREEMENT_ADVISOR_ACCEPTED_TEMPLATE
                    if actor_role == "advisor"
                    else AGREEMENT_TUTOR_ACCEPTED_TEMPLATE
                )
                notify_student(
                    session,
                    student_id=thesis.student_id,
                    template=template,
                    variables={"title": thesis.title},
                    dedupe_key=(
                        f"agreement-{actor_role}-accepted:{agreement.id}:{now.isoformat()}:student"
                    ),
                    aggregate_type="thesis",
                    aggregate_id=thesis.id,
                    request_id=context.request_id,
                    exclude_person_id=actor.user.person_id,
                )
            session.flush()
            record_audit(
                session,
                action="theses.agreement.accepted",
                entity_type="thesis_agreement",
                entity_id=agreement.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "thesis_id": thesis.id,
                    "role": actor_role,
                    "thesis_version": thesis.version,
                    "thesis_status": thesis.status,
                    "registrar_task_id": (
                        registrar_task.id if registrar_task is not None else None
                    ),
                },
            )
            return self._thesis_read(session, thesis, actor)

    def withdraw_agreement(
        self,
        actor: Actor,
        *,
        thesis_id: str,
        context: RequestContext,
    ) -> ThesisRead:
        self._require(actor, Permission.THESIS_ACCEPT)
        with self.database.write_session() as session:
            thesis = repository.get_thesis(session, thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            if thesis.status != ThesisStatus.DRAFT.value:
                raise _conflict("Only a DRAFT thesis agreement can be withdrawn.")
            agreement = repository.agreement_for_thesis(session, thesis.id)
            if agreement is None:
                raise _conflict("The thesis has no agreement record.")

            student = repository.student_for_person(session, actor.user.person_id)
            teacher = session.scalar(
                select(Teacher).where(Teacher.person_id == actor.user.person_id)
            )
            if student is not None and thesis.student_id == student.id:
                if agreement.student_accepted_at is None:
                    raise _conflict("The student has not accepted this agreement.")
                agreement.student_accepted_at = None
                agreement.student_accepted_by_user_id = None
                agreement.student_accepted_thesis_version = None
            elif teacher is not None and teacher.status == RecordStatus.ACTIVE.value:
                supervisor = session.scalar(
                    select(ThesisSupervisor).where(
                        ThesisSupervisor.thesis_id == thesis.id,
                        ThesisSupervisor.teacher_id == teacher.id,
                        ThesisSupervisor.role.in_(
                            [
                                ThesisSupervisorRole.ADVISOR.value,
                                ThesisSupervisorRole.TUTOR.value,
                            ]
                        ),
                    )
                )
                if supervisor is None:
                    raise _forbidden("Only the advisor or tutor can withdraw acceptance.")
                raise _forbidden(
                    "The advisor or tutor acceptance is recorded when the request is accepted "
                    "and cannot be withdrawn."
                )
            else:
                raise _forbidden("Only the student or approver can withdraw acceptance.")

            approver_teacher_id = _approver_teacher_id(session, thesis.id)
            withdrawn_at = utc_now()
            if approver_teacher_id is not None:
                notify_teacher(
                    session,
                    teacher_id=approver_teacher_id,
                    template=AGREEMENT_STUDENT_WITHDRAWN_TEMPLATE,
                    variables={"title": thesis.title},
                    dedupe_key=(
                        f"agreement-student-withdrawn:{agreement.id}:"
                        f"{withdrawn_at.isoformat()}:approver"
                    ),
                    aggregate_type="thesis",
                    aggregate_id=thesis.id,
                    request_id=context.request_id,
                    exclude_person_id=actor.user.person_id,
                )
            session.flush()
            record_audit(
                session,
                action="theses.agreement.withdrawn",
                entity_type="thesis_agreement",
                entity_id=agreement.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"thesis_id": thesis.id, "role": "student"},
            )
            return self._thesis_read(session, thesis, actor)

    def get_thesis(self, actor: Actor, thesis_id: str) -> ThesisRead:
        self._require(actor, Permission.THESIS_READ)
        with self.database.read_session() as session:
            thesis = repository.get_thesis(session, thesis_id)
            if thesis is None:
                raise _not_found("The thesis does not exist.")
            access = overview_access(actor)
            student: Student | None = None
            student_person: Person | None = None
            actor_teacher: Teacher | None = None
            actor_teacher_known = False
            if not (
                access is not None and (access.all_records or thesis.degree_id in access.degree_ids)
            ):
                actor_teacher = session.scalar(
                    select(Teacher).where(Teacher.person_id == actor.user.person_id)
                )
                actor_teacher_known = True
                if actor_teacher is not None:
                    supervisor = session.scalar(
                        select(ThesisSupervisor).where(
                            ThesisSupervisor.thesis_id == thesis.id,
                            ThesisSupervisor.teacher_id == actor_teacher.id,
                        )
                    )
                    if supervisor is None:
                        topic = topics_repository.get_topic(session, thesis.source_topic_id)
                        if topic is None or topic.owner_teacher_id != actor_teacher.id:
                            committee_member = session.scalar(
                                select(CommitteeMember.id)
                                .join(
                                    Committee,
                                    Committee.id == CommitteeMember.committee_id,
                                )
                                .join(
                                    ThesisAttempt,
                                    ThesisAttempt.id == Committee.attempt_id,
                                )
                                .where(
                                    CommitteeMember.teacher_id == actor_teacher.id,
                                    ThesisAttempt.thesis_id == thesis.id,
                                    Committee.status == CommitteeStatus.ACTIVE.value,
                                )
                            )
                            if committee_member is None:
                                raise _forbidden("You cannot read this thesis.")
                else:
                    student_row = session.execute(
                        select(Student, Person)
                        .join(Person, Person.id == Student.person_id)
                        .where(Student.person_id == actor.user.person_id)
                    ).first()
                    if student_row is None or thesis.student_id != student_row[0].id:
                        raise _forbidden("You cannot read this thesis.")
                    student, student_person = student_row[0], student_row[1]
            return self._thesis_read(
                session,
                thesis,
                actor,
                student=student,
                student_person=student_person,
                actor_teacher=actor_teacher,
                actor_teacher_known=actor_teacher_known,
            )

    def get_my_thesis(self, actor: Actor) -> ThesisRead | None:
        """Return the active student's current thesis, including a rejected tombstone."""

        self._require(actor, Permission.THESIS_READ)
        with self.database.read_session() as session:
            student_row = session.execute(
                select(Student, Person)
                .join(Person, Person.id == Student.person_id)
                .where(Student.person_id == actor.user.person_id)
            ).first()
            if student_row is None or student_row[0].status != RecordStatus.ACTIVE.value:
                raise _forbidden("An active Student profile is required.")
            student, student_person = student_row[0], student_row[1]
            thesis = repository.current_thesis_for_student(session, student.id)
            if thesis is None:
                return None
            return self._thesis_read(
                session,
                thesis,
                actor,
                student=student,
                student_person=student_person,
            )

    def _overview_context(
        self,
        session: Session,
        theses: list[Thesis],
    ) -> ThesisOverviewContext:
        """Load related thesis records in a fixed number of queries."""

        thesis_ids = [thesis.id for thesis in theses]
        supervisors = repository.thesis_supervisors_for_theses(session, thesis_ids)
        topic_ids = [thesis.source_topic_id for thesis in theses]
        teacher_ids = [
            link.teacher_id
            for links in supervisors.values()
            for link in links
            if link.teacher_id is not None
        ]
        external_ids = [
            link.external_person_id
            for links in supervisors.values()
            for link in links
            if link.external_person_id is not None
        ]
        topics = topics_repository.topics_by_ids(session, topic_ids)
        topic_owners = people_repository.teachers_by_ids(
            session,
            [topic.owner_teacher_id for topic in topics.values()],
        )
        attempt_rows = session.scalars(
            select(ThesisAttempt)
            .where(ThesisAttempt.thesis_id.in_(thesis_ids))
            .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
        ).all()
        attempts_by_thesis: dict[str, list[ThesisAttempt]] = {}
        for attempt in attempt_rows:
            attempts_by_thesis.setdefault(attempt.thesis_id, []).append(attempt)
        attempts = {
            thesis_id: next(
                (attempt for attempt in rows if attempt.status in ACTIVE_ATTEMPT_STATUSES),
                rows[0],
            )
            for thesis_id, rows in attempts_by_thesis.items()
        }
        attempt_ids = {attempt.id for attempt in attempts.values()}
        committee_rows = session.scalars(
            select(Committee)
            .where(
                Committee.attempt_id.in_(attempt_ids),
                Committee.status == CommitteeStatus.ACTIVE.value,
            )
            .order_by(Committee.created_at.desc(), Committee.id.desc())
        ).all()
        committees: dict[str, Committee] = {}
        for committee in committee_rows:
            committees.setdefault(committee.attempt_id, committee)
        committee_ids = {committee.id for committee in committees.values()}
        committee_member_counts: dict[str, int] = {
            str(row[0]): int(row[1])
            for row in session.execute(
                select(CommitteeMember.committee_id, func.count())
                .where(CommitteeMember.committee_id.in_(committee_ids))
                .group_by(CommitteeMember.committee_id)
            ).all()
        }
        appointment_rows = session.scalars(
            select(DefenceAppointment)
            .where(
                DefenceAppointment.attempt_id.in_(attempt_ids),
                DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
            )
            .order_by(
                DefenceAppointment.created_at.desc(),
                DefenceAppointment.id.desc(),
            )
        ).all()
        defences: dict[str, DefenceAppointment] = {}
        for appointment in appointment_rows:
            defences.setdefault(appointment.attempt_id, appointment)
        slot_ids = {appointment.slot_id for appointment in defences.values()}
        slots = {
            slot.id: slot
            for slot in session.scalars(
                select(DefenceSlot).where(DefenceSlot.id.in_(slot_ids))
            ).all()
        }
        room_ids = {appointment.room_id for appointment in defences.values()}
        rooms = {
            room.id: room
            for room in session.scalars(select(Room).where(Room.id.in_(room_ids))).all()
        }
        call_ids = {attempt.call_id for attempt in attempts.values()} | {
            appointment.call_id for appointment in defences.values()
        }
        calls = {
            call.id: call
            for call in session.scalars(
                select(DefenceCall).where(DefenceCall.id.in_(call_ids))
            ).all()
        }
        term_ids = {call.term_id for call in calls.values()}
        terms = {
            term.id: term
            for term in session.scalars(select(Term).where(Term.id.in_(term_ids))).all()
        }
        year_ids = {term.academic_year_id for term in terms.values()}
        academic_years = {
            year.id: year
            for year in session.scalars(
                select(AcademicYear).where(AcademicYear.id.in_(year_ids))
            ).all()
        }
        return ThesisOverviewContext(
            supervisors=supervisors,
            teachers=people_repository.teachers_by_ids(session, teacher_ids),
            external_persons=people_repository.external_persons_by_ids(
                session,
                external_ids,
            ),
            confirmations=registrar_repository.latest_confirmations_for_theses(
                session,
                thesis_ids,
            ),
            topics=topics,
            topic_owners=topic_owners,
            confidentiality=topics_repository.confidentiality_for_topics(
                session,
                topic_ids,
            ),
            agreements=repository.agreements_for_theses(session, thesis_ids),
            degrees=repository.thesis_degrees_for_theses(session, thesis_ids),
            students=people_repository.students_by_ids(
                session,
                [thesis.student_id for thesis in theses],
            ),
            attempts=attempts,
            attempts_by_thesis=attempts_by_thesis,
            committees=committees,
            committee_member_counts=committee_member_counts,
            defences=defences,
            slots=slots,
            rooms=rooms,
            calls=calls,
            terms=terms,
            academic_years=academic_years,
            defended_retention_days=admin_repository.defended_retention_days(session),
        )

    def _exceptional_overview_versions(
        self,
        session: Session,
        theses: list[Thesis],
        context: ThesisOverviewContext,
    ) -> dict[str, str]:
        """Return active exceptional-approval targets for visible eligible attempts."""

        candidate_attempts: dict[str, ThesisAttempt] = {}
        for thesis in theses:
            attempt = context.attempts.get(thesis.id)
            if attempt is None:
                continue
            if not exceptional_attempt_status_allowed(attempt.status):
                continue
            if later_attempt_exists(attempt, context.attempts_by_thesis.get(thesis.id, [])):
                continue
            candidate_attempts[thesis.id] = attempt
        if not candidate_attempts:
            return {}
        attempt_ids = [attempt.id for attempt in candidate_attempts.values()]
        open_submissions = {
            submission.attempt_id: submission
            for submission in session.scalars(
                select(Submission).where(
                    Submission.attempt_id.in_(attempt_ids),
                    Submission.status == SubmissionStatus.OPEN.value,
                )
            ).all()
        }
        if not open_submissions:
            return {}
        submission_ids = [submission.id for submission in open_submissions.values()]
        active_versions = {
            version.submission_id: version
            for version in session.scalars(
                select(SubmissionVersion).where(
                    SubmissionVersion.submission_id.in_(submission_ids),
                    SubmissionVersion.status == SubmissionVersionStatus.ACTIVE.value,
                )
            ).all()
        }
        eligible_versions: dict[str, str] = {}
        for thesis_id, attempt in candidate_attempts.items():
            submission = open_submissions.get(attempt.id)
            if submission is None:
                continue
            version = active_versions.get(submission.id)
            if version is not None:
                eligible_versions[thesis_id] = version.id
        return eligible_versions

    def _overview_submission_targets(
        self,
        session: Session,
        actor: Actor,
        theses: list[Thesis],
        context: ThesisOverviewContext,
    ) -> tuple[dict[str, str], dict[str, str]]:
        """Return approved-dossier and access-log targets for overview rows."""

        can_dossier = Permission.SUBMISSION_DOSSIER_READ in actor.permissions and (
            Role.VICEDEAN in actor.roles or Role.DEGREE_COORDINATOR in actor.roles
        )
        can_access_log = Permission.SUBMISSION_ACCESS_LOG_READ in actor.permissions
        if not can_dossier and not can_access_log:
            return {}, {}
        dossier_candidates: dict[str, ThesisAttempt] = {}
        access_log_candidates: dict[str, ThesisAttempt] = {}
        for thesis in theses:
            attempt = context.attempts.get(thesis.id)
            if attempt is None:
                continue
            if can_access_log:
                access_log_candidates[thesis.id] = attempt
            if (
                can_dossier
                and dossier_oversight_scope(actor, thesis) is not None
                and attempt.id in context.committees
            ):
                dossier_candidates[thesis.id] = attempt
        if not dossier_candidates and not access_log_candidates:
            return {}, {}
        attempt_ids = sorted(
            {
                attempt.id
                for attempt in (
                    *dossier_candidates.values(),
                    *access_log_candidates.values(),
                )
            }
        )
        submissions_by_attempt = {
            submission.attempt_id: submission
            for submission in session.scalars(
                select(Submission).where(Submission.attempt_id.in_(attempt_ids))
            ).all()
        }
        submission_ids = sorted(submission.id for submission in submissions_by_attempt.values())
        active_versions_by_submission: dict[str, SubmissionVersion] = {}
        if submission_ids:
            active_versions_by_submission = {
                version.submission_id: version
                for version in session.scalars(
                    select(SubmissionVersion).where(
                        SubmissionVersion.submission_id.in_(submission_ids),
                        SubmissionVersion.status == SubmissionVersionStatus.ACTIVE.value,
                    )
                ).all()
            }
        dossier_targets: dict[str, str] = {}
        for thesis_id, attempt in dossier_candidates.items():
            submission = submissions_by_attempt.get(attempt.id)
            version = (
                active_versions_by_submission.get(submission.id) if submission is not None else None
            )
            if version is not None and version.approved_at is not None:
                dossier_targets[thesis_id] = attempt.id
        access_log_targets: dict[str, str] = {}
        for thesis_id, attempt in access_log_candidates.items():
            submission = submissions_by_attempt.get(attempt.id)
            version = (
                active_versions_by_submission.get(submission.id) if submission is not None else None
            )
            if version is not None:
                access_log_targets[thesis_id] = version.id
        return dossier_targets, access_log_targets

    def list_overview(
        self,
        actor: Actor,
        *,
        scope: ThesisProgressScope,
        limit: int,
        offset: int,
        search: str | None = None,
        degree_code: str | None = None,
        confidentiality_filter: OverviewConfidentialityFilter | None = None,
        call_kind: DefenceCallKind | None = None,
        academic_year_code: str | None = None,
        term_code: str | None = None,
        no_call: bool = False,
        visible_state: ThesisVisibleState | None = None,
    ) -> ThesisOverviewList:
        """Current theses for oversight readers or for a teacher's own supervision."""

        self._require(actor, Permission.THESIS_READ)
        access = overview_access(actor)
        if scope is ThesisProgressScope.ALL and access is None:
            raise _forbidden("The TFE overview is not available for this account.")
        with self.database.read_session() as session:
            teacher_id: str | None = None
            degree_ids: frozenset[str] | None = None
            if scope is ThesisProgressScope.ALL:
                assert access is not None
                degree_ids = None if access.all_records else access.degree_ids
            else:
                caller = session.scalar(
                    select(Teacher).where(Teacher.person_id == actor.user.person_id)
                )
                teacher_id = caller.id if caller is not None else None
                if teacher_id is None and not (access is not None and access.all_records):
                    raise _forbidden("An active Teacher profile is required.")
            statuses: list[ThesisStatus] = [
                status for status in ThesisStatus if status is not ThesisStatus.CANCELLED
            ]
            rows, total = repository.list_overview_theses(
                session,
                statuses=statuses,
                teacher_id=teacher_id,
                degree_ids=degree_ids,
                search=search,
                degree_code=degree_code,
                confidentiality=(
                    confidentiality_filter.value if confidentiality_filter is not None else None
                ),
                call_kind=call_kind.value if call_kind is not None else None,
                academic_year_code=academic_year_code,
                term_code=term_code,
                no_call=no_call,
                visible_state=visible_state.value if visible_state is not None else None,
                limit=limit,
                offset=offset,
            )
            degree_options, call_option_rows, has_no_call = repository.overview_thesis_options(
                session,
                statuses=statuses,
                teacher_id=teacher_id,
                degree_ids=degree_ids,
            )
            context = self._overview_context(session, rows)
            exceptional_versions: dict[str, str] = {}
            if (
                Role.VICEDEAN in actor.roles
                and Permission.SUBMISSION_EXCEPTIONAL_APPROVAL in actor.permissions
            ):
                exceptional_versions = self._exceptional_overview_versions(
                    session,
                    rows,
                    context,
                )
            dossier_targets, access_log_targets = self._overview_submission_targets(
                session,
                actor,
                rows,
                context,
            )
            today = self._today()
            items: list[ThesisOverviewRead] = []
            for thesis in rows:
                supervisor_links = context.supervisors.get(thesis.id, [])
                supervisors: list[ThesisOverviewSupervisorRead] = []
                for link in supervisor_links:
                    if link.teacher_id is not None:
                        teacher = context.teachers.get(link.teacher_id)
                        display_name = (
                            teacher.person.display_name if teacher is not None else link.teacher_id
                        )
                        organisation = None
                    else:
                        external = context.external_persons.get(link.external_person_id or "")
                        display_name = (
                            external.person.display_name
                            if external is not None
                            else (link.external_person_id or "")
                        )
                        organisation = external.organisation if external is not None else None
                    supervisors.append(
                        ThesisOverviewSupervisorRead(
                            role=ThesisSupervisorRole(link.role),
                            display_name=display_name or "",
                            organisation=organisation,
                        )
                    )
                confirmation = context.confirmations.get(thesis.id)
                topic = context.topics.get(thesis.source_topic_id)
                confidentiality = (
                    context.confidentiality.get(topic.id) if topic is not None else None
                )
                agreement = context.agreements.get(thesis.id)
                attempt = context.attempts.get(thesis.id)
                committee = context.committees.get(attempt.id) if attempt is not None else None
                appointment = context.defences.get(attempt.id) if attempt is not None else None
                slot = context.slots.get(appointment.slot_id) if appointment is not None else None
                room = context.rooms.get(appointment.room_id) if appointment is not None else None
                defence_call = (
                    context.calls.get(appointment.call_id)
                    if appointment is not None
                    else (context.calls.get(attempt.call_id) if attempt is not None else None)
                )
                term = context.terms.get(defence_call.term_id) if defence_call is not None else None
                academic_year = (
                    context.academic_years.get(term.academic_year_id) if term is not None else None
                )
                defence_read = (
                    ThesisDefenceRead(
                        id=appointment.id,
                        state=DefenceAppointmentState(appointment.state),
                        slot_date=slot.slot_date,
                        start_time=slot.start_time,
                        end_time=slot.end_time,
                        room_code=room.code,
                        room_name=room.name,
                        call_code=defence_call.code,
                        call_name=defence_call.name,
                        confirmed_at=appointment.confirmed_at,
                    )
                    if appointment is not None
                    and slot is not None
                    and room is not None
                    and defence_call is not None
                    else None
                )
                committee_read = (
                    ThesisOverviewCommitteeRead(
                        status=CommitteeStatus(committee.status),
                        member_count=context.committee_member_counts.get(committee.id, 0),
                    )
                    if committee is not None
                    else None
                )
                visible_state = _visible_state(thesis, agreement, attempt)
                retention_start = (
                    slot.slot_date
                    if slot is not None
                    else (defence_call.defence_ends_on if defence_call is not None else None)
                )
                if visible_state is ThesisVisibleState.DEFENDED:
                    progress_visible = (
                        retention_start is None
                        or retention_start + timedelta(days=context.defended_retention_days) > today
                    )
                else:
                    progress_visible = visible_state is not ThesisVisibleState.CLOSED
                own_role = next(
                    (
                        ThesisSupervisorRole(link.role)
                        for link in supervisor_links
                        if teacher_id is not None and link.teacher_id == teacher_id
                    ),
                    None,
                )
                student = context.students.get(thesis.student_id)
                topic_owner = (
                    context.topic_owners.get(topic.owner_teacher_id) if topic is not None else None
                )
                degree_rows = context.degrees.get(thesis.id, [])
                primary_degree = next(
                    (row for row in degree_rows if row.kind == ThesisDegreeKind.PRIMARY.value),
                    None,
                )
                items.append(
                    ThesisOverviewRead(
                        id=thesis.id,
                        title=thesis.title,
                        owner_name=(
                            topic_owner.person.display_name if topic_owner is not None else ""
                        ),
                        owner_short_name=(
                            topic_owner.person.short_name if topic_owner is not None else ""
                        ),
                        student_name=(
                            student.person.display_name
                            if student is not None
                            else thesis.student_id
                        ),
                        student_short_name=(
                            student.person.short_name if student is not None else thesis.student_id
                        ),
                        student_email=student.person.email if student is not None else "",
                        degree_codes=([primary_degree.code] if primary_degree is not None else []),
                        primary_degree_code=(
                            primary_degree.code if primary_degree is not None else None
                        ),
                        status=ThesisStatus(thesis.status),
                        visible_state=visible_state,
                        progress_visible=progress_visible,
                        modality=ThesisModality(thesis.modality),
                        your_role=own_role,
                        student_accepted_at=(
                            agreement.student_accepted_at if agreement is not None else None
                        ),
                        approver_accepted_at=(
                            agreement.approver_accepted_at if agreement is not None else None
                        ),
                        call_kind=(
                            DefenceCallKind(defence_call.kind) if defence_call is not None else None
                        ),
                        term_code=term.code if term is not None else None,
                        term_name=term.name if term is not None else None,
                        academic_year_code=(
                            academic_year.code if academic_year is not None else None
                        ),
                        supervisors=supervisors,
                        committee=committee_read,
                        defence=defence_read,
                        registrar_reference=thesis.registrar_reference,
                        registrar_confirmed_at=(
                            confirmation.applied_at or confirmation.created_at
                            if confirmation is not None
                            else None
                        ),
                        confidentiality_status=(
                            ConfidentialityStatus(confidentiality.status)
                            if confidentiality is not None
                            else None
                        ),
                        embargo_months=(
                            confidentiality.window_months if confidentiality is not None else None
                        ),
                        exceptional_approval_version_id=exceptional_versions.get(thesis.id),
                        dossier_attempt_id=dossier_targets.get(thesis.id),
                        access_log_version_id=access_log_targets.get(thesis.id),
                        updated_at=thesis.updated_at,
                    )
                )
            call_options_map: dict[str, ThesisOverviewCallOptionRead] = {}
            for kind_value, year_code_value, term_code_value, term_name_value in call_option_rows:
                key = f"{kind_value}\0{year_code_value}\0{term_code_value}"
                if key not in call_options_map:
                    call_options_map[key] = ThesisOverviewCallOptionRead(
                        call_kind=DefenceCallKind(kind_value),
                        term_code=term_code_value,
                        term_name=term_name_value,
                        academic_year_code=year_code_value,
                    )
            call_options = sorted(
                call_options_map.values(),
                key=lambda option: (
                    option.academic_year_code,
                    option.term_code,
                    0 if option.call_kind is DefenceCallKind.ORDINARY else 1,
                ),
            )
            return ThesisOverviewList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
                degrees=degree_options,
                calls=call_options,
                has_no_call=has_no_call,
            )
