import { fireEvent, render, screen, waitFor } from "@testing-library/react";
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

const student = {
  id: "user-student",
  person_id: "person-student",
  login_id: "student",
  first_name: "Ada",
  last_name: "Student",
  display_name: "Ada Student",
  email: "student@example.com",
  id_card_number: null,
  registrar_user_id: "REG-1",
  locale: "en",
  status: "ACTIVE",
  roles: ["STUDENT"],
  role_grants: [],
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

const session = {
  user: student,
  next_step: null,
  csrf_token: "csrf-token",
  expires_at: "2026-10-26T08:00:00Z",
};

const topic = {
  id: "topic-1",
  owner_teacher_id: "teacher-1",
  owner_name: "Terry Teacher",
  title: "Reliable systems",
  abstract: "A topic about reliable systems.",
  modality: "A",
  status: "OPEN",
  main_area: { id: "area-1", code: "CS", name: "Computer Science" },
  secondary_area: null,
  degrees: [
    {
      id: "degree-1",
      code: "GINF",
      name: "Computer engineering",
      level: "UNDERGRADUATE",
      kind: "SINGLE",
      tfe_credits: 12,
    },
  ],
  coadvisor: null,
  external_advisor: null,
  confidentiality: null,
  last_interest_at: null,
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

function requestOf(input: RequestInfo | URL, init?: RequestInit): Request {
  return input instanceof Request ? input : new Request(String(input), init);
}

describe("TFE workspace screens", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows the student catalogue and sends a topic request", async () => {
    let requested = false;
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({ items: [topic], total: 1, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topics/topic-1/requests" && request.method === "POST") {
        requested = true;
        return jsonResponse({
          id: "request-1",
          topic_id: "topic-1",
          topic_title: topic.title,
          student_id: "student-1",
          student_name: student.display_name,
          degree_id: "degree-1",
          degree_code: "GINF",
          status: "PENDING",
          thesis_id: null,
          version: 1,
          created_at: topic.created_at,
          updated_at: topic.updated_at,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    expect(await screen.findByRole("heading", { name: "Open topics" })).toBeInTheDocument();
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Request topic" }));
    await waitFor(() => expect(requested).toBe(true));
    expect(await screen.findByText("Request sent to the topic owner.")).toBeInTheDocument();
  });
});
