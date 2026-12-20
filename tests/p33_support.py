"""Shared P3.3 review and scheme test helpers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.roles import Role
from backend.modules.reference.models import DefenceCall, Degree
from backend.modules.reviews.models import EvaluationScheme, Rubric, RubricDimension
from backend.platform.db import Database
from backend.shared.domain import DegreeLevel
from tests.p31_support import PASSWORD
from tests.p32_support import (
    SubmissionWorld,
    create_submission_world,
    csrf,
    logged_in_client,
    upload_version,
)
from tests.support import create_account


@dataclass
class ReviewWorld:
    submission: SubmissionWorld
    attempt_id: str
    thesis_id: str
    student_email: str
    student_password: str
    teacher_email: str
    teacher_password: str
    degree_id: str
    ordinary_call_id: str


def create_review_world(
    database: Database,
    *,
    prefix: str = "P33",
    level: DegreeLevel = DegreeLevel.UNDERGRADUATE,
) -> ReviewWorld:
    sw = create_submission_world(database, prefix=prefix)
    with database.write_session() as session:
        degree = session.get(Degree, sw.world.degree_id)
        assert degree is not None
        degree.level = level.value
        session.flush()
    return ReviewWorld(
        submission=sw,
        attempt_id=sw.attempt_id,
        thesis_id=sw.thesis_id,
        student_email=sw.student_email,
        student_password=sw.student_password,
        teacher_email=sw.teacher_email,
        teacher_password=sw.teacher_password,
        degree_id=sw.world.degree_id,
        ordinary_call_id=sw.world.ordinary_call_id,
    )


def upload_submission_version(
    app: FastAPI,
    world: ReviewWorld,
    *,
    idempotency_key: str = "p33-upload-1",
    expected_active_version_id: str | None = None,
    manuscript: tuple[str, bytes, str] | None = None,
) -> dict[str, Any]:
    with logged_in_client(app, world.student_email, world.student_password) as student:
        kwargs: dict[str, Any] = {
            "expected_active_version_id": expected_active_version_id,
            "idempotency_key": idempotency_key,
        }
        if manuscript is not None:
            kwargs["manuscript"] = manuscript
        response = upload_version(student, world.attempt_id, **kwargs)
    assert response.status_code == 201, response.text
    return dict(response.json()["version"])


def make_superuser(database: Database, *, email: str = "p33.superuser@example.com") -> str:
    return create_account(
        database,
        email=email,
        password=PASSWORD,
        roles=(Role.SUPERUSER,),
    )


def make_clerk_admin(database: Database, *, email: str = "p33.clerkadmin@example.com") -> str:
    return create_account(
        database,
        email=email,
        password=PASSWORD,
        roles=(Role.CLERK_ADMIN, Role.CLERK_PLAIN),
    )


def make_plain_clerk(database: Database, *, email: str = "p33.clerk@example.com") -> str:
    return create_account(
        database,
        email=email,
        password=PASSWORD,
        roles=(Role.CLERK_PLAIN,),
    )


def make_vice(database: Database, *, email: str = "p33.vice@example.com") -> str:
    return create_account(
        database,
        email=email,
        password=PASSWORD,
        roles=(Role.VICEDEAN,),
    )


def make_teacher(database: Database, *, email: str = "p33.other@example.com") -> str:
    return create_account(
        database,
        email=email,
        password=PASSWORD,
        roles=(Role.TEACHER,),
    )


def attempt_version(database: Database, attempt_id: str) -> int:
    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        return attempt.version


def set_deadline(
    database: Database,
    call_id: str,
    deadline: datetime,
) -> None:
    with database.write_session() as session:
        call = session.get(DefenceCall, call_id)
        assert call is not None
        call.submission_deadline = deadline
        session.flush()


def active_scheme(database: Database, level: DegreeLevel) -> EvaluationScheme:
    with database.read_session() as session:
        scheme = session.scalar(
            select(EvaluationScheme).where(
                EvaluationScheme.level == level.value,
                EvaluationScheme.status == "ACTIVE",
            )
        )
        assert scheme is not None
        return scheme


def rubric_for_scheme(database: Database, scheme_id: str) -> Rubric:
    with database.read_session() as session:
        rubric = session.scalar(
            select(Rubric).where(
                Rubric.evaluation_scheme_id == scheme_id,
                Rubric.kind == "ADVISOR",
            )
        )
        assert rubric is not None
        return rubric


def dimensions_for_rubric(database: Database, rubric_id: str) -> list[RubricDimension]:
    with database.read_session() as session:
        return list(
            session.scalars(
                select(RubricDimension)
                .where(RubricDimension.rubric_id == rubric_id)
                .order_by(RubricDimension.position)
            ).all()
        )


def scheme_dimensions(client: TestClient, scheme_id: str) -> list[dict[str, Any]]:
    response = client.get(f"/api/v1/evaluation-schemes/{scheme_id}")
    assert response.status_code == 200, response.text
    return list(response.json()["advisor_rubric"]["dimensions"])


def full_scores(
    dimensions: list[dict[str, Any]],
    *,
    score: str = "8.50",
) -> list[dict[str, str]]:
    return [{"dimension_id": item["id"], "score": score} for item in dimensions]


def record_checks(client: TestClient, version_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    plagiarism = client.post(
        f"/api/v1/submission-versions/{version_id}/checks",
        headers=csrf(client),
        json={
            "check_type": "PLAGIARISM",
            "outcome": "NO_ISSUE",
            "notes": "No matching text found.",
        },
    )
    assert plagiarism.status_code == 200, plagiarism.text
    text_format = client.post(
        f"/api/v1/submission-versions/{version_id}/checks",
        headers=csrf(client),
        json={
            "check_type": "FORMAT",
            "outcome": "PASSED",
        },
    )
    assert text_format.status_code == 200, text_format.text
    return plagiarism.json(), text_format.json()


def submit_evaluation(
    client: TestClient,
    version_id: str,
    dimensions: list[dict[str, Any]],
    *,
    score: str = "8.50",
) -> dict[str, Any]:
    context = client.get(f"/api/v1/submission-versions/{version_id}/review")
    assert context.status_code == 200, context.text
    existing = context.json()["evaluation"]
    body: dict[str, Any] = {"scores": full_scores(dimensions, score=score)}
    if existing is not None:
        body["expected_version"] = existing["version"]
    saved = client.put(
        f"/api/v1/submission-versions/{version_id}/evaluation",
        headers=csrf(client),
        json=body,
    )
    assert saved.status_code == 200, saved.text
    evaluation = saved.json()
    submitted = client.post(
        f"/api/v1/submission-versions/{version_id}/evaluation/submit",
        headers=csrf(client),
        json={"expected_version": evaluation["version"]},
    )
    assert submitted.status_code == 200, submitted.text
    return submitted.json()


def prepare_review_ready(
    app: FastAPI,
    world: ReviewWorld,
    database: Database,
    *,
    notice: str | None = "Private committee note",
    score: str = "8.50",
) -> dict[str, Any]:
    version = upload_submission_version(app, world)
    scheme = active_scheme(database, DegreeLevel.UNDERGRADUATE)
    dimensions = scheme_dimensions_for(database, scheme.id)
    with logged_in_client(app, world.teacher_email, world.teacher_password) as teacher:
        record_checks(teacher, version["id"])
        submit_evaluation(teacher, version["id"], dimensions, score=score)
        if notice is not None:
            notice_response = teacher.put(
                f"/api/v1/submission-versions/{version['id']}/private-notice",
                headers=csrf(teacher),
                json={"content": notice},
            )
            assert notice_response.status_code == 200, notice_response.text
    return version


def scheme_dimensions_for(database: Database, scheme_id: str) -> list[dict[str, Any]]:
    rubric = rubric_for_scheme(database, scheme_id)
    dimensions = dimensions_for_rubric(database, rubric.id)
    return [
        {
            "id": item.id,
            "position": item.position,
            "title": item.title,
            "description": item.description,
            "weight_percent": item.weight_percent,
        }
        for item in dimensions
    ]


def approval_payload(attempt_version: int = 1) -> dict[str, int]:
    return {"expected_attempt_version": attempt_version}
