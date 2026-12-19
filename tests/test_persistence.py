"""Persistence, identifier, seed, and migration tests."""

from __future__ import annotations

import time
from datetime import UTC
from uuid import RFC_4122, UUID

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine, inspect, select, text, update
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm.exc import StaleDataError

from backend.cli.seed import FOUNDATION_SETTINGS, seed_database
from backend.config import Settings
from backend.main import create_app
from backend.modules.admin.models import FoundationSetting
from backend.modules.admin.repository import SettingRepository
from backend.modules.committees.models import CommitteeReplacement
from backend.modules.identity.models import RoleAssignment, User
from backend.modules.identity.roles import Role
from backend.modules.people.models import (
    ExternalPerson,
    Person,
    Staff,
    Student,
    Teacher,
    TeacherArea,
)
from backend.modules.reference.models import AcademicYear, DefenceCall, Degree, KnowledgeArea, Term
from backend.platform.db import Database
from backend.platform.schema import (
    ALEMBIC_INI,
    SchemaMismatchError,
    head_revision,
    inspect_schema,
    require_current_schema,
)
from backend.shared.ids import new_uuid7, new_uuid7_str
from backend.shared.time import utc_now
from tests.support import create_account
from tests.test_committees import _seed


def test_uuid7_has_version_variant_and_timestamp() -> None:
    before = time.time_ns() // 1_000_000
    identifiers = [new_uuid7() for _ in range(100)]
    after = time.time_ns() // 1_000_000

    assert len(set(identifiers)) == len(identifiers)
    for identifier in identifiers:
        assert identifier.version == 7
        assert identifier.variant == RFC_4122
        timestamp_ms = (identifier.int >> 80) & ((1 << 48) - 1)
        # A millisecond boundary or a clock rollback can move the embedded
        # timestamp by one tick relative to the Python measurements; the
        # version, variant, and uniqueness assertions remain authoritative.
        assert before - 1 <= timestamp_ms <= after + 1


def test_uuid7_text_round_trip() -> None:
    value = new_uuid7_str()

    assert str(UUID(value)) == value


def test_utc_now_is_timezone_aware() -> None:
    value = utc_now()

    assert value.tzinfo is UTC


def test_sqlite_pragmas_are_applied(database: Database) -> None:
    with database.write_engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA journal_mode").scalar_one() == "wal"
        assert connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one() == 1
        assert connection.exec_driver_sql("PRAGMA busy_timeout").scalar_one() == 5000
        assert connection.exec_driver_sql("PRAGMA synchronous").scalar_one() == 2

    with database.read_engine.connect() as connection:
        assert connection.exec_driver_sql("PRAGMA query_only").scalar_one() == 1


def test_read_session_cannot_write(database: Database) -> None:
    with pytest.raises(OperationalError, match="readonly"), database.read_session() as session:
        session.execute(
            text(
                "INSERT INTO admin_setting "
                "(id, key, value, version, created_at, updated_at) "
                "VALUES ('read-only-test', 'read-only-test', 'x', 1, "
                "'2026-01-01 00:00:00', '2026-01-01 00:00:00')"
            )
        )


def test_write_session_commits(database: Database) -> None:
    with database.write_session() as session:
        SettingRepository(session).create(key="test.committed", value="yes")

    with database.read_session() as session:
        setting = SettingRepository(session).get_by_key("test.committed")

    assert setting is not None
    assert setting.value == "yes"
    assert setting.version == 1
    assert setting.created_at.tzinfo is not None
    assert setting.updated_at.tzinfo is not None


def test_failed_transaction_leaves_no_partial_write(database: Database) -> None:
    with pytest.raises(RuntimeError, match="abort"), database.write_session() as session:
        SettingRepository(session).create(key="test.rollback", value="no")
        raise RuntimeError("abort")

    with database.read_session() as session:
        assert SettingRepository(session).get_by_key("test.rollback") is None


def test_optimistic_concurrency_rejects_stale_write(database: Database) -> None:
    with pytest.raises(StaleDataError), database.write_session() as session:
        repository = SettingRepository(session)
        setting = repository.create(key="test.concurrent", value="first")
        session.execute(
            update(FoundationSetting)
            .where(FoundationSetting.id == setting.id)
            .values(version=FoundationSetting.version + 1)
            .execution_options(synchronize_session=False)
        )
        setting.value = "second"

    with database.read_session() as session:
        assert SettingRepository(session).get_by_key("test.concurrent") is None


