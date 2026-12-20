"""Read-only invariant checks for the realistic-volume fixture profile."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.cli.volume.manifest import VolumeManifest
from backend.cli.volume.specs import (
    AREAS,
    CALL_CODES,
    DEGREES,
    PASSWORD,
    ROOMS,
    VolumeSpec,
    call_slot_count,
    call_slot_size_minutes,
    call_windows,
)
from backend.modules.committees.models import (
    Committee,
    CommitteeIssue,
    CommitteeMember,
    CommitteeReplacement,
    CommitteeRun,
)
from backend.modules.dossier.models import SubmissionAccessGrant
from backend.modules.enrolment.models import (
    EligibilityDecision,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.models import User
from backend.modules.identity.passwords import verify_password
from backend.modules.identity.roles import Role
from backend.modules.people.models import (
    ExternalPerson,
    Person,
    Student,
    StudentTopicRequestAccess,
    Teacher,
    TeacherArea,
    TeacherAvailabilityExclusion,
    TeacherDegree,
)
from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    DefenceSlot,
    DefenceSlotPattern,
    Degree,
    KnowledgeArea,
    Room,
    RoomBlackout,
    Term,
)
from backend.modules.registrar.models import RegistrarEvent
from backend.modules.reviews.models import (
    CheckResult as ReviewCheckResult,
)
from backend.modules.reviews.models import (
    Evaluation,
    PrivateApproverNotice,
)
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.modules.submissions.storage import LocalContentAddressedStorage
from backend.modules.theses.models import (
    Thesis,
    ThesisDegree,
    ThesisSupervisor,
    TopicRequest,
)
from backend.modules.topics.models import (
    ConfidentialityRequest,
    ThesisTopic,
)
from backend.shared.domain import (
    CommitteeIssueStatus,
    CommitteeMemberRole,
    CommitteeReplacementStatus,
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeStatus,
    ConfidentialityStatus,
    DefenceAppointmentState,
    EligibilityResult,
    RegistrarEventStatus,
    SchedulingRunScope,
    SchedulingRunStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisStatus,
    ThesisTermOutcomeStatus,
    ThesisTopicStatus,
    TopicRequestStatus,
)


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str = ""


def _result(name: str, ok: bool, detail: str = "") -> CheckResult:
    return CheckResult(name=name, ok=ok, detail=detail)


def _count(session: Session, model: Any, *conditions: Any) -> int:
    statement = select(func.count()).select_from(model)
    if conditions:
        statement = statement.where(*conditions)
    return int(session.scalar(statement) or 0)


def _expected_counts(spec: VolumeSpec) -> dict[str, int]:
    return {
        "teachers": spec.teachers,
        "students": spec.students,
        "external_advisors": spec.external_advisors,
        "topics": spec.topics,
        "requests": spec.requests,
        "theses": spec.theses,
        "attempts": spec.theses + spec.additional_theses,
        "active_attempts": spec.theses,
        "committees": spec.theses + spec.additional_theses,
        "active_committees": spec.theses,
        "appointments": spec.theses + spec.additional_theses,
        "active_appointments": spec.active_appointments,
        "cancelled_appointments": spec.cancelled_appointments,
        "submissions": spec.submissions,
        "submission_versions": spec.submission_versions,
        "active_versions": spec.submissions,
        "superseded_versions": spec.superseded_versions,
        "file_objects": spec.file_objects,
        "under_review_submissions": spec.submission_review,
        "approved_submissions": spec.submission_approved,
        "expired_submissions": spec.submission_expired,
        "approved_checks": spec.approved_checks,
        "approved_evaluations": spec.approved_evaluations,
        "private_notices": spec.private_notices,
        "active_access_grants": spec.active_access_grants,
        "scheduling_runs": 4,
        "committee_runs": 4,
        "issues": spec.issues,
        "replacements": spec.replacements,
        "pending_replacements": spec.pending_replacements,
    }


def _check_reference(session: Session, spec: VolumeSpec) -> list[CheckResult]:
    results: list[CheckResult] = []
    year = session.scalar(select(AcademicYear).where(AcademicYear.code == spec.year_code))
    results.append(_result("reference academic year", year is not None, spec.year_code))
    for code in ("T1", "T2"):
        term = (
            session.scalar(select(Term).where(Term.academic_year_id == year.id, Term.code == code))
            if year is not None
            else None
        )
        results.append(_result(f"reference term {code}", term is not None))
    for key, code in CALL_CODES.items():
        call = session.scalar(select(DefenceCall).where(DefenceCall.code == code))
        results.append(_result(f"reference call {key}", call is not None, code))
    degree_codes = {row.code for row in session.scalars(select(Degree)).all()}
    results.append(
        _result(
            "reference degrees",
            {item.code for item in DEGREES}.issubset(degree_codes),
            ",".join(sorted(degree_codes)),
        )
    )
    area_codes = {row.code for row in session.scalars(select(KnowledgeArea)).all()}
    results.append(
        _result(
            "reference areas",
            {item.code for item in AREAS}.issubset(area_codes),
            f"{len(area_codes)} areas",
        )
    )
    for room_spec in ROOMS:
        room = session.scalar(select(Room).where(Room.code == room_spec.code))
        ok = (
            room is not None
            and room.concurrent_defences == room_spec.concurrent_defences
            and room.status == room_spec.status.value
        )
        results.append(_result(f"reference room {room_spec.code}", ok))
    for key, values in call_windows(spec).items():
        call = session.scalar(select(DefenceCall).where(DefenceCall.code == str(values["code"])))
        if call is None:
            results.append(_result(f"reference pattern {key}", False, "missing call"))
            continue
        pattern = session.scalar(
            select(DefenceSlotPattern).where(DefenceSlotPattern.call_id == call.id)
        )
        slots = _count(session, DefenceSlot, DefenceSlot.call_id == call.id)
        expected_slots = call_slot_count(spec, key)
        results.append(
            _result(
                f"reference pattern {key}",
                pattern is not None
                and pattern.slot_size_minutes == call_slot_size_minutes(spec)
                and slots == expected_slots,
                f"{slots}/{expected_slots} slots",
            )
        )
    results.append(
        _result(
            "reference blackouts",
            _count(session, RoomBlackout) >= 2,
            f"{_count(session, RoomBlackout)} blackouts",
        )
    )
    return results


def _check_identity(session: Session, spec: VolumeSpec) -> list[CheckResult]:
    results: list[CheckResult] = []
    expected_accounts = 10
    accounts = {
        row.login_id: row
        for row in session.scalars(
            select(User).where(User.login_id.like("vol%")).order_by(User.login_id)
        ).all()
    }
    results.append(
        _result(
            "volume accounts",
            len(accounts) == expected_accounts,
            f"{len(accounts)}/{expected_accounts}",
        )
    )
    for login in (
        "voladmin",
        "volclerkadmin",
        "volclerk",
        "volvice",
        "volcoord",
        "volteacher",
        "volteacher2",
        "volstud1",
        "volstud2",
        "volstud3",
    ):
        user = accounts.get(login)
        results.append(
            _result(
                f"volume account {login}",
                user is not None and verify_password(PASSWORD, user.password_hash),
            )
        )
    admin = accounts.get("voladmin")
    if admin is not None:
        results.append(
            _result(
                "volume admin role",
                Role.SUPERUSER in identity_repository.roles_for_user(session, admin.id),
            )
        )
    vice = accounts.get("volvice")
    if vice is not None:
        results.append(
            _result(
                "volume vice role",
                Role.VICEDEAN in identity_repository.roles_for_user(session, vice.id),
            )
        )
    coord = accounts.get("volcoord")
    if coord is not None:
        scopes = identity_repository.scopes_for_user(session, coord.id)
        results.append(
            _result(
                "volume coordinator scope",
                Role.DEGREE_COORDINATOR in identity_repository.roles_for_user(session, coord.id)
                and bool(scopes.get(Role.DEGREE_COORDINATOR)),
            )
        )
    results.append(
        _result(
            "volume teacher profiles",
            _count(session, Teacher) == spec.teachers,
            f"{_count(session, Teacher)}/{spec.teachers}",
        )
    )
    results.append(
        _result(
            "volume student profiles",
            _count(session, Student) == spec.students,
            f"{_count(session, Student)}/{spec.students}",
        )
    )
    results.append(
        _result(
            "volume external advisors",
            _count(session, ExternalPerson) == spec.external_advisors,
            f"{_count(session, ExternalPerson)}/{spec.external_advisors}",
        )
    )
    results.append(
        _result(
            "volume student access",
            _count(
                session,
                StudentTopicRequestAccess,
                StudentTopicRequestAccess.status == "ALLOWED",
            )
            == spec.students,
        )
    )
    excluded = _count(
        session,
        TeacherAvailabilityExclusion,
        TeacherAvailabilityExclusion.status == "ACTIVE",
    )
    expected_availability = spec.teachers // 10
    results.append(
        _result(
            "volume availability exclusions",
            excluded == expected_availability,
            f"{excluded}/{expected_availability}",
        )
    )
    # No synthetic labels in user-visible names.
    bad_names: list[str] = []
    for person in session.scalars(select(Person)).all():
        full_name = f"{person.first_name} {person.last_name}"
        if any(
            marker in full_name
            for marker in ("Teacher0", "Student0", "Peak", "Human fixture", "[HV")
        ):
            bad_names.append(full_name)
    results.append(_result("volume realistic names", not bad_names, ", ".join(bad_names[:3])))
    return results


def _check_content(session: Session, spec: VolumeSpec) -> list[CheckResult]:
    results: list[CheckResult] = []
    topics = list(session.scalars(select(ThesisTopic)).all())
    by_status: dict[str, int] = defaultdict(int)
    titles: set[str] = set()
    bad_titles: list[str] = []
    for topic in topics:
        by_status[topic.status] += 1
        titles.add(topic.title)
        if any(
            marker in topic.title
            for marker in ("Teacher0", "Student0", "Peak thesis", "[VOL", "[HV")
        ):
            bad_titles.append(topic.title)
    expected_status = {
        ThesisTopicStatus.ASSIGNED.value: spec.assigned_topics,
        ThesisTopicStatus.OPEN.value: spec.open_topics,
        ThesisTopicStatus.DRAFT.value: spec.draft_topics,
        ThesisTopicStatus.CONFIDENTIALITY_APPROVAL.value: spec.approval_topics,
    }
    for status, expected in expected_status.items():
        results.append(
            _result(
                f"topic status {status}",
                by_status.get(status, 0) == expected,
                f"{by_status.get(status, 0)}/{expected}",
            )
        )
    results.append(
        _result(
            "topic total",
            len(topics) == spec.topics,
            f"{len(topics)}/{spec.topics}",
        )
    )
    results.append(
        _result(
            "topic titles unique",
            len(titles) == len(topics),
            f"{len(titles)}/{len(topics)}",
        )
    )
    results.append(_result("topic realistic titles", not bad_titles, ", ".join(bad_titles[:2])))

    confidentiality_counts: dict[str, int] = defaultdict(int)
    for conf_row in session.scalars(select(ConfidentialityRequest)).all():
        confidentiality_counts[conf_row.status] += 1
    expected_confidentiality = {
        ConfidentialityStatus.APPROVED.value: (
            spec.approved_assigned_confidential + spec.approved_open_confidential
        ),
        ConfidentialityStatus.PENDING.value: spec.pending_confidential,
        ConfidentialityStatus.REJECTED.value: spec.rejected_confidential,
        ConfidentialityStatus.WITHDRAWN.value: spec.withdrawn_confidential,
    }
    for status, expected in expected_confidentiality.items():
        results.append(
            _result(
                f"confidentiality {status}",
                confidentiality_counts.get(status, 0) == expected,
                f"{confidentiality_counts.get(status, 0)}/{expected}",
            )
        )

    request_counts: dict[str, int] = defaultdict(int)
    for request_row in session.scalars(select(TopicRequest)).all():
        request_counts[request_row.status] += 1
    expected_requests = {
        TopicRequestStatus.ACCEPTED.value: spec.assigned_topics,
        TopicRequestStatus.PENDING.value: spec.pending_requests,
        TopicRequestStatus.REJECTED.value: spec.rejected_requests,
        TopicRequestStatus.CANCELLED.value: (
            spec.cancelled_assigned_requests + spec.cancelled_withdrawn_requests
        ),
    }
    for status, expected in expected_requests.items():
        results.append(
            _result(
                f"request status {status}",
                request_counts.get(status, 0) == expected,
                f"{request_counts.get(status, 0)}/{expected}",
            )
        )
    results.append(
        _result(
            "request total",
            sum(request_counts.values()) == spec.requests,
            f"{sum(request_counts.values())}/{spec.requests}",
        )
    )
    theses = list(session.scalars(select(Thesis)).all())
    results.append(
        _result(
            "theses total",
            len(theses) == spec.theses
            and all(thesis.status == ThesisStatus.INSCRIBED.value for thesis in theses),
            f"{len(theses)}/{spec.theses}",
        )
    )
    registrar_refs = {thesis.registrar_reference for thesis in theses}
    results.append(
        _result(
            "thesis registrar references",
            len(registrar_refs) == len(theses) and None not in registrar_refs,
        )
    )
    return results


def _check_enrolment(session: Session, spec: VolumeSpec) -> list[CheckResult]:
    results: list[CheckResult] = []
    attempts = list(session.scalars(select(ThesisAttempt)).all())
    active = [row for row in attempts if row.status != ThesisAttemptStatus.CANCELLED.value]
    cancelled = [row for row in attempts if row.status == ThesisAttemptStatus.CANCELLED.value]
    results.append(
        _result(
            "attempt totals",
            len(attempts) == spec.theses + spec.additional_theses
            and len(active) == spec.theses
            and len(cancelled) == spec.additional_theses,
            f"{len(attempts)} total, {len(active)} active, {len(cancelled)} cancelled",
        )
    )
    late = sum(
        1
        for row in attempts
        if row.enrolment_source == ThesisAttemptEnrolmentSource.LATE_ORDINARY.value
    )
    additional = sum(
        1
        for row in attempts
        if row.enrolment_source == ThesisAttemptEnrolmentSource.ADDITIONAL.value
    )
    results.append(
        _result(
            "attempt sources",
            late == spec.late_theses and additional == spec.additional_theses,
            f"late={late}, additional={additional}",
        )
    )
    results.append(
        _result(
            "cancelled additional predecessor",
            len(cancelled) == spec.additional_theses
            and all(row.cancellation_reason for row in cancelled),
        )
    )
    outcomes = list(session.scalars(select(ThesisTermOutcome)).all())
    results.append(
        _result(
            "term outcomes",
            len(outcomes) == spec.theses + spec.additional_theses
            and all(row.status == ThesisTermOutcomeStatus.PENDING.value for row in outcomes),
            f"{len(outcomes)} pending",
        )
    )
    eligibility = list(session.scalars(select(EligibilityDecision)).all())
    current = [row for row in eligibility if row.superseded_by_id is None]
    results.append(
        _result(
            "standing eligibility",
            len(current) == spec.theses
            and all(row.result == EligibilityResult.ELIGIBLE.value for row in current),
            f"{len(current)} current",
        )
    )
    events = list(session.scalars(select(RegistrarEvent)).all())
    results.append(
        _result(
            "registrar events",
            all(row.status == RegistrarEventStatus.APPLIED.value for row in events)
            and len(events) >= spec.theses * 2,
            f"{len(events)} events",
        )
    )
    return results


def _check_committees(session: Session, spec: VolumeSpec) -> list[CheckResult]:
    results: list[CheckResult] = []
    committees = list(session.scalars(select(Committee)).all())
    active = [row for row in committees if row.status == CommitteeStatus.ACTIVE.value]
    superseded = [row for row in committees if row.status == CommitteeStatus.SUPERSEDED.value]
    results.append(
        _result(
            "committee totals",
            len(committees) == spec.theses + spec.additional_theses
            and len(active) == spec.theses
            and len(superseded) == spec.additional_theses,
            f"{len(committees)} total, {len(active)} active, {len(superseded)} superseded",
        )
    )
    reused = [row for row in active if row.reused_from_committee_id is not None]
    results.append(
        _result(
            "reused additional committees",
            len(reused) == spec.additional_theses
            and all(row.reused_from_committee_id for row in reused),
        )
    )
    member_map: dict[str, list[CommitteeMember]] = defaultdict(list)
    for member in session.scalars(select(CommitteeMember)).all():
        member_map[member.committee_id].append(member)
    bad_members: list[str] = []
    for committee in committees:
        members = member_map.get(committee.id, [])
        roles = {member.role for member in members}
        teachers = {member.teacher_id for member in members}
        if (
            len(members) != 3
            or len(teachers) != 3
            or roles
            != {
                CommitteeMemberRole.PRESIDENT.value,
                CommitteeMemberRole.FIRST_VOCAL.value,
                CommitteeMemberRole.SECOND_VOCAL.value,
            }
            or any(not member.full_time_snapshot for member in members)
        ):
            bad_members.append(committee.id)
    results.append(
        _result(
            "committee composition",
            not bad_members,
            f"{len(bad_members)} invalid committees",
        )
    )

    # Check supervisor exclusion, degree, area, and level rules for active committees.
    attempts = {row.id: row for row in session.scalars(select(ThesisAttempt)).all()}
    theses = {row.id: row for row in session.scalars(select(Thesis)).all()}
    topics = {row.id: row for row in session.scalars(select(ThesisTopic)).all()}
    areas = {row.id: row.code for row in session.scalars(select(KnowledgeArea)).all()}
    degrees = {row.id: row for row in session.scalars(select(Degree)).all()}
    primary_degree: dict[str, str] = {}
    for degree_row in session.scalars(select(ThesisDegree)).all():
        if degree_row.kind == "PRIMARY":
            primary_degree[degree_row.thesis_id] = degree_row.degree_id
    supervisors: dict[str, set[str]] = defaultdict(set)
    for supervisor_row in session.scalars(select(ThesisSupervisor)).all():
        if supervisor_row.teacher_id:
            supervisors[supervisor_row.thesis_id].add(supervisor_row.teacher_id)
    teacher_areas: dict[str, set[str]] = defaultdict(set)
    for area_row in session.scalars(select(TeacherArea)).all():
        teacher_areas[area_row.teacher_id].add(area_row.area_id)
    teacher_degrees: dict[str, set[str]] = defaultdict(set)
    for teacher_degree_row in session.scalars(select(TeacherDegree)).all():
        teacher_degrees[teacher_degree_row.teacher_id].add(teacher_degree_row.degree_id)
    bad_rules: list[str] = []
    for committee in active:
        attempt = attempts.get(committee.attempt_id)
        thesis = theses.get(attempt.thesis_id) if attempt is not None else None
        members = member_map.get(committee.id, [])
        if attempt is None or thesis is None or len(members) != 3:
            bad_rules.append(committee.id)
            continue
        topic = topics.get(thesis.source_topic_id)
        primary = primary_degree.get(thesis.id)
        degree = degrees.get(primary or "")
        thesis_areas = {
            areas.get(topic.main_area_id) if topic is not None else None,
            (
                areas.get(topic.secondary_area_id)
                if topic is not None and topic.secondary_area_id
                else None
            ),
        }
        thesis_areas.discard(None)
        main_area = areas.get(topic.main_area_id) if topic is not None else None
        by_role = {member.role: member for member in members}
        for member in members:
            if member.teacher_id in supervisors.get(thesis.id, set()):
                bad_rules.append(f"{committee.id}:supervisor")
            member_areas = {
                areas[area_id]
                for area_id in teacher_areas.get(member.teacher_id, set())
                if area_id in areas
            }
            member_degrees = teacher_degrees.get(member.teacher_id, set())
            if degree is not None and member.role in {
                CommitteeMemberRole.PRESIDENT.value,
                CommitteeMemberRole.FIRST_VOCAL.value,
            }:
                if degree.kind == "DOUBLE":
                    base_ids = {row.id for row in degrees.values() if row.code in {"GINF", "GTIC"}}
                    allowed = {degree.id, *base_ids}
                else:
                    allowed = {degree.id}
                if not (member_degrees & allowed):
                    bad_rules.append(f"{committee.id}:degree:{member.teacher_id}:{degree.code}")
            if member.role == CommitteeMemberRole.PRESIDENT.value:
                if not (member_areas & thesis_areas):
                    bad_rules.append(f"{committee.id}:president-area")
            elif member.role == CommitteeMemberRole.FIRST_VOCAL.value:
                if not (member_areas & thesis_areas):
                    bad_rules.append(f"{committee.id}:vocal-area")
            elif member.role == CommitteeMemberRole.SECOND_VOCAL.value and degree is not None:
                if degree.level == "MASTER":
                    if not (member_areas & thesis_areas):
                        bad_rules.append(f"{committee.id}:second-master")
                elif member_areas & thesis_areas:
                    bad_rules.append(f"{committee.id}:second-undergrad")
        president_member = by_role.get(CommitteeMemberRole.PRESIDENT.value)
        vocal_member = by_role.get(CommitteeMemberRole.FIRST_VOCAL.value)
        president_id = president_member.teacher_id if president_member is not None else ""
        vocal_id = vocal_member.teacher_id if vocal_member is not None else ""
        president_areas = {
            areas[area_id] for area_id in teacher_areas.get(president_id, set()) if area_id in areas
        }
        vocal_areas = {
            areas[area_id] for area_id in teacher_areas.get(vocal_id, set()) if area_id in areas
        }
        if main_area is not None and main_area not in (president_areas | vocal_areas):
            bad_rules.append(f"{committee.id}:main-area")
    results.append(
        _result(
            "committee rule invariants",
            not bad_rules,
            f"{len(bad_rules)} violations" + (f" ({bad_rules[0]})" if bad_rules else ""),
        )
    )
    return results


def _check_scheduling(session: Session, spec: VolumeSpec) -> list[CheckResult]:
    results: list[CheckResult] = []
    calls = {row.code: row for row in session.scalars(select(DefenceCall)).all()}
    slots = {row.id: row for row in session.scalars(select(DefenceSlot)).all()}
    rooms = {row.id: row for row in session.scalars(select(Room)).all()}
    blackouts = {(row.room_id, row.slot_id) for row in session.scalars(select(RoomBlackout)).all()}
    appointments = list(session.scalars(select(DefenceAppointment)).all())
    active = [
        row
        for row in appointments
        if row.state
        in {
            DefenceAppointmentState.PROVISIONAL.value,
            DefenceAppointmentState.CONFIRMED.value,
        }
    ]
    cancelled = [
        row for row in appointments if row.state == DefenceAppointmentState.CANCELLED.value
    ]
    results.append(
        _result(
            "appointment totals",
            len(appointments) == spec.theses + spec.additional_theses
            and len(active) == spec.active_appointments
            and len(cancelled) == spec.cancelled_appointments,
            f"{len(appointments)} total, {len(active)} active, {len(cancelled)} cancelled",
        )
    )
    peak_call = calls.get(CALL_CODES["t2"])
    peak_active = (
        [row for row in active if peak_call is not None and row.call_id == peak_call.id]
        if peak_call is not None
        else []
    )
    provisional = [
        row for row in peak_active if row.state == DefenceAppointmentState.PROVISIONAL.value
    ]
    confirmed = [row for row in peak_active if row.state == DefenceAppointmentState.CONFIRMED.value]
    results.append(
        _result(
            "peak appointment mix",
            len(peak_active) == spec.peak_theses
            and len(provisional) > 0
            and len(confirmed) > 0
            and len(provisional) == spec.peak_theses * 5 // 8,
            f"{len(provisional)} provisional, {len(confirmed)} confirmed",
        )
    )
    runs = list(session.scalars(select(SchedulingRun)).all())
    results.append(
        _result(
            "scheduling runs",
            len(runs) == 4
            and all(row.status == SchedulingRunStatus.COMPLETED.value for row in runs)
            and sum(row.assigned_count for row in runs) == spec.theses + spec.additional_theses,
            f"{len(runs)} runs, {sum(row.assigned_count for row in runs)} assigned",
        )
    )
    committee_runs = list(session.scalars(select(CommitteeRun)).all())
    results.append(
        _result(
            "committee runs",
            len(committee_runs) == 4
            and all(row.status == CommitteeRunStatus.COMPLETED.value for row in committee_runs)
            and sum(
                _count(session, Committee, Committee.run_id == row.id) for row in committee_runs
            )
            == spec.theses + spec.additional_theses,
            f"{len(committee_runs)} runs",
        )
    )
    # Active appointment structural, capacity, blackout, and teacher conflict checks.
    members_by_committee: dict[str, list[str]] = defaultdict(list)
    for member in session.scalars(select(CommitteeMember)).all():
        members_by_committee[member.committee_id].append(member.teacher_id)
    attempts = {row.id: row for row in session.scalars(select(ThesisAttempt)).all()}
    supervisors: dict[str, set[str]] = defaultdict(set)
    for row in session.scalars(select(ThesisSupervisor)).all():
        if row.teacher_id:
            supervisors[row.thesis_id].add(row.teacher_id)
    committees = {row.id: row for row in session.scalars(select(Committee)).all()}
    slot_counts: dict[str, int] = defaultdict(int)
    teacher_slot_conflicts: list[str] = []
    bad_appointments: list[str] = []
    for appointment in active:
        committee = committees.get(appointment.committee_id)
        slot = slots.get(appointment.slot_id)
        room = rooms.get(appointment.room_id)
        attempt = attempts.get(appointment.attempt_id)
        call = next((row for row in calls.values() if row.id == appointment.call_id), None)
        if (
            committee is None
            or committee.status != CommitteeStatus.ACTIVE.value
            or committee.attempt_id != appointment.attempt_id
            or slot is None
            or room is None
            or room.status != "ACTIVE"
            or attempt is None
            or call is None
            or slot.call_id != call.id
            or appointment.state not in {"PROVISIONAL", "CONFIRMED"}
            or (appointment.room_id, appointment.slot_id) in blackouts
        ):
            bad_appointments.append(appointment.id)
            continue
        slot_counts[appointment.slot_id] += 1
        if slot_counts[appointment.slot_id] > (call.max_simultaneous_defences or 1000):
            bad_appointments.append(f"{appointment.id}:max-simultaneous")
        if max(1, room.concurrent_defences) < 1:
            bad_appointments.append(f"{appointment.id}:room-capacity")
        teachers = set(members_by_committee.get(committee.id, [])) | supervisors.get(
            attempt.thesis_id, set()
        )
        for teacher_id in teachers:
            key = f"{appointment.call_id}:{appointment.slot_id}:{teacher_id}"
            if key in teacher_slot_conflicts:
                bad_appointments.append(f"{appointment.id}:teacher-conflict")
            teacher_slot_conflicts.append(key)
    results.append(
        _result(
            "appointment invariants",
            not bad_appointments,
            f"{len(bad_appointments)} violations"
            + (f" ({bad_appointments[0]})" if bad_appointments else ""),
        )
    )
    cancelled_committee_ids = {row.committee_id for row in cancelled}
    results.append(
        _result(
            "cancelled appointment histories",
            len(cancelled) == spec.cancelled_appointments
            and all(row.cancel_reason for row in cancelled)
            and len(cancelled_committee_ids) == spec.cancelled_appointments,
            f"{len(cancelled)} cancelled, {len(cancelled_committee_ids)} committees",
        )
    )
    return results


def _check_issues(session: Session, spec: VolumeSpec) -> list[CheckResult]:
    results: list[CheckResult] = []
    issues = list(session.scalars(select(CommitteeIssue)).all())
    replacements = list(session.scalars(select(CommitteeReplacement)).all())
    issue_counts: dict[str, int] = defaultdict(int)
    for row in issues:
        issue_counts[row.status] += 1
    expected_open = spec.issues - spec.pending_replacements - spec.rejected_replacements
    results.append(
        _result(
            "issue totals",
            len(issues) == spec.issues
            and issue_counts.get(CommitteeIssueStatus.OPEN.value, 0) == expected_open
            and issue_counts.get(CommitteeIssueStatus.REPLACEMENT_PENDING.value, 0)
            == spec.pending_replacements
            and issue_counts.get(CommitteeIssueStatus.DISMISSED.value, 0)
            == spec.rejected_replacements,
            f"{len(issues)} issues",
        )
    )
    pending = [
        row for row in replacements if row.status == CommitteeReplacementStatus.PENDING.value
    ]
    rejected = [
        row for row in replacements if row.status == CommitteeReplacementStatus.REJECTED.value
    ]
    results.append(
        _result(
            "replacement totals",
            len(replacements) == spec.replacements
            and len(pending) == spec.pending_replacements
            and len(rejected) == spec.rejected_replacements,
            f"{len(replacements)} replacements, {len(pending)} pending",
        )
    )
    issue_by_id = {row.id: row for row in issues}
    results.append(
        _result(
            "pending replacement linkage",
            all(
                row.issue_id is not None
                and issue_by_id.get(row.issue_id) is not None
                and issue_by_id[row.issue_id].status
                == CommitteeIssueStatus.REPLACEMENT_PENDING.value
                and row.replaced_committee_member_id is not None
                for row in pending
            ),
        )
    )
    results.append(
        _result(
            "rejected replacement linkage",
            all(
                row.issue_id is not None
                and issue_by_id.get(row.issue_id) is not None
                and issue_by_id[row.issue_id].status == CommitteeIssueStatus.DISMISSED.value
                for row in rejected
            ),
        )
    )
    return results


def _check_representative(
    session: Session,
    settings: Any,
    spec: VolumeSpec,
    manifest: VolumeManifest,
) -> list[CheckResult]:
    results: list[CheckResult] = []
    ids = manifest.ids
    thesis_id = ids.get("representative.thesis_id")
    attempt_id = ids.get("representative.attempt_id")
    committee_id = ids.get("representative.committee_id")
    appointment_id = ids.get("representative.appointment_id")
    committee_run_id = ids.get("representative.committee_run_id")
    scheduling_run_id = ids.get("representative.scheduling_run_id")
    thesis = session.get(Thesis, thesis_id) if thesis_id else None
    attempt = session.get(ThesisAttempt, attempt_id) if attempt_id else None
    committee = session.get(Committee, committee_id) if committee_id else None
    appointment = session.get(DefenceAppointment, appointment_id) if appointment_id else None
    committee_run = session.get(CommitteeRun, committee_run_id) if committee_run_id else None
    scheduling_run = session.get(SchedulingRun, scheduling_run_id) if scheduling_run_id else None
    results.append(
        _result(
            "representative thesis",
            thesis is not None
            and thesis.status == ThesisStatus.INSCRIBED.value
            and thesis.registrar_reference is not None
            and thesis.registrar_reference.startswith("VOL-REP-"),
        )
    )
    results.append(
        _result(
            "representative attempt",
            attempt is not None
            and attempt.status == ThesisAttemptStatus.ENROLLED.value
            and attempt.enrolment_source == ThesisAttemptEnrolmentSource.LATE_ORDINARY.value
            and bool(attempt.late_reason),
        )
    )
    results.append(
        _result(
            "representative committee",
            committee is not None
            and committee.status == CommitteeStatus.ACTIVE.value
            and committee_run is not None
            and committee_run.scope == CommitteeRunScope.SINGLE_ATTEMPT.value,
        )
    )
    results.append(
        _result(
            "representative appointment",
            appointment is not None
            and appointment.state == DefenceAppointmentState.CONFIRMED.value
            and appointment.pinned is True
            and scheduling_run is not None
            and scheduling_run.scope == SchedulingRunScope.SINGLE_ATTEMPT.value,
        )
    )
    results.append(
        _result(
            "representative service run counts",
            committee_run is not None
            and scheduling_run is not None
            and committee_run.status == CommitteeRunStatus.COMPLETED.value
            and scheduling_run.status == SchedulingRunStatus.COMPLETED.value,
        )
    )
    # Manifest summary and separate path check.
    expected = _expected_counts(spec)
    mismatches = {
        key: (manifest.summary.get(key), value)
        for key, value in expected.items()
        if manifest.summary.get(key) != value
    }
    mismatch_suffix = f" ({next(iter(mismatches))})" if mismatches else ""
    results.append(
        _result(
            "volume manifest summary",
            not mismatches,
            f"{len(mismatches)} mismatches{mismatch_suffix}",
        )
    )
    results.append(
        _result(
            "separate volume manifest",
            manifest.profile == "volume" and manifest.anchor == spec.anchor.isoformat(),
            str(manifest.anchor),
        )
    )
    del settings
    return results


def _check_submissions(
    database: Any,
    settings: Any,
    spec: VolumeSpec,
    manifest: VolumeManifest,
) -> list[CheckResult]:
    results: list[CheckResult] = []
    storage = LocalContentAddressedStorage(settings.files_root)
    with database.read_session() as session:
        submissions = list(session.scalars(select(Submission)).all())
        versions = list(session.scalars(select(SubmissionVersion)).all())
        files = list(session.scalars(select(FileObject)).all())
        checks = list(session.scalars(select(ReviewCheckResult)).all())
        evaluations = list(session.scalars(select(Evaluation)).all())
        notices = list(session.scalars(select(PrivateApproverNotice)).all())
        grants = list(session.scalars(select(SubmissionAccessGrant)).all())
        attempts = list(session.scalars(select(ThesisAttempt)).all())
        appointments = list(session.scalars(select(DefenceAppointment)).all())
        active_versions = [row for row in versions if row.status == "ACTIVE"]
        superseded_versions = [row for row in versions if row.status == "SUPERSEDED"]
        approved_versions = [row for row in active_versions if row.approved_at is not None]
        locked_submissions = [row for row in submissions if row.status == "LOCKED"]
        open_submissions = [row for row in submissions if row.status == "OPEN"]
        under_review = [
            row for row in attempts if row.status == ThesisAttemptStatus.UNDER_REVIEW.value
        ]
        approved_attempts = [
            row for row in attempts if row.status == ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
        ]
        expired_attempts = [
            row for row in attempts if row.status == ThesisAttemptStatus.EXPIRED.value
        ]
        approved_attempt_ids = {row.id for row in approved_attempts}
        approved_version_ids = {row.id for row in approved_versions}
        grant_versions = {row.submission_version_id for row in grants}
        current_committee_members: dict[str, set[str]] = defaultdict(set)
        for member in session.scalars(select(CommitteeMember)).all():
            current_committee_members[member.committee_id].add(member.teacher_id)
        approved_committee: dict[str, str] = {}
        for row in submissions:
            if row.id in {version.submission_id for version in approved_versions}:
                attempt = next(
                    (item for item in attempts if item.id == row.attempt_id),
                    None,
                )
                if attempt is not None:
                    committee = session.scalar(
                        select(Committee).where(
                            Committee.attempt_id == attempt.id,
                            Committee.status == CommitteeStatus.ACTIVE.value,
                        )
                    )
                    if committee is not None:
                        approved_committee[row.id] = committee.id
        storage_ok = all(
            storage.verify_object(
                row.storage_key,
                expected_size=row.size_bytes,
                expected_sha256=row.sha256,
            )
            for row in files
        )
        temp_clean = list(storage.iter_temp_files()) == []
        stored_keys = {key for key, _path in storage.iter_objects()}
        referenced_keys = {row.storage_key for row in files}
        objects_exact = stored_keys == referenced_keys
        stored_bytes = sum(row.size_bytes for row in files)
        unique_hashes = len({row.sha256 for row in files})
        granted_ok = all(
            len({row.teacher_id for row in grants if row.submission_version_id == version.id}) == 3
            and {
                row.teacher_id
                for row in grants
                if row.submission_version_id == version.id and row.revoked_at is None
            }
            == current_committee_members.get(
                approved_committee.get(version.submission_id, ""), set()
            )
            for version in approved_versions
        )
        expired_attempts_set = {row.id for row in expired_attempts}
        expired_appointments = [
            row
            for row in appointments
            if row.attempt_id in expired_attempts_set
            and row.state == DefenceAppointmentState.CANCELLED.value
            and row.cancel_reason == "SUBMISSION_DEADLINE_EXPIRED"
        ]
        review_approver_ok = all(
            session.scalar(
                select(ThesisSupervisor.id).where(
                    ThesisSupervisor.thesis_id == attempt.thesis_id,
                    ThesisSupervisor.role == "ADVISOR",
                )
            )
            is not None
            for attempt in under_review
        )
        volteacher = identity_repository.get_user_by_login_id(session, "volteacher")
        volteacher_person_id = volteacher.person_id if volteacher is not None else ""
        review_approver_ok = review_approver_ok and all(
            session.scalar(
                select(ThesisSupervisor.id)
                .join(Teacher, Teacher.id == ThesisSupervisor.teacher_id)
                .where(
                    ThesisSupervisor.thesis_id == attempt.thesis_id,
                    ThesisSupervisor.role == "ADVISOR",
                    Teacher.person_id == volteacher_person_id,
                )
            )
            is not None
            for attempt in under_review
        )
        dossier_attempt_id = manifest.ids.get("submission.approved_attempt_id", "")
        dossier_version_id = manifest.ids.get("submission.approved_version_id", "")
        dossier_login = manifest.ids.get("submission.dossier_login", "")
        dossier_committee = session.scalar(
            select(Committee).where(
                Committee.attempt_id == dossier_attempt_id,
                Committee.status == CommitteeStatus.ACTIVE.value,
            )
        )
        dossier_members: set[str] = set()
        if dossier_committee is not None:
            dossier_members = {
                session.scalar(
                    select(User.login_id)
                    .join(Person, Person.id == User.person_id)
                    .join(Teacher, Teacher.person_id == Person.id)
                    .where(Teacher.id == member.teacher_id)
                )
                or ""
                for member in session.scalars(
                    select(CommitteeMember).where(
                        CommitteeMember.committee_id == dossier_committee.id
                    )
                ).all()
            }
        dossier_grant_ok = (
            dossier_attempt_id in approved_attempt_ids
            and dossier_version_id in approved_version_ids
            and dossier_login in dossier_members
            and dossier_version_id in grant_versions
        )
        review_expected = spec.submission_review
        approved_expected = spec.submission_approved
        expired_expected = spec.submission_expired
    results.append(
        _result(
            "submission totals",
            len(submissions) == spec.submissions
            and len(versions) == spec.submission_versions
            and len(active_versions) == spec.submissions
            and len(superseded_versions) == spec.superseded_versions
            and len(files) == spec.file_objects
            and len(approved_versions) == spec.submission_approved,
            f"{len(submissions)} submissions, {len(versions)} versions, {len(files)} files",
        )
    )
    results.append(
        _result(
            "submission state mix",
            len(open_submissions) == review_expected + expired_expected
            and len(locked_submissions) == approved_expected
            and len(under_review) == review_expected
            and len(approved_attempts) == approved_expected
            and len(expired_attempts) == expired_expected,
            (
                f"{len(under_review)} review, {len(approved_attempts)} approved, "
                f"{len(expired_attempts)} expired"
            ),
        )
    )
    results.append(
        _result(
            "submission file objects",
            storage_ok
            and temp_clean
            and objects_exact
            and stored_bytes == manifest.summary.get("stored_file_bytes")
            and unique_hashes == len(files)
            and stored_bytes > 0,
            f"{len(files)} files, {stored_bytes} bytes",
        )
    )
    results.append(
        _result(
            "submission review metadata",
            len(checks) == spec.approved_checks
            and all(row.recording_mode == "NORMAL" for row in checks)
            and len(evaluations) == spec.approved_evaluations
            and all(row.status == "FROZEN" and row.snapshot_json is not None for row in evaluations)
            and len(notices) == spec.private_notices
            and all(row.frozen_at is not None for row in notices),
            f"{len(checks)} checks, {len(evaluations)} evaluations, {len(notices)} notices",
        )
    )
    required_manifest_ids = (
        "submission.review_attempt_id",
        "submission.review_submission_id",
        "submission.review_version_id",
        "submission.approved_attempt_id",
        "submission.approved_version_id",
        "submission.expired_attempt_id",
        "submission.dossier_login",
    )
    manifest_ids_ok = all(bool(manifest.ids.get(key)) for key in required_manifest_ids)
    results.append(
        _result(
            "submission dossier grants",
            len(grants) == spec.active_access_grants
            and all(row.revoked_at is None for row in grants)
            and granted_ok
            and dossier_grant_ok
            and manifest_ids_ok,
            f"{len(grants)} grants",
        )
    )
    results.append(
        _result(
            "submission expired effects",
            len(expired_appointments) == expired_expected
            and all(row.additional_call_eligible_at is not None for row in expired_attempts),
            f"{len(expired_appointments)} cancelled",
        )
    )
    results.append(
        _result(
            "submission approver slice",
            review_approver_ok and review_expected > 0,
        )
    )
    return results


def run_volume_checks(
    database: Any,
    settings: Any,
    spec: VolumeSpec,
    manifest: VolumeManifest,
) -> list[CheckResult]:
    with database.read_session() as session:
        results: list[CheckResult] = []
        results.extend(_check_reference(session, spec))
        results.extend(_check_identity(session, spec))
        results.extend(_check_content(session, spec))
        results.extend(_check_enrolment(session, spec))
        results.extend(_check_committees(session, spec))
        results.extend(_check_scheduling(session, spec))
        results.extend(_check_issues(session, spec))
        results.extend(_check_representative(session, settings, spec, manifest))
        expected = _expected_counts(spec)
        results.append(
            _result(
                "manifest path",
                Path(settings.runtime_dir).joinpath("volume", "volume-manifest.json").exists(),
            )
        )
        # Persist nothing; the manifest is written by apply_volume.
        del expected
    results.extend(_check_submissions(database, settings, spec, manifest))
    return results
