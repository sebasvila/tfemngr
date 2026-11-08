"""Read-only school-wide TFE overview endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.api.deps import (
    get_thesis_service,
    get_topic_service,
    no_store,
    require_permission,
)
from backend.modules.identity.roles import Permission
from backend.modules.identity.service import Actor
from backend.modules.theses.schemas import ThesisOverviewList, ThesisProgressScope
from backend.modules.theses.service import ThesisService
from backend.modules.topics.schemas import TopicOverviewList
from backend.modules.topics.service import TopicService

router = APIRouter(
    prefix="/tfe-overview",
    tags=["tfe overview"],
    dependencies=[Depends(no_store)],
)


@router.get(
    "/topics",
    response_model=TopicOverviewList,
    summary="List the read-only school-wide topic overview",
)
def list_topic_overview(
    actor: Annotated[Actor, Depends(require_permission(Permission.TOPIC_READ))],
    service: Annotated[TopicService, Depends(get_topic_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TopicOverviewList:
    return service.list_overview(
        actor,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/theses",
    response_model=ThesisOverviewList,
    summary="List current theses for oversight or for the caller's supervision",
)
def list_thesis_overview(
    actor: Annotated[Actor, Depends(require_permission(Permission.THESIS_READ))],
    service: Annotated[ThesisService, Depends(get_thesis_service)],
    scope: Annotated[ThesisProgressScope, Query()] = ThesisProgressScope.MINE,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ThesisOverviewList:
    return service.list_overview(
        actor,
        scope=scope,
        limit=limit,
        offset=offset,
    )
