import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../../test/api";
import { makeThesis } from "../../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../../test/http";
import { renderRoute } from "../../test/renderRoute";
import { session } from "./testSupport";

const attempt = {
  id: "attempt-1",
  term_enrolment_id: "term-enrolment-1",
  call_id: "call-1",
  call_code: "HV-ORD",
  call_name: "Ordinary call",
  call_kind: "ORDINARY" as const,
  status: "ENROLLED",
  enrolment_source: "ORDINARY" as const,
  enrolment_confirmed_at: "2026-11-21T10:00:00Z",
  additional_call_eligible_at: null,
  cancellation_reason: null,
  appointments: [],
};

type AttemptStatus =
  | "ENROLLED"
  | "UNDER_REVIEW"
  | "APPROVED_FOR_DEFENCE"
  | "EXPIRED";

function makeWorkspaceThesis(
  status: AttemptStatus = "ENROLLED",
  title = "Reliable systems",
) {
  return makeThesis({
    id: "thesis-1",
    title,
    status: "INSCRIBED",
    visible_state: "SUBMISSION_PENDING",
    registrar_confirmed_at: "2026-11-12T10:00:00Z",
    registrar_reference: "HV-INSC-001",
    agreement: {
      id: "agreement-1",
      student_accepted_at: "2026-11-05T09:00:00Z",
      approver_accepted_at: "2026-11-04T09:00:00Z",
      student_accepted_by_user_id: "user-student",
      approver_accepted_by_user_id: "user-teacher",
      student_accepted_thesis_version: 1,
      approver_accepted_thesis_version: 1,
      version: 2,
    },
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
    attempts: [{ ...attempt, status }],
  });
}

function calendar(deadline = "2099-12-06T22:59:00Z") {
  return {
    academic_year_code: "HV-2026-2027",
    academic_year_id: "year-1",
    calls: [
      {
        call_id: "call-1",
        code: "HV-ORD",
        name: "Ordinary call",
        kind: "ORDINARY",
        enrolment_opens_at: "2026-11-07T00:00:00Z",
        enrolment_closes_at: "2026-11-28T22:59:00Z",
        submission_deadline: deadline,
        defence_starts_on: "2026-12-21",
        defence_ends_on: "2027-01-04",
        is_current: true,
      },
    ],
    current_call_id: "call-1",
    inscription_deadline: "2026-11-26T22:59:00Z",
    next_action: "ENROLLED",
    term_code: "HV-T1",
    term_id: "term-1",
    term_name: "Current term",
    thesis_id: "thesis-1",
    timezone: "Europe/Madrid",
  };
}

function fileObject(
  id: string,
  kind: "MANUSCRIPT" | "AUXILIARY",
  filename: string,
  displayFilename = filename,
) {
  return {
    id,
    file_kind: kind,
    original_filename: filename,
    display_filename: displayFilename,
    media_type: kind === "MANUSCRIPT" ? "application/pdf" : "application/zip",
    size_bytes: kind === "MANUSCRIPT" ? 1200 : 800,
    sha256: "a".repeat(64),
    created_at: "2026-12-01T10:00:00Z",
  };
}

function versionRow(
  id: string,
  versionNumber: number,
  status: "ACTIVE" | "SUPERSEDED",
  files: ReturnType<typeof fileObject>[],
) {
  return {
    id,
    submission_id: "submission-1",
    version_number: versionNumber,
    status,
    uploaded_by_user_id: "user-student",
    created_at: `2026-12-0${versionNumber}T10:00:00Z`,
    superseded_at: status === "SUPERSEDED" ? "2026-12-02T10:00:00Z" : null,
    approved_at: null,
    files,
  };
}

function baseStudentRoutes(
  deadline: string,
  extra: ReturnType<typeof route>[] = [],
) {
  const thesis = makeWorkspaceThesis();
  return appRoutes(session, [
    ...extra,
    route("GET", "/api/v1/my-thesis", () => jsonResponse(thesis)),
    route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    route("GET", "/api/v1/me/term-calendar", () =>
      jsonResponse(calendar(deadline)),
    ),
    route("GET", "/api/v1/topic-requests", () =>
      jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
    ),
  ]);
}

const createObjectURL = vi.fn(() => "blob:test");
const revokeObjectURL = vi.fn();

