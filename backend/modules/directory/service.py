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
    DirectoryProfileRead,
    DirectoryStaffRead,
    DirectoryStudentRead,
    DirectoryTeacherRead,
    DisabledReason,
    MfaRequirementRequest,
    PersonCreateRequest,
    PersonRelationship,
    PersonRoleReplaceRequest,
    PersonUpdateRequest,
    ProfileAddRequest,
    ProfileStatusRequest,
    StaffProfileInput,
    StaffProfileUpdate,
    TemporaryPasswordResponse,
)
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.models import TokenPurpose, User, UserStatus
from backend.modules.identity.passwords import hash_password
from backend.modules.identity.provisioning import (
    account_state,
    generate_temporary_password,
    issue_password_reset_token,
    provision_person_account,
)
from backend.modules.identity.roles import (
    MFA_MANDATORY_ROLES,
    OPTIONAL_ROLES,
    ROLE_PROFILE_TYPE,
    Permission,
    Role,
    can_manage_user,
    grantable_roles,
    mfa_eligible_for_roles,
    mfa_required_for_roles,
)
from backend.modules.identity.schemas import RoleGrant
from backend.modules.identity.service import clear_mfa_if_ineligible
from backend.modules.people import repository as people_repository
from backend.modules.people.models import ExternalPerson, Person, Staff, Student, Teacher
from backend.modules.people.topic_access import ensure_student_topic_request_access
from backend.modules.reference import repository as reference_repository
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException
from backend.platform.problems import (
    conflict as _conflict,
)
from backend.platform.problems import (
    forbidden as _forbidden,
)
from backend.platform.problems import (
    validation,
)
from backend.shared.domain import RecordStatus
from backend.shared.time import utc_now

_FIRST_LOGIN_PENDING = AccountAccessState.FIRST_LOGIN_PENDING
_DISABLED = AccountAccessState.DISABLED
_PASSWORD_CHANGE_REQUIRED = AccountAccessState.PASSWORD_CHANGE_REQUIRED


def _not_found() -> ProblemException:
    return ProblemException(
        status_code=404,
        code=ErrorCode.NOT_FOUND,
        detail="The person does not exist.",
    )


