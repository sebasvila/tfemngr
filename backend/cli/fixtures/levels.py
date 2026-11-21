"""Service-first L0–L2 fixture levels."""

from __future__ import annotations

from datetime import date, time, timedelta

from sqlalchemy import select

from backend.cli.fixtures.context import FixtureContext, FixtureError, ensure_credentials
from backend.cli.fixtures.manifest import record_level
from backend.cli.fixtures.specs import (
    AREAS,
    BLACKOUT,
    DEGREES,
    PATTERNS,
    PERSONAS,
    ROOMS,
    AreaSpec,
    DegreeSpec,
    PersonaSpec,
    RoomSpec,
    call_specs,
    term_specs,
    year_spec,
)
from backend.modules.directory.schemas import (
    ExternalProfileInput,
    PersonCreateRequest,
    StaffProfileInput,
    StudentProfileInput,
    TeacherProfileInput,
)
from backend.modules.identity.schemas import RoleGrant
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Person, Student, Teacher
from backend.modules.people.schemas import StudentCreate, TeacherCreate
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
from backend.modules.reference.schemas import (
    AcademicYearCreate,
    DefenceCallCreate,
    DefenceSlotPatternCreate,
    DegreeCreate,
    KnowledgeAreaCreate,
    RoomBlackoutCreate,
    RoomCreate,
    TermCreate,
)
from backend.shared.domain import RecordStatus


def _find_degree(context: FixtureContext, code: str) -> Degree | None:
    with context.database.read_session() as session:
        return session.scalar(select(Degree).where(Degree.code == code))


def _find_area(context: FixtureContext, code: str) -> KnowledgeArea | None:
    with context.database.read_session() as session:
        return session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == code))


def _ensure_degree(
    context: FixtureContext,
    spec: DegreeSpec,
    degree_ids: dict[str, str],
) -> Degree:
    existing = _find_degree(context, spec.code)
    if existing is not None:
        return existing
    payload = DegreeCreate(
        code=spec.code,
        name=spec.name,
        level=spec.level,
        kind=spec.kind,
        tfe_credits=spec.tfe_credits,
        base_degree_ids=[degree_ids[code] for code in spec.base_codes],
    )
    created = context.reference.create_degree(context.actor, payload, context.request)
    result = _find_degree(context, created.code)
    if result is None:
        raise FixtureError(f"Degree {spec.code} was not created.")
    return result


def _ensure_area(context: FixtureContext, spec: AreaSpec) -> KnowledgeArea:
    existing = _find_area(context, spec.code)
    if existing is not None:
        return existing
    created = context.reference.create_knowledge_area(
        context.actor,
        KnowledgeAreaCreate(code=spec.code, name=spec.name, description=spec.description),
        context.request,
    )
    result = _find_area(context, created.code)
    if result is None:
        raise FixtureError(f"Knowledge area {spec.code} was not created.")
    return result


def _find_person(context: FixtureContext, email: str) -> Person | None:
    with context.database.read_session() as session:
        return session.scalar(select(Person).where(Person.email == email.lower()))


def _ensure_persona(
    context: FixtureContext,
    persona: PersonaSpec,
    *,
    degree_ids: dict[str, str],
    area_ids: dict[str, str],
) -> str:
    person = _find_person(context, persona.email)
    if person is None:
        if persona.login_id == "admin":
            raise FixtureError(
                "The bootstrap superuser admin@example.com is required before applying L0."
            )
        is_external = persona.external_organisation is not None
        payload = PersonCreateRequest(
            first_name=persona.first_name,
            last_name=persona.last_name,
            email=persona.email,
            id_card_number=persona.id_card_number,
            staff=StaffProfileInput() if persona.staff else None,
            teacher=(
                TeacherProfileInput(
                    full_time=persona.teacher_full_time,
                    area_ids=[area_ids[code] for code in persona.teacher_area_codes],
                    degree_ids=[degree_ids[code] for code in persona.teacher_degree_codes],
                )
                if persona.teacher_full_time is not None
                else None
            ),
            student=(
                StudentProfileInput(
                    registrar_user_id=persona.registrar_user_id,
                    degree_id=degree_ids[persona.student_degree_code],
                )
                if persona.student_degree_code is not None
                else None
            ),
            external=(
                ExternalProfileInput(organisation=persona.external_organisation)
                if persona.external_organisation is not None
                else None
            ),
            access_roles=[]
            if is_external
            else [
                RoleGrant(
                    role=role.role,
                    degree_ids=[degree_ids[code] for code in role.degree_codes],
                )
                for role in persona.roles
            ],
            login_id=None if is_external else persona.login_id,
        )
        created = context.directory.create_person(context.actor, payload, context.request)
        person = _find_person(context, str(created.email))
        if person is None:
            raise FixtureError(f"Persona {persona.email} was not created.")
    else:
        is_external = persona.external_organisation is not None
        if not is_external:
            _reconcile_persona(
                context,
                persona,
                person=person,
                degree_ids=degree_ids,
                area_ids=area_ids,
            )
    if not is_external:
        ensure_credentials(context, persona)
    return person.id


