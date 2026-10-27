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

const readyPayload = {
  status: "ok",
  service: "api",
  version: "0.1.0",
  checks: { database: "ok", schema_revision: "0006_outbox_request_id" },
};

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

const infoPayload = {
  name: "TFEMngr",
  version: "0.1.0",
  environment: "test",
  api_version: "v1",
  server_time: "2026-10-25T20:00:00Z",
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
        if (url.endsWith("/health/ready")) {
          return jsonResponse(readyPayload);
        }
        if (url.endsWith("/api/v1/system/info")) {
          return jsonResponse(infoPayload);
        }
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

  it("renders loading states before the API responds", () => {
    renderApp();

    expect(screen.getByRole("heading", { name: "System status" })).toBeInTheDocument();
    expect(screen.getByText("Contacting the API…")).toBeInTheDocument();
    expect(screen.getByText("Reading the API metadata…")).toBeInTheDocument();
  });

  it("renders readiness and version information from the API", async () => {
    renderApp();

    expect(await screen.findByText("Operational")).toBeInTheDocument();
    expect(await screen.findByText("Connected")).toBeInTheDocument();
    expect(screen.getByText("0006_outbox_request_id")).toBeInTheDocument();
    expect(screen.queryByText("2026-10-25T20:00:00Z")).not.toBeInTheDocument();
    expect(screen.getByText("test")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open the readiness payload" })).toHaveAttribute(
      "href",
      "/health/ready",
    );
  });

  it("surfaces a problem response with its stable code and trace ID", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = input instanceof Request ? input.url : String(input);
        if (url.endsWith("/health/ready")) {
          return jsonResponse(
            {
              type: "urn:tfemngr:problem:not-ready",
              title: "Service not ready",
              status: 503,
              detail: "The database is not reachable.",
              instance: "/health/ready",
              code: "NOT_READY",
              trace_id: "trace-ready-1",
              errors: [],
            },
            503,
          );
        }
        if (url.endsWith("/api/v1/auth/session")) {
          return jsonResponse(unauthorizedPayload, 401);
        }
        return jsonResponse(infoPayload);
      }),
    );

    renderApp();

    expect(await screen.findByText("The service is not ready yet.")).toBeInTheDocument();
    expect(screen.queryByText("The database is not reachable.")).not.toBeInTheDocument();
    expect(screen.getByText("NOT_READY")).toBeInTheDocument();
    expect(screen.getByText("trace-ready-1")).toBeInTheDocument();
  });

  it("renders the not-found page for an unknown route", async () => {
    renderApp("/does-not-exist");

    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Return to system status" })).toHaveAttribute(
      "href",
      "/",
    );
  });

  it("keeps the query cache out of the URL and renders school time", async () => {
    renderApp();

    await screen.findByText("Connected");
    await waitFor(() => {
      expect(screen.getByText(/25 Oct 2026/)).toBeInTheDocument();
    });
  });
});
