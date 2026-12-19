"""Attempt transition service, exceptional approval, and Phase 4 hook tests."""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import func, select, update

from backend.modules.audit.models import AuditEvent
from backend.modules.enrolment.lifecycle import (
    LifecycleError,
    approve_exceptional,
    approve_normal,
    close_after_result,
    mark_defended,
    mark_under_review,
    record_administrative_exception,
)
from backend.modules.enrolment.models import (
    TermEnrolment,
    ThesisAttempt,
    ThesisTermOutcome,
)
from backend.modules.identity.context import Actor
from backend.modules.identity.roles import Permission, Role
from backend.modules.reference.models import DefenceCall
from backend.platform.db import Database
from backend.shared.domain import (
    TermEnrolmentStatus,
    ThesisAttemptEnrolmentSource,
    ThesisAttemptStatus,
    ThesisTermOutcomeStatus,
)
from backend.shared.time import utc_now
from tests.p31_support import (
    add_attempt,
    context,
    create_world,
    exceptional_record,
    vice_actor,
)
from tests.support import create_account


def test_mark_under_review_and_normal_approval_strict_deadline(
    database: Database,
) -> None:
    world = create_world(database, prefix="P32A", students=3)
    fixed = utc_now().replace(microsecond=0)
    with database.write_session() as session:
        call = session.get(DefenceCall, world.ordinary_call_id)
        assert call is not None
        call.submission_deadline = fixed + timedelta(days=1)
        attempts = []
        for index in range(3):
            attempt, _enrolment = add_attempt(
                session,
                world,
                thesis_id=world.thesis_ids[index],
                student_id=world.student_ids[index],
                term_id=world.term1_id,
                call_id=world.ordinary_call_id,
                external_reference=f"P32A-ENR-{index}",
            )
            attempts.append(attempt)
        session.flush()
        first = attempts[0]
        first_id = first.id
        target_id = attempts[1].id
        third_id = attempts[2].id

    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, first_id)
        assert attempt is not None
        marked = mark_under_review(session, attempt.id, at=fixed)
        assert marked.status == ThesisAttemptStatus.UNDER_REVIEW.value
        assert marked.submitted_at is not None
        assert marked.submitted_at.replace(tzinfo=None) == fixed.replace(tzinfo=None)
        submitted_at = marked.submitted_at
        later = mark_under_review(session, attempt.id, at=fixed + timedelta(hours=1))
        assert later.status == ThesisAttemptStatus.UNDER_REVIEW.value
        assert later.submitted_at == submitted_at

    with database.write_session() as session:
        target = session.get(ThesisAttempt, target_id)
        assert target is not None
        mark_under_review(session, target.id, at=fixed)

    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, target_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.UNDER_REVIEW.value
        with pytest.raises(LifecycleError) as exact:
            approve_normal(session, attempt.id, at=fixed + timedelta(days=1))
        assert exact.value.code == "APPROVAL_DEADLINE_PASSED"
        with pytest.raises(LifecycleError) as after:
            approve_normal(session, attempt.id, at=fixed + timedelta(days=2))
        assert after.value.code == "APPROVAL_DEADLINE_PASSED"
        session.rollback()
        attempt = session.get(ThesisAttempt, target_id)
        assert attempt is not None
        assert attempt.status == ThesisAttemptStatus.UNDER_REVIEW.value

    with database.write_session() as session:
        attempt = session.get(ThesisAttempt, target_id)
        assert attempt is not None
        approved = approve_normal(
            session,
            attempt.id,
            at=fixed,
            request_id="req-approve",
        )
        assert approved.status == ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
        assert approved.approved_at is not None
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "enrollment.attempt.approved",
                AuditEvent.entity_id == attempt.id,
            )
        )
        assert audit is not None
        with pytest.raises(LifecycleError) as invalid:
            approve_normal(session, attempt.id, at=fixed)
        assert invalid.value.code == "ATTEMPT_TRANSITION_INVALID"

    with database.write_session() as session:
        enrolled = session.get(ThesisAttempt, third_id)
        assert enrolled is not None
        with pytest.raises(LifecycleError) as not_review:
            approve_normal(session, enrolled.id, at=fixed)
        assert not_review.value.code == "ATTEMPT_TRANSITION_INVALID"
        cancelled = enrolled.status
        assert cancelled == ThesisAttemptStatus.ENROLLED.value


