"""API models for the person-centric directory."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, EmailStr, Field, model_validator

from backend.modules.identity.roles import Role
from backend.modules.identity.schemas import RoleGrant
from backend.shared.domain import RecordStatus
from backend.shared.text_limits import (
    CODE_MAX_CHARS,
    EMAIL_MAX_CHARS,
    LINE_MAX_CHARS,
    PARAGRAPH_MAX_CHARS,
    REFERENCE_MAX_CHARS,
)


class PersonRelationship(StrEnum):
    """The institutional relationship of a person."""

    TEACHER = "TEACHER"
    STUDENT = "STUDENT"
    EXTERNAL = "EXTERNAL"
    STAFF = "STAFF"


class AccountAccessState(StrEnum):
    """Effective account state shown in the directory."""

    NO_ACCOUNT = "NO_ACCOUNT"
    FIRST_LOGIN_PENDING = "FIRST_LOGIN_PENDING"
    PASSWORD_CHANGE_REQUIRED = "PASSWORD_CHANGE_REQUIRED"
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class DisabledReason(StrEnum):
    """Informational labels for a disabled account."""

    TFE_ENDED = "TFE_ENDED"
    LEFT_UNIVERSITY = "LEFT_UNIVERSITY"
    LEAVE = "LEAVE"
    SECURITY = "SECURITY"
    ADMINISTRATIVE = "ADMINISTRATIVE"


class StaffProfileInput(BaseModel):
    position: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    organisational_unit: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    employee_id: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    status: RecordStatus = RecordStatus.ACTIVE


class TeacherProfileInput(BaseModel):
    department: str | None = Field(default=None, max_length=LINE_MAX_CHARS)
    employee_id: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    full_time: bool = True
    area_ids: list[str] = Field(default_factory=list, max_length=50)
    degree_ids: list[str] = Field(default_factory=list, max_length=50)
    status: RecordStatus = RecordStatus.ACTIVE


class StudentProfileInput(BaseModel):
    registrar_user_id: str | None = Field(
        default=None, min_length=1, max_length=REFERENCE_MAX_CHARS
    )
    degree_id: str = Field(min_length=1, max_length=36)
    status: RecordStatus = RecordStatus.ACTIVE


class ExternalProfileInput(BaseModel):
    organisation: str = Field(min_length=1, max_length=LINE_MAX_CHARS)
    notes: str | None = Field(default=None, max_length=PARAGRAPH_MAX_CHARS)
    status: RecordStatus = RecordStatus.ACTIVE


class PersonCreateRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr = Field(max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)
    relationship: PersonRelationship | None = None
    staff: StaffProfileInput | None = None
    teacher: TeacherProfileInput | None = None
    student: StudentProfileInput | None = None
    external: ExternalProfileInput | None = None
    access_roles: list[RoleGrant] = Field(default_factory=list, max_length=20)
    login_id: str | None = Field(default=None, min_length=1, max_length=REFERENCE_MAX_CHARS)

    def requested_profile_kinds(self) -> list[PersonRelationship]:
        values: list[PersonRelationship] = []
        if self.staff is not None:
            values.append(PersonRelationship.STAFF)
        if self.teacher is not None:
            values.append(PersonRelationship.TEACHER)
        if self.student is not None:
            values.append(PersonRelationship.STUDENT)
        if self.external is not None:
            values.append(PersonRelationship.EXTERNAL)
        if self.relationship is not None and self.relationship not in values:
            values.append(self.relationship)
        return values

    @model_validator(mode="after")
    def _validate_profile_shape(self) -> PersonCreateRequest:
        kinds = self.requested_profile_kinds()
        if not kinds:
            raise ValueError("at least one profile is required")
        if PersonRelationship.EXTERNAL in kinds and len(kinds) > 1:
            raise ValueError("an external profile cannot be combined with other profiles")
        if self.relationship is PersonRelationship.TEACHER and self.teacher is None:
            raise ValueError("a teacher profile is required")
        if self.relationship is PersonRelationship.STUDENT and self.student is None:
            raise ValueError("a student profile is required")
        if self.relationship is PersonRelationship.EXTERNAL and self.external is None:
            raise ValueError("an external profile is required")
        if PersonRelationship.EXTERNAL in kinds and (
            self.access_roles or self.login_id is not None
        ):
            raise ValueError("external persons cannot have sign-in access")
        return self


class PersonUpdateRequest(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr | None = Field(default=None, max_length=EMAIL_MAX_CHARS)
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> PersonUpdateRequest:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class AccessDisableRequest(BaseModel):
    reason: DisabledReason
    version: int = Field(ge=1)


class AccessEnableRequest(BaseModel):
    version: int = Field(ge=1)
    mode: str = Field(default="FIRST_LOGIN", pattern="^(FIRST_LOGIN|PRESERVE_PASSWORD)$")


class DirectoryProfileRead(BaseModel):
    kind: PersonRelationship
    status: RecordStatus
    version: int


class DirectoryStaffRead(BaseModel):
    id: str
    position: str | None
    organisational_unit: str | None
    employee_id: str | None
    status: RecordStatus
    version: int


class DirectoryTeacherRead(BaseModel):
    id: str
    department: str | None
    employee_id: str | None
    full_time: bool
    area_ids: list[str]
    degree_ids: list[str]
    status: RecordStatus
    version: int


class DirectoryStudentRead(BaseModel):
    id: str
    registrar_user_id: str | None
    degree_id: str
    status: RecordStatus
    version: int


class DirectoryExternalRead(BaseModel):
    id: str
    organisation: str
    notes: str | None
    status: RecordStatus
    version: int


class DirectoryAccountRead(BaseModel):
    user_id: str
    login_id: str
    state: AccountAccessState
    roles: list[Role]
    role_grants: list[RoleGrant]
    mfa_enabled: bool
    mfa_required: bool
    disabled_reason: DisabledReason | None
    disabled_at: datetime | None
    access_expires_at: datetime | None
    last_login_at: datetime | None
    is_last_active_superuser: bool = False
    version: int


class DirectoryPersonRead(BaseModel):
    id: str
    first_name: str
    last_name: str
    display_name: str
    short_name: str
    email: EmailStr | None
    id_card_number: str | None
    version: int
    access_visible: bool
    profiles: list[DirectoryProfileRead] = Field(default_factory=list)
    staff: DirectoryStaffRead | None
    teacher: DirectoryTeacherRead | None
    student: DirectoryStudentRead | None
    external: DirectoryExternalRead | None
    effective_roles: list[Role] = Field(default_factory=list)
    account: DirectoryAccountRead | None


class DirectoryPersonList(BaseModel):
    items: list[DirectoryPersonRead]
    total: int
    limit: int
    offset: int


class TemporaryPasswordResponse(BaseModel):
    temporary_password: str
    must_change_password: bool = True


class ProfileAddRequest(BaseModel):
    kind: PersonRelationship
    staff: StaffProfileInput | None = None
    teacher: TeacherProfileInput | None = None
    student: StudentProfileInput | None = None
    external: ExternalProfileInput | None = None

    @model_validator(mode="after")
    def _validate_shape(self) -> ProfileAddRequest:
        payloads = {
            PersonRelationship.STAFF: self.staff,
            PersonRelationship.TEACHER: self.teacher,
            PersonRelationship.STUDENT: self.student,
            PersonRelationship.EXTERNAL: self.external,
        }
        if self.kind is not PersonRelationship.STAFF and payloads[self.kind] is None:
            raise ValueError(f"a {self.kind.value.lower()} profile is required")
        return self


class ProfileStatusRequest(BaseModel):
    version: int = Field(ge=1)


class MfaRequirementRequest(BaseModel):
    required: bool
    version: int = Field(ge=1)


class StaffProfileUpdate(BaseModel):
    position: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    organisational_unit: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    employee_id: str | None = Field(default=None, max_length=REFERENCE_MAX_CHARS)
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> StaffProfileUpdate:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class PersonRoleReplaceRequest(BaseModel):
    grants: list[RoleGrant]
    version: int = Field(ge=1)
