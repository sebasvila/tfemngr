"""Read-only committee and defence oversight projections."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from backend.modules.committees.models import (
    Committee,
    CommitteeMember,
    CommitteeReplacement,
)
from backend.modules.enrolment.models import ACTIVE_ATTEMPT_STATUSES, ThesisAttempt
from backend.modules.identity.context import Actor
from backend.modules.identity.overview import OverviewAccess, overview_access
from backend.modules.identity.roles import Role
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Student, Teacher
from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    DefenceSlot,
    Degree,
    Room,
    Term,
)
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.theses import repository as theses_repository
from backend.modules.theses.models import Thesis, ThesisAgreement, ThesisDegree
from backend.modules.theses.service import _visible_state
from backend.modules.topics import repository as topics_repository
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.platform.problems import forbidden, not_found
from backend.shared.domain import (
    CommitteeMemberRole,
    CommitteeReplacementMode,
    CommitteeReplacementScope,
    CommitteeReplacementStatus,
    CommitteeStatus,
    DefenceAppointmentSource,
    DefenceAppointmentState,
    DefenceCallKind,
    ThesisStatus,
)

from .schemas import (
    CommitteeDefenceAppointmentFilter,
    CommitteeDefenceAppointmentRead,
    CommitteeDefenceCallOptionRead,
    CommitteeDefenceCommitteeRead,
    CommitteeDefenceDegreeOptionRead,
    CommitteeDefenceFilter,
    CommitteeDefenceHistoryRead,
    CommitteeDefenceListRead,
    CommitteeDefenceMemberRead,
    CommitteeDefenceReplacementRead,
    CommitteeDefenceRowRead,
    CommitteeDefenceSummaryRead,
)

_ALLOWED_ROLES = frozenset({Role.SUPERUSER, Role.VICEDEAN, Role.DEGREE_COORDINATOR})
_ACTIVE_COMMITTEE = CommitteeStatus.ACTIVE.value
_APPOINTMENT_STATES = (
    DefenceAppointmentState.CONFIRMED.value,
    DefenceAppointmentState.PROVISIONAL.value,
    DefenceAppointmentState.CANCELLED.value,
)
_ACTIVE_APPOINTMENT_STATES = (
    DefenceAppointmentState.CONFIRMED.value,
    DefenceAppointmentState.PROVISIONAL.value,
)
_ROLE_ORDER = {
    CommitteeMemberRole.PRESIDENT.value: 0,
    CommitteeMemberRole.FIRST_VOCAL.value: 1,
    CommitteeMemberRole.SECOND_VOCAL.value: 2,
}


@dataclass(frozen=True)
class _Context:
    attempts: dict[str, ThesisAttempt]
    calls: dict[str, DefenceCall]
    terms: dict[str, Term]
    years: dict[str, AcademicYear]
    students: dict[str, Student]
    topics: dict[str, ThesisTopic]
    owners: dict[str, Teacher]
    primary_degrees: dict[str, ThesisDegree]
    fallback_degrees: dict[str, Degree]
    agreements: dict[str, ThesisAgreement]
    committees: dict[str, Committee]
    members: dict[str, list[CommitteeMember]]
    teachers: dict[str, Teacher]
    appointments: dict[str, DefenceAppointment]
    slots: dict[str, DefenceSlot]
    rooms: dict[str, Room]


class CommitteeDefenceService:
    """Build the read-only committee and defence oversight projection."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def _access(self, actor: Actor) -> OverviewAccess:
        if not (actor.roles & _ALLOWED_ROLES):
            raise forbidden("The committee and defence overview is not available for this account.")
        access = overview_access(actor)
        if access is None:
            raise forbidden("The committee and defence overview is not available for this account.")
        return access

    def list_overview(
        self,
        actor: Actor,
        *,
        search: str | None,
        degree_id: str | None,
        call_id: str | None,
        committee_filter: CommitteeDefenceFilter,
        appointment_filter: CommitteeDefenceAppointmentFilter,
        limit: int,
        offset: int,
    ) -> CommitteeDefenceListRead:
        access = self._access(actor)
        with self.database.read_session() as session:
            theses = list(
                session.scalars(
                    select(Thesis)
                    .where(Thesis.status != ThesisStatus.CANCELLED.value)
                    .order_by(Thesis.updated_at.desc(), Thesis.id)
                ).all()
            )
            if not access.all_records:
                allowed = set(access.degree_ids)
                theses = [thesis for thesis in theses if thesis.degree_id in allowed]
            context = self._load_context(session, theses)
            base: list[tuple[CommitteeDefenceRowRead, str]] = []
            for thesis in theses:
                row = self._row(thesis, context)
                if row is None:
                    continue
                base.append((row, self._search_text(thesis, context)))
            base_rows = [row for row, _ in base]
            rows = list(base_rows)
            if degree_id is not None:
                if not access.all_records and degree_id not in access.degree_ids:
                    rows = []
                else:
                    rows = [row for row in rows if row.degree_id == degree_id]
            if call_id:
                rows = [row for row in rows if row.call_id == call_id]
            query = (search or "").strip().casefold()
            if query:
                search_by_thesis = {row.thesis_id: text for row, text in base}
                rows = [
                    row
                    for row in rows
                    if query in search_by_thesis.get(row.thesis_id, "").casefold()
                ]
            if committee_filter is CommitteeDefenceFilter.ASSIGNED:
                rows = [row for row in rows if row.committee is not None]
            elif committee_filter is CommitteeDefenceFilter.NONE:
                rows = [row for row in rows if row.committee is None]
            if appointment_filter is CommitteeDefenceAppointmentFilter.NONE:
                rows = [row for row in rows if row.appointment is None]
            elif appointment_filter is not CommitteeDefenceAppointmentFilter.ANY:
                rows = [
                    row
                    for row in rows
                    if row.appointment is not None
                    and row.appointment.state.value == appointment_filter.value
                ]
            rows.sort(key=self._sort_key)
            total = len(rows)
            summary = CommitteeDefenceSummaryRead(
                enrolled=total,
                committee_assigned=sum(1 for row in rows if row.committee is not None),
                defence_scheduled=sum(
                    1
                    for row in rows
                    if row.appointment is not None
                    and row.appointment.state.value in _ACTIVE_APPOINTMENT_STATES
                ),
                needs_attention=sum(
                    1
                    for row in rows
                    if row.committee is None
                    or row.appointment is None
                    or row.appointment.state is DefenceAppointmentState.CANCELLED
                ),
            )
            degrees: dict[str, CommitteeDefenceDegreeOptionRead] = {}
            calls: dict[str, CommitteeDefenceCallOptionRead] = {}
            for row in base_rows:
                if row.primary_degree_code:
                    degrees.setdefault(
                        row.degree_id,
                        CommitteeDefenceDegreeOptionRead(
                            degree_id=row.degree_id,
                            code=row.primary_degree_code,
                        ),
                    )
                calls.setdefault(
                    row.call_id,
                    CommitteeDefenceCallOptionRead(
                        call_id=row.call_id,
                        call_kind=row.call_kind,
                        term_code=row.term_code,
                        term_name=row.term_name,
                        academic_year_code=row.academic_year_code,
                    ),
                )
            return CommitteeDefenceListRead(
                items=rows[offset : offset + limit],
                total=total,
                limit=limit,
                offset=offset,
                summary=summary,
                degrees=sorted(degrees.values(), key=lambda item: item.code.casefold()),
                calls=sorted(
                    calls.values(),
                    key=lambda item: (
                        item.academic_year_code,
                        item.term_code,
                        0 if item.call_kind is DefenceCallKind.ORDINARY else 1,
                        item.call_id,
                    ),
                ),
            )

    def get_history(self, actor: Actor, thesis_id: str) -> CommitteeDefenceHistoryRead:
        access = self._access(actor)
        with self.database.read_session() as session:
            thesis = session.get(Thesis, thesis_id)
            if thesis is None or thesis.status == ThesisStatus.CANCELLED.value:
                raise not_found("The thesis does not exist.")
            if not access.all_records and thesis.degree_id not in access.degree_ids:
                raise forbidden("The thesis is outside your degree scope.")
            attempt = self._attempt(session, thesis.id)
            if attempt is None:
                raise not_found("The thesis has no enrolled attempt.")
            call = session.get(DefenceCall, attempt.call_id)
            if call is None:
                raise not_found("The thesis attempt has no defence call.")
            term = session.get(Term, call.term_id)
            year = session.get(AcademicYear, term.academic_year_id) if term is not None else None
            if term is None or year is None:
                raise not_found("The thesis attempt has no academic period.")
            student = session.get(Student, thesis.student_id)
            if student is None:
                raise not_found("The thesis student does not exist.")
            primary = self._primary_degree(session, thesis)
            committee_rows = list(
                session.scalars(
                    select(Committee)
                    .where(Committee.attempt_id == attempt.id)
                    .order_by(Committee.created_at.desc(), Committee.id.desc())
                ).all()
            )
            committee_ids = [committee.id for committee in committee_rows]
            member_rows = (
                list(
                    session.scalars(
                        select(CommitteeMember)
                        .where(CommitteeMember.committee_id.in_(committee_ids))
                        .order_by(CommitteeMember.role, CommitteeMember.id)
                    ).all()
                )
                if committee_ids
                else []
            )
            members_by_committee: dict[str, list[CommitteeMember]] = {}
            for member in member_rows:
                members_by_committee.setdefault(member.committee_id, []).append(member)
            teacher_ids = {member.teacher_id for member in member_rows}
            replacement_rows = (
                list(
                    session.scalars(
                        select(CommitteeReplacement)
                        .where(
                            or_(
                                CommitteeReplacement.old_committee_id.in_(committee_ids),
                                CommitteeReplacement.new_committee_id.in_(committee_ids),
                            )
                        )
                        .order_by(CommitteeReplacement.created_at.desc(), CommitteeReplacement.id)
                    ).all()
                )
                if committee_ids
                else []
            )
            requested_teacher_ids = {
                row.requested_teacher_id
                for row in replacement_rows
                if row.requested_teacher_id is not None
            }
            teachers = people_repository.teachers_by_ids(
                session,
                list(teacher_ids | requested_teacher_ids),
            )
            member_by_id = {member.id: member for member in member_rows}
            appointment_rows = list(
                session.scalars(
                    select(DefenceAppointment)
                    .where(DefenceAppointment.attempt_id == attempt.id)
                    .order_by(DefenceAppointment.created_at.desc(), DefenceAppointment.id.desc())
                ).all()
            )
            slots = {
                slot.id: slot
                for slot in session.scalars(
                    select(DefenceSlot).where(
                        DefenceSlot.id.in_({row.slot_id for row in appointment_rows})
                    )
                ).all()
            }
            rooms = {
                room.id: room
                for room in session.scalars(
                    select(Room).where(Room.id.in_({row.room_id for row in appointment_rows}))
                ).all()
            }
            appointment_calls = {
                call.id: call
                for call in session.scalars(
                    select(DefenceCall).where(
                        DefenceCall.id.in_({row.call_id for row in appointment_rows})
                    )
                ).all()
            }
            committees = [
                self._committee_read(
                    committee,
                    members_by_committee.get(committee.id, []),
                    teachers,
                )
                for committee in committee_rows
            ]
            replacements: list[CommitteeDefenceReplacementRead] = []
            for row in replacement_rows:
                replacement_member = member_by_id.get(row.replaced_committee_member_id or "")
                requested = teachers.get(row.requested_teacher_id or "")
                replacements.append(
                    CommitteeDefenceReplacementRead(
                        id=row.id,
                        created_at=row.created_at,
                        status=CommitteeReplacementStatus(row.status),
                        mode=CommitteeReplacementMode(row.mode),
                        scope=CommitteeReplacementScope(row.scope),
                        old_committee_id=row.old_committee_id,
                        new_committee_id=row.new_committee_id,
                        replaced_member_role=(
                            CommitteeMemberRole(replacement_member.role)
                            if replacement_member is not None
                            else None
                        ),
                        replaced_member_name=(
                            teachers[replacement_member.teacher_id].person.display_name
                            if replacement_member is not None
                            and replacement_member.teacher_id in teachers
                            else None
                        ),
                        requested_teacher_name=(
                            requested.person.display_name if requested is not None else None
                        ),
                        reason=row.reason,
                    )
                )
            appointments = [
                self._appointment_read(
                    row,
                    appointment_calls,
                    slots,
                    rooms,
                )
                for row in appointment_rows
            ]
            return CommitteeDefenceHistoryRead(
                thesis_id=thesis.id,
                title=thesis.title,
                student_name=student.person.display_name,
                student_short_name=student.person.short_name,
                degree_id=thesis.degree_id,
                primary_degree_code=primary.code if primary is not None else None,
                call_id=call.id,
                call_kind=DefenceCallKind(call.kind),
                term_code=term.code,
                term_name=term.name,
                academic_year_code=year.code,
                committees=committees,
                replacements=replacements,
                appointments=[
                    appointment for appointment in appointments if appointment is not None
                ],
            )

    def _load_context(self, session: Session, theses: list[Thesis]) -> _Context:
        thesis_ids = [thesis.id for thesis in theses]
        attempts: dict[str, ThesisAttempt] = {}
        for attempt in session.scalars(
            select(ThesisAttempt)
            .where(
                ThesisAttempt.thesis_id.in_(thesis_ids),
                ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
            )
            .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
        ).all():
            attempts.setdefault(attempt.thesis_id, attempt)
        attempt_ids = [attempt.id for attempt in attempts.values()]
        call_ids = {attempt.call_id for attempt in attempts.values()}
        call_rows = (
            list(session.scalars(select(DefenceCall).where(DefenceCall.id.in_(call_ids))).all())
            if call_ids
            else []
        )
        calls = {call.id: call for call in call_rows}
        term_ids = {call.term_id for call in calls.values()}
        terms = (
            {
                term.id: term
                for term in session.scalars(select(Term).where(Term.id.in_(term_ids))).all()
            }
            if term_ids
            else {}
        )
        year_ids = {term.academic_year_id for term in terms.values()}
        years = (
            {
                year.id: year
                for year in session.scalars(
                    select(AcademicYear).where(AcademicYear.id.in_(year_ids))
                ).all()
            }
            if year_ids
            else {}
        )
        students = people_repository.students_by_ids(
            session,
            [thesis.student_id for thesis in theses],
        )
        topics = topics_repository.topics_by_ids(
            session,
            [thesis.source_topic_id for thesis in theses],
        )
        owners = people_repository.teachers_by_ids(
            session,
            [topic.owner_teacher_id for topic in topics.values()],
        )
        degree_rows = theses_repository.thesis_degrees_for_theses(session, thesis_ids)
        primary_degrees = {
            thesis_id: next(
                (row for row in rows if row.kind == "PRIMARY"),
                rows[0],
            )
            for thesis_id, rows in degree_rows.items()
            if rows
        }
        fallback_degree_ids = {
            thesis.degree_id for thesis in theses if thesis.id not in primary_degrees
        }
        fallback_degrees = (
            {
                degree.id: degree
                for degree in session.scalars(
                    select(Degree).where(Degree.id.in_(fallback_degree_ids))
                ).all()
            }
            if fallback_degree_ids
            else {}
        )
        agreements = theses_repository.agreements_for_theses(session, thesis_ids)
        committees: dict[str, Committee] = {}
        for committee in session.scalars(
            select(Committee)
            .where(
                Committee.attempt_id.in_(attempt_ids),
                Committee.status == _ACTIVE_COMMITTEE,
            )
            .order_by(Committee.created_at.desc(), Committee.id.desc())
        ).all():
            committees.setdefault(committee.attempt_id, committee)
        committee_ids = [committee.id for committee in committees.values()]
        member_rows = (
            list(
                session.scalars(
                    select(CommitteeMember).where(CommitteeMember.committee_id.in_(committee_ids))
                ).all()
            )
            if committee_ids
            else []
        )
        members: dict[str, list[CommitteeMember]] = {}
        for member in member_rows:
            members.setdefault(member.committee_id, []).append(member)
        appointment_rows = (
            list(
                session.scalars(
                    select(DefenceAppointment)
                    .where(
                        DefenceAppointment.attempt_id.in_(attempt_ids),
                        DefenceAppointment.state.in_(_APPOINTMENT_STATES),
                    )
                    .order_by(DefenceAppointment.created_at.desc(), DefenceAppointment.id.desc())
                ).all()
            )
            if attempt_ids
            else []
        )
        by_attempt: dict[str, list[DefenceAppointment]] = {}
        for appointment in appointment_rows:
            by_attempt.setdefault(appointment.attempt_id, []).append(appointment)
        appointments: dict[str, DefenceAppointment] = {}
        for attempt_id, candidates in by_attempt.items():
            active = next(
                (
                    candidate
                    for candidate in candidates
                    if candidate.state in _ACTIVE_APPOINTMENT_STATES
                ),
                None,
            )
            appointments[attempt_id] = active or candidates[0]
        appointment_call_ids = {row.call_id for row in appointments.values()}
        if appointment_call_ids:
            for call in session.scalars(
                select(DefenceCall).where(DefenceCall.id.in_(appointment_call_ids))
            ).all():
                calls.setdefault(call.id, call)
        slot_ids = {row.slot_id for row in appointments.values()}
        slots = (
            {
                slot.id: slot
                for slot in session.scalars(
                    select(DefenceSlot).where(DefenceSlot.id.in_(slot_ids))
                ).all()
            }
            if slot_ids
            else {}
        )
        room_ids = {row.room_id for row in appointments.values()}
        rooms = (
            {
                room.id: room
                for room in session.scalars(select(Room).where(Room.id.in_(room_ids))).all()
            }
            if room_ids
            else {}
        )
        teacher_ids = {member.teacher_id for member in member_rows}
        teachers = people_repository.teachers_by_ids(session, list(teacher_ids))
        return _Context(
            attempts=attempts,
            calls=calls,
            terms=terms,
            years=years,
            students=students,
            topics=topics,
            owners=owners,
            primary_degrees=primary_degrees,
            fallback_degrees=fallback_degrees,
            agreements=agreements,
            committees=committees,
            members=members,
            teachers=teachers,
            appointments=appointments,
            slots=slots,
            rooms=rooms,
        )

    def _row(self, thesis: Thesis, context: _Context) -> CommitteeDefenceRowRead | None:
        attempt = context.attempts.get(thesis.id)
        if attempt is None:
            return None
        call = context.calls.get(attempt.call_id)
        term = context.terms.get(call.term_id) if call is not None else None
        year = context.years.get(term.academic_year_id) if term is not None else None
        student = context.students.get(thesis.student_id)
        if call is None or term is None or year is None or student is None:
            return None
        committee = context.committees.get(attempt.id)
        appointment = context.appointments.get(attempt.id)
        primary = context.primary_degrees.get(thesis.id)
        fallback = context.fallback_degrees.get(thesis.degree_id)
        primary_code = (
            primary.code
            if primary is not None
            else (fallback.code if fallback is not None else None)
        )
        return CommitteeDefenceRowRead(
            thesis_id=thesis.id,
            title=thesis.title,
            visible_state=_visible_state(
                thesis,
                context.agreements.get(thesis.id),
                attempt,
            ),
            student_name=student.person.display_name,
            student_short_name=student.person.short_name,
            degree_id=thesis.degree_id,
            primary_degree_code=primary_code,
            call_id=call.id,
            call_kind=DefenceCallKind(call.kind),
            term_code=term.code,
            term_name=term.name,
            academic_year_code=year.code,
            committee=(
                self._committee_read(
                    committee,
                    context.members.get(committee.id, []),
                    context.teachers,
                )
                if committee is not None
                else None
            ),
            appointment=(
                self._appointment_read(
                    appointment,
                    context.calls,
                    context.slots,
                    context.rooms,
                )
                if appointment is not None
                else None
            ),
        )

    def _committee_read(
        self,
        committee: Committee,
        members: list[CommitteeMember],
        teachers: dict[str, Teacher],
    ) -> CommitteeDefenceCommitteeRead:
        member_reads = []
        for member in sorted(
            members,
            key=lambda item: (_ROLE_ORDER.get(item.role, 99), item.teacher_id),
        ):
            teacher = teachers.get(member.teacher_id)
            member_reads.append(
                CommitteeDefenceMemberRead(
                    role=CommitteeMemberRole(member.role),
                    teacher_id=member.teacher_id,
                    display_name=(
                        teacher.person.display_name if teacher is not None else member.teacher_id
                    ),
                    short_name=(
                        teacher.person.short_name if teacher is not None else member.teacher_id
                    ),
                )
            )
        return CommitteeDefenceCommitteeRead(
            id=committee.id,
            status=CommitteeStatus(committee.status),
            created_at=committee.created_at,
            reused_from_committee_id=committee.reused_from_committee_id,
            superseded_by_id=committee.superseded_by_id,
            members=member_reads,
        )

    def _appointment_read(
        self,
        appointment: DefenceAppointment,
        calls: dict[str, DefenceCall],
        slots: dict[str, DefenceSlot],
        rooms: dict[str, Room],
    ) -> CommitteeDefenceAppointmentRead | None:
        call = calls.get(appointment.call_id)
        slot = slots.get(appointment.slot_id)
        room = rooms.get(appointment.room_id)
        if call is None or slot is None or room is None:
            return None
        return CommitteeDefenceAppointmentRead(
            id=appointment.id,
            state=DefenceAppointmentState(appointment.state),
            source=DefenceAppointmentSource(appointment.source),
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
            created_at=appointment.created_at,
        )

    @staticmethod
    def _search_text(thesis: Thesis, context: _Context) -> str:
        parts = [thesis.title]
        student = context.students.get(thesis.student_id)
        if student is not None:
            parts.extend(
                [student.person.display_name, student.person.short_name, student.person.email]
            )
        topic = context.topics.get(thesis.source_topic_id)
        owner = context.owners.get(topic.owner_teacher_id) if topic is not None else None
        if owner is not None:
            parts.append(owner.person.display_name)
        committee = context.committees.get(context.attempts[thesis.id].id)
        if committee is not None:
            for member in context.members.get(committee.id, []):
                teacher = context.teachers.get(member.teacher_id)
                if teacher is not None:
                    parts.append(teacher.person.display_name)
        degree = context.primary_degrees.get(thesis.id)
        if degree is not None:
            parts.append(degree.code)
        return " ".join(parts)

    @staticmethod
    def _sort_key(row: CommitteeDefenceRowRead) -> tuple[Any, ...]:
        appointment = row.appointment
        return (
            row.academic_year_code,
            row.term_code,
            0 if row.call_kind is DefenceCallKind.ORDINARY else 1,
            appointment.slot_date if appointment is not None else date.max,
            appointment.start_time if appointment is not None else time.max,
            row.title.casefold(),
        )

    @staticmethod
    def _attempt(session: Session, thesis_id: str) -> ThesisAttempt | None:
        attempt = session.scalar(
            select(ThesisAttempt)
            .where(
                ThesisAttempt.thesis_id == thesis_id,
                ThesisAttempt.status.in_(ACTIVE_ATTEMPT_STATUSES),
            )
            .order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
            .limit(1)
        )
        return attempt

    @staticmethod
    def _primary_degree(session: Session, thesis: Thesis) -> ThesisDegree | None:
        rows = theses_repository.thesis_degrees_for_theses(session, [thesis.id]).get(thesis.id, [])
        return next(
            (row for row in rows if row.kind == "PRIMARY"),
            rows[0] if rows else None,
        )
