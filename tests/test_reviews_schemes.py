"""P3.3 evaluation-scheme migration, administration, and validation tests."""

from __future__ import annotations

import pytest
from alembic import command
from alembic.config import Config
from fastapi import FastAPI
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import DatabaseError

from backend.modules.audit.models import AuditEvent
from backend.modules.reviews.models import (
    CheckResult,
    EvaluationScheme,
    ExceptionalApproval,
    PrivateApproverNotice,
    Rubric,
    RubricDimension,
)
from backend.modules.submissions.models import Submission, SubmissionVersion
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI
from backend.shared.time import utc_now
from tests.p31_support import PASSWORD
from tests.p32_support import csrf, logged_in_client
from tests.p33_support import (
    make_clerk_admin,
    make_plain_clerk,
    make_superuser,
    make_teacher,
    make_vice,
)


def _alembic_config(database_url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


def test_0042_migration_seeds_schemes_and_downgrades(database_url: str) -> None:
    from tests.test_term_enrolment_migration import _seed_0039

    command.upgrade(_alembic_config(database_url), "0039_topic_request_access")
    _seed_0039(database_url)
    command.upgrade(_alembic_config(database_url), "head")
    database = Database(database_url)
    try:
        with database.write_session() as session:
            schemes = list(
                session.scalars(select(EvaluationScheme).order_by(EvaluationScheme.level)).all()
            )
            assert [(s.level, s.version_number, s.status) for s in schemes] == [
                ("MASTER", 1, "ACTIVE"),
                ("UNDERGRADUATE", 1, "ACTIVE"),
            ]
            assert all(
                s.advisor_weight_percent is None
                and s.committee_weight_percent is None
                and s.honors_threshold is None
                and s.rounding_rule is None
                and s.activated_at is not None
                for s in schemes
            )
            rubrics = list(session.scalars(select(Rubric)).all())
            assert len(rubrics) == 2
            assert {r.kind for r in rubrics} == {"ADVISOR"}
            dimensions = list(session.scalars(select(RubricDimension)).all())
            assert len(dimensions) == 12
            for rubric in rubrics:
                rubric_dimensions = [d for d in dimensions if d.rubric_id == rubric.id]
                assert [d.position for d in rubric_dimensions] == [1, 2, 3, 4, 5, 6]
                assert sum(d.weight_percent for d in rubric_dimensions) == 100
        with database.read_engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
            assert {
                "evaluation_scheme",
                "rubric",
                "rubric_dimension",
                "check_result",
                "evaluation",
                "private_approver_notice",
                "exceptional_approval",
            } <= tables
    finally:
        database.dispose()

    command.downgrade(_alembic_config(database_url), "0041_submission_storage_versioning")
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
            assert not (
                {
                    "evaluation_scheme",
                    "rubric",
                    "rubric_dimension",
                    "check_result",
                    "evaluation",
                    "private_approver_notice",
                    "exceptional_approval",
                }
                & tables
            )
            assert {"term_enrolment", "submission", "submission_version"} <= tables
        with database.read_session() as session:
            assert session.scalar(text("SELECT count(*) FROM term_enrolment")) == 2
    finally:
        database.dispose()

    command.upgrade(_alembic_config(database_url), "head")
    database = Database(database_url)
    try:
        with database.read_session() as session:
            master = session.scalar(
                select(EvaluationScheme).where(EvaluationScheme.level == "MASTER")
            )
            assert master is not None
            assert len(list(session.scalars(select(EvaluationScheme)).all())) == 2
    finally:
        database.dispose()


def test_0045_review_text_limits_truncates_and_enforces_constraints(
    database_url: str,
) -> None:
    from tests.p33_support import create_review_world

    config = _alembic_config(database_url)
    command.upgrade(config, "0044_co_advisor_and_oversight_access")
    database = Database(database_url)
    try:
        world = create_review_world(database, prefix="R45")
        now = utc_now()
        with database.write_session() as session:
            submission = Submission(
                attempt_id=world.attempt_id,
                status="OPEN",
                version=1,
                created_at=now,
                updated_at=now,
            )
            session.add(submission)
            session.flush()
            version = SubmissionVersion(
                submission_id=submission.id,
                version_number=1,
                status="ACTIVE",
                upload_idempotency_key="r45-version-1",
                upload_fingerprint="a" * 64,
                created_at=now,
            )
            session.add(version)
            session.flush()
            check = CheckResult(
                submission_version_id=version.id,
                check_type="PLAGIARISM",
                outcome="NO_ISSUE",
                notes="n" * 301 + "tail",
                recorded_by_user_id=None,
                recorded_at=now,
                recording_mode="NORMAL",
                version=1,
                created_at=now,
                updated_at=now,
            )
            notice = PrivateApproverNotice(
                submission_version_id=version.id,
                content="p" * 900,
                recording_mode="NORMAL",
                version=1,
                created_at=now,
                updated_at=now,
            )
            exception = ExceptionalApproval(
                attempt_id=world.attempt_id,
                submission_version_id=version.id,
                approved_by_user_id=None,
                original_approver_teacher_id=None,
                reason_category="OTHER",
                reason="  " + "r" * 400 + "  ",
                previous_attempt_status="EXPIRED",
                previous_additional_call_eligible_at=None,
                submission_deadline=now,
                deadline_override=True,
                approved_at=now,
                created_at=now,
            )
            session.add_all([check, exception, notice])
            session.flush()
            version_id = version.id
            check_id = check.id
            exception_id = exception.id
            notice_id = notice.id
    finally:
        database.dispose()

    command.upgrade(config, "head")
    database = Database(database_url)
    try:
        with database.read_session() as session:
            check = session.get(CheckResult, check_id)
            notice = session.get(PrivateApproverNotice, notice_id)
            exception = session.get(ExceptionalApproval, exception_id)
            assert check is not None and check.notes == "n" * 300
            assert notice is not None and notice.content == "p" * 900
            assert exception is not None and exception.reason == "r" * 300
            assert session.get(SubmissionVersion, version_id) is not None

        with pytest.raises(DatabaseError), database.write_engine.begin() as connection:
            connection.execute(
                text("UPDATE check_result SET notes = :notes WHERE id = :id"),
                {"notes": "x" * 321, "id": check_id},
            )
        with pytest.raises(DatabaseError), database.write_engine.begin() as connection:
            connection.execute(
                text("UPDATE exceptional_approval SET reason = :reason WHERE id = :id"),
                {"reason": "r" * 321, "id": exception_id},
            )
        with pytest.raises(DatabaseError), database.write_engine.begin() as connection:
            connection.execute(
                text("UPDATE private_approver_notice SET content = :content WHERE id = :id"),
                {"content": "p" * 2501, "id": notice_id},
            )
        with database.write_engine.begin() as connection:
            connection.execute(
                text("UPDATE private_approver_notice SET content = :content WHERE id = :id"),
                {"content": "p" * 2500, "id": notice_id},
            )
            connection.execute(
                text("UPDATE private_approver_notice SET content = :content WHERE id = :id"),
                {"content": "p" * 900, "id": notice_id},
            )
    finally:
        database.dispose()

    command.downgrade(config, "0044_co_advisor_and_oversight_access")
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            assert (
                connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                == "0044_co_advisor_and_oversight_access"
            )
    finally:
        database.dispose()

    command.upgrade(config, "head")
    database = Database(database_url)
    try:
        with database.read_session() as session:
            check = session.get(CheckResult, check_id)
            assert check is not None and check.notes == "n" * 300
    finally:
        database.dispose()


def test_scheme_reads_seed_content_and_role_permissions(
    app: FastAPI,
    database: Database,
) -> None:
    make_clerk_admin(database)
    make_plain_clerk(database)
    make_teacher(database)
    make_vice(database)
    with logged_in_client(app, "p33.clerkadmin@example.com", PASSWORD) as admin_client:
        listing = admin_client.get(
            "/api/v1/evaluation-schemes",
            params={"level": "UNDERGRADUATE", "status": "ACTIVE"},
        )
        assert listing.status_code == 200, listing.text
        body = listing.json()
        assert body["total"] == 1
        item = body["items"][0]
        assert item["advisor_rubric_title"] == "Undergraduate advisor rubric"
        assert item["advisor_dimension_count"] == 6
        detail = admin_client.get(f"/api/v1/evaluation-schemes/{item['id']}")
        assert detail.status_code == 200, detail.text
        scheme = detail.json()
        assert scheme["advisor_rubric"]["dimensions"][0]["title"] == (
            "Problem definition and objectives"
        )
        assert [d["weight_percent"] for d in scheme["advisor_rubric"]["dimensions"]] == [
            15,
            25,
            20,
            15,
            15,
            10,
        ]
        assert scheme["committee_rubric"] is None
        assert scheme["advisor_weight_percent"] is None
        assert scheme["honors_threshold"] is None
        denied = admin_client.post(
            "/api/v1/admin/evaluation-schemes",
            headers=csrf(admin_client),
            json={"level": "MASTER", "copy_from_scheme_id": item["id"]},
        )
        assert denied.status_code == 403, denied.text
        denied = admin_client.patch(
            f"/api/v1/admin/evaluation-schemes/{item['id']}",
            headers=csrf(admin_client),
            json={
                "version": item["version"],
                "advisor_rubric": {
                    "title": "Denied edit",
                    "dimensions": [
                        {
                            "title": "Only",
                            "description": "Only dimension",
                            "weight_percent": 100,
                        }
                    ],
                },
            },
        )
        assert denied.status_code == 403, denied.text
        denied = admin_client.post(
            f"/api/v1/admin/evaluation-schemes/{item['id']}/activate",
            headers=csrf(admin_client),
            json={"version": item["version"]},
        )
        assert denied.status_code == 403, denied.text

    with logged_in_client(app, "p33.clerk@example.com", PASSWORD) as clerk:
        assert clerk.get("/api/v1/evaluation-schemes").status_code == 200
        denied = clerk.post(
            "/api/v1/admin/evaluation-schemes",
            headers=csrf(clerk),
            json={"level": "MASTER", "copy_from_scheme_id": item["id"]},
        )
        assert denied.status_code == 403, denied.text

    with logged_in_client(app, "p33.other@example.com", PASSWORD) as teacher_client:
        assert teacher_client.get("/api/v1/evaluation-schemes").status_code == 200
        denied = teacher_client.post(
            "/api/v1/admin/evaluation-schemes",
            headers=csrf(teacher_client),
            json={"level": "MASTER", "copy_from_scheme_id": item["id"]},
        )
        assert denied.status_code == 403, denied.text

    with logged_in_client(app, "p33.vice@example.com", PASSWORD) as vice_client:
        assert vice_client.get("/api/v1/evaluation-schemes").status_code == 200
        denied = vice_client.post(
            "/api/v1/admin/evaluation-schemes",
            headers=csrf(vice_client),
            json={"level": "MASTER", "copy_from_scheme_id": item["id"]},
        )
        assert denied.status_code == 403, denied.text


def test_scheme_draft_update_activation_validation_and_audit(
    app: FastAPI,
    database: Database,
) -> None:
    make_superuser(database)
    with logged_in_client(app, "p33.superuser@example.com", PASSWORD) as admin_client:
        schemes = admin_client.get("/api/v1/evaluation-schemes").json()["items"]
        current_ug = next(item for item in schemes if item["level"] == "UNDERGRADUATE")

        wrong_level_copy = admin_client.post(
            "/api/v1/admin/evaluation-schemes",
            headers=csrf(admin_client),
            json={
                "level": "MASTER",
                "copy_from_scheme_id": current_ug["id"],
                "advisor_rubric": {
                    "title": "Ignored",
                    "dimensions": [{"title": "One", "description": "Desc", "weight_percent": 100}],
                },
            },
        )
        assert wrong_level_copy.status_code == 422, wrong_level_copy.text

        invalid_sum = admin_client.post(
            "/api/v1/admin/evaluation-schemes",
            headers=csrf(admin_client),
            json={
                "level": "MASTER",
                "advisor_rubric": {
                    "title": "Master alternative",
                    "dimensions": [
                        {"title": "A", "description": "First", "weight_percent": 60},
                        {"title": "B", "description": "Second", "weight_percent": 30},
                    ],
                },
            },
        )
        assert invalid_sum.status_code == 422, invalid_sum.text
        assert invalid_sum.json()["code"] == "VALIDATION_ERROR"

        duplicate_title = admin_client.post(
            "/api/v1/admin/evaluation-schemes",
            headers=csrf(admin_client),
            json={
                "level": "MASTER",
                "advisor_rubric": {
                    "title": "Master alternative",
                    "dimensions": [
                        {"title": "Same", "description": "First", "weight_percent": 60},
                        {"title": " same ", "description": "Second", "weight_percent": 40},
                    ],
                },
            },
        )
        assert duplicate_title.status_code == 422, duplicate_title.text

        phase4_field = admin_client.post(
            "/api/v1/admin/evaluation-schemes",
            headers=csrf(admin_client),
            json={
                "level": "MASTER",
                "advisor_weight_percent": 50,
                "advisor_rubric": {
                    "title": "Master alternative",
                    "dimensions": [{"title": "A", "description": "First", "weight_percent": 100}],
                },
            },
        )
        assert phase4_field.status_code == 422, phase4_field.text

        created = admin_client.post(
            "/api/v1/admin/evaluation-schemes",
            headers=csrf(admin_client),
            json={
                "level": "UNDERGRADUATE",
                "advisor_rubric": {
                    "title": "  New undergraduate rubric  ",
                    "dimensions": [
                        {
                            "title": "  Analysis  ",
                            "description": "  Deep analysis  ",
                            "weight_percent": 60,
                        },
                        {
                            "title": "Communication",
                            "description": "Clear writing",
                            "weight_percent": 40,
                        },
                    ],
                },
            },
        )
        assert created.status_code == 201, created.text
        draft = created.json()
        assert draft["status"] == "DRAFT"
        assert draft["version_number"] == 2
        assert draft["advisor_rubric"]["title"] == "New undergraduate rubric"
        assert draft["advisor_rubric"]["dimensions"][0]["title"] == "Analysis"

        stale = admin_client.patch(
            f"/api/v1/admin/evaluation-schemes/{draft['id']}",
            headers=csrf(admin_client),
            json={
                "version": 99,
                "advisor_rubric": {
                    "title": "Unchanged",
                    "dimensions": [{"title": "Only", "description": "One", "weight_percent": 100}],
                },
            },
        )
        assert stale.status_code == 409, stale.text
        assert stale.json()["code"] == "STALE_VERSION"

        updated_payload = {
            "version": draft["version"],
            "advisor_rubric": {
                "title": "Undergraduate v2",
                "dimensions": [
                    {"title": "One", "description": "First", "weight_percent": 50},
                    {"title": "Two", "description": "Second", "weight_percent": 50},
                ],
            },
        }
        updated = admin_client.patch(
            f"/api/v1/admin/evaluation-schemes/{draft['id']}",
            headers=csrf(admin_client),
            json=updated_payload,
        )
        assert updated.status_code == 200, updated.text
        draft = updated.json()
        assert [d["title"] for d in draft["advisor_rubric"]["dimensions"]] == [
            "One",
            "Two",
        ]

        activated = admin_client.post(
            f"/api/v1/admin/evaluation-schemes/{draft['id']}/activate",
            headers=csrf(admin_client),
            json={"version": draft["version"]},
        )
        assert activated.status_code == 200, activated.text
        active = activated.json()
        assert active["status"] == "ACTIVE"
        old = admin_client.get(f"/api/v1/evaluation-schemes/{current_ug['id']}")
        assert old.status_code == 200, old.text
        assert old.json()["status"] == "RETIRED"

        retired_body = old.json()
        edit_retired = admin_client.patch(
            f"/api/v1/admin/evaluation-schemes/{current_ug['id']}",
            headers=csrf(admin_client),
            json={
                "version": retired_body["version"],
                "advisor_rubric": updated_payload["advisor_rubric"],
            },
        )
        assert edit_retired.status_code == 409, edit_retired.text
        assert edit_retired.json()["code"] == "EVALUATION_SCHEME_NOT_EDITABLE"

    with database.read_session() as session:
        actions = set(session.scalars(select(AuditEvent.action)).all())
        assert "evaluation_scheme.created" in actions
        assert "evaluation_scheme.updated" in actions
        assert "evaluation_scheme.activated" in actions
        assert "evaluation_scheme.retired" in actions
