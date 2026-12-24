import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { Role } from "../../auth/session";
import { appRoutes, listRoute } from "../../test/api";
import { makeSession, makeUser } from "../../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../../test/http";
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


type TopicRow = {
  title: string;
  owner_name: string;
  degree_codes: string[];
  confidentiality_status: string | null;
};

type ThesisRow = {
  title: string;
  owner_name: string;
  student_name: string;
  primary_degree_code: string | null;
  confidentiality_status: string | null;
  visible_state: string;
  call_kind?: string | null;
  term_code?: string;
  term_name?: string;
  academic_year_code?: string;
  exceptional_approval_version_id?: string | null;
  dossier_attempt_id?: string | null;
  access_log_version_id?: string | null;
};

function filteredTopicsRoute(rows: TopicRow[]) {
  const degrees = Array.from(
    new Set(rows.flatMap((row) => row.degree_codes)),
  ).sort();
  return route("GET", "/api/v1/tfe-overview/topics", (request) => {
    const params = new URL(request.url).searchParams;
    const search = (params.get("search") ?? "").toLocaleLowerCase();
    const degree = params.get("degree_code") ?? "";
    const confidentiality = params.get("confidentiality") ?? "";
    const items = rows.filter((row) => {
      if (
        search &&
        !row.title.toLocaleLowerCase().includes(search) &&
        !row.owner_name.toLocaleLowerCase().includes(search)
      ) {
        return false;
      }
      if (degree && !row.degree_codes.includes(degree)) return false;
      if (confidentiality === "NOT_CONFIDENTIAL") {
        if (row.confidentiality_status) return false;
      } else if (
        confidentiality &&
        row.confidentiality_status !== confidentiality
      ) {
        return false;
      }
      return true;
    });
    return jsonResponse({
      items,
      total: items.length,
      limit: 50,
      offset: 0,
      degrees,
    });
  });
}

