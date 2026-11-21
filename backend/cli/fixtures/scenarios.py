"""Service-first human fixture scenarios."""

from __future__ import annotations

import csv
import io
from typing import Any

from sqlalchemy import select

from backend.cli.fixtures.context import FixtureContext, FixtureError, actor_for
from backend.cli.fixtures.levels import apply_levels
from backend.cli.fixtures.manifest import record_level
from backend.modules.committees.schemas import CommitteeRunCreate
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.people.models import Person, Teacher
from backend.modules.reference.models import AcademicYear, DefenceCall, Degree, KnowledgeArea
from backend.modules.registrar.models import RegistrarTask
from backend.modules.registrar.schemas import RegistrarTaskComplete
from backend.modules.registrar.templates import (
    ELIGIBILITY_TEMPLATE,
    ENROLMENT_TEMPLATE,
    CsvTemplate,
)
from backend.modules.scheduling.schemas import SchedulingRunConfirm, SchedulingRunCreate
from backend.modules.scheduling.worker import SchedulingWorker
from backend.modules.theses.models import Thesis
from backend.modules.topics.schemas import TopicCreate
from backend.shared.domain import (
    CommitteeRunScope,
    CommitteeRunTrigger,
    DefenceAppointmentState,
    RegistrarOutcome,
    RegistrarTaskType,
    SchedulingRunScope,
    SchedulingRunTrigger,
    ThesisModality,
)

ORDINARY_TITLE = "[HV ordinary-single] Single-degree thesis"


def _one(context: FixtureContext, model: type[Any], code: str) -> Any:
    with context.database.read_session() as session:
        row = session.scalar(select(model).where(model.code == code))
    if row is None:
        raise FixtureError(f"Fixture reference {code!r} is missing; apply L1 first.")
    return row


def _teacher_id(context: FixtureContext, email: str) -> str:
    with context.database.read_session() as session:
        teacher = session.scalar(
            select(Teacher)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == email)
        )
    if teacher is None:
        raise FixtureError(f"Teacher {email} is missing; apply L0 first.")
    return teacher.id


def _csv_bytes(template: CsvTemplate, values: dict[str, str]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(template.columns)
    writer.writerow([values.get(column, "") for column in template.columns])
    return buffer.getvalue().encode("utf-8")


def _apply_import(
    context: FixtureContext,
    *,
    file_name: str,
    template: CsvTemplate,
    values: dict[str, str],
) -> None:
    batch = context.imports.upload(
        context.actor,
        file_name=file_name,
        raw=_csv_bytes(template, values),
        context=context.request,
    )
    if batch.status != "APPLIED":
        applied = context.imports.apply_batch(context.actor, batch.id, context.request)
        if applied.status != "APPLIED":
            raise FixtureError(f"Import {file_name} did not apply: {applied.status}")


def _existing_scenario(context: FixtureContext) -> dict[str, str] | None:
    with context.database.read_session() as session:
        thesis = session.scalar(select(Thesis).where(Thesis.title == ORDINARY_TITLE))
        if thesis is None:
            return None
        attempt = session.scalar(select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis.id))
        if attempt is None:
            raise FixtureError(
                "The ordinary-single thesis exists without an attempt. Reset the HV stack."
            )
        from backend.modules.scheduling.models import DefenceAppointment

        appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == attempt.id,
                DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
            )
        )
        if appointment is None:
            raise FixtureError(
                "The ordinary-single scenario is partially applied. Reset the HV stack."
            )
        return {
            "scenario": "ordinary-single",
            "thesis": thesis.id,
            "attempt": attempt.id,
            "committee": appointment.committee_id,
            "run": appointment.run_id or "",
            "appointment": appointment.id,
        }


