import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { createMemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { routes } from "../app/routes";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const unauthorized = {
  type: "urn:tfemngr:problem:not-authenticated",
  title: "Unauthorized",
  status: 401,
  detail: "Sign in to continue.",
  instance: "/api/v1/auth/session",
  code: "NOT_AUTHENTICATED",
  trace_id: "trace-auth-1",
  errors: [],
};

const adminUser = {
  id: "user-admin",
  email: "admin@example.com",
  display_name: "Administrator",
  locale: "en",
  status: "ACTIVE",
  roles: ["SUPERUSER"],
  version: 4,
  must_change_password: false,
  mfa_enabled: true,
  last_login_at: "2026-10-25T20:00:00Z",
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T20:00:00Z",
};

const session = {
  user: adminUser,
  next_step: null,
  csrf_token: "csrf-token",
  expires_at: "2026-10-26T08:00:00Z",
};

const nextStepSession = {
  ...session,
  user: { ...adminUser, must_change_password: true },
  next_step: "CHANGE_PASSWORD",
};

const roles = {
  roles: [
    {
      value: "SUPERUSER",
      label: "Superuser",
      description: "Full system administration.",
      grantable: true,
    },
    {
      value: "CLERK_PLAIN",
      label: "Clerk",
      description: "Day-to-day clerical work.",
      grantable: true,
    },
  ],
};

function renderPath(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  return render(<App router={router} />);
}

function requestOf(input: RequestInfo | URL): Request {
  return input instanceof Request ? input : new Request(String(input));
}

describe("Identity screens", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("signs in and sends the account to the required password step", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const request = requestOf(input);
      if (request.url.endsWith("/api/v1/auth/session")) {
        return jsonResponse(unauthorized, 401);
      }
      if (request.url.endsWith("/api/v1/auth/login")) {
        const body = await request.clone().json();
        expect(body).toEqual({
          email: "admin@example.com",
          password: "Initial-Horse-Battery-9",
        });
        return jsonResponse(nextStepSession);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderPath("/login");

    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "admin@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "Initial-Horse-Battery-9" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByRole("heading", { name: "Change password" }),
    ).toBeInTheDocument();
    expect(screen.getByText(/temporary password must be replaced/i)).toBeInTheDocument();
  });

  it("sends unauthenticated visitors from administration to sign in", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        if (request.url.endsWith("/api/v1/auth/session")) {
          return jsonResponse(unauthorized, 401);
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/users");

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });

  it("clears the local session when the server session is already gone", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") {
          return jsonResponse(session);
        }
        if (pathname === "/api/v1/auth/logout") {
          return jsonResponse(unauthorized, 401);
        }
        if (pathname === "/api/v1/admin/roles") {
          return jsonResponse(roles);
        }
        if (pathname === "/api/v1/admin/users") {
          return jsonResponse({ items: [adminUser], total: 1, limit: 25, offset: 0 });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/users");

    expect(await screen.findByRole("heading", { name: "Accounts and roles" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });

  it("lists accounts and shows a one-time activation link after inviting a user", async () => {
    const created = {
      id: "user-new",
      email: "new@example.com",
      display_name: "New Person",
      status: "PENDING_ACTIVATION",
      roles: [],
      version: 1,
      must_change_password: false,
      mfa_enabled: false,
      last_login_at: null,
      created_at: "2026-10-25T20:00:00Z",
      updated_at: "2026-10-25T20:00:00Z",
    };
    let createRequest: Request | null = null;

    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") {
          return jsonResponse(session);
        }
        if (pathname === "/api/v1/admin/roles") {
          return jsonResponse(roles);
        }
        if (pathname === "/api/v1/admin/users" && request.method === "GET") {
          return jsonResponse({
            items: [adminUser],
            total: 1,
            limit: 25,
            offset: 0,
          });
        }
        if (pathname === "/api/v1/admin/users" && request.method === "POST") {
          createRequest = request.clone();
          return jsonResponse(
            {
              user: created,
              activation_token: "single-use-activation-token",
              activation_expires_at: "2026-10-26T20:00:00Z",
            },
            201,
          );
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/users");

    expect(await screen.findByRole("heading", { name: "Accounts and roles" })).toBeInTheDocument();
    expect(await screen.findByText("admin@example.com")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "new@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Display name"), {
      target: { value: "New Person" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create invitation" }));

    expect(await screen.findByText("Activation link")).toBeInTheDocument();
    expect(screen.getByText("single-use-activation-token")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open the link" })).toHaveAttribute(
      "href",
      "/activate?token=single-use-activation-token",
    );

    await waitFor(() => {
      expect(createRequest?.headers.get("X-CSRF-Token")).toBe("test-csrf");
    });
  });
});
