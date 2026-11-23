"""Foundation policy settings endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.api.deps import (
    get_admin_settings_service,
    get_request_context,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.admin.schemas import (
    AdminSettingsRead,
    DefendedRetentionSettingRead,
    DefendedRetentionSettingUpdate,
    EmailSignatureRead,
    EmailSignatureUpdate,
    TopicInactivitySettingRead,
    TopicInactivitySettingUpdate,
)
from backend.modules.admin.service import AdminSettingsService
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission

router = APIRouter(
    prefix="/admin/settings",
    tags=["settings"],
    dependencies=[Depends(no_store)],
)


@router.get("", response_model=AdminSettingsRead, summary="Read foundation settings")
def get_settings(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.FOUNDATION_SETTINGS_READ)),
    ],
    service: Annotated[AdminSettingsService, Depends(get_admin_settings_service)],
) -> AdminSettingsRead:
    return service.get_settings(actor)


@router.get(
    "/topic-inactivity",
    response_model=TopicInactivitySettingRead,
    summary="Read the topic-inactivity threshold",
)
def get_topic_inactivity(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.FOUNDATION_SETTINGS_READ)),
    ],
    service: Annotated[AdminSettingsService, Depends(get_admin_settings_service)],
) -> TopicInactivitySettingRead:
    return service.get_topic_inactivity(actor)


@router.put(
    "/topic-inactivity",
    response_model=TopicInactivitySettingRead,
    summary="Update the topic-inactivity threshold",
)
def update_topic_inactivity(
    payload: TopicInactivitySettingUpdate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.FOUNDATION_SETTINGS_WRITE)),
    ],
    service: Annotated[AdminSettingsService, Depends(get_admin_settings_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TopicInactivitySettingRead:
    return service.update_topic_inactivity(actor, payload, context)


@router.get(
    "/defended-retention",
    response_model=DefendedRetentionSettingRead,
    summary="Read the defended-thesis retention period",
)
def get_defended_retention(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.FOUNDATION_SETTINGS_READ)),
    ],
    service: Annotated[AdminSettingsService, Depends(get_admin_settings_service)],
) -> DefendedRetentionSettingRead:
    return service.get_defended_retention(actor)


@router.put(
    "/defended-retention",
    response_model=DefendedRetentionSettingRead,
    summary="Update the defended-thesis retention period",
)
def update_defended_retention(
    payload: DefendedRetentionSettingUpdate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.FOUNDATION_SETTINGS_WRITE)),
    ],
    service: Annotated[AdminSettingsService, Depends(get_admin_settings_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DefendedRetentionSettingRead:
    return service.update_defended_retention(actor, payload, context)


@router.get(
    "/email-signature",
    response_model=EmailSignatureRead,
    summary="Read the workflow email signature",
)
def get_email_signature(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.FOUNDATION_SETTINGS_READ)),
    ],
    service: Annotated[AdminSettingsService, Depends(get_admin_settings_service)],
) -> EmailSignatureRead:
    return service.get_email_signature(actor)


@router.put(
    "/email-signature",
    response_model=EmailSignatureRead,
    summary="Update the workflow email signature",
)
def update_email_signature(
    payload: EmailSignatureUpdate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.FOUNDATION_SETTINGS_WRITE)),
    ],
    service: Annotated[AdminSettingsService, Depends(get_admin_settings_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> EmailSignatureRead:
    return service.update_email_signature(actor, payload, context)
