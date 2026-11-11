import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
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

const mfaSetupUser = {
  ...adminUser,
  id: "user-mfa-setup",
  login_id: "clerk.e2e",
  first_name: "E2E",
  last_name: "Clerk",
  display_name: "E2E Clerk",
  email: "clerk.e2e@example.com",
  roles: ["CLERK_ADMIN", "CLERK_PLAIN"],
  role_grants: [
    { role: "CLERK_ADMIN", degree_ids: [] },
    { role: "CLERK_PLAIN", degree_ids: [] },
  ],
  mfa_enabled: false,
  mfa_required: true,
};

const mfaSetupSession = {
  ...session,
  user: mfaSetupUser,
  next_step: "MFA_SETUP",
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
      await screen.findByRole("heading", { level: 1, name: "Password" }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText("Current password")).toBeInTheDocument();
  });

  it("sends required MFA setup to a dedicated three-step flow", async () => {
    let enabledCode = "";
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") return jsonResponse(unauthorized, 401);
        if (pathname === "/api/v1/auth/login") return jsonResponse(mfaSetupSession);
        if (pathname === "/api/v1/auth/mfa/setup") {
          return jsonResponse({
            secret: "JBSWY3DPEHPK3PXP",
            otpauth_uri: "otpauth://totp/OficinaTFE:clerk.e2e?secret=JBSWY3DPEHPK3PXP",
          });
        }
        if (pathname === "/api/v1/auth/mfa/enable") {
          enabledCode = ((await request.clone().json()) as { code: string }).code;
          return jsonResponse({
            ...session,
            user: { ...mfaSetupUser, mfa_enabled: true },
            next_step: null,
          });
        }
        if (
          pathname === "/api/v1/topic-requests" ||
          pathname === "/api/v1/topics" ||
          pathname === "/api/v1/confidentiality-requests" ||
          pathname === "/api/v1/registrar/tasks"
        ) {
          return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/login");

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("User ID"), {
      target: { value: "clerk.e2e" },
    });
    fireEvent.change(screen.getByLabelText("Password"), {
      target: { value: "MFA-Horse-Battery-2026!Aa" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(
      await screen.findByRole("heading", {
        name: "One last step before your workspace.",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Set up multi-factor authentication" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "E2E Clerk" })).not.toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "Primary" })).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Set up authenticator" }));

    expect(
      await screen.findByRole("heading", { name: "Connect your authenticator app" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("img", { name: "QR code for authenticator setup" }),
    ).toBeInTheDocument();
    expect(screen.getByText("JBSW Y3DP EHPK 3PXP")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "I've added the account" }));
    expect(
      await screen.findByRole("heading", { name: "Confirm the code" }),
    ).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText(/Authenticator code/), {
      target: { value: "123456" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Verify and finish" }));

    expect(
      await screen.findByRole("heading", { name: "MFA is enabled" }),
    ).toBeInTheDocument();
    expect(enabledCode).toBe("123456");

    fireEvent.click(screen.getByRole("button", { name: "Continue to OficinaTFE" }));
    expect(
      await screen.findByRole("heading", { name: "Home" }),
    ).toBeInTheDocument();
  });

  it("keeps the account page unavailable until MFA setup is complete", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        if (request.url.endsWith("/api/v1/auth/session")) return jsonResponse(mfaSetupSession);
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/account");

    expect(
      await screen.findByRole("heading", {
        name: "One last step before your workspace.",
      }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "E2E Clerk" })).not.toBeInTheDocument();
  });

  it("shows enabled profiles and roles on the account page", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        if (request.url.endsWith("/api/v1/auth/session")) return jsonResponse(session);
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/account");

    expect(await screen.findByRole("heading", { name: "Administrator" })).toBeInTheDocument();
    expect(screen.getByText("admin@example.com")).toBeInTheDocument();
    expect(screen.getAllByText("Administrator").length).toBeGreaterThan(0);
    expect(screen.getByText("Enabled profiles")).toBeInTheDocument();
    expect(screen.getByText("Enabled roles")).toBeInTheDocument();
    expect(screen.getAllByText("Staff").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Superuser").length).toBeGreaterThan(0);
  });

  it("sends the old account MFA address to Account", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        if (request.url.endsWith("/api/v1/auth/session")) return jsonResponse(session);
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/account/mfa");

    expect(await screen.findByRole("heading", { level: 1, name: "Account" })).toBeInTheDocument();
    expect(await screen.findByRole("heading", { name: "Administrator" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Password" })).toBeInTheDocument();
  });

  it("does not show MFA recovery when MFA is not used", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        if (request.url.endsWith("/api/v1/auth/session")) {
          return jsonResponse({
            ...session,
            user: {
              ...adminUser,
              display_name: "Teacher",
              roles: ["TEACHER"],
              role_grants: [{ role: "TEACHER", degree_ids: [] }],
              mfa_enabled: false,
              mfa_required: false,
            },
          });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/account");

    expect(await screen.findByRole("heading", { name: "Teacher" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Password" })).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Multi-factor authentication" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Lost a device?")).not.toBeInTheDocument();
  });

  it("does not mention MFA for student-only accounts", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        if (request.url.endsWith("/api/v1/auth/session")) {
          return jsonResponse({
            ...session,
            user: {
              ...adminUser,
              display_name: "Student",
              roles: ["STUDENT"],
              role_grants: [{ role: "STUDENT", degree_ids: [] }],
              student_degree: {
                id: "degree-ginf",
                code: "GINF",
                name: "Degree in Computer Engineering",
              },
              mfa_enabled: false,
              mfa_required: false,
            },
          });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/account");

    expect(await screen.findByRole("heading", { name: "Student" })).toBeInTheDocument();
    expect(screen.getByText("Degree")).toBeInTheDocument();
    expect(screen.getByText(/GINF · Degree in Computer Engineering/)).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Password" })).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Multi-factor authentication" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("MFA")).not.toBeInTheDocument();
    expect(screen.queryByText("Lost a device?")).not.toBeInTheDocument();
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
      profiles: [{ kind: "STAFF", status: "ACTIVE", version: 1 }],
      staff: {
        id: "staff-admin",
        position: null,
        organisational_unit: null,
        employee_id: null,
        status: "ACTIVE",
        version: 1,
      },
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
        is_last_active_superuser: true,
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
        if (pathname.endsWith("/temporary-password")) {
          return jsonResponse({ temporary_password: "Tmp-Test-2026!Aa", must_change_password: true });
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
    fireEvent.click(screen.getByLabelText("More actions for Administrator"));
    expect(screen.queryByRole("button", { name: "Disable sign-in" })).not.toBeInTheDocument();
    expect(screen.getByText("The last active superuser cannot be disabled.")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Temporary password" }));
    const confirmTemporary = await screen.findByRole("alertdialog", {
      name: "Set a temporary password for Administrator?",
    });
    expect(
      within(confirmTemporary).getByText(/current password stops working/),
    ).toBeInTheDocument();
    fireEvent.click(
      within(confirmTemporary).getByRole("button", { name: "Set temporary password" }),
    );
    const temporaryPasswordDialog = await screen.findByRole("dialog", {
      name: "Temporary password",
    });
    expect(within(temporaryPasswordDialog).getByDisplayValue("Tmp-Test-2026!Aa")).toBeInTheDocument();
    expect(within(temporaryPasswordDialog).getByRole("button", { name: "Copy password" })).toBeInTheDocument();
    fireEvent.click(within(temporaryPasswordDialog).getByRole("button", { name: "Close" }));
    await waitFor(() => {
      expect(screen.queryByRole("dialog", { name: "Temporary password" })).not.toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    const editDialog = await screen.findByRole("dialog", { name: "Edit Administrator" });
    fireEvent.click(within(editDialog).getByRole("tab", { name: "Profiles" }));
    expect(
      await within(editDialog).findByText(
        "This Staff profile belongs to the last active superuser and must remain active.",
      ),
    ).toBeInTheDocument();
    expect(
      within(editDialog).queryByRole("checkbox", { name: "Profile enabled" }),
    ).not.toBeInTheDocument();
    fireEvent.click(within(editDialog).getByRole("tab", { name: "Responsibilities" }));
    expect(
      await within(editDialog).findByText(
        "The last active superuser must keep the Superuser responsibility.",
      ),
    ).toBeInTheDocument();
    fireEvent.click(within(editDialog).getByRole("button", { name: "Cancel" }));
    fireEvent.click(screen.getByRole("button", { name: "Sign out" }));

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
  });

  it("shows MFA setup pending as the primary directory access state", async () => {
    const pendingMfaPerson = {
      id: "person-pending-mfa",
      first_name: "Pending",
      last_name: "MFA",
      display_name: "Pending MFA",
      email: "pending.mfa@example.com",
      id_card_number: null,
      version: 1,
      access_visible: true,
      profiles: [{ kind: "STAFF", status: "ACTIVE", version: 1 }],
      staff: {
        id: "staff-pending-mfa",
        position: null,
        organisational_unit: null,
        employee_id: null,
        status: "ACTIVE",
        version: 1,
      },
      teacher: null,
      student: null,
      external: null,
      effective_roles: ["CLERK_PLAIN"],
      account: {
        user_id: "user-pending-mfa",
        login_id: "pending.mfa",
        state: "ACTIVE",
        roles: ["CLERK_PLAIN"],
        role_grants: [{ role: "CLERK_PLAIN", degree_ids: [] }],
        mfa_enabled: false,
        mfa_required: true,
        disabled_reason: null,
        disabled_at: null,
        access_expires_at: null,
        last_login_at: null,
        is_last_active_superuser: false,
        version: 1,
      },
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") return jsonResponse(session);
        if (pathname === "/api/v1/admin/people") {
          return jsonResponse({ items: [pendingMfaPerson], total: 1, limit: 25, offset: 0 });
        }
        if (pathname === "/api/v1/admin/roles") return jsonResponse(roles);
        if (pathname === "/api/v1/degrees" || pathname === "/api/v1/knowledge-areas") {
          return jsonResponse({ items: [], total: 0, limit: 25, offset: 0 });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/people");
    const row = (await screen.findByText("Pending MFA")).closest("tr");
    expect(row).not.toBeNull();
    expect(within(row as HTMLElement).getByText("MFA setup pending")).toBeInTheDocument();
    expect(within(row as HTMLElement).queryByText("Active")).not.toBeInTheDocument();
    expect(within(row as HTMLElement).queryByText("MFA protected")).not.toBeInTheDocument();
  });

  it("warns that optional roles are permanently removed when disabling a profile", async () => {
    const staffAdminPerson = {
      id: "person-staff-admin",
      first_name: "Staff",
      last_name: "Admin",
      display_name: "Staff Admin",
      email: "staff.admin@example.com",
      id_card_number: null,
      version: 1,
      access_visible: true,
      profiles: [
        { kind: "STAFF", status: "ACTIVE", version: 1 },
        { kind: "TEACHER", status: "ACTIVE", version: 1 },
      ],
      staff: {
        id: "staff-admin-role",
        position: null,
        organisational_unit: null,
        employee_id: null,
        status: "ACTIVE",
        version: 1,
      },
      teacher: {
        id: "teacher-admin-role",
        department: null,
        employee_id: null,
        full_time: true,
        area_ids: [],
        degree_ids: [],
        status: "ACTIVE",
        version: 1,
      },
      student: null,
      external: null,
      effective_roles: ["CLERK_ADMIN", "CLERK_PLAIN", "TEACHER"],
      account: {
        user_id: "user-staff-admin",
        login_id: "staff.admin",
        state: "ACTIVE",
        roles: ["CLERK_ADMIN", "CLERK_PLAIN", "TEACHER"],
        role_grants: [
          { role: "CLERK_ADMIN", degree_ids: [] },
          { role: "CLERK_PLAIN", degree_ids: [] },
          { role: "TEACHER", degree_ids: [] },
        ],
        mfa_enabled: false,
        mfa_required: true,
        disabled_reason: null,
        disabled_at: null,
        access_expires_at: null,
        last_login_at: null,
        is_last_active_superuser: false,
        version: 1,
      },
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") return jsonResponse(session);
        if (pathname === "/api/v1/admin/people") {
          return jsonResponse({ items: [staffAdminPerson], total: 1, limit: 25, offset: 0 });
        }
        if (pathname === "/api/v1/admin/roles") return jsonResponse(roles);
        if (pathname === "/api/v1/degrees" || pathname === "/api/v1/knowledge-areas") {
          return jsonResponse({ items: [], total: 0, limit: 25, offset: 0 });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/people");
    expect(await screen.findByText("Staff Admin")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    const editDialog = await screen.findByRole("dialog", { name: "Edit Staff Admin" });
    fireEvent.click(within(editDialog).getByRole("tab", { name: "Profiles" }));

    fireEvent.click(
      within(editDialog).getAllByRole("checkbox", { name: "Profile enabled" })[0],
    );
    expect(
      within(editDialog).getByText(
        "Disabling this profile permanently removes its optional responsibilities. They will not be restored when it is re-enabled.",
      ),
    ).toBeInTheDocument();
    expect(within(editDialog).getByText("Clerk administrator")).toBeInTheDocument();
  });

  it("does not offer profile disablement for external profiles", async () => {
    const externalPerson = {
      id: "person-external",
      first_name: "Elena",
      last_name: "Bosch",
      display_name: "Elena Bosch",
      email: "elena@example.com",
      id_card_number: null,
      version: 1,
      access_visible: true,
      profiles: [{ kind: "EXTERNAL", status: "ACTIVE", version: 1 }],
      staff: null,
      teacher: null,
      student: null,
      external: {
        id: "external-1",
        organisation: "External Labs",
        notes: null,
        status: "ACTIVE",
        version: 1,
      },
      effective_roles: [],
      account: null,
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") return jsonResponse(session);
        if (pathname === "/api/v1/admin/people") {
          return jsonResponse({ items: [externalPerson], total: 1, limit: 25, offset: 0 });
        }
        if (pathname === "/api/v1/admin/roles") return jsonResponse(roles);
        if (pathname === "/api/v1/degrees" || pathname === "/api/v1/knowledge-areas") {
          return jsonResponse({ items: [], total: 0, limit: 25, offset: 0 });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/people");
    expect(await screen.findByText("Elena Bosch")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    await waitFor(() => expect(document.body.style.overflow).toBe("hidden"));
    fireEvent.click(await screen.findByRole("tab", { name: "Profiles" }));

    expect(await screen.findByText("Profiles for Elena Bosch")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Save changes" })).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save identity" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save relationship" })).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Disable profile" }),
    ).not.toBeInTheDocument();
  });

  it("does not offer profile disablement for the last active internal profile", async () => {
    const teacherPerson = {
      id: "person-teacher",
      first_name: "Teresa",
      last_name: "Vidal",
      display_name: "Teresa Vidal",
      email: "teresa@example.com",
      id_card_number: null,
      version: 1,
      access_visible: true,
      profiles: [{ kind: "TEACHER", status: "ACTIVE", version: 1 }],
      staff: null,
      teacher: {
        id: "teacher-1",
        department: null,
        employee_id: null,
        full_time: true,
        area_ids: [],
        degree_ids: [],
        status: "ACTIVE",
        version: 1,
      },
      student: null,
      external: null,
      effective_roles: [],
      account: null,
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") return jsonResponse(session);
        if (pathname === "/api/v1/admin/people") {
          return jsonResponse({ items: [teacherPerson], total: 1, limit: 25, offset: 0 });
        }
        if (pathname === "/api/v1/admin/roles") return jsonResponse(roles);
        if (pathname === "/api/v1/degrees" || pathname === "/api/v1/knowledge-areas") {
          return jsonResponse({ items: [], total: 0, limit: 25, offset: 0 });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/people");
    expect(await screen.findByText("Teresa Vidal")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    const editDialog = await screen.findByRole("dialog", { name: "Edit Teresa Vidal" });
    fireEvent.click(within(editDialog).getByRole("tab", { name: "Profiles" }));

    expect(
      await within(editDialog).findByText(
        "At least one internal profile must remain active.",
      ),
    ).toBeInTheDocument();
    expect(
      within(editDialog).queryByRole("checkbox", { name: "Profile enabled" }),
    ).not.toBeInTheDocument();
    expect(
      within(editDialog).queryByRole("button", { name: "Disable profile" }),
    ).not.toBeInTheDocument();
  });

  it("shows only active profile labels and keeps add-profile validation separate", async () => {
    const staffTeacherPerson = {
      id: "person-staff-teacher",
      first_name: "Add",
      last_name: "Teacher",
      display_name: "Add Teacher",
      email: "add.teacher@example.com",
      id_card_number: null,
      version: 1,
      access_visible: true,
      profiles: [
        { kind: "STAFF", status: "ACTIVE", version: 1 },
        { kind: "TEACHER", status: "DISABLED", version: 1 },
      ],
      staff: {
        id: "staff-1",
        position: null,
        organisational_unit: null,
        employee_id: null,
        status: "ACTIVE",
        version: 1,
      },
      teacher: {
        id: "teacher-1",
        department: null,
        employee_id: null,
        full_time: true,
        area_ids: [],
        degree_ids: [],
        status: "DISABLED",
        version: 1,
      },
      student: null,
      external: null,
      effective_roles: [],
      account: null,
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const request = requestOf(input);
        const pathname = new URL(request.url).pathname;
        if (pathname === "/api/v1/auth/session") return jsonResponse(session);
        if (pathname === "/api/v1/admin/people") {
          return jsonResponse({ items: [staffTeacherPerson], total: 1, limit: 25, offset: 0 });
        }
        if (pathname === "/api/v1/admin/roles") return jsonResponse(roles);
        if (pathname === "/api/v1/degrees" || pathname === "/api/v1/knowledge-areas") {
          return jsonResponse({ items: [], total: 0, limit: 25, offset: 0 });
        }
        return jsonResponse({}, 404);
      }),
    );

    renderPath("/admin/people");
    expect(await screen.findByText("Add Teacher")).toBeInTheDocument();
    const row = screen.getByText("Add Teacher").closest("tr");
    expect(row).not.toBeNull();
    expect(within(row as HTMLElement).getByText("Staff")).toBeInTheDocument();
    expect(within(row as HTMLElement).getByText("Clerk")).toBeInTheDocument();
    expect(within(row as HTMLElement).queryByText("Teacher")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Edit" }));
    const editDialog = await screen.findByRole("dialog", { name: "Edit Add Teacher" });
    fireEvent.click(within(editDialog).getByRole("tab", { name: "Profiles" }));

    const addDegree = await within(editDialog).findByRole("combobox", { name: /Degree/ });
    expect(addDegree).not.toBeRequired();
    expect(
      within(editDialog).getByText("Select a degree to add a Student profile."),
    ).toBeInTheDocument();
    expect(within(editDialog).getByRole("button", { name: "Add profile" })).toBeDisabled();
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
    expect(screen.queryByLabelText("First name")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Add person" }));
    expect(await screen.findByRole("tab", { name: "Identity" })).toBeInTheDocument();
    expect(screen.getAllByRole("tab").map((tab) => tab.textContent)).toEqual([
      "Identity",
      "Profile",
      "Responsibilities",
    ]);
    await waitFor(() => expect(document.body.style.overflow).toBe("hidden"));
    fireEvent.change(await screen.findByLabelText("First name"), { target: { value: "New" } });
    fireEvent.change(screen.getByLabelText("Surname"), { target: { value: "Person" } });
    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "new@example.com" },
    });
    const createDialog = screen.getByRole("dialog", { name: "Add person" });
    fireEvent.click(within(createDialog).getByRole("tab", { name: "Profile" }));
    expect(await within(createDialog).findByLabelText("Relationship")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "Responsibilities" }));
    expect(await screen.findByText("Optional responsibilities")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Create person" }));

    expect(await screen.findByText("Person created for new@example.com.")).toBeInTheDocument();
    await waitFor(() => expect(document.body.style.overflow).toBe(""));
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
