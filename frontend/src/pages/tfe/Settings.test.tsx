import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { jsonResponse, route } from "../../test/http";
import { makeSession, makeUser } from "../../test/fixtures";
import { installTfe, renderTfe, session, student } from "./testSupport";

describe("TFE settings", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("updates the defended-thesis retention as a superuser", async () => {
    const adminSession = makeSession(
      makeUser({
        id: "user-admin",
        person_id: "person-admin",
        login_id: "admin",
        display_name: "Admin User",
        email: "admin@example.com",
        roles: ["SUPERUSER"],
        role_grants: [],
      }),
    );
    let retentionBody: unknown = null;
    installTfe(adminSession, [
      route("GET", "/api/v1/admin/settings/topic-inactivity", () =>
        jsonResponse({ terms: 2, version: 1, updated_at: null }),
      ),
      route("GET", "/api/v1/admin/settings/defended-retention", () =>
        jsonResponse({ days: 30, version: 1, updated_at: null }),
      ),
      route("GET", "/api/v1/admin/settings/email-signature", () =>
        jsonResponse({
          ca: "",
          en: "",
          max_length: 200,
          version: 1,
          updated_at: null,
        }),
      ),
      route("PUT", "/api/v1/admin/settings/defended-retention", async (request) => {
        retentionBody = await request.clone().json();
        return jsonResponse({ days: 45, version: 1, updated_at: null });
      }),
    ]);
    renderTfe("/admin/settings");

    const input = await screen.findByLabelText(/Retention \(days\)/);
    fireEvent.change(input, { target: { value: "45" } });
    const form = input.closest("form");
    expect(form).not.toBeNull();
    fireEvent.click(within(form as HTMLElement).getByRole("button", {
        name: "Save changes",
      }));

    await waitFor(() =>
      expect(retentionBody).toEqual({ days: 45, version: 1 }),
    );
    expect(
      await screen.findByText("Defended-thesis retention updated."),
    ).toBeInTheDocument();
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
    installTfe(clerkSession, [
      route("GET", "/api/v1/admin/settings/topic-inactivity", () =>
        jsonResponse({
          terms: 4,
          version: 1,
          updated_at: "2026-11-04T09:00:00Z",
        }),
      ),
      route("GET", "/api/v1/admin/settings/defended-retention", () =>
        jsonResponse({
          days: 30,
          version: 1,
          updated_at: null,
        }),
      ),
      route("GET", "/api/v1/admin/settings/email-signature", () =>
        jsonResponse({
          ca: "Oficina TFE\nUniversitat",
          en: "TFE Office\nUniversity",
          max_length: 200,
          version: 1,
          updated_at: "2026-11-04T09:00:00Z",
        }),
      ),
    ]);
    renderTfe("/admin/settings");

    expect(await screen.findByText(/Oficina TFE/)).toBeInTheDocument();
    expect(screen.getByText("30 days")).toBeInTheDocument();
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
