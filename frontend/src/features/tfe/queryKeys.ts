import type {
  CommitteeDefenceAppointmentFilter,
  CommitteeDefenceFilter,
  ConfidentialityStatus,
  RegistrarTaskStatus,
  ThesisProgressScope,
  TopicRequestStatus,
  ThesisTopicStatus,
} from "./api";

const tfeRoot = ["tfe"] as const;

type TopicRequestKeyOptions = {
  topicId?: string;
  status?: TopicRequestStatus;
  topicStatus?: ThesisTopicStatus;
  active?: boolean;
};

export const tfeKeys = {
  all: tfeRoot,
  topicRequestsAll: [...tfeRoot, "topic-requests"] as const,
  topicRequests: (
    workspace: "STUDENT" | "TEACHER",
    limit = 100,
    offset = 0,
    topicId?: string,
    status?: TopicRequestStatus,
    topicStatus?: ThesisTopicStatus,
    active?: boolean,
  ) => {
    const base = [
      ...tfeRoot,
      "topic-requests",
      workspace,
      limit,
      offset,
    ] as const;
    const extras = [topicId, status, topicStatus, active].filter(
      (value) => value !== undefined,
    );
    return extras.length ? ([...base, ...extras] as const) : base;
  },
  topicRequestsInfinite: (
    workspace: "STUDENT" | "TEACHER",
    limit: number,
    options: TopicRequestKeyOptions = {},
  ) =>
    [
      ...tfeRoot,
      "topic-requests",
      workspace,
      "infinite",
      limit,
      options.topicId ?? "",
      options.status ?? "",
      options.topicStatus ?? "",
      options.active ?? false,
    ] as const,
  thesisAll: [...tfeRoot, "thesis"] as const,
  thesis: (thesisId: string) => [...tfeRoot, "thesis", thesisId] as const,
  myThesis: [...tfeRoot, "my-thesis"] as const,
  thesesAll: [...tfeRoot, "theses"] as const,
  theses: (scope: ThesisProgressScope, limit = 100, offset = 0) =>
    [...tfeRoot, "theses", scope, limit, offset] as const,
  thesesInfinite: (
    scope: ThesisProgressScope,
    limit: number,
    filters: Record<string, string | boolean | undefined> = {},
  ) =>
    [...tfeRoot, "theses", scope, "infinite", limit, filters] as const,
  topics: (
    limit = 100,
    offset = 0,
    search = "",
    status: ThesisTopicStatus | "" = "",
    assigned: boolean | null = null,
  ) =>
    [...tfeRoot, "topics", limit, offset, search, status, assigned] as const,
  topic: (topicId: string) => [...tfeRoot, "topic", topicId] as const,
  studentTopics: (limit = 100, offset = 0, search = "") =>
    [...tfeRoot, "student-topics", limit, offset, search] as const,
  topicFormOptions: [...tfeRoot, "topic-form-options"] as const,
  overviewTopics: (
    limit = 100,
    offset = 0,
    search = "",
    degreeCode = "",
    confidentiality = "",
  ) =>
    [
      ...tfeRoot,
      "overview",
      "topics",
      limit,
      offset,
      search,
      degreeCode,
      confidentiality,
    ] as const,
  overviewTopicsInfinite: (
    limit: number,
    filters: Record<string, string | undefined>,
  ) =>
    [...tfeRoot, "overview", "topics", "infinite", limit, filters] as const,
  confidentialityAll: [...tfeRoot, "confidentiality"] as const,
  confidentiality: (
    status: ConfidentialityStatus,
    limit = 100,
    offset = 0,
  ) => [...tfeRoot, "confidentiality", status, limit, offset] as const,
  registrarAll: [...tfeRoot, "registrar"] as const,
  registrar: (status: RegistrarTaskStatus | "", limit = 100, offset = 0) =>
    [...tfeRoot, "registrar", status, limit, offset] as const,
  registrarImportTemplates: [...tfeRoot, "registrar", "import-templates"] as const,
  registrarImportsAll: [...tfeRoot, "registrar", "imports"] as const,
  registrarImports: (
    templateId: string,
    status: string,
    limit = 100,
    offset = 0,
  ) =>
    [
      ...tfeRoot,
      "registrar",
      "imports",
      templateId,
      status,
      limit,
      offset,
    ] as const,
  registrarImport: (batchId: string) =>
    [...tfeRoot, "registrar", "imports", batchId] as const,
  academicYears: (limit = 100, offset = 0) =>
    [...tfeRoot, "academic-years", limit, offset] as const,
  committeeDefenceAll: [...tfeRoot, "committee-defence"] as const,
  committeeDefence: (
    search: string,
    degreeId: string,
    callId: string,
    committee: CommitteeDefenceFilter,
    appointment: CommitteeDefenceAppointmentFilter,
    limit = 100,
    offset = 0,
  ) =>
    [
      ...tfeRoot,
      "committee-defence",
      search,
      degreeId,
      callId,
      committee,
      appointment,
      limit,
      offset,
    ] as const,
  committeeDefenceInfinite: (
    search: string,
    degreeId: string,
    callId: string,
    committee: CommitteeDefenceFilter,
    appointment: CommitteeDefenceAppointmentFilter,
    limit = 100,
  ) =>
    [
      ...tfeRoot,
      "committee-defence",
      "infinite",
      search,
      degreeId,
      callId,
      committee,
      appointment,
      limit,
    ] as const,
  committeeDefenceHistory: (thesisId: string) =>
    [...tfeRoot, "committee-defence", "history", thesisId] as const,
};
