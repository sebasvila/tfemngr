import { readFileSync } from "node:fs";

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createMemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../../App";
import { routes } from "../../app/routes";
import { translate } from "../../i18n";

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

const teacherSession = {
  ...session,
  user: {
    ...student,
    id: "user-teacher",
    person_id: "person-teacher",
    login_id: "teacher",
    first_name: "Terry",
    last_name: "Teacher",
    display_name: "Terry Teacher",
    email: "teacher@example.com",
    registrar_user_id: null,
    roles: ["TEACHER"],
  },
};

const topicFormOptions = {
  current_teacher_id: "teacher-1",
  degrees: [
    {
      id: "degree-1",
      code: "GINF",
      name: "Computer engineering",
      level: "UNDERGRADUATE",
      kind: "SINGLE",
      tfe_credits: 12,
    },
    {
      id: "degree-2",
      code: "GINF2",
      name: "Computer engineering (second)",
      level: "UNDERGRADUATE",
      kind: "SINGLE",
      tfe_credits: 12,
    },
    {
      id: "degree-double",
      code: "DDST",
      name: "Double degree in computer engineering",
      level: "UNDERGRADUATE",
      kind: "DOUBLE",
      tfe_credits: 24,
    },
  ],
  areas: [{ id: "area-1", code: "CS", name: "Computer Science" }],
  coadvisor_teachers: [],
  external_persons: [],
};

