"""P3.6 consolidated Phase 3 migration chain checks."""

from __future__ import annotations

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, text

from backend.platform.db import Database
from backend.platform.schema import ALEMBIC_INI, head_revision
from tests.test_term_enrolment_migration import _seed_0039

PHASE3_REVISIONS = (
    "0040_term_enrolment_lifecycle",
    "0041_submission_storage_versioning",
    "0042_checks_advisor_evaluation",
    "0043_dossier_access_deadlines_reminders",
    "0044_co_advisor_and_oversight_access",
    "0045_review_text_limits",
    "0046_text_length_categories",
    "0047_defence_calendar_agenda",
)


def _config(database_url: str) -> Config:
    config = Config(str(ALEMBIC_INI))
    config.set_main_option("sqlalchemy.url", database_url)
    return config


def test_phase3_revision_chain_is_linear_from_0039_to_head() -> None:
    script = ScriptDirectory.from_config(Config(str(ALEMBIC_INI)))
    assert script.get_heads() == [head_revision()]
    chain = [revision.revision for revision in script.walk_revisions("base", head_revision())]
    assert chain[0] == head_revision()
    phase3_positions = [chain.index(revision) for revision in PHASE3_REVISIONS]
    assert phase3_positions == sorted(phase3_positions, reverse=True)
    assert chain[chain.index("0039_topic_request_access") - 1] == PHASE3_REVISIONS[0]
    for revision in PHASE3_REVISIONS:
        script_revision = script.get_revision(revision)
        assert script_revision is not None
        assert len(script_revision.nextrev) <= 1


def test_populated_upgrade_and_downgrade_chain_from_0039(
    database_url: str,
) -> None:
    config = _config(database_url)
    command.upgrade(config, "0039_topic_request_access")
    _seed_0039(database_url)
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            thesis_before = connection.execute(text("SELECT count(*) FROM thesis")).scalar_one()
            assert thesis_before > 0
    finally:
        database.dispose()

    for revision in PHASE3_REVISIONS:
        command.upgrade(config, revision)
        database = Database(database_url)
        try:
            with database.read_engine.connect() as connection:
                assert (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                    == revision
                )
        finally:
            database.dispose()

    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            tables = set(inspect(connection).get_table_names())
            assert {
                "term_enrolment",
                "submission",
                "submission_version",
                "file_object",
                "check_result",
                "evaluation",
                "private_approver_notice",
                "submission_access_grant",
                "submission_access_log",
            } <= tables
    finally:
        database.dispose()

    for revision in reversed(PHASE3_REVISIONS[:-1]):
        command.downgrade(config, revision)
        database = Database(database_url)
        try:
            with database.read_engine.connect() as connection:
                assert (
                    connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                    == revision
                )
        finally:
            database.dispose()
    command.downgrade(config, "0039_topic_request_access")

    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            assert (
                connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                == "0039_topic_request_access"
            )
            assert (
                connection.execute(text("SELECT count(*) FROM thesis")).scalar_one()
                == thesis_before
            )
            tables = set(inspect(connection).get_table_names())
            assert "term_enrolment" not in tables
            assert "submission" not in tables
    finally:
        database.dispose()

    command.upgrade(config, "head")
    database = Database(database_url)
    try:
        with database.read_engine.connect() as connection:
            assert (
                connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
                == head_revision()
            )
            assert (
                connection.execute(text("SELECT count(*) FROM thesis")).scalar_one()
                == thesis_before
            )
    finally:
        database.dispose()
