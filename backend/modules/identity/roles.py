"""Application roles and their static permission matrix.

Roles are deliberately code-defined in Phase 0. They are stored as text on
role assignments so a later module can add role metadata without coupling the
authorization rules to database rows.
"""

from __future__ import annotations

from enum import StrEnum


class Role(StrEnum):
    """Roles available to the application."""

    SUPERUSER = "SUPERUSER"
    CLERK_ADMIN = "CLERK_ADMIN"
    CLERK_PLAIN = "CLERK_PLAIN"
    VICEDEAN = "VICEDEAN"
    TEACHER = "TEACHER"
    DEGREE_COORDINATOR = "DEGREE_COORDINATOR"
    STUDENT = "STUDENT"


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
    OUTBOX_READ = "OUTBOX_READ"
    OUTBOX_MANAGE = "OUTBOX_MANAGE"
    MFA_POLICY_MANAGE = "MFA_POLICY_MANAGE"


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
    Role.CLERK_ADMIN: "Manages non-superuser accounts and the clerical workflow.",
    Role.CLERK_PLAIN: "Performs day-to-day eligibility, enrolment, and scheduling work.",
    Role.VICEDEAN: "Reviews incidences, confidentiality, replacements, and corrections.",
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
            Permission.OUTBOX_READ,
            Permission.OUTBOX_MANAGE,
        }
    ),
    Role.CLERK_PLAIN: frozenset(
        {
            Permission.FOUNDATION_SETTINGS_READ,
            Permission.REFERENCE_READ,
            Permission.PEOPLE_READ,
        }
    ),
    Role.VICEDEAN: frozenset(),
    Role.TEACHER: frozenset(),
    Role.DEGREE_COORDINATOR: frozenset(),
    Role.STUDENT: frozenset(),
}

_GRANTABLE_BY: dict[Role, frozenset[Role]] = {
    Role.SUPERUSER: frozenset(Role),
    Role.CLERK_ADMIN: frozenset(
        {
            Role.CLERK_PLAIN,
            Role.VICEDEAN,
            Role.TEACHER,
            Role.DEGREE_COORDINATOR,
            Role.STUDENT,
        }
    ),
}

_SENSITIVE_ROLES = frozenset({Role.SUPERUSER, Role.CLERK_ADMIN})

MFA_CLERK_ROLES = frozenset(
    {
        Role.CLERK_ADMIN,
        Role.CLERK_PLAIN,
        Role.VICEDEAN,
        Role.DEGREE_COORDINATOR,
    }
)


def uses_mfa_roles(roles: set[Role] | frozenset[Role]) -> bool:
    """Return whether the role set belongs to the MFA-governed clerk cohort."""

    return Role.SUPERUSER in roles or bool(roles & MFA_CLERK_ROLES)


def mfa_required_for_roles(
    roles: set[Role] | frozenset[Role],
    *,
    clerks_required: bool,
) -> bool:
    """Return whether MFA is required for this role set."""

    if Role.SUPERUSER in roles:
        return True
    return bool(roles & MFA_CLERK_ROLES) and clerks_required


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
