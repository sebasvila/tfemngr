"""End-to-end foundation smoke: login, data, audit, authorization, and email.

Run against a fresh Compose stack after creating the bootstrap superuser:

    TFEM_BOOTSTRAP_PASSWORD='Smoke-Initial-2026!Aa' \
      docker compose -f deploy/compose.yaml run --rm \
      -e TFEM_BOOTSTRAP_PASSWORD \
      api python -m backend.cli.bootstrap \
      --login-id admin --email admin@example.com \
      --first-name System --last-name Administrator

    python tools/e2e/foundation_smoke.py
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pyotp
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ["docker", "compose", "-f", "deploy/compose.yaml", "--profile", "dev"]
API = os.environ.get("TFEM_SMOKE_API", "http://127.0.0.1:8080")
MAILPIT = os.environ.get("TFEM_SMOKE_MAILPIT", "http://127.0.0.1:8025")
ADMIN_EMAIL = "admin@example.com"
ADMIN_INITIAL = "Smoke-Initial-2026!Aa"
ADMIN_FINAL = "Smoke-Final-2026!Bb"
CLERK_PASSWORD = "Clerk-Smoke-2026!Aa"
TEACHER_PASSWORD = "Teacher-Smoke-2026!Aa"
STUDENT_PASSWORD = "Student-Smoke-2026!Aa"


def check(response: requests.Response, status: int, label: str) -> requests.Response:
    print(f"{label}: {response.status_code}")
    if response.status_code != status:
        print(response.text)
        raise SystemExit(f"{label} returned {response.status_code}, expected {status}")
    return response


def csrf(session: requests.Session) -> dict[str, str]:
    return {"X-CSRF-Token": session.cookies["tfemngr_csrf"]}


def login(session: requests.Session, email: str, password: str) -> dict:
    response = check(
        session.post(
            f"{API}/api/v1/auth/login",
            json={"login_id": email.split("@", 1)[0], "password": password},
        ),
        200,
        f"login {email}",
    )
    return response.json()


def login_with_mfa(email: str, password: str) -> requests.Session:
    session = requests.Session()
    state = login(session, email, password)
    if state["next_step"] == "MFA_SETUP":
        setup = check(
            session.post(f"{API}/api/v1/auth/mfa/setup", headers=csrf(session)),
            200,
            f"start MFA setup for {email}",
        ).json()
        state = check(
            session.post(
                f"{API}/api/v1/auth/mfa/enable",
                headers=csrf(session),
                json={"code": pyotp.TOTP(setup["secret"]).now()},
            ),
            200,
            f"enable MFA for {email}",
        ).json()
    assert state["next_step"] is None, state
    return session


def wait_for_event(session: requests.Session, event_id: str, status: str) -> dict:
    deadline = time.monotonic() + 30
    body: dict = {}
    while time.monotonic() < deadline:
        body = check(
            session.get(f"{API}/api/v1/admin/outbox/events/{event_id}"),
            200,
            f"read outbox event {event_id}",
        ).json()
        if body["status"] == status:
            return body
        time.sleep(0.5)
    raise SystemExit(f"outbox event {event_id} did not reach {status}: {body}")


def wait_for_scheduling_run(
    session: requests.Session,
    run_id: str,
    timeout: float = 120,
) -> dict:
    deadline = time.monotonic() + timeout
    body: dict = {}
    while time.monotonic() < deadline:
        body = check(
            session.get(f"{API}/api/v1/scheduling-runs/{run_id}"),
            200,
            f"read scheduling run {run_id}",
        ).json()
        if body["status"] not in {"PENDING", "RUNNING"}:
            return body
        time.sleep(0.5)
    raise SystemExit(f"scheduling run {run_id} did not finish: {body}")


def wait_for_mail(recipient: str, timeout: float = 30) -> list[dict]:
    deadline = time.monotonic() + timeout
    messages: list[dict] = []
    while time.monotonic() < deadline:
        response = requests.get(
            f"{MAILPIT}/api/v1/messages",
            params={"limit": 200},
            timeout=3,
        )
        if response.status_code == 200:
            messages = [
                message
                for message in response.json().get("messages", [])
                if any(recipient in str(to) for to in message.get("To", []))
            ]
            if messages:
                return messages
        time.sleep(0.5)
    raise SystemExit(f"no Mailpit message arrived for {recipient}")


def expected_schema_revision() -> str:
    result = subprocess.run(
        [
            *COMPOSE,
            "exec",
            "-T",
            "api",
            "python",
            "-c",
            "from backend.platform.schema import head_revision; print(head_revision())",
        ],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        raise SystemExit("schema head query failed")
    return result.stdout.strip()


def create_and_assign(
    admin: requests.Session,
    *,
    email: str,
    name: str,
    password: str,
    role: str,
) -> requests.Session:
    created = check(
        admin.post(
            f"{API}/api/v1/admin/users",
            headers=csrf(admin),
            json={
                "login_id": email.split("@", 1)[0],
                "first_name": name.split(" ", 1)[0],
                "last_name": name.split(" ", 1)[1] if " " in name else "User",
                "email": email,
            },
        ),
        201,
        f"create account {email}",
    ).json()
    check(
        requests.post(
            f"{API}/api/v1/auth/activate",
            json={"token": created["activation_token"], "password": password},
        ),
        204,
        f"activate {email}",
    )
    if role == "TEACHER":
        check(
            admin.post(
                f"{API}/api/v1/teachers",
                headers=csrf(admin),
                json={
                    "first_name": name.split(" ", 1)[0],
                    "last_name": name.split(" ", 1)[1] if " " in name else "User",
                    "email": email,
                },
            ),
            201,
            f"add teacher profile for {email}",
        )
        directory = check(
            admin.get(f"{API}/api/v1/admin/people", params={"search": email}),
            200,
            f"read profile-backed teacher {email}",
        ).json()
        person = next(item for item in directory["items"] if item["email"] == email)
        staff_profile = next(
            profile for profile in person["profiles"] if profile["kind"] == "STAFF"
        )
        check(
            admin.post(
                f"{API}/api/v1/admin/people/{person['id']}/profiles/STAFF/disable",
                headers=csrf(admin),
                json={"version": staff_profile["version"]},
            ),
            200,
            f"remove Staff workspace from teacher {email}",
        )
    else:
        user = check(
            admin.get(f"{API}/api/v1/admin/users/{created['user']['id']}"),
            200,
            f"read account {email}",
        ).json()
        check(
            admin.put(
                f"{API}/api/v1/admin/users/{created['user']['id']}/roles",
                headers=csrf(admin),
                json={
                    "grants": [{"role": role, "degree_ids": []}],
                    "version": user["version"],
                },
            ),
            200,
            f"assign {role} to {email}",
        )
    return login_with_mfa(email, password)


def create_existing_teacher_session(
    admin: requests.Session,
    *,
    email: str,
    first_name: str,
    last_name: str,
    password: str,
) -> requests.Session:
    created = check(
        admin.post(
            f"{API}/api/v1/admin/users",
            headers=csrf(admin),
            json={
                "login_id": email.split("@", 1)[0],
                "first_name": first_name,
                "last_name": last_name,
                "email": email,
            },
        ),
        201,
        f"create account {email}",
    ).json()
    check(
        requests.post(
            f"{API}/api/v1/auth/activate",
            json={"token": created["activation_token"], "password": password},
        ),
        204,
        f"activate {email}",
    )
    directory = check(
        admin.get(f"{API}/api/v1/admin/people", params={"search": email}),
        200,
        f"read profile-backed teacher {email}",
    ).json()
    person = next(item for item in directory["items"] if item["email"] == email)
    staff_profile = next(profile for profile in person["profiles"] if profile["kind"] == "STAFF")
    check(
        admin.post(
            f"{API}/api/v1/admin/people/{person['id']}/profiles/STAFF/disable",
            headers=csrf(admin),
            json={"version": staff_profile["version"]},
        ),
        200,
        f"remove Staff workspace from teacher {email}",
    )
    return login_with_mfa(email, password)


def seed_committee_case() -> dict[str, str]:
    """Seed one inscribed thesis and attempt for the committee run smoke."""

    code = """
