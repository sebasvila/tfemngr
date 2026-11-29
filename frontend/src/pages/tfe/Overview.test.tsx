import { fireEvent, screen, within } from "@testing-library/react";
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
    abstract: "A topic about reliable systems.",
    owner_name: "Terry Teacher",
    owner_short_name: "T. Teacher",
    modality: "A" as const,
    main_area: { id: "area-1", code: "CS", name: "Computer Science" },
    secondary_area: null,
    degree_codes: ["GINF"],
    coadvisor: {
      teacher_id: "teacher-2",
      external_person_id: null,
      display_name: "Co Teacher",
      short_name: "C. Teacher",
      organisation: null,
      email: "co.teacher@example.com",
    },
    external_advisor: null,
    confidentiality_status: null,
    embargo_months: null,
  },
  {
    id: "topic-2",
    title: "Secure telemetry",
    abstract: "A topic about secure telemetry.",
    owner_name: "Marta Puig",
    owner_short_name: "M. Puig",
    modality: "A" as const,
    main_area: { id: "area-1", code: "CS", name: "Computer Science" },
    secondary_area: null,
    degree_codes: ["GTIC"],
    coadvisor: null,
    external_advisor: null,
    confidentiality_status: "APPROVED" as const,
    embargo_months: 24,
  },
];

