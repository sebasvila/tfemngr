"""Committee run and committee read endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.api.deps import (
    get_committee_service,
    get_request_context,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.committees.schemas import (
    CommitteeIssueCreate,
    CommitteeIssueRead,
    CommitteeRead,
    CommitteeReplacementApprove,
    CommitteeReplacementCreate,
    CommitteeReplacementRead,
    CommitteeRunCreate,
    CommitteeRunRead,
)
from backend.modules.committees.service import CommitteeService
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission

router = APIRouter(tags=["committees"], dependencies=[Depends(no_store)])


@router.post(
    "/defence-calls/{call_id}/committee-runs",
    response_model=CommitteeRunRead,
    status_code=201,
    summary="Run committee planning for a call or one attempt",
)
def create_committee_run(
    call_id: str,
    payload: CommitteeRunCreate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.COMMITTEE_RUN)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CommitteeRunRead:
    return service.create_run(actor, call_id, payload, context)


@router.get(
    "/committee-runs/{run_id}",
    response_model=CommitteeRunRead,
    summary="Read a committee run",
)
def get_committee_run(
    run_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_READ)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
) -> CommitteeRunRead:
    return service.get_run(actor, run_id)


@router.get(
    "/committees/{committee_id}",
    response_model=CommitteeRead,
    summary="Read a committee and its member snapshots",
)
def get_committee(
    committee_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_READ)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
) -> CommitteeRead:
    return service.get_committee(actor, committee_id)


@router.post(
    "/committees/{committee_id}/issues",
    response_model=CommitteeIssueRead,
    status_code=201,
    summary="File a committee issue",
)
def file_committee_issue(
    committee_id: str,
    payload: CommitteeIssueCreate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.COMMITTEE_ISSUE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CommitteeIssueRead:
    return service.file_issue(actor, committee_id, payload, context)


@router.post(
    "/committees/{committee_id}/replacements",
    response_model=CommitteeReplacementRead,
    status_code=201,
    summary="Request a committee replacement",
)
def create_committee_replacement(
    committee_id: str,
    payload: CommitteeReplacementCreate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.COMMITTEE_REPLACE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CommitteeReplacementRead:
    return service.create_replacement(actor, committee_id, payload, context)


@router.post(
    "/committee-replacements/{replacement_id}/approve",
    response_model=CommitteeReplacementRead,
    summary="Approve a committee replacement",
)
def approve_committee_replacement(
    replacement_id: str,
    payload: CommitteeReplacementApprove,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.COMMITTEE_REPLACE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CommitteeReplacementRead:
    return service.approve_replacement(actor, replacement_id, payload, context)


@router.get(
    "/committee-replacements/{replacement_id}",
    response_model=CommitteeReplacementRead,
    summary="Read a committee replacement request",
)
def get_committee_replacement(
    replacement_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_READ)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
) -> CommitteeReplacementRead:
    return service.get_replacement(actor, replacement_id)