import json
from sqlalchemy import select

from backend.config import settings
from backend.modules.admin import models as admin_models  # noqa: F401
from backend.modules.audit import models as audit_models  # noqa: F401
from backend.modules.committees import models as committee_models  # noqa: F401
from backend.modules.enrolment import models as enrolment_models  # noqa: F401
from backend.modules.identity import models as identity_models  # noqa: F401
from backend.modules.notifications import models as notification_models  # noqa: F401
from backend.modules.people import models as people_models  # noqa: F401
from backend.modules.reference import models as reference_models  # noqa: F401
from backend.modules.registrar import models as registrar_models  # noqa: F401
from backend.modules.theses import models as theses_models  # noqa: F401
from backend.modules.topics import models as topics_models  # noqa: F401
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.people.models import Person, Student, Teacher, TeacherArea, TeacherDegree
from backend.modules.reference.models import DefenceCall, Degree, KnowledgeArea, Term
from backend.modules.registrar.models import RegistrarEvent, RegistrarTask
from backend.modules.theses.models import Thesis, ThesisDegree, ThesisSupervisor
from backend.modules.topics.models import ThesisTopic
from backend.platform.db import Database
from backend.shared.domain import (
    RecordStatus,
    RegistrarEventStatus,
    RegistrarEventType,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisDegreeKind,
    ThesisStatus,
    ThesisTopicStatus,
)
from backend.shared.time import utc_now

