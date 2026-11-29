"""Code-defined CSV templates for registrar bulk exchange."""

from __future__ import annotations

from dataclasses import dataclass

from backend.modules.identity.roles import Permission


@dataclass(frozen=True)
class CsvTemplate:
    """One versioned registrar CSV template."""

    id: str
    filename: str
    permission: Permission
    columns: tuple[str, ...]

    @property
    def header(self) -> tuple[str, ...]:
        return self.columns


ELIGIBILITY_TEMPLATE = CsvTemplate(
    id="eligibility-v1",
    filename="tfemngr-eligibility-v1.csv",
    permission=Permission.ELIGIBILITY_IMPORT,
    columns=(
        "template_version",
        "external_reference",
        "academic_year_code",
        "term_code",
        "student_registrar_user_id",
        "thesis_registrar_reference",
        "result",
        "reason_code",
        "reason_text",
        "decided_on",
        "supersedes_external_reference",
        "notes",
    ),
)

ENROLMENT_TEMPLATE = CsvTemplate(
    id="enrolment-v1",
    filename="tfemngr-enrolment-v1.csv",
    permission=Permission.ENROLMENT_IMPORT,
    columns=(
        "template_version",
        "external_reference",
        "academic_year_code",
        "term_code",
        "call_code",
        "student_registrar_user_id",
        "thesis_registrar_reference",
        "enrolment_source",
        "enrolled_on",
        "late_reason",
        "supersedes_external_reference",
        "notes",
    ),
)

INSCRIPTION_TEMPLATE = CsvTemplate(
    id="inscription-v1",
    filename="tfemngr-inscription-v1.csv",
    permission=Permission.REGISTRAR_TASK_COMPLETE,
    columns=(
        "template_version",
        "task_id",
        "task_version",
        "outcome",
        "academic_year_code",
        "external_reference",
        "rejection_reason",
        "notes",
        "student_registrar_user_id",
        "thesis_id",
    ),
)

STUDENT_ONBOARDING_TEMPLATE = CsvTemplate(
    id="student-onboarding-v1",
    filename="tfemngr-student-onboarding-v1.csv",
    permission=Permission.PEOPLE_IMPORT,
    columns=(
        "template_version",
        "external_reference",
        "user_id",
        "first_name",
        "last_name",
        "email",
        "id_card_number",
        "registrar_user_id",
        "degree_code",
        "notes",
    ),
)

TEACHER_ONBOARDING_TEMPLATE = CsvTemplate(
    id="teacher-onboarding-v1",
    filename="tfemngr-teacher-onboarding-v1.csv",
    permission=Permission.PEOPLE_IMPORT,
    columns=(
        "template_version",
        "external_reference",
        "user_id",
        "first_name",
        "last_name",
        "email",
        "id_card_number",
        "employee_id",
        "full_time",
        "department",
        "area_codes",
        "degree_codes",
        "notes",
    ),
)

TEMPLATES: tuple[CsvTemplate, ...] = (
    INSCRIPTION_TEMPLATE,
    ELIGIBILITY_TEMPLATE,
    ENROLMENT_TEMPLATE,
    STUDENT_ONBOARDING_TEMPLATE,
    TEACHER_ONBOARDING_TEMPLATE,
)

TEMPLATES_BY_ID: dict[str, CsvTemplate] = {template.id: template for template in TEMPLATES}

IMPORT_PERMISSIONS = frozenset(
    {
        Permission.REGISTRAR_TASK_COMPLETE,
        Permission.ELIGIBILITY_IMPORT,
        Permission.ENROLMENT_IMPORT,
        Permission.PEOPLE_IMPORT,
    }
)
