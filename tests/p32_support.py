"""Shared P3.2 submission test helpers."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.roles import Role
from backend.modules.theses.models import ThesisSupervisor
from backend.platform.db import Database
from backend.shared.domain import ThesisSupervisorRole
from tests.p31_support import PASSWORD, P31World, add_attempt, create_world
from tests.support import create_account

PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n%%EOF\n"
PDF_BYTES_REPLACEMENT = b"%PDF-1.7\nreplacement manuscript\n%%EOF\n"
ZIP_BYTES = b"PK\x03\x04" + b"zip payload bytes"
GZIP_BYTES = b"\x1f\x8b" + b"gzip payload bytes"


@dataclass
class SubmissionWorld:
    world: P31World
    attempt_id: str
    thesis_id: str
    student_email: str
    student_password: str
    teacher_email: str
    teacher_password: str


def create_submission_world(
    database: Database,
    *,
    prefix: str = "P32",
    students: int = 1,
    with_approver: bool = True,
) -> SubmissionWorld:
    world = create_world(database, prefix=prefix, students=students)
    with database.write_session() as session:
        attempt, _enrolment = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            external_reference=f"{prefix}-ENR-ATTEMPT",
        )
        attempt_id = attempt.id
        if with_approver:
            session.add(
                ThesisSupervisor(
                    thesis_id=world.thesis_ids[0],
                    role=ThesisSupervisorRole.ADVISOR.value,
                    teacher_id=world.teacher_id,
                )
            )
        session.flush()
    return SubmissionWorld(
        world=world,
        attempt_id=attempt_id,
        thesis_id=world.thesis_ids[0],
        student_email=world.student_emails[0],
        student_password=PASSWORD,
        teacher_email=f"{prefix.lower()}.teacher@example.com",
        teacher_password=PASSWORD,
    )


def login(client: TestClient, email: str, password: str) -> dict[str, object]:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


@contextmanager
def logged_in_client(
    app: FastAPI,
    email: str,
    password: str,
    *,
    mfa: bool = False,
) -> Iterator[TestClient]:
    with TestClient(app) as client:
        state = login(client, email, password)
        if state.get("next_step") == "MFA_SETUP":
            headers = {"X-CSRF-Token": client.cookies.get("tfemngr_csrf", "")}
            setup = client.post("/api/v1/auth/mfa/setup", headers=headers)
            assert setup.status_code == 200, setup.text
            import pyotp

            enabled = client.post(
                "/api/v1/auth/mfa/enable",
                json={"code": pyotp.TOTP(str(setup.json()["secret"])).now()},
                headers=headers,
            )
            assert enabled.status_code == 200, enabled.text
        del mfa
        yield client


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


def upload_version(
    client: TestClient,
    attempt_id: str,
    *,
    manuscript: tuple[str, bytes, str] | None = ("manuscript.pdf", PDF_BYTES, "application/pdf"),
    auxiliary: tuple[str, bytes, str] | None = None,
    expected_active_version_id: str | None = None,
    idempotency_key: str | None = "upload-key-1",
    extra_files: list[tuple[str, tuple[str, bytes, str]]] | None = None,
):
    files: list[tuple[str, tuple[str, bytes, str]]] = []
    if manuscript is not None:
        files.append(("manuscript", manuscript))
    if auxiliary is not None:
        files.append(("auxiliary", auxiliary))
    if extra_files:
        files.extend(extra_files)
    data: dict[str, str] = {}
    if expected_active_version_id is not None:
        data["expected_active_version_id"] = expected_active_version_id
    headers = csrf(client)
    if idempotency_key is not None:
        headers["Idempotency-Key"] = idempotency_key
    return client.post(
        f"/api/v1/attempts/{attempt_id}/submissions",
        files=files or None,
        data=data,
        headers=headers,
    )


def attempt_status(database: Database, attempt_id: str) -> str:
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        return attempt.status


def add_many_attempts(
    database: Database,
    world: P31World,
    count: int,
) -> list[str]:
    raise NotImplementedError


def touch_file(path: Path, timestamp: datetime) -> None:
    import os

    os.utime(path, (timestamp.timestamp(), timestamp.timestamp()))


def create_extra_student(
    database: Database,
    *,
    email: str,
    password: str = PASSWORD,
    roles: tuple[Role, ...] = (Role.STUDENT,),
) -> str:
    return create_account(database, email=email, password=password, roles=roles)


def supervisor_for(database: Database, thesis_id: str) -> ThesisSupervisor | None:
    with database.read_session() as session:
        return session.scalar(
            select(ThesisSupervisor).where(ThesisSupervisor.thesis_id == thesis_id)
        )
