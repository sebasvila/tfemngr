"""Shared text-length categories: schema, database, and migration coverage."""

from __future__ import annotations

from datetime import date

import pytest
from alembic import command
from alembic.config import Config
from pydantic import ValidationError
from sqlalchemy import inspect, text

from backend.modules.admin.schemas import EmailSignatureUpdate
from backend.modules.committees.schemas import (
    CommitteeIssueCreate,
    CommitteeIssueDecision,
    CommitteeIssueDismiss,
    CommitteeReplacementCreate,
    CommitteeReplacementReject,
)
from backend.modules.directory.schemas import PersonCreateRequest
from backend.modules.enrolment.schemas import (
    TermEnrolmentRemove,
    ThesisAttemptCancel,
)
from backend.modules.people.schemas import (
    StudentTopicRequestAccessUpdate,
    TeacherAvailabilityExclusionCreate,
)
from backend.modules.reference.schemas import (
    AcademicYearCreate,
    DegreeCreate,
    KnowledgeAreaCreate,
    RoomBlackoutCreate,
)
from backend.modules.registrar.schemas import (
    RegistrarEligibilityRecord,
    RegistrarEnrolmentConfirm,
    RegistrarTaskComplete,
    RegistrarUninscription,
)
from backend.modules.reviews.schemas import AdvisorRubricInput
from backend.modules.scheduling.schemas import (
    AppointmentCancel,
    AppointmentReschedule,
)
from backend.modules.topics.schemas import (
    ConfidentialityDecision,
    ConfidentialityRequestCreate,
    TopicCreate,
)
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI
from backend.shared.domain import (
    ConfidentialityReason,
    ConfidentialityStatus,
    DegreeLevel,
    EligibilityResult,
    RegistrarOutcome,
    ThesisAttemptEnrolmentSource,
    ThesisModality,
)
from backend.shared.text_limits import (
    ACCESS_REASON_MIN_CHARS,
    CODE_MAX_CHARS,
    CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS,
    FILE_MAX_CHARS,
    LINE_MAX_CHARS,
    PAGE_MAX_CHARS,
    PARAGRAPH_MAX_CHARS,
    REFERENCE_MAX_CHARS,
    TEXT_LIMITS,
)
from tests.test_term_enrolment_migration import _seed_0039


def _config(database_url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


def _invalid(model: type, payload: dict[str, object], field: str) -> None:
    del field
    with pytest.raises(ValidationError):
        model.model_validate(payload)


def test_category_values_are_the_accepted_policy() -> None:
    assert TEXT_LIMITS == {
        "code": 32,
        "reference": 80,
        "line": 140,
        "paragraph": 320,
        "page": 2500,
        "file": 255,
    }
    assert CODE_MAX_CHARS == 32
    assert REFERENCE_MAX_CHARS == 80
    assert LINE_MAX_CHARS == 140
    assert PARAGRAPH_MAX_CHARS == 320
    assert PAGE_MAX_CHARS == 2500
    assert FILE_MAX_CHARS == 255
    assert ACCESS_REASON_MIN_CHARS == 3
    assert CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS == 10


def test_directory_schema_matches_person_categories() -> None:
    base: dict[str, object] = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada@example.com",
        "staff": {},
    }
    PersonCreateRequest.model_validate(base)
    _invalid(PersonCreateRequest, {**base, "first_name": "x" * 33}, "first_name")
    _invalid(PersonCreateRequest, {**base, "last_name": "x" * 33}, "last_name")
    _invalid(PersonCreateRequest, {**base, "id_card_number": "x" * 33}, "id_card_number")
    _invalid(PersonCreateRequest, {**base, "login_id": "x" * 81}, "login_id")

    external: dict[str, object] = {
        "first_name": "Ada",
        "last_name": "Lovelace",
        "email": "ada@example.com",
        "external": {"organisation": "Org", "notes": "x" * 321},
    }
    _invalid(PersonCreateRequest, external, "external")


def test_topics_and_confidentiality_schema_limits() -> None:
    base = {
        "title": "T" * 140,
        "abstract": "A" * 2500,
        "modality": ThesisModality.A,
        "main_area_id": "area-1",
        "degree_ids": ["degree-1"],
    }
    TopicCreate.model_validate(base)
    for field, value in (
        ("title", "T" * 141),
        ("abstract", "A" * 2501),
    ):
        with pytest.raises(ValidationError):
            TopicCreate.model_validate({**base, field: value})

    request = {
        "reason": ConfidentialityReason.CONFIDENTIAL_INDUSTRY_CONTRACT,
        "justification": "J" * 2500,
    }
    ConfidentialityRequestCreate.model_validate(request)
    with pytest.raises(ValidationError):
        ConfidentialityRequestCreate.model_validate({**request, "justification": "x" * 9})
    with pytest.raises(ValidationError):
        ConfidentialityRequestCreate.model_validate({**request, "justification": "x" * 2501})

    ConfidentialityDecision.model_validate(
        {"decision": ConfidentialityStatus.APPROVED, "note": "n" * 320, "version": 1}
    )
    with pytest.raises(ValidationError):
        ConfidentialityDecision.model_validate(
            {"decision": ConfidentialityStatus.APPROVED, "note": "n" * 321, "version": 1}
        )


