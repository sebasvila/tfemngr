import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { jsonResponse, route } from "../../test/http";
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
