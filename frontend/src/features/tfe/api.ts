import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";

type ThesisRead = components["schemas"]["ThesisRead"];
export type ConfidentialityStatus = components["schemas"]["ConfidentialityStatus"];
export type RegistrarTaskStatus = components["schemas"]["RegistrarTaskStatus"];
export type ThesisProgressScope = components["schemas"]["ThesisProgressScope"];

export type TopicRequestWorkspace = "STUDENT" | "TEACHER";

type PageOptions = { limit?: number; offset?: number };

export async function listTopicRequests(
  workspace: TopicRequestWorkspace,
  { limit = 100, offset = 0 }: PageOptions = {},
) {
  return unwrap(
    await api.GET("/api/v1/topic-requests", {
      params: { query: { workspace, limit, offset } },
    }),
  );
}

export async function getThesis(thesisId: string) {
  return unwrap(
    await api.GET("/api/v1/theses/{thesis_id}", {
      params: { path: { thesis_id: thesisId } },
    }),
  );
}

export async function getMyThesis() {
  return (await unwrap(await api.GET("/api/v1/my-thesis"))) as ThesisRead | null;
}

export async function listTheses(
  scope: ThesisProgressScope,
  { limit = 100, offset = 0 }: PageOptions = {},
) {
  return unwrap(
    await api.GET("/api/v1/tfe-overview/theses", {
      params: { query: { scope, limit, offset } },
    }),
  );
}

export async function listTopics({ limit = 100, offset = 0 }: PageOptions = {}) {
  return unwrap(
    await api.GET("/api/v1/topics", {
      params: { query: { limit, offset } },
    }),
  );
}

export async function getTopicFormOptions() {
  return unwrap(await api.GET("/api/v1/topics/form-options"));
}

export async function listOverviewTopics({
  limit = 100,
  offset = 0,
}: PageOptions = {}) {
  return unwrap(
    await api.GET("/api/v1/tfe-overview/topics", {
      params: { query: { limit, offset } },
    }),
  );
}

export async function listConfidentialityRequests(
  status: ConfidentialityStatus,
  { limit = 100, offset = 0 }: PageOptions = {},
) {
  return unwrap(
    await api.GET("/api/v1/confidentiality-requests", {
      params: { query: { status, limit, offset } },
    }),
  );
}

export async function listRegistrarTasks(
  status: RegistrarTaskStatus | "",
  { limit = 100, offset = 0 }: PageOptions = {},
) {
  return unwrap(
    await api.GET("/api/v1/registrar/tasks", {
      params: { query: { status: status || undefined, limit, offset } },
    }),
  );
}

export async function listAcademicYears({
  limit = 100,
  offset = 0,
}: PageOptions = {}) {
  return unwrap(
    await api.GET("/api/v1/academic-years", {
      params: { query: { limit, offset } },
    }),
  );
}
