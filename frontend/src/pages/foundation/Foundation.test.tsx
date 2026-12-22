import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  makeAcademicYear,
  makeDegree,
  makeKnowledgeArea,
  makeSession,
  makeTerm,
  makeUserForRole,
} from "../../test/fixtures";
import { appRoutes, listRoute } from "../../test/api";
import { installFetchMock, jsonResponse, route } from "../../test/http";
import { renderRoute } from "../../test/renderRoute";

const adminUser = makeUserForRole("SUPERUSER", {
  id: "user-admin",
  email: "admin@example.com",
  display_name: "Administrator",
  version: 4,
  mfa_enabled: true,
  mfa_required: true,
  last_login_at: "2026-10-25T20:00:00Z",
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T20:00:00Z",
});

const session = makeSession(adminUser);
const year = makeAcademicYear();
const term = makeTerm();
const degree = makeDegree();
const masterDegree = makeDegree({
  id: "degree-master",
  code: "MENG",
  name: "Master of Engineering",
  level: "MASTER",
  tfe_credits: 15,
});
const area = makeKnowledgeArea();
const createdDegree = makeDegree({
  id: "degree-2",
  code: "MENG",
  name: "Master of Engineering",
  level: "MASTER",
  tfe_credits: 15,
});
const defenceCall = {
  id: "call-1",
  term_id: term.id,
  code: "T1-ORD",
  name: "Ordinary call",
  kind: "ORDINARY",
  submission_deadline: "2026-11-15T23:59:00Z",
  enrolment_opens_at: "2026-09-01T08:00:00Z",
  enrolment_closes_at: "2026-09-30T23:59:00Z",
  defence_starts_on: "2026-12-01",
  defence_ends_on: "2026-12-03",
  consecutive_service_limit: null,
  max_simultaneous_defences: null,
  solver_time_limit_seconds: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2026-11-17",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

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
    installFetchMock(
      appRoutes(session, [
        listRoute("/api/v1/academic-years", [year], 25),
        listRoute("/api/v1/terms", [term], 25),
        listRoute("/api/v1/degrees", [degree], 25),
        route("POST", "/api/v1/degrees", async (request) => {
          createdBody = await request.clone().json();
          return jsonResponse(createdDegree);
        }),
        listRoute("/api/v1/knowledge-areas", [area], 25),
        listRoute(
          "/api/v1/admin/users",
          [
            {
              ...adminUser,
              id: "user-clerk",
              email: "clerk@example.com",
              display_name: "Clerk",
              roles: ["CLERK_ADMIN"],
            },
          ],
          25,
        ),
      ]),
    );

    renderRoute("/admin/reference");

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
    fireEvent.change(within(createDialog).getByLabelText(/^Code\b/), { target: { value: "MENG" } });
    fireEvent.change(within(createDialog).getByLabelText(/^Name\b/), {
      target: { value: "Master of Engineering" },
    });
    fireEvent.change(within(createDialog).getByLabelText(/^Level\b/), { target: { value: "MASTER" } });
    fireEvent.change(within(createDialog).getByLabelText(/^TFE credits\b/), { target: { value: "15" } });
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

  it("shows academic year and term context in the terms and defence calls tables", async () => {
    installFetchMock(
      appRoutes(session, [
        listRoute("/api/v1/academic-years", [year], 25),
        listRoute("/api/v1/terms", [term], 25),
        listRoute("/api/v1/degrees", [degree], 25),
        listRoute("/api/v1/knowledge-areas", [area], 25),
        listRoute("/api/v1/defence-calls", [defenceCall], 25),
      ]),
    );

    renderRoute("/admin/reference");
    fireEvent.click(await screen.findByRole("button", { name: "Terms" }));
    expect(
      await screen.findByRole("columnheader", { name: "Academic year" }),
    ).toBeInTheDocument();
    expect(screen.getByText("2026-2027")).toBeInTheDocument();
    expect(screen.getByText("Academic year 2026-2027")).toBeInTheDocument();
    expect(screen.queryByText(year.id)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Defence calls" }));
    expect(
      await screen.findByRole("columnheader", { name: "Term · Academic year" }),
    ).toBeInTheDocument();
    expect(screen.getByText("T1 — First term")).toBeInTheDocument();
    expect(
      screen.getByText("2026-2027 — Academic year 2026-2027"),
    ).toBeInTheDocument();
    expect(screen.queryByText(term.id)).not.toBeInTheDocument();
  });

  it("shows localized fallbacks when reference parents are missing", async () => {
    const orphanTerm = makeTerm({
      id: "term-orphan",
      academic_year_id: "year-missing",
    });
    installFetchMock(
      appRoutes(session, [
        listRoute("/api/v1/academic-years", [year], 25),
        listRoute("/api/v1/terms", [orphanTerm], 25),
        listRoute("/api/v1/degrees", [degree], 25),
        listRoute("/api/v1/knowledge-areas", [area], 25),
        listRoute(
          "/api/v1/defence-calls",
          [
            { ...defenceCall, id: "call-orphan-year", term_id: orphanTerm.id },
            { ...defenceCall, id: "call-orphan-term", term_id: "term-missing" },
          ],
          25,
        ),
      ]),
    );

    renderRoute("/admin/reference");
    fireEvent.click(await screen.findByRole("button", { name: "Terms" }));
    expect(await screen.findByText("Unknown year")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Defence calls" }));
    expect(await screen.findByText("Unknown year")).toBeInTheDocument();
    expect(screen.getByText("Unknown term")).toBeInTheDocument();
  });

  it("asks before disabling a degree from its row or its edit form", async () => {
    const patches: unknown[] = [];
    installFetchMock(
      appRoutes(session, [
        listRoute("/api/v1/academic-years", [year], 25),
        listRoute("/api/v1/terms", [term], 25),
        listRoute("/api/v1/degrees", [degree], 25),
        route("PATCH", "/api/v1/degrees/degree-1", async (request) => {
          patches.push(await request.clone().json());
          return jsonResponse({ ...degree, status: "DISABLED", version: 2 });
        }),
        listRoute("/api/v1/knowledge-areas", [area], 25),
      ]),
    );

    renderRoute("/admin/reference");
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
    fireEvent.change(within(editDialog).getByLabelText(/^Status\b/), {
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
    installFetchMock(
      appRoutes(session, [
        listRoute("/api/v1/academic-years", [year], 25),
        listRoute("/api/v1/terms", [term], 25),
        listRoute("/api/v1/degrees", [degree, masterDegree], 25),
        listRoute("/api/v1/knowledge-areas", [area], 25),
      ]),
    );

    renderRoute("/admin/reference");
    fireEvent.click(await screen.findByRole("button", { name: "Degrees" }));
    fireEvent.click(await screen.findByRole("button", { name: "Create" }));
    const createDialog = await screen.findByRole("dialog", { name: "Create Degree" });

    fireEvent.change(within(createDialog).getByLabelText(/^Type\b/), {
      target: { value: "DOUBLE" },
    });
    expect(within(createDialog).getByRole("checkbox", { name: /GINF/ })).toBeInTheDocument();
    expect(within(createDialog).queryByRole("checkbox", { name: /MENG/ })).not.toBeInTheDocument();

    fireEvent.change(within(createDialog).getByLabelText(/^Level\b/), {
      target: { value: "MASTER" },
    });
    expect(within(createDialog).queryByRole("checkbox", { name: /GINF/ })).not.toBeInTheDocument();
    expect(within(createDialog).getByRole("checkbox", { name: /MENG/ })).toBeInTheDocument();
  });

  it("creates an external person without an account from the directory", async () => {
    let createdBody: Record<string, unknown> | null = null;
    installFetchMock(
      appRoutes(session, [
        listRoute("/api/v1/degrees", [degree], 25),
        listRoute("/api/v1/knowledge-areas", [area], 25),
        route("GET", "/api/v1/admin/roles", () => jsonResponse({ roles: [] })),
        route("GET", "/api/v1/admin/people", () =>
          jsonResponse({ items: [], total: 0, limit: 25, offset: 0 }),
        ),
        route("POST", "/api/v1/admin/people", async (request) => {
          createdBody = (await request.clone().json()) as Record<string, unknown>;
          return jsonResponse(
            {
              id: "person-external",
              first_name: "Elena",
              last_name: "Bosch",
              display_name: "Elena Bosch",
              short_name: "E. Bosch",
              email: "advisor@example.com",
              id_card_number: null,
              version: 1,
              access_visible: true,
              teacher: null,
              student: null,
              external: {
                id: "external-1",
                organisation: "External Labs",
                notes: null,
                status: "ACTIVE",
                version: 1,
              },
              account: null,
            },
            201,
          );
        }),
      ]),
    );

    renderRoute("/admin/people");

    expect(await screen.findByRole("heading", { name: "People & access" })).toBeInTheDocument();
    fireEvent.click(await screen.findByRole("button", { name: "Add person" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(within(dialog).getByRole("tab", { name: "Identity" }));
    fireEvent.change(within(dialog).getByLabelText(/^First name\b/), { target: { value: "Elena" } });
    fireEvent.change(within(dialog).getByLabelText(/^Surname\b/), { target: { value: "Bosch" } });
    fireEvent.change(within(dialog).getByLabelText(/^Email address\b/), {
      target: { value: "advisor@example.com" },
    });
    fireEvent.click(within(dialog).getByRole("tab", { name: "Profile" }));
    fireEvent.change(within(dialog).getByLabelText(/^Profile type\b/), {
      target: { value: "EXTERNAL" },
    });
    fireEvent.change(within(dialog).getByLabelText(/^Organisation\b/), {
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
