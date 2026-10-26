"""Argon2id password hashing and the local password policy."""

from __future__ import annotations

from dataclasses import dataclass

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from backend.config import Settings

_HASHER = PasswordHasher()
# A fixed valid hash lets the login path spend comparable time when the email
# does not exist. It is never accepted as a real credential.
_DUMMY_HASH = _HASHER.hash("dummy-password-for-timing-only")

_COMMON_PASSWORDS = {
    "123456789012",
    "password1234",
    "passwordpassword",
    "qwerty123456",
    "letmein123456",
    "welcome123456",
    "admin123456",
    "tfemngr123456",
    "changeme123456",
    "iloveyou1234",
    "correcthorsebatterystaple",
}


@dataclass(frozen=True)
class PasswordPolicyIssue:
    """A human-readable password policy violation."""

    field: str
    message: str


class PasswordPolicyViolation(ValueError):
    """Raised when a proposed password does not satisfy the local policy."""

    def __init__(self, issues: list[PasswordPolicyIssue]) -> None:
        super().__init__("password does not satisfy the password policy")
        self.issues = issues


def hash_password(password: str) -> str:
    """Hash a password with Argon2id and a fresh salt."""

    return _HASHER.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    """Return whether a password matches a stored Argon2id hash."""

    if not password_hash:
        return False
    try:
        return _HASHER.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def verify_dummy_password(password: str) -> None:
    """Spend password-verification time for a missing or unusable account."""

    verify_password(password, _DUMMY_HASH)


def password_needs_rehash(password_hash: str) -> bool:
    """Return whether the stored hash should be upgraded after a login."""

    try:
        return _HASHER.check_needs_rehash(password_hash)
    except InvalidHashError:
        return True


def validate_password(password: str, *, settings: Settings) -> None:
    """Validate a proposed password and raise all policy violations together."""

    issues: list[PasswordPolicyIssue] = []
    if len(password) < settings.password_min_length:
        issues.append(
            PasswordPolicyIssue(
                field="password",
                message=f"Use at least {settings.password_min_length} characters.",
            )
        )
    if len(password) > settings.password_max_length:
        issues.append(
            PasswordPolicyIssue(
                field="password",
                message=f"Use no more than {settings.password_max_length} characters.",
            )
        )

    classes = sum(
        (
            any(character.islower() for character in password),
            any(character.isupper() for character in password),
            any(character.isdigit() for character in password),
            any(not character.isalnum() for character in password),
        )
    )
    if classes < 3:
        issues.append(
            PasswordPolicyIssue(
                field="password",
                message="Combine at least three of upper case, lower case, digits, and symbols.",
            )
        )
    if password.lower() in _COMMON_PASSWORDS:
        issues.append(
            PasswordPolicyIssue(
                field="password",
                message="This password is too common; choose a unique passphrase.",
            )
        )
    if issues:
        raise PasswordPolicyViolation(issues)