def test_seed_is_idempotent(database: Database) -> None:
    first = seed_database(database)
    second = seed_database(database)

    assert first.created == len(FOUNDATION_SETTINGS)
    assert first.total == len(FOUNDATION_SETTINGS) + 1
    assert second.created == 0
    assert second.total == len(FOUNDATION_SETTINGS) + 1

    with database.read_session() as session:
        settings = SettingRepository(session).list_all()
        assert {setting.key for setting in settings} == {
            *(key for key, _, _ in FOUNDATION_SETTINGS),
            "phase3.deadline_cutover_at",
        }


def test_seed_repairs_changed_values(database: Database) -> None:
    seed_database(database)
    with database.write_session() as session:
        setting = SettingRepository(session).get_by_key("foundation.site_name")
        assert setting is not None
        setting.value = "Wrong name"

    result = seed_database(database)

    assert result.created == 0
    with database.read_session() as session:
        setting = SettingRepository(session).get_by_key("foundation.site_name")
        assert setting is not None
        assert setting.value == "OficinaTFE"
        assert setting.version > 1


def test_seed_reference_and_people_data_is_idempotent(database: Database) -> None:
    first = seed_database(database)
    second = seed_database(database)

    assert first.reference_created == 9
    assert first.reference_total == 9
    assert first.people_created == 5
    assert first.people_total == 5
    assert second.reference_created == 0
    assert second.people_created == 0
    assert second.reference_total == 9
    assert second.people_total == 5

    with database.read_session() as session:
        degrees = session.scalars(select(Degree).order_by(Degree.code)).all()
        assert {degree.level for degree in degrees} == {"UNDERGRADUATE", "MASTER"}
        teachers = session.scalars(select(Teacher).order_by(Teacher.id)).all()
        students = session.scalars(select(Student).order_by(Student.id)).all()
        external = session.scalars(select(ExternalPerson)).all()
        assert len(teachers) == 2
        assert len(students) == 2
        assert len(external) == 1
        seed_accounts = {user.login_id: user for user in session.scalars(select(User)).all()}
        assert {"ana.puig", "jordi.serra", "laura.vidal", "marc.roca"} <= set(seed_accounts)
        assert all(seed_accounts[login].password_hash is None for login in seed_accounts)
        assert session.scalar(
            select(Teacher).where(Teacher.person_id == seed_accounts["ana.puig"].person_id)
        )
        assert session.scalar(
            select(Student).where(Student.person_id == seed_accounts["laura.vidal"].person_id)
        )
        assert session.scalar(select(AcademicYear).where(AcademicYear.code == "2026-2027"))
        assert session.scalar(select(Term).where(Term.code == "T2"))
        assert session.scalar(select(DefenceCall).where(DefenceCall.code == "T2-ORD"))
        assert session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == "CS"))
        assert session.scalar(select(TeacherArea)) is not None


