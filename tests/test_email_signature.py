"""The workflow email signature is a short, per-language foundation setting."""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.modules.identity.roles import Role
from tests.support import complete_mfa, create_account


def login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text


def csrf(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


DEFAULT_CA = "Aquest correu forma part de la configuració inicial del sistema."


def test_signature_defaults_and_update(superuser_client) -> None:
    admin, headers, _ = superuser_client

    initial = admin.get("/api/v1/admin/settings/email-signature")
    assert initial.status_code == 200, initial.text
    body = initial.json()
    assert body["max_length"] == 200
    assert body["ca"] == DEFAULT_CA
    assert body["en"] == "This message is part of the initial system verification."
    assert body["version"] == 1

    updated = admin.put(
        "/api/v1/admin/settings/email-signature",
        headers=headers,
        json={
            "ca": "  OficinaTFE · UPC Manresa  ",
            "en": "OficinaTFE · UPC Manresa",
            "version": 1,
        },
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["ca"] == "OficinaTFE · UPC Manresa"
    version = updated.json()["version"]

    too_long = admin.put(
        "/api/v1/admin/settings/email-signature",
        headers=headers,
        json={"ca": "x" * 201, "en": "x", "version": version},
    )
    assert too_long.status_code == 422, too_long.text

    cleared = admin.put(
        "/api/v1/admin/settings/email-signature",
        headers=headers,
        json={"ca": "", "en": "", "version": version},
    )
    assert cleared.status_code == 200, cleared.text
    assert (
        cleared.json()["ca"] == "Aquest correu forma part de la configuració inicial del sistema."
    )


def test_clerk_admin_opens_the_signature_but_cannot_change_it(
    superuser_client,
    database,
) -> None:
    admin, headers, _ = superuser_client
    updated = admin.put(
        "/api/v1/admin/settings/email-signature",
        headers=headers,
        json={"ca": "Secretaria", "en": "Registrar's Office", "version": 1},
    )
    assert updated.status_code == 200, updated.text

    email = "signature.clerk@example.com"
    create_account(
        database,
        email=email,
        password="Clerk-Signature-2026!Aa",
        roles=(Role.CLERK_ADMIN,),
    )
    client = TestClient(admin.app)
    with client:
        login(client, email, "Clerk-Signature-2026!Aa")
        complete_mfa(client)
        read = client.get("/api/v1/admin/settings/email-signature")
        assert read.status_code == 200, read.text
        assert read.json()["ca"] == "Secretaria"
        refused = client.put(
            "/api/v1/admin/settings/email-signature",
            headers=csrf(client),
            json={"ca": "x", "en": "x", "version": 2},
        )
        assert refused.status_code == 403, refused.text


def test_saved_signature_reaches_rendered_mail_and_skips_security_flows(
    superuser_client,
) -> None:
    admin, headers, _ = superuser_client
    saved = admin.put(
        "/api/v1/admin/settings/email-signature",
        headers=headers,
        json={"ca": "Secretaria acadèmica", "en": "Registrar's Office", "version": 1},
    )
    assert saved.status_code == 200, saved.text

    from backend.modules.notifications.contracts import EmailLocale
    from backend.modules.notifications.templates import (
        PASSWORD_RESET_TEMPLATE_KEY,
        TEST_TEMPLATE_KEY,
        render_template,
    )

    signed = render_template(
        template_key=TEST_TEMPLATE_KEY,
        template_version=1,
        locale=EmailLocale.CA,
        variables={"recipient": "someone@example.com"},
        signature="Secretaria acadèmica",
    )
    assert signed.text_body.endswith("--\nSecretaria acadèmica")

    security = render_template(
        template_key=PASSWORD_RESET_TEMPLATE_KEY,
        template_version=1,
        locale=EmailLocale.CA,
        variables={
            "recipient": "someone@example.com",
            "reset_url": "https://example.test/reset",
            "expires_minutes": "30",
        },
        signature="Secretaria acadèmica",
    )
    assert "Secretaria acadèmica" not in security.text_body
