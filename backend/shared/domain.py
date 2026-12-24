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


class ThesisVisibleState(StrEnum):
    """One teacher-facing state for every thesis surface."""

    STUDENT_AGREEMENT_PENDING = "STUDENT_AGREEMENT_PENDING"
    AWAITING_INSCRIPTION = "AWAITING_INSCRIPTION"
    ENROLMENT_PENDING = "ENROLMENT_PENDING"
    SUBMISSION_PENDING = "SUBMISSION_PENDING"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED_FOR_DEFENCE = "APPROVED_FOR_DEFENCE"
    DEFENDED = "DEFENDED"
    CLOSED = "CLOSED"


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
    THESIS_INSCRIPTION_CORRECTED = "THESIS_INSCRIPTION_CORRECTED"
    ELIGIBILITY_RECORDED = "ELIGIBILITY_RECORDED"
    ELIGIBILITY_CORRECTED = "ELIGIBILITY_CORRECTED"
    ENROLMENT_CONFIRMED = "ENROLMENT_CONFIRMED"
    ENROLMENT_REACTIVATED = "ENROLMENT_REACTIVATED"
    ENROLMENT_CANCELLED = "ENROLMENT_CANCELLED"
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


class RoomBlackoutScope(StrEnum):
    """Target set for creating room blackouts."""

    SLOTS = "SLOTS"
    DAY = "DAY"
    CALL = "CALL"


class EligibilityResult(StrEnum):
    """Official Registrar's Office eligibility result."""

    ELIGIBLE = "ELIGIBLE"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"


class EligibilitySource(StrEnum):
    """Origin of an official eligibility decision."""

    REGISTRAR_RESULT = "REGISTRAR_RESULT"
    REGISTRAR_ENROLMENT_RECONCILIATION = "REGISTRAR_ENROLMENT_RECONCILIATION"


class ThesisAttemptStatus(StrEnum):
    """Lifecycle of an enrolment attempt."""

    ENROLLED = "ENROLLED"
    UNDER_REVIEW = "UNDER_REVIEW"
    APPROVED_FOR_DEFENCE = "APPROVED_FOR_DEFENCE"
    DEFENDED = "DEFENDED"
    EXPIRED = "EXPIRED"
    CLOSED = "CLOSED"
    CANCELLED = "CANCELLED"


class TermEnrolmentStatus(StrEnum):
    """Lifecycle of the student–thesis–term enrolment aggregate."""

    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"
    EXPIRED = "EXPIRED"
    CANCELLED = "CANCELLED"


class ThesisAttemptEnrolmentSource(StrEnum):
    """How an enrolment attempt entered its call."""

    ORDINARY = "ORDINARY"
    LATE_ORDINARY = "LATE_ORDINARY"
    ADDITIONAL = "ADDITIONAL"


class ThesisTermOutcomeStatus(StrEnum):
    """Term-level academic outcome for a thesis."""

    PENDING = "PENDING"
    EVALUATED = "EVALUATED"
    NO_DEFENCE = "NO_DEFENCE"
    ADMINISTRATIVE_EXCEPTION = "ADMINISTRATIVE_EXCEPTION"


class SubmissionStatus(StrEnum):
    """Lifecycle of a thesis attempt submission."""

    OPEN = "OPEN"
    LOCKED = "LOCKED"


class SubmissionVersionStatus(StrEnum):
    """Lifecycle of one immutable submission version."""

    ACTIVE = "ACTIVE"
    SUPERSEDED = "SUPERSEDED"


class SubmissionFileKind(StrEnum):
    """Files allowed in one submission version."""

    MANUSCRIPT = "MANUSCRIPT"
    AUXILIARY = "AUXILIARY"


class SubmissionCheckType(StrEnum):
    """Mandatory affirmative check declarations."""

    PLAGIARISM = "PLAGIARISM"
    FORMAT = "FORMAT"


class CheckOutcome(StrEnum):
    """Affirmative outcomes available to check declarations."""

    PASSED = "PASSED"
    NO_ISSUE = "NO_ISSUE"


class ReviewRecordingMode(StrEnum):
    """Whether a review value was recorded normally or by exception."""

    NORMAL = "NORMAL"
    EXCEPTIONAL = "EXCEPTIONAL"


class EvaluationSchemeStatus(StrEnum):
    """Version lifecycle for an evaluation scheme."""

    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    RETIRED = "RETIRED"


class RubricKind(StrEnum):
    """Rubric kinds reserved by the evaluation scheme model."""

    ADVISOR = "ADVISOR"
    COMMITTEE_MEMBER = "COMMITTEE_MEMBER"


class EvaluationStatus(StrEnum):
    """Advisor evaluation lifecycle."""

    DRAFT = "DRAFT"
    COMPLETED = "COMPLETED"
    FROZEN = "FROZEN"


class ApprovalKind(StrEnum):
    """Normal approver approval or exceptional Academic Administration approval."""

    NORMAL = "NORMAL"
    EXCEPTIONAL = "EXCEPTIONAL"


class ExceptionalApprovalReasonCategory(StrEnum):
    """Closed categories for an exceptional approval reason."""

    APPROVER_UNAVAILABLE = "APPROVER_UNAVAILABLE"
    CONFLICT_OF_INTEREST = "CONFLICT_OF_INTEREST"
    ADMINISTRATIVE_CONTINGENCY = "ADMINISTRATIVE_CONTINGENCY"
    OTHER = "OTHER"


