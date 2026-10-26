"""Small cryptographic helpers for secrets stored at rest."""

from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken


class SecretDecryptionError(RuntimeError):
    """Raised when an encrypted value cannot be read with the configured key."""


def _fernet(secret_key: str) -> Fernet:
    key = base64.urlsafe_b64encode(hashlib.sha256(secret_key.encode("utf-8")).digest())
    return Fernet(key)


def encrypt_text(value: str, *, secret_key: str) -> str:
    """Encrypt a short text value with a key derived from the application secret."""

    return _fernet(secret_key).encrypt(value.encode("utf-8")).decode("ascii")


def decrypt_text(value: str, *, secret_key: str) -> str:
    """Decrypt a value produced by :func:`encrypt_text`."""

    try:
        return _fernet(secret_key).decrypt(value.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError) as exc:
        raise SecretDecryptionError("stored secret cannot be decrypted") from exc
