import { screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { jsonResponse, route } from "../../test/http";
import { installTfe, renderTfe, teacherSession } from "./testSupport";

describe("teacher theses in progress", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("lists the teacher's own theses in progress", async () => {
    let requestedScope: string | null = null;
    installTfe(teacherSession, [
      route("GET", "/api/v1/tfe-overview/theses", (request) => {
        requestedScope = new URL(request.url).searchParams.get("scope");
        return jsonResponse({
          items: [
            {
              id: "thesis-1",
              title: "Reliable systems",
              owner_name: "Terry Teacher",
              owner_short_name: "T. Teacher",
              student_name: "Ada Student",
              student_short_name: "A. Student",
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
              owner_name: "Terry Teacher",
              owner_short_name: "T. Teacher",
              student_name: "Cesc Student",
              student_short_name: "C. Student",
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
      }),
    ]);
    renderTfe("/theses-in-progress");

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
    const inscribedGroup = screen
      .getByRole("heading", { level: 3, name: "Inscribed" })
      .closest("tr");
    expect(inscribedGroup).not.toBeNull();
    expect(within(inscribedGroup as HTMLElement).getByText("1")).toHaveClass(
      "count-chip",
    );
    expect(requestedScope).toBe("MINE");
  });
});