def _validation(field: str, message: str) -> ProblemException:
    return validation(
        field,
        message,
        detail="One or more directory fields are invalid.",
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


def _grants_json(grants: Mapping[Role, frozenset[str]]) -> list[dict[str, Any]]:
    return [
        {"role": role.value, "degree_ids": sorted(scopes)}
        for role, scopes in sorted(grants.items(), key=lambda item: item[0].value)
    ]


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

    def _account_read(
        self,
        *,
        user: User,
        roles: set[Role],
        scopes: Mapping[Role, frozenset[str]],
        active_superuser_ids: set[str],
    ) -> DirectoryAccountRead:
        ordered_roles = sorted(roles, key=lambda role: role.value)
        state = account_state(user)
        try:
            reason = DisabledReason(user.disabled_reason) if user.disabled_reason else None
        except ValueError:
            reason = None
        is_last_active_superuser = (
            user.status == UserStatus.ACTIVE.value
            and Role.SUPERUSER in roles
            and not (active_superuser_ids - {user.id})
        )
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
                account_mfa_required=user.mfa_required,
            ),
            disabled_reason=reason,
            disabled_at=user.disabled_at,
            access_expires_at=user.access_expires_at,
            last_login_at=user.last_login_at,
            is_last_active_superuser=is_last_active_superuser,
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
        access_visible: bool,
        active_superuser_ids: set[str],
    ) -> DirectoryPersonRead:
        account = None
        if access_visible and person.account is not None:
            account = self._account_read(
                user=person.account,
                roles=roles,
                scopes=scopes,
                active_superuser_ids=active_superuser_ids,
            )
        staff = None
        profiles: list[DirectoryProfileRead] = []
        if person.staff is not None:
            staff = DirectoryStaffRead(
                id=person.staff.id,
                position=person.staff.position,
                organisational_unit=person.staff.organisational_unit,
                employee_id=person.staff.employee_id,
                status=RecordStatus(person.staff.status),
                version=person.staff.version,
            )
            profiles.append(
                DirectoryProfileRead(
                    kind=PersonRelationship.STAFF,
                    status=RecordStatus(person.staff.status),
                    version=person.staff.version,
                )
            )
        teacher = None
        if person.teacher is not None:
            teacher = DirectoryTeacherRead(
                id=person.teacher.id,
                department=person.teacher.department,
                employee_id=person.teacher.employee_id,
                full_time=person.teacher.full_time,
                area_ids=area_ids,
                degree_ids=degree_ids,
                status=RecordStatus(person.teacher.status),
                version=person.teacher.version,
            )
            profiles.append(
                DirectoryProfileRead(
                    kind=PersonRelationship.TEACHER,
                    status=RecordStatus(person.teacher.status),
                    version=person.teacher.version,
                )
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
            profiles.append(
                DirectoryProfileRead(
                    kind=PersonRelationship.STUDENT,
                    status=RecordStatus(person.student.status),
                    version=person.student.version,
                )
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
            profiles.append(
                DirectoryProfileRead(
                    kind=PersonRelationship.EXTERNAL,
                    status=RecordStatus(person.external_person.status),
                    version=person.external_person.version,
                )
            )
        return DirectoryPersonRead(
            id=person.id,
            first_name=person.first_name,
            last_name=person.last_name,
            display_name=person.display_name,
            short_name=person.short_name,
            email=person.email,
            id_card_number=person.id_card_number,
            version=person.version,
            access_visible=access_visible,
            profiles=profiles,
            staff=staff,
            teacher=teacher,
            student=student,
            external=external,
            effective_roles=sorted(roles, key=lambda role: role.value),
            account=account,
        )

    @staticmethod
    def _base_statement() -> Any:
        return select(Person).options(
            selectinload(Person.account),
            selectinload(Person.staff),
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
            conditions.append(Person.staff.has())
        if state is not None:
            if state is AccountAccessState.NO_ACCOUNT:
                conditions.append(~Person.account.has())
            elif state is AccountAccessState.DISABLED:
                conditions.append(Person.account.has(User.status == UserStatus.DISABLED.value))
            elif state is AccountAccessState.FIRST_LOGIN_PENDING:
                conditions.append(
                    Person.account.has(
                        or_(
                            User.status == UserStatus.PENDING_FIRST_LOGIN.value,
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
            active_superuser_ids = identity_repository.active_superuser_ids(db_session)
            items = [
                self._person_read(
                    person,
                    roles=role_map.get(person.account.id, set()) if person.account else set(),
                    scopes=scopes_map.get(person.account.id, {}) if person.account else {},
                    area_ids=area_map.get(person.teacher.id, []) if person.teacher else [],
                    degree_ids=degree_map.get(person.teacher.id, []) if person.teacher else [],
                    access_visible=access_visible,
                    active_superuser_ids=active_superuser_ids,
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
                access_visible=access_visible,
                active_superuser_ids=identity_repository.active_superuser_ids(db_session),
            )

    def _validate_identity(
        self,
        *,
        first_name: str,
        last_name: str,
        email: str,
        id_card_number: str | None,
    ) -> tuple[str, str, str, str | None]:
        clean_first = " ".join(first_name.split())
        clean_last = " ".join(last_name.split())
        if not clean_first or not clean_last:
            raise _validation("name", "First name and surname are required.")
        normalized_email = identity_repository.normalize_email(email)
        if not normalized_email:
            raise _validation("email", "Email is required.")
        return clean_first, clean_last, normalized_email, (id_card_number or None)

    def _validate_grants(
        self,
        db_session: Session,
        *,
        actor: Actor,
        grants: Mapping[Role, set[str]],
        profile_kinds: set[PersonRelationship],
        active_kinds: set[PersonRelationship],
    ) -> None:
        if set(grants) - OPTIONAL_ROLES:
            raise ProblemException(
                status_code=403,
                code=ErrorCode.ROLE_NOT_ASSIGNABLE,
                detail=(
                    "Baseline workspace roles are derived from profiles and cannot be assigned."
                ),
            )
        grantable = grantable_roles(actor.roles)
        if not set(grants) <= grantable:
            raise _forbidden("You cannot grant one or more of the selected roles.")
        by_profile: dict[str, set[Role]] = {}
        for role in grants:
            by_profile.setdefault(ROLE_PROFILE_TYPE[role], set()).add(role)
        if len(by_profile.get("STAFF", set())) > 1 or len(by_profile.get("TEACHER", set())) > 1:
            raise _validation(
                "access_roles",
                "A profile may hold at most one optional responsibility.",
            )
        for profile_type in by_profile:
            if profile_type not in {kind.value for kind in profile_kinds}:
                raise _validation(
                    "access_roles",
                    "Every optional responsibility requires its corresponding profile.",
                )
            if profile_type not in {kind.value for kind in active_kinds}:
                raise _validation(
                    "access_roles",
                    "New optional responsibilities require an active profile.",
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

    def create_person(
        self,
        actor: Actor,
        payload: PersonCreateRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        kinds = set(payload.requested_profile_kinds())
        if PersonRelationship.EXTERNAL not in kinds:
            self._require(actor, Permission.USERS_MANAGE)
        if (
            PersonRelationship.EXTERNAL in kinds
            and payload.external is not None
            and payload.external.status is not RecordStatus.ACTIVE
        ):
            raise _validation(
                "external.status",
                "External profiles are always active and cannot be disabled.",
            )
        first_name, last_name, email, id_card = self._validate_identity(
            first_name=payload.first_name,
            last_name=payload.last_name,
            email=str(payload.email),
            id_card_number=payload.id_card_number,
        )
        requested_grants = _normalize_grants(payload.access_roles)
        active_kinds = set(kinds)

        def active(kind: PersonRelationship) -> bool:
            if kind is PersonRelationship.STAFF:
                return (
                    payload.staff.status if payload.staff else RecordStatus.ACTIVE
                ) is RecordStatus.ACTIVE
            if kind is PersonRelationship.TEACHER:
                return payload.teacher is not None and payload.teacher.status is RecordStatus.ACTIVE
            if kind is PersonRelationship.STUDENT:
                return payload.student is not None and payload.student.status is RecordStatus.ACTIVE
            if kind is PersonRelationship.EXTERNAL:
                return (
                    payload.external is not None and payload.external.status is RecordStatus.ACTIVE
                )
            return False

        active_kinds = {kind for kind in kinds if active(kind)}
        if kinds - {PersonRelationship.EXTERNAL} and not active_kinds:
            raise _validation(
                "profiles",
                "At least one internal profile must be active when the person is created.",
            )
        with self.database.write_session() as db_session:
            if people_repository.get_person_by_email(db_session, email) is not None:
                raise _conflict("A person with this email address already exists.")
            self._validate_grants(
                db_session,
                actor=actor,
                grants=requested_grants,
                profile_kinds=kinds,
                active_kinds=active_kinds,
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
                    "profiles": sorted(kind.value for kind in kinds),
                },
            )
            if PersonRelationship.STAFF in kinds:
                staff_input = payload.staff or StaffProfileInput()
                staff = Staff(
                    person_id=person.id,
                    position=(staff_input.position or "").strip() or None,
                    organisational_unit=(staff_input.organisational_unit or "").strip() or None,
                    employee_id=(staff_input.employee_id or "").strip() or None,
                    status=staff_input.status.value,
                )
                db_session.add(staff)
                db_session.flush()
                record_audit(
                    db_session,
                    action="people.staff.created",
                    entity_type="staff",
                    entity_id=staff.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={"status": staff_input.status.value},
                )
            if PersonRelationship.TEACHER in kinds:
                assert payload.teacher is not None
                area_ids = self._validate_areas(db_session, payload.teacher.area_ids)
                degree_ids = self._validate_degrees(db_session, payload.teacher.degree_ids)
                teacher = Teacher(
                    person_id=person.id,
                    department=(payload.teacher.department or "").strip() or None,
                    employee_id=(payload.teacher.employee_id or "").strip() or None,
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
                record_audit(
                    db_session,
                    action="people.teacher.created",
                    entity_type="teacher",
                    entity_id=teacher.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            if PersonRelationship.STUDENT in kinds:
                assert payload.student is not None
                degree = reference_repository.get_degree(db_session, payload.student.degree_id)
                if degree is None or degree.status != RecordStatus.ACTIVE.value:
                    raise _validation("degree_id", "Select an active degree.")
                registrar = (payload.student.registrar_user_id or "").strip() or None
                if registrar and people_repository.get_student_by_registrar_user_id(
                    db_session, registrar
                ):
                    raise _conflict("A student with this registrar user ID already exists.")
                student = Student(
                    person_id=person.id,
                    registrar_user_id=registrar,
                    degree_id=payload.student.degree_id,
                    status=payload.student.status.value,
                )
                db_session.add(student)
                db_session.flush()
                ensure_student_topic_request_access(
                    db_session,
                    student_id=student.id,
                    actor_id=actor.user_id,
                )
                record_audit(
                    db_session,
                    action="people.student.created",
                    entity_type="student",
                    entity_id=student.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                )
            if PersonRelationship.EXTERNAL in kinds:
                assert payload.external is not None
                external = ExternalPerson(
                    person_id=person.id,
                    organisation=payload.external.organisation.strip(),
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
            if kinds - {PersonRelationship.EXTERNAL}:
                try:
                    account, created = provision_person_account(
                        db_session,
                        person=person,
                        settings=self.settings,
                        grants=dict(requested_grants),
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        preferred_login_id=payload.login_id,
                    )
                except ValueError as exc:
                    raise _conflict(str(exc)) from exc
                if created:
                    record_audit(
                        db_session,
                        action="user.created",
                        entity_type="user",
                        entity_id=account.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        after={
                            "login_id": account.login_id,
                            "person_id": account.person_id,
                            "status": account.status,
                        },
                    )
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
                retained = identity_repository.stored_roles_for_user(db_session, person.account.id)
                if not can_manage_user(actor.roles, roles | retained):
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

    @staticmethod
    def _profile_record(
        person: Person, kind: PersonRelationship
    ) -> Staff | Teacher | Student | ExternalPerson | None:
        if kind is PersonRelationship.STAFF:
            return person.staff
        if kind is PersonRelationship.TEACHER:
            return person.teacher
        if kind is PersonRelationship.STUDENT:
            return person.student
        if kind is PersonRelationship.EXTERNAL:
            return person.external_person
        return None

    @staticmethod
    def _profile_name(kind: PersonRelationship) -> str:
        return {
            PersonRelationship.STAFF: "staff",
            PersonRelationship.TEACHER: "teacher",
            PersonRelationship.STUDENT: "student",
            PersonRelationship.EXTERNAL: "external",
        }[kind]

    def _active_internal_profiles(self, person: Person) -> int:
        count = 0
        if person.staff is not None and person.staff.status == RecordStatus.ACTIVE.value:
            count += 1
        if person.teacher is not None and person.teacher.status == RecordStatus.ACTIVE.value:
            count += 1
        if person.student is not None and person.student.status == RecordStatus.ACTIVE.value:
            count += 1
        return count

    def add_profile(
        self,
        actor: Actor,
        *,
        person_id: str,
        payload: ProfileAddRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.PEOPLE_WRITE)
        if payload.kind is not PersonRelationship.EXTERNAL:
            self._require(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            person = db_session.scalar(self._base_statement().where(Person.id == person_id))
            if person is None:
                raise _not_found()
            if person.account is not None:
                self._validate_access_manager(
                    actor,
                    db_session,
                    person.account,
                    detail="You cannot manage this account.",
                )
            if self._profile_record(person, payload.kind) is not None:
                raise _conflict(
                    f"This person already has a {self._profile_name(payload.kind)} profile."
                )
            if payload.kind is not PersonRelationship.EXTERNAL:
                requested_status = {
                    PersonRelationship.STAFF: (
                        payload.staff.status if payload.staff else RecordStatus.ACTIVE
                    ),
                    PersonRelationship.TEACHER: (
                        payload.teacher.status if payload.teacher else RecordStatus.DISABLED
                    ),
                    PersonRelationship.STUDENT: (
                        payload.student.status if payload.student else RecordStatus.DISABLED
                    ),
                }[payload.kind]
                if (
                    requested_status is not RecordStatus.ACTIVE
                    and self._active_internal_profiles(person) == 0
                ):
                    raise _validation(
                        "profiles",
                        "At least one internal profile must remain active.",
                    )
            if payload.kind is PersonRelationship.EXTERNAL:
                if payload.external is not None and (
                    payload.external.status is not RecordStatus.ACTIVE
                ):
                    raise _validation(
                        "external.status",
                        "External profiles are always active and cannot be disabled.",
                    )
                if person.account is not None or any(
                    value is not None for value in (person.staff, person.teacher, person.student)
                ):
                    raise _conflict("An External profile cannot be added to an internal person.")
                assert payload.external is not None
                external = ExternalPerson(
                    person_id=person.id,
                    organisation=payload.external.organisation.strip(),
                    notes=payload.external.notes,
                    status=payload.external.status.value,
                )
                db_session.add(external)
                db_session.flush()
                action = "people.external_person.created"
                entity_id = external.id
            else:
                if person.external_person is not None:
                    raise _conflict(
                        "An External-only person cannot be converted to an internal profile; "
                        "create a new internal person instead."
                    )
                profile: Staff | Teacher | Student
                if payload.kind is PersonRelationship.STAFF:
                    staff_input = payload.staff or StaffProfileInput()
                    profile = Staff(
                        person_id=person.id,
                        position=(staff_input.position or "").strip() or None,
                        organisational_unit=(staff_input.organisational_unit or "").strip() or None,
                        employee_id=(staff_input.employee_id or "").strip() or None,
                        status=staff_input.status.value,
                    )
                    action = "people.staff.created"
                elif payload.kind is PersonRelationship.TEACHER:
                    assert payload.teacher is not None
                    area_ids = self._validate_areas(db_session, payload.teacher.area_ids)
                    degree_ids = self._validate_degrees(db_session, payload.teacher.degree_ids)
                    profile = Teacher(
                        person_id=person.id,
                        department=(payload.teacher.department or "").strip() or None,
                        employee_id=(payload.teacher.employee_id or "").strip() or None,
                        full_time=payload.teacher.full_time,
                        status=payload.teacher.status.value,
                    )
                    db_session.add(profile)
                    db_session.flush()
                    people_repository.set_teacher_areas(
                        db_session, teacher_id=profile.id, area_ids=area_ids
                    )
                    people_repository.set_teacher_degrees(
                        db_session, teacher_id=profile.id, degree_ids=degree_ids
                    )
                    action = "people.teacher.created"
                else:
                    assert payload.student is not None
                    degree = reference_repository.get_degree(db_session, payload.student.degree_id)
                    if degree is None or degree.status != RecordStatus.ACTIVE.value:
                        raise _validation("degree_id", "Select an active degree.")
                    registrar = (payload.student.registrar_user_id or "").strip() or None
                    if registrar and people_repository.get_student_by_registrar_user_id(
                        db_session, registrar
                    ):
                        raise _conflict("A student with this registrar user ID already exists.")
                    profile = Student(
                        person_id=person.id,
                        registrar_user_id=registrar,
                        degree_id=payload.student.degree_id,
                        status=payload.student.status.value,
                    )
                    action = "people.student.created"
                if payload.kind in {
                    PersonRelationship.STAFF,
                    PersonRelationship.STUDENT,
                }:
                    db_session.add(profile)
                    db_session.flush()
                    if payload.kind is PersonRelationship.STUDENT:
                        ensure_student_topic_request_access(
                            db_session,
                            student_id=profile.id,
                            actor_id=actor.user_id,
                        )
                entity_id = profile.id
                if person.account is None:
                    try:
                        account, created = provision_person_account(
                            db_session,
                            person=person,
                            settings=self.settings,
                            grants={},
                            actor_user_id=actor.user_id,
                            request_id=context.request_id,
                        )
                    except ValueError as exc:
                        raise _conflict(str(exc)) from exc
                    if created:
                        record_audit(
                            db_session,
                            action="user.created",
                            entity_type="user",
                            entity_id=account.id,
                            actor_user_id=actor.user_id,
                            request_id=context.request_id,
                            ip_address=context.ip_address,
                            after={
                                "login_id": account.login_id,
                                "person_id": account.person_id,
                                "status": account.status,
                            },
                        )
            record_audit(
                db_session,
                action=action,
                entity_type=payload.kind.value.lower(),
                entity_id=entity_id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
            )
        return self.get_person(actor, person_id)

    def update_staff_profile(
        self,
        actor: Actor,
        *,
        person_id: str,
        payload: StaffProfileUpdate,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            person = db_session.scalar(self._base_statement().where(Person.id == person_id))
            if person is None or person.staff is None:
                raise _not_found()
            if person.account is not None:
                self._validate_access_manager(
                    actor,
                    db_session,
                    person.account,
                    detail="You cannot manage this account.",
                )
            staff = person.staff
            if staff.version != payload.version:
                raise _stale()
            before = {
                "position": staff.position,
                "organisational_unit": staff.organisational_unit,
                "employee_id": staff.employee_id,
            }
            if "position" in payload.model_fields_set:
                staff.position = (payload.position or "").strip() or None
            if "organisational_unit" in payload.model_fields_set:
                staff.organisational_unit = (payload.organisational_unit or "").strip() or None
            if "employee_id" in payload.model_fields_set:
                staff.employee_id = (payload.employee_id or "").strip() or None
            staff.updated_at = utc_now()
            db_session.flush()
            record_audit(
                db_session,
                action="people.staff.updated",
                entity_type="staff",
                entity_id=staff.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={
                    "position": staff.position,
                    "organisational_unit": staff.organisational_unit,
                    "employee_id": staff.employee_id,
                },
            )
        return self.get_person(actor, person_id)

    def disable_profile(
        self,
        actor: Actor,
        *,
        person_id: str,
        kind: PersonRelationship,
        payload: ProfileStatusRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            person = db_session.scalar(self._base_statement().where(Person.id == person_id))
            if person is None:
                raise _not_found()
            if person.account is not None:
                self._validate_access_manager(
                    actor,
                    db_session,
                    person.account,
                    detail="You cannot manage this account.",
                )
            profile = self._profile_record(person, kind)
            if profile is None:
                raise _not_found()
            if kind is PersonRelationship.EXTERNAL:
                raise _conflict("External profiles are always active and cannot be disabled.")
            if profile.version != payload.version:
                raise _stale()
            if profile.status == RecordStatus.DISABLED.value:
                return self.get_person(actor, person_id)
            if (
                kind is PersonRelationship.STAFF
                and person.account is not None
                and person.account.status == UserStatus.ACTIVE.value
                and Role.SUPERUSER
                in identity_repository.stored_roles_for_user(db_session, person.account.id)
                and identity_repository.active_superuser_count(
                    db_session, exclude_user_id=person.account.id
                )
                == 0
            ):
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.LAST_SUPERUSER,
                    detail="The last active superuser's Staff profile cannot be disabled.",
                )
            if self._active_internal_profiles(person) <= 1:
                raise _conflict(
                    "The last enabled internal profile cannot be disabled; "
                    "disable the account instead."
                )
            before = {"status": profile.status}
            profile.status = RecordStatus.DISABLED.value
            profile.updated_at = utc_now()
            removed_role_grants: dict[Role, frozenset[str]] = {}
            mfa_cleared = False
            if person.account is not None:
                identity_repository.revoke_user_sessions(db_session, user_id=person.account.id)
                removed_role_grants = identity_repository.delete_roles_for_profile(
                    db_session,
                    user_id=person.account.id,
                    profile_type=kind.value,
                )
                db_session.flush()
                mfa_cleared = clear_mfa_if_ineligible(db_session, person.account)
                person.account.updated_at = utc_now()
            db_session.flush()
            record_audit(
                db_session,
                action=f"people.{self._profile_name(kind)}.disabled",
                entity_type=self._profile_name(kind),
                entity_id=profile.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={
                    "status": profile.status,
                    "removed_role_grants": _grants_json(removed_role_grants),
                    "mfa_cleared": mfa_cleared,
                },
            )
        return self.get_person(actor, person_id)

    def enable_profile(
        self,
        actor: Actor,
        *,
        person_id: str,
        kind: PersonRelationship,
        payload: ProfileStatusRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.USERS_MANAGE)
        with self.database.write_session() as db_session:
            person = db_session.scalar(self._base_statement().where(Person.id == person_id))
            if person is None:
                raise _not_found()
            if person.account is not None:
                self._validate_access_manager(
                    actor,
                    db_session,
                    person.account,
                    detail="You cannot manage this account.",
                )
            profile = self._profile_record(person, kind)
            if profile is None:
                raise _not_found()
            if profile.version != payload.version:
                raise _stale()
            if profile.status == RecordStatus.ACTIVE.value:
                return self.get_person(actor, person_id)
            discarded_role_grants: dict[Role, frozenset[str]] = {}
            if person.account is not None and kind is not PersonRelationship.EXTERNAL:
                # Legacy rows, if any, are removed rather than restored. A
                # disabled profile never brings optional responsibilities back.
                discarded_role_grants = identity_repository.delete_roles_for_profile(
                    db_session,
                    user_id=person.account.id,
                    profile_type=kind.value,
                )
                if discarded_role_grants:
                    person.account.updated_at = utc_now()
            before = {"status": profile.status}
            profile.status = RecordStatus.ACTIVE.value
            profile.updated_at = utc_now()
            db_session.flush()
            if kind is not PersonRelationship.EXTERNAL and person.account is None:
                try:
                    account, created = provision_person_account(
                        db_session,
                        person=person,
                        settings=self.settings,
                        grants={},
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                    )
                except ValueError as exc:
                    raise _conflict(str(exc)) from exc
                if created:
                    record_audit(
                        db_session,
                        action="user.created",
                        entity_type="user",
                        entity_id=account.id,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                        after={
                            "login_id": account.login_id,
                            "person_id": account.person_id,
                            "status": account.status,
                        },
                    )
            record_audit(
                db_session,
                action=f"people.{self._profile_name(kind)}.enabled",
                entity_type=self._profile_name(kind),
                entity_id=profile.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={
                    "status": profile.status,
                    "discarded_role_grants": _grants_json(discarded_role_grants),
                },
            )
        return self.get_person(actor, person_id)

    def replace_roles(
        self,
        actor: Actor,
        *,
        person_id: str,
        payload: PersonRoleReplaceRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.ROLES_MANAGE)
        with self.database.write_session() as db_session:
            person = db_session.scalar(self._base_statement().where(Person.id == person_id))
            if person is None or person.account is None:
                raise _not_found()
            self._validate_access_manager(
                actor,
                db_session,
                person.account,
                detail="You cannot manage this account.",
            )
            if person.account.version != payload.version:
                raise _stale()
            grants = _normalize_grants(payload.grants)
            kinds = {
                kind
                for kind, profile in (
                    (PersonRelationship.STAFF, person.staff),
                    (PersonRelationship.TEACHER, person.teacher),
                    (PersonRelationship.STUDENT, person.student),
                )
                if profile is not None
            }
            active_kinds = {
                kind
                for kind, profile in (
                    (PersonRelationship.STAFF, person.staff),
                    (PersonRelationship.TEACHER, person.teacher),
                    (PersonRelationship.STUDENT, person.student),
                )
                if profile is not None and profile.status == RecordStatus.ACTIVE.value
            }
            self._validate_grants(
                db_session,
                actor=actor,
                grants=grants,
                profile_kinds=kinds,
                active_kinds=active_kinds,
            )
            current_roles = identity_repository.roles_for_user(db_session, person.account.id)
            current_scopes = identity_repository.scopes_for_user(db_session, person.account.id)
            if (
                person.account.status == UserStatus.ACTIVE.value
                and Role.SUPERUSER in current_roles
                and Role.SUPERUSER not in grants
                and identity_repository.active_superuser_count(
                    db_session, exclude_user_id=person.account.id
                )
                == 0
            ):
                raise _conflict("The last active superuser must keep the superuser role.")
            identity_repository.set_roles(
                db_session,
                user_id=person.account.id,
                grants=grants,
                actor_user_id=actor.user_id,
            )
            after_roles = identity_repository.roles_for_user(db_session, person.account.id)
            after_scopes = identity_repository.scopes_for_user(db_session, person.account.id)
            if mfa_required_for_roles(
                after_roles,
                account_mfa_required=person.account.mfa_required,
            ):
                person.account.mfa_required = True
            if not mfa_eligible_for_roles(after_roles):
                person.account.mfa_required = False
                if person.account.mfa_enabled:
                    person.account.mfa_enabled = False
                    person.account.mfa_secret_encrypted = None
                    person.account.mfa_confirmed_at = None
                    identity_repository.revoke_user_sessions(db_session, user_id=person.account.id)
            elif person.account.mfa_enabled and not person.account.mfa_required:
                person.account.mfa_required = True
            elif (
                mfa_required_for_roles(
                    after_roles,
                    account_mfa_required=person.account.mfa_required,
                )
                and not person.account.mfa_enabled
            ):
                identity_repository.revoke_user_sessions(db_session, user_id=person.account.id)
            person.account.updated_at = utc_now()
            db_session.flush()
            record_audit(
                db_session,
                action="user.roles_replaced",
                entity_type="user",
                entity_id=person.account.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before={
                    "roles": sorted(role.value for role in current_roles),
                    "scopes": {
                        role.value: sorted(scopes) for role, scopes in current_scopes.items()
                    },
                },
                after={
                    "roles": sorted(role.value for role in after_roles),
                    "scopes": {role.value: sorted(scopes) for role, scopes in after_scopes.items()},
                },
            )
        return self.get_person(actor, person_id)

    def set_mfa_requirement(
        self,
        actor: Actor,
        *,
        person_id: str,
        payload: MfaRequirementRequest,
        context: RequestContext,
    ) -> DirectoryPersonRead:
        self._require(actor, Permission.MFA_POLICY_MANAGE)
        with self.database.write_session() as db_session:
            person = db_session.scalar(self._base_statement().where(Person.id == person_id))
            if person is None or person.account is None:
                raise _not_found()
            user = person.account
            if user.version != payload.version:
                raise _stale()
            roles = identity_repository.roles_for_user(db_session, user.id)
            if not mfa_eligible_for_roles(roles):
                raise _validation(
                    "mfa",
                    "MFA is not available for student-only or accountless people.",
                )
            if not payload.required and roles & MFA_MANDATORY_ROLES:
                raise _conflict("MFA is mandatory for superusers and clerk administrators.")
            before = {
                "mfa_required": user.mfa_required,
                "mfa_enabled": user.mfa_enabled,
            }
            if payload.required:
                user.mfa_required = True
                if not user.mfa_enabled:
                    identity_repository.revoke_user_sessions(
                        db_session,
                        user_id=user.id,
                    )
            else:
                user.mfa_required = False
                user.mfa_enabled = False
                user.mfa_secret_encrypted = None
                user.mfa_confirmed_at = None
                identity_repository.revoke_user_sessions(
                    db_session,
                    user_id=user.id,
                )
            user.updated_at = utc_now()
            db_session.flush()
            record_audit(
                db_session,
                action="user.mfa_requirement_changed",
                entity_type="user",
                entity_id=user.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={
                    "mfa_required": user.mfa_required,
                    "mfa_enabled": user.mfa_enabled,
                },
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
        *,
        detail: str = "You cannot manage access for this account.",
    ) -> None:
        roles = identity_repository.roles_for_user(db_session, user.id)
        retained = identity_repository.stored_roles_for_user(db_session, user.id)
        if not can_manage_user(actor.roles, roles | retained):
            raise _forbidden(detail)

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
            roles = identity_repository.roles_for_user(db_session, user.id)
            retained = identity_repository.stored_roles_for_user(db_session, user.id)
            if (
                user.status == UserStatus.ACTIVE.value
                and Role.SUPERUSER in (roles | retained)
                and identity_repository.active_superuser_count(db_session, exclude_user_id=user.id)
                == 0
            ):
                raise ProblemException(
                    status_code=409,
                    code=ErrorCode.LAST_SUPERUSER,
                    detail="The last active superuser cannot be disabled.",
                )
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
            if self._active_internal_profiles(person) == 0:
                raise _conflict("The account has no active internal profile.")
            user.disabled_reason = None
            user.disabled_at = None
            user.access_expires_at = None
            user.updated_at = utc_now()
            identity_repository.revoke_user_sessions(db_session, user_id=user.id)
            if payload.mode == "PRESERVE_PASSWORD":
                if not user.password_hash:
                    raise _conflict(
                        "This account has no password to preserve; use first-login mode."
                    )
                user.status = UserStatus.ACTIVE.value
            else:
                user.status = UserStatus.PENDING_FIRST_LOGIN.value
                user.password_hash = None
                user.password_updated_at = None
                user.must_change_password = False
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
                after={"mode": payload.mode},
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
                    user.status == UserStatus.PENDING_FIRST_LOGIN.value or not user.password_hash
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
            if degree.kind != "SINGLE":
                raise _validation("degree_ids", "Select single degrees only.")
        return unique
