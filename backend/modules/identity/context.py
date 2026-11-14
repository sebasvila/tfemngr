"""Shared authenticated actor and request metadata used across modules."""

from __future__ import annotations

from dataclasses import dataclass, field

from backend.modules.identity.models import User, UserSession
from backend.modules.identity.roles import Permission, Role
from backend.modules.identity.schemas import StudentDegreeRead, TeacherAreaRead


@dataclass(frozen=True)
class RequestContext:
    """Request metadata captured for audit and session records."""

    request_id: str | None = None
    ip_address: str | None = None
    user_agent: str | None = None


@dataclass(frozen=True)
class Actor:
    """An authenticated user and their current session context."""

    user: User
    session: UserSession
    roles: frozenset[Role]
    permissions: frozenset[Permission]
    scopes: dict[Role, frozenset[str]] = field(default_factory=dict)
    mfa_required: bool = False
    student_degree: StudentDegreeRead | None = None
    teacher_areas: tuple[TeacherAreaRead, ...] = ()

    @property
    def user_id(self) -> str:
        return self.user.id

    @property
    def is_superuser(self) -> bool:
        return Role.SUPERUSER in self.roles

    def has(self, permission: Permission) -> bool:
        return permission in self.permissions

    def has_scoped_role(self, role: Role, degree_id: str) -> bool:
        """Return whether a scoped role covers the supplied degree."""

        return role in self.roles and degree_id in self.scopes.get(role, frozenset())
