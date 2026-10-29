"""Person-centric administration service."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, selectinload

from backend.config import Settings
from backend.modules.audit.service import record_audit
from backend.modules.directory.schemas import (
    AccessDisableRequest,
    AccessEnableRequest,
    AccountAccessState,
    DirectoryAccountRead,
    DirectoryExternalRead,
    DirectoryPersonList,
    DirectoryPersonRead,
    DirectoryStudentRead,
    DirectoryTeacherRead,
    DisabledReason,
    PersonCreateRequest,
    PersonRelationship,
    PersonUpdateRequest,
    TemporaryPasswordResponse,
)
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.models import TokenPurpose, User, UserStatus
from backend.modules.identity.passwords import hash_password
from backend.modules.identity.provisioning import (
    account_state,
    generate_temporary_password,
    issue_password_reset_token,
    provision_person_account,
)
from backend.modules.identity.roles import (
    Permission,
    Role,
    can_manage_user,
    grantable_roles,
    mfa_required_for_roles,
)
from backend.modules.identity.schemas import RoleGrant
from backend.modules.identity.service import Actor, RequestContext
from backend.modules.people import repository as people_repository
from backend.modules.people.models import ExternalPerson, Person, Student, Teacher
from backend.modules.reference import repository as reference_repository
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException, ProblemFieldError
from backend.shared.domain import RecordStatus
from backend.shared.time import utc_now

_ERROR_STATUS = 403
_FIRST_LOGIN_PENDING = AccountAccessState.FIRST_LOGIN_PENDING
_DISABLED = AccountAccessState.DISABLED
_PASSWORD_CHANGE_REQUIRED = AccountAccessState.PASSWORD_CHANGE_REQUIRED


def _forbidden(
    detail: str = "You do not have permission to perform this action.",
) -> ProblemException:
    return ProblemException(status_code=_ERROR_STATUS, code=ErrorCode.NOT_AUTHORIZED, detail=detail)


def _not_found() -> ProblemException:
    return ProblemException(
        status_code=404,
        code=ErrorCode.NOT_FOUND,
        detail="The person does not exist.",
    )


def _conflict(detail: str) -> ProblemException:
    return ProblemException(status_code=409, code=ErrorCode.CONFLICT, detail=detail)


def _validation(field: str, message: str) -> ProblemException:
    return ProblemException(
        status_code=422,
        code=ErrorCode.VALIDATION_ERROR,
        detail="One or more directory fields are invalid.",
        errors=[ProblemFieldError(field=field, message=message)],
    )


def _stale() -> ProblemException:
    return ProblemException(
        status_code=409,
        code=ErrorCode.STALE_VERSION,
        detail="This person changed since it was loaded. Refresh and try again.",
    )


def _normalize_grants(grants: list[RoleGrant]) -> dict[Role, set[str]]:
    grouped: dict[Role, set[str]] = {}
    for grant in grants:
        grouped.setdefault(grant.role, set()).update(grant.degree_ids)
    return grouped


class DirectoryService:
    """Read and command side of the person-centric administration model."""

    def __init__(self, database: Database, settings: Settings) -> None:
        self.database = database
        self.settings = settings

    def _require(self, actor: Actor, permission: Permission) -> None:
        if not actor.has(permission):
            raise _forbidden()

    def _require_superuser(self, actor: Actor) -> None:
        if not actor.is_superuser:
            raise _forbidden("Only a superuser can perform this action.")

    def _policy_required(self, db_session: Session) -> bool:
        policy = identity_repository.get_mfa_policy(db_session)
        return bool(policy and policy.required)

    def _account_read(
        self,
        *,
        user: User,
        roles: set[Role],
        scopes: Mapping[Role, frozenset[str]],
        policy_required: bool,
    ) -> DirectoryAccountRead:
        ordered_roles = sorted(roles, key=lambda role: role.value)
        state = account_state(user)
        try:
            reason = DisabledReason(user.disabled_reason) if user.disabled_reason else None
        except ValueError:
            reason = None
        return DirectoryAccountRead(
            user_id=user.id,
            login_id=user.login_id,
            state=AccountAccessState(state),
            roles=ordered_roles,
            role_grants=[
                RoleGrant(
                    role=role,
                    degree_ids=sorted(scopes.get(role, frozenset())),
                )
                for role in ordered_roles
            ],
            mfa_enabled=user.mfa_enabled,
            mfa_required=mfa_required_for_roles(
                roles,
                clerks_required=policy_required,
            ),
            disabled_reason=reason,
            disabled_at=user.disabled_at,
            access_expires_at=user.access_expires_at,
            last_login_at=user.last_login_at,
            version=user.version,
        )

    def _person_read(
        self,
        person: Person,
        *,
        roles: set[Role],
        scopes: Mapping[Role, frozenset[str]],
        area_ids: list[str],
        degree_ids: list[str],
        policy_required: bool,
        access_visible: bool,
    ) -> DirectoryPersonRead:
        account = None
        if access_visible and person.account is not None:
            account = self._account_read(
                user=person.account,
                roles=roles,
                scopes=scopes,
                policy_required=policy_required,
            )
        teacher = None
        if person.teacher is not None:
            teacher = DirectoryTeacherRead(
                id=person.teacher.id,
                full_time=person.teacher.full_time,
                area_ids=area_ids,
                degree_ids=degree_ids,
                status=RecordStatus(person.teacher.status),
                version=person.teacher.version,
            )
        student = None
        if person.student is not None:
            student = DirectoryStudentRead(
                id=person.student.id,
                registrar_user_id=person.student.registrar_user_id,
                degree_id=person.student.degree_id,
                status=RecordStatus(person.student.status),
                version=person.student.version,
            )
        external = None
        if person.external_person is not None:
            external = DirectoryExternalRead(
                id=person.external_person.id,
                organisation=person.external_person.organisation,
                notes=person.external_person.notes,
                status=RecordStatus(person.external_person.status),
                version=person.external_person.version,
            )
        return DirectoryPersonRead(
            id=person.id,
            first_name=person.first_name,
            last_name=person.last_name,
            display_name=person.display_name,
            email=person.email,
            id_card_number=person.id_card_number,
            version=person.version,
            access_visible=access_visible,
            teacher=teacher,
            student=student,
            external=external,
            account=account,
        )

    @staticmethod
    def _base_statement() -> Any:
        return select(Person).options(
            selectinload(Person.account),
            selectinload(Person.teacher),
            selectinload(Person.student),
            selectinload(Person.external_person),
        )

    def _list_conditions(
        self,
        *,
        search: str | None,
        relationship: PersonRelationship | None,
        state: AccountAccessState | None,
    ) -> list[Any]:
        conditions: list[Any] = []
        if search and search.strip():
            term = search.strip()
            conditions.append(
                or_(
                    Person.first_name.contains(term, autoescape=True),
                    Person.last_name.contains(term, autoescape=True),
                    Person.email.contains(term, autoescape=True),
                    Person.account.has(User.login_id.contains(term, autoescape=True)),
                    Person.student.has(Student.registrar_user_id.contains(term, autoescape=True)),
                )
            )
        if relationship is PersonRelationship.TEACHER:
            conditions.append(Person.teacher.has())
        elif relationship is PersonRelationship.STUDENT:
            conditions.append(Person.student.has())
        elif relationship is PersonRelationship.EXTERNAL:
            conditions.append(Person.external_person.has())
        elif relationship is PersonRelationship.STAFF:
            conditions.extend(
                [
                    ~Person.teacher.has(),
                    ~Person.student.has(),
                    ~Person.external_person.has(),
                    Person.account.has(),
                ]
            )
        if state is not None:
            if state is AccountAccessState.NO_ACCOUNT:
                conditions.append(~Person.account.has())
            elif state is AccountAccessState.DISABLED:
                conditions.append(Person.account.has(User.status == UserStatus.DISABLED.value))
            elif state is AccountAccessState.FIRST_LOGIN_PENDING:
                conditions.append(
                    Person.account.has(
                        or_(
                            User.status == UserStatus.PENDING_ACTIVATION.value,
                            User.password_hash.is_(None),
                        )
                    )
                )
            elif state is AccountAccessState.PASSWORD_CHANGE_REQUIRED:
                conditions.append(Person.account.has(User.must_change_password.is_(True)))
            elif state is AccountAccessState.ACTIVE:
                conditions.append(
                    Person.account.has(
                        and_(
                            User.status == UserStatus.ACTIVE.value,
                            User.password_hash.is_not(None),
                            User.must_change_password.is_(False),
                        )
                    )
                )
        return conditions

    def list_people(
        self,
        actor: Actor,
        *,
        search: str | None,
        relationship: PersonRelationship | None,
        state: AccountAccessState | None,
        limit: int,
        offset: int,
    ) -> DirectoryPersonList:
        self._require(actor, Permission.PEOPLE_READ)
        access_visible = actor.has(Permission.USERS_READ)
        with self.database.read_session() as db_session:
            conditions = self._list_conditions(
                search=search,
                relationship=relationship,
                state=state,
            )
            count_statement = select(func.count()).select_from(Person)
            statement = self._base_statement()
            if conditions:
                count_statement = count_statement.where(*conditions)
                statement = statement.where(*conditions)
            total = int(db_session.scalar(count_statement) or 0)
            people = list(
                db_session.scalars(
                    statement.order_by(Person.last_name, Person.first_name, Person.email, Person.id)
                    .limit(limit)
                    .offset(offset)
                ).all()
            )
            user_ids = [person.account.id for person in people if person.account is not None]
            role_map = identity_repository.roles_for_users(db_session, user_ids)
            scopes_map = identity_repository.scopes_for_users(db_session, user_ids)
            teacher_ids = [person.teacher.id for person in people if person.teacher is not None]
            area_map = people_repository.area_ids_for_teachers(db_session, teacher_ids)
            degree_map = people_repository.degree_ids_for_teachers(db_session, teacher_ids)
            policy_required = self._policy_required(db_session)
            items = [
                self._person_read(
                    person,
                    roles=role_map.get(person.account.id, set()) if person.account else set(),
                    scopes=scopes_map.get(person.account.id, {}) if person.account else {},
                    area_ids=area_map.get(person.teacher.id, []) if person.teacher else [],
                    degree_ids=degree_map.get(person.teacher.id, []) if person.teacher else [],
                    policy_required=policy_required,
                    access_visible=access_visible,
                )
                for person in people
            ]
            return DirectoryPersonList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_person(self, actor: Actor, person_id: str) -> DirectoryPersonRead:
        self._require(actor, Permission.PEOPLE_READ)
        access_visible = actor.has(Permission.USERS_READ)
        with self.database.read_session() as db_session:
            person = db_session.scalar(self._base_statement().where(Person.id == person_id))
            if person is None:
                raise _not_found()
            roles = (
                identity_repository.roles_for_user(db_session, person.account.id)
                if person.account is not None
                else set()
            )
            scopes = (
                identity_repository.scopes_for_user(db_session, person.account.id)
                if person.account is not None
                else {}
            )
            area_ids: list[str] = []
            degree_ids: list[str] = []
            if person.teacher is not None:
                area_ids = people_repository.area_ids_for_teachers(
                    db_session, [person.teacher.id]
                ).get(person.teacher.id, [])
                degree_ids = people_repository.degree_ids_for_teachers(
                    db_session, [person.teacher.id]
                ).get(person.teacher.id, [])
            return self._person_read(
                person,
                roles=roles,
                scopes=scopes,
                area_ids=area_ids,
                degree_ids=degree_ids,
                policy_required=self._policy_required(db_session),
                access_visible=access_visible,
            )

    def _validate_identity(
        self,
        *,
        first_name: str,
        last_name: str,
        email: str | None,
        id_card_number: str | None,
    ) -> tuple[str, str, str | None, str | None]:
        clean_first = " ".join(first_name.split())
        clean_last = " ".join(last_name.split())
        if not clean_first or not clean_last:
            raise _validation("name", "First name and surname are required.")
        normalized_email = identity_repository.normalize_email(email) if email is not None else None
        return clean_first, clean_last, normalized_email, (id_card_number or None)

    def _validate_grants(
        self,
        db_session: Session,
        *,
        actor: Actor,
        grants: Mapping[Role, set[str]],
        relationship: PersonRelationship,
    ) -> None:
        grantable = grantable_roles(actor.roles)
        if not set(grants) <= grantable:
            raise _forbidden("You cannot grant one or more of the selected roles.")
        academic_roles = {Role.VICEDEAN, Role.DEGREE_COORDINATOR, Role.TEACHER, Role.STUDENT}
        if relationship is PersonRelationship.STAFF and set(grants) & academic_roles:
            raise _validation(
                "access_roles",
                "A staff-only person cannot receive an academic workspace or responsibility.",
            )
        if relationship is PersonRelationship.STUDENT and set(grants) - {Role.STUDENT}:
            raise _validation(
                "access_roles",
                "A student account can only have the Student portal workspace.",
            )
        if relationship is PersonRelationship.TEACHER and Role.STUDENT in grants:
            raise _validation(
                "access_roles",
                "A teacher account cannot use the Student portal workspace.",
            )
        for role, degree_ids in grants.items():
            if role is Role.DEGREE_COORDINATOR:
                if not degree_ids:
                    raise _validation(
                        "degree_ids",
                        "A degree coordinator requires at least one degree scope.",
                    )
                for degree_id in degree_ids:
                    degree = reference_repository.get_degree(db_session, degree_id)
                    if degree is None or degree.status != RecordStatus.ACTIVE.value:
                        raise _validation("degree_ids", "Select active degrees only.")
            elif degree_ids:
                raise _validation(
                    "degree_ids",
                    f"{role.value} is a global role and cannot carry degree scopes.",
                )
        if relationship is not PersonRelationship.TEACHER and (
            Role.VICEDEAN in grants or Role.DEGREE_COORDINATOR in grants
        ):
            raise _validation(
                "access_roles",
                "Vice-dean and degree coordinator responsibilities require a Teacher relationship.",
            )

    def create_person(
        self,
        actor: Actor,
        payload: PersonCreateRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        if payload.relationship is not PersonRelationship.EXTERNAL:
            self._require(actor, Permission.USERS_MANAGE)
        first_name, last_name, email, id_card = self._validate_identity(
            first_name=payload.first_name,
            last_name=payload.last_name,
            email=str(payload.email) if payload.email is not None else None,
            id_card_number=payload.id_card_number,
        )
        requested_grants = _normalize_grants(payload.access_roles)
        with self.database.write_session() as db_session:
            if (
                email is not None
                and people_repository.get_person_by_email(db_session, email) is not None
            ):
                raise _conflict("A person with this email address already exists.")
            self._validate_grants(
                db_session,
                actor=actor,
                grants=requested_grants,
                relationship=payload.relationship,
            )
            person = Person(
                first_name=first_name,
                last_name=last_name,
                email=email,
                id_card_number=id_card,
            )
            db_session.add(person)
            db_session.flush()
            record_audit(
                db_session,
                action="person.created",
                entity_type="person",
                entity_id=person.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "email": person.email,
                    "first_name": person.first_name,
                    "last_name": person.last_name,
                },
            )
            grants = dict(requested_grants)
            if payload.relationship is PersonRelationship.TEACHER:
                assert payload.teacher is not None
                area_ids = self._validate_areas(db_session, payload.teacher.area_ids)
                degree_ids = self._validate_degrees(db_session, payload.teacher.degree_ids)
                teacher = Teacher(
                    person_id=person.id,
                    full_time=payload.teacher.full_time,
                    status=payload.teacher.status.value,
                )
                db_session.add(teacher)
                db_session.flush()
                people_repository.set_teacher_areas(
                    db_session,
                    teacher_id=teacher.id,
                    area_ids=area_ids,
                )
                people_repository.set_teacher_degrees(
                    db_session,
                    teacher_id=teacher.id,
                    degree_ids=degree_ids,
                )
                grants[Role.TEACHER] = set()
                record_audit(
                    db_session,
                    action="people.teacher.created",
                    entity_type="teacher",
                    entity_id=teacher.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            elif payload.relationship is PersonRelationship.STUDENT:
                assert payload.student is not None
                degree = reference_repository.get_degree(db_session, payload.student.degree_id)
                if degree is None or degree.status != RecordStatus.ACTIVE.value:
                    raise _validation("degree_id", "Select an active degree.")
                registrar = payload.student.registrar_user_id.strip()
                if not registrar:
                    raise _validation("registrar_user_id", "Registrar user ID is required.")
                if people_repository.get_student_by_registrar_user_id(db_session, registrar):
                    raise _conflict("A student with this registrar user ID already exists.")
                student = Student(
                    person_id=person.id,
                    registrar_user_id=registrar,
                    degree_id=payload.student.degree_id,
                    status=payload.student.status.value,
                )
                db_session.add(student)
                db_session.flush()
                grants[Role.STUDENT] = set()
                record_audit(
                    db_session,
                    action="people.student.created",
                    entity_type="student",
                    entity_id=student.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            elif payload.relationship is PersonRelationship.EXTERNAL:
                assert payload.external is not None
                external = ExternalPerson(
                    person_id=person.id,
                    organisation=payload.external.organisation,
                    notes=payload.external.notes,
                    status=payload.external.status.value,
                )
                db_session.add(external)
                db_session.flush()
                record_audit(
                    db_session,
                    action="people.external_person.created",
                    entity_type="external_person",
                    entity_id=external.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            if payload.relationship is not PersonRelationship.EXTERNAL:
                if not grants:
                    raise _validation(
                        "access_roles",
                        "At least one access workspace or responsibility is required.",
                    )
                try:
                    provision_person_account(
                        db_session,
                        person=person,
                        settings=self.settings,
                        grants=grants,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        preferred_login_id=payload.login_id,
                    )
                except ValueError as exc:
                    raise _conflict(str(exc)) from exc
            person_id = person.id
        return self.get_person(actor, person_id)

    def update_person(
        self,
        actor: Actor,
        *,
        person_id: str,
        payload: PersonUpdateRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        with self.database.write_session() as db_session:
            person = db_session.get(Person, person_id)
            if person is None:
                raise _not_found()
            if person.account is not None:
                roles = identity_repository.roles_for_user(db_session, person.account.id)
                if not can_manage_user(actor.roles, roles):
                    raise _forbidden("You cannot change this person's account identity.")
            if person.version != payload.version:
                raise _stale()
            email_changed = False
            if payload.email is not None:
                email = identity_repository.normalize_email(str(payload.email))
                existing = people_repository.get_person_by_email(db_session, email)
                if existing is not None and existing.id != person.id:
                    raise _conflict("A person with this email address already exists.")
                email_changed = person.email != email
                person.email = email
            if payload.first_name is not None:
                clean = " ".join(payload.first_name.split())
                if not clean:
                    raise _validation("first_name", "First name is required.")
                person.first_name = clean
            if payload.last_name is not None:
                clean = " ".join(payload.last_name.split())
                if not clean:
                    raise _validation("last_name", "Surname is required.")
                person.last_name = clean
            if payload.id_card_number is not None:
                person.id_card_number = payload.id_card_number.strip() or None
            person.updated_at = utc_now()
            if email_changed and person.account is not None:
                identity_repository.expire_unused_tokens(
                    db_session,
                    user_id=person.account.id,
                    purpose=TokenPurpose.PASSWORD_RESET.value,
                )
            db_session.flush()
            record_audit(
                db_session,
                action="person.updated",
                entity_type="person",
                entity_id=person.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
        return self.get_person(actor, person_id)

    def _target(self, db_session: Session, person_id: str) -> tuple[Person, User]:
        person = db_session.scalar(self._base_statement().where(Person.id == person_id))
        if person is None:
            raise _not_found()
        if person.account is None:
            raise _conflict("This person has no account.")
        return person, person.account

    def _validate_access_manager(
        self,
        actor: Actor,
        db_session: Session,
        user: User,
    ) -> None:
        roles = identity_repository.roles_for_user(db_session, user.id)
        if not can_manage_user(actor.roles, roles):
            raise _forbidden("You cannot manage access for this account.")

    def disable_access(
        self,
        actor: Actor,
        *,
        person_id: str,
        payload: AccessDisableRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            person, user = self._target(db_session, person_id)
            self._validate_access_manager(actor, db_session, user)
            if user.version != payload.version:
                raise _stale()
            user.status = UserStatus.DISABLED.value
            user.disabled_reason = payload.reason.value
            user.disabled_at = utc_now()
            user.updated_at = utc_now()
            identity_repository.revoke_user_sessions(db_session, user_id=user.id)
            db_session.flush()
            record_audit(
                db_session,
                action="user.access_disabled",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"reason": payload.reason.value},
            )
        return self.get_person(actor, person_id)

    def enable_access(
        self,
        actor: Actor,
        *,
        person_id: str,
        payload: AccessEnableRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            person, user = self._target(db_session, person_id)
            self._validate_access_manager(actor, db_session, user)
            if user.version != payload.version:
                raise _stale()
            user.status = UserStatus.PENDING_ACTIVATION.value
            user.password_hash = None
            user.password_updated_at = None
            user.must_change_password = False
            user.disabled_reason = None
            user.disabled_at = None
            user.access_expires_at = None
            user.updated_at = utc_now()
            identity_repository.revoke_user_sessions(db_session, user_id=user.id)
            issue_password_reset_token(
                db_session,
                settings=self.settings,
                user=user,
                request_id=context.request_id,
                first_login=True,
            )
            db_session.flush()
            record_audit(
                db_session,
                action="user.access_enabled",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
        return self.get_person(actor, person_id)

    def resend_first_login(
        self,
        actor: Actor,
        *,
        person_id: str,
        context: RequestContext,
    ) -> None:
        self._require(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            person, user = self._target(db_session, person_id)
            self._validate_access_manager(actor, db_session, user)
            if user.status == UserStatus.DISABLED.value:
                raise _conflict("A disabled account cannot receive first-login instructions.")
            issue_password_reset_token(
                db_session,
                settings=self.settings,
                user=user,
                request_id=context.request_id,
                first_login=(
                    user.status == UserStatus.PENDING_ACTIVATION.value or not user.password_hash
                ),
            )
            record_audit(
                db_session,
                action="user.first_login_email_queued",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )

    def force_temporary_password(
        self,
        actor: Actor,
        *,
        person_id: str,
        context: RequestContext,
    ) -> TemporaryPasswordResponse:
        self._require_superuser(actor)
        temporary = generate_temporary_password()
        with self.database.write_session() as db_session:
            person, user = self._target(db_session, person_id)
            user.password_hash = hash_password(temporary)
            user.password_updated_at = utc_now()
            user.must_change_password = True
            user.status = UserStatus.ACTIVE.value
            user.disabled_reason = None
            user.disabled_at = None
            user.updated_at = utc_now()
            identity_repository.revoke_user_sessions(db_session, user_id=user.id)
            db_session.flush()
            record_audit(
                db_session,
                action="user.temporary_password_forced",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
        return TemporaryPasswordResponse(temporary_password=temporary)

    @staticmethod
    def _validate_areas(db_session: Session, area_ids: list[str]) -> list[str]:
        unique = sorted(set(area_ids))
        for area_id in unique:
            area = reference_repository.get_knowledge_area(db_session, area_id)
            if area is None or area.status != RecordStatus.ACTIVE.value:
                raise _validation("area_ids", "Select active knowledge areas only.")
        return unique

    @staticmethod
    def _validate_degrees(db_session: Session, degree_ids: list[str]) -> list[str]:
        unique = sorted(set(degree_ids))
        for degree_id in unique:
            degree = reference_repository.get_degree(db_session, degree_id)
            if degree is None or degree.status != RecordStatus.ACTIVE.value:
                raise _validation("degree_ids", "Select active degrees only.")
        return unique
