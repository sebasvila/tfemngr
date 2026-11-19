"""Registrar clerk console task and event endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Query, UploadFile
from fastapi.responses import Response

from backend.api.deps import (
    get_registrar_import_service,
    get_registrar_service,
    get_request_context,
    no_store,
    require_csrf,
    require_full_actor,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.registrar.import_service import RegistrarImportService
from backend.modules.registrar.schemas import (
    CsvImportBatchDetail,
    CsvImportBatchList,
    CsvTemplateList,
    RegistrarTaskComplete,
    RegistrarTaskDetail,
    RegistrarTaskList,
)
from backend.modules.registrar.service import RegistrarService
from backend.modules.registrar.templates import IMPORT_PERMISSIONS
from backend.platform.errors import ErrorCode, ProblemException
from backend.shared.domain import RegistrarTaskStatus, RegistrarTaskType

router = APIRouter(
    prefix="/registrar",
    tags=["registrar"],
    dependencies=[Depends(no_store)],
)


def require_import_actor(
    actor: Annotated[Actor, Depends(require_full_actor)],
) -> Actor:
    """Allow any clerk with at least one import permission."""

    if not any(permission in actor.permissions for permission in IMPORT_PERMISSIONS):
        raise ProblemException(
            status_code=403,
            code=ErrorCode.NOT_AUTHORIZED,
            detail="You do not have permission to import registrar files.",
        )
    return actor


def require_import_mutation(
    actor: Annotated[Actor, Depends(require_import_actor)],
    csrf_actor: Annotated[Actor, Depends(require_csrf)],
) -> Actor:
    """Require an import permission and a valid CSRF token."""

    del csrf_actor
    return actor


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
    summary="Read a registrar task, its items, and its events",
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


@router.get(
    "/import-templates",
    response_model=CsvTemplateList,
    summary="List available registrar CSV templates",
)
def list_import_templates(
    actor: Annotated[Actor, Depends(require_import_actor)],
    service: Annotated[RegistrarImportService, Depends(get_registrar_import_service)],
) -> CsvTemplateList:
    return service.list_templates(actor)


@router.get(
    "/import-templates/{template_id}",
    summary="Download a registrar CSV template header",
)
def download_import_template(
    template_id: str,
    actor: Annotated[Actor, Depends(require_import_actor)],
    service: Annotated[RegistrarImportService, Depends(get_registrar_import_service)],
) -> Response:
    filename, content = service.download_template(actor, template_id)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post(
    "/imports",
    response_model=CsvImportBatchDetail,
    status_code=201,
    summary="Upload a registrar CSV and run its dry run",
)
async def upload_import(
    file: Annotated[UploadFile, File(...)],
    actor: Annotated[Actor, Depends(require_import_mutation)],
    service: Annotated[RegistrarImportService, Depends(get_registrar_import_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CsvImportBatchDetail:
    raw = await file.read()
    return service.upload(
        actor,
        file_name=file.filename or "upload.csv",
        raw=raw,
        context=context,
    )


@router.get(
    "/imports",
    response_model=CsvImportBatchList,
    summary="List registrar CSV import batches",
)
def list_imports(
    actor: Annotated[Actor, Depends(require_import_actor)],
    service: Annotated[RegistrarImportService, Depends(get_registrar_import_service)],
    template_id: Annotated[str | None, Query()] = None,
    batch_status: Annotated[str | None, Query(alias="status", max_length=24)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> CsvImportBatchList:
    return service.list_batches(
        actor,
        template_id=template_id,
        status=batch_status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/imports/{batch_id}",
    response_model=CsvImportBatchDetail,
    summary="Read a registrar CSV import batch and its rows",
)
def get_import(
    batch_id: str,
    actor: Annotated[Actor, Depends(require_import_actor)],
    service: Annotated[RegistrarImportService, Depends(get_registrar_import_service)],
) -> CsvImportBatchDetail:
    return service.get_batch(actor, batch_id)


@router.post(
    "/imports/{batch_id}/apply",
    response_model=CsvImportBatchDetail,
    summary="Apply a validated registrar CSV batch",
)
def apply_import(
    batch_id: str,
    actor: Annotated[Actor, Depends(require_import_mutation)],
    service: Annotated[RegistrarImportService, Depends(get_registrar_import_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CsvImportBatchDetail:
    return service.apply_batch(actor, batch_id, context)


@router.get(
    "/imports/{batch_id}/errors",
    summary="Download the row outcomes for a registrar CSV batch",
)
def download_import_errors(
    batch_id: str,
    actor: Annotated[Actor, Depends(require_import_actor)],
    service: Annotated[RegistrarImportService, Depends(get_registrar_import_service)],
) -> Response:
    filename, content = service.error_report(actor, batch_id)
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete(
    "/imports/{batch_id}",
    response_model=CsvImportBatchDetail,
    summary="Discard a validated registrar CSV batch",
)
def discard_import(
    batch_id: str,
    actor: Annotated[Actor, Depends(require_import_mutation)],
    service: Annotated[RegistrarImportService, Depends(get_registrar_import_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CsvImportBatchDetail:
    return service.discard_batch(actor, batch_id, context)