def test_reviews_and_reference_schema_limits() -> None:
    AdvisorRubricInput.model_validate({"title": "R" * 140, "dimensions": []})
    for title in ("x" * 141,):
        with pytest.raises(ValidationError):
            AdvisorRubricInput.model_validate({"title": title, "dimensions": []})
    with pytest.raises(ValidationError):
        AdvisorRubricInput.model_validate(
            {
                "title": "Rubric",
                "dimensions": [
                    {
                        "title": "Dimension",
                        "description": "d" * 321,
                        "weight_percent": 100,
                    }
                ],
            }
        )

    AcademicYearCreate.model_validate(
        {
            "code": "2026-2027",
            "name": "N" * 80,
            "starts_on": date(2026, 9, 1),
            "ends_on": date(2027, 8, 31),
        }
    )
    with pytest.raises(ValidationError):
        AcademicYearCreate.model_validate(
            {
                "code": "2026-2027",
                "name": "N" * 81,
                "starts_on": date(2026, 9, 1),
                "ends_on": date(2027, 8, 31),
            }
        )
    DegreeCreate.model_validate(
        {"code": "GINF", "name": "N" * 140, "level": DegreeLevel.UNDERGRADUATE}
    )
    with pytest.raises(ValidationError):
        DegreeCreate.model_validate(
            {"code": "GINF", "name": "N" * 141, "level": DegreeLevel.UNDERGRADUATE}
        )
    KnowledgeAreaCreate.model_validate({"code": "CS", "name": "N" * 140, "description": "D" * 320})
    with pytest.raises(ValidationError):
        KnowledgeAreaCreate.model_validate(
            {"code": "CS", "name": "N" * 141, "description": "D" * 321}
        )
    RoomBlackoutCreate.model_validate({"room_id": "room-1", "scope": "CALL", "reason": "R" * 80})
    with pytest.raises(ValidationError):
        RoomBlackoutCreate.model_validate(
            {"room_id": "room-1", "scope": "CALL", "reason": "R" * 81}
        )


def test_people_policy_availability_and_actions_limits() -> None:
    StudentTopicRequestAccessUpdate.model_validate(
        {"status": "ALLOWED", "reason": "xyz", "version": 1}
    )
    with pytest.raises(ValidationError):
        StudentTopicRequestAccessUpdate.model_validate(
            {"status": "ALLOWED", "reason": "ab", "version": 1}
        )
    with pytest.raises(ValidationError):
        StudentTopicRequestAccessUpdate.model_validate(
            {"status": "ALLOWED", "reason": "x" * 321, "version": 1}
        )

    TeacherAvailabilityExclusionCreate.model_validate(
        {
            "teacher_id": "teacher-1",
            "term_id": "term-1",
            "reason_category": "LEAVE",
            "private_note": "n" * 320,
        }
    )
    with pytest.raises(ValidationError):
        TeacherAvailabilityExclusionCreate.model_validate(
            {
                "teacher_id": "teacher-1",
                "term_id": "term-1",
                "reason_category": "LEAVE",
                "private_note": "n" * 321,
            }
        )

    CommitteeIssueCreate.model_validate({"reason": "r" * 320})
    with pytest.raises(ValidationError):
        CommitteeIssueCreate.model_validate({"reason": "r" * 321})
    CommitteeIssueDecision.model_validate({"version": 1})
    CommitteeIssueDismiss.model_validate({"version": 1, "reason": "r" * 320})
    with pytest.raises(ValidationError):
        CommitteeIssueDismiss.model_validate({"version": 1, "reason": "r" * 321})
    CommitteeReplacementCreate.model_validate({"reason": "r" * 320})
    CommitteeReplacementReject.model_validate({"version": 1, "reason": "r" * 320})
    AppointmentReschedule.model_validate({"version": 1, "slot_id": "slot-1", "reason": "r" * 320})
    AppointmentCancel.model_validate({"version": 1, "reason": "r" * 320})
    with pytest.raises(ValidationError):
        AppointmentCancel.model_validate({"version": 1, "reason": "r" * 321})
    TermEnrolmentRemove.model_validate({"reason": "r" * 320, "version": 1})
    ThesisAttemptCancel.model_validate({"reason": "r" * 320, "version": 1})