def _reconcile_persona(
    context: FixtureContext,
    persona: PersonaSpec,
    *,
    person: Person,
    degree_ids: dict[str, str],
    area_ids: dict[str, str],
) -> None:
    """Bring an existing Phase 1 persona onto the P2.9 profile contract."""

    if persona.student_degree_code is not None:
        with context.database.read_session() as session:
            student = session.scalar(select(Student).where(Student.person_id == person.id))
        target_degree_id = degree_ids[persona.student_degree_code]
        if student is None:
            context.people.create_student(
                context.actor,
                StudentCreate(
                    first_name=persona.first_name,
                    last_name=persona.last_name,
                    email=persona.email,
                    registrar_user_id=persona.registrar_user_id,
                    degree_id=target_degree_id,
                ),
                context.request,
            )
        else:
            changes: dict[str, object] = {}
            if student.registrar_user_id != persona.registrar_user_id:
                changes["registrar_user_id"] = persona.registrar_user_id
            if student.degree_id != target_degree_id:
                changes["degree_id"] = target_degree_id
            if student.status != RecordStatus.ACTIVE.value:
                changes["status"] = RecordStatus.ACTIVE
            if changes:
                context.people.update_student(
                    context.actor,
                    student_id=student.id,
                    changes=changes,
                    version=student.version,
                    context=context.request,
                )

    if persona.teacher_full_time is not None:
        with context.database.read_session() as session:
            teacher = session.scalar(select(Teacher).where(Teacher.person_id == person.id))
        target_area_ids = [area_ids[code] for code in persona.teacher_area_codes]
        target_degree_ids = [degree_ids[code] for code in persona.teacher_degree_codes]
        if teacher is None:
            context.people.create_teacher(
                context.actor,
                TeacherCreate(
                    first_name=persona.first_name,
                    last_name=persona.last_name,
                    email=persona.email,
                    full_time=persona.teacher_full_time,
                    area_ids=target_area_ids,
                    degree_ids=target_degree_ids,
                ),
                context.request,
            )
        else:
            with context.database.read_session() as session:
                current_areas = people_repository.area_ids_for_teachers(session, [teacher.id]).get(
                    teacher.id, []
                )
                current_degrees = people_repository.degree_ids_for_teachers(
                    session, [teacher.id]
                ).get(teacher.id, [])
            changes = {}
            if teacher.full_time != persona.teacher_full_time:
                changes["full_time"] = persona.teacher_full_time
            if sorted(current_areas) != sorted(target_area_ids):
                changes["area_ids"] = target_area_ids
            if sorted(current_degrees) != sorted(target_degree_ids):
                changes["degree_ids"] = target_degree_ids
            if teacher.status != RecordStatus.ACTIVE.value:
                changes["status"] = RecordStatus.ACTIVE
            if changes:
                context.people.update_teacher(
                    context.actor,
                    teacher_id=teacher.id,
                    changes=changes,
                    version=teacher.version,
                    context=context.request,
                )


