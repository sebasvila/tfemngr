"""API models for the person-centric directory."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, EmailStr, Field, model_validator

from backend.modules.identity.roles import Role
from backend.modules.identity.schemas import RoleGrant
from backend.shared.domain import RecordStatus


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


class TeacherProfileInput(BaseModel):
    full_time: bool = True
    area_ids: list[str] = Field(default_factory=list, max_length=50)
    degree_ids: list[str] = Field(default_factory=list, max_length=50)
    status: RecordStatus = RecordStatus.ACTIVE


class StudentProfileInput(BaseModel):
    registrar_user_id: str = Field(min_length=1, max_length=80)
    degree_id: str = Field(min_length=1, max_length=36)
    status: RecordStatus = RecordStatus.ACTIVE


class ExternalProfileInput(BaseModel):
    organisation: str | None = Field(default=None, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    status: RecordStatus = RecordStatus.ACTIVE


class PersonCreateRequest(BaseModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=150)
    email: EmailStr | None = None
    id_card_number: str | None = Field(default=None, max_length=40)
    relationship: PersonRelationship
    teacher: TeacherProfileInput | None = None
    student: StudentProfileInput | None = None
    external: ExternalProfileInput | None = None
    access_roles: list[RoleGrant] = Field(default_factory=list, max_length=20)
    login_id: str | None = Field(default=None, min_length=1, max_length=120)

    @model_validator(mode="after")
    def _validate_profile_shape(self) -> PersonCreateRequest:
        if self.relationship is PersonRelationship.TEACHER and self.teacher is None:
            raise ValueError("a teacher profile is required")
        if self.relationship is PersonRelationship.STUDENT and self.student is None:
            raise ValueError("a student profile is required")
        if self.relationship is PersonRelationship.EXTERNAL and self.external is None:
            raise ValueError("an external profile is required")
        if self.relationship is PersonRelationship.STAFF and not self.access_roles:
            raise ValueError("staff accounts require at least one access responsibility")
        if self.relationship is not PersonRelationship.EXTERNAL and self.email is None:
            raise ValueError("a corporate email address is required for this relationship")
        if self.relationship is PersonRelationship.EXTERNAL and (
            self.access_roles or self.login_id is not None
        ):
            raise ValueError("external persons cannot have sign-in access")
        return self


class PersonUpdateRequest(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=150)
    email: EmailStr | None = None
    id_card_number: str | None = Field(default=None, max_length=40)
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


class DirectoryTeacherRead(BaseModel):
    id: str
    full_time: bool
    area_ids: list[str]
    degree_ids: list[str]
    status: RecordStatus
    version: int


class DirectoryStudentRead(BaseModel):
    id: str
    registrar_user_id: str
    degree_id: str
    status: RecordStatus
    version: int


class DirectoryExternalRead(BaseModel):
    id: str
    organisation: str | None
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
    version: int


class DirectoryPersonRead(BaseModel):
    id: str
    first_name: str
    last_name: str
    display_name: str
    email: EmailStr | None
    id_card_number: str | None
    version: int
    access_visible: bool
    teacher: DirectoryTeacherRead | None
    student: DirectoryStudentRead | None
    external: DirectoryExternalRead | None
    account: DirectoryAccountRead | None


class DirectoryPersonList(BaseModel):
    items: list[DirectoryPersonRead]
    total: int
    limit: int
    offset: int


class TemporaryPasswordResponse(BaseModel):
    temporary_password: str
    must_change_password: bool = True
