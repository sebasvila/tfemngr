const tfeRoot = ["tfe"] as const;

export const tfeKeys = {
  all: tfeRoot,
  topicRequestsAll: [...tfeRoot, "topic-requests"] as const,
  topicRequests: (workspace: "STUDENT" | "TEACHER", limit = 100, offset = 0) =>
    [...tfeRoot, "topic-requests", workspace, limit, offset] as const,
};
