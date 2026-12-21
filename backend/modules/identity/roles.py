"""Application roles and their static permission matrix.

Roles are deliberately code-defined in Phase 0. They are stored as text on
role assignments so a later module can add role metadata without coupling the
authorization rules to database rows.
"""

from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    """Roles available to the application.

    ``TEACHER``, ``CLERK_PLAIN`` and ``STUDENT`` are effective baseline roles
    derived from profiles. They are never stored as role assignments.
    """

    SUPERUSER = "SUPERUSER"
    CLERK_ADMIN = "CLERK_ADMIN"
    CLERK_PLAIN = "CLERK_PLAIN"
    VICEDEAN = "VICEDEAN"
    TEACHER = "TEACHER"
    DEGREE_COORDINATOR = "DEGREE_COORDINATOR"
    STUDENT = "STUDENT"


OPTIONAL_ROLES = frozenset(
    {
        Role.SUPERUSER,
        Role.CLERK_ADMIN,
        Role.VICEDEAN,
        Role.DEGREE_COORDINATOR,
    }
)

PROFILE_BASELINE_ROLES = {
    "STAFF": Role.CLERK_PLAIN,
    "TEACHER": Role.TEACHER,
    "STUDENT": Role.STUDENT,
}

ROLE_PROFILE_TYPE = {
    Role.SUPERUSER: "STAFF",
    Role.CLERK_ADMIN: "STAFF",
    Role.VICEDEAN: "TEACHER",
    Role.DEGREE_COORDINATOR: "TEACHER",
}


def is_optional_role(role: Role) -> bool:
    """Return whether a role may be stored as an explicit assignment."""

    return role in OPTIONAL_ROLES


class Permission(StrEnum):
    """Capabilities checked by API and application services."""

    USERS_READ = "USERS_READ"
    USERS_MANAGE = "USERS_MANAGE"
    ROLES_MANAGE = "ROLES_MANAGE"
    FOUNDATION_SETTINGS_READ = "FOUNDATION_SETTINGS_READ"
    FOUNDATION_SETTINGS_WRITE = "FOUNDATION_SETTINGS_WRITE"
    AUDIT_READ = "AUDIT_READ"
    REFERENCE_READ = "REFERENCE_READ"
    REFERENCE_WRITE = "REFERENCE_WRITE"
    PEOPLE_READ = "PEOPLE_READ"
    PEOPLE_WRITE = "PEOPLE_WRITE"
    TEACHER_AVAILABILITY_READ = "TEACHER_AVAILABILITY_READ"
    TEACHER_AVAILABILITY_WRITE = "TEACHER_AVAILABILITY_WRITE"
    ROOM_WRITE = "ROOM_WRITE"
    SLOT_WRITE = "SLOT_WRITE"
    BLACKOUT_WRITE = "BLACKOUT_WRITE"
    SCHEDULING_PARAMETER_WRITE = "SCHEDULING_PARAMETER_WRITE"
    OUTBOX_READ = "OUTBOX_READ"
    OUTBOX_MANAGE = "OUTBOX_MANAGE"
    MFA_POLICY_MANAGE = "MFA_POLICY_MANAGE"
    TOPIC_READ = "TOPIC_READ"
    TOPIC_WRITE = "TOPIC_WRITE"
    TOPIC_DECIDE = "TOPIC_DECIDE"
    TOPIC_REQUEST = "TOPIC_REQUEST"
    THESIS_READ = "THESIS_READ"
    THESIS_ACCEPT = "THESIS_ACCEPT"
    REGISTRAR_TASK_READ = "REGISTRAR_TASK_READ"
    REGISTRAR_TASK_COMPLETE = "REGISTRAR_TASK_COMPLETE"
    INSCRIPTION_CORRECTION = "INSCRIPTION_CORRECTION"
    REGISTRAR_EVENT_APPLY = "REGISTRAR_EVENT_APPLY"
    ELIGIBILITY_IMPORT = "ELIGIBILITY_IMPORT"
    ENROLMENT_IMPORT = "ENROLMENT_IMPORT"
    PEOPLE_IMPORT = "PEOPLE_IMPORT"
    ELIGIBILITY_RECORD = "ELIGIBILITY_RECORD"
    ELIGIBILITY_CORRECTION = "ELIGIBILITY_CORRECTION"
    ENROLMENT_CONFIRM = "ENROLMENT_CONFIRM"
    ENROLMENT_CORRECTION = "ENROLMENT_CORRECTION"
    ELIGIBILITY_RUN = "ELIGIBILITY_RUN"
    ELIGIBILITY_READ = "ELIGIBILITY_READ"
    ENROLMENT_READ = "ENROLMENT_READ"
    ENROLMENT_CANCEL = "ENROLMENT_CANCEL"
    TERM_CALENDAR_READ = "TERM_CALENDAR_READ"
    TERM_ENROLMENT_READ = "TERM_ENROLMENT_READ"
    TERM_ENROLMENT_CORRECTION = "TERM_ENROLMENT_CORRECTION"
    SUBMISSION_READ_SELF = "SUBMISSION_READ_SELF"
    SUBMISSION_UPLOAD = "SUBMISSION_UPLOAD"
    SUBMISSION_DOWNLOAD_SELF = "SUBMISSION_DOWNLOAD_SELF"
    SUBMISSION_APPROVER_READ = "SUBMISSION_APPROVER_READ"
    SUBMISSION_CO_ADVISOR_READ = "SUBMISSION_CO_ADVISOR_READ"
    SUBMISSION_OPERATIONAL_READ = "SUBMISSION_OPERATIONAL_READ"
    SUBMISSION_REVIEW = "SUBMISSION_REVIEW"
    CHECK_RECORD = "CHECK_RECORD"
    SUBMISSION_APPROVE = "SUBMISSION_APPROVE"
    SUBMISSION_EXCEPTIONAL_APPROVAL = "SUBMISSION_EXCEPTIONAL_APPROVAL"
    EVALUATION_SCHEME_READ = "EVALUATION_SCHEME_READ"
    EVALUATION_SCHEME_WRITE = "EVALUATION_SCHEME_WRITE"
    SUBMISSION_DOSSIER_READ = "SUBMISSION_DOSSIER_READ"
    SUBMISSION_DOSSIER_DOWNLOAD = "SUBMISSION_DOSSIER_DOWNLOAD"
    SUBMISSION_ACCESS_LOG_READ = "SUBMISSION_ACCESS_LOG_READ"
    COMMITTEE_READ = "COMMITTEE_READ"
    COMMITTEE_MANAGE_READ = "COMMITTEE_MANAGE_READ"
    COMMITTEE_RUN = "COMMITTEE_RUN"
    COMMITTEE_ISSUE = "COMMITTEE_ISSUE"
    COMMITTEE_ISSUE_DECIDE = "COMMITTEE_ISSUE_DECIDE"
    COMMITTEE_REPLACE = "COMMITTEE_REPLACE"
    SCHEDULING_READ = "SCHEDULING_READ"
    SCHEDULING_MANAGE_READ = "SCHEDULING_MANAGE_READ"
    SCHEDULING_RUN = "SCHEDULING_RUN"
    SCHEDULING_CONFIRM = "SCHEDULING_CONFIRM"
    SCHEDULING_MOVE = "SCHEDULING_MOVE"
    SCHEDULING_RESCHEDULE = "SCHEDULING_RESCHEDULE"
    CONFIDENTIALITY_REQUEST = "CONFIDENTIALITY_REQUEST"
    CONFIDENTIALITY_DECIDE = "CONFIDENTIALITY_DECIDE"