describe("student submission surface", () => {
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

  it("uploads a first version, replaces it with expected active version and downloads own files", async () => {
    const user = userEvent.setup();
    const v1 = versionRow("version-1", 1, "ACTIVE", [
      fileObject(
        "file-1",
        "MANUSCRIPT",
        "thesis-v1.pdf",
        "ada-student_reliable-systems_hv-ord_v1.pdf",
      ),
    ]);
    const v2 = versionRow("version-2", 2, "ACTIVE", [
      fileObject(
        "file-2",
        "MANUSCRIPT",
        "thesis-v2.pdf",
        "ada-student_reliable-systems_hv-ord_v2.pdf",
      ),
    ]);
    const v1Superseded = { ...v1, status: "SUPERSEDED" as const };
    let submission: Record<string, unknown> | null = null;
    let versions: Array<ReturnType<typeof versionRow>> = [];
    const uploadBodies: string[] = [];
    const uploadKeys: string[] = [];
    const downloadRequests: string[] = [];

    const mock = installFetchMock(
      baseStudentRoutes("2099-12-06T22:59:00Z", [
        route("GET", "/api/v1/attempts/attempt-1/submission", () => {
          if (!submission) {
            return jsonResponse(
              {
                type: "urn:tfemngr:problem:not-found",
                title: "Not Found",
                status: 404,
                detail: "The attempt has no submission yet.",
                instance: "/api/v1/attempts/attempt-1/submission",
                code: "NOT_FOUND",
                trace_id: "trace-404",
                errors: [],
              },
              404,
            );
          }
          return jsonResponse(submission);
        }),
        route("GET", "/api/v1/submissions/submission-1/versions", () =>
          jsonResponse({
            items: versions,
            total: versions.length,
            limit: 100,
            offset: 0,
          }),
        ),
        route("POST", "/api/v1/attempts/attempt-1/submissions", async (request) => {
          uploadBodies.push(await request.clone().text());
          uploadKeys.push(request.headers.get("Idempotency-Key") ?? "");
          if (uploadBodies.length === 1) {
            submission = {
              id: "submission-1",
              attempt_id: "attempt-1",
              status: "OPEN",
              locked_at: null,
              version: 1,
              active_version: v1,
              version_count: 1,
              created_at: "2026-12-01T10:00:00Z",
              updated_at: "2026-12-01T10:00:00Z",
            };
            versions = [v1];
            return jsonResponse({ version: v1, replayed: false }, 201);
          }
          submission = {
            ...submission,
            version: 2,
            active_version: v2,
            version_count: 2,
          };
          versions = [v2, v1Superseded];
          return jsonResponse({ version: v2, replayed: false }, 201);
        }),
        route(
          "GET",
          "/api/v1/submission-versions/version-2/files/MANUSCRIPT",
          () => {
            downloadRequests.push("version-2");
            return new Response("%PDF-1.4", {
              status: 200,
              headers: {
                "Content-Type": "application/pdf",
                "Content-Disposition":
                  'attachment; filename="ada-student_reliable-systems_hv-ord_v2.pdf"',
              },
            });
          },
        ),
      ]),
    );

    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("heading", { name: "Submission and versions" }),
    ).toBeInTheDocument();
    expect(await screen.findByText("No version has been uploaded yet.")).toBeInTheDocument();
    const facts = document.querySelector(".submission-facts") as HTMLElement;
    expect(facts).toHaveClass("facts", "facts-tight");
    expect(within(facts).getByText("Submission deadline")).toBeInTheDocument();
    expect(within(facts).getByText(/Open for submission/)).toBeInTheDocument();
    expect(within(facts).getByText("Call · HV-ORD")).toBeInTheDocument();
    expect(within(facts).getByText("Ordinary call")).toBeInTheDocument();
    expect(within(facts).queryByText("Submission status")).not.toBeInTheDocument();
    expect(screen.queryByText(/Attempt ·/)).not.toBeInTheDocument();

    const manuscript = new File(["%PDF-1.4"], "thesis-v1.pdf", {
      type: "application/pdf",
    });
    await user.upload(
      screen.getByLabelText(/Manuscript \(PDF\)/) as HTMLInputElement,
      manuscript,
    );
    await user.click(screen.getByRole("button", { name: "Upload submission" }));

    await waitFor(() => expect(uploadBodies).toHaveLength(1));
    expect(uploadKeys[0]).toBeTruthy();
    expect(uploadBodies[0]).toContain('name="manuscript"');
    expect(uploadBodies[0]).not.toContain('name="expected_active_version_id"');
    expect(await screen.findByText("Submission uploaded.")).toBeInTheDocument();
    expect(
      await screen.findByText(/ada-student_reliable-systems_hv-ord_v1\.pdf/),
    ).toBeInTheDocument();
    const history = screen
      .getByText("Version history")
      .closest(".submission-history") as HTMLElement;
    expect(within(history).getByText("Active")).toBeInTheDocument();
    expect(screen.queryByText("Active version v1")).not.toBeInTheDocument();
    expect(screen.queryByText(/thesis-v1\.pdf/)).not.toBeInTheDocument();
    expect(
      screen.getByRole("button", {
        name: "Download ada-student_reliable-systems_hv-ord_v1.pdf",
      }),
    ).toBeInTheDocument();

    const replacement = new File(["%PDF-1.4 v2"], "thesis-v2.pdf", {
      type: "application/pdf",
    });
    await user.upload(
      screen.getByLabelText(/Manuscript \(PDF\)/) as HTMLInputElement,
      replacement,
    );
    await user.click(
      screen.getByRole("button", { name: "Upload replacement version" }),
    );
    await waitFor(() => expect(uploadBodies).toHaveLength(2));
    expect(uploadBodies[1]).toContain('name="manuscript"');
    expect(uploadBodies[1]).toContain('name="expected_active_version_id"');
    expect(uploadBodies[1]).toContain("version-1");
    expect(uploadKeys[1]).toBeTruthy();
    expect(uploadKeys[1]).not.toBe(uploadKeys[0]);
    expect(
      await screen.findByText("Replacement version uploaded."),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/ada-student_reliable-systems_hv-ord_v2\.pdf/),
    ).toBeInTheDocument();
    expect(within(history).getByText("Active")).toBeInTheDocument();
    expect(within(history).getByText("v2")).toBeInTheDocument();
    expect(screen.queryByText("Active version v2")).not.toBeInTheDocument();
    expect(screen.getAllByText("v1").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Superseded").length).toBeGreaterThan(0);

    const clickSpy = vi
      .spyOn(HTMLAnchorElement.prototype, "click")
      .mockImplementation(() => {});
    await user.click(
      screen.getByRole("button", {
        name: "Download ada-student_reliable-systems_hv-ord_v2.pdf",
      }),
    );
    await waitFor(() => expect(downloadRequests).toEqual(["version-2"]));
    expect(createObjectURL).toHaveBeenCalledTimes(1);
    expect(clickSpy).toHaveBeenCalledTimes(1);
    expect(revokeObjectURL).toHaveBeenCalledWith("blob:test");
    expect(
      mock.mock.calls.some(([input]) =>
        String(input).includes("/api/v1/submission-versions/version-2/files/MANUSCRIPT"),
      ),
    ).toBe(true);
  });

  it("stacks file kind above filename and size in the version history", async () => {
    const catalanSession = {
      ...session,
      user: { ...session.user, locale: "ca" as const },
    };
    const manuscript = fileObject(
      "file-1",
      "MANUSCRIPT",
      "thesis.pdf",
      "ada-student_reliable-systems_hv-ord_v1.pdf",
    );
    const auxiliary = fileObject(
      "file-2",
      "AUXILIARY",
      "material.zip",
      "ada-student_reliable-systems_hv-ord_v1.zip",
    );
    const version = versionRow("version-1", 1, "ACTIVE", [
      manuscript,
      auxiliary,
    ]);
    installFetchMock(
      appRoutes(catalanSession, [
        route("GET", "/api/v1/my-thesis", () =>
          jsonResponse(makeWorkspaceThesis("UNDER_REVIEW")),
        ),
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(makeWorkspaceThesis("UNDER_REVIEW")),
        ),
        route("GET", "/api/v1/me/term-calendar", () => jsonResponse(calendar())),
        route("GET", "/api/v1/topic-requests", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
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
          }),
        ),
        route("GET", "/api/v1/submissions/submission-1/versions", () =>
          jsonResponse({ items: [version], total: 1, limit: 100, offset: 0 }),
        ),
      ]),
    );

    renderRoute("/theses/thesis-1/workspace");

    const history = (
      await screen.findByText("Historial de versions")
    ).closest(".submission-history") as HTMLElement;
    await screen.findByText(
      "ada-student_reliable-systems_hv-ord_v1.pdf · 1.2 KB",
    );
    const items = history.querySelectorAll(".submission-file-list-stacked li");
    expect(items).toHaveLength(2);
    expect(
      within(items[0] as HTMLElement).getByText("Memòria"),
    ).toBeInTheDocument();
    expect(
      within(items[0] as HTMLElement).getByText(
        "ada-student_reliable-systems_hv-ord_v1.pdf · 1.2 KB",
      ),
    ).toBeInTheDocument();
    expect(
      within(items[1] as HTMLElement).getByText("Material complementari"),
    ).toBeInTheDocument();
    expect(
      within(items[1] as HTMLElement).getByText(
        "ada-student_reliable-systems_hv-ord_v1.zip · 800 B",
      ),
    ).toBeInTheDocument();
    expect(
      within(items[1] as HTMLElement).getByRole("button", {
        name: "Descarrega ada-student_reliable-systems_hv-ord_v1.zip",
      }),
    ).toBeInTheDocument();
  });

  it("keeps locked submissions read-only while preserving history and downloads", async () => {
    const v1 = versionRow("version-1", 1, "ACTIVE", [
      fileObject(
        "file-1",
        "MANUSCRIPT",
        "approved.pdf",
        "ada-student_reliable-systems_hv-ord_v1.pdf",
      ),
    ]);
    installFetchMock(
      appRoutes(session, [
        route("GET", "/api/v1/my-thesis", () =>
          jsonResponse(makeWorkspaceThesis("APPROVED_FOR_DEFENCE")),
        ),
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(makeWorkspaceThesis("APPROVED_FOR_DEFENCE")),
        ),
        route("GET", "/api/v1/me/term-calendar", () => jsonResponse(calendar())),
        route("GET", "/api/v1/topic-requests", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/attempts/attempt-1/submission", () =>
          jsonResponse({
            id: "submission-1",
            attempt_id: "attempt-1",
            status: "LOCKED",
            locked_at: "2026-12-02T10:10:00Z",
            version: 2,
            active_version: v1,
            version_count: 1,
            created_at: "2026-12-01T10:00:00Z",
            updated_at: "2026-12-02T10:10:00Z",
          }),
        ),
        route("GET", "/api/v1/submissions/submission-1/versions", () =>
          jsonResponse({ items: [v1], total: 1, limit: 100, offset: 0 }),
        ),
      ]),
    );
    renderRoute("/theses/thesis-1/workspace");

    expect((await screen.findAllByText(/Locked after approval/)).length).toBeGreaterThan(0);
    expect(
      screen.getByText(
        "The submission is locked after approval and cannot be replaced.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Upload submission" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Upload replacement version" }),
    ).not.toBeInTheDocument();
    expect(
      await screen.findByText(/ada-student_reliable-systems_hv-ord_v1\.pdf/),
    ).toBeInTheDocument();
    expect(screen.queryByText(/Active version v1/)).not.toBeInTheDocument();
    expect(screen.queryByText(/approved\.pdf/)).not.toBeInTheDocument();
    expect(
      screen.getByRole("button", {
        name: "Download ada-student_reliable-systems_hv-ord_v1.pdf",
      }),
    ).toBeInTheDocument();
  });

  it("shows deadline and attempt availability states without an upload form", async () => {
    const v1 = versionRow("version-1", 1, "ACTIVE", [
      fileObject(
        "file-1",
        "MANUSCRIPT",
        "late.pdf",
        "ada-student_reliable-systems_hv-ord_v1.pdf",
      ),
    ]);
    installFetchMock(
      appRoutes(session, [
        route("GET", "/api/v1/my-thesis", () =>
          jsonResponse(makeWorkspaceThesis("UNDER_REVIEW")),
        ),
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(makeWorkspaceThesis("UNDER_REVIEW")),
        ),
        route("GET", "/api/v1/me/term-calendar", () =>
          jsonResponse(calendar("2020-01-01T10:00:00Z")),
        ),
        route("GET", "/api/v1/topic-requests", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/attempts/attempt-1/submission", () =>
          jsonResponse({
            id: "submission-1",
            attempt_id: "attempt-1",
            status: "OPEN",
            locked_at: null,
            version: 1,
            active_version: v1,
            version_count: 1,
            created_at: "2026-12-01T10:00:00Z",
            updated_at: "2026-12-01T10:00:00Z",
          }),
        ),
        route("GET", "/api/v1/submissions/submission-1/versions", () =>
          jsonResponse({ items: [v1], total: 1, limit: 100, offset: 0 }),
        ),
      ]),
    );
    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByText(
        "Uploads are closed because the submission deadline has passed.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Upload replacement version" }),
    ).not.toBeInTheDocument();
    expect(
      await screen.findByText(/ada-student_reliable-systems_hv-ord_v1\.pdf/),
    ).toBeInTheDocument();
    expect(screen.queryByText(/late\.pdf/)).not.toBeInTheDocument();
    const facts = document.querySelector(".submission-facts") as HTMLElement;
    expect(within(facts).getByText(/Not available/)).toBeInTheDocument();
  });

  it("renders the summary facts in Catalan when the locale is Catalan", async () => {
    const catalanSession = {
      ...session,
      user: { ...session.user, locale: "ca" as const },
    };
    const v1 = versionRow("version-1", 1, "ACTIVE", [
      fileObject(
        "file-1",
        "MANUSCRIPT",
        "thesis-v1.pdf",
        "ada-student_reliable-systems_hv-ord_v1.pdf",
      ),
    ]);
    installFetchMock(
      appRoutes(catalanSession, [
        route("GET", "/api/v1/my-thesis", () =>
          jsonResponse(makeWorkspaceThesis()),
        ),
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(makeWorkspaceThesis()),
        ),
        route("GET", "/api/v1/me/term-calendar", () => jsonResponse(calendar())),
        route("GET", "/api/v1/topic-requests", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/attempts/attempt-1/submission", () =>
          jsonResponse({
            id: "submission-1",
            attempt_id: "attempt-1",
            status: "OPEN",
            locked_at: null,
            version: 1,
            active_version: v1,
            version_count: 1,
            created_at: "2026-12-01T10:00:00Z",
            updated_at: "2026-12-01T10:00:00Z",
          }),
        ),
        route("GET", "/api/v1/submissions/submission-1/versions", () =>
          jsonResponse({ items: [v1], total: 1, limit: 100, offset: 0 }),
        ),
      ]),
    );
    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("heading", { name: "Lliurament i versions" }),
    ).toBeInTheDocument();
    const facts = document.querySelector(".submission-facts") as HTMLElement;
    expect(within(facts).getByText("Data límit de lliurament")).toBeInTheDocument();
    expect(within(facts).getByText(/Obert per al lliurament/)).toBeInTheDocument();
    expect(within(facts).getByText("Convocatòria · HV-ORD")).toBeInTheDocument();
    expect(within(facts).queryByText("Intent · HV-ORD")).not.toBeInTheDocument();
    expect(
      await screen.findByText(/ada-student_reliable-systems_hv-ord_v1\.pdf/),
    ).toBeInTheDocument();
    const history = screen
      .getByText("Historial de versions")
      .closest(".submission-history") as HTMLElement;
    expect(within(history).getByText("Activa")).toBeInTheDocument();
    expect(screen.queryByText("Versió activa v1")).not.toBeInTheDocument();
  });

  it("uses action-specific localized copy instead of raw server detail", async () => {
    const user = userEvent.setup();
    installFetchMock(
      baseStudentRoutes("2099-12-06T22:59:00Z", [
        route("GET", "/api/v1/attempts/attempt-1/submission", () =>
          jsonResponse(
            {
              type: "urn:tfemngr:problem:not-found",
              title: "Not Found",
              status: 404,
              detail: "The attempt has no submission yet.",
              instance: "/api/v1/attempts/attempt-1/submission",
              code: "NOT_FOUND",
              trace_id: "trace-404",
              errors: [],
            },
            404,
          ),
        ),
        route("POST", "/api/v1/attempts/attempt-1/submissions", () =>
          jsonResponse(
            {
              type: "urn:tfemngr:problem:validation",
              title: "Validation Error",
              status: 422,
              detail: "Raw server detail: manuscript magic bytes failed",
              instance: "/api/v1/attempts/attempt-1/submissions",
              code: "SUBMISSION_FILE_TYPE_NOT_ALLOWED",
              trace_id: "trace-upload",
              errors: [],
            },
            422,
          ),
        ),
      ]),
    );
    renderRoute("/theses/thesis-1/workspace");

    const input = (await screen.findByLabelText(
      /Manuscript \(PDF\)/,
    )) as HTMLInputElement;
    await user.upload(
      input,
      new File(["corrupt"], "thesis.pdf", { type: "application/pdf" }),
    );
    await user.click(screen.getByRole("button", { name: "Upload submission" }));

    expect(
      await screen.findByText(
        "We could not upload this submission. Check the files and try again.",
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByText(/Raw server detail: manuscript magic bytes failed/),
    ).not.toBeInTheDocument();
  });
});
