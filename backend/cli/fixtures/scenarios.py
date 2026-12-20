"""Service-first implementations of every P2.9 fixture scenario."""

from __future__ import annotations

from datetime import UTC, datetime, time, timedelta
from decimal import Decimal

from sqlalchemy import select

from backend.cli.fixtures.context import FixtureContext, FixtureError
from backend.cli.fixtures.levels import apply_levels
from backend.cli.fixtures.manifest import record_level, record_scenario
from backend.cli.fixtures.p3 import (
    approve_fixture_version,
    expire_fixture_attempt,
    fixture_submission_ids,
    prepare_ready_review,
    upload_fixture_version,
)
from backend.cli.fixtures.specs import PERSONAS
from backend.cli.fixtures.workflows import (
    SCENARIO_REGISTRY,
    ScenarioData,
    ThesisBundle,
    accept_issue,
    add_availability,
    apply_eligibility,
    apply_enrolment,
    apply_privileged_enrolment,
    appointment_for_attempt,
    attempt_for,
    audit_actions,
    blackout_slots,
    build_bundle,
    build_inscribed_thesis,
    call_by_code,
    cancel_appointment,
    cancel_attempt,
    cancel_availability,
    committee_for_attempt,
    confirm_run,
    create_scheduling_run,
    create_teacher_persona,
    disable_room,
    eligibility_row,
    file_issue,
    free_slot,
    move_appointment,
    onboarding_student_row,
    onboarding_teacher_row,
    prepare_base,
    refresh_bundle,
    reschedule_appointment,
    run_committee,
    scenario,
    set_single_slot_pattern,
    slot_for,
    term_by_code,
    thesis_by_title,
    upload_csv,
    upload_onboarding,
)
from backend.modules.committees.models import CommitteeMember
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.people.models import Person, Teacher
from backend.modules.reference.models import Room
from backend.modules.registrar.templates import ELIGIBILITY_TEMPLATE
from backend.modules.scheduling.schemas import SchedulingRunCreate
from backend.modules.scheduling.worker import SchedulingWorker
from backend.modules.theses.models import Thesis
from backend.shared.domain import (
    CommitteeRunTrigger,
    DefenceAppointmentState,
    SchedulingRunScope,
    SchedulingRunTrigger,
    SubmissionCheckType,
    TeacherAvailabilityReason,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisModality,
)

ORDINARY_TITLE = "[HV ordinary-single] Single-degree thesis"


def _reference(prefix: str, suffix: str) -> str:
    return f"{prefix}-{suffix}"


def _student_registrar(login: str) -> str:
    for persona in PERSONAS:
        if persona.login_id == login:
            if persona.registrar_user_id is None:
                break
            return persona.registrar_user_id
    raise FixtureError(f"Student {login!r} has no registrar user id.")


def _ginf_bundle(
    context: FixtureContext,
    *,
    prefix: str,
    title_suffix: str,
    student_login: str = "stud1",
    reference_prefix: str | None = None,
) -> ThesisBundle:
    reference_prefix = reference_prefix or prefix
    title = f"[HV {prefix}] {title_suffix}"
    bundle = build_inscribed_thesis(
        context,
        title=title,
        reference=_reference(reference_prefix, "INSC"),
        student_login=student_login,
        advisor_login="teacher1",
        degree_code="GINF",
        area_codes=("CS", "SE"),
        modality=ThesisModality.A,
        coadvisor_login="teacher2",
    )
    if bundle.attempt_id is None:
        apply_eligibility(
            context,
            bundle=bundle,
            student_registrar_user_id=_student_registrar(student_login),
            external_reference=_reference(reference_prefix, "EL"),
        )
        apply_enrolment(
            context,
            bundle=bundle,
            student_registrar_user_id=_student_registrar(student_login),
            external_reference=_reference(reference_prefix, "EN"),
        )
        bundle = refresh_bundle(context, bundle)
    return bundle


def _ddst_bundle(
    context: FixtureContext,
    *,
    prefix: str,
    title_suffix: str,
    student_login: str = "stud4",
    reference_prefix: str | None = None,
) -> ThesisBundle:
    reference_prefix = reference_prefix or prefix
    title = f"[HV {prefix}] {title_suffix}"
    bundle = build_inscribed_thesis(
        context,
        title=title,
        reference=_reference(reference_prefix, "INSC"),
        student_login=student_login,
        advisor_login="teacher1",
        degree_code="DDST",
        area_codes=("CS", "SE"),
        modality=ThesisModality.A,
        coadvisor_login="teacher2",
    )
    if bundle.attempt_id is None:
        apply_eligibility(
            context,
            bundle=bundle,
            student_registrar_user_id=_student_registrar(student_login),
            external_reference=_reference(reference_prefix, "EL"),
        )
        apply_enrolment(
            context,
            bundle=bundle,
            student_registrar_user_id=_student_registrar(student_login),
            external_reference=_reference(reference_prefix, "EN-ORD"),
        )
        bundle = refresh_bundle(context, bundle)
    return bundle


