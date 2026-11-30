"""Reusable service-first workflows for the P2.9 fixture scenarios."""

from __future__ import annotations

import csv
import io
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, time, timedelta
from decimal import Decimal
from typing import Any, cast

from sqlalchemy import select

from backend.cli.fixtures.context import FixtureContext, FixtureError, actor_for
from backend.cli.fixtures.manifest import record_scenario
from backend.modules.committees.models import (
    Committee,
    CommitteeIssue,
    CommitteeMember,
    CommitteeReplacement,
    CommitteeRun,
)
from backend.modules.committees.schemas import (
    CommitteeIssueCreate,
    CommitteeIssueDecision,
    CommitteeIssueDismiss,
    CommitteeIssueRead,
    CommitteeReplacementCreate,
    CommitteeReplacementRead,
    CommitteeReplacementReject,
    CommitteeReplacementRetry,
    CommitteeRunCreate,
    CommitteeRunRead,
)
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.enrolment.schemas import ThesisAttemptCancel
from backend.modules.enrolment.service import EnrolmentService
from backend.modules.identity.context import Actor
from backend.modules.notifications.models import OutboxEvent
from backend.modules.people.models import Person, Teacher
from backend.modules.people.schemas import TeacherAvailabilityExclusionCreate
from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    DefenceSlot,
    Degree,
    KnowledgeArea,
    Room,
    Term,
)
from backend.modules.reference.schemas import (
    DefenceSlotPatternCreate,
    RoomBlackoutCreate,
)
from backend.modules.registrar.models import (
    CsvImportBatch,
    CsvImportRow,
    RegistrarTask,
)
from backend.modules.registrar.schemas import (
    RegistrarEnrolmentConfirm,
    RegistrarTaskComplete,
)
from backend.modules.registrar.templates import (
    ELIGIBILITY_TEMPLATE,
    ENROLMENT_TEMPLATE,
    STUDENT_ONBOARDING_TEMPLATE,
    TEACHER_ONBOARDING_TEMPLATE,
    CsvTemplate,
)
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.scheduling.schemas import (
    AppointmentCancel,
    AppointmentConfirm,
    AppointmentMove,
    AppointmentReschedule,
    DefenceAppointmentRead,
    SchedulingRunConfirm,
    SchedulingRunCreate,
    SchedulingRunRead,
)
from backend.modules.scheduling.worker import SchedulingWorker
from backend.modules.theses.models import Thesis
from backend.modules.topics.models import ThesisTopic
from backend.modules.topics.schemas import TopicCreate
from backend.shared.domain import (
    CommitteeReplacementMode,
    CommitteeReplacementScope,
    CommitteeRunScope,
    CommitteeRunTrigger,
    DefenceAppointmentState,
    RegistrarOutcome,
    RegistrarTaskType,
    SchedulingRunScope,
    SchedulingRunStatus,
    SchedulingRunTrigger,
    TeacherAvailabilityReason,
    TeacherAvailabilityStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisModality,
    ThesisStatus,
)

SCENARIO_REGISTRY: dict[str, Any] = {}


def scenario(name: str) -> Callable[[Any], Any]:
    """Register one fixture scenario function."""

    def register(function: Any) -> Any:
        SCENARIO_REGISTRY[name] = function
        return function

    return register


@dataclass
class ThesisBundle:
    title: str
    topic_id: str
    thesis_id: str
    student_login: str
    registrar_reference: str
    attempt_id: str | None = None
    committee_id: str | None = None
    run_id: str | None = None
    appointment_id: str | None = None

    def ids(self, prefix: str = "") -> dict[str, str]:
        values = {
            "thesis": self.thesis_id,
            "topic": self.topic_id,
            "attempt": self.attempt_id or "",
            "committee": self.committee_id or "",
            "run": self.run_id or "",
            "appointment": self.appointment_id or "",
        }
        return {
            f"{prefix}.{key}" if prefix else key: value for key, value in values.items() if value
        }


@dataclass
class ScenarioData:
    name: str
    bundles: list[ThesisBundle] = field(default_factory=list)
    ids: dict[str, str] = field(default_factory=dict)

    def add(self, bundle: ThesisBundle, prefix: str = "") -> None:
        self.bundles.append(bundle)
        self.ids.update(bundle.ids(prefix))

    def record(self, context: FixtureContext) -> dict[str, str]:
        self.ids["scenario"] = self.name
        record_scenario(
            context.settings,
            scenario=self.name,
            anchor=context.anchor.isoformat(),
            ids=self.ids,
        )
        return self.ids


def prepare_base(context: FixtureContext) -> None:
    """Apply the permanent L0–L2 base pack."""

    from backend.cli.fixtures.levels import apply_levels

    apply_levels(context, 2)


def one(context: FixtureContext, model: type[Any], **filters: Any) -> Any:
    with context.database.read_session() as session:
        return session.scalar(select(model).filter_by(**filters))


def thesis_by_title(context: FixtureContext, title: str) -> Thesis | None:
    return cast(Thesis | None, one(context, Thesis, title=title))


def topic_by_title(context: FixtureContext, title: str) -> ThesisTopic | None:
    return cast(ThesisTopic | None, one(context, ThesisTopic, title=title))