database = Database(settings.database_url)
with database.write_session() as session:
    student = session.scalar(
        select(Student)
        .join(Person, Person.id == Student.person_id)
        .where(Person.email == "student.e2e@example.com")
    )
    owner = session.scalar(
        select(Teacher)
        .join(Person, Person.id == Teacher.person_id)
        .where(Person.email == "teacher.person.e2e@example.com")
    )
    degree = session.scalar(select(Degree).where(Degree.code == "E2E-MASTER"))
    area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == "E2E-AREA"))
    term = session.scalar(select(Term).where(Term.code == "E2E-T1"))
    call = session.scalar(select(DefenceCall).where(DefenceCall.code == "E2E-CALL"))
    assert all((student, owner, degree, area, term, call))
    for index in (1, 2):
        email = f"committee.e2e.teacher{index}@example.com"
        teacher = session.scalar(
            select(Teacher)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == email)
        )
        if teacher is None:
            person = Person(
                first_name="Committee",
                last_name=f"E2E {index}",
                email=email,
            )
            session.add(person)
            session.flush()
            teacher = Teacher(
                person_id=person.id,
                full_time=True,
                status=RecordStatus.ACTIVE.value,
            )
            session.add(teacher)
            session.flush()
            session.add(TeacherArea(teacher_id=teacher.id, area_id=area.id))
            session.add(TeacherDegree(teacher_id=teacher.id, degree_id=degree.id))

    # Two area-only teachers keep one spare eligible for a second-vocal replacement.
    for index in (1, 2):
        email = f"committee.e2e.spare{index}@example.com"
        teacher = session.scalar(
            select(Teacher)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == email)
        )
        if teacher is None:
            person = Person(
                first_name="Committee",
                last_name=f"Spare {index}",
                email=email,
            )
            session.add(person)
            session.flush()
            teacher = Teacher(
                person_id=person.id,
                full_time=True,
                status=RecordStatus.ACTIVE.value,
            )
            session.add(teacher)
            session.flush()
            session.add(TeacherArea(teacher_id=teacher.id, area_id=area.id))

    topic = ThesisTopic(
        owner_teacher_id=owner.id,
        title="E2E committee thesis",
        abstract="E2E committee thesis abstract.",
        modality="A",
        main_area_id=area.id,
        status=ThesisTopicStatus.ASSIGNED.value,
    )
    session.add(topic)
    session.flush()
    thesis = Thesis(
        student_id=student.id,
        source_topic_id=topic.id,
        degree_id=degree.id,
        title=topic.title,
        abstract=topic.abstract,
        modality="A",
        main_area_id=area.id,
        credits=12,
        registrar_reference="E2E-COMMITTEE-THESIS",
        status=ThesisStatus.INSCRIBED.value,
    )
    session.add(thesis)
    session.flush()
    session.add(
        ThesisDegree(
            thesis_id=thesis.id,
            degree_id=degree.id,
            kind=ThesisDegreeKind.PRIMARY.value,
            code=degree.code,
            name=degree.name,
            level=degree.level,
            tfe_credits=12,
        )
    )
    task = RegistrarTask(
        task_type=RegistrarTaskType.THESIS_INSCRIPTION.value,
        status=RegistrarTaskStatus.COMPLETED.value,
        thesis_id=thesis.id,
        student_name=student.person.display_name,
        degree_codes=degree.code,
        title=thesis.title,
        modality=thesis.modality,
        credits=thesis.credits,
        approver_name=owner.person.display_name,
        dedupe_key="e2e-committee-task",
    )
    session.add(task)
    session.flush()
    event = RegistrarEvent(
        task_id=task.id,
        thesis_id=thesis.id,
        student_id=student.id,
        event_type=RegistrarEventType.THESIS_INSCRIPTION_CONFIRMED.value,
        status=RegistrarEventStatus.APPLIED.value,
        external_reference="E2E-COMMITTEE-INSC",
        academic_year_id=term.academic_year_id,
        dedupe_key="e2e-committee-event",
        applied_at=utc_now(),
    )
    session.add(event)
    session.flush()
    attempt = ThesisAttempt(
        thesis_id=thesis.id,
        student_id=student.id,
        term_id=term.id,
        call_id=call.id,
        status=ThesisAttemptStatus.ENROLLED.value,
        enrolment_source=ThesisAttemptEnrolmentSource.ORDINARY.value,
        enrolment_confirmed_at=utc_now(),
        registrar_event_id=event.id,
    )
    session.add(attempt)
    session.flush()
    supervisor = session.scalar(
        select(Teacher)
        .join(Person, Person.id == Teacher.person_id)
        .where(Person.email == "teacher.e2e@example.com")
    )
    assert supervisor is not None
    session.add(
        ThesisSupervisor(
            thesis_id=thesis.id,
            teacher_id=supervisor.id,
            role="ADVISOR",
        )
    )
    output = {"attempt_id": attempt.id, "call_id": call.id}
print(json.dumps(output))
database.dispose()
"""
    result = subprocess.run(
        [*COMPOSE, "exec", "-T", "api", "python", "-"],
        cwd=PROJECT_ROOT,
        input=code,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        raise SystemExit("committee seed failed")
    return json.loads(result.stdout)


def committee_member_contact(member_id: str) -> dict[str, object]:
    """Return the account-ready contact for one committee member."""

    code = f"""
import json
from sqlalchemy import select

from backend.config import settings
from backend.modules.admin import models as admin_models  # noqa: F401
from backend.modules.audit import models as audit_models  # noqa: F401
from backend.modules.committees.models import CommitteeMember
from backend.modules.identity.models import User
from backend.modules.people.models import Person, Teacher
from backend.platform.db import Database

database = Database(settings.database_url)
with database.read_session() as session:
    member = session.get(CommitteeMember, {member_id!r})
    assert member is not None
    teacher = session.get(Teacher, member.teacher_id)
    assert teacher is not None
    person = session.get(Person, teacher.person_id)
    assert person is not None
    user = session.scalar(select(User).where(User.person_id == person.id))
    output = {{
        "member_id": member.id,
        "teacher_id": teacher.id,
        "email": person.email,
        "first_name": person.first_name,
        "last_name": person.last_name,
        "has_account": user is not None,
    }}
