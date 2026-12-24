import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../test/api";
import { makeSession, makeUserForRole } from "../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../test/http";
import { renderRoute } from "../test/renderRoute";

const call = {
  id: "call-1",
  term_id: "term-1",
  code: "T1-ORD",
  name: "Ordinary call",
  kind: "ORDINARY",
  submission_deadline: "2026-11-15T23:59:00Z",
  enrolment_opens_at: "2026-09-01T08:00:00Z",
  enrolment_closes_at: "2026-11-15T23:59:00Z",
  defence_starts_on: "2026-12-01",
  defence_ends_on: "2026-12-18",
  consecutive_service_limit: null,
  max_simultaneous_defences: null,
  solver_time_limit_seconds: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2026-11-17",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-01T09:00:00Z",
  updated_at: "2026-10-01T09:00:00Z",
};

const appointment = {
  id: "appt-1",
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  student_id: "student-1",
  student_name: "Ada Student",
  committee_id: "committee-1",
  call_id: "call-1",
  slot_id: "slot-1",
  slot_date: "2026-12-02",
  start_time: "09:00:00",
  end_time: "10:00:00",
  room_id: "room-1",
  room_code: "AULA-1",
  room_name: "Aula 1",
  state: "CONFIRMED",
  source: "SCHEDULING_RUN",
  pinned: true,
  run_id: "run-1",
  confirmed_by_user_id: "user-clerkadmin",
  confirmed_at: "2026-10-02T09:00:00Z",
  cancelled_by_user_id: null,
  cancelled_at: null,
  cancel_reason: null,
  superseded_by_id: null,
  version: 1,
  created_at: "2026-10-02T09:00:00Z",
  updated_at: "2026-10-02T09:00:00Z",
};

const targetSlot = {
  id: "slot-2",
  call_id: "call-1",
  slot_date: "2026-12-03",
  start_time: "10:00:00",
  end_time: "11:00:00",
};

async function chooseSlot(
  dialog: HTMLElement,
  optionName = /10:00 – 11:00/,
) {
  const picker = within(dialog).getByRole("combobox", {
    name: /Candidate target slots/,
  });
  fireEvent.click(picker);
  const option = await within(dialog).findByRole(
    "option",
    { name: optionName },
    { timeout: 2000 },
  );
  fireEvent.click(option);
}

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

function schedulingConsoleRoute(
  appointmentValue: typeof appointment | null = appointment,
) {
  return route("GET", "/api/v1/scheduling-console", () =>
    jsonResponse({
      calls: { items: [call], total: 1, limit: 100, offset: 0 },
      rooms: { items: [], total: 0, limit: 100, offset: 0 },
      default_call_id: "call-1",
      runs: { items: [], total: 0, limit: 50, offset: 0 },
      appointments: {
        items: appointmentValue ? [appointmentValue] : [],
        total: appointmentValue ? 1 : 0,
        limit: 50,
        offset: 0,
      },
    }),
  );
}

function baseRoutes(
  session: ReturnType<typeof clerkSession>,
  extra: ReturnType<typeof route>[] = [],
  appointmentValue = appointment,
) {
  return appRoutes(session, [
    ...extra,
    schedulingConsoleRoute(appointmentValue),
    route("GET", "/api/v1/defence-calls", () =>
      jsonResponse({ items: [call], total: 1, limit: 100, offset: 0 }),
    ),
    route("GET", "/api/v1/defence-calls/call-1/appointments", () =>
      jsonResponse({
        items: [appointmentValue],
        total: 1,
        limit: 100,
        offset: 0,
      }),
    ),
    route("GET", "/api/v1/defence-calls/call-1/scheduling-runs", () =>
      jsonResponse({ items: [], total: 0, limit: 50, offset: 0 }),
    ),
    route(
      "GET",
      "/api/v1/defence-appointments/appt-1/target-slots",
      () => jsonResponse({ items: [targetSlot] }),
    ),
  ]);
}

