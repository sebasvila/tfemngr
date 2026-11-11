import { describe, expect, it } from "vitest";

import { appRoutes, listRoute } from "./api";
import { makeSession, makeUser } from "./fixtures";
import { createFetchMock } from "./http";

describe("app route helpers", () => {
  it("creates a session route and a named list route", async () => {
    const session = makeSession(makeUser({ roles: ["TEACHER"] }));
    const fetchMock = createFetchMock([
      ...appRoutes(session, [listRoute("/api/v1/topics", [{ id: "topic-1" }])]),
    ]);

    const sessionResponse = await fetchMock(
      "http://localhost/api/v1/auth/session",
    );
    expect(await sessionResponse.json()).toEqual(session);

    const listResponse = await fetchMock("http://localhost/api/v1/topics");
    expect(await listResponse.json()).toEqual({
      items: [{ id: "topic-1" }],
      total: 1,
      limit: 100,
      offset: 0,
    });
  });

  it("returns the unauthorized problem for an anonymous session", async () => {
    const fetchMock = createFetchMock(appRoutes(null));
    const response = await fetchMock("http://localhost/api/v1/auth/session");
    expect(response.status).toBe(401);
    expect(await response.json()).toMatchObject({
      code: "NOT_AUTHENTICATED",
    });
  });
});
