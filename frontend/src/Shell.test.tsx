import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import * as axe from "axe-core";
import { createMemoryRouter, type RouteObject } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import { routes } from "./app/routes";
import type { Role } from "./auth/session";
import { catalan, english } from "./i18n/resources";
import { listRoute } from "./test/api";
import {
  makeAcademicYear,
  makeSession,
  makeUser,
} from "./test/fixtures";
import {
  emptyList as emptyListPayload,
  installFetchMock,
  jsonResponse,
  requestOf,
  route,
  type MockRoute,
} from "./test/http";
import { renderRoute } from "./test/renderRoute";

const readiness = {
  status: "ok",
  service: "api",
  version: "0.1.0",
  checks: { database: "ok", schema_revision: "0006_outbox_request_id" },
};

const systemInfo = {
  name: "OficinaTFE",
  version: "0.1.0",
  environment: "test",
  api_version: "v1",
  server_time: "2026-10-26T16:00:00Z",
};

function userFor(role: Role, locale: "ca" | "en" = "en") {
  return makeUser({
    id: `user-${role}`,
    person_id: `person-${role}`,
    login_id: role.toLowerCase(),
    first_name: role,
    last_name: "User",
    display_name: role,
    email: `${role.toLowerCase()}@example.com`,
    registrar_user_id: role === "STUDENT" ? "REG-100" : null,
    locale,
    roles: [role],
    mfa_enabled: role === "SUPERUSER",
    mfa_required:
      role === "SUPERUSER" ||
      role === "CLERK_ADMIN" ||
      role === "CLERK_PLAIN" ||
      role === "VICEDEAN" ||
      role === "DEGREE_COORDINATOR",
    last_login_at: "2026-10-26T15:00:00Z",
    created_at: "2026-10-26T14:00:00Z",
    updated_at: "2026-10-26T15:00:00Z",
  });
}

function sessionFor(role: Role, locale: "ca" | "en" = "en") {
  return makeSession(userFor(role, locale), {
    expires_at: "2026-10-27T08:00:00Z",
  });
}

function installShellFetch(
  session: unknown | null,
  extraRoutes: MockRoute[] = [],
) {
  const emptyList = () => jsonResponse(emptyListPayload());
  return installFetchMock([
    ...extraRoutes,
    route("GET", "/api/v1/auth/session", () =>
      session ? jsonResponse(session) : jsonResponse({}, 401),
    ),
    route("GET", "/health/ready", () => jsonResponse(readiness)),
    route("GET", "/api/v1/system/info", () => jsonResponse(systemInfo)),
    route("GET", "/api/v1/topic-requests", emptyList),
    route("GET", "/api/v1/topics", emptyList),
    route("GET", "/api/v1/confidentiality-requests", emptyList),
    route("GET", "/api/v1/registrar/tasks", emptyList),
    listRoute("/api/v1/committee-issues"),
    listRoute("/api/v1/committee-replacements"),
    listRoute("/api/v1/approver/submissions"),
    listRoute("/api/v1/me/committees"),
    ...extraRoutes,
  ]);
}

async function tabTo(
  user: ReturnType<typeof userEvent.setup>,
  predicate: (element: Element | null) => boolean,
  maxTabs = 80,
) {
  for (let index = 0; index < maxTabs; index += 1) {
    await user.tab();
    if (predicate(document.activeElement)) {
      return document.activeElement;
    }
  }
  throw new Error(`Could not reach the requested element after ${maxTabs} tabs`);
}

function isInputNamed(name: string) {
  return (element: Element | null) =>
    element instanceof HTMLInputElement && element.name === name;
}

function isButtonNamed(name: string) {
  return (element: Element | null) =>
    element instanceof HTMLButtonElement &&
    element.textContent?.trim().replace(/^\+\s*/, "") === name;
}

function BrokenPage(): never {
  throw new Error("Failed to fetch dynamically imported module");
}

