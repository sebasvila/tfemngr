"""Committee run and committee read endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.api.deps import get_committee_service, no_store, require_permission
from backend.modules.committees.schemas import CommitteeRead, CommitteeRunRead
from backend.modules.committees.service import CommitteeService
from backend.modules.identity.context import Actor
from backend.modules.identity.roles import Permission

router = APIRouter(tags=["committees"], dependencies=[Depends(no_store)])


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