def test_migration_reaches_head_from_empty_database(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")

    database = Database(database_url)
    try:
        status = inspect_schema(database)
        with database.read_engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
            user_columns = {
                column["name"] for column in inspect(connection).get_columns("auth_user")
            }
            outbox_columns = {
                column["name"] for column in inspect(connection).get_columns("outbox_event")
            }
            degree_columns = {
                column["name"] for column in inspect(connection).get_columns("degree")
            }
            request_columns = {
                column["name"] for column in inspect(connection).get_columns("topic_request")
            }
            event_columns = {
                column["name"] for column in inspect(connection).get_columns("registrar_event")
            }
            item_columns = {
                column["name"] for column in inspect(connection).get_columns("registrar_task_item")
            }
            call_columns = {
                column["name"] for column in inspect(connection).get_columns("defence_call")
            }
            attempt_columns = {
                column["name"] for column in inspect(connection).get_columns("thesis_attempt")
            }
            run_columns = {
                column["name"] for column in inspect(connection).get_columns("committee_run")
            }
            committee_columns = {
                column["name"] for column in inspect(connection).get_columns("committee")
            }
            member_columns = {
                column["name"] for column in inspect(connection).get_columns("committee_member")
            }
            issue_columns = {
                column["name"] for column in inspect(connection).get_columns("committee_issue")
            }
            issue_status_length = next(
                column
                for column in inspect(connection).get_columns("committee_issue")
                if column["name"] == "status"
            )["type"].length
            replacement_columns = {
                column["name"]
                for column in inspect(connection).get_columns("committee_replacement")
            }
            scheduling_run_columns = {
                column["name"] for column in inspect(connection).get_columns("scheduling_run")
            }
            appointment_columns = {
                column["name"] for column in inspect(connection).get_columns("defence_appointment")
            }
        assert status.is_current
        assert status.current_revision == head_revision()
        assert "closed_reason" in request_columns
        assert "locale" in user_columns
        assert "mfa_required" in user_columns
        assert "request_id" in outbox_columns
        assert "kind" in degree_columns
        assert "tfe_credits" in degree_columns
        assert {"item_id", "student_id", "teacher_id", "person_id"} <= event_columns
        assert {"enrolment_opens_at", "enrolment_closes_at"} <= call_columns
        assert {
            "thesis_id",
            "student_id",
            "term_id",
            "call_id",
            "enrolment_source",
            "additional_call_eligible_at",
        } <= attempt_columns
        assert {
            "call_id",
            "term_id",
            "scope",
            "trigger",
            "status",
            "policy_version",
            "service_snapshot_json",
            "availability_snapshot_json",
            "diagnostics_json",
        } <= run_columns
        assert {
            "run_id",
            "attempt_id",
            "term_id",
            "call_id",
            "status",
            "policy_version",
            "reused_from_committee_id",
            "superseded_by_id",
        } <= committee_columns
        assert {
            "committee_id",
            "teacher_id",
            "role",
            "full_time_snapshot",
            "area_ids_snapshot",
            "degree_ids_snapshot",
            "service_count_snapshot",
            "weighted_load_snapshot",
            "rule_trace_json",
        } <= member_columns
        assert {
            "committee_id",
            "committee_member_id",
            "teacher_id",
            "created_by_user_id",
            "decided_by_user_id",
            "decided_at",
            "decision_reason",
            "reason",
            "status",
        } <= issue_columns
        assert issue_status_length >= len("REPLACEMENT_PENDING")
        assert {
            "issue_id",
            "old_committee_id",
            "new_committee_id",
            "run_id",
            "mode",
            "scope",
            "replaced_committee_member_id",
            "requested_teacher_id",
            "status",
            "reason",
            "decision_reason",
            "requested_by_user_id",
            "completed_by_user_id",
            "completed_at",
            "revalidation_json",
            "diagnostics_json",
        } <= replacement_columns
        assert {
            "call_id",
            "term_id",
            "scope",
            "trigger",
            "status",
            "solver_status",
            "policy_version",
            "parameters_json",
            "targets_json",
            "slot_snapshot_json",
            "room_snapshot_json",
            "blackout_snapshot_json",
            "availability_snapshot_json",
            "fixed_appointments_snapshot_json",
            "plan_snapshot_json",
            "diagnostics_json",
            "target_count",
            "assigned_count",
            "created_count",
            "changed_count",
            "diagnostic_count",
            "objective_value",
            "input_fingerprint",
            "requested_by_user_id",
            "claimed_by",
            "lease_expires_at",
            "available_at",
            "attempts",
            "max_attempts",
            "error_code",
            "error_message",
        } <= scheduling_run_columns
        assert {
            "attempt_id",
            "committee_id",
            "call_id",
            "slot_id",
            "room_id",
            "run_id",
            "state",
            "source",
            "pinned",
            "confirmed_by_user_id",
            "confirmed_at",
            "cancelled_by_user_id",
            "cancelled_at",
            "cancel_reason",
            "superseded_by_id",
            "version",
        } <= appointment_columns
        assert {
            "task_id",
            "item_type",
            "status",
            "external_reference",
            "thesis_id",
            "student_id",
            "teacher_id",
            "person_id",
            "term_id",
            "call_id",
        } <= item_columns
        assert "admin_setting" in tables
        assert "auth_user" in tables
        assert "auth_session" in tables
        assert "auth_token" in tables
        assert "auth_role_assignment" in tables
        assert "audit_event" in tables
        assert "academic_year" in tables
        assert "term" in tables
        assert "degree" in tables
        assert "double_degree_base" in tables
        assert "thesis_topic" in tables
        assert "thesis_topic_degree" in tables
        assert "confidentiality_request" in tables
        assert "topic_request" in tables
        assert "thesis" in tables
        assert "thesis_degree" in tables
        assert "thesis_supervisor" in tables
        assert "thesis_agreement" in tables
        assert "registrar_task" in tables
        assert "registrar_task_item" in tables
        assert "csv_import_batch" in tables
        assert "csv_import_row" in tables
        assert "eligibility_decision" in tables
        assert "thesis_attempt" in tables
        assert "thesis_term_outcome" in tables
        assert "committee_run" in tables
        assert "committee" in tables
        assert "committee_member" in tables
        assert "committee_issue" in tables
        assert "committee_replacement" in tables
        assert "scheduling_run" in tables
        assert "defence_appointment" in tables
        assert "registrar_event" in tables
        assert "knowledge_area" in tables
        assert "defence_call" in tables
        assert "teacher" in tables
        assert "student" in tables
        assert "external_person" in tables
        assert "staff" in tables
        assert "outbox_event" in tables
        assert "email_delivery" in tables
        assert "alembic_version" in tables
        assert "auth_mfa_policy" not in tables
    finally:
        database.dispose()


def test_phase_two_upgrades_populated_0020_database(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "0020_topic_request_closed_reason")
    now = utc_now()

    database = Database(database_url)
    try:
        with database.write_session() as session:
            for statement in (
                "INSERT INTO academic_year "
                "(id, code, name, starts_on, ends_on, status, version, created_at, updated_at) "
                "VALUES ('ay-1', 'MIG-YEAR', 'Migration year', '2026-09-01', '2027-08-31', "
                "'ACTIVE', 1, :now, :now)",
                "INSERT INTO term "
                "(id, academic_year_id, code, name, sequence, starts_on, ends_on, "
                "inscription_deadline, enrolment_opens_at, enrolment_closes_at, status, "
                "version, created_at, updated_at) "
                "VALUES ('term-1', 'ay-1', 'MIG-T1', 'Migration term', 1, "
                "'2026-09-01', '2027-01-31', '2026-11-30 23:59:00', "
                "'2026-09-01 08:00:00', '2026-09-30 23:59:00', 'ACTIVE', 1, :now, :now)",
                "INSERT INTO degree "
                "(id, code, name, level, status, version, created_at, updated_at, kind, "
                "tfe_credits) "
                "VALUES ('degree-1', 'MIG-DEG', 'Migration degree', 'UNDERGRADUATE', "
                "'ACTIVE', 1, :now, :now, 'SINGLE', 12)",
                "INSERT INTO defence_call "
                "(id, term_id, code, name, kind, submission_deadline, defence_starts_on, "
                "defence_ends_on, status, version, created_at, updated_at) "
                "VALUES ('call-1', 'term-1', 'MIG-ORD', 'Migration ordinary call', "
                "'ORDINARY', '2026-11-15 23:59:00', '2026-12-01', '2026-12-18', "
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
                "INSERT INTO thesis_topic "
                "(id, owner_teacher_id, title, abstract, modality, main_area_id, "
                "secondary_area_id, status, last_interest_at, version, created_at, "
                "updated_at) "
                "VALUES ('topic-1', 'teacher-1', 'Migration topic', 'Migration abstract.', "
                "'A', 'area-1', NULL, 'ASSIGNED', NULL, 1, :now, :now)",
                "INSERT INTO thesis_topic_degree (id, topic_id, degree_id) "
                "VALUES ('topic-degree-1', 'topic-1', 'degree-1')",
                "INSERT INTO topic_request "
                "(id, topic_id, student_id, degree_id, status, version, created_at, "
                "updated_at, closed_reason) "
                "VALUES ('request-1', 'topic-1', 'student-1', 'degree-1', 'ACCEPTED', "
                "1, :now, :now, NULL)",
                "INSERT INTO thesis "
                "(id, student_id, source_topic_id, degree_id, title, abstract, modality, "
                "main_area_id, secondary_area_id, credits, status, version, created_at, "
                "updated_at, registrar_reference) "
                "VALUES ('thesis-1', 'student-1', 'topic-1', 'degree-1', 'Migration topic', "
                "'Migration abstract.', 'A', 'area-1', NULL, 12, 'INSCRIBED', 1, :now, :now, "
                "'MIG-INSC-1')",
                "INSERT INTO thesis_degree "
                "(id, thesis_id, degree_id, kind, code, name, level, tfe_credits) "
                "VALUES ('thesis-degree-1', 'thesis-1', 'degree-1', 'PRIMARY', 'MIG-DEG', "
                "'Migration degree', 'UNDERGRADUATE', 12)",
                "INSERT INTO thesis_supervisor "
                "(id, thesis_id, role, teacher_id, external_person_id) "
                "VALUES ('supervisor-1', 'thesis-1', 'ADVISOR', 'teacher-1', NULL)",
                "INSERT INTO thesis_agreement "
                "(id, thesis_id, student_accepted_at, approver_accepted_at, version, "
                "created_at, updated_at, student_accepted_by_user_id, "
                "approver_accepted_by_user_id, student_accepted_thesis_version, "
                "approver_accepted_thesis_version) "
                "VALUES ('agreement-1', 'thesis-1', :now, :now, 1, :now, :now, NULL, NULL, 1, 1)",
                "INSERT INTO registrar_task "
                "(id, task_type, status, thesis_id, student_registrar_user_id, "
                "student_name, degree_codes, title, modality, credits, approver_name, "
                "confidentiality_status, academic_year_id, external_reference, "
                "rejection_reason, notes, completed_by_user_id, completed_at, "
                "dedupe_key, version, created_at, updated_at) "
                "VALUES ('task-1', 'THESIS_INSCRIPTION', 'COMPLETED', 'thesis-1', "
                "'MIG-REG-1', 'Mig Student', 'MIG-DEG', 'Migration topic', 'A', 12, "
                "'Mig Teacher', NULL, 'ay-1', 'MIG-INSC-1', NULL, NULL, NULL, :now, "
                "'migration-task-1', 1, :now, :now)",
                "INSERT INTO registrar_event "
                "(id, task_id, thesis_id, event_type, status, external_reference, "
                "academic_year_id, rejection_reason, notes, dedupe_key, "
                "created_by_user_id, created_at, applied_at) "
                "VALUES ('event-1', 'task-1', 'thesis-1', 'THESIS_INSCRIPTION_CONFIRMED', "
                "'APPLIED', 'MIG-INSC-1', 'ay-1', NULL, NULL, 'migration-event-1', "
                "NULL, :now, :now)",
            ):
                session.execute(text(statement), {"now": now})

        command.upgrade(config, "head")

        with database.read_session() as session:
            assert (
                session.scalar(text("SELECT version_num FROM alembic_version")) == head_revision()
            )
            thesis_status = session.scalar(text("SELECT status FROM thesis WHERE id = 'thesis-1'"))
            request_status = session.scalar(
                text("SELECT status FROM topic_request WHERE id = 'request-1'")
            )
            task_status = session.scalar(
                text("SELECT status FROM registrar_task WHERE id = 'task-1'")
            )
            event_status = session.scalar(
                text("SELECT status FROM registrar_event WHERE id = 'event-1'")
            )
            assert thesis_status == "INSCRIBED"
            assert request_status == "ACCEPTED"
            assert task_status == "COMPLETED"
            assert event_status == "APPLIED"
            assert (
                session.scalar(text("SELECT kind FROM thesis_degree WHERE id = 'thesis-degree-1'"))
                == "PRIMARY"
            )
            call = session.execute(
                text(
                    "SELECT enrolment_opens_at, enrolment_closes_at "
                    "FROM defence_call WHERE id = 'call-1'"
                )
            ).one()
            assert call.enrolment_opens_at is not None
            assert call.enrolment_closes_at is not None
            access = session.execute(
                text(
                    "SELECT status FROM student_topic_request_access WHERE student_id = 'student-1'"
                )
            ).one()
            assert access.status == "ALLOWED"
            tables = set(inspect(session.connection()).get_table_names())
            assert "student_topic_request_access" in tables
            assert "student_academic_state" not in tables
            assert "thesis_attempt" in tables
            assert "committee" in tables
            assert "scheduling_run" in tables
            assert "defence_appointment" in tables
    finally:
        database.dispose()


def test_0015_adds_degree_kind_and_credit_schema(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "0014_discard_disabled_profile_roles")

    database = Database(database_url)
    now = utc_now()
    try:
        with database.write_session() as session:
            session.execute(
                text(
                    "INSERT INTO degree "
                    "(id, code, name, level, status, version, created_at, updated_at) "
                    "VALUES ('degree-1', 'GINF', 'Computer Engineering', "
                    "'UNDERGRADUATE', 'ACTIVE', 1, :now, :now)"
                ),
                {"now": now},
            )

        command.upgrade(config, "head")

        with database.read_session() as session:
            row = session.execute(
                text("SELECT kind, tfe_credits FROM degree WHERE id = 'degree-1'")
            ).one()
            assert row.kind == "SINGLE"
            assert row.tfe_credits is None
            assert session.scalar(text("SELECT count(*) FROM double_degree_base")) == 0
            tables = set(inspect(session.connection()).get_table_names())
            assert "thesis_topic" in tables
            assert "topic_request" in tables
            assert "thesis" in tables
            assert "thesis_agreement" in tables
            assert "registrar_task" in tables
            assert "registrar_task_item" in tables
            assert "csv_import_batch" in tables
            assert "csv_import_row" in tables
            assert "eligibility_decision" in tables
            assert "thesis_attempt" in tables
            assert "thesis_term_outcome" in tables
            assert "committee_run" in tables
            assert "committee" in tables
            assert "committee_member" in tables
            assert "committee_issue" in tables
            assert "committee_replacement" in tables
            assert "registrar_event" in tables
            assert (
                session.scalar(text("SELECT version_num FROM alembic_version")) == head_revision()
            )
    finally:
        database.dispose()


def test_0014_discards_roles_on_disabled_profiles(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "0013_mfa_account_requirement")

    database = Database(database_url)
    try:
        with database.write_session() as session:
            person = Person(
                first_name="Migration",
                last_name="Roles",
                email="migration.roles@example.com",
            )
            session.add(person)
            session.flush()
            session.add(Staff(person_id=person.id, status="DISABLED"))
            session.add(Teacher(person_id=person.id, full_time=True, status="ACTIVE"))
            user = User(
                person_id=person.id,
                login_id="migration.roles",
                status="ACTIVE",
            )
            session.add(user)
            session.flush()
            session.add(
                RoleAssignment(
                    user_id=user.id,
                    profile_type="STAFF",
                    role="SUPERUSER",
                )
            )
            session.add(
                RoleAssignment(
                    user_id=user.id,
                    profile_type="TEACHER",
                    role="VICEDEAN",
                )
            )

            degree_id = new_uuid7_str()
            session.execute(
                text(
                    "INSERT INTO degree "
                    "(id, code, name, level, status, version, created_at, updated_at) "
                    "VALUES (:id, 'MIGRATION-MFA', 'Migration MFA degree', "
                    "'UNDERGRADUATE', 'ACTIVE', 1, :now, :now)"
                ),
                {"id": degree_id, "now": utc_now()},
            )
            student_person = Person(
                first_name="Student",
                last_name="MFA",
                email="migration.student.mfa@example.com",
            )
            session.add(student_person)
            session.flush()
            session.add(
                Student(
                    person_id=student_person.id,
                    degree_id=degree_id,
                    status="ACTIVE",
                )
            )
            student_user = User(
                person_id=student_person.id,
                login_id="migration.student.mfa",
                status="ACTIVE",
                mfa_enabled=True,
                mfa_required=True,
                mfa_secret_encrypted="placeholder",
            )
            session.add(student_user)
            session.flush()
    finally:
        database.dispose()

    command.upgrade(config, "head")

    database = Database(database_url)
    try:
        with database.read_session() as session:
            user = session.scalar(select(User).where(User.login_id == "migration.roles"))
            assert user is not None
            roles = set(
                session.scalars(
                    select(RoleAssignment.role).where(RoleAssignment.user_id == user.id)
                ).all()
            )
            assert roles == {"VICEDEAN"}

            student_user = session.scalar(
                select(User).where(User.login_id == "migration.student.mfa")
            )
            assert student_user is not None
            assert student_user.mfa_enabled is False
            assert student_user.mfa_required is False
            assert student_user.mfa_secret_encrypted is None
    finally:
        database.dispose()


def test_migration_can_downgrade(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "head")
    command.downgrade(config, "base")

    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
        assert "admin_setting" not in tables
        assert "auth_user" not in tables
        assert "audit_event" not in tables
    finally:
        database.dispose()


def test_committee_replacement_status_migration_cycle(
    migrated_database_url: str,
) -> None:
    database = Database(migrated_database_url)
    try:
        create_account(
            database,
            email="admin@example.com",
            password="Migration-Horse-2026!Aa",
            roles=(Role.SUPERUSER,),
        )
        fixture = _seed(database, with_previous_year=False)
        with database.write_session() as session:
            admin = session.scalar(select(User).where(User.login_id == "admin"))
            assert admin is not None
            replacement = CommitteeReplacement(
                old_committee_id=fixture.committee_id,
                mode="PRE_SCHEDULING",
                scope="SINGLE_MEMBER",
                status="COMPLETED",
                reason="Migration cycle replacement.",
                requested_by_user_id=admin.id,
                completed_by_user_id=admin.id,
                completed_at=utc_now(),
                revalidation_json="{}",
                diagnostics_json="[]",
            )
            session.add(replacement)
            session.flush()
            replacement_id = replacement.id
    finally:
        database.dispose()

    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", migrated_database_url)
    command.downgrade(config, "0033_defence_call_issue_cutoff")

    engine = create_engine(migrated_database_url)
    try:
        with engine.connect() as connection:
            row = connection.execute(
                text(
                    "SELECT status, approved_by_user_id, approved_at "
                    "FROM committee_replacement WHERE id = :id"
                ),
                {"id": replacement_id},
            ).one()
            assert row[0] == "APPROVED"
            assert row[1] is not None
            assert row[2] is not None
            columns = {
                column["name"]
                for column in inspect(connection).get_columns("committee_replacement")
            }
            assert "completed_by_user_id" not in columns
            assert "approved_by_user_id" in columns
    finally:
        engine.dispose()

    command.upgrade(config, "head")

    engine = create_engine(migrated_database_url)
    try:
        with engine.connect() as connection:
            row = connection.execute(
                text(
                    "SELECT status, completed_by_user_id, completed_at "
                    "FROM committee_replacement WHERE id = :id"
                ),
                {"id": replacement_id},
            ).one()
            assert row[0] == "COMPLETED"
            assert row[1] is not None
            assert row[2] is not None
            columns = {
                column["name"]
                for column in inspect(connection).get_columns("committee_replacement")
            }
            assert "completed_by_user_id" in columns
            assert "approved_by_user_id" not in columns
    finally:
        engine.dispose()


def test_unmigrated_database_is_rejected(database_url: str) -> None:
    database = Database(database_url)
    try:
        with pytest.raises(SchemaMismatchError, match="alembic upgrade head"):
            require_current_schema(database)
    finally:
        database.dispose()


def test_app_refuses_to_start_without_migration(database_url: str) -> None:
    settings = Settings(
        environment="test",
        database_url=database_url,
        secret_key=SecretStr("test-only-secret"),
        log_level="WARNING",
    )
    app = create_app(settings)

    with pytest.raises(SchemaMismatchError, match="alembic upgrade head"), TestClient(app):
        pass


def test_external_profile_migration_reactivates_archived_records(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "0011_user_profiles")

    database = Database(database_url)
    now = utc_now()
    try:
        with database.write_session() as session:
            session.execute(
                text(
                    "INSERT INTO person "
                    "(id, first_name, last_name, email, version, created_at, updated_at) "
                    "VALUES ('person-external', 'Archived', 'External', "
                    "'archived@example.com', 1, :now, :now)"
                ),
                {"now": now},
            )
            session.execute(
                text(
                    "INSERT INTO external_person "
                    "(id, person_id, organisation, notes, status, version, created_at, updated_at) "
                    "VALUES ('external-archived', 'person-external', 'External Labs', NULL, "
                    "'DISABLED', 1, :now, :now)"
                ),
                {"now": now},
            )

        command.upgrade(config, "head")

        with database.read_session() as session:
            status = session.scalar(
                text("SELECT status FROM external_person WHERE id = 'external-archived'")
            )
            assert status == "ACTIVE"
    finally:
        database.dispose()


def test_identity_migration_backfills_people_and_login_ids(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "0006_outbox_request_id")

    database = Database(database_url)
    now = utc_now()
    try:
        with database.write_session() as session:
            session.execute(
                text(
                    "INSERT INTO degree "
                    "(id, code, name, level, status, version, created_at, updated_at) "
                    "VALUES (:id, 'GINF', 'Computer engineering', 'UNDERGRADUATE', "
                    "'ACTIVE', 1, :now, :now)"
                ),
                {"id": "degree-1", "now": now},
            )
            for user_id, email, display_name in (
                ("user-1", "ada@example.com", "Ada Lovelace"),
                ("user-2", "ada@school.test", "Ada Second"),
            ):
                session.execute(
                    text(
                        "INSERT INTO auth_user "
                        "(id, email, display_name, status, version, created_at, updated_at) "
                        "VALUES (:id, :email, :display_name, 'ACTIVE', 1, :now, :now)"
                    ),
                    {
                        "id": user_id,
                        "email": email,
                        "display_name": display_name,
                        "now": now,
                    },
                )
            session.execute(
                text(
                    "INSERT INTO student "
                    "(id, user_id, first_name, last_name, email, id_card_number, "
                    "registrar_reference, degree_id, status, version, created_at, updated_at) "
                    "VALUES ('student-1', 'user-1', 'Ada', 'Lovelace', 'ada@example.com', "
                    "'CARD-1', 'REG-1', 'degree-1', 'ACTIVE', 1, :now, :now)"
                ),
                {"now": now},
            )
            session.execute(
                text(
                    "INSERT INTO teacher "
                    "(id, user_id, first_name, last_name, email, full_time, status, "
                    "version, created_at, updated_at) "
                    "VALUES ('teacher-1', NULL, 'Grace', 'Hopper', 'grace@example.com', 1, "
                    "'ACTIVE', 1, :now, :now)"
                ),
                {"now": now},
            )
            session.execute(
                text(
                    "INSERT INTO external_person "
                    "(id, first_name, last_name, email, organisation, notes, status, "
                    "version, created_at, updated_at) "
                    "VALUES ('external-1', 'Elena', 'Bosch', 'elena@example.com', "
                    "'External Labs', NULL, 'ACTIVE', 1, :now, :now)"
                ),
                {"now": now},
            )

        command.upgrade(config, "head")

        with database.read_session() as session:
            person_count = session.scalar(text("SELECT COUNT(*) FROM person"))
            assert person_count == 4
            login_rows = session.execute(
                text("SELECT id, login_id, person_id FROM auth_user ORDER BY id")
            ).all()
            assert sorted(row.login_id for row in login_rows) == ["ada", "ada-2", "grace"]
            assert all(row.person_id for row in login_rows)
            student_row = session.execute(
                text(
                    "SELECT s.registrar_user_id, p.email, p.id_card_number "
                    "FROM student s JOIN person p ON p.id = s.person_id"
                )
            ).one()
            assert student_row.registrar_user_id == "REG-1"
            assert student_row.email == "ada@example.com"
            assert student_row.id_card_number == "CARD-1"
            columns = {
                column["name"] for column in inspect(session.connection()).get_columns("auth_user")
            }
            assert "email" not in columns
            assert "display_name" not in columns
            assert "login_id" in columns
            assert "disabled_reason" in columns
    finally:
        database.dispose()


def test_mfa_migration_moves_requirement_to_accounts(database_url: str) -> None:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(config, "0007_person_identity_scopes")

    database = Database(database_url)
    now = utc_now()
    try:
        with database.write_session() as session:
            for person_id, login_id, role in (
                ("person-teacher", "teacher-policy", "PLAIN"),
                ("person-student", "student-policy", "STUDENT"),
                ("person-clerk", "clerk-policy", "CLERK_PLAIN"),
            ):
                session.execute(
                    text(
                        "INSERT INTO person "
                        "(id, first_name, last_name, email, version, created_at, updated_at) "
                        "VALUES (:id, 'MFA', 'User', :email, 1, :now, :now)"
                    ),
                    {"id": person_id, "email": f"{login_id}@example.com", "now": now},
                )
                session.execute(
                    text(
                        "INSERT INTO auth_user "
                        "(id, person_id, login_id, status, mfa_enabled, "
                        "mfa_secret_encrypted, mfa_confirmed_at, version, created_at, updated_at) "
                        "VALUES (:id, :person_id, :login_id, 'ACTIVE', 1, 'ciphertext', :now, "
                        "1, :now, :now)"
                    ),
                    {
                        "id": f"user-{login_id}",
                        "person_id": person_id,
                        "login_id": login_id,
                        "now": now,
                    },
                )
                session.execute(
                    text(
                        "INSERT INTO auth_role_assignment "
                        "(id, user_id, role, granted_at) "
                        "VALUES (:id, :user_id, :role, :now)"
                    ),
                    {
                        "id": f"assignment-{login_id}",
                        "user_id": f"user-{login_id}",
                        "role": role,
                        "now": now,
                    },
                )

        command.upgrade(config, "head")

        with database.read_session() as session:
            rows = {
                row.login_id: (
                    row.mfa_enabled,
                    row.mfa_secret_encrypted,
                    row.mfa_required,
                )
                for row in session.execute(
                    text(
                        "SELECT login_id, mfa_enabled, mfa_secret_encrypted, mfa_required "
                        "FROM auth_user ORDER BY login_id"
                    )
                ).all()
            }
            assert rows["teacher-policy"] == (0, None, 0)
            assert rows["student-policy"] == (0, None, 0)
            assert rows["clerk-policy"] == (1, "ciphertext", 1)
            assert not session.scalar(
                text(
                    "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'auth_mfa_policy'"
                )
            )
            roles = set(session.execute(text("SELECT role FROM auth_role_assignment")).scalars())
            assert "TEACHER" not in roles
            assert "PLAIN" not in roles
            assert session.scalar(text("SELECT 1 FROM teacher WHERE person_id = 'person-teacher'"))
    finally:
        database.dispose()