ROLE_LABELS: dict[Role, str] = {
    Role.SUPERUSER: "Superuser",
    Role.CLERK_ADMIN: "Clerk administrator",
    Role.CLERK_PLAIN: "Clerk",
    Role.VICEDEAN: "Vice-dean",
    Role.TEACHER: "Teacher",
    Role.DEGREE_COORDINATOR: "Degree coordinator",
    Role.STUDENT: "Student",
}

ROLE_DESCRIPTIONS: dict[Role, str] = {
    Role.SUPERUSER: "Full system administration, including bootstrap and user management.",
    Role.CLERK_ADMIN: (
        "Manages non-superuser accounts, the clerical workflow, and committee replacements."
    ),
    Role.CLERK_PLAIN: "Performs day-to-day eligibility, enrolment, and scheduling work.",
    Role.VICEDEAN: (
        "Reviews incidences, confidentiality, and corrections, and decides committee issues."
    ),
    Role.TEACHER: "Teaching staff member.",
    Role.DEGREE_COORDINATOR: "Reviews degree-level results and honors decisions.",
    Role.STUDENT: "Student portal access.",
}

_ALL_PERMISSIONS = frozenset(Permission)

ROLE_PERMISSIONS: dict[Role, frozenset[Permission]] = {
    Role.SUPERUSER: _ALL_PERMISSIONS,
    Role.CLERK_ADMIN: frozenset(
        {
            Permission.USERS_READ,
            Permission.USERS_MANAGE,
            Permission.ROLES_MANAGE,
            Permission.FOUNDATION_SETTINGS_READ,
            Permission.AUDIT_READ,
            Permission.REFERENCE_READ,
            Permission.REFERENCE_WRITE,
            Permission.PEOPLE_READ,
            Permission.PEOPLE_WRITE,
            Permission.TEACHER_AVAILABILITY_READ,
            Permission.TEACHER_AVAILABILITY_WRITE,
            Permission.ROOM_WRITE,
            Permission.SLOT_WRITE,
            Permission.BLACKOUT_WRITE,
            Permission.SCHEDULING_PARAMETER_WRITE,
            Permission.OUTBOX_READ,
            Permission.OUTBOX_MANAGE,
            Permission.TOPIC_READ,
            Permission.THESIS_READ,
            Permission.REGISTRAR_TASK_READ,
            Permission.REGISTRAR_TASK_COMPLETE,
            Permission.REGISTRAR_EVENT_APPLY,
            Permission.ELIGIBILITY_IMPORT,
            Permission.ENROLMENT_IMPORT,
            Permission.PEOPLE_IMPORT,
            Permission.ELIGIBILITY_RUN,
            Permission.ELIGIBILITY_READ,
            Permission.ELIGIBILITY_RECORD,
            Permission.ELIGIBILITY_CORRECTION,
            Permission.INSCRIPTION_CORRECTION,
            Permission.ENROLMENT_READ,
            Permission.ENROLMENT_CONFIRM,
            Permission.ENROLMENT_CORRECTION,
            Permission.ENROLMENT_CANCEL,
            Permission.TERM_ENROLMENT_READ,
            Permission.TERM_ENROLMENT_CORRECTION,
            Permission.SUBMISSION_OPERATIONAL_READ,
            Permission.EVALUATION_SCHEME_READ,
            Permission.SUBMISSION_ACCESS_LOG_READ,
            Permission.COMMITTEE_READ,
            Permission.COMMITTEE_MANAGE_READ,
            Permission.COMMITTEE_RUN,
            Permission.COMMITTEE_REPLACE,
            Permission.SCHEDULING_READ,
            Permission.SCHEDULING_MANAGE_READ,
            Permission.SCHEDULING_RUN,
            Permission.SCHEDULING_CONFIRM,
            Permission.SCHEDULING_MOVE,
            Permission.SCHEDULING_RESCHEDULE,
        }
    ),
    Role.CLERK_PLAIN: frozenset(
        {
            Permission.REFERENCE_READ,
            Permission.PEOPLE_READ,
            Permission.TEACHER_AVAILABILITY_READ,
            Permission.TOPIC_READ,
            Permission.THESIS_READ,
            Permission.REGISTRAR_TASK_READ,
            Permission.REGISTRAR_TASK_COMPLETE,
            Permission.REGISTRAR_EVENT_APPLY,
            Permission.ELIGIBILITY_IMPORT,
            Permission.ENROLMENT_IMPORT,
            Permission.PEOPLE_IMPORT,
            Permission.ELIGIBILITY_RUN,
            Permission.ELIGIBILITY_READ,
            Permission.ELIGIBILITY_RECORD,
            Permission.ENROLMENT_READ,
            Permission.ENROLMENT_CONFIRM,
            Permission.TERM_ENROLMENT_READ,
            Permission.SUBMISSION_OPERATIONAL_READ,
            Permission.EVALUATION_SCHEME_READ,
            Permission.COMMITTEE_READ,
            Permission.COMMITTEE_MANAGE_READ,
            Permission.COMMITTEE_RUN,
            Permission.SCHEDULING_READ,
            Permission.SCHEDULING_MANAGE_READ,
            Permission.SCHEDULING_RUN,
            Permission.SCHEDULING_CONFIRM,
            Permission.SCHEDULING_MOVE,
        }
    ),
    Role.VICEDEAN: frozenset(
        {
            Permission.TOPIC_READ,
            Permission.THESIS_READ,
            Permission.TEACHER_AVAILABILITY_READ,
            Permission.CONFIDENTIALITY_DECIDE,
            Permission.ELIGIBILITY_READ,
            Permission.ENROLMENT_READ,
            Permission.TERM_ENROLMENT_READ,
            Permission.SUBMISSION_OPERATIONAL_READ,
            Permission.SUBMISSION_EXCEPTIONAL_APPROVAL,
            Permission.EVALUATION_SCHEME_READ,
            Permission.SUBMISSION_DOSSIER_READ,
            Permission.SUBMISSION_DOSSIER_DOWNLOAD,
            Permission.SUBMISSION_ACCESS_LOG_READ,
            Permission.COMMITTEE_READ,
            Permission.COMMITTEE_ISSUE_DECIDE,
            Permission.SCHEDULING_READ,
        }
    ),
    Role.TEACHER: frozenset(
        {
            Permission.TOPIC_READ,
            Permission.TOPIC_WRITE,
            Permission.TOPIC_DECIDE,
            Permission.TOPIC_REQUEST,
            Permission.THESIS_READ,
            Permission.THESIS_ACCEPT,
            Permission.TEACHER_AVAILABILITY_READ,
            Permission.CONFIDENTIALITY_REQUEST,
            Permission.ENROLMENT_READ,
            Permission.TERM_ENROLMENT_READ,
            Permission.SUBMISSION_APPROVER_READ,
            Permission.SUBMISSION_CO_ADVISOR_READ,
            Permission.SUBMISSION_REVIEW,
            Permission.CHECK_RECORD,
            Permission.SUBMISSION_APPROVE,
            Permission.EVALUATION_SCHEME_READ,
            Permission.SUBMISSION_DOSSIER_READ,
            Permission.SUBMISSION_DOSSIER_DOWNLOAD,
            Permission.COMMITTEE_READ,
            Permission.COMMITTEE_ISSUE,
            Permission.SCHEDULING_READ,
        }
    ),
    Role.DEGREE_COORDINATOR: frozenset(
        {
            Permission.SUBMISSION_DOSSIER_READ,
            Permission.SUBMISSION_DOSSIER_DOWNLOAD,
            Permission.COMMITTEE_READ,
        }
    ),
    Role.STUDENT: frozenset(
        {
            Permission.TOPIC_READ,
            Permission.TOPIC_REQUEST,
            Permission.THESIS_READ,
            Permission.THESIS_ACCEPT,
            Permission.ENROLMENT_READ,
            Permission.TERM_ENROLMENT_READ,
            Permission.TERM_CALENDAR_READ,
            Permission.SUBMISSION_READ_SELF,
            Permission.SUBMISSION_UPLOAD,
            Permission.SUBMISSION_DOWNLOAD_SELF,
            Permission.COMMITTEE_READ,
            Permission.SCHEDULING_READ,
        }
    ),
}