def _build_two_degree_committees(
    context: FixtureContext,
    *,
    prefix: str,
    schedule_ordinary: bool,
) -> tuple[ThesisBundle, ThesisBundle, ThesisAttempt, ThesisAttempt]:
    ginf = _ginf_bundle(
        context,
        prefix=prefix,
        title_suffix="Single-degree thesis",
        reference_prefix=f"{prefix}-GINF",
    )
    ddst = _ddst_bundle(
        context,
        prefix=prefix,
        title_suffix="Double-degree thesis",
        reference_prefix=f"{prefix}-DDST",
    )
    run_committee(context, call_code="HV-ORD")
    ordinary = call_by_code(context, "HV-ORD")
    ddst_ordinary = attempt_for(context, ddst.thesis_id, call_id=ordinary.id)
    if ddst_ordinary is None:
        raise FixtureError("The DDST ordinary attempt is missing.")
    if ddst_ordinary.status != ThesisAttemptStatus.CANCELLED.value:
        cancel_attempt(
            context,
            ddst_ordinary.id,
            reason="Replaced by the additional-call enrolment.",
        )
    apply_enrolment(
        context,
        bundle=refresh_bundle(context, ddst),
        student_registrar_user_id=_student_registrar("stud4"),
        external_reference=_reference(f"{prefix}-DDST", "EN-ADD"),
        source=ThesisAttemptEnrolmentSource.ADDITIONAL.value,
        call_code="HV-ADD",
        enrolled_on=context.anchor + timedelta(days=16),
    )
    additional = call_by_code(context, "HV-ADD")
    ddst_additional = attempt_for(context, ddst.thesis_id, call_id=additional.id)
    if ddst_additional is None:
        raise FixtureError("The DDST additional attempt is missing.")
    run_committee(
        context,
        call_code="HV-ADD",
        trigger=CommitteeRunTrigger.ADDITIONAL_CALL,
        attempt_id=ddst_additional.id,
    )
    if schedule_ordinary:
        ordinary_run = create_scheduling_run(context, call_code="HV-ORD")
        confirm_run(context, ordinary_run.id)
        additional_run = create_scheduling_run(
            context,
            call_code="HV-ADD",
            trigger=SchedulingRunTrigger.ADDITIONAL_CALL,
            attempt_id=ddst_additional.id,
        )
        confirm_run(context, additional_run.id)
        ginf = refresh_bundle(context, ginf)
        ddst = refresh_bundle(context, ddst)
        ddst_additional_appointment = appointment_for_attempt(context, ddst_additional.id)
        if ddst_additional_appointment is not None:
            ddst.appointment_id = ddst_additional_appointment.id
            ddst.run_id = ddst_additional_appointment.run_id or ""
    return ginf, ddst, ddst_ordinary, ddst_additional


def _build_ordinary_pipeline(context: FixtureContext, *, confirm: bool) -> ThesisBundle:
    ginf = _ginf_bundle(
        context,
        prefix="clerk-review" if not confirm else "ordinary-single",
        title_suffix="Single-degree thesis",
    )
    run_committee(context, call_code="HV-ORD")
    run = create_scheduling_run(context, call_code="HV-ORD")
    if confirm:
        confirm_run(context, run.id)
    return refresh_bundle(context, ginf)


