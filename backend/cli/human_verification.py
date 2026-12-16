"""Create and inspect the disposable human-verification environment.

This command is intentionally development-only. It creates known accounts,
degrees, and minimum reference data for the manual verification plan. It must
never be used against a shared or production database.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from backend.cli.seed import seed_database
from backend.config import Settings, settings
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.mfa import new_mfa_secret, provisioning_uri
from backend.modules.identity.models import RoleAssignment, User, UserStatus
from backend.modules.identity.passwords import hash_password, verify_password
from backend.modules.identity.roles import ROLE_PROFILE_TYPE, Role
from backend.modules.people.models import (
    ExternalPerson,
    Person,
    Staff,
    Student,
    Teacher,
    TeacherArea,
    TeacherDegree,
)
from backend.modules.people.topic_access import ensure_student_topic_request_access
from backend.modules.reference.models import Degree, DoubleDegreeBase, KnowledgeArea
from backend.platform.crypto import decrypt_text, encrypt_text
from backend.platform.db import Database
from backend.platform.schema import require_current_schema
from backend.shared.domain import DegreeKind, DegreeLevel, RecordStatus
from backend.shared.time import utc_now

PASSWORD = "test-0000-ppp"
PASSWORD_NOTE = "Shared disposable password for every human-verification account."


@dataclass(frozen=True)
class AccountSpec:
    login_id: str
    email: str
    first_name: str
    last_name: str
    profile: str
    roles: tuple[Role, ...] = ()
    degree_code: str | None = None
    locale: str = "ca"
    mfa: bool = False


ACCOUNTS: tuple[AccountSpec, ...] = (
    AccountSpec(
        "admin",
        "admin@example.com",
        "Admin",
        "Human",
        "STAFF",
        roles=(Role.SUPERUSER,),
        locale="ca",
        mfa=True,
    ),
    AccountSpec(
        "vice",
        "vice@example.com",
        "Vice",
        "Human",
        "TEACHER",
        roles=(Role.VICEDEAN,),
        locale="ca",
    ),
    AccountSpec(
        "teacher1",
        "teacher1@example.com",
        "Owner",
        "Teacher",
        "TEACHER",
        locale="ca",
    ),
    AccountSpec(
        "teacher2",
        "teacher2@example.com",
        "Co",
        "Teacher",
        "TEACHER",
        locale="en",
    ),
    AccountSpec(
        "clerk",
        "clerk@example.com",
        "Clerk",
        "Human",
        "STAFF",
        locale="ca",
    ),
    AccountSpec(
        "clerkadmin",
        "clerkadmin@example.com",
        "Clerk",
        "Admin",
        "STAFF",
        roles=(Role.CLERK_ADMIN,),
        locale="en",
        mfa=True,
    ),
    AccountSpec(
        "stud1",
        "stud1@example.com",
        "Student",
        "One",
        "STUDENT",
        degree_code="GINF",
        locale="ca",
    ),
    AccountSpec(
        "stud2",
        "stud2@example.com",
        "Student",
        "Two",
        "STUDENT",
        degree_code="GINF",
        locale="en",
    ),
    AccountSpec(
        "stud3",
        "stud3@example.com",
        "Student",
        "Three",
        "STUDENT",
        degree_code="GINF",
        locale="ca",
    ),
    AccountSpec(
        "stud4",
        "stud4@example.com",
        "Student",
        "Double",
        "STUDENT",
        degree_code="DDST",
        locale="en",
    ),
)


def _get_or_create_person(session: Session, spec: AccountSpec) -> Person:
    person = session.scalar(select(Person).where(Person.email == spec.email))
    if person is None:
        person = Person(
            first_name=spec.first_name,
            last_name=spec.last_name,
            email=spec.email,
        )
        session.add(person)
        session.flush()
    else:
        person.first_name = spec.first_name
        person.last_name = spec.last_name
    return person


def _ensure_staff(session: Session, person: Person) -> Staff:
    staff = session.scalar(select(Staff).where(Staff.person_id == person.id))
    if staff is None:
        staff = Staff(person_id=person.id, status=RecordStatus.ACTIVE.value)
        session.add(staff)
    else:
        staff.status = RecordStatus.ACTIVE.value
    session.flush()
    return staff


def _ensure_teacher(session: Session, person: Person) -> Teacher:
    teacher = session.scalar(select(Teacher).where(Teacher.person_id == person.id))
    if teacher is None:
        teacher = Teacher(person_id=person.id, status=RecordStatus.ACTIVE.value)
        session.add(teacher)
    else:
        teacher.status = RecordStatus.ACTIVE.value
    session.flush()
    return teacher


def _ensure_student(
    session: Session,
    person: Person,
    *,
    degree: Degree,
    registrar_user_id: str,
) -> Student:
    student = session.scalar(select(Student).where(Student.person_id == person.id))
    if student is None:
        student = Student(
            person_id=person.id,
            degree_id=degree.id,
            registrar_user_id=registrar_user_id,
            status=RecordStatus.ACTIVE.value,
        )
        session.add(student)
    else:
        student.degree_id = degree.id
        student.registrar_user_id = registrar_user_id
        student.status = RecordStatus.ACTIVE.value
    session.flush()
    ensure_student_topic_request_access(session, student_id=student.id)
    return student


def _ensure_degree(
    session: Session,
    *,
    code: str,
    name: str,
    level: DegreeLevel,
    kind: DegreeKind,
    tfe_credits: int | None,
) -> Degree:
    degree = session.scalar(select(Degree).where(Degree.code == code))
    if degree is None:
        degree = Degree(
            code=code,
            name=name,
            level=level.value,
            kind=kind.value,
            tfe_credits=tfe_credits,
            status=RecordStatus.ACTIVE.value,
        )
        session.add(degree)
        session.flush()
    else:
        degree.name = name
        degree.level = level.value
        degree.kind = kind.value
        degree.tfe_credits = tfe_credits
        degree.status = RecordStatus.ACTIVE.value
    return degree


def _ensure_double_degree_bases(
    session: Session,
    double_degree: Degree,
    base_degrees: tuple[Degree, Degree],
) -> None:
    existing = list(
        session.scalars(
            select(DoubleDegreeBase)
            .where(DoubleDegreeBase.double_degree_id == double_degree.id)
            .order_by(DoubleDegreeBase.position)
        ).all()
    )
    expected_ids = [base.id for base in base_degrees]
    if [row.base_degree_id for row in existing] == expected_ids:
        return
    if existing:
        session.execute(
            delete(DoubleDegreeBase).where(DoubleDegreeBase.double_degree_id == double_degree.id)
        )
    for position, base in enumerate(base_degrees, start=1):
        session.add(
            DoubleDegreeBase(
                double_degree_id=double_degree.id,
                base_degree_id=base.id,
                position=position,
            )
        )
    session.flush()


def _ensure_teacher_degree(
    session: Session,
    teacher: Teacher,
    degree: Degree,
) -> None:
    link = session.scalar(
        select(TeacherDegree).where(
            TeacherDegree.teacher_id == teacher.id,
            TeacherDegree.degree_id == degree.id,
        )
    )
    if link is None:
        session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree.id))


def _ensure_teacher_area(
    session: Session,
    teacher: Teacher,
    area: KnowledgeArea,
) -> None:
    link = session.scalar(
        select(TeacherArea).where(
            TeacherArea.teacher_id == teacher.id,
            TeacherArea.area_id == area.id,
        )
    )
    if link is None:
        session.add(TeacherArea(teacher_id=teacher.id, area_id=area.id))


def _ensure_user(
    session: Session,
    spec: AccountSpec,
    person: Person,
    *,
    mfa_secrets: dict[str, str],
) -> User:
    user = identity_repository.get_user_by_login_id(session, spec.login_id)
    if user is None:
        user = identity_repository.get_user_by_email(session, spec.email)
    if user is None:
        user = User(
            person_id=person.id,
            login_id=spec.login_id,
            locale=spec.locale,
            status=UserStatus.ACTIVE.value,
        )
        session.add(user)
        session.flush()
    else:
        user.login_id = spec.login_id
        user.person_id = person.id
        user.locale = spec.locale
        user.status = UserStatus.ACTIVE.value

    if not verify_password(PASSWORD, user.password_hash):
        user.password_hash = hash_password(PASSWORD)
        user.password_updated_at = utc_now()
    user.must_change_password = False
    user.failed_login_count = 0
    user.locked_until = None
    user.disabled_reason = None
    user.disabled_at = None
    user.access_expires_at = None

    if spec.mfa:
        secret = (
            decrypt_text(
                user.mfa_secret_encrypted, secret_key=settings.secret_key.get_secret_value()
            )
            if user.mfa_secret_encrypted
            else new_mfa_secret()
        )
        user.mfa_secret_encrypted = encrypt_text(
            secret,
            secret_key=settings.secret_key.get_secret_value(),
        )
        user.mfa_enabled = True
        user.mfa_required = True
        user.mfa_confirmed_at = utc_now()
        mfa_secrets[spec.login_id] = secret
    else:
        user.mfa_enabled = False
        user.mfa_required = False
        user.mfa_secret_encrypted = None
        user.mfa_confirmed_at = None

    session.execute(delete(RoleAssignment).where(RoleAssignment.user_id == user.id))
    for role in spec.roles:
        session.add(
            RoleAssignment(
                user_id=user.id,
                profile_type=ROLE_PROFILE_TYPE[role],
                role=role.value,
            )
        )
    session.flush()
    return user


def _ensure_external_advisor(session: Session) -> ExternalPerson:
    email = "external1@example.com"
    person = session.scalar(select(Person).where(Person.email == email))
    if person is None:
        person = Person(
            first_name="External",
            last_name="Advisor",
            email=email,
        )
        session.add(person)
        session.flush()
    external = session.scalar(select(ExternalPerson).where(ExternalPerson.person_id == person.id))
    if external is None:
        external = ExternalPerson(
            person_id=person.id,
            organisation="External Labs",
            status=RecordStatus.ACTIVE.value,
        )
        session.add(external)
    else:
        external.organisation = "External Labs"
        external.status = RecordStatus.ACTIVE.value
    session.flush()
    return external


def apply_fixture(database: Database) -> dict[str, str]:
    """Create or repair the human-verification accounts and minimum data."""

    mfa_secrets: dict[str, str] = {}
    seed_database(database, include_people=False, include_master_degree=False)
    with database.write_session() as session:
        ginf = _ensure_degree(
            session,
            code="GINF",
            name="Degree in Computer Engineering",
            level=DegreeLevel.UNDERGRADUATE,
            kind=DegreeKind.SINGLE,
            tfe_credits=18,
        )
        gtic = _ensure_degree(
            session,
            code="GTIC",
            name="Degree in ICT Systems",
            level=DegreeLevel.UNDERGRADUATE,
            kind=DegreeKind.SINGLE,
            tfe_credits=20,
        )
        ddst = _ensure_degree(
            session,
            code="DDST",
            name="Double Degree in Computer Engineering and ICT Systems",
            level=DegreeLevel.UNDERGRADUATE,
            kind=DegreeKind.DOUBLE,
            tfe_credits=None,
        )
        _ensure_double_degree_bases(session, ddst, (ginf, gtic))
        degrees = {"GINF": ginf, "DDST": ddst}

        areas = {
            code: session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == code))
            for code in ("CS", "SE", "DS")
        }
        cs_area = areas["CS"]
        se_area = areas["SE"]
        if cs_area is None or se_area is None:
            raise RuntimeError("Seed areas CS and SE are required.")

        teachers: dict[str, Teacher] = {}
        students: dict[str, Student] = {}
        for spec in ACCOUNTS:
            person = _get_or_create_person(session, spec)
            if spec.profile == "STAFF":
                _ensure_staff(session, person)
            elif spec.profile == "TEACHER":
                teachers[spec.login_id] = _ensure_teacher(session, person)
            elif spec.profile == "STUDENT":
                degree = degrees.get(spec.degree_code or "")
                if degree is None:
                    raise RuntimeError(f"Unknown fixture degree {spec.degree_code!r}")
                students[spec.login_id] = _ensure_student(
                    session,
                    person,
                    degree=degree,
                    registrar_user_id=f"REG-{spec.login_id.upper()}",
                )
            _ensure_user(session, spec, person, mfa_secrets=mfa_secrets)

        teacher1 = teachers["teacher1"]
        teacher2 = teachers["teacher2"]
        _ensure_teacher_degree(session, teacher1, ginf)
        _ensure_teacher_degree(session, teacher2, gtic)
        _ensure_teacher_area(session, teacher1, cs_area)
        _ensure_teacher_area(session, teacher2, se_area)
        _ensure_external_advisor(session)
        session.flush()

    return mfa_secrets


def _account_rows(database: Database) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    with database.read_session() as session:
        for spec in ACCOUNTS:
            user = identity_repository.get_user_by_login_id(session, spec.login_id)
            if user is None:
                rows.append(
                    {
                        "login_id": spec.login_id,
                        "password": PASSWORD,
                        "roles": "(missing)",
                        "locale": spec.locale,
                        "mfa": "missing",
                    }
                )
                continue
            roles = identity_repository.roles_for_user(session, user.id)
            mfa = "disabled"
            if user.mfa_enabled and user.mfa_secret_encrypted:
                mfa = decrypt_text(
                    user.mfa_secret_encrypted,
                    secret_key=settings.secret_key.get_secret_value(),
                )
            rows.append(
                {
                    "login_id": user.login_id,
                    "password": PASSWORD,
                    "roles": ", ".join(sorted(role.value for role in roles)),
                    "locale": user.locale,
                    "mfa": mfa,
                }
            )
    return rows


def _print_accounts(database: Database) -> None:
    rows = _account_rows(database)
    print(PASSWORD_NOTE)
    print()
    headers = ("login", "password", "roles", "locale", "MFA secret")
    print("  ".join(headers))
    print("  ".join("-" * len(header) for header in headers))
    for row in rows:
        print(
            f"{row['login_id']:<10}  {row['password']:<13}  "
            f"{row['roles']:<28}  {row['locale']:<6}  {row['mfa']}"
        )
    print()
    print("TOTP provisioning URIs:")
    with database.read_session() as session:
        for spec in ACCOUNTS:
            if not spec.mfa:
                continue
            user = identity_repository.get_user_by_login_id(session, spec.login_id)
            if user is None or not user.mfa_secret_encrypted:
                continue
            secret = decrypt_text(
                user.mfa_secret_encrypted,
                secret_key=settings.secret_key.get_secret_value(),
            )
            print(
                f"  {user.login_id}: "
                f"{provisioning_uri(secret, email=user.email, issuer=settings.app_name)}"
            )


def _guard(settings_value: Settings) -> None:
    if settings_value.environment not in {"development", "test"}:
        raise SystemExit(
            "The human-verification fixture is development/test only; "
            f"current environment is {settings_value.environment!r}."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("fixture", help="Create or repair the fixture data")
    subparsers.add_parser("accounts", help="Print the fixture accounts and MFA secrets")
    args = parser.parse_args()

    _guard(settings)
    database = Database(settings.database_url)
    try:
        require_current_schema(database)
        if args.command == "fixture":
            secrets = apply_fixture(database)
            _print_accounts(database)
            print()
            print(f"MFA accounts: {', '.join(sorted(secrets)) or 'none'}")
        else:
            _print_accounts(database)
    finally:
        database.dispose()


if __name__ == "__main__":
    main()
