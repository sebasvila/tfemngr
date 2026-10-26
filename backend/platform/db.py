"""SQLAlchemy engine, session, and transaction infrastructure."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

SQLITE_BUSY_TIMEOUT_MS = 5_000


class Base(DeclarativeBase):
    """Declarative base shared by all persisted models."""


def ensure_sqlite_directory(database_url: str) -> None:
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite" or not url.database or url.database == ":memory:":
        return
    Path(url.database).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


def _is_sqlite(database_url: str) -> bool:
    return make_url(database_url).get_backend_name() == "sqlite"


def _install_sqlite_pragmas(*, read_only: bool) -> Any:
    def configure(dbapi_connection: Any, connection_record: Any) -> None:
        del connection_record
        # Disable pysqlite's implicit transaction management. The write engine
        # opens transactions explicitly with BEGIN IMMEDIATE below; read
        # connections stay autocommit and are protected by query_only.
        dbapi_connection.isolation_level = None
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute(f"PRAGMA busy_timeout={SQLITE_BUSY_TIMEOUT_MS}")
            cursor.execute("PRAGMA journal_mode=WAL")
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.execute("PRAGMA synchronous=FULL")
            cursor.execute("PRAGMA temp_store=MEMORY")
            if read_only:
                cursor.execute("PRAGMA query_only=ON")
        finally:
            cursor.close()

    return configure


def _build_engine(database_url: str, *, read_only: bool) -> Engine:
    engine = create_engine(
        database_url,
        pool_pre_ping=True,
        future=True,
    )
    if not _is_sqlite(database_url):
        return engine

    event.listen(engine, "connect", _install_sqlite_pragmas(read_only=read_only))
    if not read_only:
        # SQLite only has one writer. Taking the write lock up front avoids
        # deferred-lock upgrade failures under concurrent requests.
        event.listen(
            engine,
            "begin",
            lambda connection: connection.exec_driver_sql("BEGIN IMMEDIATE"),
        )
    return engine


class Database:
    """Owns the read and write engines used by one application process.

    Reads use a query-only connection with SQLite's normal read concurrency.
    Writes use a separate engine that opens each transaction with
    ``BEGIN IMMEDIATE``. Application services should use ``write_session`` for
    every state change and ``read_session`` for query-only work.
    """

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url
        ensure_sqlite_directory(database_url)
        self.read_engine = _build_engine(database_url, read_only=True)
        self.write_engine = (
            _build_engine(database_url, read_only=False)
            if _is_sqlite(database_url)
            else self.read_engine
        )
        self._read_session_factory = sessionmaker(
            bind=self.read_engine,
            class_=Session,
            expire_on_commit=False,
        )
        self._write_session_factory = sessionmaker(
            bind=self.write_engine,
            class_=Session,
            expire_on_commit=False,
        )

    @contextmanager
    def read_session(self) -> Iterator[Session]:
        """Open a query-only session without starting a write transaction."""

        session = self._read_session_factory()
        try:
            yield session
        finally:
            session.close()

    @contextmanager
    def write_session(self) -> Iterator[Session]:
        """Open the application transaction boundary.

        The block commits on success and rolls back on any exception. Keep
        network calls, file streaming, and other slow I/O outside this block.
        """

        session = self._write_session_factory()
        try:
            yield session
            session.commit()
        except BaseException:
            session.rollback()
            raise
        finally:
            session.close()

    def ping(self) -> None:
        """Raise when the database cannot answer a trivial query."""

        with self.read_engine.connect() as connection:
            connection.execute(text("SELECT 1")).scalar_one()

    def dispose(self) -> None:
        """Close pooled connections for a clean shutdown."""

        if self.write_engine is not self.read_engine:
            self.write_engine.dispose()
        self.read_engine.dispose()
