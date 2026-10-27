"""API contract tests for health, request IDs, and problem responses."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_liveness_returns_ok(client: TestClient) -> None:
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "api",
        "version": "0.1.0",
    }


def test_readiness_reports_database_and_schema(client: TestClient) -> None:
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "api",
        "version": "0.1.0",
        "checks": {
            "database": "ok",
            "schema_revision": "0007_person_identity_scopes",
        },
    }


def test_versioned_system_info(client: TestClient) -> None:
    response = client.get("/api/v1/system/info")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "TFEMngr"
    assert body["version"] == "0.1.0"
    assert body["api_version"] == "v1"
    assert body["environment"] == "test"
    assert body["server_time"].endswith("Z")


def test_request_id_is_preserved_and_returned(client: TestClient) -> None:
    response = client.get("/health/live", headers={"X-Request-ID": "client-request-123"})

    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "client-request-123"


def test_request_id_is_generated_when_missing_or_unsafe(client: TestClient) -> None:
    generated = client.get("/health/live")
    unsafe = client.get("/health/live", headers={"X-Request-ID": "contains spaces"})

    assert generated.headers["X-Request-ID"]
    assert unsafe.headers["X-Request-ID"]
    assert unsafe.headers["X-Request-ID"] != "contains spaces"


def test_unknown_route_returns_problem_details(client: TestClient) -> None:
    response = client.get("/api/v1/missing", headers={"X-Request-ID": "trace-404"})

    assert response.status_code == 404
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["type"] == "urn:tfemngr:problem:not-found"
    assert body["code"] == "NOT_FOUND"
    assert body["status"] == 404
    assert body["instance"] == "/api/v1/missing"
    assert body["trace_id"] == "trace-404"
    assert body["errors"] == []


def test_validation_error_uses_problem_details(app: FastAPI) -> None:
    @app.get("/test/validation")
    def validation_target(count: int) -> dict[str, int]:
        return {"count": count}

    with TestClient(app) as client:
        response = client.get("/test/validation?count=not-an-integer")

    assert response.status_code == 422
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert body["title"] == "Request validation failed"
    assert body["errors"][0]["field"].endswith("count")


def test_unexpected_error_does_not_leak_details(app: FastAPI) -> None:
    @app.get("/test/boom")
    def boom() -> None:
        raise RuntimeError("secret implementation detail")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/test/boom")

    assert response.status_code == 500
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["code"] == "INTERNAL_ERROR"
    assert "secret implementation detail" not in body["detail"]


def test_openapi_is_versioned_and_documents_problem_responses(app: FastAPI) -> None:
    schema = app.openapi()

    assert schema["openapi"].startswith("3.1.")
    assert "/api/v1/system/info" in schema["paths"]
    assert "/health/ready" in schema["paths"]
    ready_503 = schema["paths"]["/health/ready"]["get"]["responses"]["503"]
    assert "application/problem+json" in ready_503["content"]
