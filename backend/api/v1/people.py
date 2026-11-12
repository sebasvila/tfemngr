"""Student, teacher, and external-person endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from backend.api.deps import (
    get_people_service,
    get_request_context,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.people.schemas import (
    ExternalPersonCreate,
    ExternalPersonList,
    ExternalPersonRead,
    ExternalPersonUpdate,
    StudentCreate,
    StudentList,
    StudentRead,
    StudentUpdate,
    TeacherCreate,
    TeacherList,
    TeacherRead,
    TeacherUpdate,
)
from backend.modules.people.service import PeopleService
from backend.shared.domain import RecordStatus

router = APIRouter(
    tags=["people"],
    dependencies=[Depends(no_store)],
)


@router.get(
    "/teachers",
    response_model=TeacherList,
    summary="List teachers",
)
def list_teachers(
    actor: Annotated[Actor, Depends(require_permission(Permission.PEOPLE_READ))],
    service: Annotated[PeopleService, Depends(get_people_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    area_id: Annotated[str | None, Query(max_length=36)] = None,
    degree_id: Annotated[str | None, Query(max_length=36)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> TeacherList:
    """Return teachers with their knowledge areas and degrees taught."""

    return service.list_teachers(
        actor,
        search=search,
        status=record_status,
        area_id=area_id,
        degree_id=degree_id,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/teachers",
    response_model=TeacherRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a teacher",
)
def create_teacher(
    payload: TeacherCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.PEOPLE_WRITE))],
    service: Annotated[PeopleService, Depends(get_people_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TeacherRead:
    """Create a teacher profile, optionally linked to an existing account."""

    return service.create_teacher(actor, payload, context)


@router.get(
    "/teachers/{teacher_id}",
    response_model=TeacherRead,
    summary="Read a teacher",
)
def get_teacher(
    teacher_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.PEOPLE_READ))],
    service: Annotated[PeopleService, Depends(get_people_service)],
) -> TeacherRead:
    """Return one teacher profile."""

    return service.get_teacher(actor, teacher_id)


@router.patch(
    "/teachers/{teacher_id}",
    response_model=TeacherRead,
    summary="Update or disable a teacher",
)
def update_teacher(
    teacher_id: str,
    payload: TeacherUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.PEOPLE_WRITE))],
    service: Annotated[PeopleService, Depends(get_people_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> TeacherRead:
    """Update a teacher using the current optimistic version."""

    return service.update_teacher(
        actor,
        teacher_id=teacher_id,
        changes=payload.model_dump(exclude_unset=True, exclude={"version"}),
        version=payload.version,
        context=context,
    )


@router.get(
    "/students",
    response_model=StudentList,
    summary="List students",
)
def list_students(
    actor: Annotated[Actor, Depends(require_permission(Permission.PEOPLE_READ))],
    service: Annotated[PeopleService, Depends(get_people_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    degree_id: Annotated[str | None, Query(max_length=36)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> StudentList:
    """Return students, optionally filtered by degree."""

    return service.list_students(
        actor,
        search=search,
        status=record_status,
        degree_id=degree_id,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/students",
    response_model=StudentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a student",
)
def create_student(
    payload: StudentCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.PEOPLE_WRITE))],
    service: Annotated[PeopleService, Depends(get_people_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> StudentRead:
    """Create a student onboarding record, optionally linked to an account."""

    return service.create_student(actor, payload, context)


@router.get(
    "/students/{student_id}",
    response_model=StudentRead,
    summary="Read a student",
)
def get_student(
    student_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.PEOPLE_READ))],
    service: Annotated[PeopleService, Depends(get_people_service)],
) -> StudentRead:
    """Return one student profile."""

    return service.get_student(actor, student_id)


@router.patch(
    "/students/{student_id}",
    response_model=StudentRead,
    summary="Update or disable a student",
)
def update_student(
    student_id: str,
    payload: StudentUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.PEOPLE_WRITE))],
    service: Annotated[PeopleService, Depends(get_people_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> StudentRead:
    """Update a student using the current optimistic version."""

    return service.update_student(
        actor,
        student_id=student_id,
        changes=payload.model_dump(exclude_unset=True, exclude={"version"}),
        version=payload.version,
        context=context,
    )


@router.get(
    "/external-persons",
    response_model=ExternalPersonList,
    summary="List external persons",
)
def list_external_persons(
    actor: Annotated[Actor, Depends(require_permission(Permission.PEOPLE_READ))],
    service: Annotated[PeopleService, Depends(get_people_service)],
    search: Annotated[str | None, Query(max_length=200)] = None,
    record_status: Annotated[RecordStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ExternalPersonList:
    """Return external advisors; these records never have accounts."""

    return service.list_external_persons(
        actor,
        search=search,
        status=record_status,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/external-persons",
    response_model=ExternalPersonRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create an external person",
)
def create_external_person(
    payload: ExternalPersonCreate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.PEOPLE_WRITE))],
    service: Annotated[PeopleService, Depends(get_people_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ExternalPersonRead:
    """Record an external advisor without creating an account."""

    return service.create_external_person(actor, payload, context)


@router.get(
    "/external-persons/{person_id}",
    response_model=ExternalPersonRead,
    summary="Read an external person",
)
def get_external_person(
    person_id: str,
    actor: Annotated[Actor, Depends(require_permission(Permission.PEOPLE_READ))],
    service: Annotated[PeopleService, Depends(get_people_service)],
) -> ExternalPersonRead:
    """Return one external person."""

    return service.get_external_person(actor, person_id)


@router.patch(
    "/external-persons/{person_id}",
    response_model=ExternalPersonRead,
    summary="Update or disable an external person",
)
def update_external_person(
    person_id: str,
    payload: ExternalPersonUpdate,
    actor: Annotated[Actor, Depends(require_permission_mutation(Permission.PEOPLE_WRITE))],
    service: Annotated[PeopleService, Depends(get_people_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ExternalPersonRead:
    """Update an external person using the current optimistic version."""

    return service.update_external_person(
        actor,
        person_id=person_id,
        changes=payload.model_dump(exclude_unset=True, exclude={"version"}),
        version=payload.version,
        context=context,
    )
