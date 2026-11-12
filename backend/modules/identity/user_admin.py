"""Account-administration service separated from authentication."""

from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.identity import repository
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.models import AuthToken, TokenPurpose, User, UserStatus
from backend.modules.identity.roles import (
    OPTIONAL_ROLES,
    ROLE_DESCRIPTIONS,
    ROLE_LABELS,
    ROLE_PROFILE_TYPE,
    Permission,
    Role,
    can_manage_user,
    grantable_roles,
    is_superuser,
    mfa_eligible_for_roles,
    mfa_required_for_roles,
)
from backend.modules.identity.schemas import (
    RoleList,
    RoleOption,
    TokenIssueResponse,
    UserCreateResponse,
    UserList,
    UserRead,
)
from backend.modules.identity.service import (
    _conflict,
    _not_found,
    _require_permission,
    _student_degree,
    user_read,
)
from backend.modules.identity.tokens import new_token, token_digest
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Person, Staff
from backend.modules.reference import repository as reference_repository
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.shared.domain import RecordStatus
from backend.shared.time import utc_now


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
        raw_token = new_token()
        expires_at = self._token_expiry(purpose)
        repository.expire_unused_tokens(
            db_session,
            user_id=user.id,
            purpose=purpose.value,
            now=utc_now(),
        )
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
    ) -> tuple[User, set[Role], dict[Role, frozenset[str]]]:
        user = repository.get_user(db_session, user_id)
        if user is None:
            raise _not_found()
        roles = repository.roles_for_user(db_session, user.id)
        scopes = repository.scopes_for_user(db_session, user.id)
        retained = repository.stored_roles_for_user(db_session, user.id)
        if not can_manage_user(actor.roles, roles | retained):
            raise ProblemException(
                status_code=403,
                code=ErrorCode.NOT_AUTHORIZED,
                detail="You cannot manage this account.",
            )
        return user, roles, scopes

    @staticmethod
    def _validate_identity(
        *,
        login_id: str,
        first_name: str,
        last_name: str,
        email: str,
    ) -> tuple[str, str, str, str]:
        normalized_login = repository.normalize_login_id(login_id)
        if not normalized_login:
            raise ProblemException(
                status_code=422,
                code=ErrorCode.VALIDATION_ERROR,
                detail="User ID is required.",
                errors=[ProblemFieldError(field="login_id", message="Enter a user ID.")],
            )
        clean_first = " ".join(first_name.split())
        clean_last = " ".join(last_name.split())
        if not clean_first or not clean_last:
            raise ProblemException(
                status_code=422,
                code=ErrorCode.VALIDATION_ERROR,
                detail="First name and surname are required.",
                errors=[ProblemFieldError(field="name", message="Enter first name and surname.")],
            )
        normalized_email = repository.normalize_email(email)
        if not normalized_email:
            raise ProblemException(
                status_code=422,
                code=ErrorCode.VALIDATION_ERROR,
                detail="Email is required.",
                errors=[ProblemFieldError(field="email", message="Enter an email address.")],
            )
        return normalized_login, clean_first, clean_last, normalized_email

    @staticmethod
    def _validate_grants(
        db_session: Session,
        *,
        actor: Actor,
        user: User,
        grants: dict[Role, set[str]],
    ) -> dict[Role, set[str]]:
        invalid = set(grants) - OPTIONAL_ROLES
        if invalid:
            raise ProblemException(
                status_code=403,
                code=ErrorCode.ROLE_NOT_ASSIGNABLE,
                detail=(
                    "Baseline workspace roles are derived from profiles and cannot be assigned."
                ),
            )
        grantable = grantable_roles(actor.roles)
        if not set(grants) <= grantable:
            raise ProblemException(
                status_code=403,
                code=ErrorCode.ROLE_NOT_ASSIGNABLE,
                detail="You cannot grant one or more of the selected roles.",
            )
        by_profile: dict[str, set[Role]] = {}
        for role in grants:
            by_profile.setdefault(ROLE_PROFILE_TYPE[role], set()).add(role)
        if len(by_profile.get("STAFF", set())) > 1 or len(by_profile.get("TEACHER", set())) > 1:
            raise ProblemException(
                status_code=422,
                code=ErrorCode.VALIDATION_ERROR,
                detail="A profile may hold at most one optional responsibility.",
                errors=[
                    ProblemFieldError(
                        field="grants",
                        message="Choose at most one Staff and one Teacher responsibility.",
                    )
                ],
            )
        if "STAFF" in by_profile and (
            user.person.staff is None or user.person.staff.status != RecordStatus.ACTIVE.value
        ):
            raise ProblemException(
                status_code=422,
                code=ErrorCode.VALIDATION_ERROR,
                detail="A Staff responsibility requires an active Staff profile.",
                errors=[
                    ProblemFieldError(
                        field="grants",
                        message="Add or re-enable the Staff profile first.",
                    )
                ],
            )
        if "TEACHER" in by_profile and (
            user.person.teacher is None or user.person.teacher.status != RecordStatus.ACTIVE.value
        ):
            raise ProblemException(
                status_code=422,
                code=ErrorCode.VALIDATION_ERROR,
                detail="A Teacher responsibility requires an active Teacher profile.",
                errors=[
                    ProblemFieldError(
                        field="grants",
                        message="Add or re-enable the Teacher profile first.",
                    )
                ],
            )
        for role, degree_ids in grants.items():
            if role is Role.DEGREE_COORDINATOR:
                if not degree_ids:
                    raise ProblemException(
                        status_code=422,
                        code=ErrorCode.VALIDATION_ERROR,
                        detail="Degree coordinators require at least one degree scope.",
                        errors=[
                            ProblemFieldError(
                                field="degree_ids",
                                message="Select at least one degree.",
                            )
                        ],
                    )
                for degree_id in degree_ids:
                    degree = reference_repository.get_degree(db_session, degree_id)
                    if degree is None or degree.status != "ACTIVE":
                        raise ProblemException(
                            status_code=422,
                            code=ErrorCode.VALIDATION_ERROR,
                            detail="One or more degree scopes are invalid.",
                            errors=[
                                ProblemFieldError(
                                    field="degree_ids",
                                    message="Select active degrees only.",
                                )
                            ],
                        )
            elif degree_ids:
                raise ProblemException(
                    status_code=422,
                    code=ErrorCode.VALIDATION_ERROR,
                    detail=f"{role.value} is a global role and cannot carry degree scopes.",
                    errors=[
                        ProblemFieldError(
                            field="degree_ids",
                            message="Remove degree scopes for a global role.",
                        )
                    ],
                )
        return {role: set(degree_ids) for role, degree_ids in grants.items()}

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
            user_ids = [user.id for user in users]
            role_map = repository.roles_for_users(db_session, user_ids)
            scopes_map = repository.scopes_for_users(db_session, user_ids)
            return UserList(
                items=[
                    user_read(
                        user,
                        role_map.get(user.id, set()),
                        scopes_map.get(user.id, {}),
                        mfa_required=mfa_required_for_roles(
                            role_map.get(user.id, set()),
                            account_mfa_required=user.mfa_required,
                        ),
                        student_degree=_student_degree(db_session, user),
                    )
                    for user in users
                ],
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
            scopes = repository.scopes_for_user(db_session, user.id)
            return user_read(
                user,
                roles,
                scopes,
                mfa_required=mfa_required_for_roles(
                    roles,
                    account_mfa_required=user.mfa_required,
                ),
                student_degree=_student_degree(db_session, user),
            )

    def create_user(
        self,
        actor: Actor,
        *,
        login_id: str,
        first_name: str,
        last_name: str,
        email: str,
        id_card_number: str | None,
        context: RequestContext,
    ) -> UserCreateResponse:
        _require_permission(actor, Permission.USERS_MANAGE)
        normalized_login, clean_first, clean_last, normalized_email = self._validate_identity(
            login_id=login_id,
            first_name=first_name,
            last_name=last_name,
            email=email,
        )
        with self.database.write_session() as db_session:
            if repository.get_user_by_login_id(db_session, normalized_login) is not None:
                raise _conflict("An account with this user ID already exists.")
            if repository.get_user_by_email(db_session, normalized_email) is not None:
                raise _conflict("An account with this email address already exists.")
            person = people_repository.get_person_by_email(db_session, normalized_email)
            if person is None:
                person = Person(
                    first_name=clean_first,
                    last_name=clean_last,
                    email=normalized_email,
                    id_card_number=id_card_number.strip() if id_card_number else None,
                )
                db_session.add(person)
                db_session.flush()
            else:
                if person.external_person is not None:
                    raise _conflict(
                        "An External-only person cannot receive an account; "
                        "create a new internal person instead."
                    )
                person.first_name = clean_first
                person.last_name = clean_last
                if id_card_number:
                    person.id_card_number = id_card_number.strip()
                person.updated_at = utc_now()
            if person.staff is None:
                db_session.add(
                    Staff(
                        person_id=person.id,
                        status=RecordStatus.ACTIVE.value,
                    )
                )
                db_session.flush()
            user = User(
                person_id=person.id,
                login_id=normalized_login,
                status=UserStatus.PENDING_FIRST_LOGIN.value,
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
                    "login_id": user.login_id,
                    "person_id": person.id,
                    "email": person.email,
                    "first_name": person.first_name,
                    "last_name": person.last_name,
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
            roles = repository.roles_for_user(db_session, user.id)
            scopes = repository.scopes_for_user(db_session, user.id)
            return UserCreateResponse(
                user=user_read(
                    user,
                    roles,
                    scopes,
                    mfa_required=mfa_required_for_roles(
                        roles,
                        account_mfa_required=user.mfa_required,
                    ),
                    student_degree=_student_degree(db_session, user),
                ),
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
            user, _, _ = self._target(db_session, actor=actor, user_id=user_id)
            if purpose is TokenPurpose.ACTIVATION:
                if user.status != UserStatus.PENDING_FIRST_LOGIN.value:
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
        first_name: str | None,
        last_name: str | None,
        email: str | None,
        id_card_number: str | None,
        status: UserStatus | None,
        version: int,
        context: RequestContext,
    ) -> UserRead:
        _require_permission(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            user, roles, scopes = self._target(db_session, actor=actor, user_id=user_id)
            if user.version != version:
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.STALE_VERSION,
                    detail="This account changed since it was loaded. Refresh and try again.",
                )
            if status is UserStatus.PENDING_FIRST_LOGIN:
                raise _conflict("Accounts cannot be moved back to pending activation.")
            if status is UserStatus.ACTIVE and user.status == UserStatus.PENDING_FIRST_LOGIN.value:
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

            person = user.person
            before = {
                "first_name": person.first_name,
                "last_name": person.last_name,
                "email": person.email,
                "id_card_number": person.id_card_number,
                "status": user.status,
                "version": user.version,
            }
            if email is not None:
                normalized_email = repository.normalize_email(email)
                existing = repository.get_user_by_email(db_session, normalized_email)
                if existing is not None and existing.id != user.id:
                    raise _conflict("An account with this email address already exists.")
                person.email = normalized_email
            if first_name is not None:
                clean_first = " ".join(first_name.split())
                if not clean_first:
                    raise ProblemException(
                        status_code=422,
                        code=ErrorCode.VALIDATION_ERROR,
                        detail="First name is required.",
                        errors=[
                            ProblemFieldError(field="first_name", message="Enter a first name.")
                        ],
                    )
                person.first_name = clean_first
            if last_name is not None:
                clean_last = " ".join(last_name.split())
                if not clean_last:
                    raise ProblemException(
                        status_code=422,
                        code=ErrorCode.VALIDATION_ERROR,
                        detail="Surname is required.",
                        errors=[ProblemFieldError(field="last_name", message="Enter a surname.")],
                    )
                person.last_name = clean_last
            if id_card_number is not None:
                person.id_card_number = id_card_number.strip() or None
            if status is not None and status.value != user.status:
                was_disabled = user.status == UserStatus.DISABLED.value
                user.status = status.value
                if status is UserStatus.DISABLED:
                    repository.revoke_user_sessions(db_session, user_id=user.id)
                elif status is UserStatus.ACTIVE and was_disabled:
                    user.failed_login_count = 0
                    user.locked_until = None
            person.updated_at = utc_now()
            user.updated_at = utc_now()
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
                    "first_name": person.first_name,
                    "last_name": person.last_name,
                    "email": person.email,
                    "id_card_number": person.id_card_number,
                    "status": user.status,
                    "version": user.version,
                },
            )
            return user_read(
                user,
                roles,
                scopes,
                mfa_required=mfa_required_for_roles(
                    roles,
                    account_mfa_required=user.mfa_required,
                ),
                student_degree=_student_degree(db_session, user),
            )

    def replace_roles(
        self,
        actor: Actor,
        *,
        user_id: str,
        grants: dict[Role, set[str]],
        version: int,
        context: RequestContext,
    ) -> UserRead:
        _require_permission(actor, Permission.ROLES_MANAGE)
        with self.database.write_session() as db_session:
            user, current_roles, current_scopes = self._target(
                db_session, actor=actor, user_id=user_id
            )
            if user.version != version:
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.STALE_VERSION,
                    detail="This account changed since it was loaded. Refresh and try again.",
                )
            validated = self._validate_grants(
                db_session,
                actor=actor,
                user=user,
                grants=grants,
            )
            if (
                user.status == UserStatus.ACTIVE.value
                and Role.SUPERUSER in current_roles
                and Role.SUPERUSER not in validated
                and repository.active_superuser_count(db_session, exclude_user_id=user.id) == 0
            ):
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.LAST_SUPERUSER,
                    detail="The last active superuser must keep the superuser role.",
                )
            before = {
                "roles": sorted(role.value for role in current_roles),
                "scopes": {role.value: sorted(values) for role, values in current_scopes.items()},
                "mfa_enabled": user.mfa_enabled,
                "mfa_required": user.mfa_required,
            }
            repository.set_roles(
                db_session,
                user_id=user.id,
                grants=validated,
                actor_user_id=actor.user_id,
            )
            after_roles = repository.roles_for_user(db_session, user.id)
            after_scopes = repository.scopes_for_user(db_session, user.id)
            if mfa_required_for_roles(
                after_roles,
                account_mfa_required=user.mfa_required,
            ):
                user.mfa_required = True
            if not mfa_eligible_for_roles(after_roles):
                # Student-only accounts never use MFA. Clear TOTP when a role
                # change moves an account out of the MFA-eligible set.
                user.mfa_required = False
                if user.mfa_enabled:
                    user.mfa_enabled = False
                    user.mfa_secret_encrypted = None
                    user.mfa_confirmed_at = None
                    repository.revoke_user_sessions(db_session, user_id=user.id)
            elif user.mfa_enabled and not user.mfa_required:
                # Preserve an existing enrolment when an account changes from a
                # mandatory role to an optional Staff/Teacher role.
                user.mfa_required = True
            elif (
                mfa_required_for_roles(after_roles, account_mfa_required=user.mfa_required)
                and not user.mfa_enabled
            ):
                # The account requires MFA but has not enrolled; force a new
                # sign-in into the setup flow.
                repository.revoke_user_sessions(db_session, user_id=user.id)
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
                after={
                    "roles": sorted(role.value for role in after_roles),
                    "scopes": {role.value: sorted(values) for role, values in after_scopes.items()},
                    "mfa_enabled": user.mfa_enabled,
                    "mfa_required": user.mfa_required,
                },
            )
            return user_read(
                user,
                after_roles,
                after_scopes,
                mfa_required=mfa_required_for_roles(
                    after_roles,
                    account_mfa_required=user.mfa_required,
                ),
                student_degree=_student_degree(db_session, user),
            )

    def reset_mfa(self, actor: Actor, *, user_id: str, context: RequestContext) -> UserRead:
        """Remove a user's MFA and revoke their sessions for re-enrolment."""

        _require_permission(actor, Permission.MFA_POLICY_MANAGE)
        with self.database.write_session() as db_session:
            user, roles, scopes = self._target(db_session, actor=actor, user_id=user_id)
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
            return user_read(
                user,
                roles,
                scopes,
                mfa_required=mfa_required_for_roles(
                    roles,
                    account_mfa_required=user.mfa_required,
                ),
                student_degree=_student_degree(db_session, user),
            )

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
                    requires_scope=role is Role.DEGREE_COORDINATOR,
                )
                for role in sorted(OPTIONAL_ROLES, key=lambda value: value.value)
            ]
        )
