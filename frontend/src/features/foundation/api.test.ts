import { afterEach, describe, expect, it, vi } from "vitest";

import { updateResource } from "./api";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("foundation API", () => {
  it("preserves a stale-version problem through the typed client", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        jsonResponse(
          {
            type: "urn:tfemngr:problem:stale-version",
            title: "Stale version",
            status: 409,
            detail: "The record changed.",
            instance: "/api/v1/academic-years/year-1",
            code: "STALE_VERSION",
            trace_id: "trace-stale-1",
            errors: [],
          },
          409,
        ),
      ),
    );

    await expect(
      updateResource("/api/v1/academic-years", "year-1", { version: 2 }),
    ).rejects.toMatchObject({
      name: "ApiRequestError",
      status: 409,
      problem: { code: "STALE_VERSION", trace_id: "trace-stale-1" },
    });
  });

  it("preserves validation field errors", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        jsonResponse(
          {
            type: "urn:tfemngr:problem:validation",
            title: "Validation error",
            status: 422,
            detail: "The request is invalid.",
            instance: "/api/v1/academic-years",
            code: "VALIDATION_ERROR",
            trace_id: "trace-validation-1",
            errors: [{ field: "code", message: "Use a unique code." }],
          },
          422,
        ),
      ),
    );

    await expect(
      updateResource("/api/v1/academic-years", "year-1", { code: "" }),
    ).rejects.toMatchObject({
      status: 422,
      problem: {
        code: "VALIDATION_ERROR",
        errors: [{ field: "code", message: "Use a unique code." }],
      },
    });
  });
});