def test_exceptional_approval_authority_record_validation_and_later_guard(
    database: Database,
) -> None:
    world = create_world(database, prefix="P32B", students=2, extra_theses=1)
    with database.write_session() as session:
        early, enrolment = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            status=ThesisAttemptStatus.EXPIRED,
            external_reference="P32B-ORD",
            additional_call_eligible_at=world.ordinary_deadline,
        )
        early_id = early.id
        late, _ = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.additional_call_id,
            status=ThesisAttemptStatus.ENROLLED,
            source=ThesisAttemptEnrolmentSource.ADDITIONAL,
            external_reference="P32B-ADD",
            enrolment=enrolment,
        )
        late_id = late.id
        other, _ = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[1],
            student_id=world.student_ids[1],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            status=ThesisAttemptStatus.UNDER_REVIEW,
            external_reference="P32B-OTHER",
        )
        other_id = other.id

    at = utc_now()
    vice_user_id = create_account(
        database,
        email="p32b.vice@example.com",
        password="P32B-Vice-2026!Aa",
        roles=(Role.VICEDEAN,),
    )
    with database.write_session() as session:
        bad_actor = Actor(
            user=vice_actor(vice_user_id).user,
            session=vice_actor(vice_user_id).session,
            roles=frozenset({Role.SUPERUSER}),
            permissions=frozenset({Permission.SUBMISSION_EXCEPTIONAL_APPROVAL}),
        )
        with pytest.raises(LifecycleError) as unauthorized:
            approve_exceptional(
                session,
                other_id,
                at=at,
                actor=bad_actor,
                reason="Not the vice-dean.",
                exceptional_record=exceptional_record(other_id),
                request_id="req",
            )
        assert unauthorized.value.code == "NOT_AUTHORIZED"
        with pytest.raises(LifecycleError) as blank:
            approve_exceptional(
                session,
                other_id,
                at=at,
                actor=vice_actor(vice_user_id),
                reason="   ",
                exceptional_record=exceptional_record(other_id),
                request_id="req",
            )
        assert blank.value.code == "VALIDATION_ERROR"
        with pytest.raises(LifecycleError) as no_record:
            approve_exceptional(
                session,
                other_id,
                at=at,
                actor=vice_actor(vice_user_id),
                reason="Missing record.",
                exceptional_record=None,
                request_id="req",
            )
        assert no_record.value.code == "VALIDATION_ERROR"
        with pytest.raises(LifecycleError) as wrong_record:
            approve_exceptional(
                session,
                other_id,
                at=at,
                actor=vice_actor(vice_user_id),
                reason="Wrong attempt record.",
                exceptional_record=exceptional_record("another-attempt"),
                request_id="req",
            )
        assert wrong_record.value.code == "VALIDATION_ERROR"
        with pytest.raises(LifecycleError) as later:
            approve_exceptional(
                session,
                early_id,
                at=at,
                actor=vice_actor(vice_user_id),
                reason="Reviving an earlier attempt is forbidden.",
                exceptional_record=exceptional_record(early_id),
                request_id="req",
            )
        assert later.value.code == "EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS"
        with pytest.raises(LifecycleError) as enrolled:
            approve_exceptional(
                session,
                late_id,
                at=at,
                actor=vice_actor(vice_user_id),
                reason="Not under review or expired.",
                exceptional_record=exceptional_record(late_id),
                request_id="req",
            )
        assert enrolled.value.code == "ATTEMPT_TRANSITION_INVALID"
        session.rollback()

    # Post-deadline under-review attempt is allowed and records the override.
    with database.write_session() as session:
        call = session.get(DefenceCall, world.ordinary_call_id)
        assert call is not None
        call.submission_deadline = at - timedelta(days=1)
        session.flush()
        target = session.get(ThesisAttempt, other_id)
        assert target is not None
        approved = approve_exceptional(
            session,
            other_id,
            at=at,
            actor=vice_actor(vice_user_id),
            reason="Exceptional Academic Administration approval.",
            exceptional_record=exceptional_record(other_id, "exception-other"),
            request_id="req-exceptional",
            reconciliation_hook=lambda _session, _attempt: None,
        )
        assert approved.status == ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "enrollment.attempt.exceptional_approved",
                AuditEvent.entity_id == other_id,
            )
        )
        assert audit is not None
        assert audit.reason == "Exceptional Academic Administration approval."


