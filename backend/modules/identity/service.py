"""Authentication and account-administration application services."""

from __future__ import annotations

import logging
import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity import repository
from backend.modules.identity.access import disable_expired_user, is_access_expired
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.mfa import (
    new_mfa_secret,
    provisioning_uri,
    verify_mfa_code,
)
from backend.modules.identity.models import (
    TokenPurpose,
    User,
    UserLocale,
    UserSession,
    UserStatus,
)
from backend.modules.identity.passwords import (
    PasswordPolicyViolation,
    hash_password,
    password_needs_rehash,
    validate_password,
    verify_dummy_password,
    verify_password,
)
from backend.modules.identity.provisioning import issue_password_reset_token
from backend.modules.identity.roles import (
    Permission,
    Role,
    mfa_eligible_for_roles,
    mfa_required_for_roles,
    permissions_for_roles,
)
from backend.modules.identity.schemas import (
    NextStep,
    RoleGrant,
    SessionState,
    StudentDegreeRead,
    TeacherAreaRead,
    UserRead,
)
from backend.modules.identity.tokens import new_token, token_digest
from backend.modules.people import repository as people_repository
from backend.modules.reference import repository as reference_repository
from backend.platform.crypto import decrypt_text, encrypt_text
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.platform.rate_limit import SlidingWindowRateLimiter
from backend.shared.domain import RecordStatus
from backend.shared.time import as_utc, utc_now

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class IssuedSession:
    """A newly created browser session and its one-time plaintext token."""

    actor: Actor
    session_token: str
    csrf_token: str
    expires_at: datetime


