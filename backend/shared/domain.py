"""Shared domain enumerations used by reference data and people records."""

from __future__ import annotations

from enum import StrEnum


class RecordStatus(StrEnum):
    """Lifecycle state shared by editable foundation records."""

    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class ProfileKind(StrEnum):
    """The four institutional profiles a Person may hold."""

    STAFF = "STAFF"
    TEACHER = "TEACHER"
    STUDENT = "STUDENT"
    EXTERNAL = "EXTERNAL"


class DegreeLevel(StrEnum):
    """Supported study-programme levels."""

    UNDERGRADUATE = "UNDERGRADUATE"
    MASTER = "MASTER"


class DegreeKind(StrEnum):
    """Single-degree or first-class double-degree program."""

    SINGLE = "SINGLE"
    DOUBLE = "DOUBLE"


class ThesisModality(StrEnum):
    """Thesis delivery modality."""

    A = "A"
    B = "B"


class ThesisTopicStatus(StrEnum):
    """Topic lifecycle states."""

    DRAFT = "DRAFT"
    CONFIDENTIALITY_APPROVAL = "CONFIDENTIALITY_APPROVAL"
    OPEN = "OPEN"
    ASSIGNED = "ASSIGNED"


class ConfidentialityReason(StrEnum):
    """Closed confidentiality reason set and its fixed window."""

    NON_ANONYMIZABLE_PERSONAL_DATA = "NON_ANONYMIZABLE_PERSONAL_DATA"
    CONFIDENTIAL_INDUSTRY_CONTRACT = "CONFIDENTIAL_INDUSTRY_CONTRACT"
    INVENTION_OR_PATENT = "INVENTION_OR_PATENT"


class ConfidentialityStatus(StrEnum):
    """Confidentiality request decision states."""

    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    WITHDRAWN = "WITHDRAWN"


class TopicRequestStatus(StrEnum):
    """Student topic-request lifecycle."""

    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class TopicRequestClosedReason(StrEnum):
    """Why a topic request was closed without an owner decision."""

    TOPIC_ASSIGNED_OTHER = "TOPIC_ASSIGNED_OTHER"


class ThesisStatus(StrEnum):
    """Thesis lifecycle states."""

    DRAFT = "DRAFT"
    AGREED = "AGREED"
    PENDING_REGISTRAR_INSCRIPTION = "PENDING_REGISTRAR_INSCRIPTION"
    INSCRIBED = "INSCRIBED"
    REGISTRAR_INSCRIPTION_REJECTED = "REGISTRAR_INSCRIPTION_REJECTED"
    CANCELLED = "CANCELLED"


class ThesisSupervisorRole(StrEnum):
    """Supervisor relationship role."""

    ADVISOR = "ADVISOR"
    CO_ADVISOR = "CO_ADVISOR"
    TUTOR = "TUTOR"


class ThesisDegreeKind(StrEnum):
    """Primary degree or one of its DDST base-degree snapshots."""

    PRIMARY = "PRIMARY"
    BASE = "BASE"


class RegistrarTaskType(StrEnum):
    """Work sent to or processed through the registrar console."""

    THESIS_INSCRIPTION = "THESIS_INSCRIPTION"
    ELIGIBILITY_IMPORT = "ELIGIBILITY_IMPORT"
    ENROLMENT_IMPORT = "ENROLMENT_IMPORT"
    PEOPLE_IMPORT = "PEOPLE_IMPORT"
    RECONCILIATION = "RECONCILIATION"


class RegistrarTaskStatus(StrEnum):
    """Lifecycle of a registrar task."""

    PENDING = "PENDING"
    CLAIMED = "CLAIMED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class RegistrarTaskItemType(StrEnum):
    """One typed row of bulk registrar work."""

    ELIGIBILITY_RESULT = "ELIGIBILITY_RESULT"
    ENROLMENT_CONFIRMATION = "ENROLMENT_CONFIRMATION"
    LATE_ENROLMENT = "LATE_ENROLMENT"
    STUDENT_ONBOARDING = "STUDENT_ONBOARDING"
    TEACHER_ONBOARDING = "TEACHER_ONBOARDING"
    RECONCILIATION = "RECONCILIATION"


class RegistrarTaskItemStatus(StrEnum):
    """Outcome of one registrar task item."""

    PENDING = "PENDING"
    APPLIED = "APPLIED"
    NO_OP = "NO_OP"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    CANCELLED = "CANCELLED"


class RegistrarEventType(StrEnum):
    """Inbound registrar facts reflected by a clerk."""

    THESIS_INSCRIPTION_CONFIRMED = "THESIS_INSCRIPTION_CONFIRMED"
    THESIS_INSCRIPTION_REJECTED = "THESIS_INSCRIPTION_REJECTED"
    ELIGIBILITY_RECORDED = "ELIGIBILITY_RECORDED"
    ENROLMENT_CONFIRMED = "ENROLMENT_CONFIRMED"
    STUDENT_ONBOARDED = "STUDENT_ONBOARDED"
    TEACHER_ONBOARDED = "TEACHER_ONBOARDED"


class RegistrarEventStatus(StrEnum):
    """Application status of a registrar event."""

    RECEIVED = "RECEIVED"
    APPLIED = "APPLIED"
    REJECTED = "REJECTED"
    RECONCILIATION = "RECONCILIATION"


class RegistrarOutcome(StrEnum):
    """Clerk-recorded result for an inscription task."""

    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"


class RegistrarRejectionReason(StrEnum):
    """Structured reasons for a registrar inscription rejection."""

    STUDENT_NOT_ELIGIBLE = "STUDENT_NOT_ELIGIBLE"
    THESIS_DATA_MISMATCH = "THESIS_DATA_MISMATCH"
    ACADEMIC_YEAR_INVALID = "ACADEMIC_YEAR_INVALID"
    OTHER = "OTHER"


class DefenceCallKind(StrEnum):
    """Defence call categories inside an academic term."""

    ORDINARY = "ORDINARY"
    ADDITIONAL = "ADDITIONAL"


class StudentAcademicStatus(StrEnum):
    """Academic condition of a student, separate from profile enablement."""

    ENROLLED = "ENROLLED"
    TFE_PENDING_ENROLMENT = "TFE_PENDING_ENROLMENT"
    SUSPENDED = "SUSPENDED"
    ON_LEAVE = "ON_LEAVE"
    GRADUATED = "GRADUATED"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"


class TeacherAvailabilityReason(StrEnum):
    """Reason for setting a teacher aside for a term or call."""

    LEAVE = "LEAVE"
    SABBATICAL = "SABBATICAL"
    REDUCED_LOAD = "REDUCED_LOAD"
    OTHER = "OTHER"


class TeacherAvailabilityStatus(StrEnum):
    """Lifecycle of a teacher availability exclusion."""

    ACTIVE = "ACTIVE"
    CANCELLED = "CANCELLED"
