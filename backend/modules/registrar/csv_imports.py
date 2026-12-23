"""CSV parsing and dry-run validation for registrar imports."""

from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.modules.enrolment.models import EligibilityDecision, ThesisAttempt
from backend.modules.identity import repository as identity_repository
from backend.modules.people import repository as people_repository
from backend.modules.people.models import Person, Student, Teacher
from backend.modules.reference.models import AcademicYear, DefenceCall, Degree, KnowledgeArea, Term
from backend.modules.registrar.models import (
    CsvImportBatch,
    CsvImportRow,
    RegistrarTask,
)
from backend.modules.registrar.templates import (
    ELIGIBILITY_TEMPLATE,
    ENROLMENT_TEMPLATE,
    INSCRIPTION_TEMPLATE,
    TEMPLATES_BY_ID,
    CsvTemplate,
)
from backend.modules.theses.models import Thesis, ThesisDegree
from backend.shared.domain import (
    DefenceCallKind,
    RecordStatus,
    RegistrarRejectionReason,
    RegistrarTaskStatus,
    RegistrarTaskType,
    ThesisAttemptStatus,
    ThesisStatus,
)
from backend.shared.text_limits import (
    CODE_MAX_CHARS,
    EMAIL_MAX_CHARS,
    LINE_MAX_CHARS,
    PARAGRAPH_MAX_CHARS,
    REFERENCE_MAX_CHARS,
)

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_ROWS = 10_000
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class CsvFileError(Exception):
    """A file-level validation failure."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


class RowError(Exception):
    """A row-level validation failure."""

    def __init__(self, code: str, field: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.field = field
        self.message = message


@dataclass(frozen=True)
class SubjectLinks:
    task_id: str | None = None
    thesis_id: str | None = None
    student_id: str | None = None
    teacher_id: str | None = None
    person_id: str | None = None
    term_id: str | None = None
    call_id: str | None = None


@dataclass
class RowOutcome:
    row_number: int
    payload: dict[str, str | None]
    status: str
    external_reference: str | None
    error_code: str | None = None
    error_field: str | None = None
    error_message: str | None = None
    links: SubjectLinks = field(default_factory=SubjectLinks)


@dataclass(frozen=True)
class ParsedCsv:
    template: CsvTemplate
    rows: list[tuple[int, dict[str, str | None]]]


def _decode(raw: bytes) -> str:
    if len(raw) > MAX_FILE_BYTES:
        raise CsvFileError("FILE_TOO_LARGE", "The file exceeds the 10 MiB limit.")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise CsvFileError("FILE_ENCODING", "The file is not valid UTF-8.") from exc


def _reader(raw: bytes) -> list[list[str]]:
    text = _decode(raw)
    try:
        return list(csv.reader(io.StringIO(text)))
    except csv.Error as exc:
        raise CsvFileError("FILE_SYNTAX", "The file is not valid CSV.") from exc


def detect_template(raw: bytes) -> CsvTemplate:
    """Detect the template from the header and first data row."""

    rows = _reader(raw)
    if not rows or not any(cell.strip() for cell in rows[0]):
        raise CsvFileError("FILE_EMPTY", "The file is empty.")
    header = [cell.strip() for cell in rows[0]]
    if "template_version" not in header:
        raise CsvFileError(
            "FILE_TEMPLATE_UNKNOWN",
            "The template_version column is missing.",
        )
    version_index = header.index("template_version")
    data = _data_rows(rows)
    if not data:
        raise CsvFileError("FILE_EMPTY", "The file has no data rows.")
    first = data[0]
    if version_index >= len(first) or not first[version_index].strip():
        raise CsvFileError(
            "FILE_TEMPLATE_UNKNOWN",
            "The template_version value is missing.",
        )
    template = TEMPLATES_BY_ID.get(first[version_index].strip())
    if template is None:
        raise CsvFileError(
            "FILE_TEMPLATE_UNKNOWN",
            "The template_version is not recognised.",
        )
    return template


def _data_rows(rows: list[list[str]]) -> list[list[str]]:
    if not rows:
        return []
    data = rows[1:]
    while data and not any(cell.strip() for cell in data[-1]):
        data.pop()
    return data


def parse_csv(raw: bytes, template: CsvTemplate) -> ParsedCsv:
    """Parse and validate the file-level CSV contract."""

    rows = _reader(raw)
    if not rows:
        raise CsvFileError("FILE_EMPTY", "The file is empty.")
    header = tuple(cell.strip() for cell in rows[0])
    if header != template.columns:
        raise CsvFileError(
            "FILE_HEADER",
            "The header does not match the registered template.",
        )
    data = _data_rows(rows)
    if not data:
        raise CsvFileError("FILE_EMPTY", "The file has no data rows.")
    if len(data) > MAX_ROWS:
        raise CsvFileError(
            "FILE_TOO_MANY_ROWS",
            "The file has more than 10,000 data rows.",
        )

    parsed: list[tuple[int, dict[str, str | None]]] = []
    versions: set[str] = set()
    for offset, values in enumerate(data, start=2):
        if not values or not any(cell.strip() for cell in values):
            raise CsvFileError("FILE_SYNTAX", "The file contains a blank data row.")
        if len(values) != len(template.columns):
            raise CsvFileError(
                "FILE_SYNTAX",
                f"Row {offset} does not match the header width.",
            )
        payload = {
            column: (value.strip() or None)
            for column, value in zip(template.columns, values, strict=True)
        }
        version = payload["template_version"]
        if not version:
            raise CsvFileError(
                "FILE_TEMPLATE_UNKNOWN",
                f"Row {offset} is missing its template_version.",
            )
        versions.add(version)
        parsed.append((offset, payload))

    if len(versions) > 1:
        raise CsvFileError(
            "FILE_TEMPLATE_MIXED",
            "The file contains more than one template version.",
        )
    if versions != {template.id}:
        raise CsvFileError(
            "FILE_TEMPLATE_UNKNOWN",
            "The file template version is not the detected version.",
        )
    return ParsedCsv(template=template, rows=parsed)


def _required(payload: dict[str, str | None], field: str, max_length: int | None = None) -> str:
    value = payload.get(field)
    if not value:
        raise RowError("ROW_REQUIRED", field, f"{field} is required.")
    if max_length is not None and len(value) > max_length:
        raise RowError("ROW_INVALID", field, f"{field} is too long.")
    return value


def _optional(
    payload: dict[str, str | None],
    field: str,
    max_length: int | None = None,
) -> str | None:
    value = payload.get(field)
    if value is None:
        return None
    if max_length is not None and len(value) > max_length:
        raise RowError("ROW_INVALID", field, f"{field} is too long.")
    return value


def _enum(value: str, field: str, allowed: set[str]) -> str:
    normalized = value.strip().upper()
    if normalized not in allowed:
        raise RowError("ROW_INVALID", field, f"{field} is not a supported value.")
    return normalized


def _date(value: str, field: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise RowError("ROW_INVALID", field, f"{field} is not an ISO date.") from exc


def _int(value: str, field: str) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise RowError("ROW_INVALID", field, f"{field} is not an integer.") from exc
    if parsed < 1:
        raise RowError("ROW_INVALID", field, f"{field} must be positive.")
    return parsed


def _email(value: str, field: str = "email") -> str:
    normalized = value.strip().lower()
    if not _EMAIL_RE.match(normalized):
        raise RowError("ROW_INVALID", field, "email is not a valid address.")
    return normalized


class ImportValidator:
    """Dry-run validator for one parsed CSV batch."""

    def __init__(self, session: Session, template: CsvTemplate) -> None:
        self.session = session
        self.template = template
        self._cache: dict[str, Any] = {}

    def validate(self, rows: list[tuple[int, dict[str, str | None]]]) -> list[RowOutcome]:
        outcomes: list[RowOutcome] = []
        seen: set[str] = set()
        for row_number, payload in rows:
            external_reference = payload.get("external_reference")
            stored_reference = (
                external_reference
                if external_reference is None or len(external_reference) <= REFERENCE_MAX_CHARS
                else None
            )
            dedupe_value = (
                payload.get("task_id")
                if self.template.id == INSCRIPTION_TEMPLATE.id
                else external_reference
            )
            dedupe_field = (
                "task_id" if self.template.id == INSCRIPTION_TEMPLATE.id else "external_reference"
            )
            if dedupe_value and dedupe_value in seen:
                outcomes.append(
                    RowOutcome(
                        row_number=row_number,
                        payload=payload,
                        status="INVALID",
                        external_reference=stored_reference,
                        error_code="ROW_DUPLICATE_IN_FILE",
                        error_field=dedupe_field,
                        error_message=f"This {dedupe_field} appears earlier in the file.",
                    )
                )
                continue
            if dedupe_value:
                seen.add(dedupe_value)
            try:
                outcome = self._validate_row(row_number, payload)
            except RowError as exc:
                outcome = RowOutcome(
                    row_number=row_number,
                    payload=payload,
                    status="INVALID",
                    external_reference=stored_reference,
                    error_code=exc.code,
                    error_field=exc.field,
                    error_message=exc.message,
                )
            outcomes.append(outcome)
        return outcomes

    def _validate_row(
        self,
        row_number: int,
        payload: dict[str, str | None],
    ) -> RowOutcome:
        external_reference = _required(payload, "external_reference", REFERENCE_MAX_CHARS)
        _optional(payload, "notes", PARAGRAPH_MAX_CHARS)
        prior = (
            self._prior_applied_by_task(payload.get("task_id"))
            if self.template.id == INSCRIPTION_TEMPLATE.id
            else self._prior_applied(external_reference)
        )
        if prior is not None:
            if json.loads(prior.payload_json) == payload:
                return RowOutcome(
                    row_number=row_number,
                    payload=payload,
                    status="NO_OP",
                    external_reference=external_reference,
                    error_code="ROW_ALREADY_APPLIED",
                    error_message="The identical row was already applied.",
                )
            conflict_field = (
                "task_id" if self.template.id == INSCRIPTION_TEMPLATE.id else "external_reference"
            )
            raise RowError(
                "ROW_REFERENCE_CONFLICT",
                conflict_field,
                "This reference was already applied with different content.",
            )
        self._check_supersedes(payload)
        links = self._validate_template(payload)
        return RowOutcome(
            row_number=row_number,
            payload=payload,
            status="VALID",
            external_reference=external_reference,
            links=links,
        )

    def _validate_template(self, payload: dict[str, str | None]) -> SubjectLinks:
        if self.template.id == "inscription-v1":
            return self._inscription(payload)
        if self.template.id == "eligibility-v2":
            return self._eligibility(payload)
        if self.template.id == "enrolment-v1":
            return self._enrolment(payload)
        if self.template.id == "student-onboarding-v1":
            return self._student_onboarding(payload)
        return self._teacher_onboarding(payload)

    def _check_supersedes(self, payload: dict[str, str | None]) -> None:
        reference = payload.get("supersedes_external_reference")
        if not reference:
            return
        if self.template.id in {ELIGIBILITY_TEMPLATE.id, ENROLMENT_TEMPLATE.id}:
            raise RowError(
                "ROW_CORRECTION_REQUIRES_SINGULAR",
                "supersedes_external_reference",
                "Corrections are singular; use the Registrar actions panel.",
            )
        if self._prior_applied(reference) is None:
            raise RowError(
                "ROW_UNKNOWN_REFERENCE",
                "supersedes_external_reference",
                "The superseded reference does not resolve to an applied row.",
            )

    def _prior_applied(self, external_reference: str) -> CsvImportRow | None:
        return self.session.scalar(
            select(CsvImportRow)
            .join(CsvImportBatch, CsvImportBatch.id == CsvImportRow.batch_id)
            .where(
                CsvImportBatch.template_id == self.template.id,
                CsvImportBatch.status == "APPLIED",
                CsvImportRow.external_reference == external_reference,
            )
            .order_by(CsvImportRow.created_at.desc(), CsvImportRow.id.desc())
            .limit(1)
        )

    def _prior_applied_by_task(self, task_id: str | None) -> CsvImportRow | None:
        if not task_id:
            return None
        return self.session.scalar(
            select(CsvImportRow)
            .join(CsvImportBatch, CsvImportBatch.id == CsvImportRow.batch_id)
            .where(
                CsvImportBatch.template_id == self.template.id,
                CsvImportBatch.status == "APPLIED",
                CsvImportRow.task_id == task_id,
            )
            .order_by(CsvImportRow.created_at.desc(), CsvImportRow.id.desc())
            .limit(1)
        )

    def _year(self, code: str | None) -> AcademicYear:
        if not code:
            raise RowError("ROW_REQUIRED", "academic_year_code", "academic_year_code is required.")
        if len(code) > CODE_MAX_CHARS:
            raise RowError("ROW_INVALID", "academic_year_code", "academic_year_code is too long.")
        if code not in self._cache:
            self._cache[code] = self.session.scalar(
                select(AcademicYear).where(AcademicYear.code == code)
            )
        year: AcademicYear | None = self._cache[code]
        if year is None:
            raise RowError(
                "ROW_UNKNOWN_REFERENCE",
                "academic_year_code",
                "The academic year does not exist.",
            )
        if year.status != RecordStatus.ACTIVE.value:
            raise RowError(
                "ROW_INVALID",
                "academic_year_code",
                "The academic year is not active.",
            )
        return year

    def _term(self, year: AcademicYear, code: str | None) -> Term:
        if not code:
            raise RowError("ROW_REQUIRED", "term_code", "term_code is required.")
        if len(code) > CODE_MAX_CHARS:
            raise RowError("ROW_INVALID", "term_code", "term_code is too long.")
        key = f"term:{year.id}:{code}"
        if key not in self._cache:
            self._cache[key] = self.session.scalar(
                select(Term).where(
                    Term.academic_year_id == year.id,
                    Term.code == code,
                )
            )
        term: Term | None = self._cache[key]
        if term is None:
            raise RowError("ROW_UNKNOWN_REFERENCE", "term_code", "The term does not exist.")
        if term.status != RecordStatus.ACTIVE.value:
            raise RowError("ROW_INVALID", "term_code", "The term is not active.")
        return term

    def _call(self, term: Term, code: str | None) -> DefenceCall:
        if not code:
            raise RowError("ROW_REQUIRED", "call_code", "call_code is required.")
        if len(code) > CODE_MAX_CHARS:
            raise RowError("ROW_INVALID", "call_code", "call_code is too long.")
        key = f"call:{term.id}:{code}"
        if key not in self._cache:
            self._cache[key] = self.session.scalar(
                select(DefenceCall).where(
                    DefenceCall.term_id == term.id,
                    DefenceCall.code == code,
                )
            )
        call: DefenceCall | None = self._cache[key]
        if call is None:
            raise RowError("ROW_UNKNOWN_REFERENCE", "call_code", "The call does not exist.")
        if call.status != RecordStatus.ACTIVE.value:
            raise RowError("ROW_INVALID", "call_code", "The call is not active.")
        return call

    def _student(self, registrar_user_id: str | None) -> Student:
        if not registrar_user_id:
            raise RowError(
                "ROW_REQUIRED",
                "student_registrar_user_id",
                "student_registrar_user_id is required.",
            )
        student = people_repository.get_student_by_registrar_user_id(
            self.session,
            registrar_user_id,
        )
        if student is None:
            raise RowError(
                "ROW_UNKNOWN_REFERENCE",
                "student_registrar_user_id",
                "The student does not exist.",
            )
        return student

    def _thesis(self, reference: str | None) -> Thesis:
        if not reference:
            raise RowError(
                "ROW_REQUIRED",
                "thesis_registrar_reference",
                "thesis_registrar_reference is required.",
            )
        rows = list(
            self.session.scalars(
                select(Thesis).where(Thesis.registrar_reference == reference)
            ).all()
        )
        if not rows:
            raise RowError(
                "ROW_UNKNOWN_REFERENCE",
                "thesis_registrar_reference",
                "The thesis does not exist.",
            )
        if len(rows) > 1:
            raise RowError(
                "ROW_RECONCILIATION_REQUIRED",
                "thesis_registrar_reference",
                "The thesis reference is ambiguous.",
            )
        thesis = rows[0]
        if thesis.status != ThesisStatus.INSCRIBED.value:
            raise RowError(
                "ROW_INVALID",
                "thesis_registrar_reference",
                "The thesis is not inscribed.",
            )
        return thesis

    def _scope(self, payload: dict[str, str | None]) -> tuple[AcademicYear, Term, Student, Thesis]:
        year = self._year(payload.get("academic_year_code"))
        term = self._term(year, payload.get("term_code"))
        student = self._student(payload.get("student_registrar_user_id"))
        thesis = self._thesis(payload.get("thesis_registrar_reference"))
        if thesis.student_id != student.id:
            raise RowError(
                "ROW_MISMATCH",
                "student_registrar_user_id",
                "The thesis and student do not match.",
            )
        degree_ids = set(
            self.session.scalars(
                select(ThesisDegree.degree_id).where(ThesisDegree.thesis_id == thesis.id)
            ).all()
        )
        if student.degree_id not in degree_ids:
            raise RowError(
                "ROW_MISMATCH",
                "student_registrar_user_id",
                "The student's degree does not match the thesis.",
            )
        return year, term, student, thesis

    def _degree(self, code: str | None) -> Degree:
        if not code:
            raise RowError("ROW_REQUIRED", "degree_code", "degree_code is required.")
        if len(code) > CODE_MAX_CHARS:
            raise RowError("ROW_INVALID", "degree_code", "degree_code is too long.")
        key = f"degree:{code}"
        if key not in self._cache:
            self._cache[key] = self.session.scalar(select(Degree).where(Degree.code == code))
        degree: Degree | None = self._cache[key]
        if degree is None:
            raise RowError("ROW_UNKNOWN_REFERENCE", "degree_code", "The degree does not exist.")
        if degree.status != RecordStatus.ACTIVE.value:
            raise RowError("ROW_INVALID", "degree_code", "The degree is not active.")
        return degree

    def _area(self, code: str) -> KnowledgeArea:
        if len(code) > CODE_MAX_CHARS:
            raise RowError("ROW_INVALID", "area_codes", "area_codes is too long.")
        key = f"area:{code}"
        if key not in self._cache:
            self._cache[key] = self.session.scalar(
                select(KnowledgeArea).where(KnowledgeArea.code == code)
            )
        area: KnowledgeArea | None = self._cache[key]
        if area is None:
            raise RowError(
                "ROW_UNKNOWN_REFERENCE",
                "area_codes",
                "A knowledge area does not exist.",
            )
        if area.status != RecordStatus.ACTIVE.value:
            raise RowError("ROW_INVALID", "area_codes", "A knowledge area is not active.")
        return area

    def _eligibility(self, payload: dict[str, str | None]) -> SubjectLinks:
        _year, student, thesis = self._eligibility_scope(payload)
        result = _enum(_required(payload, "result"), "result", {"ELIGIBLE", "NOT_ELIGIBLE"})
        reason_code = _optional(payload, "reason_code", 40)
        reason_text = _optional(payload, "reason_text", PARAGRAPH_MAX_CHARS)
        if result == "NOT_ELIGIBLE":
            if reason_code is None:
                raise RowError(
                    "ROW_REASON_REQUIRED",
                    "reason_code",
                    "A negative eligibility result requires a reason_code.",
                )
            _enum(
                reason_code,
                "reason_code",
                {"NOT_ENROLLED", "ACADEMIC_STATE", "MISSING_REQUIREMENTS", "OTHER"},
            )
            if reason_code.upper() == "OTHER" and reason_text is None:
                raise RowError(
                    "ROW_REASON_REQUIRED",
                    "reason_text",
                    "reason_text is required when reason_code is OTHER.",
                )
        elif reason_code is not None or reason_text is not None:
            raise RowError(
                "ROW_INVALID",
                "reason_code",
                "A positive result cannot carry a rejection reason.",
            )
        _date(_required(payload, "decided_on"), "decided_on")
        current = self.session.scalar(
            select(EligibilityDecision.id)
            .where(
                EligibilityDecision.thesis_id == thesis.id,
                EligibilityDecision.superseded_by_id.is_(None),
            )
            .limit(1)
        )
        if current is not None:
            raise RowError(
                "ROW_CURRENT_DECISION_EXISTS",
                "external_reference",
                "A current decision exists; use the Registrar actions panel to correct it.",
            )
        return SubjectLinks(
            thesis_id=thesis.id,
            student_id=student.id,
            person_id=student.person_id,
            term_id=None,
        )

    def _eligibility_scope(
        self,
        payload: dict[str, str | None],
    ) -> tuple[AcademicYear, Student, Thesis]:
        year = self._year(payload.get("academic_year_code"))
        student = self._student(payload.get("student_registrar_user_id"))
        thesis = self._thesis(payload.get("thesis_registrar_reference"))
        if thesis.student_id != student.id:
            raise RowError(
                "ROW_MISMATCH",
                "student_registrar_user_id",
                "The thesis and student do not match.",
            )
        degree_ids = set(
            self.session.scalars(
                select(ThesisDegree.degree_id).where(ThesisDegree.thesis_id == thesis.id)
            ).all()
        )
        if student.degree_id not in degree_ids:
            raise RowError(
                "ROW_MISMATCH",
                "student_registrar_user_id",
                "The student's degree does not match the thesis.",
            )
        return year, student, thesis

    def _enrolment(self, payload: dict[str, str | None]) -> SubjectLinks:
        _, term, student, thesis = self._scope(payload)
        call = self._call(term, payload.get("call_code"))
        source = _enum(
            _required(payload, "enrolment_source"),
            "enrolment_source",
            {"ORDINARY", "LATE_ORDINARY", "ADDITIONAL"},
        )
        expected_kind = (
            DefenceCallKind.ADDITIONAL.value
            if source == "ADDITIONAL"
            else DefenceCallKind.ORDINARY.value
        )
        if call.kind != expected_kind:
            raise RowError(
                "ROW_INVALID",
                "enrolment_source",
                "The enrolment source does not match the call kind.",
            )
        enrolled_on = _date(_required(payload, "enrolled_on"), "enrolled_on")
        late_reason = _optional(payload, "late_reason", PARAGRAPH_MAX_CHARS)
        if source == "LATE_ORDINARY":
            if late_reason is None:
                raise RowError(
                    "ROW_REASON_REQUIRED",
                    "late_reason",
                    "A late ordinary enrolment requires a reason.",
                )
            if enrolled_on > call.submission_deadline.date():
                raise RowError(
                    "ROW_WINDOW_CLOSED",
                    "enrolled_on",
                    "Late ordinary enrolment is closed after the submission deadline.",
                )
        elif late_reason is not None:
            raise RowError(
                "ROW_INVALID",
                "late_reason",
                "late_reason is only valid for a late ordinary enrolment.",
            )
        elif not (call.enrolment_opens_at.date() <= enrolled_on <= call.enrolment_closes_at.date()):
            raise RowError(
                "ROW_WINDOW_CLOSED",
                "enrolled_on",
                "The confirmation is outside the call's enrolment window.",
            )
        attempt = self.session.scalar(
            select(ThesisAttempt)
            .where(
                ThesisAttempt.thesis_id == thesis.id,
                ThesisAttempt.term_id == term.id,
                ThesisAttempt.call_id == call.id,
            )
            .limit(1)
        )
        if attempt is not None and attempt.status == ThesisAttemptStatus.CANCELLED.value:
            raise RowError(
                "ROW_CORRECTION_REQUIRES_SINGULAR",
                "external_reference",
                "A cancelled attempt must be reactivated from the Registrar actions panel.",
            )
        return SubjectLinks(
            thesis_id=thesis.id,
            student_id=student.id,
            person_id=student.person_id,
            term_id=term.id,
            call_id=call.id,
        )

    def _inscription(self, payload: dict[str, str | None]) -> SubjectLinks:
        task_id = _required(payload, "task_id", 36)
        task_version = _int(_required(payload, "task_version"), "task_version")
        outcome = _enum(
            _required(payload, "outcome"),
            "outcome",
            {"CONFIRMED", "REJECTED"},
        )
        year = self._year(payload.get("academic_year_code"))
        task = self.session.get(RegistrarTask, task_id)
        if task is None:
            raise RowError("ROW_UNKNOWN_REFERENCE", "task_id", "The registrar task does not exist.")
        if task.task_type != RegistrarTaskType.THESIS_INSCRIPTION.value:
            raise RowError("ROW_MISMATCH", "task_id", "The task is not an inscription task.")
        if task.status != RegistrarTaskStatus.PENDING.value:
            raise RowError("ROW_MISMATCH", "task_id", "The inscription task is no longer pending.")
        if task.version != task_version:
            raise RowError("ROW_STALE", "task_version", "The task changed; download it again.")
        if task.academic_year_id is not None and task.academic_year_id != year.id:
            raise RowError(
                "ROW_MISMATCH",
                "academic_year_code",
                "The task belongs to another academic year.",
            )
        if task.thesis_id is None:
            raise RowError("ROW_MISMATCH", "task_id", "The task has no thesis.")
        thesis = self.session.get(Thesis, task.thesis_id)
        if thesis is None:
            raise RowError("ROW_UNKNOWN_REFERENCE", "task_id", "The task thesis does not exist.")
        student_registrar_id = payload.get("student_registrar_user_id")
        if student_registrar_id:
            student = self._student(student_registrar_id)
            if student.id != thesis.student_id:
                raise RowError(
                    "ROW_MISMATCH",
                    "student_registrar_user_id",
                    "The student does not match the task thesis.",
                )
        thesis_id = payload.get("thesis_id")
        if thesis_id and thesis_id != thesis.id:
            raise RowError("ROW_MISMATCH", "thesis_id", "The thesis does not match the task.")
        rejection_reason = _optional(payload, "rejection_reason", 40)
        notes = _optional(payload, "notes", PARAGRAPH_MAX_CHARS)
        if outcome == "REJECTED":
            if rejection_reason is None:
                raise RowError(
                    "ROW_REASON_REQUIRED",
                    "rejection_reason",
                    "A rejection reason is required.",
                )
            _enum(
                rejection_reason,
                "rejection_reason",
                {reason.value for reason in RegistrarRejectionReason},
            )
            if notes is None:
                raise RowError(
                    "ROW_REASON_REQUIRED",
                    "notes",
                    "Notes are required when rejecting.",
                )
        elif rejection_reason is not None:
            raise RowError(
                "ROW_INVALID",
                "rejection_reason",
                "A rejection reason is only valid when rejecting.",
            )
        return SubjectLinks(
            task_id=task.id,
            thesis_id=thesis.id,
            student_id=thesis.student_id,
        )

    def _student_onboarding(self, payload: dict[str, str | None]) -> SubjectLinks:
        identity = self._identity(payload)
        self._degree(payload.get("degree_code"))
        student = identity["student"]
        return SubjectLinks(
            student_id=student.id if student is not None else None,
            person_id=identity["person"].id if identity["person"] is not None else None,
        )

    def _teacher_onboarding(self, payload: dict[str, str | None]) -> SubjectLinks:
        identity = self._identity(payload, employee=True)
        _optional(payload, "department", LINE_MAX_CHARS)
        _enum(
            _required(payload, "full_time"),
            "full_time",
            {"YES", "NO"},
        )
        area_codes = _split_codes(payload.get("area_codes"), "area_codes")
        for area_code in area_codes:
            self._area(area_code)
        degree_codes = _split_codes(payload.get("degree_codes"), "degree_codes")
        if not degree_codes:
            raise RowError(
                "ROW_REQUIRED",
                "degree_codes",
                "At least one degree code is required.",
            )
        for degree_code in degree_codes:
            self._degree(degree_code)
        teacher = identity["teacher"]
        return SubjectLinks(
            teacher_id=teacher.id if teacher is not None else None,
            person_id=identity["person"].id if identity["person"] is not None else None,
        )

    def _identity(
        self,
        payload: dict[str, str | None],
        *,
        employee: bool = False,
    ) -> dict[str, Any]:
        user_id = _required(payload, "user_id", REFERENCE_MAX_CHARS)
        normalized_login = identity_repository.normalize_login_id(user_id)
        _required(payload, "first_name", CODE_MAX_CHARS)
        _required(payload, "last_name", CODE_MAX_CHARS)
        email = _email(_required(payload, "email", EMAIL_MAX_CHARS))
        _optional(payload, "id_card_number", CODE_MAX_CHARS)

        user = identity_repository.get_user_by_login_id(self.session, user_id)
        by_email = people_repository.get_person_by_email(self.session, email)
        person = user.person if user is not None else None
        if person is not None and by_email is not None and person.id != by_email.id:
            raise RowError(
                "ROW_PROFILE_CONFLICT",
                "user_id",
                "The user ID and email resolve to different people.",
            )
        if person is None:
            person = by_email
        if person is not None and person.external_person is not None:
            raise RowError(
                "ROW_PROFILE_CONFLICT",
                "email",
                "An external-only person cannot receive this profile.",
            )
        if (
            person is not None
            and person.account is not None
            and person.account.login_id != normalized_login
        ):
            raise RowError(
                "ROW_PROFILE_CONFLICT",
                "user_id",
                "The matched person has a different login ID.",
            )

        student: Student | None = None
        teacher: Teacher | None = None
        if employee:
            employee_id = _optional(payload, "employee_id", REFERENCE_MAX_CHARS)
            if employee_id:
                teacher = self.session.scalar(
                    select(Teacher).where(Teacher.employee_id == employee_id)
                )
            if teacher is not None:
                self._require_same_person(person, teacher.person, "employee_id")
                person = person or teacher.person
        else:
            student = people_repository.get_student_by_registrar_user_id(
                self.session,
                _required(payload, "registrar_user_id", REFERENCE_MAX_CHARS),
            )
            if student is not None:
                self._require_same_person(person, student.person, "registrar_user_id")
                person = person or student.person

        if person is not None:
            if student is None:
                student = person.student
            if teacher is None:
                teacher = person.teacher

        return {"person": person, "student": student, "teacher": teacher}

    @staticmethod
    def _require_same_person(person: Person | None, matched: Person, field: str) -> None:
        if person is not None and person.id != matched.id:
            raise RowError(
                "ROW_PROFILE_CONFLICT",
                field,
                "The profile identifier belongs to a different person.",
            )


def _split_codes(value: str | None, field: str) -> list[str]:
    if not value:
        return []
    parts = [part.strip() for part in value.split(";") if part.strip()]
    if len(parts) > 50:
        raise RowError("ROW_INVALID", field, f"{field} has too many values.")
    return parts
