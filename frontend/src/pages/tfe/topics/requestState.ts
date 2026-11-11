import type { TranslationKey } from "../../../i18n";
import type { TopicRequest } from "./topicTypes";

export const REQUEST_STATE_REASON: Record<
  TopicRequest["status"],
  TranslationKey
> = {
  PENDING: "tfe.student.requestPendingReason",
  ACCEPTED: "tfe.student.requestAcceptedReason",
  REJECTED: "tfe.student.requestRejectedReason",
  CANCELLED: "tfe.student.requestWithdrawnReason",
};

export function findActiveRequest(
  requests: readonly TopicRequest[],
): TopicRequest | undefined {
  return requests.find(
    (request) => request.status === "PENDING" || request.status === "ACCEPTED",
  );
}

export function groupRequestsByTopic(
  requests: readonly TopicRequest[],
): Map<string, TopicRequest> {
  return new Map(
    requests
      .filter(
        (request) => request.closed_reason !== "TOPIC_ASSIGNED_OTHER",
      )
      .map((request) => [request.topic_id, request]),
  );
}
