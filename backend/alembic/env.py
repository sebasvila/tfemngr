"""Alembic runtime configuration."""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from backend.config import get_settings
from backend.modules.admin import models as admin_models  # noqa: F401
from backend.modules.audit import models as audit_models  # noqa: F401
from backend.modules.identity import models as identity_models  # noqa: F401
from backend.modules.notifications import models as notification_models  # noqa: F401
from backend.modules.people import models as people_models  # noqa: F401
from backend.modules.reference import models as reference_models  # noqa: F401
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


def run_migrations_online() -> None:
    """Run migrations against the configured database."""

    database_url = _database_url()
    ensure_sqlite_directory(database_url)
    connectable = create_engine(database_url, poolclass=pool.NullPool)
    with connectable.connect() as connection:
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
