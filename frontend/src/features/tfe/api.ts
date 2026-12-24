import { api } from "../../api/client";
import { unwrap, unwrapVoid } from "../../api/request";
import type { components } from "../../api/schema";

type ThesisRead = components["schemas"]["ThesisRead"];
export type ConfidentialityStatus = components["schemas"]["ConfidentialityStatus"];
export type RegistrarTaskStatus = components["schemas"]["RegistrarTaskStatus"];
export type ThesisProgressScope = components["schemas"]["ThesisProgressScope"];
export type TopicRequestStatus = components["schemas"]["TopicRequestStatus"];
export type ThesisTopicStatus = components["schemas"]["ThesisTopicStatus"];
export type ThesisVisibleState = components["schemas"]["ThesisVisibleState"];
export type DefenceCallKind = components["schemas"]["DefenceCallKind"];
export type OverviewConfidentialityFilter =
  components["schemas"]["OverviewConfidentialityFilter"];
export type CommitteeDefenceFilter = components["schemas"]["CommitteeDefenceFilter"];
export type CommitteeDefenceAppointmentFilter =
  components["schemas"]["CommitteeDefenceAppointmentFilter"];
export type CommitteeDefenceList =
  components["schemas"]["CommitteeDefenceListRead"];
export type CommitteeDefenceHistory =
  components["schemas"]["CommitteeDefenceHistoryRead"];
export type TopicAdvisorGroup = components["schemas"]["TopicAdvisorGroup"];

export type CommitteeDefenceQuery = {
  search?: string;
  degreeId?: string;
  callId?: string;
  committee?: CommitteeDefenceFilter;
  appointment?: CommitteeDefenceAppointmentFilter;
  limit?: number;
  offset?: number;
};

export type TopicRequestWorkspace = "STUDENT" | "TEACHER";

type PageOptions = { limit?: number; offset?: number };
type TopicRequestOptions = PageOptions & {
  topicId?: string;
  status?: TopicRequestStatus;
  topicStatus?: ThesisTopicStatus;
  active?: boolean;
};
export type TopicListQuery = PageOptions & {
  search?: string;
  status?: ThesisTopicStatus;
  assigned?: boolean;
};
export type ThesisOverviewQuery = PageOptions & {
  search?: string;
  degreeCode?: string;
  confidentiality?: OverviewConfidentialityFilter;
  callKind?: DefenceCallKind;
  academicYearCode?: string;
  termCode?: string;
  noCall?: boolean;
  visibleState?: ThesisVisibleState;
};
export type OverviewTopicQuery = PageOptions & {
  search?: string;
  degreeCode?: string;
  confidentiality?: OverviewConfidentialityFilter;
};

export async function listTopicRequests(
  workspace: TopicRequestWorkspace,
  {
    limit = 100,
    offset = 0,
    topicId,
    status,
    topicStatus,
    active,
  }: TopicRequestOptions = {},
) {
  return unwrap(
    await api.GET("/api/v1/topic-requests", {
      params: {
        query: {
          workspace,
          limit,
          offset,
          topic_id: topicId,
          status,
          topic_status: topicStatus,
          active: active || undefined,
        },
      },
    }),
  );
}

