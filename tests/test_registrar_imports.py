"""API and service tests for registrar CSV imports."""

from __future__ import annotations

import csv
import io
from datetime import timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from backend.modules.identity.roles import Role
from backend.modules.registrar.import_service import prune_abandoned_import_files
from backend.modules.registrar.models import CsvImportBatch
from backend.modules.registrar.templates import (
    ELIGIBILITY_TEMPLATE,
    STUDENT_ONBOARDING_TEMPLATE,
    TEACHER_ONBOARDING_TEMPLATE,
)
from backend.platform.db import Database
from backend.shared.time import utc_now
from tests.support import create_account


def _csv(template_columns: tuple[str, ...], rows: list[dict[str, str]]) -> bytes:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=template_columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def _student_row(degree_code: str, *, external_reference: str = "student-row-1") -> dict[str, str]:
    return {
        "template_version": STUDENT_ONBOARDING_TEMPLATE.id,
        "external_reference": external_reference,
        "user_id": "import.student",
        "first_name": "Imported",
        "last_name": "Student",
        "email": "import.student@example.com",
        "id_card_number": "",
        "registrar_user_id": "REG-IMPORT-1",
        "degree_code": degree_code,
        "notes": "",
    }


def _teacher_row(degree_code: str) -> dict[str, str]:
    return {
        "template_version": TEACHER_ONBOARDING_TEMPLATE.id,
        "external_reference": "teacher-row-1",
        "user_id": "import.teacher",
        "first_name": "Imported",
        "last_name": "Teacher",
        "email": "import.teacher@example.com",
        "id_card_number": "",
        "employee_id": "EMP-IMPORT-1",
        "full_time": "YES",
        "department": "Computer Science",
        "area_codes": "",
        "degree_codes": degree_code,
        "notes": "",
    }


def _login(client: TestClient, email: str, password: str) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_id": email.split("@", 1)[0], "password": password},
    )
    assert response.status_code == 200, response.text


def _degree_code(admin: TestClient, headers: dict[str, str]) -> str:
    response = admin.post(
        "/api/v1/degrees",
        headers=headers,
        json={
            "code": "IMP-DEG",
            "name": "Import degree",
            "level": "UNDERGRADUATE",
            "tfe_credits": 12,
        },
    )
    assert response.status_code == 201, response.text
    return "IMP-DEG"


def test_templates_upload_dry_run_idempotency_and_discard(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_code = _degree_code(admin, headers)

    templates = admin.get("/api/v1/registrar/import-templates")
    assert templates.status_code == 200, templates.text
    ids = {item["id"] for item in templates.json()["items"]}
    assert ids == {
        "eligibility-v1",
        "enrolment-v1",
        "student-onboarding-v1",
        "teacher-onboarding-v1",
    }
    download = admin.get("/api/v1/registrar/import-templates/student-onboarding-v1")
    assert download.status_code == 200, download.text
    assert download.text.splitlines()[0] == ",".join(STUDENT_ONBOARDING_TEMPLATE.columns)

    student_csv = _csv(STUDENT_ONBOARDING_TEMPLATE.columns, [_student_row(degree_code)])
    uploaded = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={"file": ("students.csv", student_csv, "text/csv")},
    )
    assert uploaded.status_code == 201, uploaded.text
    batch = uploaded.json()
    assert batch["status"] == "VALIDATED"
    assert batch["row_count"] == 1
    assert batch["valid_count"] == 1
    assert batch["invalid_count"] == 0
    assert batch["rows"][0]["status"] == "VALID"
    assert batch["rows"][0]["student_id"] is None
    assert batch["rows"][0]["person_id"] is None

    with database.read_session() as session:
        row = session.get(CsvImportBatch, batch["id"])
        assert row is not None
        raw_path = Path(row.raw_file_path or "")
        assert raw_path.exists()

    duplicate = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={"file": ("students.csv", student_csv, "text/csv")},
    )
    assert duplicate.status_code == 201, duplicate.text
    assert duplicate.json()["id"] == batch["id"]

    teacher_csv = _csv(TEACHER_ONBOARDING_TEMPLATE.columns, [_teacher_row(degree_code)])
    teacher = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={"file": ("teachers.csv", teacher_csv, "text/csv")},
    )
    assert teacher.status_code == 201, teacher.text
    assert teacher.json()["valid_count"] == 1

    apply = admin.post(
        f"/api/v1/registrar/imports/{batch['id']}/apply",
        headers=headers,
    )
    assert apply.status_code == 409, apply.text
    assert apply.json()["code"] == "IMPORT_HANDLER_NOT_READY"

    errors = admin.get(f"/api/v1/registrar/imports/{batch['id']}/errors")
    assert errors.status_code == 200, errors.text
    assert errors.text.splitlines()[0] == (
        "row_number,external_reference,status,error_code,error_field,error_message"
    )

    discarded = admin.delete(
        f"/api/v1/registrar/imports/{batch['id']}",
        headers=headers,
    )
    assert discarded.status_code == 200, discarded.text
    assert discarded.json()["status"] == "DISCARDED"
    assert not raw_path.exists()


