"""Eligibility, attempt, and term-outcome read endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.api.deps import (
    get_enrolment_service,
    get_request_context,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.enrolment.schemas import (
    EligibilityDecisionList,
    EligibilityRunRead,
    StudentTermCalendarRead,
    TermEnrolmentList,
    TermEnrolmentRead,
    TermEnrolmentRemove,
    TermEnrolmentReplace,
    ThesisAttemptCancel,
    ThesisAttemptList,
    ThesisAttemptRead,
)
from backend.modules.enrolment.service import EnrolmentService
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission

router = APIRouter(tags=["enrolment"], dependencies=[Depends(no_store)])


@router.post(
    "/terms/{term_id}/eligibility-runs",
    response_model=EligibilityRunRead,
    summary="Compute candidate eligibility for a term",
)
def run_term_eligibility(
    term_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.ELIGIBILITY_RUN)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> EligibilityRunRead:
    return service.run_candidates(actor, term_id=term_id, context=context)


@router.get(
    "/eligibility",
    response_model=EligibilityDecisionList,
    summary="List standing official eligibility decisions",
)
def list_eligibility(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.ELIGIBILITY_READ)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EligibilityDecisionList:
    return service.list_eligibility(
        actor,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/me/term-calendar",
    response_model=StudentTermCalendarRead,
    summary="Read my student term calendar",
)
def get_my_term_calendar(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.TERM_CALENDAR_READ)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
) -> StudentTermCalendarRead:
    """Return the student's applicable term and call dates and next action."""

    return service.get_term_calendar(actor)


@router.get(
    "/theses/{thesis_id}/attempts",
    response_model=ThesisAttemptList,
    summary="List enrolment attempts for a thesis",
)
def list_thesis_attempts(
    thesis_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.ENROLMENT_READ)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ThesisAttemptList:
    return service.list_attempts(
        actor,
        thesis_id=thesis_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/attempts/{attempt_id}",
    response_model=ThesisAttemptRead,
    summary="Read an enrolment attempt and its term outcome",
)
def get_attempt(
    attempt_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.ENROLMENT_READ)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
) -> ThesisAttemptRead:
    return service.get_attempt(actor, attempt_id)


@router.post(
    "/attempts/{attempt_id}/cancel",
    response_model=ThesisAttemptRead,
    summary="Cancel an active enrolment attempt",
)
def cancel_attempt(
    attempt_id: str,
    payload: ThesisAttemptCancel,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.ENROLMENT_CANCEL)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ThesisAttemptRead:
    return service.cancel_attempt(actor, attempt_id, payload, context)


@router.get(
    "/theses/{thesis_id}/term-enrolments",
    response_model=TermEnrolmentList,
    summary="List term enrolments for a thesis",
)
def list_thesis_term_enrolments(
    thesis_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.TERM_ENROLMENT_READ)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TermEnrolmentList:
    return service.list_term_enrolments(
        actor,
        thesis_id=thesis_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/term-enrolments/{term_enrolment_id}",
    response_model=TermEnrolmentRead,
    summary="Read a term enrolment with child attempts and outcome",
)
def get_term_enrolment(
    term_enrolment_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.TERM_ENROLMENT_READ)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
) -> TermEnrolmentRead:
    return service.get_term_enrolment(actor, term_enrolment_id)


@router.post(
    "/term-enrolments/{term_enrolment_id}/remove",
    response_model=TermEnrolmentRead,
    summary="Remove an active term enrolment by privileged correction",
)
def remove_term_enrolment(
    term_enrolment_id: str,
    payload: TermEnrolmentRemove,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.TERM_ENROLMENT_CORRECTION)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TermEnrolmentRead:
    return service.remove_term_enrolment(actor, term_enrolment_id, payload, context)


@router.post(
    "/term-enrolments/{term_enrolment_id}/replace",
    response_model=TermEnrolmentRead,
    summary="Replace an active term enrolment by privileged correction",
)
def replace_term_enrolment(
    term_enrolment_id: str,
    payload: TermEnrolmentReplace,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.TERM_ENROLMENT_CORRECTION)),
    ],
    service: Annotated[EnrolmentService, Depends(get_enrolment_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TermEnrolmentRead:
    return service.replace_term_enrolment(actor, term_enrolment_id, payload, context)
