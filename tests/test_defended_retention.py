"""The defended-thesis retention setting stays bounded and audited."""

from __future__ import annotations


def test_defended_retention_defaults_and_update(superuser_client) -> None:
    admin, headers, _ = superuser_client

    initial = admin.get("/api/v1/admin/settings/defended-retention")
    assert initial.status_code == 200, initial.text
    body = initial.json()
    assert body["days"] == 30
    assert body["version"] == 1

    settings = admin.get("/api/v1/admin/settings")
    assert settings.status_code == 200, settings.text
    assert settings.json()["defended_retention"]["days"] == 30

    updated = admin.put(
        "/api/v1/admin/settings/defended-retention",
        headers=headers,
        json={"days": 45, "version": 1},
    )
    assert updated.status_code == 200, updated.text
    assert updated.json()["days"] == 45
    version = updated.json()["version"]

    too_long = admin.put(
        "/api/v1/admin/settings/defended-retention",
        headers=headers,
        json={"days": 366, "version": version},
    )
    assert too_long.status_code == 422, too_long.text

    zero = admin.put(
        "/api/v1/admin/settings/defended-retention",
        headers=headers,
        json={"days": 0, "version": version},
    )
    assert zero.status_code == 200, zero.text
    assert zero.json()["days"] == 0
