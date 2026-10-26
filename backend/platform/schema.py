"""Database schema version inspection and startup enforcement."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, inspect, text

from backend.platform.db import Database

ALEMBIC_INI = Path(__file__).resolve().parents[2] / "alembic.ini"


class SchemaMismatchError(RuntimeError):
    """Raised when the database is missing a required migration."""


@dataclass(frozen=True)
class SchemaStatus:
    """Current and expected Alembic revisions."""

    current_revision: str | None
    head_revision: str

    @property
    def is_current(self) -> bool:
        return self.current_revision == self.head_revision


@lru_cache(maxsize=1)
def head_revision() -> str:
    """Return the single Alembic head revision shipped with the application."""

    config = Config(str(ALEMBIC_INI))
    script = ScriptDirectory.from_config(config)
    current = script.get_current_head()
    if current is None:
        raise SchemaMismatchError("no Alembic head revision is available")
    return current


def current_revision(connection: Connection) -> str | None:
    """Read the current revision, returning ``None`` for an unmigrated database."""

    table_names = inspect(connection).get_table_names()
    if "alembic_version" not in table_names:
        return None
    revisions = connection.execute(text("SELECT version_num FROM alembic_version")).scalars().all()
    if not revisions:
        return None
    if len(revisions) > 1:
        raise SchemaMismatchError("database contains multiple Alembic version rows")
    return str(revisions[0])


def inspect_schema(database: Database) -> SchemaStatus:
    """Inspect the database and compare it with the packaged migration head."""

    with database.read_engine.connect() as connection:
        current = current_revision(connection)
    return SchemaStatus(current_revision=current, head_revision=head_revision())


def require_current_schema(database: Database) -> SchemaStatus:
    """Fail fast unless the database is exactly at the packaged schema head."""

    status = inspect_schema(database)
    if not status.is_current:
        raise SchemaMismatchError(
            "database schema is not current "
            f"(current={status.current_revision or 'none'}, expected={status.head_revision}); "
            "run 'alembic upgrade head' before starting the application"
        )
    return status
