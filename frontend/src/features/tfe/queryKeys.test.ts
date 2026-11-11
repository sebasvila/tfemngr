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
    expect(tfeKeys.theses("MINE").slice(0, 2)).toEqual(tfeKeys.thesesAll);
    expect(tfeKeys.thesis("thesis-1").slice(0, 2)).toEqual(tfeKeys.thesisAll);
  });

  it("uses the same thesis key for the detail and workspace", () => {
    expect(tfeKeys.thesis("thesis-1")).toEqual([
      "tfe",
      "thesis",
      "thesis-1",
    ]);
    expect(tfeKeys.myThesis).toEqual(["tfe", "my-thesis"]);
  });
});