function filteredThesesRoute(rows: ThesisRow[]) {
  const degrees = Array.from(
    new Set(
      rows
        .map((row) => row.primary_degree_code)
        .filter((value): value is string => Boolean(value)),
    ),
  ).sort();
  const calls = new Map<
    string,
    {
      call_kind: string;
      term_code: string;
      term_name: string;
      academic_year_code: string;
    }
  >();
  for (const row of rows) {
    if (!row.call_kind) continue;
    const key = [row.call_kind, row.academic_year_code ?? "", row.term_code ?? ""].join("|");
    if (!calls.has(key)) {
      calls.set(key, {
        call_kind: row.call_kind,
        term_code: row.term_code ?? "",
        term_name: row.term_name ?? "",
        academic_year_code: row.academic_year_code ?? "",
      });
    }
  }
  return route("GET", "/api/v1/tfe-overview/theses", (request) => {
    const params = new URL(request.url).searchParams;
    const search = (params.get("search") ?? "").toLocaleLowerCase();
    const degree = params.get("degree_code") ?? "";
    const confidentiality = params.get("confidentiality") ?? "";
    const callKind = params.get("call_kind") ?? "";
    const academicYear = params.get("academic_year_code") ?? "";
    const term = params.get("term_code") ?? "";
    const noCall = params.get("no_call") === "true";
    const visibleState = params.get("visible_state") ?? "";
    const items = rows.filter((row) => {
      if (
        search &&
        !row.title.toLocaleLowerCase().includes(search) &&
        !row.owner_name.toLocaleLowerCase().includes(search) &&
        !row.student_name.toLocaleLowerCase().includes(search)
      ) {
        return false;
      }
      if (degree && row.primary_degree_code !== degree) return false;
      if (confidentiality === "NOT_CONFIDENTIAL") {
        if (row.confidentiality_status) return false;
      } else if (
        confidentiality &&
        row.confidentiality_status !== confidentiality
      ) {
        return false;
      }
      if (noCall && row.call_kind) return false;
      if (callKind && row.call_kind !== callKind) return false;
      if (academicYear && row.academic_year_code !== academicYear) return false;
      if (term && row.term_code !== term) return false;
      if (visibleState && row.visible_state !== visibleState) return false;
      return true;
    });
    return jsonResponse({
      items,
      total: items.length,
      limit: 50,
      offset: 0,
      degrees,
      calls: Array.from(calls.values()),
      has_no_call: rows.some((row) => !row.call_kind),
    });
  });
}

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
    expect(topicsTab).toHaveAttribute("aria-selected", "true");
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
        name: "Open offer details for Reliable systems",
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

  it("initializes the overview tab from the URL and updates it when switching", async () => {
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
        listRoute("/api/v1/tfe-overview/theses", theses),
      ]),
    );

    const { router } = renderRoute("/overview?tab=theses");

    expect(
      await screen.findByRole("tab", { name: /Theses/ }),
    ).toHaveAttribute("aria-selected", "true");
    expect(await screen.findByText("A. Student (GINF)")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: /Open topics/ }));
    expect(router.state.location.search).toBe("");
    expect(
      screen.getByRole("tab", { name: /Open topics/ }),
    ).toHaveAttribute("aria-selected", "true");

    fireEvent.click(screen.getByRole("tab", { name: /Theses/ }));
    expect(router.state.location.search).toBe("?tab=theses");
    expect(await screen.findByText("A. Student (GINF)")).toBeInTheDocument();
  });

  it("falls back to the open topics tab for an unknown tab value", async () => {
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        listRoute("/api/v1/tfe-overview/topics", topics),
        listRoute("/api/v1/tfe-overview/theses", theses),
      ]),
    );

    renderRoute("/overview?tab=unknown");

    expect(
      await screen.findByRole("tab", { name: /Open topics/ }),
    ).toHaveAttribute("aria-selected", "true");
    expect(
      screen.getByRole("tab", { name: /Theses/ }),
    ).toHaveAttribute("aria-selected", "false");
    expect(await screen.findByText("Secure telemetry")).toBeInTheDocument();
  });

  it("filters open topics by title, degree, and confidentiality", async () => {
    installFetchMock(
      appRoutes(sessionFor(["TEACHER", "DEGREE_COORDINATOR"]), [
        filteredTopicsRoute(topics),
        filteredThesesRoute([]),
      ]),
    );

    renderRoute("/overview");

    expect(await screen.findByText("Secure telemetry")).toBeInTheDocument();

    const search = screen.getByRole("searchbox");
    fireEvent.change(search, { target: { value: "reliable" } });
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryByText("Secure telemetry")).not.toBeInTheDocument(),
    );

    fireEvent.change(search, { target: { value: "" } });
    fireEvent.change(screen.getByLabelText("Degree"), {
      target: { value: "GTIC" },
    });
    expect(await screen.findByText("Secure telemetry")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument(),
    );

    fireEvent.change(screen.getByLabelText("Degree"), {
      target: { value: "" },
    });
    fireEvent.change(screen.getByLabelText("Confidentiality"), {
      target: { value: "APPROVED" },
    });
    expect(await screen.findByText("Secure telemetry")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument(),
    );

    fireEvent.change(screen.getByLabelText("Confidentiality"), {
      target: { value: "NOT_CONFIDENTIAL" },
    });
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryByText("Secure telemetry")).not.toBeInTheDocument(),
    );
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
        filteredTopicsRoute(topics),
        filteredThesesRoute(thesisRows),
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
    expect(await screen.findByText("Secure telemetry")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument(),
    );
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
        filteredTopicsRoute(topics),
        filteredThesesRoute(thesisRows),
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
    expect(await screen.findByText("Secure telemetry")).toBeInTheDocument();
    await waitFor(() =>
      expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument(),
    );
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
        name: "Open thesis for Reliable systems",
      }),
    ).toHaveAttribute("href", "/theses/thesis-1?from=overview&tab=theses");
    expect(
      within(table).queryByRole("link", { name: /Exceptional approval/ }),
    ).not.toBeInTheDocument();
    expect(table).not.toHaveClass("has-exceptional-actions");
    expect(
      within(table).queryByRole("link", { name: /^Open dossier for/ }),
    ).not.toBeInTheDocument();
  });

  it("shows the direct dossier and access-log row actions with overview context", async () => {
    const eligibleThesis = {
      ...theses[0],
      title: "Reliable systems",
      status: "INSCRIBED" as const,
      visible_state: "APPROVED_FOR_DEFENCE" as const,
      exceptional_approval_version_id: "version-2",
      dossier_attempt_id: "attempt-1",
      access_log_version_id: "version-2",
    };
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        filteredTopicsRoute(topics),
        filteredThesesRoute([eligibleThesis]),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(table).toHaveClass("has-exceptional-actions");
    expect(table).toHaveClass("has-extra-actions");
    expect(table).toHaveClass("has-many-actions");
    expect(table).toHaveClass("has-four-actions");
    const dossierLink = within(table).getByRole("link", {
      name: "Open dossier for Reliable systems",
    });
    expect(dossierLink).toHaveAttribute(
      "href",
      "/my-defence/dossier/attempt-1?from=overview&tab=theses",
    );
    expect(dossierLink).toHaveAttribute("title", "Open dossier");
    expect(
      dossierLink.querySelector('svg[data-icon="dossier"]'),
    ).not.toBeNull();
    const accessLogLink = within(table).getByRole("link", {
      name: "Open access log for Reliable systems",
    });
    expect(accessLogLink).toHaveAttribute(
      "href",
      "/submission-versions/version-2/access-log?from=overview&tab=theses",
    );
    expect(accessLogLink).toHaveAttribute("title", "Open access log");
    expect(
      accessLogLink.querySelector('svg[data-icon="accessLog"]'),
    ).not.toBeNull();
    const exceptionalLink = within(table).getByRole("link", {
      name: "Open exceptional approval for Reliable systems",
    });
    expect(exceptionalLink).toHaveAttribute(
      "title",
      "Open exceptional approval",
    );
    expect(
      exceptionalLink.querySelector(
        'svg[data-icon="exceptionalApproval"]',
      ),
    ).not.toBeNull();
    const thesisLink = within(table).getByRole("link", {
      name: "Open thesis for Reliable systems",
    });
    expect(thesisLink).toHaveAttribute(
      "href",
      "/theses/thesis-1?from=overview&tab=theses",
    );
    expect(thesisLink).toHaveAttribute("title", "Open thesis");
    expect(
      thesisLink.querySelector('svg[data-icon="thesis"]'),
    ).not.toBeNull();
  });

  it("shows the access-log row action to authorized overview readers", async () => {
    const submittedThesis = {
      ...theses[0],
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      access_log_version_id: "version-1",
    };
    installFetchMock(
      appRoutes(sessionFor(["CLERK_ADMIN"]), [
        filteredTopicsRoute(topics),
        filteredThesesRoute([submittedThesis]),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(table).toHaveClass("has-extra-actions");
    expect(table).not.toHaveClass("has-many-actions");
    expect(table).not.toHaveClass("has-four-actions");
    expect(
      within(table).getByRole("link", {
        name: "Open access log for Reliable systems",
      }),
    ).toHaveAttribute(
      "href",
      "/submission-versions/version-1/access-log?from=overview&tab=theses",
    );
  });

  it("hides the access-log row action when no active version or role is available", async () => {
    const submittedThesis = {
      ...theses[0],
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      access_log_version_id: "version-1",
    };
    installFetchMock(
      appRoutes(sessionFor(["CLERK_PLAIN"]), [
        filteredTopicsRoute(topics),
        filteredThesesRoute([submittedThesis]),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(
      within(table).queryByRole("link", { name: /^Open access log for/ }),
    ).not.toBeInTheDocument();
    expect(table).not.toHaveClass("has-extra-actions");
  });

  it("hides the access-log row action when the API has no active version target", async () => {
    const submittedThesis = {
      ...theses[0],
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      access_log_version_id: null,
    };
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        filteredTopicsRoute(topics),
        filteredThesesRoute([submittedThesis]),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(
      within(table).queryByRole("link", { name: /^Open access log for/ }),
    ).not.toBeInTheDocument();
    expect(table).not.toHaveClass("has-extra-actions");
  });

  it("shows the dossier row action to an in-scope degree coordinator", async () => {
    const approvedThesis = {
      ...theses[0],
      status: "INSCRIBED" as const,
      visible_state: "APPROVED_FOR_DEFENCE" as const,
      dossier_attempt_id: "attempt-1",
    };
    installFetchMock(
      appRoutes(sessionFor(["DEGREE_COORDINATOR", "TEACHER"]), [
        filteredTopicsRoute(topics),
        filteredThesesRoute([approvedThesis]),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(table).toHaveClass("has-extra-actions");
    expect(table).not.toHaveClass("has-many-actions");
    expect(
      within(table).getByRole("link", {
        name: "Open dossier for Reliable systems",
      }),
    ).toHaveAttribute(
      "href",
      "/my-defence/dossier/attempt-1?from=overview&tab=theses",
    );
  });

  it("hides the dossier row action from roles without dossier oversight", async () => {
    const thesisWithTarget = {
      ...theses[0],
      status: "INSCRIBED" as const,
      visible_state: "APPROVED_FOR_DEFENCE" as const,
      dossier_attempt_id: "attempt-1",
    };
    installFetchMock(
      appRoutes(sessionFor(["CLERK_PLAIN"]), [
        filteredTopicsRoute(topics),
        filteredThesesRoute([thesisWithTarget]),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(
      within(table).queryByRole("link", { name: /^Open dossier for/ }),
    ).not.toBeInTheDocument();
    expect(table).not.toHaveClass("has-extra-actions");
  });

  it("shows the exceptional approval row action to the vice-dean", async () => {
    const eligibleThesis = {
      ...theses[0],
      title: "[HV submission-review] Single-degree thesis",
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      exceptional_approval_version_id: "version-2",
    };
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        filteredTopicsRoute(topics),
        filteredThesesRoute([eligibleThesis]),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(table).toHaveClass("has-exceptional-actions");
    expect(
      within(table).getByRole("link", {
        name: "Open exceptional approval for [HV submission-review] Single-degree thesis",
      }),
    ).toHaveAttribute(
      "href",
      "/submission-versions/version-2/exceptional-approval?from=overview&tab=theses",
    );
    expect(
      within(table).getByRole("link", {
        name: "Open thesis for [HV submission-review] Single-degree thesis",
      }),
    ).toHaveAttribute("href", "/theses/thesis-1?from=overview&tab=theses");
  });

  it("never shows the exceptional approval row action to non-vice-dean roles", async () => {
    const eligibleThesis = {
      ...theses[0],
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      exceptional_approval_version_id: "version-2",
    };
    installFetchMock(
      appRoutes(sessionFor(["CLERK_PLAIN"]), [
        filteredTopicsRoute(topics),
        filteredThesesRoute([eligibleThesis]),
      ]),
    );

    renderRoute("/overview");

    fireEvent.click(await screen.findByRole("tab", { name: /Theses/ }));
    const table = await screen.findByRole("table");
    expect(table).not.toHaveClass("has-exceptional-actions");
    expect(
      within(table).queryByRole("link", { name: /Exceptional approval/ }),
    ).not.toBeInTheDocument();
    expect(
      within(table).getByRole("link", {
        name: "Open thesis for Reliable systems",
      }),
    ).toBeInTheDocument();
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
  it("appends more overview pages with a load more control", async () => {
    const offsets: number[] = [];
    const limits: number[] = [];
    installFetchMock(
      appRoutes(sessionFor(["VICEDEAN", "TEACHER"]), [
        route("GET", "/api/v1/tfe-overview/topics", (request) => {
          const params = new URL(request.url).searchParams;
          const offset = Number(params.get("offset") ?? 0);
          offsets.push(offset);
          limits.push(Number(params.get("limit") ?? 0));
          return jsonResponse({
            items:
              offset === 0
                ? [topics[0]]
                : [{ ...topics[1], id: "topic-3", title: "More topic" }],
            total: 2,
            limit: 50,
            offset,
            degrees: ["GINF", "GTIC"],
          });
        }),
        filteredThesesRoute([]),
      ]),
    );
    renderRoute("/overview");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText("Showing 1 of 2")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Load more" }));
    expect(await screen.findByText("More topic")).toBeInTheDocument();
    await waitFor(() => expect(offsets).toContain(1));
    expect(limits.every((limit) => limit === 50)).toBe(true);
    expect(screen.getByText("Showing 2 of 2")).toBeInTheDocument();
  });

});
