"""Foundation policy settings and their audited updates."""

from __future__ import annotations

from sqlalchemy import update
from sqlalchemy.orm import Session

from backend.modules.admin import repository
from backend.modules.admin.models import FoundationSetting
from backend.modules.admin.schemas import (
    AdminSettingsRead,
    DefendedRetentionSettingRead,
    DefendedRetentionSettingUpdate,
    EmailSignatureRead,
    EmailSignatureUpdate,
    TopicInactivitySettingRead,
    TopicInactivitySettingUpdate,
)
from backend.modules.audit.service import record_audit
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException
from backend.shared.time import utc_now

_SIGNATURE_DESCRIPTION = "Institutional signature appended to workflow emails."

_SETTING_DESCRIPTION = (
    "Consecutive academic terms without a request before a published topic returns to draft."
)
_RETENTION_DESCRIPTION = (
    "Days a defended thesis remains in the teacher progress list after its defence date."
)


def _forbidden() -> ProblemException:
    return ProblemException(
        status_code=403,
        code=ErrorCode.NOT_AUTHORIZED,
        detail="You do not have permission to perform this action.",
    )


def _stale() -> ProblemException:
    return ProblemException(
        status_code=409,
        code=ErrorCode.STALE_VERSION,
        detail="This record changed since it was loaded. Refresh and try again.",
    )


def _read(setting: FoundationSetting | None) -> TopicInactivitySettingRead:
    if setting is None:
        return TopicInactivitySettingRead(
            terms=repository.DEFAULT_TOPIC_INACTIVITY_TERMS,
            version=1,
            updated_at=None,
        )
    try:
        terms = max(1, int(setting.value))
    except (TypeError, ValueError):
        terms = repository.DEFAULT_TOPIC_INACTIVITY_TERMS
    return TopicInactivitySettingRead(
        terms=terms,
        version=setting.version,
        updated_at=setting.updated_at,
    )


def _retention_read(setting: FoundationSetting | None) -> DefendedRetentionSettingRead:
    if setting is None:
        return DefendedRetentionSettingRead(
            days=repository.DEFAULT_DEFENDED_RETENTION_DAYS,
            version=1,
            updated_at=None,
        )
    try:
        days = int(setting.value)
    except (TypeError, ValueError):
        days = repository.DEFAULT_DEFENDED_RETENTION_DAYS
    days = min(
        repository.DEFENDED_RETENTION_MAX_DAYS,
        max(repository.DEFENDED_RETENTION_MIN_DAYS, days),
    )
    return DefendedRetentionSettingRead(
        days=days,
        version=setting.version,
        updated_at=setting.updated_at,
    )


def _normalise_signature(value: str) -> str:
    lines = [line.rstrip() for line in value.replace("\r\n", "\n").split("\n")]
    return "\n".join(lines).strip()


def _signature(
    session: Session,
) -> EmailSignatureRead:
    repo = repository.SettingRepository(session)
    rows = {locale: repo.get_by_key(key) for locale, key in repository.EMAIL_SIGNATURE_KEYS.items()}
    present = [row for row in rows.values() if row is not None]
    return EmailSignatureRead(
        ca=(
            rows["ca"].value.strip()
            if rows["ca"] is not None and rows["ca"].value.strip()
            else repository.DEFAULT_EMAIL_SIGNATURES["ca"]
        ),
        en=(
            rows["en"].value.strip()
            if rows["en"] is not None and rows["en"].value.strip()
            else repository.DEFAULT_EMAIL_SIGNATURES["en"]
        ),
        max_length=repository.EMAIL_SIGNATURE_MAX_LENGTH,
        version=max((row.version or 1 for row in present), default=1),
        updated_at=max((row.updated_at for row in present if row.updated_at), default=None),
    )


