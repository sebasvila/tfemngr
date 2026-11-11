import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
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

const thesis = {
  id: "thesis-1",
  student_id: "student-1",
  student_person_id: "person-student",
  student_name: "Ada Student",
  student_email: "student@example.com",
  source_topic_id: "topic-1",
  degree_id: "degree-1",
  status: "DRAFT",
  title: "Reliable systems",
  abstract: "A topic about reliable systems.",
  modality: "A",
  main_area_id: "area-1",
  secondary_area_id: null,
  credits: 12,
  registrar_reference: null,
  degrees: [
    {
      degree_id: "degree-1",
      kind: "PRIMARY",
      code: "GINF",
      name: "Computer engineering",
      level: "UNDERGRADUATE",
      tfe_credits: 12,
    },
  ],
  supervisors: [
    {
      role: "ADVISOR",
      teacher_id: "teacher-1",
      external_person_id: null,
      display_name: "Terry Teacher",
      organisation: null,
      email: "teacher@example.com",
    },
  ],
  agreement: {
    id: "agreement-1",
    student_accepted_at: null,
    approver_accepted_at: "2026-11-04T09:00:00Z",
    student_accepted_by_user_id: null,
    approver_accepted_by_user_id: "user-teacher",
    student_accepted_thesis_version: null,
    approver_accepted_thesis_version: 1,
    version: 1,
  },
  registrar_confirmed_at: null,
  registrar_rejection: null,
  version: 1,
  created_at: "2026-11-04T09:00:00Z",
  updated_at: "2026-11-04T09:00:00Z",
};

function activeRequest(thesisId: string | null) {
  return {
    id: "request-1",
    topic_id: "topic-1",
    topic_title: thesis.title,
    student_id: "student-1",
    student_name: student.display_name,
    student_email: student.email,
    degree_id: "degree-1",
    degree_code: "GINF",
    status: "ACCEPTED",
    topic_status: "OPEN",
    thesis_id: thesisId,
    version: 2,
    created_at: thesis.created_at,
    updated_at: thesis.updated_at,
  };
}

function renderAt(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  return render(<App router={router} />);
}

function baseFetch(overrides?: Record<string, () => Response>) {
  return vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
    const request = requestOf(input, init);
    const path = new URL(request.url).pathname;
    if (path === "/api/v1/auth/session") return jsonResponse(session);
    if (overrides?.[path]) return overrides[path]();
    if (path === "/api/v1/my-thesis") return jsonResponse(thesis);
    if (path === "/api/v1/topic-requests") {
      return jsonResponse({
        items: [activeRequest("thesis-1")],
        total: 1,
        limit: 100,
        offset: 0,
      });
    }
    if (path === "/api/v1/theses/thesis-1") return jsonResponse(thesis);
    return jsonResponse({}, 404);
  });
}

