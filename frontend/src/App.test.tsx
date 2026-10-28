import { render, screen, waitFor } from "@testing-library/react";
import { createMemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import { routes } from "./app/routes";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const unauthorizedPayload = {
  type: "urn:tfemngr:problem:not-authenticated",
  title: "Unauthorized",
  status: 401,
  detail: "Sign in to continue.",
  instance: "/api/v1/auth/session",
  code: "NOT_AUTHENTICATED",
  trace_id: "trace-auth-1",
  errors: [],
};

function renderApp(path = "/") {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  return render(<App router={router} />);
}

describe("App", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = input instanceof Request ? input.url : String(input);
        if (url.endsWith("/api/v1/auth/session")) {
          return jsonResponse(unauthorizedPayload, 401);
        }
        return jsonResponse({}, 404);
      }),
    );
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
  });

  it("renders a public sign-in landing without runtime metadata", () => {
    renderApp();

    expect(screen.getByRole("heading", { name: "Thesis office" })).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: "Sign in" }).length).toBeGreaterThan(0);
    expect(screen.queryByText("Operational")).not.toBeInTheDocument();
    expect(screen.queryByText("0006_outbox_request_id")).not.toBeInTheDocument();
  });

  it("renders the not-found page for an unknown route", async () => {
    renderApp("/does-not-exist");

    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Return home" })).toHaveAttribute(
      "href",
      "/",
    );
  });

  it("does not request system metadata for an anonymous visitor", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = input instanceof Request ? input.url : String(input);
      if (url.endsWith("/api/v1/auth/session")) {
        return jsonResponse(unauthorizedPayload, 401);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderApp();
    await screen.findByRole("heading", { name: "Thesis office" });
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalled();
    });
    const requestedPaths = fetchMock.mock.calls.map(([input]) => {
      const url = input instanceof Request ? input.url : String(input);
      return new URL(url, window.location.origin).pathname;
    });
    expect(requestedPaths).not.toContain("/health/ready");
    expect(requestedPaths).not.toContain("/api/v1/system/info");
  });
});
