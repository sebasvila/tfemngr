"""Academic reference-data endpoints."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from backend.api.deps import (
    get_reference_service,
    get_request_context,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.reference.schemas import (
    AcademicYearCreate,
    AcademicYearList,
    AcademicYearRead,
    AcademicYearUpdate,
    DefenceCallCreate,
    DefenceCallList,
    DefenceCallRead,
    DefenceCallUpdate,
    DefenceSlotList,
    DefenceSlotPatternCreate,
    DefenceSlotPatternList,
    DefenceSlotPatternRead,
    DegreeCreate,
    DegreeList,
    DegreeRead,
    DegreeUpdate,
    KnowledgeAreaCreate,
    KnowledgeAreaList,
    KnowledgeAreaRead,
    KnowledgeAreaUpdate,
    RoomBlackoutCreate,
    RoomBlackoutCreateResult,
    RoomBlackoutList,
    RoomCreate,
    RoomList,
    RoomRead,
    RoomUpdate,
    TermCreate,
    TermList,
    TermRead,
    TermUpdate,
)
from backend.modules.reference.service import ReferenceDataService
from backend.shared.domain import RecordStatus

router = APIRouter(tags=["reference data"])


@router.get(
    "/academic-years",
    response_model=AcademicYearList,
    summary="List academic years",
)
def list_academic_years(
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AcademicYearList:
    """Return academic years ordered by most recent start date."""

    return service.list_academic_years(
        actor,
        search=search,
        status=record_status,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/academic-years",
    response_model=AcademicYearRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an academic year",
)
def create_academic_year(
    payload: AcademicYearCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> AcademicYearRead:
    """Create a new academic year and audit the change."""

    return service.create_academic_year(actor, payload, context)


@router.get(
    "/academic-years/{academic_year_id}",
    response_model=AcademicYearRead,
    summary="Read an academic year",
)
def get_academic_year(
    academic_year_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
) -> AcademicYearRead:
    """Return one academic year."""

    return service.get_academic_year(actor, academic_year_id)


@router.patch(
    "/academic-years/{academic_year_id}",
    response_model=AcademicYearRead,
    summary="Update or disable an academic year",
)
def update_academic_year(
    academic_year_id: str,
    payload: AcademicYearUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> AcademicYearRead:
    """Update an academic year using its current optimistic version."""

    return service.update_academic_year(
        actor,
        academic_year_id=academic_year_id,
        changes=payload.model_dump(exclude_unset=True, exclude={"version"}),
        version=payload.version,
        context=context,
    )


@router.get(
    "/terms",
    response_model=TermList,
    summary="List terms",
)
def list_terms(
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    academic_year_id: Annotated[str | None, Query(max_length=36)] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TermList:
    """Return terms, optionally filtered by academic year."""

    return service.list_terms(
        actor,
        academic_year_id=academic_year_id,
        search=search,
        status=record_status,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/terms",
    response_model=TermRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a term",
)
def create_term(
    payload: TermCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TermRead:
    """Create a term inside an academic year."""

    return service.create_term(actor, payload, context)


@router.get(
    "/terms/{term_id}",
    response_model=TermRead,
    summary="Read a term",
)
def get_term(
    term_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
) -> TermRead:
    """Return one term."""

    return service.get_term(actor, term_id)


@router.patch(
    "/terms/{term_id}",
    response_model=TermRead,
    summary="Update or disable a term",
)
def update_term(
    term_id: str,
    payload: TermUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TermRead:
    """Update a term using its current optimistic version."""

    return service.update_term(
        actor,
        term_id=term_id,
        changes=payload.model_dump(exclude_unset=True, exclude={"version"}),
        version=payload.version,
        context=context,
    )


@router.get(
    "/terms/{term_id}/calls",
    response_model=DefenceCallList,
    summary="List defence calls for a term",
)
def list_term_calls(
    term_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DefenceCallList:
    """Return the defence-call containers of one term."""

    return service.list_defence_calls(
        actor,
        term_id=term_id,
        search=search,
        status=record_status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/degrees",
    response_model=DegreeList,
    summary="List degrees",
)
def list_degrees(
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DegreeList:
    """Return all degrees."""

    return service.list_degrees(
        actor,
        search=search,
        status=record_status,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/degrees",
    response_model=DegreeRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a degree",
)
def create_degree(
    payload: DegreeCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DegreeRead:
    """Create an undergraduate or master degree."""

    return service.create_degree(actor, payload, context)


@router.get(
    "/degrees/{degree_id}",
    response_model=DegreeRead,
    summary="Read a degree",
)
def get_degree(
    degree_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
) -> DegreeRead:
    """Return one degree."""

    return service.get_degree(actor, degree_id)


@router.patch(
    "/degrees/{degree_id}",
    response_model=DegreeRead,
    summary="Update or disable a degree",
)
def update_degree(
    degree_id: str,
    payload: DegreeUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DegreeRead:
    """Update a degree using its current optimistic version."""

    return service.update_degree(
        actor,
        degree_id=degree_id,
        changes=payload.model_dump(exclude_unset=True, exclude={"version"}),
        version=payload.version,
        context=context,
    )


@router.get(
    "/knowledge-areas",
    response_model=KnowledgeAreaList,
    summary="List knowledge areas",
)
def list_knowledge_areas(
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> KnowledgeAreaList:
    """Return knowledge areas."""

    return service.list_knowledge_areas(
        actor,
        search=search,
        status=record_status,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/knowledge-areas",
    response_model=KnowledgeAreaRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a knowledge area",
)
def create_knowledge_area(
    payload: KnowledgeAreaCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> KnowledgeAreaRead:
    """Create an area of knowledge."""

    return service.create_knowledge_area(actor, payload, context)


@router.get(
    "/knowledge-areas/{area_id}",
    response_model=KnowledgeAreaRead,
    summary="Read a knowledge area",
)
def get_knowledge_area(
    area_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
) -> KnowledgeAreaRead:
    """Return one knowledge area."""

    return service.get_knowledge_area(actor, area_id)


@router.patch(
    "/knowledge-areas/{area_id}",
    response_model=KnowledgeAreaRead,
    summary="Update or disable a knowledge area",
)
def update_knowledge_area(
    area_id: str,
    payload: KnowledgeAreaUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> KnowledgeAreaRead:
    """Update a knowledge area using its current optimistic version."""

    return service.update_knowledge_area(
        actor,
        area_id=area_id,
        changes=payload.model_dump(exclude_unset=True, exclude={"version"}),
        version=payload.version,
        context=context,
    )


@router.get(
    "/rooms",
    response_model=RoomList,
    summary="List rooms",
)
def list_rooms(
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RoomList:
    """Return defence rooms."""

    return service.list_rooms(
        actor,
        search=search,
        status=record_status,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/rooms",
    response_model=RoomRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a room",
)
def create_room(
    payload: RoomCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.ROOM_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> RoomRead:
    """Create a defence room with a simultaneous-defence limit."""

    return service.create_room(actor, payload, context)


@router.get(
    "/rooms/{room_id}",
    response_model=RoomRead,
    summary="Read a room",
)
def get_room(
    room_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
) -> RoomRead:
    """Return one room."""

    return service.get_room(actor, room_id)


@router.patch(
    "/rooms/{room_id}",
    response_model=RoomRead,
    summary="Update or disable a room",
)
def update_room(
    room_id: str,
    payload: RoomUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.ROOM_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> RoomRead:
    """Update a room using its current optimistic version."""

    return service.update_room(
        actor,
        room_id=room_id,
        changes=payload.model_dump(exclude_unset=True, exclude={"version"}),
        version=payload.version,
        context=context,
    )


@router.get(
    "/defence-calls",
    response_model=DefenceCallList,
    summary="List defence calls",
)
def list_defence_calls(
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    term_id: Annotated[str | None, Query(max_length=36)] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DefenceCallList:
    """Return defence calls, optionally filtered by term."""

    return service.list_defence_calls(
        actor,
        term_id=term_id,
        search=search,
        status=record_status,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/defence-calls",
    response_model=DefenceCallRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a defence call",
)
def create_defence_call(
    payload: DefenceCallCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DefenceCallRead:
    """Create the defence container for a term."""

    return service.create_defence_call(actor, payload, context)


@router.get(
    "/defence-calls/{call_id}",
    response_model=DefenceCallRead,
    summary="Read a defence call",
)
def get_defence_call(
    call_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
) -> DefenceCallRead:
    """Return one defence call."""

    return service.get_defence_call(actor, call_id)


@router.patch(
    "/defence-calls/{call_id}",
    response_model=DefenceCallRead,
    summary="Update or disable a defence call",
)
def update_defence_call(
    call_id: str,
    payload: DefenceCallUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.REFERENCE_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DefenceCallRead:
    """Update a defence call using its current optimistic version."""

    return service.update_defence_call(
        actor,
        call_id=call_id,
        changes=payload.model_dump(exclude_unset=True, exclude={"version"}),
        version=payload.version,
        context=context,
    )


@router.get(
    "/defence-calls/{call_id}/slot-patterns",
    response_model=DefenceSlotPatternList,
    summary="List a call's slot patterns",
)
def list_slot_patterns(
    call_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    limit: Annotated[int, Query(ge=1, le=10)] = 1,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DefenceSlotPatternList:
    """Return the current slot pattern for a call."""

    return service.list_slot_patterns(
        actor,
        call_id=call_id,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/defence-calls/{call_id}/slot-patterns",
    response_model=DefenceSlotPatternRead,
    summary="Create or replace a call's slot pattern",
)
def upsert_slot_pattern(
    call_id: str,
    payload: DefenceSlotPatternCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.SLOT_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DefenceSlotPatternRead:
    """Generate concrete slots from the call's intensional pattern."""

    return service.upsert_slot_pattern(
        actor,
        call_id=call_id,
        payload=payload,
        context=context,
    )


