"""Runtime context and development credentials for the human fixture tool."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from backend.cli.fixtures.specs import PASSWORD, PersonaSpec
from backend.config import Settings
from backend.modules.committees.service import CommitteeService
from backend.modules.directory.service import DirectoryService
from backend.modules.dossier.hooks import (
    DossierApprovalHook,
    SubmissionNotificationHook,
    reconcile_exceptional_approval,
)
from backend.modules.dossier.service import DossierService
from backend.modules.enrolment.eligibility_apply import register_eligibility_handler
from backend.modules.enrolment.enrolment_apply import register_enrolment_handler
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.mfa import new_mfa_secret
from backend.modules.identity.models import User, UserSession, UserStatus
from backend.modules.identity.passwords import hash_password, verify_password
from backend.modules.identity.roles import Role, permissions_for_roles
from backend.modules.people.service import PeopleService
from backend.modules.reference.service import ReferenceDataService
from backend.modules.registrar.import_service import RegistrarImportService
from backend.modules.registrar.inscription_apply import register_inscription_handler
from backend.modules.registrar.onboarding_apply import register_onboarding_handlers
from backend.modules.registrar.service import RegistrarService
from backend.modules.reviews.service import ReviewService
from backend.modules.scheduling.service import SchedulingService
from backend.modules.submissions.service import SubmissionService
from backend.modules.theses.service import ThesisService
from backend.modules.topics.service import TopicService
from backend.platform.crypto import decrypt_text, encrypt_text
from backend.platform.db import Database
from backend.shared.ids import new_uuid7_str
from backend.shared.time import utc_now

SESSION_TOKEN = "fixture-session"
SESSION_CSRF = "fixture-csrf"

register_onboarding_handlers()
register_eligibility_handler()
register_enrolment_handler()
register_inscription_handler()


class FixtureError(RuntimeError):
    """An expected fixture failure with a human-readable message."""


@dataclass(frozen=True)
class FixtureContext:
    database: Database
    settings: Settings
    anchor: date
    actor: Actor
    request: RequestContext
    reference: ReferenceDataService
    directory: DirectoryService
    people: PeopleService
    topics: TopicService
    theses: ThesisService
    registrar: RegistrarService
    imports: RegistrarImportService
    committees: CommitteeService
    scheduling: SchedulingService
    submissions: SubmissionService
    reviews: ReviewService
    dossier: DossierService

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo(self.settings.timezone)


def _actor_for(user: User, *, roles: frozenset[Role], scopes: dict[Role, frozenset[str]]) -> Actor:
    now = utc_now()
    session = UserSession(
        id=new_uuid7_str(),
        user_id=user.id,
        token_hash=SESSION_TOKEN,
        csrf_token=SESSION_CSRF,
        mfa_verified=True,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(hours=1),
    )
    return Actor(
        user=user,
        session=session,
        roles=roles,
        permissions=permissions_for_roles(roles),
        scopes=scopes,
        mfa_required=True,
    )


def _actor_by_login(database: Database, login_id: str) -> Actor:
    with database.read_session() as session:
        user = identity_repository.get_user_by_login_id(session, login_id)
        if user is None:
            raise FixtureError(f"Account {login_id!r} does not exist.")
        roles = identity_repository.roles_for_user(session, user.id)
        scopes = identity_repository.scopes_for_user(session, user.id)
        return _actor_for(user, roles=frozenset(roles), scopes=scopes)


def actor_for(context: FixtureContext, login_id: str) -> Actor:
    """Return a real service actor for one fixture persona."""

    return _actor_by_login(context.database, login_id)


def build_context(
    database: Database,
    settings: Settings,
    *,
    actor_login: str,
    anchor: date,
) -> FixtureContext:
    actor = _actor_by_login(database, actor_login)
    if Role.SUPERUSER not in actor.roles:
        raise FixtureError(f"Account {actor_login!r} is not a superuser.")
    fixture_now = datetime.combine(anchor, time(12, 0), tzinfo=UTC)
    return FixtureContext(
        database=database,
        settings=settings,
        anchor=anchor,
        actor=actor,
        request=RequestContext(request_id=f"fixture:{anchor.isoformat()}"),
        reference=ReferenceDataService(database),
        directory=DirectoryService(database, settings),
        people=PeopleService(database, settings),
        topics=TopicService(database),
        theses=ThesisService(database, timezone=settings.timezone),
        registrar=RegistrarService(database),
        imports=RegistrarImportService(database, settings),
        committees=CommitteeService(database, timezone=settings.timezone),
        scheduling=SchedulingService(database, timezone=settings.timezone),
        submissions=SubmissionService(
            database,
            settings,
            hook=SubmissionNotificationHook(
                timezone=settings.timezone,
                max_attempts=settings.outbox_max_attempts,
            ),
            clock=lambda: fixture_now,
        ),
        reviews=ReviewService(
            database,
            approval_hook=DossierApprovalHook(
                timezone=settings.timezone,
                max_attempts=settings.outbox_max_attempts,
            ),
            reconciliation_hook=reconcile_exceptional_approval,
            clock=lambda: fixture_now,
        ),
        dossier=DossierService(database, settings),
    )


def _secret_key(settings: Settings) -> str:
    return settings.secret_key.get_secret_value()


def ensure_credentials(context: FixtureContext, persona: PersonaSpec) -> str | None:
    """Set known dev-only credentials and MFA for one fixture persona."""

    secret: str | None = None
    with context.database.write_session() as session:
        user = identity_repository.get_user_by_login_id(session, persona.login_id)
        if user is None:
            raise FixtureError(f"Account {persona.login_id!r} is missing after persona creation.")
        if not verify_password(PASSWORD, user.password_hash):
            user.password_hash = hash_password(PASSWORD)
            user.password_updated_at = utc_now()
        user.locale = persona.locale
        user.status = UserStatus.ACTIVE.value
        user.must_change_password = False
        user.failed_login_count = 0
        user.locked_until = None
        user.disabled_reason = None
        user.disabled_at = None
        user.access_expires_at = None
        if persona.mfa:
            if user.mfa_secret_encrypted:
                try:
                    secret = decrypt_text(
                        user.mfa_secret_encrypted,
                        secret_key=_secret_key(context.settings),
                    )
                except Exception:
                    secret = None
            if secret is None:
                secret = new_mfa_secret()
            user.mfa_secret_encrypted = encrypt_text(
                secret,
                secret_key=_secret_key(context.settings),
            )
            user.mfa_enabled = True
            user.mfa_required = True
            user.mfa_confirmed_at = utc_now()
        else:
            user.mfa_enabled = False
            user.mfa_required = False
            user.mfa_secret_encrypted = None
            user.mfa_confirmed_at = None
        user.updated_at = utc_now()
        session.flush()
    return secret
