"""API contract tests for health, request IDs, and problem responses."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.platform.errors import ErrorCode
from backend.platform.schema import head_revision

PROBLEM_REF = {"$ref": "#/components/schemas/ProblemDetail"}
_HTTP_METHODS = {"get", "put", "post", "delete", "options", "head", "patch", "trace"}


def _iter_refs(node: Any) -> Iterator[str]:
    if isinstance(node, dict):
        reference = node.get("$ref")
        if isinstance(reference, str):
            yield reference
        for value in node.values():
            yield from _iter_refs(value)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_refs(item)


def _resolve_pointer(schema: dict[str, Any], reference: str) -> Any:
    assert reference.startswith("#/")
    current: Any = schema
    for raw_part in reference[2:].split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        current = current[part]
    return current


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
            "schema_revision": head_revision(),
        },
    }


def test_versioned_system_info_requires_superuser(client: TestClient) -> None:
    response = client.get("/api/v1/system/info")

    assert response.status_code == 401
    assert response.json()["code"] == "NOT_AUTHENTICATED"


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


def test_openapi_uses_shared_problem_components(app: FastAPI) -> None:
    schema = app.openapi()
    assert app.openapi() == schema

    components = schema["components"]["schemas"]
    assert {"ProblemDetail", "ProblemFieldError", "ErrorCode"} <= set(components)
    problem = components["ProblemDetail"]
    assert problem["properties"]["code"]["$ref"] == "#/components/schemas/ErrorCode"
    assert (
        problem["properties"]["errors"]["items"]["$ref"] == "#/components/schemas/ProblemFieldError"
    )
    assert set(problem["properties"]) == {
        "type",
        "title",
        "status",
        "detail",
        "instance",
        "code",
        "trace_id",
        "errors",
    }
    assert set(problem["required"]) == {
        "type",
        "title",
        "status",
        "detail",
        "instance",
        "code",
        "trace_id",
    }
    assert components["ErrorCode"]["enum"] == [code.value for code in ErrorCode]
    assert set(components["ProblemFieldError"]["properties"]) == {"field", "message"}

    problem_response_count = 0
    for path_item in schema["paths"].values():
        for method, operation in path_item.items():
            if method not in _HTTP_METHODS:
                continue
            for response in operation.get("responses", {}).values():
                content = response.get("content", {})
                if "application/problem+json" not in content:
                    continue
                problem_response_count += 1
                assert content["application/problem+json"]["schema"] == PROBLEM_REF
    assert problem_response_count >= 1632

    responses = schema["paths"]
    assert (
        responses["/health/live"]["get"]["responses"]["503"]["description"]
        == "The API process is not serving requests."
    )
    assert (
        responses["/health/ready"]["get"]["responses"]["503"]["description"]
        == "The database or schema is not ready."
    )
    assert (
        responses["/api/v1/system/info"]["get"]["responses"]["500"]["description"]
        == "The API could not produce version information."
    )

    references = list(_iter_refs(schema))
    assert references
    for reference in references:
        assert reference.startswith("#/components/schemas/")
        assert _resolve_pointer(schema, reference) is not None
    assert "#/$defs" not in json.dumps(schema)
