import { render, screen } from "@testing-library/react";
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

function requestOf(input: RequestInfo | URL, init?: RequestInit): Request {
  return input instanceof Request ? input : new Request(String(input), init);
}

function userFor(roles: string[], firstName: string, personId: string) {
  return {
    id: `user-${personId}`,
    person_id: personId,
    login_id: personId,
    first_name: firstName,
    last_name: "Test",
    display_name: `${firstName} Test`,
    email: `${personId}@example.com`,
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

function sessionFor(roles: string[], firstName = "Marc", personId = "person-marc") {
  return {
    user: userFor(roles, firstName, personId),
    next_step: null,
    csrf_token: "csrf-token",
    expires_at: "2026-10-26T08:00:00Z",
  };
}

const thesis = {
  id: "thesis-1",
  student_id: "student-1",
  student_person_id: "person-marc",
  student_name: "Marc Test",
  source_topic_id: "topic-1",
  degree_id: "degree-1",
  status: "DRAFT",
  title: "Proves en IA",
  abstract: "A thesis about reliable systems.",
  modality: "A",
  main_area_id: "area-1",
  secondary_area_id: null,
  credits: 18,
  registrar_reference: null,
  degrees: [
    {
      degree_id: "degree-1",
      kind: "PRIMARY",
      code: "MINF",
      name: "Master's Degree in Computer Engineering",
      level: "MASTER",
      tfe_credits: 18,
    },
  ],
  supervisors: [
    {
      role: "ADVISOR",
      teacher_id: "teacher-1",
      external_person_id: null,
      display_name: "Jordi Serra",
      organisation: null,
      email: "jordi@example.com",
    },
  ],
  agreement: {
    id: "agreement-1",
    student_accepted_at: null,
    approver_accepted_at: "2026-11-04T16:34:52Z",
    student_accepted_by_user_id: null,
    approver_accepted_by_user_id: "user-teacher",
    student_accepted_thesis_version: null,
    approver_accepted_thesis_version: 1,
    version: 2,
  },
  version: 1,
  created_at: "2026-11-04T16:28:03Z",
  updated_at: "2026-11-04T16:28:03Z",
};

const acceptedRequest = {
  id: "request-1",
  topic_id: "topic-1",
  topic_title: "Proves en IA",
  student_id: "student-1",
  student_name: "Marc Test",
  degree_id: "degree-1",
  degree_code: "MINF",
  status: "ACCEPTED",
  topic_status: "OPEN",
  thesis_id: "thesis-1",
  version: 2,
  created_at: "2026-11-04T15:17:19Z",
  updated_at: "2026-11-04T16:28:03Z",
};

const pendingRequest = {
  ...acceptedRequest,
  id: "request-pending",
  topic_title: "Sistemes tolerants a fallades",
  status: "PENDING",
  thesis_id: null,
};

function renderHome() {
  const router = createMemoryRouter(routes, { initialEntries: ["/"] });
  return render(<App router={router} />);
}

describe("action-first home", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows the student agreement as the primary action", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") return jsonResponse(sessionFor(["STUDENT"]));
      if (url.pathname === "/api/v1/topic-requests") {
        expect(url.searchParams.get("workspace")).toBe("STUDENT");
        return jsonResponse({
          items: [acceptedRequest],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      if (url.pathname === "/api/v1/theses/thesis-1") return jsonResponse(thesis);
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByText("Hello, Marc")).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Awaiting your action" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Review agreement" })).toHaveAttribute(
      "href",
      "/theses/thesis-1/workspace",
    );
    expect(screen.getByRole("heading", { name: "My thesis" })).toBeInTheDocument();
    expect(screen.getByText("A-University")).toBeInTheDocument();
  });

  it("shows a pending inscription as context rather than an action", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") return jsonResponse(sessionFor(["STUDENT"]));
      if (url.pathname === "/api/v1/topic-requests") {
        return jsonResponse({
          items: [acceptedRequest],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      if (url.pathname === "/api/v1/theses/thesis-1") {
        return jsonResponse({
          ...thesis,
          status: "PENDING_REGISTRAR_INSCRIPTION",
          agreement: {
            ...thesis.agreement,
            student_accepted_at: "2026-11-04T17:00:00Z",
          },
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByRole("heading", { name: "Pending inscription" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-1/workspace",
    );
    expect(screen.queryByRole("heading", { name: "Awaiting your action" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Review agreement" })).not.toBeInTheDocument();
  });

  it("links a rejected inscription to the cancelled thesis", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") return jsonResponse(sessionFor(["STUDENT"]));
      if (url.pathname === "/api/v1/topic-requests") {
        return jsonResponse({
          items: [
            {
              ...pendingRequest,
              thesis_id: "thesis-1",
              thesis_status: "CANCELLED",
            },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      if (url.pathname === "/api/v1/theses/thesis-1") {
        return jsonResponse({
          ...thesis,
          status: "CANCELLED",
          registrar_rejection: {
            reason: "THESIS_DATA_MISMATCH",
            notes: "The registrar rejected the inscription.",
            external_reference: "REG-REJECT-1",
            rejected_at: "2026-11-04T18:00:00Z",
          },
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByRole("heading", { name: "Inscription rejected" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-1/workspace",
    );
    expect(screen.queryByRole("link", { name: "Explore published topics" })).not.toBeInTheDocument();
  });

  it("guides a student without a thesis to the published catalogue", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") return jsonResponse(sessionFor(["STUDENT"]));
      if (url.pathname === "/api/v1/topic-requests") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByRole("heading", { name: "Find your topic" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Explore published topics" })).toHaveAttribute(
      "href",
      "/topics",
    );
  });

  it("combines teacher and vice-dean work with role labels", async () => {
    const pendingTeacherRequest = {
      ...pendingRequest,
      student_name: "Laia Ferrer",
      degree_code: "MINF",
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") {
        return jsonResponse(sessionFor(["TEACHER", "VICEDEAN"], "Jordi", "person-jordi"));
      }
      if (url.pathname === "/api/v1/topic-requests") {
        expect(url.searchParams.get("workspace")).toBe("TEACHER");
        return jsonResponse({
          items: [pendingTeacherRequest, acceptedRequest],
          total: 2,
          limit: 100,
          offset: 0,
        });
      }
      if (url.pathname === "/api/v1/topics") {
        return jsonResponse({
          items: [
            { ...thesis, id: "topic-open", status: "OPEN" },
            { ...thesis, id: "topic-draft", status: "DRAFT" },
          ],
          total: 2,
          limit: 100,
          offset: 0,
        });
      }
      if (url.pathname === "/api/v1/tfe-overview/theses") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (url.pathname === "/api/v1/confidentiality-requests") {
        return jsonResponse({
          items: [
            {
              id: "confidentiality-1",
              topic_id: "topic-2",
              topic_title: "Un treball delicat",
              owner_name: "Jordi Serra",
              reason: "CONFIDENTIAL_INDUSTRY_CONTRACT",
              justification: "Contract terms.",
              status: "PENDING",
              window_months: 24,
              decision_note: null,
              decided_at: null,
              version: 1,
              created_at: "2026-11-04T15:00:00Z",
              updated_at: "2026-11-04T15:00:00Z",
            },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByText("Hello, Jordi")).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Awaiting your action" })).toBeInTheDocument();
    expect(screen.getAllByText("Teacher").length).toBeGreaterThan(0);
    expect(screen.getByText("Vice-dean")).toBeInTheDocument();
    expect(
      screen
        .getAllByRole("link", { name: "Review request" })
        .some((link) => link.getAttribute("href") === "/requests"),
    ).toBe(true);
    expect(screen.getByRole("heading", { name: "Your topics" })).toBeInTheDocument();
  });

  it("does not ask the teacher to accept an agreement the assignment already accepted", async () => {
    const thesis = {
      id: "thesis-1",
      title: "Sistemes fiables",
      student_name: "Ada Student",
      student_email: "ada@example.com",
      degree_codes: ["GINF"],
      status: "DRAFT",
      modality: "A",
      your_role: "ADVISOR",
      student_accepted_at: null,
      approver_accepted_at: "2026-11-04T09:00:00Z",
      supervisors: [],
      registrar_reference: null,
      registrar_confirmed_at: null,
      confidentiality_status: null,
      embargo_months: null,
      updated_at: "2026-11-04T09:00:00Z",
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") {
        return jsonResponse(sessionFor(["TEACHER"], "Jordi", "person-jordi"));
      }
      if (url.pathname === "/api/v1/topic-requests") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (url.pathname === "/api/v1/topics") {
        return jsonResponse({
          items: [{ ...thesis, id: "topic-open", status: "OPEN" }],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      if (url.pathname === "/api/v1/tfe-overview/theses") {
        return jsonResponse({ items: [thesis], total: 1, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByText("Hello, Jordi")).toBeInTheDocument();
    expect(screen.queryByText("Agreement awaiting your acceptance")).not.toBeInTheDocument();
  });

  it("caps the visible actions and links to the full queues", async () => {
    const requests = Array.from({ length: 4 }, (_, index) => ({
      ...pendingRequest,
      id: `request-${index + 1}`,
      topic_title: `Pending topic ${index + 1}`,
    }));
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") {
        return jsonResponse(sessionFor(["TEACHER"], "Jordi", "person-jordi"));
      }
      if (url.pathname === "/api/v1/topic-requests") {
        return jsonResponse({
          items: requests,
          total: requests.length,
          limit: 100,
          offset: 0,
        });
      }
      if (url.pathname === "/api/v1/topics") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByText("+1 more action")).toBeInTheDocument();
    expect(screen.getAllByRole("link", { name: "Review request" })).toHaveLength(3);
  });

  it("shows pending registrar work without runtime status", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") {
        return jsonResponse(sessionFor(["CLERK_PLAIN"], "Clara", "person-clara"));
      }
      if (url.pathname === "/api/v1/registrar/tasks") {
        expect(url.searchParams.get("status")).toBe("PENDING");
        return jsonResponse({
          items: [
            {
              id: "task-1",
              thesis_id: "thesis-1",
              task_type: "THESIS_INSCRIPTION",
              status: "PENDING",
              title: "Proves en IA",
              student_name: "Marc Test",
              student_registrar_user_id: "REG-1",
              degree_codes: ["MINF"],
              modality: "A",
              credits: 18,
              approver_name: "Jordi Serra",
              confidentiality_status: null,
              academic_year_id: "year-1",
              academic_year_code: "2026-2027",
              external_reference: null,
              rejection_reason: null,
              notes: null,
              completed_by_user_id: null,
              completed_at: null,
              thesis_status: "PENDING_REGISTRAR_INSCRIPTION",
              created_at: "2026-11-04T15:00:00Z",
              updated_at: "2026-11-04T15:00:00Z",
              version: 1,
            },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByRole("link", { name: "Record outcome" })).toHaveAttribute(
      "href",
      "/registrar",
    );
    expect(screen.queryByText("Operational")).not.toBeInTheDocument();
    expect(fetchMock.mock.calls.some(([input, init]) => {
      const url = new URL(requestOf(input, init).url);
      return url.pathname === "/health/ready";
    })).toBe(false);
  });

  it("does not offer a correction action for rejected registrar tasks", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") {
        return jsonResponse(sessionFor(["CLERK_ADMIN"], "Cora", "person-cora"));
      }
      if (url.pathname === "/api/v1/registrar/tasks") {
        expect(url.searchParams.get("status")).not.toBe("FAILED");
        return jsonResponse({
          items: [],
          total: 0,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByRole("heading", { name: "All caught up" })).toBeInTheDocument();
    expect(screen.queryByText("Correction pending")).not.toBeInTheDocument();
    expect(screen.queryByText("Correct inscription")).not.toBeInTheDocument();
    expect(
      fetchMock.mock.calls.some(([input, init]) => {
        const url = new URL(requestOf(input, init).url);
        return (
          url.pathname === "/api/v1/registrar/tasks" &&
          url.searchParams.get("status") === "FAILED"
        );
      }),
    ).toBe(false);
  });

  it("leaves runtime status as a secondary link for superusers", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") {
        return jsonResponse(sessionFor(["SUPERUSER"], "Admin", "person-admin"));
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderHome();

    expect(await screen.findByRole("heading", { name: "All caught up" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View status" })).toHaveAttribute(
      "href",
      "/admin/system",
    );
    expect(screen.queryByText("Operational")).not.toBeInTheDocument();
  });
});