_GRANTABLE_BY: dict[Role, frozenset[Role]] = {
    Role.SUPERUSER: OPTIONAL_ROLES,
    Role.CLERK_ADMIN: frozenset(
        {
            Role.VICEDEAN,
            Role.DEGREE_COORDINATOR,
        }
    ),
}

_SENSITIVE_ROLES = frozenset({Role.SUPERUSER, Role.CLERK_ADMIN})

MFA_MANDATORY_ROLES = frozenset({Role.SUPERUSER, Role.CLERK_ADMIN})
MFA_OPTIONAL_ROLES = frozenset(
    {
        Role.CLERK_PLAIN,
        Role.VICEDEAN,
        Role.TEACHER,
        Role.DEGREE_COORDINATOR,
    }
)
MFA_ELIGIBLE_ROLES = MFA_MANDATORY_ROLES | MFA_OPTIONAL_ROLES


def mfa_eligible_for_roles(roles: set[Role] | frozenset[Role]) -> bool:
    """Return whether an account with these roles can use MFA."""

    return bool(roles & MFA_ELIGIBLE_ROLES)


def mfa_required_for_roles(
    roles: set[Role] | frozenset[Role],
    *,
    account_mfa_required: bool,
) -> bool:
    """Return whether MFA is required for this role set and account."""

    if roles & MFA_MANDATORY_ROLES:
        return True
    if not roles & MFA_OPTIONAL_ROLES:
        return False
    return account_mfa_required


