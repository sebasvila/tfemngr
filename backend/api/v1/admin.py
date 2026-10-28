"""Account and role administration endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from backend.api.deps import (
    get_request_context,
    get_user_admin_service,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.models import TokenPurpose, UserStatus
from backend.modules.identity.roles import Permission, Role
from backend.modules.identity.schemas import (
    MfaPolicyRead,
    MfaPolicyUpdate,
    RoleList,
    RoleReplaceRequest,
    TokenIssueResponse,
    UserCreateRequest,
    UserCreateResponse,
    UserList,
    UserRead,
    UserUpdateRequest,
)
from backend.modules.identity.service import Actor, RequestContext, UserAdminService

router = APIRouter(
    prefix="/admin",
    tags=["administration"],
    dependencies=[Depends(no_store)],
)


@router.get(
    "/mfa-policy",
    response_model=MfaPolicyRead,
    summary="Read the clerk MFA policy",
)
def get_mfa_policy(
    actor: Annotated[Actor, Depends(require_permission(Permission.MFA_POLICY_MANAGE))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
) -> MfaPolicyRead:
    return service.get_mfa_policy(actor)


@router.put(
    "/mfa-policy",
    response_model=MfaPolicyRead,
    summary="Update the clerk MFA policy",
)
def update_mfa_policy(
    payload: MfaPolicyUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.MFA_POLICY_MANAGE))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> MfaPolicyRead:
    return service.update_mfa_policy(
        actor,
        clerks_required=payload.clerks_required,
        version=payload.version,
        context=context,
    )


@router.get(
    "/users",
    response_model=UserList,
    summary="List accounts",
)
def list_users(
    actor: Annotated[Actor, Depends(require_permission(Permission.USERS_READ))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    account_status: Annotated[UserStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> UserList:
    """Return a filtered, paginated account list."""

    return service.list_users(
        actor,
        search=search,
        status=account_status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/roles",
    response_model=RoleList,
    summary="List roles available for assignment",
)
def list_roles(
    actor: Annotated[Actor, Depends(require_permission(Permission.USERS_READ))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
) -> RoleList:
    """Return the role catalogue annotated with grant permissions."""

    return service.role_options(actor)


@router.post(
    "/users",
    response_model=UserCreateResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Invite an account",
)
def create_user(
    payload: UserCreateRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> UserCreateResponse:
    """Create a pending account and return its one-time activation token."""

    return service.create_user(
        actor,
        login_id=payload.login_id,
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        id_card_number=payload.id_card_number,
        context=context,
    )


@router.get(
    "/users/{user_id}",
    response_model=UserRead,
    summary="Read an account",
)
def get_user(
    user_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.USERS_READ))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
) -> UserRead:
    """Return one account and its roles."""

    return service.get_user(actor, user_id)


@router.patch(
    "/users/{user_id}",
    response_model=UserRead,
    summary="Update an account",
)
def update_user(
    user_id: str,
    payload: UserUpdateRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> UserRead:
    """Update account identity fields or enable/disable an account."""

    return service.update_user(
        actor,
        user_id=user_id,
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        id_card_number=payload.id_card_number,
        status=payload.status,
        version=payload.version,
        context=context,
    )


@router.put(
    "/users/{user_id}/roles",
    response_model=UserRead,
    summary="Replace an account's roles",
)
def replace_roles(
    user_id: str,
    payload: RoleReplaceRequest,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.ROLES_MANAGE))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> UserRead:
    """Replace role grants without allowing privilege escalation."""

    grants: dict[Role, set[str]] = {}
    for grant in payload.grants:
        grants.setdefault(grant.role, set()).update(grant.degree_ids)
    return service.replace_roles(
        actor,
        user_id=user_id,
        grants=grants,
        version=payload.version,
        context=context,
    )


@router.post(
    "/users/{user_id}/activation-token",
    response_model=TokenIssueResponse,
    summary="Issue a single-use activation token",
)
def issue_activation_token(
    user_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TokenIssueResponse:
    """Replace any pending activation token with a new one."""

    return service.issue_token(
        actor,
        user_id=user_id,
        purpose=TokenPurpose.ACTIVATION,
        context=context,
    )


@router.post(
    "/users/{user_id}/password-reset-token",
    response_model=TokenIssueResponse,
    summary="Issue a single-use password-reset token",
)
def issue_password_reset_token(
    user_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.USERS_MANAGE))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TokenIssueResponse:
    """Replace any pending reset token with a new one and revoke nothing yet."""

    return service.issue_token(
        actor,
        user_id=user_id,
        purpose=TokenPurpose.PASSWORD_RESET,
        context=context,
    )


@router.post(
    "/users/{user_id}/reset-mfa",
    response_model=UserRead,
    summary="Reset an account's multi-factor configuration",
)
def reset_mfa(
    user_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.MFA_POLICY_MANAGE))],
    service: Annotated[UserAdminService, Depends(get_user_admin_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> UserRead:
    """Remove MFA material and revoke the target account's sessions."""

    return service.reset_mfa(actor, user_id=user_id, context=context)
