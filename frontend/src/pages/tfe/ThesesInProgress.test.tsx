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

  it("shows active theses grouped by the visible state", async () => {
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
              visible_state: "ENROLMENT_PENDING",
              progress_visible: true,
              call_kind: "ORDINARY",
              committee: { status: "ACTIVE", member_count: 3 },
              defence: {
                id: "appointment-1",
                state: "CONFIRMED",
                slot_date: "2026-12-02",
                start_time: "09:00:00",
                end_time: "10:00:00",
                room_code: "AULA-1",
                room_name: "Aula 1",
                call_code: "T1-ORD",
                call_name: "Ordinary call",
                confirmed_at: "2026-11-06T10:00:00Z",
              },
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
              visible_state: "STUDENT_AGREEMENT_PENDING",
              progress_visible: true,
              committee: null,
              defence: null,
              modality: "A",
              supervisors: [],
              registrar_reference: null,
              registrar_confirmed_at: null,
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-05T10:00:00Z",
            },
            {
              id: "thesis-3",
              title: "Cancelled thesis",
              owner_name: "Terry Teacher",
              owner_short_name: "T. Teacher",
              student_name: "Nina Student",
              student_short_name: "N. Student",
              student_email: "nina@example.com",
              degree_codes: ["GINF"],
              status: "CANCELLED",
              visible_state: "CLOSED",
              progress_visible: false,
              committee: null,
              defence: null,
              modality: "A",
              supervisors: [],
              registrar_reference: null,
              registrar_confirmed_at: null,
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-04T10:00:00Z",
            },
            {
              id: "thesis-4",
              title: "Past defended thesis",
              owner_name: "Terry Teacher",
              owner_short_name: "T. Teacher",
              student_name: "Pau Student",
              student_short_name: "P. Student",
              student_email: "pau@example.com",
              degree_codes: ["GINF"],
              status: "INSCRIBED",
              visible_state: "DEFENDED",
              progress_visible: false,
              committee: null,
              defence: null,
              modality: "A",
              supervisors: [],
              registrar_reference: null,
              registrar_confirmed_at: null,
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-03T10:00:00Z",
            },
            {
              id: "thesis-5",
              title: "Reviewing thesis",
              owner_name: "Terry Teacher",
              owner_short_name: "T. Teacher",
              student_name: "Rita Student",
              student_short_name: "R. Student",
              student_email: "rita@example.com",
              degree_codes: ["GINF"],
              status: "INSCRIBED",
              visible_state: "UNDER_REVIEW",
              progress_visible: true,
              committee: null,
              defence: null,
              modality: "A",
              supervisors: [],
              registrar_reference: null,
              registrar_confirmed_at: null,
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-02T10:00:00Z",
            },
          ],
          total: 5,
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
      await screen.findByRole("heading", { level: 2, name: "Theses by progress" }),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "My theses",
      }),
    ).toHaveAttribute("href", "/theses-in-progress");
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText("Embedded systems")).toBeInTheDocument();
    expect(screen.getByText("Reviewing thesis")).toBeInTheDocument();
    expect(screen.queryByText("Cancelled thesis")).not.toBeInTheDocument();
    expect(screen.queryByText("Past defended thesis")).not.toBeInTheDocument();
    expect(screen.getByText("student@example.com")).toBeInTheDocument();
    expect(document.querySelectorAll("table.data-table")).toHaveLength(1);

    expect(
      screen.getByRole("heading", { level: 3, name: "Agreement and inscription" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 3, name: "Enrolment and submission" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 3, name: "Under review" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Student agreement pending")).toBeInTheDocument();
    expect(screen.getByText("Enrolment pending")).toBeInTheDocument();
    expect(screen.getByText("Call: Ordinary")).toBeInTheDocument();
    expect(screen.getAllByText("Under review").length).toBeGreaterThan(1);
    expect(screen.getByText("Appointed")).toBeInTheDocument();
    expect(screen.getByText("3 members")).toBeInTheDocument();
    expect(screen.getByText("Confirmed")).toBeInTheDocument();
    expect(screen.getByText("2 Dec 2026")).toBeInTheDocument();
    expect(screen.getByText("09:00 – 10:00 · Aula 1")).toBeInTheDocument();

    const enrolmentGroup = screen
      .getByRole("heading", { level: 3, name: "Enrolment and submission" })
      .closest("tr");
    expect(enrolmentGroup).not.toBeNull();
    expect(within(enrolmentGroup as HTMLElement).getByText("1")).toHaveClass(
      "count-chip",
    );
    expect(
      screen.getAllByRole("link", { name: /^Open thesis for / }),
    ).toHaveLength(3);
    expect(
      screen.getByRole("link", {
        name: "Open thesis for Reliable systems",
      }),
    ).toHaveAttribute("href", "/theses/thesis-1");
    expect(screen.getByText("3 active theses")).toBeInTheDocument();
    expect(requestedScope).toBe("MINE");
  });
});
