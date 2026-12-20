"""Alembic runtime configuration."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, inspect, pool, text
from sqlalchemy.engine import Connection

from backend.config import get_settings
from backend.modules.admin import models as admin_models  # noqa: F401
from backend.modules.audit import models as audit_models  # noqa: F401
from backend.modules.committees import models as committee_models  # noqa: F401
from backend.modules.dossier import models as dossier_models  # noqa: F401
from backend.modules.enrolment import models as enrolment_models  # noqa: F401
from backend.modules.identity import models as identity_models  # noqa: F401
from backend.modules.notifications import models as notification_models  # noqa: F401
from backend.modules.people import models as people_models  # noqa: F401
from backend.modules.reference import models as reference_models  # noqa: F401
from backend.modules.registrar import models as registrar_models  # noqa: F401
from backend.modules.reviews import models as review_models  # noqa: F401
from backend.modules.scheduling import models as scheduling_models  # noqa: F401
from backend.modules.submissions import models as submissions_models  # noqa: F401
from backend.modules.theses import models as theses_models  # noqa: F401
from backend.modules.topics import models as topics_models  # noqa: F401
from backend.platform.db import Base, ensure_sqlite_directory

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def _database_url() -> str:
    configured = config.get_main_option("sqlalchemy.url")
    if configured:
        return configured
    return get_settings().database_url


def run_migrations_offline() -> None:
    """Emit SQL without connecting, for review and operational handoff."""

    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def _prepare_version_table(connection: Connection) -> None:
    """Ensure Alembic's version column can hold the packaged revision ids."""

    inspector = inspect(connection)
    if not inspector.has_table("alembic_version"):
        if connection.dialect.name != "postgresql":
            return
        connection.execute(
            text(
                "CREATE TABLE alembic_version ("
                "version_num VARCHAR(64) NOT NULL, "
                "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num))"
            )
        )
        connection.commit()
    elif connection.dialect.name == "postgresql":
        connection.execute(
            text("ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(64)")
        )
        connection.commit()


def run_migrations_online() -> None:
    """Run migrations against the configured database."""

    database_url = _database_url()
    ensure_sqlite_directory(database_url)
    connectable = create_engine(database_url, poolclass=pool.NullPool)
    with connectable.connect() as connection:
        if connection.dialect.name == "postgresql":
            _prepare_version_table(connection)
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
            render_as_batch=database_url.startswith("sqlite"),
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
