"""Scenario-level tests for the P2.9 human fixture catalogue."""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

import pytest

from backend.cli.fixtures.context import build_context
from backend.cli.fixtures.scenarios import apply_scenario
from backend.cli.fixtures.verify import run_checks
from backend.cli.fixtures.workflows import SCENARIO_REGISTRY
from backend.config import Settings
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.scheduling.schemas import SchedulingRunConfirm
from backend.platform.db import Database
from backend.platform.errors import ProblemException


def _freeze_fixture_clock(monkeypatch: pytest.MonkeyPatch, anchor: date) -> datetime:
    fixed_now = datetime.combine(anchor, time(12, 0), tzinfo=UTC)
    from backend.modules.committees import service as committee_service
    from backend.modules.scheduling.service import SchedulingService

    monkeypatch.setattr(committee_service, "utc_now", lambda: fixed_now)
    monkeypatch.setattr(SchedulingService, "_now", lambda _self: fixed_now)
    monkeypatch.setattr(
        "backend.modules.scheduling.execution.utc_now",
        lambda: fixed_now,
    )
    return fixed_now


@pytest.mark.parametrize("name", sorted(SCENARIO_REGISTRY))
def test_scenario_applies_and_reapplies(
    name: str,
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    anchor = date.today() if name.startswith("issue-window") else date(2026, 11, 21)
    fixed_now = _freeze_fixture_clock(monkeypatch, anchor)
    if name == "eligibility-review":
        from backend.modules.enrolment import service as enrolment_service

        monkeypatch.setattr(enrolment_service, "utc_now", lambda: fixed_now)
    context = build_context(
        database,
        app_settings,
        actor_login="admin",
        anchor=anchor,
    )
    ids = apply_scenario(context, name)
    assert ids["scenario"] == name

    results = run_checks(context)
    failed = [result for result in results if not result.ok]
    assert not failed, failed

    again = apply_scenario(context, name)
    assert again["scenario"] == name
    for key, value in ids.items():
        if key == "audit_actions":
            continue
        assert again[key] == value


def test_clerk_review_individual_confirmation(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    from backend.cli.fixtures.workflows import (
        appointment_for_attempt,
        attempt_for,
        confirm_appointment,
    )
    from backend.modules.theses.models import Thesis

    _freeze_fixture_clock(monkeypatch, date(2026, 11, 21))
    context = build_context(
        database,
        app_settings,
        actor_login="admin",
        anchor=date(2026, 11, 21),
    )
    ids = apply_scenario(context, "clerk-review")
    with database.read_session() as session:
        thesis = session.get(Thesis, ids["thesis"])
        assert thesis is not None
    attempt = attempt_for(context, thesis.id)
    assert attempt is not None
    appointment = appointment_for_attempt(context, attempt.id)
    assert appointment is not None and appointment.state == "PROVISIONAL"

    confirmed = confirm_appointment(context, appointment.id, actor_login="clerk")
    assert confirmed.state == "CONFIRMED"
    assert confirmed.pinned is True


def test_clerk_review_bulk_confirmation_gating(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    from sqlalchemy import select

    from backend.cli.fixtures.context import actor_for

    _freeze_fixture_clock(monkeypatch, date(2026, 11, 21))
    context = build_context(
        database,
        app_settings,
        actor_login="admin",
        anchor=date(2026, 11, 21),
    )
    apply_scenario(context, "clerk-review")
    with database.read_session() as session:
        run = session.scalar(
            select(SchedulingRun)
            .where(SchedulingRun.status == "COMPLETED")
            .order_by(SchedulingRun.created_at.desc())
            .limit(1)
        )
    assert run is not None

    with pytest.raises(ProblemException) as denied:
        context.scheduling.confirm_run(
            actor_for(context, "clerk"),
            run.id,
            SchedulingRunConfirm(version=run.version),
            context.request,
        )
    assert denied.value.status_code == 403

    context.scheduling.confirm_run(
        actor_for(context, "clerkadmin"),
        run.id,
        SchedulingRunConfirm(version=run.version),
        context.request,
    )
    with database.read_session() as session:
        appointment = session.scalar(
            select(DefenceAppointment).where(DefenceAppointment.run_id == run.id)
        )
    assert appointment is not None
    assert appointment.state == "CONFIRMED"


def test_clerk_review_provisional_move(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    from backend.cli.fixtures.workflows import (
        appointment_for_attempt,
        move_appointment,
        slot_for,
    )

    _freeze_fixture_clock(monkeypatch, date(2026, 11, 21))
    context = build_context(
        database,
        app_settings,
        actor_login="admin",
        anchor=date(2026, 11, 21),
    )
    ids = apply_scenario(context, "clerk-review")
    appointment = appointment_for_attempt(context, ids["attempt"])
    assert appointment is not None
    target = slot_for(
        context,
        call_code="HV-ORD",
        day=date(2026, 11, 21) + timedelta(days=33),
        start_time=time(9, 0),
    )
    moved = move_appointment(
        context,
        appointment.id,
        slot_id=target.id,
        reason="Move the provisional appointment.",
        actor_login="clerk",
    )
    assert moved.state == "PROVISIONAL"
    assert moved.slot_id == target.id
    with database.read_session() as session:
        old = session.get(DefenceAppointment, appointment.id)
    assert old is not None and old.state == "SUPERSEDED"


def test_fixture_context_registers_csv_handlers() -> None:
    from backend.cli.fixtures import context as fixture_context  # noqa: F401
    from backend.modules.registrar.import_service import _APPLY_HANDLERS

    assert {
        "eligibility-v2",
        "enrolment-v1",
        "student-onboarding-v1",
        "teacher-onboarding-v1",
    }.issubset(_APPLY_HANDLERS)


def test_cli_accepts_every_scenario() -> None:
    from backend.cli.fixtures.cli import build_parser

    parser = build_parser()
    for name in ("ordinary-single", *sorted(SCENARIO_REGISTRY)):
        args = parser.parse_args(["apply", "--scenario", name])
        assert args.scenario == name


def test_phase1_fixture_then_ordinary_single_reconciles_profiles(
    database: Database,
    app_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from sqlalchemy import select

    from backend.cli.human_verification import apply_fixture
    from backend.modules.people.models import Person, Student, Teacher

    _freeze_fixture_clock(monkeypatch, date(2026, 11, 21))
    apply_fixture(database)
    context = build_context(
        database,
        app_settings,
        actor_login="admin",
        anchor=date(2026, 11, 21),
    )
    ids = apply_scenario(context, "ordinary-single")
    assert ids["appointment"]

    with database.read_session() as session:
        for number in range(1, 5):
            student = session.scalar(
                select(Student)
                .join(Person, Person.id == Student.person_id)
                .where(Person.email == f"stud{number}@example.com")
            )
            assert student is not None
            assert student.registrar_user_id == f"HV-REG-STUD{number}"
        teacher2 = session.scalar(
            select(Teacher)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == "teacher2@example.com")
        )
        vice = session.scalar(
            select(Teacher)
            .join(Person, Person.id == Teacher.person_id)
            .where(Person.email == "vice@example.com")
        )
        assert teacher2 is not None and teacher2.full_time is False
        assert vice is not None and vice.full_time is False

    results = run_checks(context)
    assert all(result.ok for result in results), [result for result in results if not result.ok]
