"""Identity, session, MFA, authorization, and audit tests."""

from __future__ import annotations

import json
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from threading import Event, Thread
from typing import cast

import pyotp
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import select, text, update

from backend.config import Settings
from backend.main import create_app
from backend.modules.audit.models import AuditEvent
from backend.modules.identity.bootstrap import (
    BootstrapError,
)
from backend.modules.identity.bootstrap import (
    bootstrap_superuser as _bootstrap_superuser,
)
from backend.modules.identity.models import (
    AuthToken,
    User,
    UserSession,
    UserStatus,
)
from backend.modules.identity.passwords import (
    PasswordPolicyViolation,
    hash_password,
    validate_password,
    verify_password,
)
from backend.modules.identity.roles import (
    Permission,
    Role,
    can_manage_user,
    grantable_roles,
    permissions_for_roles,
)
from backend.modules.identity.schemas import NextStep
from backend.modules.identity.service import user_read
from backend.modules.people.models import Person, Teacher, TeacherArea
from backend.modules.reference.models import KnowledgeArea
from backend.platform.crypto import decrypt_text
from backend.platform.db import Database
from backend.platform.rate_limit import SlidingWindowRateLimiter
from backend.shared.time import utc_now
from tests.support import create_account as create_profile_account

SUPERUSER_EMAIL = "admin@example.com"
SUPERUSER_PASSWORD = "Initial-Horse-Battery-9"
SUPERUSER_NEW_PASSWORD = "Second-Horse-Battery-10"
CLERK_PASSWORD = "Clerk-Horse-Battery-11"


def in_email(email: str) -> str:
    return email.strip().lower().split("@", 1)[0]


def bootstrap_superuser(
    database: Database,
    settings: Settings,
    *,
    email: str,
    display_name: str,
    password: str,
) -> object:
    parts = display_name.split(maxsplit=1)
    return _bootstrap_superuser(
        database,
        settings,
        login_id=in_email(email),
        email=email,
        first_name=parts[0],
        last_name=parts[1] if len(parts) > 1 else "Unknown",
        password=password,
    )


def csrf_headers(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


def login(client: TestClient, email: str, password: str) -> dict[str, object]:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": in_email(email), "password": password},
    )
    assert response.status_code == 200, response.text
    return cast(dict[str, object], response.json())


def login_with_mfa(client: TestClient, email: str, password: str) -> dict[str, object]:
    state = login(client, email, password)
    if state.get("next_step") == "MFA_SETUP":
        setup = client.post("/api/v1/auth/mfa/setup", headers=csrf_headers(client))
        assert setup.status_code == 200, setup.text
        secret = str(setup.json()["secret"])
        confirmed = client.post(
            "/api/v1/auth/mfa/enable",
            json={"code": pyotp.TOTP(secret).now()},
            headers=csrf_headers(client),
        )
        assert confirmed.status_code == 200, confirmed.text
        return cast(dict[str, object], confirmed.json())
    return state


def activate_user(client: TestClient, token: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/activate",
        json={"token": token, "password": password},
    )
    assert response.status_code == 204, response.text


def enable_superuser(
    client: TestClient,
    *,
    current_password: str,
    new_password: str,
) -> str:
    headers = csrf_headers(client)
    response = client.post(
        "/api/v1/auth/change-password",
        json={"current_password": current_password, "new_password": new_password},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    response = client.post("/api/v1/auth/mfa/setup", headers=headers)
    assert response.status_code == 200, response.text
    secret = str(response.json()["secret"])
    response = client.post(
        "/api/v1/auth/mfa/enable",
        json={"code": pyotp.TOTP(secret).now()},
        headers=headers,
    )
    assert response.status_code == 200, response.text
    assert response.json()["next_step"] is None
    return secret


@pytest.fixture
def superuser_client(
    app: FastAPI,
    database: Database,
    app_settings: Settings,
) -> Iterator[tuple[TestClient, dict[str, str], str]]:
    bootstrap_superuser(
        database,
        app_settings,
        email=SUPERUSER_EMAIL,
        display_name="Administrator",
        password=SUPERUSER_PASSWORD,
    )
    with TestClient(app) as client:
        login(client, SUPERUSER_EMAIL, SUPERUSER_PASSWORD)
        secret = enable_superuser(
            client,
            current_password=SUPERUSER_PASSWORD,
            new_password=SUPERUSER_NEW_PASSWORD,
        )
        yield client, csrf_headers(client), secret


def create_active_user(
    database: Database,
    *,
    email: str,
    password: str,
    roles: tuple[Role, ...] = (),
) -> str:
    return create_profile_account(
        database,
        email=email,
        password=password,
        roles=roles,
    )


def test_bootstrap_creates_one_superuser_and_audit_entry(
    database: Database,
    app_settings: Settings,
) -> None:
    first = bootstrap_superuser(
        database,
        app_settings,
        email=SUPERUSER_EMAIL,
        display_name="Administrator",
        password=SUPERUSER_PASSWORD,
    )

    assert first.email == SUPERUSER_EMAIL
    assert first.roles == [Role.CLERK_PLAIN, Role.SUPERUSER]
    assert first.must_change_password is True
    assert first.mfa_enabled is False

    with database.read_session() as session:
        user = session.scalar(
            select(User)
            .join(Person, Person.id == User.person_id)
            .where(Person.email == SUPERUSER_EMAIL)
        )
        assert user is not None
        assert verify_password(SUPERUSER_PASSWORD, user.password_hash)
        event = session.scalar(select(AuditEvent).where(AuditEvent.action == "user.bootstrap"))
        assert event is not None
        assert event.actor_user_id is None

    with pytest.raises(BootstrapError, match="superuser already exists"):
        bootstrap_superuser(
            database,
            app_settings,
            email="second@example.com",
            display_name="Second",
            password="Third-Horse-Battery-12",
        )


def test_bootstrap_rejects_invalid_email(
    database: Database,
    app_settings: Settings,
) -> None:
    with pytest.raises(BootstrapError, match="valid email"):
        bootstrap_superuser(
            database,
            app_settings,
            email="not-an-email",
            display_name="Administrator",
            password=SUPERUSER_PASSWORD,
        )

    with database.read_session() as session:
        assert (
            session.scalar(
                select(User)
                .join(Person, Person.id == User.person_id)
                .where(Person.email == "not-an-email")
            )
            is None
        )


def test_login_password_change_mfa_gate_logout(
    app: FastAPI,
    database: Database,
    app_settings: Settings,
) -> None:
    bootstrap_superuser(
        database,
        app_settings,
        email=SUPERUSER_EMAIL,
        display_name="Administrator",
        password=SUPERUSER_PASSWORD,
    )
    with TestClient(app) as client:
        state = login(client, SUPERUSER_EMAIL, SUPERUSER_PASSWORD)
        assert state["next_step"] == NextStep.CHANGE_PASSWORD

        headers = csrf_headers(client)
        denied = client.get("/api/v1/admin/users")
        assert denied.status_code == 403
        assert denied.json()["code"] == "PASSWORD_CHANGE_REQUIRED"

        missing_csrf = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": SUPERUSER_PASSWORD,
                "new_password": SUPERUSER_NEW_PASSWORD,
            },
        )
        assert missing_csrf.status_code == 403
        assert missing_csrf.json()["code"] == "CSRF_INVALID"

        state = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": SUPERUSER_PASSWORD,
                "new_password": SUPERUSER_NEW_PASSWORD,
            },
            headers=headers,
        ).json()
        assert state["next_step"] == NextStep.MFA_SETUP

        denied = client.get("/api/v1/admin/users")
        assert denied.status_code == 403
        assert denied.json()["code"] == "MFA_REQUIRED"

        setup = client.post("/api/v1/auth/mfa/setup", headers=headers)
        assert setup.status_code == 200
        secret = setup.json()["secret"]
        enabled = client.post(
            "/api/v1/auth/mfa/enable",
            json={"code": pyotp.TOTP(secret).now()},
            headers=headers,
        )
        assert enabled.status_code == 200
        assert enabled.json()["next_step"] is None

        users = client.get("/api/v1/admin/users")
        assert users.status_code == 200
        assert users.json()["total"] == 1

        logged_out = client.post("/api/v1/auth/logout", headers=headers)
        assert logged_out.status_code == 204
        assert client.get("/api/v1/auth/session").status_code == 401
        assert "tfemngr_session" not in client.cookies