describe("student My thesis workspace", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows the process diagram and the acceptance action first", async () => {
    let accepted = false;
    vi.stubGlobal(
      "fetch",
      baseFetch({
        "/api/v1/theses/thesis-1/agreement/accept": () => {
          accepted = true;
          return jsonResponse(thesis);
        },
      }),
    );

    renderAt("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("tab", { name: "State and actions" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "My thesis" })).toBeInTheDocument();
    expect(screen.getByText("Thesis process")).toBeInTheDocument();
    expect(screen.getByText("Request accepted")).toBeInTheDocument();
    expect(screen.getByText("04/11/2026")).toBeInTheDocument();
    expect(screen.getAllByText("Defence and result").length).toBeGreaterThan(0);
    expect(
      screen.getByRole("heading", {
        name: "Accept the thesis agreement",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "The advisor or tutor has already accepted it; your acceptance is the last step before inscription.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText("No action required")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Accept agreement" }));
    await waitFor(() => expect(accepted).toBe(true));
    expect(await screen.findByText("Request accepted")).toBeInTheDocument();
  });

  it("does not mark inscription as pending before the agreement is complete", async () => {
    vi.stubGlobal("fetch", baseFetch());

    renderAt("/theses/thesis-1/workspace");

    await screen.findByRole("tab", { name: "State and actions" });
    fireEvent.click(screen.getByRole("tab", { name: "Detail" }));

    await screen.findByText("Registrar inscription");
    expect(
      screen.getByText("Starts once the agreement is complete."),
    ).toBeInTheDocument();
    expect(screen.getAllByText("Not reached").length).toBeGreaterThan(0);
    // The advisor accepted on assignment; the student's step is theirs to take
    // and inscription has not started yet.
    expect(
      screen.getByText("Waiting for the student to accept the agreement."),
    ).toBeInTheDocument();

  });

  it("shows the detail tab without the state card", async () => {
    vi.stubGlobal("fetch", baseFetch());

    renderAt("/theses/thesis-1/workspace");

    await screen.findByRole("tab", { name: "State and actions" });
    expect(screen.queryByRole("heading", { name: "Reliable systems" })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "Detail" }));

    expect(
      await screen.findByRole("heading", { name: "Reliable systems" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Registered stamps")).toBeInTheDocument();
    expect(screen.queryByText("Thesis process")).not.toBeInTheDocument();
  });

  it("resolves /my-thesis to the student thesis workspace", async () => {
    vi.stubGlobal("fetch", baseFetch());

    renderAt("/my-thesis");

    expect(
      await screen.findByRole("tab", { name: "State and actions" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "My thesis" })).toBeInTheDocument();
    expect(document.title).toBe("My thesis · OficinaTFE");
    const nav = screen.getByRole("navigation", { name: "Primary" });
    const navLinks = within(nav).getAllByRole("link");
    expect(navLinks[0]).toHaveTextContent("Home");
    expect(navLinks[1]).toHaveTextContent("My thesis");
    expect(screen.queryByRole("button", { name: "View full detail" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "View full detail" })).not.toBeInTheDocument();
  });

  it("keeps the shell around account security for a student with a thesis", async () => {
    vi.stubGlobal("fetch", baseFetch());

    renderAt("/account/mfa");

    // The My thesis entry appears only once the student's requests have loaded,
    // which is when the active-thesis state applies.
    const nav = await screen.findByRole("navigation", { name: "Primary" });
    expect(await within(nav).findByRole("link", { name: "My thesis" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "Security" })).toBeInTheDocument();
    expect(document.title).toBe("Security · OficinaTFE");
    expect(await screen.findByRole("heading", { name: "Password" })).toBeInTheDocument();
    expect(screen.queryByText(/thesis workspace is loading/)).not.toBeInTheDocument();
  });

  it("shows an unknown address inside the shell for a student with a thesis", async () => {
    vi.stubGlobal("fetch", baseFetch());

    renderAt("/no-such-page");

    const nav = await screen.findByRole("navigation", { name: "Primary" });
    expect(await within(nav).findByRole("link", { name: "My thesis" })).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: "Page not found" }),
    ).toBeInTheDocument();
    expect(screen.queryByText(/thesis workspace is loading/)).not.toBeInTheDocument();
  });

  it("marks the waiting states as requiring no action", async () => {
    vi.stubGlobal(
      "fetch",
      baseFetch({
        "/api/v1/theses/thesis-1": () =>
          jsonResponse({ ...thesis, status: "PENDING_REGISTRAR_INSCRIPTION" }),
      }),
    );

    renderAt("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("heading", {
        name: "Wait for the Registrar's Office inscription",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("No action required")).toBeInTheDocument();
    expect(
      screen.getByText(
        "The agreement is complete and the inscription is pending with the Registrar's Office. We will notify you when it is confirmed.",
      ),
    ).toBeInTheDocument();
  });

  it("hides an inscribed thesis from the teacher request inbox", async () => {
    const inscribed = {
      ...activeRequest("thesis-1"),
      status: "ACCEPTED",
      topic_status: "ASSIGNED",
      thesis_status: "INSCRIBED",
    };
    vi.stubGlobal(
      "fetch",
      baseFetch({
        "/api/v1/topic-requests": () =>
          jsonResponse({
            items: [inscribed, activeRequest(null)],
            total: 2,
            limit: 100,
            offset: 0,
          }),
      }),
    );

    renderAt("/requests");

    expect(await screen.findByRole("heading", { name: "My requests" })).toBeInTheDocument();
    expect(screen.queryByText("Inscribed")).not.toBeInTheDocument();
  });

  it("sends a student with only a pending request to their requests", async () => {
    vi.stubGlobal(
      "fetch",
      baseFetch({
        "/api/v1/my-thesis": () => jsonResponse(null),
        "/api/v1/topic-requests": () =>
          jsonResponse({
            items: [{ ...activeRequest(null), status: "PENDING", thesis_id: null }],
            total: 1,
            limit: 100,
            offset: 0,
          }),
      }),
    );

    renderAt("/my-thesis");

    const myThesisNav = await waitFor(() =>
      screen.getByRole("navigation", { name: "Primary" }),
    );
    expect(
      within(myThesisNav).queryByRole("link", { name: "My thesis" }),
    ).not.toBeInTheDocument();
    expect(
      await screen.findByRole("heading", { name: "My requests" }),
    ).toBeInTheDocument();
  });
});