@scenario("clerk-review")
def apply_clerk_review(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _build_ordinary_pipeline(context, confirm=False)
    appointment = appointment_for_attempt(context, bundle.attempt_id or "")
    if appointment is None:
        raise FixtureError("The clerk-review appointment was not created.")
    if appointment.state != DefenceAppointmentState.PROVISIONAL.value:
        raise FixtureError("The clerk-review appointment is not provisional.")
    bundle.appointment_id = appointment.id
    bundle.run_id = appointment.run_id or ""
    data.add(bundle)


@scenario("ddst-additional")
def apply_ddst_additional(context: FixtureContext, data: ScenarioData) -> None:
    ginf, ddst, _ordinary, _additional = _build_two_degree_committees(
        context,
        prefix="ddst-additional",
        schedule_ordinary=True,
    )
    data.add(ginf, "ginf")
    data.add(ddst, "ddst")


@scenario("coordinator-scope")
def apply_coordinator_scope(context: FixtureContext, data: ScenarioData) -> None:
    ginf, ddst, _ordinary, _additional = _build_two_degree_committees(
        context,
        prefix="coordinator-scope",
        schedule_ordinary=False,
    )
    data.add(ginf, "ginf")
    data.add(ddst, "ddst")


@scenario("replacement-review")
def apply_replacement_review(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="replacement-review",
        title_suffix="Committee thesis",
    )
    run_committee(context, call_code="HV-ORD")
    bundle = refresh_bundle(context, bundle)
    committee = committee_for_attempt(context, bundle.attempt_id or "")
    if committee is None:
        raise FixtureError("The replacement-review committee is missing.")
    with context.database.read_session() as session:
        committee_teacher_ids = set(
            session.scalars(
                select(CommitteeMember.teacher_id).where(
                    CommitteeMember.committee_id == committee.id
                )
            ).all()
        )
        other_teacher_logins = [
            email.split("@", 1)[0]
            for email in session.scalars(
                select(Person.email)
                .join(Teacher, Teacher.person_id == Person.id)
                .where(
                    Teacher.id.not_in(committee_teacher_ids),
                    Teacher.status == "ACTIVE",
                )
            ).all()
        ]
    for login in other_teacher_logins:
        add_availability(
            context,
            teacher_login=login,
            reason=TeacherAvailabilityReason.LEAVE,
            call_code="HV-ORD",
            capacity_factor=Decimal("0"),
        )
    issue = file_issue(
        context,
        committee_id=committee.id,
        actor_login="teacher3",
        reason="Scheduling conflict in the proposed week.",
    )
    replacement = accept_issue(context, issue.id)
    bundle = refresh_bundle(context, bundle)
    data.add(bundle)
    data.ids["issue"] = issue.id
    data.ids["replacement"] = replacement.id


@scenario("post-scheduling-replacement")
def apply_post_scheduling_replacement(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="post-scheduling-replacement",
        title_suffix="Committee thesis",
    )
    run_committee(context, call_code="HV-ORD")
    run = create_scheduling_run(context, call_code="HV-ORD")
    confirm_run(context, run.id)
    bundle = refresh_bundle(context, bundle)
    appointment = appointment_for_attempt(context, bundle.attempt_id or "")
    if appointment is None or appointment.state != DefenceAppointmentState.CONFIRMED.value:
        raise FixtureError("The post-scheduling appointment was not confirmed.")
    committee = committee_for_attempt(context, bundle.attempt_id or "")
    if committee is None:
        raise FixtureError("The post-scheduling committee is missing.")
    issue = file_issue(
        context,
        committee_id=committee.id,
        actor_login="teacher5",
        reason="Member unavailable for the confirmed defence.",
    )
    replacement = accept_issue(context, issue.id)
    bundle = refresh_bundle(context, bundle)
    data.add(bundle)
    data.ids["issue"] = issue.id
    data.ids["replacement"] = replacement.id
    data.ids["old_appointment"] = appointment.id
    if replacement.new_appointment_id:
        data.ids["appointment"] = replacement.new_appointment_id


@scenario("infeasible")
def apply_infeasible(context: FixtureContext, data: ScenarioData) -> None:
    first = _ginf_bundle(
        context,
        prefix="infeasible-first",
        title_suffix="Firm thesis",
        student_login="stud1",
    )
    run_committee(context, call_code="HV-ORD")
    disable_room(context, "HV-R2")
    set_single_slot_pattern(
        context,
        call_code="HV-ORD",
        day=context.anchor + timedelta(days=30),
    )
    first_run = create_scheduling_run(context, call_code="HV-ORD")
    confirm_run(context, first_run.id)

    second = _ginf_bundle(
        context,
        prefix="infeasible-second",
        title_suffix="Unplaceable thesis",
        student_login="stud2",
    )
    run_committee(context, call_code="HV-ORD", force=True)
    call = call_by_code(context, "HV-ORD")
    run = context.scheduling.create_run(
        context.actor,
        call.id,
        SchedulingRunCreate(
            scope=SchedulingRunScope.CALL,
            trigger=SchedulingRunTrigger.MAIN,
        ),
        context.request,
    )
    worker = SchedulingWorker(
        context.database,
        worker_id="fixture-infeasible",
        timezone=context.settings.timezone,
    )
    for _ in range(4):
        if worker.process_next() is None:
            break
    run = context.scheduling.get_run(context.actor, run.id)
    if run.status != "INFEASIBLE":
        raise FixtureError(f"The infeasible run finished as {run.status}.")
    data.add(refresh_bundle(context, first), "first")
    data.add(refresh_bundle(context, second), "second")
    data.ids["scheduling_run"] = run.id


@scenario("stale-resources")
def apply_stale_resources(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="stale-resources",
        title_suffix="Provisional thesis",
    )
    run_committee(context, call_code="HV-ORD")
    create_scheduling_run(context, call_code="HV-ORD")
    bundle = refresh_bundle(context, bundle)
    appointment = appointment_for_attempt(context, bundle.attempt_id or "")
    if appointment is None or appointment.state != DefenceAppointmentState.PROVISIONAL.value:
        raise FixtureError("The stale-resources appointment is not provisional.")
    target = slot_for(
        context,
        call_code="HV-ORD",
        day=context.anchor + timedelta(days=31),
        start_time=time(9, 0),
    )
    if appointment.slot_id != target.id:
        move_appointment(
            context,
            appointment.id,
            slot_id=target.id,
            reason="Pin the provisional appointment before the resource change.",
        )
        appointment = appointment_for_attempt(context, bundle.attempt_id or "")
        if appointment is None:
            raise FixtureError("The stale-resources appointment disappeared after the move.")
    with context.database.read_session() as session:
        room = session.scalar(select(Room).where(Room.id == appointment.room_id))
    if room is None:
        raise FixtureError("The stale-resources room is missing.")
    blackout_slots(
        context,
        call_code="HV-ORD",
        room_code=room.code,
        slot_ids=[appointment.slot_id],
        reason="Maintenance invalidates the provisional appointment.",
    )
    bundle.appointment_id = appointment.id
    bundle.run_id = appointment.run_id or ""
    data.add(bundle)
    data.ids["stale_slot"] = appointment.slot_id


@scenario("notification-matrix")
def apply_notification_matrix(context: FixtureContext, data: ScenarioData) -> None:
    _build_notification_history(context, data, prefix="notification-matrix")


@scenario("audit-outbox-review")
def apply_audit_outbox_review(context: FixtureContext, data: ScenarioData) -> None:
    _build_notification_history(context, data, prefix="audit-outbox-review")
    data.ids["audit_actions"] = ",".join(audit_actions(context)[-8:])


def _build_notification_history(
    context: FixtureContext,
    data: ScenarioData,
    *,
    prefix: str,
) -> None:
    bundle = _ginf_bundle(
        context,
        prefix=prefix,
        title_suffix="Notification thesis",
    )
    run_committee(context, call_code="HV-ORD")
    run = create_scheduling_run(context, call_code="HV-ORD")
    confirm_run(context, run.id)
    bundle = refresh_bundle(context, bundle)
    appointment = appointment_for_attempt(context, bundle.attempt_id or "")
    if appointment is None or appointment.state != DefenceAppointmentState.CONFIRMED.value:
        raise FixtureError("The notification appointment was not confirmed.")
    committee = committee_for_attempt(context, bundle.attempt_id or "")
    if committee is None:
        raise FixtureError("The notification committee is missing.")
    issue = file_issue(
        context,
        committee_id=committee.id,
        actor_login="teacher5",
        reason="Notification matrix replacement.",
    )
    replacement = accept_issue(context, issue.id)
    new_appointment = appointment_for_attempt(context, bundle.attempt_id or "")
    if new_appointment is None:
        raise FixtureError("The replacement appointment is missing.")
    target = free_slot(
        context,
        call_code="HV-ORD",
        exclude_appointment_id=new_appointment.id,
    )
    rescheduled = reschedule_appointment(
        context,
        new_appointment.id,
        slot_id=target.id,
        reason="Notification matrix reschedule.",
    )
    cancelled = cancel_appointment(
        context,
        rescheduled.id,
        reason="Notification matrix cancellation.",
    )
    bundle = refresh_bundle(context, bundle)
    bundle.appointment_id = cancelled.id
    data.add(bundle)
    data.ids["issue"] = issue.id
    data.ids["replacement"] = replacement.id
    data.ids["confirmed_appointment"] = appointment.id
    data.ids["replacement_appointment"] = replacement.new_appointment_id or new_appointment.id
    data.ids["rescheduled_appointment"] = rescheduled.id
    data.ids["cancelled_appointment"] = cancelled.id


@scenario("committee-diagnostics")
def apply_committee_diagnostics(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="committee-diagnostics",
        title_suffix="Blocked committee thesis",
    )
    for login in ("teacher3", "teacher4", "teacher5", "teacher6", "teacher7"):
        add_availability(
            context,
            teacher_login=login,
            reason=TeacherAvailabilityReason.LEAVE,
            call_code="HV-ORD",
        )
    run = run_committee(context, call_code="HV-ORD")
    if run.status != "PARTIAL" or run.diagnostic_count < 1:
        raise FixtureError("The committee run did not produce a blocking diagnostic.")
    data.add(refresh_bundle(context, bundle))
    data.ids["committee_run"] = run.id


@scenario("availability-exclusion")
def apply_availability_exclusion(context: FixtureContext, data: ScenarioData) -> None:
    reduced = add_availability(
        context,
        teacher_login="teacher4",
        reason=TeacherAvailabilityReason.REDUCED_LOAD,
        call_code=None,
        capacity_factor=Decimal("0.50"),
        private_note="Reduced load for the current term.",
    )
    call_leave = add_availability(
        context,
        teacher_login="teacher2",
        reason=TeacherAvailabilityReason.LEAVE,
        call_code="HV-ADD",
        private_note="Call-scoped departmental leave.",
    )
    cancelled = add_availability(
        context,
        teacher_login="teacher7",
        reason=TeacherAvailabilityReason.LEAVE,
        call_code=None,
        private_note="Cancelled exclusion kept for history.",
    )
    cancel_availability(context, cancelled.id)
    bundle = _ginf_bundle(
        context,
        prefix="availability-exclusion",
        title_suffix="Availability thesis",
    )
    run_committee(context, call_code="HV-ORD")
    bundle = refresh_bundle(context, bundle)
    committee = committee_for_attempt(context, bundle.attempt_id or "")
    if committee is None:
        raise FixtureError("The availability committee is missing.")
    issue = file_issue(
        context,
        committee_id=committee.id,
        actor_login="teacher3",
        reason="Revalidate the committee against current availability.",
    )
    replacement = accept_issue(context, issue.id)
    bundle = refresh_bundle(context, bundle)
    data.add(bundle)
    data.ids["reduced_load"] = reduced.id
    data.ids["call_leave"] = call_leave.id
    data.ids["cancelled_exclusion"] = cancelled.id
    data.ids["issue"] = issue.id
    data.ids["replacement"] = replacement.id


@scenario("late-enrolment")
def apply_late_enrolment(context: FixtureContext, data: ScenarioData) -> None:
    firm = _ginf_bundle(
        context,
        prefix="late-enrolment-firm",
        title_suffix="Existing firm thesis",
    )
    run_committee(context, call_code="HV-ORD")
    run = create_scheduling_run(context, call_code="HV-ORD")
    confirm_run(context, run.id)
    firm = refresh_bundle(context, firm)
    late = build_inscribed_thesis(
        context,
        title="[HV late-enrolment] Late ordinary thesis",
        reference="late-enrolment-late-INSC",
        student_login="stud5",
        advisor_login="teacher1",
        degree_code="GINF",
        area_codes=("CS", "SE"),
        coadvisor_login="teacher2",
    )
    apply_eligibility(
        context,
        bundle=late,
        student_registrar_user_id=_student_registrar("stud5"),
        external_reference="late-enrolment-late-EL",
    )
    apply_enrolment(
        context,
        bundle=late,
        student_registrar_user_id=_student_registrar("stud5"),
        external_reference="late-enrolment-late-EN",
        source=ThesisAttemptEnrolmentSource.LATE_ORDINARY.value,
        late_reason="Late confirmation received by the Registrar's Office.",
        enrolled_on=context.anchor + timedelta(days=10),
    )
    late = refresh_bundle(context, late)
    run_committee(
        context,
        call_code="HV-ORD",
        trigger=CommitteeRunTrigger.LATE_ENROLMENT,
        attempt_id=late.attempt_id,
    )
    late_run = create_scheduling_run(
        context,
        call_code="HV-ORD",
        trigger=SchedulingRunTrigger.LATE_ENROLMENT,
        attempt_id=late.attempt_id,
    )
    confirm_run(context, late_run.id)
    late = refresh_bundle(context, late)
    data.add(firm, "firm")
    data.add(late, "late")
    data.ids["firm_appointment"] = appointment_for_attempt(context, firm.attempt_id or "").id  # type: ignore[union-attr]


@scenario("registrar-imports")
def apply_registrar_imports(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="registrar-imports",
        title_suffix="CSV thesis",
        student_login="stud2",
    )
    # The scenario starts from an inscribed thesis with no eligibility yet.
    with context.database.read_session() as session:
        attempt = session.scalar(
            select(ThesisAttempt).where(ThesisAttempt.thesis_id == bundle.thesis_id)
        )
    if attempt is None:
        apply_eligibility(
            context,
            bundle=bundle,
            student_registrar_user_id=_student_registrar("stud2"),
            external_reference="registrar-imports-EL",
        )
        apply_enrolment(
            context,
            bundle=bundle,
            student_registrar_user_id=_student_registrar("stud2"),
            external_reference="registrar-imports-EN",
        )
    invalid = upload_csv(
        context,
        file_name="hv-registrar-imports-invalid.csv",
        template=ELIGIBILITY_TEMPLATE,
        rows=[
            eligibility_row(
                context,
                bundle=bundle,
                student_registrar_user_id=_student_registrar("stud2"),
                external_reference="registrar-imports-EL-BAD",
            )
            | {"thesis_registrar_reference": "HV-UNKNOWN-THESIS"},
        ],
    )
    duplicate = upload_csv(
        context,
        file_name="hv-registrar-imports-EL.csv",
        template=ELIGIBILITY_TEMPLATE,
        rows=[
            eligibility_row(
                context,
                bundle=bundle,
                student_registrar_user_id=_student_registrar("stud2"),
                external_reference="registrar-imports-EL",
            )
        ],
    )
    student_batch = upload_onboarding(
        context,
        file_name="hv-registrar-imports-student.csv",
        rows=[
            onboarding_student_row(
                external_reference="registrar-imports-STUD",
                user_id="hvimportstud",
                first_name="Imported",
                last_name="Student",
                email="hvimportstud@example.com",
                degree_code="GINF",
            )
        ],
        student=True,
        apply=True,
    )
    teacher_batch = upload_onboarding(
        context,
        file_name="hv-registrar-imports-teacher.csv",
        rows=[
            onboarding_teacher_row(
                external_reference="registrar-imports-TEACH",
                user_id="hvimportteacher",
                first_name="Imported",
                last_name="Teacher",
                email="hvimportteacher@example.com",
                employee_id="HV-EMP-1",
            )
        ],
        student=False,
        apply=True,
    )
    invalid_student = upload_onboarding(
        context,
        file_name="hv-registrar-imports-student-invalid.csv",
        rows=[
            onboarding_student_row(
                external_reference="registrar-imports-STUD-BAD",
                user_id="hvimportbad",
                first_name="Bad",
                last_name="Degree",
                email="hvimportbad@example.com",
                degree_code="UNKNOWN",
            )
        ],
        student=True,
        apply=False,
    )
    data.add(refresh_bundle(context, bundle))
    data.ids["invalid_batch"] = invalid.id
    data.ids["duplicate_batch"] = duplicate.id
    data.ids["student_batch"] = student_batch.id
    data.ids["teacher_batch"] = teacher_batch.id
    data.ids["invalid_student_batch"] = invalid_student.id


@scenario("eligibility-review")
def apply_eligibility_review(context: FixtureContext, data: ScenarioData) -> None:
    positive = _ginf_bundle(
        context,
        prefix="eligibility-positive",
        title_suffix="Eligible thesis",
        student_login="stud1",
    )
    pending = build_inscribed_thesis(
        context,
        title="[HV eligibility-review] Pending thesis",
        reference="eligibility-review-PENDING-INSC",
        student_login="stud2",
        advisor_login="teacher1",
        degree_code="GINF",
        area_codes=("CS", "SE"),
        coadvisor_login="teacher2",
    )
    negative = build_inscribed_thesis(
        context,
        title="[HV eligibility-review] Negative thesis",
        reference="eligibility-review-NEGATIVE-INSC",
        student_login="stud3",
        advisor_login="teacher1",
        degree_code="GINF",
        area_codes=("CS", "SE"),
        coadvisor_login="teacher2",
    )
    apply_eligibility(
        context,
        bundle=negative,
        student_registrar_user_id=_student_registrar("stud3"),
        external_reference="eligibility-review-NEG",
        result="NOT_ELIGIBLE",
        reason_code="MISSING_REQUIREMENTS",
        reason_text="The official record does not yet meet the credit requirement.",
    )
    reconciliation = build_inscribed_thesis(
        context,
        title="[HV eligibility-review] Reconciliation thesis",
        reference="eligibility-review-RECON-INSC",
        student_login="stud5",
        advisor_login="teacher1",
        degree_code="GINF",
        area_codes=("CS", "SE"),
        coadvisor_login="teacher2",
    )
    apply_privileged_enrolment(
        context,
        bundle=reconciliation,
        student_registrar_user_id=_student_registrar("stud5"),
        external_reference="eligibility-review-RECON-EN",
    )
    term = term_by_code(context, "HV-T1")
    deadline = datetime.combine(
        context.anchor - timedelta(days=10),
        time(23, 59),
        tzinfo=context.timezone,
    ).astimezone(UTC)
    context.reference.update_term(
        context.actor,
        term_id=term.id,
        changes={"inscription_deadline": deadline},
        version=term.version,
        context=context.request,
    )
    data.add(refresh_bundle(context, positive), "positive")
    data.add(refresh_bundle(context, pending), "pending")
    data.add(refresh_bundle(context, negative), "negative")
    data.add(refresh_bundle(context, reconciliation), "reconciliation")


@scenario("object-access")
def apply_object_access(context: FixtureContext, data: ScenarioData) -> None:
    ginf = _ginf_bundle(
        context,
        prefix="object-access",
        title_suffix="Single-degree thesis",
    )
    ddst = _ddst_bundle(
        context,
        prefix="object-access-ddst",
        title_suffix="Double-degree thesis",
    )
    run_committee(context, call_code="HV-ORD")
    run = create_scheduling_run(context, call_code="HV-ORD")
    if run.status != "COMPLETED":
        raise FixtureError(f"The object-access scheduling run finished as {run.status}.")
    data.add(refresh_bundle(context, ginf), "ginf")
    data.add(refresh_bundle(context, ddst), "ddst")
    data.ids["scheduling_run"] = run.id


@scenario("room-concurrency")
def apply_room_concurrency(context: FixtureContext, data: ScenarioData) -> None:
    for index in (1, 2, 3):
        create_teacher_persona(
            context,
            login_id=f"hvrc{index}",
            email=f"hvrc{index}@example.com",
            first_name="Room",
            last_name=f"Capacity {index}",
            area_codes=("CS",),
            degree_codes=("GINF",),
        )
    for index in (4, 5):
        create_teacher_persona(
            context,
            login_id=f"hvrc{index}",
            email=f"hvrc{index}@example.com",
            first_name="Room",
            last_name=f"Capacity {index}",
            area_codes=("DS",),
            degree_codes=(),
        )
    first = _ginf_bundle(
        context,
        prefix="room-concurrency-one",
        title_suffix="Thesis one",
        student_login="stud1",
    )
    run_committee(context, call_code="HV-ORD")
    exclusions = []
    for login in ("teacher1", "teacher3", "teacher4", "teacher5", "teacher6", "teacher7"):
        exclusions.append(
            add_availability(
                context,
                teacher_login=login,
                reason=TeacherAvailabilityReason.LEAVE,
                call_code="HV-ORD",
            )
        )
    second = _build_csv_bundle(
        context,
        title="[HV room-concurrency] Thesis two",
        reference="room-concurrency-two-INSC",
        student_login="stud2",
        advisor_login="hvrc1",
        prefix="room-concurrency-two",
        coadvisor_login=None,
    )
    run_committee(context, call_code="HV-ORD", force=True)
    for exclusion in exclusions:
        cancel_availability(context, exclusion.id)
    disable_room(context, "HV-R1")
    set_single_slot_pattern(
        context,
        call_code="HV-ORD",
        day=context.anchor + timedelta(days=30),
    )
    first_run = create_scheduling_run(context, call_code="HV-ORD")
    if first_run.assigned_count != 2:
        raise FixtureError(
            "The room-concurrency first run did not assign two appointments into the "
            f"capacity-2 slot: status={first_run.status} targets={first_run.target_count} "
            f"assigned={first_run.assigned_count} diagnostics={first_run.diagnostic_count}"
        )
    confirm_run(context, first_run.id)

    third = _build_csv_bundle(
        context,
        title="[HV room-concurrency] Thesis three",
        reference="room-concurrency-three-INSC",
        student_login="stud3",
        advisor_login="hvrc2",
        prefix="room-concurrency-three",
        coadvisor_login=None,
    )
    run_committee(context, call_code="HV-ORD", force=True)
    call = call_by_code(context, "HV-ORD")
    run = context.scheduling.create_run(
        context.actor,
        call.id,
        SchedulingRunCreate(
            scope=SchedulingRunScope.CALL,
            trigger=SchedulingRunTrigger.MAIN,
        ),
        context.request,
    )
    worker = SchedulingWorker(
        context.database,
        worker_id="fixture-room-concurrency",
        timezone=context.settings.timezone,
    )
    for _ in range(4):
        if worker.process_next() is None:
            break
    run = context.scheduling.get_run(context.actor, run.id)
    if run.status != "INFEASIBLE":
        raise FixtureError(
            "The room-concurrency third appointment was not rejected: "
            f"status={run.status} assigned={run.assigned_count}"
        )
    data.add(refresh_bundle(context, first), "thesis1")
    data.add(refresh_bundle(context, second), "thesis2")
    data.add(refresh_bundle(context, third), "thesis3")
    data.ids["first_run"] = first_run.id
    data.ids["rejected_run"] = run.id


def _build_csv_bundle(
    context: FixtureContext,
    *,
    title: str,
    reference: str,
    student_login: str,
    advisor_login: str,
    prefix: str,
    coadvisor_login: str | None = "teacher2",
) -> ThesisBundle:
    bundle = build_inscribed_thesis(
        context,
        title=title,
        reference=reference,
        student_login=student_login,
        advisor_login=advisor_login,
        degree_code="GINF",
        area_codes=("CS", "SE"),
        coadvisor_login=coadvisor_login,
    )
    apply_eligibility(
        context,
        bundle=bundle,
        student_registrar_user_id=_student_registrar(student_login),
        external_reference=f"{prefix}-EL",
    )
    apply_enrolment(
        context,
        bundle=bundle,
        student_registrar_user_id=_student_registrar(student_login),
        external_reference=f"{prefix}-EN",
    )
    return refresh_bundle(context, bundle)


@scenario("issue-window-open")
def apply_issue_window_open(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="issue-window-open",
        title_suffix="Open window thesis",
    )
    run_committee(context, call_code="HV-ORD")
    _update_call_window(
        context,
        starts_offset=21,
        submission_offset=15,
        cutoff_weeks=2,
    )
    bundle = refresh_bundle(context, bundle)
    committee = committee_for_attempt(context, bundle.attempt_id or "")
    if committee is None:
        raise FixtureError("The open-window committee is missing.")
    file_issue(
        context,
        committee_id=committee.id,
        actor_login="teacher3",
        reason="Issue filed while the window is open.",
    )
    data.add(bundle)


@scenario("issue-window-closed")
def apply_issue_window_closed(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="issue-window-closed",
        title_suffix="Closed window thesis",
    )
    run_committee(context, call_code="HV-ORD")
    _update_call_window(
        context,
        starts_offset=13,
        submission_offset=6,
        cutoff_weeks=2,
        enrolment_close_offset=5,
    )
    data.add(refresh_bundle(context, bundle))


def _update_call_window(
    context: FixtureContext,
    *,
    starts_offset: int,
    submission_offset: int,
    cutoff_weeks: int,
    enrolment_close_offset: int | None = None,
) -> None:
    call = call_by_code(context, "HV-ORD")
    start = context.anchor + timedelta(days=starts_offset)
    submission = datetime.combine(
        context.anchor + timedelta(days=submission_offset),
        time(23, 59),
        tzinfo=context.timezone,
    ).astimezone(UTC)
    changes: dict[str, object] = {
        "defence_starts_on": start,
        "defence_ends_on": context.anchor + timedelta(days=44),
        "submission_deadline": submission,
        "issue_cutoff_weeks": cutoff_weeks,
    }
    if enrolment_close_offset is not None:
        changes["enrolment_closes_at"] = datetime.combine(
            context.anchor + timedelta(days=enrolment_close_offset),
            time(23, 59),
            tzinfo=context.timezone,
        ).astimezone(UTC)
    context.reference.update_defence_call(
        context.actor,
        call_id=call.id,
        changes=changes,
        version=call.version,
        context=context.request,
    )


def apply_ordinary_single(context: FixtureContext) -> dict[str, str]:
    existing = thesis_by_title(context, ORDINARY_TITLE)
    if existing is not None:
        bundle = build_bundle(context, existing)
        if bundle.attempt_id and bundle.committee_id and bundle.appointment_id:
            ids = _ordinary_ids(bundle)
            record_scenario(
                context.settings,
                scenario="ordinary-single",
                anchor=context.anchor.isoformat(),
                ids=ids,
            )
            return ids

    apply_levels(context, 2)
    bundle = build_inscribed_thesis(
        context,
        title=ORDINARY_TITLE,
        reference="HV-INSC-001",
        student_login="stud1",
        advisor_login="teacher1",
        degree_code="GINF",
        area_codes=("CS", "SE"),
        modality=ThesisModality.A,
        coadvisor_login="teacher2",
    )
    apply_eligibility(
        context,
        bundle=bundle,
        student_registrar_user_id="HV-REG-STUD1",
        external_reference="HV-EL-001",
    )
    apply_enrolment(
        context,
        bundle=bundle,
        student_registrar_user_id="HV-REG-STUD1",
        external_reference="HV-EN-001",
    )
    bundle = refresh_bundle(context, bundle)
    run_committee(context, call_code="HV-ORD")
    run = create_scheduling_run(context, call_code="HV-ORD")
    if run.target_count != 1 or run.assigned_count != 1:
        raise FixtureError(f"The ordinary-single scheduling run did not assign one target: {run}")
    confirm_run(context, run.id)
    bundle = refresh_bundle(context, bundle)
    ids = _ordinary_ids(bundle)
    for level in (3, 4, 5):
        record_level(
            context.settings,
            level=level,
            anchor=context.anchor.isoformat(),
            ids=ids,
        )
    record_scenario(
        context.settings,
        scenario="ordinary-single",
        anchor=context.anchor.isoformat(),
        ids=ids,
    )
    return ids


def _ordinary_ids(bundle: ThesisBundle) -> dict[str, str]:
    return {
        "scenario": "ordinary-single",
        "thesis": bundle.thesis_id,
        "attempt": bundle.attempt_id or "",
        "committee": bundle.committee_id or "",
        "run": bundle.run_id or "",
        "appointment": bundle.appointment_id or "",
    }


def _manifest_scenario_ids(context: FixtureContext, name: str) -> dict[str, str] | None:
    from backend.cli.fixtures.manifest import load_manifest

    manifest = load_manifest(context.settings)
    if manifest.scenario != name or not manifest.ids:
        return None
    if manifest.anchor and manifest.anchor != context.anchor.isoformat():
        return None
    thesis_ids = [
        value for key, value in manifest.ids.items() if key == "thesis" or key.endswith(".thesis")
    ]
    if not thesis_ids:
        return None
    with context.database.read_session() as session:
        if all(session.get(Thesis, thesis_id) is not None for thesis_id in thesis_ids):
            return dict(manifest.ids)
    return None


@scenario("submission-review")
def apply_submission_review(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="submission-review",
        title_suffix="Single-degree thesis",
    )
    attempt_id = bundle.attempt_id
    if attempt_id is None:
        raise FixtureError("The submission-review attempt is missing.")
    first = upload_fixture_version(
        context,
        attempt_id=attempt_id,
        actor_login=bundle.student_login or "stud1",
        key="HV-submission-review-v1",
        idempotency_key="fixture-submission-review-v1",
    )
    active = upload_fixture_version(
        context,
        attempt_id=attempt_id,
        actor_login=bundle.student_login or "stud1",
        key="HV-submission-review-v2",
        auxiliary=True,
        expected_active_version_id=first.version.id,
        idempotency_key="fixture-submission-review-v2",
    )
    prepare_ready_review(
        context,
        attempt_id=attempt_id,
        version_id=active.version.id,
        thesis_id=bundle.thesis_id,
        checks=(SubmissionCheckType.PLAGIARISM,),
        complete_evaluation=False,
        notice="Draft private notice for the committee",
    )
    bundle = refresh_bundle(context, bundle)
    data.add(bundle)
    data.ids.update(fixture_submission_ids(context, attempt_id=attempt_id))


@scenario("submission-approved")
def apply_submission_approved(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="submission-approved",
        title_suffix="Single-degree thesis",
    )
    run_committee(context, call_code="HV-ORD")
    run = create_scheduling_run(context, call_code="HV-ORD")
    confirm_run(context, run.id)
    bundle = refresh_bundle(context, bundle)
    attempt_id = bundle.attempt_id
    if attempt_id is None:
        raise FixtureError("The submission-approved attempt is missing.")
    uploaded = upload_fixture_version(
        context,
        attempt_id=attempt_id,
        actor_login=bundle.student_login or "stud1",
        key="HV-submission-approved-v1",
        auxiliary=True,
        idempotency_key="fixture-submission-approved-v1",
    )
    prepare_ready_review(
        context,
        attempt_id=attempt_id,
        version_id=uploaded.version.id,
        thesis_id=bundle.thesis_id,
        checks=(SubmissionCheckType.PLAGIARISM, SubmissionCheckType.FORMAT),
        complete_evaluation=True,
        notice="Approved private notice for the current committee",
    )
    approve_fixture_version(
        context,
        attempt_id=attempt_id,
        version_id=uploaded.version.id,
    )
    bundle = refresh_bundle(context, bundle)
    data.add(bundle)
    data.ids.update(fixture_submission_ids(context, attempt_id=attempt_id))


@scenario("submission-expired")
def apply_submission_expired(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ginf_bundle(
        context,
        prefix="submission-expired",
        title_suffix="Single-degree thesis",
    )
    run_committee(context, call_code="HV-ORD")
    run = create_scheduling_run(context, call_code="HV-ORD")
    confirm_run(context, run.id)
    bundle = refresh_bundle(context, bundle)
    attempt_id = bundle.attempt_id
    if attempt_id is None:
        raise FixtureError("The submission-expired attempt is missing.")
    upload_fixture_version(
        context,
        attempt_id=attempt_id,
        actor_login=bundle.student_login or "stud1",
        key="HV-submission-expired-v1",
        idempotency_key="fixture-submission-expired-v1",
    )
    expire_fixture_attempt(context, attempt_id=attempt_id)
    bundle = refresh_bundle(context, bundle)
    data.add(bundle)
    data.ids.update(fixture_submission_ids(context, attempt_id=attempt_id))


@scenario("submission-ddst-additional")
def apply_submission_ddst_additional(context: FixtureContext, data: ScenarioData) -> None:
    bundle = _ddst_bundle(
        context,
        prefix="submission-ddst-additional",
        title_suffix="Double-degree thesis",
    )
    run_committee(context, call_code="HV-ORD")
    ordinary_call = call_by_code(context, "HV-ORD")
    ordinary = attempt_for(context, bundle.thesis_id, call_id=ordinary_call.id)
    if ordinary is None:
        raise FixtureError("The DDST ordinary attempt is missing.")
    if ordinary.status != ThesisAttemptStatus.CANCELLED.value:
        cancel_attempt(
            context,
            ordinary.id,
            reason="Replaced by the additional-call enrolment.",
        )
    apply_enrolment(
        context,
        bundle=refresh_bundle(context, bundle),
        student_registrar_user_id=_student_registrar("stud4"),
        external_reference="submission-ddst-additional-ADD-EN",
        source=ThesisAttemptEnrolmentSource.ADDITIONAL.value,
        call_code="HV-ADD",
        enrolled_on=context.anchor + timedelta(days=16),
    )
    additional = attempt_for(
        context,
        bundle.thesis_id,
        call_id=call_by_code(context, "HV-ADD").id,
    )
    if additional is None:
        raise FixtureError("The DDST additional attempt is missing.")
    run_committee(
        context,
        call_code="HV-ADD",
        trigger=CommitteeRunTrigger.ADDITIONAL_CALL,
        attempt_id=additional.id,
    )
    uploaded = upload_fixture_version(
        context,
        attempt_id=additional.id,
        actor_login="stud4",
        key="HV-submission-ddst-additional-v1",
        idempotency_key="fixture-submission-ddst-additional-v1",
    )
    prepare_ready_review(
        context,
        attempt_id=additional.id,
        version_id=uploaded.version.id,
        thesis_id=bundle.thesis_id,
        checks=(SubmissionCheckType.PLAGIARISM, SubmissionCheckType.FORMAT),
        complete_evaluation=True,
        notice="Additional-call committee notice",
    )
    approve_fixture_version(
        context,
        attempt_id=additional.id,
        version_id=uploaded.version.id,
    )
    bundle = refresh_bundle(context, bundle)
    data.add(bundle)
    data.ids.update(fixture_submission_ids(context, attempt_id=additional.id))
    data.ids["additional_attempt"] = additional.id


def apply_scenario(context: FixtureContext, name: str) -> dict[str, str]:
    if name == "ordinary-single":
        return apply_ordinary_single(context)
    function = SCENARIO_REGISTRY.get(name)
    if function is None:
        raise FixtureError(f"Scenario {name!r} is not implemented.")
    existing = _manifest_scenario_ids(context, name)
    if existing is not None:
        return existing
    prepare_base(context)
    data = ScenarioData(name=name)
    function(context, data)
    return data.record(context)
