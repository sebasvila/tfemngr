import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes, listRoute } from "../test/api";
import {
  makeOutboxEvent,
  makeSession,
  makeThesis,
  makeUserForRole,
} from "../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../test/http";
import { renderRoute } from "../test/renderRoute";
import {
  clerkAdminSession,
  teacherSession,
  vicedeanSession,
} from "./tfe/testSupport";

const committee = {
  committee_id: "committee-1",
  call_id: "call-1",
  term_id: "term-1",
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  modality: "A",
  student_id: "student-1",
  student_name: "A. Student",
  student_full_name: "Ada Student",
  call_name: "Ordinary call",
  role: "PRESIDENT",
  member_id: "member-1",
  committee_status: "ACTIVE",
  member_count: 3,
  other_members: [
    {
      teacher_id: "teacher-2",
      role: "FIRST_VOCAL",
      short_name: "M. Puig",
      full_name: "Marta Puig",
    },
    {
      teacher_id: "teacher-3",
      role: "SECOND_VOCAL",
      short_name: "J. Serra",
      full_name: "Jordi Serra",
    },
  ],
  is_past: false,
  appointment: {
    id: "appt-1",
    state: "CONFIRMED",
    slot_id: "slot-1",
    slot_date: "2026-12-21",
    start_time: "09:00:00",
    end_time: "10:00:00",
    room_id: "room-1",
    room_code: "R1",
    room_name: "Room 1",
  },
  issue: null,
  replacement: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2026-12-10",
  issue_window_open: true,
  version: 1,
  created_at: "2026-12-01T09:00:00Z",
  updated_at: "2026-12-01T09:00:00Z",
};

const file = {
  id: "file-1",
  file_kind: "MANUSCRIPT",
  original_filename: "thesis.pdf",
  display_filename: "ada-student_reliable-systems_hv-ord_v1.pdf",
  media_type: "application/pdf",
  size_bytes: 1200,
  sha256: "a".repeat(64),
  created_at: "2026-12-01T10:00:00Z",
};

const dossier = {
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  student_id: "student-1",
  student_display_name: "Ada Student",
  primary_degree_code: "GINF",
  degree_level: "UNDERGRADUATE",
  credits: 12,
  call_id: "call-1",
  call_code: "HV-ORD",
  call_name: "Ordinary call",
  call_kind: "ORDINARY",
  submission_deadline: "2026-12-01T10:00:00Z",
  term_id: "term-1",
  term_code: "HV-T1",
  term_name: "Current term",
  submission_id: "submission-1",
  version: {
    id: "version-1",
    submission_id: "submission-1",
    version_number: 1,
    status: "ACTIVE",
    uploaded_by_user_id: "user-student",
    created_at: "2026-12-01T10:00:00Z",
    superseded_at: null,
    approved_at: "2026-12-02T10:10:00Z",
    files: [file],
  },
  private_notice: {
    content: "Committee-private context",
    frozen_at: "2026-12-02T10:10:00Z",
  },
  committee: {
    id: "committee-1",
    members: [
      {
        teacher_id: "teacher-1",
        display_name: "Terry Teacher",
        role: "PRESIDENT",
      },
    ],
  },
  appointment: {
    id: "appt-1",
    state: "CONFIRMED",
    slot_id: "slot-1",
    slot_date: "2026-12-21",
    start_time: "09:00:00",
    end_time: "10:00:00",
    room_id: "room-1",
    room_code: "R1",
    room_name: "Room 1",
    confirmed_at: "2026-12-15T10:00:00Z",
  },
  checks: [{ check_type: "PLAGIARISM", outcome: "NO_ISSUE" }],
  evaluation: { score: "9.50", dimensions: [{ title: "Confidential rubric" }] },
};

