"""Eligibility, attempt, and term-outcome read endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.api.deps import (
    get_enrolment_service,
    no_store,
    require_permission,
)
from backend.modules.enrolment.schemas import (
    EligibilityDecisionList,
    ThesisAttemptList,
    ThesisAttemptRead,
)
from backend.modules.enrolment.service import EnrolmentService
from backend.modules.identity.context import Actor
from backend.modules.identity.roles import Permission

router = APIRouter(tags=["enrolment"], dependencies=[Depends(no_store)])


@router.get(
    "/terms/{term_id}/eligibility",
    response_model=EligibilityDecisionList,
    summary="List official eligibility decisions for a term",
)
def list_term_eligibility(
    term_id: str,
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
        term_id=term_id,
        limit=limit,
        offset=offset,
    )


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
