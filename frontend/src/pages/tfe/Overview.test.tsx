import { fireEvent, render, screen } from "@testing-library/react";
import { createMemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../../App";
import { routes } from "../../app/routes";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function requestOf(input: RequestInfo | URL, init?: RequestInit): Request {
  return input instanceof Request ? input : new Request(String(input), init);
}

function userFor(roles: string[]) {
  return {
    id: "user-overview",
    person_id: "person-overview",
    login_id: "overview",
    first_name: "Terry",
    last_name: "Teacher",
    display_name: "Terry Teacher",
    email: "terry.teacher@example.com",
    id_card_number: null,
    registrar_user_id: null,
    locale: "en",
    status: "ACTIVE",
    roles,
    role_grants: roles.map((role) => ({ role, degree_ids: [] })),
    version: 1,
    person_version: 1,
    must_change_password: false,
    mfa_enabled: false,
    mfa_required: false,
    disabled_reason: null,
    disabled_at: null,
    access_expires_at: null,
    last_login_at: null,
    created_at: "2026-10-25T19:00:00Z",
    updated_at: "2026-10-25T19:00:00Z",
  };
}

function sessionFor(roles: string[]) {
  return {
    user: userFor(roles),
    next_step: null,
    csrf_token: "csrf-token",
    expires_at: "2026-10-26T08:00:00Z",
  };
}

const topics = [
  {
    id: "topic-1",
    title: "Reliable systems",
    owner_name: "Terry Teacher",
    modality: "A",
    main_area_name: "Computer Science",
    status: "ASSIGNED",
    degree_codes: ["GINF"],
    assigned_student_name: "Ada Student",
    thesis_id: "thesis-1",
    thesis_status: "PENDING_REGISTRAR_INSCRIPTION",
    confidentiality_status: null,
    embargo_until: null,
    updated_at: "2026-11-05T10:00:00Z",
  },
  {
    id: "topic-2",
    title: "Secure telemetry",
    owner_name: "Marta Puig",
    modality: "A",
    main_area_name: "Computer Science",
    status: "OPEN",
    degree_codes: ["GTIC"],
    assigned_student_name: null,
    thesis_id: null,
    thesis_status: null,
    confidentiality_status: "APPROVED",
    embargo_until: "2028-11-05T10:00:00Z",
    updated_at: "2026-11-04T10:00:00Z",
  },
];

const theses = [
  {
    id: "thesis-1",
    title: "Reliable systems",
    student_name: "Ada Student",
    degree_codes: ["GINF"],
    status: "PENDING_REGISTRAR_INSCRIPTION",
    supervisors: [
      {
        role: "ADVISOR",
        display_name: "Terry Teacher",
        organisation: null,
      },
    ],
    registrar_reference: null,
    registrar_confirmed_at: null,
    confidentiality_status: null,
    embargo_until: null,
    updated_at: "2026-11-05T10:00:00Z",
  },
];

function renderOverview() {
  const router = createMemoryRouter(routes, { initialEntries: ["/overview"] });
  return render(<App router={router} />);
}

describe("TFE overview", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows the read-only topic overview to a plain teacher without contact emails", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(sessionFor(["TEACHER"]));
      if (path === "/api/v1/tfe-overview/topics") {
        return jsonResponse({ items: topics, total: 2, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderOverview();

    expect(
      await screen.findByRole("heading", { level: 2, name: "TFE overview" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: "Theses" })).not.toBeInTheDocument();
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText("Ada Student")).toBeInTheDocument();
    expect(screen.getByText("Awaiting Registrar's Office")).toBeInTheDocument();
    expect(screen.getByText("Confidential")).toBeInTheDocument();
    expect(screen.getByText(/Embargo until/)).toBeInTheDocument();
    expect(document.querySelector('a[href^="mailto:"]')).toBeNull();
  });

  it("shows the thesis overview tab to the vice-dean", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") {
        return jsonResponse(sessionFor(["VICEDEAN", "TEACHER"]));
      }
      if (path === "/api/v1/tfe-overview/topics") {
        return jsonResponse({ items: topics, total: 2, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/tfe-overview/theses") {
        return jsonResponse({ items: theses, total: 1, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderOverview();

    fireEvent.click(await screen.findByRole("tab", { name: "Theses" }));

    expect(await screen.findByText("Ada Student")).toBeInTheDocument();
    expect(screen.getByText("Advisor: Terry Teacher")).toBeInTheDocument();
    expect(screen.getByText("Pending")).toBeInTheDocument();
  });

  it("denies the overview to students", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(sessionFor(["STUDENT"]));
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderOverview();

    expect(
      await screen.findByRole("heading", { name: "Not available for this account" }),
    ).toBeInTheDocument();
  });
});