describe("appointment candidate target slots", () => {
  beforeEach(() => {
    localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows only candidate target slots for rescheduling", async () => {
    let rescheduleBody: unknown = null;
    installFetchMock(
      baseRoutes(clerkSession(), [
        route(
          "POST",
          "/api/v1/defence-appointments/appt-1/reschedule",
          async (request) => {
            rescheduleBody = await request.clone().json();
            return jsonResponse({
              ...appointment,
              slot_id: "slot-2",
              slot_date: "2026-12-03",
              start_time: "10:00:00",
              end_time: "11:00:00",
              version: 2,
            });
          },
        ),
      ]),
    );
    renderRoute("/scheduling");

    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Reschedule" }));
    const dialog = await screen.findByRole("dialog");
    expect(
      await within(dialog).findByText("Candidate target slots"),
    ).toBeInTheDocument();
    const reason = within(dialog).getByLabelText(/^Reason\b/);
    expect(reason).toBeRequired();
    expect(
      reason.closest(".textarea-field")?.querySelector(".field-requirement"),
    ).toHaveClass("is-required");
    expect(
      within(dialog).getByText(
        "Optional when moving a provisional appointment; required for rescheduling or cancelling.",
      ),
    ).toBeInTheDocument();
    expect(reason.getAttribute("aria-describedby")).toContain("scheduling-reason-help");
    await chooseSlot(dialog);
    expect(await within(dialog).findByText(/3 Dec 2026/)).toBeInTheDocument();
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "Room conflict on the original date." },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Apply change" }));
    await waitFor(() =>
      expect(rescheduleBody).toEqual({
        version: 1,
        slot_id: "slot-2",
        reason: "Room conflict on the original date.",
      }),
    );
    expect(
      await screen.findByText("The appointment was rescheduled."),
    ).toBeInTheDocument();
  });

  it("filters target slots by date, loads more dates, and submits the chosen slot", async () => {
    const requests: URLSearchParams[] = [];
    let rescheduleBody: unknown = null;
    const laterSlot = {
      ...targetSlot,
      id: "slot-3",
      slot_date: "2026-12-04",
      start_time: "09:00:00",
      end_time: "10:00:00",
    };
    installFetchMock(
      baseRoutes(clerkSession(), [
        route(
          "GET",
          "/api/v1/defence-appointments/appt-1/target-slots",
          (request) => {
            const params = new URL(request.url).searchParams;
            requests.push(params);
            const slotDate = params.get("slot_date");
            const offset = Number(params.get("offset") ?? "0");
            if (slotDate === "2026-12-04") {
              return jsonResponse({
                items: [laterSlot],
                total: 1,
                limit: 50,
                offset: 0,
              });
            }
            return jsonResponse({
              items: offset > 0 ? [laterSlot] : [targetSlot],
              total: 2,
              limit: 50,
              offset,
            });
          },
        ),
        route(
          "POST",
          "/api/v1/defence-appointments/appt-1/reschedule",
          async (request) => {
            rescheduleBody = await request.clone().json();
            return jsonResponse({
              ...appointment,
              slot_id: "slot-3",
              slot_date: "2026-12-04",
              start_time: "09:00:00",
              end_time: "10:00:00",
              version: 2,
            });
          },
        ),
      ]),
    );
    renderRoute("/scheduling");

    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Reschedule" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(
      within(dialog).getByRole("combobox", {
        name: /Candidate target slots/,
      }),
    );
    await within(dialog).findByRole(
      "option",
      { name: /10:00 – 11:00/ },
      { timeout: 2000 },
    );
    expect(requests[0].get("slot_date")).toBeNull();
    expect(requests[0].get("limit")).toBe("50");
    expect(requests[0].get("offset")).toBe("0");

    fireEvent.click(
      within(dialog).getByRole("button", { name: "Load more dates" }),
    );
    await within(dialog).findByRole(
      "option",
      { name: /09:00 – 10:00/ },
      { timeout: 2000 },
    );
    expect(
      requests.some((params) => params.get("offset") === "1"),
    ).toBe(true);

    fireEvent.change(within(dialog).getByLabelText("Filter by date"), {
      target: { value: "2026-12-04" },
    });
    await waitFor(() =>
      expect(
        requests.some(
          (params) =>
            params.get("slot_date") === "2026-12-04" &&
            params.get("offset") === "0",
        ),
      ).toBe(true),
    );
    const filtered = await within(dialog).findByRole(
      "option",
      { name: /09:00 – 10:00/ },
      { timeout: 2000 },
    );
    fireEvent.click(filtered);
    expect(
      within(dialog).getByRole("combobox", {
        name: /Candidate target slots/,
      }),
    ).toHaveTextContent("09:00 – 10:00");
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "Room conflict on the original date." },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Apply change" }));
    await waitFor(() =>
      expect(rescheduleBody).toEqual({
        version: 1,
        slot_id: "slot-3",
        reason: "Room conflict on the original date.",
      }),
    );
  });

  it("marks the scheduling reason optional for move and required for cancel", async () => {
    const provisional = { ...appointment, state: "PROVISIONAL" };
    installFetchMock(baseRoutes(clerkSession(), [], provisional));
    renderRoute("/scheduling");

    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Move" }));
    const moveDialog = await screen.findByRole("dialog");
    const moveReason = within(moveDialog).getByLabelText(/^Reason\b/);
    expect(
      moveReason.closest(".textarea-field")?.querySelector(".field-requirement"),
    ).toHaveClass("is-optional");
    expect(moveReason).not.toBeRequired();
    expect(moveReason).not.toHaveAttribute("aria-required");
    fireEvent.click(
      within(moveDialog).getByRole("button", { name: "Cancel" }),
    );

    fireEvent.click(screen.getByRole("button", { name: "Cancel" }));
    const cancelDialog = await screen.findByRole("dialog");
    const cancelReason = within(cancelDialog).getByLabelText(/^Reason\b/);
    expect(
      cancelReason.closest(".textarea-field")?.querySelector(".field-requirement"),
    ).toHaveClass("is-required");
    expect(cancelReason).toBeRequired();
    expect(cancelReason).toHaveAttribute("aria-required", "true");
  });

  it("shows an empty candidate state without a slot selector", async () => {
    installFetchMock(
      appRoutes(clerkSession(), [
        schedulingConsoleRoute(),
        route("GET", "/api/v1/defence-calls", () =>
          jsonResponse({ items: [call], total: 1, limit: 100, offset: 0 }),
        ),
        route("GET", "/api/v1/defence-calls/call-1/appointments", () =>
          jsonResponse({
            items: [appointment],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/defence-calls/call-1/scheduling-runs", () =>
          jsonResponse({ items: [], total: 0, limit: 50, offset: 0 }),
        ),
        route(
          "GET",
          "/api/v1/defence-appointments/appt-1/target-slots",
          () => jsonResponse({ items: [] }),
        ),
      ]),
    );
    renderRoute("/scheduling");

    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Reschedule" }));
    const dialog = await screen.findByRole("dialog");
    fireEvent.click(
      within(dialog).getByRole("combobox", {
        name: /Candidate target slots/,
      }),
    );
    expect(
      await within(dialog).findByText(
        "No candidate slot is currently available. Try again after the schedule changes.",
      ),
    ).toBeInTheDocument();
    expect(within(dialog).queryByRole("option")).not.toBeInTheDocument();
  });

  it("explains a final constraint failure after saving", async () => {
    installFetchMock(
      baseRoutes(clerkSession(), [
        route(
          "POST",
          "/api/v1/defence-appointments/appt-1/reschedule",
          () =>
            jsonResponse(
              {
                type: "urn:tfemngr:problem:appointment-constraint-violated",
                title: "Conflict",
                status: 409,
                detail: "No room can host the appointment in the selected slot.",
                instance: "/api/v1/defence-appointments/appt-1/reschedule",
                code: "APPOINTMENT_CONSTRAINT_VIOLATED",
                trace_id: "trace-1",
                errors: [{ field: "appointment", message: "CONSECUTIVE_LIMIT" }],
              },
              409,
            ),
        ),
      ]),
    );
    renderRoute("/scheduling");

    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Reschedule" }));
    const dialog = await screen.findByRole("dialog");
    await chooseSlot(dialog);
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "Try the candidate slot." },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Apply change" }));
    expect(
      await within(dialog).findByText(
        "The selected target slot cannot host this appointment. Choose another candidate slot.",
      ),
    ).toBeInTheDocument();
  });

  it("explains a past target slot after saving", async () => {
    installFetchMock(
      baseRoutes(clerkSession(), [
        route(
          "POST",
          "/api/v1/defence-appointments/appt-1/reschedule",
          () =>
            jsonResponse(
              {
                type: "urn:tfemngr:problem:appointment-constraint-violated",
                title: "Conflict",
                status: 409,
                detail: "The defence slot has already started.",
                instance: "/api/v1/defence-appointments/appt-1/reschedule",
                code: "APPOINTMENT_CONSTRAINT_VIOLATED",
                trace_id: "trace-1",
                errors: [{ field: "appointment", message: "SLOT_PAST" }],
              },
              409,
            ),
        ),
      ]),
    );
    renderRoute("/scheduling");

    await screen.findByText("Reliable systems");
    fireEvent.click(screen.getByRole("button", { name: "Reschedule" }));
    const dialog = await screen.findByRole("dialog");
    await chooseSlot(dialog);
    fireEvent.change(within(dialog).getByRole("textbox"), {
      target: { value: "Try the candidate slot." },
    });
    fireEvent.click(within(dialog).getByRole("button", { name: "Apply change" }));
    expect(
      await within(dialog).findByText(
        "That slot has already started. Choose a future slot.",
      ),
    ).toBeInTheDocument();
  });
});
