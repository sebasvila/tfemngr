"""Volume-profile generator: representative service paths plus documented bulk inserts."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import insert, select, update
from sqlalchemy.orm import Session

from backend.cli.fixtures.context import (
    FixtureContext,
    actor_for,
    build_context,
    ensure_credentials,
)
from backend.cli.fixtures.files import synthetic_auxiliary_zip, synthetic_pdf
from backend.cli.fixtures.specs import PersonaSpec
from backend.cli.volume.manifest import (
    VolumeManifest,
    load_volume_manifest,
    save_volume_manifest,
)
from backend.cli.volume.specs import (
    AREAS,
    CONFIDENTIALITY_JUSTIFICATIONS,
    CONFIDENTIALITY_REASONS,
    DEGREES,
    EXTERNAL_NAME_OFFSET,
    ISSUE_REASONS,
    PASSWORD,
    ROOMS,
    STUDENT_NAME_OFFSET,
    TEACHER_NAME_OFFSET,
    VolumeSpec,
    call_slot_size_minutes,
    call_windows,
    confidentiality_window,
    degree_for_index,
    modality_for_index,
    offered_degrees,
    person_name,
    teacher_availability_call,
    teacher_shape,
    topic_content,
)
from backend.config import Settings
from backend.modules.committees.models import (
    Committee,
    CommitteeIssue,
    CommitteeMember,
    CommitteeReplacement,
    CommitteeRun,
)
from backend.modules.committees.policy import COMMITTEE_POLICY_VERSION
from backend.modules.committees.schemas import CommitteeRunCreate
from backend.modules.directory.schemas import (
    PersonCreateRequest,
    StaffProfileInput,
    StudentProfileInput,
    TeacherProfileInput,
)
from backend.modules.dossier.models import SubmissionAccessGrant
from backend.modules.enrolment.models import (
    EligibilityDecision,
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.models import RoleAssignment, User, UserStatus
from backend.modules.identity.passwords import hash_password
from backend.modules.identity.roles import ROLE_PROFILE_TYPE, Role
from backend.modules.identity.schemas import RoleGrant
from backend.modules.people.models import (
    ExternalPerson,
    Person,
    Staff,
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
from backend.modules.reference.schemas import (
    AcademicYearCreate,
    DefenceCallCreate,
    DefenceSlotPatternCreate,
    DegreeCreate,
    KnowledgeAreaCreate,
    RoomCreate,
    TermCreate,
)
from backend.modules.registrar.models import RegistrarEvent
from backend.modules.registrar.schemas import RegistrarEnrolmentConfirm, RegistrarTaskComplete
from backend.modules.reviews.models import (
    CheckResult,
    Evaluation,
    EvaluationScheme,
    PrivateApproverNotice,
    Rubric,
    RubricDimension,
)
from backend.modules.reviews.policy import (
    build_snapshot,
    calculate_score_hundredths,
    dump_scores,
    dump_snapshot,
)
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.scheduling.policy import SCHEDULING_POLICY_VERSION
from backend.modules.scheduling.schemas import (
    AppointmentConfirm,
    SchedulingRunCreate,
)
from backend.modules.scheduling.worker import SchedulingWorker
from backend.modules.submissions.models import FileObject, Submission, SubmissionVersion
from backend.modules.submissions.storage import LocalContentAddressedStorage
from backend.modules.theses.models import (
    Thesis,
    ThesisAgreement,
    ThesisDegree,
    ThesisSupervisor,
    TopicRequest,
)
from backend.modules.topics.models import (
    ConfidentialityRequest,
    ThesisTopic,
    ThesisTopicCoadvisor,
    ThesisTopicDegree,
    ThesisTopicExternalAdvisor,
)
from backend.platform.schema import inspect_schema
from backend.shared.domain import (
    CheckOutcome,
    CommitteeIssueStatus,
    CommitteeMemberRole,
    CommitteeReplacementMode,
    CommitteeReplacementScope,
    CommitteeReplacementStatus,
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    CommitteeStatus,
    ConfidentialityStatus,
    DefenceAppointmentSource,
    DefenceAppointmentState,
    EligibilityResult,
    EligibilitySource,
    EvaluationStatus,
    RecordStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarOutcome,
    ReviewRecordingMode,
    SchedulingRunScope,
    SchedulingRunStatus,
    SchedulingRunTrigger,
    SchedulingSolverStatus,
    SubmissionCheckType,
    SubmissionFileKind,
    SubmissionStatus,
    SubmissionVersionStatus,
    TeacherAvailabilityReason,
    TeacherAvailabilityStatus,
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisModality,
    ThesisStatus,
    ThesisSupervisorRole,
    ThesisTermOutcomeStatus,
    ThesisTopicStatus,
    TopicRequestClosedReason,
    TopicRequestStatus,
)
from backend.shared.ids import new_uuid7_str


class VolumeError(RuntimeError):
    """An expected volume fixture failure."""


@dataclass(frozen=True)
class ReferenceIds:
    year_id: str
    term_ids: dict[str, str]
    call_ids: dict[str, str]
    degree_ids: dict[str, str]
    area_ids: dict[str, str]
    room_ids: dict[str, str]
    slots_by_call: dict[str, list[str]]
    active_room_indices: tuple[int, ...]


@dataclass(frozen=True)
class PersonaAccount:
    login_id: str
    email: str
    first_name: str
    last_name: str
    locale: str
    mfa: bool
    kind: str
    role_grants: tuple[RoleGrant, ...] = ()
    staff: bool = False
    teacher_index: int | None = None
    student_index: int | None = None
    full_time: bool = True
    degree_code: str | None = None
    registrar_user_id: str | None = None
    staff_name_offset: int | None = None


def _day_at(spec: VolumeSpec, day: Any, hour: int = 9, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=UTC)


def _now(spec: VolumeSpec) -> datetime:
    return _day_at(spec, spec.anchor, 9)


def _call_enrolment_day(spec: VolumeSpec, key: str, offset_days: int) -> date:
    value = call_windows(spec)[key]["enrolment_opens_at"]
    if not isinstance(value, datetime):
        raise VolumeError(f"The {key} call has no enrolment window.")
    return value.date() + timedelta(days=offset_days)


def _call_enrolment_close_day(spec: VolumeSpec, key: str, offset_days: int) -> date:
    value = call_windows(spec)[key]["enrolment_closes_at"]
    if not isinstance(value, datetime):
        raise VolumeError(f"The {key} call has no enrolment window.")
    return value.date() + timedelta(days=offset_days)


def _person_name_for_teacher(index: int) -> tuple[str, str]:
    return person_name(TEACHER_NAME_OFFSET + index)


def _person_name_for_student(index: int) -> tuple[str, str]:
    return person_name(STUDENT_NAME_OFFSET + index)


def _person_name_for_external(index: int) -> tuple[str, str]:
    return person_name(EXTERNAL_NAME_OFFSET + index)


def _persona_accounts(spec: VolumeSpec) -> list[PersonaAccount]:
    staff_names = [person_name(240 + i) for i in range(3)]
    vice_index = spec.teachers - 2
    coord_index = spec.teachers - 1
    rep_index = spec.representative_index
    pre_index = spec.thesis_students
    vice_name = _person_name_for_teacher(vice_index)
    coord_name = _person_name_for_teacher(coord_index)
    teacher0_name = _person_name_for_teacher(0)
    teacher1_name = _person_name_for_teacher(1)
    stud1_name = _person_name_for_student(rep_index)
    stud2_name = _person_name_for_student(pre_index)
    stud3_index = spec.thesis_students + 32 * spec.scale
    stud3_name = _person_name_for_student(stud3_index)
    return [
        PersonaAccount(
            "volclerkadmin",
            "vol.clerkadmin@example.com",
            *staff_names[1],
            locale="en",
            mfa=True,
            kind="staff",
            staff=True,
            role_grants=(RoleGrant(role=Role.CLERK_ADMIN),),
            staff_name_offset=241,
        ),
        PersonaAccount(
            "volclerk",
            "vol.clerk@example.com",
            *staff_names[2],
            locale="ca",
            mfa=False,
            kind="staff",
            staff=True,
            staff_name_offset=242,
        ),
        PersonaAccount(
            "volvice",
            "vol.vice@example.com",
            *vice_name,
            locale="ca",
            mfa=False,
            kind="teacher",
            teacher_index=vice_index,
            full_time=False,
            role_grants=(RoleGrant(role=Role.VICEDEAN),),
        ),
        PersonaAccount(
            "volcoord",
            "vol.coord@example.com",
            *coord_name,
            locale="en",
            mfa=False,
            kind="teacher",
            teacher_index=coord_index,
            full_time=False,
            role_grants=(RoleGrant(role=Role.DEGREE_COORDINATOR),),
        ),
        PersonaAccount(
            "volteacher",
            "vol.teacher@example.com",
            *teacher0_name,
            locale="ca",
            mfa=False,
            kind="teacher",
            teacher_index=0,
            full_time=True,
        ),
        PersonaAccount(
            "volteacher2",
            "vol.teacher2@example.com",
            *teacher1_name,
            locale="en",
            mfa=False,
            kind="teacher",
            teacher_index=1,
            full_time=True,
        ),
        PersonaAccount(
            "volstud1",
            "vol.student@example.com",
            *stud1_name,
            locale="ca",
            mfa=False,
            kind="student",
            student_index=rep_index,
            degree_code="GINF",
            registrar_user_id=f"VOL-REG-S{rep_index + 1:05d}",
        ),
        PersonaAccount(
            "volstud2",
            "vol.student2@example.com",
            *stud2_name,
            locale="en",
            mfa=False,
            kind="student",
            student_index=pre_index,
            degree_code="GINF",
            registrar_user_id=f"VOL-REG-S{pre_index + 1:05d}",
        ),
        PersonaAccount(
            "volstud3",
            "vol.student3@example.com",
            *stud3_name,
            locale="ca",
            mfa=False,
            kind="student",
            student_index=stud3_index,
            degree_code=_student_degree(spec, stud3_index).code,
            registrar_user_id=f"VOL-REG-S{stud3_index + 1:05d}",
        ),
        PersonaAccount(
            "voladmin",
            "vol.admin@example.com",
            *staff_names[0],
            locale="ca",
            mfa=True,
            kind="admin",
            staff=True,
            staff_name_offset=240,
        ),
    ]


def _volume_thesis_degree(spec: VolumeSpec, index: int) -> Any:
    if index == spec.representative_index:
        return next(degree for degree in DEGREES if degree.code == "GINF")
    return degree_for_index(index)


def _pre_student_degree(spec: VolumeSpec, index: int) -> Any:
    ginf_pre = min(spec.pre_students, 12 * spec.scale)
    gtic_pre = min(max(0, spec.pre_students - ginf_pre), 6 * spec.scale)
    if index < ginf_pre:
        return next(degree for degree in DEGREES if degree.code == "GINF")
    if index < ginf_pre + gtic_pre:
        return next(degree for degree in DEGREES if degree.code == "GTIC")
    return degree_for_index(spec.thesis_students + index)


def _student_degree(spec: VolumeSpec, global_index: int) -> Any:
    if global_index < spec.thesis_students:
        return _volume_thesis_degree(spec, global_index)
    return _pre_student_degree(spec, global_index - spec.thesis_students)


def _open_topic_degree(spec: VolumeSpec, index: int) -> Any:
    if index < spec.pre_students:
        return _pre_student_degree(spec, index)
    return degree_for_index(spec.thesis_students + index)


def _create_admin(database: Any, settings: Settings, spec: VolumeSpec) -> str:
    from backend.modules.identity.mfa import new_mfa_secret
    from backend.platform.crypto import encrypt_text

    account = next(item for item in _persona_accounts(spec) if item.login_id == "voladmin")
    now = _now(spec)
    with database.write_session() as session:
        existing = session.scalar(select(Person).where(Person.email == account.email))
        if existing is not None:
            raise VolumeError(
                "The volume database already contains volume records; "
                "run `make volume-up` to reset the disposable volume stack."
            )
        person = Person(
            id=new_uuid7_str(),
            first_name=account.first_name,
            last_name=account.last_name,
            email=account.email,
            version=1,
            created_at=now,
            updated_at=now,
        )
        session.add(person)
        session.flush()
        session.add(
            Staff(
                id=new_uuid7_str(),
                person_id=person.id,
                position="Administració de sistemes",
                organisational_unit="Serveis informàtics",
                employee_id="VOL-EMP-A001",
                status=RecordStatus.ACTIVE.value,
                version=1,
                created_at=now,
                updated_at=now,
            )
        )
        user = User(
            id=new_uuid7_str(),
            person_id=person.id,
            login_id=account.login_id,
            locale=account.locale,
            status=UserStatus.ACTIVE.value,
            password_hash=hash_password(PASSWORD),
            password_updated_at=now,
            must_change_password=False,
            mfa_enabled=True,
            mfa_required=True,
            mfa_secret_encrypted=encrypt_text(
                new_mfa_secret(),
                secret_key=settings.secret_key.get_secret_value(),
            ),
            mfa_confirmed_at=now,
            failed_login_count=0,
            version=1,
            created_at=now,
            updated_at=now,
        )
        session.add(user)
        session.flush()
        session.add(
            RoleAssignment(
                id=new_uuid7_str(),
                user_id=user.id,
                profile_type=ROLE_PROFILE_TYPE[Role.SUPERUSER],
                role=Role.SUPERUSER.value,
                granted_by_id=user.id,
                granted_at=now,
            )
        )
        return person.id


def _find_user_by_login(database: Any, login_id: str) -> tuple[str, str]:
    with database.read_session() as session:
        user = identity_repository.get_user_by_login_id(session, login_id)
        if user is None:
            raise VolumeError(f"Volume persona account {login_id!r} is missing.")
        return user.id, user.person_id


def _create_persona_accounts(
    context: FixtureContext,
    database: Any,
    spec: VolumeSpec,
    reference: ReferenceIds,
) -> dict[str, tuple[str, str]]:
    """Create walk personas through DirectoryService, then repair dev credentials."""

    accounts = _persona_accounts(spec)
    result: dict[str, tuple[str, str]] = {}
    admin = next(item for item in accounts if item.login_id == "voladmin")
    result[admin.login_id] = _find_user_by_login(database, admin.login_id)
    ensure_credentials(
        context,
        PersonaSpec(
            admin.login_id,
            admin.email,
            admin.first_name,
            admin.last_name,
            locale=admin.locale,
            staff=True,
            roles=(),
            mfa=admin.mfa,
        ),
    )
    for account in accounts:
        if account.login_id == "voladmin":
            continue
        grants: list[RoleGrant] = []
        for grant in account.role_grants:
            if grant.role is Role.DEGREE_COORDINATOR:
                grants.append(RoleGrant(role=grant.role, degree_ids=[reference.degree_ids["GINF"]]))
            else:
                grants.append(grant)
        if account.kind == "staff":
            payload = PersonCreateRequest(
                first_name=account.first_name,
                last_name=account.last_name,
                email=account.email,
                staff=StaffProfileInput(
                    position=(
                        "Suport acadèmic" if account.login_id == "volclerk" else "Cap de secretaria"
                    ),
                    organisational_unit="Secretaria acadèmica",
                    employee_id=f"VOL-EMP-{account.login_id[-3:].upper()}",
                ),
                teacher=None,
                student=None,
                external=None,
                access_roles=grants,
                login_id=account.login_id,
            )
        elif account.kind == "teacher":
            assert account.teacher_index is not None
            areas, degrees, full_time, _factor = teacher_shape(account.teacher_index, spec.teachers)
            payload = PersonCreateRequest(
                first_name=account.first_name,
                last_name=account.last_name,
                email=account.email,
                staff=None,
                teacher=TeacherProfileInput(
                    department="Departament d'Informàtica",
                    employee_id=f"VOL-EMP-T{account.teacher_index + 1:04d}",
                    full_time=full_time,
                    area_ids=[reference.area_ids[AREAS[idx].code] for idx in areas],
                    degree_ids=[reference.degree_ids[code] for code in degrees],
                ),
                student=None,
                external=None,
                access_roles=grants,
                login_id=account.login_id,
            )
        elif account.kind == "student":
            assert account.student_index is not None
            assert account.degree_code is not None
            payload = PersonCreateRequest(
                first_name=account.first_name,
                last_name=account.last_name,
                email=account.email,
                id_card_number=f"VOL-ID-{account.student_index + 1:05d}",
                staff=None,
                teacher=None,
                student=StudentProfileInput(
                    registrar_user_id=account.registrar_user_id,
                    degree_id=reference.degree_ids[account.degree_code],
                ),
                external=None,
                access_roles=[],
                login_id=account.login_id,
            )
        else:
            raise VolumeError(f"Unsupported persona kind {account.kind!r}")
        created = context.directory.create_person(context.actor, payload, context.request)
        ensure_credentials(
            context,
            PersonaSpec(
                account.login_id,
                account.email,
                account.first_name,
                account.last_name,
                locale=account.locale,
                staff=account.kind == "staff",
                teacher_full_time=account.full_time if account.kind == "teacher" else None,
                student_degree_code=account.degree_code if account.kind == "student" else None,
                mfa=account.mfa,
            ),
        )
        result[account.login_id] = _find_user_by_login(database, account.login_id)
        del created
    return result


def _ensure_reference(context: FixtureContext, spec: VolumeSpec) -> ReferenceIds:
    with context.database.read_session() as session:
        year = session.scalar(select(AcademicYear).where(AcademicYear.code == spec.year_code))
    if year is None:
        year_read = context.reference.create_academic_year(
            context.actor,
            AcademicYearCreate(
                code=spec.year_code,
                name=spec.year_name,
                starts_on=spec.year_start,
                ends_on=spec.year_end,
            ),
            context.request,
        )
        year_id = year_read.id
    else:
        year_id = year.id

    # Degrees must exist before DDST base links.
    degree_ids: dict[str, str] = {}
    for degree_spec in DEGREES:
        with context.database.read_session() as session:
            existing = session.scalar(select(Degree).where(Degree.code == degree_spec.code))
        if existing is None:
            created = context.reference.create_degree(
                context.actor,
                DegreeCreate(
                    code=degree_spec.code,
                    name=degree_spec.name,
                    level=degree_spec.level,
                    kind=degree_spec.kind,
                    tfe_credits=degree_spec.tfe_credits,
                    base_degree_ids=[degree_ids[code] for code in degree_spec.base_codes],
                ),
                context.request,
            )
            degree_ids[degree_spec.code] = created.id
        else:
            degree_ids[degree_spec.code] = existing.id

    area_ids: dict[str, str] = {}
    for area_spec in AREAS:
        with context.database.read_session() as session:
            existing_area = session.scalar(
                select(KnowledgeArea).where(KnowledgeArea.code == area_spec.code)
            )
        if existing_area is None:
            created_area = context.reference.create_knowledge_area(
                context.actor,
                KnowledgeAreaCreate(
                    code=area_spec.code,
                    name=area_spec.name,
                    description=area_spec.description,
                ),
                context.request,
            )
            area_ids[area_spec.code] = created_area.id
        else:
            area_ids[area_spec.code] = existing_area.id

    tz = spec.timezone

    def local_at(day: Any, hour: int, minute: int) -> datetime:
        return datetime.combine(day, time(hour, minute), tzinfo=tz)

    term_specs = (
        {
            "code": "T1",
            "name": "Primer període acadèmic",
            "sequence": 1,
            "starts_on": spec.t1_start,
            "ends_on": spec.t1_end,
            "inscription_deadline": local_at(date(spec.start_year, 10, 15), 23, 59),
            "enrolment_opens_at": local_at(spec.t1_start, 8, 0),
            "enrolment_closes_at": local_at(date(spec.start_year, 9, 30), 23, 59),
        },
        {
            "code": "T2",
            "name": "Segon període acadèmic",
            "sequence": 2,
            "starts_on": spec.t2_start,
            "ends_on": spec.t2_end,
            "inscription_deadline": local_at(date(spec.start_year + 1, 3, 1), 23, 59),
            "enrolment_opens_at": local_at(spec.t2_start, 8, 0),
            "enrolment_closes_at": local_at(date(spec.start_year + 1, 2, 28), 23, 59),
        },
    )
    term_ids: dict[str, str] = {}
    for term_spec in term_specs:
        with context.database.read_session() as session:
            existing_term = session.scalar(
                select(Term).where(
                    Term.academic_year_id == year_id,
                    Term.code == term_spec["code"],
                )
            )
        if existing_term is None:
            created_term = context.reference.create_term(
                context.actor,
                TermCreate.model_validate({**term_spec, "academic_year_id": year_id}),
                context.request,
            )
            term_ids[str(term_spec["code"])] = created_term.id
        else:
            term_ids[str(term_spec["code"])] = existing_term.id

    call_ids: dict[str, str] = {}
    call_meta = call_windows(spec)
    for key, values in call_meta.items():
        term_code = str(values["term"])
        payload_values = {k: v for k, v in values.items() if k != "term"}
        with context.database.read_session() as session:
            existing_call = session.scalar(
                select(DefenceCall).where(
                    DefenceCall.term_id == term_ids[term_code],
                    DefenceCall.code == str(payload_values["code"]),
                )
            )
        if existing_call is None:
            created_call = context.reference.create_defence_call(
                context.actor,
                DefenceCallCreate.model_validate(
                    {**payload_values, "term_id": term_ids[term_code]}
                ),
                context.request,
            )
            call_ids[key] = created_call.id
        else:
            call_ids[key] = existing_call.id

    room_ids: dict[str, str] = {}
    for room_spec in ROOMS:
        with context.database.read_session() as session:
            existing_room = session.scalar(select(Room).where(Room.code == room_spec.code))
        if existing_room is None:
            created_room = context.reference.create_room(
                context.actor,
                RoomCreate(
                    code=room_spec.code,
                    name=room_spec.name,
                    concurrent_defences=room_spec.concurrent_defences,
                    status=room_spec.status,
                ),
                context.request,
            )
            room_ids[room_spec.code] = created_room.id
        else:
            room_ids[room_spec.code] = existing_room.id

    for key, _values in call_meta.items():
        call_id = call_ids[key]
        with context.database.read_session() as session:
            promise = session.scalar(
                select(DefenceSlotPattern).where(DefenceSlotPattern.call_id == call_id)
            )
        if promise is None:
            context.reference.upsert_slot_pattern(
                context.actor,
                call_id=call_id,
                payload=DefenceSlotPatternCreate(
                    start_time=time(9, 0),
                    end_time=time(18, 0),
                    slot_size_minutes=call_slot_size_minutes(spec),
                    excluded_dates=[],
                ),
                context=context.request,
            )

    slots_by_call: dict[str, list[str]] = {}
    with context.database.read_session() as session:
        for key, call_id in call_ids.items():
            slots = list(
                session.scalars(
                    select(DefenceSlot)
                    .where(DefenceSlot.call_id == call_id)
                    .order_by(DefenceSlot.slot_date, DefenceSlot.start_time)
                ).all()
            )
            slots_by_call[key] = [slot.id for slot in slots]
    active_room_indices = tuple(
        index for index, room in enumerate(ROOMS) if room.status is RecordStatus.ACTIVE
    )
    return ReferenceIds(
        year_id=year_id,
        term_ids=term_ids,
        call_ids=call_ids,
        degree_ids=degree_ids,
        area_ids=area_ids,
        room_ids=room_ids,
        slots_by_call=slots_by_call,
        active_room_indices=active_room_indices,
    )


def _bulk_insert(session: Session, model: Any, rows: list[dict[str, Any]]) -> None:
    if rows:
        session.execute(insert(model), rows)


def _teacher_area_sets(spec: VolumeSpec) -> dict[int, set[int]]:
    result: dict[int, set[int]] = {}
    for index in range(spec.teachers):
        areas, _degrees, _full_time, _factor = teacher_shape(index, spec.teachers)
        result[index] = set(areas)
    return result


def _teacher_degree_sets(spec: VolumeSpec) -> dict[int, set[str]]:
    result: dict[int, set[str]] = {}
    for index in range(spec.teachers):
        _areas, degrees, _full_time, _factor = teacher_shape(index, spec.teachers)
        result[index] = set(degrees)
    return result


def _choose_owner(
    spec: VolumeSpec,
    degree: Any,
    main_area: int,
    ordinal: int,
    teacher_areas: dict[int, set[int]],
    teacher_degrees: dict[int, set[str]],
    *,
    preferred: tuple[int, ...] = (),
) -> int:
    area_set = {main_area}
    candidates: list[int] = []
    for teacher_index in range(spec.teachers):
        if teacher_index >= spec.teachers - 2:
            continue
        if not teacher_areas[teacher_index].intersection(area_set):
            continue
        if degree.code == "DDST":
            if not teacher_degrees[teacher_index].intersection({"GINF", "GTIC", "DDST"}):
                continue
        elif degree.code not in teacher_degrees[teacher_index]:
            continue
        candidates.append(teacher_index)
    if not candidates:
        candidates = [i for i in range(spec.teachers) if i < spec.teachers - 2]
    for preferred_index in preferred:
        if preferred_index in candidates:
            return preferred_index
    return candidates[ordinal % len(candidates)]


def _choose_committee(
    spec: VolumeSpec,
    thesis_index: int,
    degree: Any,
    main_area: int,
    secondary_area: int,
    supervisors: set[int],
    call_key: str,
    teacher_areas: dict[int, set[int]],
    teacher_degrees: dict[int, set[str]],
    teacher_full_time: dict[int, bool],
) -> tuple[int, int, int, str]:
    shared = {main_area, secondary_area}
    master = degree.level.value == "MASTER"

    def available(teacher_index: int) -> bool:
        if teacher_index in supervisors:
            return False
        if not teacher_full_time.get(teacher_index, False):
            return False
        block = teacher_index % 60
        return not (call_key == "t2" and block in (7, 55))

    def degree_ok(teacher_index: int) -> bool:
        degrees = teacher_degrees[teacher_index]
        if degree.code == "DDST":
            return bool(degrees.intersection({"GINF", "GTIC", "DDST"}))
        return degree.code in degrees

    base_pool = [
        teacher_index
        for teacher_index in range(spec.teachers)
        if available(teacher_index) and degree_ok(teacher_index)
    ]
    if len(base_pool) < 3:
        base_pool = [
            teacher_index for teacher_index in range(spec.teachers) if available(teacher_index)
        ]

    def sorted_by_offset(pool: list[int], offset: int) -> list[int]:
        ordered = sorted(pool)
        if not ordered:
            return []
        shift = (thesis_index + offset) % len(ordered)
        return ordered[shift:] + ordered[:shift]

    president_pool = [
        teacher_index for teacher_index in base_pool if main_area in teacher_areas[teacher_index]
    ]
    if not president_pool:
        president_pool = [
            teacher_index
            for teacher_index in base_pool
            if teacher_areas[teacher_index].intersection(shared)
        ]
    if not president_pool:
        president_pool = list(base_pool)
    president = sorted_by_offset(president_pool, 0)[0]

    vocal_pool = [
        teacher_index
        for teacher_index in base_pool
        if teacher_index != president and teacher_areas[teacher_index].intersection(shared)
    ]
    if not vocal_pool:
        vocal_pool = [teacher_index for teacher_index in base_pool if teacher_index != president]
    # Prefer a vocal who covers the secondary area when one exists.
    secondary_pool = [
        teacher_index
        for teacher_index in vocal_pool
        if secondary_area in teacher_areas[teacher_index]
    ]
    first_vocal = sorted_by_offset(secondary_pool or vocal_pool, 1)[0]

    if master:
        second_pool = [
            teacher_index
            for teacher_index in base_pool
            if teacher_index not in {president, first_vocal}
            and teacher_areas[teacher_index].intersection(shared)
        ]
    else:
        second_pool = [
            teacher_index
            for teacher_index in base_pool
            if teacher_index not in {president, first_vocal}
            and not teacher_areas[teacher_index].intersection(shared)
        ]
    if not second_pool:
        second_pool = [
            teacher_index
            for teacher_index in base_pool
            if teacher_index not in {president, first_vocal}
        ]
    second_vocal = sorted_by_offset(second_pool, 2)[0]
    return president, first_vocal, second_vocal, str(degree.level.value)


def _representative_workflow(
    context: FixtureContext,
    spec: VolumeSpec,
    reference: ReferenceIds,
    *,
    thesis_index: int,
) -> dict[str, str]:
    """Build one end-to-end thesis through the real services, not bulk inserts."""

    owner = actor_for(context, "volteacher")
    student = actor_for(context, "volstud1")
    degree = _volume_thesis_degree(spec, thesis_index)
    title, abstract = topic_content(thesis_index)
    main_area = AREAS[0]
    secondary_area = AREAS[3]

    from backend.modules.topics.schemas import TopicCreate

    with context.database.read_session() as session:
        from backend.modules.topics.models import ThesisTopic

        topic = session.scalar(select(ThesisTopic).where(ThesisTopic.title == title))
    if topic is None:
        topic_read = context.topics.create_topic(
            owner,
            TopicCreate(
                title=title,
                abstract=abstract,
                modality=ThesisModality.A,
                main_area_id=reference.area_ids[main_area.code],
                secondary_area_id=reference.area_ids[secondary_area.code],
                degree_ids=[reference.degree_ids[degree.code]],
            ),
            context.request,
        )
        context.topics.open_topic(owner, topic_id=topic_read.id, context=context.request)
        request_read = context.theses.create_request(
            student,
            topic_id=topic_read.id,
            context=context.request,
        )
        thesis_read = context.theses.accept_request(
            owner,
            request_id=request_read.id,
            context=context.request,
        )
        context.theses.accept_agreement(
            student,
            thesis_id=thesis_read.id,
            context=context.request,
        )
        with context.database.read_session() as session:
            from backend.modules.registrar.models import RegistrarTask

            task = session.scalar(
                select(RegistrarTask).where(
                    RegistrarTask.thesis_id == thesis_read.id,
                    RegistrarTask.task_type == "THESIS_INSCRIPTION",
                )
            )
        if task is None:
            raise VolumeError("The representative inscription task was not created.")
        context.registrar.complete_task(
            context.actor,
            task.id,
            RegistrarTaskComplete(
                outcome=RegistrarOutcome.CONFIRMED,
                academic_year_id=reference.year_id,
                external_reference=f"VOL-REP-{thesis_index + 1:05d}",
                notes="Representative volume thesis inscribed through the service path.",
                version=task.version,
            ),
            context.request,
        )
        with context.database.read_session() as session:
            stored_thesis = session.get(Thesis, thesis_read.id)
            if stored_thesis is None:
                raise VolumeError("The representative thesis disappeared.")
        thesis_id = stored_thesis.id
        topic_id = stored_thesis.source_topic_id
    else:
        with context.database.read_session() as session:
            stored_thesis = session.scalar(select(Thesis).where(Thesis.source_topic_id == topic.id))
        if stored_thesis is None:
            raise VolumeError("The representative topic exists without its thesis.")
        thesis_id = stored_thesis.id
        topic_id = topic.id

    with context.database.read_session() as session:
        existing_attempt = session.scalar(
            select(ThesisAttempt).where(
                ThesisAttempt.thesis_id == thesis_id,
                ThesisAttempt.call_id == reference.call_ids["t1"],
            )
        )
    if existing_attempt is None:
        term_id = reference.term_ids["T1"]
        enrolled_on = _call_enrolment_close_day(spec, "t1", 3)
        from backend.modules.enrolment.service import EnrolmentService

        enrolment = EnrolmentService(context.database, context.settings)
        attempt_read = enrolment.confirm_enrolment(
            context.actor,
            thesis_id=thesis_id,
            payload=RegistrarEnrolmentConfirm(
                term_id=term_id,
                call_id=reference.call_ids["t1"],
                enrolment_source=ThesisAttemptEnrolmentSource.LATE_ORDINARY,
                enrolled_on=enrolled_on,
                external_reference=f"VOL-REP-EN-{thesis_index + 1:05d}",
                late_reason="Matrícula tardana de referència per canvi de tema autoritzat.",
                grant_eligibility=True,
                correction_reason="Representative volume fixture path.",
            ),
            context=context.request,
        )
        attempt_id = attempt_read.id
    else:
        attempt_id = existing_attempt.id

    with context.database.read_session() as session:
        active_committee = session.scalar(
            select(Committee).where(
                Committee.attempt_id == attempt_id,
                Committee.status == CommitteeStatus.ACTIVE.value,
            )
        )
    committee_run_id = ""
    if active_committee is None:
        run = context.committees.create_run(
            context.actor,
            reference.call_ids["t1"],
            CommitteeRunCreate(
                scope=CommitteeRunScope.SINGLE_ATTEMPT,
                trigger=CommitteeRunTrigger.LATE_ENROLMENT,
                attempt_id=attempt_id,
            ),
            context.request,
        )
        committee_run_id = run.id
        with context.database.read_session() as session:
            active_committee = session.scalar(
                select(Committee).where(
                    Committee.attempt_id == attempt_id,
                    Committee.status == CommitteeStatus.ACTIVE.value,
                )
            )
        if active_committee is None:
            diagnostics = [item.model_dump() for item in run.diagnostics]
            raise VolumeError(
                "The representative committee was not created: "
                f"status={run.status.value}, diagnostics={diagnostics}"
            )
    else:
        with context.database.read_session() as session:
            existing_run = session.scalar(
                select(CommitteeRun).where(CommitteeRun.id == active_committee.run_id)
            )
        committee_run_id = active_committee.run_id if existing_run else ""
    committee_id = active_committee.id

    with context.database.read_session() as session:
        active_appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == attempt_id,
                DefenceAppointment.state.in_(
                    (
                        DefenceAppointmentState.PROVISIONAL.value,
                        DefenceAppointmentState.CONFIRMED.value,
                    )
                ),
            )
        )
    scheduling_run_id = ""
    if active_appointment is None:
        scheduling_run_read = context.scheduling.create_run(
            context.actor,
            reference.call_ids["t1"],
            SchedulingRunCreate(
                scope=SchedulingRunScope.SINGLE_ATTEMPT,
                trigger=SchedulingRunTrigger.LATE_ENROLMENT,
                attempt_id=attempt_id,
            ),
            context.request,
        )
        scheduling_run_id = scheduling_run_read.id
        worker = SchedulingWorker(
            context.database,
            worker_id=f"volume-rep-{spec.seed}",
            timezone=context.settings.timezone,
        )
        for _ in range(6):
            if worker.process_next() is None:
                break
        with context.database.read_session() as session:
            completed_run = session.get(SchedulingRun, scheduling_run_id)
        if completed_run is None or completed_run.status != SchedulingRunStatus.COMPLETED.value:
            raise VolumeError("The representative scheduling run did not complete.")
        with context.database.read_session() as session:
            active_appointment = session.scalar(
                select(DefenceAppointment).where(
                    DefenceAppointment.attempt_id == attempt_id,
                    DefenceAppointment.state.in_(
                        (
                            DefenceAppointmentState.PROVISIONAL.value,
                            DefenceAppointmentState.CONFIRMED.value,
                        )
                    ),
                )
            )
        if active_appointment is None:
            raise VolumeError("The representative appointment was not created.")
    else:
        scheduling_run_id = active_appointment.run_id or ""

    if active_appointment.state == DefenceAppointmentState.PROVISIONAL.value:
        clerk = actor_for(context, "volclerk")
        context.scheduling.confirm_appointment(
            clerk,
            active_appointment.id,
            AppointmentConfirm(version=active_appointment.version),
            context.request,
        )
    with context.database.read_session() as session:
        active_appointment = session.scalar(
            select(DefenceAppointment).where(
                DefenceAppointment.attempt_id == attempt_id,
                DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
            )
        )
    if active_appointment is None:
        raise VolumeError("The representative appointment was not confirmed.")

    with context.database.read_session() as session:
        thesis = session.get(Thesis, thesis_id)
        student_row = session.get(Student, thesis.student_id) if thesis is not None else None
        teacher_row = session.scalar(
            select(Teacher)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == "vol.teacher@example.com")
        )
    return {
        "thesis_id": thesis_id,
        "topic_id": topic_id,
        "attempt_id": attempt_id,
        "student_id": student_row.id if student_row is not None else "",
        "teacher_id": teacher_row.id if teacher_row is not None else "",
        "committee_id": committee_id,
        "committee_run_id": committee_run_id,
        "scheduling_run_id": scheduling_run_id,
        "appointment_id": active_appointment.id,
        "registrar_reference": f"VOL-REP-{thesis_index + 1:05d}",
    }


@dataclass(frozen=True)
class PeopleIds:
    teacher_ids: dict[int, str]
    student_ids: dict[int, str]
    external_ids: dict[int, str]


def _insert_bulk_people(
    database: Any,
    spec: VolumeSpec,
    reference: ReferenceIds,
    persona_accounts: dict[str, tuple[str, str]],
    now: datetime,
) -> PeopleIds:
    """Create profile-only volume people and external advisors in one bulk pass."""

    admin_user_id = persona_accounts["voladmin"][0]
    accounts = _persona_accounts(spec)
    persona_teacher_by_index = {
        account.teacher_index: account for account in accounts if account.teacher_index is not None
    }
    persona_student_by_index = {
        account.student_index: account for account in accounts if account.student_index is not None
    }
    with database.read_session() as session:
        existing_teachers = {
            person.email: teacher.id
            for teacher in session.scalars(
                select(Teacher).join(Person, Person.id == Teacher.person_id)
            ).all()
            for person in [teacher.person]
        }
        existing_students = {
            person.email: student.id
            for student in session.scalars(
                select(Student).join(Person, Person.id == Student.person_id)
            ).all()
            for person in [student.person]
        }
        existing_access = {
            row.student_id for row in session.scalars(select(StudentTopicRequestAccess)).all()
        }

    rows_person: list[dict[str, Any]] = []
    rows_teacher: list[dict[str, Any]] = []
    rows_student: list[dict[str, Any]] = []
    rows_external: list[dict[str, Any]] = []
    rows_teacher_area: list[dict[str, Any]] = []
    rows_teacher_degree: list[dict[str, Any]] = []
    rows_availability: list[dict[str, Any]] = []
    rows_access: list[dict[str, Any]] = []
    teacher_ids: dict[int, str] = {}
    student_ids: dict[int, str] = {}
    external_ids: dict[int, str] = {}

    for index in range(spec.teachers):
        persona = persona_teacher_by_index.get(index)
        if persona is not None:
            teacher_ids[index] = existing_teachers[persona.email]
            continue
        first, last = _person_name_for_teacher(index)
        person_id = new_uuid7_str()
        teacher_id = new_uuid7_str()
        teacher_ids[index] = teacher_id
        areas, degrees, full_time, _factor = teacher_shape(index, spec.teachers)
        rows_person.append(
            {
                "id": person_id,
                "first_name": first,
                "last_name": last,
                "email": f"vol.teacher.{index + 1:04d}@example.com",
                "id_card_number": None,
                "version": 1,
                "created_at": now,
                "updated_at": now,
            }
        )
        rows_teacher.append(
            {
                "id": teacher_id,
                "person_id": person_id,
                "department": "Departament d'Informàtica",
                "employee_id": f"VOL-EMP-T{index + 1:04d}",
                "full_time": full_time,
                "status": RecordStatus.ACTIVE.value,
                "version": 1,
                "created_at": now,
                "updated_at": now,
            }
        )
        for area_index in areas:
            rows_teacher_area.append(
                {
                    "id": new_uuid7_str(),
                    "teacher_id": teacher_id,
                    "area_id": reference.area_ids[AREAS[area_index].code],
                }
            )
        for code in degrees:
            rows_teacher_degree.append(
                {
                    "id": new_uuid7_str(),
                    "teacher_id": teacher_id,
                    "degree_id": reference.degree_ids[code],
                }
            )
        availability = teacher_availability_call(index)
        if availability is not None:
            factor = "0" if availability == "call" else "0.5"
            rows_availability.append(
                {
                    "id": new_uuid7_str(),
                    "teacher_id": teacher_id,
                    "term_id": reference.term_ids["T2"],
                    "defence_call_id": (
                        reference.call_ids["t2"] if availability == "call" else None
                    ),
                    "reason_category": (
                        TeacherAvailabilityReason.LEAVE.value
                        if factor == "0"
                        else TeacherAvailabilityReason.REDUCED_LOAD.value
                    ),
                    "private_note": (
                        "Disponibilitat reduïda durant el segon període."
                        if factor == "0.5"
                        else "Exclusió temporal de la convocatòria per motius personals."
                    ),
                    "capacity_factor": Decimal(factor),
                    "status": TeacherAvailabilityStatus.ACTIVE.value,
                    "created_by": admin_user_id,
                    "approved_by": admin_user_id,
                    "version": 1,
                    "created_at": now,
                    "updated_at": now,
                }
            )

    for index in range(spec.students):
        persona = persona_student_by_index.get(index)
        if persona is not None:
            student_id = existing_students[persona.email]
            student_ids[index] = student_id
            if student_id not in existing_access:
                rows_access.append(
                    {
                        "id": new_uuid7_str(),
                        "student_id": student_id,
                        "status": "ALLOWED",
                        "reason": "Initial topic-request access.",
                        "effective_at": now,
                        "created_by": admin_user_id,
                        "updated_by": admin_user_id,
                        "version": 1,
                        "created_at": now,
                        "updated_at": now,
                    }
                )
            continue
        first, last = _person_name_for_student(index)
        person_id = new_uuid7_str()
        student_id = new_uuid7_str()
        student_ids[index] = student_id
        degree = _student_degree(spec, index)
        rows_person.append(
            {
                "id": person_id,
                "first_name": first,
                "last_name": last,
                "email": f"vol.student.{index + 1:05d}@example.com",
                "id_card_number": None,
                "version": 1,
                "created_at": now,
                "updated_at": now,
            }
        )
        rows_student.append(
            {
                "id": student_id,
                "person_id": person_id,
                "registrar_user_id": f"VOL-REG-S{index + 1:05d}",
                "degree_id": reference.degree_ids[degree.code],
                "status": RecordStatus.ACTIVE.value,
                "version": 1,
                "created_at": now,
                "updated_at": now,
            }
        )
        rows_access.append(
            {
                "id": new_uuid7_str(),
                "student_id": student_id,
                "status": "ALLOWED",
                "reason": "Initial topic-request access.",
                "effective_at": now,
                "created_by": admin_user_id,
                "updated_by": admin_user_id,
                "version": 1,
                "created_at": now,
                "updated_at": now,
            }
        )

    for index in range(spec.external_advisors):
        first, last = _person_name_for_external(index)
        person_id = new_uuid7_str()
        external_id = new_uuid7_str()
        external_ids[index] = external_id
        rows_person.append(
            {
                "id": person_id,
                "first_name": first,
                "last_name": last,
                "email": f"vol.external.{index + 1:04d}@example.com",
                "id_card_number": None,
                "version": 1,
                "created_at": now,
                "updated_at": now,
            }
        )
        rows_external.append(
            {
                "id": external_id,
                "person_id": person_id,
                "organisation": _organisations()[index % len(_organisations())],
                "notes": "Assessor extern de la convocatòria de defensa.",
                "status": RecordStatus.ACTIVE.value,
                "version": 1,
                "created_at": now,
                "updated_at": now,
            }
        )

    with database.write_session() as session:
        _bulk_insert(session, Person, rows_person)
        _bulk_insert(session, Teacher, rows_teacher)
        _bulk_insert(session, Student, rows_student)
        _bulk_insert(session, ExternalPerson, rows_external)
        _bulk_insert(session, TeacherArea, rows_teacher_area)
        _bulk_insert(session, TeacherDegree, rows_teacher_degree)
        _bulk_insert(session, TeacherAvailabilityExclusion, rows_availability)
        _bulk_insert(session, StudentTopicRequestAccess, rows_access)
    return PeopleIds(
        teacher_ids=teacher_ids,
        student_ids=student_ids,
        external_ids=external_ids,
    )


def _bulk_populate(
    database: Any,
    settings: Settings,
    context: FixtureContext,
    spec: VolumeSpec,
    reference: ReferenceIds,
    persona_accounts: dict[str, tuple[str, str]],
    representative: dict[str, str],
    people: PeopleIds,
) -> tuple[dict[str, int], dict[str, str]]:
    """Bulk-insert the high-volume rows under the accepted plan-amendment exception."""

    now = _now(spec)
    admin_user_id = persona_accounts["voladmin"][0]
    vice_user_id = persona_accounts["volvice"][0]
    clerk_admin_user_id = persona_accounts["volclerkadmin"][0]
    rep_index = spec.representative_index
    t1_count = spec.t1_total
    additional_count = spec.additional_theses
    late_count = spec.late_theses
    peak_start = t1_count

    with database.read_session() as session:
        rep_thesis = session.get(Thesis, representative["thesis_id"])
        rep_appointment = session.get(DefenceAppointment, representative["appointment_id"])
        if rep_thesis is None or rep_appointment is None:
            raise VolumeError("The representative workflow result is incomplete.")
        existing_slots_used = {
            row.slot_id for row in session.scalars(select(DefenceAppointment)).all()
        }
        call_rows = list(session.scalars(select(DefenceCall)).all())

    call_by_key = {
        key: next(row for row in call_rows if row.id == call_id)
        for key, call_id in reference.call_ids.items()
    }

    teacher_areas = _teacher_area_sets(spec)
    teacher_degrees = _teacher_degree_sets(spec)
    teacher_full_time = {
        index: teacher_shape(index, spec.teachers)[2] for index in range(spec.teachers)
    }
    teacher_ids = people.teacher_ids
    student_ids = people.student_ids
    external_ids = people.external_ids

    # --- topics, requests, theses, enrolment, committees, appointments ----
    rows_topic: list[dict[str, Any]] = []
    rows_topic_degree: list[dict[str, Any]] = []
    rows_topic_coadvisor: list[dict[str, Any]] = []
    rows_topic_external: list[dict[str, Any]] = []
    rows_confidentiality: list[dict[str, Any]] = []
    rows_request: list[dict[str, Any]] = []
    rows_thesis: list[dict[str, Any]] = []
    rows_thesis_degree: list[dict[str, Any]] = []
    rows_thesis_supervisor: list[dict[str, Any]] = []
    rows_agreement: list[dict[str, Any]] = []
    rows_eligibility: list[dict[str, Any]] = []
    rows_event: list[dict[str, Any]] = []
    rows_term_enrolment: list[dict[str, Any]] = []
    rows_attempt: list[dict[str, Any]] = []
    rows_outcome: list[dict[str, Any]] = []
    rows_committee_run: list[dict[str, Any]] = []
    rows_committee: list[dict[str, Any]] = []
    rows_member: list[dict[str, Any]] = []
    rows_scheduling_run: list[dict[str, Any]] = []
    rows_appointment: list[dict[str, Any]] = []
    rows_issue: list[dict[str, Any]] = []
    rows_replacement: list[dict[str, Any]] = []

    # Maps used across stages.
    assigned_topic_ids: dict[int, str] = {rep_index: representative["topic_id"]}
    open_topic_ids: dict[int, str] = {}
    draft_topic_ids: dict[int, str] = {}
    approval_topic_ids: dict[int, str] = {}
    topic_primary_degree: dict[str, Any] = {}
    owner_by_assigned: dict[int, int] = {}
    coadvisor_by_assigned: dict[int, int | None] = {}
    external_by_assigned: dict[int, int | None] = {}
    modality_by_assigned: dict[int, ThesisModality] = {}
    main_area_by_assigned: dict[int, int] = {}
    secondary_area_by_assigned: dict[int, int] = {}
    supervisors_by_assigned: dict[int, set[int]] = defaultdict(set)
    thesis_ids: dict[int, str] = {rep_index: representative["thesis_id"]}
    attempt_ids_by_thesis: dict[int, list[str]] = {}
    active_attempt_by_thesis: dict[int, str] = {}

    def add_topic(
        *,
        content_index: int,
        topic_id: str,
        owner_index: int,
        degree: Any,
        main_area_index: int,
        secondary_area_index: int,
        status: str,
        modality: ThesisModality,
        coadvisor_index: int | None,
        external_index: int | None,
        created_at: datetime,
    ) -> None:
        title, abstract = topic_content(content_index)
        rows_topic.append(
            {
                "id": topic_id,
                "owner_teacher_id": teacher_ids[owner_index],
                "title": title,
                "abstract": abstract,
                "modality": modality.value,
                "main_area_id": reference.area_ids[AREAS[main_area_index].code],
                "secondary_area_id": reference.area_ids[AREAS[secondary_area_index].code],
                "status": status,
                "last_interest_at": None,
                "version": 1,
                "created_at": created_at,
                "updated_at": created_at,
            }
        )
        for code in offered_degrees(degree):
            rows_topic_degree.append(
                {
                    "id": new_uuid7_str(),
                    "topic_id": topic_id,
                    "degree_id": reference.degree_ids[code],
                }
            )
        topic_primary_degree[topic_id] = degree
        if coadvisor_index is not None:
            rows_topic_coadvisor.append(
                {
                    "id": new_uuid7_str(),
                    "topic_id": topic_id,
                    "teacher_id": teacher_ids[coadvisor_index],
                    "external_person_id": None,
                }
            )
        if external_index is not None:
            rows_topic_external.append(
                {
                    "id": new_uuid7_str(),
                    "topic_id": topic_id,
                    "external_person_id": external_ids[external_index],
                }
            )

    # Assigned topics and theses (representative index already exists in services).
    for index in range(spec.assigned_topics):
        if index == rep_index:
            # Retrieve the deterministic topic spec for later bookkeeping.
            degree = _volume_thesis_degree(spec, index)
            main = 0
            secondary = 3
            modality_by_assigned[index] = ThesisModality.A
            main_area_by_assigned[index] = main
            secondary_area_by_assigned[index] = secondary
            owner_by_assigned[index] = 0
            coadvisor_by_assigned[index] = None
            external_by_assigned[index] = None
            supervisors_by_assigned[index] = {0}
            continue
        degree = _volume_thesis_degree(spec, index)
        topic_id = new_uuid7_str()
        assigned_topic_ids[index] = topic_id
        main = index % len(AREAS)
        secondary = (index + 3) % len(AREAS)
        owner_index = _choose_owner(
            spec,
            degree,
            main,
            index,
            teacher_areas,
            teacher_degrees,
            preferred=(0,) if index % 23 == 0 else (),
        )
        assigned_modality = modality_for_index(index)
        assigned_coadvisor: int | None = None
        assigned_external: int | None = None
        if assigned_modality is ThesisModality.B:
            assigned_external = index % max(1, spec.external_advisors)
        elif index % 4 == 0:
            candidates = [
                teacher_index
                for teacher_index in range(spec.teachers)
                if teacher_index != owner_index
                and teacher_index < spec.teachers - 2
                and (
                    teacher_degrees[teacher_index].intersection({"GINF", "GTIC", "MINF"})
                    if degree.code == "DDST"
                    else degree.code in teacher_degrees[teacher_index]
                )
            ]
            if candidates:
                assigned_coadvisor = candidates[(index // 4) % len(candidates)]
        created_at = now - timedelta(days=180 - (index % 120))
        add_topic(
            content_index=index,
            topic_id=topic_id,
            owner_index=owner_index,
            degree=degree,
            main_area_index=main,
            secondary_area_index=secondary,
            status=ThesisTopicStatus.ASSIGNED.value,
            modality=assigned_modality,
            coadvisor_index=assigned_coadvisor,
            external_index=assigned_external,
            created_at=created_at,
        )
        owner_by_assigned[index] = owner_index
        coadvisor_by_assigned[index] = assigned_coadvisor
        external_by_assigned[index] = assigned_external
        modality_by_assigned[index] = assigned_modality
        main_area_by_assigned[index] = main
        secondary_area_by_assigned[index] = secondary
        supervisors_by_assigned[index] = {owner_index}
        if assigned_coadvisor is not None:
            supervisors_by_assigned[index].add(assigned_coadvisor)

        # Thesis and snapshot rows.
        title, abstract = topic_content(index)
        thesis_id = new_uuid7_str()
        thesis_ids[index] = thesis_id
        credits = 38 if degree.code == "DDST" else (degree.tfe_credits or 12)
        registrar_reference = f"VOL-INSC-{index + 1:05d}"
        thesis_created = created_at + timedelta(days=20)
        rows_thesis.append(
            {
                "id": thesis_id,
                "student_id": student_ids[index],
                "source_topic_id": topic_id,
                "degree_id": reference.degree_ids[degree.code],
                "title": title,
                "abstract": abstract,
                "modality": assigned_modality.value,
                "main_area_id": reference.area_ids[AREAS[main].code],
                "secondary_area_id": reference.area_ids[AREAS[secondary].code],
                "credits": credits,
                "registrar_reference": registrar_reference,
                "status": ThesisStatus.INSCRIBED.value,
                "version": 1,
                "created_at": thesis_created,
                "updated_at": thesis_created,
            }
        )
        rows_thesis_degree.append(
            {
                "id": new_uuid7_str(),
                "thesis_id": thesis_id,
                "degree_id": reference.degree_ids[degree.code],
                "kind": ThesisDegreeKind.PRIMARY.value,
                "code": degree.code,
                "name": degree.name,
                "level": degree.level.value,
                "tfe_credits": credits,
            }
        )
        if assigned_modality is ThesisModality.B:
            assert assigned_external is not None
            rows_thesis_supervisor.extend(
                [
                    {
                        "id": new_uuid7_str(),
                        "thesis_id": thesis_id,
                        "role": ThesisSupervisorRole.TUTOR.value,
                        "teacher_id": teacher_ids[owner_index],
                        "external_person_id": None,
                    },
                    {
                        "id": new_uuid7_str(),
                        "thesis_id": thesis_id,
                        "role": ThesisSupervisorRole.ADVISOR.value,
                        "teacher_id": None,
                        "external_person_id": external_ids[assigned_external],
                    },
                ]
            )
        else:
            rows_thesis_supervisor.append(
                {
                    "id": new_uuid7_str(),
                    "thesis_id": thesis_id,
                    "role": ThesisSupervisorRole.ADVISOR.value,
                    "teacher_id": teacher_ids[owner_index],
                    "external_person_id": None,
                }
            )
            if assigned_coadvisor is not None:
                rows_thesis_supervisor.append(
                    {
                        "id": new_uuid7_str(),
                        "thesis_id": thesis_id,
                        "role": ThesisSupervisorRole.CO_ADVISOR.value,
                        "teacher_id": teacher_ids[assigned_coadvisor],
                        "external_person_id": None,
                    }
                )
        student_user_id = persona_accounts.get("volstud1", (None, None))[0]
        owner_user_id = next(
            (
                persona_accounts[account.login_id][0]
                for account in _persona_accounts(spec)
                if account.teacher_index == owner_index and account.login_id in persona_accounts
            ),
            None,
        )
        rows_agreement.append(
            {
                "id": new_uuid7_str(),
                "thesis_id": thesis_id,
                "student_accepted_at": thesis_created + timedelta(days=2),
                "approver_accepted_at": thesis_created,
                "student_accepted_by_user_id": (
                    student_user_id if index == rep_index and student_user_id else None
                ),
                "approver_accepted_by_user_id": owner_user_id,
                "student_accepted_thesis_version": 1,
                "approver_accepted_thesis_version": 1,
                "version": 1,
                "created_at": thesis_created,
                "updated_at": thesis_created,
            }
        )
        rows_request.append(
            {
                "id": new_uuid7_str(),
                "topic_id": topic_id,
                "student_id": student_ids[index],
                "degree_id": reference.degree_ids[degree.code],
                "status": TopicRequestStatus.ACCEPTED.value,
                "closed_reason": None,
                "version": 1,
                "created_at": thesis_created - timedelta(days=5),
                "updated_at": thesis_created,
            }
        )
        rows_eligibility.append(
            {
                "id": new_uuid7_str(),
                "thesis_id": thesis_id,
                "student_id": student_ids[index],
                "result": EligibilityResult.ELIGIBLE.value,
                "source": EligibilitySource.REGISTRAR_RESULT.value,
                "reason_code": None,
                "reason_text": None,
                "external_reference": f"VOL-ELIG-{index + 1:05d}",
                "decided_at": thesis_created + timedelta(days=1),
                "notified_at": thesis_created + timedelta(days=1),
                "event_id": None,
                "reconciliation_event_id": None,
                "superseded_by_id": None,
                "correction_reason": None,
                "student_visible": True,
                "version": 1,
                "created_at": thesis_created + timedelta(days=1),
                "updated_at": thesis_created + timedelta(days=1),
            }
        )
        inscription_event_id = new_uuid7_str()
        rows_event.append(
            {
                "id": inscription_event_id,
                "task_id": None,
                "item_id": None,
                "thesis_id": thesis_id,
                "student_id": student_ids[index],
                "teacher_id": None,
                "person_id": None,
                "event_type": RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
                "status": RegistrarEventStatus.APPLIED.value,
                "external_reference": registrar_reference,
                "academic_year_id": reference.year_id,
                "rejection_reason": None,
                "notes": "Inscripció confirmada pel servei de secretaria.",
                "dedupe_key": f"volume:inscription:{index + 1:05d}",
                "created_by_user_id": admin_user_id,
                "created_at": thesis_created + timedelta(days=1),
                "applied_at": thesis_created + timedelta(days=1),
            }
        )

    # Open topics (including the 40 pending-request cohort).
    for index in range(spec.open_topics):
        topic_id = new_uuid7_str()
        open_topic_ids[index] = topic_id
        degree = _open_topic_degree(spec, index)
        preferred: tuple[int, ...]
        if index < spec.pre_students:
            ginf_pre = min(spec.pre_students, 12 * spec.scale)
            gtic_pre = min(max(0, spec.pre_students - ginf_pre), 6 * spec.scale)
            if index < ginf_pre:
                main = 0 if index % 2 == 0 else 3
                preferred = (0,)
            elif index < ginf_pre + gtic_pre:
                main = 1
                preferred = (1,)
            else:
                main = index % len(AREAS)
                preferred = ()
        else:
            main = index % len(AREAS)
            preferred = ()
        secondary = (main + 3) % len(AREAS)
        owner_index = _choose_owner(
            spec,
            degree,
            main,
            index + spec.assigned_topics,
            teacher_areas,
            teacher_degrees,
            preferred=preferred,
        )
        open_modality = modality_for_index(spec.assigned_topics + index)
        open_coadvisor: int | None = None
        open_external: int | None = None
        if open_modality is ThesisModality.B:
            open_external = (spec.assigned_topics + index) % max(1, spec.external_advisors)
        elif (spec.assigned_topics + index) % 5 == 0:
            candidates = [
                teacher_index
                for teacher_index in range(spec.teachers)
                if teacher_index != owner_index
                and teacher_index < spec.teachers - 2
                and teacher_index != owner_index
            ]
            if candidates:
                open_coadvisor = candidates[index % len(candidates)]
        created_at = now - timedelta(days=90 - (index % 60))
        add_topic(
            content_index=spec.assigned_topics + index,
            topic_id=topic_id,
            owner_index=owner_index,
            degree=degree,
            main_area_index=main,
            secondary_area_index=secondary,
            status=ThesisTopicStatus.OPEN.value,
            modality=open_modality,
            coadvisor_index=open_coadvisor,
            external_index=open_external,
            created_at=created_at,
        )

    # Draft and confidentiality-approval topics.
    for index in range(spec.draft_topics + spec.approval_topics):
        is_approval = index >= spec.draft_topics
        if is_approval:
            approval_index = index - spec.draft_topics
            topic_id = new_uuid7_str()
            approval_topic_ids[approval_index] = topic_id
            degree = degree_for_index(spec.assigned_topics + spec.open_topics + index)
            content_index = spec.assigned_topics + spec.open_topics + index
            status = ThesisTopicStatus.CONFIDENTIALITY_APPROVAL.value
        else:
            topic_id = new_uuid7_str()
            draft_topic_ids[index] = topic_id
            degree = degree_for_index(spec.assigned_topics + spec.open_topics + index)
            content_index = spec.assigned_topics + spec.open_topics + index
            status = ThesisTopicStatus.DRAFT.value
        main = index % len(AREAS)
        secondary = (main + 3) % len(AREAS)
        owner_index = _choose_owner(
            spec,
            degree,
            main,
            index + spec.assigned_topics + spec.open_topics,
            teacher_areas,
            teacher_degrees,
        )
        draft_modality = modality_for_index(content_index)
        draft_external = (
            content_index % max(1, spec.external_advisors)
            if draft_modality is ThesisModality.B
            else None
        )
        created_at = now - timedelta(days=45 + (index % 30))
        add_topic(
            content_index=content_index,
            topic_id=topic_id,
            owner_index=owner_index,
            degree=degree,
            main_area_index=main,
            secondary_area_index=secondary,
            status=status,
            modality=draft_modality,
            coadvisor_index=None,
            external_index=draft_external,
            created_at=created_at,
        )

    # Confidentiality request rows.
    def add_confidentiality(
        topic_id: str,
        ordinal: int,
        status: ConfidentialityStatus,
        created_at: datetime,
    ) -> None:
        reason = CONFIDENTIALITY_REASONS[ordinal % len(CONFIDENTIALITY_REASONS)]
        rows_confidentiality.append(
            {
                "id": new_uuid7_str(),
                "topic_id": topic_id,
                "reason": reason.value,
                "justification": CONFIDENTIALITY_JUSTIFICATIONS[
                    ordinal % len(CONFIDENTIALITY_JUSTIFICATIONS)
                ],
                "status": status.value,
                "requested_by_user_id": None,
                "decided_by_user_id": (
                    admin_user_id
                    if status in {ConfidentialityStatus.APPROVED, ConfidentialityStatus.REJECTED}
                    else None
                ),
                "decision_note": (
                    "Sol·licitud aprovada pel vicerectorat."
                    if status is ConfidentialityStatus.APPROVED
                    else (
                        "Sol·licitud rebutjada per manca de justificació suficient."
                        if status is ConfidentialityStatus.REJECTED
                        else None
                    )
                ),
                "window_months": confidentiality_window(reason),
                "decided_at": (
                    created_at + timedelta(days=3)
                    if status in {ConfidentialityStatus.APPROVED, ConfidentialityStatus.REJECTED}
                    else None
                ),
                "version": 1,
                "created_at": created_at,
                "updated_at": created_at + timedelta(days=3),
            }
        )

    approved_assigned_indices = [
        index for index in range(spec.assigned_topics) if index != rep_index
    ]
    for ordinal, index in enumerate(
        approved_assigned_indices[: spec.approved_assigned_confidential]
    ):
        add_confidentiality(
            assigned_topic_ids[index],
            ordinal,
            ConfidentialityStatus.APPROVED,
            now - timedelta(days=60),
        )
    for ordinal in range(spec.approved_open_confidential):
        add_confidentiality(
            open_topic_ids[ordinal],
            ordinal + 7,
            ConfidentialityStatus.APPROVED,
            now - timedelta(days=40),
        )
    for ordinal in range(spec.pending_confidential):
        add_confidentiality(
            approval_topic_ids[ordinal],
            ordinal + 11,
            ConfidentialityStatus.PENDING,
            now - timedelta(days=7),
        )
    for ordinal in range(spec.rejected_confidential):
        add_confidentiality(
            draft_topic_ids[ordinal],
            ordinal + 13,
            ConfidentialityStatus.REJECTED,
            now - timedelta(days=20),
        )
    for ordinal in range(spec.withdrawn_confidential):
        add_confidentiality(
            draft_topic_ids[spec.rejected_confidential + ordinal],
            ordinal + 17,
            ConfidentialityStatus.WITHDRAWN,
            now - timedelta(days=15),
        )

    # Requests: pending for pre-thesis students, plus historical rejected/cancelled rows.
    degree_student_indices: dict[str, list[int]] = defaultdict(list)
    for student_index in range(spec.students):
        degree = _student_degree(spec, student_index)
        degree_student_indices[degree.code].append(student_index)

    def student_for_degree(code: str, ordinal: int) -> int:
        candidates = degree_student_indices.get(code) or list(range(spec.students))
        return candidates[ordinal % len(candidates)]

    for ordinal in range(spec.pending_requests):
        global_student = spec.thesis_students + ordinal
        degree = _pre_student_degree(spec, ordinal)
        rows_request.append(
            {
                "id": new_uuid7_str(),
                "topic_id": open_topic_ids[ordinal],
                "student_id": student_ids[global_student],
                "degree_id": reference.degree_ids[degree.code],
                "status": TopicRequestStatus.PENDING.value,
                "closed_reason": None,
                "version": 1,
                "created_at": now - timedelta(days=12 - (ordinal % 10)),
                "updated_at": now - timedelta(days=12 - (ordinal % 10)),
            }
        )
    open_cursor = spec.pending_requests
    for ordinal in range(spec.rejected_requests):
        topic_id = open_topic_ids[open_cursor + ordinal]
        degree = topic_primary_degree[topic_id]
        student = student_for_degree(degree.code, ordinal + 1)
        rows_request.append(
            {
                "id": new_uuid7_str(),
                "topic_id": topic_id,
                "student_id": student_ids[student],
                "degree_id": reference.degree_ids[degree.code],
                "status": TopicRequestStatus.REJECTED.value,
                "closed_reason": None,
                "version": 1,
                "created_at": now - timedelta(days=50 - (ordinal % 20)),
                "updated_at": now - timedelta(days=45 - (ordinal % 20)),
            }
        )
    for ordinal in range(spec.cancelled_assigned_requests):
        index = (ordinal * 5 + 3) % spec.assigned_topics
        if index == rep_index:
            index = (index + 1) % spec.assigned_topics
        topic_id = assigned_topic_ids[index]
        degree = topic_primary_degree[topic_id]
        student = student_for_degree(degree.code, ordinal + 2)
        rows_request.append(
            {
                "id": new_uuid7_str(),
                "topic_id": topic_id,
                "student_id": student_ids[student],
                "degree_id": reference.degree_ids[degree.code],
                "status": TopicRequestStatus.CANCELLED.value,
                "closed_reason": TopicRequestClosedReason.TOPIC_ASSIGNED_OTHER.value,
                "version": 1,
                "created_at": now - timedelta(days=70),
                "updated_at": now - timedelta(days=65),
            }
        )
    for ordinal in range(spec.cancelled_withdrawn_requests):
        topic_id = open_topic_ids[
            spec.pending_requests
            + spec.rejected_requests
            + (ordinal % max(1, spec.open_topics - spec.pending_requests - spec.rejected_requests))
        ]
        degree = topic_primary_degree[topic_id]
        student = student_for_degree(degree.code, ordinal + 4)
        rows_request.append(
            {
                "id": new_uuid7_str(),
                "topic_id": topic_id,
                "student_id": student_ids[student],
                "degree_id": reference.degree_ids[degree.code],
                "status": TopicRequestStatus.CANCELLED.value,
                "closed_reason": None,
                "version": 1,
                "created_at": now - timedelta(days=85),
                "updated_at": now - timedelta(days=80),
            }
        )

    # Enrolment attempts and term outcomes for all non-representative theses.
    t1_enrolled_on = _call_enrolment_day(spec, "t1", 5)
    t2_enrolled_on = _call_enrolment_day(spec, "t2", 5)
    add_enrolled_on = _call_enrolment_day(spec, "additional", 3)

    def add_attempt(
        *,
        thesis_index: int,
        thesis_id: str,
        student_index: int,
        term_code: str,
        call_key: str,
        status: str,
        source: ThesisAttemptEnrolmentSource,
        enrolled_on: Any,
        external_reference: str,
        late_reason: str | None = None,
        late_reference: str | None = None,
        additional_eligible_at: datetime | None = None,
        cancellation_reason: str | None = None,
    ) -> str:
        attempt_id = new_uuid7_str()
        enrolment_id = new_uuid7_str()
        event_id = new_uuid7_str()
        enrolled_at = _day_at(spec, enrolled_on, 10)
        cancelled_term_enrolment = status == ThesisAttemptStatus.CANCELLED.value
        rows_term_enrolment.append(
            {
                "id": enrolment_id,
                "student_id": student_ids[student_index],
                "thesis_id": thesis_id,
                "term_id": reference.term_ids[term_code],
                "status": (
                    TermEnrolmentStatus.CANCELLED.value
                    if cancelled_term_enrolment
                    else TermEnrolmentStatus.ACTIVE.value
                ),
                "terminal_at": enrolled_at if cancelled_term_enrolment else None,
                "terminal_reason": (
                    "VOLUME_FIXTURE_CANCELLED" if cancelled_term_enrolment else None
                ),
                "replaced_from_enrolment_id": None,
                "replaced_by_enrolment_id": None,
                "version": 1,
                "created_at": enrolled_at,
                "updated_at": enrolled_at,
            }
        )
        rows_event.append(
            {
                "id": event_id,
                "task_id": None,
                "item_id": None,
                "thesis_id": thesis_id,
                "student_id": student_ids[student_index],
                "teacher_id": None,
                "person_id": None,
                "event_type": (
                    RegistrarEventType.ENROLMENT_CANCELLED.value
                    if status == ThesisAttemptStatus.CANCELLED.value
                    else RegistrarEventType.ENROLMENT_CONFIRMED.value
                ),
                "status": RegistrarEventStatus.APPLIED.value,
                "external_reference": external_reference,
                "academic_year_id": reference.year_id,
                "rejection_reason": None,
                "notes": late_reason or cancellation_reason or "Matrícula confirmada.",
                "dedupe_key": f"volume:enrolment:{external_reference}",
                "created_by_user_id": admin_user_id,
                "created_at": enrolled_at,
                "applied_at": enrolled_at,
            }
        )
        rows_attempt.append(
            {
                "id": attempt_id,
                "term_enrolment_id": enrolment_id,
                "thesis_id": thesis_id,
                "student_id": student_ids[student_index],
                "term_id": reference.term_ids[term_code],
                "call_id": reference.call_ids[call_key],
                "status": status,
                "academic_record_reference": None,
                "enrolment_source": source.value,
                "enrolment_confirmed_at": enrolled_at,
                "registrar_event_id": event_id,
                "late_reason": late_reason,
                "late_confirmation_reference": late_reference,
                "additional_call_eligible_at": additional_eligible_at,
                "cancellation_reason": cancellation_reason,
                "version": 1,
                "created_at": enrolled_at,
                "updated_at": enrolled_at,
            }
        )
        attempt_ids_by_thesis.setdefault(thesis_index, []).append(attempt_id)
        if status != ThesisAttemptStatus.CANCELLED.value:
            active_attempt_by_thesis[thesis_index] = attempt_id
        rows_outcome.append(
            {
                "id": new_uuid7_str(),
                "thesis_id": thesis_id,
                "term_id": reference.term_ids[term_code],
                "term_enrolment_id": enrolment_id,
                "status": ThesisTermOutcomeStatus.PENDING.value,
                "reason": None,
                "source_event_id": None,
                "source_attempt_id": attempt_id,
                "decided_at": None,
                "actor_user_id": None,
                "notification_reference": None,
                "version": 1,
                "created_at": enrolled_at,
                "updated_at": enrolled_at,
            }
        )
        if status == ThesisAttemptStatus.CANCELLED.value:
            cancel_event_id = new_uuid7_str()
            rows_event.append(
                {
                    "id": cancel_event_id,
                    "task_id": None,
                    "item_id": None,
                    "thesis_id": thesis_id,
                    "student_id": student_ids[student_index],
                    "teacher_id": None,
                    "person_id": None,
                    "event_type": RegistrarEventType.ENROLMENT_CANCELLED.value,
                    "status": RegistrarEventStatus.APPLIED.value,
                    "external_reference": f"VOL-CANCEL-{thesis_index + 1:05d}",
                    "academic_year_id": reference.year_id,
                    "rejection_reason": None,
                    "notes": cancellation_reason,
                    "dedupe_key": f"volume:cancellation:{thesis_index + 1:05d}",
                    "created_by_user_id": admin_user_id,
                    "created_at": enrolled_at + timedelta(days=30),
                    "applied_at": enrolled_at + timedelta(days=30),
                }
            )
        return attempt_id

    for index in range(spec.theses):
        if index == rep_index:
            attempt_ids_by_thesis[index] = [representative["attempt_id"]]
            active_attempt_by_thesis[index] = representative["attempt_id"]
            continue
        thesis_id = thesis_ids[index]
        if index < t1_count:
            if index < additional_count:
                add_attempt(
                    thesis_index=index,
                    thesis_id=thesis_id,
                    student_index=index,
                    term_code="T1",
                    call_key="t1",
                    status=ThesisAttemptStatus.CANCELLED.value,
                    source=ThesisAttemptEnrolmentSource.ORDINARY,
                    enrolled_on=t1_enrolled_on,
                    external_reference=f"VOL-ENR-{index + 1:05d}",
                    cancellation_reason="Reorientat a la convocatòria addicional.",
                )
                add_attempt(
                    thesis_index=index,
                    thesis_id=thesis_id,
                    student_index=index,
                    term_code="T2",
                    call_key="additional",
                    status=ThesisAttemptStatus.ENROLLED.value,
                    source=ThesisAttemptEnrolmentSource.ADDITIONAL,
                    enrolled_on=add_enrolled_on,
                    external_reference=f"VOL-ADD-{index + 1:05d}",
                    additional_eligible_at=_day_at(spec, spec.t2_start, 9),
                )
            elif index < additional_count + late_count:
                add_attempt(
                    thesis_index=index,
                    thesis_id=thesis_id,
                    student_index=index,
                    term_code="T1",
                    call_key="t1",
                    status=ThesisAttemptStatus.ENROLLED.value,
                    source=ThesisAttemptEnrolmentSource.LATE_ORDINARY,
                    enrolled_on=t1_enrolled_on + timedelta(days=5),
                    external_reference=f"VOL-LATE-{index + 1:05d}",
                    late_reason="Matrícula tardana autoritzada per canvi de tema.",
                    late_reference=f"VOL-LATE-{index + 1:05d}",
                )
            else:
                add_attempt(
                    thesis_index=index,
                    thesis_id=thesis_id,
                    student_index=index,
                    term_code="T1",
                    call_key="t1",
                    status=ThesisAttemptStatus.ENROLLED.value,
                    source=ThesisAttemptEnrolmentSource.ORDINARY,
                    enrolled_on=t1_enrolled_on,
                    external_reference=f"VOL-ENR-{index + 1:05d}",
                )
        else:
            add_attempt(
                thesis_index=index,
                thesis_id=thesis_id,
                student_index=index,
                term_code="T2",
                call_key="t2",
                status=ThesisAttemptStatus.ENROLLED.value,
                source=ThesisAttemptEnrolmentSource.ORDINARY,
                enrolled_on=t2_enrolled_on,
                external_reference=f"VOL-ENR-{index + 1:05d}",
            )

    t2_start = spec.t1_total
    review_candidates = [
        index
        for index in range(t2_start, spec.theses)
        if index != rep_index and modality_by_assigned[index] == ThesisModality.A
    ]
    submission_review_indices = review_candidates[: spec.submission_review]
    if len(submission_review_indices) < spec.submission_review:
        raise VolumeError("Not enough T2-ORD candidate theses for the submission review slice.")
    expired_candidates = [
        index
        for index in range(spec.additional_theses + spec.late_theses, spec.t1_total)
        if index != rep_index and modality_by_assigned[index] == ThesisModality.A
    ]
    submission_expired_indices = expired_candidates[: spec.submission_expired]
    if len(submission_expired_indices) < spec.submission_expired:
        raise VolumeError("Not enough T1-ORD candidate theses for the submission expiry slice.")

    def _set_fixture_advisor(index: int) -> None:
        thesis_id = thesis_ids[index]
        rows_thesis_supervisor[:] = [
            row for row in rows_thesis_supervisor if row["thesis_id"] != thesis_id
        ]
        rows_thesis_supervisor.append(
            {
                "id": new_uuid7_str(),
                "thesis_id": thesis_id,
                "role": ThesisSupervisorRole.ADVISOR.value,
                "teacher_id": teacher_ids[0],
                "external_person_id": None,
            }
        )
        supervisors_by_assigned[index] = {0}

    for index in submission_review_indices:
        _set_fixture_advisor(index)

    # Runs are inserted before committees and appointments so foreign keys hold.
    committee_run_ids = {
        "t1": new_uuid7_str(),
        "t2": new_uuid7_str(),
        "additional": new_uuid7_str(),
    }
    for key, call_key in (("t1", "t1"), ("t2", "t2"), ("additional", "additional")):
        call = call_by_key[call_key]
        term_code = "T1" if key == "t1" else "T2"
        trigger = (
            CommitteeRunTrigger.ADDITIONAL_CALL.value
            if key == "additional"
            else CommitteeRunTrigger.MAIN.value
        )
        rows_committee_run.append(
            {
                "id": committee_run_ids[key],
                "call_id": call.id,
                "term_id": reference.term_ids[term_code],
                "scope": CommitteeRunScope.CALL.value,
                "trigger": trigger,
                "status": CommitteeRunStatus.COMPLETED.value,
                "policy_version": COMMITTEE_POLICY_VERSION,
                "parameters_json": json.dumps({"scope": "CALL", "trigger": trigger}),
                "service_snapshot_json": "{}",
                "availability_snapshot_json": "{}",
                "diagnostics_json": "[]",
                "requested_by_user_id": admin_user_id,
                "started_at": now,
                "completed_at": now,
                "version": 1,
                "created_at": now,
                "updated_at": now,
            }
        )

    scheduling_run_specs = {
        "t1": (
            new_uuid7_str(),
            "t1",
            "T1",
            SchedulingRunTrigger.MAIN,
        ),
        "t2": (
            new_uuid7_str(),
            "t2",
            "T2",
            SchedulingRunTrigger.MAIN,
        ),
        "additional": (
            new_uuid7_str(),
            "additional",
            "T2",
            SchedulingRunTrigger.ADDITIONAL_CALL,
        ),
    }
    ordering_for_schedule: dict[str, list[tuple[int, str, str, str]]] = {
        "t1": [],
        "t2": [],
        "additional": [],
    }
    for index in range(spec.theses):
        if index == rep_index:
            continue
        active_attempt = active_attempt_by_thesis[index]
        if index < additional_count:
            ordering_for_schedule["additional"].append((index, active_attempt, "active", "T2"))
            for old_attempt in attempt_ids_by_thesis[index]:
                if old_attempt != active_attempt:
                    ordering_for_schedule["t1"].append((index, old_attempt, "cancelled", "T1"))
        elif index < t1_count:
            ordering_for_schedule["t1"].append((index, active_attempt, "active", "T1"))
        else:
            ordering_for_schedule["t2"].append((index, active_attempt, "active", "T2"))

    # Build committees and appointments, including reused additional committees.
    service_counts: dict[int, int] = defaultdict(int)
    committee_by_thesis: dict[int, str] = {}
    committee_by_old_thesis: dict[int, str] = {}
    members_by_committee: dict[str, list[tuple[int, str]]] = {}
    superseded_links: dict[str, str] = {}
    slots_available: dict[str, list[str]] = {
        key: [slot for slot in slots if slot not in existing_slots_used]
        for key, slots in reference.slots_by_call.items()
    }
    slot_cursor = {"t1": 0, "t2": 0, "additional": 0}
    active_rooms = [ROOMS[i] for i in reference.active_room_indices]

    def next_slot_and_room(call_key: str) -> tuple[str, str]:
        slots = slots_available[call_key]
        index = slot_cursor[call_key]
        if index >= len(slots):
            raise VolumeError(f"Not enough slots available in call {call_key}.")
        slot_cursor[call_key] = index + 1
        room = active_rooms[index % len(active_rooms)]
        return slots[index], reference.room_ids[room.code]

    def make_committee(
        *,
        thesis_index: int,
        thesis_id: str,
        attempt_id: str,
        call_key: str,
        term_code: str,
        run_id: str,
        members: tuple[int, int, int],
        status: str,
        reused_from: str | None = None,
        superseded_by: str | None = None,
        created_at: datetime,
    ) -> tuple[str, list[tuple[int, str]]]:
        committee_id = new_uuid7_str()
        call = call_by_key[call_key]
        p, v1, v2 = members
        evaluated: list[tuple[int, str]] = [
            (p, CommitteeMemberRole.PRESIDENT.value),
            (v1, CommitteeMemberRole.FIRST_VOCAL.value),
            (v2, CommitteeMemberRole.SECOND_VOCAL.value),
        ]
        rows_committee.append(
            {
                "id": committee_id,
                "run_id": run_id,
                "attempt_id": attempt_id,
                "term_id": reference.term_ids[term_code],
                "call_id": call.id,
                "status": status,
                "policy_version": COMMITTEE_POLICY_VERSION,
                "reused_from_committee_id": reused_from,
                "superseded_by_id": superseded_by,
                "version": 1,
                "created_at": created_at,
                "updated_at": created_at,
            }
        )
        for teacher_index, role in evaluated:
            service_counts[teacher_index] += 1
            sorted_areas = sorted(teacher_areas[teacher_index])
            sorted_degrees = sorted(teacher_degrees[teacher_index])
            rows_member.append(
                {
                    "id": new_uuid7_str(),
                    "committee_id": committee_id,
                    "teacher_id": teacher_ids[teacher_index],
                    "role": role,
                    "full_time_snapshot": bool(teacher_full_time[teacher_index]),
                    "area_ids_snapshot": json.dumps(
                        [reference.area_ids[AREAS[idx].code] for idx in sorted_areas]
                    ),
                    "degree_ids_snapshot": json.dumps(
                        [reference.degree_ids[code] for code in sorted_degrees]
                    ),
                    "service_count_snapshot": service_counts[teacher_index],
                    "weighted_load_snapshot": Decimal(service_counts[teacher_index]),
                    "rule_trace_json": json.dumps(
                        {
                            "full_time": True,
                            "degree": True,
                            "main_area": True,
                            "area": True,
                        },
                        sort_keys=True,
                    ),
                    "version": 1,
                    "created_at": created_at,
                    "updated_at": created_at,
                }
            )
        members_by_committee[committee_id] = evaluated
        return committee_id, evaluated

    for index in range(spec.theses):
        if index == rep_index:
            committee_by_thesis[index] = representative["committee_id"]
            continue
        thesis_id = thesis_ids[index]
        degree = _volume_thesis_degree(spec, index)
        main = main_area_by_assigned[index]
        secondary = secondary_area_by_assigned[index]
        supervisors = supervisors_by_assigned[index]
        created_at = now - timedelta(days=100 - (index % 60))
        if index < additional_count:
            old_attempt = next(
                attempt
                for attempt in attempt_ids_by_thesis[index]
                if attempt != active_attempt_by_thesis[index]
            )
            p, v1, v2, _level = _choose_committee(
                spec,
                index,
                degree,
                main,
                secondary,
                supervisors,
                "t1",
                teacher_areas,
                teacher_degrees,
                teacher_full_time,
            )
            old_members = [
                (p, CommitteeMemberRole.PRESIDENT.value),
                (v1, CommitteeMemberRole.FIRST_VOCAL.value),
                (v2, CommitteeMemberRole.SECOND_VOCAL.value),
            ]
            # The new additional committee reuses the old members; allocate IDs up front.
            new_committee_id = new_uuid7_str()
            old_committee_id = new_uuid7_str()
            old_run_id = committee_run_ids["t1"]
            new_run_id = committee_run_ids["additional"]
            old_call = call_by_key["t1"]
            new_call = call_by_key["additional"]
            rows_committee.append(
                {
                    "id": old_committee_id,
                    "run_id": old_run_id,
                    "attempt_id": old_attempt,
                    "term_id": reference.term_ids["T1"],
                    "call_id": old_call.id,
                    "status": CommitteeStatus.SUPERSEDED.value,
                    "policy_version": COMMITTEE_POLICY_VERSION,
                    "reused_from_committee_id": None,
                    "superseded_by_id": None,
                    "version": 1,
                    "created_at": created_at,
                    "updated_at": created_at,
                }
            )
            superseded_links[old_committee_id] = new_committee_id
            rows_committee.append(
                {
                    "id": new_committee_id,
                    "run_id": new_run_id,
                    "attempt_id": active_attempt_by_thesis[index],
                    "term_id": reference.term_ids["T2"],
                    "call_id": new_call.id,
                    "status": CommitteeStatus.ACTIVE.value,
                    "policy_version": COMMITTEE_POLICY_VERSION,
                    "reused_from_committee_id": old_committee_id,
                    "superseded_by_id": None,
                    "version": 1,
                    "created_at": created_at + timedelta(days=50),
                    "updated_at": created_at + timedelta(days=50),
                }
            )
            for committee_id, stamp in (
                (old_committee_id, created_at),
                (new_committee_id, created_at + timedelta(days=50)),
            ):
                for teacher_index, role in old_members:
                    service_counts[teacher_index] += 1
                    sorted_areas = sorted(teacher_areas[teacher_index])
                    sorted_degrees = sorted(teacher_degrees[teacher_index])
                    rows_member.append(
                        {
                            "id": new_uuid7_str(),
                            "committee_id": committee_id,
                            "teacher_id": teacher_ids[teacher_index],
                            "role": role,
                            "full_time_snapshot": True,
                            "area_ids_snapshot": json.dumps(
                                [reference.area_ids[AREAS[idx].code] for idx in sorted_areas]
                            ),
                            "degree_ids_snapshot": json.dumps(
                                [reference.degree_ids[code] for code in sorted_degrees]
                            ),
                            "service_count_snapshot": service_counts[teacher_index],
                            "weighted_load_snapshot": Decimal(service_counts[teacher_index]),
                            "rule_trace_json": json.dumps(
                                {
                                    "full_time": True,
                                    "degree": True,
                                    "main_area": True,
                                    "area": True,
                                },
                                sort_keys=True,
                            ),
                            "version": 1,
                            "created_at": stamp,
                            "updated_at": stamp,
                        }
                    )
            committee_by_old_thesis[index] = old_committee_id
            committee_by_thesis[index] = new_committee_id
            members_by_committee[new_committee_id] = old_members
            members_by_committee[old_committee_id] = old_members
        else:
            call_key = "t1" if index < t1_count else "t2"
            term_code = "T1" if call_key == "t1" else "T2"
            p, v1, v2, _level = _choose_committee(
                spec,
                index,
                degree,
                main,
                secondary,
                supervisors,
                call_key,
                teacher_areas,
                teacher_degrees,
                teacher_full_time,
            )
            committee_id, _members = make_committee(
                thesis_index=index,
                thesis_id=thesis_id,
                attempt_id=active_attempt_by_thesis[index],
                call_key=call_key,
                term_code=term_code,
                run_id=committee_run_ids[call_key],
                members=(p, v1, v2),
                status=CommitteeStatus.ACTIVE.value,
                created_at=created_at,
            )
            committee_by_thesis[index] = committee_id

    review_set = set(submission_review_indices)
    approved_candidates = [
        index
        for index in range(t2_start, spec.theses)
        if index not in review_set
        and modality_by_assigned[index] == ThesisModality.A
        and 0
        not in {
            teacher_index
            for teacher_index, _role in members_by_committee[committee_by_thesis[index]]
        }
    ]
    with_teacher2 = [
        index
        for index in approved_candidates
        if 1
        in {
            teacher_index
            for teacher_index, _role in members_by_committee[committee_by_thesis[index]]
        }
    ]
    if not with_teacher2 or len(approved_candidates) < spec.submission_approved:
        raise VolumeError("Not enough T2-ORD candidate theses for the submission approval slice.")
    dossier_index = with_teacher2[0]
    submission_approved_indices = [dossier_index] + [
        index for index in approved_candidates if index != dossier_index
    ][: spec.submission_approved - 1]
    for index in submission_approved_indices:
        _set_fixture_advisor(index)

    # Scheduling runs now that we know appointment counts per call.
    appointment_counts = {"t1": 0, "t2": 0, "additional": 0}
    for index in range(spec.theses):
        if index == rep_index:
            continue
        if index < additional_count:
            appointment_counts["additional"] += 1
            appointment_counts["t1"] += 1  # cancelled historical appointment
        elif index < t1_count:
            appointment_counts["t1"] += 1
        else:
            appointment_counts["t2"] += 1
    for key, (run_id, call_key, term_code, trigger) in scheduling_run_specs.items():
        call = call_by_key[call_key]
        count = appointment_counts[key]
        rows_scheduling_run.append(
            {
                "id": run_id,
                "call_id": call.id,
                "term_id": reference.term_ids[term_code],
                "scope": SchedulingRunScope.CALL.value,
                "trigger": trigger.value,
                "status": SchedulingRunStatus.COMPLETED.value,
                "solver_status": SchedulingSolverStatus.OPTIMAL.value,
                "policy_version": SCHEDULING_POLICY_VERSION,
                "parameters_json": json.dumps({"scope": "CALL", "seed": 20261116}),
                "targets_json": "[]",
                "slot_snapshot_json": "[]",
                "room_snapshot_json": "[]",
                "blackout_snapshot_json": "[]",
                "availability_snapshot_json": "[]",
                "fixed_appointments_snapshot_json": "[]",
                "plan_snapshot_json": "[]",
                "diagnostics_json": "[]",
                "target_count": count,
                "assigned_count": count,
                "created_count": count,
                "changed_count": 0,
                "diagnostic_count": 0,
                "objective_value": 0,
                "input_fingerprint": None,
                "requested_by_user_id": admin_user_id,
                "claimed_by": "volume-fixture",
                "lease_expires_at": None,
                "available_at": now - timedelta(days=20),
                "attempts": 1,
                "max_attempts": 3,
                "error_code": None,
                "error_message": None,
                "started_at": now - timedelta(days=20),
                "completed_at": now - timedelta(days=20) + timedelta(minutes=1),
                "version": 1,
                "created_at": now - timedelta(days=20),
                "updated_at": now - timedelta(days=20),
            }
        )

    # Appointments for all non-representative active attempts and the converted ordinary histories.
    peak_seen = 0
    for index in range(spec.theses):
        if index == rep_index:
            continue
        call_key = "t2" if index >= peak_start else "t1"
        thesis_id = thesis_ids[index]
        if index < additional_count:
            old_attempt = next(
                attempt
                for attempt in attempt_ids_by_thesis[index]
                if attempt != active_attempt_by_thesis[index]
            )
            old_slot_id, old_room_id = next_slot_and_room("t1")
            old_committee_id = committee_by_old_thesis[index]
            rows_appointment.append(
                {
                    "id": new_uuid7_str(),
                    "attempt_id": old_attempt,
                    "committee_id": old_committee_id,
                    "call_id": reference.call_ids["t1"],
                    "slot_id": old_slot_id,
                    "room_id": old_room_id,
                    "run_id": scheduling_run_specs["t1"][0],
                    "state": DefenceAppointmentState.CANCELLED.value,
                    "source": DefenceAppointmentSource.SCHEDULING_RUN.value,
                    "pinned": False,
                    "confirmed_by_user_id": None,
                    "confirmed_at": None,
                    "cancelled_by_user_id": admin_user_id,
                    "cancelled_at": now - timedelta(days=10),
                    "cancel_reason": "Cancel·lada en passar a la convocatòria addicional.",
                    "superseded_by_id": None,
                    "version": 1,
                    "created_at": now - timedelta(days=40),
                    "updated_at": now - timedelta(days=10),
                }
            )
            active_slot_id, active_room_id = next_slot_and_room("additional")
            rows_appointment.append(
                {
                    "id": new_uuid7_str(),
                    "attempt_id": active_attempt_by_thesis[index],
                    "committee_id": committee_by_thesis[index],
                    "call_id": reference.call_ids["additional"],
                    "slot_id": active_slot_id,
                    "room_id": active_room_id,
                    "run_id": scheduling_run_specs["additional"][0],
                    "state": DefenceAppointmentState.CONFIRMED.value,
                    "source": DefenceAppointmentSource.SCHEDULING_RUN.value,
                    "pinned": True,
                    "confirmed_by_user_id": admin_user_id,
                    "confirmed_at": now - timedelta(days=8),
                    "cancelled_by_user_id": None,
                    "cancelled_at": None,
                    "cancel_reason": None,
                    "superseded_by_id": None,
                    "version": 1,
                    "created_at": now - timedelta(days=9),
                    "updated_at": now - timedelta(days=8),
                }
            )
            continue
        slot_id, room_id = next_slot_and_room(call_key)
        if index < t1_count:
            state = DefenceAppointmentState.CONFIRMED.value
            pinned = True
            confirmed_at = now - timedelta(days=30)
            confirmed_by = admin_user_id
            run_id = scheduling_run_specs["t1"][0]
            created_at = now - timedelta(days=35)
        else:
            is_provisional = peak_seen % 8 < 5
            peak_seen += 1
            if is_provisional:
                state = DefenceAppointmentState.PROVISIONAL.value
                pinned = False
                confirmed_at = None
                confirmed_by = None
            else:
                state = DefenceAppointmentState.CONFIRMED.value
                pinned = True
                confirmed_at = now - timedelta(days=5)
                confirmed_by = admin_user_id
            run_id = scheduling_run_specs["t2"][0]
            created_at = now - timedelta(days=8)
        rows_appointment.append(
            {
                "id": new_uuid7_str(),
                "attempt_id": active_attempt_by_thesis[index],
                "committee_id": committee_by_thesis[index],
                "call_id": reference.call_ids[call_key],
                "slot_id": slot_id,
                "room_id": room_id,
                "run_id": run_id,
                "state": state,
                "source": DefenceAppointmentSource.SCHEDULING_RUN.value,
                "pinned": pinned,
                "confirmed_by_user_id": confirmed_by,
                "confirmed_at": confirmed_at,
                "cancelled_by_user_id": None,
                "cancelled_at": None,
                "cancel_reason": None,
                "superseded_by_id": None,
                "version": 1,
                "created_at": created_at,
                "updated_at": confirmed_at or created_at,
            }
        )

    # Issues and replacements over deterministic active committees and appointments.
    active_committee_rows: list[tuple[str, str, dict[str, str]]] = []
    committee_member_lookup: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for row in rows_member:
        committee_member_lookup[str(row["committee_id"])].append(
            (str(row["id"]), str(row["teacher_id"]))
        )
    for row in rows_committee:
        if row["status"] == CommitteeStatus.ACTIVE.value:
            active_committee_rows.append(
                (
                    str(row["id"]),
                    str(row["attempt_id"]),
                    {
                        "call_id": str(row["call_id"]),
                        "run_id": str(row["run_id"]),
                    },
                )
            )
    appointment_by_committee: dict[str, dict[str, Any]] = {}
    for row in rows_appointment:
        if row["state"] in {
            DefenceAppointmentState.PROVISIONAL.value,
            DefenceAppointmentState.CONFIRMED.value,
        }:
            appointment_by_committee[str(row["committee_id"])] = row
    active_committee_rows.sort(key=lambda item: item[0])
    issue_count = spec.issues
    issue_committees = active_committee_rows[:issue_count]
    if len(issue_committees) < issue_count:
        raise VolumeError("Not enough active committees to create issue records.")
    pending_issue_count = spec.pending_replacements
    dismissed_issue_count = spec.rejected_replacements
    replacement_ordinal = 0
    for issue_index, (committee_id, _attempt_id, _context_info) in enumerate(issue_committees):
        members = committee_member_lookup[committee_id]
        if not members:
            continue
        member_id, teacher_id = members[issue_index % len(members)]
        if issue_index < pending_issue_count:
            issue_status = CommitteeIssueStatus.REPLACEMENT_PENDING.value
        elif issue_index < pending_issue_count + dismissed_issue_count:
            issue_status = CommitteeIssueStatus.DISMISSED.value
        else:
            issue_status = CommitteeIssueStatus.OPEN.value
        issue_id = new_uuid7_str()
        created_at = now - timedelta(days=20 - (issue_index % 10))
        rows_issue.append(
            {
                "id": issue_id,
                "committee_id": committee_id,
                "committee_member_id": member_id,
                "teacher_id": teacher_id,
                "created_by_user_id": None,
                "decided_by_user_id": (
                    vice_user_id
                    if issue_status
                    in {
                        CommitteeIssueStatus.REPLACEMENT_PENDING.value,
                        CommitteeIssueStatus.DISMISSED.value,
                    }
                    else None
                ),
                "decided_at": (
                    created_at + timedelta(days=2)
                    if issue_status
                    in {
                        CommitteeIssueStatus.REPLACEMENT_PENDING.value,
                        CommitteeIssueStatus.DISMISSED.value,
                    }
                    else None
                ),
                "decision_reason": (
                    "Incidència valorada pel vicerectorat."
                    if issue_status == CommitteeIssueStatus.DISMISSED.value
                    else None
                ),
                "reason": ISSUE_REASONS[issue_index % len(ISSUE_REASONS)],
                "status": issue_status,
                "version": 1,
                "created_at": created_at,
                "updated_at": created_at + timedelta(days=2),
            }
        )
        if issue_status == CommitteeIssueStatus.REPLACEMENT_PENDING.value:
            appointment_row = appointment_by_committee.get(committee_id)
            mode = (
                CommitteeReplacementMode.POST_SCHEDULING_FIXED.value
                if appointment_row is not None
                else CommitteeReplacementMode.PRE_SCHEDULING.value
            )
            rows_replacement.append(
                {
                    "id": new_uuid7_str(),
                    "issue_id": issue_id,
                    "old_committee_id": committee_id,
                    "new_committee_id": None,
                    "old_appointment_id": (
                        str(appointment_row["id"]) if appointment_row is not None else None
                    ),
                    "new_appointment_id": None,
                    "run_id": None,
                    "mode": mode,
                    "scope": CommitteeReplacementScope.SINGLE_MEMBER.value,
                    "replaced_committee_member_id": member_id,
                    "requested_teacher_id": None,
                    "status": CommitteeReplacementStatus.PENDING.value,
                    "reason": ISSUE_REASONS[issue_index % len(ISSUE_REASONS)],
                    "decision_reason": None,
                    "requested_by_user_id": vice_user_id,
                    "completed_by_user_id": None,
                    "completed_at": None,
                    "revalidation_json": json.dumps({"status": "PENDING"}),
                    "diagnostics_json": "[]",
                    "version": 1,
                    "created_at": created_at + timedelta(days=2),
                    "updated_at": created_at + timedelta(days=2),
                }
            )
            replacement_ordinal += 1
        elif issue_status == CommitteeIssueStatus.DISMISSED.value:
            appointment_row = appointment_by_committee.get(committee_id)
            mode = (
                CommitteeReplacementMode.POST_SCHEDULING_FIXED.value
                if appointment_row is not None
                else CommitteeReplacementMode.PRE_SCHEDULING.value
            )
            rows_replacement.append(
                {
                    "id": new_uuid7_str(),
                    "issue_id": issue_id,
                    "old_committee_id": committee_id,
                    "new_committee_id": None,
                    "old_appointment_id": (
                        str(appointment_row["id"]) if appointment_row is not None else None
                    ),
                    "new_appointment_id": None,
                    "run_id": None,
                    "mode": mode,
                    "scope": CommitteeReplacementScope.SINGLE_MEMBER.value,
                    "replaced_committee_member_id": member_id,
                    "requested_teacher_id": None,
                    "status": CommitteeReplacementStatus.REJECTED.value,
                    "reason": ISSUE_REASONS[issue_index % len(ISSUE_REASONS)],
                    "decision_reason": "No s'ha trobat un substitut compatible dins del termini.",
                    "requested_by_user_id": vice_user_id,
                    "completed_by_user_id": clerk_admin_user_id,
                    "completed_at": created_at + timedelta(days=4),
                    "revalidation_json": json.dumps({"status": "REJECTED"}),
                    "diagnostics_json": "[]",
                    "version": 1,
                    "created_at": created_at + timedelta(days=2),
                    "updated_at": created_at + timedelta(days=4),
                }
            )
            replacement_ordinal += 1
    if replacement_ordinal != spec.replacements:
        raise VolumeError(
            f"Expected {spec.replacements} replacement rows, built {replacement_ordinal}."
        )

    # --- Phase 3 submission/review/dossier/expiry sample rows -----------
    rows_submission: list[dict[str, Any]] = []
    rows_submission_version: list[dict[str, Any]] = []
    rows_file_object: list[dict[str, Any]] = []
    rows_check: list[dict[str, Any]] = []
    rows_evaluation: list[dict[str, Any]] = []
    rows_notice: list[dict[str, Any]] = []
    rows_grant: list[dict[str, Any]] = []
    submission_ids_by_index: dict[int, dict[str, str]] = {}
    appointment_by_attempt = {str(row["attempt_id"]): row for row in rows_appointment}
    attempt_row_by_id = {str(row["id"]): row for row in rows_attempt}
    volteacher_user_id = persona_accounts["volteacher"][0]
    storage = LocalContentAddressedStorage(settings.files_root)
    stored_file_bytes = 0
    auxiliary_review_used = 0
    auxiliary_approved_used = 0
    auxiliary_expired_used = 0
    superseded_used = 0
    notice_used = 0
    submitted_ordinal = 0

    with database.read_session() as session:
        schemes_by_level: dict[str, tuple[EvaluationScheme, Rubric, list[RubricDimension]]] = {}
        for level_value in ("UNDERGRADUATE", "MASTER"):
            scheme_row = session.scalar(
                select(EvaluationScheme).where(
                    EvaluationScheme.level == level_value,
                    EvaluationScheme.status == "ACTIVE",
                )
            )
            if scheme_row is None:
                continue
            rubric_row = session.scalar(
                select(Rubric).where(
                    Rubric.evaluation_scheme_id == scheme_row.id,
                    Rubric.kind == "ADVISOR",
                )
            )
            if rubric_row is None:
                continue
            dimension_rows = list(
                session.scalars(
                    select(RubricDimension)
                    .where(RubricDimension.rubric_id == rubric_row.id)
                    .order_by(RubricDimension.position)
                ).all()
            )
            schemes_by_level[level_value] = (scheme_row, rubric_row, dimension_rows)

    def _store_synthetic(file_data: Any) -> str:
        nonlocal stored_file_bytes
        temp = storage.create_temp_path()
        temp.write_bytes(file_data.content)
        key = storage.finalize(
            temp,
            sha256=file_data.sha256,
            size_bytes=file_data.size_bytes,
        )
        stored_file_bytes += file_data.size_bytes
        return str(key)

    def _add_version(
        *,
        submission_id: str,
        version_number: int,
        status: str,
        key: str,
        created_at: datetime,
        superseded_at: datetime | None = None,
        approved_at: datetime | None = None,
        auxiliary: bool = False,
    ) -> tuple[str, str]:
        version_id = new_uuid7_str()
        rows_submission_version.append(
            {
                "id": version_id,
                "submission_id": submission_id,
                "version_number": version_number,
                "status": status,
                "uploaded_by_user_id": None,
                "upload_idempotency_key": f"volume-{key}",
                "upload_fingerprint": hashlib.sha256(f"volume:{key}".encode()).hexdigest(),
                "created_at": created_at,
                "superseded_at": superseded_at,
                "approved_at": approved_at,
            }
        )
        manuscript = synthetic_pdf(key)
        manuscript_key = _store_synthetic(manuscript)
        manuscript_file_id = new_uuid7_str()
        rows_file_object.append(
            {
                "id": manuscript_file_id,
                "submission_version_id": version_id,
                "file_kind": SubmissionFileKind.MANUSCRIPT.value,
                "original_filename": manuscript.filename,
                "media_type": manuscript.media_type,
                "size_bytes": manuscript.size_bytes,
                "sha256": manuscript.sha256,
                "storage_key": manuscript_key,
                "uploaded_by_user_id": None,
                "created_at": created_at,
            }
        )
        if auxiliary:
            archive = synthetic_auxiliary_zip(f"{key}-aux")
            archive_key = _store_synthetic(archive)
            rows_file_object.append(
                {
                    "id": new_uuid7_str(),
                    "submission_version_id": version_id,
                    "file_kind": SubmissionFileKind.AUXILIARY.value,
                    "original_filename": archive.filename,
                    "media_type": archive.media_type,
                    "size_bytes": archive.size_bytes,
                    "sha256": archive.sha256,
                    "storage_key": archive_key,
                    "uploaded_by_user_id": None,
                    "created_at": created_at,
                }
            )
        return version_id, manuscript_file_id

    def _add_submission(index: int, kind: str) -> None:
        nonlocal auxiliary_review_used, auxiliary_approved_used, auxiliary_expired_used
        nonlocal superseded_used, notice_used, submitted_ordinal
        submitted_ordinal += 1
        attempt_id = active_attempt_by_thesis[index]
        degree = _volume_thesis_degree(spec, index)
        submission_id = new_uuid7_str()
        if kind == "expired":
            call = call_by_key["t1"]
            deadline = call.submission_deadline
            upload_at = deadline - timedelta(days=5)
            submission_status = SubmissionStatus.OPEN.value
            locked_at = None
            sealed_at = None
        else:
            upload_at = now - timedelta(days=10)
            if kind == "approved":
                sealed_at = now - timedelta(days=3)
                submission_status = SubmissionStatus.LOCKED.value
                locked_at = sealed_at
            else:
                sealed_at = None
                submission_status = SubmissionStatus.OPEN.value
                locked_at = None

        if kind == "review" and superseded_used < spec.superseded_versions:
            superseded_used += 1
            superseded_at = upload_at + timedelta(days=1)
            _add_version(
                submission_id=submission_id,
                version_number=1,
                status=SubmissionVersionStatus.SUPERSEDED.value,
                key=f"VOL-SUB-{submitted_ordinal:04d}-v1",
                created_at=upload_at,
                superseded_at=superseded_at,
            )
            active_created = superseded_at
            version_number = 2
        else:
            active_created = upload_at
            version_number = 1

        use_aux = False
        if kind == "review" and auxiliary_review_used < 4 * spec.scale:
            auxiliary_review_used += 1
            use_aux = True
        elif kind == "approved" and auxiliary_approved_used < 4 * spec.scale:
            auxiliary_approved_used += 1
            use_aux = True
        elif kind == "expired" and auxiliary_expired_used < 2 * spec.scale:
            auxiliary_expired_used += 1
            use_aux = True
        active_version_id, manuscript_file_id = _add_version(
            submission_id=submission_id,
            version_number=version_number,
            status=SubmissionVersionStatus.ACTIVE.value,
            key=f"VOL-SUB-{submitted_ordinal:04d}-v{version_number}",
            created_at=active_created,
            approved_at=sealed_at,
            auxiliary=use_aux,
        )
        rows_submission.append(
            {
                "id": submission_id,
                "attempt_id": attempt_id,
                "status": submission_status,
                "locked_at": locked_at,
                "locked_by_user_id": volteacher_user_id if kind == "approved" else None,
                "version": 1,
                "created_at": upload_at,
                "updated_at": sealed_at or active_created,
            }
        )
        submission_ids_by_index[index] = {
            "submission_id": submission_id,
            "version_id": active_version_id,
            "file_id": manuscript_file_id,
            "attempt_id": attempt_id,
        }
        attempt_row = attempt_row_by_id[attempt_id]
        attempt_row["submitted_at"] = upload_at
        if kind == "review":
            attempt_row["status"] = ThesisAttemptStatus.UNDER_REVIEW.value
            attempt_row["updated_at"] = active_created
        elif kind == "approved":
            assert sealed_at is not None
            attempt_row["status"] = ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
            attempt_row["approved_at"] = sealed_at
            attempt_row["updated_at"] = sealed_at
            scheme_row, rubric_row, dimension_rows = schemes_by_level[degree.level.value]
            scores = {dimension.id: 850 for dimension in dimension_rows}
            computed = calculate_score_hundredths(scores, dimension_rows)
            snapshot = build_snapshot(
                scheme=scheme_row,
                rubric=rubric_row,
                dimensions=dimension_rows,
                scores=scores,
            )
            checks_at = sealed_at - timedelta(days=1)
            for check_type, outcome in (
                (SubmissionCheckType.PLAGIARISM.value, CheckOutcome.NO_ISSUE.value),
                (SubmissionCheckType.FORMAT.value, CheckOutcome.PASSED.value),
            ):
                rows_check.append(
                    {
                        "id": new_uuid7_str(),
                        "submission_version_id": active_version_id,
                        "check_type": check_type,
                        "outcome": outcome,
                        "notes": None,
                        "recorded_by_user_id": volteacher_user_id,
                        "recorded_at": checks_at,
                        "recording_mode": ReviewRecordingMode.NORMAL.value,
                        "exceptional_approval_id": None,
                        "version": 1,
                        "created_at": checks_at,
                        "updated_at": checks_at,
                    }
                )
            completed_at = sealed_at - timedelta(hours=2)
            rows_evaluation.append(
                {
                    "id": new_uuid7_str(),
                    "submission_version_id": active_version_id,
                    "evaluation_scheme_id": scheme_row.id,
                    "rubric_id": rubric_row.id,
                    "status": EvaluationStatus.FROZEN.value,
                    "scores_json": dump_scores(scores),
                    "computed_score_hundredths": computed,
                    "snapshot_json": dump_snapshot(snapshot),
                    "created_by_user_id": volteacher_user_id,
                    "updated_by_user_id": volteacher_user_id,
                    "completed_by_user_id": volteacher_user_id,
                    "frozen_by_user_id": volteacher_user_id,
                    "exceptional_approval_id": None,
                    "completed_at": completed_at,
                    "frozen_at": sealed_at,
                    "version": 1,
                    "created_at": upload_at,
                    "updated_at": sealed_at,
                }
            )
            if notice_used < spec.private_notices:
                notice_used += 1
                rows_notice.append(
                    {
                        "id": new_uuid7_str(),
                        "submission_version_id": active_version_id,
                        "content": (
                            f"Nota privada del director per al tribunal (expedient {index + 1})."
                        ),
                        "created_by_user_id": volteacher_user_id,
                        "updated_by_user_id": volteacher_user_id,
                        "recording_mode": ReviewRecordingMode.NORMAL.value,
                        "exceptional_approval_id": None,
                        "frozen_at": sealed_at,
                        "frozen_by_user_id": volteacher_user_id,
                        "version": 1,
                        "created_at": upload_at,
                        "updated_at": sealed_at,
                    }
                )
            committee_id = committee_by_thesis[index]
            for teacher_index, _role in members_by_committee[committee_id]:
                rows_grant.append(
                    {
                        "id": new_uuid7_str(),
                        "attempt_id": attempt_id,
                        "submission_version_id": active_version_id,
                        "teacher_id": teacher_ids[teacher_index],
                        "source_committee_id": committee_id,
                        "granted_at": sealed_at,
                        "granted_by_user_id": volteacher_user_id,
                        "revoked_at": None,
                        "revoked_by_user_id": None,
                        "revocation_reason": None,
                        "version": 1,
                        "created_at": sealed_at,
                        "updated_at": sealed_at,
                    }
                )
        elif kind == "expired":
            deadline = call_by_key["t1"].submission_deadline
            attempt_row["status"] = ThesisAttemptStatus.EXPIRED.value
            attempt_row["expired_at"] = deadline
            attempt_row["expiry_reason"] = "SUBMISSION_DEADLINE_PASSED"
            attempt_row["additional_call_eligible_at"] = deadline
            attempt_row["updated_at"] = deadline
            appointment_row = appointment_by_attempt.get(attempt_id)
            if appointment_row is not None:
                appointment_row["state"] = DefenceAppointmentState.CANCELLED.value
                appointment_row["cancelled_by_user_id"] = None
                appointment_row["cancelled_at"] = deadline
                appointment_row["cancel_reason"] = "SUBMISSION_DEADLINE_EXPIRED"
                appointment_row["updated_at"] = deadline

    for index in submission_review_indices:
        _add_submission(index, "review")
    for index in submission_approved_indices:
        _add_submission(index, "approved")
    for index in submission_expired_indices:
        _add_submission(index, "expired")

    p3_manifest_ids = {
        "submission.review_attempt_id": submission_ids_by_index[submission_review_indices[0]][
            "attempt_id"
        ],
        "submission.review_submission_id": submission_ids_by_index[submission_review_indices[0]][
            "submission_id"
        ],
        "submission.review_version_id": submission_ids_by_index[submission_review_indices[0]][
            "version_id"
        ],
        "submission.approved_attempt_id": submission_ids_by_index[submission_approved_indices[0]][
            "attempt_id"
        ],
        "submission.approved_version_id": submission_ids_by_index[submission_approved_indices[0]][
            "version_id"
        ],
        "submission.expired_attempt_id": submission_ids_by_index[submission_expired_indices[0]][
            "attempt_id"
        ],
        "submission.expired_version_id": submission_ids_by_index[submission_expired_indices[0]][
            "version_id"
        ],
        "submission.dossier_login": "volteacher2",
    }

    # --- persist all bulk rows in dependency order ------------------------
    with database.write_session() as session:
        _bulk_insert(session, ThesisTopic, rows_topic)
        _bulk_insert(session, ThesisTopicDegree, rows_topic_degree)
        _bulk_insert(session, ThesisTopicCoadvisor, rows_topic_coadvisor)
        _bulk_insert(session, ThesisTopicExternalAdvisor, rows_topic_external)
        _bulk_insert(session, ConfidentialityRequest, rows_confidentiality)
        _bulk_insert(session, TopicRequest, rows_request)

        _bulk_insert(session, Thesis, rows_thesis)
        _bulk_insert(session, ThesisDegree, rows_thesis_degree)
        _bulk_insert(session, ThesisSupervisor, rows_thesis_supervisor)
        _bulk_insert(session, ThesisAgreement, rows_agreement)
        _bulk_insert(session, EligibilityDecision, rows_eligibility)
        _bulk_insert(session, RegistrarEvent, rows_event)
        _bulk_insert(session, TermEnrolment, rows_term_enrolment)
        _bulk_insert(session, ThesisAttempt, rows_attempt)
        _bulk_insert(session, ThesisTermOutcome, rows_outcome)

        _bulk_insert(session, CommitteeRun, rows_committee_run)
        _bulk_insert(session, Committee, rows_committee)
        for old_committee_id, new_committee_id in superseded_links.items():
            session.execute(
                update(Committee)
                .where(Committee.id == old_committee_id)
                .values(superseded_by_id=new_committee_id)
            )
        _bulk_insert(session, CommitteeMember, rows_member)
        _bulk_insert(session, SchedulingRun, rows_scheduling_run)
        _bulk_insert(session, DefenceAppointment, rows_appointment)
        _bulk_insert(session, CommitteeIssue, rows_issue)
        _bulk_insert(session, CommitteeReplacement, rows_replacement)
        _bulk_insert(session, Submission, rows_submission)
        _bulk_insert(session, SubmissionVersion, rows_submission_version)
        _bulk_insert(session, FileObject, rows_file_object)
        _bulk_insert(session, CheckResult, rows_check)
        _bulk_insert(session, Evaluation, rows_evaluation)
        _bulk_insert(session, PrivateApproverNotice, rows_notice)
        _bulk_insert(session, SubmissionAccessGrant, rows_grant)

    # Add representative blackouts through the reference service on unused room/slot pairs.
    _create_representative_blackouts(context, spec, reference)

    summary = {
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
        "scheduling_runs": 4,
        "committee_runs": 4,
        "issues": spec.issues,
        "replacements": spec.replacements,
        "pending_replacements": spec.pending_replacements,
        "submissions": spec.submissions,
        "submission_versions": spec.submission_versions,
        "active_versions": spec.submissions,
        "superseded_versions": spec.superseded_versions,
        "file_objects": spec.file_objects,
        "stored_file_bytes": stored_file_bytes,
        "under_review_submissions": spec.submission_review,
        "approved_submissions": spec.submission_approved,
        "expired_submissions": spec.submission_expired,
        "approved_checks": spec.approved_checks,
        "approved_evaluations": spec.approved_evaluations,
        "private_notices": spec.private_notices,
        "active_access_grants": spec.active_access_grants,
    }
    return summary, p3_manifest_ids


def _organisations() -> tuple[str, ...]:
    from backend.cli.volume.specs import ORGANISATIONS

    return ORGANISATIONS


def _create_representative_blackouts(
    context: FixtureContext,
    spec: VolumeSpec,
    reference: ReferenceIds,
) -> None:
    """Create two blackouts on unused late slots without disturbing appointments."""

    from backend.modules.reference.schemas import RoomBlackoutCreate

    with context.database.read_session() as session:
        used = set(session.scalars(select(DefenceAppointment.slot_id)).all())
        existing_blackouts = list(session.scalars(select(RoomBlackout)).all())
        existing_keys = {(row.room_id, row.slot_id) for row in existing_blackouts}
        for call_key, room_code in (("t2", ROOMS[0].code), ("t2", ROOMS[1].code)):
            room_id = reference.room_ids[room_code]
            candidate = next(
                (
                    slot_id
                    for slot_id in reversed(reference.slots_by_call[call_key])
                    if slot_id not in used and (room_id, slot_id) not in existing_keys
                ),
                None,
            )
            if candidate is None:
                continue
            context.reference.create_room_blackouts(
                context.actor,
                call_id=reference.call_ids[call_key],
                payload=RoomBlackoutCreate(
                    room_id=room_id,
                    slot_ids=[candidate],
                    reason="Manteniment preventiu de la sala",
                ),
                context=context.request,
            )
            existing_keys.add((room_id, candidate))


def apply_volume(
    database: Any,
    settings: Settings,
    *,
    anchor: Any,
    seed: int = 0,
    scale: int = 1,
    dry_run: bool = False,
) -> VolumeManifest:
    from backend.cli.volume.specs import DEFAULT_SEED

    if not isinstance(anchor, date):
        raise VolumeError("The volume fixture anchor must be a date.")
    active_seed = seed or DEFAULT_SEED
    spec = VolumeSpec(anchor=anchor, seed=active_seed, scale=scale)
    if dry_run:
        return VolumeManifest(
            anchor=spec.anchor.isoformat(),
            seed=spec.seed,
            scale=spec.scale,
            summary={
                "teachers": spec.teachers,
                "students": spec.students,
                "topics": spec.topics,
                "requests": spec.requests,
                "theses": spec.theses,
                "committees": spec.theses + spec.additional_theses,
                "appointments": spec.theses + spec.additional_theses,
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
                "active_appointments": spec.active_appointments,
                "cancelled_appointments": spec.cancelled_appointments,
            },
        )
    manifest = load_volume_manifest(settings)
    if (
        manifest.profile == "volume"
        and manifest.anchor == spec.anchor.isoformat()
        and manifest.seed == spec.seed
        and manifest.scale == spec.scale
        and manifest.ids.get("representative.thesis_id")
    ):
        from backend.cli.volume.verify import run_volume_checks

        results = run_volume_checks(database, settings, spec, manifest)
        failed = [result for result in results if not result.ok]
        if not failed:
            return manifest
        raise VolumeError(
            "The existing volume fixture does not match its manifest: "
            + "; ".join(f"{item.name} ({item.detail})" for item in failed[:5])
        )
    if manifest.anchor or manifest.seed:
        raise VolumeError(
            "A different volume manifest exists. Run `make volume-up` to reset the volume stack."
        )
    schema = inspect_schema(database)
    _create_admin(database, settings, spec)
    context = build_context(
        database,
        settings,
        actor_login="voladmin",
        anchor=spec.anchor,
    )
    reference = _ensure_reference(context, spec)
    persona_accounts = _create_persona_accounts(context, database, spec, reference)
    people = _insert_bulk_people(database, spec, reference, persona_accounts, _now(spec))
    representative = _representative_workflow(
        context,
        spec,
        reference,
        thesis_index=spec.representative_index,
    )
    summary, p3_manifest_ids = _bulk_populate(
        database,
        settings,
        context,
        spec,
        reference,
        persona_accounts,
        representative,
        people,
    )
    ids = {f"representative.{key}": value for key, value in representative.items()}
    ids.update(p3_manifest_ids)
    manifest = VolumeManifest(
        version=1,
        profile="volume",
        anchor=spec.anchor.isoformat(),
        seed=spec.seed,
        scale=spec.scale,
        schema_head=schema.head_revision,
        summary=summary,
        ids=ids,
    )
    save_volume_manifest(settings, manifest)
    return manifest


def volume_manifest_file(settings: Settings) -> Path:
    from backend.cli.volume.manifest import volume_manifest_path

    return volume_manifest_path(settings)