const theses = [
  {
    id: "thesis-1",
    title: "Reliable systems",
    owner_name: "Terry Teacher",
    owner_short_name: "T. Teacher",
    student_name: "Ada Student",
    student_short_name: "A. Student",
    student_email: "ada@example.com",
    degree_codes: ["GINF"],
    primary_degree_code: "GINF",
    status: "PENDING_REGISTRAR_INSCRIPTION" as const,
    visible_state: "AWAITING_INSCRIPTION" as const,
    progress_visible: true,
    call_kind: "ORDINARY" as const,
    term_code: "T1",
    term_name: "First term",
    academic_year_code: "2026-2027",
    modality: "A" as const,
    supervisors: [
      {
        role: "ADVISOR" as const,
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

  it("denies the overview to a plain teacher", async () => {
    installFetchMock(appRoutes(sessionFor(["TEACHER"])));

    renderRoute("/overview");

    expect(
      await screen.findByRole("heading", { name: "Not available for this account" }),
    ).toBeInTheDocument();
  });

  it("shows the overview to a degree coordinator and opens the offer drawer", async () => {
    installFetchMock(
      appRoutes(sessionFor(["TEACHER", "DEGREE_COORDINATOR"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
        listRoute("/api/v1/tfe-overview/theses", theses),
      ]),
    );

    renderRoute("/overview");

    expect(
      await screen.findByRole("heading", { level: 1, name: "TFE overview" }),
    ).toBeInTheDocument();
    const topicsTab = await screen.findByRole("tab", {
      name: /Open topics/,
    });
    expect(await within(topicsTab).findByText("2")).toBeInTheDocument();
    const thesesTab = await screen.findByRole("tab", { name: /Theses/ });
    expect(await within(thesesTab).findByText("1")).toBeInTheDocument();
    const table = await screen.findByRole("table");
    expect(within(table).getByText("Reliable systems")).toBeInTheDocument();
    expect(within(table).getByText("T. Teacher")).toBeInTheDocument();
    expect(within(table).getByText("M. Puig")).toBeInTheDocument();
    expect(within(table).getByText("GINF")).toBeInTheDocument();
    expect(within(table).getByText("Confidential (24m)")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Reliable systems" }),
    ).not.toBeInTheDocument();

    fireEvent.click(
      screen.getByRole("button", {
        name: "Open the offer description for Reliable systems",
      }),
    );
    const offer = await screen.findByRole("dialog", {
      name: "Reliable systems",
    });
    expect(within(offer).getByText("A topic about reliable systems.")).toBeInTheDocument();
    expect(
      within(offer).getByText("Main knowledge area: Computer Science"),
    ).toBeInTheDocument();
    expect(within(offer).getByText("Co-advisor: Co Teacher")).toBeInTheDocument();
    expect(offer.parentElement).toHaveClass("is-right");
  });

  it("filters open topics by title, degree, and confidentiality", async () => {
    installFetchMock(
      appRoutes(sessionFor(["TEACHER", "DEGREE_COORDINATOR"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
        listRoute("/api/v1/tfe-overview/theses", []),
      ]),
    );

    renderRoute("/overview");

    expect(await screen.findByText("Secure telemetry")).toBeInTheDocument();

    const search = screen.getByRole("searchbox");
    fireEvent.change(search, { target: { value: "reliable" } });
    expect(screen.getByText("Reliable systems")).toBeInTheDocument();
    expect(screen.queryByText("Secure telemetry")).not.toBeInTheDocument();

    fireEvent.change(search, { target: { value: "" } });
    fireEvent.change(screen.getByLabelText("Degree"), {
      target: { value: "GTIC" },
    });
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.getByText("Secure telemetry")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Degree"), {
      target: { value: "" },
    });
    fireEvent.change(screen.getByLabelText("Confidentiality"), {
      target: { value: "APPROVED" },
    });
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.getByText("Secure telemetry")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Confidentiality"), {
      target: { value: "NOT_CONFIDENTIAL" },
    });
    expect(screen.getByText("Reliable systems")).toBeInTheDocument();
    expect(screen.queryByText("Secure telemetry")).not.toBeInTheDocument();
  });

  it("filters theses by visible state", async () => {
    const thesisRows = [
      theses[0],
      {
        ...theses[0],
        id: "thesis-2",
        title: "Secure telemetry",
        student_name: "Bea Student",
        student_short_name: "B. Student",
        student_email: "bea@example.com",
        degree_codes: ["GTIC"],
        primary_degree_code: "GTIC",
        status: "INSCRIBED" as const,
        visible_state: "UNDER_REVIEW" as const,
        confidentiality_status: "APPROVED" as const,
        embargo_months: 12,
      },
    ];
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
        listRoute("/api/v1/tfe-overview/theses", thesisRows),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(within(table).getByText("Awaiting inscription")).toBeInTheDocument();
    expect(within(table).getByText("Under review")).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Status"), {
      target: { value: "UNDER_REVIEW" },
    });
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.getByText("Secure telemetry")).toBeInTheDocument();
  });

  it("filters theses by call and term", async () => {
    const thesisRows = [
      theses[0],
      {
        ...theses[0],
        id: "thesis-2",
        title: "Secure telemetry",
        call_kind: "ADDITIONAL" as const,
        term_code: "T2",
        term_name: "Second term",
      },
    ];
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
        listRoute("/api/v1/tfe-overview/theses", thesisRows),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(
      within(table).getByText("Ord. (T1)", {
        selector: "td.overview-call-cell",
      }),
    ).toBeInTheDocument();
    expect(
      within(table).getByText("Add. (T2)", {
        selector: "td.overview-call-cell",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("option", {
        name: "Ord. · T1 · 2026-2027",
      }),
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Call and term"), {
      target: { value: "ADDITIONAL|2026-2027|T2" },
    });
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.getByText("Secure telemetry")).toBeInTheDocument();
  });

  it("shows the thesis tab with owner, student degree, and detail link", async () => {
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
        listRoute("/api/v1/tfe-overview/theses", theses),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));

    const table = await screen.findByRole("table");
    expect(within(table).getByText("A. Student (GINF)")).toBeInTheDocument();
    expect(within(table).getByText("T. Teacher")).toBeInTheDocument();
    expect(within(table).getByText("Call")).toBeInTheDocument();
    expect(
      within(table).getByText("Ord. (T1)", {
        selector: "td.overview-call-cell",
      }),
    ).toBeInTheDocument();
    expect(
      within(table).getByText("Awaiting inscription"),
    ).toBeInTheDocument();
    expect(
      within(table).getByRole("link", {
        name: "Open the thesis description for Reliable systems",
      }),
    ).toHaveAttribute("href", "/theses/thesis-1?from=overview");
  });

  it("shows the overview to a staff profile", async () => {
    installFetchMock(
      appRoutes(sessionFor(["CLERK_PLAIN"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
        listRoute("/api/v1/tfe-overview/theses", theses),
      ]),
    );

    renderRoute("/overview");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(
      await screen.findByRole("tab", { name: /Theses/ }),
    ).toBeInTheDocument();
  });
});
