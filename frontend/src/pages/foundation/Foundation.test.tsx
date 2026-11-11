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

function list(items: unknown[]) {
  return { items, total: items.length, limit: 25, offset: 0 };
}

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

const year = {
  id: "year-1",
  code: "2026-2027",
  name: "Academic year 2026-2027",
  starts_on: "2026-09-01",
  ends_on: "2027-08-31",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

const term = {
  id: "term-1",
  academic_year_id: "year-1",
  code: "T1",
  name: "First term",
  sequence: 1,
  starts_on: "2026-09-14",
  ends_on: "2027-01-31",
  inscription_deadline: "2026-11-30T23:59:00Z",
  enrolment_opens_at: "2026-09-01T08:00:00Z",
  enrolment_closes_at: "2026-09-30T23:59:00Z",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

const degree = {
  id: "degree-1",
  code: "GINF",
  name: "Degree in Computer Engineering",
  level: "UNDERGRADUATE",
  kind: "SINGLE",
  tfe_credits: 12,
  base_degrees: [],
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

const masterDegree = {
  ...degree,
  id: "degree-master",
  code: "MENG",
  name: "Master of Engineering",
  level: "MASTER",
  tfe_credits: 15,
};

const area = {
  id: "area-1",
  code: "CS",
  name: "Computer Science",
  description: "Algorithms and systems.",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

const createdDegree = {
  ...degree,
  id: "degree-2",
  code: "MENG",
  name: "Master of Engineering",
  level: "MASTER",
  tfe_credits: 15,
};

function renderPath(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  return render(<App router={router} />);
}

describe("Foundation administration screens", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("loads reference data and creates a degree", async () => {
    let createdBody: unknown = null;
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") {
        return jsonResponse(session);
      }
      if (path === "/api/v1/academic-years") {
        return jsonResponse(list([year]));
      }
      if (path === "/api/v1/terms") {
        return jsonResponse(list([term]));
      }
      if (path === "/api/v1/degrees" && request.method === "GET") {
        return jsonResponse(list([degree]));
      }
      if (path === "/api/v1/degrees" && request.method === "POST") {
        createdBody = await request.clone().json();
        return jsonResponse(createdDegree);
      }
      if (path === "/api/v1/knowledge-areas") {
        return jsonResponse(list([area]));
      }
      if (path === "/api/v1/admin/users") {
        return jsonResponse(
          list([
            {
              ...adminUser,
              id: "user-clerk",
              email: "clerk@example.com",
              display_name: "Clerk",
              roles: ["CLERK_ADMIN"],
            },
          ]),
        );
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderPath("/admin/reference");

    expect(await screen.findByRole("heading", { name: "Reference data" })).toBeInTheDocument();
    expect(await screen.findByText("Academic year 2026-2027")).toBeInTheDocument();
    expect(
      screen.getByText("These records are shared by every degree and TFE workflow."),
    ).toBeInTheDocument();
    expect(screen.queryByText(/Demo seed/)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Degrees" }));
    expect(await screen.findByTitle("Degree in Computer Engineering")).toHaveTextContent("GINF");
    expect(screen.getByText("Degree in Computer Engineering")).toBeInTheDocument();
    expect(screen.queryByLabelText("Code")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Create" }));
    const createDialog = await screen.findByRole("dialog", { name: "Create Degree" });
    fireEvent.change(within(createDialog).getByLabelText("Code"), { target: { value: "MENG" } });
    fireEvent.change(within(createDialog).getByLabelText("Name"), {
      target: { value: "Master of Engineering" },
    });
    fireEvent.change(within(createDialog).getByLabelText("Level"), { target: { value: "MASTER" } });
    fireEvent.change(within(createDialog).getByLabelText("TFE credits"), { target: { value: "15" } });
    fireEvent.click(within(createDialog).getByRole("button", { name: "Create" }));

    await waitFor(() => {
      expect(createdBody).toEqual({
        code: "MENG",
        name: "Master of Engineering",
        kind: "SINGLE",
        level: "MASTER",
        tfe_credits: 15,
      });
    });
    expect(await screen.findByText("Created: Degree")).toBeInTheDocument();
  });

  it("asks before disabling a degree from its row or its edit form", async () => {
    const patches: unknown[] = [];
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/academic-years") return jsonResponse(list([year]));
      if (path === "/api/v1/terms") return jsonResponse(list([term]));
      if (path === "/api/v1/degrees" && request.method === "GET") {
        return jsonResponse(list([degree]));
      }
      if (path === "/api/v1/degrees/degree-1" && request.method === "PATCH") {
        patches.push(await request.clone().json());
        return jsonResponse({ ...degree, status: "DISABLED", version: 2 });
      }
      if (path === "/api/v1/knowledge-areas") return jsonResponse(list([area]));
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderPath("/admin/reference");
    fireEvent.click(await screen.findByRole("button", { name: "Degrees" }));
    fireEvent.click(await screen.findByRole("button", { name: "Disable" }));
    let confirm = await screen.findByRole("alertdialog", {
      name: "Disable GINF — Degree in Computer Engineering?",
    });
    expect(
      within(confirm).getByText(/every thesis not yet inscribed for this degree are cancelled/),
    ).toBeInTheDocument();
    expect(
      within(confirm).getByText(/Double degrees that include it are disabled too/),
    ).toBeInTheDocument();
    fireEvent.click(within(confirm).getByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    expect(patches).toEqual([]);

    // The Status field of the edit form reaches the same consequences.
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    const editDialog = await screen.findByRole("dialog", { name: "Edit Degree" });
    fireEvent.change(within(editDialog).getByLabelText("Status"), {
      target: { value: "DISABLED" },
    });
    fireEvent.click(within(editDialog).getByRole("button", { name: "Save changes" }));
    confirm = await screen.findByRole("alertdialog");
    expect(patches).toEqual([]);
    // Escape dismisses only the confirmation; the edit form keeps the change.
    fireEvent.keyDown(confirm, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    expect(screen.getByRole("dialog", { name: "Edit Degree" })).toBeInTheDocument();

    fireEvent.click(within(editDialog).getByRole("button", { name: "Save changes" }));
    confirm = await screen.findByRole("alertdialog");
    fireEvent.click(within(confirm).getByRole("button", { name: "Disable" }));
    await waitFor(() => expect(patches).toHaveLength(1));
    expect(patches[0]).toMatchObject({ status: "DISABLED", version: 1 });
  });

  it("offers only same-level single degrees as double-degree base degrees", async () => {
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/academic-years") return jsonResponse(list([year]));
      if (path === "/api/v1/terms") return jsonResponse(list([term]));
      if (path === "/api/v1/degrees" && request.method === "GET") {
        return jsonResponse(list([degree, masterDegree]));
      }
      if (path === "/api/v1/knowledge-areas") return jsonResponse(list([area]));
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderPath("/admin/reference");
    fireEvent.click(await screen.findByRole("button", { name: "Degrees" }));
    fireEvent.click(await screen.findByRole("button", { name: "Create" }));
    const createDialog = await screen.findByRole("dialog", { name: "Create Degree" });

    fireEvent.change(within(createDialog).getByLabelText("Type"), {
      target: { value: "DOUBLE" },
    });
    expect(within(createDialog).getByRole("checkbox", { name: /GINF/ })).toBeInTheDocument();
    expect(within(createDialog).queryByRole("checkbox", { name: /MENG/ })).not.toBeInTheDocument();

    fireEvent.change(within(createDialog).getByLabelText("Level"), {
      target: { value: "MASTER" },
    });
    expect(within(createDialog).queryByRole("checkbox", { name: /GINF/ })).not.toBeInTheDocument();
    expect(within(createDialog).getByRole("checkbox", { name: /MENG/ })).toBeInTheDocument();
  });

  it("creates an external person without an account from the directory", async () => {
    let createdBody: Record<string, unknown> | null = null;
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") return jsonResponse(session);
      if (path === "/api/v1/degrees") return jsonResponse(list([degree]));
      if (path === "/api/v1/knowledge-areas") return jsonResponse(list([area]));
      if (path === "/api/v1/admin/roles") return jsonResponse({ roles: [] });
      if (path === "/api/v1/admin/people" && request.method === "GET") {
        return jsonResponse(list([]));
      }
      if (path === "/api/v1/admin/people" && request.method === "POST") {
        createdBody = (await request.clone().json()) as Record<string, unknown>;
        return jsonResponse(
          {
            id: "person-external",
            first_name: "Elena",
            last_name: "Bosch",
            display_name: "Elena Bosch",
            email: "advisor@example.com",
            id_card_number: null,
            version: 1,
            access_visible: true,
            teacher: null,
            student: null,
            external: { id: "external-1", organisation: "External Labs", notes: null, status: "ACTIVE", version: 1 },
            account: null,
          },
          201,
        );
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderPath("/admin/people");

    expect(await screen.findByRole("heading", { name: "People & access" })).toBeInTheDocument();
    fireEvent.click(await screen.findByRole("button", { name: "Add person" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByRole("tab", { name: "Identity" }));
    fireEvent.change(within(dialog).getByLabelText("First name"), { target: { value: "Elena" } });
    fireEvent.change(within(dialog).getByLabelText("Surname"), { target: { value: "Bosch" } });
    fireEvent.change(within(dialog).getByLabelText("Email address"), {
      target: { value: "advisor@example.com" },
    });
    fireEvent.click(within(dialog).getByRole("tab", { name: "Profile" }));
    fireEvent.change(within(dialog).getByLabelText("Relationship"), {
      target: { value: "EXTERNAL" },
    });
    fireEvent.change(within(dialog).getByLabelText("Organisation"), {
      target: { value: "External Labs" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Create person" }));

    await waitFor(() => {
      expect(createdBody).toMatchObject({
        first_name: "Elena",
        last_name: "Bosch",
        email: "advisor@example.com",
        relationship: "EXTERNAL",
        external: { organisation: "External Labs", status: "ACTIVE" },
      });
    });
    expect(await screen.findByText("Person created for advisor@example.com.")).toBeInTheDocument();
  });
});