class AdminSettingsService:
    """Read and update policy settings with explicit permissions."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def _require(self, actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _forbidden()

    def _topic_inactivity(
        self,
        session: Session,
    ) -> TopicInactivitySettingRead:
        return _read(
            repository.SettingRepository(session).get_by_key(repository.TOPIC_INACTIVITY_KEY)
        )

    def _defended_retention(self, session: Session) -> DefendedRetentionSettingRead:
        return _retention_read(
            repository.SettingRepository(session).get_by_key(repository.DEFENDED_RETENTION_KEY)
        )

    def get_settings(self, actor: Actor) -> AdminSettingsRead:
        self._require(actor, Permission.FOUNDATION_SETTINGS_READ)
        with self.database.read_session() as session:
            return AdminSettingsRead(
                topic_inactivity=self._topic_inactivity(session),
                defended_retention=self._defended_retention(session),
                email_signature=_signature(session),
            )

    def get_topic_inactivity(self, actor: Actor) -> TopicInactivitySettingRead:
        self._require(actor, Permission.FOUNDATION_SETTINGS_READ)
        with self.database.read_session() as session:
            return self._topic_inactivity(session)

    def update_topic_inactivity(
        self,
        actor: Actor,
        payload: TopicInactivitySettingUpdate,
        context: RequestContext,
    ) -> TopicInactivitySettingRead:
        self._require(actor, Permission.FOUNDATION_SETTINGS_WRITE)
        with self.database.write_session() as session:
            repo = repository.SettingRepository(session)
            setting = repo.get_by_key(repository.TOPIC_INACTIVITY_KEY)
            if setting is None:
                if payload.version != 1:
                    raise _stale()
                setting = repo.create(
                    key=repository.TOPIC_INACTIVITY_KEY,
                    value=str(payload.terms),
                    description=_SETTING_DESCRIPTION,
                )
                before = None
            else:
                if setting.version != payload.version:
                    raise _stale()
                before = {"terms": setting.value, "version": setting.version}
                setting.value = str(payload.terms)
                setting.description = _SETTING_DESCRIPTION
                setting.updated_at = utc_now()
                session.flush()
            record_audit(
                session,
                action="admin.setting.topic_inactivity.updated",
                entity_type="admin_setting",
                entity_id=setting.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={"terms": payload.terms, "version": setting.version},
            )
            return _read(setting)

    def get_defended_retention(self, actor: Actor) -> DefendedRetentionSettingRead:
        self._require(actor, Permission.FOUNDATION_SETTINGS_READ)
        with self.database.read_session() as session:
            return self._defended_retention(session)

    def update_defended_retention(
        self,
        actor: Actor,
        payload: DefendedRetentionSettingUpdate,
        context: RequestContext,
    ) -> DefendedRetentionSettingRead:
        self._require(actor, Permission.FOUNDATION_SETTINGS_WRITE)
        with self.database.write_session() as session:
            repo = repository.SettingRepository(session)
            setting = repo.get_by_key(repository.DEFENDED_RETENTION_KEY)
            if setting is None:
                if payload.version != 1:
                    raise _stale()
                setting = repo.create(
                    key=repository.DEFENDED_RETENTION_KEY,
                    value=str(payload.days),
                    description=_RETENTION_DESCRIPTION,
                )
                before = None
            else:
                if setting.version != payload.version:
                    raise _stale()
                before = {"days": setting.value, "version": setting.version}
                setting.value = str(payload.days)
                setting.description = _RETENTION_DESCRIPTION
                setting.updated_at = utc_now()
                session.flush()
            record_audit(
                session,
                action="admin.setting.defended_retention.updated",
                entity_type="admin_setting",
                entity_id=setting.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={"days": payload.days, "version": setting.version},
            )
            return _retention_read(setting)

    def get_email_signature(self, actor: Actor) -> EmailSignatureRead:
        self._require(actor, Permission.FOUNDATION_SETTINGS_READ)
        with self.database.read_session() as session:
            return _signature(session)

    def update_email_signature(
        self,
        actor: Actor,
        payload: EmailSignatureUpdate,
        context: RequestContext,
    ) -> EmailSignatureRead:
        self._require(actor, Permission.FOUNDATION_SETTINGS_WRITE)
        values = {
            "ca": _normalise_signature(payload.ca),
            "en": _normalise_signature(payload.en),
        }
        with self.database.write_session() as session:
            repo = repository.SettingRepository(session)
            current = _signature(session)
            if payload.version != current.version:
                raise _stale()
            before = {"ca": current.ca, "en": current.en}
            for locale, value in values.items():
                stored = repo.get_by_key(repository.EMAIL_SIGNATURE_KEYS[locale])
                if stored is None:
                    repo.create(
                        key=repository.EMAIL_SIGNATURE_KEYS[locale],
                        value=value,
                        description=_SIGNATURE_DESCRIPTION,
                    )
                    session.flush()
                    continue
                stored.value = value
                stored.description = _SIGNATURE_DESCRIPTION
                stored.updated_at = utc_now()
                # The mapper writes the counter value it loaded, so the bump is
                # its own statement and the instance is re-read after it.
                session.execute(
                    update(FoundationSetting)
                    .where(FoundationSetting.id == stored.id)
                    .values(version=FoundationSetting.version + 1)
                )
                session.flush()
                session.expire(stored)
            session.flush()
            record_audit(
                session,
                action="admin.setting.email_signature.updated",
                entity_type="admin_setting",
                entity_id=repository.EMAIL_SIGNATURE_KEYS["ca"],
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after=values,
            )
            return _signature(session)
