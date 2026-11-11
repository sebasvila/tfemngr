import { describe, expect, it } from "vitest";

import {
  makeSession,
  makeThesis,
  makeTopic,
  makeTopicRequest,
  makeUser,
} from "./fixtures";
import { anyRoute, createFetchMock, emptyList, jsonResponse, route } from "./http";

describe("test fixtures", () => {
  it("derives role grants from the requested roles", () => {
    const teacher = makeUser({ roles: ["TEACHER"] });
    expect(teacher.roles).toEqual(["TEACHER"]);
    expect(teacher.role_grants).toEqual([{ role: "TEACHER", degree_ids: [] }]);
    expect(makeSession(teacher).user).toBe(teacher);
  });

  it("keeps reusable topic and thesis defaults overridable", () => {
    const topic = makeTopic({ title: "Embedded systems" });
    const request = makeTopicRequest({ status: "CANCELLED" });
    const thesis = makeThesis({ title: topic.title, status: "INSCRIBED" });
    expect(topic.title).toBe("Embedded systems");
    expect(request.status).toBe("CANCELLED");
    expect(thesis.title).toBe("Embedded systems");
    expect(thesis.status).toBe("INSCRIBED");
  });
});

describe("mock fetch server", () => {
  it("matches by method and exact or dynamic path", async () => {
    const fetchMock = createFetchMock([
      route("GET", "/api/v1/items", () => jsonResponse({ items: ["one"] })),
      route("POST", /^\/api\/v1\/items\/[^/]+$/, (request) =>
        jsonResponse({ created: request.url }, 201),
      ),
    ]);

    const list = await fetchMock("http://localhost/api/v1/items");
    expect(list.status).toBe(200);
    expect(await list.json()).toEqual({ items: ["one"] });

    const created = await fetchMock("http://localhost/api/v1/items/item-1", {
      method: "POST",
    });
    expect(created.status).toBe(201);

    const wrongMethod = await fetchMock("http://localhost/api/v1/items", {
      method: "POST",
    });
    expect(wrongMethod.status).toBe(404);
  });

  it("uses the caller fallback when nothing matches", async () => {
    const fetchMock = createFetchMock([], () => jsonResponse({ fallback: true }, 503));
    const response = await fetchMock("http://localhost/missing");
    expect(response.status).toBe(503);
    expect(await response.json()).toEqual({ fallback: true });
  });

  it("matches any method and builds empty list payloads", async () => {
    const fetchMock = createFetchMock([
      anyRoute("/api/v1/items", () => jsonResponse(emptyList())),
    ]);
    for (const method of ["GET", "POST"]) {
      const response = await fetchMock("http://localhost/api/v1/items", {
        method,
      });
      expect(response.status).toBe(200);
      expect(await response.json()).toEqual({
        items: [],
        total: 0,
        limit: 100,
        offset: 0,
      });
    }
  });
});
