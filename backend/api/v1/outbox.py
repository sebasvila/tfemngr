"""Operational outbox and test-email administration endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from backend.api.deps import (
    get_outbox_service,
    get_request_context,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.notifications.models import OutboxStatus
from backend.modules.notifications.schemas import (
    OutboxEventDetail,
    OutboxEventList,
    OutboxRetryResponse,
    TestEmailRequest,
    TestEmailResponse,
)
from backend.modules.notifications.service import OutboxService

router = APIRouter(
    prefix="/admin/outbox",
    tags=["outbox"],
    dependencies=[Depends(no_store)],
)


@router.post(
    "/test-email",
    response_model=TestEmailResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Queue a bilingual test email",
)
def enqueue_test_email(
    payload: TestEmailRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.OUTBOX_MANAGE))],
    service: Annotated[OutboxService, Depends(get_outbox_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TestEmailResponse:
    """Write an email intent to the outbox; the worker performs delivery."""

    return service.enqueue_test_email(actor, payload, context)


@router.get(
    "/events",
    response_model=OutboxEventList,
    summary="List outbox events",
)
def list_events(
    actor: Annotated[Actor, Depends(require_permission(Permission.OUTBOX_READ))],
    service: Annotated[OutboxService, Depends(get_outbox_service)],
    outbox_status: Annotated[OutboxStatus | None, Query(alias="status")] = None,
    event_type: Annotated[str | None, Query(max_length=80)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> OutboxEventList:
    """Return the operational event list, including dead letters and reasons."""

    return service.list_events(
        actor,
        status=outbox_status,
        event_type=event_type,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/events/{event_id}",
    response_model=OutboxEventDetail,
    summary="Read an outbox event and its delivery attempts",
)
def get_event(
    event_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.OUTBOX_READ))],
    service: Annotated[OutboxService, Depends(get_outbox_service)],
) -> OutboxEventDetail:
    """Return the payload and attempt history for one event."""

    return service.get_event(actor, event_id)


@router.post(
    "/events/{event_id}/retry",
    response_model=OutboxRetryResponse,
    summary="Resend a dead-letter event",
)
def retry_event(
    event_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.OUTBOX_MANAGE))],
    service: Annotated[OutboxService, Depends(get_outbox_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> OutboxRetryResponse:
    """Reset a dead-letter event to pending and audit the manual resend."""

    return service.retry_dead_letter(actor, event_id, context)