def user_read(
    user: User,
    roles: set[Role] | frozenset[Role],
    scopes: dict[Role, frozenset[str]] | None = None,
    *,
    mfa_required: bool = False,
    student_degree: StudentDegreeRead | None = None,
    teacher_areas: tuple[TeacherAreaRead, ...] = (),
) -> UserRead:
    """Build the public account projection."""

    role_scopes = scopes or {}
    ordered_roles = sorted(roles, key=lambda role: role.value)
    return UserRead(
        student_degree=student_degree,
        teacher_areas=list(teacher_areas),
        id=user.id,
        person_id=user.person_id,
        login_id=user.login_id,
        first_name=user.first_name,
        last_name=user.last_name,
        display_name=user.display_name,
        email=user.email,
        id_card_number=user.id_card_number,
        registrar_user_id=user.registrar_user_id,
        locale=UserLocale(user.locale),
        status=UserStatus(user.status),
        roles=ordered_roles,
        role_grants=[
            RoleGrant(
                role=role,
                degree_ids=sorted(role_scopes.get(role, frozenset())),
            )
            for role in ordered_roles
        ],
        version=user.version,
        person_version=user.person.version,
        must_change_password=user.must_change_password,
        mfa_enabled=user.mfa_enabled,
        mfa_required=mfa_required,
        disabled_reason=user.disabled_reason,
        disabled_at=user.disabled_at,
        access_expires_at=user.access_expires_at,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def _student_degree(session: Session, user: User) -> StudentDegreeRead | None:
    """Return the degree of the account's active Student profile, if any."""

    student = user.person.student
    if student is None or student.status != RecordStatus.ACTIVE.value:
        return None
    degree = reference_repository.get_degree(session, student.degree_id)
    if degree is None:
        return None
    return StudentDegreeRead(id=degree.id, code=degree.code, name=degree.name)


def _teacher_areas(session: Session, user: User) -> tuple[TeacherAreaRead, ...]:
    """Return the knowledge areas of the account's active Teacher profile."""

    teacher = user.person.teacher
    if teacher is None or teacher.status != RecordStatus.ACTIVE.value:
        return ()
    area_ids = people_repository.area_ids_for_teachers(session, [teacher.id]).get(teacher.id, [])
    areas = reference_repository.areas_by_ids(session, area_ids)
    return tuple(
        TeacherAreaRead(id=area.id, code=area.code, name=area.name)
        for area in sorted(areas.values(), key=lambda value: (value.name, value.id))
    )


def clear_mfa_if_ineligible(session: Session, user: User) -> bool:
    """Remove MFA state when the account no longer has an eligible role.

    Profile lifecycle changes can remove the last Staff or Teacher role from an
    account. Student-only accounts are outside MFA, so their retained TOTP
    material must not keep them in an MFA flow.
    """

    roles = repository.roles_for_user(session, user.id)
    if mfa_eligible_for_roles(roles):
        return False
    changed = bool(user.mfa_enabled or user.mfa_required or user.mfa_secret_encrypted)
    user.mfa_enabled = False
    user.mfa_required = False
    user.mfa_secret_encrypted = None
    user.mfa_confirmed_at = None
    return changed


def next_step_for(actor: Actor) -> NextStep | None:
    """Return the gating step that must be completed before full access."""

    if actor.user.must_change_password:
        return NextStep.CHANGE_PASSWORD
    if actor.mfa_required and not actor.user.mfa_enabled:
        return NextStep.MFA_SETUP
    if actor.user.mfa_enabled and not actor.session.mfa_verified:
        return NextStep.MFA_VERIFY
    return None


def session_state(actor: Actor) -> SessionState:
    """Project an authenticated actor as API session state."""

    return SessionState(
        user=user_read(
            actor.user,
            actor.roles,
            actor.scopes,
            mfa_required=actor.mfa_required,
            student_degree=actor.student_degree,
            teacher_areas=actor.teacher_areas,
        ),
        next_step=next_step_for(actor),
        csrf_token=actor.session.csrf_token,
        expires_at=actor.session.expires_at,
    )


def _password_problem(exc: PasswordPolicyViolation) -> ProblemException:
    return ProblemException(
        status_code=422,
        code=ErrorCode.PASSWORD_POLICY,
        title="Password policy violation",
        detail="The new password does not satisfy the password policy.",
        errors=[
            ProblemFieldError(field=issue.field, message=issue.message) for issue in exc.issues
        ],
    )


def _authentication_failed() -> ProblemException:
    return ProblemException(
        status_code=401,
        code=ErrorCode.AUTHENTICATION_FAILED,
        detail="The user ID or password is incorrect.",
    )


def _mfa_invalid() -> ProblemException:
    return ProblemException(
        status_code=401,
        code=ErrorCode.MFA_INVALID,
        detail="The verification code is invalid or has expired.",
    )


def _not_found() -> ProblemException:
    return ProblemException(
        status_code=404,
        code=ErrorCode.NOT_FOUND,
        detail="The requested account does not exist.",
    )


def _conflict(detail: str) -> ProblemException:
    return ProblemException(status_code=409, code=ErrorCode.CONFLICT, detail=detail)


def _require_permission(actor: Actor, permission: Permission) -> None:
    if not actor.has(permission):
        raise ProblemException(
            status_code=403,
            code=ErrorCode.NOT_AUTHORIZED,
            detail="You do not have permission to perform this action.",
        )


class AuthService:
    """Account authentication, session lifecycle, and self-service security."""

    def __init__(
        self,
        database: Database,
        settings: Settings,
        rate_limiter: SlidingWindowRateLimiter,
    ) -> None:
        self.database = database
        self.settings = settings
        self.rate_limiter = rate_limiter

    def _secret_key(self) -> str:
        return self.settings.secret_key.get_secret_value()

    def _token_expiry(self, purpose: TokenPurpose) -> datetime:
        minutes = (
            self.settings.activation_token_minutes
            if purpose is TokenPurpose.ACTIVATION
            else self.settings.password_reset_token_minutes
        )
        return utc_now() + timedelta(minutes=minutes)

    def _create_session(
        self,
        db_session: Session,
        *,
        user: User,
        roles: set[Role],
        mfa_verified: bool,
        context: RequestContext,
    ) -> tuple[str, str, UserSession]:
        raw_token = new_token()
        csrf_token = new_token()
        now = utc_now()
        session = UserSession(
            user_id=user.id,
            token_hash=token_digest(raw_token),
            csrf_token=csrf_token,
            mfa_verified=mfa_verified,
            ip_address=(context.ip_address or "")[:64] or None,
            user_agent=(context.user_agent or "")[:512] or None,
            created_at=now,
            last_seen_at=now,
            expires_at=now + timedelta(minutes=self.settings.session_ttl_minutes),
        )
        db_session.add(session)
        db_session.flush()
        record_audit(
            db_session,
            action="auth.login.succeeded",
            entity_type="user",
            entity_id=user.id,
            actor_user_id=user.id,
            request_id=context.request_id,
            ip_address=context.ip_address,
            after={"roles": sorted(role.value for role in roles)},
        )
        return raw_token, csrf_token, session

    def login(self, *, login_id: str, password: str, context: RequestContext) -> IssuedSession:
        """Verify a password and create a session with the required next step."""

        normalized_login_id = repository.normalize_login_id(login_id)
        retry_after = self.rate_limiter.consume(normalized_login_id)
        if retry_after is not None:
            raise ProblemException(
                status_code=429,
                code=ErrorCode.RATE_LIMITED,
                detail="Too many sign-in attempts. Try again later.",
                headers={"Retry-After": str(int(retry_after) or 1)},
            )

        failure: ProblemException | None = None
        result: IssuedSession | None = None
        with self.database.write_session() as db_session:
            user = repository.get_user_by_login_id(db_session, normalized_login_id)
            now = utc_now()
            locked_until = as_utc(user.locked_until) if user and user.locked_until else None
            if user is None or user.status != UserStatus.ACTIVE.value:
                verify_dummy_password(password)
                failure = _authentication_failed()
            elif is_access_expired(user, now=now):
                disable_expired_user(db_session, user, now=now)
                verify_dummy_password(password)
                failure = _authentication_failed()
            elif locked_until is not None and locked_until > now:
                verify_dummy_password(password)
                failure = ProblemException(
                    status_code=429,
                    code=ErrorCode.ACCOUNT_LOCKED,
                    detail="This account is temporarily locked after repeated failed sign-ins.",
                    headers={
                        "Retry-After": str(max(1, math.ceil((locked_until - now).total_seconds())))
                    },
                )
            elif not repository.has_active_internal_profile(db_session, user.id):
                verify_dummy_password(password)
                failure = _authentication_failed()
            elif not verify_password(password, user.password_hash):
                user.failed_login_count += 1
                if user.failed_login_count >= self.settings.login_max_failures:
                    user.failed_login_count = 0
                    user.locked_until = now + timedelta(
                        minutes=self.settings.account_lockout_minutes
                    )
                user.updated_at = now
                failure = _authentication_failed()
            else:
                roles = repository.roles_for_user(db_session, user.id)
                scopes = repository.scopes_for_user(db_session, user.id)
                mfa_required = mfa_required_for_roles(
                    roles,
                    account_mfa_required=user.mfa_required,
                )
                if not user.mfa_enabled:
                    user.failed_login_count = 0
                    user.locked_until = None
                user.last_login_at = now
                user.updated_at = now
                if user.password_hash and password_needs_rehash(user.password_hash):
                    user.password_hash = hash_password(password)
                    user.password_updated_at = now
                mfa_verified = not user.mfa_enabled and not mfa_required
                raw_token, csrf_token, user_session = self._create_session(
                    db_session,
                    user=user,
                    roles=roles,
                    mfa_verified=mfa_verified,
                    context=context,
                )
                actor = Actor(
                    user=user,
                    session=user_session,
                    roles=frozenset(roles),
                    permissions=permissions_for_roles(roles),
                    scopes=scopes,
                    mfa_required=mfa_required,
                    student_degree=_student_degree(db_session, user),
                    teacher_areas=_teacher_areas(db_session, user),
                )
                result = IssuedSession(
                    actor=actor,
                    session_token=raw_token,
                    csrf_token=csrf_token,
                    expires_at=user_session.expires_at,
                )

        if failure is not None:
            raise failure
        if result is None:
            raise _authentication_failed()
        if not result.actor.user.mfa_enabled:
            self.rate_limiter.reset(normalized_login_id)
        return result

    def authenticate(self, raw_token: str | None, context: RequestContext) -> Actor:
        """Resolve a session cookie into an actor and enforce idle expiry."""

        if not raw_token:
            raise ProblemException(
                status_code=401,
                code=ErrorCode.NOT_AUTHENTICATED,
                detail="Sign in to continue.",
            )

        failure: ProblemException | None = None
        actor: Actor | None = None
        expire_session_id: str | None = None
        expire_user_id: str | None = None
        touch_session_id: str | None = None
        touch_before: datetime | None = None
        now = utc_now()
        with self.database.read_session() as db_session:
            user_session = repository.get_session_by_token_hash(db_session, token_digest(raw_token))
            if user_session is None:
                failure = ProblemException(
                    status_code=401,
                    code=ErrorCode.NOT_AUTHENTICATED,
                    detail="The session is no longer valid. Sign in again.",
                )
            else:
                idle_deadline = as_utc(user_session.last_seen_at) + timedelta(
                    minutes=self.settings.session_idle_minutes
                )
                if as_utc(user_session.expires_at) <= now or idle_deadline <= now:
                    expire_session_id = user_session.id
                    failure = ProblemException(
                        status_code=401,
                        code=ErrorCode.NOT_AUTHENTICATED,
                        detail="The session expired. Sign in again.",
                    )
                else:
                    user = repository.get_user(db_session, user_session.user_id)
                    if (
                        user is None
                        or user.status != UserStatus.ACTIVE.value
                        or not repository.has_active_internal_profile(db_session, user.id)
                    ):
                        expire_session_id = user_session.id
                        failure = ProblemException(
                            status_code=401,
                            code=ErrorCode.NOT_AUTHENTICATED,
                            detail="The session is no longer valid. Sign in again.",
                        )
                    elif is_access_expired(user, now=now):
                        expire_user_id = user.id
                        failure = ProblemException(
                            status_code=401,
                            code=ErrorCode.NOT_AUTHENTICATED,
                            detail="The session is no longer valid. Sign in again.",
                        )
                    else:
                        access = repository.access_for_user(db_session, user.id)
                        mfa_required = mfa_required_for_roles(
                            access.roles,
                            account_mfa_required=user.mfa_required,
                        )
                        actor = Actor(
                            user=user,
                            session=user_session,
                            roles=access.roles,
                            permissions=permissions_for_roles(access.roles),
                            scopes=dict(access.scopes),
                            mfa_required=mfa_required,
                            student_degree=_student_degree(db_session, user),
                            teacher_areas=_teacher_areas(db_session, user),
                        )
                        last_seen = as_utc(user_session.last_seen_at)
                        touch_seconds = self.settings.session_touch_seconds
                        if touch_seconds == 0 or (now - last_seen).total_seconds() >= touch_seconds:
                            touch_session_id = user_session.id
                            touch_before = (
                                None
                                if touch_seconds == 0
                                else now - timedelta(seconds=touch_seconds)
                            )

        if expire_session_id is not None:
            self._write_session_update(
                "session expiry revoke",
                lambda db_session: repository.revoke_session_by_id(
                    db_session,
                    session_id=expire_session_id,
                    now=now,
                ),
                context,
            )
        if expire_user_id is not None:
            self._write_session_update(
                "expired account disable",
                lambda db_session: self._disable_expired_account(
                    db_session,
                    expire_user_id,
                    now,
                ),
                context,
            )
        if failure is not None:
            raise failure
        if actor is None:
            raise ProblemException(
                status_code=401,
                code=ErrorCode.NOT_AUTHENTICATED,
                detail="The session is no longer valid. Sign in again.",
            )
        if touch_session_id is not None:
            self._write_session_update(
                "session touch",
                lambda db_session: repository.touch_session(
                    db_session,
                    session_id=touch_session_id,
                    now=now,
                    stale_before=touch_before,
                ),
                context,
            )
        return actor

    def _disable_expired_account(
        self,
        db_session: Session,
        user_id: str,
        now: datetime,
    ) -> bool:
        user = repository.get_user(db_session, user_id)
        if user is None:
            return False
        return disable_expired_user(db_session, user, now=now)

    def _write_session_update(
        self,
        operation: str,
        update: Callable[[Session], bool],
        context: RequestContext,
    ) -> None:
        """Run a best-effort session bookkeeping update outside the read path."""

        try:
            with self.database.write_session() as db_session:
                update(db_session)
        except Exception:
            logger.warning(
                "%s failed",
                operation,
                exc_info=True,
                extra={"request_id": context.request_id},
            )

    def logout(self, actor: Actor, context: RequestContext) -> None:
        """Revoke the current session."""

        with self.database.write_session() as db_session:
            user_session = db_session.get(UserSession, actor.session.id)
            if user_session is not None and user_session.revoked_at is None:
                user_session.revoked_at = utc_now()
                record_audit(
                    db_session,
                    action="auth.logout",
                    entity_type="session",
                    entity_id=user_session.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )

    def update_locale(
        self,
        actor: Actor,
        *,
        locale: UserLocale,
        context: RequestContext,
    ) -> Actor:
        """Persist the account interface language."""

        with self.database.write_session() as db_session:
            user = repository.get_user(db_session, actor.user_id)
            if user is None or user.status != UserStatus.ACTIVE.value:
                raise ProblemException(
                    status_code=401,
                    code=ErrorCode.NOT_AUTHENTICATED,
                    detail="The session is no longer valid. Sign in again.",
                )
            if user.locale == locale.value:
                return replace(actor, user=user)

            before = {"locale": user.locale}
            user.locale = locale.value
            user.updated_at = utc_now()
            db_session.flush()
            record_audit(
                db_session,
                action="user.locale_changed",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={"locale": user.locale},
            )
            return replace(actor, user=user)

    def change_password(
        self,
        actor: Actor,
        *,
        current_password: str,
        new_password: str,
        context: RequestContext,
    ) -> Actor:
        """Change a password, preserving the current session and revoking the rest."""

        failure: ProblemException | None = None
        updated_actor: Actor | None = None
        with self.database.write_session() as db_session:
            user = repository.get_user(db_session, actor.user_id)
            user_session = db_session.get(UserSession, actor.session.id)
            if user is None or user_session is None or user_session.revoked_at is not None:
                raise ProblemException(
                    status_code=401,
                    code=ErrorCode.NOT_AUTHENTICATED,
                    detail="The session is no longer valid. Sign in again.",
                )
            if not verify_password(current_password, user.password_hash):
                user.failed_login_count += 1
                user.updated_at = utc_now()
                if user.failed_login_count >= self.settings.login_max_failures:
                    user.failed_login_count = 0
                    user.locked_until = utc_now() + timedelta(
                        minutes=self.settings.account_lockout_minutes
                    )
                    repository.revoke_user_sessions(db_session, user_id=user.id)
                failure = _authentication_failed()
            elif user.mfa_enabled and not user_session.mfa_verified:
                raise ProblemException(
                    status_code=403,
                    code=ErrorCode.MFA_REQUIRED,
                    detail="Complete multi-factor verification before changing the password.",
                )
            else:
                try:
                    validate_password(new_password, settings=self.settings)
                except PasswordPolicyViolation as exc:
                    raise _password_problem(exc) from exc
                if verify_password(new_password, user.password_hash):
                    raise ProblemException(
                        status_code=422,
                        code=ErrorCode.PASSWORD_POLICY,
                        title="Password policy violation",
                        detail="The new password must differ from the current password.",
                        errors=[
                            ProblemFieldError(
                                field="new_password",
                                message="Choose a password you have not used for this account.",
                            )
                        ],
                    )
                now = utc_now()
                user.password_hash = hash_password(new_password)
                user.password_updated_at = now
                user.must_change_password = False
                user.failed_login_count = 0
                user.locked_until = None
                user.updated_at = now
                repository.revoke_user_sessions(
                    db_session,
                    user_id=user.id,
                    except_session_id=user_session.id,
                    now=now,
                )
                user_session.last_seen_at = now
                record_audit(
                    db_session,
                    action="auth.password_changed",
                    entity_type="user",
                    entity_id=user.id,
                    actor_user_id=user.id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
                roles = repository.roles_for_user(db_session, user.id)
                scopes = repository.scopes_for_user(db_session, user.id)
                updated_actor = Actor(
                    user=user,
                    session=user_session,
                    roles=frozenset(roles),
                    permissions=permissions_for_roles(roles),
                    scopes=scopes,
                    mfa_required=mfa_required_for_roles(
                        roles,
                        account_mfa_required=user.mfa_required,
                    ),
                    student_degree=_student_degree(db_session, user),
                    teacher_areas=_teacher_areas(db_session, user),
                )
        if failure is not None:
            raise failure
        if updated_actor is None:
            raise _authentication_failed()
        return updated_actor

    def _consume_account_token(
        self,
        *,
        raw_token: str,
        purpose: TokenPurpose,
        new_password: str,
        context: RequestContext,
        activate: bool,
    ) -> None:
        with self.database.write_session() as db_session:
            token = repository.get_auth_token(db_session, token_digest(raw_token))
            now = utc_now()
            if token is None or token.purpose != purpose.value or as_utc(token.expires_at) <= now:
                raise ProblemException(
                    status_code=400,
                    code=ErrorCode.INVALID_TOKEN,
                    detail="The account token is invalid or has expired.",
                )
            user = repository.get_user(db_session, token.user_id)
            if user is None:
                raise ProblemException(
                    status_code=400,
                    code=ErrorCode.INVALID_TOKEN,
                    detail="The account token is invalid or has expired.",
                )
            if activate and user.status != UserStatus.PENDING_FIRST_LOGIN.value:
                raise ProblemException(
                    status_code=400,
                    code=ErrorCode.INVALID_TOKEN,
                    detail="The account token is invalid or has expired.",
                )
            if not activate and user.status not in {
                UserStatus.ACTIVE.value,
                UserStatus.PENDING_FIRST_LOGIN.value,
            }:
                raise ProblemException(
                    status_code=400,
                    code=ErrorCode.INVALID_TOKEN,
                    detail="The account token is invalid or has expired.",
                )
            try:
                validate_password(new_password, settings=self.settings)
            except PasswordPolicyViolation as exc:
                raise _password_problem(exc) from exc
            new_hash = hash_password(new_password)
            user.password_hash = new_hash
            user.password_updated_at = now
            user.must_change_password = False
            user.failed_login_count = 0
            user.locked_until = None
            user.updated_at = now
            if activate or user.status == UserStatus.PENDING_FIRST_LOGIN.value:
                user.status = UserStatus.ACTIVE.value
            token.used_at = now
            repository.revoke_user_sessions(db_session, user_id=user.id, now=now)
            record_audit(
                db_session,
                action="auth.account_activated" if activate else "auth.password_reset",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=user.id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )

    def request_password_reset(self, *, identifier: str, context: RequestContext) -> None:
        """Issue a generic first-login/password-reset link when the account exists."""

        normalized = repository.normalize_login_id(identifier)
        if not normalized:
            return
        retry_after = self.rate_limiter.consume(f"password-reset:{normalized}")
        if retry_after is not None:
            raise ProblemException(
                status_code=429,
                code=ErrorCode.RATE_LIMITED,
                detail="Too many recovery requests. Try again later.",
                headers={"Retry-After": str(int(retry_after) or 1)},
            )
        with self.database.write_session() as db_session:
            user = repository.get_user_by_login_id(db_session, normalized)
            if user is None:
                user = repository.get_user_by_email(db_session, normalized)
            if user is None or user.status == UserStatus.DISABLED.value or not user.email:
                return
            issue_password_reset_token(
                db_session,
                settings=self.settings,
                user=user,
                request_id=context.request_id,
                first_login=(
                    user.status == UserStatus.PENDING_FIRST_LOGIN.value or not user.password_hash
                ),
            )
            record_audit(
                db_session,
                action="auth.password_reset_requested",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=user.id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )

    def activate_account(self, *, token: str, new_password: str, context: RequestContext) -> None:
        """Consume an activation token and set the first password."""

        self._consume_account_token(
            raw_token=token,
            purpose=TokenPurpose.ACTIVATION,
            new_password=new_password,
            context=context,
            activate=True,
        )

    def reset_password(self, *, token: str, new_password: str, context: RequestContext) -> None:
        """Consume a password-reset token and revoke existing sessions."""

        self._consume_account_token(
            raw_token=token,
            purpose=TokenPurpose.PASSWORD_RESET,
            new_password=new_password,
            context=context,
            activate=False,
        )

    def setup_mfa(self, actor: Actor) -> tuple[str, str]:
        """Generate and persist a pending TOTP secret for the current user."""

        with self.database.write_session() as db_session:
            user = repository.get_user(db_session, actor.user_id)
            if user is None:
                raise ProblemException(
                    status_code=401,
                    code=ErrorCode.NOT_AUTHENTICATED,
                    detail="The session is no longer valid. Sign in again.",
                )
            roles = repository.roles_for_user(db_session, user.id)
            mfa_required = mfa_required_for_roles(
                roles,
                account_mfa_required=user.mfa_required,
            )
            self._require_mfa_enrollment(mfa_required)
            if user.mfa_enabled:
                raise _conflict("Multi-factor authentication is already enabled.")
            secret = new_mfa_secret()
            user.mfa_secret_encrypted = encrypt_text(secret, secret_key=self._secret_key())
            user.updated_at = utc_now()
            return secret, provisioning_uri(
                secret,
                email=user.email,
                issuer=self.settings.app_name,
            )

    def enable_mfa(self, actor: Actor, *, code: str, context: RequestContext) -> Actor:
        """Verify the pending TOTP secret and enable multi-factor authentication."""

        with self.database.write_session() as db_session:
            user = repository.get_user(db_session, actor.user_id)
            user_session = db_session.get(UserSession, actor.session.id)
            if user is None or user_session is None or user_session.revoked_at is not None:
                raise ProblemException(
                    status_code=401,
                    code=ErrorCode.NOT_AUTHENTICATED,
                    detail="The session is no longer valid. Sign in again.",
                )
            roles = repository.roles_for_user(db_session, user.id)
            mfa_required = mfa_required_for_roles(
                roles,
                account_mfa_required=user.mfa_required,
            )
            self._require_mfa_enrollment(mfa_required)
            if user.mfa_enabled:
                raise _conflict("Multi-factor authentication is already enabled.")
            if not user.mfa_secret_encrypted:
                raise _conflict("Start multi-factor setup before entering a code.")
            secret = decrypt_text(user.mfa_secret_encrypted, secret_key=self._secret_key())
            if not verify_mfa_code(secret, code):
                raise _mfa_invalid()
            now = utc_now()
            user.mfa_enabled = True
            user.mfa_confirmed_at = now
            user.updated_at = now
            user_session.mfa_verified = True
            user_session.mfa_attempts = 0
            record_audit(
                db_session,
                action="auth.mfa_enabled",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=user.id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
            scopes = repository.scopes_for_user(db_session, user.id)
            return Actor(
                user=user,
                session=user_session,
                roles=frozenset(roles),
                permissions=permissions_for_roles(roles),
                scopes=scopes,
                mfa_required=mfa_required,
                student_degree=_student_degree(db_session, user),
                teacher_areas=_teacher_areas(db_session, user),
            )

    def _require_mfa_enrollment(self, required: bool) -> None:
        if not required:
            raise ProblemException(
                status_code=403,
                code=ErrorCode.MFA_NOT_REQUIRED,
                detail="Multi-factor authentication is not required for this account.",
            )

    def verify_mfa(self, actor: Actor, *, code: str, context: RequestContext) -> Actor:
        """Verify a TOTP code for a password-authenticated session."""

        failure: ProblemException | None = None
        result: Actor | None = None
        with self.database.write_session() as db_session:
            user = repository.get_user(db_session, actor.user_id)
            user_session = db_session.get(UserSession, actor.session.id)
            if user is None or user_session is None or user_session.revoked_at is not None:
                failure = ProblemException(
                    status_code=401,
                    code=ErrorCode.NOT_AUTHENTICATED,
                    detail="The session is no longer valid. Sign in again.",
                )
            elif not user.mfa_enabled or not user.mfa_secret_encrypted:
                failure = _conflict("Multi-factor authentication is not enabled.")
            elif user.locked_until is not None and as_utc(user.locked_until) > utc_now():
                retry_after = math.ceil((as_utc(user.locked_until) - utc_now()).total_seconds())
                failure = ProblemException(
                    status_code=429,
                    code=ErrorCode.ACCOUNT_LOCKED,
                    detail="This account is temporarily locked after repeated failed sign-ins.",
                    headers={"Retry-After": str(max(1, retry_after))},
                )
            elif user_session.mfa_verified:
                roles = repository.roles_for_user(db_session, user.id)
                scopes = repository.scopes_for_user(db_session, user.id)
                result = Actor(
                    user=user,
                    session=user_session,
                    roles=frozenset(roles),
                    permissions=permissions_for_roles(roles),
                    scopes=scopes,
                    mfa_required=mfa_required_for_roles(
                        roles,
                        account_mfa_required=user.mfa_required,
                    ),
                    student_degree=_student_degree(db_session, user),
                    teacher_areas=_teacher_areas(db_session, user),
                )
            else:
                user_session.mfa_attempts += 1
                secret = decrypt_text(
                    user.mfa_secret_encrypted,
                    secret_key=self._secret_key(),
                )
                if verify_mfa_code(secret, code):
                    user_session.mfa_verified = True
                    user_session.mfa_attempts = 0
                    user.failed_login_count = 0
                    user.locked_until = None
                    user.updated_at = utc_now()
                    record_audit(
                        db_session,
                        action="auth.mfa_verified",
                        entity_type="session",
                        entity_id=user_session.id,
                        actor_user_id=user.id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                    )
                    roles = repository.roles_for_user(db_session, user.id)
                    scopes = repository.scopes_for_user(db_session, user.id)
                    result = Actor(
                        user=user,
                        session=user_session,
                        roles=frozenset(roles),
                        permissions=permissions_for_roles(roles),
                        scopes=scopes,
                        mfa_required=mfa_required_for_roles(
                            roles,
                            account_mfa_required=user.mfa_required,
                        ),
                        student_degree=_student_degree(db_session, user),
                        teacher_areas=_teacher_areas(db_session, user),
                    )
                else:
                    user.failed_login_count += 1
                    user.updated_at = utc_now()
                    if user_session.mfa_attempts >= 5:
                        user_session.revoked_at = utc_now()
                    if user.failed_login_count >= self.settings.login_max_failures:
                        user.failed_login_count = 0
                        user.locked_until = utc_now() + timedelta(
                            minutes=self.settings.account_lockout_minutes
                        )
                    failure = _mfa_invalid()
        if failure is not None:
            raise failure
        if result is None:
            raise _mfa_invalid()
        self.rate_limiter.reset(result.user.login_id)
        return result
