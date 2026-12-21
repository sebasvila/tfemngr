"""Automatic human-readable display filenames for submission files."""

from __future__ import annotations

from fastapi import FastAPI
from sqlalchemy import select

from backend.modules.audit.models import AuditEvent
from backend.modules.identity.roles import Role
from backend.modules.people.models import Person, Student
from backend.modules.submissions.models import SubmissionVersion
from backend.modules.submissions.titles import (
    MAX_DISPLAY_FILENAME_LENGTH,
    FileTitleContext,
    build_display_filename,
)
from backend.modules.theses.models import Thesis
from backend.platform.db import Database
from backend.shared.domain import SubmissionFileKind
from tests.p31_support import PASSWORD
from tests.p32_support import (
    GZIP_BYTES,
    PDF_BYTES,
    create_submission_world,
    logged_in_client,
    upload_version,
)
from tests.support import create_account


def test_build_display_filename_uses_human_context_and_safe_slug() -> None:
    context = FileTitleContext(
        student_name="Ada Student",
        thesis_title="Reliable Systems: A Study",
        call_code="HV-ORD",
    )

    assert (
        build_display_filename(
            context,
            version_number=2,
            file_kind=SubmissionFileKind.MANUSCRIPT,
            original_filename="My long thesis FINAL (v2).PDF",
        )
        == "ada-student_reliable-systems-a-study_hv-ord_v2.pdf"
    )
    assert (
        build_display_filename(
            context,
            version_number=1,
            file_kind=SubmissionFileKind.AUXILIARY,
            original_filename="bundle.tar.gz",
        )
        == "ada-student_reliable-systems-a-study_hv-ord_v1.tar.gz"
    )
    assert (
        build_display_filename(
            context,
            version_number=1,
            file_kind=SubmissionFileKind.AUXILIARY,
            original_filename="bundle.TGZ",
        )
        == "ada-student_reliable-systems-a-study_hv-ord_v1.tgz"
    )


def test_build_display_filename_normalizes_unicode_and_truncates() -> None:
    context = FileTitleContext(
        student_name="Àlex Piñol i Garcia",
        thesis_title="Memòria d'un projecte molt llarg " + "amb detall " * 30,
        call_code="CALL-EXTRA-LONG-CODE",
    )
    name = build_display_filename(
        context,
        version_number=12,
        file_kind=SubmissionFileKind.MANUSCRIPT,
        original_filename="whatever.PDF",
    )
    assert name.startswith("alex-pinol-i-garcia_memoria-d-un-projecte-")
    assert name.endswith("_call-extra-long-code_v12.pdf")
    assert len(name) <= MAX_DISPLAY_FILENAME_LENGTH
    assert name.isascii()
    assert "memoria" in name
    assert "memòria" not in name


def test_build_display_filename_falls_back_for_blank_context() -> None:
    name = build_display_filename(
        FileTitleContext(student_name="", thesis_title="!!!", call_code=""),
        version_number=1,
        file_kind=SubmissionFileKind.MANUSCRIPT,
        original_filename="original.pdf",
    )
    assert name == "student_thesis_call_v1.pdf"


def test_upload_exposes_standard_title_while_preserving_original_filename(
    app: FastAPI,
    database: Database,
) -> None:
    sw = create_submission_world(database, prefix="P32T")
    with database.write_session() as session:
        student = session.get(Student, sw.world.student_ids[0])
        assert student is not None
        person = session.get(Person, student.person_id)
        assert person is not None
        person.first_name = "Ada"
        person.last_name = "Student"
        thesis = session.get(Thesis, sw.thesis_id)
        assert thesis is not None
        thesis.title = "Reliable systems"
        session.flush()

    create_account(
        database,
        email="p32t.vice@example.com",
        password=PASSWORD,
        roles=(Role.VICEDEAN,),
    )
    original_manuscript = "a_very_long_original_client_manuscript_name.PDF"
    with logged_in_client(app, sw.student_email, sw.student_password) as student:
        uploaded = upload_version(
            student,
            sw.attempt_id,
            manuscript=(original_manuscript, PDF_BYTES, "application/pdf"),
            auxiliary=("bundle.tar.gz", GZIP_BYTES, "application/gzip"),
            idempotency_key="title-1",
        )
        assert uploaded.status_code == 201, uploaded.text
        version = uploaded.json()["version"]
        files = {item["file_kind"]: item for item in version["files"]}
        assert files["MANUSCRIPT"]["original_filename"] == original_manuscript
        assert files["MANUSCRIPT"]["display_filename"] == (
            "ada-student_reliable-systems_p32t-ord_v1.pdf"
        )
        assert files["AUXILIARY"]["original_filename"] == "bundle.tar.gz"
        assert files["AUXILIARY"]["display_filename"] == (
            "ada-student_reliable-systems_p32t-ord_v1.tar.gz"
        )

        version_url = f"/api/v1/submission-versions/{version['id']}"
        assert student.get(version_url).json()["files"][0]["display_filename"].endswith(".pdf")
        listing = student.get(f"/api/v1/submissions/{version['submission_id']}/versions").json()
        assert listing["items"][0]["files"][0]["display_filename"] == (
            "ada-student_reliable-systems_p32t-ord_v1.pdf"
        )
        submission = student.get(f"/api/v1/attempts/{sw.attempt_id}/submission").json()
        assert submission["active_version"]["files"][0]["display_filename"] == (
            "ada-student_reliable-systems_p32t-ord_v1.pdf"
        )

        download = student.get(f"/api/v1/submission-versions/{version['id']}/files/MANUSCRIPT")
        assert download.status_code == 200, download.text
        assert (
            'attachment; filename="ada-student_reliable-systems_p32t-ord_v1.pdf"'
            in download.headers["content-disposition"]
        )
        assert original_manuscript not in download.headers["content-disposition"]

    with logged_in_client(app, sw.teacher_email, sw.teacher_password) as teacher:
        review = teacher.get(f"/api/v1/submission-versions/{version['id']}/review")
        assert review.status_code == 200, review.text
        assert review.json()["version"]["files"][0]["display_filename"] == (
            "ada-student_reliable-systems_p32t-ord_v1.pdf"
        )

    with logged_in_client(app, "p32t.vice@example.com", PASSWORD) as vice:
        exceptional = vice.get(f"/api/v1/submission-versions/{version['id']}/exceptional-review")
        assert exceptional.status_code == 200, exceptional.text
        assert exceptional.json()["version"]["files"][0]["display_filename"] == (
            "ada-student_reliable-systems_p32t-ord_v1.pdf"
        )

    with database.read_session() as session:
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "submission.version.uploaded",
                AuditEvent.entity_id == version["id"],
            )
        )
        assert audit is not None and audit.after_json is not None
        assert original_manuscript in audit.after_json
        stored = session.get(SubmissionVersion, version["id"])
        assert stored is not None and stored.id == version["id"]
