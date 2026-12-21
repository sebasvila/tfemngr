"""Allow co-advisor and academic oversight access scopes in the access log.

Revision ID: 0044_co_advisor_and_oversight_access
Revises: 0043_dossier_access_deadlines_reminders
Create Date: 2026-12-21
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0044_co_advisor_and_oversight_access"
down_revision: str | None = "0043_dossier_access_deadlines_reminders"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_OLD_ROLE_SCOPES = "'student_owner', 'current_approver', 'current_committee', 'vicdean_exceptional'"
_NEW_ROLE_SCOPES = (
    "'student_owner', 'current_approver', 'co_advisor', 'current_committee', "
    "'vicdean_exceptional', 'vicdean_oversight', 'degree_coordinator_oversight'"
)
_OLD_GRANT_LINKAGE = (
    "(access_kind IN ('DOSSIER_VIEW', 'DOSSIER_FILE_DOWNLOAD') "
    "AND access_grant_id IS NOT NULL) OR "
    "(access_kind IN ('FILE_DOWNLOAD', 'REVIEW_VIEW', 'EXCEPTIONAL_REVIEW_VIEW') "
    "AND access_grant_id IS NULL)"
)
_NEW_GRANT_LINKAGE = (
    "((access_kind IN ('DOSSIER_VIEW', 'DOSSIER_FILE_DOWNLOAD') "
    "AND role_scope = 'current_committee' AND access_grant_id IS NOT NULL) OR "
    "(access_kind IN ('DOSSIER_VIEW', 'DOSSIER_FILE_DOWNLOAD') "
    "AND role_scope IN ('vicdean_oversight', 'degree_coordinator_oversight') "
    "AND access_grant_id IS NULL) OR "
    "(access_kind IN ('FILE_DOWNLOAD', 'REVIEW_VIEW', 'EXCEPTIONAL_REVIEW_VIEW') "
    "AND access_grant_id IS NULL))"
)


def _sqlite() -> bool:
    return op.get_bind().dialect.name == "sqlite"


def _create_access_log_guards() -> None:
    dialect = op.get_bind().dialect.name
    if dialect == "sqlite":
        op.execute(
            """
            CREATE TRIGGER trg_submission_access_log_no_update
            BEFORE UPDATE ON submission_access_log
            BEGIN
                SELECT RAISE(ABORT, 'submission_access_log is append-only');
            END
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_submission_access_log_no_delete
            BEFORE DELETE ON submission_access_log
            BEGIN
                SELECT RAISE(ABORT, 'submission_access_log is append-only');
            END
            """
        )
    elif dialect == "postgresql":
        op.execute(
            """
            CREATE FUNCTION tfemngr_submission_access_log_immutable() RETURNS trigger AS $$
            BEGIN
                RAISE EXCEPTION 'submission_access_log is append-only';
            END;
            $$ LANGUAGE plpgsql
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_submission_access_log_no_update
            BEFORE UPDATE ON submission_access_log
            FOR EACH ROW EXECUTE FUNCTION tfemngr_submission_access_log_immutable()
            """
        )
        op.execute(
            """
            CREATE TRIGGER trg_submission_access_log_no_delete
            BEFORE DELETE ON submission_access_log
            FOR EACH ROW EXECUTE FUNCTION tfemngr_submission_access_log_immutable()
            """
        )


def _drop_access_log_guards() -> None:
    dialect = op.get_bind().dialect.name
    if dialect == "sqlite":
        op.execute("DROP TRIGGER IF EXISTS trg_submission_access_log_no_delete")
        op.execute("DROP TRIGGER IF EXISTS trg_submission_access_log_no_update")
    elif dialect == "postgresql":
        op.execute(
            "DROP TRIGGER IF EXISTS trg_submission_access_log_no_delete ON submission_access_log"
        )
        op.execute(
            "DROP TRIGGER IF EXISTS trg_submission_access_log_no_update ON submission_access_log"
        )
        op.execute("DROP FUNCTION IF EXISTS tfemngr_submission_access_log_immutable()")


def _alter_checks(role_scopes: str, grant_linkage: str) -> None:
    if _sqlite():
        with op.batch_alter_table("submission_access_log", recreate="always") as batch_op:
            batch_op.drop_constraint("ck_submission_access_log_role_scope", type_="check")
            batch_op.create_check_constraint(
                "ck_submission_access_log_role_scope",
                f"role_scope IN ({role_scopes})",
            )
            batch_op.drop_constraint("ck_submission_access_log_grant_linkage", type_="check")
            batch_op.create_check_constraint(
                "ck_submission_access_log_grant_linkage",
                grant_linkage,
            )
    else:
        op.drop_constraint(
            "ck_submission_access_log_role_scope",
            "submission_access_log",
            type_="check",
        )
        op.create_check_constraint(
            "ck_submission_access_log_role_scope",
            "submission_access_log",
            f"role_scope IN ({role_scopes})",
        )
        op.drop_constraint(
            "ck_submission_access_log_grant_linkage",
            "submission_access_log",
            type_="check",
        )
        op.create_check_constraint(
            "ck_submission_access_log_grant_linkage",
            "submission_access_log",
            grant_linkage,
        )


def upgrade() -> None:
    _drop_access_log_guards()
    _alter_checks(_NEW_ROLE_SCOPES, _NEW_GRANT_LINKAGE)
    _create_access_log_guards()


def downgrade() -> None:
    _drop_access_log_guards()
    _alter_checks(_OLD_ROLE_SCOPES, _OLD_GRANT_LINKAGE)
    _create_access_log_guards()