def test_exceptional_approval_revives_expired_and_resets_no_defence(
    database: Database,
) -> None:
    world = create_world(database, prefix="P32C")
    with database.write_session() as session:
        attempt, enrolment = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            status=ThesisAttemptStatus.EXPIRED,
            external_reference="P32C-ORD",
            additional_call_eligible_at=world.ordinary_deadline,
        )
        attempt_id = attempt.id
        enrolment_id = enrolment.id
        outcome = session.scalar(
            select(ThesisTermOutcome).where(
                ThesisTermOutcome.thesis_id == world.thesis_ids[0],
                ThesisTermOutcome.term_id == world.term1_id,
            )
        )
        assert outcome is not None
        outcome.status = ThesisTermOutcomeStatus.NO_DEFENCE.value
        outcome.reason = "NO_DEFENCE_AT_DEADLINE"
        outcome.decided_at = world.ordinary_deadline
        outcome_id = outcome.id

    at = utc_now()
    hook_calls: list[str] = []
    vice_user_id = create_account(
        database,
        email="p32c.vice@example.com",
        password="P32C-Vice-2026!Aa",
        roles=(Role.VICEDEAN,),
    )

    def reconcile(_session, target: ThesisAttempt) -> None:
        hook_calls.append(target.id)

    with database.write_session() as session:
        call = session.get(DefenceCall, world.ordinary_call_id)
        assert call is not None
        call.submission_deadline = at - timedelta(days=1)
        session.flush()
        approved = approve_exceptional(
            session,
            attempt_id,
            at=at,
            actor=vice_actor(vice_user_id),
            reason="Late academic justification accepted.",
            exceptional_record=exceptional_record(attempt_id, "exception-revive"),
            request_id="req-revive",
            reconciliation_hook=reconcile,
        )
        assert approved.status == ThesisAttemptStatus.APPROVED_FOR_DEFENCE.value
        assert approved.approved_at is not None
        assert approved.additional_call_eligible_at is None
        enrolment = session.get(TermEnrolment, enrolment_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.ACTIVE.value
        assert enrolment.terminal_at is None
        assert enrolment.terminal_reason is None
        outcome = session.get(ThesisTermOutcome, outcome_id)
        assert outcome is not None
        assert outcome.status == ThesisTermOutcomeStatus.PENDING.value
        assert outcome.reason is None
        assert outcome.decided_at is None
        audit = session.scalar(
            select(AuditEvent).where(
                AuditEvent.action == "enrollment.attempt.exceptional_approved",
                AuditEvent.entity_id == attempt_id,
            )
        )
        assert audit is not None
        assert audit.after_json is not None
        assert '"deadline_override": true' in audit.after_json
        assert '"additional_call_eligible_at": null' in audit.after_json
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditEvent)
                .where(
                    AuditEvent.action == "term_enrolment.reactivated_on_exceptional_approval",
                    AuditEvent.entity_id == enrolment_id,
                )
            )
            == 1
        )
    assert hook_calls == [attempt_id]


