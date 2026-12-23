"""File validation rules and deferred inspection port for submissions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from backend.shared.domain import SubmissionFileKind
from backend.shared.text_limits import FILE_MAX_CHARS

_HEAD_BYTES = 1024
_TAIL_BYTES = 1024


class FileValidationError(Exception):
    """A diagnostic validation failure mapped to a stable API problem."""

    def __init__(
        self,
        field: str,
        message: str,
        *,
        status_code: int = 422,
        code: str = "SUBMISSION_VALIDATION_FAILED",
    ) -> None:
        super().__init__(message)
        self.field = field
        self.message = message
        self.status_code = status_code
        self.code = code


class FileInspectionError(Exception):
    """The inspection port rejected a file after built-in validation."""

    def __init__(self, message: str = "The file could not be inspected.") -> None:
        super().__init__(message)
        self.message = message


@dataclass(frozen=True)
class FileInspectionContext:
    """Input passed to a deferred inspection adapter."""

    kind: SubmissionFileKind
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    temp_path: Path
    attempt_id: str
    thesis_id: str

    @property
    def size(self) -> int:
        return self.size_bytes

    @property
    def original_filename(self) -> str:
        return self.filename


class FileInspectionPort:
    """Extension point for deferred archive/AV inspection."""

    def inspect(self, context: FileInspectionContext) -> None:
        raise NotImplementedError


class NoInspectionPort(FileInspectionPort):
    """Phase 3 default: no archive or malware inspection adapter."""

    def inspect(self, context: FileInspectionContext) -> None:
        del context
        return None


def normalize_filename(raw: str | None) -> str:
    """Reduce a client filename to a safe basename."""

    value = (raw or "").replace("\\", "/").split("/")[-1]
    if not value:
        raise FileValidationError("body.manuscript", "The filename is invalid.")
    if any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise FileValidationError("body.manuscript", "The filename is invalid.")
    if len(value) > FILE_MAX_CHARS:
        raise FileValidationError("body.manuscript", "The filename is too long.")
    return value


def normalize_media_type(raw: str | None) -> str:
    return (raw or "").split(";", 1)[0].strip().lower()


def validate_file_identity(
    kind: SubmissionFileKind,
    *,
    filename: str | None,
    media_type: str | None,
) -> tuple[str, str, str]:
    """Validate filename and declared type before streaming the file."""

    field = f"body.{kind.value.lower()}"
    try:
        normalized_name = normalize_filename(filename)
    except FileValidationError as exc:
        raise FileValidationError(field, exc.message, status_code=422) from exc
    normalized_type = normalize_media_type(media_type)
    lower = normalized_name.lower()
    if kind is SubmissionFileKind.MANUSCRIPT:
        if not lower.endswith(".pdf"):
            raise FileValidationError(
                field,
                "The file extension is not allowed.",
                status_code=415,
                code="SUBMISSION_FILE_TYPE_NOT_ALLOWED",
            )
        if normalized_type != "application/pdf":
            raise FileValidationError(
                field,
                "The file type is not allowed.",
                status_code=415,
                code="SUBMISSION_FILE_TYPE_NOT_ALLOWED",
            )
        return normalized_name, "application/pdf", "pdf"
    if lower.endswith(".zip"):
        if normalized_type not in {"application/zip", "application/x-zip-compressed"}:
            raise FileValidationError(
                field,
                "The file type is not allowed.",
                status_code=415,
                code="SUBMISSION_FILE_TYPE_NOT_ALLOWED",
            )
        return normalized_name, "application/zip", "zip"
    if lower.endswith(".tar.gz") or lower.endswith(".tgz"):
        if normalized_type not in {"application/gzip", "application/x-gzip"}:
            raise FileValidationError(
                field,
                "The file type is not allowed.",
                status_code=415,
                code="SUBMISSION_FILE_TYPE_NOT_ALLOWED",
            )
        return normalized_name, "application/gzip", "gzip"
    raise FileValidationError(
        field,
        "The file extension is not allowed.",
        status_code=415,
        code="SUBMISSION_FILE_TYPE_NOT_ALLOWED",
    )


def validate_file_content(
    kind: SubmissionFileKind,
    *,
    family: str,
    temp_path: Path,
    size_bytes: int,
) -> None:
    """Run built-in structure/media content checks on the staged file."""

    field = f"body.{kind.value.lower()}"
    if size_bytes <= 0:
        raise FileValidationError(field, "The file is empty.")
    try:
        with temp_path.open("rb") as handle:
            head = handle.read(_HEAD_BYTES)
            handle.seek(max(0, size_bytes - _TAIL_BYTES))
            tail = handle.read(_TAIL_BYTES)
    except OSError as exc:
        raise FileValidationError(field, "The file could not be validated.") from exc
    if kind is SubmissionFileKind.MANUSCRIPT:
        if b"%PDF-" not in head or b"%%EOF" not in tail:
            raise FileValidationError(field, "The manuscript is not a valid PDF.")
        return
    if family == "zip":
        signatures = (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")
        if not any(head.startswith(signature) for signature in signatures):
            raise FileValidationError(
                field,
                "The file content does not match its declared type.",
            )
        return
    if family == "gzip":
        if not head.startswith(b"\x1f\x8b"):
            raise FileValidationError(
                field,
                "The file content does not match its declared type.",
            )
        return
    raise FileValidationError(field, "The file content does not match its declared type.")


__all__ = [
    "FileInspectionContext",
    "FileInspectionError",
    "FileInspectionPort",
    "FileValidationError",
    "NoInspectionPort",
    "normalize_filename",
    "normalize_media_type",
    "validate_file_content",
    "validate_file_identity",
]
