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

const graceStudent = {
  id: "student-2",
  first_name: "Grace",
  last_name: "Hopper",
  email: "grace@example.com",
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

const topicRequestAccess = {
  student_id: "student-1",
  status: "ALLOWED",
  reason: "Initial access",
  version: 1,
  created_by: null,
  updated_by: null,
  updated_by_name: null,
  effective_at: "2026-11-01T09:00:00Z",
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
  history: [
    {
      status: "ALLOWED",
      reason: "Initial access",
      changed_at: "2026-11-01T09:00:00Z",
      changed_by_name: "Administrator",
    },
  ],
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

async function chooseTeacher(
  container: HTMLElement,
  query: string,
  optionName: RegExp,
  label = /^Teacher\b/,
) {
  const trigger = within(container).getByRole("combobox", { name: label });
  fireEvent.click(trigger);
  const search = await within(container).findByRole("combobox", { name: label });
  fireEvent.change(search, { target: { value: query } });
  const option = await within(container).findByRole(
    "option",
    { name: optionName },
    { timeout: 2000 },
  );
  fireEvent.click(option);
}

describe("people policy", () => {
  let createdBody: unknown = null;
  let cancelledBody: unknown = null;
  let stateBody: unknown = null;
  let conflictResponse = false;
  let availabilityItems: unknown[] = [];
  let studentRequests: URLSearchParams[] = [];
  let teacherRequests: URLSearchParams[] = [];

  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
    createdBody = null;
    cancelledBody = null;
    stateBody = null;
    conflictResponse = false;
    availabilityItems = [availability];
    studentRequests = [];
    teacherRequests = [];
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  function installRoutes(userSession = session) {
    installFetchMock(
      appRoutes(userSession, [
        route("GET", "/api/v1/students", (request) => {
          const search = new URL(request.url).searchParams;
          studentRequests.push(search);
          return jsonResponse(
            list(search.get("search") ? [graceStudent] : [student]),
          );
        }),
        route("GET", "/api/v1/teachers", (request) => {
          teacherRequests.push(new URL(request.url).searchParams);
          return jsonResponse(list(teachers));
        }),
        route(
          "GET",
          "/api/v1/students/student-2/topic-request-access",
          () =>
            jsonResponse({
              ...topicRequestAccess,
              student_id: "student-2",
            }),
        ),
        route("GET", "/api/v1/terms", () => jsonResponse(list([term]))),
        route("GET", "/api/v1/defence-calls", () =>
          jsonResponse(list([call])),
        ),
        route(
          "GET",
          "/api/v1/students/student-1/topic-request-access",
          () => jsonResponse(topicRequestAccess),
        ),
        route(
          "PUT",
          "/api/v1/students/student-1/topic-request-access",
          async (request) => {
            stateBody = await request.clone().json();
            return jsonResponse({
              ...topicRequestAccess,
              status: "BLOCKED",
              reason: "Blocked topic requests",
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

  it("tabs the policy page, updates topic-request access, and adds an exclusion", async () => {
    installRoutes();
    renderRoute("/admin/people-policy");

    expect(
      await screen.findByRole("tab", { name: "Topic requests" }),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("combobox", { name: /^Student\b/ }),
    ).toHaveTextContent("Student, Ada");
    expect(
      await screen.findByRole("combobox", { name: /^Topic requests\b/ }),
    ).toHaveValue("ALLOWED");
    expect(screen.queryByText("Version")).not.toBeInTheDocument();
    expect(screen.getAllByText(/Initial access/).length).toBeGreaterThan(0);
    expect(screen.getByText("Administrator")).toBeInTheDocument();
    expect(screen.getByLabelText(/^Reason\b/)).toHaveValue("");

    const accessSelect = screen.getByRole("combobox", {
      name: /^Topic requests\b/,
    });
    fireEvent.change(accessSelect, {
      target: { value: "BLOCKED" },
    });
    expect(accessSelect).toHaveValue("BLOCKED");
    expect(
      await screen.findByText("Saved access: Allowed"),
    ).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/^Reason\b/), {
      target: { value: "Blocked topic requests" },
    });
    expect(screen.getByRole("button", { name: "Save changes" })).toBeEnabled();
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));
    const confirm = await screen.findByRole("alertdialog");
    expect(
      within(confirm).getByText("Block topic requests for Student, Ada?"),
    ).toBeInTheDocument();
    fireEvent.click(
      within(confirm).getByRole("button", { name: "Block topic requests" }),
    );
    await waitFor(() =>
      expect(stateBody).toEqual({
        status: "BLOCKED",
        reason: "Blocked topic requests",
        version: 1,
      }),
    );
    expect(
      await screen.findByText("Topic-request access updated."),
    ).toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("tab", { name: "Teacher availability" }),
    );
    expect(await screen.findByText("Doe, John")).toBeInTheDocument();

    const addButton = screen.getByRole("button", { name: "Add exclusion" });
    await waitFor(() => expect(addButton).toBeEnabled());
    fireEvent.click(addButton);
    const drawer = await screen.findByRole("dialog");
    await chooseTeacher(drawer, "Ana", /Pérez, Ana/);
    expect(
      teacherRequests.some((params) => {
        return (
          params.get("search") === "Ana" &&
          params.get("limit") === "20" &&
          params.get("offset") === "0"
        );
      }),
    ).toBe(true);
    fireEvent.change(within(drawer).getByLabelText(/^Term\b/), {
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

  it("searches students on the server and preserves the selected label", async () => {
    installRoutes();
    renderRoute("/admin/people-policy");

    const studentPicker = await screen.findByRole("combobox", {
      name: /^Student\b/,
    });
    await waitFor(() =>
      expect(studentPicker).toHaveTextContent("Student, Ada"),
    );
    expect(studentRequests[0].get("limit")).toBe("1");
    expect(studentRequests[0].get("offset")).toBe("0");

    fireEvent.click(studentPicker);
    const search = await screen.findByRole("combobox", {
      name: /^Student\b/,
    });
    fireEvent.change(search, { target: { value: "Hopper" } });
    const option = await screen.findByRole(
      "option",
      { name: /Hopper, Grace/ },
      { timeout: 2000 },
    );
    expect(
      studentRequests.some((params) => {
        return (
          params.get("search") === "Hopper" &&
          params.get("limit") === "20" &&
          params.get("offset") === "0"
        );
      }),
    ).toBe(true);

    fireEvent.click(option);
    expect(
      screen.getByRole("combobox", { name: /^Student\b/ }),
    ).toHaveTextContent("Hopper, Grace");
    expect(
      await screen.findByText(/Current access:/),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("combobox", { name: /^Student\b/ }),
    ).toHaveTextContent("Hopper, Grace");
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
    await chooseTeacher(drawer, "Ana", /Pérez, Ana/);
    fireEvent.change(within(drawer).getByLabelText(/^Term\b/), {
      target: { value: "term-1" },
    });

    expect(
      within(drawer).getByText(/already has an active availability exclusion/),
    ).toBeInTheDocument();
    expect(
      within(drawer).getByRole("button", { name: "Add exclusion" }),
    ).toBeDisabled();

    await chooseTeacher(drawer, "John", /Doe, John/);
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

  it("accepts comma and dot capacity factors and validates them inline", async () => {
    installRoutes();
    renderRoute("/admin/people-policy?tab=availability");

    const addButton = await screen.findByRole("button", {
      name: "Add exclusion",
    });
    await waitFor(() => expect(addButton).toBeEnabled());
    fireEvent.click(addButton);
    const drawer = await screen.findByRole("dialog");
    await chooseTeacher(drawer, "Ana", /Pérez, Ana/);
    fireEvent.change(within(drawer).getByLabelText(/^Term\b/), {
      target: { value: "term-1" },
    });
    const reasonCategory = within(drawer).getByLabelText(
      /^Reason category\b/,
    );
    const capacity = within(drawer).getByLabelText(/^Capacity factor\b/);
    const capacityMarker = () =>
      capacity.closest("label")?.querySelector(".field-requirement");
    expect(capacityMarker()).toHaveClass("is-optional");
    expect(capacityMarker()).toHaveTextContent("Optional");
    expect(capacity).not.toHaveAttribute("aria-required");
    expect(capacity).toHaveAttribute(
      "aria-describedby",
      expect.stringContaining("availability-capacity-help"),
    );
    expect(
      within(drawer).getByText(
        "Leave blank for leave or sabbatical; required for reduced load and other exclusions.",
      ),
    ).toBeInTheDocument();

    fireEvent.change(reasonCategory, {
      target: { value: "REDUCED_LOAD" },
    });
    expect(capacityMarker()).toHaveClass("is-required");
    expect(capacityMarker()).toHaveTextContent("Required");
    expect(capacity).toHaveAttribute("aria-required", "true");
    expect(capacity).toHaveAttribute("type", "text");
    expect(capacity).toHaveAttribute("inputmode", "decimal");

    fireEvent.change(capacity, { target: { value: "1,5" } });
    expect(capacity).toHaveAttribute("aria-invalid", "true");
    expect(
      within(drawer).getByText(
        "Use a capacity factor between 0.00 and 1.00.",
      ),
    ).toBeInTheDocument();
    fireEvent.change(capacity, { target: { value: "0,505" } });
    expect(within(drawer).getByText("Use at most two decimals.")).toBeInTheDocument();
    fireEvent.change(capacity, { target: { value: "0,5.2" } });
    expect(
      within(drawer).getByText(
        "Enter a numeric capacity factor between 0.00 and 1.00.",
      ),
    ).toBeInTheDocument();

    fireEvent.change(capacity, { target: { value: "" } });
    expect(capacity).not.toHaveAttribute("aria-invalid");
    fireEvent.click(
      within(drawer).getByRole("button", { name: "Add exclusion" }),
    );
    expect(
      within(drawer).getByText(
        "Enter a capacity factor for reduced load or other exclusions.",
      ),
    ).toBeInTheDocument();
    expect(createdBody).toBeNull();

    fireEvent.change(reasonCategory, { target: { value: "LEAVE" } });
    expect(capacityMarker()).toHaveClass("is-optional");
    expect(capacity).not.toHaveAttribute("aria-required");
    expect(capacity).not.toHaveAttribute("aria-invalid");
    expect(
      within(drawer).queryByText(
        "Enter a capacity factor for reduced load or other exclusions.",
      ),
    ).not.toBeInTheDocument();
    fireEvent.change(reasonCategory, {
      target: { value: "REDUCED_LOAD" },
    });

    fireEvent.change(capacity, { target: { value: "0,50" } });
    expect(capacity).not.toHaveAttribute("aria-invalid");
    fireEvent.click(
      within(drawer).getByRole("button", { name: "Add exclusion" }),
    );

    await waitFor(() =>
      expect(createdBody).toEqual({
        teacher_id: "teacher-1",
        term_id: "term-1",
        reason_category: "REDUCED_LOAD",
        capacity_factor: "0.50",
      }),
    );
  });

  it("accepts dot entry and displays localized capacity values in Catalan", async () => {
    const catalanSession = {
      ...session,
      user: { ...session.user, locale: "ca" as const },
    };
    availabilityItems = [{ ...availability, capacity_factor: "0.50" }];
    window.localStorage.setItem("tfemngr.locale", "ca");
    installRoutes(catalanSession);
    renderRoute("/admin/people-policy?tab=availability");

    expect(await screen.findByText("0,50")).toBeInTheDocument();
    const addButton = await screen.findByRole("button", {
      name: "Afegeix una exclusió",
    });
    await waitFor(() => expect(addButton).toBeEnabled());
    fireEvent.click(addButton);
    const drawer = await screen.findByRole("dialog");
    await chooseTeacher(drawer, "Ana", /Pérez, Ana/, /^Professor\b/);
    fireEvent.change(within(drawer).getByLabelText(/^Període acadèmic\b/), {
      target: { value: "term-1" },
    });
    fireEvent.change(within(drawer).getByLabelText(/^Categoria del motiu\b/), {
      target: { value: "OTHER" },
    });
    const capacity = within(drawer).getByLabelText(/^Factor de capacitat\b/);
    fireEvent.change(capacity, { target: { value: "1,2" } });
    expect(
      within(drawer).getByText(
        "Utilitzeu un factor de capacitat entre 0,00 i 1,00.",
      ),
    ).toBeInTheDocument();
    fireEvent.change(capacity, { target: { value: "0.5" } });
    expect(capacity).not.toHaveAttribute("aria-invalid");
    fireEvent.click(
      within(drawer).getByRole("button", { name: "Afegeix una exclusió" }),
    );

    await waitFor(() =>
      expect(createdBody).toEqual({
        teacher_id: "teacher-1",
        term_id: "term-1",
        reason_category: "OTHER",
        capacity_factor: "0.5",
      }),
    );
  });
});
