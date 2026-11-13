"""Shared access policy for the read-only TFE overview."""

from __future__ import annotations

from dataclasses import dataclass

from backend.modules.identity.context import Actor
from backend.modules.identity.roles import Role

_GLOBAL_OVERVIEW_ROLES = frozenset(
    {
        Role.SUPERUSER,
        Role.CLERK_ADMIN,
        Role.CLERK_PLAIN,
        Role.VICEDEAN,
    }
)


@dataclass(frozen=True)
class OverviewAccess:
    """The overview records visible to one actor.

    ``degree_ids`` contains exact coordinator scopes. A double-degree scope is
    the double-degree ID; base-degree scopes do not imply access to a double
    degree.
    """

    all_records: bool
    degree_ids: frozenset[str] = frozenset()


def overview_access(actor: Actor) -> OverviewAccess | None:
    """Return the overview policy for the actor, or ``None`` when denied."""

    if actor.roles & _GLOBAL_OVERVIEW_ROLES:
        return OverviewAccess(all_records=True)
    if Role.DEGREE_COORDINATOR in actor.roles:
        return OverviewAccess(
            all_records=False,
            degree_ids=actor.scopes.get(Role.DEGREE_COORDINATOR, frozenset()),
        )
    return None
