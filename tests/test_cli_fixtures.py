"""Tests for the P2.9 human fixture levels."""

from __future__ import annotations

from datetime import UTC, date, datetime, time

import pytest
from sqlalchemy import func, select

from backend.cli.fixtures.context import FixtureError, build_context
from backend.cli.fixtures.levels import apply_levels
from backend.cli.fixtures.scenarios import apply_scenario
from backend.cli.fixtures.specs import PERSONAS
from backend.cli.fixtures.verify import run_checks
from backend.config import Settings
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.models import User
from backend.modules.people.models import Person
from backend.modules.reference.models import DefenceSlot, Degree, Room, RoomBlackout
from backend.modules.scheduling.models import DefenceAppointment
from backend.platform.db import Database


def _external_free_personas() -> int:
    return sum(1 for persona in PERSONAS if persona.external_organisation is None)


def _freeze_fixture_clock(monkeypatch: pytest.MonkeyPatch, anchor: date) -> None:
    fixed_now = datetime.combine(anchor, time(12, 0), tzinfo=UTC)
    from backend.modules.committees import service as committee_service
    from backend.modules.scheduling.service import SchedulingService

    monkeypatch.setattr(committee_service, "utc_now", lambda: fixed_now)
    monkeypatch.setattr(SchedulingService, "_now", lambda _self: fixed_now)
    monkeypatch.setattr(
        "backend.modules.scheduling.execution.utc_now",
        lambda: fixed_now,
    )


def test_levels_zero_to_two_apply_and_verify(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
) -> None:
    del superuser_client
    context = build_context(
        database,
        app_settings,
        actor_login="admin",
        anchor=date(2026, 11, 21),
    )
    ids = apply_levels(context, 2)
    assert "degree.GINF" in ids
    assert "call.HV-ORD" in ids
    assert "room.HV-R1" in ids

    with database.read_session() as session:
        assert session.scalar(select(func.count()).select_from(User)) == _external_free_personas()
        assert session.scalar(select(func.count()).select_from(Person)) == len(PERSONAS)
        assert session.scalar(select(func.count()).select_from(Degree)) == 3
        assert session.scalar(select(func.count()).select_from(Room)) == 3
        assert session.scalar(select(func.count()).select_from(DefenceSlot)) == 21
        assert session.scalar(select(func.count()).select_from(RoomBlackout)) == 1

    results = run_checks(context)
    failed = [result for result in results if not result.ok]
    assert not failed, failed


def test_levels_are_idempotent(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
) -> None:
    del superuser_client
    context = build_context(
        database,
        app_settings,
        actor_login="admin",
        anchor=date(2026, 11, 21),
    )
    apply_levels(context, 2)
    with database.read_session() as session:
        before = (
            session.scalar(select(func.count()).select_from(User)),
            session.scalar(select(func.count()).select_from(Person)),
            session.scalar(select(func.count()).select_from(Degree)),
            session.scalar(select(func.count()).select_from(Room)),
            session.scalar(select(func.count()).select_from(DefenceSlot)),
            session.scalar(select(func.count()).select_from(RoomBlackout)),
        )
    apply_levels(context, 2)
    with database.read_session() as session:
        after = (
            session.scalar(select(func.count()).select_from(User)),
            session.scalar(select(func.count()).select_from(Person)),
            session.scalar(select(func.count()).select_from(Degree)),
            session.scalar(select(func.count()).select_from(Room)),
            session.scalar(select(func.count()).select_from(DefenceSlot)),
            session.scalar(select(func.count()).select_from(RoomBlackout)),
        )
    assert after == before


def test_fixture_guard_rejects_production() -> None:
    from backend.cli.fixtures.cli import _guard

    with pytest.raises(FixtureError, match="restricted to development and test"):
        _guard(Settings.model_construct(environment="production"))


def test_cli_apply_status_verify(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
) -> None:
    del database, superuser_client
    from backend.cli.fixtures import cli as fixture_cli

    _freeze_fixture_clock(monkeypatch, date(2026, 11, 21))
    monkeypatch.setattr(fixture_cli, "settings", app_settings)
    assert fixture_cli.main(["apply", "--level", "2", "--anchor", "2026-11-21"]) == 0
    assert (
        fixture_cli.main(["apply", "--scenario", "ordinary-single", "--anchor", "2026-11-21"]) == 0
    )
    assert fixture_cli.main(["status", "--anchor", "2026-11-21"]) == 0
    assert fixture_cli.main(["verify", "--anchor", "2026-11-21"]) == 0
    assert fixture_cli.main(["accounts"]) == 0
    output = capsys.readouterr().out
    assert "Catalogue checks" in output
    assert "Shared password" in output


def test_ordinary_single_scenario_reaches_confirmed_appointment(
    database: Database,
    app_settings: Settings,
    superuser_client: tuple[object, dict[str, str], str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    del superuser_client
    from backend.cli.fixtures.context import build_context

    _freeze_fixture_clock(monkeypatch, date(2026, 11, 21))
    context = build_context(
        database,
        app_settings,
        actor_login="admin",
        anchor=date(2026, 11, 21),
    )
    ids = apply_scenario(context, "ordinary-single")
    assert ids["scenario"] == "ordinary-single"
    assert ids["appointment"]

    with database.read_session() as session:
        attempt = session.get(ThesisAttempt, ids["attempt"])
        appointment = session.get(DefenceAppointment, ids["appointment"])
        assert attempt is not None
        assert attempt.status == "ENROLLED"
        assert appointment is not None
        assert appointment.state == "CONFIRMED"
        assert appointment.pinned is True
        assert appointment.confirmed_at is not None

    results = run_checks(context)
    assert all(result.ok for result in results), [result for result in results if not result.ok]

    again = apply_scenario(context, "ordinary-single")
    assert again == ids
