"""API request and response models for identity and administration."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, EmailStr, Field, model_validator

from backend.modules.identity.models import TokenPurpose, UserLocale, UserStatus
from backend.modules.identity.roles import Role


class NextStep(StrEnum):
    """The next action required before a session becomes fully usable."""

    CHANGE_PASSWORD = "CHANGE_PASSWORD"
    MFA_SETUP = "MFA_SETUP"
    MFA_VERIFY = "MFA_VERIFY"


class UserRead(BaseModel):
    """Public account projection. Password and MFA material are never included."""

    id: str
    email: EmailStr
    display_name: str
    locale: UserLocale
    status: UserStatus
    roles: list[Role]
    version: int
    must_change_password: bool
    mfa_enabled: bool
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
    email: EmailStr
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


class MfaDisableRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=1024)
    code: str = Field(min_length=6, max_length=12)


class MfaSetupResponse(BaseModel):
    secret: str
    otpauth_uri: str


class RoleOption(BaseModel):
    value: Role
    label: str
    description: str
    grantable: bool


class RoleList(BaseModel):
    roles: list[RoleOption]


class UserCreateRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=200)


class UserUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=200)
    status: UserStatus | None = None
    version: int = Field(ge=1)

    @model_validator(mode="after")
    def _at_least_one_change(self) -> UserUpdateRequest:
        if self.display_name is None and self.status is None:
            raise ValueError("provide display_name, status, or both")
        return self


class RoleReplaceRequest(BaseModel):
    roles: list[Role]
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