def apply_ordinary_single(context: FixtureContext) -> dict[str, str]:
    existing = _existing_scenario(context)
    if existing is not None:
        return existing

    apply_levels(context, 2)
    ginf = _one(context, Degree, "GINF")
    cs = _one(context, KnowledgeArea, "CS")
    se = _one(context, KnowledgeArea, "SE")
    year = _one(context, AcademicYear, "HV-2026-2027")
    call = _one(context, DefenceCall, "HV-ORD")
    teacher1 = actor_for(context, "teacher1")
    stud1 = actor_for(context, "stud1")

    topic = context.topics.create_topic(
        teacher1,
        TopicCreate(
            title=ORDINARY_TITLE,
            abstract="Human fixture single-degree thesis.",
            modality=ThesisModality.A,
            main_area_id=cs.id,
            secondary_area_id=se.id,
            degree_ids=[ginf.id],
            coadvisor_teacher_id=_teacher_id(context, "teacher2@example.com"),
        ),
        context.request,
    )
    context.topics.open_topic(teacher1, topic_id=topic.id, context=context.request)
    request = context.theses.create_request(
        stud1,
        topic_id=topic.id,
        context=context.request,
    )
    thesis = context.theses.accept_request(
        teacher1,
        request_id=request.id,
        context=context.request,
    )
    context.theses.accept_agreement(
        stud1,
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
    context.registrar.complete_task(
        context.actor,
        task.id,
        RegistrarTaskComplete(
            outcome=RegistrarOutcome.CONFIRMED,
            academic_year_id=year.id,
            external_reference="HV-INSC-001",
            version=task.version,
        ),
        context.request,
    )

    _apply_import(
        context,
        file_name="hv-eligibility.csv",
        template=ELIGIBILITY_TEMPLATE,
        values={
            "template_version": "eligibility-v1",
            "external_reference": "HV-EL-001",
            "academic_year_code": "HV-2026-2027",
            "term_code": "HV-T1",
            "student_registrar_user_id": "HV-REG-STUD1",
            "thesis_registrar_reference": "HV-INSC-001",
            "result": "ELIGIBLE",
            "decided_on": context.anchor.isoformat(),
        },
    )
    _apply_import(
        context,
        file_name="hv-enrolment.csv",
        template=ENROLMENT_TEMPLATE,
        values={
            "template_version": "enrolment-v1",
            "external_reference": "HV-EN-001",
            "academic_year_code": "HV-2026-2027",
            "term_code": "HV-T1",
            "call_code": "HV-ORD",
            "student_registrar_user_id": "HV-REG-STUD1",
            "thesis_registrar_reference": "HV-INSC-001",
            "enrolment_source": "ORDINARY",
            "enrolled_on": context.anchor.isoformat(),
        },
    )

    with context.database.read_session() as session:
        attempt = session.scalar(
            select(ThesisAttempt).where(
                ThesisAttempt.thesis_id == thesis.id,
                ThesisAttempt.call_id == call.id,
            )
        )
    if attempt is None:
        raise FixtureError("The ordinary-single attempt was not created.")

    committee_run = context.committees.create_run(
        context.actor,
        call.id,
        CommitteeRunCreate(scope=CommitteeRunScope.CALL, trigger=CommitteeRunTrigger.MAIN),
        context.request,
    )
    if committee_run.assigned_count != 1:
        raise FixtureError(f"The committee run did not assign the thesis: {committee_run}")
    committee = committee_run.committees[0]

    run = context.scheduling.create_run(
        context.actor,
        call.id,
        SchedulingRunCreate(scope=SchedulingRunScope.CALL, trigger=SchedulingRunTrigger.MAIN),
        context.request,
    )
    worker = SchedulingWorker(context.database, worker_id="fixture-ordinary-single")
    execution = worker.process_next()
    if execution is None or execution.status != "COMPLETED":
        raise FixtureError(f"The scheduling worker did not complete: {execution}")
    completed = context.scheduling.get_run(context.actor, run.id)
    confirmed = context.scheduling.confirm_run(
        context.actor,
        run.id,
        SchedulingRunConfirm(version=completed.version),
        context.request,
    )
    appointment = next(
        (item for item in confirmed.appointments if item.attempt_id == attempt.id),
        None,
    )
    if appointment is None or appointment.state != DefenceAppointmentState.CONFIRMED:
        raise FixtureError("The ordinary-single appointment was not confirmed.")

    ids = {
        "scenario": "ordinary-single",
        "thesis": thesis.id,
        "attempt": attempt.id,
        "committee": committee.id,
        "run": run.id,
        "appointment": appointment.id,
    }
    for level in (3, 4, 5):
        record_level(
            context.settings,
            level=level,
            anchor=context.anchor.isoformat(),
            ids=ids,
        )
    return ids


def apply_scenario(context: FixtureContext, name: str) -> dict[str, str]:
    if name == "ordinary-single":
        return apply_ordinary_single(context)
    raise FixtureError(f"Scenario {name!r} is not implemented in slice 2.")
