"""Person-centric directory administration endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from backend.api.deps import (
    get_directory_service,
    get_request_context,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.directory.schemas import (
    AccessDisableRequest,
    AccessEnableRequest,
    AccountAccessState,
    DirectoryPersonList,
    DirectoryPersonRead,
    MfaRequirementRequest,
    PersonCreateRequest,
    PersonRelationship,
    PersonRoleReplaceRequest,
    PersonUpdateRequest,
    ProfileAddRequest,
    ProfileStatusRequest,
    StaffProfileUpdate,
    TemporaryPasswordResponse,
)
from backend.modules.directory.service import DirectoryService
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission

router = APIRouter(
    prefix="/admin/people",
    tags=["directory"],
    dependencies=[Depends(no_store)],
)


@router.get(
    "",
    response_model=DirectoryPersonList,
    summary="List people in the administration directory",
)
def list_people(
    actor: Annotated[Actor, Depends(require_permission(Permission.PEOPLE_READ))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    relationship: Annotated[PersonRelationship | None, Query()] = None,
    access_state: Annotated[AccountAccessState | None, Query(alias="state")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DirectoryPersonList:
    return service.list_people(
        actor,
        search=search,
        relationship=relationship,
        state=access_state,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=DirectoryPersonRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a person and their account",
)
def create_person(
    payload: PersonCreateRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.PEOPLE_WRITE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.create_person(actor, payload, context)


@router.get(
    "/{person_id}",
    response_model=DirectoryPersonRead,
    summary="Read one person",
)
def get_person(
    person_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.PEOPLE_READ))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
) -> DirectoryPersonRead:
    return service.get_person(actor, person_id)


@router.patch(
    "/{person_id}",
    response_model=DirectoryPersonRead,
    summary="Update a person's identity",
)
def update_person(
    person_id: str,
    payload: PersonUpdateRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.PEOPLE_WRITE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.update_person(
        actor,
        person_id=person_id,
        payload=payload,
        context=context,
    )


@router.post(
    "/{person_id}/profiles",
    response_model=DirectoryPersonRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a profile to a person",
)
def add_profile(
    person_id: str,
    payload: ProfileAddRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.PEOPLE_WRITE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.add_profile(
        actor,
        person_id=person_id,
        payload=payload,
        context=context,
    )


@router.patch(
    "/{person_id}/profiles/STAFF",
    response_model=DirectoryPersonRead,
    summary="Update the Staff profile",
)
def update_staff_profile(
    person_id: str,
    payload: StaffProfileUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.update_staff_profile(
        actor,
        person_id=person_id,
        payload=payload,
        context=context,
    )


@router.post(
    "/{person_id}/profiles/{kind}/disable",
    response_model=DirectoryPersonRead,
    summary="Disable one profile without disabling the account",
)
def disable_profile(
    person_id: str,
    kind: PersonRelationship,
    payload: ProfileStatusRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.disable_profile(
        actor,
        person_id=person_id,
        kind=kind,
        payload=payload,
        context=context,
    )


@router.post(
    "/{person_id}/profiles/{kind}/enable",
    response_model=DirectoryPersonRead,
    summary="Re-enable a profile",
)
def enable_profile(
    person_id: str,
    kind: PersonRelationship,
    payload: ProfileStatusRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.enable_profile(
        actor,
        person_id=person_id,
        kind=kind,
        payload=payload,
        context=context,
    )


@router.put(
    "/{person_id}/mfa-requirement",
    response_model=DirectoryPersonRead,
    summary="Require or stop requiring MFA for an account",
)
def set_mfa_requirement(
    person_id: str,
    payload: MfaRequirementRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.MFA_POLICY_MANAGE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.set_mfa_requirement(
        actor,
        person_id=person_id,
        payload=payload,
        context=context,
    )


@router.put(
    "/{person_id}/roles",
    response_model=DirectoryPersonRead,
    summary="Replace profile-scoped optional responsibilities",
)
def replace_roles(
    person_id: str,
    payload: PersonRoleReplaceRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.ROLES_MANAGE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.replace_roles(
        actor,
        person_id=person_id,
        payload=payload,
        context=context,
    )


@router.post(
    "/{person_id}/access/disable",
    response_model=DirectoryPersonRead,
    summary="Disable sign-in access for a person",
)
def disable_access(
    person_id: str,
    payload: AccessDisableRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.disable_access(
        actor,
        person_id=person_id,
        payload=payload,
        context=context,
    )


@router.post(
    "/{person_id}/access/enable",
    response_model=DirectoryPersonRead,
    summary="Re-enable sign-in access",
)
def enable_access(
    person_id: str,
    payload: AccessEnableRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DirectoryPersonRead:
    return service.enable_access(
        actor,
        person_id=person_id,
        payload=payload,
        context=context,
    )


@router.post(
    "/{person_id}/first-login",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Resend first-login instructions",
)
def resend_first_login(
    person_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> None:
    service.resend_first_login(actor, person_id=person_id, context=context)


@router.post(
    "/{person_id}/temporary-password",
    response_model=TemporaryPasswordResponse,
    summary="Set a temporary password as a superuser",
)
def force_temporary_password(
    person_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[DirectoryService, Depends(get_directory_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TemporaryPasswordResponse:
    return service.force_temporary_password(actor, person_id=person_id, context=context)