def test_import_row_and_file_errors(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    degree_code = _degree_code(admin, headers)

    invalid = _student_row(degree_code, external_reference="invalid-row")
    invalid["degree_code"] = "MISSING-DEG"
    invalid_csv = _csv(STUDENT_ONBOARDING_TEMPLATE.columns, [invalid])
    uploaded = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={"file": ("invalid.csv", invalid_csv, "text/csv")},
    )
    assert uploaded.status_code == 201, uploaded.text
    batch = uploaded.json()
    assert batch["status"] == "VALIDATED"
    assert batch["invalid_count"] == 1
    assert batch["rows"][0]["status"] == "INVALID"
    assert batch["rows"][0]["error_code"] == "ROW_UNKNOWN_REFERENCE"
    assert batch["rows"][0]["error_field"] == "degree_code"

    bad_header = (
        "template_version,external_reference,user_id,first_name,last_name,email,"
        "registrar_user_id,degree_code\n"
        f"{STUDENT_ONBOARDING_TEMPLATE.id},bad-header,user,First,Last,first@example.com,"
        f"REG-BAD,{degree_code}\n"
    ).encode()
    rejected = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={"file": ("bad-header.csv", bad_header, "text/csv")},
    )
    assert rejected.status_code == 201, rejected.text
    assert rejected.json()["status"] == "REJECTED"
    assert rejected.json()["error_code"] == "FILE_HEADER"

    unknown = b"template_version,external_reference\nunknown-v1,row\n"
    missing = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={"file": ("unknown.csv", unknown, "text/csv")},
    )
    assert missing.status_code == 422, missing.text
    assert "FILE_TEMPLATE_UNKNOWN" in missing.text


def test_eligibility_and_enrolment_rows_are_validated_without_domain_apply(
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client

    eligibility = {
        "template_version": ELIGIBILITY_TEMPLATE.id,
        "external_reference": "elig-row-1",
        "academic_year_code": "MISSING-YEAR",
        "term_code": "1S",
        "student_registrar_user_id": "REG-MISSING",
        "thesis_registrar_reference": "THESIS-MISSING",
        "result": "ELIGIBLE",
        "reason_code": "",
        "reason_text": "",
        "decided_on": "2026-11-19",
        "supersedes_external_reference": "",
        "notes": "",
    }
    response = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={
            "file": (
                "eligibility.csv",
                _csv(ELIGIBILITY_TEMPLATE.columns, [eligibility]),
                "text/csv",
            )
        },
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "VALIDATED"
    assert body["rows"][0]["error_code"] == "ROW_UNKNOWN_REFERENCE"
    assert body["rows"][0]["error_field"] == "academic_year_code"


def test_import_permissions_require_a_clerk_import_role(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, _, _ = superuser_client
    email = "import.student.viewer@example.com"
    password = "Import-Viewer-2026!Aa"
    create_account(
        database,
        email=email,
        password=password,
        roles=(Role.STUDENT,),
    )
    client = TestClient(admin.app)
    try:
        _login(client, email, password)
        response = client.get("/api/v1/registrar/import-templates")
        assert response.status_code == 403, response.text
    finally:
        client.close()


def test_expired_unapplied_import_files_are_pruned(
    superuser_client: tuple[TestClient, dict[str, str], str],
    database: Database,
) -> None:
    admin, headers, _ = superuser_client
    degree_code = _degree_code(admin, headers)
    student_csv = _csv(STUDENT_ONBOARDING_TEMPLATE.columns, [_student_row(degree_code)])
    uploaded = admin.post(
        "/api/v1/registrar/imports",
        headers=headers,
        files={"file": ("students.csv", student_csv, "text/csv")},
    )
    assert uploaded.status_code == 201, uploaded.text
    batch_id = uploaded.json()["id"]

    with database.write_session() as session:
        batch = session.get(CsvImportBatch, batch_id)
        assert batch is not None
        assert batch.raw_file_path is not None
        raw_path = Path(batch.raw_file_path)
        batch.updated_at = utc_now() - timedelta(hours=25)
    assert raw_path.exists()

    removed = prune_abandoned_import_files(database, hours=24)
    assert removed == 1
    assert not raw_path.exists()
    with database.read_session() as session:
        batch = session.get(CsvImportBatch, batch_id)
        assert batch is not None
        assert batch.status == "DISCARDED"
        assert batch.raw_file_path is None
