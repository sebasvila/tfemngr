import { describe, expect, it } from "vitest";

import { makeTopicRequest } from "../../../test/fixtures";
import {
  findActiveRequest,
  groupRequestsByTopic,
} from "./requestState";

describe("topic request state", () => {
  it("finds a pending or accepted request and ignores closed ones", () => {
    const pending = makeTopicRequest({ id: "pending", status: "PENDING" });
    const accepted = makeTopicRequest({
      id: "accepted",
      status: "ACCEPTED",
      topic_id: "topic-2",
    });
    expect(findActiveRequest([pending])).toBe(pending);
    expect(findActiveRequest([accepted])).toBe(accepted);
    expect(findActiveRequest([makeTopicRequest({ status: "REJECTED" })])).toBe(
      undefined,
    );
  });

  it("groups requests by topic and hides assignments to another student", () => {
    const own = makeTopicRequest({ id: "own", topic_id: "topic-1" });
    const assignedOther = makeTopicRequest({
      id: "other",
      topic_id: "topic-2",
      closed_reason: "TOPIC_ASSIGNED_OTHER",
    });
    const grouped = groupRequestsByTopic([own, assignedOther]);
    expect(grouped.get("topic-1")).toBe(own);
    expect(grouped.has("topic-2")).toBe(false);
  });
});