const topic = {
  id: "topic-1",
  owner_teacher_id: "teacher-1",
  owner_name: "Terry Teacher",
  owner_email: "teacher@example.com",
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
          topic_status: "OPEN",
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

    expect(
      await screen.findByRole("heading", { level: 1, name: "Topics catalogue" }),
    ).toBeInTheDocument();
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "teacher@example.com" })).toHaveAttribute(
      "href",
      "mailto:teacher@example.com",
    );
    // Interest from other students is not shown in the catalogue.
    expect(screen.queryByText(/Last interest/)).not.toBeInTheDocument();
    const primaryNav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(primaryNav).getByRole("link", { name: "Topics catalogue" })).toHaveAttribute(
      "href",
      "/topics",
    );
    expect(within(primaryNav).getByRole("link", { name: "My requests" })).toHaveAttribute(
      "href",
      "/requests",
    );
    expect(
      within(screen.getByRole("main")).queryByRole("link", { name: "My requests" }),
    ).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Request topic" }));
    const confirm = await screen.findByRole("alertdialog", {
      name: "Request “Reliable systems”?",
    });
    expect(within(confirm).getByText(/one active request at a time/)).toBeInTheDocument();
    expect(requested).toBe(false);
    fireEvent.click(within(confirm).getByRole("button", { name: "Request topic" }));
    await waitFor(() => expect(requested).toBe(true));
    const sentNotice = await screen.findByRole("status");
    expect(sentNotice).toHaveTextContent("Request sent to the topic advisor or tutor.");
  });

  it("sends nothing when the student cancels a topic request", async () => {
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
      if (path === "/api/v1/topics/topic-1/requests") requested = true;
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    const requestButton = await screen.findByRole("button", { name: "Request topic" });
    // A keyboard user activates the focused button; focus must come back to it.
    requestButton.focus();
    fireEvent.click(requestButton);
    const confirm = await screen.findByRole("alertdialog");
    expect(within(confirm).getByRole("button", { name: "Cancel" })).toHaveFocus();
    fireEvent.keyDown(confirm, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    expect(requestButton).toHaveFocus();
    expect(requested).toBe(false);
  });

  it("allows a student to reapply after an assigned-other closure", async () => {
    let requested = false;
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({ items: [topic], total: 1, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-closed",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              student_email: student.email,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "CANCELLED",
              closed_reason: "TOPIC_ASSIGNED_OTHER",
              topic_status: "OPEN",
              thesis_id: null,
              version: 1,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
            },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      if (path === "/api/v1/topics/topic-1/requests" && request.method === "POST") {
        requested = true;
        return jsonResponse({
          id: "request-closed",
          topic_id: "topic-1",
          topic_title: topic.title,
          student_id: "student-1",
          student_name: student.display_name,
          student_email: student.email,
          degree_id: "degree-1",
          degree_code: "GINF",
          status: "PENDING",
          closed_reason: null,
          topic_status: "OPEN",
          thesis_id: null,
          version: 2,
          created_at: topic.created_at,
          updated_at: topic.updated_at,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    const requestButton = await screen.findByRole("button", { name: "Request topic" });
    expect(requestButton).toBeEnabled();
    fireEvent.click(requestButton);
    fireEvent.click(
      within(await screen.findByRole("alertdialog")).getByRole("button", {
        name: "Request topic",
      }),
    );
    await waitFor(() => expect(requested).toBe(true));
    const sentNotice = await screen.findByRole("status");
    expect(sentNotice).toHaveTextContent("Request sent to the topic advisor or tutor.");
  });

  it("explains a withdrawn request instead of disabling the request action", async () => {
    const withdrawn = {
      id: "request-withdrawn",
      topic_id: "topic-1",
      topic_title: topic.title,
      student_id: "student-1",
      student_name: student.display_name,
      student_email: student.email,
      degree_id: "degree-1",
      degree_code: "GINF",
      status: "CANCELLED",
      topic_status: "OPEN",
      thesis_id: null,
      version: 2,
      created_at: topic.created_at,
      updated_at: topic.updated_at,
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({ items: [topic], total: 1, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({ items: [withdrawn], total: 1, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/topics"] })} />);

    expect(await screen.findByText("Withdrawn")).toBeInTheDocument();
    expect(screen.getByText("You withdrew this request.")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Request topic" }),
    ).not.toBeInTheDocument();
  });

  it("uses offer terminology on the Catalan student catalogue", async () => {
    const catalanSession = {
      ...session,
      user: { ...student, locale: "ca" },
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(catalanSession);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    window.localStorage.setItem("tfemngr.locale", "ca");
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    expect(
      await screen.findByRole("heading", { level: 1, name: "Catàleg d'ofertes" }),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("Només veieu les ofertes de projecte que podeu sol·licitar."),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("No hi ha ofertes de projecte publicades per a la vostra titulació."),
    ).toBeInTheDocument();
  });

  it("opens the full rendered abstract from the catalogue", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              ...topic,
              abstract: "A **formatted** abstract.\n\n- first point\n- second point",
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
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    const trigger = await screen.findByRole("button", {
      name: "Open full abstract for Reliable systems",
    });
    expect(trigger).toHaveTextContent(
      "A formatted abstract. first point second point",
    );
    fireEvent.click(trigger);

    const dialog = await screen.findByRole("dialog", { name: "Reliable systems" });
    expect(within(dialog).getByText("formatted").tagName).toBe("STRONG");
    expect(within(dialog).getByText("first point").tagName).toBe("LI");
    expect(within(dialog).getByText("second point").tagName).toBe("LI");
  });

  it("labels topic supervisors by academic role", async () => {
    const advisorTopic = {
      ...topic,
      id: "topic-a",
      title: "Advisor topic",
      coadvisor: {
        teacher_id: "teacher-2",
        external_person_id: null,
        display_name: "Co Teacher",
        organisation: null,
        email: "co.teacher@example.com",
      },
    };
    const tutorTopic = {
      ...topic,
      id: "topic-b",
      title: "Tutor topic",
      modality: "B",
      coadvisor: null,
      external_advisor: {
        external_person_id: "external-1",
        display_name: "Elena Bosch",
        organisation: "ACME",
        email: "elena@example.com",
      },
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({
          items: [advisorTopic, tutorTopic],
          total: 2,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    expect(await screen.findByText(/Advisor: Terry Teacher/)).toBeInTheDocument();
    expect(screen.getByText(/Co-advisor: Co Teacher/)).toBeInTheDocument();
    expect(screen.getByText(/Tutor: Terry Teacher/)).toBeInTheDocument();
    expect(screen.getByText(/External advisor: Elena Bosch/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "co.teacher@example.com" })).toHaveAttribute(
      "href",
      "mailto:co.teacher@example.com",
    );
    expect(screen.getByRole("link", { name: "elena@example.com" })).toHaveAttribute(
      "href",
      "mailto:elena@example.com",
    );
    expect(screen.queryByText(/Owner:/)).not.toBeInTheDocument();
  });

  it("shows the last interest timestamp with the topic, not confidentiality", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topics/form-options" && request.method === "GET") {
        return jsonResponse(topicFormOptions);
      }
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({
          items: [{ ...topic, last_interest_at: "2026-11-04T12:00:00Z" }],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    const lastInterest = await screen.findByText(/Last interest:/);
    expect(lastInterest.closest("td")).toHaveAttribute("data-label", "Topic");
    const confidentiality = screen.getByText("Not confidential").closest("td");
    expect(confidentiality).toHaveAttribute("data-label", "Confidentiality");
    expect(within(confidentiality as HTMLElement).queryByText(/Last interest:/)).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "teacher@example.com" }),
    ).not.toBeInTheDocument();
  });

  it("labels approved confidentiality as confidential and shows the embargo window", async () => {
    const confidentialTopic = {
      ...topic,
      confidentiality: {
        id: "confidentiality-1",
        topic_id: "topic-1",
        topic_title: topic.title,
        owner_name: "Terry Teacher",
        reason: "CONFIDENTIAL_INDUSTRY_CONTRACT",
        justification: "The contract requires restricted access.",
        status: "APPROVED",
        window_months: 24,
        decision_note: null,
        decided_at: "2026-11-05T10:00:00Z",
        version: 1,
        created_at: "2026-11-04T10:00:00Z",
        updated_at: "2026-11-05T10:00:00Z",
      },
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topics/form-options" && request.method === "GET") {
        return jsonResponse(topicFormOptions);
      }
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({
          items: [confidentialTopic],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    expect(await screen.findByText("Confidential")).toBeInTheDocument();
    expect(screen.getByText("Embargo: 24 months")).toBeInTheDocument();
    expect(screen.queryByText("Approved")).not.toBeInTheDocument();
  });

  it("keeps single and double degree offerings mutually exclusive", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topics/form-options" && request.method === "GET") {
        return jsonResponse(topicFormOptions);
      }
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    const newTopic = await screen.findByRole("button", { name: "New topic" });
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "My topics",
      }),
    ).toHaveAttribute("href", "/topics");
    await waitFor(() => expect(newTopic).toBeEnabled());
    fireEvent.click(newTopic);
    const dialog = await screen.findByRole("dialog", { name: "Create topic" });
    fireEvent.change(within(dialog).getByRole("textbox", { name: "Title" }), {
      target: { value: "New reliable systems" },
    });
    fireEvent.change(within(dialog).getByRole("textbox", { name: /Abstract/ }), {
      target: { value: "**Important** abstract" },
    });
    expect(within(dialog).getByText("Important").tagName).toBe("STRONG");
    const create = within(dialog).getByRole("button", { name: "Create topic" });
    expect(create).toBeEnabled();
    fireEvent.click(create);
    expect(
      await within(dialog).findByText("Select at least one degree."),
    ).toBeInTheDocument();
    const single = within(dialog).getByRole("checkbox", {
      name: /GINFComputer engineering/,
    });
    const double = within(dialog).getByRole("checkbox", { name: /DDST/ });

    fireEvent.click(double);
    expect(double).toBeChecked();
    expect(
      within(dialog).queryByText("Select at least one degree."),
    ).not.toBeInTheDocument();

    fireEvent.click(single);
    expect(single).toBeChecked();
    expect(double).not.toBeChecked();

    fireEvent.click(double);
    expect(double).toBeChecked();
    expect(single).not.toBeChecked();

    const secondSingle = within(dialog).getByRole("checkbox", { name: /GINF2/ });
    fireEvent.click(single);
    fireEvent.click(secondSingle);
    expect(single).toBeChecked();
    expect(secondSingle).toBeChecked();
    expect(double).not.toBeChecked();
  });

  it("redirects an assigned student from published topics to the thesis", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-1",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "ACCEPTED",
              topic_status: "OPEN",
              thesis_id: "thesis-1",
              version: 2,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
            },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      if (path === "/api/v1/theses/thesis-1" && request.method === "GET") {
        return jsonResponse(thesis);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    expect(
      await screen.findByRole("tab", { name: "State and actions" }),
    ).toBeInTheDocument();
    // The state tab carries the process, not the title; the detail tab has it.
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "State and actions" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Detail" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Published topics" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "TFE" })).not.toBeInTheDocument();
  });

  it("redirects an inscribed student from published topics to the inscribed thesis", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-1",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "ACCEPTED",
              topic_status: "OPEN",
              thesis_id: "thesis-1",
              version: 2,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
            },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      if (path === "/api/v1/theses/thesis-1" && request.method === "GET") {
        return jsonResponse({
          ...thesis,
          status: "INSCRIBED",
          registrar_reference: "REG-INSC-1",
          registrar_confirmed_at: "2026-11-05T10:00:00Z",
          agreement: {
            ...thesis.agreement,
            student_accepted_at: "2026-11-04T10:00:00Z",
            approver_accepted_at: "2026-11-04T09:00:00Z",
          },
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    expect(
      await screen.findByRole("tab", { name: "State and actions" }),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "Detail" }));
    expect(
      await screen.findByText("Registrar inscription"),
    ).toBeInTheDocument();
    expect(screen.getByText("Confirmed with reference REG-INSC-1.")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Published topics" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "TFE" })).not.toBeInTheDocument();
  });

  it("redirects a student with a pending request from published topics to their requests", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-pending",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "PENDING",
              topic_status: "OPEN",
              thesis_id: null,
              version: 1,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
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
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    expect(await screen.findByRole("heading", { name: "My requests" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Published topics" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "TFE" })).not.toBeInTheDocument();
  });

  it("keeps My requests after assignment but removes the unused Back to topics action", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-1",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "ACCEPTED",
              topic_status: "OPEN",
              thesis_id: "thesis-1",
              thesis_status: "PENDING_REGISTRAR_INSCRIPTION",
              version: 2,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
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
    const router = createMemoryRouter(routes, { initialEntries: ["/requests"] });
    render(<App router={router} />);

    expect(await screen.findByRole("heading", { name: "My requests" })).toBeInTheDocument();
    expect(await screen.findByRole("link", { name: "Open thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-1/workspace",
    );
    expect(screen.queryByRole("columnheader", { name: "Student" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Back to topics" })).not.toBeInTheDocument();
  });

  it("keeps a student's pending request in their own list", async () => {
    const pending = {
      id: "request-new",
      topic_id: "topic-1",
      topic_title: "Reliable systems",
      student_id: "student-1",
      student_name: student.display_name,
      student_email: student.email,
      degree_id: "degree-1",
      degree_code: "GINF",
      status: "PENDING",
      topic_status: "OPEN",
      thesis_id: null,
      version: 1,
      created_at: topic.created_at,
      updated_at: topic.updated_at,
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/my-thesis") return jsonResponse(null);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({ items: [pending], total: 1, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/requests"] })} />);

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Withdraw request" })).toBeInTheDocument();
  });

  it("asks before withdrawing a request and does nothing on cancel", async () => {
    let withdrawn = 0;
    const pending = {
      id: "request-new",
      topic_id: "topic-1",
      topic_title: "Reliable systems",
      student_id: "student-1",
      student_name: student.display_name,
      student_email: student.email,
      degree_id: "degree-1",
      degree_code: "GINF",
      status: "PENDING",
      topic_status: "OPEN",
      thesis_id: null,
      version: 1,
      created_at: topic.created_at,
      updated_at: topic.updated_at,
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({ items: [pending], total: 1, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topic-requests/request-new/withdraw") {
        withdrawn += 1;
        return jsonResponse({ ...pending, status: "CANCELLED" });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/requests"] })} />);

    fireEvent.click(await screen.findByLabelText("More actions for Reliable systems"));
    fireEvent.click(await screen.findByRole("button", { name: "Withdraw request" }));
    let confirm = await screen.findByRole("alertdialog", { name: "Withdraw your request?" });
    expect(
      within(confirm).getByText(
        "The advisor or tutor of “Reliable systems” is notified. You cannot request this topic again.",
      ),
    ).toBeInTheDocument();
    fireEvent.click(within(confirm).getByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    expect(withdrawn).toBe(0);

    fireEvent.click(screen.getByLabelText("More actions for Reliable systems"));
    fireEvent.click(screen.getByRole("button", { name: "Withdraw request" }));
    confirm = await screen.findByRole("alertdialog", { name: "Withdraw your request?" });
    fireEvent.click(within(confirm).getByRole("button", { name: "Withdraw request" }));
    expect(await screen.findByText("Request withdrawn.")).toBeInTheDocument();
    expect(withdrawn).toBe(1);
  });

  it("shows the request confirmation on My requests after leaving the catalogue", async () => {
    let requested = false;
    const pending = {
      id: "request-1",
      topic_id: "topic-1",
      topic_title: topic.title,
      student_id: "student-1",
      student_name: student.display_name,
      degree_id: "degree-1",
      degree_code: "GINF",
      status: "PENDING",
      topic_status: "OPEN",
      thesis_id: null,
      version: 1,
      created_at: topic.created_at,
      updated_at: topic.updated_at,
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({ items: [topic], total: 1, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        const items = requested ? [pending] : [];
        return jsonResponse({ items, total: items.length, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topics/topic-1/requests" && request.method === "POST") {
        requested = true;
        return jsonResponse(pending);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/topics"] });
    render(<App router={router} />);

    fireEvent.click(await screen.findByRole("button", { name: "Request topic" }));
    fireEvent.click(
      within(await screen.findByRole("alertdialog")).getByRole("button", {
        name: "Request topic",
      }),
    );

    expect(await screen.findByRole("heading", { name: "My requests" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent(
      "Request sent to the topic advisor or tutor.",
    );
    expect(router.state.location.pathname).toBe("/requests");
  });

  it("asks before rejecting a request and names the student", async () => {
    let rejected = false;
    const pending = {
      id: "pending-1",
      topic_id: "topic-2",
      topic_title: "Embedded systems",
      student_id: "student-3",
      student_name: "Cesc Student",
      student_email: "cesc@example.com",
      degree_id: "degree-1",
      degree_code: "GINF",
      status: "PENDING",
      topic_status: "OPEN",
      thesis_id: null,
      version: 1,
      created_at: "2026-11-05T09:00:00Z",
      updated_at: "2026-11-05T09:00:00Z",
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        const items = rejected ? [] : [pending];
        return jsonResponse({ items, total: items.length, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/topic-requests/pending-1/reject") {
        rejected = true;
        return jsonResponse({ ...pending, status: "REJECTED" });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/requests"] })} />);

    fireEvent.click(await screen.findByLabelText("More actions for Cesc Student"));
    fireEvent.click(await screen.findByRole("button", { name: "Reject" }));
    const confirm = await screen.findByRole("alertdialog", {
      name: "Reject Cesc Student’s request?",
    });
    expect(
      within(confirm).getByText(
        "Cesc Student is notified and cannot request “Embedded systems” again.",
      ),
    ).toBeInTheDocument();
    expect(rejected).toBe(false);
    fireEvent.click(within(confirm).getByRole("button", { name: "Reject request" }));
    expect(await screen.findByText("Request rejected.")).toBeInTheDocument();
    expect(rejected).toBe(true);
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
  });

  it("shows a draft thesis as awaiting the student's acceptance", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-1",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "ACCEPTED",
              topic_status: "ASSIGNED",
              thesis_id: "thesis-1",
              thesis_status: "DRAFT",
              version: 2,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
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
    const router = createMemoryRouter(routes, { initialEntries: ["/requests"] });
    render(<App router={router} />);

    expect(await screen.findByText("Awaiting your acceptance")).toBeInTheDocument();
    expect(screen.getByText("Draft thesis ready")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Review thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-1/workspace",
    );
  });

  it("groups teacher requests by topic", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        expect(new URL(request.url).searchParams.get("workspace")).toBe("TEACHER");
        return jsonResponse({
          items: [
            {
              id: "request-1",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              student_email: student.email,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "ACCEPTED",
              topic_status: "ASSIGNED",
              thesis_id: "thesis-1",
              thesis_status: "DRAFT",
              version: 2,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
            },
            {
              id: "request-2",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-2",
              student_name: "Bea Student",
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "CANCELLED",
              closed_reason: "TOPIC_ASSIGNED_OTHER",
              topic_status: "ASSIGNED",
              thesis_id: null,
              version: 1,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
            },
            {
              id: "request-3",
              topic_id: "topic-2",
              topic_title: "Embedded systems",
              student_id: "student-3",
              student_name: "Cesc Student",
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "PENDING",
              topic_status: "OPEN",
              thesis_id: null,
              version: 1,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
            },
          ],
          total: 3,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/requests"] });
    render(<App router={router} />);

    expect(await screen.findByRole("heading", { level: 1, name: "Request inbox" })).toBeInTheDocument();
    // A decided request belongs to its assigned topic, not to the inbox.
    expect(await screen.findByText("Embedded systems")).toBeInTheDocument();
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.queryByText("Closed")).not.toBeInTheDocument();
    expect(screen.getByText("Requests: 1")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Accept" })).toBeInTheDocument();
  });

  it("defaults the teacher inbox to pending decisions", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "pending-1",
              topic_id: "topic-2",
              topic_title: "Embedded systems",
              student_id: "student-3",
              student_name: "Cesc Student",
              student_email: "cesc@example.com",
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "PENDING",
              topic_status: "OPEN",
              thesis_id: null,
              version: 1,
              created_at: "2026-11-05T09:00:00Z",
              updated_at: "2026-11-05T09:00:00Z",
            },
            {
              id: "decided-1",
              topic_id: "topic-1",
              topic_title: "Reliable systems",
              student_id: "student-1",
              student_name: "Ada Student",
              student_email: "ada@example.com",
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "ACCEPTED",
              topic_status: "ASSIGNED",
              thesis_id: "thesis-1",
              thesis_status: "INSCRIBED",
              version: 2,
              created_at: "2026-11-04T09:00:00Z",
              updated_at: "2026-11-04T09:00:00Z",
            },
          ],
          total: 2,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/requests"] })} />);

    expect(await screen.findByText("Embedded systems")).toBeInTheDocument();
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("columnheader", { name: "Thesis" }),
    ).not.toBeInTheDocument();
    const nav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(nav).getByRole("link", { name: /Request inbox/ })).toHaveTextContent("1");
  });

  it("shows an all-caught-up inbox with no pending decisions", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topic-requests") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/requests"] })} />);

    expect(await screen.findByRole("heading", { name: "All caught up" })).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Back to topics" }),
    ).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "My topics",
      }),
    ).toHaveAttribute("href", "/topics");
  });

  it("filters the inbox to one topic from the assigned tab link", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-1",
              topic_id: "topic-1",
              topic_title: "Reliable systems",
              student_id: "student-1",
              student_name: "Ada Student",
              student_email: "ada@example.com",
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "ACCEPTED",
              topic_status: "ASSIGNED",
              thesis_id: "thesis-1",
              thesis_status: "INSCRIBED",
              version: 2,
              created_at: "2026-11-04T09:00:00Z",
              updated_at: "2026-11-04T09:00:00Z",
            },
            {
              id: "request-2",
              topic_id: "topic-2",
              topic_title: "Embedded systems",
              student_id: "student-3",
              student_name: "Cesc Student",
              student_email: "cesc@example.com",
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "PENDING",
              topic_status: "OPEN",
              thesis_id: null,
              version: 1,
              created_at: "2026-11-05T09:00:00Z",
              updated_at: "2026-11-05T09:00:00Z",
            },
          ],
          total: 2,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(
      <App
        router={createMemoryRouter(routes, {
          initialEntries: ["/requests?topic=topic-1"],
        })}
      />,
    );

    expect(await screen.findByText(/History of/)).toBeInTheDocument();
    expect(screen.getByText("Reliable systems")).toBeInTheDocument();
    expect(screen.queryByText("Embedded systems")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Show the whole inbox" })).toHaveAttribute(
      "href",
      "/requests",
    );
  });

  it("shows a closed assigned-other request to the student", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-closed",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              student_email: student.email,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "CANCELLED",
              closed_reason: "TOPIC_ASSIGNED_OTHER",
              topic_status: "ASSIGNED",
              thesis_id: null,
              version: 1,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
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
    const router = createMemoryRouter(routes, { initialEntries: ["/requests"] });
    render(<App router={router} />);

    expect(await screen.findByText("Closed")).toBeInTheDocument();
    expect(screen.getByText("Closed — no thesis")).toBeInTheDocument();
    expect(screen.queryByText("No thesis yet")).not.toBeInTheDocument();
    expect(screen.getByText("Topic assigned to another student")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Withdraw request" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: student.email })).not.toBeInTheDocument();
  });

  it("links a pending request to its rejected thesis", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-pending",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "PENDING",
              topic_status: "OPEN",
              thesis_id: "thesis-1",
              thesis_status: "CANCELLED",
              thesis_registrar_rejection: true,
              version: 1,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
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
    const router = createMemoryRouter(routes, {
      initialEntries: ["/requests?topic=topic-1"],
    });
    render(<App router={router} />);

    expect(await screen.findByText("Inscription rejected")).toBeInTheDocument();
    expect(
      screen.getByText("Previous inscription rejected; the topic is published again."),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View rejected thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-1/workspace",
    );
  });

  it("does not offer acceptance while the topic is assigned", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({
          items: [
            {
              id: "request-pending",
              topic_id: "topic-1",
              topic_title: topic.title,
              student_id: "student-1",
              student_name: student.display_name,
              degree_id: "degree-1",
              degree_code: "GINF",
              status: "PENDING",
              topic_status: "ASSIGNED",
              thesis_id: null,
              version: 1,
              created_at: topic.created_at,
              updated_at: topic.updated_at,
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
    const router = createMemoryRouter(routes, { initialEntries: ["/requests"] });
    render(<App router={router} />);

    expect(await screen.findByRole("heading", { level: 1, name: "Request inbox" })).toBeInTheDocument();
    expect(await screen.findByText("Topic assigned to another student")).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "Student" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reject" })).toBeInTheDocument();
  });

  it("leaves the topics destination to the rail in My requests", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/topic-requests" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/requests"] });
    render(<App router={router} />);

    expect(
      await screen.findByRole("heading", { level: 1, name: "My requests" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Back to topics" }),
    ).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "Topics catalogue",
      }),
    ).toHaveAttribute("href", "/topics");
  });

  it("shows email signatures as text when the account cannot edit them", async () => {
    const clerkSession = {
      ...session,
      user: {
        ...student,
        id: "user-clerk",
        person_id: "person-clerk",
        login_id: "clerk",
        roles: ["CLERK_ADMIN"],
      },
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(clerkSession);
      if (path === "/api/v1/admin/settings/topic-inactivity") {
        return jsonResponse({
          terms: 4,
          version: 1,
          updated_at: "2026-11-04T09:00:00Z",
        });
      }
      if (path === "/api/v1/admin/settings/email-signature") {
        return jsonResponse({
          ca: "Oficina TFE\nUniversitat",
          en: "TFE Office\nUniversity",
          max_length: 200,
          version: 1,
          updated_at: "2026-11-04T09:00:00Z",
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(
      <App router={createMemoryRouter(routes, { initialEntries: ["/admin/settings"] })} />,
    );

    expect(await screen.findByText(/Oficina TFE/)).toBeInTheDocument();
    expect(screen.getByText(/TFE Office/)).toBeInTheDocument();
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
    expect(screen.queryByText(/of 200 characters/)).not.toBeInTheDocument();
    expect(
      screen.queryByText(/Changes also apply to emails already queued/),
    ).not.toBeInTheDocument();
    expect(
      screen.getAllByText("This view is read-only for your account.").length,
    ).toBeGreaterThanOrEqual(1);
  });
});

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
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

describe("thesis agreement screen", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("records the student acceptance", async () => {
    let accepted = false;
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/theses/thesis-1" && request.method === "GET") {
        return jsonResponse(
          accepted
            ? {
                ...thesis,
                agreement: {
                  ...thesis.agreement,
                  student_accepted_at: "2026-11-04T10:00:00Z",
                  student_accepted_by_user_id: "user-student",
                  student_accepted_thesis_version: 1,
                },
              }
            : thesis,
        );
      }
      if (path === "/api/v1/theses/thesis-1/agreement/accept") {
        accepted = true;
        return jsonResponse(thesis);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/theses/thesis-1"] });
    render(<App router={router} />);

    expect(await screen.findByRole("heading", { name: "Reliable systems" })).toBeInTheDocument();
    expect(screen.getByText("A topic about reliable systems.")).toBeInTheDocument();
    expect(screen.getByText("GINF · Computer engineering")).toBeInTheDocument();
    expect(screen.getByText("Bachelor")).toBeInTheDocument();
    expect(
      screen.queryByText(
        "The thesis is created from the assigned topic and keeps its own snapshot.",
      ),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText(
        "The advisor or tutor has already accepted the agreement. The student must accept it to request inscription.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Advisor or tutor acceptance")).toBeInTheDocument();
    expect(screen.getByText("Student acceptance")).toBeInTheDocument();
    expect(screen.getByText("Registered stamps")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Accept agreement" }));
    expect(await screen.findByText("Acceptance recorded.")).toBeInTheDocument();
  });

  it("keeps later stamps not reached and numbers repeated supervisor roles", async () => {
    const twoCoAdvisors = {
      ...thesis,
      supervisors: [
        ...thesis.supervisors,
        {
          role: "CO_ADVISOR",
          teacher_id: "teacher-2",
          external_person_id: null,
          display_name: "Co One",
          organisation: null,
          email: "co1@example.com",
        },
        {
          role: "CO_ADVISOR",
          teacher_id: "teacher-3",
          external_person_id: null,
          display_name: "Co Two",
          organisation: null,
          email: "co2@example.com",
        },
      ],
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/theses/thesis-1" && request.method === "GET") {
        return jsonResponse(twoCoAdvisors);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(
      <App router={createMemoryRouter(routes, { initialEntries: ["/theses/thesis-1"] })} />,
    );

    expect(await screen.findByText("Registered stamps")).toBeInTheDocument();
    expect(screen.getByText("Co-advisor 1")).toBeInTheDocument();
    expect(screen.getByText("Co-advisor 2")).toBeInTheDocument();
    expect(
      screen.getByText("Waiting for the student to accept the agreement."),
    ).toBeInTheDocument();
    expect(screen.getByText("Starts once the agreement is complete.")).toBeInTheDocument();
    expect(screen.getAllByText("Not reached").length).toBeGreaterThanOrEqual(4);
  });

  it("rejects a draft thesis and returns to the published catalogue", async () => {
    let rejected = false;
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/theses/thesis-1" && request.method === "GET") {
        return jsonResponse(thesis);
      }
      if (path === "/api/v1/theses/thesis-1/reject" && request.method === "POST") {
        rejected = true;
        return new Response(null, { status: 204 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/theses/thesis-1"] });
    render(<App router={router} />);

    expect(await screen.findByRole("button", { name: "Reject thesis" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Reject thesis" }));
    const confirm = await screen.findByRole("alertdialog", { name: "Reject this thesis?" });
    expect(
      within(confirm).getByText(
        "The draft thesis is deleted and you cannot request “Reliable systems” again. The topic is published again for other students.",
      ),
    ).toBeInTheDocument();
    expect(rejected).toBe(false);
    fireEvent.click(within(confirm).getByRole("button", { name: "Reject thesis" }));
    expect(await screen.findByRole("heading", { name: "Thesis rejected" })).toBeInTheDocument();
    expect(rejected).toBe(true);
    expect(
      screen.getByText(
        "The draft thesis was deleted, your request was rejected, and the topic is published again.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Back to topics" })).toHaveAttribute(
      "href",
      "/topics",
    );
  });

  it("labels acceptance for the tutor in modality B", async () => {
    const tutorThesis = {
      ...thesis,
      modality: "B",
      supervisors: [
        {
          role: "TUTOR",
          teacher_id: "teacher-1",
          external_person_id: null,
          display_name: "Terry Teacher",
          organisation: null,
          email: "teacher@example.com",
        },
        {
          role: "ADVISOR",
          teacher_id: null,
          external_person_id: "external-1",
          display_name: "Elena Bosch",
          organisation: "Andorra Telecom",
          email: "elena@example.com",
        },
      ],
    };
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/theses/thesis-1" && request.method === "GET") {
        return jsonResponse(tutorThesis);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/theses/thesis-1"] });
    render(<App router={router} />);

    expect(await screen.findByRole("heading", { name: "Reliable systems" })).toBeInTheDocument();
    expect(screen.getByText("Advisor or tutor acceptance")).toBeInTheDocument();
    expect(screen.queryByText("Advisor acceptance")).not.toBeInTheDocument();
    expect(screen.queryByText("Tutor acceptance")).not.toBeInTheDocument();
  });

  it("does not ask the topic owner to accept the auto-signed agreement", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/theses/thesis-1" && request.method === "GET") {
        return jsonResponse(thesis);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/theses/thesis-1"] });
    render(<App router={router} />);

    expect(await screen.findByRole("heading", { name: "Reliable systems" })).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "student@example.com" }),
    ).toHaveAttribute("href", "mailto:student@example.com");
    expect(
      screen.queryByRole("link", { name: "teacher@example.com" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept agreement" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Reject thesis" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Withdraw acceptance" })).not.toBeInTheDocument();
  });

  it("shows the registrar rejection on the cancelled thesis", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/theses/thesis-1" && request.method === "GET") {
        return jsonResponse({
          ...thesis,
          status: "CANCELLED",
          registrar_rejection: {
            reason: "THESIS_DATA_MISMATCH",
            notes: "The registrar rejected the inscription.",
            external_reference: "REG-REJECT-1",
            rejected_at: "2026-11-04T12:00:00Z",
          },
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/theses/thesis-1"] });
    render(<App router={router} />);

    expect(await screen.findByText("Registrar inscription rejected")).toBeInTheDocument();
    expect(
      screen.getByText("Reason: Thesis data mismatch. The topic is published again."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept agreement" })).not.toBeInTheDocument();
  });

  it("does not offer acceptance while the Registrar's Office confirmation is pending", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/theses/thesis-1" && request.method === "GET") {
        return jsonResponse({
          ...thesis,
          status: "PENDING_REGISTRAR_INSCRIPTION",
          agreement: {
            ...thesis.agreement,
            student_accepted_at: "2026-11-04T10:00:00Z",
            approver_accepted_at: "2026-11-04T10:05:00Z",
          },
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/theses/thesis-1"] });
    render(<App router={router} />);

    expect(
      await screen.findByText(
        "The agreement is complete and the inscription is pending with the Registrar's Office.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept agreement" })).not.toBeInTheDocument();
  });

  it("lists the teacher's own theses in progress", async () => {
    let requestedScope: string | null = null;
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const url = new URL(request.url);
      if (url.pathname === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (url.pathname === "/api/v1/tfe-overview/theses") {
        requestedScope = url.searchParams.get("scope");
        return jsonResponse({
          items: [
            {
              id: "thesis-1",
              title: "Reliable systems",
              student_name: "Ada Student",
              student_email: "student@example.com",
              degree_codes: ["GINF"],
              status: "INSCRIBED",
              modality: "A",
              supervisors: [],
              registrar_reference: "REG-7",
              registrar_confirmed_at: "2026-11-06T10:00:00Z",
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-06T10:00:00Z",
            },
            {
              id: "thesis-2",
              title: "Embedded systems",
              student_name: "Cesc Student",
              student_email: "cesc@example.com",
              degree_codes: ["GINF"],
              status: "DRAFT",
              modality: "A",
              supervisors: [],
              registrar_reference: null,
              registrar_confirmed_at: null,
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-05T10:00:00Z",
            },
          ],
          total: 2,
          limit: 100,
          offset: 0,
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    const router = createMemoryRouter(routes, { initialEntries: ["/theses-in-progress"] });
    render(<App router={router} />);

    expect(
      await screen.findByRole("heading", { level: 1, name: "My theses" }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("heading", { level: 2, name: "Theses by next action" }),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "My theses",
      }),
    ).toHaveAttribute("href", "/theses-in-progress");
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText("Embedded systems")).toBeInTheDocument();
    expect(screen.getByText("student@example.com")).toBeInTheDocument();
    expect(document.querySelectorAll("table.data-table")).toHaveLength(1);
    expect(
      screen.getByRole("heading", { level: 3, name: "Waiting for the student" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 3, name: "Inscribed" }),
    ).toBeInTheDocument();
    expect(requestedScope).toBe("MINE");
  });
});

describe("teacher topic tabs", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  const assignedTopic = {
    ...topic,
    id: "topic-2",
    title: "Predictive maintenance",
    status: "ASSIGNED",
    thesis: {
      id: "thesis-2",
      student_name: "Ada Student",
      degree_codes: ["GINF"],
      status: "INSCRIBED",
      registrar_reference: "REG-7",
      registrar_confirmed_at: "2026-11-06T10:00:00Z",
      registrar_rejection_reason: null,
      registrar_rejected_at: null,
    },
  };

  function topicsFetch(items: unknown[]) {
    return vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/topics/form-options" && request.method === "GET") {
        return jsonResponse(topicFormOptions);
      }
      if (path === "/api/v1/topics" && request.method === "GET") {
        return jsonResponse({ items, total: items.length, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
  }

  it("keeps row actions quiet and destructive actions in the overflow menu", async () => {
    const draftTopic = {
      ...topic,
      id: "topic-draft",
      title: "Draft systems",
      status: "DRAFT",
    };
    vi.stubGlobal("fetch", topicsFetch([draftTopic, topic]));
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/topics"] })} />);

    const publish = await screen.findByRole("button", { name: "Publish" });
    expect(publish).toHaveClass("button-secondary");
    expect(screen.getByRole("button", { name: "New topic" })).not.toHaveClass(
      "button-secondary",
    );

    const menu = screen.getByLabelText("More actions for Reliable systems").closest("details");
    expect(menu).not.toBeNull();
    expect(
      within(menu as HTMLElement).getByRole("button", { name: "Return to draft" }),
    ).toHaveClass("button-danger");
  });

  it("asks before returning a published topic to draft", async () => {
    let disabled = false;
    const confidentialTopic = {
      ...topic,
      confidentiality: {
        id: "confidentiality-1",
        topic_id: "topic-1",
        topic_title: topic.title,
        owner_name: "Terry Teacher",
        reason: "CONFIDENTIAL_INDUSTRY_CONTRACT",
        justification: "The contract requires restricted access.",
        status: "APPROVED",
        window_months: 24,
        decision_note: null,
        decided_at: "2026-11-05T10:00:00Z",
        version: 1,
        created_at: "2026-11-04T10:00:00Z",
        updated_at: "2026-11-05T10:00:00Z",
      },
    };
    const listing = topicsFetch([confidentialTopic]);
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const request = requestOf(input, init);
        if (new URL(request.url).pathname === "/api/v1/topics/topic-1/disable") {
          disabled = true;
          return jsonResponse({ ...confidentialTopic, status: "DRAFT" });
        }
        return listing(input, init);
      }),
    );
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/topics"] })} />);

    fireEvent.click(await screen.findByLabelText("More actions for Reliable systems"));
    fireEvent.click(await screen.findByRole("button", { name: "Return to draft" }));
    const confirm = await screen.findByRole("alertdialog", {
      name: "Return “Reliable systems” to draft?",
    });
    expect(
      within(confirm).getByText(
        "The topic stops being published. Pending requests are cancelled and their students are notified. The approved confidentiality is withdrawn; request it again before publishing.",
      ),
    ).toBeInTheDocument();
    expect(disabled).toBe(false);
    fireEvent.click(within(confirm).getByRole("button", { name: "Return to draft" }));
    await waitFor(() => expect(disabled).toBe(true));
    expect(await screen.findByText("Topic returned to draft.")).toBeInTheDocument();
  });

  it("separates assigned offers from the offers tab", async () => {
    vi.stubGlobal("fetch", topicsFetch([topic, assignedTopic]));
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/topics"] })} />);

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(document.querySelector(".table-wrap-responsive")).toBeInTheDocument();
    expect(document.querySelector("td.row-actions-cell")).toBeInTheDocument();
    expect(screen.queryByText("Predictive maintenance")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: /Assigned/ }));

    expect(await screen.findByText("Predictive maintenance")).toBeInTheDocument();
    expect(screen.getByText("Ada Student")).toBeInTheDocument();
    expect(screen.getByText("Inscribed")).toBeInTheDocument();
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-2?from=assigned",
    );
  });

  it("underlines every inline link, including muted ones", async () => {
    vi.stubGlobal("fetch", topicsFetch([{ ...topic, owner_email: "co@example.com" }]));
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/topics"] })} />);

    // jsdom does not load the stylesheet, so the rule is asserted against the
    // stylesheet itself and the markup that it must reach.
    const email = await screen.findByRole("link", { name: "co@example.com" });
    expect(email.parentElement).toHaveClass("cell-subtitle");

    const css = readFileSync(`${process.cwd()}/src/styles.css`, "utf8");
    expect(css).toMatch(
      /a \{[^}]*text-decoration: underline;[^}]*\}/,
    );
    expect(css).toMatch(
      /\.cell-subtitle a,\s*\.thesis-fact-sub a,[^{]*\{[^}]*color: var\(--accent\);/,
    );
  });

  it("opens a teacher's offer abstract from the title", async () => {
    vi.stubGlobal("fetch", topicsFetch([{ ...topic, abstract: "Full abstract text." }]));
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/topics"] })} />);

    fireEvent.click(
      await screen.findByRole("button", { name: "Open full abstract for Reliable systems" }),
    );

    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText("Full abstract text.")).toBeInTheDocument();
  });

  it("shows the tab counts in parentheses in Catalan", () => {
    for (const locale of ["en", "ca"] as const) {
      expect(translate(locale, "tfe.topic.offersCount", { count: 3 })).toBe("(3)");
      expect(translate(locale, "tfe.topic.assignedCount", { count: 2 })).toBe("(2)");
    }
  });

  it("returns to the assigned tab when the thesis was opened from there", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/theses/thesis-2") {
        return jsonResponse({
          id: "thesis-2",
          student_id: "student-1",
          student_person_id: "person-student",
          student_name: "Ada Student",
          student_email: "ada@example.com",
          source_topic_id: "topic-2",
          degree_id: "degree-1",
          status: "PENDING_REGISTRAR_INSCRIPTION",
          title: "Predictive maintenance",
          abstract: "An abstract.",
          modality: "A",
          main_area_id: "area-1",
          secondary_area_id: null,
          credits: 12,
          registrar_reference: null,
          degrees: [],
          supervisors: [],
          your_role: { role: "ADVISOR", can_act: true },
          agreement: null,
          registrar_confirmed_at: null,
          registrar_rejection: null,
          version: 1,
          created_at: "2026-11-04T09:00:00Z",
          updated_at: "2026-11-04T09:00:00Z",
        });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(
      <App
        router={createMemoryRouter(routes, {
          initialEntries: ["/theses/thesis-2?from=assigned"],
        })}
      />,
    );

    expect(
      await screen.findByRole("link", { name: "Back to assigned offers" }),
    ).toHaveAttribute("href", "/topics?tab=assigned");
  });

  it("prefills the new-offer form from an inscribed offer without creating it", async () => {
    let created = false;
    const fetchMock = topicsFetch([assignedTopic]);
    const base = fetchMock.getMockImplementation();
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const request = requestOf(input, init);
        const path = new URL(request.url).pathname;
        if (path === "/api/v1/topics" && request.method === "POST") {
          created = true;
          return jsonResponse(topic, 201);
        }
        return base!(input, init);
      }),
    );
    render(<App router={createMemoryRouter(routes, { initialEntries: ["/topics"] })} />);

    await screen.findByRole("heading", { level: 1, name: "My topics" });
    fireEvent.click(screen.getByRole("tab", { name: /Assigned/ }));
    fireEvent.click(await screen.findByRole("button", { name: "Reuse as new offer" }));

    const dialog = await screen.findByRole("dialog", { name: "Create topic" });
    expect(
      within(dialog).getByRole("textbox", { name: /Title/ }),
    ).toHaveValue("Predictive maintenance");
    expect(created).toBe(false);
  });

  it("keeps the thesis title as a bold link to the thesis page", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/tfe-overview/theses") {
        return jsonResponse({
          items: [
            {
              id: "thesis-1",
              title: "Reliable systems",
              student_name: "Ada Student",
              student_email: "ada@example.com",
              degree_codes: ["GINF"],
              status: "INSCRIBED",
              modality: "A",
              your_role: "ADVISOR",
              supervisors: [],
              registrar_reference: "REG-1",
              registrar_confirmed_at: "2026-11-06T10:00:00Z",
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-06T10:00:00Z",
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
    render(
      <App router={createMemoryRouter(routes, { initialEntries: ["/theses-in-progress"] })} />,
    );

    const titleLink = await screen.findByRole("link", { name: "Reliable systems" });
    expect(titleLink).toHaveAttribute("href", "/theses/thesis-1");
    expect(titleLink).toHaveClass("cell-link");
  });

  it("keeps the empty My theses heading free of a duplicate topics action", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/tfe-overview/theses") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
    render(
      <App router={createMemoryRouter(routes, { initialEntries: ["/theses-in-progress"] })} />,
    );

    expect(
      await screen.findByText("You have no theses. Inscribed theses appear here."),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Back to topics" }),
    ).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "My topics",
      }),
    ).toHaveAttribute("href", "/topics");
  });

  it("marks a co-advised thesis as read-only", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(teacherSession);
      if (path === "/api/v1/tfe-overview/theses") {
        return jsonResponse({
          items: [
            {
              id: "thesis-3",
              title: "Urban mobility",
              student_name: "Eli Student",
              student_email: "eli@example.com",
              degree_codes: ["DDST"],
              status: "INSCRIBED",
              modality: "A",
              your_role: "CO_ADVISOR",
              supervisors: [],
              registrar_reference: "REG-9",
              registrar_confirmed_at: "2026-11-06T10:00:00Z",
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-06T10:00:00Z",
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
    render(
      <App router={createMemoryRouter(routes, { initialEntries: ["/theses-in-progress"] })} />,
    );

    expect(await screen.findByText("Co-advisor")).toBeInTheDocument();
    expect(screen.getByText("Co-advisor view — read only")).toBeInTheDocument();
    expect(screen.getByText(/1 as co-advisor, read only/)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Inscribed", level: 3 })).toBeInTheDocument();
  });
});
