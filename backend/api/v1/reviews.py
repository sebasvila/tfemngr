"""Evaluation-scheme administration, checks, advisor review, and approval endpoints."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.api.deps import (
    get_request_context,
    get_review_service,
    no_store,
    require_permission,
    require_permission_mutation,
)
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.roles import Permission
from backend.modules.reviews.schemas import (
    AdvisorEvaluationRead,
    AdvisorEvaluationSave,
    AdvisorEvaluationSubmit,
    ApprovalResultRead,
    ApproverReviewRead,
    ApproverSubmissionList,
    CheckDeclarationUpsert,
    CheckResultRead,
    EvaluationSchemeActivate,
    EvaluationSchemeCreate,
    EvaluationSchemeList,
    EvaluationSchemeRead,
    EvaluationSchemeUpdate,
    ExceptionalApprovalRequest,
    ExceptionalReviewRead,
    NormalApprovalRequest,
    PrivateNoticeUpdate,
    PrivateNoticeUpdateRead,
)
from backend.modules.reviews.service import ReviewService
from backend.shared.domain import DegreeLevel, EvaluationSchemeStatus

router = APIRouter(tags=["reviews"], dependencies=[Depends(no_store)])


@router.get(
    "/evaluation-schemes",
    response_model=EvaluationSchemeList,
    summary="List versioned evaluation schemes",
)
def list_evaluation_schemes(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.EVALUATION_SCHEME_READ)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    level: Annotated[DegreeLevel | None, Query()] = None,
    status: Annotated[EvaluationSchemeStatus | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> EvaluationSchemeList:
    return service.list_schemes(
        actor,
        level=level,
        status=status,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/evaluation-schemes/{scheme_id}",
    response_model=EvaluationSchemeRead,
    summary="Read a versioned evaluation scheme",
)
def get_evaluation_scheme(
    scheme_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.EVALUATION_SCHEME_READ)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
) -> EvaluationSchemeRead:
    return service.get_scheme(actor, scheme_id)


@router.post(
    "/admin/evaluation-schemes",
    response_model=EvaluationSchemeRead,
    status_code=201,
    summary="Create a draft evaluation scheme",
)
def create_evaluation_scheme(
    payload: EvaluationSchemeCreate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.EVALUATION_SCHEME_WRITE)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> EvaluationSchemeRead:
    return service.create_scheme(actor, payload, context)


@router.patch(
    "/admin/evaluation-schemes/{scheme_id}",
    response_model=EvaluationSchemeRead,
    summary="Update a draft evaluation scheme",
)
def update_evaluation_scheme(
    scheme_id: str,
    payload: EvaluationSchemeUpdate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.EVALUATION_SCHEME_WRITE)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> EvaluationSchemeRead:
    return service.update_scheme(actor, scheme_id, payload, context)


@router.post(
    "/admin/evaluation-schemes/{scheme_id}/activate",
    response_model=EvaluationSchemeRead,
    summary="Activate a draft evaluation scheme",
)
def activate_evaluation_scheme(
    scheme_id: str,
    payload: EvaluationSchemeActivate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.EVALUATION_SCHEME_WRITE)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> EvaluationSchemeRead:
    return service.activate_scheme(actor, scheme_id, payload, context)


@router.post(
    "/submission-versions/{version_id}/checks",
    response_model=CheckResultRead,
    summary="Record or update a check declaration",
)
def upsert_check(
    version_id: str,
    payload: CheckDeclarationUpsert,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.CHECK_RECORD)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> CheckResultRead:
    return service.upsert_check(actor, version_id, payload, context)


@router.put(
    "/submission-versions/{version_id}/evaluation",
    response_model=AdvisorEvaluationRead,
    summary="Save an advisor evaluation draft",
)
def save_evaluation(
    version_id: str,
    payload: AdvisorEvaluationSave,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SUBMISSION_REVIEW)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> AdvisorEvaluationRead:
    return service.save_evaluation(actor, version_id, payload, context)


@router.post(
    "/submission-versions/{version_id}/evaluation/submit",
    response_model=AdvisorEvaluationRead,
    summary="Submit a completed advisor evaluation",
)
def submit_evaluation(
    version_id: str,
    payload: AdvisorEvaluationSubmit,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SUBMISSION_REVIEW)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> AdvisorEvaluationRead:
    return service.submit_evaluation(actor, version_id, payload, context)


@router.put(
    "/submission-versions/{version_id}/private-notice",
    response_model=PrivateNoticeUpdateRead,
    summary="Save or clear the private approver notice",
)
def update_private_notice(
    version_id: str,
    payload: PrivateNoticeUpdate,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SUBMISSION_REVIEW)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> PrivateNoticeUpdateRead:
    return service.update_private_notice(actor, version_id, payload, context)


@router.get(
    "/approver/submissions",
    response_model=ApproverSubmissionList,
    summary="List submissions awaiting the current approver",
)
def list_approver_submissions(
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SUBMISSION_APPROVER_READ)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    call_id: Annotated[str | None, Query()] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ApproverSubmissionList:
    return service.list_approver_submissions(
        actor,
        call_id=call_id,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/submission-versions/{version_id}/review",
    response_model=ApproverReviewRead,
    summary="Read the current approver review context",
)
def get_review_context(
    version_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SUBMISSION_REVIEW)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ApproverReviewRead:
    return service.get_review_context(actor, version_id, context)


@router.post(
    "/submission-versions/{version_id}/approve",
    response_model=ApprovalResultRead,
    summary="Approve the active submission version for defence",
)
def approve_submission(
    version_id: str,
    payload: NormalApprovalRequest,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SUBMISSION_APPROVE)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ApprovalResultRead:
    return service.approve_normal(actor, version_id, payload, context)


@router.get(
    "/submission-versions/{version_id}/exceptional-review",
    response_model=ExceptionalReviewRead,
    summary="Read exceptional approval review context",
)
def get_exceptional_review_context(
    version_id: str,
    actor: Annotated[
        Actor,
        Depends(require_permission(Permission.SUBMISSION_EXCEPTIONAL_APPROVAL)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ExceptionalReviewRead:
    return service.get_exceptional_review_context(actor, version_id, context)


@router.post(
    "/submission-versions/{version_id}/exceptional-approval",
    response_model=ApprovalResultRead,
    summary="Approve the active submission version exceptionally",
)
def approve_submission_exceptionally(
    version_id: str,
    payload: ExceptionalApprovalRequest,
    actor: Annotated[
        Actor,
        Depends(require_permission_mutation(Permission.SUBMISSION_EXCEPTIONAL_APPROVAL)),
    ],
    service: Annotated[ReviewService, Depends(get_review_service)],
    context: Annotated[RequestContext, Depends(get_request_context)],
) -> ApprovalResultRead:
    return service.approve_exceptional(actor, version_id, payload, context)
