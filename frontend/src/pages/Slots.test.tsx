import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../test/api";
import { makeSession, makeUserForRole } from "../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../test/http";
import { renderRoute } from "../test/renderRoute";

const session = makeSession(
  makeUserForRole("CLERK_ADMIN", {
    mfa_enabled: true,
    mfa_required: true,
  }),
);

const call = {
  id: "call-1",
  term_id: "term-1",
  code: "T1-ORD",
  name: "Ordinary call",
  kind: "ORDINARY",
  submission_deadline: "2026-11-15T23:59:00Z",
  defence_starts_on: "2026-12-01",
  defence_ends_on: "2026-12-03",
  status: "ACTIVE",
  consecutive_service_limit: null,
  max_simultaneous_defences: null,
  solver_time_limit_seconds: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2026-11-17",
  version: 1,
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

const room = {
  id: "room-1",
  code: "AULA-1",
  name: "Aula 1",
  concurrent_defences: 1,
  status: "ACTIVE",
  version: 1,
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

const pattern = {
  id: "pattern-1",
  call_id: "call-1",
  start_time: "09:00:00",
  end_time: "11:00:00",
  slot_size_minutes: 60,
  excluded_dates: ["2026-12-02"],
  version: 1,
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

const slots = [
  {
    id: "slot-1",
    call_id: "call-1",
    pattern_id: "pattern-1",
    slot_date: "2026-12-01",
    start_time: "09:00:00",
    end_time: "10:00:00",
    created_at: "2026-11-01T09:00:00Z",
  },
  {
    id: "slot-2",
    call_id: "call-1",
    pattern_id: "pattern-1",
    slot_date: "2026-12-01",
    start_time: "10:00:00",
    end_time: "11:00:00",
    created_at: "2026-11-01T09:00:00Z",
  },
  {
    id: "slot-3",
    call_id: "call-1",
    pattern_id: "pattern-1",
    slot_date: "2026-12-03",
    start_time: "09:00:00",
    end_time: "10:00:00",
    created_at: "2026-11-01T09:00:00Z",
  },
  {
    id: "slot-4",
    call_id: "call-1",
    pattern_id: "pattern-1",
    slot_date: "2026-12-03",
    start_time: "10:00:00",
    end_time: "11:00:00",
    created_at: "2026-11-01T09:00:00Z",
  },
];

const blackout = {
  id: "blackout-1",
  call_id: "call-1",
  room_id: "room-1",
  slot_id: "slot-1",
  slot_date: "2026-12-01",
  start_time: "09:00:00",
  end_time: "10:00:00",
  reason: "Maintenance",
  created_at: "2026-11-01T09:00:00Z",
};

function list(items: unknown[], limit = 100) {
  return {
    items,
    total: items.length,
    limit,
    offset: 0,
  };
}

describe("slots administration", () => {
  let released = false;
  let createdBody: unknown = null;
  let createResult: unknown = null;
  let patternBody: unknown = null;

  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
    released = false;
    createdBody = null;
    createResult = {
      items: [blackout],
      total: 1,
      created: 1,
      already_blocked: 0,
      conflicted: 0,
    };
    patternBody = null;
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  function installRoutes() {
    installFetchMock(
      appRoutes(session, [
        route("GET", "/api/v1/defence-calls", () => jsonResponse(list([call]))),
        route("GET", "/api/v1/rooms", () => jsonResponse(list([room]))),
        route("GET", "/api/v1/defence-calls/call-1/slot-patterns", () =>
          jsonResponse(list([pattern], 1)),
        ),
        route("GET", "/api/v1/defence-calls/call-1/slots", (request) => {
          const slotDate = new URL(request.url).searchParams.get("slot_date");
          const items = slotDate
            ? slots.filter((slot) => slot.slot_date === slotDate)
            : slots;
          return jsonResponse(list(items));
        }),
        route("GET", "/api/v1/defence-calls/call-1/blackouts", () =>
          jsonResponse(list(released ? [] : [blackout])),
        ),
        route(
          "POST",
          "/api/v1/defence-calls/call-1/blackouts",
          async (request) => {
            createdBody = await request.clone().json();
            return jsonResponse(createResult, 201);
          },
        ),
        route(
          "POST",
          /^\/api\/v1\/defence-calls\/call-1\/blackouts\/blackout-1\/release$/,
          () => {
            released = true;
            return new Response(null, { status: 204 });
          },
        ),
        route(
          "POST",
          "/api/v1/defence-calls/call-1/slot-patterns",
          async (request) => {
            patternBody = await request.clone().json();
            return jsonResponse(pattern);
          },
        ),
      ]),
    );
  }

  it("blocks and releases a room in the selected date and slot", async () => {
    installRoutes();
    renderRoute("/admin/slots");

    expect(await screen.findByLabelText("Defence call")).toBeInTheDocument();
    expect(
      await screen.findByText("1 of 3 defence dates excluded."),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("checkbox", { name: /Wed, 2 Dec 2026/ }),
    ).toBeChecked();

    const blockedSlot = await screen.findByRole("checkbox", {
      name: /09:00–10:00/,
    });
    expect(blockedSlot).toBeDisabled();

    fireEvent.click(
      screen.getByRole("checkbox", { name: /10:00–11:00/ }),
    );
    fireEvent.change(screen.getByLabelText(/^Reason\b/), {
      target: { value: "Maintenance" },
    });
    fireEvent.click(
      screen.getByRole("button", { name: "Block selected slots" }),
    );

    await waitFor(() =>
      expect(createdBody).toEqual({
        scope: "SLOTS",
        room_id: "room-1",
        slot_ids: ["slot-2"],
        reason: "Maintenance",
      }),
    );
    expect(await screen.findByText("Room blackout saved.")).toBeInTheDocument();

    const releaseButton = screen.getByRole("button", {
      name: /^Release blackout for AULA-1 — Aula 1 ·/,
    });
    expect(releaseButton).toHaveAttribute("title", "Release blackout");
    expect(
      releaseButton.querySelector('svg[data-icon="releaseBlackout"]'),
    ).not.toBeNull();
    expect(releaseButton).toHaveClass("icon-action--neutral");
    fireEvent.click(releaseButton);
    const dialog = await screen.findByRole("alertdialog");
    expect(
      within(dialog).getByText(/AULA-1 — Aula 1/),
    ).toBeInTheDocument();
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Release blackout" }),
    );

    await waitFor(() => expect(released).toBe(true));
    expect(await screen.findByText("Room blackout released.")).toBeInTheDocument();
  });

  it("confirms and blocks the selected room for all slots on the day", async () => {
    createResult = {
      items: [blackout],
      total: 2,
      created: 2,
      already_blocked: 1,
      conflicted: 0,
    };
    installRoutes();
    renderRoute("/admin/slots");

    await screen.findByText("1 of 3 defence dates excluded.");
    fireEvent.change(screen.getByLabelText(/^Reason\b/), {
      target: { value: "Deep clean" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Block all day" }));

    const dialog = await screen.findByRole("alertdialog");
    expect(within(dialog).getByText(/AULA-1 — Aula 1/)).toBeInTheDocument();
    expect(within(dialog).getByText(/Tue, 1 Dec 2026/)).toBeInTheDocument();
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Block all day" }),
    );

    await waitFor(() =>
      expect(createdBody).toEqual({
        scope: "DAY",
        room_id: "room-1",
        slot_date: "2026-12-01",
        reason: "Deep clean",
      }),
    );
    expect(
      await screen.findByText(
        "Blocked: 2. Already blocked: 1. Skipped for confirmed defence: 0.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument();
  });

  it("confirms the whole call and reports skipped confirmed defences", async () => {
    createResult = {
      items: [],
      total: 2,
      created: 2,
      already_blocked: 0,
      conflicted: 1,
    };
    installRoutes();
    renderRoute("/admin/slots");

    await screen.findByText("1 of 3 defence dates excluded.");
    fireEvent.change(screen.getByLabelText(/^Reason\b/), {
      target: { value: "Works" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Block all dates" }));

    const dialog = await screen.findByRole("alertdialog");
    expect(
      within(dialog).getByText(/across the call's 2 active defence dates/),
    ).toBeInTheDocument();
    const confirm = within(dialog).getByRole("button", {
      name: "Block all dates",
    });
    expect(confirm).toHaveClass("button-danger");
    fireEvent.click(confirm);

    await waitFor(() =>
      expect(createdBody).toEqual({
        scope: "CALL",
        room_id: "room-1",
        reason: "Works",
      }),
    );
    const warning = await screen.findByRole("alert");
    expect(warning).toHaveTextContent(
      "Blocked: 2. Already blocked: 0. Skipped for confirmed defence: 1.",
    );
    expect(warning).toHaveClass("form-warning");
  });

  it("merges the replacement warning into the pattern subtitle", async () => {
    installRoutes();
    renderRoute("/admin/slots");

    const lede = await screen.findByText(/One daily window per call/);
    expect(lede).toHaveTextContent(
      "Saving a replacement deletes the current slots and their room blackouts.",
    );
    await screen.findByText("1 of 3 defence dates excluded.");
    expect(document.querySelector(".form-grid-compact")).not.toBeNull();
  });

  it("asks before replacing an existing pattern", async () => {
    installRoutes();
    renderRoute("/admin/slots");

    await screen.findByText("1 of 3 defence dates excluded.");
    fireEvent.click(screen.getByRole("button", { name: "Save changes" }));

    const dialog = await screen.findByRole("alertdialog");
    expect(
      within(dialog).getByText(/4 generated slots and remove the current room blackouts \(1\)/),
    ).toBeInTheDocument();
    fireEvent.click(
      within(dialog).getByRole("button", { name: "Replace pattern" }),
    );

    await waitFor(() =>
      expect(patternBody).toEqual({
        start_time: "09:00:00",
        end_time: "11:00:00",
        slot_size_minutes: 60,
        excluded_dates: ["2026-12-02"],
      }),
    );
    expect(
      await screen.findByText("Slot pattern saved and slots regenerated."),
    ).toBeInTheDocument();
  });

  it("explains when the slot length does not divide the window", async () => {
    installRoutes();
    renderRoute("/admin/slots");

    await screen.findByText("1 of 3 defence dates excluded.");
    const slotLength = screen.getByRole("spinbutton", {
      name: /^Slot length \(minutes\)/,
    });
    fireEvent.change(slotLength, { target: { value: "45" } });

    expect(
      await screen.findByText(/120-minute window cannot be divided/),
    ).toBeInTheDocument();
    expect(slotLength).toHaveAttribute("aria-invalid", "true");
    expect(
      screen.getByRole("button", { name: "Save changes" }),
    ).toBeDisabled();

    fireEvent.change(slotLength, { target: { value: "30" } });
    await waitFor(() =>
      expect(
        screen.queryByText(/120-minute window cannot be divided/),
      ).not.toBeInTheDocument(),
    );
    expect(
      screen.getByRole("button", { name: "Save changes" }),
    ).toBeEnabled();
  });
});
