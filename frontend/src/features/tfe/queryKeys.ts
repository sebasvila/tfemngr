import type {
  CommitteeDefenceAppointmentFilter,
  CommitteeDefenceFilter,
  ConfidentialityStatus,
  RegistrarTaskStatus,
  ThesisProgressScope,
} from "./api";

const tfeRoot = ["tfe"] as const;

export const tfeKeys = {
  all: tfeRoot,
  topicRequestsAll: [...tfeRoot, "topic-requests"] as const,
  topicRequests: (
    workspace: "STUDENT" | "TEACHER",
    limit = 100,
    offset = 0,
    topicId?: string,
  ) =>
    topicId === undefined
      ? ([...tfeRoot, "topic-requests", workspace, limit, offset] as const)
      : ([
          ...tfeRoot,
          "topic-requests",
          workspace,
          limit,
          offset,
          topicId,
        ] as const),
  thesisAll: [...tfeRoot, "thesis"] as const,
  thesis: (thesisId: string) => [...tfeRoot, "thesis", thesisId] as const,
  myThesis: [...tfeRoot, "my-thesis"] as const,
  thesesAll: [...tfeRoot, "theses"] as const,
  theses: (scope: ThesisProgressScope, limit = 100, offset = 0) =>
    [...tfeRoot, "theses", scope, limit, offset] as const,
  topics: (limit = 100, offset = 0) =>
    [...tfeRoot, "topics", limit, offset] as const,
  topic: (topicId: string) => [...tfeRoot, "topic", topicId] as const,
  studentTopics: (limit = 100, offset = 0) =>
    [...tfeRoot, "student-topics", limit, offset] as const,
  topicFormOptions: [...tfeRoot, "topic-form-options"] as const,
  overviewTopics: (limit = 100, offset = 0) =>
    [...tfeRoot, "overview", "topics", limit, offset] as const,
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
    limit = 500,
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
  committeeDefenceHistory: (thesisId: string) =>
    [...tfeRoot, "committee-defence", "history", thesisId] as const,
};
