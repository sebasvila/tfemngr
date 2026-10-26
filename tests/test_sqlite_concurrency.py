"""SQLite concurrency baseline: one writer plus concurrent read sessions."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from sqlalchemy import select

from backend.modules.admin.models import FoundationSetting
from backend.platform.db import Database

WRITES = 40
READERS = 8
READS_PER_READER = 200


def test_single_writer_with_concurrent_readers_has_no_lock_errors(
    database: Database,
) -> None:
    with database.write_session() as session:
        session.add(
            FoundationSetting(
                key="concurrency.baseline",
                value="0",
                description="Concurrency smoke baseline",
            )
        )

    barrier = Barrier(READERS + 1)
    errors: list[BaseException] = []

    def writer() -> None:
        barrier.wait()
        try:
            for value in range(1, WRITES + 1):
                with database.write_session() as session:
                    setting = session.scalar(
                        select(FoundationSetting).where(
                            FoundationSetting.key == "concurrency.baseline"
                        )
                    )
                    assert setting is not None
                    setting.value = str(value)
                    session.flush()
        except BaseException as exc:
            errors.append(exc)

    def reader() -> None:
        barrier.wait()
        try:
            for _ in range(READS_PER_READER):
                with database.read_session() as session:
                    setting = session.scalar(
                        select(FoundationSetting).where(
                            FoundationSetting.key == "concurrency.baseline"
                        )
                    )
                    assert setting is not None
                    assert setting.value.isdigit()
        except BaseException as exc:
            errors.append(exc)

    with ThreadPoolExecutor(max_workers=READERS + 1) as executor:
        futures = [executor.submit(writer)]
        futures.extend(executor.submit(reader) for _ in range(READERS))
        for future in futures:
            future.result()

    if errors:
        pytest.fail(f"SQLite concurrency smoke raised: {errors!r}")

    with database.read_session() as session:
        final = session.scalar(
            select(FoundationSetting).where(FoundationSetting.key == "concurrency.baseline")
        )
        assert final is not None
        assert final.value == str(WRITES)
