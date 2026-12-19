"""P3.1 migration and Phase 2 backfill tests for TermEnrolment."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select, text

from backend.modules.admin.models import FoundationSetting
from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI
from backend.shared.domain import TermEnrolmentStatus, ThesisAttemptStatus
from backend.shared.time import utc_now


def _config(database_url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


def _seed_0039(database_url: str, *, scenario: str = "standard") -> None:
    database = Database(database_url)
    now = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)
    try:
        with database.write_session() as session:
            statements = [
                "INSERT INTO academic_year "
                "(id, code, name, starts_on, ends_on, status, version, created_at, updated_at) "
                "VALUES ('ay-1', 'MIG-YEAR', 'Migration year', '2026-09-01', '2027-08-31', "
                "'ACTIVE', 1, :now, :now)",
                "INSERT INTO term "
                "(id, academic_year_id, code, name, sequence, starts_on, ends_on, "
                "inscription_deadline, enrolment_opens_at, enrolment_closes_at, status, "
                "version, created_at, updated_at) "
                "VALUES ('term-1', 'ay-1', 'MIG-T1', 'Migration term 1', 1, "
                "'2026-09-01', '2027-01-31', '2026-11-30 23:59:00', "
                "'2026-09-01 08:00:00', '2026-09-30 23:59:00', 'ACTIVE', 1, :now, :now)",
                "INSERT INTO term "
                "(id, academic_year_id, code, name, sequence, starts_on, ends_on, "
                "inscription_deadline, enrolment_opens_at, enrolment_closes_at, status, "
                "version, created_at, updated_at) "
                "VALUES ('term-2', 'ay-1', 'MIG-T2', 'Migration term 2', 2, "
                "'2027-02-01', '2027-06-30', '2027-03-30 23:59:00', "
                "'2027-02-01 08:00:00', '2027-02-20 23:59:00', 'ACTIVE', 1, :now, :now)",
                "INSERT INTO degree "
                "(id, code, name, level, status, version, created_at, updated_at, kind, "
                "tfe_credits) "
                "VALUES ('degree-1', 'MIG-DEG', 'Migration degree', 'UNDERGRADUATE', "
                "'ACTIVE', 1, :now, :now, 'SINGLE', 12)",
                "INSERT INTO defence_call "
                "(id, term_id, code, name, kind, submission_deadline, enrolment_opens_at, "
                "enrolment_closes_at, defence_starts_on, defence_ends_on, status, version, "
                "created_at, updated_at) "
                "VALUES ('call-1', 'term-1', 'MIG-ORD', 'Migration ordinary call', "
                "'ORDINARY', '2026-11-15 23:59:00', '2026-09-01 08:00:00', "
                "'2026-09-30 23:59:00', '2026-12-01', '2026-12-18', "
                "'ACTIVE', 1, :now, :now)",
                "INSERT INTO defence_call "
                "(id, term_id, code, name, kind, submission_deadline, enrolment_opens_at, "
                "enrolment_closes_at, defence_starts_on, defence_ends_on, status, version, "
                "created_at, updated_at) "
                "VALUES ('call-2', 'term-1', 'MIG-ADD', 'Migration additional call', "
                "'ADDITIONAL', '2027-01-10 23:59:00', '2026-12-01 08:00:00', "
                "'2026-12-20 23:59:00', '2027-01-20', '2027-01-31', "
                "'ACTIVE', 1, :now, :now)",
                "INSERT INTO defence_call "
                "(id, term_id, code, name, kind, submission_deadline, enrolment_opens_at, "
                "enrolment_closes_at, defence_starts_on, defence_ends_on, status, version, "
                "created_at, updated_at) "
                "VALUES ('call-3', 'term-2', 'MIG-ORD2', 'Migration ordinary call 2', "
                "'ORDINARY', '2027-05-15 23:59:00', '2027-02-01 08:00:00', "
                "'2027-02-20 23:59:00', '2027-06-01', '2027-06-18', "
                "'ACTIVE', 1, :now, :now)",
                "INSERT INTO knowledge_area "
                "(id, code, name, description, status, version, created_at, updated_at) "
                "VALUES ('area-1', 'MIG-AREA', 'Migration area', NULL, 'ACTIVE', "
                "1, :now, :now)",
                "INSERT INTO person "
                "(id, first_name, last_name, email, id_card_number, version, "
                "created_at, updated_at) "
                "VALUES ('person-teacher', 'Mig', 'Teacher', 'mig.teacher@example.com', "
                "NULL, 1, :now, :now)",
                "INSERT INTO person "
                "(id, first_name, last_name, email, id_card_number, version, "
                "created_at, updated_at) "
                "VALUES ('person-student', 'Mig', 'Student', 'mig.student@example.com', "
                "NULL, 1, :now, :now)",
                "INSERT INTO person "
                "(id, first_name, last_name, email, id_card_number, version, "
                "created_at, updated_at) "
                "VALUES ('person-student2', 'Mig', 'Student Two', 'mig.student2@example.com', "
                "NULL, 1, :now, :now)",
                "INSERT INTO teacher "
                "(id, full_time, status, version, created_at, updated_at, person_id, "
                "department, employee_id) "
                "VALUES ('teacher-1', 1, 'ACTIVE', 1, :now, :now, 'person-teacher', "
                "NULL, NULL)",
                "INSERT INTO student "
                "(id, registrar_user_id, degree_id, status, version, created_at, "
                "updated_at, person_id) "
                "VALUES ('student-1', 'MIG-REG-1', 'degree-1', 'ACTIVE', 1, :now, :now, "
                "'person-student')",
                "INSERT INTO student "
                "(id, registrar_user_id, degree_id, status, version, created_at, "
                "updated_at, person_id) "
                "VALUES ('student-2', 'MIG-REG-2', 'degree-1', 'ACTIVE', 1, :now, :now, "
                "'person-student2')",
                "INSERT INTO thesis_topic "
                "(id, owner_teacher_id, title, abstract, modality, main_area_id, "
                "secondary_area_id, status, last_interest_at, version, created_at, "
                "updated_at) "
                "VALUES ('topic-1', 'teacher-1', 'Migration topic 1', 'Migration abstract 1.', "
                "'A', 'area-1', NULL, 'ASSIGNED', NULL, 1, :now, :now)",
                "INSERT INTO thesis_topic "
                "(id, owner_teacher_id, title, abstract, modality, main_area_id, "
                "secondary_area_id, status, last_interest_at, version, created_at, "
                "updated_at) "
                "VALUES ('topic-2', 'teacher-1', 'Migration topic 2', 'Migration abstract 2.', "
                "'A', 'area-1', NULL, 'ASSIGNED', NULL, 1, :now, :now)",
                "INSERT INTO thesis_topic "
                "(id, owner_teacher_id, title, abstract, modality, main_area_id, "
                "secondary_area_id, status, last_interest_at, version, created_at, "
                "updated_at) "
                "VALUES ('topic-3', 'teacher-1', 'Migration topic 3', 'Migration abstract 3.', "
                "'A', 'area-1', NULL, 'ASSIGNED', NULL, 1, :now, :now)",
                "INSERT INTO thesis "
                "(id, student_id, source_topic_id, degree_id, title, abstract, modality, "
                "main_area_id, secondary_area_id, credits, status, version, created_at, "
                "updated_at, registrar_reference) "
                "VALUES ('thesis-1', 'student-1', 'topic-1', 'degree-1', 'Migration topic 1', "
                "'Migration abstract 1.', 'A', 'area-1', NULL, 12, 'INSCRIBED', 1, :now, :now, "
                "'MIG-INSC-1')",
                "INSERT INTO thesis "
                "(id, student_id, source_topic_id, degree_id, title, abstract, modality, "
                "main_area_id, secondary_area_id, credits, status, version, created_at, "
                "updated_at, registrar_reference) "
                "VALUES ('thesis-2', 'student-2', 'topic-2', 'degree-1', 'Migration topic 2', "
                "'Migration abstract 2.', 'A', 'area-1', NULL, 12, 'INSCRIBED', 1, :now, :now, "
                "'MIG-INSC-2')",
                "INSERT INTO thesis "
                "(id, student_id, source_topic_id, degree_id, title, abstract, modality, "
                "main_area_id, secondary_area_id, credits, status, version, created_at, "
                "updated_at, registrar_reference) "
                "VALUES ('thesis-3', 'student-1', 'topic-3', 'degree-1', 'Migration topic 3', "
                "'Migration abstract 3.', 'A', 'area-1', NULL, 12, 'INSCRIBED', 1, :now, :now, "
                "'MIG-INSC-3')",
                "INSERT INTO registrar_event "
                "(id, task_id, thesis_id, student_id, event_type, status, external_reference, "
                "academic_year_id, notes, dedupe_key, created_by_user_id, created_at, applied_at) "
                "VALUES ('event-1', NULL, 'thesis-1', 'student-1', 'ENROLMENT_CONFIRMED', "
                "'APPLIED', 'MIG-ENR-1', 'ay-1', NULL, 'mig-enr-1', NULL, :now, :now)",
                "INSERT INTO registrar_event "
                "(id, task_id, thesis_id, student_id, event_type, status, external_reference, "
                "academic_year_id, notes, dedupe_key, created_by_user_id, created_at, applied_at) "
                "VALUES ('event-2', NULL, 'thesis-1', 'student-1', 'ENROLMENT_CONFIRMED', "
                "'APPLIED', 'MIG-ENR-2', 'ay-1', NULL, 'mig-enr-2', NULL, :now, :now)",
                "INSERT INTO registrar_event "
                "(id, task_id, thesis_id, student_id, event_type, status, external_reference, "
                "academic_year_id, notes, dedupe_key, created_by_user_id, created_at, applied_at) "
                "VALUES ('event-3', NULL, 'thesis-2', 'student-2', 'ENROLMENT_CONFIRMED', "
                "'APPLIED', 'MIG-ENR-3', 'ay-1', NULL, 'mig-enr-3', NULL, :now, :now)",
            ]
            for statement in statements:
                session.execute(text(statement), {"now": now})

            attempts = [
                {
                    "id": "attempt-1",
                    "thesis_id": "thesis-1",
                    "student_id": "student-1",
                    "term_id": "term-1",
                    "call_id": "call-1",
                    "status": "EXPIRED",
                    "source": "ORDINARY",
                    "event": "event-1",
                    "eligible": datetime(2026, 11, 10, 12, 0, tzinfo=UTC),
                    "created": now,
                    "updated": now,
                },
                {
                    "id": "attempt-2",
                    "thesis_id": "thesis-1",
                    "student_id": "student-1",
                    "term_id": "term-1",
                    "call_id": "call-2",
                    "status": "ENROLLED",
                    "source": "ADDITIONAL",
                    "event": "event-2",
                    "eligible": None,
                    "created": now,
                    "updated": now,
                },
                {
                    "id": "attempt-3",
                    "thesis_id": "thesis-2",
                    "student_id": "student-2",
                    "term_id": "term-1",
                    "call_id": "call-1",
                    "status": "CLOSED",
                    "source": "ORDINARY",
                    "event": "event-3",
                    "eligible": None,
                    "created": now,
                    "updated": now,
                },
            ]
            if scenario == "conflict":
                attempts.append(
                    {
                        "id": "attempt-4",
                        "thesis_id": "thesis-3",
                        "student_id": "student-1",
                        "term_id": "term-2",
                        "call_id": "call-3",
                        "status": "ENROLLED",
                        "source": "ORDINARY",
                        "event": "event-2",
                        "eligible": None,
                        "created": now,
                        "updated": now,
                    }
                )
            if scenario == "inconsistent":
                attempts.append(
                    {
                        "id": "attempt-5",
                        "thesis_id": "thesis-2",
                        "student_id": "student-1",
                        "term_id": "term-1",
                        "call_id": "call-3",
                        "status": "ENROLLED",
                        "source": "ORDINARY",
                        "event": "event-2",
                        "eligible": None,
                        "created": now,
                        "updated": now,
                    }
                )
            for attempt in attempts:
                session.execute(
                    text(
                        "INSERT INTO thesis_attempt ("
                        "id, thesis_id, student_id, term_id, call_id, status, "
                        "enrolment_source, enrolment_confirmed_at, registrar_event_id, "
                        "additional_call_eligible_at, version, created_at, updated_at"
                        ") VALUES ("
                        ":id, :thesis_id, :student_id, :term_id, :call_id, :status, "
                        ":source, :created, :event, :eligible, 1, :created, :updated"
                        ")"
                    ),
                    attempt,
                )
            session.execute(
                text(
                    "INSERT INTO thesis_term_outcome ("
                    "id, thesis_id, term_id, status, reason, source_event_id, "
                    "source_attempt_id, decided_at, actor_user_id, notification_reference, "
                    "version, created_at, updated_at"
                    ") VALUES ("
                    "'outcome-1', 'thesis-1', 'term-1', 'PENDING', NULL, NULL, "
                    "'attempt-2', NULL, NULL, NULL, 1, :now, :now)"
                ),
                {"now": now},
            )
            session.execute(
                text(
                    "INSERT INTO thesis_term_outcome ("
                    "id, thesis_id, term_id, status, reason, source_event_id, "
                    "source_attempt_id, decided_at, actor_user_id, notification_reference, "
                    "version, created_at, updated_at"
                    ") VALUES ("
                    "'outcome-2', 'thesis-2', 'term-1', 'EVALUATED', 'Passed.', NULL, "
                    "'attempt-3', :now, NULL, NULL, 1, :now, :now)"
                ),
                {"now": now},
            )
    finally:
        database.dispose()


def _upgrade(database_url: str, revision: str) -> None:
    command.upgrade(_config(database_url), revision)


def _downgrade(database_url: str, revision: str) -> None:
    command.downgrade(_config(database_url), revision)


def test_fresh_head_has_term_enrolment_schema_and_cutover(database_url: str) -> None:
    _upgrade(database_url, "head")
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            inspector = inspect(connection)
            assert "term_enrolment" in inspector.get_table_names()
            attempt_columns = {column["name"] for column in inspector.get_columns("thesis_attempt")}
            assert {
                "term_enrolment_id",
                "submitted_at",
                "approved_at",
                "expired_at",
                "expiry_reason",
                "defended_at",
                "closed_at",
                "close_reason",
                "cancelled_at",
            } <= attempt_columns
            outcome_columns = {
                column["name"] for column in inspector.get_columns("thesis_term_outcome")
            }
            assert "term_enrolment_id" in outcome_columns
        with database.read_session() as session:
            setting = session.scalar(
                select(FoundationSetting).where(
                    FoundationSetting.key == "phase3.deadline_cutover_at"
                )
            )
            assert setting is not None
            parsed = datetime.fromisoformat(setting.value)
            assert parsed.tzinfo is not None
    finally:
        database.dispose()


def test_0039_backfill_groups_links_and_preserves_fields(database_url: str) -> None:
    _upgrade(database_url, "0039_topic_request_access")
    _seed_0039(database_url)
    _upgrade(database_url, "head")
    database = Database(database_url)
    try:
        with database.read_session() as session:
            rows = (
                session.execute(
                    text(
                        "SELECT id, student_id, thesis_id, term_id, status, terminal_at, "
                        "terminal_reason FROM term_enrolment ORDER BY id"
                    )
                )
                .mappings()
                .all()
            )
            assert len(rows) == 2
            by_thesis = {row["thesis_id"]: row for row in rows}
            active = by_thesis["thesis-1"]
            assert active["status"] == TermEnrolmentStatus.ACTIVE.value
            assert active["terminal_at"] is None
            assert active["terminal_reason"] is None
            closed = by_thesis["thesis-2"]
            assert closed["status"] == TermEnrolmentStatus.CLOSED.value
            assert closed["terminal_at"] is not None
            assert closed["terminal_reason"] == "PHASE2_BACKFILL"

            attempts = (
                session.execute(
                    text(
                        "SELECT id, term_enrolment_id, status, additional_call_eligible_at, "
                        "expired_at, expiry_reason, cancelled_at FROM thesis_attempt ORDER BY id"
                    )
                )
                .mappings()
                .all()
            )
            by_attempt = {row["id"]: row for row in attempts}
            assert by_attempt["attempt-1"]["term_enrolment_id"] == active["id"]
            assert by_attempt["attempt-2"]["term_enrolment_id"] == active["id"]
            assert by_attempt["attempt-3"]["term_enrolment_id"] == closed["id"]
            assert by_attempt["attempt-1"]["additional_call_eligible_at"] is not None
            assert by_attempt["attempt-1"]["expired_at"] is not None
            assert by_attempt["attempt-1"]["expiry_reason"] == "PHASE2_BACKFILL"
            assert by_attempt["attempt-2"]["expired_at"] is None

            outcomes = (
                session.execute(
                    text(
                        "SELECT id, term_enrolment_id, status, reason FROM thesis_term_outcome "
                        "ORDER BY id"
                    )
                )
                .mappings()
                .all()
            )
            by_outcome = {row["id"]: row for row in outcomes}
            assert by_outcome["outcome-1"]["term_enrolment_id"] == active["id"]
            assert by_outcome["outcome-1"]["status"] == "PENDING"
            assert by_outcome["outcome-2"]["term_enrolment_id"] == closed["id"]
            assert by_outcome["outcome-2"]["status"] == "EVALUATED"
            assert by_outcome["outcome-2"]["reason"] == "Passed."
            assert (
                session.scalar(
                    text(
                        "SELECT count(*) FROM admin_setting "
                        "WHERE key = 'phase3.deadline_cutover_at'"
                    )
                )
                == 1
            )
    finally:
        database.dispose()


def test_backfill_rejects_multiple_active_groups_before_ddl(database_url: str) -> None:
    _upgrade(database_url, "0039_topic_request_access")
    _seed_0039(database_url, scenario="conflict")
    with pytest.raises(RuntimeError, match="one ACTIVE TermEnrolment per student"):
        _upgrade(database_url, "head")
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            inspector = inspect(connection)
            assert "term_enrolment" not in inspector.get_table_names()
            revision = connection.execute(text("SELECT version_num FROM alembic_version")).scalar()
            assert revision == "0039_topic_request_access"
    finally:
        database.dispose()


def test_backfill_rejects_inconsistent_attempt_refs(database_url: str) -> None:
    _upgrade(database_url, "0039_topic_request_access")
    _seed_0039(database_url, scenario="inconsistent")
    with pytest.raises(RuntimeError, match="inconsistent Phase 2 attempts"):
        _upgrade(database_url, "head")
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            assert "term_enrolment" not in inspect(connection).get_table_names()
    finally:
        database.dispose()


def test_downgrade_and_upgrade_preserve_phase2_history(database_url: str) -> None:
    _upgrade(database_url, "0039_topic_request_access")
    _seed_0039(database_url)
    _upgrade(database_url, "head")
    before = datetime(2026, 11, 10, 12, 0, tzinfo=UTC).isoformat()
    _downgrade(database_url, "0039_topic_request_access")
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            inspector = inspect(connection)
            assert "term_enrolment" not in inspector.get_table_names()
            columns = {column["name"] for column in inspector.get_columns("thesis_attempt")}
            assert "term_enrolment_id" not in columns
            outcome_columns = {
                column["name"] for column in inspector.get_columns("thesis_term_outcome")
            }
            assert "term_enrolment_id" not in outcome_columns
        with database.read_session() as session:
            row = session.execute(
                text(
                    "SELECT status, additional_call_eligible_at FROM thesis_attempt "
                    "WHERE id = 'attempt-1'"
                )
            ).one()
            assert row.status == "EXPIRED"
            assert row.additional_call_eligible_at is not None
            assert datetime.fromisoformat(str(row.additional_call_eligible_at)).replace(
                tzinfo=UTC
            ) == datetime.fromisoformat(before)
            outcome = session.execute(
                text("SELECT status, reason FROM thesis_term_outcome WHERE id = 'outcome-2'")
            ).one()
            assert outcome.status == "EVALUATED"
            assert outcome.reason == "Passed."
            assert (
                session.scalar(
                    text(
                        "SELECT count(*) FROM admin_setting "
                        "WHERE key = 'phase3.deadline_cutover_at'"
                    )
                )
                == 0
            )
    finally:
        database.dispose()
    _upgrade(database_url, "head")
    database = Database(database_url)
    try:
        with database.read_session() as session:
            assert session.scalar(text("SELECT count(*) FROM term_enrolment")) == 2
            assert session.scalar(text("SELECT count(*) FROM thesis_attempt")) == 3
            assert (
                session.scalar(
                    text("SELECT count(*) FROM thesis_attempt WHERE term_enrolment_id IS NULL")
                )
                == 0
            )
            assert session.scalar(text("SELECT count(*) FROM thesis_term_outcome")) == 2
            assert (
                session.scalar(
                    text(
                        "SELECT count(*) FROM admin_setting "
                        "WHERE key = 'phase3.deadline_cutover_at'"
                    )
                )
                == 1
            )
            row = session.execute(
                text("SELECT status FROM thesis_attempt WHERE id = 'attempt-3'")
            ).one()
            assert row.status == ThesisAttemptStatus.CLOSED.value
            assert utc_now().tzinfo is not None
    finally:
        database.dispose()