def call_by_code(context: FixtureContext, code: str) -> DefenceCall:
    with context.database.read_session() as session:
        call = session.scalar(
            select(DefenceCall)
            .join(Term, Term.id == DefenceCall.term_id)
            .where(DefenceCall.code == code)
            .order_by(Term.sequence.desc())
        )
    if call is None:
        raise FixtureError(f"Defence call {code!r} is missing; apply L1 first.")
    return call


def term_by_code(context: FixtureContext, code: str) -> Term:
    with context.database.read_session() as session:
        term = session.scalar(select(Term).where(Term.code == code))
    if term is None:
        raise FixtureError(f"Term {code!r} is missing; apply L1 first.")
    return term


def academic_year(context: FixtureContext) -> AcademicYear:
    with context.database.read_session() as session:
        year = session.scalar(select(AcademicYear).where(AcademicYear.code == "HV-2026-2027"))
    if year is None:
        raise FixtureError("The fixture academic year is missing; apply L1 first.")
    return year


def degree_by_code(context: FixtureContext, code: str) -> Degree:
    with context.database.read_session() as session:
        degree = session.scalar(select(Degree).where(Degree.code == code))
    if degree is None:
        raise FixtureError(f"Degree {code!r} is missing; apply L0 first.")
    return degree


def area_by_code(context: FixtureContext, code: str) -> KnowledgeArea:
    with context.database.read_session() as session:
        area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == code))
    if area is None:
        raise FixtureError(f"Knowledge area {code!r} is missing; apply L0 first.")
    return area


def teacher_id_for(context: FixtureContext, email: str) -> str:
    with context.database.read_session() as session:
        teacher = session.scalar(
            select(Teacher)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == email)
        )
    if teacher is None:
        raise FixtureError(f"Teacher {email!r} is missing; apply L0 first.")
    return teacher.id


def person_by_email(context: FixtureContext, email: str) -> Person:
    with context.database.read_session() as session:
        person = session.scalar(select(Person).where(Person.email == email))
    if person is None:
        raise FixtureError(f"Person {email!r} is missing; apply L0 first.")
    return person


def create_teacher_persona(
    context: FixtureContext,
    *,
    login_id: str,
    email: str,
    first_name: str,
    last_name: str,
    area_codes: tuple[str, ...] = ("CS",),
    degree_codes: tuple[str, ...] = ("GINF",),
) -> str:
    """Create one scenario-local full-time teacher with a working account."""

    from backend.cli.fixtures.context import ensure_credentials
    from backend.cli.fixtures.specs import PersonaSpec
    from backend.modules.directory.schemas import PersonCreateRequest, TeacherProfileInput

    existing = cast(Person | None, one(context, Person, email=email.lower()))
    if existing is not None:
        return existing.id
    area_ids = [area_by_code(context, code).id for code in area_codes]
    degree_ids = [degree_by_code(context, code).id for code in degree_codes]
    created = context.directory.create_person(
        context.actor,
        PersonCreateRequest(
            first_name=first_name,
            last_name=last_name,
            email=email,
            teacher=TeacherProfileInput(
                full_time=True,
                area_ids=area_ids,
                degree_ids=degree_ids,
            ),
            access_roles=[],
            login_id=login_id,
        ),
        context.request,
    )
    persona = PersonaSpec(
        login_id=login_id,
        email=email,
        first_name=first_name,
        last_name=last_name,
        teacher_full_time=True,
        teacher_area_codes=area_codes,
        teacher_degree_codes=degree_codes,
    )
    ensure_credentials(context, persona)
    return str(created.id)


def attempt_for(
    context: FixtureContext,
    thesis_id: str,
    *,
    call_id: str | None = None,
    latest: bool = False,
) -> ThesisAttempt | None:
    with context.database.read_session() as session:
        query = select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis_id)
        if call_id is not None:
            query = query.where(ThesisAttempt.call_id == call_id)
        query = query.order_by(ThesisAttempt.created_at.desc(), ThesisAttempt.id.desc())
        return session.scalar(query.limit(1) if latest else query)


def committee_for_attempt(context: FixtureContext, attempt_id: str) -> Committee | None:
    with context.database.read_session() as session:
        return session.scalar(
            select(Committee)
            .where(Committee.attempt_id == attempt_id)
            .order_by(Committee.created_at.desc(), Committee.id.desc())
            .limit(1)
        )


def active_committee_for_attempt(context: FixtureContext, attempt_id: str) -> Committee | None:
    with context.database.read_session() as session:
        return session.scalar(
            select(Committee).where(
                Committee.attempt_id == attempt_id,
                Committee.status == "ACTIVE",
            )
        )


def appointment_for_attempt(
    context: FixtureContext,
    attempt_id: str,
    *,
    any_state: bool = False,
) -> DefenceAppointment | None:
    with context.database.read_session() as session:
        query = select(DefenceAppointment).where(DefenceAppointment.attempt_id == attempt_id)
        if not any_state:
            query = query.where(
                DefenceAppointment.state.in_(
                    (
                        DefenceAppointmentState.PROVISIONAL.value,
                        DefenceAppointmentState.CONFIRMED.value,
                    )
                )
            )
        return session.scalar(query.order_by(DefenceAppointment.created_at.desc()).limit(1))


