"""Persistence access for foundation settings."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.admin.models import FoundationSetting
from backend.shared.text_limits import LINE_MAX_CHARS
from backend.shared.time import utc_now

TOPIC_INACTIVITY_KEY = "topic.inactivity_terms"
DEFAULT_TOPIC_INACTIVITY_TERMS = 2

DEFENDED_RETENTION_KEY = "theses.defended_retention_days"
DEFAULT_DEFENDED_RETENTION_DAYS = 30
DEFENDED_RETENTION_MIN_DAYS = 0
DEFENDED_RETENTION_MAX_DAYS = 365

EMAIL_SIGNATURE_MAX_LENGTH = LINE_MAX_CHARS
EMAIL_SIGNATURE_KEYS = {
    "ca": "email.signature.ca",
    "en": "email.signature.en",
}
DEFAULT_EMAIL_SIGNATURES = {
    "ca": "Aquest correu forma part de la configuració inicial del sistema.",
    "en": "This message is part of the initial system verification.",
}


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
        setting = FoundationSetting(
            key=key,
            value=value,
            description=description,
            version=1,
            updated_at=utc_now(),
        )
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


def topic_inactivity_terms(session: Session) -> int:
    """Return the configured inactivity threshold, defaulting to two terms."""

    setting = SettingRepository(session).get_by_key(TOPIC_INACTIVITY_KEY)
    if setting is None:
        return DEFAULT_TOPIC_INACTIVITY_TERMS
    try:
        terms = int(setting.value)
    except (TypeError, ValueError):
        return DEFAULT_TOPIC_INACTIVITY_TERMS
    return max(1, terms)


def email_signature(session: Session, locale: str) -> str:
    """Return the configured signature for a locale, or its default."""

    key = EMAIL_SIGNATURE_KEYS.get(locale)
    if key is None:
        return DEFAULT_EMAIL_SIGNATURES["en"]
    setting = SettingRepository(session).get_by_key(key)
    if setting is None or not setting.value.strip():
        return DEFAULT_EMAIL_SIGNATURES[locale]
    return setting.value.strip()


def defended_retention_days(session: Session) -> int:
    """Return how long a defended thesis remains in the teacher progress list."""

    setting = SettingRepository(session).get_by_key(DEFENDED_RETENTION_KEY)
    if setting is None:
        return DEFAULT_DEFENDED_RETENTION_DAYS
    try:
        days = int(setting.value)
    except (TypeError, ValueError):
        return DEFAULT_DEFENDED_RETENTION_DAYS
    return min(DEFENDED_RETENTION_MAX_DAYS, max(DEFENDED_RETENTION_MIN_DAYS, days))
