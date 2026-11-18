"""Derived academic-state capabilities used by protected student actions."""

from __future__ import annotations

from sqlalchemy.orm import Session

from backend.modules.people import repository
from backend.modules.people.models import StudentAcademicState
from backend.platform.problems import forbidden
from backend.shared.domain import StudentAcademicStatus

Capability = str

_ACTIVE_CAPABILITIES: frozenset[Capability] = frozenset(
    {
        "request_topic",
        "be_assigned",
        "accept_agreement",
        "enrol",
    }
)

_CAPABILITIES: dict[StudentAcademicStatus, frozenset[Capability]] = {
    StudentAcademicStatus.ENROLLED: _ACTIVE_CAPABILITIES | {"be_inscribed"},
    StudentAcademicStatus.TFE_PENDING_ENROLMENT: _ACTIVE_CAPABILITIES,
    StudentAcademicStatus.SUSPENDED: frozenset(),
    StudentAcademicStatus.ON_LEAVE: frozenset(),
    StudentAcademicStatus.GRADUATED: frozenset(),
    StudentAcademicStatus.NOT_ELIGIBLE: frozenset(),
}

_ACTION_LABEL: dict[Capability, str] = {
    "request_topic": "requesting a topic",
    "be_assigned": "being assigned a topic",
    "accept_agreement": "accepting the agreement",
    "be_inscribed": "inscription",
    "enrol": "enrolment",
}


def capabilities_for_state(state: str | StudentAcademicStatus) -> frozenset[Capability]:
    """Return the capabilities granted by one academic state."""

    return _CAPABILITIES[StudentAcademicStatus(state)]


def capabilities_for_student(session: Session, student_id: str) -> frozenset[Capability]:
    """Return capabilities for a student; a missing row means enrolled."""

    state = repository.get_student_academic_state(session, student_id)
    if state is None:
        return _CAPABILITIES[StudentAcademicStatus.ENROLLED]
    return capabilities_for_state(state.state)


def require_student_capability(
    session: Session,
    *,
    student_id: str,
    capability: Capability,
    office: str = "Registrar's Office",
) -> None:
    """Fail closed when the student's academic state blocks an action."""

    if capability in capabilities_for_student(session, student_id):
        return
    action = _ACTION_LABEL[capability]
    raise forbidden(f"The student's academic state does not permit {action}. Contact the {office}.")


def ensure_student_academic_state(
    session: Session,
    *,
    student_id: str,
    actor_id: str | None = None,
    reason: str = "Initial student academic state.",
) -> StudentAcademicState:
    """Create the default academic-state row when a profile is created directly."""

    state = repository.get_student_academic_state(session, student_id)
    if state is not None:
        return state
    state = StudentAcademicState(
        student_id=student_id,
        state=StudentAcademicStatus.ENROLLED.value,
        reason=reason,
        created_by=actor_id,
        updated_by=actor_id,
    )
    session.add(state)
    return state
