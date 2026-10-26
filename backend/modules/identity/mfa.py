"""Time-based one-time password helpers."""

from __future__ import annotations

import pyotp


def new_mfa_secret() -> str:
    """Return a new base32 TOTP secret."""

    return pyotp.random_base32()


def provisioning_uri(secret: str, *, email: str, issuer: str) -> str:
    """Return the otpauth URI rendered into a QR code by the client."""

    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=issuer)


def verify_mfa_code(secret: str, code: str) -> bool:
    """Verify a six-digit TOTP code, accepting one adjacent time step."""

    normalized = code.replace(" ", "").strip()
    if len(normalized) != 6 or not normalized.isdigit():
        return False
    return pyotp.TOTP(secret).verify(normalized, valid_window=1)
