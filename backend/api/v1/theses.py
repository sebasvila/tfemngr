"""Topic request and thesis endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from backend.api.deps import (
    get_request_context,
    get_thesis_service,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.theses.schemas import (
    RequestListWorkspace,
    ThesisRead,
    TopicRequestList,
    TopicRequestRead,
)
from backend.modules.theses.service import ThesisService
from backend.shared.domain import ThesisTopicStatus, TopicRequestStatus

router = APIRouter(tags=["theses"], dependencies=[Depends(no_store)])


@router.post(
    "/topics/{topic_id}/requests",
    response_model=TopicRequestRead,
    status_code=status.HTTP_201_CREATED,
    summary="Request a published topic",
)
def create_topic_request(
    topic_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.TOPIC_REQUEST)),
    ],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRequestRead:
    return service.create_request(actor, topic_id=topic_id, context=context)


@router.get(
    "/topic-requests",
    response_model=TopicRequestList,
    summary="List topic requests",
)
def list_topic_requests(
    actor: Annotated[Actor, Depends(require_permission(Permission.TOPIC_READ))],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
    topic_id: Annotated[str | None, Query(max_length=36)] = None,
    workspace: Annotated[RequestListWorkspace | None, Query()] = None,
    request_status: Annotated[
        TopicRequestStatus | None,
        Query(alias="status"),
    ] = None,
    topic_status: Annotated[ThesisTopicStatus | None, Query()] = None,
    active_only: Annotated[bool, Query(alias="active")] = False,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TopicRequestList:
    return service.list_requests(
        actor,
        topic_id=topic_id,
        workspace=workspace,
        status=request_status,
        topic_status=topic_status,
        active_only=active_only,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/topic-requests/{request_id}/accept",
    response_model=ThesisRead,
    summary="Accept a topic request and create a draft thesis",
)
def accept_topic_request(
    request_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.TOPIC_DECIDE)),
    ],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ThesisRead:
    return service.accept_request(actor, request_id=request_id, context=context)


@router.post(
    "/topic-requests/{request_id}/withdraw",
    response_model=TopicRequestRead,
    summary="Withdraw a pending topic request",
)
def withdraw_topic_request(
    request_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.TOPIC_REQUEST)),
    ],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRequestRead:
    return service.withdraw_request(actor, request_id=request_id, context=context)


@router.post(
    "/topic-requests/{request_id}/reject",
    response_model=TopicRequestRead,
    summary="Reject a topic request",
)
def reject_topic_request(
    request_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.TOPIC_DECIDE)),
    ],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRequestRead:
    return service.reject_request(actor, request_id=request_id, context=context)


@router.get("/theses/{thesis_id}", response_model=ThesisRead, summary="Read a thesis")
def get_thesis(
    thesis_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.THESIS_READ))],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
) -> ThesisRead:
    return service.get_thesis(actor, thesis_id)


@router.get(
    "/my-thesis",
    response_model=ThesisRead | None,
    summary="Read the signed-in student's current thesis",
)
def get_my_thesis(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.THESIS_READ)),
    ],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
) -> ThesisRead | None:
    return service.get_my_thesis(actor)


@router.post(
    "/theses/{thesis_id}/agreement/accept",
    response_model=ThesisRead,
    summary="Accept a thesis agreement",
)
def accept_agreement(
    thesis_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.THESIS_ACCEPT)),
    ],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ThesisRead:
    return service.accept_agreement(actor, thesis_id=thesis_id, context=context)


@router.post(
    "/theses/{thesis_id}/reject",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Reject a draft thesis",
)
def reject_draft_thesis(
    thesis_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.THESIS_ACCEPT)),
    ],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> None:
    service.reject_draft_thesis(actor, thesis_id=thesis_id, context=context)


@router.post(
    "/theses/{thesis_id}/agreement/withdraw",
    response_model=ThesisRead,
    summary="Withdraw a thesis agreement acceptance",
)
def withdraw_agreement(
    thesis_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.THESIS_ACCEPT)),
    ],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ThesisRead:
    return service.withdraw_agreement(actor, thesis_id=thesis_id, context=context)
