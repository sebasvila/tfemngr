"""Read-only checks for the human fixture data catalogue."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import func, select

from backend.cli.fixtures.context import FixtureContext
from backend.cli.fixtures.manifest import load_manifest
from backend.cli.fixtures.scenarios import ORDINARY_TITLE
from backend.cli.fixtures.specs import (
    AREAS,
    BLACKOUT,
    DEGREES,
    MFA_LOGINS,
    PASSWORD,
    PERSONAS,
    ROOMS,
)
from backend.modules.committees.models import Committee
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity import repository as identity_repository
from backend.modules.identity.models import User
from backend.modules.identity.passwords import verify_password
from backend.modules.identity.roles import Role
from backend.modules.people.models import Person
from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    DefenceSlot,
    DefenceSlotPattern,
    Degree,
    KnowledgeArea,
    Room,
    RoomBlackout,
    Term,
)
from backend.modules.scheduling.models import DefenceAppointment
from backend.modules.theses.models import Thesis


@dataclass(frozen=True)
class CheckResult:
    name: str
    ok: bool
    detail: str


def _result(name: str, ok: bool, detail: str = "") -> CheckResult:
    return CheckResult(name=name, ok=ok, detail=detail)


def _check_identity(context: FixtureContext) -> list[CheckResult]:
    results: list[CheckResult] = []
    emails = [persona.email for persona in PERSONAS]
    with context.database.read_session() as session:
        users = list(
            session.scalars(
                select(User)
                .join(Person, Person.id == User.person_id)
                .where(Person.email.in_(emails))
            ).all()
        )
        expected_accounts = sum(1 for persona in PERSONAS if persona.external_organisation is None)
        results.append(
            _result(
                "L0 accounts",
                len(users) == expected_accounts,
                f"{len(users)}/{expected_accounts}",
            )
        )
        by_login = {user.login_id: user for user in users}
        for persona in PERSONAS:
            user = by_login.get(persona.login_id)
            if persona.external_organisation is not None:
                person = session.scalar(select(Person).where(Person.email == persona.email))
                results.append(
                    _result(
                        f"L0 external {persona.login_id}",
                        person is not None and person.external_person is not None,
                    )
                )
                continue
            results.append(_result(f"L0 account {persona.login_id}", user is not None))
            if user is None:
                continue
            results.append(
                _result(
                    f"L0 password {persona.login_id}",
                    verify_password(PASSWORD, user.password_hash),
                )
            )
            results.append(
                _result(
                    f"L0 MFA {persona.login_id}",
                    user.mfa_enabled == (persona.login_id in MFA_LOGINS),
                )
            )
        for login, role in (
            ("admin", Role.SUPERUSER),
            ("clerkadmin", Role.CLERK_ADMIN),
            ("vice", Role.VICEDEAN),
            ("coord", Role.DEGREE_COORDINATOR),
        ):
            user = by_login.get(login)
            roles = identity_repository.roles_for_user(session, user.id) if user else set()
            results.append(_result(f"L0 role {login}:{role.value}", role in roles))
        coord = by_login.get("coord")
        if coord is not None:
            scopes = identity_repository.scopes_for_user(session, coord.id)
            results.append(
                _result(
                    "L0 scope coord:GINF",
                    bool(scopes.get(Role.DEGREE_COORDINATOR)),
                )
            )
    return results


def _check_reference(context: FixtureContext) -> list[CheckResult]:
    results: list[CheckResult] = []
    with context.database.read_session() as session:
        year = session.scalar(select(AcademicYear).where(AcademicYear.code == "HV-2026-2027"))
        results.append(_result("L1 academic year", year is not None))
        if year is not None:
            for code in ("HV-T0", "HV-T1", "HV-T2"):
                term = session.scalar(
                    select(Term).where(Term.academic_year_id == year.id, Term.code == code)
                )
                results.append(_result(f"L1 term {code}", term is not None))
        for code in ("HV-ORD", "HV-ADD"):
            call = (
                session.scalar(
                    select(DefenceCall)
                    .join(Term, Term.id == DefenceCall.term_id)
                    .where(
                        Term.academic_year_id == year.id,
                        DefenceCall.code == code,
                    )
                )
                if year is not None
                else None
            )
            results.append(_result(f"L1 call {code}", call is not None))
        for degree_spec in DEGREES:
            degree = session.scalar(select(Degree).where(Degree.code == degree_spec.code))
            results.append(_result(f"L1 degree {degree_spec.code}", degree is not None))
        for area_spec in AREAS:
            area = session.scalar(select(KnowledgeArea).where(KnowledgeArea.code == area_spec.code))
            results.append(_result(f"L1 area {area_spec.code}", area is not None))
    return results


def _check_resources(context: FixtureContext) -> list[CheckResult]:
    results: list[CheckResult] = []
    with context.database.read_session() as session:
        for spec in ROOMS:
            room = session.scalar(select(Room).where(Room.code == spec.code))
            results.append(
                _result(
                    f"L2 room {spec.code}",
                    room is not None
                    and room.concurrent_defences == spec.concurrent_defences
                    and room.status == spec.status.value,
                )
            )
        ordinary = session.scalar(
            select(DefenceSlotPattern)
            .join(DefenceCall, DefenceCall.id == DefenceSlotPattern.call_id)
            .where(DefenceCall.code == "HV-ORD")
        )
        additional = session.scalar(
            select(DefenceSlotPattern)
            .join(DefenceCall, DefenceCall.id == DefenceSlotPattern.call_id)
            .where(DefenceCall.code == "HV-ADD")
        )
        results.append(_result("L2 ordinary pattern", ordinary is not None))
        results.append(_result("L2 additional pattern", additional is not None))
        for call_code, expected in (("HV-ORD", 12), ("HV-ADD", 9)):
            call = session.scalar(select(DefenceCall).where(DefenceCall.code == call_code))
            count = (
                session.scalar(
                    select(func.count())
                    .select_from(DefenceSlot)
                    .where(DefenceSlot.call_id == call.id)
                )
                if call is not None
                else 0
            )
            results.append(
                _result(f"L2 slots {call_code}", int(count or 0) == expected, f"{count}/{expected}")
            )
        blackout_count = session.scalar(
            select(func.count())
            .select_from(RoomBlackout)
            .where(RoomBlackout.reason == BLACKOUT.reason)
        )
        results.append(_result("L2 blackout", int(blackout_count or 0) >= 1))
    return results


def _check_ordinary_single(context: FixtureContext) -> list[CheckResult]:
    with context.database.read_session() as session:
        thesis = session.scalar(select(Thesis).where(Thesis.title == ORDINARY_TITLE))
        if thesis is None:
            return []
        attempt = session.scalar(select(ThesisAttempt).where(ThesisAttempt.thesis_id == thesis.id))
        committee = (
            session.scalar(select(Committee).where(Committee.attempt_id == attempt.id))
            if attempt is not None
            else None
        )
        appointment = (
            session.scalar(
                select(DefenceAppointment).where(DefenceAppointment.attempt_id == attempt.id)
            )
            if attempt is not None
            else None
        )
    return [
        _result("ordinary-single attempt", attempt is not None and attempt.status == "ENROLLED"),
        _result("ordinary-single committee", committee is not None),
        _result(
            "ordinary-single appointment",
            appointment is not None
            and appointment.state == "CONFIRMED"
            and appointment.pinned is True,
        ),
    ]


def run_checks(context: FixtureContext) -> list[CheckResult]:
    return [
        *_check_identity(context),
        *_check_reference(context),
        *_check_resources(context),
        *_check_ordinary_single(context),
    ]


def status_lines(context: FixtureContext) -> list[str]:
    manifest = load_manifest(context.settings)
    results = run_checks(context)
    passed = sum(1 for result in results if result.ok)
    lines = [
        f"Fixture anchor: {context.anchor.isoformat()}",
        f"Manifest levels: {', '.join(str(level) for level in manifest.levels) or 'none'}",
        f"Catalogue checks: {passed}/{len(results)} passing",
    ]
    if manifest.ids:
        lines.append("Manifest IDs:")
        lines.extend(f"  {key}: {value}" for key, value in sorted(manifest.ids.items()))
    for result in results:
        if not result.ok:
            lines.append(f"  FAIL {result.name} {result.detail}")
    return lines
