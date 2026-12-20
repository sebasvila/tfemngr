import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";

export type EvaluationSchemeRead = components["schemas"]["EvaluationSchemeRead"];
export type EvaluationSchemeList = components["schemas"]["EvaluationSchemeList"];
export type EvaluationSchemeSummaryRead =
  components["schemas"]["EvaluationSchemeSummaryRead"];
export type EvaluationSchemeCreate =
  components["schemas"]["EvaluationSchemeCreate"];
export type EvaluationSchemeUpdate =
  components["schemas"]["EvaluationSchemeUpdate"];
export type EvaluationSchemeActivate =
  components["schemas"]["EvaluationSchemeActivate"];
export type DegreeLevel = components["schemas"]["DegreeLevel"];
export type EvaluationSchemeStatus = components["schemas"]["EvaluationSchemeStatus"];

export async function listEvaluationSchemes({
  level,
  status,
  limit = 100,
  offset = 0,
}: {
  level?: DegreeLevel;
  status?: EvaluationSchemeStatus;
  limit?: number;
  offset?: number;
} = {}) {
  return unwrap(
    await api.GET("/api/v1/evaluation-schemes", {
      params: {
        query: {
          level,
          status,
          limit,
          offset,
        },
      },
    }),
  );
}

export async function getEvaluationScheme(schemeId: string) {
  return unwrap(
    await api.GET("/api/v1/evaluation-schemes/{scheme_id}", {
      params: { path: { scheme_id: schemeId } },
    }),
  );
}

export async function createEvaluationScheme(body: EvaluationSchemeCreate) {
  return unwrap(
    await api.POST("/api/v1/admin/evaluation-schemes", {
      body,
    }),
  );
}

export async function updateEvaluationScheme(
  schemeId: string,
  body: EvaluationSchemeUpdate,
) {
  return unwrap(
    await api.PATCH("/api/v1/admin/evaluation-schemes/{scheme_id}", {
      params: { path: { scheme_id: schemeId } },
      body,
    }),
  );
}

export async function activateEvaluationScheme(
  schemeId: string,
  body: EvaluationSchemeActivate,
) {
  return unwrap(
    await api.POST("/api/v1/admin/evaluation-schemes/{scheme_id}/activate", {
      params: { path: { scheme_id: schemeId } },
      body,
    }),
  );
}

export type ApproverSubmissionList =
  components["schemas"]["ApproverSubmissionList"];
export type ApproverSubmissionRead =
  components["schemas"]["ApproverSubmissionRead"];
export type ApproverReviewRead = components["schemas"]["ApproverReviewRead"];
export type CheckDeclarationUpsert =
  components["schemas"]["CheckDeclarationUpsert"];
export type CheckResultRead = components["schemas"]["CheckResultRead"];
export type CheckOutcome = components["schemas"]["CheckOutcome"];
export type SubmissionCheckType = components["schemas"]["SubmissionCheckType"];
export type AdvisorEvaluationRead =
  components["schemas"]["AdvisorEvaluationRead"];
export type AdvisorEvaluationSave =
  components["schemas"]["AdvisorEvaluationSave"];
export type AdvisorEvaluationSubmit =
  components["schemas"]["AdvisorEvaluationSubmit"];
export type PrivateApproverNoticeRead =
  components["schemas"]["PrivateApproverNoticeRead"];
export type PrivateNoticeUpdate =
  components["schemas"]["PrivateNoticeUpdate"];
export type PrivateNoticeUpdateRead =
  components["schemas"]["PrivateNoticeUpdateRead"];
export type ExceptionalReviewRead =
  components["schemas"]["ExceptionalReviewRead"];
export type ExceptionalApprovalRequest =
  components["schemas"]["ExceptionalApprovalRequest"];
export type ExceptionalApprovalReasonCategory =
  components["schemas"]["ExceptionalApprovalReasonCategory"];
export type ApprovalResultRead = components["schemas"]["ApprovalResultRead"];
export type NormalApprovalRequest =
  components["schemas"]["NormalApprovalRequest"];

export async function listApproverSubmissions({
  callId,
  limit = 25,
  offset = 0,
}: {
  callId?: string;
  limit?: number;
  offset?: number;
} = {}): Promise<ApproverSubmissionList> {
  return unwrap(
    await api.GET("/api/v1/approver/submissions", {
      params: {
        query: { call_id: callId || undefined, limit, offset },
      },
    }),
  );
}

export async function getReviewContext(
  versionId: string,
): Promise<ApproverReviewRead> {
  return unwrap(
    await api.GET("/api/v1/submission-versions/{version_id}/review", {
      params: { path: { version_id: versionId } },
    }),
  );
}

export async function upsertCheck(
  versionId: string,
  body: CheckDeclarationUpsert,
): Promise<CheckResultRead> {
  return unwrap(
    await api.POST("/api/v1/submission-versions/{version_id}/checks", {
      params: { path: { version_id: versionId } },
      body,
    }),
  );
}

export async function saveEvaluation(
  versionId: string,
  body: AdvisorEvaluationSave,
): Promise<AdvisorEvaluationRead> {
  return unwrap(
    await api.PUT("/api/v1/submission-versions/{version_id}/evaluation", {
      params: { path: { version_id: versionId } },
      body,
    }),
  );
}

export async function submitEvaluation(
  versionId: string,
  body: AdvisorEvaluationSubmit,
): Promise<AdvisorEvaluationRead> {
  return unwrap(
    await api.POST("/api/v1/submission-versions/{version_id}/evaluation/submit", {
      params: { path: { version_id: versionId } },
      body,
    }),
  );
}

export async function updatePrivateNotice(
  versionId: string,
  body: PrivateNoticeUpdate,
): Promise<PrivateNoticeUpdateRead> {
  return unwrap(
    await api.PUT("/api/v1/submission-versions/{version_id}/private-notice", {
      params: { path: { version_id: versionId } },
      body,
    }),
  );
}

export async function approveSubmission(
  versionId: string,
  body: NormalApprovalRequest,
): Promise<ApprovalResultRead> {
  return unwrap(
    await api.POST("/api/v1/submission-versions/{version_id}/approve", {
      params: { path: { version_id: versionId } },
      body,
    }),
  );
}

export async function getExceptionalReviewContext(
  versionId: string,
): Promise<ExceptionalReviewRead> {
  return unwrap(
    await api.GET("/api/v1/submission-versions/{version_id}/exceptional-review", {
      params: { path: { version_id: versionId } },
    }),
  );
}

export async function approveSubmissionExceptionally(
  versionId: string,
  body: ExceptionalApprovalRequest,
): Promise<ApprovalResultRead> {
  return unwrap(
    await api.POST("/api/v1/submission-versions/{version_id}/exceptional-approval", {
      params: { path: { version_id: versionId } },
      body,
    }),
  );
}