def apply_level_0(context: FixtureContext) -> dict[str, str]:
    ids: dict[str, str] = {}
    degree_ids: dict[str, str] = {}
    for degree_spec in DEGREES:
        degree = _ensure_degree(context, degree_spec, degree_ids)
        degree_ids[degree_spec.code] = degree.id
        ids[f"degree.{degree_spec.code}"] = degree.id
    area_ids: dict[str, str] = {}
    for area_spec in AREAS:
        area = _ensure_area(context, area_spec)
        area_ids[area_spec.code] = area.id
        ids[f"area.{area_spec.code}"] = area.id
    for persona_spec in PERSONAS:
        _ensure_persona(
            context,
            persona_spec,
            degree_ids=degree_ids,
            area_ids=area_ids,
        )
    record_level(
        context.settings,
        level=0,
        anchor=context.anchor.isoformat(),
        ids={key: value for key, value in ids.items() if key.startswith("degree.")},
    )
    return ids


def _find_year(context: FixtureContext, code: str) -> AcademicYear | None:
    with context.database.read_session() as session:
        return session.scalar(select(AcademicYear).where(AcademicYear.code == code))


def _ensure_year(context: FixtureContext, anchor: date) -> AcademicYear:
    spec = year_spec(anchor)
    existing = _find_year(context, str(spec["code"]))
    if existing is not None:
        return existing
    created = context.reference.create_academic_year(
        context.actor,
        AcademicYearCreate(**spec),  # type: ignore[arg-type]
        context.request,
    )
    result = _find_year(context, created.code)
    if result is None:
        raise FixtureError("The fixture academic year was not created.")
    return result


def _find_term(context: FixtureContext, year_id: str, code: str) -> Term | None:
    with context.database.read_session() as session:
        return session.scalar(
            select(Term).where(Term.academic_year_id == year_id, Term.code == code)
        )


def _ensure_term(context: FixtureContext, year: AcademicYear, spec: dict[str, object]) -> Term:
    existing = _find_term(context, year.id, str(spec["code"]))
    if existing is not None:
        return existing
    created = context.reference.create_term(
        context.actor,
        TermCreate.model_validate({**spec, "academic_year_id": year.id}),
        context.request,
    )
    result = _find_term(context, year.id, created.code)
    if result is None:
        raise FixtureError(f"Term {spec['code']} was not created.")
    return result


def _find_call(context: FixtureContext, term_id: str, code: str) -> DefenceCall | None:
    with context.database.read_session() as session:
        return session.scalar(
            select(DefenceCall).where(DefenceCall.term_id == term_id, DefenceCall.code == code)
        )


def _ensure_call(context: FixtureContext, term: Term, spec: dict[str, object]) -> DefenceCall:
    existing = _find_call(context, term.id, str(spec["code"]))
    if existing is not None:
        return existing
    created = context.reference.create_defence_call(
        context.actor,
        DefenceCallCreate.model_validate({**spec, "term_id": term.id}),
        context.request,
    )
    result = _find_call(context, term.id, created.code)
    if result is None:
        raise FixtureError(f"Defence call {spec['code']} was not created.")
    return result


def apply_level_1(context: FixtureContext) -> dict[str, str]:
    anchor = context.anchor
    year = _ensure_year(context, anchor)
    terms = {
        str(spec["code"]): _ensure_term(context, year, spec)
        for spec in term_specs(anchor, context.settings.timezone)
    }
    calls = {
        str(spec["code"]): _ensure_call(context, terms["HV-T1"], spec)
        for spec in call_specs(anchor, context.settings.timezone)
    }
    ids = {
        "year": year.id,
        **{f"term.{code}": term.id for code, term in terms.items()},
        **{f"call.{code}": call.id for code, call in calls.items()},
    }
    record_level(context.settings, level=1, anchor=anchor.isoformat(), ids=ids)
    return ids


def _find_room(context: FixtureContext, code: str) -> Room | None:
    with context.database.read_session() as session:
        return session.scalar(select(Room).where(Room.code == code))


def _ensure_room(context: FixtureContext, spec: RoomSpec) -> Room:
    existing = _find_room(context, spec.code)
    if existing is not None:
        return existing
    created = context.reference.create_room(
        context.actor,
        RoomCreate(
            code=spec.code,
            name=spec.name,
            concurrent_defences=spec.concurrent_defences,
            status=spec.status,
        ),
        context.request,
    )
    result = _find_room(context, created.code)
    if result is None:
        raise FixtureError(f"Room {spec.code} was not created.")
    return result


