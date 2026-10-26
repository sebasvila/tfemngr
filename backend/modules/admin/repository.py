"""Persistence access for foundation settings."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.admin.models import FoundationSetting


@dataclass(frozen=True)
class SettingUpsert:
    """Outcome of an idempotent setting upsert."""

    setting: FoundationSetting
    created: bool


class SettingRepository:
    """Repository for foundation settings.

    The repository never commits. Callers own the transaction boundary through
    ``Database.write_session`` so a failure cannot leave partial writes.
    """

    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> Sequence[FoundationSetting]:
        statement = select(FoundationSetting).order_by(FoundationSetting.key)
        return self._session.scalars(statement).all()

    def get_by_key(self, key: str) -> FoundationSetting | None:
        statement = select(FoundationSetting).where(FoundationSetting.key == key)
        return self._session.scalar(statement)

    def create(
        self,
        *,
        key: str,
        value: str,
        description: str | None = None,
    ) -> FoundationSetting:
        setting = FoundationSetting(key=key, value=value, description=description)
        self._session.add(setting)
        self._session.flush()
        return setting

    def upsert(
        self,
        *,
        key: str,
        value: str,
        description: str | None = None,
    ) -> SettingUpsert:
        setting = self.get_by_key(key)
        if setting is None:
            return SettingUpsert(
                setting=self.create(key=key, value=value, description=description),
                created=True,
            )

        changed = setting.value != value or (
            description is not None and setting.description != description
        )
        if changed:
            setting.value = value
            if description is not None:
                setting.description = description
        return SettingUpsert(setting=setting, created=False)