def test_registrar_and_admin_schema_limits() -> None:
    RegistrarTaskComplete.model_validate(
        {
            "outcome": RegistrarOutcome.CONFIRMED,
            "academic_year_id": "ay-1",
            "external_reference": "R" * 80,
            "notes": "n" * 320,
            "version": 1,
        }
    )
    with pytest.raises(ValidationError):
        RegistrarTaskComplete.model_validate(
            {
                "outcome": RegistrarOutcome.CONFIRMED,
                "academic_year_id": "ay-1",
                "external_reference": "R" * 81,
                "notes": "n" * 321,
                "version": 1,
            }
        )
    with pytest.raises(ValidationError):
        RegistrarTaskComplete.model_validate(
            {
                "outcome": RegistrarOutcome.CONFIRMED,
                "academic_year_id": "ay-1",
                "external_reference": "R" * 80,
                "notes": "n" * 321,
                "version": 1,
            }
        )
    RegistrarEligibilityRecord.model_validate(
        {
            "result": EligibilityResult.ELIGIBLE,
            "external_reference": "R" * 80,
            "decided_on": date(2026, 12, 1),
        }
    )
    with pytest.raises(ValidationError):
        RegistrarEligibilityRecord.model_validate(
            {
                "result": EligibilityResult.NOT_ELIGIBLE,
                "reason_code": "OTHER",
                "reason_text": "r" * 321,
                "external_reference": "R" * 80,
                "decided_on": date(2026, 12, 1),
            }
        )
    RegistrarEnrolmentConfirm.model_validate(
        {
            "term_id": "term-1",
            "call_id": "call-1",
            "enrolment_source": ThesisAttemptEnrolmentSource.ORDINARY,
            "enrolled_on": date(2026, 12, 1),
            "external_reference": "R" * 80,
        }
    )
    RegistrarUninscription.model_validate({"reason": "r" * 320, "version": 1})
    with pytest.raises(ValidationError):
        RegistrarUninscription.model_validate({"reason": "r" * 321, "version": 1})

    EmailSignatureUpdate.model_validate({"ca": "c" * 140, "en": "e" * 140, "version": 1})
    with pytest.raises(ValidationError):
        EmailSignatureUpdate.model_validate({"ca": "c" * 141, "en": "e", "version": 1})


def test_migration_truncates_values_and_renames_degree_code(database_url: str) -> None:
    config = _config(database_url)
    command.upgrade(config, "0039_topic_request_access")
    _seed_0039(database_url)
    command.upgrade(config, "0045_review_text_limits")

    database = Database(database_url)
    try:
        with database.write_session() as session:
            session.execute(
                text(
                    "UPDATE person SET first_name = :first, last_name = :last "
                    "WHERE id = 'person-student'"
                ),
                {"first": "F" * 60, "last": "L" * 60},
            )
            session.execute(
                text("UPDATE academic_year SET name = :name WHERE id = 'ay-1'"),
                {"name": "Y" * 100},
            )
            session.execute(
                text(
                    "UPDATE thesis_topic SET title = :title, abstract = :abstract "
                    "WHERE id = 'topic-1'"
                ),
                {"title": "T" * 200, "abstract": "A" * 3000},
            )
            session.execute(
                text(
                    "UPDATE thesis SET title = :title, abstract = :abstract WHERE id = 'thesis-1'"
                ),
                {"title": "S" * 200, "abstract": "A" * 3000},
            )
            session.execute(
                text(
                    "UPDATE knowledge_area SET name = :name, description = :desc "
                    "WHERE id = 'area-1'"
                ),
                {"name": "K" * 200, "desc": "D" * 400},
            )
            session.execute(
                text("UPDATE registrar_event SET notes = :notes WHERE id = 'event-1'"),
                {"notes": "N" * 400},
            )
            session.execute(
                text(
                    "INSERT INTO student_topic_request_access "
                    "(id, student_id, status, reason, effective_at, created_by, "
                    "updated_by, version, created_at, updated_at) VALUES "
                    "('access-1', 'student-1', 'ALLOWED', '', :now, NULL, NULL, 1, :now, :now)"
                ),
                {"now": "2026-12-01 12:00:00"},
            )
            session.execute(
                text(
                    "INSERT INTO admin_setting "
                    "(id, key, value, description, version, created_at, updated_at) "
                    "VALUES ('sig-1', 'email.signature.ca', :value, NULL, 1, :now, :now)"
                ),
                {"value": "S" * 180, "now": "2026-12-01 12:00:00"},
            )
    finally:
        database.dispose()

    command.upgrade(config, "head")

    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            task_columns = {c["name"] for c in inspect(connection).get_columns("registrar_task")}
            assert "degree_code" in task_columns
            assert "degree_codes" not in task_columns
            assert (
                connection.execute(
                    text("SELECT length(first_name) FROM person WHERE id = 'person-student'")
                ).scalar_one()
                == 32
            )
            assert (
                connection.execute(
                    text("SELECT length(last_name) FROM person WHERE id = 'person-student'")
                ).scalar_one()
                == 32
            )
            assert (
                connection.execute(
                    text("SELECT length(name) FROM academic_year WHERE id = 'ay-1'")
                ).scalar_one()
                == 80
            )
            assert connection.execute(
                text(
                    "SELECT length(title), length(abstract) FROM thesis_topic WHERE id = 'topic-1'"
                )
            ).one() == (140, 2500)
            assert connection.execute(
                text("SELECT length(title), length(abstract) FROM thesis WHERE id = 'thesis-1'")
            ).one() == (140, 2500)
            assert connection.execute(
                text(
                    "SELECT length(name), length(description) "
                    "FROM knowledge_area WHERE id = 'area-1'"
                )
            ).one() == (140, 320)
            assert (
                connection.execute(
                    text("SELECT length(notes) FROM registrar_event WHERE id = 'event-1'")
                ).scalar_one()
                == 320
            )
            assert (
                connection.execute(
                    text("SELECT length(value) FROM admin_setting WHERE id = 'sig-1'")
                ).scalar_one()
                == 140
            )
            assert (
                connection.execute(
                    text("SELECT reason FROM student_topic_request_access WHERE id = 'access-1'")
                ).scalar_one()
                == "Initial topic-request access."
            )
    finally:
        database.dispose()


