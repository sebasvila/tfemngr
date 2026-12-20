import { ApiRequestError, api, isApiProblem } from "../../api/client";
import { downloadFile, unwrap } from "../../api/request";
import type { components } from "../../api/schema";

export type SubmissionRead = components["schemas"]["SubmissionRead"];
export type SubmissionVersionRead = components["schemas"]["SubmissionVersionRead"];
export type SubmissionVersionList = components["schemas"]["SubmissionVersionList"];
export type SubmissionFileRead = components["schemas"]["SubmissionFileRead"];
export type SubmissionFileKind = components["schemas"]["SubmissionFileKind"];
export type SubmissionUploadResultRead =
  components["schemas"]["SubmissionUploadResultRead"];
export type SubmissionStatus = components["schemas"]["SubmissionStatus"];
export type ThesisAttemptRead = components["schemas"]["ThesisAttemptRead"];

export async function getAttempt(attemptId: string): Promise<ThesisAttemptRead> {
  return unwrap(
    await api.GET("/api/v1/attempts/{attempt_id}", {
      params: { path: { attempt_id: attemptId } },
    }),
  );
}

export async function getAttemptSubmission(
  attemptId: string,
): Promise<SubmissionRead | null> {
  const result = await api.GET("/api/v1/attempts/{attempt_id}/submission", {
    params: { path: { attempt_id: attemptId } },
  });
  if (result.response.ok) {
    return result.data as SubmissionRead;
  }
  if (result.response.status === 404) {
    return null;
  }
  throw new ApiRequestError(
    result.response.status,
    isApiProblem(result.error) ? result.error : undefined,
  );
}

export async function getSubmission(submissionId: string): Promise<SubmissionRead> {
  return unwrap(
    await api.GET("/api/v1/submissions/{submission_id}", {
      params: { path: { submission_id: submissionId } },
    }),
  );
}

export async function listSubmissionVersions(
  submissionId: string,
  { limit = 100, offset = 0 }: { limit?: number; offset?: number } = {},
): Promise<SubmissionVersionList> {
  return unwrap(
    await api.GET("/api/v1/submissions/{submission_id}/versions", {
      params: {
        path: { submission_id: submissionId },
        query: { limit, offset },
      },
    }),
  );
}

export async function uploadSubmission(
  attemptId: string,
  {
    manuscript,
    auxiliary,
    expectedActiveVersionId,
    idempotencyKey,
  }: {
    manuscript: File;
    auxiliary?: File | null;
    expectedActiveVersionId?: string | null;
    idempotencyKey: string;
  },
): Promise<SubmissionUploadResultRead> {
  const form = new FormData();
  form.append("manuscript", manuscript);
  if (auxiliary) {
    form.append("auxiliary", auxiliary);
  }
  if (expectedActiveVersionId) {
    form.append("expected_active_version_id", expectedActiveVersionId);
  }
  return unwrap(
    await api.POST("/api/v1/attempts/{attempt_id}/submissions", {
      params: {
        path: { attempt_id: attemptId },
        header: { "Idempotency-Key": idempotencyKey },
      },
      body: form as unknown as {
        manuscript: string;
        auxiliary?: string;
        expected_active_version_id?: string;
      },
    }),
  );
}

export async function downloadSubmissionFile(
  versionId: string,
  fileKind: SubmissionFileKind,
  filename?: string,
): Promise<void> {
  await downloadFile(
    `/api/v1/submission-versions/${encodeURIComponent(versionId)}/files/${encodeURIComponent(fileKind)}`,
    filename ?? `${fileKind.toLowerCase()}.bin`,
  );
}
