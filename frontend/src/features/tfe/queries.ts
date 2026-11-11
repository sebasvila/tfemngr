import { useQuery } from "@tanstack/react-query";

import { listTopicRequests, type TopicRequestWorkspace } from "./api";
import { tfeKeys } from "./queryKeys";

type TopicRequestOptions = {
  enabled?: boolean;
  limit?: number;
  offset?: number;
};

export function useTopicRequests(
  workspace: TopicRequestWorkspace,
  { enabled = true, limit = 100, offset = 0 }: TopicRequestOptions = {},
) {
  return useQuery({
    queryKey: tfeKeys.topicRequests(workspace, limit, offset),
    enabled,
    queryFn: () => listTopicRequests(workspace, { limit, offset }),
  });
}
