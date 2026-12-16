"""Application services for academic reference data."""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.committees.policy import (
    COMMITTEE_ISSUE_CUTOFF_WEEKS_DEFAULT,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.reference import repository
from backend.modules.reference.models import (
    AcademicYear,
    DefenceCall,
    DefenceSlot,
    DefenceSlotPattern,
    Degree,
    DoubleDegreeBase,
    KnowledgeArea,
    Room,
    RoomBlackout,
    Term,
)
from backend.modules.reference.schemas import (
    AcademicYearCreate,
    AcademicYearList,
    AcademicYearRead,
    DefenceCallCreate,
    DefenceCallList,
    DefenceCallRead,
    DefenceSlotList,
    DefenceSlotPatternCreate,
    DefenceSlotPatternList,
    DefenceSlotPatternRead,
    DefenceSlotRead,
    DegreeBaseRead,
    DegreeCreate,
    DegreeList,
    DegreeRead,
    KnowledgeAreaCreate,
    KnowledgeAreaList,
    KnowledgeAreaRead,
    RoomBlackoutCreate,
    RoomBlackoutCreateResult,
    RoomBlackoutList,
    RoomBlackoutRead,
    RoomCreate,
    RoomList,
    RoomRead,
    TermCreate,
    TermList,
    TermRead,
)
from backend.modules.scheduling.models import DefenceAppointment, SchedulingRun
from backend.modules.topics.disable import apply_degree_disable
from backend.platform.db import Database
from backend.platform.errors import ErrorCode, ProblemException
from backend.platform.problems import (
    conflict as _conflict,
)
from backend.platform.problems import (
    forbidden as _forbidden,
)
from backend.platform.problems import (
    not_found as _not_found,
)
from backend.platform.problems import (
    problem as _problem,
)
from backend.platform.problems import (
    stale as _stale,
)
from backend.platform.problems import (
    validation,
)
from backend.shared.domain import (
    DefenceAppointmentState,
    DefenceCallKind,
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    RoomBlackoutScope,
    SchedulingRunStatus,
)
from backend.shared.time import as_utc, utc_now


def _validation(field: str, message: str) -> ProblemException:
    return validation(
        field,
        message,
        detail="One or more reference-data fields are invalid.",
    )


def _has_call_appointments(session: Session, call_id: str) -> bool:
    return bool(
        session.scalar(
            select(func.count())
            .select_from(DefenceAppointment)
            .where(DefenceAppointment.call_id == call_id)
        )
    )


def _has_active_run(session: Session, call_id: str) -> bool:
    return (
        session.scalar(
            select(SchedulingRun.id)
            .where(
                SchedulingRun.call_id == call_id,
                SchedulingRun.status.in_(
                    (
                        SchedulingRunStatus.PENDING.value,
                        SchedulingRunStatus.RUNNING.value,
                    )
                ),
            )
            .limit(1)
        )
        is not None
    )


def _has_confirmed_call_appointment(session: Session, call_id: str) -> bool:
    return (
        session.scalar(
            select(DefenceAppointment.id)
            .where(
                DefenceAppointment.call_id == call_id,
                DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
            )
            .limit(1)
        )
        is not None
    )


def _confirmed_slot_counts_for_room(
    session: Session,
    room_id: str,
) -> dict[tuple[date, time, time], int]:
    rows = session.execute(
        select(
            DefenceSlot.slot_date,
            DefenceSlot.start_time,
            DefenceSlot.end_time,
            func.count(),
        )
        .join(DefenceAppointment, DefenceAppointment.slot_id == DefenceSlot.id)
        .where(
            DefenceAppointment.room_id == room_id,
            DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
        )
        .group_by(DefenceSlot.slot_date, DefenceSlot.start_time, DefenceSlot.end_time)
    ).all()
    return {
        (slot_date, start_time, end_time): int(count)
        for slot_date, start_time, end_time, count in rows
    }


def _has_confirmed_appointment(
    session: Session,
    *,
    room_id: str,
    slot_id: str,
) -> bool:
    return (
        session.scalar(
            select(DefenceAppointment.id)
            .where(
                DefenceAppointment.room_id == room_id,
                DefenceAppointment.slot_id == slot_id,
                DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
            )
            .limit(1)
        )
        is not None
    )


def _clean_text(value: str, field: str = "name") -> str:
    cleaned = " ".join(value.split())
    if not cleaned:
        raise _validation(field, "This field is required.")
    return cleaned


def _clean_code(value: str) -> str:
    cleaned = value.strip().upper()
    if not cleaned:
        raise _validation("code", "This field is required.")
    return cleaned


def _require_change(changes: dict[str, Any], name: str) -> None:
    if name in changes and changes[name] is None:
        raise _validation(name, "This field is required and cannot be cleared.")


def _clean_optional(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    return cleaned or None


def _status_value(value: RecordStatus | str) -> str:
    return RecordStatus(value).value


def _as_date(value: date | datetime) -> date:
    return value.date() if isinstance(value, datetime) else value


def _academic_year_read(value: AcademicYear) -> AcademicYearRead:
    return AcademicYearRead(
        id=value.id,
        code=value.code,
        name=value.name,
        starts_on=value.starts_on,
        ends_on=value.ends_on,
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _term_read(value: Term) -> TermRead:
    return TermRead(
        id=value.id,
        academic_year_id=value.academic_year_id,
        code=value.code,
        name=value.name,
        sequence=value.sequence,
        starts_on=value.starts_on,
        ends_on=value.ends_on,
        inscription_deadline=as_utc(value.inscription_deadline),
        enrolment_opens_at=as_utc(value.enrolment_opens_at),
        enrolment_closes_at=as_utc(value.enrolment_closes_at),
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _degree_read(session: Session, value: Degree) -> DegreeRead:
    kind = DegreeKind(value.kind)
    base_rows = (
        repository.base_degrees_for_double_degree(session, value.id)
        if kind is DegreeKind.DOUBLE
        else []
    )
    if kind is DegreeKind.DOUBLE:
        if any(row.tfe_credits is None for row in base_rows):
            computed_credits = None
        else:
            computed_credits = sum(row.tfe_credits or 0 for row in base_rows)
    else:
        computed_credits = value.tfe_credits
    return DegreeRead(
        id=value.id,
        code=value.code,
        name=value.name,
        level=DegreeLevel(value.level),
        kind=kind,
        tfe_credits=computed_credits,
        base_degrees=[
            DegreeBaseRead(
                id=row.id,
                code=row.code,
                name=row.name,
                level=DegreeLevel(row.level),
                tfe_credits=row.tfe_credits,
            )
            for row in base_rows
        ],
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _validate_degree_create(
    session: Session,
    payload: DegreeCreate,
) -> tuple[DegreeKind, int | None, list[Degree]]:
    kind = payload.kind
    base_ids = payload.base_degree_ids

    if kind is DegreeKind.SINGLE:
        if payload.base_degree_ids:
            raise _validation("base_degree_ids", "Single degrees cannot have base degrees.")
        if payload.tfe_credits is None:
            raise _validation("tfe_credits", "TFE credits are required for a single degree.")
        return kind, payload.tfe_credits, []

    if payload.tfe_credits is not None:
        raise _validation(
            "tfe_credits",
            "Double-degree credits are computed from the base degrees.",
        )
    if len(base_ids) != 2 or len(set(base_ids)) != 2:
        raise _validation(
            "base_degree_ids",
            "A double degree requires exactly two distinct base degrees.",
        )

    bases: list[Degree] = []
    for base_id in base_ids:
        base = repository.get_degree(session, base_id)
        if base is None:
            raise _validation("base_degree_ids", "One or more base degrees do not exist.")
        if base.status != RecordStatus.ACTIVE.value:
            raise _validation("base_degree_ids", "Base degrees must be active.")
        if base.kind != DegreeKind.SINGLE.value:
            raise _validation("base_degree_ids", "Base degrees must be single degrees.")
        if base.level != payload.level.value:
            raise _validation("level", "The double-degree level must match its base degrees.")
        if base.tfe_credits is None:
            raise _validation(
                "base_degree_ids",
                "Base degrees must have TFE credits before they can form a double degree.",
            )
        bases.append(base)

    return kind, None, bases


def _knowledge_area_read(value: KnowledgeArea) -> KnowledgeAreaRead:
    return KnowledgeAreaRead(
        id=value.id,
        code=value.code,
        name=value.name,
        description=value.description,
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _defence_call_read(value: DefenceCall) -> DefenceCallRead:
    return DefenceCallRead(
        id=value.id,
        term_id=value.term_id,
        code=value.code,
        name=value.name,
        kind=DefenceCallKind(value.kind),
        submission_deadline=as_utc(value.submission_deadline),
        enrolment_opens_at=as_utc(value.enrolment_opens_at),
        enrolment_closes_at=as_utc(value.enrolment_closes_at),
        defence_starts_on=value.defence_starts_on,
        defence_ends_on=value.defence_ends_on,
        consecutive_service_limit=value.consecutive_service_limit,
        max_simultaneous_defences=value.max_simultaneous_defences,
        solver_time_limit_seconds=value.solver_time_limit_seconds,
        issue_cutoff_weeks=value.issue_cutoff_weeks,
        issue_cutoff_date=(value.defence_starts_on - timedelta(weeks=value.issue_cutoff_weeks)),
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _room_read(value: Room) -> RoomRead:
    return RoomRead(
        id=value.id,
        code=value.code,
        name=value.name,
        concurrent_defences=value.concurrent_defences,
        status=RecordStatus(value.status),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _room_snapshot(value: Room) -> dict[str, Any]:
    return {
        "code": value.code,
        "name": value.name,
        "concurrent_defences": value.concurrent_defences,
        "status": value.status,
        "version": value.version,
    }


def _excluded_dates(value: DefenceSlotPattern) -> list[date]:
    try:
        raw = json.loads(value.excluded_dates_json)
    except (TypeError, ValueError):
        return []
    return [date.fromisoformat(item) for item in raw if isinstance(item, str)]


def _slot_pattern_snapshot(value: DefenceSlotPattern) -> dict[str, Any]:
    return {
        "call_id": value.call_id,
        "start_time": value.start_time.isoformat(),
        "end_time": value.end_time.isoformat(),
        "slot_size_minutes": value.slot_size_minutes,
        "excluded_dates": [item.isoformat() for item in _excluded_dates(value)],
        "version": value.version,
    }


def _slot_pattern_read(value: DefenceSlotPattern) -> DefenceSlotPatternRead:
    return DefenceSlotPatternRead(
        id=value.id,
        call_id=value.call_id,
        start_time=value.start_time,
        end_time=value.end_time,
        slot_size_minutes=value.slot_size_minutes,
        excluded_dates=_excluded_dates(value),
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


def _slot_read(value: DefenceSlot) -> DefenceSlotRead:
    return DefenceSlotRead(
        id=value.id,
        call_id=value.call_id,
        pattern_id=value.pattern_id,
        slot_date=value.slot_date,
        start_time=value.start_time,
        end_time=value.end_time,
        created_at=value.created_at,
    )


def _blackout_read(value: RoomBlackout, slot: DefenceSlot) -> RoomBlackoutRead:
    return RoomBlackoutRead(
        id=value.id,
        room_id=value.room_id,
        call_id=value.call_id,
        slot_id=value.slot_id,
        slot_date=slot.slot_date,
        start_time=slot.start_time,
        end_time=slot.end_time,
        reason=value.reason,
        created_at=value.created_at,
    )


def _blackout_snapshot(value: RoomBlackout, slot: DefenceSlot) -> dict[str, Any]:
    return {
        "room_id": value.room_id,
        "call_id": value.call_id,
        "slot_id": value.slot_id,
        "slot_date": slot.slot_date.isoformat(),
        "start_time": slot.start_time.isoformat(),
        "end_time": slot.end_time.isoformat(),
        "reason": value.reason,
    }


def _year_snapshot(value: AcademicYear) -> dict[str, Any]:
    return {
        "code": value.code,
        "name": value.name,
        "starts_on": value.starts_on.isoformat(),
        "ends_on": value.ends_on.isoformat(),
        "status": value.status,
        "version": value.version,
    }


def _term_snapshot(value: Term) -> dict[str, Any]:
    return {
        "academic_year_id": value.academic_year_id,
        "code": value.code,
        "name": value.name,
        "sequence": value.sequence,
        "starts_on": value.starts_on.isoformat(),
        "ends_on": value.ends_on.isoformat(),
        "inscription_deadline": as_utc(value.inscription_deadline).isoformat(),
        "enrolment_opens_at": as_utc(value.enrolment_opens_at).isoformat(),
        "enrolment_closes_at": as_utc(value.enrolment_closes_at).isoformat(),
        "status": value.status,
        "version": value.version,
    }


def _degree_snapshot(value: Degree) -> dict[str, Any]:
    return {
        "code": value.code,
        "name": value.name,
        "level": value.level,
        "kind": value.kind,
        "tfe_credits": value.tfe_credits,
        "status": value.status,
        "version": value.version,
    }


def _knowledge_area_snapshot(value: KnowledgeArea) -> dict[str, Any]:
    return {
        "code": value.code,
        "name": value.name,
        "description": value.description,
        "status": value.status,
        "version": value.version,
    }


def _defence_call_snapshot(value: DefenceCall) -> dict[str, Any]:
    return {
        "term_id": value.term_id,
        "code": value.code,
        "name": value.name,
        "kind": value.kind,
        "submission_deadline": as_utc(value.submission_deadline).isoformat(),
        "enrolment_opens_at": as_utc(value.enrolment_opens_at).isoformat(),
        "enrolment_closes_at": as_utc(value.enrolment_closes_at).isoformat(),
        "defence_starts_on": value.defence_starts_on.isoformat(),
        "defence_ends_on": value.defence_ends_on.isoformat(),
        "consecutive_service_limit": value.consecutive_service_limit,
        "max_simultaneous_defences": value.max_simultaneous_defences,
        "solver_time_limit_seconds": value.solver_time_limit_seconds,
        "issue_cutoff_weeks": value.issue_cutoff_weeks,
        "status": value.status,
        "version": value.version,
    }


def _validate_academic_year_dates(*, starts_on: date, ends_on: date) -> None:
    if starts_on >= ends_on:
        raise _validation("ends_on", "The end date must be after the start date.")


def _validate_term_dates(
    *,
    academic_year: AcademicYear,
    starts_on: date,
    ends_on: date,
    inscription_deadline: datetime,
    enrolment_opens_at: datetime,
    enrolment_closes_at: datetime,
) -> None:
    if starts_on >= ends_on:
        raise _validation("ends_on", "The end date must be after the start date.")
    if starts_on < academic_year.starts_on or ends_on > academic_year.ends_on:
        raise _validation(
            "starts_on",
            "The term dates must fall inside the academic year.",
        )
    opens = as_utc(enrolment_opens_at)
    closes = as_utc(enrolment_closes_at)
    inscription = as_utc(inscription_deadline)
    if opens >= closes:
        raise _validation(
            "enrolment_closes_at",
            "The enrolment window must close after it opens.",
        )
    if not academic_year.starts_on <= opens.date() <= academic_year.ends_on:
        raise _validation(
            "enrolment_opens_at",
            "The enrolment window must start inside the academic year.",
        )
    if not academic_year.starts_on <= closes.date() <= academic_year.ends_on:
        raise _validation(
            "enrolment_closes_at",
            "The enrolment window must end inside the academic year.",
        )
    if not starts_on <= inscription.date() <= ends_on:
        raise _validation(
            "inscription_deadline",
            "The inscription deadline must fall inside the term.",
        )


def _validate_call_dates(
    *,
    term: Term,
    submission_deadline: datetime,
    enrolment_opens_at: datetime,
    enrolment_closes_at: datetime,
    defence_starts_on: date,
    defence_ends_on: date,
) -> None:
    if defence_starts_on > defence_ends_on:
        raise _validation("defence_ends_on", "The defence period must end on or after it starts.")
    if defence_starts_on < term.starts_on or defence_ends_on > term.ends_on:
        raise _validation(
            "defence_starts_on",
            "The defence period must fall inside the term.",
        )
    deadline = as_utc(submission_deadline)
    if not term.starts_on <= deadline.date() <= term.ends_on:
        raise _validation(
            "submission_deadline",
            "The submission deadline must fall inside the term.",
        )
    if deadline.date() > defence_starts_on:
        raise _validation(
            "submission_deadline",
            "The submission deadline cannot be after the defence period starts.",
        )
    opens = as_utc(enrolment_opens_at)
    closes = as_utc(enrolment_closes_at)
    if opens >= closes:
        raise _validation(
            "enrolment_closes_at",
            "The enrolment window must close after it opens.",
        )
    if closes > deadline:
        raise _validation(
            "enrolment_closes_at",
            "The enrolment window cannot close after the submission deadline.",
        )


class ReferenceDataService:
    """Create, edit, disable, and list foundation academic data."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def _require(self, actor: Actor, permission: Permission) -> None:
        if not actor.has(permission):
            raise _forbidden()

    # Academic years -----------------------------------------------------

    def list_academic_years(
        self,
        actor: Actor,
        *,
        search: str | None,
        status: RecordStatus | None,
        limit: int,
        offset: int,
    ) -> AcademicYearList:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            rows, total = repository.list_academic_years(
                db_session,
                search=search,
                status=status,
                limit=limit,
                offset=offset,
            )
            return AcademicYearList(
                items=[_academic_year_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_academic_year(self, actor: Actor, academic_year_id: str) -> AcademicYearRead:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            row = repository.get_academic_year(db_session, academic_year_id)
            if row is None:
                raise _not_found("The academic year does not exist.")
            return _academic_year_read(row)

    def create_academic_year(
        self,
        actor: Actor,
        payload: AcademicYearCreate,
        context: RequestContext,
    ) -> AcademicYearRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        code = _clean_code(payload.code)
        name = _clean_text(payload.name)
        _validate_academic_year_dates(starts_on=payload.starts_on, ends_on=payload.ends_on)
        try:
            with self.database.write_session() as db_session:
                if repository.get_academic_year_by_code(db_session, code) is not None:
                    raise _conflict("An academic year with this code already exists.")
                row = AcademicYear(
                    code=code,
                    name=name,
                    starts_on=payload.starts_on,
                    ends_on=payload.ends_on,
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.academic_year.created",
                    entity_type="academic_year",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after=_year_snapshot(row),
                )
                return _academic_year_read(row)
        except IntegrityError as exc:
            raise _conflict("An academic year with this code already exists.") from exc

    def update_academic_year(
        self,
        actor: Actor,
        *,
        academic_year_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> AcademicYearRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        try:
            with self.database.write_session() as db_session:
                row = repository.get_academic_year(db_session, academic_year_id)
                if row is None:
                    raise _not_found("The academic year does not exist.")
                if row.version != version:
                    raise _stale()
                for field in ("code", "name", "starts_on", "ends_on", "status"):
                    _require_change(changes, field)
                starts_on = changes.get("starts_on", row.starts_on)
                ends_on = changes.get("ends_on", row.ends_on)
                _validate_academic_year_dates(starts_on=starts_on, ends_on=ends_on)
                if "code" in changes:
                    code = _clean_code(changes["code"])
                    existing = repository.get_academic_year_by_code(db_session, code)
                    if existing is not None and existing.id != row.id:
                        raise _conflict("An academic year with this code already exists.")
                else:
                    code = row.code
                for term in repository.terms_for_year(db_session, row.id):
                    if term.starts_on < starts_on or term.ends_on > ends_on:
                        raise _validation(
                            "starts_on",
                            f"The academic year must contain term {term.code}.",
                        )
                    enrolment_window_message = (
                        f"The academic year must contain the enrolment window of term {term.code}."
                    )
                    if not starts_on <= as_utc(term.enrolment_opens_at).date() <= ends_on:
                        raise _validation("starts_on", enrolment_window_message)
                    if not starts_on <= as_utc(term.enrolment_closes_at).date() <= ends_on:
                        raise _validation("starts_on", enrolment_window_message)
                    for call in repository.calls_for_term(db_session, term.id):
                        if call.defence_starts_on < starts_on or call.defence_ends_on > ends_on:
                            raise _validation(
                                "starts_on",
                                f"The academic year must contain defence call {call.code}.",
                            )
                before = _year_snapshot(row)
                row.code = code
                if "name" in changes:
                    row.name = _clean_text(changes["name"])
                row.starts_on = starts_on
                row.ends_on = ends_on
                if "status" in changes:
                    row.status = _status_value(changes["status"])
                row.updated_at = utc_now()
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.academic_year.updated",
                    entity_type="academic_year",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after=_year_snapshot(row),
                )
                return _academic_year_read(row)
        except IntegrityError as exc:
            raise _conflict("An academic year with this code already exists.") from exc

    # Terms --------------------------------------------------------------

    def list_terms(
        self,
        actor: Actor,
        *,
        academic_year_id: str | None,
        search: str | None,
        status: RecordStatus | None,
        limit: int,
        offset: int,
    ) -> TermList:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            rows, total = repository.list_terms(
                db_session,
                academic_year_id=academic_year_id,
                search=search,
                status=status,
                limit=limit,
                offset=offset,
            )
            return TermList(
                items=[_term_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_term(self, actor: Actor, term_id: str) -> TermRead:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            row = repository.get_term(db_session, term_id)
            if row is None:
                raise _not_found("The term does not exist.")
            return _term_read(row)

    def create_term(
        self,
        actor: Actor,
        payload: TermCreate,
        context: RequestContext,
    ) -> TermRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        code = _clean_code(payload.code)
        name = _clean_text(payload.name)
        try:
            with self.database.write_session() as db_session:
                academic_year = repository.get_academic_year(db_session, payload.academic_year_id)
                if academic_year is None:
                    raise _not_found("The academic year does not exist.")
                _validate_term_dates(
                    academic_year=academic_year,
                    starts_on=payload.starts_on,
                    ends_on=payload.ends_on,
                    inscription_deadline=payload.inscription_deadline,
                    enrolment_opens_at=payload.enrolment_opens_at,
                    enrolment_closes_at=payload.enrolment_closes_at,
                )
                if (
                    repository.get_term_by_code(
                        db_session,
                        academic_year_id=academic_year.id,
                        code=code,
                    )
                    is not None
                ):
                    raise _conflict("A term with this code already exists in the academic year.")
                if (
                    repository.get_term_by_sequence(
                        db_session,
                        academic_year_id=academic_year.id,
                        sequence=payload.sequence,
                    )
                    is not None
                ):
                    raise _conflict(
                        "A term with this sequence already exists in the academic year."
                    )
                row = Term(
                    academic_year_id=academic_year.id,
                    code=code,
                    name=name,
                    sequence=payload.sequence,
                    starts_on=payload.starts_on,
                    ends_on=payload.ends_on,
                    inscription_deadline=as_utc(payload.inscription_deadline),
                    enrolment_opens_at=as_utc(payload.enrolment_opens_at),
                    enrolment_closes_at=as_utc(payload.enrolment_closes_at),
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.term.created",
                    entity_type="term",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after=_term_snapshot(row),
                )
                return _term_read(row)
        except IntegrityError as exc:
            raise _conflict("A term with this code or sequence already exists.") from exc

    def update_term(
        self,
        actor: Actor,
        *,
        term_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> TermRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        try:
            with self.database.write_session() as db_session:
                row = repository.get_term(db_session, term_id)
                if row is None:
                    raise _not_found("The term does not exist.")
                if row.version != version:
                    raise _stale()
                for field in (
                    "code",
                    "name",
                    "sequence",
                    "starts_on",
                    "ends_on",
                    "inscription_deadline",
                    "enrolment_opens_at",
                    "enrolment_closes_at",
                    "status",
                ):
                    _require_change(changes, field)
                academic_year = repository.get_academic_year(db_session, row.academic_year_id)
                if academic_year is None:
                    raise _not_found("The academic year does not exist.")
                starts_on = changes.get("starts_on", row.starts_on)
                ends_on = changes.get("ends_on", row.ends_on)
                inscription_deadline = changes.get(
                    "inscription_deadline",
                    row.inscription_deadline,
                )
                enrolment_opens_at = changes.get(
                    "enrolment_opens_at",
                    row.enrolment_opens_at,
                )
                enrolment_closes_at = changes.get(
                    "enrolment_closes_at",
                    row.enrolment_closes_at,
                )
                _validate_term_dates(
                    academic_year=academic_year,
                    starts_on=starts_on,
                    ends_on=ends_on,
                    inscription_deadline=inscription_deadline,
                    enrolment_opens_at=enrolment_opens_at,
                    enrolment_closes_at=enrolment_closes_at,
                )
                code = _clean_code(changes["code"]) if "code" in changes else row.code
                sequence = changes.get("sequence", row.sequence)
                existing_code = repository.get_term_by_code(
                    db_session,
                    academic_year_id=row.academic_year_id,
                    code=code,
                )
                if existing_code is not None and existing_code.id != row.id:
                    raise _conflict("A term with this code already exists in the academic year.")
                existing_sequence = repository.get_term_by_sequence(
                    db_session,
                    academic_year_id=row.academic_year_id,
                    sequence=sequence,
                )
                if existing_sequence is not None and existing_sequence.id != row.id:
                    raise _conflict(
                        "A term with this sequence already exists in the academic year."
                    )
                for call in repository.calls_for_term(db_session, row.id):
                    if call.defence_starts_on < starts_on or call.defence_ends_on > ends_on:
                        raise _validation(
                            "starts_on",
                            f"The term must contain defence call {call.code}.",
                        )
                    if not starts_on <= as_utc(call.submission_deadline).date() <= ends_on:
                        raise _validation(
                            "starts_on",
                            f"The term must contain the deadline for defence call {call.code}.",
                        )
                before = _term_snapshot(row)
                row.code = code
                if "name" in changes:
                    row.name = _clean_text(changes["name"])
                row.sequence = sequence
                row.starts_on = starts_on
                row.ends_on = ends_on
                row.inscription_deadline = as_utc(inscription_deadline)
                row.enrolment_opens_at = as_utc(enrolment_opens_at)
                row.enrolment_closes_at = as_utc(enrolment_closes_at)
                if "status" in changes:
                    row.status = _status_value(changes["status"])
                row.updated_at = utc_now()
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.term.updated",
                    entity_type="term",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after=_term_snapshot(row),
                )
                return _term_read(row)
        except IntegrityError as exc:
            raise _conflict("A term with this code or sequence already exists.") from exc

    # Degrees ------------------------------------------------------------

    def list_degrees(
        self,
        actor: Actor,
        *,
        search: str | None,
        status: RecordStatus | None,
        limit: int,
        offset: int,
    ) -> DegreeList:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            rows, total = repository.list_degrees(
                db_session,
                search=search,
                status=status,
                limit=limit,
                offset=offset,
            )
            return DegreeList(
                items=[_degree_read(db_session, row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_degree(self, actor: Actor, degree_id: str) -> DegreeRead:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            row = repository.get_degree(db_session, degree_id)
            if row is None:
                raise _not_found("The degree does not exist.")
            return _degree_read(db_session, row)

    def create_degree(
        self,
        actor: Actor,
        payload: DegreeCreate,
        context: RequestContext,
    ) -> DegreeRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        code = _clean_code(payload.code)
        name = _clean_text(payload.name)
        try:
            with self.database.write_session() as db_session:
                if repository.get_degree_by_code(db_session, code) is not None:
                    raise _conflict("A degree with this code already exists.")
                kind, tfe_credits, base_degrees = _validate_degree_create(db_session, payload)
                row = Degree(
                    code=code,
                    name=name,
                    level=payload.level.value,
                    kind=kind.value,
                    tfe_credits=tfe_credits,
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                for position, base in enumerate(base_degrees, start=1):
                    db_session.add(
                        DoubleDegreeBase(
                            double_degree_id=row.id,
                            base_degree_id=base.id,
                            position=position,
                        )
                    )
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.degree.created",
                    entity_type="degree",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after=_degree_snapshot(row),
                )
                return _degree_read(db_session, row)
        except IntegrityError as exc:
            raise _conflict("A degree with this code already exists.") from exc

    def update_degree(
        self,
        actor: Actor,
        *,
        degree_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> DegreeRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        try:
            with self.database.write_session() as db_session:
                row = repository.get_degree(db_session, degree_id)
                if row is None:
                    raise _not_found("The degree does not exist.")
                if row.version != version:
                    raise _stale()
                for field in ("code", "name", "level", "status", "tfe_credits"):
                    _require_change(changes, field)
                if row.kind == DegreeKind.DOUBLE.value:
                    if "level" in changes:
                        raise _validation(
                            "level",
                            "A double-degree level is derived from its base degrees.",
                        )
                    if "tfe_credits" in changes:
                        raise _validation(
                            "tfe_credits",
                            "Double-degree credits are computed from the base degrees.",
                        )
                if "code" in changes:
                    code = _clean_code(changes["code"])
                    existing = repository.get_degree_by_code(db_session, code)
                    if existing is not None and existing.id != row.id:
                        raise _conflict("A degree with this code already exists.")
                else:
                    code = row.code
                before = _degree_snapshot(row)
                row.code = code
                if "name" in changes:
                    row.name = _clean_text(changes["name"])
                if "level" in changes:
                    if repository.is_base_degree(db_session, row.id):
                        raise _validation(
                            "level",
                            "The level of a base degree cannot change while it forms "
                            "a double degree.",
                        )
                    row.level = changes["level"].value
                disabled_degree_ids: set[str] = set()
                if "status" in changes:
                    next_status = _status_value(changes["status"])
                    if (
                        row.status == RecordStatus.ACTIVE.value
                        and next_status == RecordStatus.DISABLED.value
                    ):
                        disabled_degree_ids.add(row.id)
                        if row.kind == DegreeKind.SINGLE.value:
                            for double_degree in repository.double_degrees_for_base_degree(
                                db_session, row.id
                            ):
                                double_before = _degree_snapshot(double_degree)
                                double_degree.status = RecordStatus.DISABLED.value
                                double_degree.updated_at = utc_now()
                                disabled_degree_ids.add(double_degree.id)
                                record_audit(
                                    db_session,
                                    action="reference.degree.cascaded_disabled",
                                    entity_type="degree",
                                    entity_id=double_degree.id,
                                    actor_user_id=actor.user_id,
                                    request_id=context.request_id,
                                    ip_address=context.ip_address,
                                    before=double_before,
                                    after=_degree_snapshot(double_degree),
                                )
                    row.status = next_status
                if "tfe_credits" in changes:
                    next_credits = changes["tfe_credits"]
                    if next_credits is None:
                        raise _validation("tfe_credits", "TFE credits cannot be cleared.")
                    if row.tfe_credits is not None and next_credits != row.tfe_credits:
                        raise _validation("tfe_credits", "TFE credits are immutable.")
                    row.tfe_credits = next_credits
                row.updated_at = utc_now()
                db_session.flush()
                if disabled_degree_ids:
                    apply_degree_disable(
                        db_session,
                        degree_ids=disabled_degree_ids,
                        actor_user_id=actor.user_id,
                        request_id=context.request_id,
                        ip_address=context.ip_address,
                    )
                record_audit(
                    db_session,
                    action="reference.degree.updated",
                    entity_type="degree",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after=_degree_snapshot(row),
                )
                return _degree_read(db_session, row)
        except IntegrityError as exc:
            raise _conflict("A degree with this code already exists.") from exc

    # Knowledge areas ----------------------------------------------------

    def list_knowledge_areas(
        self,
        actor: Actor,
        *,
        search: str | None,
        status: RecordStatus | None,
        limit: int,
        offset: int,
    ) -> KnowledgeAreaList:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            rows, total = repository.list_knowledge_areas(
                db_session,
                search=search,
                status=status,
                limit=limit,
                offset=offset,
            )
            return KnowledgeAreaList(
                items=[_knowledge_area_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_knowledge_area(self, actor: Actor, area_id: str) -> KnowledgeAreaRead:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            row = repository.get_knowledge_area(db_session, area_id)
            if row is None:
                raise _not_found("The knowledge area does not exist.")
            return _knowledge_area_read(row)

    def create_knowledge_area(
        self,
        actor: Actor,
        payload: KnowledgeAreaCreate,
        context: RequestContext,
    ) -> KnowledgeAreaRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        code = _clean_code(payload.code)
        name = _clean_text(payload.name)
        try:
            with self.database.write_session() as db_session:
                if repository.get_knowledge_area_by_code(db_session, code) is not None:
                    raise _conflict("A knowledge area with this code already exists.")
                row = KnowledgeArea(
                    code=code,
                    name=name,
                    description=_clean_optional(payload.description),
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.knowledge_area.created",
                    entity_type="knowledge_area",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after=_knowledge_area_snapshot(row),
                )
                return _knowledge_area_read(row)
        except IntegrityError as exc:
            raise _conflict("A knowledge area with this code already exists.") from exc

    def update_knowledge_area(
        self,
        actor: Actor,
        *,
        area_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> KnowledgeAreaRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        try:
            with self.database.write_session() as db_session:
                row = repository.get_knowledge_area(db_session, area_id)
                if row is None:
                    raise _not_found("The knowledge area does not exist.")
                if row.version != version:
                    raise _stale()
                for field in ("code", "name", "status"):
                    _require_change(changes, field)
                if "code" in changes:
                    code = _clean_code(changes["code"])
                    existing = repository.get_knowledge_area_by_code(db_session, code)
                    if existing is not None and existing.id != row.id:
                        raise _conflict("A knowledge area with this code already exists.")
                else:
                    code = row.code
                before = _knowledge_area_snapshot(row)
                row.code = code
                if "name" in changes:
                    row.name = _clean_text(changes["name"])
                if "description" in changes:
                    row.description = _clean_optional(changes["description"])
                if "status" in changes:
                    row.status = _status_value(changes["status"])
                row.updated_at = utc_now()
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.knowledge_area.updated",
                    entity_type="knowledge_area",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after=_knowledge_area_snapshot(row),
                )
                return _knowledge_area_read(row)
        except IntegrityError as exc:
            raise _conflict("A knowledge area with this code already exists.") from exc

    # Defence calls ------------------------------------------------------

    def list_defence_calls(
        self,
        actor: Actor,
        *,
        term_id: str | None,
        search: str | None,
        status: RecordStatus | None,
        limit: int,
        offset: int,
    ) -> DefenceCallList:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            if term_id is not None and repository.get_term(db_session, term_id) is None:
                raise _not_found("The term does not exist.")
            rows, total = repository.list_defence_calls(
                db_session,
                term_id=term_id,
                search=search,
                status=status,
                limit=limit,
                offset=offset,
            )
            return DefenceCallList(
                items=[_defence_call_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_defence_call(self, actor: Actor, call_id: str) -> DefenceCallRead:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            row = repository.get_defence_call(db_session, call_id)
            if row is None:
                raise _not_found("The defence call does not exist.")
            return _defence_call_read(row)

    def create_defence_call(
        self,
        actor: Actor,
        payload: DefenceCallCreate,
        context: RequestContext,
    ) -> DefenceCallRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        code = _clean_code(payload.code)
        name = _clean_text(payload.name)
        try:
            with self.database.write_session() as db_session:
                term = repository.get_term(db_session, payload.term_id)
                if term is None:
                    raise _not_found("The term does not exist.")
                enrolment_opens_at = payload.enrolment_opens_at or term.enrolment_opens_at
                enrolment_closes_at = payload.enrolment_closes_at or term.enrolment_closes_at
                _validate_call_dates(
                    term=term,
                    submission_deadline=payload.submission_deadline,
                    enrolment_opens_at=enrolment_opens_at,
                    enrolment_closes_at=enrolment_closes_at,
                    defence_starts_on=payload.defence_starts_on,
                    defence_ends_on=payload.defence_ends_on,
                )
                if (
                    repository.get_defence_call_by_code(
                        db_session,
                        term_id=term.id,
                        code=code,
                    )
                    is not None
                ):
                    raise _conflict("A defence call with this code already exists in the term.")
                if payload.kind.value == "ORDINARY" and repository.ordinary_call_exists(
                    db_session,
                    term_id=term.id,
                ):
                    raise _conflict("This term already has an ordinary defence call.")
                row = DefenceCall(
                    term_id=term.id,
                    code=code,
                    name=name,
                    kind=payload.kind.value,
                    submission_deadline=as_utc(payload.submission_deadline),
                    enrolment_opens_at=as_utc(enrolment_opens_at),
                    enrolment_closes_at=as_utc(enrolment_closes_at),
                    defence_starts_on=payload.defence_starts_on,
                    defence_ends_on=payload.defence_ends_on,
                    consecutive_service_limit=payload.consecutive_service_limit,
                    max_simultaneous_defences=payload.max_simultaneous_defences,
                    solver_time_limit_seconds=payload.solver_time_limit_seconds,
                    issue_cutoff_weeks=(
                        payload.issue_cutoff_weeks
                        if payload.issue_cutoff_weeks is not None
                        else COMMITTEE_ISSUE_CUTOFF_WEEKS_DEFAULT
                    ),
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.defence_call.created",
                    entity_type="defence_call",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after=_defence_call_snapshot(row),
                )
                return _defence_call_read(row)
        except IntegrityError as exc:
            raise _conflict("A defence call with this code already exists in the term.") from exc

    def update_defence_call(
        self,
        actor: Actor,
        *,
        call_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> DefenceCallRead:
        self._require(actor, Permission.REFERENCE_WRITE)
        try:
            with self.database.write_session() as db_session:
                row = repository.get_defence_call(db_session, call_id)
                if row is None:
                    raise _not_found("The defence call does not exist.")
                if row.version != version:
                    raise _stale()
                for field in (
                    "code",
                    "name",
                    "kind",
                    "submission_deadline",
                    "defence_starts_on",
                    "defence_ends_on",
                    "status",
                ):
                    _require_change(changes, field)
                term = repository.get_term(db_session, row.term_id)
                if term is None:
                    raise _not_found("The term does not exist.")
                submission_deadline = changes.get(
                    "submission_deadline",
                    row.submission_deadline,
                )
                defence_starts_on = changes.get("defence_starts_on", row.defence_starts_on)
                defence_ends_on = changes.get("defence_ends_on", row.defence_ends_on)
                enrolment_opens_at = changes.get("enrolment_opens_at", row.enrolment_opens_at)
                enrolment_closes_at = changes.get("enrolment_closes_at", row.enrolment_closes_at)
                _validate_call_dates(
                    term=term,
                    submission_deadline=submission_deadline,
                    enrolment_opens_at=enrolment_opens_at,
                    enrolment_closes_at=enrolment_closes_at,
                    defence_starts_on=defence_starts_on,
                    defence_ends_on=defence_ends_on,
                )
                code = _clean_code(changes["code"]) if "code" in changes else row.code
                existing = repository.get_defence_call_by_code(
                    db_session,
                    term_id=row.term_id,
                    code=code,
                )
                if existing is not None and existing.id != row.id:
                    raise _conflict("A defence call with this code already exists in the term.")
                kind = changes.get("kind", row.kind)
                kind_value = kind.value if hasattr(kind, "value") else str(kind)
                if kind_value == "ORDINARY" and repository.ordinary_call_exists(
                    db_session,
                    term_id=row.term_id,
                    exclude_call_id=row.id,
                ):
                    raise _conflict("This term already has an ordinary defence call.")
                period_changed = (
                    defence_starts_on != row.defence_starts_on
                    or defence_ends_on != row.defence_ends_on
                )
                if period_changed and (
                    _has_call_appointments(db_session, row.id)
                    or _has_active_run(db_session, row.id)
                ):
                    raise _problem(
                        409,
                        ErrorCode.CALL_SCHEDULING_LOCKED,
                        "The defence period cannot change after appointments or an active run.",
                    )
                scheduling_parameter_changed = any(
                    field in changes and changes[field] != getattr(row, field)
                    for field in (
                        "consecutive_service_limit",
                        "max_simultaneous_defences",
                    )
                )
                if scheduling_parameter_changed and _has_confirmed_call_appointment(
                    db_session,
                    row.id,
                ):
                    raise _problem(
                        409,
                        ErrorCode.CALL_SCHEDULING_LOCKED,
                        "K and the call concurrency cap cannot change with confirmed appointments.",
                    )
                before = _defence_call_snapshot(row)
                row.code = code
                if "name" in changes:
                    row.name = _clean_text(changes["name"])
                row.kind = kind_value
                row.submission_deadline = as_utc(submission_deadline)
                row.enrolment_opens_at = as_utc(enrolment_opens_at)
                row.enrolment_closes_at = as_utc(enrolment_closes_at)
                row.defence_starts_on = defence_starts_on
                row.defence_ends_on = defence_ends_on
                for field in (
                    "consecutive_service_limit",
                    "max_simultaneous_defences",
                    "solver_time_limit_seconds",
                    "issue_cutoff_weeks",
                ):
                    if field in changes:
                        value = changes[field]
                        if field == "issue_cutoff_weeks" and value is None:
                            value = COMMITTEE_ISSUE_CUTOFF_WEEKS_DEFAULT
                        setattr(row, field, value)
                if "status" in changes:
                    row.status = _status_value(changes["status"])
                row.updated_at = utc_now()
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.defence_call.updated",
                    entity_type="defence_call",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after=_defence_call_snapshot(row),
                )
                return _defence_call_read(row)
        except IntegrityError as exc:
            raise _conflict("A defence call with this code already exists in the term.") from exc

    # Rooms --------------------------------------------------------------

    def list_rooms(
        self,
        actor: Actor,
        *,
        search: str | None,
        status: RecordStatus | None,
        limit: int,
        offset: int,
    ) -> RoomList:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            rows, total = repository.list_rooms(
                db_session,
                search=search,
                status=status,
                limit=limit,
                offset=offset,
            )
            return RoomList(
                items=[_room_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def get_room(self, actor: Actor, room_id: str) -> RoomRead:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            row = repository.get_room(db_session, room_id)
            if row is None:
                raise _not_found("The room does not exist.")
            return _room_read(row)

    def create_room(
        self,
        actor: Actor,
        payload: RoomCreate,
        context: RequestContext,
    ) -> RoomRead:
        self._require(actor, Permission.ROOM_WRITE)
        code = _clean_code(payload.code)
        name = _clean_text(payload.name)
        try:
            with self.database.write_session() as db_session:
                if repository.get_room_by_code(db_session, code) is not None:
                    raise _conflict("A room with this code already exists.")
                row = Room(
                    code=code,
                    name=name,
                    concurrent_defences=payload.concurrent_defences,
                    status=_status_value(payload.status),
                )
                db_session.add(row)
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.room.created",
                    entity_type="room",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after=_room_snapshot(row),
                )
                return _room_read(row)
        except IntegrityError as exc:
            raise _conflict("A room with this code already exists.") from exc

    def update_room(
        self,
        actor: Actor,
        *,
        room_id: str,
        changes: dict[str, Any],
        version: int,
        context: RequestContext,
    ) -> RoomRead:
        self._require(actor, Permission.ROOM_WRITE)
        try:
            with self.database.write_session() as db_session:
                row = repository.get_room(db_session, room_id)
                if row is None:
                    raise _not_found("The room does not exist.")
                if row.version != version:
                    raise _stale()
                for field in ("code", "name", "concurrent_defences", "status"):
                    _require_change(changes, field)
                new_capacity = int(changes.get("concurrent_defences", row.concurrent_defences))
                new_status = _status_value(changes["status"]) if "status" in changes else row.status
                confirmed_counts = _confirmed_slot_counts_for_room(db_session, row.id)
                if confirmed_counts and max(confirmed_counts.values()) > new_capacity:
                    raise _problem(
                        409,
                        ErrorCode.ROOM_CAPACITY_CONFLICTS_CONFIRMED,
                        "The room capacity cannot fall below confirmed occupancy.",
                    )
                if confirmed_counts and new_status != RecordStatus.ACTIVE.value:
                    raise _problem(
                        409,
                        ErrorCode.ROOM_IN_USE,
                        "The room cannot be deactivated while it has confirmed appointments.",
                    )
                before = _room_snapshot(row)
                if "code" in changes:
                    code = _clean_code(changes["code"])
                    existing = repository.get_room_by_code(db_session, code)
                    if existing is not None and existing.id != row.id:
                        raise _conflict("A room with this code already exists.")
                    row.code = code
                if "name" in changes:
                    row.name = _clean_text(changes["name"])
                if "concurrent_defences" in changes:
                    row.concurrent_defences = int(changes["concurrent_defences"])
                if "status" in changes:
                    row.status = _status_value(changes["status"])
                row.updated_at = utc_now()
                db_session.flush()
                record_audit(
                    db_session,
                    action="reference.room.updated",
                    entity_type="room",
                    entity_id=row.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    before=before,
                    after=_room_snapshot(row),
                )
                return _room_read(row)
        except IntegrityError as exc:
            raise _conflict("A room with this code already exists.") from exc

    # Defence slots and room blackouts ------------------------------------

    def list_slot_patterns(
        self,
        actor: Actor,
        *,
        call_id: str,
        limit: int,
        offset: int,
    ) -> DefenceSlotPatternList:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            call = repository.get_defence_call(db_session, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            pattern = repository.get_slot_pattern(db_session, call_id)
            items = [_slot_pattern_read(pattern)] if pattern is not None else []
            return DefenceSlotPatternList(
                items=items,
                total=len(items),
                limit=limit,
                offset=offset,
            )

    def upsert_slot_pattern(
        self,
        actor: Actor,
        *,
        call_id: str,
        payload: DefenceSlotPatternCreate,
        context: RequestContext,
    ) -> DefenceSlotPatternRead:
        self._require(actor, Permission.SLOT_WRITE)
        start_minutes = payload.start_time.hour * 60 + payload.start_time.minute
        end_minutes = payload.end_time.hour * 60 + payload.end_time.minute
        duration = end_minutes - start_minutes
        if duration <= 0:
            raise _validation("end_time", "The end time must be after the start time.")
        if duration % payload.slot_size_minutes != 0:
            raise _validation(
                "slot_size_minutes",
                "The defence window must be divisible into equal slots.",
            )
        excluded = sorted(set(payload.excluded_dates))

        with self.database.write_session() as db_session:
            call = repository.get_defence_call(db_session, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            if call.status != RecordStatus.ACTIVE.value:
                raise _validation("call_id", "The defence call is not active.")
            if _has_call_appointments(db_session, call_id) or _has_active_run(db_session, call_id):
                raise _problem(
                    409,
                    ErrorCode.SLOT_PATTERN_LOCKED,
                    "The slot pattern is locked once appointments or an active run exist.",
                )
            outside_period = [
                item
                for item in excluded
                if item < call.defence_starts_on or item > call.defence_ends_on
            ]
            if outside_period:
                raise _validation(
                    "excluded_dates",
                    "Excluded dates must be inside the defence period.",
                )

            slots_to_create: list[tuple[date, time, time]] = []
            day = call.defence_starts_on
            excluded_set = set(excluded)
            while day <= call.defence_ends_on:
                if day not in excluded_set:
                    cursor = datetime.combine(day, payload.start_time)
                    day_end = datetime.combine(day, payload.end_time)
                    while cursor < day_end:
                        next_cursor = cursor + timedelta(minutes=payload.slot_size_minutes)
                        slots_to_create.append(
                            (
                                day,
                                cursor.time(),
                                next_cursor.time(),
                            )
                        )
                        cursor = next_cursor
                day += timedelta(days=1)
            if not slots_to_create:
                raise _validation(
                    "excluded_dates",
                    "The slot pattern produces no slots in the defence period.",
                )

            excluded_json = json.dumps([item.isoformat() for item in excluded])
            pattern = repository.get_slot_pattern(db_session, call_id)
            before = _slot_pattern_snapshot(pattern) if pattern is not None else None
            if pattern is None:
                pattern = DefenceSlotPattern(
                    call_id=call_id,
                    start_time=payload.start_time,
                    end_time=payload.end_time,
                    slot_size_minutes=payload.slot_size_minutes,
                    excluded_dates_json=excluded_json,
                )
                db_session.add(pattern)
            else:
                db_session.execute(delete(RoomBlackout).where(RoomBlackout.call_id == call_id))
                db_session.execute(delete(DefenceSlot).where(DefenceSlot.call_id == call_id))
                pattern.start_time = payload.start_time
                pattern.end_time = payload.end_time
                pattern.slot_size_minutes = payload.slot_size_minutes
                pattern.excluded_dates_json = excluded_json
                pattern.updated_at = utc_now()
            db_session.flush()

            for slot_date, start_time, end_time in slots_to_create:
                db_session.add(
                    DefenceSlot(
                        call_id=call_id,
                        pattern_id=pattern.id,
                        slot_date=slot_date,
                        start_time=start_time,
                        end_time=end_time,
                    )
                )
            db_session.flush()
            record_audit(
                db_session,
                action="reference.slot_pattern.upserted",
                entity_type="defence_slot_pattern",
                entity_id=pattern.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
                after={
                    **_slot_pattern_snapshot(pattern),
                    "generated_slots": len(slots_to_create),
                },
            )
            return _slot_pattern_read(pattern)

    def list_slots(
        self,
        actor: Actor,
        *,
        call_id: str,
        slot_date: date | None,
        limit: int,
        offset: int,
    ) -> DefenceSlotList:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            call = repository.get_defence_call(db_session, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            rows, total = repository.list_slots(
                db_session,
                call_id=call_id,
                slot_date=slot_date,
                limit=limit,
                offset=offset,
            )
            return DefenceSlotList(
                items=[_slot_read(row) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
            )

    def list_room_blackouts(
        self,
        actor: Actor,
        *,
        call_id: str,
        room_id: str | None,
        limit: int,
        offset: int,
    ) -> RoomBlackoutList:
        self._require(actor, Permission.REFERENCE_READ)
        with self.database.read_session() as db_session:
            call = repository.get_defence_call(db_session, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            rows, total = repository.list_room_blackouts(
                db_session,
                call_id=call_id,
                room_id=room_id,
                limit=limit,
                offset=offset,
            )
            items: list[RoomBlackoutRead] = []
            for row in rows:
                slot = repository.get_slot(db_session, row.slot_id)
                if slot is not None:
                    items.append(_blackout_read(row, slot))
            return RoomBlackoutList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )

    def create_room_blackouts(
        self,
        actor: Actor,
        *,
        call_id: str,
        payload: RoomBlackoutCreate,
        context: RequestContext,
    ) -> RoomBlackoutCreateResult:
        self._require(actor, Permission.BLACKOUT_WRITE)
        reason = _clean_text(payload.reason, "reason")
        with self.database.write_session() as db_session:
            call = repository.get_defence_call(db_session, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            room = repository.get_room(db_session, payload.room_id)
            if room is None:
                raise _validation("room_id", "The room does not exist.")
            if room.status != RecordStatus.ACTIVE.value:
                raise _validation("room_id", "The room is not active.")

            scope = payload.scope
            slots: list[DefenceSlot] = []
            if scope is RoomBlackoutScope.SLOTS:
                for slot_id in dict.fromkeys(payload.slot_ids):
                    slot = repository.get_slot(db_session, slot_id)
                    if slot is None:
                        raise _validation("slot_ids", "One or more slots do not exist.")
                    if slot.call_id != call_id:
                        raise _validation(
                            "slot_ids",
                            "One or more slots do not belong to the defence call.",
                        )
                    slots.append(slot)
                for slot in slots:
                    if _has_confirmed_appointment(
                        db_session,
                        room_id=room.id,
                        slot_id=slot.id,
                    ):
                        raise _problem(
                            409,
                            ErrorCode.BLACKOUT_CONFLICTS_CONFIRMED,
                            "A blackout cannot cover a confirmed appointment.",
                        )
            elif scope is RoomBlackoutScope.DAY:
                assert payload.slot_date is not None
                slots = list(
                    db_session.scalars(
                        select(DefenceSlot)
                        .where(
                            DefenceSlot.call_id == call_id,
                            DefenceSlot.slot_date == payload.slot_date,
                        )
                        .order_by(DefenceSlot.slot_date, DefenceSlot.start_time)
                    ).all()
                )
                if not slots:
                    raise _validation(
                        "slot_date",
                        "No generated slots exist for the selected date.",
                    )
            else:
                slots = list(
                    db_session.scalars(
                        select(DefenceSlot)
                        .where(DefenceSlot.call_id == call_id)
                        .order_by(DefenceSlot.slot_date, DefenceSlot.start_time)
                    ).all()
                )
                if not slots:
                    raise _validation(
                        "call_id",
                        "The defence call has no generated slots.",
                    )

            already_blocked = 0
            conflicted = 0
            if scope is RoomBlackoutScope.SLOTS:
                slot_ids = [slot.id for slot in slots]
                existing_slot_ids = set(
                    db_session.scalars(
                        select(RoomBlackout.slot_id).where(
                            RoomBlackout.room_id == room.id,
                            RoomBlackout.call_id == call_id,
                            RoomBlackout.slot_id.in_(slot_ids),
                        )
                    ).all()
                )
                if existing_slot_ids:
                    raise _conflict("One or more selected slots are already blacked out.")
                to_create = slots
            else:
                existing_slot_ids = set(
                    db_session.scalars(
                        select(RoomBlackout.slot_id).where(
                            RoomBlackout.room_id == room.id,
                            RoomBlackout.call_id == call_id,
                        )
                    ).all()
                )
                confirmed_slot_ids = set(
                    db_session.scalars(
                        select(DefenceAppointment.slot_id).where(
                            DefenceAppointment.call_id == call_id,
                            DefenceAppointment.room_id == room.id,
                            DefenceAppointment.state == DefenceAppointmentState.CONFIRMED.value,
                        )
                    ).all()
                )
                to_create = []
                for slot in slots:
                    if slot.id in existing_slot_ids:
                        already_blocked += 1
                    elif slot.id in confirmed_slot_ids:
                        conflicted += 1
                    else:
                        to_create.append(slot)

            created: list[tuple[RoomBlackout, DefenceSlot]] = []
            for slot in to_create:
                row = RoomBlackout(
                    room_id=room.id,
                    call_id=call_id,
                    slot_id=slot.id,
                    reason=reason,
                )
                db_session.add(row)
                created.append((row, slot))
            try:
                db_session.flush()
            except IntegrityError as exc:
                raise _conflict("One or more selected slots are already blacked out.") from exc
            record_audit(
                db_session,
                action="reference.room_blackouts.created",
                entity_type="room_blackout",
                entity_id=room.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={
                    "call_id": call_id,
                    "room_id": room.id,
                    "scope": scope.value,
                    "slot_date": (
                        payload.slot_date.isoformat() if payload.slot_date is not None else None
                    ),
                    "slot_ids": [slot.id for _, slot in created],
                    "created": len(created),
                    "already_blocked": already_blocked,
                    "conflicted": conflicted,
                    "reason": reason,
                },
            )
            return RoomBlackoutCreateResult(
                items=[_blackout_read(row, slot) for row, slot in created],
                total=len(created),
                created=len(created),
                already_blocked=already_blocked,
                conflicted=conflicted,
            )

    def release_room_blackout(
        self,
        actor: Actor,
        *,
        call_id: str,
        blackout_id: str,
        context: RequestContext,
    ) -> None:
        self._require(actor, Permission.BLACKOUT_WRITE)
        with self.database.write_session() as db_session:
            call = repository.get_defence_call(db_session, call_id)
            if call is None:
                raise _not_found("The defence call does not exist.")
            row = repository.get_room_blackout(db_session, blackout_id)
            if row is None or row.call_id != call_id:
                raise _not_found("The room blackout does not exist.")
            slot = repository.get_slot(db_session, row.slot_id)
            if slot is None:
                raise _not_found("The room blackout does not exist.")
            before = _blackout_snapshot(row, slot)
            db_session.delete(row)
            db_session.flush()
            record_audit(
                db_session,
                action="reference.room_blackout.released",
                entity_type="room_blackout",
                entity_id=blackout_id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                before=before,
            )
