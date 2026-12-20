import { useQuery } from "@tanstack/react-query";

import { listApproverSubmissions } from "./api";

export const APPROVER_QUEUE_SUMMARY_LIMIT = 3;

export function approverQueueSummaryKey(limit = APPROVER_QUEUE_SUMMARY_LIMIT) {
  return ["approver", "submissions", "summary", limit] as const;
}

export function useApproverQueueSummary({
  enabled = true,
  limit = APPROVER_QUEUE_SUMMARY_LIMIT,
}: {
  enabled?: boolean;
  limit?: number;
} = {}) {
  return useQuery({
    queryKey: approverQueueSummaryKey(limit),
    queryFn: () => listApproverSubmissions({ limit }),
    enabled,
  });
}
