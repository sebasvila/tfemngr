"""Authentication, session, password, and MFA endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from backend.api.deps import (
    clear_session_cookies,
    get_app_settings,
    get_auth_service,
    get_current_actor,
    get_request_context,
    no_store,
    require_csrf,
    require_full_csrf,
    set_session_cookies,
)
from backend.config import Settings
from backend.modules.identity.schemas import (
    ActivateAccountRequest,
    LocaleUpdateRequest,
    LoginRequest,
    MfaCodeRequest,
    MfaDisableRequest,
    MfaSetupResponse,
    PasswordChangeRequest,
    ResetPasswordRequest,
    SessionState,
)
from backend.modules.identity.service import (
    Actor,
    AuthService,
    RequestContext,
    session_state,
)

router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    dependencies=[Depends(no_store)],
)


@router.post(
    "/login",
    response_model=SessionState,
    summary="Sign in with corporate user ID and password",
)
def login(
    payload: LoginRequest,
    response: Response,
    request: Request,
    auth: Annotated[AuthService, Depends(get_auth_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> SessionState:
    """Create a browser session and report the next required security step."""

    issued = auth.login(login_id=payload.login_id, password=payload.password, context=context)
    request.state.actor_user_id = issued.actor.user_id
    set_session_cookies(
        response,
        settings=auth.settings,
        issued=issued,
    )
    return session_state(issued.actor)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Sign out and revoke the current session",
)
def logout(
    response: Response,
    actor: Annotated[Actor, Depends(require_csrf)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
    settings: Annotated[Settings, Depends(get_app_settings)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> None:
    """Revoke the session server-side and clear browser cookies."""

    auth.logout(actor, context)
    clear_session_cookies(response, settings=settings)


@router.get(
    "/session",
    response_model=SessionState,
    summary="Read the current browser session",
)
def current_session(actor: Annotated[Actor, Depends(get_current_actor)]) -> SessionState:
    """Return the current account and any remaining security step."""

    return session_state(actor)


@router.patch(
    "/preferences",
    response_model=SessionState,
    summary="Update the account interface language",
)
def update_preferences(
    payload: LocaleUpdateRequest,
    actor: Annotated[Actor, Depends(require_csrf)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> SessionState:
    """Persist the preferred locale and return the refreshed session state."""

    updated = auth.update_locale(actor, locale=payload.locale, context=context)
    return session_state(updated)


@router.post(
    "/change-password",
    response_model=SessionState,
    summary="Change the current account password",
)
def change_password(
    payload: PasswordChangeRequest,
    actor: Annotated[Actor, Depends(require_csrf)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> SessionState:
    """Change the password and revoke all other sessions."""

    updated = auth.change_password(
        actor,
        current_password=payload.current_password,
        new_password=payload.new_password,
        context=context,
    )
    return session_state(updated)


@router.post(
    "/activate",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Activate an invited account",
)
def activate_account(
    payload: ActivateAccountRequest,
    auth: Annotated[AuthService, Depends(get_auth_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> None:
    """Consume an activation token and set the account password."""

    auth.activate_account(
        token=payload.token,
        new_password=payload.password,
        context=context,
    )


@router.post(
    "/reset-password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Reset a password with a single-use token",
)
def reset_password(
    payload: ResetPasswordRequest,
    auth: Annotated[AuthService, Depends(get_auth_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> None:
    """Consume a password-reset token and revoke existing sessions."""

    auth.reset_password(
        token=payload.token,
        new_password=payload.new_password,
        context=context,
    )


@router.post(
    "/mfa/setup",
    response_model=MfaSetupResponse,
    summary="Start TOTP multi-factor setup",
)
def setup_mfa(
    actor: Annotated[Actor, Depends(require_csrf)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
) -> MfaSetupResponse:
    """Generate a pending TOTP secret and provisioning URI."""

    secret, uri = auth.setup_mfa(actor)
    return MfaSetupResponse(secret=secret, otpauth_uri=uri)


@router.post(
    "/mfa/enable",
    response_model=SessionState,
    summary="Confirm and enable TOTP multi-factor authentication",
)
def enable_mfa(
    payload: MfaCodeRequest,
    actor: Annotated[Actor, Depends(require_csrf)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> SessionState:
    """Verify the pending secret and enable MFA for the account."""

    updated = auth.enable_mfa(actor, code=payload.code, context=context)
    return session_state(updated)


@router.post(
    "/mfa/verify",
    response_model=SessionState,
    summary="Verify a TOTP code for the current session",
)
def verify_mfa(
    payload: MfaCodeRequest,
    actor: Annotated[Actor, Depends(require_csrf)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> SessionState:
    """Elevate a password-authenticated session after TOTP verification."""

    updated = auth.verify_mfa(actor, code=payload.code, context=context)
    return session_state(updated)


@router.post(
    "/mfa/disable",
    response_model=SessionState,
    summary="Disable optional TOTP multi-factor authentication",
)
def disable_mfa(
    payload: MfaDisableRequest,
    actor: Annotated[Actor, Depends(require_full_csrf)],
    auth: Annotated[AuthService, Depends(get_auth_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> SessionState:
    """Disable MFA for a non-superuser after password and TOTP re-authentication."""

    updated = auth.disable_mfa(
        actor,
        current_password=payload.current_password,
        code=payload.code,
        context=context,
    )
    return session_state(updated)