const attempt = {
  id: "attempt-1",
  thesis_id: "thesis-1",
  student_id: "student-1",
  term_id: "term-1",
  term_enrolment_id: "term-enrolment-1",
  call_id: "call-1",
  call_code: "HV-ORD",
  call_name: "Ordinary call",
  call_kind: "ORDINARY" as const,
  status: "UNDER_REVIEW" as const,
  version: 2,
  enrolment_source: "ORDINARY" as const,
  enrolment_confirmed_at: "2026-11-21T10:00:00Z",
  additional_call_eligible_at: null,
  cancellation_reason: null,
  submitted_at: "2026-12-01T10:00:00Z",
  approved_at: null,
  expired_at: null,
  expiry_reason: null,
  defended_at: null,
  closed_at: null,
  close_reason: null,
  cancelled_at: null,
  created_at: "2026-11-21T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
  registrar_event_id: "event-1",
  academic_record_reference: null,
  late_confirmation_reference: null,
  late_reason: null,
  term_outcome: null,
};

const createObjectURL = vi.fn(() => "blob:test");
const revokeObjectURL = vi.fn();

describe("P3.5 committee, access-log, oversight and reminder surfaces", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
    createObjectURL.mockClear();
    revokeObjectURL.mockClear();
    Object.defineProperty(URL, "createObjectURL", {
      configurable: true,
      value: createObjectURL,
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      configurable: true,
      value: revokeObjectURL,
    });
  });

  afterEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("opens the committee dossier from participation, shows private notice and downloads without private review data", async () => {
    const user = userEvent.setup();
    const downloaded: string[] = [];
    const mock = installFetchMock(
      appRoutes(teacherSession, [
        route("GET", "/api/v1/me/committees", () =>
          jsonResponse({ items: [committee], total: 1, limit: 50, offset: 0 }),
        ),
        route("GET", "/api/v1/me/teacher-availability-exclusions", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/topic-requests", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/attempts/attempt-1/dossier", () =>
          jsonResponse(dossier),
        ),
        route(
          "GET",
          "/api/v1/attempts/attempt-1/dossier/files/MANUSCRIPT",
          () => {
            downloaded.push("manuscript");
            return new Response("%PDF-1.4", {
              status: 200,
              headers: {
                "Content-Type": "application/pdf",
                "Content-Disposition": 'attachment; filename="ada-student_reliable-systems_hv-ord_v1.pdf"',
              },
            });
          },
        ),
      ]),
    );

    renderRoute("/my-defence?tab=committee");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    const dossierLink = screen.getByRole("link", {
      name: "Open dossier for Reliable systems",
    });
    expect(dossierLink).toHaveAttribute(
      "href",
      "/my-defence/dossier/attempt-1?from=committee",
    );
    fireEvent.click(dossierLink);

    expect(
      await screen.findByRole("heading", { level: 2, name: "Dossier metadata" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Back to committee participation" }),
    ).toHaveAttribute("href", "/my-defence?tab=committee");
    for (const name of [
      "Manuscript and auxiliary material",
      "Private approver notice",
      "Committee",
      "Defence appointment",
    ]) {
      expect(
        screen.getByRole("heading", { level: 2, name }),
      ).toBeInTheDocument();
    }
    expect(
      screen.getByText("Files of the approved version."),
    ).toBeInTheDocument();
    const committeePanel = screen
      .getByRole("heading", { level: 2, name: "Committee" })
      .closest("section") as HTMLElement;
    expect(committeePanel.querySelector("dl.facts-tight")).not.toBeNull();
    expect(within(committeePanel).getByText("President")).toBeInTheDocument();
    expect(within(committeePanel).getByText("Terry Teacher")).toBeInTheDocument();
    expect(await screen.findByText("Ada Student")).toBeInTheDocument();
    expect(screen.getByText("GINF · Bachelor · 12 credits")).toBeInTheDocument();
    expect(screen.getByText("Committee-private context")).toBeInTheDocument();
    expect(screen.getByText(/Room 1/)).toBeInTheDocument();
    expect(
      screen.getByText("Confirmed · 15 Dec 2026, 11:00"),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/^Confirmed/)).toHaveLength(1);
    expect(screen.queryByText("SHA-256")).not.toBeInTheDocument();
    expect(screen.queryByText("a".repeat(64))).not.toBeInTheDocument();
    expect(
      screen.getByText(/ada-student_reliable-systems_hv-ord_v1\.pdf/),
    ).toBeInTheDocument();
    expect(screen.queryByText(/thesis\.pdf/)).not.toBeInTheDocument();
    expect(screen.queryByText("9.50")).not.toBeInTheDocument();
    expect(screen.queryByText("Confidential rubric")).not.toBeInTheDocument();
    expect(screen.queryByText("Plagiarism")).not.toBeInTheDocument();

    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
    await user.click(
      screen.getByRole("button", {
        name: "Download ada-student_reliable-systems_hv-ord_v1.pdf",
      }),
    );
    await waitFor(() => expect(downloaded).toEqual(["manuscript"]));
    expect(createObjectURL).toHaveBeenCalledTimes(1);
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:test");
    expect(
      mock.mock.calls.some(([input]) =>
        String(input).includes("/api/v1/attempts/attempt-1/dossier/files/MANUSCRIPT"),
      ),
    ).toBe(true);
  });

  it("shows a provisional dossier appointment without a confirmation timestamp", async () => {
    const provisionalDossier = {
      ...dossier,
      appointment: {
        ...dossier.appointment,
        state: "PROVISIONAL",
        confirmed_at: null,
      },
    };
    installFetchMock(
      appRoutes(teacherSession, [
        route("GET", "/api/v1/attempts/attempt-1/dossier", () =>
          jsonResponse(provisionalDossier),
        ),
      ]),
    );

    renderRoute("/my-defence/dossier/attempt-1");

    expect(
      await screen.findByRole("heading", { level: 2, name: "Dossier metadata" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 2, name: "Defence appointment" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Provisional")).toBeInTheDocument();
    expect(screen.queryByText(/^Confirmed/)).not.toBeInTheDocument();
    expect(screen.queryByText("SHA-256")).not.toBeInTheDocument();
  });

  it("returns to Agenda when the dossier is opened from the agenda", async () => {
    installFetchMock(
      appRoutes(teacherSession, [
        route("GET", "/api/v1/attempts/attempt-1/dossier", () =>
          jsonResponse(dossier),
        ),
      ]),
    );

    renderRoute("/my-defence/dossier/attempt-1?from=agenda");

    expect(
      await screen.findByRole("heading", { level: 2, name: "Dossier metadata" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Back to Agenda" }),
    ).toHaveAttribute("href", "/my-defence");
  });

  it("shows an unscheduled dossier appointment with standard panel headings", async () => {
    installFetchMock(
      appRoutes(teacherSession, [
        route("GET", "/api/v1/attempts/attempt-1/dossier", () =>
          jsonResponse({ ...dossier, appointment: null }),
        ),
      ]),
    );

    renderRoute("/my-defence/dossier/attempt-1");

    expect(
      await screen.findByRole("heading", { level: 2, name: "Dossier metadata" }),
    ).toBeInTheDocument();
    for (const name of [
      "Manuscript and auxiliary material",
      "Private approver notice",
      "Committee",
      "Defence appointment",
    ]) {
      expect(
        screen.getByRole("heading", { level: 2, name }),
      ).toBeInTheDocument();
    }
    expect(screen.getByText("Not scheduled")).toBeInTheDocument();
    expect(screen.queryByText("Status")).not.toBeInTheDocument();
  });

  it("renders dossier panel titles and combined appointment status in Catalan", async () => {
    const catalanTeacherSession = {
      ...teacherSession,
      user: { ...teacherSession.user, locale: "ca" as const },
    };
    installFetchMock(
      appRoutes(catalanTeacherSession, [
        route("GET", "/api/v1/attempts/attempt-1/dossier", () =>
          jsonResponse(dossier),
        ),
      ]),
    );

    renderRoute("/my-defence/dossier/attempt-1");

    expect(
      await screen.findByRole("heading", {
        level: 2,
        name: "Metadades del dossier",
      }),
    ).toBeInTheDocument();
    for (const name of [
      "Memòria i material complementari",
      "Informe privat del director o tutor",
      "Tribunal",
      "Nomenament de defensa",
    ]) {
      expect(
        screen.getByRole("heading", { level: 2, name }),
      ).toBeInTheDocument();
    }
    expect(
      screen.getByText("Fitxers de la versió aprovada."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Confirmat · 15 de des. 2026, 11:00"),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/^Confirmat/)).toHaveLength(1);
    expect(screen.queryByText("SHA-256")).not.toBeInTheDocument();
  });

  it("explains when the defence dossier is not available without exposing server detail", async () => {
    installFetchMock(
      appRoutes(teacherSession, [
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/me/teacher-availability-exclusions"),
        listRoute("/api/v1/topic-requests"),
        route("GET", "/api/v1/attempts/attempt-1/dossier", () =>
          jsonResponse(
            {
              type: "urn:tfemngr:problem:conflict",
              title: "Conflict",
              status: 409,
              detail: "Raw internal dossier guard detail",
              instance: "/api/v1/attempts/attempt-1/dossier",
              code: "SUBMISSION_DOSSIER_NOT_AVAILABLE",
              trace_id: "trace-dossier",
              errors: [],
            },
            409,
          ),
        ),
      ]),
    );

    renderRoute("/my-defence/dossier/attempt-1");

    const unavailableHeading = await screen.findByRole("heading", {
      name: "The defence dossier is not available yet.",
    });
    expect(unavailableHeading).toBeInTheDocument();
    expect(unavailableHeading.closest(".panel-heading")).not.toBeNull();
    expect(
      screen.getByText(
        "The dossier becomes available to the current committee and academic oversight after the submission is approved for defence.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByText(/Raw internal dossier guard detail/),
    ).not.toBeInTheDocument();
  });

  it("hides the dossier action from non-teaching roles", async () => {
    const viceOnly = makeSession(makeUserForRole("VICEDEAN"));
    installFetchMock(
      appRoutes(viceOnly, [
        route("GET", "/api/v1/me/committees", () =>
          jsonResponse({ items: [committee], total: 1, limit: 50, offset: 0 }),
        ),
        route("GET", "/api/v1/topic-requests", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        listRoute("/api/v1/confidentiality-requests"),
        listRoute("/api/v1/committee-issues"),
      ]),
    );

    renderRoute("/my-defence?tab=committee");
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Open dossier for Reliable systems" }),
    ).not.toBeInTheDocument();
  });

  it("lists access-log events, localizes values, filters server-side and hides storage keys", async () => {
    const queries: URLSearchParams[] = [];
    installFetchMock(
      appRoutes(clerkAdminSession, [
        route("GET", "/api/v1/submission-versions/version-1/access-log", (request) => {
          queries.push(new URL(request.url).searchParams);
          return jsonResponse({
            items: [
              {
                id: "log-1",
                occurred_at: "2026-12-02T10:00:00Z",
                actor_user_id: "user-teacher",
                actor_display_name: "Terry Teacher",
                access_kind: "FILE_DOWNLOAD",
                role_scope: "current_approver",
                version_status: "SUPERSEDED",
                file_object_id: "file-1",
                file_kind: "MANUSCRIPT",
                original_filename: "thesis.pdf",
                display_filename: "ada-student_reliable-systems_hv-ord_v1.pdf",
                access_grant_id: "grant-1",
                request_id: "req-1",
                ip_address: "127.0.0.1",
                storage_key: "private/storage/key",
                private_notice: "secret notice",
              },
            ],
            total: 1,
            limit: 25,
            offset: 0,
          });
        }),
      ]),
    );

    renderRoute("/submission-versions/version-1/access-log?thesisId=thesis-1");

    expect(
      await screen.findByRole("heading", { level: 2, name: "Submission access log" }),
    ).toBeInTheDocument();
    expect(await screen.findByText("Terry Teacher")).toBeInTheDocument();
    const table = screen.getByRole("table");
    expect(within(table).getByText("Terry Teacher")).toBeInTheDocument();
    expect(within(table).getByText("File download")).toBeInTheDocument();
    expect(within(table).getByText("Current approver")).toBeInTheDocument();
    expect(within(table).getByText("Superseded")).toBeInTheDocument();
    expect(screen.queryByText("SUPERSEDED")).not.toBeInTheDocument();
    expect(
      within(table).getByText(
        "Manuscript · ada-student_reliable-systems_hv-ord_v1.pdf",
      ),
    ).toBeInTheDocument();
    expect(within(table).queryByText(/thesis\.pdf/)).not.toBeInTheDocument();
    expect(within(table).getByText("grant-1")).toBeInTheDocument();
    expect(within(table).getByText("req-1")).toBeInTheDocument();
    expect(within(table).getByText("127.0.0.1")).toBeInTheDocument();
    expect(screen.queryByText(/private\/storage\/key/)).not.toBeInTheDocument();
    expect(screen.queryByText("secret notice")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Back to thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-1?from=overview",
    );
    const scopeSelect = screen.getByLabelText("Role scope");
    expect(
      within(scopeSelect).getByRole("option", { name: "Co-advisor" }),
    ).toHaveValue("co_advisor");
    expect(
      within(scopeSelect).getByRole("option", {
        name: "Vice-dean oversight",
      }),
    ).toHaveValue("vicdean_oversight");
    expect(
      within(scopeSelect).getByRole("option", {
        name: "Degree coordinator oversight",
      }),
    ).toHaveValue("degree_coordinator_oversight");

    fireEvent.change(screen.getByLabelText("Event type"), {
      target: { value: "FILE_DOWNLOAD" },
    });
    fireEvent.change(screen.getByLabelText("Role scope"), {
      target: { value: "current_approver" },
    });
    await waitFor(() => {
      expect(
        queries.some(
          (params) =>
            params.get("access_kind") === "FILE_DOWNLOAD" &&
            params.get("role_scope") === "current_approver",
        ),
      ).toBe(true);
    });
  });

  it("preserves the overview tab on the access-log back link", async () => {
    installFetchMock(
      appRoutes(clerkAdminSession, [
        route("GET", "/api/v1/submission-versions/version-1/access-log", () =>
          jsonResponse({ items: [], total: 0, limit: 25, offset: 0 }),
        ),
      ]),
    );

    renderRoute(
      "/submission-versions/version-1/access-log?thesisId=thesis-1&from=overview&tab=theses",
    );

    expect(
      await screen.findByRole("link", { name: "Back to thesis" }),
    ).toHaveAttribute(
      "href",
      "/theses/thesis-1?from=overview&tab=theses",
    );
  });

  it("returns directly to the overview Theses tab from a row access-log action", async () => {
    installFetchMock(
      appRoutes(clerkAdminSession, [
        route("GET", "/api/v1/submission-versions/version-1/access-log", () =>
          jsonResponse({ items: [], total: 0, limit: 25, offset: 0 }),
        ),
      ]),
    );

    renderRoute(
      "/submission-versions/version-1/access-log?from=overview&tab=theses",
    );

    expect(
      await screen.findByRole("link", { name: "Back to TFE overview" }),
    ).toHaveAttribute("href", "/overview?tab=theses");
  });

  it("omits the Dossier action from the thesis state panel", async () => {
    const coordinatorSession = makeSession(
      makeUserForRole("DEGREE_COORDINATOR", {
        roles: ["TEACHER", "DEGREE_COORDINATOR"],
      }),
    );
    const approvedThesis = makeThesis({
      id: "thesis-1",
      title: "Reliable systems",
      status: "INSCRIBED",
      visible_state: "APPROVED_FOR_DEFENCE",
      registrar_confirmed_at: "2026-11-12T10:00:00Z",
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY",
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [{ ...attempt, status: "APPROVED_FOR_DEFENCE" }],
    });
    installFetchMock(
      appRoutes(coordinatorSession, [
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(approvedThesis),
        ),
        route("GET", "/api/v1/attempts/attempt-1/dossier", () =>
          jsonResponse(dossier),
        ),
        listRoute("/api/v1/confidentiality-requests"),
        listRoute("/api/v1/committee-issues"),
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
      ]),
    );

    renderRoute("/theses/thesis-1?from=overview&tab=theses");

    const statePanel = (
      await screen.findByRole("heading", { level: 2, name: "Thesis state" })
    ).closest("section") as HTMLElement;
    expect(
      within(statePanel).queryByRole("link", { name: /Dossier/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Open dossier for Reliable systems" }),
    ).not.toBeInTheDocument();
  });

  it("returns to the thesis from a thesis-linked dossier route", async () => {
    const coordinatorSession = makeSession(
      makeUserForRole("DEGREE_COORDINATOR", {
        roles: ["TEACHER", "DEGREE_COORDINATOR"],
      }),
    );
    installFetchMock(
      appRoutes(coordinatorSession, [
        route("GET", "/api/v1/attempts/attempt-1/dossier", () =>
          jsonResponse(dossier),
        ),
        listRoute("/api/v1/confidentiality-requests"),
        listRoute("/api/v1/committee-issues"),
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
      ]),
    );

    renderRoute(
      "/my-defence/dossier/attempt-1?thesisId=thesis-1&from=overview&tab=theses",
    );

    expect(
      await screen.findByRole("heading", { level: 2, name: "Dossier metadata" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Back to thesis" }),
    ).toHaveAttribute(
      "href",
      "/theses/thesis-1?from=overview&tab=theses",
    );
    expect(screen.getByText("Committee-private context")).toBeInTheDocument();
  });

  it("returns directly to the overview Theses tab from an overview dossier link", async () => {
    const coordinatorSession = makeSession(
      makeUserForRole("DEGREE_COORDINATOR", {
        roles: ["TEACHER", "DEGREE_COORDINATOR"],
      }),
    );
    installFetchMock(
      appRoutes(coordinatorSession, [
        route("GET", "/api/v1/attempts/attempt-1/dossier", () =>
          jsonResponse(dossier),
        ),
        listRoute("/api/v1/confidentiality-requests"),
        listRoute("/api/v1/committee-issues"),
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
      ]),
    );

    renderRoute("/my-defence/dossier/attempt-1?from=overview&tab=theses");

    expect(
      await screen.findByRole("heading", { level: 2, name: "Dossier metadata" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Back to TFE overview" }),
    ).toHaveAttribute("href", "/overview?tab=theses");
  });

  it("keeps the access log route restricted to its readers", async () => {
    const clerkPlain = makeSession(makeUserForRole("CLERK_PLAIN"));
    installFetchMock(appRoutes(clerkPlain, []));
    renderRoute("/submission-versions/version-1/access-log");
    expect(
      await screen.findByRole("heading", {
        name: "Not available for this account",
      }),
    ).toBeInTheDocument();
  });

  it("shows operational submission facts in Academic facts for the vice-dean", async () => {
    const thesis = makeThesis({
      id: "thesis-1",
      title: "Reliable systems",
      status: "INSCRIBED",
      visible_state: "UNDER_REVIEW",
      registrar_confirmed_at: "2026-11-12T10:00:00Z",
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY",
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attempt],
    });
    installFetchMock(
      appRoutes(vicedeanSession, [
        route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
        route("GET", "/api/v1/attempts/attempt-1/submission", () =>
          jsonResponse({
            id: "submission-1",
            attempt_id: "attempt-1",
            status: "OPEN",
            locked_at: null,
            version: 2,
            active_version: {
              id: "version-2",
              submission_id: "submission-1",
              version_number: 2,
              status: "ACTIVE",
              uploaded_by_user_id: "user-student",
              created_at: "2026-12-01T10:00:00Z",
              superseded_at: null,
              approved_at: null,
              files: [file],
            },
            version_count: 2,
            created_at: "2026-12-01T10:00:00Z",
            updated_at: "2026-12-01T10:00:00Z",
            checks: [{ check_type: "PLAGIARISM", outcome: "NO_ISSUE" }],
            evaluation: { score: "9.00" },
            private_notice: "Hidden notice",
          }),
        ),
        listRoute("/api/v1/confidentiality-requests"),
        listRoute("/api/v1/committee-issues"),
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
      ]),
    );

    renderRoute("/theses/thesis-1?from=overview&tab=theses");

    const facts = (await screen.findByText("Academic facts")).closest(
      "section",
    ) as HTMLElement;
    expect(
      await within(facts).findByText("Open for submission"),
    ).toBeInTheDocument();
    expect(within(facts).getByText("Active version v2")).toBeInTheDocument();
    expect(within(facts).getByText(/Under review/)).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Submission and review status" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: /View access log/ }),
    ).not.toBeInTheDocument();
    expect(
      await screen.findByRole("link", { name: "Exceptional approval" }),
    ).toHaveAttribute(
      "href",
      "/submission-versions/version-2/exceptional-approval?from=overview&tab=theses",
    );
    expect(
      screen.queryByRole("link", { name: "Open dossier for Reliable systems" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Hidden notice")).not.toBeInTheDocument();
    expect(screen.queryByText("9.00")).not.toBeInTheDocument();
  });

  it("shows operational facts to clerks without the exceptional action", async () => {
    const thesis = makeThesis({
      id: "thesis-1",
      title: "Reliable systems",
      status: "INSCRIBED",
      visible_state: "UNDER_REVIEW",
      registrar_confirmed_at: "2026-11-12T10:00:00Z",
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY",
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attempt],
    });
    installFetchMock(
      appRoutes(clerkAdminSession, [
        route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
        route(
          "GET",
          "/api/v1/registrar/theses/thesis-1/actions",
          () =>
            jsonResponse({
              thesis_id: "thesis-1",
              thesis_status: thesis.status,
              thesis_version: thesis.version,
              student_id: "student-1",
              student_registrar_user_id: "REG-1",
              degree_codes: ["GINF"],
              terms: [],
              calls: [],
              eligibility: [],
              attempts: [],
              inscription_task: null,
              can_record_eligibility: true,
              can_correct_eligibility: true,
              can_uninscribe: false,
              can_confirm_enrolment: true,
              can_cancel_enrolment: true,
              can_complete_inscription: true,
            }),
        ),
        route("GET", "/api/v1/attempts/attempt-1/submission", () =>
          jsonResponse({
            id: "submission-1",
            attempt_id: "attempt-1",
            status: "OPEN",
            locked_at: null,
            version: 1,
            active_version: {
              id: "version-1",
              submission_id: "submission-1",
              version_number: 1,
              status: "ACTIVE",
              uploaded_by_user_id: "user-student",
              created_at: "2026-12-01T10:00:00Z",
              superseded_at: null,
              approved_at: null,
              files: [file],
            },
            version_count: 1,
            created_at: "2026-12-01T10:00:00Z",
            updated_at: "2026-12-01T10:00:00Z",
          }),
        ),
      ]),
    );

    renderRoute("/theses/thesis-1?from=overview");

    const facts = (await screen.findByText("Academic facts")).closest(
      "section",
    ) as HTMLElement;
    expect(
      await within(facts).findByText("Open for submission"),
    ).toBeInTheDocument();
    expect(within(facts).getByText("Active version v1")).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Submission and review status" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: /access log/i }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Exceptional approval" }),
    ).not.toBeInTheDocument();
  });

  it("localizes submission and reminder outbox templates", async () => {
    const templates = [
      ["submission-submitted", "Submission awaiting review"],
      ["submission-approved", "Submission approved for defence"],
      ["submission-dossier-available", "Defence dossier available"],
      ["submission-deadline-expired", "Submission deadline expired"],
      ["submission-deadline-reminder", "Submission deadline reminder"],
      ["submission-review-reminder", "Submission review reminder"],
    ] as const;
    installFetchMock(
      appRoutes(clerkAdminSession, [
        route("GET", "/api/v1/admin/outbox/events", () =>
          jsonResponse({
            items: templates.map(([key], index) =>
              makeOutboxEvent({
                id: `event-${index}`,
                dedupe_key: `event-${index}`,
                template_key: key,
              }),
            ),
            total: templates.length,
            limit: 25,
            offset: 0,
          }),
        ),
      ]),
    );

    renderRoute("/admin/outbox");

    expect(await screen.findByRole("heading", { name: "Outbox" })).toBeInTheDocument();
    for (const [, label] of templates) {
      expect(await screen.findByText(label)).toBeInTheDocument();
    }
  });
});
