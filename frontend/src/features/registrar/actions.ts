import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { downloadCsv } from "./imports";

type RegistrarActionsRead = components["schemas"]["RegistrarActionsRead"];
type RegistrarEligibilityRecord = components["schemas"]["RegistrarEligibilityRecord"];
type RegistrarEnrolmentConfirm = components["schemas"]["RegistrarEnrolmentConfirm"];
type RegistrarUninscription = components["schemas"]["RegistrarUninscription"];
type ThesisAttemptCancel = components["schemas"]["ThesisAttemptCancel"];
type TermList = components["schemas"]["TermList"];
type DefenceCallList = components["schemas"]["DefenceCallList"];

export async function getRegistrarActions(
  thesisId: string,
): Promise<RegistrarActionsRead> {
  return unwrap(
    await api.GET("/api/v1/registrar/theses/{thesis_id}/actions", {
      params: { path: { thesis_id: thesisId } },
    }),
  );
}

export async function recordRegistrarEligibility(
  thesisId: string,
  body: RegistrarEligibilityRecord,
) {
  return unwrap(
    await api.POST("/api/v1/registrar/theses/{thesis_id}/eligibility", {
      params: { path: { thesis_id: thesisId } },
      body,
    }),
  );
}

export async function uninscribeThesis(
  thesisId: string,
  body: RegistrarUninscription,
) {
  return unwrap(
    await api.POST("/api/v1/registrar/theses/{thesis_id}/uninscription", {
      params: { path: { thesis_id: thesisId } },
      body,
    }),
  );
}

export async function confirmRegistrarEnrolment(
  thesisId: string,
  body: RegistrarEnrolmentConfirm,
) {
  return unwrap(
    await api.POST("/api/v1/registrar/theses/{thesis_id}/enrolment-confirmations", {
      params: { path: { thesis_id: thesisId } },
      body,
    }),
  );
}

export async function cancelRegistrarAttempt(
  attemptId: string,
  body: ThesisAttemptCancel,
) {
  return unwrap(
    await api.POST("/api/v1/attempts/{attempt_id}/cancel", {
      params: { path: { attempt_id: attemptId } },
      body,
    }),
  );
}

export async function listTerms(): Promise<TermList> {
  return unwrap(
    await api.GET("/api/v1/terms", {
      params: { query: { limit: 100, offset: 0, status: "ACTIVE" } },
    }),
  );
}

export async function listCallsForTerm(termId: string): Promise<DefenceCallList> {
  return unwrap(
    await api.GET("/api/v1/terms/{term_id}/calls", {
      params: {
        path: { term_id: termId },
        query: { limit: 100, offset: 0, status: "ACTIVE" },
      },
    }),
  );
}

export async function downloadInscriptionCandidates(): Promise<void> {
  await downloadCsv("/api/v1/registrar/inscription-candidates.csv");
}

export async function downloadEligibilityCandidates(termId: string): Promise<void> {
  await downloadCsv(
    `/api/v1/registrar/terms/${encodeURIComponent(termId)}/eligibility-candidates.csv`,
  );
}

export async function downloadEnrolmentCandidates(
  termId: string,
  callId: string,
): Promise<void> {
  const query = new URLSearchParams({ call_id: callId });
  await downloadCsv(
    `/api/v1/registrar/terms/${encodeURIComponent(termId)}/enrolment-candidates.csv?${query.toString()}`,
  );
}
