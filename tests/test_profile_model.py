"""Profile lifecycle, effective-role, and account invariant tests."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from backend.modules.identity import repository as identity_repository
from backend.modules.identity.models import User
from backend.modules.people.models import ExternalPerson, Person
from backend.modules.reference.models import Degree
from backend.platform.db import Database
from backend.shared.domain import DegreeLevel, RecordStatus


def _headers(client: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["tfemngr_csrf"]}


def _create_person(
    client: TestClient,
    *,
    email: str,
    profiles: dict[str, object],
    access_roles: list[dict[str, object]] | None = None,
    relationship: str | None = None,
) -> dict[str, object]:
    body: dict[str, object] = {
        "first_name": email.split("@")[0],
        "last_name": "Profile",
        "email": email,
        "access_roles": access_roles or [],
        **profiles,
    }
    if relationship is not None:
        body["relationship"] = relationship
    response = client.post(
        "/api/v1/admin/people",
        headers=_headers(client),
        json=body,
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_staff_profile_is_explicit_and_has_clerk_baseline(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    person = _create_person(
        client,
        email="staff.explicit@example.com",
        profiles={"staff": {"position": "Clerk", "status": "ACTIVE"}},
        relationship="STAFF",
    )

    assert person["staff"] is not None
    assert person["profiles"][0]["kind"] == "STAFF"
    assert person["account"] is not None
    assert person["account"]["state"] == "FIRST_LOGIN_PENDING"
    assert person["account"]["roles"] == ["CLERK_PLAIN"]
    assert "stored_role_grants" not in person["account"]


def test_multiple_profiles_share_one_account_and_effective_roles(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    person = _create_person(
        client,
        email="staff.teacher@example.com",
        profiles={
            "staff": {"status": "ACTIVE"},
            "teacher": {
                "full_time": True,
                "area_ids": [],
                "degree_ids": [],
                "status": "ACTIVE",
            },
        },
    )

    assert {profile["kind"] for profile in person["profiles"]} == {"STAFF", "TEACHER"}
    assert person["account"] is not None
    assert person["account"]["roles"] == ["CLERK_PLAIN", "TEACHER"]
    person_id = person["id"]
    version = person["account"]["version"]

    with_role = client.put(
        f"/api/v1/admin/people/{person_id}/roles",
        headers=_headers(client),
        json={"grants": [{"role": "CLERK_ADMIN", "degree_ids": []}], "version": version},
    )
    assert with_role.status_code == 200, with_role.text
    assert with_role.json()["account"]["roles"] == [
        "CLERK_ADMIN",
        "CLERK_PLAIN",
        "TEACHER",
    ]

    staff = next(profile for profile in person["profiles"] if profile["kind"] == "STAFF")
    disabled_staff = client.post(
        f"/api/v1/admin/people/{person_id}/profiles/STAFF/disable",
        headers=_headers(client),
        json={"version": staff["version"]},
    )
    assert disabled_staff.status_code == 200, disabled_staff.text
    assert disabled_staff.json()["account"]["state"] == "FIRST_LOGIN_PENDING"
    assert disabled_staff.json()["account"]["roles"] == ["TEACHER"]

    reenabled = client.post(
        f"/api/v1/admin/people/{person_id}/profiles/STAFF/enable",
        headers=_headers(client),
        json={"version": disabled_staff.json()["staff"]["version"]},
    )
    assert reenabled.status_code == 200, reenabled.text
    assert reenabled.json()["account"]["roles"] == ["CLERK_PLAIN", "TEACHER"]

    teacher = next(
        profile for profile in reenabled.json()["profiles"] if profile["kind"] == "TEACHER"
    )
    disabled = client.post(
        f"/api/v1/admin/people/{person_id}/profiles/TEACHER/disable",
        headers=_headers(client),
        json={"version": teacher["version"]},
    )
    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["account"]["roles"] == ["CLERK_PLAIN"]

    staff = next(profile for profile in disabled.json()["profiles"] if profile["kind"] == "STAFF")
    last = client.post(
        f"/api/v1/admin/people/{person_id}/profiles/STAFF/disable",
        headers=_headers(client),
        json={"version": staff["version"]},
    )
    assert last.status_code == 409


def test_last_internal_profile_cannot_be_disabled(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    person = _create_person(
        client,
        email="only.teacher@example.com",
        profiles={
            "teacher": {
                "full_time": True,
                "area_ids": [],
                "degree_ids": [],
                "status": "ACTIVE",
            },
        },
    )
    teacher = person["profiles"][0]
    response = client.post(
        f"/api/v1/admin/people/{person['id']}/profiles/TEACHER/disable",
        headers=_headers(client),
        json={"version": teacher["version"]},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "CONFLICT"


def test_disabled_profile_discards_optional_roles_without_restoring_them(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    person = _create_person(
        client,
        email="discarded.roles@example.com",
        profiles={
            "staff": {"status": "ACTIVE"},
            "teacher": {
                "full_time": True,
                "area_ids": [],
                "degree_ids": [],
                "status": "ACTIVE",
            },
        },
    )
    person_id = person["id"]
    account = person["account"]
    assert account is not None
    with_role = client.put(
        f"/api/v1/admin/people/{person_id}/roles",
        headers=_headers(client),
        json={"grants": [{"role": "CLERK_ADMIN", "degree_ids": []}], "version": account["version"]},
    )
    assert with_role.status_code == 200, with_role.text
    staff = next(profile for profile in person["profiles"] if profile["kind"] == "STAFF")
    disabled = client.post(
        f"/api/v1/admin/people/{person_id}/profiles/STAFF/disable",
        headers=_headers(client),
        json={"version": staff["version"]},
    )
    assert disabled.status_code == 200, disabled.text
    disabled_person = disabled.json()
    assert disabled_person["account"]["roles"] == ["TEACHER"]
    assert disabled_person["staff"]["status"] == "DISABLED"
    assert "stored_role_grants" not in disabled_person["account"]

    staff = disabled_person["staff"]
    enabled = client.post(
        f"/api/v1/admin/people/{person_id}/profiles/STAFF/enable",
        headers=_headers(client),
        json={"version": staff["version"]},
    )
    assert enabled.status_code == 200, enabled.text
    assert enabled.json()["account"]["roles"] == ["CLERK_PLAIN", "TEACHER"]


def test_disabling_teacher_profile_discards_teacher_optional_roles(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    person = _create_person(
        client,
        email="discarded.teacher.roles@example.com",
        profiles={
            "staff": {"status": "ACTIVE"},
            "teacher": {
                "full_time": True,
                "area_ids": [],
                "degree_ids": [],
                "status": "ACTIVE",
            },
        },
    )
    person_id = person["id"]
    account = person["account"]
    assert account is not None
    with_role = client.put(
        f"/api/v1/admin/people/{person_id}/roles",
        headers=_headers(client),
        json={"grants": [{"role": "VICEDEAN", "degree_ids": []}], "version": account["version"]},
    )
    assert with_role.status_code == 200, with_role.text
    assert with_role.json()["account"]["roles"] == ["CLERK_PLAIN", "TEACHER", "VICEDEAN"]

    teacher = next(profile for profile in person["profiles"] if profile["kind"] == "TEACHER")
    disabled = client.post(
        f"/api/v1/admin/people/{person_id}/profiles/TEACHER/disable",
        headers=_headers(client),
        json={"version": teacher["version"]},
    )
    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["account"]["roles"] == ["CLERK_PLAIN"]

    enabled = client.post(
        f"/api/v1/admin/people/{person_id}/profiles/TEACHER/enable",
        headers=_headers(client),
        json={"version": disabled.json()["teacher"]["version"]},
    )
    assert enabled.status_code == 200, enabled.text
    assert enabled.json()["account"]["roles"] == ["CLERK_PLAIN", "TEACHER"]


def test_disabling_staff_on_student_only_clears_mfa(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    with database.write_session() as session:
        degree = Degree(
            code="MFA-CLEAR",
            name="MFA cleanup degree",
            level=DegreeLevel.UNDERGRADUATE,
            status=RecordStatus.ACTIVE.value,
        )
        session.add(degree)
        session.flush()
        degree_id = degree.id

    person = _create_person(
        client,
        email="mfa.clear@example.com",
        profiles={
            "staff": {"status": "ACTIVE"},
            "student": {
                "degree_id": degree_id,
                "status": "ACTIVE",
            },
        },
    )
    person_id = person["id"]
    with database.write_session() as session:
        user = identity_repository.get_user_by_login_id(session, "mfa.clear")
        assert user is not None
        user.mfa_enabled = True
        user.mfa_required = True
        user.mfa_secret_encrypted = "encrypted-placeholder"

    disabled = client.post(
        f"/api/v1/admin/people/{person_id}/profiles/STAFF/disable",
        headers=_headers(client),
        json={"version": person["staff"]["version"]},
    )
    assert disabled.status_code == 200, disabled.text
    assert disabled.json()["account"]["roles"] == ["STUDENT"]
    assert disabled.json()["account"]["mfa_enabled"] is False
    assert disabled.json()["account"]["mfa_required"] is False

    with database.read_session() as session:
        user = identity_repository.get_user_by_login_id(session, "mfa.clear")
        assert user is not None
        assert user.mfa_enabled is False
        assert user.mfa_required is False
        assert user.mfa_secret_encrypted is None
        assert user.mfa_confirmed_at is None


def test_external_only_person_has_no_account_and_cannot_be_disabled(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    person = _create_person(
        client,
        email="external.only@example.com",
        profiles={"external": {"organisation": "External Labs"}},
        relationship="EXTERNAL",
    )
    assert person["account"] is None
    assert person["profiles"][0]["kind"] == "EXTERNAL"

    external = person["profiles"][0]
    archived = client.post(
        f"/api/v1/admin/people/{person['id']}/profiles/EXTERNAL/disable",
        headers=_headers(client),
        json={"version": external["version"]},
    )
    assert archived.status_code == 409
    assert archived.json()["code"] == "CONFLICT"

    refreshed = client.get(f"/api/v1/admin/people/{person['id']}")
    assert refreshed.status_code == 200
    assert refreshed.json()["external"]["status"] == "ACTIVE"
    assert refreshed.json()["account"] is None


def test_external_profile_status_is_enforced_by_the_database(database: Database) -> None:
    with database.write_session() as session:
        person = Person(
            first_name="Database",
            last_name="External",
            email="database.external@example.com",
        )
        session.add(person)
        session.flush()
        with pytest.raises(IntegrityError):
            session.add(
                ExternalPerson(
                    person_id=person.id,
                    organisation="External Labs",
                    status="DISABLED",
                )
            )
            session.flush()
        session.rollback()


def test_external_profile_cannot_be_created_disabled(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    response = client.post(
        "/api/v1/admin/people",
        headers=_headers(client),
        json={
            "first_name": "Archived",
            "last_name": "External",
            "email": "archived.external@example.com",
            "external": {
                "organisation": "External Labs",
                "status": "DISABLED",
            },
        },
    )
    assert response.status_code == 422
    assert response.json()["code"] == "VALIDATION_ERROR"


def test_baseline_roles_cannot_be_assigned(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    person = _create_person(
        client,
        email="baseline.reject@example.com",
        profiles={"staff": {"status": "ACTIVE"}},
        relationship="STAFF",
    )
    account = person["account"]
    assert account is not None
    response = client.put(
        f"/api/v1/admin/people/{person['id']}/roles",
        headers=_headers(client),
        json={"grants": [{"role": "CLERK_PLAIN", "degree_ids": []}], "version": account["version"]},
    )
    assert response.status_code == 403
    assert response.json()["code"] == "ROLE_NOT_ASSIGNABLE"


def test_staff_profile_is_not_inferred_from_an_account(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    with database.write_session() as session:
        person = Person(
            first_name="No",
            last_name="Profile",
            email="no.profile@example.com",
        )
        session.add(person)
        session.flush()
        session.add(
            User(
                person_id=person.id,
                login_id="no.profile",
                status="PENDING_FIRST_LOGIN",
            )
        )
    response = client.get("/api/v1/admin/people", params={"search": "no.profile"})
    assert response.status_code == 200
    item = next(
        item for item in response.json()["items"] if item["email"] == "no.profile@example.com"
    )
    assert item["staff"] is None
    assert item["profiles"] == []


def test_last_superuser_staff_profile_cannot_be_disabled(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    client, _, _ = superuser_client
    directory = client.get("/api/v1/admin/people", params={"search": "admin@example.com"})
    assert directory.status_code == 200
    person = next(
        item for item in directory.json()["items"] if item["email"] == "admin@example.com"
    )
    assert person["account"]["is_last_active_superuser"] is True
    staff = next(profile for profile in person["profiles"] if profile["kind"] == "STAFF")
    response = client.post(
        f"/api/v1/admin/people/{person['id']}/profiles/STAFF/disable",
        headers=_headers(client),
        json={"version": staff["version"]},
    )
    assert response.status_code == 409
    assert response.json()["code"] == "LAST_SUPERUSER"
