"""Read-only checks for the human fixture data catalogue."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Any, cast

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.cli.fixtures.context import FixtureContext, actor_for
from backend.cli.fixtures.manifest import load_manifest
from backend.cli.fixtures.scenarios import ORDINARY_TITLE
from backend.cli.fixtures.specs import (
    AREAS,
    BLACKOUT,
    DEGREES,
    MFA_LOGINS,
    PASSWORD,
    PERSONAS,
    ROOMS,
)
from backend.modules.audit.models import AuditEvent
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
)
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.models import User
from backend.modules.identity.passwords import verify_password
from backend.modules.identity.roles import Role
from backend.modules.notifications.models import OutboxEvent
from backend.modules.people.models import (
    Person,
    Teacher,
    TeacherAvailabilityExclusion,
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
from backend.modules.registrar.models import (
    CsvImportBatch,
    CsvImportRow,
    RegistrarTask,
    RegistrarTaskItem,
)
from backend.modules.reviews.models import (
    CheckResult as ReviewCheckResult,
)
from backend.modules.reviews.models import (
    Evaluation,
    PrivateApproverNotice,
)
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.platform.errors import ProblemException


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str


def _result(name: str, ok: bool, detail: str = "") -> CheckResult:
    return CheckResult(name=name, ok=ok, detail=detail)


def _check_identity(context: FixtureContext) -> list[CheckResult]:
    results: list[CheckResult] = []
    emails = [persona.email for persona in PERSONAS]
    with context.database.read_session() as session:
        users = list(
            session.scalars(
                select(User)
                .join(Person, Person.id == User.person_id)
                .where(Person.email.in_(emails))
            ).all()
        )
        expected_accounts = sum(1 for persona in PERSONAS if persona.external_organisation is None)
        scenario = load_manifest(context.settings).scenario
        account_adding = scenario in {"room-concurrency", "registrar-imports"}
        account_ok = (
            len(users) >= expected_accounts if account_adding else len(users) == expected_accounts
        )
        results.append(
            _result(
                "L0 accounts",
                account_ok,
                f"{len(users)}/{expected_accounts}",
            )
        )
        by_login = {user.login_id: user for user in users}
        for persona in PERSONAS:
            user = by_login.get(persona.login_id)
            if persona.external_organisation is not None:
                person = session.scalar(select(Person).where(Person.email == persona.email))
                results.append(
                    _result(
                        f"L0 external {persona.login_id}",
                        person is not None and person.external_person is not None,
                    )
                )
                continue
            results.append(_result(f"L0 account {persona.login_id}", user is not None))
            if user is None:
                continue
            results.append(
                _result(
                    f"L0 password {persona.login_id}",
                    verify_password(PASSWORD, user.password_hash),
                )
            )
            results.append(
                _result(
                    f"L0 MFA {persona.login_id}",
                    user.mfa_enabled == (persona.login_id in MFA_LOGINS),
                )
            )
        for login, role in (
            ("admin", Role.SUPERUSER),
            ("clerkadmin", Role.CLERK_ADMIN),
            ("vice", Role.VICEDEAN),
            ("coord", Role.DEGREE_COORDINATOR),
        ):
            user = by_login.get(login)
            roles = identity_repository.roles_for_user(session, user.id) if user else set()
            results.append(_result(f"L0 role {login}:{role.value}", role in roles))
        coord = by_login.get("coord")
        if coord is not None:
            scopes = identity_repository.scopes_for_user(session, coord.id)
            results.append(
                _result(
                    "L0 scope coord:GINF",
                    bool(scopes.get(Role.DEGREE_COORDINATOR)),
                )
            )
    return results


def _check_reference(context: FixtureContext) -> list[CheckResult]:
    results: list[CheckResult] = []
    with context.database.read_session() as session:
        year = session.scalar(select(AcademicYear).where(AcademicYear.code == "HV-2026-2027"))
        results.append(_result("L1 academic year", year is not None))
        if year is not None:
            for code in ("HV-T0", "HV-T1", "HV-T2"):
                term = session.scalar(
                    select(Term).where(Term.academic_year_id == year.id, Term.code == code)
                )
                results.append(_result(f"L1 term {code}", term is not None))
        for code in ("HV-ORD", "HV-ADD"):
            call = (
                session.scalar(
                    select(DefenceCall)
                    .join(Term, Term.id == DefenceCall.term_id)
                    .where(
                        Term.academic_year_id == year.id,
                        DefenceCall.code == code,
                    )
                )
                if year is not None
                else None
            )
            results.append(_result(f"L1 call {code}", call is not None))
        for degree_spec in DEGREES:
            degree = session.scalar(select(Degree).where(Degree.code == degree_spec.code))
            results.append(_result(f"L1 degree {degree_spec.code}", degree is not None))
        for area_spec in AREAS:
            area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == area_spec.code))
            results.append(_result(f"L1 area {area_spec.code}", area is not None))
    return results


def _check_resources(context: FixtureContext) -> list[CheckResult]:
    results: list[CheckResult] = []
    scenario = load_manifest(context.settings).scenario
    resource_mutation = scenario in {"infeasible", "room-concurrency"}
    with context.database.read_session() as session:
        for spec in ROOMS:
            room = session.scalar(select(Room).where(Room.code == spec.code))
            if resource_mutation:
                ok = room is not None and room.concurrent_defences == spec.concurrent_defences
            else:
                ok = (
                    room is not None
                    and room.concurrent_defences == spec.concurrent_defences
                    and room.status == spec.status.value
                )
            results.append(_result(f"L2 room {spec.code}", ok))
        ordinary = session.scalar(
            select(DefenceSlotPattern)
            .join(DefenceCall, DefenceCall.id == DefenceSlotPattern.call_id)
            .where(DefenceCall.code == "HV-ORD")
        )
        additional = session.scalar(
            select(DefenceSlotPattern)
            .join(DefenceCall, DefenceCall.id == DefenceSlotPattern.call_id)
            .where(DefenceCall.code == "HV-ADD")
        )
        results.append(_result("L2 ordinary pattern", ordinary is not None))
        results.append(_result("L2 additional pattern", additional is not None))
        for call_code, expected in (("HV-ORD", 12), ("HV-ADD", 9)):
            call = session.scalar(select(DefenceCall).where(DefenceCall.code == call_code))
            count = (
                session.scalar(
                    select(func.count())
                    .select_from(DefenceSlot)
                    .where(DefenceSlot.call_id == call.id)
                )
                if call is not None
                else 0
            )
            if resource_mutation and call_code == "HV-ORD":
                ok = int(count or 0) >= 1
            else:
                ok = int(count or 0) == expected
            results.append(_result(f"L2 slots {call_code}", ok, f"{count}/{expected}"))
        if not resource_mutation:
            blackout_count = session.scalar(
                select(func.count())
                .select_from(RoomBlackout)
                .where(RoomBlackout.reason == BLACKOUT.reason)
            )
            results.append(_result("L2 blackout", int(blackout_count or 0) >= 1))
    return results


def _check_ordinary_single(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        thesis = session.scalar(select(Thesis).where(Thesis.title == ORDINARY_TITLE))
        if thesis is None:
            return []
        attempt = session.scalar(select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis.id))
        committee = (
            session.scalar(select(Committee).where(Committee.attempt_id == attempt.id))
            if attempt is not None
            else None
        )
        appointment = (
            session.scalar(
                select(DefenceAppointment).where(DefenceAppointment.attempt_id == attempt.id)
            )
            if attempt is not None
            else None
        )
    return [
        _result("ordinary-single attempt", attempt is not None and attempt.status == "ENROLLED"),
        _result("ordinary-single committee", committee is not None),
        _result(
            "ordinary-single appointment",
            appointment is not None
            and appointment.state == "CONFIRMED"
            and appointment.pinned is True,
        ),
    ]


def _scenario_name(context: FixtureContext) -> str:
    return load_manifest(context.settings).scenario


def _thesis(session: Session, title: str) -> Thesis | None:
    return cast(Thesis | None, session.scalar(select(Thesis).where(Thesis.title == title)))


def _attempts(session: Session, thesis_id: str) -> list[ThesisAttempt]:
    return list(
        session.scalars(
            select(ThesisAttempt)
            .where(ThesisAttempt.thesis_id == thesis_id)
            .order_by(ThesisAttempt.created_at, ThesisAttempt.id)
        ).all()
    )


def _committee(session: Session, attempt_id: str, *, active_only: bool = False) -> Committee | None:
    query = select(Committee).where(Committee.attempt_id == attempt_id)
    if active_only:
        query = query.where(Committee.status == "ACTIVE")
    return cast(
        Committee | None,
        session.scalar(query.order_by(Committee.created_at.desc()).limit(1)),
    )


def _latest_appointment(session: Session, attempt_id: str) -> DefenceAppointment | None:
    return cast(
        DefenceAppointment | None,
        session.scalar(
            select(DefenceAppointment)
            .where(DefenceAppointment.attempt_id == attempt_id)
            .order_by(DefenceAppointment.created_at.desc(), DefenceAppointment.id.desc())
            .limit(1)
        ),
    )


def _active_appointment(session: Session, attempt_id: str) -> DefenceAppointment | None:
    return cast(
        DefenceAppointment | None,
        session.scalar(
            select(DefenceAppointment)
            .where(
                DefenceAppointment.attempt_id == attempt_id,
                DefenceAppointment.state.in_(("PROVISIONAL", "CONFIRMED")),
            )
            .order_by(DefenceAppointment.created_at.desc())
            .limit(1)
        ),
    )


def _history(session: Session, attempt_id: str) -> list[DefenceAppointment]:
    return list(
        session.scalars(
            select(DefenceAppointment)
            .where(DefenceAppointment.attempt_id == attempt_id)
            .order_by(DefenceAppointment.created_at, DefenceAppointment.id)
        ).all()
    )


def _outbox_templates(session: Session) -> list[str]:
    templates: list[str] = []
    for event in session.scalars(select(OutboxEvent).order_by(OutboxEvent.created_at)).all():
        try:
            payload = json.loads(event.payload_json)
        except (TypeError, json.JSONDecodeError):
            continue
        key = payload.get("template_key")
        if isinstance(key, str):
            templates.append(key)
    return templates


def _forbidden(action: Callable[[], Any]) -> bool:
    try:
        action()
    except ProblemException as exc:
        return exc.status_code == 403
    return False


def _allowed(action: Callable[[], Any]) -> bool:
    try:
        action()
    except ProblemException:
        return False
    return True


def _check_clerk_review(context: FixtureContext) -> list[CheckResult]:
    from backend.modules.identity.roles import Permission

    with context.database.read_session() as session:
        thesis = _thesis(session, "[HV clerk-review] Single-degree thesis")
        if thesis is None:
            return [_result("clerk-review thesis", False)]
        attempts = _attempts(session, thesis.id)
        attempt = attempts[0] if attempts else None
        committee = _committee(session, attempt.id, active_only=True) if attempt else None
        committee_count = (
            session.scalar(
                select(func.count())
                .select_from(CommitteeMember)
                .where(CommitteeMember.committee_id == committee.id)
            )
            if committee
            else 0
        )
        run = (
            session.scalar(
                select(SchedulingRun)
                .where(SchedulingRun.call_id == attempt.call_id)
                .order_by(SchedulingRun.created_at.desc())
                .limit(1)
            )
            if attempt
            else None
        )
        appointment = _latest_appointment(session, attempt.id) if attempt else None
        student_projection = context.scheduling.list_my_appointments(
            actor_for(context, "stud1"), limit=20, offset=0
        )
        clerk = actor_for(context, "clerk")
        clerkadmin = actor_for(context, "clerkadmin")
    return [
        _result("clerk-review attempt", attempt is not None and attempt.status == "ENROLLED"),
        _result(
            "clerk-review committee",
            committee is not None and int(committee_count or 0) == 3,
        ),
        _result(
            "clerk-review run",
            run is not None
            and run.status == "COMPLETED"
            and run.diagnostic_count == 0
            and run.assigned_count == 1,
        ),
        _result(
            "clerk-review provisional",
            appointment is not None
            and appointment.state == "PROVISIONAL"
            and appointment.pinned is False
            and appointment.confirmed_at is None,
        ),
        _result("clerk-review student projection", student_projection.total == 0),
        _result(
            "clerk-review bulk gating",
            clerk.has(Permission.SCHEDULING_CONFIRM)
            and Role.CLERK_ADMIN not in clerk.roles
            and Role.CLERK_ADMIN in clerkadmin.roles,
        ),
    ]


def _check_ddst_additional(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        ginf = _thesis(session, "[HV ddst-additional] Single-degree thesis")
        ddst = _thesis(session, "[HV ddst-additional] Double-degree thesis")
        if ginf is None or ddst is None:
            return [_result("ddst-additional theses", False)]
        ginf_attempt = _attempts(session, ginf.id)[0]
        ddst_attempts = _attempts(session, ddst.id)
        ordinary = next(
            (item for item in ddst_attempts if item.enrolment_source == "ORDINARY"),
            None,
        )
        additional = next(
            (item for item in ddst_attempts if item.enrolment_source == "ADDITIONAL"),
            None,
        )
        ordinary_committee = _committee(session, ordinary.id) if ordinary else None
        additional_committee = _committee(session, additional.id) if additional else None
        ginf_appointment = _active_appointment(session, ginf_attempt.id)
        additional_appointment = _active_appointment(session, additional.id) if additional else None
        ordinary_appointment = _active_appointment(session, ordinary.id) if ordinary else None
        additional_run = (
            session.scalar(
                select(SchedulingRun)
                .where(SchedulingRun.call_id == additional.call_id)
                .order_by(SchedulingRun.created_at.desc())
                .limit(1)
            )
            if additional
            else None
        )
    return [
        _result(
            "ddst-additional ordinary attempt",
            ordinary is not None and ordinary.status == "CANCELLED",
        ),
        _result(
            "ddst-additional additional attempt",
            additional is not None
            and additional.status == "ENROLLED"
            and additional.enrolment_source == "ADDITIONAL",
        ),
        _result(
            "ddst-additional reused committee",
            additional_committee is not None
            and ordinary_committee is not None
            and additional_committee.reused_from_committee_id == ordinary_committee.id,
        ),
        _result(
            "ddst-additional confirmed appointments",
            ginf_appointment is not None
            and ginf_appointment.state == "CONFIRMED"
            and additional_appointment is not None
            and additional_appointment.state == "CONFIRMED"
            and ordinary_appointment is None,
        ),
        _result(
            "ddst-additional additional run",
            additional_run is not None
            and additional_run.trigger == "ADDITIONAL_CALL"
            and additional_run.status == "COMPLETED",
        ),
    ]


def _check_coordinator_scope(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        ginf = _thesis(session, "[HV coordinator-scope] Single-degree thesis")
        ddst = _thesis(session, "[HV coordinator-scope] Double-degree thesis")
        if ginf is None or ddst is None:
            return [_result("coordinator-scope theses", False)]
        ginf_attempt = _attempts(session, ginf.id)[0]
        ddst_attempts = _attempts(session, ddst.id)
        ginf_committee = _committee(session, ginf_attempt.id, active_only=True)
        ddst_committee = _committee(session, ddst_attempts[0].id, active_only=True)
        ginf_state = len(_attempts(session, ginf.id)) == 1
        appointment_count = session.scalar(
            select(func.count())
            .select_from(DefenceAppointment)
            .where(
                DefenceAppointment.attempt_id.in_([ginf_attempt.id, *[a.id for a in ddst_attempts]])
            )
        )
    coord = actor_for(context, "coord")
    return [
        _result("coordinator-scope shape", ginf_state and len(ddst_attempts) == 2),
        _result("coordinator-scope no appointments", int(appointment_count or 0) == 0),
        _result(
            "coordinator-scope visible GINF",
            ginf is not None and _allowed(lambda: context.theses.get_thesis(coord, ginf.id)),
        ),
        _result(
            "coordinator-scope management denied",
            ginf_committee is not None
            and _forbidden(lambda: context.committees.get_committee(coord, ginf_committee.id)),
        ),
        _result(
            "coordinator-scope hidden DDST",
            ddst_committee is not None
            and _forbidden(lambda: context.committees.get_committee(coord, ddst_committee.id)),
        ),
        _result(
            "coordinator-scope hidden thesis",
            _forbidden(lambda: context.theses.get_thesis(coord, ddst.id)),
        ),
    ]


def _check_replacement_review(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        thesis = _thesis(session, "[HV replacement-review] Committee thesis")
        attempt = _attempts(session, thesis.id)[0] if thesis else None
        committee = _committee(session, attempt.id, active_only=True) if attempt else None
        issue = (
            session.scalar(
                select(CommitteeIssue)
                .join(Committee, Committee.id == CommitteeIssue.committee_id)
                .where(Committee.attempt_id == attempt.id)
                .order_by(CommitteeIssue.created_at.desc())
                .limit(1)
            )
            if attempt
            else None
        )
        replacement = (
            session.scalar(
                select(CommitteeReplacement)
                .join(
                    Committee,
                    Committee.id == CommitteeReplacement.old_committee_id,
                )
                .where(Committee.attempt_id == attempt.id)
                .order_by(CommitteeReplacement.created_at.desc())
                .limit(1)
            )
            if attempt
            else None
        )
        appointment = _active_appointment(session, attempt.id) if attempt else None
    return [
        _result("replacement-review committee", committee is not None),
        _result(
            "replacement-review issue",
            issue is not None and issue.status == "REPLACEMENT_PENDING",
        ),
        _result(
            "replacement-review pending",
            replacement is not None
            and replacement.status == "PENDING"
            and replacement.mode == "PRE_SCHEDULING"
            and bool(replacement.diagnostics_json not in ("", "[]")),
        ),
        _result("replacement-review no appointment", appointment is None),
    ]


def _check_post_scheduling_replacement(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        thesis = _thesis(session, "[HV post-scheduling-replacement] Committee thesis")
        attempt = _attempts(session, thesis.id)[0] if thesis else None
        history = _history(session, attempt.id) if attempt else []
        replacement = (
            session.scalar(
                select(CommitteeReplacement)
                .join(Committee, Committee.id == CommitteeReplacement.old_committee_id)
                .where(Committee.attempt_id == attempt.id)
                .order_by(CommitteeReplacement.created_at.desc())
                .limit(1)
            )
            if attempt
            else None
        )
        old_committee = (
            session.get(Committee, replacement.old_committee_id) if replacement else None
        )
        new_committee = (
            session.get(Committee, replacement.new_committee_id)
            if replacement and replacement.new_committee_id
            else None
        )
        old_appointment = next((item for item in history if item.state == "SUPERSEDED"), None)
        new_appointment = next((item for item in history if item.state == "CONFIRMED"), None)
        issue = (
            session.get(CommitteeIssue, replacement.issue_id)
            if replacement and replacement.issue_id
            else None
        )
        templates = _outbox_templates(session)
    return [
        _result(
            "post-scheduling replacement completed",
            replacement is not None and replacement.status == "COMPLETED",
        ),
        _result(
            "post-scheduling issue resolved",
            issue is not None and issue.status == "RESOLVED",
        ),
        _result(
            "post-scheduling committees",
            old_committee is not None
            and old_committee.status == "SUPERSEDED"
            and new_committee is not None
            and new_committee.status == "ACTIVE",
        ),
        _result(
            "post-scheduling appointment history",
            old_appointment is not None
            and new_appointment is not None
            and new_appointment.pinned is True
            and new_appointment.committee_id == (new_committee.id if new_committee else "")
            and new_appointment.slot_id == old_appointment.slot_id,
        ),
        _result(
            "post-scheduling replacement outbox",
            "defence-committee-replacement" in templates,
        ),
    ]


def _check_infeasible(context: FixtureContext) -> list[CheckResult]:
    manifest = load_manifest(context.settings)
    with context.database.read_session() as session:
        run = session.get(SchedulingRun, manifest.ids.get("scheduling_run", ""))
        task = session.scalar(
            select(RegistrarTask)
            .where(RegistrarTask.task_type == "RECONCILIATION")
            .order_by(RegistrarTask.created_at.desc())
            .limit(1)
        )
        task_items = (
            session.scalar(
                select(func.count())
                .select_from(RegistrarTaskItem)
                .where(RegistrarTaskItem.task_id == task.id)
            )
            if task
            else 0
        )
        second = _thesis(session, "[HV infeasible-second] Unplaceable thesis")
        second_attempt = _attempts(session, second.id)[0] if second else None
        second_appointment = (
            _active_appointment(session, second_attempt.id) if second_attempt else None
        )
    return [
        _result(
            "infeasible run",
            run is not None and run.status == "INFEASIBLE" and run.diagnostic_count > 0,
        ),
        _result(
            "infeasible reconciliation",
            task is not None and task.status == "PENDING" and int(task_items or 0) > 0,
        ),
        _result("infeasible no appointment", second_appointment is None),
    ]


def _check_stale_resources(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        thesis = _thesis(session, "[HV stale-resources] Provisional thesis")
        attempt = _attempts(session, thesis.id)[0] if thesis else None
        appointment = _latest_appointment(session, attempt.id) if attempt else None
        blackout = (
            session.scalar(
                select(RoomBlackout).where(
                    RoomBlackout.room_id == appointment.room_id,
                    RoomBlackout.slot_id == appointment.slot_id,
                )
            )
            if appointment
            else None
        )
        slot = session.get(DefenceSlot, appointment.slot_id) if appointment else None
    return [
        _result(
            "stale-resources provisional",
            appointment is not None
            and appointment.state == "PROVISIONAL"
            and appointment.pinned is False,
        ),
        _result("stale-resources blackout", blackout is not None),
        _result(
            "stale-resources slot",
            slot is not None
            and slot.slot_date == context.anchor + timedelta(days=31)
            and slot.start_time == time(9, 0),
        ),
    ]


def _notification_checks(context: FixtureContext, *, prefix: str) -> list[CheckResult]:
    with context.database.read_session() as session:
        thesis = _thesis(session, f"[HV {prefix}] Notification thesis")
        attempt = _attempts(session, thesis.id)[0] if thesis else None
        history = _history(session, attempt.id) if attempt else []
        templates = _outbox_templates(session)
        actions = set(session.scalars(select(AuditEvent.action)).all())
    required_templates = {
        "defence-appointment-confirmed",
        "defence-appointment-rescheduled",
        "defence-appointment-cancelled",
        "defence-committee-replacement",
    }
    required_actions = {
        "defence.appointment.confirmed",
        "defence.appointment.rescheduled",
        "defence.appointment.cancelled",
        "committee.replacement.completed",
    }
    return [
        _result(
            f"{prefix} outbox matrix",
            required_templates.issubset(set(templates)),
            ",".join(sorted(required_templates - set(templates))),
        ),
        _result(
            f"{prefix} audit matrix",
            required_actions.issubset(actions),
            ",".join(sorted(required_actions - actions)),
        ),
        _result(
            f"{prefix} appointment history",
            len(history) >= 3 and any(item.state == "CANCELLED" for item in history),
            str(len(history)),
        ),
    ]


def _check_notification_matrix(context: FixtureContext) -> list[CheckResult]:
    return _notification_checks(context, prefix="notification-matrix")


def _check_audit_outbox_review(context: FixtureContext) -> list[CheckResult]:
    return _notification_checks(context, prefix="audit-outbox-review")


def _check_committee_diagnostics(context: FixtureContext) -> list[CheckResult]:
    manifest = load_manifest(context.settings)
    with context.database.read_session() as session:
        run = session.get(CommitteeRun, manifest.ids.get("committee_run", ""))
        run_diagnostics = len(json.loads(run.diagnostics_json)) if run is not None else 0
        task = session.scalar(
            select(RegistrarTask)
            .where(RegistrarTask.task_type == "RECONCILIATION")
            .order_by(RegistrarTask.created_at.desc())
            .limit(1)
        )
        task_items = (
            session.scalar(
                select(func.count())
                .select_from(RegistrarTaskItem)
                .where(RegistrarTaskItem.task_id == task.id)
            )
            if task
            else 0
        )
    return [
        _result(
            "committee-diagnostics run",
            run is not None and run.status == "PARTIAL" and run_diagnostics > 0,
        ),
        _result(
            "committee-diagnostics reconciliation",
            task is not None and task.status == "PENDING" and int(task_items or 0) > 0,
        ),
    ]


def _check_availability_exclusion(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        reduced = session.get(
            TeacherAvailabilityExclusion,
            load_manifest(context.settings).ids.get("reduced_load", ""),
        )
        call_leave = session.get(
            TeacherAvailabilityExclusion,
            load_manifest(context.settings).ids.get("call_leave", ""),
        )
        cancelled = session.get(
            TeacherAvailabilityExclusion,
            load_manifest(context.settings).ids.get("cancelled_exclusion", ""),
        )
    self_view = context.people.list_my_teacher_availability(
        actor_for(context, "teacher4"),
        current_only=False,
    )
    teacher5_view = (
        _forbidden(
            lambda: context.people.get_teacher_availability(
                actor_for(context, "teacher5"),
                reduced.id,
            )
        )
        if reduced is not None
        else False
    )
    return [
        _result(
            "availability reduced load",
            reduced is not None
            and reduced.status == "ACTIVE"
            and reduced.capacity_factor == 0.5
            and reduced.private_note is not None,
        ),
        _result(
            "availability call leave",
            call_leave is not None
            and call_leave.status == "ACTIVE"
            and call_leave.defence_call_id is not None,
        ),
        _result(
            "availability cancelled history",
            cancelled is not None and cancelled.status == "CANCELLED",
        ),
        _result(
            "availability teacher self-view",
            any(item.id == (reduced.id if reduced else "") for item in self_view.items),
        ),
        _result("availability private note hidden", teacher5_view),
    ]


def _check_late_enrolment(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        firm = _thesis(session, "[HV late-enrolment-firm] Existing firm thesis")
        late = _thesis(session, "[HV late-enrolment] Late ordinary thesis")
        firm_attempt = _attempts(session, firm.id)[0] if firm else None
        late_attempt = _attempts(session, late.id)[0] if late else None
        firm_appointment = _active_appointment(session, firm_attempt.id) if firm_attempt else None
        late_appointment = _active_appointment(session, late_attempt.id) if late_attempt else None
        late_run = (
            session.scalar(
                select(SchedulingRun)
                .where(
                    SchedulingRun.call_id == late_attempt.call_id,
                    SchedulingRun.trigger == "LATE_ENROLMENT",
                )
                .order_by(SchedulingRun.created_at.desc())
                .limit(1)
            )
            if late_attempt
            else None
        )
    return [
        _result(
            "late-enrolment source",
            late_attempt is not None
            and late_attempt.enrolment_source == "LATE_ORDINARY"
            and late_attempt.late_reason is not None,
        ),
        _result(
            "late-enrolment firm appointment",
            firm_appointment is not None
            and firm_appointment.state == "CONFIRMED"
            and firm_appointment.pinned is True,
        ),
        _result(
            "late-enrolment appointment",
            late_appointment is not None and late_appointment.state == "CONFIRMED",
        ),
        _result(
            "late-enrolment single run",
            late_run is not None
            and late_run.scope == "SINGLE_ATTEMPT"
            and late_run.status == "COMPLETED",
        ),
    ]


def _check_registrar_imports(context: FixtureContext) -> list[CheckResult]:
    manifest = load_manifest(context.settings)
    with context.database.read_session() as session:
        invalid = session.get(CsvImportBatch, manifest.ids.get("invalid_batch", ""))
        student_batch = session.get(CsvImportBatch, manifest.ids.get("student_batch", ""))
        teacher_batch = session.get(CsvImportBatch, manifest.ids.get("teacher_batch", ""))
        invalid_student = session.get(CsvImportBatch, manifest.ids.get("invalid_student_batch", ""))
        invalid_rows = (
            list(
                session.scalars(
                    select(CsvImportRow).where(CsvImportRow.batch_id == invalid.id)
                ).all()
            )
            if invalid
            else []
        )
        student_person = session.scalar(
            select(Person).where(Person.email == "hvimportstud@example.com")
        )
        teacher_person = session.scalar(
            select(Person).where(Person.email == "hvimportteacher@example.com")
        )
        student_rows = (
            list(
                session.scalars(
                    select(CsvImportRow).where(CsvImportRow.batch_id == invalid_student.id)
                ).all()
            )
            if invalid_student
            else []
        )
    return [
        _result(
            "registrar-imports invalid row",
            invalid is not None
            and invalid.invalid_count >= 1
            and any(row.status == "INVALID" for row in invalid_rows),
        ),
        _result(
            "registrar-imports onboarding",
            student_batch is not None
            and student_batch.status == "APPLIED"
            and teacher_batch is not None
            and teacher_batch.status == "APPLIED"
            and student_person is not None
            and teacher_person is not None,
        ),
        _result(
            "registrar-imports invalid onboarding",
            invalid_student is not None
            and invalid_student.invalid_count >= 1
            and any(row.status == "INVALID" for row in student_rows),
        ),
    ]


def _check_eligibility_review(context: FixtureContext) -> list[CheckResult]:
    from backend.modules.enrolment.service import EnrolmentService

    with context.database.read_session() as session:
        positive = _thesis(session, "[HV eligibility-positive] Eligible thesis")
        pending = _thesis(session, "[HV eligibility-review] Pending thesis")
        negative = _thesis(session, "[HV eligibility-review] Negative thesis")
        reconciliation = _thesis(session, "[HV eligibility-review] Reconciliation thesis")
        positive_decision = (
            session.scalar(
                select(EligibilityDecision).where(EligibilityDecision.thesis_id == positive.id)
            )
            if positive
            else None
        )
        negative_decision = (
            session.scalar(
                select(EligibilityDecision).where(EligibilityDecision.thesis_id == negative.id)
            )
            if negative
            else None
        )
        pending_decision = (
            session.scalar(
                select(EligibilityDecision).where(EligibilityDecision.thesis_id == pending.id)
            )
            if pending
            else None
        )
        reconciliation_decision = (
            session.scalar(
                select(EligibilityDecision).where(
                    EligibilityDecision.thesis_id == reconciliation.id
                )
            )
            if reconciliation
            else None
        )
        templates = _outbox_templates(session)
        negative_events = (
            session.scalar(
                select(func.count())
                .select_from(OutboxEvent)
                .where(OutboxEvent.aggregate_id == negative_decision.id)
            )
            if negative_decision is not None
            else 0
        )
    calendar = EnrolmentService(context.database, context.settings).get_term_calendar(
        actor_for(context, "stud2")
    )
    return [
        _result(
            "eligibility-review positive",
            positive_decision is not None
            and positive_decision.result == "ELIGIBLE"
            and "eligibility-confirmed" in templates,
        ),
        _result(
            "eligibility-review negative",
            negative_decision is not None
            and negative_decision.result == "NOT_ELIGIBLE"
            and int(negative_events or 0) == 0,
        ),
        _result("eligibility-review pending", pending_decision is None),
        _result(
            "eligibility-review reconciliation",
            reconciliation_decision is not None
            and reconciliation_decision.source == "REGISTRAR_ENROLMENT_RECONCILIATION",
        ),
        _result(
            "eligibility-review later-term guidance",
            calendar.next_action.value == "CONTACT_REGISTRAR",
        ),
    ]


def _check_object_access(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        ginf = _thesis(session, "[HV object-access] Single-degree thesis")
        ddst = _thesis(session, "[HV object-access-ddst] Double-degree thesis")
        ginf_attempt = _attempts(session, ginf.id)[0] if ginf else None
        ginf_committee = (
            _committee(session, ginf_attempt.id, active_only=True) if ginf_attempt else None
        )
        run = (
            session.scalar(
                select(SchedulingRun)
                .where(SchedulingRun.call_id == ginf_attempt.call_id)
                .order_by(SchedulingRun.created_at.desc())
                .limit(1)
            )
            if ginf_attempt
            else None
        )
        committee_run = (
            session.scalar(
                select(CommitteeRun)
                .where(CommitteeRun.call_id == ginf_attempt.call_id)
                .order_by(CommitteeRun.created_at.desc())
                .limit(1)
            )
            if ginf_attempt
            else None
        )
    unrelated_teacher = actor_for(context, "teacher2")
    student = actor_for(context, "stud2")
    coordinator = actor_for(context, "coord")
    clerk = actor_for(context, "clerk")
    student_self = actor_for(context, "stud1")
    provisional_projection = context.scheduling.list_my_appointments(
        student_self, limit=20, offset=0
    )
    return [
        _result(
            "object-access unrelated teacher",
            ginf_committee is not None
            and _forbidden(
                lambda: context.committees.get_committee(unrelated_teacher, ginf_committee.id)
            ),
        ),
        _result(
            "object-access unrelated student",
            ginf is not None and _forbidden(lambda: context.theses.get_thesis(student, ginf.id)),
        ),
        _result(
            "object-access coordinator",
            ginf is not None
            and ddst is not None
            and _allowed(lambda: context.theses.get_thesis(coordinator, ginf.id))
            and _forbidden(lambda: context.theses.get_thesis(coordinator, ddst.id)),
        ),
        _result(
            "object-access provisional hidden",
            provisional_projection.total == 0,
        ),
        _result(
            "object-access staff diagnostics",
            run is not None
            and _allowed(lambda: context.scheduling.get_run(clerk, run.id))
            and _forbidden(lambda: context.scheduling.get_run(student_self, run.id))
            and committee_run is not None
            and _forbidden(lambda: context.committees.get_run(student_self, committee_run.id)),
        ),
    ]


def _check_room_concurrency(context: FixtureContext) -> list[CheckResult]:
    manifest = load_manifest(context.settings)
    with context.database.read_session() as session:
        first_run = session.get(SchedulingRun, manifest.ids.get("first_run", ""))
        rejected = session.get(SchedulingRun, manifest.ids.get("rejected_run", ""))
        room = session.scalar(select(Room).where(Room.code == "HV-R2"))
        appointments = list(
            session.scalars(
                select(DefenceAppointment).where(
                    DefenceAppointment.state == "CONFIRMED",
                    DefenceAppointment.run_id == (first_run.id if first_run else ""),
                )
            ).all()
        )
        slots = {item.slot_id for item in appointments}
        rooms = {item.room_id for item in appointments}
    return [
        _result(
            "room-concurrency capacity",
            room is not None and room.concurrent_defences == 2,
        ),
        _result(
            "room-concurrency two appointments",
            first_run is not None
            and first_run.assigned_count == 2
            and len(appointments) == 2
            and len(slots) == 1,
        ),
        _result(
            "room-concurrency same room",
            len(rooms) == 1 and room is not None and next(iter(rooms), "") == room.id,
        ),
        _result(
            "room-concurrency third rejected",
            rejected is not None and rejected.status == "INFEASIBLE",
        ),
    ]


def _probe_cutoff(context: FixtureContext) -> tuple[DefenceCall | None, bool]:
    from backend.shared.time import utc_now

    with context.database.read_session() as session:
        call = session.scalar(select(DefenceCall).where(DefenceCall.code == "HV-ORD"))
    cutoff = (
        call.defence_starts_on - timedelta(weeks=call.issue_cutoff_weeks)
        if call is not None
        else None
    )
    instant = (
        datetime.combine(
            cutoff,
            time.min,
            tzinfo=context.timezone,
        )
        if cutoff is not None
        else None
    )
    return call, (instant is not None and utc_now() < instant)


def _check_issue_window_open(context: FixtureContext) -> list[CheckResult]:
    call, is_open = _probe_cutoff(context)
    with context.database.read_session() as session:
        issue_count = session.scalar(select(func.count()).select_from(CommitteeIssue))
    return [
        _result("issue-window-open state", call is not None and bool(is_open)),
        _result("issue-window-open issue", int(issue_count or 0) >= 1),
    ]


def _check_issue_window_closed(context: FixtureContext) -> list[CheckResult]:
    call, is_open = _probe_cutoff(context)
    with context.database.read_session() as session:
        issue_count = session.scalar(select(func.count()).select_from(CommitteeIssue))
    return [
        _result("issue-window-closed state", call is not None and not bool(is_open)),
        _result("issue-window-closed no issue", int(issue_count or 0) == 0),
    ]


def _fixture_files_ok(context: FixtureContext, session: Session, version_id: str) -> bool:
    rows = list(
        session.scalars(
            select(FileObject).where(FileObject.submission_version_id == version_id)
        ).all()
    )
    if not rows:
        return False
    kinds = [row.file_kind for row in rows]
    if kinds.count("MANUSCRIPT") != 1 or kinds.count("AUXILIARY") > 1:
        return False
    for row in rows:
        if row.file_kind == "MANUSCRIPT" and (
            not row.original_filename.endswith(".pdf") or row.media_type != "application/pdf"
        ):
            return False
        if row.file_kind == "AUXILIARY" and (
            not row.original_filename.endswith(".zip") or row.media_type != "application/zip"
        ):
            return False
        if not context.dossier.storage.verify_object(
            row.storage_key,
            expected_size=row.size_bytes,
            expected_sha256=row.sha256,
        ):
            return False
    return True


def _fixture_submission_state(
    context: FixtureContext,
    *,
    title: str,
) -> tuple[
    Thesis | None,
    ThesisAttempt | None,
    Submission | None,
    SubmissionVersion | None,
    list[SubmissionVersion],
]:
    with context.database.read_session() as session:
        thesis = _thesis(session, title)
        attempt = _attempts(session, thesis.id)[-1] if thesis is not None else None
        submission = (
            session.scalar(select(Submission).where(Submission.attempt_id == attempt.id))
            if attempt is not None
            else None
        )
        versions = (
            list(
                session.scalars(
                    select(SubmissionVersion)
                    .where(SubmissionVersion.submission_id == submission.id)
                    .order_by(SubmissionVersion.version_number)
                ).all()
            )
            if submission is not None
            else []
        )
        active = next((row for row in versions if row.status == "ACTIVE"), None)
        return thesis, attempt, submission, active, versions


def _fixture_review_rows(
    context: FixtureContext,
    version_id: str,
) -> tuple[list[ReviewCheckResult], list[Evaluation], list[PrivateApproverNotice]]:
    with context.database.read_session() as session:
        checks = list(
            session.scalars(
                select(ReviewCheckResult).where(
                    ReviewCheckResult.submission_version_id == version_id
                )
            ).all()
        )
        evaluations = list(
            session.scalars(
                select(Evaluation).where(Evaluation.submission_version_id == version_id)
            ).all()
        )
        notices = list(
            session.scalars(
                select(PrivateApproverNotice).where(
                    PrivateApproverNotice.submission_version_id == version_id
                )
            ).all()
        )
    return checks, evaluations, notices


def _fixture_grants_ok(
    context: FixtureContext,
    *,
    attempt_id: str,
    version_id: str,
    committee_id: str | None,
) -> bool:
    if committee_id is None:
        return False
    with context.database.read_session() as session:
        member_ids = set(
            session.scalars(
                select(CommitteeMember.teacher_id).where(
                    CommitteeMember.committee_id == committee_id
                )
            ).all()
        )
        grants = list(
            session.scalars(
                select(SubmissionAccessGrant).where(
                    SubmissionAccessGrant.attempt_id == attempt_id,
                    SubmissionAccessGrant.submission_version_id == version_id,
                    SubmissionAccessGrant.revoked_at.is_(None),
                )
            ).all()
        )
    return len(grants) == 3 and {row.teacher_id for row in grants} == member_ids


def _fixture_dossier_accessible(context: FixtureContext, attempt_id: str) -> bool:
    with context.database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        committee = _committee(session, attempt_id, active_only=True) if attempt else None
        if committee is None:
            return False
        member = session.scalar(
            select(CommitteeMember).where(CommitteeMember.committee_id == committee.id)
        )
        if member is None:
            return False
        login = session.scalar(
            select(User.login_id)
            .join(Person, Person.id == User.person_id)
            .join(Teacher, Teacher.person_id == Person.id)
            .where(Teacher.id == member.teacher_id)
        )
    if not login:
        return False
    try:
        dossier = context.dossier.get_dossier(
            actor_for(context, str(login)),
            attempt_id,
            context.request,
        )
    except ProblemException:
        return False
    return dossier.attempt_id == attempt_id and bool(dossier.version.files)


def _check_submission_review(context: FixtureContext) -> list[CheckResult]:
    thesis, attempt, submission, active, versions = _fixture_submission_state(
        context,
        title="[HV submission-review] Single-degree thesis",
    )
    if attempt is None or submission is None or active is None:
        return [_result("submission-review state", False)]
    checks, evaluations, notices = _fixture_review_rows(context, active.id)
    with context.database.read_session() as session:
        files_ok = _fixture_files_ok(context, session, active.id)
        prior_ok = any(
            row.status == "SUPERSEDED" and _fixture_files_ok(context, session, row.id)
            for row in versions
        )
        kinds = {
            row.file_kind
            for row in session.scalars(
                select(FileObject).where(FileObject.submission_version_id == active.id)
            ).all()
        }
        grants = int(
            session.scalar(
                select(func.count())
                .select_from(SubmissionAccessGrant)
                .where(SubmissionAccessGrant.attempt_id == attempt.id)
            )
            or 0
        )
        templates = _outbox_templates(session)
        approved = session.scalar(
            select(SubmissionVersion).where(
                SubmissionVersion.submission_id == submission.id,
                SubmissionVersion.approved_at.is_not(None),
            )
        )
    return [
        _result(
            "submission-review attempt",
            attempt.status == "UNDER_REVIEW" and submission.status == "OPEN",
        ),
        _result(
            "submission-review versions",
            len(versions) == 2
            and sum(1 for row in versions if row.status == "ACTIVE") == 1
            and sum(1 for row in versions if row.status == "SUPERSEDED") == 1
            and prior_ok
            and files_ok,
        ),
        _result(
            "submission-review files",
            kinds == {"MANUSCRIPT", "AUXILIARY"},
        ),
        _result(
            "submission-review declarations",
            len(checks) == 1
            and checks[0].check_type == "PLAGIARISM"
            and len(evaluations) == 1
            and evaluations[0].status == "DRAFT"
            and len(notices) == 1
            and notices[0].frozen_at is None,
        ),
        _result("submission-review no dossier", grants == 0 and approved is None),
        _result(
            "submission-review outbox",
            "submission-submitted" in templates,
        ),
    ]


def _check_submission_approved(context: FixtureContext) -> list[CheckResult]:
    thesis, attempt, submission, active, versions = _fixture_submission_state(
        context,
        title="[HV submission-approved] Single-degree thesis",
    )
    if attempt is None or submission is None or active is None:
        return [_result("submission-approved state", False)]
    checks, evaluations, notices = _fixture_review_rows(context, active.id)
    with context.database.read_session() as session:
        files_ok = _fixture_files_ok(context, session, active.id)
        kinds = {
            row.file_kind
            for row in session.scalars(
                select(FileObject).where(FileObject.submission_version_id == active.id)
            ).all()
        }
        committee = _committee(session, attempt.id, active_only=True)
        appointment = _active_appointment(session, attempt.id)
        templates = _outbox_templates(session)
    grants_ok = _fixture_grants_ok(
        context,
        attempt_id=attempt.id,
        version_id=active.id,
        committee_id=committee.id if committee else None,
    )
    return [
        _result(
            "submission-approved state",
            attempt.status == "APPROVED_FOR_DEFENCE"
            and submission.status == "LOCKED"
            and submission.locked_at is not None
            and active.approved_at is not None
            and len(versions) == 1
            and versions[0].status == "ACTIVE",
        ),
        _result(
            "submission-approved files",
            files_ok and kinds == {"MANUSCRIPT", "AUXILIARY"},
        ),
        _result(
            "submission-approved review",
            len(checks) == 2
            and all(row.recording_mode == "NORMAL" for row in checks)
            and len(evaluations) == 1
            and evaluations[0].status == "FROZEN"
            and evaluations[0].snapshot_json is not None
            and len(notices) == 1
            and notices[0].frozen_at is not None,
        ),
        _result(
            "submission-approved appointment",
            appointment is not None and appointment.state == "CONFIRMED",
        ),
        _result("submission-approved grants", grants_ok),
        _result("submission-approved dossier", _fixture_dossier_accessible(context, attempt.id)),
        _result(
            "submission-approved outbox",
            {
                "submission-submitted",
                "submission-approved",
                "submission-dossier-available",
            }.issubset(set(templates)),
        ),
    ]


def _check_submission_expired(context: FixtureContext) -> list[CheckResult]:
    thesis, attempt, submission, active, versions = _fixture_submission_state(
        context,
        title="[HV submission-expired] Single-degree thesis",
    )
    if attempt is None or submission is None or active is None:
        return [_result("submission-expired state", False)]
    with context.database.read_session() as session:
        call = session.get(DefenceCall, attempt.call_id)
        appointment = _latest_appointment(session, attempt.id)
        files_ok = _fixture_files_ok(context, session, active.id)
        grants = int(
            session.scalar(
                select(func.count())
                .select_from(SubmissionAccessGrant)
                .where(SubmissionAccessGrant.attempt_id == attempt.id)
            )
            or 0
        )
        templates = _outbox_templates(session)
    deadline = call.submission_deadline if call is not None else None
    return [
        _result(
            "submission-expired attempt",
            attempt.status == "EXPIRED"
            and attempt.expired_at is not None
            and deadline is not None
            and attempt.additional_call_eligible_at == deadline,
        ),
        _result(
            "submission-expired submission",
            submission.status == "OPEN"
            and active.approved_at is None
            and files_ok
            and len(versions) == 1
            and versions[0].status == "ACTIVE",
        ),
        _result(
            "submission-expired appointment",
            appointment is not None
            and appointment.state == "CANCELLED"
            and appointment.cancel_reason == "SUBMISSION_DEADLINE_EXPIRED",
        ),
        _result("submission-expired no dossier", grants == 0),
        _result(
            "submission-expired outbox",
            "submission-deadline-expired" in templates,
        ),
    ]


def _check_submission_ddst_additional(context: FixtureContext) -> list[CheckResult]:
    thesis, attempt, submission, active, versions = _fixture_submission_state(
        context,
        title="[HV submission-ddst-additional] Double-degree thesis",
    )
    if thesis is None or attempt is None or submission is None or active is None:
        return [_result("submission-ddst-additional state", False)]
    checks, evaluations, notices = _fixture_review_rows(context, active.id)
    with context.database.read_session() as session:
        attempts = _attempts(session, thesis.id)
        ordinary = next(
            (row for row in attempts if row.enrolment_source == "ORDINARY"),
            None,
        )
        additional = next(
            (row for row in attempts if row.enrolment_source == "ADDITIONAL"),
            None,
        )
        primary = session.scalar(
            select(ThesisDegree).where(
                ThesisDegree.thesis_id == thesis.id,
                ThesisDegree.kind == "PRIMARY",
            )
        )
        committee = _committee(session, attempt.id, active_only=True)
        files_ok = _fixture_files_ok(context, session, active.id)
        templates = _outbox_templates(session)
    grants_ok = _fixture_grants_ok(
        context,
        attempt_id=attempt.id,
        version_id=active.id,
        committee_id=committee.id if committee else None,
    )
    return [
        _result(
            "submission-ddst-additional degrees",
            primary is not None and primary.code == "DDST",
        ),
        _result(
            "submission-ddst-additional attempts",
            ordinary is not None
            and ordinary.status == "CANCELLED"
            and additional is not None
            and additional.id == attempt.id
            and attempt.status == "APPROVED_FOR_DEFENCE"
            and submission.status == "LOCKED",
        ),
        _result(
            "submission-ddst-additional committee",
            committee is not None and committee.reused_from_committee_id is not None,
        ),
        _result(
            "submission-ddst-additional files/review",
            files_ok
            and len(versions) == 1
            and versions[0].status == "ACTIVE"
            and len(checks) == 2
            and len(evaluations) == 1
            and evaluations[0].status == "FROZEN"
            and len(notices) == 1
            and notices[0].frozen_at is not None,
        ),
        _result("submission-ddst-additional grants", grants_ok),
        _result(
            "submission-ddst-additional dossier",
            _fixture_dossier_accessible(context, attempt.id),
        ),
        _result(
            "submission-ddst-additional outbox",
            {
                "submission-submitted",
                "submission-approved",
                "submission-dossier-available",
            }.issubset(set(templates)),
        ),
    ]


def _scenario_checks(context: FixtureContext) -> list[CheckResult]:
    name = _scenario_name(context)
    if not name:
        return []
    function = {
        "clerk-review": _check_clerk_review,
        "ddst-additional": _check_ddst_additional,
        "coordinator-scope": _check_coordinator_scope,
        "replacement-review": _check_replacement_review,
        "post-scheduling-replacement": _check_post_scheduling_replacement,
        "infeasible": _check_infeasible,
        "stale-resources": _check_stale_resources,
        "notification-matrix": _check_notification_matrix,
        "audit-outbox-review": _check_audit_outbox_review,
        "committee-diagnostics": _check_committee_diagnostics,
        "availability-exclusion": _check_availability_exclusion,
        "late-enrolment": _check_late_enrolment,
        "registrar-imports": _check_registrar_imports,
        "eligibility-review": _check_eligibility_review,
        "object-access": _check_object_access,
        "room-concurrency": _check_room_concurrency,
        "issue-window-open": _check_issue_window_open,
        "issue-window-closed": _check_issue_window_closed,
        "submission-review": _check_submission_review,
        "submission-approved": _check_submission_approved,
        "submission-expired": _check_submission_expired,
        "submission-ddst-additional": _check_submission_ddst_additional,
    }.get(name)
    return function(context) if function is not None else []


def _check_manifest_scenario(context: FixtureContext) -> list[CheckResult]:
    manifest = load_manifest(context.settings)
    if not manifest.scenario:
        return []
    return [_result(f"scenario {manifest.scenario}", True)]


def run_checks(context: FixtureContext) -> list[CheckResult]:
    return [
        *_check_identity(context),
        *_check_reference(context),
        *_check_resources(context),
        *_check_ordinary_single(context),
        *_check_manifest_scenario(context),
        *_scenario_checks(context),
    ]


def status_lines(context: FixtureContext) -> list[str]:
    manifest = load_manifest(context.settings)
    results = run_checks(context)
    passed = sum(1 for result in results if result.ok)
    lines = [
        f"Fixture anchor: {context.anchor.isoformat()}",
        f"Manifest levels: {', '.join(str(level) for level in manifest.levels) or 'none'}",
        f"Manifest scenario: {manifest.scenario or 'none'}",
        f"Catalogue checks: {passed}/{len(results)} passing",
    ]
    if manifest.ids:
        lines.append("Manifest IDs:")
        lines.extend(f"  {key}: {value}" for key, value in sorted(manifest.ids.items()))
    for result in results:
        if not result.ok:
            lines.append(f"  FAIL {result.name} {result.detail}")
    return lines
