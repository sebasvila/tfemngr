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
  person_id: "person-admin",
  login_id: "admin",
  first_name: "Admin",
  last_name: "Istrator",
  email: "admin@example.com",
  id_card_number: null,
  registrar_user_id: null,
  display_name: "Administrator",
  locale: "en",
  status: "ACTIVE",
  roles: ["SUPERUSER"],
  role_grants: [{ role: "SUPERUSER", degree_ids: [] }],
  version: 4,
  person_version: 1,
  must_change_password: false,
  mfa_enabled: true,
  mfa_required: true,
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
      requires_scope: false,
    },
    {
      value: "CLERK_PLAIN",
      label: "Clerk",
      description: "Day-to-day clerical work.",
      grantable: true,
      requires_scope: false,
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
          login_id: "admin",
          password: "Initial-Horse-Battery-9",
        });
        return jsonResponse(nextStepSession);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderPath("/login");

    fireEvent.change(screen.getByLabelText("User ID"), {
      target: { value: "admin" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "Initial-Horse-Battery-9" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByRole("heading", { name: "Change password" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Current password")).toBeInTheDocument();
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

  it("loads the person directory and signs out cleanly", async () => {
    const directoryPerson = {
      id: "person-admin",
      first_name: "Admin",
      last_name: "Istrator",
      display_name: "Administrator",
      email: "admin@example.com",
      id_card_number: null,
      version: 1,
      access_visible: true,
      teacher: null,
      student: null,
      external: null,
      account: {
        user_id: "user-admin",
        login_id: "admin",
        state: "ACTIVE",
        roles: ["SUPERUSER"],
        role_grants: [{ role: "SUPERUSER", degree_ids: [] }],
        mfa_enabled: true,
        mfa_required: true,
        disabled_reason: null,
        disabled_at: null,
        access_expires_at: null,
        last_login_at: "2026-10-25T20:00:00Z",
        version: 4,
      },
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") return jsonResponse(session);
        if (pathname === "/api/v1/auth/logout") return jsonResponse(unauthorized, 401);
        if (pathname === "/api/v1/admin/people") {
          return jsonResponse({ items: [directoryPerson], total: 1, limit: 25, offset: 0 });
        }
        if (pathname === "/api/v1/admin/roles") return jsonResponse(roles);
        if (pathname === "/api/v1/degrees" || pathname === "/api/v1/knowledge-areas") {
          return jsonResponse({ items: [], total: 0, limit: 25, offset: 0 });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/people");

    expect(await screen.findByRole("heading", { name: "People & access" })).toBeInTheDocument();
    expect(await screen.findByText("admin@example.com")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });

  it("creates a person and account from the directory", async () => {
    let createRequest: Request | null = null;
    let createBody: Record<string, unknown> | null = null;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") return jsonResponse(session);
        if (pathname === "/api/v1/admin/roles") return jsonResponse(roles);
        if (pathname === "/api/v1/degrees" || pathname === "/api/v1/knowledge-areas") {
          return jsonResponse({ items: [], total: 0, limit: 25, offset: 0 });
        }
        if (pathname === "/api/v1/admin/people" && request.method === "GET") {
          return jsonResponse({ items: [], total: 0, limit: 25, offset: 0 });
        }
        if (pathname === "/api/v1/admin/people" && request.method === "POST") {
          createRequest = request.clone();
          createBody = (await request.clone().json()) as Record<string, unknown>;
          return jsonResponse(
            {
              id: "person-new",
              first_name: "New",
              last_name: "Person",
              display_name: "New Person",
              email: "new@example.com",
              id_card_number: null,
              version: 1,
              access_visible: true,
              teacher: {},
              student: null,
              external: null,
              account: null,
            },
            201,
          );
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/people");

    expect(await screen.findByRole("heading", { name: "People & access" })).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("First name"), { target: { value: "New" } });
    fireEvent.change(screen.getByLabelText("Surname"), { target: { value: "Person" } });
    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "new@example.com" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create person" }));

    expect(await screen.findByText("Person created for new@example.com.")).toBeInTheDocument();
    await waitFor(() => {
      expect(createRequest?.headers.get("X-CSRF-Token")).toBe("test-csrf");
    });
    expect(createBody).toMatchObject({
      first_name: "New",
      last_name: "Person",
      email: "new@example.com",
      relationship: "TEACHER",
    });
  });
});