def permissions_for_roles(roles: set[Role] | frozenset[Role]) -> frozenset[Permission]:
    """Return the union of permissions granted by the supplied roles."""

    permissions: set[Permission] = set()
    for role in roles:
        permissions.update(ROLE_PERMISSIONS.get(role, frozenset()))
    return frozenset(permissions)


def grantable_roles(actor_roles: set[Role] | frozenset[Role]) -> frozenset[Role]:
    """Return roles the actor may grant without escalating privileges."""

    roles: set[Role] = set()
    for role in actor_roles:
        roles.update(_GRANTABLE_BY.get(role, frozenset()))
    return frozenset(roles)


def can_manage_user(
    actor_roles: set[Role] | frozenset[Role],
    target_roles: set[Role] | frozenset[Role],
) -> bool:
    """Return whether the actor may administer the target account.

    A clerk administrator can manage ordinary accounts but cannot manage another
    clerk administrator or a superuser. This prevents lateral account takeover
    while keeping day-to-day onboarding delegated.
    """

    if Role.SUPERUSER in actor_roles:
        return True
    if Role.CLERK_ADMIN not in actor_roles:
        return False
    return not any(role in _SENSITIVE_ROLES for role in target_roles)


def is_superuser(roles: set[Role] | frozenset[Role]) -> bool:
    """Return whether the supplied roles include the superuser role."""

    return Role.SUPERUSER in roles
