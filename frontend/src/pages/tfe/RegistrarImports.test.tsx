import {
  fireEvent,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../../test/api";
import { makeSession, makeUserForRole } from "../../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../../test/http";
import { renderRoute } from "../../test/renderRoute";

const template = {
  id: "eligibility-v2",
  filename: "tfemngr-eligibility-v2.csv",
  permission: "ELIGIBILITY_IMPORT",
  columns: ["template_version", "external_reference", "student_registrar_user_id"],
};

const validatedBatch = {
  id: "batch-1",
  template_id: "eligibility-v2",
  status: "VALIDATED",
  file_name: "eligibility.csv",
  checksum: "0123456789abcdef0123456789abcdef",
  file_size: 2048,
  row_count: 3,
  valid_count: 2,
  invalid_count: 1,
  applied_count: 0,
  uploaded_by_user_id: "user-clerkadmin",
  task_id: null,
  error_code: null,
  error_message: null,
  created_at: "2026-11-25T09:00:00Z",
  updated_at: "2026-11-25T09:00:00Z",
  applied_at: null,
};

const validRows = [
  {
    id: "row-1",
    batch_id: "batch-1",
    row_number: 1,
    external_reference: "HV-EL-1",
    status: "VALID",
    error_code: null,
    error_field: null,
    error_message: null,
    thesis_id: "thesis-1",
    student_id: "student-1",
    teacher_id: null,
    person_id: null,
    term_id: "term-1",
    call_id: "call-1",
    event_id: null,
    created_at: "2026-11-25T09:00:00Z",
    updated_at: "2026-11-25T09:00:00Z",
  },
  {
    id: "row-2",
    batch_id: "batch-1",
    row_number: 2,
    external_reference: "HV-EL-2",
    status: "VALID",
    error_code: null,
    error_field: null,
    error_message: null,
    thesis_id: "thesis-2",
    student_id: "student-2",
    teacher_id: null,
    person_id: null,
    term_id: "term-1",
    call_id: "call-1",
    event_id: null,
    created_at: "2026-11-25T09:00:00Z",
    updated_at: "2026-11-25T09:00:00Z",
  },
  {
    id: "row-3",
    batch_id: "batch-1",
    row_number: 3,
    external_reference: "HV-UNKNOWN",
    status: "INVALID",
    error_code: "ROW_UNKNOWN_REFERENCE",
    error_field: "student_registrar_user_id",
    error_message: "The student does not exist.",
    thesis_id: null,
    student_id: null,
    teacher_id: null,
    person_id: null,
    term_id: null,
    call_id: null,
    event_id: null,
    created_at: "2026-11-25T09:00:00Z",
    updated_at: "2026-11-25T09:00:00Z",
  },
];

const validatedDetail = {
  ...validatedBatch,
  rows: validRows,
};

const appliedBatch = {
  ...validatedBatch,
  status: "APPLIED",
  applied_count: 2,
  applied_at: "2026-11-25T09:05:00Z",
  updated_at: "2026-11-25T09:05:00Z",
};

const appliedDetail = {
  ...appliedBatch,
  rows: validRows.map((row) =>
    row.status === "VALID" ? { ...row, status: "APPLIED" } : row,
  ),
};

const discardedBatch = {
  ...validatedBatch,
  status: "DISCARDED",
  updated_at: "2026-11-25T09:05:00Z",
};

const discardedDetail = {
  ...discardedBatch,
  rows: validRows,
};

function clerkSession() {
  return makeSession(
    makeUserForRole("CLERK_ADMIN", {
      id: "user-clerkadmin",
      email: "clerkadmin@example.com",
      display_name: "Clerk Admin",
      mfa_enabled: true,
      mfa_required: true,
    }),
  );
}

function baseRoutes(
  session: ReturnType<typeof clerkSession>,
  extra: ReturnType<typeof route>[] = [],
) {
  return appRoutes(session, [
    route("GET", "/api/v1/registrar/import-templates", () =>
      jsonResponse({ items: [template] }),
    ),
    ...extra,
  ]);
}

describe("registrar CSV imports", () => {
  beforeEach(() => {
    localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("uploads a CSV and shows dry-run row outcomes", async () => {
    let uploadedName = "";
    installFetchMock(
      baseRoutes(clerkSession(), [
        route("GET", "/api/v1/registrar/imports", () =>
          jsonResponse({ items: [], total: 0, limit: 100, offset: 0 }),
        ),
        route("POST", "/api/v1/registrar/imports", async (request: Request) => {
          const body = await request.text();
          uploadedName = /filename="([^"]+)"/.exec(body)?.[1] ?? "";
          return jsonResponse(validatedDetail, 201);
        }),
        route("GET", "/api/v1/registrar/imports/batch-1", () =>
          jsonResponse(validatedDetail),
        ),
        route("GET", "/api/v1/registrar/imports/batch-1/errors", () =>
          new Response("row_number,status\n3,INVALID\n", {
            status: 200,
            headers: { "Content-Type": "text/csv" },
          }),
        ),
      ]),
    );
    renderRoute("/registrar/imports");

    const batchesHeading = await screen.findByRole("heading", {
      name: "Import batches",
    });
    const batchesLine = batchesHeading.closest(".title-with-count");
    expect(batchesLine).not.toBeNull();
    expect(await within(batchesLine as HTMLElement).findByText("0")).toHaveClass(
      "count-chip",
    );

    const user = userEvent.setup();
    const fileInput = await screen.findByLabelText(/CSV file/);
    await user.upload(
      fileInput as HTMLInputElement,
      new File(["template_version,external_reference\n"], "eligibility.csv", {
        type: "text/csv",
      }),
    );
    const uploadButton = screen.getByRole("button", {
      name: "Upload and dry run",
    });
    expect(uploadButton).toBeEnabled();
    await user.click(uploadButton);
    await waitFor(() => expect(uploadedName).toBeTruthy());

    expect(
      await screen.findByText(
        "Dry run completed: 2 valid and 1 invalid rows.",
      ),
    ).toBeInTheDocument();
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText("Row 3")).toBeInTheDocument();
    expect(
      within(dialog).getByText(/ROW_UNKNOWN_REFERENCE/),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByText(/The student does not exist/),
    ).toBeInTheDocument();
  });

  it("applies a validated batch with confirmation", async () => {
    let applyCalls = 0;
    let detailResponse: unknown = validatedDetail;
    const listItems: unknown[] = [validatedBatch];
    installFetchMock(
      baseRoutes(clerkSession(), [
        route("GET", "/api/v1/registrar/imports", () =>
          jsonResponse({
            items: listItems,
            total: listItems.length,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/registrar/imports/batch-1", () =>
          jsonResponse(detailResponse),
        ),
        route("POST", "/api/v1/registrar/imports/batch-1/apply", () => {
          applyCalls += 1;
          detailResponse = appliedDetail;
          listItems.splice(0, listItems.length, appliedBatch);
          return jsonResponse(appliedDetail);
        }),
      ]),
    );
    renderRoute("/registrar/imports");

    await screen.findByText("eligibility.csv");
    fireEvent.click(screen.getByRole("button", { name: "More actions for eligibility.csv" }));
    fireEvent.click(screen.getByRole("button", { name: "Apply batch" }));
    const dialog = await screen.findByRole("alertdialog");
    expect(
      within(dialog).getByText(/2 valid rows will be applied/),
    ).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole("button", { name: "Apply batch" }));
    await waitFor(() => expect(applyCalls).toBe(1));
    expect(
      await screen.findByText("The batch was applied."),
    ).toBeInTheDocument();
    const batchDialog = await screen.findByRole("dialog");
    expect(within(batchDialog).getByText(/2 applied/)).toBeInTheDocument();
    expect(
      within(batchDialog).getAllByText("Applied").length,
    ).toBeGreaterThan(0);
  });

  it("discards a validated batch with confirmation", async () => {
    let discardCalls = 0;
    let detailResponse: unknown = validatedDetail;
    const listItems: unknown[] = [validatedBatch];
    installFetchMock(
      baseRoutes(clerkSession(), [
        route("GET", "/api/v1/registrar/imports", () =>
          jsonResponse({
            items: listItems,
            total: listItems.length,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/registrar/imports/batch-1", () =>
          jsonResponse(detailResponse),
        ),
        route("DELETE", "/api/v1/registrar/imports/batch-1", () => {
          discardCalls += 1;
          detailResponse = discardedDetail;
          listItems.splice(0, listItems.length, discardedBatch);
          return jsonResponse(discardedDetail);
        }),
      ]),
    );
    renderRoute("/registrar/imports");

    await screen.findByText("eligibility.csv");
    fireEvent.click(screen.getByRole("button", { name: "More actions for eligibility.csv" }));
    fireEvent.click(screen.getByRole("button", { name: "Discard batch" }));
    const dialog = await screen.findByRole("alertdialog");
    expect(
      within(dialog).getByText(/The uploaded file will be removed/),
    ).toBeInTheDocument();
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Discard batch" }),
    );
    await waitFor(() => expect(discardCalls).toBe(1));
    expect(
      await screen.findByText("The batch was discarded."),
    ).toBeInTheDocument();
    const batchDialog = await screen.findByRole("dialog");
    expect(
      within(batchDialog).getAllByText("Discarded").length,
    ).toBeGreaterThan(0);
  });

  it("reports a reused batch when the same file is uploaded again", async () => {
    const listItems: unknown[] = [];
    installFetchMock(
      baseRoutes(clerkSession(), [
        route("GET", "/api/v1/registrar/imports", () =>
          jsonResponse({
            items: listItems,
            total: listItems.length,
            limit: 100,
            offset: 0,
          }),
        ),
        route("POST", "/api/v1/registrar/imports", () => {
          listItems.splice(0, listItems.length, validatedBatch);
          return jsonResponse(validatedDetail, 201);
        }),
        route("GET", "/api/v1/registrar/imports/batch-1", () =>
          jsonResponse(validatedDetail),
        ),
      ]),
    );
    renderRoute("/registrar/imports");

    const file = new File(["template_version,external_reference\n"], "eligibility.csv", {
      type: "text/csv",
    });
    const user = userEvent.setup();
    const firstInput = await screen.findByLabelText(/CSV file/);
    await user.upload(firstInput as HTMLInputElement, file);
    await user.click(
      screen.getByRole("button", { name: "Upload and dry run" }),
    );
    expect(
      await screen.findByText(
        "Dry run completed: 2 valid and 1 invalid rows.",
      ),
    ).toBeInTheDocument();
    await screen.findAllByText("eligibility.csv");

    fireEvent.click(screen.getAllByRole("button", { name: "Close" })[0]);
    const secondInput = await screen.findByLabelText(/CSV file/);
    await user.upload(secondInput as HTMLInputElement, file);
    await user.click(
      screen.getByRole("button", { name: "Upload and dry run" }),
    );
    expect(
      await screen.findByText(
        "This exact file was uploaded before; the existing batch was reopened.",
      ),
    ).toBeInTheDocument();
  });

  it("does not expose the import screen to teachers", async () => {
    const session = makeSession(
      makeUserForRole("TEACHER", {
        id: "user-teacher",
        email: "teacher@example.com",
        display_name: "Tina Teacher",
        mfa_enabled: true,
        mfa_required: false,
      }),
    );
    installFetchMock(appRoutes(session));
    renderRoute("/registrar/imports");
    expect(
      await screen.findByText("Not available for this account"),
    ).toBeInTheDocument();
  });
});
