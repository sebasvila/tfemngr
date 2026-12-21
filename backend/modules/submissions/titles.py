"""Automatic human-readable display filenames for submission files.

``FileObject.original_filename`` remains the immutable provenance value from
the client upload. Display/download names are derived from the submission
context (student, thesis title, call, version, and validated extension) so
every surface presents a short, consistent, ASCII-safe title.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.people.models import Person, Student
from backend.modules.reference.models import DefenceCall
from backend.modules.submissions.models import Submission, SubmissionVersion
from backend.modules.theses.models import Thesis
from backend.shared.domain import SubmissionFileKind

MAX_DISPLAY_FILENAME_LENGTH = 100
_MAX_STUDENT_SLUG = 24
_MAX_TITLE_SLUG = 60
_MAX_CALL_SLUG = 20
_SLUG_SEPARATOR = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class FileTitleContext:
    """Submission context used to compose an automatic display filename."""

    student_name: str
    thesis_title: str
    call_code: str


def _slug(value: str | None) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return _SLUG_SEPARATOR.sub("-", ascii_text).strip("-")


def _truncate(value: str, max_length: int) -> str:
    if max_length <= 0:
        return ""
    if len(value) <= max_length:
        return value
    cut = value[:max_length].rstrip("-")
    if "-" in cut:
        head = cut.rsplit("-", 1)[0].rstrip("-")
        if len(head) >= max_length // 2:
            cut = head
    return cut.rstrip("-")


def _extension(file_kind: SubmissionFileKind, original_filename: str) -> str:
    lower = (original_filename or "").lower()
    if file_kind is SubmissionFileKind.MANUSCRIPT:
        return ".pdf"
    if lower.endswith(".tar.gz"):
        return ".tar.gz"
    if lower.endswith(".tgz"):
        return ".tgz"
    if lower.endswith(".zip"):
        return ".zip"
    return ".bin"


def build_display_filename(
    context: FileTitleContext,
    *,
    version_number: int,
    file_kind: SubmissionFileKind,
    original_filename: str,
) -> str:
    """Build the standard human-readable display/download filename.

    Format: ``<student>_<short-thesis-title>_<call>_v<version>.<extension>``.
    The file kind is carried by the validated extension; the UI keeps showing
    the localized file-kind label beside the filename.
    """

    extension = _extension(file_kind, original_filename)
    call_slug = _truncate(_slug(context.call_code), _MAX_CALL_SLUG) or "call"
    version_part = f"v{version_number}"
    suffix = f"_{call_slug}_{version_part}{extension}"
    budget = MAX_DISPLAY_FILENAME_LENGTH - len(suffix)

    student_slug = _truncate(_slug(context.student_name), _MAX_STUDENT_SLUG) or "student"
    if budget <= len(student_slug) + 2:
        student_slug = _truncate(student_slug, max(1, budget - 2)) or "s"
    title_budget = budget - len(student_slug) - 1
    if title_budget < 1:
        return f"file{suffix}"[:MAX_DISPLAY_FILENAME_LENGTH]
    title_slug = (
        _truncate(
            _slug(context.thesis_title),
            min(_MAX_TITLE_SLUG, title_budget),
        )
        or "thesis"
    )
    if len(title_slug) > title_budget:
        title_slug = _truncate(title_slug, title_budget) or "t"
    return f"{student_slug}_{title_slug}{suffix}"


def load_file_title_context(session: Session, version_id: str) -> FileTitleContext:
    """Resolve the automatic-title context for one submission version."""

    row = session.execute(
        select(Person.first_name, Person.last_name, Thesis.title, DefenceCall.code)
        .select_from(SubmissionVersion)
        .join(Submission, Submission.id == SubmissionVersion.submission_id)
        .join(ThesisAttempt, ThesisAttempt.id == Submission.attempt_id)
        .join(Thesis, Thesis.id == ThesisAttempt.thesis_id)
        .join(Student, Student.id == ThesisAttempt.student_id)
        .join(Person, Person.id == Student.person_id)
        .join(DefenceCall, DefenceCall.id == ThesisAttempt.call_id)
        .where(SubmissionVersion.id == version_id)
    ).first()
    if row is None:
        return FileTitleContext(student_name="", thesis_title="", call_code="")
    first_name, last_name, thesis_title, call_code = row
    return FileTitleContext(
        student_name=f"{first_name or ''} {last_name or ''}".strip(),
        thesis_title=thesis_title or "",
        call_code=call_code or "",
    )


__all__ = [
    "FileTitleContext",
    "MAX_DISPLAY_FILENAME_LENGTH",
    "build_display_filename",
    "load_file_title_context",
]