print(json.dumps(output))
database.dispose()
"""
    result = subprocess.run(
        [*COMPOSE, "exec", "-T", "api", "python", "-"],
        cwd=PROJECT_ROOT,
        input=code,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        raise SystemExit("committee member lookup failed")
    return json.loads(result.stdout)


def audit_counts() -> dict[str, int]:
    code = """
import json
from sqlalchemy import func, select
from backend.config import settings
from backend.modules.audit.models import AuditEvent
from backend.platform.db import Database

database = Database(settings.database_url)
with database.read_session() as session:
    rows = session.execute(
        select(AuditEvent.action, func.count()).group_by(AuditEvent.action)
    ).all()
print(json.dumps(dict(rows)))
database.dispose()
"""
    result = subprocess.run(
        [*COMPOSE, "exec", "-T", "api", "python", "-c", code],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        raise SystemExit("audit query failed")
    return {action: int(count) for action, count in json.loads(result.stdout).items()}


def audit_evidence() -> list[dict]:
    code = """
import json
from sqlalchemy import select
from backend.config import settings
from backend.modules.audit.models import AuditEvent
from backend.platform.db import Database

database = Database(settings.database_url)
with database.read_session() as session:
    rows = session.scalars(
        select(AuditEvent)
        .where(AuditEvent.action.in_(["reference.degree.updated", "user.roles_replaced"]))
        .order_by(AuditEvent.occurred_at.desc())
        .limit(5)
    ).all()
