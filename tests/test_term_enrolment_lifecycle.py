"""TermEnrolment aggregate, lifecycle reads, and correction tests."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Barrier
from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from backend.modules.audit.models import AuditEvent
from backend.modules.committees.models import Committee, CommitteeRun
from backend.modules.enrolment.lifecycle import expire_attempt
from backend.modules.enrolment.models import (
    EligibilityDecision,
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.enrolment.service import EnrolmentService
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission, Role
from backend.modules.registrar.models import RegistrarEvent
from backend.modules.registrar.schemas import RegistrarEnrolmentConfirm
from backend.modules.theses.models import Thesis
from backend.platform.db import Database
from backend.platform.errors import ProblemException
from backend.shared.domain import (
    CommitteeRunScope,
    CommitteeRunStatus,
    CommitteeRunTrigger,
    CommitteeStatus,
    RecordStatus,
    TermEnrolmentStatus,
    ThesisAttemptStatus,
    ThesisStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.time import utc_now
from tests.api import client_for, csrf_headers
from tests.p31_support import (
    PASSWORD,
    P31World,
    add_attempt,
    create_world,
)
from tests.support import create_account


def _confirm(
    admin: TestClient,
    headers: dict[str, str],
    world: P31World,
    *,
    thesis_id: str | None = None,
    term_id: str | None = None,
    call_id: str | None = None,
    source: str = "ORDINARY",
    external_reference: str,
    enrolled_on: date | None = None,
    correction_reason: str | None = None,
    expected_attempt_id: str | None = None,
    late_reason: str | None = None,
):
    payload: dict[str, object] = {
        "term_id": term_id or world.term1_id,
        "call_id": call_id or world.ordinary_call_id,
        "enrolment_source": source,
        "enrolled_on": (enrolled_on or utc_now().date()).isoformat(),
        "external_reference": external_reference,
    }
    if correction_reason is not None:
        payload["correction_reason"] = correction_reason
    if expected_attempt_id is not None:
        payload["expected_attempt_id"] = expected_attempt_id
    if late_reason is not None:
        payload["late_reason"] = late_reason
    return admin.post(
        f"/api/v1/registrar/theses/{thesis_id or world.thesis_ids[0]}/enrolment-confirmations",
        headers=headers,
        json=payload,
    )


def _attempt_id(response) -> str:
    assert response.status_code == 200, response.text
    return str(response.json()["id"])


def test_confirm_creates_term_enrolment_and_scoped_reads(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    world = create_world(database, prefix="P31A", students=2)
    confirmed = _confirm(
        admin,
        headers,
        world,
        external_reference="P31A-ENR-1",
    )
    body = confirmed.json()
    assert confirmed.status_code == 200, confirmed.text
    assert body["term_enrolment_id"]
    enrolment_id = body["term_enrolment_id"]

    with database.read_session() as session:
        enrolment = session.get(TermEnrolment, enrolment_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.ACTIVE.value
        assert enrolment.student_id == world.student_ids[0]
        attempt = session.get(ThesisAttempt, body["id"])
        assert attempt is not None
        assert attempt.term_enrolment_id == enrolment.id
        outcome = session.scalar(
            select(ThesisTermOutcome).where(
                ThesisTermOutcome.thesis_id == world.thesis_ids[0],
                ThesisTermOutcome.term_id == world.term1_id,
            )
        )
        assert outcome is not None
        assert outcome.term_enrolment_id == enrolment.id

    listing = admin.get(f"/api/v1/theses/{world.thesis_ids[0]}/term-enrolments")
    assert listing.status_code == 200, listing.text
    assert listing.json()["total"] == 1
    item = listing.json()["items"][0]
    assert item["id"] == enrolment_id
    assert item["status"] == "ACTIVE"
    assert item["outcome"]["status"] == "PENDING"
    assert len(item["attempts"]) == 1
    assert item["attempts"][0]["call_code"] == "P31A-ORD"
    assert item["attempts"][0]["status"] == "ENROLLED"

    detail = admin.get(f"/api/v1/term-enrolments/{enrolment_id}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["id"] == enrolment_id
    assert detail.json()["attempts"][0]["id"] == body["id"]

    own = TestClient(app)
    with own:
        login = own.post(
            "/api/v1/auth/login",
            json={"login_id": world.student_emails[0].split("@")[0], "password": PASSWORD},
        )
        assert login.status_code == 200, login.text
        own_list = own.get(f"/api/v1/theses/{world.thesis_ids[0]}/term-enrolments")
        assert own_list.status_code == 200, own_list.text
        own_detail = own.get(f"/api/v1/term-enrolments/{enrolment_id}")
        assert own_detail.status_code == 200, own_detail.text
        other = own.get(f"/api/v1/theses/{world.thesis_ids[1]}/term-enrolments")
        assert other.status_code == 403, other.text
        assert (
            own.get("/api/v1/term-enrolments/00000000-0000-0000-0000-000000000000").status_code
            == 404
        )

    assert app is not None


def test_global_one_active_additional_sharing_and_terminal_release(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    world = create_world(database, prefix="P31B", students=1, extra_theses=1)
    ordinary = _confirm(admin, headers, world, external_reference="P31B-ORD-1")
    ordinary_body = ordinary.json()
    assert ordinary.status_code == 200, ordinary.text
    enrol_id = ordinary_body["term_enrolment_id"]

    blocked = _confirm(
        admin,
        headers,
        world,
        thesis_id=world.extra_thesis_ids[0],
        external_reference="P31B-EXTRA-1",
    )
    assert blocked.status_code == 409, blocked.text
    assert blocked.json()["code"] == "ACTIVE_TERM_ENROLMENT_EXISTS"

    blocked_term = _confirm(
        admin,
        headers,
        world,
        thesis_id=world.extra_thesis_ids[0],
        term_id=world.term2_id,
        call_id=world.term2_call_id,
        external_reference="P31B-EXTRA-T2",
        enrolled_on=(utc_now() + timedelta(days=100)).date(),
    )
    assert blocked_term.status_code == 409, blocked_term.text
    assert blocked_term.json()["code"] == "ACTIVE_TERM_ENROLMENT_EXISTS"

    premature_additional = _confirm(
        admin,
        headers,
        world,
        call_id=world.additional_call_id,
        source="ADDITIONAL",
        external_reference="P31B-ADD-TOO-SOON",
    )
    assert premature_additional.status_code == 422, premature_additional.text

    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, ordinary_body["id"])
        assert attempt is not None
        from backend.modules.reference.models import DefenceCall, Term

        call = session.get(DefenceCall, world.ordinary_call_id)
        term = session.get(Term, world.term1_id)
        assert call is not None and term is not None
        deadline = call.submission_deadline
        changed = expire_attempt(
            session,
            attempt,
            call=call,
            effective_at=deadline,
            now=utc_now(),
        )
        assert changed is True
        assert attempt.additional_call_eligible_at is not None
        assert attempt.additional_call_eligible_at.replace(tzinfo=None) == deadline.replace(
            tzinfo=None
        )
        assert attempt.status == ThesisAttemptStatus.EXPIRED.value
        enrolment = session.get(TermEnrolment, enrol_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.ACTIVE.value

    additional = _confirm(
        admin,
        headers,
        world,
        call_id=world.additional_call_id,
        source="ADDITIONAL",
        external_reference="P31B-ADD-1",
    )
    assert additional.status_code == 200, additional.text
    assert additional.json()["term_enrolment_id"] == enrol_id

    with database.write_session() as session:
        additional_attempt = session.get(ThesisAttempt, additional.json()["id"])
        assert additional_attempt is not None
        from backend.modules.reference.models import DefenceCall

        additional_call = session.get(DefenceCall, world.additional_call_id)
        assert additional_call is not None
        assert expire_attempt(
            session,
            additional_attempt,
            call=additional_call,
            effective_at=additional_call.submission_deadline,
            now=utc_now(),
        )
        assert additional_attempt.additional_call_eligible_at is None
        enrolment = session.get(TermEnrolment, enrol_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.EXPIRED.value
        assert enrolment.terminal_reason == "DEADLINE_EXHAUSTED"
        outcome = session.scalar(
            select(ThesisTermOutcome).where(
                ThesisTermOutcome.thesis_id == world.thesis_ids[0],
                ThesisTermOutcome.term_id == world.term1_id,
            )
        )
        assert outcome is not None
        assert outcome.status == ThesisTermOutcomeStatus.NO_DEFENCE.value
        assert outcome.reason == "NO_DEFENCE_AT_DEADLINE"

    released = _confirm(
        admin,
        headers,
        world,
        thesis_id=world.extra_thesis_ids[0],
        external_reference="P31B-EXTRA-2",
    )
    assert released.status_code == 200, released.text
    assert released.json()["term_enrolment_id"] != enrol_id


def test_cancel_remove_and_privileged_reactivation_history(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    world = create_world(database, prefix="P31C")
    confirmed = _confirm(admin, headers, world, external_reference="P31C-ENR-1")
    body = confirmed.json()
    attempt_id = _attempt_id(confirmed)
    enrol_id = body["term_enrolment_id"]

    cancelled = admin.post(
        f"/api/v1/attempts/{attempt_id}/cancel",
        headers=headers,
        json={"reason": "Recorded in error.", "version": body["version"]},
    )
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["status"] == "CANCELLED"

    reactivated_attempt = _confirm(
        admin,
        headers,
        world,
        external_reference="P31C-ENR-2",
        correction_reason="The cancellation was recorded in error.",
        expected_attempt_id=attempt_id,
    )
    assert reactivated_attempt.status_code == 200, reactivated_attempt.text
    assert reactivated_attempt.json()["term_enrolment_id"] == enrol_id

    detail = admin.get(f"/api/v1/term-enrolments/{enrol_id}")
    assert detail.status_code == 200, detail.text
    version = detail.json()["version"]
    thesis_before = admin.get(f"/api/v1/theses/{world.thesis_ids[0]}").json()["status"]
    with database.read_session() as session:
        eligibility_before = session.scalar(
            select(func.count())
            .select_from(EligibilityDecision)
            .where(EligibilityDecision.thesis_id == world.thesis_ids[0])
        )
        events_before = session.scalar(
            select(func.count())
            .select_from(RegistrarEvent)
            .where(RegistrarEvent.thesis_id == world.thesis_ids[0])
        )
        outcome_before = session.scalar(
            select(ThesisTermOutcome).where(
                ThesisTermOutcome.thesis_id == world.thesis_ids[0],
                ThesisTermOutcome.term_id == world.term1_id,
            )
        )
        assert outcome_before is not None
        outcome_status_before = outcome_before.status

    stale = admin.post(
        f"/api/v1/term-enrolments/{enrol_id}/remove",
        headers=headers,
        json={"reason": "Stale version.", "version": version + 99},
    )
    assert stale.status_code == 409, stale.text
    assert stale.json()["code"] == "STALE_VERSION"

    blank = admin.post(
        f"/api/v1/term-enrolments/{enrol_id}/remove",
        headers=headers,
        json={"reason": "   ", "version": version},
    )
    assert blank.status_code == 422, blank.text

    removed = admin.post(
        f"/api/v1/term-enrolments/{enrol_id}/remove",
        headers=headers,
        json={"reason": "The procedure was opened in error.", "version": version},
    )
    assert removed.status_code == 200, removed.text
    removed_body = removed.json()
    assert removed_body["status"] == "CANCELLED"
    assert removed_body["terminal_reason"] == "The procedure was opened in error."
    assert removed_body["attempts"][0]["status"] == "CANCELLED"
    assert (
        removed_body["attempts"][0]["cancellation_reason"] == "The procedure was opened in error."
    )

    with database.read_session() as session:
        enrolment = session.get(TermEnrolment, enrol_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.CANCELLED.value
        assert enrolment.replaced_by_enrolment_id is None
        assert (
            session.scalar(
                select(func.count())
                .select_from(EligibilityDecision)
                .where(EligibilityDecision.thesis_id == world.thesis_ids[0])
            )
            == eligibility_before
        )
        assert admin.get(f"/api/v1/theses/{world.thesis_ids[0]}").json()["status"] == thesis_before
        assert (
            session.scalar(
                select(func.count())
                .select_from(RegistrarEvent)
                .where(RegistrarEvent.thesis_id == world.thesis_ids[0])
            )
            == events_before
        )
        outcome = session.scalar(
            select(ThesisTermOutcome).where(
                ThesisTermOutcome.thesis_id == world.thesis_ids[0],
                ThesisTermOutcome.term_id == world.term1_id,
            )
        )
        assert outcome is not None
        assert outcome.status == outcome_status_before
        assert outcome.term_enrolment_id == enrol_id
        actions = {
            row.action
            for row in session.scalars(
                select(AuditEvent).where(AuditEvent.entity_id.in_([enrol_id, attempt_id]))
            ).all()
        }
        assert "term_enrolment.removed" in actions
        assert "enrollment.attempt.cancelled_by_enrolment_correction" in actions

    reactivated = _confirm(
        admin,
        headers,
        world,
        external_reference="P31C-ENR-3",
        correction_reason="The removal was recorded in error.",
        expected_attempt_id=attempt_id,
    )
    assert reactivated.status_code == 200, reactivated.text
    assert reactivated.json()["term_enrolment_id"] == enrol_id
    with database.read_session() as session:
        enrolment = session.get(TermEnrolment, enrol_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.ACTIVE.value
        assert enrolment.terminal_at is None
        assert enrolment.terminal_reason is None
        actions = {
            row.action
            for row in session.scalars(
                select(AuditEvent).where(AuditEvent.entity_id == enrol_id)
            ).all()
        }
        assert "term_enrolment.reactivated" in actions


def test_correction_permission_matrix(
    app: FastAPI,
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    world = create_world(database, prefix="P31D")
    confirmed = _confirm(admin, headers, world, external_reference="P31D-ENR-1")
    enrol_id = confirmed.json()["term_enrolment_id"]
    version = admin.get(f"/api/v1/term-enrolments/{enrol_id}").json()["version"]

    accounts = [
        ("clerk.plain@p31.example.com", (Role.CLERK_PLAIN,)),
        ("vicedean@p31.example.com", (Role.VICEDEAN,)),
        ("teacher@p31.example.com", (Role.TEACHER,)),
        ("student@p31.example.com", (Role.STUDENT,)),
        ("coordinator@p31.example.com", (Role.DEGREE_COORDINATOR,)),
    ]
    for email, roles in accounts:
        create_account(database, email=email, password=PASSWORD, roles=roles)
        with client_for(app, email, PASSWORD) as client:
            response = client.post(
                f"/api/v1/term-enrolments/{enrol_id}/remove",
                headers=csrf_headers(client),
                json={"reason": "No authority.", "version": version},
            )
            assert response.status_code == 403, (email, response.text)
            replace = client.post(
                f"/api/v1/term-enrolments/{enrol_id}/replace",
                headers=csrf_headers(client),
                json={
                    "reason": "No authority.",
                    "version": version,
                    "student_id": world.student_ids[0],
                    "thesis_id": world.extra_thesis_ids[0]
                    if world.extra_thesis_ids
                    else world.thesis_ids[0],
                    "term_id": world.term1_id,
                },
            )
            assert replace.status_code == 403, (email, replace.text)

    create_account(
        database,
        email="clerk.admin@p31.example.com",
        password=PASSWORD,
        roles=(Role.CLERK_ADMIN,),
    )
    with client_for(app, "clerk.admin@p31.example.com", PASSWORD, mfa=True) as clerk_admin:
        allowed = clerk_admin.post(
            "/api/v1/term-enrolments/00000000-0000-0000-0000-000000000000/remove",
            headers=csrf_headers(clerk_admin),
            json={"reason": "Checks permission before lookup.", "version": 1},
        )
        assert allowed.status_code == 404, allowed.text


def test_correction_gate_blocks_after_committee(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    world = create_world(database, prefix="P31E")
    confirmed = _confirm(admin, headers, world, external_reference="P31E-ENR-1")
    enrol_id = confirmed.json()["term_enrolment_id"]
    attempt_id = confirmed.json()["id"]
    with database.write_session() as session:
        run = CommitteeRun(
            call_id=world.ordinary_call_id,
            term_id=world.term1_id,
            scope=CommitteeRunScope.CALL.value,
            trigger=CommitteeRunTrigger.MAIN.value,
            status=CommitteeRunStatus.COMPLETED.value,
        )
        session.add(run)
        session.flush()
        session.add(
            Committee(
                run_id=run.id,
                attempt_id=attempt_id,
                term_id=world.term1_id,
                call_id=world.ordinary_call_id,
                status=CommitteeStatus.ACTIVE.value,
            )
        )
        session.flush()
    version = admin.get(f"/api/v1/term-enrolments/{enrol_id}").json()["version"]
    blocked = admin.post(
        f"/api/v1/term-enrolments/{enrol_id}/remove",
        headers=headers,
        json={"reason": "Too late.", "version": version},
    )
    assert blocked.status_code == 409, blocked.text
    assert blocked.json()["code"] == "TERM_ENROLMENT_CORRECTION_BLOCKED"
    with database.read_session() as session:
        enrolment = session.get(TermEnrolment, enrol_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.ACTIVE.value
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.ENROLLED.value


def test_replace_links_history_rejects_conflicts_and_keeps_outcome_link(
    database: Database,
    superuser_client: tuple[TestClient, dict[str, str], str],
) -> None:
    admin, headers, _ = superuser_client
    world = create_world(database, prefix="P31F", students=2, extra_theses=1)
    confirmed = _confirm(admin, headers, world, external_reference="P31F-ENR-1")
    old_id = confirmed.json()["term_enrolment_id"]
    old_attempt_id = confirmed.json()["id"]
    old_version = admin.get(f"/api/v1/term-enrolments/{old_id}").json()["version"]
    replacement_thesis = world.extra_thesis_ids[0]
    before_events = None
    with database.read_session() as session:
        before_events = session.scalar(
            select(func.count())
            .select_from(RegistrarEvent)
            .where(RegistrarEvent.thesis_id == world.thesis_ids[0])
        )
        before_elig = session.scalar(
            select(func.count())
            .select_from(EligibilityDecision)
            .where(EligibilityDecision.thesis_id == world.thesis_ids[0])
        )

    replaced = admin.post(
        f"/api/v1/term-enrolments/{old_id}/replace",
        headers=headers,
        json={
            "reason": "Thesis and scope corrected before committee.",
            "version": old_version,
            "student_id": world.student_ids[0],
            "thesis_id": replacement_thesis,
            "term_id": world.term1_id,
        },
    )
    assert replaced.status_code == 200, replaced.text
    new_body = replaced.json()
    assert new_body["status"] == "ACTIVE"
    assert new_body["replaced_from_enrolment_id"] == old_id
    assert new_body["attempts"] == []
    assert new_body["outcome"] is None

    old_detail = admin.get(f"/api/v1/term-enrolments/{old_id}").json()
    assert old_detail["status"] == "CANCELLED"
    assert old_detail["replaced_by_enrolment_id"] == new_body["id"]
    assert old_detail["terminal_reason"] == "Thesis and scope corrected before committee."
    assert old_detail["attempts"][0]["status"] == "CANCELLED"
    assert old_detail["attempts"][0]["id"] == old_attempt_id
    assert old_detail["outcome"]["term_enrolment_id"] == old_id
    assert old_detail["outcome"]["status"] == "PENDING"

    with database.read_session() as session:
        old_attempt = session.get(ThesisAttempt, old_attempt_id)
        assert old_attempt is not None
        assert old_attempt.term_enrolment_id == old_id
        assert old_attempt.status == ThesisAttemptStatus.CANCELLED.value
        assert old_attempt.cancelled_at is not None
        assert (
            session.scalar(
                select(func.count())
                .select_from(RegistrarEvent)
                .where(RegistrarEvent.thesis_id == world.thesis_ids[0])
            )
            == before_events
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(EligibilityDecision)
                .where(EligibilityDecision.thesis_id == world.thesis_ids[0])
            )
            == before_elig
        )
        thesis = session.get(Thesis, world.thesis_ids[0])
        assert thesis is not None
        assert thesis.status == ThesisStatus.INSCRIBED.value
        actions = {
            row.action
            for row in session.scalars(
                select(AuditEvent).where(
                    AuditEvent.entity_id.in_([old_id, new_body["id"], old_attempt_id])
                )
            ).all()
        }
        assert "term_enrolment.replaced" in actions
        assert "enrollment.attempt.cancelled_by_enrolment_correction" in actions

    # Replacement scope conflicts with another student's active enrolment.
    active_other = _confirm(
        admin,
        headers,
        world,
        thesis_id=world.thesis_ids[1],
        external_reference="P31F-OTHER-1",
    )
    assert active_other.status_code == 200, active_other.text
    new_version = admin.get(f"/api/v1/term-enrolments/{new_body['id']}").json()["version"]
    conflict = admin.post(
        f"/api/v1/term-enrolments/{new_body['id']}/replace",
        headers=headers,
        json={
            "reason": "Conflicting scope.",
            "version": new_version,
            "student_id": world.student_ids[1],
            "thesis_id": world.thesis_ids[1],
            "term_id": world.term1_id,
        },
    )
    assert conflict.status_code == 409, conflict.text
    assert conflict.json()["code"] == "TERM_ENROLMENT_REPLACEMENT_CONFLICT"
    with database.read_session() as session:
        unchanged = session.get(TermEnrolment, new_body["id"])
        assert unchanged is not None
        assert unchanged.status == TermEnrolmentStatus.ACTIVE.value
        assert unchanged.replaced_by_enrolment_id is None

    # Wrong owner is a validation error and rolls back the correction.
    mismatch = admin.post(
        f"/api/v1/term-enrolments/{new_body['id']}/replace",
        headers=headers,
        json={
            "reason": "Wrong owner.",
            "version": new_version,
            "student_id": world.student_ids[1],
            "thesis_id": replacement_thesis,
            "term_id": world.term1_id,
        },
    )
    assert mismatch.status_code == 422, mismatch.text
    assert admin.get(f"/api/v1/term-enrolments/{old_id}").json()["status"] == "CANCELLED"
    assert new_version >= 1


def test_global_one_active_concurrent_enrolment_has_exactly_one_winner(
    database: Database,
) -> None:
    world = create_world(database, prefix="P31H", students=1, extra_theses=1)
    actor_user_id = create_account(
        database,
        email="p31h.actor@example.com",
        password=PASSWORD,
        roles=(Role.SUPERUSER,),
    )
    from backend.modules.identity.models import User

    with database.read_session() as session:
        actor_user = session.get(User, actor_user_id)
        assert actor_user is not None
        actor_person_id = actor_user.person_id
    actor = Actor(
        user=SimpleNamespace(id=actor_user_id, person_id=actor_person_id),  # type: ignore[arg-type]
        session=SimpleNamespace(),  # type: ignore[arg-type]
        roles=frozenset({Role.SUPERUSER}),
        permissions=frozenset(Permission),
    )
    service = EnrolmentService(database, database_settings(database))
    barrier = Barrier(2)
    thesis_ids = [world.thesis_ids[0], world.extra_thesis_ids[0]]

    def worker(index: int) -> str:
        barrier.wait()
        try:
            service.confirm_enrolment(
                actor,
                thesis_id=thesis_ids[index],
                payload=RegistrarEnrolmentConfirm(
                    term_id=world.term1_id,
                    call_id=world.ordinary_call_id,
                    enrolment_source="ORDINARY",
                    enrolled_on=utc_now().date(),
                    external_reference=f"P31H-CONCURRENT-{index}",
                ),
                context=RequestContext(request_id=f"req-{index}"),
            )
            return "ok"
        except ProblemException as exc:
            return f"{exc.status_code}:{exc.code.value}"

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(worker, [0, 1]))
    assert results.count("ok") == 1
    loser = next(result for result in results if result != "ok")
    assert loser == "409:ACTIVE_TERM_ENROLMENT_EXISTS"
    with database.read_session() as session:
        active = list(
            session.scalars(
                select(TermEnrolment).where(
                    TermEnrolment.student_id == world.student_ids[0],
                    TermEnrolment.status == TermEnrolmentStatus.ACTIVE.value,
                )
            ).all()
        )
        assert len(active) == 1
        attempts = list(
            session.scalars(
                select(ThesisAttempt).where(ThesisAttempt.student_id == world.student_ids[0])
            ).all()
        )
        assert len(attempts) == 1


def database_settings(database: Database):
    from backend.config import Settings

    return Settings(
        environment="test",
        database_url=database.database_url,
        log_level="WARNING",
        secret_key="concurrency-test-secret-key-32-chars",
    )


def test_direct_attempt_without_enrolment_helper_is_linked(database: Database) -> None:
    world = create_world(database, prefix="P31G")
    with database.write_session() as session:
        attempt, enrolment = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            external_reference="P31G-ENR-1",
        )
        assert attempt.term_enrolment_id == enrolment.id
        assert enrolment.status == TermEnrolmentStatus.ACTIVE.value
    assert RecordStatus.ACTIVE.value == "ACTIVE"
    assert PASSWORD