describe("WP6 role shell, locale switching, keyboard, and accessibility", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it.each([
    ["STUDENT", []],
    ["TEACHER", []],
    ["VICEDEAN", []],
    ["DEGREE_COORDINATOR", []],
    ["CLERK_PLAIN", ["Directory", "Reference data"]],
    ["CLERK_ADMIN", ["Directory", "Reference data", "Outbox"]],
    ["SUPERUSER", ["Directory", "Reference data", "Outbox", "Evaluation schemes"]],
  ] as const)(
    "renders the %s home and navigation",
    async (role, allowedLinks) => {
      installShellFetch(sessionFor(role));
      renderRoute("/");

      expect(await screen.findByRole("heading", { name: "Home" })).toBeInTheDocument();
      const nav = screen.getByRole("navigation", { name: "Primary" });
      const allAdminLinks = [
        "Directory",
        "Reference data",
        "Outbox",
        "Evaluation schemes",
      ];
      for (const name of allAdminLinks) {
        const link = within(nav).queryByRole("link", { name });
        if (allowedLinks.includes(name as never)) {
          expect(link).toBeInTheDocument();
        } else {
          expect(link).not.toBeInTheDocument();
        }
      }
      const accountNav = screen.getByRole("navigation", { name: "Account" });
      expect(
        within(accountNav).getByRole("link", { name: "Account" }),
      ).toHaveAttribute("href", "/account");
      expect(
        within(accountNav).queryByRole("link", { name: "Password" }),
      ).not.toBeInTheDocument();
      if (role === "SUPERUSER") {
        expect(within(nav).getByRole("link", { name: "API reference" })).toBeInTheDocument();
      } else {
        expect(within(nav).queryByRole("link", { name: "API reference" })).not.toBeInTheDocument();
      }
    },
  );

  it("links superusers to evaluation schemes and marks the active rail item", async () => {
    installShellFetch(sessionFor("SUPERUSER"), [
      route("GET", "/api/v1/evaluation-schemes", () =>
        jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
      ),
    ]);
    renderRoute("/admin/evaluation-schemes");

    expect(
      await screen.findByRole("heading", { name: "Evaluation schemes" }),
    ).toBeInTheDocument();
    const nav = screen.getByRole("navigation", { name: "Primary" });
    const link = within(nav).getByRole("link", { name: "Evaluation schemes" });
    expect(link).toHaveAttribute("href", "/admin/evaluation-schemes");
    expect(link).toHaveClass("is-active");
    expect(link).toHaveAttribute("aria-current", "page");
  });

  it.each([
    ["TEACHER", false],
    ["VICEDEAN", true],
    ["DEGREE_COORDINATOR", true],
    ["CLERK_PLAIN", true],
    ["CLERK_ADMIN", true],
    ["SUPERUSER", true],
    ["STUDENT", false],
  ] as const)(
    "groups the overview and account links for %s",
    async (role, seesOverview) => {
      installShellFetch(sessionFor(role));
      renderRoute("/");

      const nav = await screen.findByRole("navigation", { name: "Primary" });
      const overview = within(nav).queryByRole("link", { name: "TFE overview" });
      if (seesOverview) {
        expect(overview).toHaveAttribute("href", "/overview");
        expect(within(nav).getByText("Oversight")).toBeInTheDocument();
      } else {
        expect(overview).not.toBeInTheDocument();
        expect(within(nav).queryByText("Oversight")).not.toBeInTheDocument();
      }

      const accountNav = screen.getByRole("navigation", { name: "Account" });
      expect(
        within(accountNav).getByRole("link", { name: "Account" }),
      ).toHaveAttribute("href", "/account");
      expect(
        within(accountNav).queryByRole("link", { name: "Password" }),
      ).not.toBeInTheDocument();
    },
  );

  it.each([
    ["VICEDEAN", true],
    ["DEGREE_COORDINATOR", true],
    ["SUPERUSER", true],
    ["CLERK_PLAIN", false],
    ["TEACHER", false],
    ["STUDENT", false],
  ] as const)(
    "shows the committee and defence overview rail link for %s",
    async (role, seesCommitteeDefence) => {
      installShellFetch(sessionFor(role));
      renderRoute("/");

      const nav = await screen.findByRole("navigation", { name: "Primary" });
      const link = within(nav).queryByRole("link", {
        name: "Committee and defence overview",
      });
      if (seesCommitteeDefence) {
        expect(link).toHaveAttribute("href", "/committee-defence");
      } else {
        expect(link).not.toBeInTheDocument();
      }
    },
  );

  it.each([
    ["CLERK_PLAIN", true, true, false, false],
    ["CLERK_ADMIN", true, true, false, true],
    ["VICEDEAN", false, false, true, false],
    ["DEGREE_COORDINATOR", false, false, false, false],
    ["SUPERUSER", true, true, true, true],
    ["TEACHER", false, false, false, false],
    ["STUDENT", false, false, false, false],
  ] as const)(
    "shows scheduling, committee, issue, and replacement rail links for %s",
    async (role, seesScheduling, seesCommittees, seesIssues, seesReplacements) => {
      installShellFetch(sessionFor(role));
      renderRoute("/");

      const nav = await screen.findByRole("navigation", { name: "Primary" });
      const scheduling = within(nav).queryByRole("link", {
        name: "Scheduling",
      });
      const committees = within(nav).queryByRole("link", {
        name: "Committees",
      });
      const committeeIssues = within(nav).queryByRole("link", {
        name: "Committee issues",
      });
      const committeeReplacements = within(nav).queryByRole("link", {
        name: "Committee replacements",
      });
      if (seesScheduling) {
        expect(scheduling).toHaveAttribute("href", "/scheduling");
        expect(within(nav).getByText("Oversight")).toBeInTheDocument();
      } else {
        expect(scheduling).not.toBeInTheDocument();
      }
      if (seesCommittees) {
        expect(committees).toHaveAttribute("href", "/committees");
      } else {
        expect(committees).not.toBeInTheDocument();
      }
      if (seesIssues) {
        expect(committeeIssues).toHaveAttribute("href", "/committee-review");
      } else {
        expect(committeeIssues).not.toBeInTheDocument();
      }
      if (seesReplacements) {
        expect(committeeReplacements).toHaveAttribute(
          "href",
          "/committee-replacements",
        );
      } else {
        expect(committeeReplacements).not.toBeInTheDocument();
      }
    },
  );

  it("renders rail counters beside their labels", async () => {
    installShellFetch(sessionFor("SUPERUSER"), [
      route("GET", "/api/v1/committee-issues", () =>
        jsonResponse({ items: [], total: 2, limit: 1, offset: 0 }),
      ),
      route("GET", "/api/v1/committee-replacements", () =>
        jsonResponse({ items: [], total: 3, limit: 1, offset: 0 }),
      ),
      route("GET", "/api/v1/confidentiality-requests", () =>
        jsonResponse({ items: [], total: 4, limit: 1, offset: 0 }),
      ),
    ]);
    renderRoute("/");

    const nav = await screen.findByRole("navigation", { name: "Primary" });
    const issues = within(nav).getByRole("link", {
      name: /Committee issues/,
    });
    const replacements = within(nav).getByRole("link", {
      name: /Committee replacements/,
    });
    const confidentiality = within(nav).getByRole("link", {
      name: /Confidentiality/,
    });
    const issueCount = within(issues).getByText("2");
    const replacementCount = within(replacements).getByText("3");
    const confidentialityCount = await within(confidentiality).findByText("4");
    expect(issueCount).toHaveClass("nav-count");
    expect(replacementCount).toHaveClass("nav-count");
    expect(confidentialityCount).toHaveClass("nav-count");
    expect(issueCount.parentElement).toBe(issues);
    expect(replacementCount.parentElement).toBe(replacements);
    expect(confidentialityCount.parentElement).toBe(confidentiality);
  });

  it("shows the pending approver queue counter for teachers", async () => {
    let requestedLimit = "";
    installShellFetch(sessionFor("TEACHER"), [
      route("GET", "/api/v1/approver/submissions", (request) => {
        requestedLimit = new URL(request.url).searchParams.get("limit") ?? "";
        return jsonResponse({ items: [], total: 2, limit: 3, offset: 0 });
      }),
    ]);
    const view = renderRoute("/");

    const nav = await screen.findByRole("navigation", { name: "Primary" });
    const link = within(nav).getByRole("link", {
      name: /Submissions to review/,
    });
    expect(await within(link).findByText("2")).toHaveClass("nav-count");
    expect(requestedLimit).toBe("3");
    view.unmount();

    installShellFetch(sessionFor("TEACHER"), [
      route("GET", "/api/v1/approver/submissions", () =>
        jsonResponse({ items: [], total: 0, limit: 3, offset: 0 }),
      ),
    ]);
    const zeroView = renderRoute("/");
    const zeroNav = await screen.findByRole("navigation", { name: "Primary" });
    const zeroLink = within(zeroNav).getByRole("link", {
      name: "Submissions to review",
    });
    await waitFor(() =>
      expect(zeroLink.querySelector(".nav-count")).not.toBeInTheDocument(),
    );
    zeroView.unmount();
  });

  it("shows the confidentiality pending counter only for authorized roles", async () => {
    for (const role of ["VICEDEAN", "SUPERUSER"] as const) {
      let requestedUrl = "";
      installShellFetch(sessionFor(role), [
        route("GET", "/api/v1/confidentiality-requests", (request) => {
          requestedUrl = request.url;
          return jsonResponse({ items: [], total: 4, limit: 1, offset: 0 });
        }),
      ]);
      const view = renderRoute("/");

      const nav = await screen.findByRole("navigation", { name: "Primary" });
      const link = within(nav).getByRole("link", { name: /Confidentiality/ });
      expect(await within(link).findByText("4")).toHaveClass("nav-count");
      expect(requestedUrl).toContain("/api/v1/confidentiality-requests");
      expect(requestedUrl).toContain("status=PENDING");
      expect(requestedUrl).toContain("limit=1");
      view.unmount();
    }

    let zeroRequested = false;
    installShellFetch(sessionFor("VICEDEAN"), [
      route("GET", "/api/v1/confidentiality-requests", () => {
        zeroRequested = true;
        return jsonResponse({ items: [], total: 0, limit: 1, offset: 0 });
      }),
    ]);
    const zeroView = renderRoute("/");
    const zeroNav = await screen.findByRole("navigation", { name: "Primary" });
    const zeroLink = within(zeroNav).getByRole("link", {
      name: "Confidentiality",
    });
    await waitFor(() => expect(zeroRequested).toBe(true));
    expect(zeroLink.querySelector(".nav-count")).not.toBeInTheDocument();
    zeroView.unmount();

    for (const role of ["TEACHER", "DEGREE_COORDINATOR", "CLERK_ADMIN"] as const) {
      let deniedRequested = false;
      installShellFetch(sessionFor(role), [
        route("GET", "/api/v1/confidentiality-requests", () => {
          deniedRequested = true;
          return jsonResponse({ items: [], total: 4, limit: 1, offset: 0 });
        }),
      ]);
      const view = renderRoute("/");
      const nav = await screen.findByRole("navigation", { name: "Primary" });
      expect(
        within(nav).queryByRole("link", { name: /Confidentiality/ }),
      ).not.toBeInTheDocument();
      await waitFor(() => expect(deniedRequested).toBe(false));
      view.unmount();
    }
  });

  it.each([
    ["TEACHER", "/requests", "Request inbox"],
    ["STUDENT", "/requests", "My requests"],
    ["STUDENT", "/topics", "Topics catalogue"],
    ["TEACHER", "/topics", "My topics"],
    ["TEACHER", "/theses-in-progress", "My theses"],
    ["VICEDEAN", "/overview", "TFE overview"],
    ["TEACHER", "/account", "Account"],
    ["TEACHER", "/account/password", "Password"],
  ] as const)("titles %s %s from the rail label", async (role, path, title) => {
    installShellFetch(sessionFor(role));
    renderRoute(path);

    expect(await screen.findByRole("heading", { level: 1, name: title })).toBeInTheDocument();
    expect(document.title).toBe(`${title} · OficinaTFE`);
  });

  it("prefetches the committee and scheduling consoles from the rail", async () => {
    let committeePrefetches = 0;
    let schedulingPrefetches = 0;
    installShellFetch(sessionFor("CLERK_ADMIN"), [
      route("GET", "/api/v1/committee-console", () => {
        committeePrefetches += 1;
        return jsonResponse({
          calls: { items: [] },
          default_call_id: null,
          runs: { items: [], total: 0, limit: 25, offset: 0 },
          committees: { items: [], total: 0, limit: 50, offset: 0 },
        });
      }),
      route("GET", "/api/v1/scheduling-console", () => {
        schedulingPrefetches += 1;
        return jsonResponse({
          calls: { items: [], total: 0, limit: 100, offset: 0 },
          rooms: { items: [], total: 0, limit: 100, offset: 0 },
          default_call_id: null,
          runs: { items: [], total: 0, limit: 50, offset: 0 },
          appointments: { items: [], total: 0, limit: 50, offset: 0 },
        });
      }),
    ]);
    renderRoute("/");

    const nav = await screen.findByRole("navigation", { name: "Primary" });
    fireEvent.mouseEnter(
      within(nav).getByRole("link", { name: "Committees" }),
    );
    await waitFor(() => expect(committeePrefetches).toBe(1));
    fireEvent.focus(
      within(nav).getByRole("link", { name: "Scheduling" }),
    );
    await waitFor(() => expect(schedulingPrefetches).toBe(1));
  });

  it("shows the confidentiality queue to every authorized oversight role", async () => {
    for (const role of ["VICEDEAN", "SUPERUSER"] as const) {
      installShellFetch(sessionFor(role));
      const view = renderRoute("/");
      const nav = await screen.findByRole("navigation", { name: "Primary" });
      expect(
        within(nav).getByRole("link", { name: "Confidentiality" }),
      ).toHaveAttribute("href", "/confidentiality");
      view.unmount();
    }
  });

  it("labels the shared topic workspace for a dual role", async () => {
    const dual = sessionFor("TEACHER");
    dual.user.roles = ["TEACHER", "STUDENT"];
    installShellFetch(dual);
    renderRoute("/topics");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Topics" }),
    ).toBeInTheDocument();
    expect(document.title).toBe("Topics · OficinaTFE");
    const nav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(nav).getByRole("link", { name: "Topics" })).toHaveAttribute(
      "href",
      "/topics",
    );
    expect(within(nav).queryByRole("link", { name: "My topics" })).not.toBeInTheDocument();
    expect(
      within(nav).queryByRole("link", { name: "Topics catalogue" }),
    ).not.toBeInTheDocument();
    const teacherTab = await screen.findByRole("tab", { name: "My topics" });
    const studentTab = screen.getByRole("tab", { name: "Catalogue" });
    expect(teacherTab).toHaveAttribute("aria-controls", "topics-workspace-panel");
    expect(studentTab).toHaveAttribute("aria-controls", "topics-workspace-panel");
    expect(screen.getByRole("tabpanel", { name: "My topics" })).toHaveAttribute(
      "aria-labelledby",
      "topics-tab-teacher",
    );
    teacherTab.focus();
    fireEvent.keyDown(teacherTab, { key: "ArrowRight" });
    expect(studentTab).toHaveAttribute("aria-selected", "true");
    expect(studentTab).toHaveFocus();
    expect(screen.getByRole("tabpanel", { name: "Catalogue" })).toHaveAttribute(
      "aria-labelledby",
      "topics-tab-student",
    );
    fireEvent.keyDown(studentTab, { key: "Home" });
    expect(teacherTab).toHaveAttribute("aria-selected", "true");
    expect(teacherTab).toHaveFocus();
  });

  it("gives staff the full rail and students the slim rail", async () => {
    installShellFetch(sessionFor("TEACHER"));
    const teacher = renderRoute("/");
    await screen.findByRole("heading", { name: "Home" });
    expect(document.querySelector(".app-shell")).not.toHaveClass("is-compact");
    teacher.unmount();

    installShellFetch(sessionFor("VICEDEAN"));
    const viceDean = renderRoute("/");
    await screen.findByRole("heading", { name: "Home" });
    expect(document.querySelector(".app-shell")).not.toHaveClass("is-compact");
    viceDean.unmount();

    installShellFetch(sessionFor("STUDENT"));
    renderRoute("/");
    await screen.findByRole("heading", { name: "Home" });
    expect(document.querySelector(".app-shell")).toHaveClass("is-compact");
    const signOut = screen.getByRole("button", { name: "Sign out" });
    expect(signOut).toHaveAttribute("aria-label", "Sign out");
    expect(signOut).toHaveAttribute("title", "Sign out");
    expect(signOut.querySelector('svg[data-icon="signOut"]')).not.toBeNull();
  });

  it("titles an unknown address and keeps a single h1", async () => {
    installShellFetch(sessionFor("STUDENT"));
    renderRoute("/no-such-page");

    // Wait for the authenticated shell before asserting the single top-bar h1.
    await screen.findByRole("navigation", { name: "Primary" });
    expect(
      await screen.findByRole("heading", { level: 1, name: "Page not found" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2, name: "Page not found" })).toBeInTheDocument();
    expect(
      screen.getByText("The address does not match a page. Check the link or return home."),
    ).toBeInTheDocument();
    expect(screen.queryByText(/Phase 0/)).not.toBeInTheDocument();
    expect(document.title).toBe("Page not found · OficinaTFE");
  });

  it("keeps a single sign-in action on the login page", async () => {
    installShellFetch(null);
    renderRoute("/login");

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Sign in" })).not.toBeInTheDocument();
  });

  it("keeps operator-only bootstrap copy off the sign-in page", async () => {
    installShellFetch(null);
    renderRoute("/login");

    expect(await screen.findByText(/authenticator app/)).toBeInTheDocument();
    expect(screen.queryByText("First deployment?")).not.toBeInTheDocument();
    expect(screen.queryByText(/TOTP/)).not.toBeInTheDocument();
  });

  it("moves focus into the mobile menu and returns it on Escape", async () => {
    installShellFetch(sessionFor("TEACHER"));
    renderRoute("/");

    await screen.findByRole("heading", { name: "Home" });
    const menu = screen.getByRole("button", { name: "Menu" });
    expect(menu).toHaveAttribute("title", "Menu");
    expect(menu.querySelector('svg[data-icon="menu"]')).not.toBeNull();
    fireEvent.click(menu);
    expect(menu).toHaveAttribute("aria-expanded", "true");

    const close = screen.getByRole("button", { name: "Close menu" });
    expect(close).toHaveAttribute("title", "Close menu");
    expect(close).toHaveFocus();

    fireEvent.keyDown(close, { key: "Escape" });
    expect(menu).toHaveAttribute("aria-expanded", "false");
    expect(menu).toHaveFocus();
  });

  it("keeps runtime status off the home page and exposes it to superusers", async () => {
    installShellFetch(sessionFor("SUPERUSER"));
    const home = renderRoute("/");

    expect(await screen.findByRole("link", { name: "View status" })).toHaveAttribute(
      "href",
      "/admin/system",
    );
    expect(screen.queryByText("Operational")).not.toBeInTheDocument();
    home.unmount();

    renderRoute("/admin/system");
    expect(await screen.findByRole("heading", { name: "System status" })).toBeInTheDocument();
    expect(await screen.findByText("Operational")).toBeInTheDocument();
    expect(await screen.findByText("Connected")).toBeInTheDocument();
    expect(screen.getByText("0006_outbox_request_id")).toBeInTheDocument();
    expect(screen.getByText("test")).toBeInTheDocument();
  });

  it("shows forbidden and not-found states", async () => {
    installShellFetch(sessionFor("STUDENT"));
    const forbidden = renderRoute("/admin/users");
    expect(
      await screen.findByRole("heading", { name: "Not available for this account" }),
    ).toBeInTheDocument();
    forbidden.unmount();

    installShellFetch(null);
    renderRoute("/missing-page");
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
  });

  it("keeps the rail when a page render or chunk load fails", async () => {
    installShellFetch(sessionFor("TEACHER"));
    const error = vi.spyOn(console, "error").mockImplementation(() => undefined);
    const root = routes[0];
    const brokenRoutes: RouteObject[] = [
      {
        path: root.path,
        element: root.element,
        errorElement: root.errorElement,
        children: root.children?.map((child) =>
          child.path === "topics"
            ? { ...child, element: <BrokenPage /> }
            : child,
        ),
      },
    ];
    const router = createMemoryRouter(brokenRoutes, {
      initialEntries: ["/topics"],
    });
    render(<App router={router} />);

    expect(
      await screen.findByRole("heading", {
        name: "The page could not be loaded",
      }),
    ).toBeInTheDocument();
    const nav = await screen.findByRole("navigation", { name: "Primary" });
    expect(within(nav).getByRole("link", { name: "My topics" })).toHaveAttribute(
      "href",
      "/topics",
    );
    expect(screen.getByRole("button", { name: "Try again" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reload" })).toBeInTheDocument();
    error.mockRestore();
  });

  it("gives plain clerks read-only foundation access", async () => {
    installShellFetch(sessionFor("CLERK_PLAIN"), [
      listRoute("/api/v1/academic-years", [makeAcademicYear()], 100),
      listRoute("/api/v1/terms"),
    ]);

    renderRoute("/admin/reference");
    expect(await screen.findByRole("heading", { name: "Reference data" })).toBeInTheDocument();
    expect(
      await screen.findByText("Read-only access. A clerk administrator can make changes."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save changes" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Disable" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Outbox" })).not.toBeInTheDocument();
  });

  it("has complete Catalan and English translation resources", () => {
    const englishKeys = Object.keys(english).sort();
    const catalanKeys = Object.keys(catalan).sort();
    expect(catalanKeys).toEqual(englishKeys);
    for (const key of englishKeys) {
      expect(catalan[key as keyof typeof catalan].trim()).not.toBe("");
    }
  });

  it("restores the saved account locale after sign-in", async () => {
    installShellFetch(sessionFor("SUPERUSER", "ca"));
    renderRoute("/");

    expect(
      await screen.findByRole("heading", { name: "Inici" }),
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(window.localStorage.getItem("tfemngr.locale")).toBe("ca");
      expect(document.documentElement.lang).toBe("ca");
    });
  });

  it("switches locale, persists it, and calls the account preference endpoint", async () => {
    let patchBody: unknown = null;
    installShellFetch(sessionFor("SUPERUSER", "en"), [
      route("PATCH", "/api/v1/auth/preferences", async (request) => {
        patchBody = await request.clone().json();
        return jsonResponse(sessionFor("SUPERUSER", "ca"));
      }),
    ]);

    renderRoute("/");
    expect(await screen.findByRole("heading", { name: "Home" })).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Language"), { target: { value: "ca" } });

    expect(
      await screen.findByRole("heading", { name: "Inici" }),
    ).toBeInTheDocument();
    const nav = screen.getByRole("navigation", { name: "Principal" });
    expect(within(nav).getByRole("link", { name: "Dades de referència" })).toBeInTheDocument();
    expect(patchBody).toEqual({ locale: "ca" });
    expect(window.localStorage.getItem("tfemngr.locale")).toBe("ca");
    expect(document.documentElement.lang).toBe("ca");
  });

  it("shows an actionable language error and clears it on retry", async () => {
    let failPreference = true;
    installShellFetch(sessionFor("SUPERUSER", "en"), [
      route("PATCH", "/api/v1/auth/preferences", () => {
        if (failPreference) {
          return jsonResponse(
            {
              type: "urn:tfemngr:problem:internal-error",
              title: "Internal Server Error",
              status: 500,
              detail: "Unexpected language preference failure.",
              instance: "/api/v1/auth/preferences",
              code: "INTERNAL_ERROR",
              trace_id: "trace-language-1",
              errors: [],
            },
            500,
          );
        }
        return jsonResponse(sessionFor("SUPERUSER", "ca"));
      }),
    ]);

    renderRoute("/");
    expect(await screen.findByRole("heading", { name: "Home" })).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Language"), { target: { value: "ca" } });
    expect(
      await screen.findByText("We could not change the language. Try again."),
    ).toBeInTheDocument();
    expect(screen.queryByText(/unexpected error/i)).not.toBeInTheDocument();

    failPreference = false;
    fireEvent.change(screen.getByLabelText("Language"), { target: { value: "ca" } });
    expect(await screen.findByRole("heading", { name: "Inici" })).toBeInTheDocument();
    expect(
      screen.queryByText("We could not change the language. Try again."),
    ).not.toBeInTheDocument();
  });

  it("persists an anonymous locale change without calling the API", async () => {
    const fetchMock = installShellFetch(null);
    renderRoute("/login");

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Language"), { target: { value: "ca" } });

    expect(await screen.findByRole("heading", { name: "Inicia la sessió" })).toBeInTheDocument();
    expect(window.localStorage.getItem("tfemngr.locale")).toBe("ca");
    expect(
      fetchMock.mock.calls.some(([input, init]) => {
        const request = requestOf(input, init);
        return new URL(request.url).pathname === "/api/v1/auth/preferences";
      }),
    ).toBe(false);
  });

  it("shows a translated client-side form error", async () => {
    installShellFetch(null);
    renderRoute("/activate");

    expect(await screen.findByRole("heading", { name: "Activate account" })).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Single-use token"), {
      target: { value: "x".repeat(32) },
    });
    fireEvent.change(screen.getByLabelText("New password"), {
      target: { value: "Password-One-123!" },
    });
    fireEvent.change(screen.getByLabelText("Repeat new password"), {
      target: { value: "Password-Two-123!" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Activate account" }));

    expect(
      await screen.findByText("The password and confirmation do not match."),
    ).toBeInTheDocument();
  });

  it("supports a keyboard-only login flow", { timeout: 20_000 }, async () => {
    const user = userEvent.setup();
    let loginBody: unknown = null;
    installShellFetch(null, [
      route("POST", "/api/v1/auth/login", async (request) => {
        loginBody = await request.clone().json();
        return jsonResponse(sessionFor("SUPERUSER"));
      }),
    ]);
    renderRoute("/login");

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    await tabTo(user, isInputNamed("login_id"));
    await user.keyboard("keyboard");
    await user.tab();
    expect(document.activeElement).toBe(screen.getByLabelText("Password"));
    await user.keyboard("Keyboard-Horse-2026!Aa");
    await user.tab();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Sign in" }));
    await user.keyboard("{Enter}");

    await waitFor(() => {
      expect(loginBody).toEqual({
        login_id: "keyboard",
        password: "Keyboard-Horse-2026!Aa",
      });
    });
  });

  it("supports a keyboard-only foundation create flow", { timeout: 20_000 }, async () => {
    const user = userEvent.setup();
    let degreeBody: unknown = null;
    installShellFetch(sessionFor("SUPERUSER"), [
      listRoute("/api/v1/academic-years"),
      listRoute("/api/v1/terms"),
      route("GET", "/api/v1/degrees", () =>
        jsonResponse({ items: [], total: 0, limit: 25, offset: 0 }),
      ),
      route("POST", "/api/v1/degrees", async (request) => {
        degreeBody = await request.clone().json();
        return jsonResponse({
          id: "degree-keyboard",
          code: "KBD",
          name: "Keyboard degree",
          level: "UNDERGRADUATE",
          kind: "SINGLE",
          tfe_credits: 12,
          base_degrees: [],
          status: "ACTIVE",
          version: 1,
          created_at: "2026-10-26T16:00:00Z",
          updated_at: "2026-10-26T16:00:00Z",
        });
      }),
    ]);
    renderRoute("/admin/reference");

    expect(await screen.findByRole("heading", { name: "Reference data" })).toBeInTheDocument();
    await tabTo(user, isButtonNamed("Degrees"));
    await user.keyboard("{Enter}");
    await tabTo(user, isButtonNamed("Create"));
    await user.keyboard("{Enter}");
    expect(await screen.findByRole("dialog", { name: "Create Degree" })).toBeInTheDocument();
    await tabTo(user, isInputNamed("code"));
    await user.keyboard("KBD");
    await user.tab();
    expect(document.activeElement).toBe(screen.getByLabelText(/^Name\b/));
    await user.keyboard("Keyboard degree");
    await tabTo(user, isInputNamed("tfe_credits"));
    await user.keyboard("12");
    await tabTo(user, isButtonNamed("Create"));
    await user.keyboard("{Enter}");

    await waitFor(() => {
      expect(degreeBody).toEqual({
        code: "KBD",
        name: "Keyboard degree",
        kind: "SINGLE",
        level: "UNDERGRADUATE",
        tfe_credits: 12,
      });
    });
  });

  it("passes an accessibility smoke check on login and reference data", { timeout: 30_000 }, async () => {
    installShellFetch(null);
    const login = renderRoute("/login");
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    const loginResults = await axe.run(login.container, {
      rules: { "color-contrast": { enabled: false } },
    });
    expect(loginResults.violations).toEqual([]);
    login.unmount();

    installShellFetch(sessionFor("SUPERUSER"));
    const reference = renderRoute("/admin/reference");
    expect(await screen.findByRole("heading", { name: "Reference data" })).toBeInTheDocument();
    const referenceResults = await axe.run(reference.container, {
      rules: { "color-contrast": { enabled: false } },
    });
    expect(referenceResults.violations).toEqual([]);
  });
});
