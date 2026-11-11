import { fireEvent, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { Role } from "../../auth/session";
import { appRoutes, listRoute } from "../../test/api";
import { makeSession, makeUser } from "../../test/fixtures";
import { installFetchMock } from "../../test/http";
import { renderRoute } from "../../test/renderRoute";

function sessionFor(roles: Role[]) {
  return makeSession(
    makeUser({
      id: "user-overview",
      person_id: "person-overview",
      login_id: "overview",
      first_name: "Terry",
      last_name: "Teacher",
      display_name: "Terry Teacher",
      email: "terry.teacher@example.com",
      roles,
    }),
  );
}

const topics = [
  {
    id: "topic-1",
    title: "Reliable systems",
    owner_name: "Terry Teacher",
    modality: "A",
    main_area_name: "Computer Science",
    status: "ASSIGNED",
    degree_codes: ["GINF"],
    assigned_student_name: "Ada Student",
    thesis_id: "thesis-1",
    thesis_status: "PENDING_REGISTRAR_INSCRIPTION",
    confidentiality_status: null,
    embargo_months: null,
    updated_at: "2026-11-05T10:00:00Z",
  },
  {
    id: "topic-2",
    title: "Secure telemetry",
    owner_name: "Marta Puig",
    modality: "A",
    main_area_name: "Computer Science",
    status: "OPEN",
    degree_codes: ["GTIC"],
    assigned_student_name: null,
    thesis_id: null,
    thesis_status: null,
    confidentiality_status: "APPROVED",
    embargo_months: 24,
    updated_at: "2026-11-04T10:00:00Z",
  },
];

const theses = [
  {
    id: "thesis-1",
    title: "Reliable systems",
    student_name: "Ada Student",
    degree_codes: ["GINF"],
    status: "PENDING_REGISTRAR_INSCRIPTION",
    supervisors: [
      {
        role: "ADVISOR",
        display_name: "Terry Teacher",
        organisation: null,
      },
    ],
    registrar_reference: null,
    registrar_confirmed_at: null,
    confidentiality_status: null,
    embargo_months: null,
    updated_at: "2026-11-05T10:00:00Z",
  },
];

describe("TFE overview", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows the read-only topic overview to a plain teacher without contact emails", async () => {
    installFetchMock(
      appRoutes(sessionFor(["TEACHER"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
      ]),
    );

    renderRoute("/overview");

    expect(
      await screen.findByRole("heading", { level: 1, name: "TFE overview" }),
    ).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: "Theses" })).not.toBeInTheDocument();
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText("Ada Student")).toBeInTheDocument();
    expect(screen.getByText("Awaiting Registrar's Office")).toBeInTheDocument();
    expect(screen.getByText("Confidential")).toBeInTheDocument();
    expect(screen.getByText("Embargo: 24 months")).toBeInTheDocument();
    expect(document.querySelector('a[href^="mailto:"]')).toBeNull();
  });

  it("shows the thesis overview tab to the vice-dean", async () => {
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
        listRoute("/api/v1/tfe-overview/theses", theses),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: "Theses" }));

    expect(await screen.findByText("Ada Student")).toBeInTheDocument();
    expect(screen.getByText("Advisor: Terry Teacher")).toBeInTheDocument();
    expect(screen.getByText("Pending")).toBeInTheDocument();
  });

  it("denies the overview to students", async () => {
    installFetchMock(appRoutes(sessionFor(["STUDENT"])));

    renderRoute("/overview");

    expect(
      await screen.findByRole("heading", { name: "Not available for this account" }),
    ).toBeInTheDocument();
  });
});
