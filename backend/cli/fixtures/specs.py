"""Declarative data for the P2.9 human fixture tool."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from backend.modules.identity.roles import Role
from backend.shared.domain import DefenceCallKind, DegreeKind, DegreeLevel, RecordStatus

PASSWORD = "test-0000-ppp"
MFA_LOGINS = frozenset({"admin", "clerkadmin"})


@dataclass(frozen=True)
class RoleSpec:
    role: Role
    degree_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class PersonaSpec:
    login_id: str
    email: str
    first_name: str
    last_name: str
    locale: str = "ca"
    staff: bool = False
    teacher_full_time: bool | None = None
    teacher_area_codes: tuple[str, ...] = ()
    teacher_degree_codes: tuple[str, ...] = ()
    student_degree_code: str | None = None
    registrar_user_id: str | None = None
    id_card_number: str | None = None
    roles: tuple[RoleSpec, ...] = ()
    mfa: bool = False
    external_organisation: str | None = None


@dataclass(frozen=True)
class DegreeSpec:
    code: str
    name: str
    level: DegreeLevel
    kind: DegreeKind
    tfe_credits: int | None
    base_codes: tuple[str, ...] = ()


@dataclass(frozen=True)
class AreaSpec:
    code: str
    name: str
    description: str


@dataclass(frozen=True)
class RoomSpec:
    code: str
    name: str
    concurrent_defences: int
    status: RecordStatus = RecordStatus.ACTIVE


@dataclass(frozen=True)
class PatternSpec:
    call_code: str
    start_date_offset: int
    end_date_offset: int
    excluded_offsets: tuple[int, ...] = ()


@dataclass(frozen=True)
class BlackoutSpec:
    room_code: str
    call_code: str
    date_offset: int
    start_time: time
    reason: str


PERSONAS: tuple[PersonaSpec, ...] = (
    PersonaSpec(
        "admin",
        "admin@example.com",
        "Admin",
        "Human",
        staff=True,
        roles=(RoleSpec(Role.SUPERUSER),),
        mfa=True,
    ),
    PersonaSpec(
        "clerkadmin",
        "clerkadmin@example.com",
        "Clerk",
        "Admin",
        locale="en",
        staff=True,
        roles=(RoleSpec(Role.CLERK_ADMIN),),
        mfa=True,
    ),
    PersonaSpec(
        "clerk",
        "clerk@example.com",
        "Clerk",
        "Human",
        staff=True,
    ),
    PersonaSpec(
        "vice",
        "vice@example.com",
        "Vice",
        "Human",
        teacher_full_time=False,
        roles=(RoleSpec(Role.VICEDEAN),),
    ),
    PersonaSpec(
        "coord",
        "coord@example.com",
        "Coordinator",
        "Human",
        locale="en",
        teacher_full_time=False,
        roles=(RoleSpec(Role.DEGREE_COORDINATOR, ("GINF",)),),
    ),
    PersonaSpec(
        "teacher1",
        "teacher1@example.com",
        "Owner",
        "Teacher",
        teacher_full_time=True,
        teacher_area_codes=("CS",),
        teacher_degree_codes=("GINF",),
    ),
    PersonaSpec(
        "teacher2",
        "teacher2@example.com",
        "Co",
        "Teacher",
        locale="en",
        teacher_full_time=False,
        teacher_area_codes=("SE",),
        teacher_degree_codes=("GTIC",),
    ),
    PersonaSpec(
        "teacher3",
        "teacher3@example.com",
        "President",
        "Teacher",
        teacher_full_time=True,
        teacher_area_codes=("CS",),
        teacher_degree_codes=("GINF",),
    ),
    PersonaSpec(
        "teacher4",
        "teacher4@example.com",
        "First",
        "Vocal",
        locale="en",
        teacher_full_time=True,
        teacher_area_codes=("SE",),
        teacher_degree_codes=("GTIC",),
    ),
    PersonaSpec(
        "teacher5",
        "teacher5@example.com",
        "Second",
        "Vocal",
        teacher_full_time=True,
        teacher_area_codes=("DS",),
    ),
    PersonaSpec(
        "teacher6",
        "teacher6@example.com",
        "Replacement",
        "Teacher",
        locale="en",
        teacher_full_time=True,
        teacher_area_codes=("CS",),
        teacher_degree_codes=("GINF",),
    ),
    PersonaSpec(
        "teacher7",
        "teacher7@example.com",
        "Replacement",
        "Vocal",
        teacher_full_time=True,
        teacher_area_codes=("DS",),
    ),
    PersonaSpec(
        "stud1",
        "stud1@example.com",
        "Student",
        "One",
        student_degree_code="GINF",
        registrar_user_id="HV-REG-STUD1",
        id_card_number="HV-ID-1",
    ),
    PersonaSpec(
        "stud2",
        "stud2@example.com",
        "Student",
        "Two",
        locale="en",
        student_degree_code="GINF",
        registrar_user_id="HV-REG-STUD2",
        id_card_number="HV-ID-2",
    ),
    PersonaSpec(
        "stud3",
        "stud3@example.com",
        "Student",
        "Three",
        student_degree_code="GINF",
        registrar_user_id="HV-REG-STUD3",
        id_card_number="HV-ID-3",
    ),
    PersonaSpec(
        "stud4",
        "stud4@example.com",
        "Student",
        "Double",
        locale="en",
        student_degree_code="DDST",
        registrar_user_id="HV-REG-STUD4",
        id_card_number="HV-ID-4",
    ),
    PersonaSpec(
        "stud5",
        "stud5@example.com",
        "Student",
        "Late",
        student_degree_code="GINF",
        registrar_user_id="HV-REG-STUD5",
        id_card_number="HV-ID-5",
    ),
    PersonaSpec(
        "external1",
        "external1@example.com",
        "External",
        "Advisor",
        external_organisation="External Labs",
    ),
)

DEGREES: tuple[DegreeSpec, ...] = (
    DegreeSpec(
        "GINF",
        "Degree in Computer Engineering",
        DegreeLevel.UNDERGRADUATE,
        DegreeKind.SINGLE,
        18,
    ),
    DegreeSpec(
        "GTIC",
        "Degree in ICT Systems",
        DegreeLevel.UNDERGRADUATE,
        DegreeKind.SINGLE,
        20,
    ),
    DegreeSpec(
        "DDST",
        "Double Degree in Computer Engineering and ICT Systems",
        DegreeLevel.UNDERGRADUATE,
        DegreeKind.DOUBLE,
        None,
        ("GINF", "GTIC"),
    ),
)

AREAS: tuple[AreaSpec, ...] = (
    AreaSpec("CS", "Computer Science", "Algorithms, systems, and theory of computation."),
    AreaSpec("SE", "Software Engineering", "Software construction, architecture, and quality."),
    AreaSpec("DS", "Data Science", "Data management, analytics, and machine learning."),
)

ROOMS: tuple[RoomSpec, ...] = (
    RoomSpec("HV-R1", "Human fixture room 1", 1),
    RoomSpec("HV-R2", "Human fixture room 2", 2),
    RoomSpec("HV-R3", "Human fixture room 3 (disabled)", 1, RecordStatus.DISABLED),
)

PATTERNS: tuple[PatternSpec, ...] = (
    PatternSpec("HV-ORD", 30, 34, (32,)),
    PatternSpec("HV-ADD", 46, 48),
)

BLACKOUT = BlackoutSpec(
    room_code="HV-R1",
    call_code="HV-ORD",
    date_offset=31,
    start_time=time(10, 0),
    reason="Maintenance",
)


def _at(day: date, hour: int, minute: int, timezone: ZoneInfo) -> datetime:
    return datetime.combine(day, time(hour, minute), tzinfo=timezone)


def anchor_today(timezone_name: str) -> date:
    return datetime.now(ZoneInfo(timezone_name)).date()


def year_spec(anchor: date) -> dict[str, object]:
    return {
        "code": "HV-2026-2027",
        "name": "Human fixture academic year",
        "starts_on": anchor - timedelta(days=200),
        "ends_on": anchor + timedelta(days=200),
    }


def term_specs(anchor: date, timezone_name: str) -> tuple[dict[str, object], ...]:
    tz = ZoneInfo(timezone_name)
    return (
        {
            "code": "HV-T0",
            "name": "Human fixture past term",
            "sequence": 1,
            "starts_on": anchor - timedelta(days=180),
            "ends_on": anchor - timedelta(days=61),
            "inscription_deadline": _at(anchor - timedelta(days=120), 23, 59, tz),
            "enrolment_opens_at": _at(anchor - timedelta(days=170), 8, 0, tz),
            "enrolment_closes_at": _at(anchor - timedelta(days=150), 23, 59, tz),
        },
        {
            "code": "HV-T1",
            "name": "Human fixture current term",
            "sequence": 2,
            "starts_on": anchor - timedelta(days=30),
            "ends_on": anchor + timedelta(days=60),
            "inscription_deadline": _at(anchor + timedelta(days=5), 23, 59, tz),
            "enrolment_opens_at": _at(anchor - timedelta(days=14), 8, 0, tz),
            "enrolment_closes_at": _at(anchor + timedelta(days=7), 23, 59, tz),
        },
        {
            "code": "HV-T2",
            "name": "Human fixture future term",
            "sequence": 3,
            "starts_on": anchor + timedelta(days=61),
            "ends_on": anchor + timedelta(days=180),
            "inscription_deadline": _at(anchor + timedelta(days=120), 23, 59, tz),
            "enrolment_opens_at": _at(anchor + timedelta(days=100), 8, 0, tz),
            "enrolment_closes_at": _at(anchor + timedelta(days=120), 23, 59, tz),
        },
    )


def call_specs(anchor: date, timezone_name: str) -> tuple[dict[str, object], ...]:
    tz = ZoneInfo(timezone_name)
    return (
        {
            "code": "HV-ORD",
            "name": "Human fixture ordinary call",
            "kind": DefenceCallKind.ORDINARY,
            "submission_deadline": _at(anchor + timedelta(days=15), 23, 59, tz),
            "enrolment_opens_at": _at(anchor - timedelta(days=14), 8, 0, tz),
            "enrolment_closes_at": _at(anchor + timedelta(days=7), 23, 59, tz),
            "defence_starts_on": anchor + timedelta(days=30),
            "defence_ends_on": anchor + timedelta(days=44),
            "consecutive_service_limit": 3,
            "max_simultaneous_defences": 2,
            "solver_time_limit_seconds": 120,
            "issue_cutoff_weeks": 2,
        },
        {
            "code": "HV-ADD",
            "name": "Human fixture additional call",
            "kind": DefenceCallKind.ADDITIONAL,
            "submission_deadline": _at(anchor + timedelta(days=45), 23, 59, tz),
            "enrolment_opens_at": _at(anchor + timedelta(days=16), 8, 0, tz),
            "enrolment_closes_at": _at(anchor + timedelta(days=30), 23, 59, tz),
            "defence_starts_on": anchor + timedelta(days=46),
            "defence_ends_on": anchor + timedelta(days=60),
            "consecutive_service_limit": 3,
            "max_simultaneous_defences": 2,
            "solver_time_limit_seconds": 120,
            "issue_cutoff_weeks": 2,
        },
    )
