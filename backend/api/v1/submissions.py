"""Submission upload, metadata read, and authorized file download endpoints."""

from __future__ import annotations

import contextlib
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Request, Response
from fastapi.responses import StreamingResponse
from starlette.datastructures import UploadFile as StarletteUploadFile

from backend.api.deps import (
    get_request_context,
    get_submission_service,
    no_store,
    require_full_actor,
    require_permission_mutation,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.submissions.schemas import (
    SubmissionRead,
    SubmissionUploadResultRead,
    SubmissionVersionList,
    SubmissionVersionRead,
)
from backend.modules.submissions.service import (
    SubmissionService,
    content_disposition,
)
from backend.platform.errors import ErrorCode, ProblemException
from backend.shared.domain import SubmissionFileKind

router = APIRouter(tags=["submissions"], dependencies=[Depends(no_store)])

_UPLOAD_REQUEST_BODY = {
    "requestBody": {
        "required": True,
        "content": {
            "multipart/form-data": {
                "schema": {
                    "type": "object",
                    "required": ["manuscript"],
                    "properties": {
                        "manuscript": {"type": "string", "format": "binary"},
                        "auxiliary": {"type": "string", "format": "binary"},
                        "expected_active_version_id": {"type": "string"},
                    },
                }
            }
        },
    }
}


@router.post(
    "/attempts/{attempt_id}/submissions",
    response_model=SubmissionUploadResultRead,
    status_code=201,
    summary="Upload a submission version",
    openapi_extra=_UPLOAD_REQUEST_BODY,
)
async def upload_submission(
    attempt_id: str,
    request: Request,
    response: Response,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SUBMISSION_UPLOAD)),
    ],
    service: Annotated[SubmissionService, Depends(get_submission_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
    idempotency_key: Annotated[
        str | None,
        Header(alias="Idempotency-Key"),
    ] = None,
) -> SubmissionUploadResultRead:
    try:
        form = await request.form()
    except Exception as exc:
        raise ProblemException(
            status_code=422,
            code=ErrorCode.VALIDATION_ERROR,
            detail="The upload request could not be read.",
        ) from exc
    file_parts: list[tuple[str, StarletteUploadFile]] = []
    expected_values: list[str] = []
    for key, value in form.multi_items():
        if isinstance(value, StarletteUploadFile):
            file_parts.append((key, value))
        elif key == "expected_active_version_id":
            expected_values.append(str(value))
    expected = expected_values[0] if expected_values else None
    try:
        result = await service.upload_submission(
            actor,
            attempt_id,
            file_parts=file_parts,
            expected_active_version_id=expected,
            idempotency_key=idempotency_key,
            context=context,
        )
    finally:
        for _key, upload in file_parts:
            with contextlib.suppress(Exception):
                await upload.close()
    response.status_code = 200 if result.replayed else 201
    return result


@router.get(
    "/attempts/{attempt_id}/submission",
    response_model=SubmissionRead,
    summary="Read the submission for an attempt",
)
def get_attempt_submission(
    attempt_id: str,
    actor: Annotated[Actor, Depends(require_full_actor)],
    service: Annotated[SubmissionService, Depends(get_submission_service)],
) -> SubmissionRead:
    return service.get_submission_for_attempt(actor, attempt_id)


@router.get(
    "/submissions/{submission_id}",
    response_model=SubmissionRead,
    summary="Read a submission aggregate",
)
def get_submission(
    submission_id: str,
    actor: Annotated[Actor, Depends(require_full_actor)],
    service: Annotated[SubmissionService, Depends(get_submission_service)],
) -> SubmissionRead:
    return service.get_submission(actor, submission_id)


@router.get(
    "/submissions/{submission_id}/versions",
    response_model=SubmissionVersionList,
    summary="List submission versions",
)
def list_submission_versions(
    submission_id: str,
    actor: Annotated[Actor, Depends(require_full_actor)],
    service: Annotated[SubmissionService, Depends(get_submission_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SubmissionVersionList:
    return service.list_versions(
        actor,
        submission_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/submission-versions/{version_id}",
    response_model=SubmissionVersionRead,
    summary="Read a submission version and its file metadata",
)
def get_submission_version(
    version_id: str,
    actor: Annotated[Actor, Depends(require_full_actor)],
    service: Annotated[SubmissionService, Depends(get_submission_service)],
) -> SubmissionVersionRead:
    return service.get_version(actor, version_id)


@router.get(
    "/submission-versions/{version_id}/files/{file_kind}",
    response_class=StreamingResponse,
    summary="Download a submission file",
)
def download_submission_file(
    version_id: str,
    file_kind: SubmissionFileKind,
    actor: Annotated[Actor, Depends(require_full_actor)],
    service: Annotated[SubmissionService, Depends(get_submission_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> StreamingResponse:
    result = service.download_file(actor, version_id, file_kind, context)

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