def test_phase4_hooks_closure_additional_opportunity_and_exception_outcome(
    database: Database,
) -> None:
    world = create_world(database, prefix="P32D", students=2)
    with database.write_session() as session:
        attempt, enrolment = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            status=ThesisAttemptStatus.APPROVED_FOR_DEFENCE,
            external_reference="P32D-ORD",
        )
        attempt_id = attempt.id
        enrolment_id = enrolment.id
        attended, _ = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[1],
            student_id=world.student_ids[1],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            status=ThesisAttemptStatus.APPROVED_FOR_DEFENCE,
            external_reference="P32D-ORD-2",
        )
        attended_id = attended.id

    at = utc_now()
    with database.write_session() as session:
        defended = mark_defended(session, attempt_id, at=at)
        assert defended.status == ThesisAttemptStatus.DEFENDED.value
        assert defended.defended_at is not None
        closed = close_after_result(
            session,
            attempt_id,
            at=at + timedelta(hours=2),
            reason="Defence window closed.",
        )
        assert closed.status == ThesisAttemptStatus.CLOSED.value
        assert closed.closed_at is not None
        assert closed.close_reason == "Defence window closed."
        enrolment = session.get(TermEnrolment, enrolment_id)
        assert enrolment is not None
        # The term still has an active additional-call opportunity.
        assert enrolment.status == TermEnrolmentStatus.ACTIVE.value
        with pytest.raises(LifecycleError) as invalid:
            mark_defended(session, attempt_id, at=at)
        assert invalid.value.code == "ATTEMPT_TRANSITION_INVALID"

    # Same hook closes the enrolment when no additional opportunity remains.
    with database.write_session() as session:
        call = session.get(DefenceCall, world.additional_call_id)
        assert call is not None
        call.status = "DISABLED"
        session.flush()
        close_after_result(
            session,
            attended_id,
            at=at + timedelta(hours=3),
            reason="Defence window closed.",
        )
        attended = session.get(ThesisAttempt, attended_id)
        assert attended is not None
        enrolment = session.get(TermEnrolment, attended.term_enrolment_id)
        assert enrolment is not None
        assert enrolment.status == TermEnrolmentStatus.CLOSED.value
        assert enrolment.terminal_reason == "Defence window closed."

    from tests.support import create_account

    actor_user_id = create_account(
        database,
        email="p32.actor@example.com",
        password="P32-Actor-2026!Aa",
        roles=(Role.CLERK_ADMIN,),
    )
    with database.write_session() as session:
        outcome = record_administrative_exception(
            session,
            attempt_id,
            at=at,
            reason="Administrative resolution by Academic Administration.",
            actor_user_id=actor_user_id,
            request_id="req-admin",
        )
        assert outcome.status == ThesisTermOutcomeStatus.ADMINISTRATIVE_EXCEPTION.value
        assert outcome.actor_user_id == actor_user_id
        assert outcome.decided_at is not None
        outcome.status = ThesisTermOutcomeStatus.EVALUATED.value
        session.flush()
        with pytest.raises(LifecycleError) as evaluated:
            record_administrative_exception(
                session,
                attempt_id,
                at=at,
                reason="Cannot overwrite evaluated.",
                actor_user_id=actor_user_id,
            )
        assert evaluated.value.code == "ATTEMPT_TRANSITION_INVALID"


def test_optimistic_conflict_raises_stale_attempt(database: Database) -> None:
    world = create_world(database, prefix="P32E")
    with database.write_session() as session:
        attempt, _ = add_attempt(
            session,
            world,
            thesis_id=world.thesis_ids[0],
            student_id=world.student_ids[0],
            term_id=world.term1_id,
            call_id=world.ordinary_call_id,
            status=ThesisAttemptStatus.UNDER_REVIEW,
            external_reference="P32E-ORD",
        )
        attempt_id = attempt.id
        version = attempt.version
    with pytest.raises(LifecycleError) as stale, database.write_session() as session:
        attempt = session.get(ThesisAttempt, attempt_id)
        assert attempt is not None
        session.execute(
            update(ThesisAttempt)
            .where(ThesisAttempt.id == attempt_id)
            .values(version=version + 1, status=ThesisAttemptStatus.UNDER_REVIEW.value)
            .execution_options(synchronize_session=False)
        )
        approve_normal(session, attempt.id, at=utc_now())
    assert stale.value.code == "STALE_ATTEMPT"
    assert context().request_id == "p31-req"
