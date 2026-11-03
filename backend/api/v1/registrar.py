"""Registrar inscription clerk console endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.api.deps import (
    get_registrar_service,
    get_request_context,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.roles import Permission
from backend.modules.identity.service import Actor, RequestContext
from backend.modules.registrar.schemas import (
    RegistrarTaskComplete,
    RegistrarTaskDetail,
    RegistrarTaskList,
)
from backend.modules.registrar.service import RegistrarService
from backend.shared.domain import RegistrarTaskStatus, RegistrarTaskType

router = APIRouter(
    prefix="/registrar",
    tags=["registrar"],
    dependencies=[Depends(no_store)],
)


@router.get(
    "/tasks",
    response_model=RegistrarTaskList,
    summary="List registrar tasks",
)
def list_registrar_tasks(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.REGISTRAR_TASK_READ)),
    ],
    service: Annotated[RegistrarService, Depends(get_registrar_service)],
    task_status: Annotated[RegistrarTaskStatus | None, Query(alias="status")] = None,
    task_type: Annotated[RegistrarTaskType | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RegistrarTaskList:
    return service.list_tasks(
        actor,
        status=task_status,
        task_type=task_type,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/tasks/{task_id}",
    response_model=RegistrarTaskDetail,
    summary="Read a registrar task and its events",
)
def get_registrar_task(
    task_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.REGISTRAR_TASK_READ)),
    ],
    service: Annotated[RegistrarService, Depends(get_registrar_service)],
) -> RegistrarTaskDetail:
    return service.get_task(actor, task_id)


@router.post(
    "/tasks/{task_id}/reopen",
    response_model=RegistrarTaskDetail,
    summary="Create a fresh task after a registrar rejection",
)
def reopen_registrar_task(
    task_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.REGISTRAR_TASK_CORRECT)),
    ],
    service: Annotated[RegistrarService, Depends(get_registrar_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> RegistrarTaskDetail:
    return service.reopen_task(actor, task_id, context)


@router.post(
    "/tasks/{task_id}/complete",
    response_model=RegistrarTaskDetail,
    summary="Record the registrar outcome for an inscription task",
)
def complete_registrar_task(
    task_id: str,
    payload: RegistrarTaskComplete,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.REGISTRAR_TASK_COMPLETE)),
    ],
    service: Annotated[RegistrarService, Depends(get_registrar_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> RegistrarTaskDetail:
    return service.complete_task(actor, task_id, payload, context)
