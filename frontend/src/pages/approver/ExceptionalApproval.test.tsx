import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes, listRoute } from "../../test/api";
import { makeThesis } from "../../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../../test/http";
import { renderRoute } from "../../test/renderRoute";
import { teacherSession, vicedeanSession } from "../tfe/testSupport";

const version = {
  id: "version-1",
  submission_id: "submission-1",
  version_number: 2,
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
      display_filename: "ada-student_reliable-systems_hv-ord_v2.pdf",
      media_type: "application/pdf",
      size_bytes: 1200,
      sha256: "a".repeat(64),
      created_at: "2026-12-01T10:00:00Z",
    },
  ],
};

const scheme = {
  id: "scheme-active",
  level: "UNDERGRADUATE",
  version_number: 1,
  status: "ACTIVE",
  advisor_rubric_title: "Advisor rubric",
  advisor_dimension_count: 2,
  version: 2,
  created_at: "2026-11-01T10:00:00Z",
  updated_at: "2026-11-01T10:00:00Z",
  activated_at: "2026-11-01T10:00:00Z",
  retired_at: null,
  created_by_user_id: "user-clerkadmin",
  activated_by_user_id: "user-clerkadmin",
  retired_by_user_id: null,
  advisor_weight_percent: null,
  committee_weight_percent: null,
  honors_threshold: null,
  rounding_rule: null,
  advisor_rubric: {
    id: "rubric-1",
    kind: "ADVISOR",
    title: "Advisor rubric",
    version: 1,
    dimensions: [
      {
        id: "dimension-1",
        position: 1,
        title: "Analysis",
        description: "Analyse the problem",
        weight_percent: 60,
      },
      {
        id: "dimension-2",
        position: 2,
        title: "Writing",
        description: "Write clearly",
        weight_percent: 40,
      },
    ],
  },
  committee_rubric: null,
};

function attempt() {
  return {
    id: "attempt-1",
    thesis_id: "thesis-1",
    student_id: "student-1",
    term_id: "term-1",
    term_enrolment_id: "term-enrolment-1",
    call_id: "call-1",
    status: "EXPIRED",
    version: 3,
    enrolment_source: "ORDINARY",
    enrolment_confirmed_at: "2026-11-21T10:00:00Z",
    additional_call_eligible_at: "2026-12-01T10:00:00Z",
    cancellation_reason: null,
    submitted_at: "2026-12-01T10:00:00Z",
    approved_at: null,
    expired_at: "2026-12-02T10:00:00Z",
    expiry_reason: "DEADLINE_PASSED",
    defended_at: null,
    closed_at: null,
    close_reason: null,
    cancelled_at: null,
    created_at: "2026-11-21T10:00:00Z",
    updated_at: "2026-12-02T10:00:00Z",
    registrar_event_id: "event-1",
    academic_record_reference: null,
    late_confirmation_reference: null,
    late_reason: null,
    term_outcome: null,
  };
}

function thesis() {
  return makeThesis({ id: "thesis-1", title: "Reliable systems" });
}

function exceptionResult(overrides: Record<string, unknown> = {}) {
  return {
    submission_id: "submission-1",
    attempt_id: "attempt-1",
    version_id: "version-1",
    approval_kind: "EXCEPTIONAL",
    approved_at: "2026-12-20T12:00:00Z",
    previous_attempt_status: "EXPIRED",
    attempt_status: "APPROVED_FOR_DEFENCE",
    submission_status: "LOCKED",
    version: { ...version, approved_at: "2026-12-20T12:00:00Z" },
    checks: [],
    evaluation: null,
    private_notice: null,
    exceptional_approval: {
      id: "exp-1",
      attempt_id: "attempt-1",
      submission_version_id: "version-1",
      approved_by_user_id: "user-vicedean",
      original_approver_teacher_id: "teacher-1",
      reason_category: "CONFLICT_OF_INTEREST",
      reason: "Approver declared a conflict",
      previous_attempt_status: "EXPIRED",
      previous_additional_call_eligible_at: "2026-12-01T10:00:00Z",
      submission_deadline: "2026-12-01T10:00:00Z",
      deadline_override: true,
      approved_at: "2026-12-20T12:00:00Z",
      created_at: "2026-12-20T12:00:00Z",
      ...overrides,
    },
  };
}

