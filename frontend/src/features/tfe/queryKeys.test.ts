import { describe, expect, it } from "vitest";

import { tfeKeys } from "./queryKeys";

describe("TFE query keys", () => {
  it("separates workspaces and limits", () => {
    expect(tfeKeys.topicRequests("STUDENT")).toEqual([
      "tfe",
      "topic-requests",
      "STUDENT",
      100,
      0,
    ]);
    expect(tfeKeys.topicRequests("TEACHER", 50, 25)).not.toEqual(
      tfeKeys.topicRequests("STUDENT", 50, 25),
    );
  });

  it("keeps a stable prefix for invalidation", () => {
    expect(tfeKeys.topicRequestsAll).toEqual(["tfe", "topic-requests"]);
    expect(tfeKeys.topicRequests("TEACHER").slice(0, 2)).toEqual(
      tfeKeys.topicRequestsAll,
    );
  });
});
