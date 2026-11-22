"""Shared HTTP helpers for API and integration tests."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.support import complete_mfa


def _login_value(login_or_email: str) -> str:
    return login_or_email.split("@", 1)[0] if "@" in login_or_email else login_or_email


def login(
    client: TestClient,
    login_or_email: str,
    password: str,
) -> dict[str, object]:
    """Log in and return the authentication state."""

    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": _login_value(login_or_email), "password": password},
    )
    assert response.status_code == 200, response.text
    return dict(response.json())


def login_with_mfa(
    client: TestClient,
    login_or_email: str,
    password: str,
) -> dict[str, object]:
    """Log in and complete first-login MFA setup when required."""

    state = login(client, login_or_email, password)
    if state.get("next_step") == "MFA_SETUP":
        complete_mfa(client)
    return state


def csrf_headers(client: TestClient) -> dict[str, str]:
    """Return the CSRF header for the current test session."""

    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


@contextmanager
def client_for(
    app: FastAPI,
    login_or_email: str,
    password: str,
    *,
    mfa: bool = False,
) -> Iterator[TestClient]:
    """Open an authenticated test client for one account."""

    with TestClient(app) as client:
        if mfa:
            login_with_mfa(client, login_or_email, password)
        else:
            login(client, login_or_email, password)
        yield client
