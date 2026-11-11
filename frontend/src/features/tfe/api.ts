import { api } from "../../api/client";
import { unwrap } from "../../api/request";

export type TopicRequestWorkspace = "STUDENT" | "TEACHER";

export async function listTopicRequests(
  workspace: TopicRequestWorkspace,
  { limit = 100, offset = 0 }: { limit?: number; offset?: number } = {},
) {
  return unwrap(
    await api.GET("/api/v1/topic-requests", {
      params: { query: { workspace, limit, offset } },
    }),
  );
}
