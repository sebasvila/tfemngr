import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import * as axe from "axe-core";
import { createMemoryRouter, type RouteObject } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "./App";
import { routes } from "./app/routes";
import type { Role } from "./auth/session";
import { catalan, english } from "./i18n/resources";
import { makeSession, makeUser } from "./test/fixtures";
import { createFetchMock, jsonResponse, requestOf, route } from "./test/http";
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

function installShellFetch(session: unknown | null) {
  const emptyList = () =>
    jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
  return createFetchMock([
    route("GET", "/api/v1/auth/session", () =>
      session ? jsonResponse(session) : jsonResponse({}, 401),
    ),
    route("GET", "/health/ready", () => jsonResponse(readiness)),
    route("GET", "/api/v1/system/info", () => jsonResponse(systemInfo)),
    route("GET", "/api/v1/topic-requests", emptyList),
    route("GET", "/api/v1/topics", emptyList),
    route("GET", "/api/v1/confidentiality-requests", emptyList),
    route("GET", "/api/v1/registrar/tasks", emptyList),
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
    ["SUPERUSER", ["Directory", "Reference data", "Outbox"]],
  ] as const)(
    "renders the %s home and navigation",
    async (role, allowedLinks) => {
      vi.stubGlobal("fetch", installShellFetch(sessionFor(role)));
      renderRoute("/");

      expect(await screen.findByRole("heading", { name: "Home" })).toBeInTheDocument();
      const nav = screen.getByRole("navigation", { name: "Primary" });
      const allAdminLinks = ["Directory", "Reference data", "Outbox"];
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

  it.each([
    ["TEACHER", true],
    ["VICEDEAN", true],
    ["CLERK_PLAIN", true],
    ["CLERK_ADMIN", true],
    ["SUPERUSER", true],
    ["STUDENT", false],
    ["DEGREE_COORDINATOR", false],
  ] as const)(
    "groups the overview and account links for %s",
    async (role, seesOverview) => {
      vi.stubGlobal("fetch", installShellFetch(sessionFor(role)));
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
    ["TEACHER", "/requests", "Request inbox"],
    ["STUDENT", "/requests", "My requests"],
    ["STUDENT", "/topics", "Topics catalogue"],
    ["TEACHER", "/topics", "My topics"],
    ["TEACHER", "/theses-in-progress", "My theses"],
    ["TEACHER", "/overview", "TFE overview"],
    ["TEACHER", "/account", "Account"],
    ["TEACHER", "/account/password", "Password"],
  ] as const)("titles %s %s from the rail label", async (role, path, title) => {
    vi.stubGlobal("fetch", installShellFetch(sessionFor(role)));
    renderRoute(path);

    expect(await screen.findByRole("heading", { level: 1, name: title })).toBeInTheDocument();
    expect(document.title).toBe(`${title} · OficinaTFE`);
  });

  it("shows the confidentiality queue to every authorized oversight role", async () => {
    for (const role of ["VICEDEAN", "SUPERUSER"] as const) {
      vi.stubGlobal("fetch", installShellFetch(sessionFor(role)));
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
    vi.stubGlobal("fetch", installShellFetch(dual));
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
    vi.stubGlobal("fetch", installShellFetch(sessionFor("TEACHER")));
    const teacher = renderRoute("/");
    await screen.findByRole("heading", { name: "Home" });
    expect(document.querySelector(".app-shell")).not.toHaveClass("is-compact");
    teacher.unmount();

    vi.stubGlobal("fetch", installShellFetch(sessionFor("VICEDEAN")));
    const viceDean = renderRoute("/");
    await screen.findByRole("heading", { name: "Home" });
    expect(document.querySelector(".app-shell")).not.toHaveClass("is-compact");
    viceDean.unmount();

    vi.stubGlobal("fetch", installShellFetch(sessionFor("STUDENT")));
    renderRoute("/");
    await screen.findByRole("heading", { name: "Home" });
    expect(document.querySelector(".app-shell")).toHaveClass("is-compact");
  });

  it("titles an unknown address and keeps a single h1", async () => {
    vi.stubGlobal("fetch", installShellFetch(sessionFor("STUDENT")));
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
    vi.stubGlobal("fetch", installShellFetch(null));
    renderRoute("/login");

    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Sign in" })).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Sign in" })).not.toBeInTheDocument();
  });

  it("keeps operator-only bootstrap copy off the sign-in page", async () => {
    vi.stubGlobal("fetch", installShellFetch(null));
    renderRoute("/login");

    expect(await screen.findByText(/authenticator app/)).toBeInTheDocument();
    expect(screen.queryByText("First deployment?")).not.toBeInTheDocument();
    expect(screen.queryByText(/TOTP/)).not.toBeInTheDocument();
  });

  it("moves focus into the mobile menu and returns it on Escape", async () => {
    vi.stubGlobal("fetch", installShellFetch(sessionFor("TEACHER")));
    renderRoute("/");

    await screen.findByRole("heading", { name: "Home" });
    const menu = screen.getByRole("button", { name: "Menu" });
    fireEvent.click(menu);
    expect(menu).toHaveAttribute("aria-expanded", "true");

    const close = screen.getByRole("button", { name: "Close menu" });
    expect(close).toHaveFocus();

    fireEvent.keyDown(close, { key: "Escape" });
    expect(menu).toHaveAttribute("aria-expanded", "false");
    expect(menu).toHaveFocus();
  });

  it("keeps runtime status off the home page and exposes it to superusers", async () => {
    vi.stubGlobal("fetch", installShellFetch(sessionFor("SUPERUSER")));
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
    vi.stubGlobal("fetch", installShellFetch(sessionFor("STUDENT")));
    const forbidden = renderRoute("/admin/users");
    expect(
      await screen.findByRole("heading", { name: "Not available for this account" }),
    ).toBeInTheDocument();
    forbidden.unmount();

    vi.stubGlobal("fetch", installShellFetch(null));
    renderRoute("/missing-page");
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
  });

  it("keeps the rail when a page render or chunk load fails", async () => {
    vi.stubGlobal("fetch", installShellFetch(sessionFor("TEACHER")));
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
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") {
        return jsonResponse(sessionFor("CLERK_PLAIN"));
      }
      if (path === "/api/v1/academic-years") {
        return jsonResponse({
          items: [
            {
              id: "year-1",
              code: "2026-2027",
              name: "Academic year 2026-2027",
              starts_on: "2026-09-01",
              ends_on: "2027-08-31",
              status: "ACTIVE",
              version: 1,
              created_at: "2026-10-26T14:00:00Z",
              updated_at: "2026-10-26T14:00:00Z",
            },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }
      if (path === "/api/v1/terms") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (path === "/health/ready") {
        return jsonResponse(readiness);
      }
      if (path === "/api/v1/system/info") {
        return jsonResponse(systemInfo);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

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
    vi.stubGlobal("fetch", installShellFetch(sessionFor("SUPERUSER", "ca")));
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
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") {
        return jsonResponse(sessionFor("SUPERUSER", "en"));
      }
      if (path === "/api/v1/auth/preferences") {
        patchBody = await request.clone().json();
        return jsonResponse(sessionFor("SUPERUSER", "ca"));
      }
      if (path === "/health/ready") {
        return jsonResponse(readiness);
      }
      if (path === "/api/v1/system/info") {
        return jsonResponse(systemInfo);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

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
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") {
        return jsonResponse(sessionFor("SUPERUSER", "en"));
      }
      if (path === "/api/v1/auth/preferences") {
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
      }
      if (
        path === "/api/v1/topic-requests" ||
        path === "/api/v1/topics" ||
        path === "/api/v1/confidentiality-requests" ||
        path === "/api/v1/registrar/tasks"
      ) {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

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
    vi.stubGlobal("fetch", fetchMock);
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
    vi.stubGlobal("fetch", installShellFetch(null));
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
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") {
        return jsonResponse({}, 401);
      }
      if (path === "/api/v1/auth/login") {
        loginBody = await request.clone().json();
        return jsonResponse(sessionFor("SUPERUSER"));
      }
      if (path === "/health/ready") {
        return jsonResponse(readiness);
      }
      if (path === "/api/v1/system/info") {
        return jsonResponse(systemInfo);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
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
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") {
        return jsonResponse(sessionFor("SUPERUSER"));
      }
      if (path === "/api/v1/academic-years") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/terms") {
        return jsonResponse({ items: [], total: 0, limit: 100, offset: 0 });
      }
      if (path === "/api/v1/degrees" && request.method === "GET") {
        return jsonResponse({ items: [], total: 0, limit: 25, offset: 0 });
      }
      if (path === "/api/v1/degrees" && request.method === "POST") {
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
      }
      if (path === "/health/ready") {
        return jsonResponse(readiness);
      }
      if (path === "/api/v1/system/info") {
        return jsonResponse(systemInfo);
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);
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
    expect(document.activeElement).toBe(screen.getByLabelText("Name"));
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
    vi.stubGlobal("fetch", installShellFetch(null));
    const login = renderRoute("/login");
    expect(await screen.findByRole("heading", { name: "Sign in" })).toBeInTheDocument();
    const loginResults = await axe.run(login.container, {
      rules: { "color-contrast": { enabled: false } },
    });
    expect(loginResults.violations).toEqual([]);
    login.unmount();

    vi.stubGlobal("fetch", installShellFetch(sessionFor("SUPERUSER")));
    const reference = renderRoute("/admin/reference");
    expect(await screen.findByRole("heading", { name: "Reference data" })).toBeInTheDocument();
    const referenceResults = await axe.run(reference.container, {
      rules: { "color-contrast": { enabled: false } },
    });
    expect(referenceResults.violations).toEqual([]);
  });
});
