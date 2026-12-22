import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes, listRoute } from "../../test/api";
import { makeThesis } from "../../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../../test/http";
import { renderRoute } from "../../test/renderRoute";
import { teacherSession } from "../tfe/testSupport";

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

function approvalBase(thesisTitle = "Reliable systems") {
  return makeThesis({
    id: "thesis-1",
    title: thesisTitle,
    status: "INSCRIBED",
    registrar_confirmed_at: "2026-11-12T10:00:00Z",
    visible_state: "UNDER_REVIEW",
  });
}

describe("approver review queue and review workspace", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("lists assigned submissions and links to the review", async () => {
    installFetchMock(
      appRoutes(teacherSession, [
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
        route("GET", "/api/v1/approver/submissions", () =>
          jsonResponse({
            items: [
              {
                attempt_id: "attempt-1",
                submission_id: "submission-1",
                submission_version_id: "version-1",
                version_number: 2,
                thesis_id: "thesis-1",
                thesis_title: "Reliable systems",
                student_id: "student-1",
                student_display_name: "Ada Student",
                degree_code: "GINF",
                degree_level: "UNDERGRADUATE",
                call_id: "call-1",
                call_code: "HV-ORD",
                call_kind: "ORDINARY",
                submission_deadline: "2027-05-01T10:00:00Z",
                checks_complete: false,
                evaluation_status: null,
                private_notice_present: false,
              },
            ],
            total: 1,
            limit: 25,
            offset: 0,
          }),
        ),
      ]),
    );
    renderRoute("/approver/submissions");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Submissions to review", level: 2 }),
    ).toBeInTheDocument();
    expect(screen.getByText("Ada Student")).toBeInTheDocument();
    const reviewLink = screen.getByRole("link", {
      name: "Review submission by Ada Student",
    });
    expect(reviewLink).toHaveAttribute("href", "/approver/submissions/version-1");
    const nav = screen.getByRole("navigation", { name: "Primary" });
    const queueLink = within(nav).getByRole("link", {
      name: /Submissions to review/,
    });
    expect(queueLink).toHaveAttribute("href", "/approver/submissions");
    expect(within(queueLink).getByText("1")).toHaveClass("nav-count");
  });

  it("saves checks, rubric evaluation, private notice and approves with confirmation", async () => {
    const attemptVersion = 4;
    let checks: Array<Record<string, unknown>> = [];
    let evaluation: Record<string, unknown> | null = null;
    let notice: Record<string, unknown> | null = null;
    let reviewLoads = 0;
    const checkBodies: unknown[] = [];
    const evaluationBodies: unknown[] = [];
    const submitBodies: unknown[] = [];
    const noticeBodies: unknown[] = [];
    const approvalBodies: unknown[] = [];

    function reviewPayload() {
      const completedCheckTypes = new Set(
        checks.map((check) => String(check.check_type)),
      );
      return {
        attempt_id: "attempt-1",
        submission_id: "submission-1",
        attempt_status: "UNDER_REVIEW",
        submission_status: "OPEN",
        submission_deadline: "2027-05-01T10:00:00Z",
        version,
        checks,
        evaluation,
        private_notice: notice,
        can_edit: true,
        can_approve:
          completedCheckTypes.has("PLAGIARISM") &&
          completedCheckTypes.has("FORMAT") &&
          evaluation?.status === "COMPLETED",
      };
    }

    installFetchMock(
      appRoutes(teacherSession, [
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
        route("GET", "/api/v1/submission-versions/version-1/review", () => {
          reviewLoads += 1;
          return jsonResponse(reviewPayload());
        }),
        route("GET", "/api/v1/attempts/attempt-1", () =>
          jsonResponse({
            id: "attempt-1",
            thesis_id: "thesis-1",
            student_id: "student-1",
            term_id: "term-1",
            term_enrolment_id: "enrolment-1",
            call_id: "call-1",
            status: "UNDER_REVIEW",
            version: attemptVersion,
            enrolment_source: "ORDINARY",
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
          }),
        ),
        route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(approvalBase())),
        route("GET", "/api/v1/evaluation-schemes", () =>
          jsonResponse({ items: [scheme], total: 1, limit: 1, offset: 0 }),
        ),
        route("GET", "/api/v1/evaluation-schemes/scheme-active", () =>
          jsonResponse(scheme),
        ),
        route("POST", "/api/v1/submission-versions/version-1/checks", async (request) => {
          const body = (await request.clone().json()) as Record<string, unknown>;
          checkBodies.push(body);
          const row = {
            id: `check-${String(body.check_type)}`,
            submission_version_id: "version-1",
            check_type: body.check_type,
            outcome: body.outcome,
            notes: body.notes ?? null,
            recorded_by_user_id: "user-teacher",
            recorded_at: "2026-12-02T10:00:00Z",
            recording_mode: "NORMAL",
            exceptional_approval_id: null,
            version: 1,
            created_at: "2026-12-02T10:00:00Z",
            updated_at: "2026-12-02T10:00:00Z",
          };
          checks = [...checks.filter((item) => item.check_type !== body.check_type), row];
          return jsonResponse(row);
        }),
        route("PUT", "/api/v1/submission-versions/version-1/evaluation", async (request) => {
          const body = (await request.clone().json()) as {
            expected_version?: number | null;
            scores?: Array<{ dimension_id: string; score: string }>;
          };
          evaluationBodies.push(body);
          const nextVersion = (body.expected_version ?? 0) + 1;
          evaluation = {
            id: "evaluation-1",
            submission_version_id: "version-1",
            evaluation_scheme_id: "scheme-active",
            scheme_level: "UNDERGRADUATE",
            scheme_version_number: 1,
            rubric_id: "rubric-1",
            status: "DRAFT",
            dimensions: [
              {
                dimension_id: "dimension-1",
                position: 1,
                title: "Analysis",
                description: "Analyse the problem",
                weight_percent: 60,
                score: body.scores?.[0]?.score ?? null,
              },
              {
                dimension_id: "dimension-2",
                position: 2,
                title: "Writing",
                description: "Write clearly",
                weight_percent: 40,
                score: body.scores?.[1]?.score ?? null,
              },
            ],
            score: null,
            created_by_user_id: "user-teacher",
            updated_by_user_id: "user-teacher",
            completed_by_user_id: null,
            frozen_by_user_id: null,
            exceptional_approval_id: null,
            version: nextVersion,
            completed_at: null,
            frozen_at: null,
            created_at: "2026-12-02T10:00:00Z",
            updated_at: "2026-12-02T10:00:00Z",
          };
          return jsonResponse(evaluation);
        }),
        route(
          "POST",
          "/api/v1/submission-versions/version-1/evaluation/submit",
          async (request) => {
            const body = await request.clone().json();
            submitBodies.push(body);
            if (evaluation) {
              evaluation = {
                ...evaluation,
                status: "COMPLETED",
                score: "8.00",
                completed_at: "2026-12-02T10:05:00Z",
                completed_by_user_id: "user-teacher",
              };
            }
            return jsonResponse(evaluation);
          },
        ),
        route("PUT", "/api/v1/submission-versions/version-1/private-notice", async (request) => {
          const body = (await request.clone().json()) as { content?: string | null };
          noticeBodies.push(body);
          if (body.content) {
            notice = {
              id: "notice-1",
              submission_version_id: "version-1",
              content: body.content,
              created_by_user_id: "user-teacher",
              updated_by_user_id: "user-teacher",
              recording_mode: "NORMAL",
              exceptional_approval_id: null,
              frozen_at: null,
              frozen_by_user_id: null,
              version: 1,
              created_at: "2026-12-02T10:00:00Z",
              updated_at: "2026-12-02T10:00:00Z",
            };
          } else {
            notice = null;
          }
          return jsonResponse({ notice });
        }),
        route("POST", "/api/v1/submission-versions/version-1/approve", async (request) => {
          const body = await request.clone().json();
          approvalBodies.push(body);
          return jsonResponse({
            submission_id: "submission-1",
            attempt_id: "attempt-1",
            version_id: "version-1",
            approval_kind: "NORMAL",
            approved_at: "2026-12-02T10:10:00Z",
            previous_attempt_status: "UNDER_REVIEW",
            attempt_status: "APPROVED_FOR_DEFENCE",
            submission_status: "LOCKED",
            version: { ...version, approved_at: "2026-12-02T10:10:00Z" },
            checks,
            evaluation,
            private_notice: notice,
            exceptional_approval: null,
          });
        }),
      ]),
    );

    renderRoute("/approver/submissions/version-1");
    expect(await screen.findByText("Plagiarism declaration")).toBeInTheDocument();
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
      await screen.findByRole("heading", { name: "Reliable systems", level: 2 }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Review submission", level: 2 }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Submission review")).not.toBeInTheDocument();
    const facts = screen
      .getByText("Submission deadline")
      .closest("dl") as HTMLElement;
    expect(within(facts).getByText(/Under review/)).toBeInTheDocument();
    expect(
      within(facts).getByText("Submission version"),
    ).toBeInTheDocument();
    expect(within(facts).getByText(/v2 · Active/)).toBeInTheDocument();
    expect(
      within(facts).queryByText("Computed score"),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText(/ada-student_reliable-systems_hv-ord_v2\.pdf/),
    ).toBeInTheDocument();
    expect(screen.queryByText(/thesis\.pdf/)).not.toBeInTheDocument();
    expect(screen.getByText("Format declaration")).toBeInTheDocument();
    expect(await screen.findByText("1. Analysis")).toBeInTheDocument();
    expect(screen.getByText("2. Writing")).toBeInTheDocument();
    expect(screen.queryByText(/request changes/i)).not.toBeInTheDocument();
    expect(screen.queryByText("Both required")).not.toBeInTheDocument();
    expect(screen.getAllByText("Required").length).toBeGreaterThanOrEqual(2);
    expect(screen.getAllByText("Optional").length).toBeGreaterThanOrEqual(3);
    expect(
      screen.getByLabelText(/^Notes · Plagiarism declaration/),
    ).toHaveAttribute("maxLength", "300");
    expect(screen.getByLabelText(/^Notes · Format declaration/)).toHaveAttribute(
      "maxLength",
      "300",
    );
    expect(screen.getByRole("textbox", { name: /^Notice text/ })).toHaveAttribute(
      "maxLength",
      "2500",
    );
    expect(screen.getAllByText("Up to 300 characters.")).toHaveLength(2);
    expect(
      screen.getByText("Line breaks are preserved. Up to 2,500 characters."),
    ).toBeInTheDocument();
    expect(
      plagiarismCard.querySelector(".form-stack .form-actions"),
    ).not.toBeNull();
    expect(
      formatCard.querySelector(".form-stack .form-actions"),
    ).not.toBeNull();

    const approveButton = screen.getByRole("button", {
      name: "Approve for defence",
    });
    expect(approveButton).toBeEnabled();
    fireEvent.click(approveButton);
    expect(
      await screen.findByText(
        "Complete both check declarations and submit the advisor evaluation before approving.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Save the required check declaration: Plagiarism declaration",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Save the required check declaration: Format declaration"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Complete every rubric dimension before submitting the evaluation.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
    expect(approvalBodies).toHaveLength(0);

    const plagiarismCheckbox = screen.getByRole("checkbox", {
      name: /I confirm the plagiarism check found no issue/i,
    });
    const formatCheckbox = screen.getByRole("checkbox", {
      name: /I confirm the format check passed/i,
    });
    expect(plagiarismCheckbox).not.toBeChecked();
    expect(formatCheckbox).not.toBeChecked();
    fireEvent.change(
      screen.getByLabelText(/^Notes · Plagiarism declaration/),
      { target: { value: "Checked against repository" } },
    );
    fireEvent.click(
      screen.getByRole("button", { name: "Save check · Plagiarism declaration" }),
    );
    expect(
      await screen.findByText(
        "Confirm the required check declaration before saving.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Confirm this declaration before saving: Plagiarism declaration",
      ),
    ).toBeInTheDocument();
    expect(plagiarismCheckbox).toHaveAttribute("aria-invalid", "true");
    expect(checkBodies).toHaveLength(0);
    const checkErrorId = plagiarismCheckbox.getAttribute("aria-describedby");
    expect(checkErrorId).toBeTruthy();
    expect(document.getElementById(checkErrorId ?? "")).toHaveTextContent(
      "Confirm this declaration before saving.",
    );
    fireEvent.click(plagiarismCheckbox);
    expect(plagiarismCheckbox).not.toHaveAttribute("aria-invalid");
    fireEvent.click(
      screen.getByRole("button", { name: "Save check · Plagiarism declaration" }),
    );
    await waitFor(() => expect(checkBodies).toHaveLength(1));
    expect(checkBodies[0]).toEqual({
      check_type: "PLAGIARISM",
      outcome: "NO_ISSUE",
      notes: "Checked against repository",
      expected_version: null,
    });
    expect(await screen.findByText("Check declaration saved.")).toBeInTheDocument();
    await waitFor(() =>
      expect(
        screen.getByRole("checkbox", {
          name: /I confirm the plagiarism check found no issue/i,
        }),
      ).toBeChecked(),
    );
    fireEvent.click(
      screen.getByRole("checkbox", {
        name: /I confirm the format check passed/i,
      }),
    );
    fireEvent.click(
      screen.getByRole("button", { name: "Save check · Format declaration" }),
    );
    await waitFor(() => expect(checkBodies).toHaveLength(2));
    expect(checkBodies[1]).toEqual({
      check_type: "FORMAT",
      outcome: "PASSED",
      notes: null,
      expected_version: null,
    });

    const analysisInput = screen.getByLabelText(/^Analysis Score \(0\.00–10\.00\)/);
    const writingInput = screen.getByLabelText(/^Writing Score \(0\.00–10\.00\)/);
    const fieldError = (input: HTMLElement) => {
      const errorId = input.getAttribute("aria-describedby");
      return errorId ? document.getElementById(errorId)?.textContent : null;
    };
    expect(analysisInput).toHaveAttribute("type", "text");
    expect(analysisInput).toHaveAttribute("inputmode", "decimal");
    expect(analysisInput).not.toHaveAttribute("aria-invalid");
    fireEvent.change(analysisInput, { target: { value: "10.01" } });
    expect(analysisInput).toHaveAttribute("aria-invalid", "true");
    expect(fieldError(analysisInput)).toBe(
      "Use a score between 0.00 and 10.00.",
    );
    fireEvent.click(screen.getByRole("button", { name: "Save draft" }));
    expect(
      await screen.findByText("1. Analysis: Use a score between 0.00 and 10.00."),
    ).toBeInTheDocument();
    expect(analysisInput).toHaveAttribute("aria-invalid", "true");
    expect(fieldError(analysisInput)).toBe(
      "Use a score between 0.00 and 10.00.",
    );
    expect(evaluationBodies).toHaveLength(0);

    fireEvent.change(analysisInput, { target: { value: "8.123" } });
    expect(analysisInput).toHaveAttribute("aria-invalid", "true");
    expect(fieldError(analysisInput)).toBe("Use at most two decimals.");
    fireEvent.click(screen.getByRole("button", { name: "Save draft" }));
    expect(
      await screen.findByText("Use at most two decimals."),
    ).toBeInTheDocument();
    expect(evaluationBodies).toHaveLength(0);

    fireEvent.change(analysisInput, { target: { value: "abc" } });
    expect(analysisInput).toHaveAttribute("aria-invalid", "true");
    expect(fieldError(analysisInput)).toBe(
      "Enter a numeric score between 0.00 and 10.00.",
    );
    fireEvent.change(analysisInput, { target: { value: "8,5.2" } });
    expect(analysisInput).toHaveAttribute("aria-invalid", "true");
    expect(fieldError(analysisInput)).toBe(
      "Enter a numeric score between 0.00 and 10.00.",
    );
    fireEvent.change(analysisInput, { target: { value: "8,50" } });
    expect(analysisInput).not.toHaveAttribute("aria-invalid");
    expect(fieldError(analysisInput)).toBeNull();
    fireEvent.change(writingInput, { target: { value: "7.25" } });
    fireEvent.change(writingInput, { target: { value: "" } });
    expect(writingInput).not.toHaveAttribute("aria-invalid");
    expect(
      screen.queryByText("Enter a score from 0.00 to 10.00."),
    ).not.toBeInTheDocument();
    fireEvent.change(writingInput, { target: { value: "7.25" } });
    fireEvent.click(screen.getByRole("button", { name: "Save draft" }));
    await waitFor(() => expect(evaluationBodies).toHaveLength(1));
    expect(evaluationBodies[0]).toEqual({
      expected_version: null,
      scores: [
        { dimension_id: "dimension-1", score: "8.50" },
        { dimension_id: "dimension-2", score: "7.25" },
      ],
    });
    expect(await screen.findByText("Evaluation draft saved.")).toBeInTheDocument();
    await waitFor(() => expect(reviewLoads).toBeGreaterThanOrEqual(2));

    const writingAfterReload = screen.getByLabelText(/^Writing Score \(0\.00–10\.00\)/);
    fireEvent.change(writingAfterReload, { target: { value: "" } });
    fireEvent.click(screen.getByRole("button", { name: "Submit evaluation" }));
    expect(
      await screen.findByText(
        "Complete every rubric dimension before submitting the evaluation.",
      ),
    ).toBeInTheDocument();
    expect(writingAfterReload).toHaveAttribute("aria-invalid", "true");
    expect(submitBodies).toHaveLength(0);
    fireEvent.change(writingAfterReload, { target: { value: "7.25" } });

    fireEvent.click(screen.getByRole("button", { name: "Submit evaluation" }));
    await waitFor(() => expect(submitBodies).toHaveLength(1));
    expect(evaluationBodies).toHaveLength(2);
    expect(evaluationBodies[1]).toEqual({
      expected_version: 1,
      scores: [
        { dimension_id: "dimension-1", score: "8.50" },
        { dimension_id: "dimension-2", score: "7.25" },
      ],
    });
    expect(submitBodies[0]).toEqual({ expected_version: 2 });
    expect(await screen.findByText("Evaluation submitted.")).toBeInTheDocument();
    const updatedFacts = screen
      .getByText("Computed score")
      .closest("dl") as HTMLElement;
    expect(within(updatedFacts).getByText("8.00")).toBeInTheDocument();

    fireEvent.change(screen.getByRole("textbox", { name: /^Notice text/ }), {
      target: { value: "Committee context" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Save notice" }));
    await waitFor(() => expect(noticeBodies).toHaveLength(1));
    expect(noticeBodies[0]).toEqual({
      expected_version: null,
      content: "Committee context",
    });
    expect(await screen.findByText("Private notice saved.")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Approve for defence" }));
    const dialog = await screen.findByRole("alertdialog");
    fireEvent.click(within(dialog).getByRole("button", { name: "Approve for defence" }));
    await waitFor(() => expect(approvalBodies).toHaveLength(1));
    expect(approvalBodies[0]).toEqual({ expected_attempt_version: attemptVersion });
    expect(await screen.findByText("Submission approved for defence.")).toBeInTheDocument();
    expect(attemptVersion).toBe(4);
  });

  it("keeps a locked submission review read-only", async () => {
    installFetchMock(
      appRoutes(teacherSession, [
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
        route("GET", "/api/v1/submission-versions/version-1/review", () =>
          jsonResponse({
            attempt_id: "attempt-1",
            submission_id: "submission-1",
            attempt_status: "APPROVED_FOR_DEFENCE",
            submission_status: "LOCKED",
            submission_deadline: "2027-05-01T10:00:00Z",
            version: { ...version, approved_at: "2026-12-02T10:10:00Z" },
            checks: [
              {
                id: "check-1",
                submission_version_id: "version-1",
                check_type: "PLAGIARISM",
                outcome: "NO_ISSUE",
                notes: null,
                recorded_by_user_id: "user-teacher",
                recorded_at: "2026-12-02T10:00:00Z",
                recording_mode: "NORMAL",
                exceptional_approval_id: null,
                version: 1,
                created_at: "2026-12-02T10:00:00Z",
                updated_at: "2026-12-02T10:00:00Z",
              },
            ],
            evaluation: {
              id: "evaluation-1",
              submission_version_id: "version-1",
              evaluation_scheme_id: "scheme-active",
              scheme_level: "UNDERGRADUATE",
              scheme_version_number: 1,
              rubric_id: "rubric-1",
              status: "FROZEN",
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
              frozen_by_user_id: "user-teacher",
              exceptional_approval_id: null,
              version: 2,
              completed_at: "2026-12-02T10:00:00Z",
              frozen_at: "2026-12-02T10:10:00Z",
              created_at: "2026-12-02T10:00:00Z",
              updated_at: "2026-12-02T10:10:00Z",
            },
            private_notice: {
              id: "notice-1",
              submission_version_id: "version-1",
              content: "Private context",
              created_by_user_id: "user-teacher",
              updated_by_user_id: "user-teacher",
              recording_mode: "NORMAL",
              exceptional_approval_id: null,
              frozen_at: "2026-12-02T10:10:00Z",
              frozen_by_user_id: "user-teacher",
              version: 2,
              created_at: "2026-12-02T10:00:00Z",
              updated_at: "2026-12-02T10:10:00Z",
            },
            can_edit: false,
            can_approve: false,
          }),
        ),
        route("GET", "/api/v1/attempts/attempt-1", () =>
          jsonResponse({
            id: "attempt-1",
            thesis_id: "thesis-1",
            version: 3,
            status: "APPROVED_FOR_DEFENCE",
          }),
        ),
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(approvalBase("Approved thesis")),
        ),
      ]),
    );

    renderRoute("/approver/submissions/version-1");
    expect(
      await screen.findByText(/The submission is locked after approval/),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("heading", { name: "Approved thesis", level: 2 }),
    ).toBeInTheDocument();
    const facts = screen
      .getByText("Submission deadline")
      .closest("dl") as HTMLElement;
    expect(within(facts).getByText(/Approved for defence/)).toBeInTheDocument();
    expect(within(facts).getByText(/v2 · Active/)).toBeInTheDocument();
    expect(within(facts).getByText("Computed score")).toBeInTheDocument();
    expect(within(facts).getByText("8.00")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /Save check/ }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Submit evaluation" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Save notice" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Approve for defence" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
    expect(
      screen.queryByLabelText(/^Analysis Score \(0\.00–10\.00\)/),
    ).not.toBeInTheDocument();
    const rubricRow = screen
      .getByText("1. Analysis")
      .closest(".rubric-row") as HTMLElement;
    expect(within(rubricRow).getByText("8.00")).toBeInTheDocument();
    expect(rubricRow.querySelector("input")).toBeNull();
    const notice = screen.getByText("Private context");
    expect(notice).toHaveClass("readonly-note");
    expect(document.querySelector("textarea")).toBeNull();
    expect(screen.queryByLabelText("Notice text")).not.toBeInTheDocument();
  });

  it("formats prefilled scores with the Catalan decimal separator", async () => {
    const catalanSession = {
      ...teacherSession,
      user: { ...teacherSession.user, locale: "ca" as const },
    };
    const evaluation = {
      id: "evaluation-1",
      submission_version_id: "version-1",
      evaluation_scheme_id: "scheme-active",
      scheme_level: "UNDERGRADUATE",
      scheme_version_number: 1,
      rubric_id: "rubric-1",
      status: "DRAFT",
      dimensions: [
        {
          dimension_id: "dimension-1",
          position: 1,
          title: "Analysis",
          description: "Analyse the problem",
          weight_percent: 100,
          score: "8.50",
        },
      ],
      score: "7.50",
      created_by_user_id: "user-teacher",
      updated_by_user_id: "user-teacher",
      completed_by_user_id: null,
      frozen_by_user_id: null,
      exceptional_approval_id: null,
      version: 1,
      completed_at: null,
      frozen_at: null,
      created_at: "2026-12-02T10:00:00Z",
      updated_at: "2026-12-02T10:00:00Z",
    };
    installFetchMock(
      appRoutes(catalanSession, [
        listRoute("/api/v1/me/committees"),
        listRoute("/api/v1/topic-requests"),
        route("GET", "/api/v1/submission-versions/version-1/review", () =>
          jsonResponse({
            attempt_id: "attempt-1",
            submission_id: "submission-1",
            attempt_status: "UNDER_REVIEW",
            submission_status: "OPEN",
            submission_deadline: "2027-05-01T10:00:00Z",
            version,
            checks: [],
            evaluation,
            private_notice: null,
            can_edit: true,
            can_approve: false,
          }),
        ),
        route("GET", "/api/v1/attempts/attempt-1", () =>
          jsonResponse({
            id: "attempt-1",
            thesis_id: "thesis-1",
            version: 1,
            status: "UNDER_REVIEW",
          }),
        ),
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(approvalBase("Approved thesis")),
        ),
      ]),
    );

    renderRoute("/approver/submissions/version-1");
    const input = await screen.findByLabelText(/Analysis/);
    expect(input).toHaveValue("8,50");
    expect(screen.getAllByText("7,50").length).toBeGreaterThan(0);
    expect(screen.queryByText("8.50")).not.toBeInTheDocument();
    expect(screen.queryByText("7.50")).not.toBeInTheDocument();
  });
});