def _slot_for(
    context: FixtureContext,
    *,
    call_id: str,
    day: date,
    start_time: time,
) -> DefenceSlot | None:
    with context.database.read_session() as session:
        return session.scalar(
            select(DefenceSlot).where(
                DefenceSlot.call_id == call_id,
                DefenceSlot.slot_date == day,
                DefenceSlot.start_time == start_time,
            )
        )


def apply_level_2(context: FixtureContext) -> dict[str, str]:
    anchor = context.anchor
    rooms = {spec.code: _ensure_room(context, spec) for spec in ROOMS}
    year = _find_year(context, "HV-2026-2027")
    if year is None:
        raise FixtureError("L1 must be applied before L2.")
    term = _find_term(context, year.id, "HV-T1")
    if term is None:
        raise FixtureError("The current term is missing; apply L1 before L2.")
    calls = {code: _find_call(context, term.id, code) for code in ("HV-ORD", "HV-ADD")}
    if any(call is None for call in calls.values()):
        raise FixtureError("The fixture calls are missing; apply L1 before L2.")
    ids: dict[str, str] = {f"room.{code}": room.id for code, room in rooms.items()}
    for spec in PATTERNS:
        call = calls[spec.call_code]
        assert call is not None
        with context.database.read_session() as session:
            pattern = session.scalar(
                select(DefenceSlotPattern).where(DefenceSlotPattern.call_id == call.id)
            )
        if pattern is None:
            desired_start = anchor + timedelta(days=spec.start_date_offset)
            desired_end = anchor + timedelta(days=spec.end_date_offset)
            excluded = []
            cursor = call.defence_starts_on
            while cursor <= call.defence_ends_on:
                if cursor < desired_start or cursor > desired_end:
                    excluded.append(cursor)
                cursor += timedelta(days=1)
            excluded.extend(anchor + timedelta(days=offset) for offset in spec.excluded_offsets)
            created = context.reference.upsert_slot_pattern(
                context.actor,
                call_id=call.id,
                payload=DefenceSlotPatternCreate(
                    start_time=time(9, 0),
                    end_time=time(12, 0),
                    slot_size_minutes=60,
                    excluded_dates=excluded,
                ),
                context=context.request,
            )
            ids[f"pattern.{spec.call_code}"] = created.id
        else:
            ids[f"pattern.{spec.call_code}"] = pattern.id
    blackout_call = calls[BLACKOUT.call_code]
    assert blackout_call is not None
    blackout_day = anchor + timedelta(days=BLACKOUT.date_offset)
    slot = _slot_for(
        context,
        call_id=blackout_call.id,
        day=blackout_day,
        start_time=BLACKOUT.start_time,
    )
    if slot is None:
        raise FixtureError("The L2 blackout slot was not generated.")
    with context.database.read_session() as session:
        existing_blackout = session.scalar(
            select(RoomBlackout).where(
                RoomBlackout.room_id == rooms[BLACKOUT.room_code].id,
                RoomBlackout.call_id == blackout_call.id,
                RoomBlackout.slot_id == slot.id,
            )
        )
    if existing_blackout is None:
        context.reference.create_room_blackouts(
            context.actor,
            call_id=blackout_call.id,
            payload=RoomBlackoutCreate(
                room_id=rooms[BLACKOUT.room_code].id,
                slot_ids=[slot.id],
                reason=BLACKOUT.reason,
            ),
            context=context.request,
        )
    ids["blackout.ordinary"] = slot.id
    record_level(context.settings, level=2, anchor=anchor.isoformat(), ids=ids)
    return ids


def apply_levels(context: FixtureContext, max_level: int) -> dict[str, str]:
    if max_level not in {0, 1, 2}:
        raise FixtureError("Only levels 0–2 are implemented in the first increment.")
    ids: dict[str, str] = {}
    for level in range(0, max_level + 1):
        if level == 0:
            ids.update(apply_level_0(context))
        elif level == 1:
            ids.update(apply_level_1(context))
        elif level == 2:
            ids.update(apply_level_2(context))
    return ids
