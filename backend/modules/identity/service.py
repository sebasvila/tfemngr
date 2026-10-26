"""Authentication and account-administration application services."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity import repository
from backend.modules.identity.mfa import (
    new_mfa_secret,
    provisioning_uri,
    verify_mfa_code,
)
from backend.modules.identity.models import (
    AuthToken,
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
from backend.modules.identity.roles import (
    ROLE_DESCRIPTIONS,
    ROLE_LABELS,
    Permission,
    Role,
    can_manage_user,
    grantable_roles,
    is_superuser,
    permissions_for_roles,
)
from backend.modules.identity.schemas import (
    NextStep,
    RoleList,
    RoleOption,
    SessionState,
    TokenIssueResponse,
    UserCreateResponse,
    UserList,
    UserRead,
)
from backend.modules.identity.tokens import new_token, token_digest
from backend.platform.crypto import decrypt_text, encrypt_text
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.platform.rate_limit import SlidingWindowRateLimiter
from backend.shared.time import as_utc, utc_now


@dataclass(frozen=True)
class RequestContext:
    """Request metadata captured for audit and session records."""

    request_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class Actor:
    """An authenticated user and their current session context."""

    user: User
    session: UserSession
    roles: frozenset[Role]
    permissions: frozenset[Permission]

    @property
    def user_id(self) -> str:
        return self.user.id

    @property
    def is_superuser(self) -> bool:
        return Role.SUPERUSER in self.roles

    def has(self, permission: Permission) -> bool:
        return permission in self.permissions


@dataclass(frozen=True)
class IssuedSession:
    """A newly created browser session and its one-time plaintext token."""

    actor: Actor
    session_token: str
    csrf_token: str
    expires_at: datetime


def user_read(user: User, roles: set[Role] | frozenset[Role]) -> UserRead:
    """Build the public account projection."""

    return UserRead(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        locale=UserLocale(user.locale),
        status=UserStatus(user.status),
        roles=sorted(roles, key=lambda role: role.value),
        version=user.version,
        must_change_password=user.must_change_password,
        mfa_enabled=user.mfa_enabled,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


def next_step_for(actor: Actor) -> NextStep | None:
    """Return the gating step that must be completed before full access."""

    if actor.user.must_change_password:
        return NextStep.CHANGE_PASSWORD
    if actor.is_superuser and not actor.user.mfa_enabled:
        return NextStep.MFA_SETUP
    if actor.user.mfa_enabled and not actor.session.mfa_verified:
        return NextStep.MFA_VERIFY
    return None


def session_state(actor: Actor) -> SessionState:
    """Project an authenticated actor as API session state."""

    return SessionState(
        user=user_read(actor.user, actor.roles),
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
        detail="The email or password is incorrect.",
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

    def login(self, *, email: str, password: str, context: RequestContext) -> IssuedSession:
        """Verify a password and create a session with the required next step."""

        normalized_email = repository.normalize_email(email)
        retry_after = self.rate_limiter.consume(normalized_email)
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
            user = repository.get_user_by_email(db_session, normalized_email)
            now = utc_now()
            locked_until = as_utc(user.locked_until) if user and user.locked_until else None
            if user is None or user.status != UserStatus.ACTIVE.value:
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
                if not user.mfa_enabled:
                    user.failed_login_count = 0
                    user.locked_until = None
                user.last_login_at = now
                user.updated_at = now
                if user.password_hash and password_needs_rehash(user.password_hash):
                    user.password_hash = hash_password(password)
                    user.password_updated_at = now
                mfa_verified = not user.mfa_enabled and not is_superuser(roles)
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
            self.rate_limiter.reset(normalized_email)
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
        with self.database.write_session() as db_session:
            user_session = repository.get_session_by_token_hash(db_session, token_digest(raw_token))
            now = utc_now()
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
                    user_session.revoked_at = now
                    failure = ProblemException(
                        status_code=401,
                        code=ErrorCode.NOT_AUTHENTICATED,
                        detail="The session expired. Sign in again.",
                    )
                else:
                    user = repository.get_user(db_session, user_session.user_id)
                    if user is None or user.status != UserStatus.ACTIVE.value:
                        user_session.revoked_at = now
                        failure = ProblemException(
                            status_code=401,
                            code=ErrorCode.NOT_AUTHENTICATED,
                            detail="The session is no longer valid. Sign in again.",
                        )
                    else:
                        last_seen = as_utc(user_session.last_seen_at)
                        if (
                            self.settings.session_touch_seconds == 0
                            or (now - last_seen).total_seconds()
                            >= self.settings.session_touch_seconds
                        ):
                            user_session.last_seen_at = now
                        roles = repository.roles_for_user(db_session, user.id)
                        actor = Actor(
                            user=user,
                            session=user_session,
                            roles=frozenset(roles),
                            permissions=permissions_for_roles(roles),
                        )
        if failure is not None:
            raise failure
        if actor is None:
            raise ProblemException(
                status_code=401,
                code=ErrorCode.NOT_AUTHENTICATED,
                detail="The session is no longer valid. Sign in again.",
            )
        return actor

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
                updated_actor = Actor(
                    user=user,
                    session=user_session,
                    roles=frozenset(roles),
                    permissions=permissions_for_roles(roles),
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
            if activate and user.status != UserStatus.PENDING_ACTIVATION.value:
                raise ProblemException(
                    status_code=400,
                    code=ErrorCode.INVALID_TOKEN,
                    detail="The account token is invalid or has expired.",
                )
            if not activate and user.status != UserStatus.ACTIVE.value:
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
            if activate:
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
            roles = repository.roles_for_user(db_session, user.id)
            return Actor(
                user=user,
                session=user_session,
                roles=frozenset(roles),
                permissions=permissions_for_roles(roles),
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
                result = Actor(
                    user=user,
                    session=user_session,
                    roles=frozenset(roles),
                    permissions=permissions_for_roles(roles),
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
                    result = Actor(
                        user=user,
                        session=user_session,
                        roles=frozenset(roles),
                        permissions=permissions_for_roles(roles),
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
        self.rate_limiter.reset(result.user.email)
        return result

    def disable_mfa(
        self,
        actor: Actor,
        *,
        current_password: str,
        code: str,
        context: RequestContext,
    ) -> Actor:
        """Disable optional MFA after re-authentication. Superusers cannot disable it."""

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
            if is_superuser(roles):
                raise _conflict("Superusers must keep multi-factor authentication enabled.")
            if not user.mfa_enabled or not user.mfa_secret_encrypted:
                raise _conflict("Multi-factor authentication is not enabled.")
            if not verify_password(current_password, user.password_hash):
                raise _authentication_failed()
            secret = decrypt_text(user.mfa_secret_encrypted, secret_key=self._secret_key())
            if not verify_mfa_code(secret, code):
                raise _mfa_invalid()
            user.mfa_enabled = False
            user.mfa_secret_encrypted = None
            user.mfa_confirmed_at = None
            user.failed_login_count = 0
            user.locked_until = None
            user.updated_at = utc_now()
            user_session.mfa_verified = True
            record_audit(
                db_session,
                action="auth.mfa_disabled",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=user.id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
            return Actor(
                user=user,
                session=user_session,
                roles=frozenset(roles),
                permissions=permissions_for_roles(roles),
            )


class UserAdminService:
    """Superuser and delegated account administration."""

    def __init__(self, database: Database, settings: Settings) -> None:
        self.database = database
        self.settings = settings

    def _token_expiry(self, purpose: TokenPurpose) -> datetime:
        minutes = (
            self.settings.activation_token_minutes
            if purpose is TokenPurpose.ACTIVATION
            else self.settings.password_reset_token_minutes
        )
        return utc_now() + timedelta(minutes=minutes)

    def _issue_token(
        self,
        db_session: Session,
        *,
        user: User,
        purpose: TokenPurpose,
        actor: Actor,
        context: RequestContext,
    ) -> TokenIssueResponse:
        repository.expire_unused_tokens(
            db_session,
            user_id=user.id,
            purpose=purpose.value,
        )
        raw_token = new_token()
        expires_at = self._token_expiry(purpose)
        db_session.add(
            AuthToken(
                user_id=user.id,
                purpose=purpose.value,
                token_hash=token_digest(raw_token),
                created_by_id=actor.user_id,
                expires_at=expires_at,
            )
        )
        record_audit(
            db_session,
            action=(
                "user.activation_token_issued"
                if purpose is TokenPurpose.ACTIVATION
                else "user.password_reset_token_issued"
            ),
            entity_type="user",
            entity_id=user.id,
            actor_user_id=actor.user_id,
            request_id=context.request_id,
            ip_address=context.ip_address,
            after={"purpose": purpose.value, "expires_at": expires_at},
        )
        return TokenIssueResponse(purpose=purpose, token=raw_token, expires_at=expires_at)

    def _target(
        self,
        db_session: Session,
        *,
        actor: Actor,
        user_id: str,
    ) -> tuple[User, set[Role]]:
        user = repository.get_user(db_session, user_id)
        if user is None:
            raise _not_found()
        roles = repository.roles_for_user(db_session, user.id)
        if not can_manage_user(actor.roles, roles):
            raise ProblemException(
                status_code=403,
                code=ErrorCode.NOT_AUTHORIZED,
                detail="You cannot manage this account.",
            )
        return user, roles

    def list_users(
        self,
        actor: Actor,
        *,
        search: str | None,
        status: UserStatus | None,
        limit: int,
        offset: int,
    ) -> UserList:
        _require_permission(actor, Permission.USERS_READ)
        with self.database.read_session() as db_session:
            users, total = repository.list_users(
                db_session,
                search=search,
                status=status,
                limit=limit,
                offset=offset,
            )
            role_map = repository.roles_for_users(db_session, [user.id for user in users])
            return UserList(
                items=[user_read(user, role_map.get(user.id, set())) for user in users],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_user(self, actor: Actor, user_id: str) -> UserRead:
        _require_permission(actor, Permission.USERS_READ)
        with self.database.read_session() as db_session:
            user = repository.get_user(db_session, user_id)
            if user is None:
                raise _not_found()
            roles = repository.roles_for_user(db_session, user.id)
            return user_read(user, roles)

    def create_user(
        self,
        actor: Actor,
        *,
        email: str,
        display_name: str,
        context: RequestContext,
    ) -> UserCreateResponse:
        _require_permission(actor, Permission.USERS_MANAGE)
        normalized_email = repository.normalize_email(email)
        clean_name = display_name.strip()
        if not clean_name:
            raise ProblemException(
                status_code=422,
                code=ErrorCode.VALIDATION_ERROR,
                detail="Display name is required.",
                errors=[ProblemFieldError(field="display_name", message="Enter a display name.")],
            )
        with self.database.write_session() as db_session:
            if repository.get_user_by_email(db_session, normalized_email) is not None:
                raise _conflict("An account with this email address already exists.")
            user = User(
                email=normalized_email,
                display_name=clean_name,
                status=UserStatus.PENDING_ACTIVATION.value,
            )
            db_session.add(user)
            db_session.flush()
            record_audit(
                db_session,
                action="user.created",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "email": user.email,
                    "display_name": user.display_name,
                    "status": user.status,
                },
            )
            token = self._issue_token(
                db_session,
                user=user,
                purpose=TokenPurpose.ACTIVATION,
                actor=actor,
                context=context,
            )
            return UserCreateResponse(
                user=user_read(user, set()),
                activation_token=token.token,
                activation_expires_at=token.expires_at,
            )

    def issue_token(
        self,
        actor: Actor,
        *,
        user_id: str,
        purpose: TokenPurpose,
        context: RequestContext,
    ) -> TokenIssueResponse:
        _require_permission(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            user, _ = self._target(db_session, actor=actor, user_id=user_id)
            if purpose is TokenPurpose.ACTIVATION:
                if user.status != UserStatus.PENDING_ACTIVATION.value:
                    raise _conflict("Activation tokens are only valid for pending accounts.")
            elif user.status != UserStatus.ACTIVE.value:
                raise _conflict("Password-reset tokens are only valid for active accounts.")
            return self._issue_token(
                db_session,
                user=user,
                purpose=purpose,
                actor=actor,
                context=context,
            )

    def update_user(
        self,
        actor: Actor,
        *,
        user_id: str,
        display_name: str | None,
        status: UserStatus | None,
        version: int,
        context: RequestContext,
    ) -> UserRead:
        _require_permission(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            user, roles = self._target(db_session, actor=actor, user_id=user_id)
            if user.version != version:
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.STALE_VERSION,
                    detail="This account changed since it was loaded. Refresh and try again.",
                )
            if status is UserStatus.PENDING_ACTIVATION:
                raise _conflict("Accounts cannot be moved back to pending activation.")
            if status is UserStatus.ACTIVE and user.status == UserStatus.PENDING_ACTIVATION.value:
                raise _conflict("Activate the account with its activation token first.")
            if (
                status is not None
                and status is not UserStatus.ACTIVE
                and user.status == UserStatus.ACTIVE.value
                and is_superuser(roles)
                and repository.active_superuser_count(db_session, exclude_user_id=user.id) == 0
            ):
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.LAST_SUPERUSER,
                    detail="The last active superuser cannot be disabled.",
                )
            before = {
                "display_name": user.display_name,
                "status": user.status,
                "version": user.version,
            }
            now = utc_now()
            if display_name is not None:
                clean_name = display_name.strip()
                if not clean_name:
                    raise ProblemException(
                        status_code=422,
                        code=ErrorCode.VALIDATION_ERROR,
                        detail="Display name is required.",
                        errors=[
                            ProblemFieldError(
                                field="display_name",
                                message="Enter a display name.",
                            )
                        ],
                    )
                user.display_name = clean_name
            if status is not None and status.value != user.status:
                was_disabled = user.status == UserStatus.DISABLED.value
                user.status = status.value
                if status is UserStatus.DISABLED:
                    repository.revoke_user_sessions(db_session, user_id=user.id, now=now)
                elif status is UserStatus.ACTIVE and was_disabled:
                    user.failed_login_count = 0
                    user.locked_until = None
            user.updated_at = now
            db_session.flush()
            record_audit(
                db_session,
                action="user.updated",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={
                    "display_name": user.display_name,
                    "status": user.status,
                    "version": user.version,
                },
            )
            return user_read(user, roles)

    def replace_roles(
        self,
        actor: Actor,
        *,
        user_id: str,
        roles: set[Role],
        version: int,
        context: RequestContext,
    ) -> UserRead:
        _require_permission(actor, Permission.ROLES_MANAGE)
        with self.database.write_session() as db_session:
            user, current_roles = self._target(db_session, actor=actor, user_id=user_id)
            if user.version != version:
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.STALE_VERSION,
                    detail="This account changed since it was loaded. Refresh and try again.",
                )
            grantable = grantable_roles(actor.roles)
            if not roles <= grantable:
                raise ProblemException(
                    status_code=403,
                    code=ErrorCode.ROLE_NOT_ASSIGNABLE,
                    detail="You cannot grant one or more of the selected roles.",
                )
            if (
                user.status == UserStatus.ACTIVE.value
                and Role.SUPERUSER in current_roles
                and Role.SUPERUSER not in roles
                and repository.active_superuser_count(db_session, exclude_user_id=user.id) == 0
            ):
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.LAST_SUPERUSER,
                    detail="The last active superuser must keep the superuser role.",
                )
            before = {"roles": sorted(role.value for role in current_roles)}
            repository.set_roles(
                db_session,
                user_id=user.id,
                roles=roles,
                actor_user_id=actor.user_id,
            )
            user.updated_at = utc_now()
            db_session.flush()
            record_audit(
                db_session,
                action="user.roles_replaced",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={"roles": sorted(role.value for role in roles)},
            )
            return user_read(user, roles)

    def reset_mfa(self, actor: Actor, *, user_id: str, context: RequestContext) -> UserRead:
        """Remove a user's MFA and revoke their sessions for re-enrolment."""

        _require_permission(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            user, roles = self._target(db_session, actor=actor, user_id=user_id)
            if not user.mfa_enabled and not user.mfa_secret_encrypted:
                raise _conflict("Multi-factor authentication is not configured for this account.")
            user.mfa_enabled = False
            user.mfa_secret_encrypted = None
            user.mfa_confirmed_at = None
            user.failed_login_count = 0
            user.locked_until = None
            user.updated_at = utc_now()
            repository.revoke_user_sessions(db_session, user_id=user.id)
            db_session.flush()
            record_audit(
                db_session,
                action="user.mfa_reset",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
            return user_read(user, roles)

    def role_options(self, actor: Actor) -> RoleList:
        """Return the role catalogue annotated with what the actor may grant."""

        _require_permission(actor, Permission.USERS_READ)
        grantable = grantable_roles(actor.roles)
        return RoleList(
            roles=[
                RoleOption(
                    value=role,
                    label=ROLE_LABELS[role],
                    description=ROLE_DESCRIPTIONS[role],
                    grantable=role in grantable,
                )
                for role in Role
            ]
        )