export async function getTopic(topicId: string) {
  return unwrap(
    await api.GET("/api/v1/topics/{topic_id}", {
      params: { path: { topic_id: topicId } },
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
  {
    limit = 100,
    offset = 0,
    search,
    degreeCode,
    confidentiality,
    callKind,
    academicYearCode,
    termCode,
    noCall,
    visibleState,
  }: ThesisOverviewQuery = {},
) {
  return unwrap(
    await api.GET("/api/v1/tfe-overview/theses", {
      params: {
        query: {
          scope,
          limit,
          offset,
          search: search || undefined,
          degree_code: degreeCode || undefined,
          confidentiality,
          call_kind: callKind || undefined,
          academic_year_code: academicYearCode || undefined,
          term_code: termCode || undefined,
          no_call: noCall || undefined,
          visible_state: visibleState || undefined,
        },
      },
    }),
  );
}

export async function listTopics({
  search,
  status,
  assigned,
  limit = 100,
  offset = 0,
}: TopicListQuery = {}) {
  return unwrap(
    await api.GET("/api/v1/topics", {
      params: {
        query: {
          search: search || undefined,
          status,
          assigned,
          limit,
          offset,
        },
      },
    }),
  );
}

export async function getTopicFormOptions() {
  return unwrap(await api.GET("/api/v1/topics/form-options"));
}

export async function listTopicAdvisorOptions({
  group,
  search,
  limit = 10,
  offset = 0,
}: {
  group: TopicAdvisorGroup;
  search?: string;
  limit?: number;
  offset?: number;
}) {
  return unwrap(
    await api.GET("/api/v1/topics/advisor-options", {
      params: {
        query: {
          group,
          search: search || undefined,
          limit,
          offset,
        },
      },
    }),
  );
}

export async function listCommitteeDefenceOverview({
  search,
  degreeId,
  callId,
  committee,
  appointment,
  limit = 100,
  offset = 0,
}: CommitteeDefenceQuery = {}): Promise<CommitteeDefenceList> {
  return unwrap(
    await api.GET("/api/v1/tfe-overview/committee-defence", {
      params: {
        query: {
          search: search || undefined,
          degree_id: degreeId || undefined,
          call_id: callId || undefined,
          committee,
          appointment,
          limit,
          offset,
        },
      },
    }),
  );
}

export async function getCommitteeDefenceHistory(
  thesisId: string,
): Promise<CommitteeDefenceHistory> {
  return unwrap(
    await api.GET("/api/v1/tfe-overview/committee-defence/{thesis_id}/history", {
      params: { path: { thesis_id: thesisId } },
    }),
  );
}

export async function listOverviewTopics({
  search,
  degreeCode,
  confidentiality,
  limit = 100,
  offset = 0,
}: OverviewTopicQuery = {}) {
  return unwrap(
    await api.GET("/api/v1/tfe-overview/topics", {
      params: {
        query: {
          search: search || undefined,
          degree_code: degreeCode || undefined,
          confidentiality,
          limit,
          offset,
        },
      },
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

export async function openTopic(topicId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/topics/{topic_id}/open", {
      params: { path: { topic_id: topicId } },
    }),
  );
}

export async function disableTopic(topicId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/topics/{topic_id}/disable", {
      params: { path: { topic_id: topicId } },
    }),
  );
}

export async function requestTopic(topicId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/topics/{topic_id}/requests", {
      params: { path: { topic_id: topicId } },
    }),
  );
}

export async function createTopic(
  body: components["schemas"]["TopicCreate"],
) {
  return unwrap(await api.POST("/api/v1/topics", { body }));
}

export async function updateTopic(
  topicId: string,
  body: components["schemas"]["TopicUpdate"],
) {
  return unwrap(
    await api.PATCH("/api/v1/topics/{topic_id}", {
      params: { path: { topic_id: topicId } },
      body,
    }),
  );
}

export async function createConfidentialityRequest(
  topicId: string,
  body: components["schemas"]["ConfidentialityRequestCreate"],
): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/topics/{topic_id}/confidentiality-requests", {
      params: { path: { topic_id: topicId } },
      body,
    }),
  );
}

export async function decideConfidentialityRequest(
  requestId: string,
  body: components["schemas"]["ConfidentialityDecision"],
): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/confidentiality-requests/{request_id}/decide", {
      params: { path: { request_id: requestId } },
      body,
    }),
  );
}

export async function completeRegistrarTask(
  taskId: string,
  body: components["schemas"]["RegistrarTaskComplete"],
): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/registrar/tasks/{task_id}/complete", {
      params: { path: { task_id: taskId } },
      body,
    }),
  );
}

export async function acceptThesisAgreement(thesisId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/theses/{thesis_id}/agreement/accept", {
      params: { path: { thesis_id: thesisId } },
    }),
  );
}

export async function rejectThesis(thesisId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/theses/{thesis_id}/reject", {
      params: { path: { thesis_id: thesisId } },
    }),
  );
}

export async function acceptTopicRequest(requestId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/topic-requests/{request_id}/accept", {
      params: { path: { request_id: requestId } },
    }),
  );
}

export async function rejectTopicRequest(requestId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/topic-requests/{request_id}/reject", {
      params: { path: { request_id: requestId } },
    }),
  );
}

export async function withdrawTopicRequest(requestId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/topic-requests/{request_id}/withdraw", {
      params: { path: { request_id: requestId } },
    }),
  );
}

export async function getTopicInactivitySetting() {
  return unwrap(await api.GET("/api/v1/admin/settings/topic-inactivity"));
}

export async function updateTopicInactivitySetting(
  body: components["schemas"]["TopicInactivitySettingUpdate"],
) {
  return unwrap(
    await api.PUT("/api/v1/admin/settings/topic-inactivity", { body }),
  );
}

export async function getDefendedRetentionSetting() {
  return unwrap(await api.GET("/api/v1/admin/settings/defended-retention"));
}

export async function updateDefendedRetentionSetting(
  body: components["schemas"]["DefendedRetentionSettingUpdate"],
) {
  return unwrap(
    await api.PUT("/api/v1/admin/settings/defended-retention", { body }),
  );
}

export async function getEmailSignature() {
  return unwrap(await api.GET("/api/v1/admin/settings/email-signature"));
}

export async function updateEmailSignature(
  body: components["schemas"]["EmailSignatureUpdate"],
) {
  return unwrap(
    await api.PUT("/api/v1/admin/settings/email-signature", { body }),
  );
}
