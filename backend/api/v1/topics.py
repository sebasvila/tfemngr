"""Thesis topic and confidentiality endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from backend.api.deps import (
    get_request_context,
    get_topic_service,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.topics.schemas import (
    ConfidentialityDecision,
    ConfidentialityList,
    ConfidentialityRequestCreate,
    TopicAdvisorGroup,
    TopicAdvisorOptionList,
    TopicCreate,
    TopicFormOptions,
    TopicList,
    TopicRead,
    TopicUpdate,
)
from backend.modules.topics.service import TopicService
from backend.shared.domain import ConfidentialityStatus, ThesisTopicStatus

router = APIRouter(tags=["topics"], dependencies=[Depends(no_store)])


@router.get("/topics", response_model=TopicList, summary="List thesis topics")
def list_topics(
    actor: Annotated[Actor, Depends(require_permission(Permission.TOPIC_READ))],
    service: Annotated[TopicService, Depends(get_topic_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    topic_status: Annotated[ThesisTopicStatus | None, Query(alias="status")] = None,
    assigned: Annotated[bool | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TopicList:
    return service.list_topics(
        actor,
        search=search,
        status=topic_status,
        assigned=assigned,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/topics",
    response_model=TopicRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a thesis topic",
)
def create_topic(
    payload: TopicCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.TOPIC_WRITE))],
    service: Annotated[TopicService, Depends(get_topic_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRead:
    return service.create_topic(actor, payload, context)


@router.get(
    "/topics/form-options",
    response_model=TopicFormOptions,
    summary="Read topic form options",
)
def topic_form_options(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.TOPIC_WRITE)),
    ],
    service: Annotated[TopicService, Depends(get_topic_service)],
) -> TopicFormOptions:
    return service.form_options(actor)


@router.get(
    "/topics/advisor-options",
    response_model=TopicAdvisorOptionList,
    summary="Search topic advisor options",
)
def topic_advisor_options(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.TOPIC_WRITE)),
    ],
    service: Annotated[TopicService, Depends(get_topic_service)],
    group: Annotated[TopicAdvisorGroup, Query()],
    search: Annotated[str | None, Query(max_length=200)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TopicAdvisorOptionList:
    return service.advisor_options(
        actor,
        group=group,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get("/topics/{topic_id}", response_model=TopicRead, summary="Read a thesis topic")
def get_topic(
    topic_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.TOPIC_READ))],
    service: Annotated[TopicService, Depends(get_topic_service)],
) -> TopicRead:
    return service.get_topic(actor, topic_id)


@router.patch("/topics/{topic_id}", response_model=TopicRead, summary="Update a draft topic")
def update_topic(
    topic_id: str,
    payload: TopicUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.TOPIC_WRITE))],
    service: Annotated[TopicService, Depends(get_topic_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRead:
    return service.update_topic(
        actor,
        topic_id=topic_id,
        payload=payload,
        context=context,
    )


@router.post("/topics/{topic_id}/open", response_model=TopicRead, summary="Publish a topic")
def open_topic(
    topic_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.TOPIC_WRITE))],
    service: Annotated[TopicService, Depends(get_topic_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRead:
    return service.open_topic(actor, topic_id=topic_id, context=context)


@router.post(
    "/topics/{topic_id}/re-enable",
    response_model=TopicRead,
    summary="Re-publish a disabled topic",
)
def re_enable_topic(
    topic_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.TOPIC_WRITE))],
    service: Annotated[TopicService, Depends(get_topic_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRead:
    return service.open_topic(actor, topic_id=topic_id, context=context)


@router.post(
    "/topics/{topic_id}/disable",
    response_model=TopicRead,
    summary="Disable a topic",
)
def disable_topic(
    topic_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.TOPIC_WRITE))],
    service: Annotated[TopicService, Depends(get_topic_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRead:
    return service.disable_topic(actor, topic_id=topic_id, context=context)


@router.post(
    "/topics/{topic_id}/confidentiality-requests",
    response_model=TopicRead,
    status_code=status.HTTP_201_CREATED,
    summary="Request confidentiality for a draft topic",
)
def request_confidentiality(
    topic_id: str,
    payload: ConfidentialityRequestCreate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.CONFIDENTIALITY_REQUEST)),
    ],
    service: Annotated[TopicService, Depends(get_topic_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRead:
    return service.request_confidentiality(
        actor,
        topic_id=topic_id,
        payload=payload,
        context=context,
    )


@router.get(
    "/confidentiality-requests",
    response_model=ConfidentialityList,
    summary="List confidentiality requests",
)
def list_confidentiality_requests(
    actor: Annotated[Actor, Depends(require_permission(Permission.CONFIDENTIALITY_DECIDE))],
    service: Annotated[TopicService, Depends(get_topic_service)],
    request_status: Annotated[
        ConfidentialityStatus | None,
        Query(alias="status"),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ConfidentialityList:
    return service.list_confidentiality(
        actor,
        status=request_status,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/confidentiality-requests/{request_id}/decide",
    response_model=TopicRead,
    summary="Decide a confidentiality request",
)
def decide_confidentiality(
    request_id: str,
    payload: ConfidentialityDecision,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.CONFIDENTIALITY_DECIDE)),
    ],
    service: Annotated[TopicService, Depends(get_topic_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicRead:
    return service.decide_confidentiality(
        actor,
        request_id=request_id,
        payload=payload,
        context=context,
    )