def test_migration_aborts_on_unique_truncation_collision(database_url: str) -> None:
    config = _config(database_url)
    command.upgrade(config, "0045_review_text_limits")
    prefix = "L" * 80
    database = Database(database_url)
    try:
        with database.write_session() as session:
            now = "2026-12-01 12:00:00"
            for index in (1, 2):
                person_id = f"collision-person-{index}"
                session.execute(
                    text(
                        "INSERT INTO person (id, first_name, last_name, email, "
                        "id_card_number, version, created_at, updated_at) VALUES "
                        "(:id, 'Name', 'Surname', :email, NULL, 1, :now, :now)"
                    ),
                    {"id": person_id, "email": f"collision{index}@example.com", "now": now},
                )
                session.execute(
                    text(
                        "INSERT INTO auth_user (id, status, password_hash, "
                        "must_change_password, mfa_enabled, failed_login_count, version, "
                        "created_at, updated_at, locale, person_id, login_id, mfa_required) "
                        "VALUES (:id, 'ACTIVE', NULL, 0, 0, 0, 1, :now, :now, 'en', "
                        ":person_id, :login_id, 0)"
                    ),
                    {
                        "id": f"collision-user-{index}",
                        "person_id": person_id,
                        "login_id": prefix + str(index),
                        "now": now,
                    },
                )
    finally:
        database.dispose()

    with pytest.raises(RuntimeError, match="duplicate values"):
        command.upgrade(config, "head")


def _max_length(prop: dict[str, object]) -> int | None:
    if "maxLength" in prop:
        return int(prop["maxLength"])  # type: ignore[arg-type]
    for variant in prop.get("anyOf", []):  # type: ignore[union-attr]
        if isinstance(variant, dict) and "maxLength" in variant:
            return int(variant["maxLength"])
    return None


def test_openapi_exposes_category_max_lengths(app: object) -> None:
    schema = app.openapi()["components"]["schemas"]  # type: ignore[attr-defined]
    people = schema["PersonCreateRequest"]["properties"]
    assert _max_length(people["first_name"]) == 32
    assert _max_length(people["last_name"]) == 32
    assert _max_length(people["login_id"]) == 80
    assert _max_length(people["id_card_number"]) == 32
    assert _max_length(schema["TopicCreate"]["properties"]["title"]) == 140
    assert _max_length(schema["TopicCreate"]["properties"]["abstract"]) == 2500
    justification = schema["ConfidentialityRequestCreate"]["properties"]["justification"]
    assert _max_length(justification) == 2500
    assert justification["minLength"] == 10
    assert _max_length(schema["ConfidentialityDecision"]["properties"]["note"]) == 320
    assert _max_length(schema["RegistrarTaskComplete"]["properties"]["notes"]) == 320
    assert _max_length(schema["EmailSignatureUpdate"]["properties"]["ca"]) == 140
    assert "degree_code" in schema["RegistrarTaskRead"]["properties"]
    assert "degree_codes" not in schema["RegistrarTaskRead"]["properties"]
