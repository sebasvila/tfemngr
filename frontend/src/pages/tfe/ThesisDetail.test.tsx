import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { jsonResponse, route } from "../../test/http";
import {
  installTfe,
  renderTfe,
  session,
  teacherSession,
  thesis,
  clerkAdminSession,
  vicedeanSession,
} from "./testSupport";

function attemptWith(overrides: Record<string, unknown> = {}) {
  return {
    id: "attempt-1",
    term_enrolment_id: "term-enrolment-1",
    call_id: "call-1",
    call_code: "HV-ORD",
    call_name: "Human fixture ordinary call",
    call_kind: "ORDINARY" as const,
    status: "APPROVED_FOR_DEFENCE" as const,
    enrolment_source: "ORDINARY" as const,
    enrolment_confirmed_at: "2026-11-21T10:00:00Z",
    additional_call_eligible_at: null,
    cancellation_reason: null,
    submitted_at: "2026-12-01T10:00:00Z",
    approved_at: "2026-12-02T10:10:00Z",
    appointments: [],
    ...overrides,
  };
}

describe("thesis agreement screen", () => {
  it("returns to the overview when opened from the overview", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1?from=overview");

    expect(
      await screen.findByRole("link", { name: "Back to TFE overview" }),
    ).toHaveAttribute("href", "/overview");
  });

  it("returns to the Theses tab when opened from the Theses tab", async () => {
    installTfe(vicedeanSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1?from=overview&tab=theses");

    expect(
      await screen.findByRole("link", { name: "Back to TFE overview" }),
    ).toHaveAttribute("href", "/overview?tab=theses");
  });

  it("falls back to the default overview tab for an unknown tab value", async () => {
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1?from=overview&tab=unknown");

    expect(
      await screen.findByRole("link", { name: "Back to TFE overview" }),
    ).toHaveAttribute("href", "/overview");
  });

  it("returns to the committee and defence overview when opened there", async () => {
    installTfe(vicedeanSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1?from=committee-defence");

    expect(
      await screen.findByRole("link", {
        name: "Back to committee and defence overview",
      }),
    ).toHaveAttribute("href", "/committee-defence");
  });

  it("returns to Committee participation when opened from a committee", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1?from=committee");

    expect(
      await screen.findByRole("link", { name: "Back to Committee participation" }),
    ).toHaveAttribute("href", "/my-defence?tab=committee");
  });

  it("returns to Agenda when opened from the agenda", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1?from=agenda");

    expect(
      await screen.findByRole("link", { name: "Back to Agenda" }),
    ).toHaveAttribute("href", "/my-defence");
  });

  it("labels the teacher return path to My theses", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(
      await screen.findByRole("link", { name: "Back to My theses" }),
    ).toHaveAttribute("href", "/theses-in-progress");
  });

  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("records the student acceptance", async () => {
    let accepted = false;
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(
          accepted
            ? {
                ...thesis,
                agreement: {
                  ...thesis.agreement,
                  student_accepted_at: "2026-11-04T10:00:00Z",
                  student_accepted_by_user_id: "user-student",
                  student_accepted_thesis_version: 1,
                },
              }
            : thesis,
        ),
      ),
      route("POST", "/api/v1/theses/thesis-1/agreement/accept", () => {
        accepted = true;
        return jsonResponse(thesis);
      }),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByRole("heading", { name: "Reliable systems" })).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Back to My thesis" }),
    ).toHaveAttribute("href", "/theses/thesis-1/workspace");
    expect(screen.getByText("A topic about reliable systems.")).toBeInTheDocument();
    expect(screen.getByText("GINF · Computer engineering")).toBeInTheDocument();
    expect(screen.getByText("Bachelor")).toBeInTheDocument();
    expect(screen.getByText("Main knowledge area")).toBeInTheDocument();
    expect(screen.getByText("CS · Computer Science")).toBeInTheDocument();
    expect(
      screen.queryByText(
        "The thesis is created from the assigned topic and keeps its own snapshot.",
      ),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText(
        "The advisor or tutor has already accepted the agreement. The student must accept it to request inscription.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Advisor or tutor acceptance")).toBeInTheDocument();
    expect(screen.getByText("Student acceptance")).toBeInTheDocument();
    expect(screen.getByText("Registered stamps")).toBeInTheDocument();
    const approvalStamp = screen
      .getByText("Approval for defence")
      .closest("li") as HTMLElement;
    expect(within(approvalStamp).getByText("Not reached")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Accept agreement" }));
    expect(await screen.findByText("Acceptance recorded.")).toBeInTheDocument();
  });

  it("keeps later stamps not reached and numbers repeated supervisor roles", async () => {
    const twoCoAdvisors = {
      ...thesis,
      supervisors: [
        ...thesis.supervisors,
        {
          role: "CO_ADVISOR",
          teacher_id: "teacher-2",
          external_person_id: null,
          display_name: "Co One",
          organisation: null,
          email: "co1@example.com",
        },
        {
          role: "CO_ADVISOR",
          teacher_id: "teacher-3",
          external_person_id: null,
          display_name: "Co Two",
          organisation: null,
          email: "co2@example.com",
        },
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(twoCoAdvisors)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByText("Registered stamps")).toBeInTheDocument();
    expect(screen.getByText("Co-advisor 1")).toBeInTheDocument();
    expect(screen.getByText("Co-advisor 2")).toBeInTheDocument();
    expect(
      screen.getByText("Waiting for the student to accept the agreement."),
    ).toBeInTheDocument();
    expect(screen.getByText("Starts once the agreement is complete.")).toBeInTheDocument();
    expect(screen.getAllByText("Not reached").length).toBeGreaterThanOrEqual(4);
  });

  it("shows read-only submission files to co-advisors without upload controls", async () => {
    const coAdvisorThesis = {
      ...thesis,
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      your_role: { role: "CO_ADVISOR" as const, can_act: false },
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [
        {
          id: "attempt-1",
          term_enrolment_id: "term-enrolment-1",
          call_id: "call-1",
          call_code: "HV-ORD",
          call_name: "Human fixture ordinary call",
          call_kind: "ORDINARY" as const,
          status: "UNDER_REVIEW" as const,
          enrolment_source: "ORDINARY" as const,
          enrolment_confirmed_at: "2026-11-21T10:00:00Z",
          additional_call_eligible_at: null,
          cancellation_reason: null,
          submitted_at: "2026-12-01T10:00:00Z",
          appointments: [],
        },
      ],
    };
    const version = {
      id: "version-1",
      submission_id: "submission-1",
      version_number: 1,
      status: "ACTIVE",
      uploaded_by_user_id: "user-student",
      created_at: "2026-12-01T10:00:00Z",
      superseded_at: null,
      approved_at: null,
      files: [
        {
          id: "file-1",
          file_kind: "MANUSCRIPT",
          original_filename: "thesis.pdf",
          display_filename: "ada-student_reliable-systems_hv-ord_v1.pdf",
          media_type: "application/pdf",
          size_bytes: 1200,
          sha256: "a".repeat(64),
          created_at: "2026-12-01T10:00:00Z",
        },
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(coAdvisorThesis),
      ),
      route("GET", "/api/v1/attempts/attempt-1/submission", () =>
        jsonResponse({
          id: "submission-1",
          attempt_id: "attempt-1",
          status: "OPEN",
          locked_at: null,
          version: 1,
          active_version: version,
          version_count: 1,
          created_at: "2026-12-01T10:00:00Z",
          updated_at: "2026-12-01T10:00:00Z",
          checks: [{ check_type: "PLAGIARISM", outcome: "NO_ISSUE" }],
          evaluation: { score: "9.00" },
          private_notice: "Hidden notice",
        }),
      ),
      route("GET", "/api/v1/submissions/submission-1/versions", () =>
        jsonResponse({ items: [version], total: 1, limit: 100, offset: 0 }),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    expect(
      await screen.findByRole("heading", { name: "Submission and versions" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Read-only access to the submission versions and files for this submission.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Co-advisor access is read-only. Review and approval actions are not available.",
      ),
    ).toBeInTheDocument();
    const panel = screen
      .getByRole("heading", { name: "Submission and versions" })
      .closest("section") as HTMLElement;
    const facts = panel.querySelector(".submission-facts") as HTMLElement;
    expect(within(facts).getByText("Submission status")).toBeInTheDocument();
    expect(within(facts).getByText("Open for submission")).toBeInTheDocument();
    expect(within(facts).getByText("Call · HV-ORD")).toBeInTheDocument();
    expect(within(facts).getByText("Human fixture ordinary call")).toBeInTheDocument();
    expect(within(facts).queryByText("Submission deadline")).not.toBeInTheDocument();
    expect(
      await screen.findByText(/ada-student_reliable-systems_hv-ord_v1\.pdf/),
    ).toBeInTheDocument();
    expect(screen.queryByText("Active version v1")).not.toBeInTheDocument();
    expect(
      screen.getByRole("button", {
        name: "Download ada-student_reliable-systems_hv-ord_v1.pdf",
      }),
    ).toBeInTheDocument();
    expect(screen.queryByText(/thesis\.pdf/)).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /Upload/ }),
    ).not.toBeInTheDocument();
    expect(screen.queryByLabelText(/Manuscript \(PDF\)/)).not.toBeInTheDocument();
    expect(screen.queryByText("Hidden notice")).not.toBeInTheDocument();
    expect(screen.queryByText("9.00")).not.toBeInTheDocument();
  });

  it("shows the submission timestamp on the submission stamp", async () => {
    const submittedThesis = {
      ...thesis,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [
        {
          id: "attempt-1",
          term_enrolment_id: "term-enrolment-1",
          call_id: "call-1",
          call_code: "HV-ORD",
          call_name: "Human fixture ordinary call",
          call_kind: "ORDINARY" as const,
          status: "UNDER_REVIEW" as const,
          enrolment_source: "ORDINARY" as const,
          enrolment_confirmed_at: "2026-11-21T10:00:00Z",
          additional_call_eligible_at: null,
          cancellation_reason: null,
          submitted_at: "2026-12-01T10:00:00Z",
          appointments: [],
        },
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(submittedThesis),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const stampNote = await screen.findByText("The thesis has been submitted.");
    const stamp = stampNote.closest("li");
    expect(stamp).not.toBeNull();
    expect(
      within(stamp as HTMLElement).getByText("1 Dec 2026, 11:00"),
    ).toBeInTheDocument();
    expect(
      within(stamp as HTMLElement).queryByText("Recorded"),
    ).not.toBeInTheDocument();
  });

  it("keeps the recorded fallback when a legacy submission has no timestamp", async () => {
    const legacySubmitted = {
      ...thesis,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [
        {
          id: "attempt-1",
          term_enrolment_id: "term-enrolment-1",
          call_id: "call-1",
          call_code: "HV-ORD",
          call_name: "Human fixture ordinary call",
          call_kind: "ORDINARY" as const,
          status: "UNDER_REVIEW" as const,
          enrolment_source: "ORDINARY" as const,
          enrolment_confirmed_at: "2026-11-21T10:00:00Z",
          additional_call_eligible_at: null,
          cancellation_reason: null,
          submitted_at: null,
          appointments: [],
        },
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(legacySubmitted),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const stampNote = await screen.findByText("The thesis has been submitted.");
    const stamp = stampNote.closest("li");
    expect(stamp).not.toBeNull();
    expect(
      within(stamp as HTMLElement).getByText("Recorded"),
    ).toBeInTheDocument();
    expect(
      within(stamp as HTMLElement).queryByText("Not reached"),
    ).not.toBeInTheDocument();
  });

  it("uses the current attempt's submission timestamp", async () => {
    const additionalSubmitted = {
      ...thesis,
      enrolment: {
        attempt_id: "attempt-additional",
        source: "ADDITIONAL" as const,
        enrolment_confirmed_at: "2026-12-02T10:00:00Z",
        call_code: "HV-ADD",
        call_name: "Human fixture additional call",
        call_kind: "ADDITIONAL" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [
        {
          id: "attempt-ordinary",
          term_enrolment_id: "term-enrolment-1",
          call_id: "call-1",
          call_code: "HV-ORD",
          call_name: "Human fixture ordinary call",
          call_kind: "ORDINARY" as const,
          status: "EXPIRED" as const,
          enrolment_source: "ORDINARY" as const,
          enrolment_confirmed_at: "2026-11-21T10:00:00Z",
          additional_call_eligible_at: "2026-12-06T22:59:00Z",
          cancellation_reason: null,
          submitted_at: "2026-11-30T10:00:00Z",
          appointments: [],
        },
        {
          id: "attempt-additional",
          term_enrolment_id: "term-enrolment-2",
          call_id: "call-add",
          call_code: "HV-ADD",
          call_name: "Human fixture additional call",
          call_kind: "ADDITIONAL" as const,
          status: "UNDER_REVIEW" as const,
          enrolment_source: "ADDITIONAL" as const,
          enrolment_confirmed_at: "2026-12-02T10:00:00Z",
          additional_call_eligible_at: null,
          cancellation_reason: null,
          submitted_at: "2026-12-10T10:00:00Z",
          appointments: [],
        },
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(additionalSubmitted),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const stampNote = await screen.findByText("The thesis has been submitted.");
    const stamp = stampNote.closest("li");
    expect(stamp).not.toBeNull();
    expect(
      within(stamp as HTMLElement).getByText("10 Dec 2026, 11:00"),
    ).toBeInTheDocument();
    expect(
      within(stamp as HTMLElement).queryByText("30 Nov 2026, 11:00"),
    ).not.toBeInTheDocument();
  });

  it("shows approval for defence with its approval timestamp", async () => {
    const approvedThesis = {
      ...thesis,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attemptWith()],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(approvedThesis),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const stampNote = await screen.findByText(
      "The submission for call HV-ORD was approved for defence.",
    );
    const stamp = stampNote.closest("li") as HTMLElement;
    expect(within(stamp).getByText("Approval for defence")).toBeInTheDocument();
    expect(within(stamp).getByText("2 Dec 2026, 11:10")).toBeInTheDocument();
    expect(within(stamp).queryByText("Not reached")).not.toBeInTheDocument();
    expect(screen.getByText("Advisor or tutor acceptance")).toBeInTheDocument();
  });

  it("shows approval for defence after exceptional approval", async () => {
    const exceptionallyApproved = {
      ...thesis,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [
        attemptWith({
          expired_at: "2026-12-06T22:59:00Z",
          expiry_reason: "SUBMISSION_DEADLINE_PASSED",
          approved_at: "2026-12-08T10:10:00Z",
        }),
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(exceptionallyApproved),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const stampNote = await screen.findByText(
      "The submission for call HV-ORD was approved for defence.",
    );
    const stamp = stampNote.closest("li") as HTMLElement;
    expect(within(stamp).getByText("Approval for defence")).toBeInTheDocument();
    expect(within(stamp).getByText("8 Dec 2026, 11:10")).toBeInTheDocument();
    expect(within(stamp).queryByText("Not reached")).not.toBeInTheDocument();
  });

  it("renders the approval for defence stamp in Catalan", async () => {
    const catalanTeacherSession = {
      ...teacherSession,
      user: { ...teacherSession.user, locale: "ca" as const },
    };
    const approvedThesis = {
      ...thesis,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attemptWith()],
    };
    installTfe(catalanTeacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(approvedThesis),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const stampNote = await screen.findByText(
      "El lliurament de la convocatòria HV-ORD s'ha aprovat per a la defensa.",
    );
    const stamp = stampNote.closest("li") as HTMLElement;
    expect(
      within(stamp).getByText("Aprovació per a la defensa"),
    ).toBeInTheDocument();
    expect(
      within(stamp).getByText("2 de des. 2026, 11:10"),
    ).toBeInTheDocument();
    expect(within(stamp).queryByText("No assolit")).not.toBeInTheDocument();
  });

  it("keeps a recorded fallback when approved data lacks a timestamp", async () => {
    const legacyApproved = {
      ...thesis,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attemptWith({ approved_at: null })],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(legacyApproved),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const stampNote = await screen.findByText(
      "The submission for call HV-ORD was approved for defence.",
    );
    const stamp = stampNote.closest("li") as HTMLElement;
    expect(within(stamp).getByText("Recorded")).toBeInTheDocument();
    expect(within(stamp).queryByText("Not reached")).not.toBeInTheDocument();
  });

  it("marks approval for defence as pending while under review", async () => {
    const underReview = {
      ...thesis,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [
        attemptWith({ status: "UNDER_REVIEW", approved_at: null }),
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(underReview)),
    ]);
    renderTfe("/theses/thesis-1");

    const stampNote = await screen.findByText(
      "Waiting for approval for defence.",
    );
    const stamp = stampNote.closest("li") as HTMLElement;
    expect(within(stamp).getByText("Approval for defence")).toBeInTheDocument();
    expect(within(stamp).getByText("Pending")).toBeInTheDocument();
    expect(within(stamp).queryByText("Not reached")).not.toBeInTheDocument();
  });

  it("shows ordinary and additional approval for defence stamps", async () => {
    const additionalApproved = {
      ...thesis,
      enrolment: {
        attempt_id: "attempt-additional",
        source: "ADDITIONAL" as const,
        enrolment_confirmed_at: "2026-12-02T10:00:00Z",
        call_code: "HV-ADD",
        call_name: "Human fixture additional call",
        call_kind: "ADDITIONAL" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [
        attemptWith({
          id: "attempt-ordinary",
          call_code: "HV-ORD",
          call_name: "Human fixture ordinary call",
          status: "EXPIRED",
          additional_call_eligible_at: "2026-12-06T22:59:00Z",
          approved_at: null,
        }),
        attemptWith({
          id: "attempt-additional",
          term_enrolment_id: "term-enrolment-2",
          call_id: "call-add",
          call_code: "HV-ADD",
          call_name: "Human fixture additional call",
          call_kind: "ADDITIONAL",
          enrolment_source: "ADDITIONAL",
          enrolment_confirmed_at: "2026-12-02T10:00:00Z",
          submitted_at: "2026-12-10T10:00:00Z",
          approved_at: "2026-12-12T10:00:00Z",
        }),
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(additionalApproved),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    await screen.findByText(
      "The submission for call HV-ADD was approved for defence.",
    );
    const stamps = screen
      .getAllByText("Approval for defence")
      .map((element) => element.closest("li") as HTMLElement);
    expect(stamps).toHaveLength(2);
    expect(within(stamps[0]).getByText("Not reached")).toBeInTheDocument();
    expect(
      within(stamps[1]).getByText(
        "The submission for call HV-ADD was approved for defence.",
      ),
    ).toBeInTheDocument();
    expect(within(stamps[1]).getByText("12 Dec 2026, 11:00")).toBeInTheDocument();
  });

  it("shows the full cancellation reason to staff", async () => {
    const withHistory = {
      ...thesis,
      attempts: [
        {
          id: "attempt-ord",
          call_id: "call-1",
          call_code: "HV-ORD",
          call_name: "Human fixture ordinary call",
          call_kind: "ORDINARY" as const,
          status: "CANCELLED" as const,
          enrolment_source: "ORDINARY" as const,
          enrolment_confirmed_at: "2026-11-21T10:00:00Z",
          additional_call_eligible_at: "2026-12-06T22:59:00Z",
          cancellation_reason: "Replaced by the additional-call enrolment.",
          appointments: [],
        },
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(withHistory)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(
      await screen.findByText(
        "Cancelled: Replaced by the additional-call enrolment.",
      ),
    ).toBeInTheDocument();
  });

  it("rejects a draft thesis and returns to the published catalogue", async () => {
    let rejected = false;
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
      route("POST", "/api/v1/theses/thesis-1/reject", () => {
        rejected = true;
        return new Response(null, { status: 204 });
      }),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByRole("button", { name: "Reject thesis" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Reject thesis" }));
    const confirm = await screen.findByRole("alertdialog", { name: "Reject this thesis?" });
    expect(
      within(confirm).getByText(
        "The draft thesis is deleted and you cannot request “Reliable systems” again. The topic is published again for other students.",
      ),
    ).toBeInTheDocument();
    expect(rejected).toBe(false);
    fireEvent.click(within(confirm).getByRole("button", { name: "Reject thesis" }));
    expect(await screen.findByRole("heading", { name: "Thesis rejected" })).toBeInTheDocument();
    expect(rejected).toBe(true);
    expect(
      screen.getByText(
        "The draft thesis was deleted, your request was rejected, and the topic is published again.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Back to topics" })).toHaveAttribute(
      "href",
      "/topics",
    );
  });

  it("labels acceptance for the tutor in modality B", async () => {
    const tutorThesis = {
      ...thesis,
      modality: "B",
      supervisors: [
        {
          role: "TUTOR",
          teacher_id: "teacher-1",
          external_person_id: null,
          display_name: "Terry Teacher",
          organisation: null,
          email: "teacher@example.com",
        },
        {
          role: "ADVISOR",
          teacher_id: null,
          external_person_id: "external-1",
          display_name: "Elena Bosch",
          organisation: "Andorra Telecom",
          email: "elena@example.com",
        },
      ],
    };
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(tutorThesis)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByRole("heading", { name: "Reliable systems" })).toBeInTheDocument();
    expect(screen.getByText("Advisor or tutor acceptance")).toBeInTheDocument();
    expect(screen.queryByText("Advisor acceptance")).not.toBeInTheDocument();
    expect(screen.queryByText("Tutor acceptance")).not.toBeInTheDocument();
  });

  it("does not ask the topic owner to accept the auto-signed agreement", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByRole("heading", { name: "Reliable systems" })).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "student@example.com" }),
    ).toHaveAttribute("href", "mailto:student@example.com");
    expect(
      screen.queryByRole("link", { name: "teacher@example.com" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept agreement" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Reject thesis" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Withdraw acceptance" })).not.toBeInTheDocument();
  });

  it("shows the registrar rejection on the cancelled thesis", async () => {
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse({
          ...thesis,
          status: "CANCELLED",
          visible_state: "CLOSED",
          registrar_rejection: {
            reason: "THESIS_DATA_MISMATCH",
            notes: "The registrar rejected the inscription.",
            external_reference: "REG-REJECT-1",
            rejected_at: "2026-11-04T12:00:00Z",
          },
        }),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByText("Registrar inscription rejected")).toBeInTheDocument();
    expect(
      screen.getByText("Reason: Thesis data mismatch. The topic is published again."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept agreement" })).not.toBeInTheDocument();
  });

  it("does not offer acceptance while the Registrar's Office confirmation is pending", async () => {
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse({
          ...thesis,
          status: "PENDING_REGISTRAR_INSCRIPTION",
          visible_state: "AWAITING_INSCRIPTION",
          agreement: {
            ...thesis.agreement,
            student_accepted_at: "2026-11-04T10:00:00Z",
            approver_accepted_at: "2026-11-04T10:05:00Z",
          },
        }),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    expect(
      await screen.findByText(
        "The agreement is complete and the inscription is pending with the Registrar's Office.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept agreement" })).not.toBeInTheDocument();
  });

  it("lets a clerk create an exceptional replacement from the committee block", async () => {
    let replacementBody: unknown = null;
    const committeeThesis = {
      ...thesis,
      visible_state: "APPROVED_FOR_DEFENCE",
      committee: {
        id: "committee-1",
        status: "ACTIVE",
        created_at: "2026-11-21T10:00:00Z",
        members: [
          {
            member_id: "member-1",
            teacher_id: "teacher-1",
            display_name: "Tina Teacher",
            role: "PRESIDENT",
          },
          {
            member_id: "member-2",
            teacher_id: "teacher-2",
            display_name: "Terry Teacher",
            role: "FIRST_VOCAL",
          },
          {
            member_id: "member-3",
            teacher_id: "teacher-3",
            display_name: "Tara Teacher",
            role: "SECOND_VOCAL",
          },
        ],
      },
      defence: null,
    };
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(committeeThesis),
      ),
      route("GET", "/api/v1/committee-replacements", () =>
        jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
      ),
      route(
        "GET",
        "/api/v1/committees/committee-1/replacement-candidates",
        () =>
          jsonResponse({
            items: [
              {
                teacher_id: "teacher-9",
                display_name: "Eligible Teacher",
                email: "eligible@example.com",
              },
            ],
            total: 1,
          }),
      ),
      route(
        "POST",
        "/api/v1/committees/committee-1/replacements",
        async (request) => {
          replacementBody = await request.clone().json();
          return jsonResponse({
            id: "replacement-1",
            status: "COMPLETED",
            diagnostics: [],
          });
        },
      ),
    ]);
    renderTfe("/theses/thesis-1");

    fireEvent.click(
      await screen.findByRole("button", { name: "Exceptional replacement" }),
    );
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(
      within(dialog).getByRole("combobox", {
        name: /Requested teacher/,
      }),
    );
    const teacherSearch = await within(dialog).findByRole("combobox", {
      name: /Requested teacher/,
    });
    fireEvent.change(teacherSearch, { target: { value: "Eligible" } });
    const candidateOption = await within(dialog).findByRole(
      "option",
      { name: /Eligible Teacher/ },
      { timeout: 2000 },
    );
    fireEvent.click(candidateOption);
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "The president cannot continue." },
    });
    fireEvent.click(
      within(dialog).getByRole("button", {
        name: "Create and execute replacement",
      }),
    );
    await waitFor(() =>
      expect(replacementBody).toEqual({
        scope: "SINGLE_MEMBER",
        replaced_committee_member_id: "member-1",
        requested_teacher_id: "teacher-9",
        reason: "The president cannot continue.",
      }),
    );
    expect(
      await screen.findByText("The exceptional replacement was completed."),
    ).toBeInTheDocument();
  });

  it("explains a pending exceptional replacement and links to the queue", async () => {
    const committeeThesis = {
      ...thesis,
      visible_state: "APPROVED_FOR_DEFENCE",
      committee: {
        id: "committee-1",
        status: "ACTIVE",
        created_at: "2026-11-21T10:00:00Z",
        members: [
          {
            member_id: "member-1",
            teacher_id: "teacher-1",
            display_name: "Tina Teacher",
            role: "PRESIDENT",
          },
        ],
      },
      defence: null,
    };
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(committeeThesis),
      ),
      route("GET", "/api/v1/committee-replacements", () =>
        jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
      ),
      route(
        "GET",
        "/api/v1/committees/committee-1/replacement-candidates",
        () => jsonResponse({ items: [], total: 0 }),
      ),
      route(
        "POST",
        "/api/v1/committees/committee-1/replacements",
        () =>
          jsonResponse({
            id: "replacement-1",
            status: "PENDING",
            mode: "PRE_SCHEDULING",
            diagnostics: [
              {
                code: "COMMITTEE_REPLACEMENT_INFEASIBLE",
                attempt_id: null,
                thesis_id: "thesis-1",
                message: "No eligible teacher can replace this committee member.",
                blocking_rules: ["MAIN_AREA_COVERAGE"],
              },
            ],
          }),
      ),
    ]);
    renderTfe("/theses/thesis-1");
    fireEvent.click(
      await screen.findByRole("button", { name: "Exceptional replacement" }),
    );
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(
      within(dialog).getByRole("combobox", {
        name: /Requested teacher/,
      }),
    );
    const teacherSearch = await within(dialog).findByRole("combobox", {
      name: /Requested teacher/,
    });
    fireEvent.change(teacherSearch, { target: { value: "nobody" } });
    expect(
      await within(dialog).findByText(
        "No matches for “nobody”.",
        {},
        { timeout: 2000 },
      ),
    ).toBeInTheDocument();
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "The president cannot continue." },
    });
    fireEvent.click(
      within(dialog).getByRole("button", {
        name: "Create and execute replacement",
      }),
    );
    expect(
      await screen.findByText("Replacement not completed yet"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "The remaining committee would no longer cover the thesis’s main area.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Open replacement queue" }),
    ).toHaveAttribute(
      "href",
      "/committee-replacements?replacement=replacement-1",
    );
  });

  it("hides the exceptional replacement action from the vice-dean", async () => {
    const committeeThesis = {
      ...thesis,
      visible_state: "APPROVED_FOR_DEFENCE",
      committee: {
        id: "committee-1",
        status: "ACTIVE",
        created_at: "2026-11-21T10:00:00Z",
        members: [
          {
            member_id: "member-1",
            teacher_id: "teacher-1",
            display_name: "Tina Teacher",
            role: "PRESIDENT",
          },
        ],
      },
      defence: null,
    };
    installTfe(vicedeanSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(committeeThesis),
      ),
      route("GET", "/api/v1/committee-issues", () =>
        jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
      ),
    ]);
    renderTfe("/theses/thesis-1");
    await screen.findByText("Reliable systems");
    expect(
      screen.queryByRole("button", { name: "Exceptional replacement" }),
    ).not.toBeInTheDocument();
  });

  it("shows the single registrar actions resource to clerks", async () => {
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(
      await screen.findByRole("heading", {
        name: "Official facts for this thesis",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Inscription task" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText("No pending inscription task."),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Record eligibility" }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Confirm enrolment" }),
    ).toBeInTheDocument();
  });


  it("swaps the conditional registrar reason marker and keeps its help wired", async () => {
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1");

    const card = (
      await screen.findByRole("heading", { name: "Official eligibility" })
    ).closest("article") as HTMLElement;
    const scope = within(card);
    const result = scope.getByLabelText(/^Result\b/);
    expect(result).toBeRequired();
    expect(
      result.closest(".select-field")?.querySelector(".field-requirement"),
    ).toHaveTextContent("Required");

    fireEvent.change(result, { target: { value: "NOT_ELIGIBLE" } });
    const reasonCode = scope.getByLabelText(/^Reason code\b/);
    expect(reasonCode).toBeRequired();
    expect(
      reasonCode.closest(".select-field")?.querySelector(".field-requirement"),
    ).toHaveTextContent("Required");
    const reasonText = scope
      .getAllByLabelText(/^Reason\b/)
      .find((element) => element.tagName === "TEXTAREA") as HTMLTextAreaElement;
    const reasonMarker = () =>
      reasonText.closest(".textarea-field")?.querySelector(".field-requirement");
    expect(reasonMarker()).toHaveClass("is-optional");
    expect(reasonText).not.toBeRequired();
    expect(reasonText.getAttribute("aria-describedby")).toContain(
      "registrar-reason-text-help",
    );
    expect(
      scope.getByText(
        "Required when the reason code is OTHER; optional otherwise.",
      ),
    ).toBeInTheDocument();

    fireEvent.change(reasonCode, { target: { value: "OTHER" } });
    expect(reasonMarker()).toHaveClass("is-required");
    expect(reasonText).toBeRequired();
    expect(reasonText).toHaveAttribute("aria-required", "true");
  });

  it("renders registrar eligibility history without an invalid date", async () => {
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
      route("GET", /^\/api\/v1\/registrar\/theses\/[^/]+\/actions$/, () =>
        jsonResponse({
          thesis_id: "thesis-1",
          thesis_status: thesis.status,
          thesis_version: thesis.version,
          student_id: "student-1",
          student_registrar_user_id: "REG-1",
          degree_codes: ["GINF"],
          terms: [
            {
              id: "term-1",
              code: "T1",
              name: "First term",
              academic_year_id: "year-1",
              academic_year_code: "2026-2027",
            },
          ],
          calls: [],
          eligibility: [
            {
              id: "decision-1",
              thesis_id: "thesis-1",
              student_id: "student-1",
              result: "ELIGIBLE",
              source: "REGISTRAR_RESULT",
              reason_code: null,
              reason_text: null,
              external_reference: "REG-ELIG-1",
              decided_at: "2026-11-29T00:00:00Z",
              notified_at: null,
              event_id: "event-1",
              reconciliation_event_id: null,
              superseded_by_id: null,
              correction_reason: null,
              student_visible: true,
              version: 1,
              created_at: "2026-11-29T00:00:00Z",
              updated_at: "2026-11-29T00:00:00Z",
            },
          ],
          attempts: [],
          inscription_task: null,
          can_record_eligibility: true,
          can_correct_eligibility: true,
          can_uninscribe: false,
          can_confirm_enrolment: true,
          can_grant_eligibility: true,
          can_cancel_enrolment: true,
          can_complete_inscription: true,
        }),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    expect(
      await screen.findByRole("heading", {
        name: "Official facts for this thesis",
      }),
    ).toBeInTheDocument();
    expect(screen.getAllByText(/29 Nov 2026/).length).toBeGreaterThan(0);
    expect(screen.getByText(/REG-ELIG-1/)).toBeInTheDocument();
  });

  it("lets an administrator correct an inscription", async () => {
    let body: unknown = null;
    const inscribedActions = {
      thesis_id: "thesis-1",
      thesis_status: "INSCRIBED",
      thesis_version: 4,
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
      can_uninscribe: true,
      can_confirm_enrolment: true,
      can_grant_eligibility: true,
      can_cancel_enrolment: true,
      can_complete_inscription: true,
    };
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
      route("GET", /^\/api\/v1\/registrar\/theses\/[^/]+\/actions$/, () =>
        jsonResponse(inscribedActions),
      ),
      route("POST", /^\/api\/v1\/registrar\/theses\/[^/]+\/uninscription$/, async (request) => {
        body = await request.clone().json();
        return jsonResponse({ ...inscribedActions, thesis_status: "PENDING_REGISTRAR_INSCRIPTION", can_uninscribe: false });
      }),
    ]);
    renderTfe("/theses/thesis-1");

    const inscriptionHeading = await screen.findByRole("heading", { name: "Inscription task" });
    const card = inscriptionHeading.closest("article");
    expect(card).not.toBeNull();
    const scope = within(card as HTMLElement);

    fireEvent.change(scope.getByLabelText(/^Inscription correction reason\b/), {
      target: { value: "The inscription was recorded against the wrong thesis." },
    });
    fireEvent.click(scope.getByRole("button", { name: "Correct inscription" }));

    await waitFor(() =>
      expect(body).toEqual({
        reason: "The inscription was recorded against the wrong thesis.",
        version: 4,
      }),
    );
  });

  it("lets an administrator grant eligibility through a manual enrolment", async () => {
    let body: unknown = null;
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
      route("GET", /^\/api\/v1\/registrar\/theses\/[^/]+\/actions$/, () =>
        jsonResponse({
          thesis_id: "thesis-1",
          thesis_status: thesis.status,
          thesis_version: thesis.version,
          student_id: "student-1",
          student_registrar_user_id: "REG-1",
          degree_codes: ["GINF"],
          terms: [
            {
              id: "term-1",
              code: "T1",
              name: "First term",
              academic_year_id: "year-1",
              academic_year_code: "2026-2027",
            },
          ],
          calls: [
            {
              id: "call-1",
              term_id: "term-1",
              code: "T1-ORD",
              name: "Ordinary call",
              kind: "ORDINARY",
              enrolment_opens_at: "2026-09-01T08:00:00Z",
              enrolment_closes_at: "2026-11-30T23:59:00Z",
            },
          ],
          eligibility: [],
          attempts: [],
          inscription_task: null,
          can_record_eligibility: true,
          can_correct_eligibility: true,
          can_uninscribe: false,
          can_confirm_enrolment: true,
          can_grant_eligibility: true,
          can_cancel_enrolment: true,
          can_complete_inscription: true,
        }),
      ),
      route("POST", /^\/api\/v1\/registrar\/theses\/[^/]+\/enrolment-confirmations$/, async (request) => {
        body = await request.clone().json();
        return jsonResponse({});
      }),
    ]);
    renderTfe("/theses/thesis-1");

    const enrolmentHeading = await screen.findByRole("heading", { name: "Enrolment" });
    const card = enrolmentHeading.closest("article");
    expect(card).not.toBeNull();
    const scope = within(card as HTMLElement);

    expect(
      scope.getByText(
        "A positive standing eligibility decision effective before the call closes is required.",
      ),
    ).toBeInTheDocument();
    const grant = scope.getByRole("checkbox");
    expect(grant).toHaveAttribute("aria-required", "true");
    expect(
      grant.closest("label")?.querySelector(".field-requirement"),
    ).toHaveTextContent("Required");
    fireEvent.click(grant);
    fireEvent.change(scope.getByLabelText(/^External academic record reference\b/), {
      target: { value: "ENR-GRANT-1" },
    });
    fireEvent.change(scope.getByLabelText(/^Correction reason\b/), {
      target: { value: "The Registrar's Office confirmed the enrolment and eligibility." },
    });
    fireEvent.click(scope.getByRole("button", { name: "Confirm enrolment" }));

    await waitFor(() =>
      expect(body).toEqual({
        term_id: "term-1",
        call_id: "call-1",
        enrolment_source: "ORDINARY",
        enrolled_on: new Date().toISOString().slice(0, 10),
        external_reference: "ENR-GRANT-1",
        late_reason: null,
        correction_reason:
          "The Registrar's Office confirmed the enrolment and eligibility.",
        grant_eligibility: true,
        expected_attempt_id: null,
        notes: null,
      }),
    );
  });


  it("renders locked operational submission state in Academic facts", async () => {
    const operationalThesis = {
      ...thesis,
      status: "INSCRIBED" as const,
      visible_state: "APPROVED_FOR_DEFENCE" as const,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [
        attemptWith({
          status: "APPROVED_FOR_DEFENCE",
          approved_at: "2026-12-02T10:10:00Z",
        }),
      ],
    };
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(operationalThesis),
      ),
      route("GET", "/api/v1/attempts/attempt-1/submission", () =>
        jsonResponse({
          id: "submission-1",
          attempt_id: "attempt-1",
          status: "LOCKED",
          locked_at: "2026-12-02T10:10:00Z",
          version: 3,
          active_version: {
            id: "version-3",
            submission_id: "submission-1",
            version_number: 3,
            status: "ACTIVE",
            uploaded_by_user_id: "user-student",
            created_at: "2026-12-01T10:00:00Z",
            superseded_at: null,
            approved_at: "2026-12-02T10:10:00Z",
            files: [],
          },
          version_count: 3,
          created_at: "2026-12-01T10:00:00Z",
          updated_at: "2026-12-02T10:10:00Z",
        }),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const facts = (await screen.findByText("Academic facts")).closest(
      "section",
    ) as HTMLElement;
    expect(
      await within(facts).findByText("Locked after approval"),
    ).toBeInTheDocument();
    expect(within(facts).getByText("Active version v3")).toBeInTheDocument();
    expect(
      within(facts).getByText("Locked 2 Dec 2026, 11:10"),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Submission and review status" }),
    ).not.toBeInTheDocument();
  });

  it("shows the operational no-submission state in Academic facts", async () => {
    const operationalThesis = {
      ...thesis,
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attemptWith({ status: "UNDER_REVIEW" })],
    };
    installTfe(vicedeanSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(operationalThesis),
      ),
      route("GET", "/api/v1/attempts/attempt-1/submission", () =>
        jsonResponse(
          {
            type: "urn:tfemngr:problem:not-found",
            title: "Not found",
            status: 404,
            detail: "No submission exists",
            instance: "/api/v1/attempts/attempt-1/submission",
            code: "NOT_FOUND",
            trace_id: "trace-submission",
            errors: [],
          },
          404,
        ),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const facts = (await screen.findByText("Academic facts")).closest(
      "section",
    ) as HTMLElement;
    expect(
      await within(facts).findByText(
        "No submission has been uploaded for the current call.",
      ),
    ).toBeInTheDocument();
  });

  it("shows a localized operational facts load failure without server detail", async () => {
    const operationalThesis = {
      ...thesis,
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attemptWith({ status: "UNDER_REVIEW" })],
    };
    installTfe(clerkAdminSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(operationalThesis),
      ),
      route("GET", "/api/v1/attempts/attempt-1/submission", () =>
        jsonResponse(
          {
            type: "urn:tfemngr:problem:internal",
            title: "Internal error",
            status: 500,
            detail: "Raw submission store failure",
            instance: "/api/v1/attempts/attempt-1/submission",
            code: "INTERNAL_ERROR",
            trace_id: "trace-submission",
            errors: [],
          },
          500,
        ),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const facts = (await screen.findByText("Academic facts")).closest(
      "section",
    ) as HTMLElement;
    expect(
      await within(facts).findByText("We could not load the submission status."),
    ).toBeInTheDocument();
    expect(
      within(facts).queryByText(/Raw submission store failure/),
    ).not.toBeInTheDocument();
  });

  it("does not add operational Submission facts for teachers", async () => {
    const teacherThesis = {
      ...thesis,
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attemptWith({ status: "UNDER_REVIEW" })],
    };
    const mock = installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(teacherThesis),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const facts = (await screen.findByText("Academic facts")).closest(
      "section",
    ) as HTMLElement;
    expect(within(facts).queryByText("Submission")).not.toBeInTheDocument();
    expect(
      mock.mock.calls.some(([input]) =>
        String(input).includes("/api/v1/attempts/attempt-1/submission"),
      ),
    ).toBe(false);
  });

  it("renders operational submission copy in Catalan", async () => {
    const catalanClerkSession = {
      ...clerkAdminSession,
      user: { ...clerkAdminSession.user, locale: "ca" as const },
    };
    const operationalThesis = {
      ...thesis,
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attemptWith({ status: "UNDER_REVIEW" })],
    };
    installTfe(catalanClerkSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(operationalThesis),
      ),
      route("GET", "/api/v1/attempts/attempt-1/submission", () =>
        jsonResponse({
          id: "submission-1",
          attempt_id: "attempt-1",
          status: "LOCKED",
          locked_at: "2026-12-02T10:10:00Z",
          version: 2,
          active_version: {
            id: "version-2",
            submission_id: "submission-1",
            version_number: 2,
            status: "ACTIVE",
            uploaded_by_user_id: "user-student",
            created_at: "2026-12-01T10:00:00Z",
            superseded_at: null,
            approved_at: "2026-12-02T10:10:00Z",
            files: [],
          },
          version_count: 2,
          created_at: "2026-12-01T10:00:00Z",
          updated_at: "2026-12-02T10:10:00Z",
        }),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const facts = (await screen.findByText("Dades acadèmiques")).closest(
      "section",
    ) as HTMLElement;
    expect(within(facts).getByText("Lliurament")).toBeInTheDocument();
    expect(
      await within(facts).findByText("Bloquejat després de l'aprovació"),
    ).toBeInTheDocument();
    expect(
      within(facts).getByText("Versió activa v2"),
    ).toBeInTheDocument();
    expect(within(facts).getByText(/Bloquejat el /)).toBeInTheDocument();
  });


  it("renders full enrolment metadata and separates thesis status", async () => {
    const detailedThesis = {
      ...thesis,
      status: "INSCRIBED" as const,
      visible_state: "APPROVED_FOR_DEFENCE" as const,
      enrolment: {
        attempt_id: "attempt-1",
        source: "LATE_ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T2",
        term_name: "Human fixture second term",
        academic_year_code: "2026-2027",
      },
      attempts: [attemptWith({ status: "APPROVED_FOR_DEFENCE" })],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(detailedThesis),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const facts = (await screen.findByText("Academic facts")).closest(
      "section",
    ) as HTMLElement;
    const enrolmentRow = within(facts)
      .getByText("Enrolment")
      .closest("div") as HTMLElement;
    expect(enrolmentRow).toHaveTextContent("Ordinary enrolment · HV-ORD");
    expect(enrolmentRow).toHaveTextContent("Human fixture ordinary call");
    expect(enrolmentRow).toHaveTextContent(
      "HV-T2 · Human fixture second term · 2026-2027",
    );
    expect(enrolmentRow).toHaveTextContent("Confirmed 21 Nov 2026, 11:00");
    expect(
      within(enrolmentRow).queryByText(/Approved for defence/),
    ).not.toBeInTheDocument();
    const thesisStatusRow = within(facts)
      .getByText("Thesis status")
      .closest("div") as HTMLElement;
    expect(thesisStatusRow).toHaveTextContent("Approved for defence");
  });

  it.each([
    ["ENROLLED", "Enrolled", "SUBMISSION_PENDING"],
    ["UNDER_REVIEW", "Under review", "UNDER_REVIEW"],
    ["APPROVED_FOR_DEFENCE", "Approved for defence", "APPROVED_FOR_DEFENCE"],
    ["DEFENDED", "Defended", "DEFENDED"],
    ["EXPIRED", "Expired", "CLOSED"],
    ["CLOSED", "Closed", "CLOSED"],
    ["CANCELLED", "Cancelled", "CLOSED"],
  ] as const)(
    "shows %s only as Thesis status",
    async (status, label, visibleState) => {
      const statusThesis = {
        ...thesis,
        status: "INSCRIBED" as const,
        visible_state: visibleState,
        enrolment: {
          attempt_id: "attempt-1",
          source: "ORDINARY" as const,
          enrolment_confirmed_at: "2026-11-21T10:00:00Z",
          call_code: "HV-ORD",
          call_name: "Human fixture ordinary call",
          call_kind: "ORDINARY" as const,
          term_code: "HV-T1",
          term_name: "Human fixture current term",
          academic_year_code: "2026-2027",
        },
        attempts: [attemptWith({ status })],
      };
      installTfe(teacherSession, [
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(statusThesis),
        ),
      ]);
      renderTfe("/theses/thesis-1");

      const facts = (await screen.findByText("Academic facts")).closest(
        "section",
      ) as HTMLElement;
      const enrolmentRow = within(facts)
        .getByText("Enrolment")
        .closest("div") as HTMLElement;
      expect(enrolmentRow).toHaveTextContent("Ordinary enrolment · HV-ORD");
      expect(
        within(enrolmentRow).queryByText(label, { exact: true }),
      ).not.toBeInTheDocument();
      const thesisStatusRow = within(facts)
        .getByText("Thesis status")
        .closest("div") as HTMLElement;
      expect(thesisStatusRow).toHaveTextContent(label);
    },
  );

  it("renders enrolment metadata and thesis status in Catalan", async () => {
    const catalanTeacherSession = {
      ...teacherSession,
      user: { ...teacherSession.user, locale: "ca" as const },
    };
    const catalanThesis = {
      ...thesis,
      status: "INSCRIBED" as const,
      visible_state: "UNDER_REVIEW" as const,
      enrolment: {
        attempt_id: "attempt-1",
        source: "ORDINARY" as const,
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        call_code: "HV-ORD",
        call_name: "Human fixture ordinary call",
        call_kind: "ORDINARY" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
      },
      attempts: [attemptWith({ status: "UNDER_REVIEW" })],
    };
    installTfe(catalanTeacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(catalanThesis),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    const facts = (await screen.findByText("Dades acadèmiques")).closest(
      "section",
    ) as HTMLElement;
    const enrolmentRow = within(facts)
      .getByText("Matrícula")
      .closest("div") as HTMLElement;
    expect(enrolmentRow).toHaveTextContent("Matrícula ordinària · HV-ORD");
    expect(enrolmentRow).toHaveTextContent("Human fixture ordinary call");
    expect(enrolmentRow).toHaveTextContent(
      "HV-T1 · Human fixture current term · 2026-2027",
    );
    expect(enrolmentRow).toHaveTextContent(
      "Confirmada el 21 de nov. 2026, 11:00",
    );
    const thesisStatusRow = within(facts)
      .getByText("Estat del treball")
      .closest("div") as HTMLElement;
    expect(thesisStatusRow).toHaveTextContent("En revisió");
  });


  it("uses Panel title headings across thesis detail panels", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1");

    for (const name of [
      "Thesis state",
      "Reliable systems",
      "Academic facts",
      "Registered stamps",
    ]) {
      expect(
        await screen.findByRole("heading", { level: 2, name }),
      ).toBeInTheDocument();
    }
    expect(
      screen.queryByRole("heading", { level: 3, name: "Academic facts" }),
    ).not.toBeInTheDocument();
  });

});
