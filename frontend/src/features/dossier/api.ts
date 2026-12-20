import { api } from "../../api/client";
import { downloadFile, unwrap } from "../../api/request";
import type { components } from "../../api/schema";

export type DossierRead = components["schemas"]["DossierRead"];
export type SubmissionAccessLogList =
  components["schemas"]["SubmissionAccessLogList"];
export type SubmissionAccessLogRead =
  components["schemas"]["SubmissionAccessLogRead"];
export type SubmissionAccessKind =
  components["schemas"]["SubmissionAccessKind"];
export type SubmissionAccessRoleScope =
  components["schemas"]["SubmissionAccessRoleScope"];
export type SubmissionFileKind = components["schemas"]["SubmissionFileKind"];

export async function getDossier(attemptId: string): Promise<DossierRead> {
  return unwrap(
    await api.GET("/api/v1/attempts/{attempt_id}/dossier", {
      params: { path: { attempt_id: attemptId } },
    }),
  );
}

export async function downloadDossierFile(
  attemptId: string,
  fileKind: SubmissionFileKind,
  filename?: string,
): Promise<void> {
  await downloadFile(
    `/api/v1/attempts/${encodeURIComponent(attemptId)}/dossier/files/${encodeURIComponent(fileKind)}`,
    filename ?? `${fileKind.toLowerCase()}.bin`,
  );
}

export async function listAccessLog(
  versionId: string,
  {
    accessKind,
    roleScope,
    limit = 25,
    offset = 0,
  }: {
    accessKind?: SubmissionAccessKind | "";
    roleScope?: SubmissionAccessRoleScope | "";
    limit?: number;
    offset?: number;
  } = {},
): Promise<SubmissionAccessLogList> {
  return unwrap(
    await api.GET("/api/v1/submission-versions/{version_id}/access-log", {
      params: {
        path: { version_id: versionId },
        query: {
          access_kind: accessKind || undefined,
          role_scope: roleScope || undefined,
          limit,
          offset,
        },
      },
    }),
  );
}
