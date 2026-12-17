"""Read-only school-wide TFE overview endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.api.deps import (
    get_committee_defence_service,
    get_thesis_service,
    get_topic_service,
    no_store,
    require_permission,
)
from backend.modules.identity.context import Actor
from backend.modules.identity.roles import Permission
from backend.modules.oversight.schemas import (
    CommitteeDefenceAppointmentFilter,
    CommitteeDefenceFilter,
    CommitteeDefenceHistoryRead,
    CommitteeDefenceListRead,
)
from backend.modules.oversight.service import CommitteeDefenceService
from backend.modules.theses.schemas import ThesisOverviewList, ThesisProgressScope
from backend.modules.theses.service import ThesisService
from backend.modules.topics.schemas import (
    OverviewConfidentialityFilter,
    TopicOverviewList,
)
from backend.modules.topics.service import TopicService
from backend.shared.domain import DefenceCallKind, ThesisVisibleState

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
    degree_code: Annotated[str | None, Query(max_length=32)] = None,
    confidentiality: Annotated[OverviewConfidentialityFilter | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TopicOverviewList:
    return service.list_overview(
        actor,
        search=search,
        degree_code=degree_code,
        confidentiality_filter=confidentiality,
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
    search: Annotated[str | None, Query(max_length=200)] = None,
    degree_code: Annotated[str | None, Query(max_length=32)] = None,
    confidentiality: Annotated[OverviewConfidentialityFilter | None, Query()] = None,
    call_kind: Annotated[DefenceCallKind | None, Query()] = None,
    academic_year_code: Annotated[str | None, Query(max_length=32)] = None,
    term_code: Annotated[str | None, Query(max_length=32)] = None,
    no_call: Annotated[bool, Query()] = False,
    visible_state: Annotated[ThesisVisibleState | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=500)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ThesisOverviewList:
    return service.list_overview(
        actor,
        scope=scope,
        search=search,
        degree_code=degree_code,
        confidentiality_filter=confidentiality,
        call_kind=call_kind,
        academic_year_code=academic_year_code,
        term_code=term_code,
        no_call=no_call,
        visible_state=visible_state,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/committee-defence",
    response_model=CommitteeDefenceListRead,
    summary="List enrolled theses with committees and defence appointments",
)
def list_committee_defence_overview(
    actor: Annotated[Actor, Depends(require_permission(Permission.THESIS_READ))],
    service: Annotated[CommitteeDefenceService, Depends(get_committee_defence_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    degree_id: Annotated[str | None, Query(max_length=36)] = None,
    call_id: Annotated[str | None, Query(max_length=36)] = None,
    committee: Annotated[CommitteeDefenceFilter, Query()] = CommitteeDefenceFilter.ANY,
    appointment: Annotated[
        CommitteeDefenceAppointmentFilter,
        Query(),
    ] = CommitteeDefenceAppointmentFilter.ANY,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CommitteeDefenceListRead:
    return service.list_overview(
        actor,
        search=search,
        degree_id=degree_id,
        call_id=call_id,
        committee_filter=committee,
        appointment_filter=appointment,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/committee-defence/{thesis_id}/history",
    response_model=CommitteeDefenceHistoryRead,
    summary="Read the committee and appointment history of one enrolled thesis",
)
def get_committee_defence_history(
    thesis_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.THESIS_READ))],
    service: Annotated[CommitteeDefenceService, Depends(get_committee_defence_service)],
) -> CommitteeDefenceHistoryRead:
    return service.get_history(actor, thesis_id)