function baseRoutes(extra: ReturnType<typeof route>[] = []) {
  return appRoutes(vicedeanSession, [
    ...extra,
    listRoute("/api/v1/me/committees"),
    listRoute("/api/v1/topic-requests"),
    listRoute("/api/v1/confidentiality-requests"),
    listRoute("/api/v1/committee-issues"),
  ]);
}

describe("exceptional Academic Administration approval", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("requires a reason, records missing checks and rubric, and shows the audit result", async () => {
    const bodies: unknown[] = [];
    installFetchMock(
      baseRoutes([
        route("GET", "/api/v1/submission-versions/version-1/exceptional-review", () =>
          jsonResponse({
            attempt_id: "attempt-1",
            attempt_status: "EXPIRED",
            attempt_version: 3,
            submission_id: "submission-1",
            version,
            submission_deadline: "2026-12-01T10:00:00Z",
            deadline_override: true,
            checks: [],
            missing_check_types: ["PLAGIARISM", "FORMAT"],
            evaluation: null,
            evaluation_reusable: false,
            private_notice: null,
            private_notice_reusable: false,
            original_approver_teacher_id: "teacher-1",
            original_approver_display_name: "Terry Teacher",
            can_approve: true,
          }),
        ),
        route("GET", "/api/v1/attempts/attempt-1", () => jsonResponse(attempt())),
        route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis())),
        route("GET", "/api/v1/evaluation-schemes", () =>
          jsonResponse({ items: [scheme], total: 1, limit: 1, offset: 0 }),
        ),
        route("GET", "/api/v1/evaluation-schemes/scheme-active", () =>
          jsonResponse(scheme),
        ),
        route(
          "POST",
          "/api/v1/submission-versions/version-1/exceptional-approval",
          async (request) => {
            bodies.push(await request.clone().json());
            return jsonResponse(exceptionResult());
          },
        ),
      ]),
    );

    renderRoute(
      "/submission-versions/version-1/exceptional-approval?from=overview&tab=theses",
    );

    expect(await screen.findByText("Plagiarism declaration")).toBeInTheDocument();
    await waitFor(() =>
      expect(
        screen.getByRole("link", { name: "Back to thesis" }),
      ).toHaveAttribute("href", "/theses/thesis-1?from=overview&tab=theses"),
    );
    const plagiarismCard = screen
      .getByText("Plagiarism declaration")
      .closest("article") as HTMLElement;
    const formatCard = screen
      .getByText("Format declaration")
      .closest("article") as HTMLElement;
    expect(plagiarismCard.querySelector(".status-badge")).toBeNull();
    expect(formatCard.querySelector(".status-badge")).toBeNull();
    expect(
      within(plagiarismCard).queryByText("No issue found"),
    ).not.toBeInTheDocument();
    expect(within(formatCard).queryByText("Passed")).not.toBeInTheDocument();
    expect(
      screen.getByText(/ada-student_reliable-systems_hv-ord_v2\.pdf/),
    ).toBeInTheDocument();
    expect(screen.queryByText(/thesis\.pdf/)).not.toBeInTheDocument();
    expect(
      screen.getByText(
        "The submission deadline has passed. This exceptional approval records a deadline override.",
      ),
    ).toBeInTheDocument();
    expect(await screen.findByText("1. Analysis")).toBeInTheDocument();
    expect(screen.getByText("2. Writing")).toBeInTheDocument();
    const facts = screen
      .getByText("Submission deadline")
      .closest("dl") as HTMLElement;
    expect(within(facts).getByText(/Expired/)).toBeInTheDocument();
    expect(within(facts).getByText("Terry Teacher")).toBeInTheDocument();
    expect(within(facts).queryByText("teacher-1")).not.toBeInTheDocument();
    expect(within(facts).queryByText("Attempt status")).not.toBeInTheDocument();
    expect(screen.queryByText("All required")).not.toBeInTheDocument();
    expect(screen.getAllByText("Required").length).toBeGreaterThanOrEqual(3);
    expect(screen.getAllByText("Optional").length).toBeGreaterThanOrEqual(3);
    expect(
      screen.getByLabelText(/^Notes · Plagiarism declaration/),
    ).toHaveAttribute("maxLength", "300");
    expect(screen.getByLabelText(/^Notes · Format declaration/)).toHaveAttribute(
      "maxLength",
      "300",
    );
    expect(screen.getByLabelText(/^Reason ·/)).toHaveAttribute("maxLength", "300");
    expect(screen.getByRole("textbox", { name: /^Notice text/ })).toHaveAttribute(
      "maxLength",
      "2500",
    );
    expect(screen.getAllByText("Up to 300 characters.").length).toBeGreaterThanOrEqual(
      3,
    );
    expect(
      screen.getByText("Line breaks are preserved. Up to 2,500 characters."),
    ).toBeInTheDocument();
    const plagiarismCheckbox = screen.getByRole("checkbox", {
      name: /I confirm the plagiarism check found no issue/i,
    });
    const formatCheckbox = screen.getByRole("checkbox", {
      name: /I confirm the format check passed/i,
    });
    expect(plagiarismCheckbox).not.toBeChecked();
    expect(formatCheckbox).not.toBeChecked();

    fireEvent.click(screen.getByRole("button", { name: "Approve exceptionally" }));
    expect(
      await screen.findByText("Enter the reason for exceptional approval."),
    ).toBeInTheDocument();
    expect(plagiarismCheckbox).toHaveAttribute("aria-invalid", "true");
    expect(formatCheckbox).toHaveAttribute("aria-invalid", "true");
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/^Reason category\b/), {
      target: { value: "CONFLICT_OF_INTEREST" },
    });
    fireEvent.change(screen.getByLabelText(/^Reason ·/), {
      target: { value: "  Approver declared a conflict  " },
    });
    fireEvent.change(
      screen.getByLabelText(/^Notes · Plagiarism declaration/),
      { target: { value: "Checked manually" } },
    );
    fireEvent.change(screen.getByLabelText(/^Notes · Format declaration/), {
      target: { value: "Format checked" },
    });
    const analysisInput = screen.getByLabelText(/^Analysis Score \(0\.00–10\.00\)/);
    const writingInput = screen.getByLabelText(/^Writing Score \(0\.00–10\.00\)/);
    const fieldError = (input: HTMLElement) => {
      const errorId = input.getAttribute("aria-describedby");
      return errorId ? document.getElementById(errorId)?.textContent : null;
    };
    expect(analysisInput).toHaveAttribute("type", "text");
    expect(analysisInput).toHaveAttribute("inputmode", "decimal");
    fireEvent.change(analysisInput, { target: { value: "10.01" } });
    expect(analysisInput).toHaveAttribute("aria-invalid", "true");
    expect(fieldError(analysisInput)).toBe(
      "Use a score between 0.00 and 10.00.",
    );
    fireEvent.change(analysisInput, { target: { value: "8.123" } });
    expect(analysisInput).toHaveAttribute("aria-invalid", "true");
    expect(fieldError(analysisInput)).toBe("Use at most two decimals.");
    fireEvent.change(analysisInput, { target: { value: "abc" } });
    expect(analysisInput).toHaveAttribute("aria-invalid", "true");
    expect(fieldError(analysisInput)).toBe(
      "Enter a numeric score between 0.00 and 10.00.",
    );
    fireEvent.change(analysisInput, { target: { value: "10.01" } });
    expect(fieldError(analysisInput)).toBe(
      "Use a score between 0.00 and 10.00.",
    );
    fireEvent.change(writingInput, { target: { value: "7.25" } });
    expect(writingInput).not.toHaveAttribute("aria-invalid");
    fireEvent.change(writingInput, { target: { value: "" } });
    expect(writingInput).not.toHaveAttribute("aria-invalid");
    expect(
      screen.queryByText("Enter a score from 0.00 to 10.00."),
    ).not.toBeInTheDocument();
    fireEvent.change(writingInput, { target: { value: "7.25" } });
    fireEvent.change(screen.getByRole("textbox", { name: /^Notice text/ }), {
      target: { value: "Context for the committee" },
    });

    fireEvent.click(screen.getByRole("button", { name: "Approve exceptionally" }));
    expect(
      await screen.findAllByText("Confirm this declaration before approving."),
    ).toHaveLength(2);
    expect(
      screen.getByText(
        "Confirm this declaration before approving: Plagiarism declaration",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Confirm this declaration before approving: Format declaration",
      ),
    ).toBeInTheDocument();
    expect(plagiarismCheckbox).toHaveAttribute("aria-invalid", "true");
    expect(formatCheckbox).toHaveAttribute("aria-invalid", "true");
    expect(analysisInput).toHaveAttribute("aria-invalid", "true");
    expect(fieldError(analysisInput)).toBe(
      "Use a score between 0.00 and 10.00.",
    );
    expect(
      screen.getByText("1. Analysis: Use a score between 0.00 and 10.00."),
    ).toBeInTheDocument();
    expect(bodies).toHaveLength(0);
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();

    fireEvent.click(plagiarismCheckbox);
    fireEvent.click(formatCheckbox);
    expect(plagiarismCheckbox).not.toHaveAttribute("aria-invalid");
    expect(formatCheckbox).not.toHaveAttribute("aria-invalid");
    fireEvent.change(analysisInput, { target: { value: "8,50" } });
    expect(analysisInput).not.toHaveAttribute("aria-invalid");
    expect(fieldError(analysisInput)).toBeNull();
    fireEvent.click(screen.getByRole("button", { name: "Approve exceptionally" }));
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Approve exceptionally" }),
    );

    await waitFor(() => expect(bodies).toHaveLength(1));
    expect(bodies[0]).toEqual({
      reason_category: "CONFLICT_OF_INTEREST",
      reason: "Approver declared a conflict",
      expected_attempt_version: 3,
      checks: [
        {
          check_type: "PLAGIARISM",
          outcome: "NO_ISSUE",
          notes: "Checked manually",
        },
        { check_type: "FORMAT", outcome: "PASSED", notes: "Format checked" },
      ],
      evaluation: {
        scores: [
          { dimension_id: "dimension-1", score: "8.50" },
          { dimension_id: "dimension-2", score: "7.25" },
        ],
      },
      private_notice: "Context for the committee",
    });

    expect(
      await screen.findByRole("heading", {
        level: 2,
        name: "Exceptional approval recorded",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("exp-1")).toBeInTheDocument();
    expect(screen.getByText("Conflict of interest")).toBeInTheDocument();
    expect(screen.getByText("Approver declared a conflict")).toBeInTheDocument();
    expect(screen.getByText("Previous submission status")).toBeInTheDocument();
    expect(screen.getByText("Expired")).toBeInTheDocument();
    expect(screen.getByText("Yes")).toBeInTheDocument();
    expect(screen.getByText("Exceptional approval recorded.")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Back to thesis" }),
    ).toHaveAttribute("href", "/theses/thesis-1?from=overview&tab=theses");
  });

  it("shows a localized fallback when no original approver is recorded", async () => {
    installFetchMock(
      baseRoutes([
        route("GET", "/api/v1/submission-versions/version-1/exceptional-review", () =>
          jsonResponse({
            attempt_id: "attempt-1",
            attempt_status: "UNDER_REVIEW",
            attempt_version: 3,
            submission_id: "submission-1",
            version,
            submission_deadline: "2099-12-01T10:00:00Z",
            deadline_override: false,
            checks: [],
            missing_check_types: [],
            evaluation: null,
            evaluation_reusable: true,
            private_notice: null,
            private_notice_reusable: false,
            original_approver_teacher_id: null,
            original_approver_display_name: null,
            can_approve: true,
          }),
        ),
        route("GET", "/api/v1/attempts/attempt-1", () => jsonResponse(attempt())),
        route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis())),
      ]),
    );

    renderRoute("/submission-versions/version-1/exceptional-approval");

    expect(await screen.findByText("Original approver")).toBeInTheDocument();
    const facts = screen
      .getByText("Original approver")
      .closest("dl") as HTMLElement;
    expect(within(facts).getByText("Not recorded")).toBeInTheDocument();
    expect(within(facts).getByText(/Under review/)).toBeInTheDocument();
    expect(within(facts).queryByText("—")).not.toBeInTheDocument();
    expect(screen.queryByText(/Attempt status/)).not.toBeInTheDocument();
  });

  it("reuses valid checks, evaluation and notice and records only missing declarations", async () => {
    const bodies: unknown[] = [];
    const reusableEvaluation = {
      id: "evaluation-1",
      submission_version_id: "version-1",
      evaluation_scheme_id: "scheme-active",
      scheme_level: "UNDERGRADUATE",
      scheme_version_number: 1,
      rubric_id: "rubric-1",
      status: "COMPLETED",
      dimensions: [
        {
          dimension_id: "dimension-1",
          position: 1,
          title: "Analysis",
          description: "Analyse the problem",
          weight_percent: 100,
          score: "8.00",
        },
      ],
      score: "8.00",
      created_by_user_id: "user-teacher",
      updated_by_user_id: "user-teacher",
      completed_by_user_id: "user-teacher",
      frozen_by_user_id: null,
      exceptional_approval_id: null,
      version: 2,
      completed_at: "2026-12-02T10:00:00Z",
      frozen_at: null,
      created_at: "2026-12-02T10:00:00Z",
      updated_at: "2026-12-02T10:00:00Z",
    };
    installFetchMock(
      baseRoutes([
        route("GET", "/api/v1/submission-versions/version-1/exceptional-review", () =>
          jsonResponse({
            attempt_id: "attempt-1",
            attempt_status: "UNDER_REVIEW",
            attempt_version: 4,
            submission_id: "submission-1",
            version,
            submission_deadline: "2099-12-01T10:00:00Z",
            deadline_override: false,
            checks: [
              {
                id: "check-1",
                submission_version_id: "version-1",
                check_type: "PLAGIARISM",
                outcome: "NO_ISSUE",
                notes: "Existing check",
                recorded_by_user_id: "user-teacher",
                recorded_at: "2026-12-02T10:00:00Z",
                recording_mode: "NORMAL",
                exceptional_approval_id: null,
                version: 1,
                created_at: "2026-12-02T10:00:00Z",
                updated_at: "2026-12-02T10:00:00Z",
              },
            ],
            missing_check_types: ["FORMAT"],
            evaluation: reusableEvaluation,
            evaluation_reusable: true,
            private_notice: {
              id: "notice-1",
              submission_version_id: "version-1",
              content: "Existing committee context\nSecond line for the committee",
              created_by_user_id: "user-teacher",
              updated_by_user_id: "user-teacher",
              recording_mode: "NORMAL",
              exceptional_approval_id: null,
              frozen_at: null,
              frozen_by_user_id: null,
              version: 1,
              created_at: "2026-12-02T10:00:00Z",
              updated_at: "2026-12-02T10:00:00Z",
            },
            private_notice_reusable: true,
            original_approver_teacher_id: "teacher-1",
            original_approver_display_name: "Terry Teacher",
            can_approve: true,
          }),
        ),
        route("GET", "/api/v1/attempts/attempt-1", () =>
          jsonResponse({ ...attempt(), status: "UNDER_REVIEW", version: 4 }),
        ),
        route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis())),
        route(
          "POST",
          "/api/v1/submission-versions/version-1/exceptional-approval",
          async (request) => {
            bodies.push(await request.clone().json());
            return jsonResponse(
              exceptionResult({
                reason_category: "ADMINISTRATIVE_CONTINGENCY",
                reason: "Administrative delay",
                previous_attempt_status: "UNDER_REVIEW",
                deadline_override: false,
              }),
            );
          },
        ),
      ]),
    );

    renderRoute("/submission-versions/version-1/exceptional-approval");

    expect(
      await screen.findByRole("heading", {
        name: "Existing valid advisor evaluation",
      }),
    ).toBeInTheDocument();
    const reusableNotice = screen.getByText(/Existing committee context/);
    expect(reusableNotice).toHaveClass("readonly-note");
    expect(reusableNotice.textContent).toBe(
      "Existing committee context\nSecond line for the committee",
    );
    expect(screen.queryByLabelText("Notice text")).not.toBeInTheDocument();
    expect(screen.getByText(/Existing check/)).toHaveClass("readonly-note");
    expect(screen.getByText("Existing check").closest("li")).toHaveTextContent(
      "Plagiarism declaration · No issue found",
    );
    const formatCard = screen
      .getByText("Format declaration")
      .closest("article") as HTMLElement;
    expect(formatCard.querySelector(".status-badge")).toBeNull();
    expect(within(formatCard).queryByText("Passed")).not.toBeInTheDocument();
    expect(screen.queryAllByRole("spinbutton")).toHaveLength(0);

    fireEvent.change(screen.getByLabelText(/^Reason category\b/), {
      target: { value: "ADMINISTRATIVE_CONTINGENCY" },
    });
    fireEvent.change(screen.getByLabelText(/^Reason ·/), {
      target: { value: "Administrative delay" },
    });
    fireEvent.change(screen.getByLabelText(/^Notes · Format declaration/), {
      target: { value: "Format verified" },
    });
    fireEvent.click(
      screen.getByRole("checkbox", {
        name: /I confirm the format check passed/i,
      }),
    );
    fireEvent.click(screen.getByRole("button", { name: "Approve exceptionally" }));
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Approve exceptionally" }),
    );

    await waitFor(() => expect(bodies).toHaveLength(1));
    expect(bodies[0]).toEqual({
      reason_category: "ADMINISTRATIVE_CONTINGENCY",
      reason: "Administrative delay",
      expected_attempt_version: 4,
      checks: [
        { check_type: "FORMAT", outcome: "PASSED", notes: "Format verified" },
      ],
      evaluation: null,
      private_notice: null,
    });
  });

  it("formats reusable evaluation scores with the Catalan decimal separator", async () => {
    const catalanSession = {
      ...vicedeanSession,
      user: { ...vicedeanSession.user, locale: "ca" as const },
    };
    const reusableEvaluation = {
      id: "evaluation-1",
      submission_version_id: "version-1",
      evaluation_scheme_id: "scheme-active",
      scheme_level: "UNDERGRADUATE",
      scheme_version_number: 1,
      rubric_id: "rubric-1",
      status: "COMPLETED",
      dimensions: [
        {
          dimension_id: "dimension-1",
          position: 1,
          title: "Analysis",
          description: "Analyse the problem",
          weight_percent: 100,
          score: "8.00",
        },
      ],
      score: "8.00",
      created_by_user_id: "user-teacher",
      updated_by_user_id: "user-teacher",
      completed_by_user_id: "user-teacher",
      frozen_by_user_id: null,
      exceptional_approval_id: null,
      version: 2,
      completed_at: "2026-12-02T10:00:00Z",
      frozen_at: null,
      created_at: "2026-12-02T10:00:00Z",
      updated_at: "2026-12-02T10:00:00Z",
    };
    installFetchMock(
      appRoutes(catalanSession, [
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
        listRoute("/api/v1/confidentiality-requests"),
        listRoute("/api/v1/committee-issues"),
        route(
          "GET",
          "/api/v1/submission-versions/version-1/exceptional-review",
          () =>
            jsonResponse({
              attempt_id: "attempt-1",
              attempt_status: "UNDER_REVIEW",
              attempt_version: 4,
              submission_id: "submission-1",
              version,
              submission_deadline: "2099-12-01T10:00:00Z",
              deadline_override: false,
              checks: [],
              missing_check_types: [],
              evaluation: reusableEvaluation,
              evaluation_reusable: true,
              private_notice: null,
              private_notice_reusable: true,
              original_approver_teacher_id: "teacher-1",
              original_approver_display_name: "Terry Teacher",
              can_approve: true,
            }),
        ),
        route("GET", "/api/v1/attempts/attempt-1", () =>
          jsonResponse({ ...attempt(), status: "UNDER_REVIEW", version: 4 }),
        ),
        route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis())),
      ]),
    );

    renderRoute("/submission-versions/version-1/exceptional-approval");
    await screen.findByText(/Avaluació vàlida existent/);
    expect(screen.getAllByText(/8,00/).length).toBeGreaterThanOrEqual(2);
    expect(screen.queryByText(/8\.00/)).not.toBeInTheDocument();
  });

  it("is hidden from non-vice-dean roles at the route guard", async () => {
    let requested = false;
    const mock = installFetchMock(
      appRoutes(teacherSession, [
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
        route(
          "GET",
          "/api/v1/submission-versions/version-1/exceptional-review",
          () => {
            requested = true;
            return jsonResponse({}, 500);
          },
        ),
      ]),
    );

    renderRoute("/submission-versions/version-1/exceptional-approval");

    expect(
      await screen.findByRole("heading", {
        name: "Not available for this account",
      }),
    ).toBeInTheDocument();
    expect(requested).toBe(false);
    expect(
      mock.mock.calls.some(([input]) =>
        String(input).includes("/exceptional-review"),
      ),
    ).toBe(false);
  });
});
