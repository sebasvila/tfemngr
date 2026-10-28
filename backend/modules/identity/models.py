"""Persistence models for accounts, sessions, tokens, and role assignments."""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.modules.identity.roles import Role
from backend.modules.people.models import Person
from backend.platform.db import Base
from backend.shared.ids import new_uuid7_str
from backend.shared.time import UTCDateTime, utc_now


class UserStatus(StrEnum):
    """Account lifecycle states."""

    PENDING_ACTIVATION = "PENDING_ACTIVATION"
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class TokenPurpose(StrEnum):
    """Supported single-use account token purposes."""

    ACTIVATION = "ACTIVATION"
    PASSWORD_RESET = "PASSWORD_RESET"


class UserLocale(StrEnum):
    """Interface languages supported by the Phase 0 shell."""

    CA = "ca"
    EN = "en"


_STATUS_VALUES = ", ".join(f"'{value.value}'" for value in UserStatus)
_ROLE_VALUES = ", ".join(f"'{value.value}'" for value in Role)
_PURPOSE_VALUES = ", ".join(f"'{value.value}'" for value in TokenPurpose)
_LOCALE_VALUES = ", ".join(f"'{value.value}'" for value in UserLocale)


class User(Base):
    """A local user account linked to a canonical person."""

    __tablename__ = "auth_user"
    __table_args__ = (
        UniqueConstraint("person_id", name="uq_auth_user_person_id"),
        UniqueConstraint("login_id", name="uq_auth_user_login_id"),
        CheckConstraint(f"status IN ({_STATUS_VALUES})", name="ck_auth_user_status"),
        CheckConstraint(f"locale IN ({_LOCALE_VALUES})", name="ck_auth_user_locale"),
        CheckConstraint("failed_login_count >= 0", name="ck_auth_user_failed_login_count"),
        CheckConstraint("version >= 1", name="ck_auth_user_version"),
        Index("ix_auth_user_login_id", "login_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    person_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("person.id", ondelete="RESTRICT"),
        nullable=False,
    )
    login_id: Mapped[str] = mapped_column(String(120), nullable=False)
    locale: Mapped[str] = mapped_column(String(8), nullable=False, default=UserLocale.CA.value)
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default=UserStatus.PENDING_ACTIVATION.value,
    )
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_updated_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    must_change_password: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mfa_secret_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mfa_confirmed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    disabled_reason: Mapped[str | None] = mapped_column(String(32), nullable=True)
    disabled_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    access_expires_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    failed_login_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    last_login_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    person: Mapped[Person] = relationship("Person", back_populates="account", lazy="joined")

    __mapper_args__ = {"version_id_col": version}

    @property
    def email(self) -> str:
        return self.person.email or ""

    @property
    def first_name(self) -> str:
        return self.person.first_name

    @property
    def last_name(self) -> str:
        return self.person.last_name

    @property
    def display_name(self) -> str:
        return self.person.display_name

    @property
    def id_card_number(self) -> str | None:
        return self.person.id_card_number

    @property
    def registrar_user_id(self) -> str | None:
        student = self.person.student
        return student.registrar_user_id if student is not None else None

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, login_id={self.login_id!r}, status={self.status!r})"


class UserSession(Base):
    """A server-side browser session.

    Only a SHA-256 digest of the session token is persisted. The CSRF token is
    stored raw because it is not an authentication credential and must be
    returned to the browser for the double-submit check.
    """

    __tablename__ = "auth_session"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_auth_session_token_hash"),
        CheckConstraint("mfa_attempts >= 0", name="ck_auth_session_mfa_attempts"),
        Index("ix_auth_session_user_id", "user_id"),
        Index("ix_auth_session_expires_at", "expires_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    csrf_token: Mapped[str] = mapped_column(String(128), nullable=False)
    mfa_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    mfa_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    last_seen_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    def __repr__(self) -> str:
        return f"UserSession(id={self.id!r}, user_id={self.user_id!r})"


class RoleAssignment(Base):
    """A role granted to a user."""

    __tablename__ = "auth_role_assignment"
    __table_args__ = (
        UniqueConstraint("user_id", "role", name="uq_auth_role_assignment_user_role"),
        CheckConstraint(f"role IN ({_ROLE_VALUES})", name="ck_auth_role_assignment_role"),
        Index("ix_auth_role_assignment_user_id", "user_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="CASCADE"),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(String(32), nullable=False)
    granted_by_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    granted_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    scopes: Mapped[list[RoleAssignmentScope]] = relationship(
        "RoleAssignmentScope",
        back_populates="assignment",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"RoleAssignment(user_id={self.user_id!r}, role={self.role!r})"


class RoleAssignmentScope(Base):
    """A degree scope attached to a role assignment."""

    __tablename__ = "auth_role_assignment_scope"
    __table_args__ = (Index("ix_auth_role_assignment_scope_degree_id", "degree_id"),)

    assignment_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("auth_role_assignment.id", ondelete="CASCADE"),
        primary_key=True,
    )
    degree_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("degree.id", ondelete="RESTRICT"),
        primary_key=True,
    )

    assignment: Mapped[RoleAssignment] = relationship(
        "RoleAssignment",
        back_populates="scopes",
        lazy="joined",
    )

    def __repr__(self) -> str:
        return (
            f"RoleAssignmentScope(assignment_id={self.assignment_id!r}, "
            f"degree_id={self.degree_id!r})"
        )


class MfaPolicy(Base):
    """Global MFA requirement for a role cohort."""

    __tablename__ = "auth_mfa_policy"
    __table_args__ = (
        CheckConstraint("audience IN ('CLERKS')", name="ck_auth_mfa_policy_audience"),
        CheckConstraint("version >= 1", name="ck_auth_mfa_policy_version"),
    )

    audience: Mapped[str] = mapped_column(String(32), primary_key=True)
    required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    updated_by_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    __mapper_args__ = {"version_id_col": version}

    def __repr__(self) -> str:
        return f"MfaPolicy(audience={self.audience!r}, required={self.required!r})"


class AuthToken(Base):
    """A single-use activation or password-reset token."""

    __tablename__ = "auth_token"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_auth_token_token_hash"),
        CheckConstraint(f"purpose IN ({_PURPOSE_VALUES})", name="ck_auth_token_purpose"),
        Index("ix_auth_token_user_purpose", "user_id", "purpose"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="CASCADE"),
        nullable=False,
    )
    purpose: Mapped[str] = mapped_column(String(24), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    created_by_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("auth_user.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    def __repr__(self) -> str:
        return f"AuthToken(id={self.id!r}, user_id={self.user_id!r}, purpose={self.purpose!r})"