def test_mfa_verification_and_attempt_limit(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, headers, secret = superuser_client
    client.post("/api/v1/auth/logout", headers=headers)

    state = login(client, SUPERUSER_EMAIL, SUPERUSER_NEW_PASSWORD)
    assert state["next_step"] == NextStep.MFA_VERIFY
    assert client.get("/api/v1/admin/users").status_code == 403

    wrong_code = "000000" if pyotp.TOTP(secret).now() != "000000" else "111111"
    for _ in range(5):
        response = client.post(
            "/api/v1/auth/mfa/verify",
            json={"code": wrong_code},
            headers=csrf_headers(client),
        )
        assert response.status_code == 401
        assert response.json()["code"] == "MFA_INVALID"
    assert client.get("/api/v1/auth/session").status_code == 401
    locked = client.post(
        "/api/v1/auth/login",
        json={"login_id": in_email(SUPERUSER_EMAIL), "password": SUPERUSER_NEW_PASSWORD},
    )
    assert locked.status_code == 429
    assert locked.json()["code"] == "ACCOUNT_LOCKED"

    with database.write_session() as session:
        session.execute(
            update(User)
            .where(User.login_id == in_email(SUPERUSER_EMAIL))
            .values(locked_until=None, failed_login_count=0)
        )

    login(client, SUPERUSER_EMAIL, SUPERUSER_NEW_PASSWORD)
    verified = client.post(
        "/api/v1/auth/mfa/verify",
        json={"code": pyotp.TOTP(secret).now()},
        headers=csrf_headers(client),
    )
    assert verified.status_code == 200
    assert verified.json()["next_step"] is None
    assert client.get("/api/v1/admin/users").status_code == 200


def test_session_cookie_flags_and_csrf_cookie_is_readable(
    app: FastAPI,
    database: Database,
    app_settings: Settings,
) -> None:
    bootstrap_superuser(
        database,
        app_settings,
        email=SUPERUSER_EMAIL,
        display_name="Administrator",
        password=SUPERUSER_PASSWORD,
    )
    with TestClient(app) as client:
        response = client.post(
            "/api/v1/auth/login",
            json={"login_id": in_email(SUPERUSER_EMAIL), "password": SUPERUSER_PASSWORD},
        )
        set_cookies = response.headers.get_list("set-cookie")
        session_cookie = next(cookie for cookie in set_cookies if "tfemngr_session=" in cookie)
        csrf_cookie = next(cookie for cookie in set_cookies if "tfemngr_csrf=" in cookie)
        assert "HttpOnly" in session_cookie
        assert "HttpOnly" not in csrf_cookie
        assert "SameSite=lax" in session_cookie
        assert "Secure" not in session_cookie

        invalid = client.post(
            "/api/v1/auth/change-password",
            json={
                "current_password": SUPERUSER_PASSWORD,
                "new_password": SUPERUSER_NEW_PASSWORD,
            },
            headers={"X-CSRF-Token": "wrong-token"},
        )
        assert invalid.status_code == 403
        assert invalid.json()["code"] == "CSRF_INVALID"


def test_locale_preference_persists_and_is_audited(
    app: FastAPI,
    database: Database,
) -> None:
    create_active_user(
        database,
        email="locale@example.com",
        password=CLERK_PASSWORD,
    )
    with TestClient(app) as client:
        state = login(client, "locale@example.com", CLERK_PASSWORD)
        assert state["user"]["locale"] == "ca"

        missing_csrf = client.patch(
            "/api/v1/auth/preferences",
            json={"locale": "en"},
        )
        assert missing_csrf.status_code == 403
        assert missing_csrf.json()["code"] == "CSRF_INVALID"

        updated = client.patch(
            "/api/v1/auth/preferences",
            json={"locale": "en"},
            headers=csrf_headers(client),
        )
        assert updated.status_code == 200, updated.text
        assert updated.json()["user"]["locale"] == "en"

        invalid = client.patch(
            "/api/v1/auth/preferences",
            json={"locale": "fr"},
            headers=csrf_headers(client),
        )
        assert invalid.status_code == 422

        with database.read_session() as session:
            user = session.scalar(
                select(User)
                .join(Person, Person.id == User.person_id)
                .where(Person.email == "locale@example.com")
            )
            assert user is not None
            assert user.locale == "en"
            event = session.scalar(
                select(AuditEvent).where(AuditEvent.action == "user.locale_changed")
            )
            assert event is not None
            assert json.loads(event.before_json or "{}") == {"locale": "ca"}
            assert json.loads(event.after_json or "{}") == {"locale": "en"}

    with TestClient(app) as client:
        state = login(client, "locale@example.com", CLERK_PASSWORD)
        assert state["user"]["locale"] == "en"


def test_mfa_secret_is_encrypted_at_rest(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
    app_settings: Settings,
) -> None:
    _, _, secret = superuser_client
    with database.read_session() as session:
        user = session.scalar(
            select(User)
            .join(Person, Person.id == User.person_id)
            .where(Person.email == SUPERUSER_EMAIL)
        )
        assert user is not None
        assert user.mfa_secret_encrypted is not None
        assert secret not in user.mfa_secret_encrypted
        assert (
            decrypt_text(
                user.mfa_secret_encrypted,
                secret_key=app_settings.secret_key.get_secret_value(),
            )
            == secret
        )


def test_account_lockout_and_successful_login(
    app: FastAPI,
    database: Database,
) -> None:
    create_active_user(
        database,
        email="locked@example.com",
        password=CLERK_PASSWORD,
    )
    with TestClient(app) as client:
        for _ in range(5):
            response = client.post(
                "/api/v1/auth/login",
                json={"login_id": "locked", "password": "Wrong-Horse-Battery-99"},
            )
            assert response.status_code == 401
        locked = client.post(
            "/api/v1/auth/login",
            json={"login_id": "locked", "password": CLERK_PASSWORD},
        )
        assert locked.status_code == 429
        assert locked.json()["code"] == "ACCOUNT_LOCKED"
        assert int(locked.headers["Retry-After"]) > 0

    with database.write_session() as session:
        session.execute(
            update(User)
            .where(User.login_id == "locked")
            .values(locked_until=None, failed_login_count=0)
        )
    with TestClient(app) as client:
        state = login(client, "locked@example.com", CLERK_PASSWORD)
        assert state["next_step"] is None


def test_password_change_reauthentication_is_locked_out(
    app: FastAPI,
    database: Database,
) -> None:
    email = "reauth@example.com"
    create_active_user(database, email=email, password=CLERK_PASSWORD)
    with TestClient(app) as client:
        login(client, email, CLERK_PASSWORD)
        for _ in range(5):
            response = client.post(
                "/api/v1/auth/change-password",
                json={
                    "current_password": "Wrong-Horse-Battery-99",
                    "new_password": "Other-Horse-Battery-12",
                },
                headers=csrf_headers(client),
            )
            assert response.status_code == 401
            assert response.json()["code"] == "AUTHENTICATION_FAILED"
        assert client.get("/api/v1/auth/session").status_code == 401
        locked = client.post(
            "/api/v1/auth/login",
            json={"login_id": in_email(email), "password": CLERK_PASSWORD},
        )
        assert locked.status_code == 429
        assert locked.json()["code"] == "ACCOUNT_LOCKED"

    with database.write_session() as session:
        session.execute(
            update(User)
            .where(User.login_id == in_email(email))
            .values(locked_until=None, failed_login_count=0)
        )
    with TestClient(app) as client:
        state = login(client, email, CLERK_PASSWORD)
        assert state["next_step"] is None


def test_login_rate_limit(
    migrated_database_url: str,
    database: Database,
) -> None:
    settings = Settings(
        environment="test",
        database_url=migrated_database_url,
        secret_key=SecretStr("test-only-secret"),
        log_level="WARNING",
        login_rate_limit_attempts=2,
        login_max_failures=100,
    )
    create_active_user(
        database,
        email="rate@example.com",
        password=CLERK_PASSWORD,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        for _ in range(2):
            assert (
                client.post(
                    "/api/v1/auth/login",
                    json={"login_id": "rate", "password": "Wrong-Horse-Battery-99"},
                ).status_code
                == 401
            )
        limited = client.post(
            "/api/v1/auth/login",
            json={"login_id": "rate", "password": CLERK_PASSWORD},
        )
        assert limited.status_code == 429
        assert limited.json()["code"] == "RATE_LIMITED"
        assert int(limited.headers["Retry-After"]) >= 1


def test_activation_and_reset_tokens_are_single_use(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, admin_headers, _ = superuser_client
    created = admin_client.post(
        "/api/v1/admin/users",
        json={
            "login_id": "clerk",
            "first_name": "Clerk",
            "last_name": "User",
            "email": "clerk@example.com",
        },
        headers=admin_headers,
    )
    assert created.status_code == 201, created.text
    body = created.json()
    user_id = body["user"]["id"]
    activation_token = body["activation_token"]

    with database.read_session() as session:
        stored = session.scalar(select(AuthToken).where(AuthToken.user_id == user_id))
        assert stored is not None
        assert stored.token_hash != activation_token
        assert len(stored.token_hash) == 64

    user_app = create_app(app_settings)
    with TestClient(user_app) as user_client:
        activate_user(user_client, activation_token, CLERK_PASSWORD)
        reuse = user_client.post(
            "/api/v1/auth/activate",
            json={"token": activation_token, "password": "Other-Horse-Battery-12"},
        )
        assert reuse.status_code == 400
        assert reuse.json()["code"] == "INVALID_TOKEN"
        reuse_with_weak_password = user_client.post(
            "/api/v1/auth/activate",
            json={"token": activation_token, "password": "short"},
        )
        assert reuse_with_weak_password.status_code == 400
        assert reuse_with_weak_password.json()["code"] == "INVALID_TOKEN"
        state = login(user_client, "clerk@example.com", CLERK_PASSWORD)
        assert state["next_step"] is None

        reset = admin_client.post(
            f"/api/v1/admin/users/{user_id}/password-reset-token",
            headers=admin_headers,
        )
        assert reset.status_code == 200
        reset_token = reset.json()["token"]

        response = user_client.post(
            "/api/v1/auth/reset-password",
            json={"token": reset_token, "new_password": "Reset-Horse-Battery-13"},
        )
        assert response.status_code == 204
        assert user_client.get("/api/v1/auth/session").status_code == 401
        assert (
            user_client.post(
                "/api/v1/auth/login",
                json={"login_id": "clerk", "password": CLERK_PASSWORD},
            ).status_code
            == 401
        )
        login(user_client, "clerk@example.com", "Reset-Horse-Battery-13")
        reused = user_client.post(
            "/api/v1/auth/reset-password",
            json={"token": reset_token, "new_password": "Another-Horse-Battery-14"},
        )
        assert reused.status_code == 400


def test_student_session_includes_degree(
    app: FastAPI,
    database: Database,
) -> None:
    email = "session.student@example.com"
    password = "Student-Session-2026!Aa"
    create_profile_account(
        database,
        email=email,
        password=password,
        roles=(Role.STUDENT,),
    )

    student_client = TestClient(app)
    with student_client:
        state = login(student_client, email, password)
        degree = cast(dict[str, object], state["user"])["student_degree"]
        assert isinstance(degree, dict)
        assert degree["code"] == "TEST-DEG"
        assert degree["name"] == "Test degree"

        session = student_client.get("/api/v1/auth/session")
        assert session.status_code == 200, session.text
        assert session.json()["user"]["student_degree"]["code"] == "TEST-DEG"


def test_teacher_session_includes_knowledge_areas(
    app: FastAPI,
    database: Database,
) -> None:
    email = "session.teacher@example.com"
    password = "Teacher-Session-2026!Aa"
    create_profile_account(
        database,
        email=email,
        password=password,
        roles=(Role.TEACHER,),
    )

    with database.write_session() as session:
        person = session.scalar(select(Person).where(Person.email == email))
        assert person is not None
        teacher = session.scalar(select(Teacher).where(Teacher.person_id == person.id))
        assert teacher is not None
        area = KnowledgeArea(
            code="SESSION-AREA",
            name="Session area",
            status="ACTIVE",
        )
        session.add(area)
        session.flush()
        session.add(TeacherArea(teacher_id=teacher.id, area_id=area.id))

    teacher_client = TestClient(app)
    with teacher_client:
        state = login(teacher_client, email, password)
        areas = cast(dict[str, object], state["user"])["teacher_areas"]
        assert isinstance(areas, list)
        assert areas == [{"id": area.id, "code": "SESSION-AREA", "name": "Session area"}]

        session = teacher_client.get("/api/v1/auth/session")
        assert session.status_code == 200, session.text
        assert session.json()["user"]["teacher_areas"] == areas


def test_role_permissions_and_last_superuser_guard(
    app: FastAPI,
    app_settings: Settings,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, admin_headers, _ = superuser_client
    me = admin_client.get("/api/v1/auth/session").json()["user"]
    assert me["roles"] == ["CLERK_PLAIN", "SUPERUSER"]

    disable_self = admin_client.patch(
        f"/api/v1/admin/users/{me['id']}",
        json={"status": "DISABLED", "version": me["version"]},
        headers=admin_headers,
    )
    assert disable_self.status_code == 409
    assert disable_self.json()["code"] == "LAST_SUPERUSER"

    remove_own_role = admin_client.put(
        f"/api/v1/admin/users/{me['id']}/roles",
        json={"grants": [], "version": me["version"]},
        headers=admin_headers,
    )
    assert remove_own_role.status_code == 409
    assert remove_own_role.json()["code"] == "LAST_SUPERUSER"

    created = admin_client.post(
        "/api/v1/admin/users",
        json={
            "login_id": "clerk-admin",
            "first_name": "Clerk",
            "last_name": "Admin",
            "email": "clerk-admin@example.com",
        },
        headers=admin_headers,
    )
    clerk_id = created.json()["user"]["id"]
    activation = created.json()["activation_token"]
    assigned = admin_client.put(
        f"/api/v1/admin/users/{clerk_id}/roles",
        json={"grants": [{"role": "CLERK_ADMIN", "degree_ids": []}], "version": 1},
        headers=admin_headers,
    )
    assert assigned.status_code == 200, assigned.text

    clerk_app = create_app(app_settings)
    with TestClient(clerk_app) as clerk_client:
        activate_user(clerk_client, activation, CLERK_PASSWORD)
        login_with_mfa(clerk_client, "clerk-admin@example.com", CLERK_PASSWORD)
        clerk_headers = csrf_headers(clerk_client)

        assert clerk_client.get("/api/v1/admin/users").status_code == 200
        roles = clerk_client.get("/api/v1/admin/roles")
        assert roles.status_code == 200
        superuser_option = next(
            option for option in roles.json()["roles"] if option["value"] == "SUPERUSER"
        )
        assert superuser_option["grantable"] is False

        cannot_manage_superuser = clerk_client.patch(
            f"/api/v1/admin/users/{me['id']}",
            json={"first_name": "Renamed", "version": me["version"]},
            headers=clerk_headers,
        )
        assert cannot_manage_superuser.status_code == 403

        cannot_manage_superuser_roles = clerk_client.put(
            f"/api/v1/admin/people/{me['person_id']}/roles",
            json={"grants": [], "version": me["version"]},
            headers=clerk_headers,
        )
        assert cannot_manage_superuser_roles.status_code == 403
        assert cannot_manage_superuser_roles.json()["code"] == "NOT_AUTHORIZED"

        superuser_person = clerk_client.get(f"/api/v1/admin/people/{me['person_id']}")
        assert superuser_person.status_code == 200, superuser_person.text
        staff_profile = next(
            profile for profile in superuser_person.json()["profiles"] if profile["kind"] == "STAFF"
        )
        cannot_disable_superuser_profile = clerk_client.post(
            f"/api/v1/admin/people/{me['person_id']}/profiles/STAFF/disable",
            json={"version": staff_profile["version"]},
            headers=clerk_headers,
        )
        assert cannot_disable_superuser_profile.status_code == 403
        assert cannot_disable_superuser_profile.json()["code"] == "NOT_AUTHORIZED"

        ordinary = clerk_client.post(
            "/api/v1/admin/users",
            json={
                "login_id": "ordinary",
                "first_name": "Ordinary",
                "last_name": "User",
                "email": "ordinary@example.com",
            },
            headers=clerk_headers,
        )
        assert ordinary.status_code == 201
        ordinary_id = ordinary.json()["user"]["id"]

        cannot_grant_superuser = clerk_client.put(
            f"/api/v1/admin/users/{ordinary_id}/roles",
            json={"grants": [{"role": "SUPERUSER", "degree_ids": []}], "version": 1},
            headers=clerk_headers,
        )
        assert cannot_grant_superuser.status_code == 403
        assert cannot_grant_superuser.json()["code"] == "ROLE_NOT_ASSIGNABLE"


def test_role_changes_write_audit_events(
    app: FastAPI,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, admin_headers, _ = superuser_client
    created = admin_client.post(
        "/api/v1/admin/users",
        json={
            "login_id": "audit",
            "first_name": "Audit",
            "last_name": "User",
            "email": "audit@example.com",
        },
        headers=admin_headers,
    )
    user_id = created.json()["user"]["id"]
    response = admin_client.put(
        f"/api/v1/admin/users/{user_id}/roles",
        json={"grants": [{"role": "CLERK_ADMIN", "degree_ids": []}], "version": 1},
        headers=admin_headers,
    )
    assert response.status_code == 200

    # The app fixture uses the same database file; read through the service app state.
    database = app.state.database
    with database.read_session() as session:
        event = session.scalar(
            select(AuditEvent)
            .where(AuditEvent.action == "user.roles_replaced")
            .order_by(AuditEvent.occurred_at.desc())
        )
        assert event is not None
        assert event.entity_id == user_id
        assert event.actor_user_id is not None
        assert json.loads(event.after_json or "{}") == {
            "roles": ["CLERK_ADMIN", "CLERK_PLAIN"],
            "scopes": {},
            "mfa_enabled": False,
            "mfa_required": True,
        }


def test_idle_session_expiry(
    migrated_database_url: str,
    database: Database,
) -> None:
    settings = Settings(
        environment="test",
        database_url=migrated_database_url,
        secret_key=SecretStr("test-only-secret"),
        log_level="WARNING",
        session_idle_minutes=5,
    )
    create_active_user(
        database,
        email="idle@example.com",
        password=CLERK_PASSWORD,
    )
    app = create_app(settings)
    with TestClient(app) as client:
        login(client, "idle@example.com", CLERK_PASSWORD)
        with database.write_session() as session:
            session.execute(
                update(UserSession).values(last_seen_at=utc_now() - timedelta(minutes=6))
            )
        response = client.get("/api/v1/auth/session")
        assert response.status_code == 401
        assert response.json()["code"] == "NOT_AUTHENTICATED"


def test_expired_access_blocks_login(app: FastAPI, database: Database) -> None:
    email = "expired.login@example.com"
    create_active_user(database, email=email, password=CLERK_PASSWORD)
    with database.write_session() as session:
        user = session.scalar(select(User).where(User.login_id == in_email(email)))
        assert user is not None
        user.access_expires_at = utc_now() - timedelta(minutes=1)

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/auth/login",
            json={"login_id": in_email(email), "password": CLERK_PASSWORD},
        )
        assert response.status_code == 401
        assert response.json()["code"] == "AUTHENTICATION_FAILED"

    with database.read_session() as session:
        user = session.scalar(select(User).where(User.login_id == in_email(email)))
        assert user is not None
        assert user.status == UserStatus.DISABLED.value
        assert user.disabled_reason == "TFE_ENDED"


def test_expired_access_revokes_an_existing_session(app: FastAPI, database: Database) -> None:
    email = "expired.session@example.com"
    create_active_user(database, email=email, password=CLERK_PASSWORD)
    with TestClient(app) as client:
        login(client, email, CLERK_PASSWORD)
        with database.write_session() as session:
            user = session.scalar(select(User).where(User.login_id == in_email(email)))
            assert user is not None
            user.access_expires_at = utc_now() - timedelta(minutes=1)

        response = client.get("/api/v1/auth/session")
        assert response.status_code == 401
        assert response.json()["code"] == "NOT_AUTHENTICATED"

    with database.read_session() as session:
        user = session.scalar(select(User).where(User.login_id == in_email(email)))
        assert user is not None
        assert user.status == UserStatus.DISABLED.value
        assert user.disabled_reason == "TFE_ENDED"
        sessions = list(
            session.scalars(select(UserSession).where(UserSession.user_id == user.id)).all()
        )
        assert sessions
        assert all(item.revoked_at is not None for item in sessions)


def test_fresh_authenticated_read_does_not_open_a_write_session(
    app: FastAPI,
    database: Database,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    create_active_user(database, email="fresh-read@example.com", password=CLERK_PASSWORD)
    with TestClient(app) as client:
        login(client, "fresh-read@example.com", CLERK_PASSWORD)
        writes: list[str] = []
        original_write_session = app.state.database.write_session

        @contextmanager
        def counted_write_session() -> Iterator[object]:
            writes.append("write")
            with original_write_session() as session:
                yield session

        monkeypatch.setattr(app.state.database, "write_session", counted_write_session)
        response = client.get("/api/v1/auth/session")
        assert response.status_code == 200
        assert writes == []


def test_authenticated_read_does_not_wait_for_an_active_writer(
    app: FastAPI,
    database: Database,
) -> None:
    create_active_user(database, email="writer-lock@example.com", password=CLERK_PASSWORD)
    with TestClient(app) as client:
        login(client, "writer-lock@example.com", CLERK_PASSWORD)
        locked = Event()
        release = Event()

        def hold_write_lock() -> None:
            with database.write_session() as session:
                session.execute(
                    text("UPDATE auth_user SET failed_login_count = failed_login_count WHERE 1 = 0")
                )
                locked.set()
                release.wait(10)

        writer = Thread(target=hold_write_lock, daemon=True)
        writer.start()
        assert locked.wait(5)
        started = time.monotonic()
        try:
            response = client.get("/api/v1/auth/session")
        finally:
            release.set()
            writer.join(timeout=5)
        elapsed = time.monotonic() - started

    assert response.status_code == 200
    assert elapsed < 3


def test_stale_authenticated_read_touches_the_session_once(
    app: FastAPI,
    database: Database,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    create_active_user(database, email="stale-read@example.com", password=CLERK_PASSWORD)
    with TestClient(app) as client:
        login(client, "stale-read@example.com", CLERK_PASSWORD)
        stale = utc_now() - timedelta(minutes=6)
        with database.write_session() as session:
            session.execute(update(UserSession).values(last_seen_at=stale))
        writes: list[str] = []
        original_write_session = app.state.database.write_session

        @contextmanager
        def counted_write_session() -> Iterator[object]:
            writes.append("write")
            with original_write_session() as session:
                yield session

        monkeypatch.setattr(app.state.database, "write_session", counted_write_session)
        response = client.get("/api/v1/auth/session")
        assert response.status_code == 200
        assert writes == ["write"]

    with database.read_session() as session:
        refreshed = session.scalar(select(UserSession))
        assert refreshed is not None
        assert refreshed.last_seen_at > stale


def test_password_policy_and_hashing(app_settings: Settings) -> None:
    with pytest.raises(PasswordPolicyViolation) as issues:
        validate_password("short", settings=app_settings)
    assert any("at least" in issue.message for issue in issues.value.issues)

    with pytest.raises(PasswordPolicyViolation):
        validate_password("alllowercaseonly", settings=app_settings)
    with pytest.raises(PasswordPolicyViolation):
        validate_password("Password1234", settings=app_settings)

    validate_password("A-very-long-passphrase-9", settings=app_settings)
    password_hash = hash_password("A-very-long-passphrase-9")
    assert password_hash.startswith("$argon2id$")
    assert verify_password("A-very-long-passphrase-9", password_hash)
    assert not verify_password("Wrong-Horse-Battery-99", password_hash)


def test_permission_matrix() -> None:
    all_roles = set(Role)
    assert permissions_for_roles({Role.SUPERUSER}) == frozenset(Permission)
    assert Permission.USERS_MANAGE in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.USERS_MANAGE not in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.ELIGIBILITY_IMPORT in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.ENROLMENT_IMPORT in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.PEOPLE_IMPORT in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.PEOPLE_IMPORT not in permissions_for_roles({Role.VICEDEAN})
    assert Permission.ELIGIBILITY_RUN in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.ELIGIBILITY_READ in permissions_for_roles({Role.VICEDEAN})
    assert Permission.ELIGIBILITY_RECORD in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.ELIGIBILITY_RECORD in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.ELIGIBILITY_RECORD not in permissions_for_roles({Role.VICEDEAN})
    assert Permission.ENROLMENT_READ in permissions_for_roles({Role.STUDENT})
    assert Permission.ENROLMENT_CONFIRM in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.ENROLMENT_CONFIRM in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.ENROLMENT_CONFIRM not in permissions_for_roles({Role.VICEDEAN})
    assert Permission.ENROLMENT_CANCEL in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.ENROLMENT_CANCEL not in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.TERM_CALENDAR_READ in permissions_for_roles({Role.STUDENT})
    assert Permission.TERM_CALENDAR_READ not in permissions_for_roles({Role.TEACHER})
    assert Permission.COMMITTEE_READ in permissions_for_roles({Role.STUDENT})
    assert Permission.COMMITTEE_READ in permissions_for_roles({Role.TEACHER})
    assert Permission.COMMITTEE_READ in permissions_for_roles({Role.DEGREE_COORDINATOR})
    assert Permission.COMMITTEE_READ in permissions_for_roles({Role.VICEDEAN})
    assert Permission.COMMITTEE_MANAGE_READ in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.COMMITTEE_MANAGE_READ in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.COMMITTEE_MANAGE_READ not in permissions_for_roles({Role.VICEDEAN})
    assert Permission.COMMITTEE_MANAGE_READ not in permissions_for_roles({Role.TEACHER})
    assert Permission.COMMITTEE_MANAGE_READ not in permissions_for_roles({Role.DEGREE_COORDINATOR})
    assert Permission.COMMITTEE_MANAGE_READ not in permissions_for_roles({Role.STUDENT})
    assert Permission.SCHEDULING_MANAGE_READ in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.SCHEDULING_MANAGE_READ in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.SCHEDULING_MANAGE_READ not in permissions_for_roles({Role.VICEDEAN})
    assert Permission.SCHEDULING_MANAGE_READ not in permissions_for_roles({Role.TEACHER})
    assert Permission.SCHEDULING_MANAGE_READ not in permissions_for_roles({Role.DEGREE_COORDINATOR})
    assert Permission.SCHEDULING_MANAGE_READ not in permissions_for_roles({Role.STUDENT})
    assert Permission.COMMITTEE_RUN in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.COMMITTEE_RUN not in permissions_for_roles({Role.VICEDEAN})
    assert Permission.COMMITTEE_ISSUE in permissions_for_roles({Role.TEACHER})
    assert Permission.COMMITTEE_ISSUE not in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.COMMITTEE_ISSUE not in permissions_for_roles({Role.STUDENT})
    assert Permission.COMMITTEE_REPLACE in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.COMMITTEE_REPLACE not in permissions_for_roles({Role.VICEDEAN})
    assert Permission.COMMITTEE_REPLACE not in permissions_for_roles({Role.TEACHER})
    assert Permission.COMMITTEE_REPLACE not in permissions_for_roles({Role.CLERK_PLAIN})
    assert Permission.COMMITTEE_ISSUE_DECIDE in permissions_for_roles({Role.VICEDEAN})
    assert Permission.COMMITTEE_ISSUE_DECIDE not in permissions_for_roles({Role.CLERK_ADMIN})
    assert Permission.COMMITTEE_ISSUE_DECIDE not in permissions_for_roles({Role.TEACHER})
    assert Permission.COMMITTEE_ISSUE_DECIDE not in permissions_for_roles({Role.CLERK_PLAIN})
    assert grantable_roles({Role.CLERK_ADMIN}) < all_roles
    assert Role.SUPERUSER not in grantable_roles({Role.CLERK_ADMIN})
    assert can_manage_user({Role.CLERK_ADMIN}, {Role.CLERK_PLAIN})
    assert not can_manage_user({Role.CLERK_ADMIN}, {Role.SUPERUSER})
    assert not can_manage_user({Role.CLERK_ADMIN}, {Role.CLERK_ADMIN})
    assert can_manage_user({Role.SUPERUSER}, {Role.CLERK_ADMIN})


def test_rate_limiter_window() -> None:
    now = [0.0]
    limiter = SlidingWindowRateLimiter(
        limit=2,
        window_seconds=10,
        clock=lambda: now[0],
    )
    assert limiter.consume("key") is None
    assert limiter.consume("key") is None
    assert limiter.consume("key") == 10
    now[0] = 10.1
    assert limiter.consume("key") is None


def test_user_read_projection_does_not_expose_secrets(
    database: Database,
    app_settings: Settings,
) -> None:
    create_active_user(
        database,
        email="projection@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.TEACHER,),
    )
    with database.read_session() as session:
        user = session.scalar(
            select(User)
            .join(Person, Person.id == User.person_id)
            .where(Person.email == "projection@example.com")
        )
        assert user is not None
        projection = user_read(user, {Role.TEACHER})
        payload = projection.model_dump()
        assert "password_hash" not in payload
        assert "mfa_secret_encrypted" not in payload
        assert payload["email"] == "projection@example.com"


def test_login_uses_corporate_user_id_not_email(
    app: FastAPI,
    database: Database,
) -> None:
    create_active_user(database, email="login-id@example.com", password=CLERK_PASSWORD)
    with TestClient(app) as client:
        email_attempt = client.post(
            "/api/v1/auth/login",
            json={"login_id": "login-id@example.com", "password": CLERK_PASSWORD},
        )
        assert email_attempt.status_code == 401
        logged_in = client.post(
            "/api/v1/auth/login",
            json={"login_id": "login-id", "password": CLERK_PASSWORD},
        )
        assert logged_in.status_code == 200
        assert logged_in.json()["user"]["login_id"] == "login-id"


def test_scoped_roles_validate_degree_assignments(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, headers, _ = superuser_client
    degree = admin_client.post(
        "/api/v1/degrees",
        json={"code": "SCOPE", "name": "Scoped degree", "level": "MASTER", "tfe_credits": 12},
        headers=headers,
    )
    assert degree.status_code == 201, degree.text
    degree_id = degree.json()["id"]

    created = admin_client.post(
        "/api/v1/admin/users",
        json={
            "login_id": "coordinator",
            "first_name": "Degree",
            "last_name": "Coordinator",
            "email": "coordinator@example.com",
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    user_id = created.json()["user"]["id"]
    teacher_profile = admin_client.post(
        "/api/v1/teachers",
        json={
            "first_name": "Degree",
            "last_name": "Coordinator",
            "email": "coordinator@example.com",
        },
        headers=headers,
    )
    assert teacher_profile.status_code == 201, teacher_profile.text

    missing_scope = admin_client.put(
        f"/api/v1/admin/users/{user_id}/roles",
        json={
            "grants": [{"role": "DEGREE_COORDINATOR", "degree_ids": []}],
            "version": 1,
        },
        headers=headers,
    )
    assert missing_scope.status_code == 422

    global_role_with_scope = admin_client.put(
        f"/api/v1/admin/users/{user_id}/roles",
        json={
            "grants": [{"role": "VICEDEAN", "degree_ids": [degree_id]}],
            "version": 1,
        },
        headers=headers,
    )
    assert global_role_with_scope.status_code == 422

    assigned = admin_client.put(
        f"/api/v1/admin/users/{user_id}/roles",
        json={
            "grants": [{"role": "DEGREE_COORDINATOR", "degree_ids": [degree_id]}],
            "version": 1,
        },
        headers=headers,
    )
    assert assigned.status_code == 200, assigned.text
    body = assigned.json()
    assert body["roles"] == ["CLERK_PLAIN", "DEGREE_COORDINATOR", "TEACHER"]
    assert body["role_grants"] == [
        {"role": "CLERK_PLAIN", "degree_ids": []},
        {"role": "DEGREE_COORDINATOR", "degree_ids": [degree_id]},
        {"role": "TEACHER", "degree_ids": []},
    ]

    vice_dean = admin_client.put(
        f"/api/v1/admin/users/{user_id}/roles",
        json={
            "grants": [{"role": "VICEDEAN", "degree_ids": []}],
            "version": body["version"],
        },
        headers=headers,
    )
    assert vice_dean.status_code == 200, vice_dean.text
    assert vice_dean.json()["role_grants"] == [
        {"role": "CLERK_PLAIN", "degree_ids": []},
        {"role": "TEACHER", "degree_ids": []},
        {"role": "VICEDEAN", "degree_ids": []},
    ]


def test_api_reference_requires_authentication(app: FastAPI) -> None:
    with TestClient(app) as client:
        assert client.get("/api/docs").status_code == 401
        assert client.get("/api/openapi.json").status_code == 401


def test_api_reference_is_superuser_only(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, _, _ = superuser_client
    assert admin_client.get("/api/docs").status_code == 200
    assert admin_client.get("/api/openapi.json").status_code == 200
    system_info = admin_client.get("/api/v1/system/info")
    assert system_info.status_code == 200
    assert system_info.json()["name"] == "OficinaTFE"

    create_active_user(
        database,
        email="docs-clerk@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )
    with TestClient(app) as clerk_client:
        login(clerk_client, "docs-clerk@example.com", CLERK_PASSWORD)
        assert clerk_client.get("/api/docs").status_code == 403
        assert clerk_client.get("/api/openapi.json").status_code == 403
        assert clerk_client.get("/api/v1/system/info").status_code == 403


def _person_account(client: TestClient, email: str) -> tuple[str, dict[str, object]]:
    response = client.get("/api/v1/admin/people", params={"search": email})
    assert response.status_code == 200, response.text
    item = next(item for item in response.json()["items"] if item["email"] == email)
    account = item["account"]
    assert account is not None
    return str(item["id"]), account


def test_mfa_requirement_is_per_account(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, admin_headers, _ = superuser_client
    clerk_id = create_active_user(
        database,
        email="policy-clerk@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_PLAIN,),
    )
    create_active_user(
        database,
        email="policy-teacher@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.TEACHER,),
    )
    create_active_user(
        database,
        email="policy-student@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.STUDENT,),
    )
    create_active_user(
        database,
        email="policy-coordinator@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.TEACHER, Role.DEGREE_COORDINATOR),
    )
    create_active_user(
        database,
        email="policy-vicedean@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.TEACHER, Role.VICEDEAN),
    )
    create_active_user(
        database,
        email="policy-clerk-admin@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )

    # Staff and Teacher accounts default to not requiring MFA.
    with TestClient(app) as clerk_client:
        assert login(clerk_client, "policy-clerk@example.com", CLERK_PASSWORD)["next_step"] is None
        denied = clerk_client.post("/api/v1/auth/mfa/setup", headers=csrf_headers(clerk_client))
        assert denied.status_code == 403
        assert denied.json()["code"] == "MFA_NOT_REQUIRED"

    with TestClient(app) as teacher_client:
        assert (
            login(teacher_client, "policy-teacher@example.com", CLERK_PASSWORD)["next_step"] is None
        )
        denied = teacher_client.post(
            "/api/v1/auth/mfa/setup",
            headers=csrf_headers(teacher_client),
        )
        assert denied.status_code == 403
        assert denied.json()["code"] == "MFA_NOT_REQUIRED"

    with TestClient(app) as student_client:
        assert (
            login(student_client, "policy-student@example.com", CLERK_PASSWORD)["next_step"] is None
        )
        denied = student_client.post(
            "/api/v1/auth/mfa/setup",
            headers=csrf_headers(student_client),
        )
        assert denied.status_code == 403
        assert denied.json()["code"] == "MFA_NOT_REQUIRED"

    clerk_person_id, clerk_account = _person_account(admin_client, "policy-clerk@example.com")
    required = admin_client.put(
        f"/api/v1/admin/people/{clerk_person_id}/mfa-requirement",
        json={"required": True, "version": clerk_account["version"]},
        headers=admin_headers,
    )
    assert required.status_code == 200, required.text
    assert required.json()["account"]["mfa_required"] is True

    with TestClient(app) as clerk_client:
        state = login(clerk_client, "policy-clerk@example.com", CLERK_PASSWORD)
        assert state["next_step"] == "MFA_SETUP"
        setup = clerk_client.post("/api/v1/auth/mfa/setup", headers=csrf_headers(clerk_client))
        assert setup.status_code == 200, setup.text
        secret = setup.json()["secret"]
        confirmed = clerk_client.post(
            "/api/v1/auth/mfa/enable",
            json={"code": pyotp.TOTP(secret).now()},
            headers=csrf_headers(clerk_client),
        )
        assert confirmed.status_code == 200, confirmed.text

    reset = admin_client.post(
        f"/api/v1/admin/users/{clerk_id}/reset-mfa",
        headers=admin_headers,
    )
    assert reset.status_code == 200, reset.text
    assert reset.json()["mfa_enabled"] is False
    assert reset.json()["mfa_required"] is True

    with TestClient(app) as clerk_client:
        assert (
            login(clerk_client, "policy-clerk@example.com", CLERK_PASSWORD)["next_step"]
            == "MFA_SETUP"
        )

    current = admin_client.get(
        "/api/v1/admin/people", params={"search": "policy-clerk@example.com"}
    )
    current_item = next(
        item for item in current.json()["items"] if item["email"] == "policy-clerk@example.com"
    )
    removed = admin_client.put(
        f"/api/v1/admin/people/{clerk_person_id}/mfa-requirement",
        json={"required": False, "version": current_item["account"]["version"]},
        headers=admin_headers,
    )
    assert removed.status_code == 200, removed.text
    assert removed.json()["account"]["mfa_required"] is False

    with TestClient(app) as clerk_client:
        assert login(clerk_client, "policy-clerk@example.com", CLERK_PASSWORD)["next_step"] is None

    teacher_person_id, teacher_account = _person_account(admin_client, "policy-teacher@example.com")
    required_teacher = admin_client.put(
        f"/api/v1/admin/people/{teacher_person_id}/mfa-requirement",
        json={"required": True, "version": teacher_account["version"]},
        headers=admin_headers,
    )
    assert required_teacher.status_code == 200, required_teacher.text
    with TestClient(app) as teacher_client:
        assert (
            login(teacher_client, "policy-teacher@example.com", CLERK_PASSWORD)["next_step"]
            == "MFA_SETUP"
        )

    # Student-only accounts are outside MFA and cannot be toggled.
    student_person_id, student_account = _person_account(admin_client, "policy-student@example.com")
    student_attempt = admin_client.put(
        f"/api/v1/admin/people/{student_person_id}/mfa-requirement",
        json={"required": True, "version": student_account["version"]},
        headers=admin_headers,
    )
    assert student_attempt.status_code == 422

    # Clerk administrators are mandatory and cannot be disabled.
    clerk_admin_person_id, clerk_admin_account = _person_account(
        admin_client, "policy-clerk-admin@example.com"
    )
    clerk_admin_attempt = admin_client.put(
        f"/api/v1/admin/people/{clerk_admin_person_id}/mfa-requirement",
        json={"required": False, "version": clerk_admin_account["version"]},
        headers=admin_headers,
    )
    assert clerk_admin_attempt.status_code == 409

    # Coordinator and vice-dean roles are optional Teacher roles.
    with TestClient(app) as coordinator_client:
        assert (
            login(
                coordinator_client,
                "policy-coordinator@example.com",
                CLERK_PASSWORD,
            )["next_step"]
            is None
        )
    with TestClient(app) as vicedean_client:
        assert (
            login(
                vicedean_client,
                "policy-vicedean@example.com",
                CLERK_PASSWORD,
            )["next_step"]
            is None
        )


def test_clerk_admin_cannot_manage_mfa_requirement(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, admin_headers, _ = superuser_client
    create_active_user(
        database,
        email="mfa-target@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_PLAIN,),
    )
    create_active_user(
        database,
        email="mfa-clerk-admin@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )
    target_person_id, target_account = _person_account(admin_client, "mfa-target@example.com")
    with TestClient(app) as clerk_client:
        login_with_mfa(clerk_client, "mfa-clerk-admin@example.com", CLERK_PASSWORD)
        headers = csrf_headers(clerk_client)
        denied = clerk_client.put(
            f"/api/v1/admin/people/{target_person_id}/mfa-requirement",
            json={"required": True, "version": target_account["version"]},
            headers=headers,
        )
        assert denied.status_code == 403
        assert (
            clerk_client.post(
                f"/api/v1/admin/users/{target_person_id}/reset-mfa",
                headers=headers,
            ).status_code
            == 403
        )
    assert admin_client.get("/api/v1/admin/mfa-policy").status_code == 404
    assert admin_headers


def _latest_reset_token(database: Database) -> str:
    from backend.modules.notifications.models import OutboxEvent

    with database.read_session() as session:
        event = session.scalar(select(OutboxEvent).order_by(OutboxEvent.created_at.desc()).limit(1))
        assert event is not None
        payload = json.loads(event.payload_json)
        return str(payload["variables"]["reset_url"]).split("token=", 1)[1]


def test_directory_creates_account_and_first_login_flow(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, admin_headers, _ = superuser_client
    created = admin_client.post(
        "/api/v1/admin/people",
        headers=admin_headers,
        json={
            "first_name": "Ada",
            "last_name": "Lovelace",
            "email": "ada.directory@example.com",
            "relationship": "TEACHER",
            "teacher": {"full_time": True, "area_ids": [], "degree_ids": []},
            "access_roles": [],
        },
    )
    assert created.status_code == 201, created.text
    person = created.json()
    assert person["teacher"]["status"] == "ACTIVE"
    assert person["account"]["state"] == "FIRST_LOGIN_PENDING"
    assert person["account"]["login_id"] == "ada.directory"
    assert person["account"]["roles"] == ["TEACHER"]
    assert person["access_visible"] is True

    external = admin_client.post(
        "/api/v1/admin/people",
        headers=admin_headers,
        json={
            "first_name": "Elena",
            "last_name": "External",
            "email": "elena.directory@example.com",
            "relationship": "EXTERNAL",
            "external": {"organisation": "External Labs"},
        },
    )
    assert external.status_code == 201, external.text
    assert external.json()["account"] is None

    filtered = admin_client.get(
        "/api/v1/admin/people",
        params={"relationship": "TEACHER", "state": "FIRST_LOGIN_PENDING"},
    )
    assert filtered.status_code == 200, filtered.text
    assert any(item["email"] == "ada.directory@example.com" for item in filtered.json()["items"])
    no_account = admin_client.get(
        "/api/v1/admin/people",
        params={"relationship": "EXTERNAL", "state": "NO_ACCOUNT"},
    )
    assert no_account.status_code == 200, no_account.text
    assert any(
        item["email"] == "elena.directory@example.com" for item in no_account.json()["items"]
    )

    request = TestClient(app).post(
        "/api/v1/auth/password-reset/request",
        json={"identifier": "ada.directory@example.com"},
    )
    assert request.status_code == 204, request.text
    token = _latest_reset_token(database)
    with TestClient(app) as user_client:
        reset = user_client.post(
            "/api/v1/auth/reset-password",
            json={"token": token, "new_password": "Directory-Horse-Battery-12"},
        )
        assert reset.status_code == 204, reset.text
        state = login(user_client, "ada.directory@example.com", "Directory-Horse-Battery-12")
        assert state["next_step"] is None
        assert state["user"]["roles"] == ["TEACHER"]


def test_clerk_admin_can_re_enable_student_but_plain_clerk_cannot(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, admin_headers, _ = superuser_client
    created = admin_client.post(
        "/api/v1/admin/people",
        headers=admin_headers,
        json={
            "first_name": "Grace",
            "last_name": "Student",
            "email": "grace.directory@example.com",
            "relationship": "STUDENT",
            "student": {
                "registrar_user_id": "DIR-REG-1",
                "degree_id": "missing-degree",
            },
        },
    )
    assert created.status_code == 422, created.text

    # Create the degree and retry the student creation on a fresh person.
    degree = admin_client.post(
        "/api/v1/degrees",
        headers=admin_headers,
        json={
            "code": "DIR-GEI",
            "name": "Directory degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    assert degree.status_code == 201, degree.text
    created = admin_client.post(
        "/api/v1/admin/people",
        headers=admin_headers,
        json={
            "first_name": "Grace",
            "last_name": "Student",
            "email": "grace.directory@example.com",
            "relationship": "STUDENT",
            "student": {
                "registrar_user_id": "DIR-REG-1",
                "degree_id": degree.json()["id"],
            },
        },
    )
    assert created.status_code == 201, created.text
    person = created.json()
    person_id = person["id"]
    version = person["account"]["version"]

    create_active_user(
        database,
        email="directory.clerk.admin@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )
    create_active_user(
        database,
        email="directory.clerk.plain@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.CLERK_PLAIN,),
    )

    with TestClient(app) as clerk_admin_client:
        login_with_mfa(clerk_admin_client, "directory.clerk.admin@example.com", CLERK_PASSWORD)
        headers = csrf_headers(clerk_admin_client)
        disabled = clerk_admin_client.post(
            f"/api/v1/admin/people/{person_id}/access/disable",
            headers=headers,
            json={"reason": "TFE_ENDED", "version": version},
        )
        assert disabled.status_code == 200, disabled.text
        assert disabled.json()["account"]["state"] == "DISABLED"
        enable_version = disabled.json()["account"]["version"]
        enabled = clerk_admin_client.post(
            f"/api/v1/admin/people/{person_id}/access/enable",
            headers=headers,
            json={"version": enable_version},
        )
        assert enabled.status_code == 200, enabled.text
        assert enabled.json()["account"]["state"] == "FIRST_LOGIN_PENDING"

    with TestClient(app) as plain_client:
        login(plain_client, "directory.clerk.plain@example.com", CLERK_PASSWORD)
        denied = plain_client.post(
            f"/api/v1/admin/people/{person_id}/access/enable",
            headers=csrf_headers(plain_client),
            json={"version": 3},
        )
        assert denied.status_code == 403


def test_superuser_can_force_a_temporary_password(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin_client, admin_headers, _ = superuser_client
    created = admin_client.post(
        "/api/v1/admin/people",
        headers=admin_headers,
        json={
            "first_name": "Mary",
            "last_name": "Teacher",
            "email": "mary.directory@example.com",
            "relationship": "TEACHER",
            "teacher": {"full_time": True, "area_ids": [], "degree_ids": []},
        },
    )
    assert created.status_code == 201, created.text
    person_id = created.json()["id"]

    response = admin_client.post(
        f"/api/v1/admin/people/{person_id}/temporary-password",
        headers=admin_headers,
    )
    assert response.status_code == 200, response.text
    temporary = response.json()["temporary_password"]
    assert len(temporary) >= 16

    with TestClient(app) as user_client:
        state = login(user_client, "mary.directory@example.com", temporary)
        assert state["next_step"] == "CHANGE_PASSWORD"


def test_expired_student_access_is_disabled_by_the_worker_hook(
    database: Database,
    app_settings: Settings,
) -> None:
    from backend.modules.identity.access import disable_expired_accounts, student_access_expiry

    assert (
        student_access_expiry(utc_now(), settings=app_settings).day
        == (utc_now() + timedelta(days=app_settings.student_access_grace_days)).day
    )
    user_id = create_active_user(
        database,
        email="expired.student@example.com",
        password=CLERK_PASSWORD,
        roles=(Role.STUDENT,),
    )
    with database.write_session() as session:
        user = session.get(User, user_id)
        assert user is not None
        user.access_expires_at = utc_now() - timedelta(minutes=1)
        session.flush()

    assert disable_expired_accounts(database) == 1

    with database.read_session() as session:
        user = session.get(User, user_id)
        assert user is not None
        assert user.status == UserStatus.DISABLED.value
        assert user.disabled_reason == "TFE_ENDED"
        assert user.disabled_at is not None