def latest_run_for_call(context: FixtureContext, call_id: str) -> SchedulingRun | None:
    with context.database.read_session() as session:
        return session.scalar(
            select(SchedulingRun)
            .where(SchedulingRun.call_id == call_id)
            .order_by(SchedulingRun.created_at.desc(), SchedulingRun.id.desc())
            .limit(1)
        )


def latest_committee_run_for_call(context: FixtureContext, call_id: str) -> CommitteeRun | None:
    with context.database.read_session() as session:
        return session.scalar(
            select(CommitteeRun)
            .where(CommitteeRun.call_id == call_id)
            .order_by(CommitteeRun.created_at.desc(), CommitteeRun.id.desc())
            .limit(1)
        )


def refresh_bundle(context: FixtureContext, bundle: ThesisBundle) -> ThesisBundle:
    thesis = thesis_by_title(context, bundle.title)
    if thesis is None:
        raise FixtureError(f"The thesis {bundle.title!r} disappeared.")
    return build_bundle(context, thesis)


def build_bundle(context: FixtureContext, thesis: Thesis) -> ThesisBundle:
    bundle = ThesisBundle(
        title=thesis.title,
        topic_id=thesis.source_topic_id,
        thesis_id=thesis.id,
        student_login="",
        registrar_reference=thesis.registrar_reference or "",
    )
    attempt = attempt_for(context, thesis.id)
    if attempt is not None:
        bundle.attempt_id = attempt.id
    committee = active_committee_for_attempt(context, attempt.id) if attempt else None
    if committee is not None:
        bundle.committee_id = committee.id
    if attempt is not None:
        appointment = appointment_for_attempt(context, attempt.id, any_state=True)
        if appointment is not None:
            bundle.appointment_id = appointment.id
            bundle.run_id = appointment.run_id or ""
    return bundle


def build_inscribed_thesis(
    context: FixtureContext,
    *,
    title: str,
    reference: str,
    student_login: str,
    advisor_login: str,
    degree_code: str,
    area_codes: tuple[str, ...],
    modality: ThesisModality = ThesisModality.A,
    coadvisor_login: str | None = None,
    external_advisor_email: str | None = None,
) -> ThesisBundle:
    """Create one topic, request, agreement, and registrar inscription."""

    existing = thesis_by_title(context, title)
    if existing is not None:
        return build_bundle(context, existing)

    topic_existing = topic_by_title(context, title)
    if topic_existing is not None:
        raise FixtureError(f"The topic {title!r} exists without its thesis. Reset the HV stack.")

    owner = actor_for(context, advisor_login)
    student = actor_for(context, student_login)
    degree = degree_by_code(context, degree_code)
    main_area = area_by_code(context, area_codes[0])
    secondary_area = area_by_code(context, area_codes[1]) if len(area_codes) > 1 else None
    external_advisor_id = (
        person_by_email(context, external_advisor_email).id if external_advisor_email else None
    )
    topic = context.topics.create_topic(
        owner,
        TopicCreate(
            title=title,
            abstract="Human fixture thesis used by the P2.9 scenario catalogue.",
            modality=modality,
            main_area_id=main_area.id,
            secondary_area_id=secondary_area.id if secondary_area is not None else None,
            degree_ids=[degree.id],
            coadvisor_teacher_id=(
                teacher_id_for(context, _persona_email(coadvisor_login))
                if coadvisor_login
                else None
            ),
            external_advisor_id=external_advisor_id,
        ),
        context.request,
    )
    context.topics.open_topic(owner, topic_id=topic.id, context=context.request)
    request = context.theses.create_request(
        student,
        topic_id=topic.id,
        context=context.request,
    )
    thesis = context.theses.accept_request(
        owner,
        request_id=request.id,
        context=context.request,
    )
    context.theses.accept_agreement(
        student,
        thesis_id=thesis.id,
        context=context.request,
    )
    with context.database.read_session() as session:
        task = session.scalar(
            select(RegistrarTask).where(
                RegistrarTask.thesis_id == thesis.id,
                RegistrarTask.task_type == RegistrarTaskType.THESIS_INSCRIPTION.value,
            )
        )
    if task is None:
        raise FixtureError("The registrar inscription task was not created.")
    year = academic_year(context)
    context.registrar.complete_task(
        context.actor,
        task.id,
        RegistrarTaskComplete(
            outcome=RegistrarOutcome.CONFIRMED,
            academic_year_id=year.id,
            external_reference=reference,
            version=task.version,
        ),
        context.request,
    )
    stored = thesis_by_title(context, title)
    if stored is None:
        raise FixtureError("The thesis disappeared after inscription.")
    return build_bundle(context, stored)


