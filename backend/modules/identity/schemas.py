"""API request and response models for identity and administration."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, EmailStr, Field, model_validator

from backend.modules.identity.models import TokenPurpose, UserLocale, UserStatus
from backend.modules.identity.roles import Role
from backend.shared.text_limits import CODE_MAX_CHARS, EMAIL_MAX_CHARS, REFERENCE_MAX_CHARS


class NextStep(StrEnum):
    """The next action required before a session becomes fully usable."""

    CHANGE_PASSWORD = "CHANGE_PASSWORD"
    MFA_SETUP = "MFA_SETUP"
    MFA_VERIFY = "MFA_VERIFY"


class RoleGrant(BaseModel):
    """A role and its optional degree scopes."""

    role: Role
    degree_ids: list[str] = Field(default_factory=list, max_length=50)


class StudentDegreeRead(BaseModel):
    """The degree attached to an active Student profile."""

    id: str
    code: str
    name: str


class TeacherAreaRead(BaseModel):
    """A knowledge area attached to an active Teacher profile."""

    id: str
    code: str
    name: str


class UserRead(BaseModel):
    """Public account projection. Password and MFA material are never included."""

    id: str
    person_id: str
    login_id: str
    first_name: str
    last_name: str
    display_name: str
    email: EmailStr
    id_card_number: str | None
    registrar_user_id: str | None
    locale: UserLocale
    status: UserStatus
    roles: list[Role]
    role_grants: list[RoleGrant]
    student_degree: StudentDegreeRead | None = None
    teacher_areas: list[TeacherAreaRead] = Field(default_factory=list)
    version: int
    person_version: int
    must_change_password: bool
    mfa_enabled: bool
    mfa_required: bool
    disabled_reason: str | None
    disabled_at: datetime | None
    access_expires_at: datetime | None
    last_login_at: datetime | None
    created_at: datetime
    updated_at: datetime


class SessionState(BaseModel):
    """The browser session state returned after login or refresh."""

    user: UserRead
    next_step: NextStep | None
    csrf_token: str
    expires_at: datetime


class LoginRequest(BaseModel):
    login_id: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)
    password: str = Field(min_length=1, max_length=1024)


class LocaleUpdateRequest(BaseModel):
    locale: UserLocale


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=1, max_length=1024)


class ActivateAccountRequest(BaseModel):
    token: str = Field(min_length=20, max_length=256)
    password: str = Field(min_length=1, max_length=1024)


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=20, max_length=256)
    new_password: str = Field(min_length=1, max_length=1024)


class MfaCodeRequest(BaseModel):
    code: str = Field(min_length=6, max_length=12)


class PasswordResetRequest(BaseModel):
    identifier: str = Field(min_length=1, max_length=EMAIL_MAX_CHARS)


class MfaSetupResponse(BaseModel):
    secret: str
    otpauth_uri: str


class RoleOption(BaseModel):
    value: Role
    label: str
    description: str
    grantable: bool
    requires_scope: bool


class RoleList(BaseModel):
    roles: list[RoleOption]


class UserCreateRequest(BaseModel):
    login_id: str = Field(min_length=1, max_length=REFERENCE_MAX_CHARS)
    first_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str = Field(min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)


class UserUpdateRequest(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    last_name: str | None = Field(default=None, min_length=1, max_length=CODE_MAX_CHARS)
    email: EmailStr | None = None
    id_card_number: str | None = Field(default=None, max_length=CODE_MAX_CHARS)
    status: UserStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> UserUpdateRequest:
        if not self.model_fields_set - {"version"}:
            raise ValueError("provide at least one field to update")
        return self


class RoleReplaceRequest(BaseModel):
    grants: list[RoleGrant]
    version: int = Field(ge=1)


class TokenIssueResponse(BaseModel):
    purpose: TokenPurpose
    token: str
    expires_at: datetime


class UserCreateResponse(BaseModel):
    user: UserRead
    activation_token: str
    activation_expires_at: datetime


class UserList(BaseModel):
    items: list[UserRead]
    total: int
    limit: int
    offset: int