@router.get(
    "/defence-calls/{call_id}/slots",
    response_model=DefenceSlotList,
    summary="List generated slots for a call",
)
def list_slots(
    call_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    slot_date: Annotated[date | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DefenceSlotList:
    """Return generated slots for one call, optionally filtered to one date."""

    return service.list_slots(
        actor,
        call_id=call_id,
        slot_date=slot_date,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/defence-calls/{call_id}/blackouts",
    response_model=RoomBlackoutList,
    summary="List room blackouts for a call",
)
def list_room_blackouts(
    call_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.REFERENCE_READ))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    room_id: Annotated[str | None, Query(max_length=36)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RoomBlackoutList:
    """Return slot-based room blackouts for a call."""

    return service.list_room_blackouts(
        actor,
        call_id=call_id,
        room_id=room_id,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/defence-calls/{call_id}/blackouts",
    response_model=RoomBlackoutCreateResult,
    status_code=status.HTTP_201_CREATED,
    summary="Create slot-based room blackouts",
)
def create_room_blackouts(
    call_id: str,
    payload: RoomBlackoutCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.BLACKOUT_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> RoomBlackoutCreateResult:
    """Black out selected slots, a whole day, or all generated call slots for a room."""

    return service.create_room_blackouts(
        actor,
        call_id=call_id,
        payload=payload,
        context=context,
    )


@router.post(
    "/defence-calls/{call_id}/blackouts/{blackout_id}/release",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Release a room blackout",
)
def release_room_blackout(
    call_id: str,
    blackout_id: str,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.BLACKOUT_WRITE))],
    service: Annotated[ReferenceDataService, Depends(get_reference_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> None:
    """Release one room blackout so the room becomes available again."""

    service.release_room_blackout(
        actor,
        call_id=call_id,
        blackout_id=blackout_id,
        context=context,
    )