print(json.dumps([
    {
        "action": row.action,
        "actor_user_id": row.actor_user_id,
        "request_id": row.request_id,
        "entity_id": row.entity_id,
        "before_json": row.before_json,
        "after_json": row.after_json,
        "occurred_at": row.occurred_at.isoformat(),
    }
    for row in rows
]))
database.dispose()
"""
    result = subprocess.run(
        [*COMPOSE, "exec", "-T", "api", "python", "-c", code],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stdout)
        print(result.stderr)
        raise SystemExit("audit evidence query failed")
    return json.loads(result.stdout)


def main() -> None:
    readiness = check(requests.get(f"{API}/health/ready"), 200, "readiness").json()
    assert readiness["checks"]["schema_revision"] == expected_schema_revision(), readiness

    admin = requests.Session()
    state = login(admin, ADMIN_EMAIL, ADMIN_INITIAL)
    assert state["next_step"] == "CHANGE_PASSWORD", state
    changed = check(
        admin.post(
            f"{API}/api/v1/auth/change-password",
            headers=csrf(admin),
            json={"current_password": ADMIN_INITIAL, "new_password": ADMIN_FINAL},
        ),
        200,
        "change superuser password",
    ).json()
    assert changed["next_step"] == "MFA_SETUP", changed
    setup = check(
        admin.post(f"{API}/api/v1/auth/mfa/setup", headers=csrf(admin)),
        200,
        "start MFA setup",
    ).json()
    enabled = check(
        admin.post(
            f"{API}/api/v1/auth/mfa/enable",
            headers=csrf(admin),
            json={"code": pyotp.TOTP(setup["secret"]).now()},
        ),
        200,
        "enable MFA",
    ).json()
    assert enabled["next_step"] is None, enabled

    clerk = create_and_assign(
        admin,
        email="clerk.e2e@example.com",
        name="E2E Clerk",
        password=CLERK_PASSWORD,
        role="CLERK_ADMIN",
    )
    plain = create_and_assign(
        admin,
        email="teacher.e2e@example.com",
        name="E2E Teacher",
        password=TEACHER_PASSWORD,
        role="TEACHER",
    )

    missing_csrf = clerk.post(
        f"{API}/api/v1/academic-years",
        json={
            "code": "NO-CSRF-E2E",
            "name": "No CSRF",
            "starts_on": "2027-09-01",
            "ends_on": "2028-08-31",
        },
    )
    check(missing_csrf, 403, "missing CSRF rejected")
    assert missing_csrf.json()["code"] == "CSRF_INVALID", missing_csrf.text
    denied = plain.get(f"{API}/api/v1/admin/users")
    check(denied, 403, "plain teacher denied administration")

    cross_origin = clerk.post(
        f"{API}/api/v1/academic-years",
        headers={"Origin": "https://attacker.example", **csrf(clerk)},
        json={
            "code": "CROSS-ORIGIN-E2E",
            "name": "Cross origin",
            "starts_on": "2027-09-01",
            "ends_on": "2028-08-31",
        },
    )
    check(cross_origin, 403, "cross-origin mutation rejected")
    assert cross_origin.json()["code"] == "CSRF_INVALID", cross_origin.text

    year = check(
        clerk.post(
            f"{API}/api/v1/academic-years",
            headers=csrf(clerk),
            json={
                "code": "E2E-2027",
                "name": "E2E academic year",
                "starts_on": "2027-09-01",
                "ends_on": "2028-08-31",
            },
        ),
        201,
        "create academic year",
    ).json()
    duplicate_year = clerk.post(
        f"{API}/api/v1/academic-years",
        headers=csrf(clerk),
        json={
            "code": "E2E-2027",
            "name": "Duplicate E2E year",
            "starts_on": "2027-09-01",
            "ends_on": "2028-08-31",
        },
    )
    check(duplicate_year, 409, "duplicate academic year rejected")
    assert duplicate_year.json()["code"] == "CONFLICT", duplicate_year.text
    invalid_year = clerk.post(
        f"{API}/api/v1/academic-years",
        headers=csrf(clerk),
        json={
            "code": "E2E-BAD-YEAR",
            "name": "Invalid E2E year",
            "starts_on": "2028-08-31",
            "ends_on": "2027-09-01",
        },
    )
    check(invalid_year, 422, "invalid academic year dates rejected")
    assert invalid_year.json()["code"] == "VALIDATION_ERROR", invalid_year.text

    degree = check(
        clerk.post(
            f"{API}/api/v1/degrees",
            headers=csrf(clerk),
            json={
                "code": "E2E-MASTER",
                "name": "E2E master",
                "level": "MASTER",
                "tfe_credits": 12,
            },
        ),
        201,
        "create master degree",
    ).json()
    undergraduate = check(
        clerk.post(
            f"{API}/api/v1/degrees",
            headers=csrf(clerk),
            json={
                "code": "E2E-UNDERGRAD",
                "name": "E2E undergraduate",
                "level": "UNDERGRADUATE",
                "tfe_credits": 6,
            },
        ),
        201,
        "create undergraduate degree",
    ).json()
    degree = check(
        clerk.patch(
            f"{API}/api/v1/degrees/{degree['id']}",
            headers=csrf(clerk),
            json={"name": "E2E master (edited)", "version": degree["version"]},
        ),
        200,
        "edit degree",
    ).json()
    assert degree["name"] == "E2E master (edited)", degree
    off_area = check(
        clerk.post(
            f"{API}/api/v1/knowledge-areas",
            headers=csrf(clerk),
            json={"code": "E2E-AREA-OFF", "name": "E2E disabled area"},
        ),
        201,
        "create area to disable",
    ).json()
    off_area = check(
        clerk.patch(
            f"{API}/api/v1/knowledge-areas/{off_area['id']}",
            headers=csrf(clerk),
            json={"status": "DISABLED", "version": off_area["version"]},
        ),
        200,
        "disable knowledge area",
    ).json()
    assert off_area["status"] == "DISABLED", off_area
    area = check(
        clerk.post(
            f"{API}/api/v1/knowledge-areas",
            headers=csrf(clerk),
            json={"code": "E2E-AREA", "name": "E2E area"},
        ),
        201,
        "create knowledge area",
    ).json()
    term = check(
        clerk.post(
            f"{API}/api/v1/terms",
            headers=csrf(clerk),
            json={
                "academic_year_id": year["id"],
                "code": "E2E-T1",
                "name": "E2E first term",
                "sequence": 1,
                "starts_on": "2027-09-14",
                "ends_on": "2028-01-31",
                "inscription_deadline": "2027-11-30T23:59:00+00:00",
                "enrolment_opens_at": "2027-09-01T08:00:00+00:00",
                "enrolment_closes_at": "2027-09-30T23:59:00+00:00",
            },
        ),
        201,
        "create term",
    ).json()
    call = check(
        clerk.post(
            f"{API}/api/v1/defence-calls",
            headers=csrf(clerk),
            json={
                "term_id": term["id"],
                "code": "E2E-CALL",
                "name": "E2E defence call",
                "kind": "ORDINARY",
                "submission_deadline": "2027-11-15T23:59:00+00:00",
                "defence_starts_on": "2027-12-01",
                "defence_ends_on": "2027-12-18",
                "issue_cutoff_weeks": 2,
            },
        ),
        201,
        "create defence call",
    ).json()
    assert call["issue_cutoff_weeks"] == 2, call
    assert call["issue_cutoff_date"] == "2027-11-17", call
    teacher = check(
        clerk.post(
            f"{API}/api/v1/teachers",
            headers=csrf(clerk),
            json={
                "first_name": "E2E",
                "last_name": "Teacher",
                "email": "teacher.person.e2e@example.com",
                "full_time": True,
                "area_ids": [area["id"]],
                "degree_ids": [degree["id"]],
            },
        ),
        201,
        "create teacher",
    ).json()
    student = check(
        clerk.post(
            f"{API}/api/v1/students",
            headers=csrf(clerk),
            json={
                "first_name": "E2E",
                "last_name": "Student",
                "email": "student.e2e@example.com",
                "id_card_number": "E2E-ID-1",
                "registrar_user_id": "E2E-REG-1",
                "degree_id": degree["id"],
            },
        ),
        201,
        "create student",
    ).json()
    teacher_directory = check(
        clerk.get(
            f"{API}/api/v1/admin/people",
            params={"search": "teacher.person.e2e"},
        ),
        200,
        "read teacher directory record",
    ).json()
    teacher_person = next(
        item for item in teacher_directory["items"] if item["teacher"] is not None
    )
    assert teacher_person["account"]["state"] == "FIRST_LOGIN_PENDING", teacher_person
    assert teacher_person["account"]["roles"] == ["TEACHER"], teacher_person

    student_directory = check(
        clerk.get(
            f"{API}/api/v1/admin/people",
            params={"search": "student.e2e"},
        ),
        200,
        "read student directory record",
    ).json()
    student_person = next(
        item for item in student_directory["items"] if item["student"] is not None
    )
    assert student_person["account"]["state"] == "FIRST_LOGIN_PENDING", student_person
    assert student_person["account"]["roles"] == ["STUDENT"], student_person
    committee_case = seed_committee_case()
    activation = check(
        admin.post(
            f"{API}/api/v1/admin/users/{student['user_id']}/activation-token",
            headers=csrf(admin),
        ),
        200,
        "issue student activation token",
    ).json()
    check(
        requests.post(
            f"{API}/api/v1/auth/activate",
            json={"token": activation["token"], "password": STUDENT_PASSWORD},
        ),
        204,
        "activate student",
    )
    student_session = requests.Session()
    student_state = login(student_session, "student.e2e@example.com", STUDENT_PASSWORD)
    if student_state["next_step"] == "MFA_SETUP":
        setup = check(
            student_session.post(
                f"{API}/api/v1/auth/mfa/setup",
                headers=csrf(student_session),
            ),
            200,
            "start student MFA setup",
        ).json()
        student_state = check(
            student_session.post(
                f"{API}/api/v1/auth/mfa/enable",
                headers=csrf(student_session),
                json={"code": pyotp.TOTP(setup["secret"]).now()},
            ),
            200,
            "enable student MFA",
        ).json()
    assert student_state["next_step"] is None, student_state
    calendar = check(
        student_session.get(f"{API}/api/v1/me/term-calendar"),
        200,
        "read student term calendar",
    ).json()
    assert calendar["timezone"] == "Europe/Andorra", calendar
    assert calendar["term_id"], calendar
    assert calendar["calls"], calendar
    assert calendar["next_action"] != "TO_BE_CONFIRMED", calendar
    check(
        plain.get(f"{API}/api/v1/me/term-calendar"),
        403,
        "teacher denied student term calendar",
    )

    committee_run = check(
        admin.post(
            f"{API}/api/v1/defence-calls/{committee_case['call_id']}/committee-runs",
            headers=csrf(admin),
            json={"scope": "CALL", "trigger": "MAIN"},
        ),
        201,
        "run committees",
    ).json()
    assert committee_run["status"] == "COMPLETED", committee_run
    assert committee_run["assigned_count"] == 1, committee_run
    committee = committee_run["committees"][0]
    assert len(committee["members"]) == 3, committee
    check(
        student_session.get(f"{API}/api/v1/committees/{committee['id']}"),
        200,
        "read own committee",
    )
    check(
        plain.get(f"{API}/api/v1/committees/{committee['id']}"),
        403,
        "teacher denied unrelated committee",
    )
    second_vocal = next(
        member for member in committee["members"] if member["role"] == "SECOND_VOCAL"
    )
    contact = committee_member_contact(second_vocal["id"])
    if contact["has_account"]:
        member_session = (
            plain
            if contact["email"] == "teacher.e2e@example.com"
            else login_with_mfa(str(contact["email"]), TEACHER_PASSWORD)
        )
    else:
        member_session = create_existing_teacher_session(
            admin,
            email=str(contact["email"]),
            first_name=str(contact["first_name"]),
            last_name=str(contact["last_name"]),
            password=TEACHER_PASSWORD,
        )
    issue = check(
        member_session.post(
            f"{API}/api/v1/committees/{committee['id']}/issues",
            headers=csrf(member_session),
            json={"reason": "E2E self-scoped committee issue."},
        ),
        201,
        "file self-scoped committee issue",
    ).json()
    assert issue["committee_member_id"] == second_vocal["id"], issue
    assert issue["teacher_id"] == second_vocal["teacher_id"], issue
    replacement = check(
        admin.post(
            f"{API}/api/v1/committees/{committee['id']}/replacements",
            headers=csrf(admin),
            json={
                "issue_id": issue["id"],
                "scope": "SINGLE_MEMBER",
                "reason": "E2E replacement after the second vocal issue.",
            },
        ),
        201,
        "request committee replacement",
    ).json()
    assert replacement["replaced_committee_member_id"] == second_vocal["id"], replacement
    approved = check(
        admin.post(
            f"{API}/api/v1/committee-replacements/{replacement['id']}/approve",
            headers=csrf(admin),
            json={
                "version": replacement["version"],
                "reason": "E2E vice-dean approval.",
            },
        ),
        200,
        "approve committee replacement",
    ).json()
    assert approved["status"] == "APPROVED", approved
    assert approved["new_committee_id"] is not None, approved
    assert approved["old_committee"]["status"] == "SUPERSEDED", approved
    assert approved["new_committee"]["status"] == "ACTIVE", approved
    assert approved["issue"]["status"] == "RESOLVED", approved

    room = check(
        clerk.post(
            f"{API}/api/v1/rooms",
            headers=csrf(clerk),
            json={
                "code": "E2E-SCHED-ROOM",
                "name": "E2E scheduling room",
                "concurrent_defences": 1,
            },
        ),
        201,
        "create scheduling room",
    ).json()
    check(
        clerk.post(
            f"{API}/api/v1/defence-calls/{committee_case['call_id']}/slot-patterns",
            headers=csrf(clerk),
            json={
                "start_time": "09:00:00",
                "end_time": "12:00:00",
                "slot_size_minutes": 60,
            },
        ),
        200,
        "create scheduling slots",
    )
    scheduling_run = check(
        admin.post(
            f"{API}/api/v1/defence-calls/{committee_case['call_id']}/scheduling-runs",
            headers=csrf(admin),
            json={"scope": "CALL", "trigger": "MAIN"},
        ),
        202,
        "request scheduling run",
    ).json()
    scheduling_run = wait_for_scheduling_run(admin, scheduling_run["id"])
    assert scheduling_run["status"] == "COMPLETED", scheduling_run
    assert scheduling_run["assigned_count"] == 1, scheduling_run
    assert len(scheduling_run["appointments"]) == 1, scheduling_run
    appointment = scheduling_run["appointments"][0]
    assert appointment["state"] == "PROVISIONAL", appointment
    assert appointment["room_id"] == room["id"], appointment
    confirmed_run = check(
        admin.post(
            f"{API}/api/v1/scheduling-runs/{scheduling_run['id']}/confirm",
            headers=csrf(admin),
            json={"version": scheduling_run["version"]},
        ),
        200,
        "confirm scheduling run",
    ).json()
    assert len(confirmed_run["appointments"]) == 1, confirmed_run
    assert confirmed_run["appointments"][0]["state"] == "CONFIRMED", confirmed_run
    schedule = check(
        student_session.get(f"{API}/api/v1/defence-calls/{committee_case['call_id']}/appointments"),
        200,
        "read student defence schedule",
    ).json()
    assert schedule["total"] == 1, schedule
    assert schedule["items"][0]["state"] == "CONFIRMED", schedule

    current_second_vocal = next(
        member
        for member in approved["new_committee"]["members"]
        if member["role"] == "SECOND_VOCAL"
    )
    post_replacement = check(
        admin.post(
            f"{API}/api/v1/committees/{approved['new_committee_id']}/replacements",
            headers=csrf(admin),
            json={
                "scope": "SINGLE_MEMBER",
                "replaced_committee_member_id": current_second_vocal["id"],
                "reason": "E2E post-scheduling replacement.",
            },
        ),
        201,
        "request post-scheduling replacement",
    ).json()
    assert post_replacement["mode"] == "POST_SCHEDULING_FIXED", post_replacement
    assert post_replacement["old_appointment_id"] == confirmed_run["appointments"][0]["id"], (
        post_replacement
    )
    post_approved = check(
        admin.post(
            f"{API}/api/v1/committee-replacements/{post_replacement['id']}/approve",
            headers=csrf(admin),
            json={
                "version": post_replacement["version"],
                "reason": "E2E post-scheduling approval.",
            },
        ),
        200,
        "approve post-scheduling replacement",
    ).json()
    assert post_approved["status"] == "APPROVED", post_approved
    assert post_approved["new_appointment_id"] is not None, post_approved
    assert post_approved["old_committee"]["status"] == "SUPERSEDED", post_approved
    assert post_approved["new_committee"]["status"] == "ACTIVE", post_approved
    assert post_approved["revalidation"]["slot_preserved"] is True, post_approved
    assert post_approved["revalidation"]["room_preserved"] is True, post_approved
    updated_schedule = check(
        student_session.get(f"{API}/api/v1/defence-calls/{committee_case['call_id']}/appointments"),
        200,
        "read updated student defence schedule",
    ).json()
    assert updated_schedule["total"] == 1, updated_schedule
    assert updated_schedule["items"][0]["state"] == "CONFIRMED", updated_schedule
    assert updated_schedule["items"][0]["slot_id"] == appointment["slot_id"], updated_schedule
    assert updated_schedule["items"][0]["room_id"] == appointment["room_id"], updated_schedule
    assert updated_schedule["items"][0]["committee_id"] == post_approved["new_committee_id"], (
        updated_schedule
    )

    my_committees = check(
        student_session.get(f"{API}/api/v1/me/committees"),
        200,
        "read student committee services",
    ).json()
    assert my_committees["total"] >= 1, my_committees
    my_appointments = check(
        student_session.get(f"{API}/api/v1/me/defence-appointments"),
        200,
        "read student defence appointments",
    ).json()
    assert my_appointments["total"] == 1, my_appointments
    supervisor_appointments = check(
        plain.get(f"{API}/api/v1/me/defence-appointments"),
        200,
        "read supervisor defence appointments",
    ).json()
    assert supervisor_appointments["total"] == 1, supervisor_appointments
    run_history = check(
        admin.get(f"{API}/api/v1/defence-calls/{committee_case['call_id']}/scheduling-runs"),
        200,
        "read scheduling run history",
    ).json()
    assert run_history["total"] >= 1, run_history
    issue_queue = check(
        admin.get(f"{API}/api/v1/committee-issues"),
        200,
        "read committee issue queue",
    ).json()
    assert issue_queue["total"] >= 1, issue_queue
    replacement_queue = check(
        admin.get(f"{API}/api/v1/committee-replacements"),
        200,
        "read committee replacement queue",
    ).json()
    assert replacement_queue["total"] >= 1, replacement_queue
    member_committees = check(
        member_session.get(f"{API}/api/v1/me/committees"),
        200,
        "read replaced member committee services",
    ).json()
    assert member_committees["total"] >= 1, member_committees

    check(
        clerk.get(f"{API}/api/v1/registrar/import-templates"),
        200,
        "list registrar import templates",
    )
    check(
        plain.get(f"{API}/api/v1/registrar/import-templates"),
        403,
        "plain teacher denied import templates",
    )
    onboarding_csv = (
        "template_version,external_reference,user_id,first_name,last_name,email,"
        "id_card_number,registrar_user_id,degree_code,notes\n"
        "student-onboarding-v1,e2e-onboarding-1,import.e2e,E2E,Imported,"
        "import.e2e@example.com,,E2E-IMPORT-REG-1,E2E-MASTER,\n"
    )
    onboarding_upload = check(
        clerk.post(
            f"{API}/api/v1/registrar/imports",
            headers=csrf(clerk),
            files={"file": ("students.csv", onboarding_csv, "text/csv")},
        ),
        201,
        "upload onboarding CSV",
    ).json()
    assert onboarding_upload["status"] == "VALIDATED", onboarding_upload
    onboarding_apply = check(
        clerk.post(
            f"{API}/api/v1/registrar/imports/{onboarding_upload['id']}/apply",
            headers=csrf(clerk),
        ),
        200,
        "apply onboarding CSV",
    ).json()
    assert onboarding_apply["status"] == "APPLIED", onboarding_apply
    assert onboarding_apply["applied_count"] == 1, onboarding_apply
    imported_directory = check(
        clerk.get(
            f"{API}/api/v1/admin/people",
            params={"search": "import.e2e"},
        ),
        200,
        "read imported directory record",
    ).json()
    imported_person = next(
        item for item in imported_directory["items"] if item["student"] is not None
    )
    assert imported_person["account"]["state"] == "FIRST_LOGIN_PENDING", imported_person
    assert imported_person["account"]["roles"] == ["STUDENT"], imported_person

    external = check(
        clerk.post(
            f"{API}/api/v1/external-persons",
            headers=csrf(clerk),
            json={
                "first_name": "E2E",
                "last_name": "Advisor",
                "email": "advisor.e2e@example.com",
                "organisation": "E2E Labs",
            },
        ),
        201,
        "create external person",
    ).json()

    nested_calls = check(
        clerk.get(f"{API}/api/v1/terms/{term['id']}/calls"),
        200,
        "list term calls",
    ).json()
    assert nested_calls["items"][0]["id"] == call["id"], nested_calls

    for endpoint in ("/api/v1/teachers", "/api/v1/students", "/api/v1/external-persons"):
        check(plain.get(f"{API}{endpoint}"), 403, f"plain teacher denied {endpoint}")
    assert "user_id" not in external, external
    external_directory = check(
        clerk.get(
            f"{API}/api/v1/admin/people",
            params={"search": "advisor.e2e"},
        ),
        200,
        "read external directory record",
    ).json()
    external_person = next(
        item for item in external_directory["items"] if item["external"] is not None
    )
    assert external_person["account"] is None, external_person
    external_login = requests.post(
        f"{API}/api/v1/auth/login",
        json={"login_id": "advisor.e2e", "password": TEACHER_PASSWORD},
    )
    check(external_login, 401, "external person has no login")

    counts = audit_counts()
    for action in (
        "reference.academic_year.created",
        "reference.term.created",
        "reference.degree.created",
        "reference.degree.updated",
        "reference.knowledge_area.created",
        "reference.knowledge_area.updated",
        "reference.defence_call.created",
        "people.teacher.created",
        "people.student.created",
        "people.external_person.created",
        "user.roles_replaced",
    ):
        assert counts.get(action, 0) >= 1, (action, counts)

    evidence = audit_evidence()
    evidence_by_action = {row["action"]: row for row in evidence}
    for action in ("reference.degree.updated", "user.roles_replaced"):
        row = evidence_by_action.get(action)
        assert row is not None, (action, evidence)
        assert row["actor_user_id"], row
        assert row["request_id"], row
        assert row["entity_id"], row
        assert row["before_json"], row
        assert row["after_json"], row
        assert row["occurred_at"], row

    recipient = "e2e-mail@example.com"
    dedupe = "e2e-test-email"
    queued = check(
        clerk.post(
            f"{API}/api/v1/admin/outbox/test-email",
            headers=csrf(clerk),
            json={"recipient": recipient, "locale": "ca", "dedupe_key": dedupe},
        ),
        202,
        "queue test email",
    ).json()
    event_id = queued["event"]["id"]
    completed = wait_for_event(clerk, event_id, "COMPLETED")
    assert completed["deliveries"][0]["provider"] == "mailpit", completed
    counts = audit_counts()
    assert counts.get("outbox.email.enqueued", 0) >= 1, counts
    delivered = wait_for_mail(recipient)
    assert len(delivered) == 1, delivered
    assert "prova" in delivered[0]["Subject"].lower(), delivered[0]

    replay = check(
        clerk.post(
            f"{API}/api/v1/admin/outbox/test-email",
            headers=csrf(clerk),
            json={"recipient": recipient, "locale": "ca", "dedupe_key": dedupe},
        ),
        202,
        "replay test email",
    ).json()
    assert replay["deduplicated"] is True, replay
    time.sleep(1)
    assert len(wait_for_mail(recipient)) == 1

    rejected_origin = requests.get(
        f"{API}/api/v1/system/info",
        headers={"Origin": "https://attacker.example"},
        timeout=5,
    )
    assert "Access-Control-Allow-Origin" not in rejected_origin.headers

    print(
        "E2E foundation smoke passed:",
        {
            "year": year["code"],
            "term": term["code"],
            "degrees": [degree["code"], undergraduate["code"]],
            "area": area["code"],
            "disabled_area": off_area["code"],
            "call": call["code"],
            "teacher": teacher["id"],
            "student": student["id"],
            "external": external["id"],
            "audit_actions": len(counts),
            "email_event": event_id,
        },
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(130)
