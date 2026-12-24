"""Scheduling run and defence appointment read endpoints."""

from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Header, Query, Response, status

from backend.api.deps import (
    get_request_context,
    get_scheduling_service,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.scheduling.schemas import (
    AppointmentCancel,
    AppointmentConfirm,
    AppointmentMove,
    AppointmentReschedule,
    AppointmentTargetSlotList,
    DefenceAppointmentList,
    DefenceAppointmentRead,
    MyDefenceAppointmentList,
    SchedulingConsoleRead,
    SchedulingRunConfirm,
    SchedulingRunCreate,
    SchedulingRunList,
    SchedulingRunRead,
)
from backend.modules.scheduling.service import SchedulingService
from backend.shared.domain import DefenceAppointmentState, SchedulingRunStatus

router = APIRouter(tags=["scheduling"], dependencies=[Depends(no_store)])


@router.get(
    "/scheduling-console",
    response_model=SchedulingConsoleRead,
    summary="Read initial scheduling console data for the default call",
)
def get_scheduling_console(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SCHEDULING_MANAGE_READ)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
) -> SchedulingConsoleRead:
    return service.get_console(actor)


@router.post(
    "/defence-calls/{call_id}/scheduling-runs",
    response_model=SchedulingRunRead,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Request a scheduling run for a call or one attempt",
)
def create_scheduling_run(
    call_id: str,
    payload: SchedulingRunCreate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SCHEDULING_RUN)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> SchedulingRunRead:
    return service.create_run(actor, call_id, payload, context)


@router.get(
    "/scheduling-runs/{run_id}",
    response_model=SchedulingRunRead,
    summary="Read a scheduling run",
)
def get_scheduling_run(
    run_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SCHEDULING_MANAGE_READ)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
) -> SchedulingRunRead:
    return service.get_run(actor, run_id)


@router.post(
    "/scheduling-runs/{run_id}/confirm",
    response_model=SchedulingRunRead,
    summary="Bulk-confirm a scheduling run",
)
def confirm_scheduling_run(
    run_id: str,
    payload: SchedulingRunConfirm,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SCHEDULING_CONFIRM)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> SchedulingRunRead:
    return service.confirm_run(actor, run_id, payload, context)


@router.post(
    "/defence-appointments/{appointment_id}/confirm",
    response_model=DefenceAppointmentRead,
    summary="Confirm a provisional defence appointment",
)
def confirm_defence_appointment(
    appointment_id: str,
    payload: AppointmentConfirm,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SCHEDULING_CONFIRM)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DefenceAppointmentRead:
    return service.confirm_appointment(actor, appointment_id, payload, context)


@router.get(
    "/defence-appointments/{appointment_id}/target-slots",
    response_model=AppointmentTargetSlotList,
    summary="List candidate target slots for an appointment",
)
def list_appointment_target_slots(
    appointment_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SCHEDULING_READ)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    slot_date: Annotated[date | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> AppointmentTargetSlotList:
    return service.list_target_slots(
        actor,
        appointment_id,
        slot_date=slot_date,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/defence-appointments/{appointment_id}/move",
    response_model=DefenceAppointmentRead,
    summary="Move a provisional defence appointment",
)
def move_defence_appointment(
    appointment_id: str,
    payload: AppointmentMove,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SCHEDULING_MOVE)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DefenceAppointmentRead:
    return service.move_appointment(actor, appointment_id, payload, context)


@router.post(
    "/defence-appointments/{appointment_id}/reschedule",
    response_model=DefenceAppointmentRead,
    summary="Reschedule a confirmed defence appointment",
)
def reschedule_defence_appointment(
    appointment_id: str,
    payload: AppointmentReschedule,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SCHEDULING_RESCHEDULE)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DefenceAppointmentRead:
    return service.reschedule_appointment(actor, appointment_id, payload, context)


@router.post(
    "/defence-appointments/{appointment_id}/cancel",
    response_model=DefenceAppointmentRead,
    summary="Cancel a defence appointment",
)
def cancel_defence_appointment(
    appointment_id: str,
    payload: AppointmentCancel,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SCHEDULING_MOVE)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> DefenceAppointmentRead:
    return service.cancel_appointment(actor, appointment_id, payload, context)


@router.get(
    "/me/defence-appointments",
    response_model=MyDefenceAppointmentList,
    summary="List the caller's confirmed defence appointments",
)
def list_my_defence_appointments(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SCHEDULING_READ)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MyDefenceAppointmentList:
    return service.list_my_appointments(actor, limit=limit, offset=offset)


@router.get(
    "/me/defence-agenda",
    response_model=MyDefenceAppointmentList,
    summary="List the teacher's confirmed TFE duty agenda",
)
def list_my_defence_agenda(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SCHEDULING_READ)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MyDefenceAppointmentList:
    return service.list_my_agenda(actor, limit=limit, offset=offset)


@router.get(
    "/me/defence-agenda.ics",
    response_class=Response,
    responses={
        200: {
            "description": "Authenticated iCalendar export of the teacher duty agenda",
            "content": {"text/calendar": {"schema": {"type": "string"}}},
        },
        304: {"description": "Not modified for the presented ETag"},
    },
    summary="Download the teacher's confirmed TFE duty agenda as iCalendar",
)
def download_my_defence_agenda_ics(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SCHEDULING_READ)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    if_none_match: Annotated[str | None, Header(alias="If-None-Match")] = None,
) -> Response:
    download = service.download_my_agenda_ics(actor, if_none_match=if_none_match)
    headers = {
        "ETag": download.etag,
        "Cache-Control": "private, no-cache",
        "X-Content-Type-Options": "nosniff",
    }
    if download.not_modified:
        return Response(status_code=status.HTTP_304_NOT_MODIFIED, headers=headers)
    headers["Content-Disposition"] = f'attachment; filename="{download.filename}"'
    return Response(
        content=download.content,
        media_type="text/calendar",
        headers=headers,
    )


@router.get(
    "/defence-calls/{call_id}/scheduling-runs",
    response_model=SchedulingRunList,
    summary="List scheduling runs for a defence call",
)
def list_scheduling_runs(
    call_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SCHEDULING_MANAGE_READ)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    run_status: Annotated[
        SchedulingRunStatus | None,
        Query(alias="status"),
    ] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SchedulingRunList:
    return service.list_runs(
        actor,
        call_id=call_id,
        status=run_status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/defence-calls/{call_id}/appointments",
    response_model=DefenceAppointmentList,
    summary="Read a defence call schedule",
)
def list_defence_appointments(
    call_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SCHEDULING_READ)),
    ],
    service: Annotated[SchedulingService, Depends(get_scheduling_service)],
    slot_date: Annotated[date | None, Query()] = None,
    appointment_state: Annotated[
        DefenceAppointmentState | None,
        Query(alias="state"),
    ] = None,
    room_id: Annotated[str | None, Query(max_length=36)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DefenceAppointmentList:
    return service.list_appointments(
        actor,
        call_id=call_id,
        slot_date=slot_date,
        appointment_state=appointment_state,
        room_id=room_id,
        limit=limit,
        offset=offset,
    )