def _csv_bytes(template: CsvTemplate, rows: list[dict[str, str]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(template.columns)
    for values in rows:
        writer.writerow([values.get(column, "") for column in template.columns])
    return buffer.getvalue().encode("utf-8")


def upload_csv(
    context: FixtureContext,
    *,
    file_name: str,
    template: CsvTemplate,
    rows: list[dict[str, str]],
    actor: Actor | None = None,
) -> CsvImportBatch:
    batch = context.imports.upload(
        actor or context.actor,
        file_name=file_name,
        raw=_csv_bytes(template, rows),
        context=context.request,
    )
    with context.database.read_session() as session:
        stored = session.get(CsvImportBatch, batch.id)
    if stored is None:
        raise FixtureError("The CSV batch disappeared after upload.")
    return stored


def apply_csv(
    context: FixtureContext,
    *,
    file_name: str,
    template: CsvTemplate,
    rows: list[dict[str, str]],
    actor: Actor | None = None,
) -> CsvImportBatch:
    batch = upload_csv(
        context,
        file_name=file_name,
        template=template,
        rows=rows,
        actor=actor,
    )
    if batch.status == "VALIDATED":
        context.imports.apply_batch(actor or context.actor, batch.id, context.request)
    with context.database.read_session() as session:
        stored = session.get(CsvImportBatch, batch.id)
        stored_rows = list(
            session.scalars(
                select(CsvImportRow)
                .where(CsvImportRow.batch_id == batch.id)
                .order_by(CsvImportRow.row_number)
            ).all()
        )
    if stored is None:
        raise FixtureError("The CSV batch disappeared after apply.")
    details = "; ".join(
        f"row {row.row_number}: {row.error_code} {row.error_message}"
        for row in stored_rows
        if row.error_code
    )
    if stored.status != "APPLIED" or any(row.status == "INVALID" for row in stored_rows):
        raise FixtureError(
            f"The CSV batch {file_name!r} ended {stored.status}: {details or 'no row error'}"
        )
    return stored


def eligibility_row(
    context: FixtureContext,
    *,
    bundle: ThesisBundle,
    student_registrar_user_id: str,
    external_reference: str,
    result: str = "ELIGIBLE",
    term_code: str = "HV-T1",
    reason_code: str = "",
    reason_text: str = "",
    supersedes: str = "",
) -> dict[str, str]:
    return {
        "template_version": "eligibility-v2",
        "external_reference": external_reference,
        "academic_year_code": "HV-2026-2027",
        "student_registrar_user_id": student_registrar_user_id,
        "thesis_registrar_reference": bundle.registrar_reference,
        "result": result,
        "reason_code": reason_code,
        "reason_text": reason_text,
        "decided_on": context.anchor.isoformat(),
        "supersedes_external_reference": supersedes,
        "notes": "",
    }


def enumerate_row(
    context: FixtureContext,
    *,
    bundle: ThesisBundle,
    student_registrar_user_id: str,
    external_reference: str,
    source: str = "ORDINARY",
    call_code: str = "HV-ORD",
    term_code: str = "HV-T1",
    late_reason: str = "",
    enrolled_on: date | None = None,
) -> dict[str, str]:
    return {
        "template_version": "enrolment-v1",
        "external_reference": external_reference,
        "academic_year_code": "HV-2026-2027",
        "term_code": term_code,
        "call_code": call_code,
        "student_registrar_user_id": student_registrar_user_id,
        "thesis_registrar_reference": bundle.registrar_reference,
        "enrolment_source": source,
        "enrolled_on": (enrolled_on or context.anchor).isoformat(),
        "late_reason": late_reason,
        "supersedes_external_reference": "",
        "notes": "",
    }


def apply_eligibility(
    context: FixtureContext,
    *,
    bundle: ThesisBundle,
    student_registrar_user_id: str,
    external_reference: str,
    result: str = "ELIGIBLE",
    term_code: str = "HV-T1",
    reason_code: str = "",
    reason_text: str = "",
    supersedes: str = "",
) -> CsvImportBatch:
    return apply_csv(
        context,
        file_name=f"hv-{external_reference.lower()}.csv",
        template=ELIGIBILITY_TEMPLATE,
        rows=[
            eligibility_row(
                context,
                bundle=bundle,
                student_registrar_user_id=student_registrar_user_id,
                external_reference=external_reference,
                result=result,
                term_code=term_code,
                reason_code=reason_code,
                reason_text=reason_text,
                supersedes=supersedes,
            )
        ],
    )


def apply_privileged_enrolment(
    context: FixtureContext,
    *,
    bundle: ThesisBundle,
    student_registrar_user_id: str,
    external_reference: str,
    source: str = "ORDINARY",
    call_code: str = "HV-ORD",
    term_code: str = "HV-T1",
    enrolled_on: date | None = None,
    correction_reason: str = "Fixture reconciliation: manual enrolment grants eligibility.",
) -> None:
    del student_registrar_user_id
    term = term_by_code(context, term_code)
    call = call_by_code(context, call_code)
    EnrolmentService(context.database, context.settings).confirm_enrolment(
        context.actor,
        thesis_id=bundle.thesis_id,
        payload=RegistrarEnrolmentConfirm(
            term_id=term.id,
            call_id=call.id,
            enrolment_source=ThesisAttemptEnrolmentSource(source),
            enrolled_on=enrolled_on or context.anchor,
            external_reference=external_reference,
            grant_eligibility=True,
            correction_reason=correction_reason,
        ),
        context=context.request,
    )


def apply_enrolment(
    context: FixtureContext,
    *,
    bundle: ThesisBundle,
    student_registrar_user_id: str,
    external_reference: str,
    source: str = "ORDINARY",
    call_code: str = "HV-ORD",
    term_code: str = "HV-T1",
    late_reason: str = "",
    enrolled_on: date | None = None,
) -> CsvImportBatch:
    return apply_csv(
        context,
        file_name=f"hv-{external_reference.lower()}.csv",
        template=ENROLMENT_TEMPLATE,
        rows=[
            enumerate_row(
                context,
                bundle=bundle,
                student_registrar_user_id=student_registrar_user_id,
                external_reference=external_reference,
                source=source,
                call_code=call_code,
                term_code=term_code,
                late_reason=late_reason,
                enrolled_on=enrolled_on,
            )
        ],
    )


def maybe_apply_eligibility_and_enrolment(
    context: FixtureContext,
    *,
    bundle: ThesisBundle,
    student_registrar_user_id: str,
    prefix: str,
    source: str = "ORDINARY",
    call_code: str = "HV-ORD",
    term_code: str = "HV-T1",
    late_reason: str = "",
) -> None:
    apply_eligibility(
        context,
        bundle=bundle,
        student_registrar_user_id=student_registrar_user_id,
        external_reference=f"{prefix}-EL",
        term_code=term_code,
    )
    apply_enrolment(
        context,
        bundle=bundle,
        student_registrar_user_id=student_registrar_user_id,
        external_reference=f"{prefix}-EN",
        source=source,
        call_code=call_code,
        term_code=term_code,
        late_reason=late_reason,
    )


def run_committee(
    context: FixtureContext,
    *,
    call_code: str = "HV-ORD",
    trigger: CommitteeRunTrigger = CommitteeRunTrigger.MAIN,
    attempt_id: str | None = None,
    force: bool = False,
) -> CommitteeRunRead:
    call = call_by_code(context, call_code)
    scope = CommitteeRunScope.CALL if attempt_id is None else CommitteeRunScope.SINGLE_ATTEMPT
    if not force:
        with context.database.read_session() as session:
            existing = session.scalar(
                select(CommitteeRun)
                .where(
                    CommitteeRun.call_id == call.id,
                    CommitteeRun.scope == scope.value,
                    CommitteeRun.trigger == trigger.value,
                )
                .order_by(CommitteeRun.created_at.desc())
                .limit(1)
            )
        if (
            existing is not None
            and existing.status in {"COMPLETED", "PARTIAL"}
            and (
                attempt_id is None or active_committee_for_attempt(context, attempt_id) is not None
            )
        ):
            return context.committees.get_run(context.actor, existing.id)
    return context.committees.create_run(
        context.actor,
        call.id,
        CommitteeRunCreate(scope=scope, trigger=trigger, attempt_id=attempt_id),
        context.request,
    )


def create_scheduling_run(
    context: FixtureContext,
    *,
    call_code: str = "HV-ORD",
    trigger: SchedulingRunTrigger = SchedulingRunTrigger.MAIN,
    attempt_id: str | None = None,
) -> SchedulingRunRead:
    call = call_by_code(context, call_code)
    scope = SchedulingRunScope.CALL if attempt_id is None else SchedulingRunScope.SINGLE_ATTEMPT
    with context.database.read_session() as session:
        query = select(SchedulingRun).where(
            SchedulingRun.call_id == call.id,
            SchedulingRun.scope == scope.value,
            SchedulingRun.trigger == trigger.value,
        )
        existing = session.scalar(query.order_by(SchedulingRun.created_at.desc()).limit(1))
    if existing is not None and existing.status in {
        SchedulingRunStatus.COMPLETED.value,
        SchedulingRunStatus.INFEASIBLE.value,
        SchedulingRunStatus.UNKNOWN.value,
    }:
        return context.scheduling.get_run(context.actor, existing.id)
    run = context.scheduling.create_run(
        context.actor,
        call.id,
        SchedulingRunCreate(scope=scope, trigger=trigger, attempt_id=attempt_id),
        context.request,
    )
    worker = SchedulingWorker(
        context.database,
        worker_id=f"fixture-{call.code.lower()}",
        timezone=context.settings.timezone,
    )
    for _ in range(4):
        if worker.process_next() is None:
            break
    return context.scheduling.get_run(context.actor, run.id)


def confirm_run(
    context: FixtureContext,
    run_id: str,
    *,
    actor_login: str = "admin",
) -> None:
    actor = actor_for(context, actor_login)
    run = context.scheduling.get_run(actor, run_id)
    if run.status != "COMPLETED":
        raise FixtureError(f"The scheduling run is {run.status}, not COMPLETED.")
    if any(item.state == DefenceAppointmentState.PROVISIONAL for item in run.appointments):
        context.scheduling.confirm_run(
            actor,
            run.id,
            SchedulingRunConfirm(version=run.version),
            context.request,
        )


def confirm_appointment(
    context: FixtureContext,
    appointment_id: str,
    *,
    actor_login: str = "clerk",
) -> DefenceAppointmentRead:
    actor = actor_for(context, actor_login)
    appointment = _appointment(context, appointment_id)
    return context.scheduling.confirm_appointment(
        actor,
        appointment.id,
        AppointmentConfirm(version=appointment.version),
        context.request,
    )


def move_appointment(
    context: FixtureContext,
    appointment_id: str,
    *,
    slot_id: str,
    reason: str,
    actor_login: str = "clerk",
) -> DefenceAppointmentRead:
    actor = actor_for(context, actor_login)
    appointment = _appointment(context, appointment_id)
    return context.scheduling.move_appointment(
        actor,
        appointment.id,
        AppointmentMove(version=appointment.version, slot_id=slot_id, reason=reason),
        context.request,
    )


def reschedule_appointment(
    context: FixtureContext,
    appointment_id: str,
    *,
    slot_id: str,
    reason: str,
    actor_login: str = "clerkadmin",
) -> DefenceAppointmentRead:
    actor = actor_for(context, actor_login)
    appointment = _appointment(context, appointment_id)
    return context.scheduling.reschedule_appointment(
        actor,
        appointment.id,
        AppointmentReschedule(version=appointment.version, slot_id=slot_id, reason=reason),
        context.request,
    )


def cancel_appointment(
    context: FixtureContext,
    appointment_id: str,
    *,
    reason: str,
    actor_login: str = "clerkadmin",
) -> DefenceAppointmentRead:
    actor = actor_for(context, actor_login)
    appointment = _appointment(context, appointment_id)
    return context.scheduling.cancel_appointment(
        actor,
        appointment.id,
        AppointmentCancel(version=appointment.version, reason=reason),
        context.request,
    )


def _appointment(context: FixtureContext, appointment_id: str) -> DefenceAppointment:
    with context.database.read_session() as session:
        appointment = session.get(DefenceAppointment, appointment_id)
    if appointment is None:
        raise FixtureError("The defence appointment does not exist.")
    return appointment


def slot_for(
    context: FixtureContext,
    *,
    call_code: str,
    day: date,
    start_time: time,
) -> DefenceSlot:
    call = call_by_code(context, call_code)
    with context.database.read_session() as session:
        slot = session.scalar(
            select(DefenceSlot).where(
                DefenceSlot.call_id == call.id,
                DefenceSlot.slot_date == day,
                DefenceSlot.start_time == start_time,
            )
        )
    if slot is None:
        raise FixtureError(
            f"The slot {day.isoformat()} {start_time.isoformat()} is missing from {call_code}."
        )
    return slot


def free_slot(
    context: FixtureContext,
    *,
    call_code: str,
    exclude_appointment_id: str,
    day: date | None = None,
) -> DefenceSlot:
    call = call_by_code(context, call_code)
    with context.database.read_session() as session:
        query = select(DefenceSlot).where(DefenceSlot.call_id == call.id)
        if day is not None:
            query = query.where(DefenceSlot.slot_date == day)
        slots = list(session.scalars(query.order_by(DefenceSlot.slot_date, DefenceSlot.start_time)))
        occupied = set(
            session.scalars(
                select(DefenceAppointment.slot_id).where(
                    DefenceAppointment.call_id == call.id,
                    DefenceAppointment.state.in_(
                        (
                            DefenceAppointmentState.PROVISIONAL.value,
                            DefenceAppointmentState.CONFIRMED.value,
                        )
                    ),
                    DefenceAppointment.id != exclude_appointment_id,
                )
            ).all()
        )
        for slot in slots:
            if slot.id not in occupied:
                return slot
    raise FixtureError("No free slot is available in the call.")


def file_issue(
    context: FixtureContext,
    *,
    committee_id: str,
    actor_login: str,
    reason: str,
) -> CommitteeIssueRead:
    actor = actor_for(context, actor_login)
    with context.database.read_session() as session:
        member = session.scalar(
            select(CommitteeMember)
            .join(Teacher, Teacher.id == CommitteeMember.teacher_id)
            .join(Person, Person.id == Teacher.person_id)
            .where(
                CommitteeMember.committee_id == committee_id,
                Person.email == _persona_email(actor_login),
            )
        )
    payload = CommitteeIssueCreate(
        committee_member_id=member.id if member is not None else None,
        reason=reason,
    )
    issue = context.committees.file_issue(actor, committee_id, payload, context.request)
    return issue


def committee_teacher_logins(context: FixtureContext, committee_id: str) -> list[str]:
    with context.database.read_session() as session:
        rows = session.execute(
            select(Person.email)
            .join(Teacher, Teacher.person_id == Person.id)
            .join(CommitteeMember, CommitteeMember.teacher_id == Teacher.id)
            .where(CommitteeMember.committee_id == committee_id)
            .order_by(CommitteeMember.role, Person.email)
        ).all()
    return [str(email).split("@", 1)[0] for (email,) in rows]


def _persona_email(login: str) -> str:
    from backend.cli.fixtures.specs import PERSONAS

    for persona in PERSONAS:
        if persona.login_id == login:
            return persona.email
    return f"{login}@example.com"


def request_replacement(
    context: FixtureContext,
    *,
    committee_id: str,
    reason: str,
    mode: CommitteeReplacementMode | None = None,
    scope: CommitteeReplacementScope = CommitteeReplacementScope.SINGLE_MEMBER,
    replaced_committee_member_id: str | None = None,
    requested_teacher_id: str | None = None,
    actor_login: str = "clerkadmin",
) -> CommitteeReplacementRead:
    actor = actor_for(context, actor_login)
    payload = CommitteeReplacementCreate(
        mode=mode,
        scope=scope,
        replaced_committee_member_id=replaced_committee_member_id,
        requested_teacher_id=requested_teacher_id,
        reason=reason,
    )
    return context.committees.create_replacement(actor, committee_id, payload, context.request)


def accept_issue(
    context: FixtureContext,
    issue_id: str,
    *,
    actor_login: str = "vice",
) -> CommitteeReplacementRead:
    actor = actor_for(context, actor_login)
    with context.database.read_session() as session:
        issue = session.get(CommitteeIssue, issue_id)
        if issue is None:
            raise FixtureError("The committee issue is missing.")
        version = issue.version
    decision = context.committees.accept_issue(
        actor,
        issue_id,
        CommitteeIssueDecision(version=version),
        context.request,
    )
    if decision.replacement is None:
        raise FixtureError("The accepted issue did not create a replacement.")
    return decision.replacement


def dismiss_issue(
    context: FixtureContext,
    issue_id: str,
    *,
    reason: str | None = None,
    actor_login: str = "vice",
) -> CommitteeIssueRead:
    actor = actor_for(context, actor_login)
    with context.database.read_session() as session:
        issue = session.get(CommitteeIssue, issue_id)
        if issue is None:
            raise FixtureError("The committee issue is missing.")
        version = issue.version
    return context.committees.dismiss_issue(
        actor,
        issue_id,
        CommitteeIssueDismiss(version=version, reason=reason),
        context.request,
    )


def retry_replacement(
    context: FixtureContext,
    replacement_id: str,
    *,
    mode: CommitteeReplacementMode | None = None,
    actor_login: str = "clerkadmin",
) -> CommitteeReplacementRead:
    actor = actor_for(context, actor_login)
    with context.database.read_session() as session:
        replacement = session.get(CommitteeReplacement, replacement_id)
        if replacement is None:
            raise FixtureError("The committee replacement is missing.")
        version = replacement.version
    return context.committees.retry_replacement(
        actor,
        replacement_id,
        CommitteeReplacementRetry(version=version, mode=mode),
        context.request,
    )


def reject_replacement(
    context: FixtureContext,
    replacement_id: str,
    *,
    reason: str | None = None,
    actor_login: str = "clerkadmin",
) -> CommitteeReplacementRead:
    actor = actor_for(context, actor_login)
    with context.database.read_session() as session:
        replacement = session.get(CommitteeReplacement, replacement_id)
        if replacement is None:
            raise FixtureError("The committee replacement is missing.")
        version = replacement.version
    return context.committees.reject_replacement(
        actor,
        replacement_id,
        CommitteeReplacementReject(version=version, reason=reason),
        context.request,
    )


def add_availability(
    context: FixtureContext,
    *,
    teacher_login: str,
    reason: TeacherAvailabilityReason,
    call_code: str | None = "HV-ORD",
    capacity_factor: Decimal | None = None,
    private_note: str | None = None,
) -> Any:
    with context.database.read_session() as session:
        teacher = session.scalar(
            select(Teacher)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == _persona_email(teacher_login))
        )
    if teacher is None:
        raise FixtureError(f"Teacher {teacher_login!r} is missing.")
    term = term_by_code(context, "HV-T1")
    call = call_by_code(context, call_code) if call_code else None
    return context.people.create_teacher_availability(
        context.actor,
        TeacherAvailabilityExclusionCreate(
            teacher_id=teacher.id,
            term_id=term.id,
            defence_call_id=call.id if call is not None else None,
            reason_category=reason,
            private_note=private_note,
            capacity_factor=capacity_factor,
        ),
        context.request,
    )


def cancel_availability(context: FixtureContext, exclusion_id: str) -> Any:
    return context.people.update_teacher_availability(
        context.actor,
        exclusion_id=exclusion_id,
        changes={"status": TeacherAvailabilityStatus.CANCELLED},
        version=1,
        context=context.request,
    )


def disable_room(context: FixtureContext, code: str = "HV-R1") -> None:
    with context.database.read_session() as session:
        room = session.scalar(select(Room).where(Room.code == code))
    if room is None:
        raise FixtureError(f"Room {code!r} is missing.")
    if room.status == "ACTIVE":
        context.reference.update_room(
            context.actor,
            room_id=room.id,
            changes={"status": "DISABLED"},
            version=room.version,
            context=context.request,
        )


def set_single_slot_pattern(
    context: FixtureContext,
    *,
    call_code: str,
    day: date,
    start_time: time = time(9, 0),
    end_time: time = time(10, 0),
) -> None:
    call = call_by_code(context, call_code)
    excluded = []
    cursor = call.defence_starts_on
    while cursor <= call.defence_ends_on:
        if cursor != day:
            excluded.append(cursor)
        cursor += timedelta(days=1)
    context.reference.upsert_slot_pattern(
        context.actor,
        call_id=call.id,
        payload=DefenceSlotPatternCreate(
            start_time=start_time,
            end_time=end_time,
            slot_size_minutes=60,
            excluded_dates=excluded,
        ),
        context=context.request,
    )


def blackout_slots(
    context: FixtureContext,
    *,
    call_code: str,
    room_code: str,
    slot_ids: list[str],
    reason: str,
) -> None:
    call = call_by_code(context, call_code)
    with context.database.read_session() as session:
        room = session.scalar(select(Room).where(Room.code == room_code))
    if room is None:
        raise FixtureError(f"Room {room_code!r} is missing.")
    context.reference.create_room_blackouts(
        context.actor,
        call_id=call.id,
        payload=RoomBlackoutCreate(room_id=room.id, slot_ids=slot_ids, reason=reason),
        context=context.request,
    )


def all_slot_ids(context: FixtureContext, *, call_code: str) -> list[str]:
    call = call_by_code(context, call_code)
    with context.database.read_session() as session:
        return list(
            session.scalars(
                select(DefenceSlot.id)
                .where(DefenceSlot.call_id == call.id)
                .order_by(DefenceSlot.slot_date, DefenceSlot.start_time)
            ).all()
        )


def cancel_attempt(context: FixtureContext, attempt_id: str, *, reason: str) -> ThesisAttempt:
    service = EnrolmentService(context.database, context.settings)
    with context.database.read_session() as session:
        row = session.get(ThesisAttempt, attempt_id)
    if row is None:
        raise FixtureError("The thesis attempt does not exist.")
    if row.status == ThesisAttemptStatus.CANCELLED.value:
        return row
    service.cancel_attempt(
        context.actor,
        row.id,
        ThesisAttemptCancel(version=row.version, reason=reason),
        context.request,
    )
    with context.database.read_session() as session:
        stored = session.get(ThesisAttempt, attempt_id)
    if stored is None:
        raise FixtureError("The thesis attempt disappeared after cancellation.")
    return stored


def onboarding_student_row(
    *,
    external_reference: str,
    user_id: str,
    first_name: str,
    last_name: str,
    email: str,
    degree_code: str,
    id_card_number: str = "",
    notes: str = "",
) -> dict[str, str]:
    return {
        "template_version": "student-onboarding-v1",
        "external_reference": external_reference,
        "user_id": user_id,
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "id_card_number": id_card_number,
        "registrar_user_id": f"HV-REG-{user_id.upper()}",
        "degree_code": degree_code,
        "notes": notes,
    }


def onboarding_teacher_row(
    *,
    external_reference: str,
    user_id: str,
    first_name: str,
    last_name: str,
    email: str,
    area_codes: str = "CS",
    degree_codes: str = "GINF",
    employee_id: str = "",
    full_time: str = "YES",
) -> dict[str, str]:
    return {
        "template_version": "teacher-onboarding-v1",
        "external_reference": external_reference,
        "user_id": user_id,
        "first_name": first_name,
        "last_name": last_name,
        "email": email,
        "id_card_number": "",
        "employee_id": employee_id,
        "full_time": full_time,
        "department": "Computer Science",
        "area_codes": area_codes,
        "degree_codes": degree_codes,
        "notes": "",
    }


def upload_onboarding(
    context: FixtureContext,
    *,
    file_name: str,
    rows: list[dict[str, str]],
    student: bool = True,
    apply: bool = True,
) -> CsvImportBatch:
    template = STUDENT_ONBOARDING_TEMPLATE if student else TEACHER_ONBOARDING_TEMPLATE
    if apply:
        return apply_csv(context, file_name=file_name, template=template, rows=rows)
    return upload_csv(context, file_name=file_name, template=template, rows=rows)


def outbox_events(context: FixtureContext) -> list[OutboxEvent]:
    with context.database.read_session() as session:
        return list(
            session.scalars(
                select(OutboxEvent).order_by(OutboxEvent.created_at, OutboxEvent.id)
            ).all()
        )


def audit_actions(context: FixtureContext) -> list[str]:
    from backend.modules.audit.models import AuditEvent

    with context.database.read_session() as session:
        return list(
            session.scalars(
                select(AuditEvent.action).order_by(
                    AuditEvent.occurred_at,
                    AuditEvent.id,
                )
            ).all()
        )


def import_rows(context: FixtureContext, batch_id: str) -> list[CsvImportRow]:
    with context.database.read_session() as session:
        return list(
            session.scalars(
                select(CsvImportRow)
                .where(CsvImportRow.batch_id == batch_id)
                .order_by(CsvImportRow.row_number)
            ).all()
        )


def find_import_batch(context: FixtureContext, file_name: str) -> CsvImportBatch | None:
    with context.database.read_session() as session:
        return session.scalar(
            select(CsvImportBatch)
            .where(CsvImportBatch.file_name == file_name)
            .order_by(CsvImportBatch.created_at.desc())
            .limit(1)
        )


def ensure_scenario_not_partially_applied(title: str, existing: Thesis | None) -> None:
    if existing is None:
        return
    if existing.status != ThesisStatus.INSCRIBED.value:
        raise FixtureError(
            f"The scenario thesis {title!r} exists in state {existing.status!r}. "
            "Reset the HV stack."
        )
