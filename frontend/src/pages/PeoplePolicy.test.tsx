import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../test/api";
import { makeSession, makeUserForRole } from "../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../test/http";
import { renderRoute } from "../test/renderRoute";

const session = makeSession(
  makeUserForRole("CLERK_ADMIN", {
    mfa_enabled: true,
    mfa_required: true,
  }),
);

const student = {
  id: "student-1",
  first_name: "Ada",
  last_name: "Student",
  email: "ada@example.com",
  status: "ACTIVE",
  version: 1,
};

const teachers = [
  {
    id: "teacher-1",
    first_name: "Ana",
    last_name: "Pérez",
    email: "ana@example.com",
    status: "ACTIVE",
    version: 1,
  },
  {
    id: "teacher-2",
    first_name: "John",
    last_name: "Doe",
    email: "john@example.com",
    status: "ACTIVE",
    version: 1,
  },
];

const term = {
  id: "term-1",
  code: "T1",
  name: "First term",
  status: "ACTIVE",
  version: 1,
};

const call = {
  id: "call-1",
  term_id: "term-1",
  code: "T1-ORD",
  name: "Ordinary call",
  status: "ACTIVE",
  defence_starts_on: "2026-12-01",
  defence_ends_on: "2026-12-18",
  version: 1,
};

const academicState = {
  student_id: "student-1",
  state: "ENROLLED",
  reason: "Initial state",
  version: 1,
  created_by: null,
  updated_by: null,
  effective_at: "2026-11-01T09:00:00Z",
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

const availability = {
  id: "availability-1",
  teacher_id: "teacher-2",
  teacher_first_name: "John",
  teacher_last_name: "Doe",
  term_id: "term-1",
  term_code: "T1",
  defence_call_id: null,
  defence_call_code: null,
  reason_category: "LEAVE",
  private_note: "Private",
  capacity_factor: "0.00",
  status: "ACTIVE",
  created_by: "user-clerk_admin",
  approved_by: "user-clerk_admin",
  version: 1,
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

const conflictProblem = {
  type: "urn:tfemngr:problem:conflict",
  title: "Conflict",
  status: 409,
  detail: "The teacher already has an active availability exclusion.",
  instance: "/api/v1/teacher-availability-exclusions",
  code: "CONFLICT",
  trace_id: "trace-conflict",
  errors: [],
};

function list(items: unknown[], limit = 100) {
  return { items, total: items.length, limit, offset: 0 };
}

describe("people policy", () => {
  let createdBody: unknown = null;
  let cancelledBody: unknown = null;
  let stateBody: unknown = null;
  let conflictResponse = false;
  let availabilityItems: unknown[] = [];

  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
    createdBody = null;
    cancelledBody = null;
    stateBody = null;
    conflictResponse = false;
    availabilityItems = [availability];
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  function installRoutes() {
    installFetchMock(
      appRoutes(session, [
        route("GET", "/api/v1/students", () => jsonResponse(list([student]))),
        route("GET", "/api/v1/teachers", () =>
          jsonResponse(list(teachers)),
        ),
        route("GET", "/api/v1/terms", () => jsonResponse(list([term]))),
        route("GET", "/api/v1/defence-calls", () =>
          jsonResponse(list([call])),
        ),
        route(
          "GET",
          "/api/v1/students/student-1/academic-state",
          () => jsonResponse(academicState),
        ),
        route(
          "PUT",
          "/api/v1/students/student-1/academic-state",
          async (request) => {
            stateBody = await request.clone().json();
            return jsonResponse({
              ...academicState,
              state: "SUSPENDED",
              reason: "Suspension",
              version: 2,
            });
          },
        ),
        route(
          "GET",
          "/api/v1/teacher-availability-exclusions",
          () => jsonResponse(list(availabilityItems)),
        ),
        route(
          "POST",
          "/api/v1/teacher-availability-exclusions",
          async (request) => {
            createdBody = await request.clone().json();
            if (conflictResponse) {
              return jsonResponse(conflictProblem, 409);
            }
            return jsonResponse(
              {
                ...availability,
                id: "availability-2",
                teacher_id: "teacher-1",
                teacher_first_name: "Ana",
                teacher_last_name: "Pérez",
              },
              201,
            );
          },
        ),
        route(
          "PATCH",
          "/api/v1/teacher-availability-exclusions/availability-1",
          async (request) => {
            cancelledBody = await request.clone().json();
            availabilityItems = [
              { ...availability, status: "CANCELLED", version: 2 },
            ];
            return jsonResponse(availabilityItems[0]);
          },
        ),
      ]),
    );
  }

  it("tabs the policy page, saves an academic state, and adds an exclusion", async () => {
    installRoutes();
    renderRoute("/admin/people-policy");

    expect(
      await screen.findByRole("tab", { name: "Academic state" }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("option", { name: /Student, Ada/ }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("combobox", { name: "Academic state" }),
    ).toHaveValue("ENROLLED");
    expect(screen.queryByText("Version")).not.toBeInTheDocument();
    await waitFor(() =>
      expect(screen.getByLabelText("Reason")).toHaveValue("Initial state"),
    );

    fireEvent.change(
      screen.getByRole("combobox", { name: "Academic state" }),
      {
        target: { value: "SUSPENDED" },
      },
    );
    expect(await screen.findByText("Saved state: Enrolled")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Reason"), {
      target: { value: "Suspension" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
    await waitFor(() =>
      expect(stateBody).toEqual({
        state: "SUSPENDED",
        reason: "Suspension",
        version: 1,
      }),
    );
    expect(await screen.findByText("Academic state updated.")).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("tab", { name: "Teacher availability" }),
    );
    expect(await screen.findByText("Doe, John")).toBeInTheDocument();

    const addButton = screen.getByRole("button", { name: "Add exclusion" });
    await waitFor(() => expect(addButton).toBeEnabled());
    fireEvent.click(addButton);
    const drawer = await screen.findByRole("dialog");
    fireEvent.change(within(drawer).getByLabelText("Teacher"), {
      target: { value: "teacher-1" },
    });
    fireEvent.change(within(drawer).getByLabelText("Term"), {
      target: { value: "term-1" },
    });
    fireEvent.click(
      within(drawer).getByRole("button", { name: "Add exclusion" }),
    );

    await waitFor(() =>
      expect(createdBody).toEqual({
        teacher_id: "teacher-1",
        term_id: "term-1",
        reason_category: "LEAVE",
      }),
    );
    expect(
      await screen.findByText("Availability exclusion added."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    const cancelButton = screen.getByRole("button", {
      name: "Cancel exclusion",
    });
    expect(cancelButton).toHaveClass("button-danger");
    fireEvent.click(cancelButton);
    const cancelDialog = await screen.findByRole("alertdialog");
    expect(within(cancelDialog).getByText(/Doe, John/)).toBeInTheDocument();
    fireEvent.click(
      within(cancelDialog).getByRole("button", {
        name: "Yes, cancel exclusion",
      }),
    );
    await waitFor(() =>
      expect(cancelledBody).toEqual({ status: "CANCELLED", version: 1 }),
    );
    expect(
      await screen.findByText("Availability exclusion cancelled."),
    ).toBeInTheDocument();
  });

  it("blocks a known overlap locally and explains a server conflict", async () => {
    availabilityItems = [
      {
        ...availability,
        teacher_id: "teacher-1",
        teacher_first_name: "Ana",
        teacher_last_name: "Pérez",
      },
    ];
    installRoutes();
    renderRoute("/admin/people-policy?tab=availability");

    expect(
      await screen.findByRole("tab", { name: "Teacher availability" }),
    ).toHaveAttribute("aria-selected", "true");
    expect(await screen.findByText("Pérez, Ana")).toBeInTheDocument();

    const addButton = screen.getByRole("button", { name: "Add exclusion" });
    await waitFor(() => expect(addButton).toBeEnabled());
    fireEvent.click(addButton);
    const drawer = await screen.findByRole("dialog");
    fireEvent.change(within(drawer).getByLabelText("Teacher"), {
      target: { value: "teacher-1" },
    });
    fireEvent.change(within(drawer).getByLabelText("Term"), {
      target: { value: "term-1" },
    });

    expect(
      within(drawer).getByText(/already has an active availability exclusion/),
    ).toBeInTheDocument();
    expect(
      within(drawer).getByRole("button", { name: "Add exclusion" }),
    ).toBeDisabled();

    fireEvent.change(within(drawer).getByLabelText("Teacher"), {
      target: { value: "teacher-2" },
    });
    expect(
      within(drawer).queryByText(/already has an active availability exclusion/),
    ).not.toBeInTheDocument();
    conflictResponse = true;
    fireEvent.click(
      within(drawer).getByRole("button", { name: "Add exclusion" }),
    );

    expect(
      await screen.findByText(/already has an active availability exclusion/),
    ).toBeInTheDocument();
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });
});
