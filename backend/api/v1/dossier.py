"""Authorized dossier reads/downloads and sensitive access-log reader endpoints."""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse

from backend.api.deps import (
    get_dossier_service,
    get_request_context,
    no_store,
    require_permission,
)
from backend.modules.dossier.schemas import (
    DossierRead,
    SubmissionAccessLogList,
)
from backend.modules.dossier.service import (
    DossierDownload,
    DossierService,
    content_disposition,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.shared.domain import (
    SubmissionAccessKind,
    SubmissionAccessRoleScope,
    SubmissionFileKind,
)

router = APIRouter(tags=["dossier"], dependencies=[Depends(no_store)])


def _stream_response(result: DossierDownload) -> StreamingResponse:
    def stream() -> Iterator[bytes]:
        try:
            while True:
                chunk = result.handle.read(1024 * 1024)
                if not chunk:
                    break
                yield chunk
        finally:
            result.handle.close()

    headers = {
        "Content-Length": str(result.size_bytes),
        "Content-Disposition": content_disposition(result.filename),
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
    }
    return StreamingResponse(
        stream(),
        media_type=result.media_type,
        headers=headers,
    )


@router.get(
    "/attempts/{attempt_id}/dossier",
    response_model=DossierRead,
    summary="Read the approved-defence dossier for an attempt",
)
def get_attempt_dossier(
    attempt_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SUBMISSION_DOSSIER_READ)),
    ],
    service: Annotated[DossierService, Depends(get_dossier_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DossierRead:
    return service.get_dossier(actor, attempt_id, context)


@router.get(
    "/attempts/{attempt_id}/dossier/files/{file_kind}",
    response_class=StreamingResponse,
    summary="Download an approved-defence dossier file",
)
def download_attempt_dossier_file(
    attempt_id: str,
    file_kind: SubmissionFileKind,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SUBMISSION_DOSSIER_DOWNLOAD)),
    ],
    service: Annotated[DossierService, Depends(get_dossier_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> StreamingResponse:
    return _stream_response(service.download_file(actor, attempt_id, file_kind, context))


@router.get(
    "/defence-appointments/{appointment_id}/dossier",
    response_model=DossierRead,
    summary="Read the approved-defence dossier for an appointment's attempt",
)
def get_appointment_dossier(
    appointment_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SUBMISSION_DOSSIER_READ)),
    ],
    service: Annotated[DossierService, Depends(get_dossier_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DossierRead:
    return service.get_dossier_for_appointment(actor, appointment_id, context)


@router.get(
    "/defence-appointments/{appointment_id}/dossier/files/{file_kind}",
    response_class=StreamingResponse,
    summary="Download an appointment dossier file",
)
def download_appointment_dossier_file(
    appointment_id: str,
    file_kind: SubmissionFileKind,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SUBMISSION_DOSSIER_DOWNLOAD)),
    ],
    service: Annotated[DossierService, Depends(get_dossier_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> StreamingResponse:
    return _stream_response(
        service.download_file_for_appointment(actor, appointment_id, file_kind, context)
    )


@router.get(
    "/submission-versions/{version_id}/access-log",
    response_model=SubmissionAccessLogList,
    summary="List sensitive access events for a submission version",
)
def list_submission_access_log(
    version_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SUBMISSION_ACCESS_LOG_READ)),
    ],
    service: Annotated[DossierService, Depends(get_dossier_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
    access_kind: Annotated[SubmissionAccessKind | None, Query()] = None,
    role_scope: Annotated[SubmissionAccessRoleScope | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SubmissionAccessLogList:
    return service.list_access_log(
        actor,
        version_id,
        access_kind=access_kind,
        role_scope=role_scope,
        limit=limit,
        offset=offset,
        context=context,
    )
