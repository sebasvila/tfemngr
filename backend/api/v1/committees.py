"""Committee run and committee read endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.api.deps import (
    get_committee_service,
    get_request_context,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.committees.schemas import (
    CommitteeCallList,
    CommitteeConsoleRead,
    CommitteeIssueCreate,
    CommitteeIssueDecision,
    CommitteeIssueDecisionRead,
    CommitteeIssueDismiss,
    CommitteeIssueList,
    CommitteeIssueRead,
    CommitteeRead,
    CommitteeReplacementCandidateList,
    CommitteeReplacementCreate,
    CommitteeReplacementList,
    CommitteeReplacementRead,
    CommitteeReplacementReject,
    CommitteeReplacementRetry,
    CommitteeRunCreate,
    CommitteeRunList,
    CommitteeRunRead,
    CommitteeSummaryList,
    MyCommitteeList,
)
from backend.modules.committees.service import CommitteeService
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.shared.domain import (
    CommitteeIssueStatus,
    CommitteeReplacementMode,
    CommitteeReplacementStatus,
    CommitteeRunStatus,
    CommitteeStatus,
)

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
    "/committee-calls",
    response_model=CommitteeCallList,
    summary="List defence calls for the committee console",
)
def list_committee_calls(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_MANAGE_READ)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
) -> CommitteeCallList:
    return service.list_committee_calls(actor)


@router.get(
    "/committee-console",
    response_model=CommitteeConsoleRead,
    summary="Read initial committee console data",
)
def get_committee_console(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_MANAGE_READ)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
) -> CommitteeConsoleRead:
    return service.get_console(actor)


@router.get(
    "/defence-calls/{call_id}/committee-runs",
    response_model=CommitteeRunList,
    summary="List committee runs for a defence call",
)
def list_committee_runs(
    call_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_MANAGE_READ)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    status: Annotated[CommitteeRunStatus | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CommitteeRunList:
    return service.list_runs_for_call(
        actor,
        call_id,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/defence-calls/{call_id}/committees",
    response_model=CommitteeSummaryList,
    summary="List committees for a defence call",
)
def list_committees_for_call(
    call_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_MANAGE_READ)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    status: Annotated[CommitteeStatus | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CommitteeSummaryList:
    return service.list_committees_for_call(
        actor,
        call_id,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/committee-runs/{run_id}",
    response_model=CommitteeRunRead,
    summary="Read a committee run",
)
def get_committee_run(
    run_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_MANAGE_READ)),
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


@router.get(
    "/me/committees",
    response_model=MyCommitteeList,
    summary="List the caller's committee services",
)
def list_my_committees(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_READ)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MyCommitteeList:
    return service.list_my_committees(actor, limit=limit, offset=offset)


@router.get(
    "/committee-issues",
    response_model=CommitteeIssueList,
    summary="List committee issues for reviewer queues",
)
def list_committee_issues(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_ISSUE_DECIDE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    status: Annotated[CommitteeIssueStatus | None, Query()] = None,
    unresolved: Annotated[bool, Query()] = False,
    committee_id: Annotated[str | None, Query(max_length=36)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CommitteeIssueList:
    return service.list_issues(
        actor,
        status=status,
        unresolved=unresolved,
        committee_id=committee_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/committee-replacements",
    response_model=CommitteeReplacementList,
    summary="List committee replacements for reviewer queues",
)
def list_committee_replacements(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_REPLACE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    status: Annotated[CommitteeReplacementStatus | None, Query()] = None,
    committee_id: Annotated[str | None, Query(max_length=36)] = None,
    mode: Annotated[CommitteeReplacementMode | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CommitteeReplacementList:
    return service.list_replacements(
        actor,
        status=status,
        committee_id=committee_id,
        mode=mode,
        limit=limit,
        offset=offset,
    )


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
    "/committee-issues/{issue_id}/accept",
    response_model=CommitteeIssueDecisionRead,
    summary="Accept a committee issue and execute its replacement",
)
def accept_committee_issue(
    issue_id: str,
    payload: CommitteeIssueDecision,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.COMMITTEE_ISSUE_DECIDE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CommitteeIssueDecisionRead:
    return service.accept_issue(actor, issue_id, payload, context)


@router.post(
    "/committee-issues/{issue_id}/dismiss",
    response_model=CommitteeIssueRead,
    summary="Dismiss a committee issue",
)
def dismiss_committee_issue(
    issue_id: str,
    payload: CommitteeIssueDismiss,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.COMMITTEE_ISSUE_DECIDE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CommitteeIssueRead:
    return service.dismiss_issue(actor, issue_id, payload, context)


@router.get(
    "/committees/{committee_id}/replacement-candidates",
    response_model=CommitteeReplacementCandidateList,
    summary="List teachers eligible to replace one committee member",
)
def list_committee_replacement_candidates(
    committee_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_REPLACE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    replaced_member_id: Annotated[str, Query(min_length=1)],
    mode: Annotated[CommitteeReplacementMode | None, Query()] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CommitteeReplacementCandidateList:
    return service.list_replacement_candidates(
        actor,
        committee_id,
        replaced_member_id=replaced_member_id,
        mode=mode,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/committees/{committee_id}/replacements",
    response_model=CommitteeReplacementRead,
    status_code=201,
    summary="Create and execute an exceptional committee replacement",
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
    "/committee-replacements/{replacement_id}/retry",
    response_model=CommitteeReplacementRead,
    summary="Retry a pending committee replacement",
)
def retry_committee_replacement(
    replacement_id: str,
    payload: CommitteeReplacementRetry,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.COMMITTEE_REPLACE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CommitteeReplacementRead:
    return service.retry_replacement(actor, replacement_id, payload, context)


@router.post(
    "/committee-replacements/{replacement_id}/reject",
    response_model=CommitteeReplacementRead,
    summary="Reject a pending committee replacement",
)
def reject_committee_replacement(
    replacement_id: str,
    payload: CommitteeReplacementReject,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.COMMITTEE_REPLACE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CommitteeReplacementRead:
    return service.reject_replacement(actor, replacement_id, payload, context)


@router.get(
    "/committee-replacements/{replacement_id}",
    response_model=CommitteeReplacementRead,
    summary="Read a committee replacement request",
)
def get_committee_replacement(
    replacement_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.COMMITTEE_REPLACE)),
    ],
    service: Annotated[CommitteeService, Depends(get_committee_service)],
) -> CommitteeReplacementRead:
    return service.get_replacement(actor, replacement_id)