class SubmissionAccessKind(StrEnum):
    """Sensitive submission and dossier access event kinds."""

    FILE_DOWNLOAD = "FILE_DOWNLOAD"
    REVIEW_VIEW = "REVIEW_VIEW"
    EXCEPTIONAL_REVIEW_VIEW = "EXCEPTIONAL_REVIEW_VIEW"
    DOSSIER_VIEW = "DOSSIER_VIEW"
    DOSSIER_FILE_DOWNLOAD = "DOSSIER_FILE_DOWNLOAD"


class SubmissionAccessRoleScope(StrEnum):
    """Object relationship or oversight role used to authorize a sensitive access."""

    STUDENT_OWNER = "student_owner"
    CURRENT_APPROVER = "current_approver"
    CO_ADVISOR = "co_advisor"
    CURRENT_COMMITTEE = "current_committee"
    VICEDEAN_EXCEPTIONAL = "vicdean_exceptional"
    VICEDEAN_OVERSIGHT = "vicdean_oversight"
    DEGREE_COORDINATOR_OVERSIGHT = "degree_coordinator_oversight"


class AccessGrantRevocationReason(StrEnum):
    """Closed reasons for revoking a dossier access grant."""

    COMMITTEE_REPLACEMENT = "COMMITTEE_REPLACEMENT"


class CommitteeRunScope(StrEnum):
    """Batch scope of a committee run."""

    CALL = "CALL"
    SINGLE_ATTEMPT = "SINGLE_ATTEMPT"


class CommitteeRunTrigger(StrEnum):
    """Reason a committee run was requested."""

    MAIN = "MAIN"
    LATE_ENROLMENT = "LATE_ENROLMENT"
    ADDITIONAL_CALL = "ADDITIONAL_CALL"
    REPLACEMENT = "REPLACEMENT"


class CommitteeRunStatus(StrEnum):
    """Lifecycle of a committee run."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"


class CommitteeStatus(StrEnum):
    """Lifecycle of an appointed committee."""

    ACTIVE = "ACTIVE"
    SUPERSEDED = "SUPERSEDED"
    CANCELLED = "CANCELLED"


class CommitteeMemberRole(StrEnum):
    """Role of one teacher inside a committee."""

    PRESIDENT = "PRESIDENT"
    FIRST_VOCAL = "FIRST_VOCAL"
    SECOND_VOCAL = "SECOND_VOCAL"


class CommitteeIssueStatus(StrEnum):
    """Lifecycle of a teacher-reported committee issue."""

    OPEN = "OPEN"
    REPLACEMENT_PENDING = "REPLACEMENT_PENDING"
    RESOLVED = "RESOLVED"
    DISMISSED = "DISMISSED"
    WITHDRAWN = "WITHDRAWN"


class CommitteeReplacementStatus(StrEnum):
    """Lifecycle of a committee replacement execution."""

    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"


class CommitteeReplacementMode(StrEnum):
    """Replacement timing relative to a firm appointment."""

    PRE_SCHEDULING = "PRE_SCHEDULING"
    POST_SCHEDULING_FIXED = "POST_SCHEDULING_FIXED"
    POST_SCHEDULING_MOVABLE = "POST_SCHEDULING_MOVABLE"


class CommitteeReplacementScope(StrEnum):
    """Whether one member or the full committee is replaced."""

    SINGLE_MEMBER = "SINGLE_MEMBER"
    FULL_COMMITTEE = "FULL_COMMITTEE"


class SchedulingRunScope(StrEnum):
    """Batch scope of a scheduling run."""

    CALL = "CALL"
    SINGLE_ATTEMPT = "SINGLE_ATTEMPT"


class SchedulingRunTrigger(StrEnum):
    """Reason a scheduling run was requested."""

    MAIN = "MAIN"
    LATE_ENROLMENT = "LATE_ENROLMENT"
    ADDITIONAL_CALL = "ADDITIONAL_CALL"


class SchedulingRunStatus(StrEnum):
    """Lifecycle of a scheduling run."""

    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"
    FAILED = "FAILED"


class SchedulingSolverStatus(StrEnum):
    """Terminal status reported by the CP-SAT solver."""

    OPTIMAL = "OPTIMAL"
    FEASIBLE = "FEASIBLE"
    INFEASIBLE = "INFEASIBLE"
    UNKNOWN = "UNKNOWN"


class DefenceAppointmentState(StrEnum):
    """Lifecycle of one defence appointment."""

    PROVISIONAL = "PROVISIONAL"
    CONFIRMED = "CONFIRMED"
    CANCELLED = "CANCELLED"
    SUPERSEDED = "SUPERSEDED"


class DefenceAppointmentSource(StrEnum):
    """Operation that created an appointment row."""

    SCHEDULING_RUN = "SCHEDULING_RUN"
    MANUAL_MOVE = "MANUAL_MOVE"
    MANUAL_RESCHEDULE = "MANUAL_RESCHEDULE"
    REPLACEMENT = "REPLACEMENT"


class DefenceCalendarRoleKind(StrEnum):
    """Why a teacher sees a defence in the personal agenda."""

    COMMITTEE = "COMMITTEE"
    SUPERVISION = "SUPERVISION"


class TopicRequestAccessStatus(StrEnum):
    """Clerk-controlled access to create new topic requests."""

    ALLOWED = "ALLOWED"
    BLOCKED = "BLOCKED"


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
