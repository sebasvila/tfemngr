import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { makeOutboxEvent, makeSession, makeUserForRole } from "../test/fixtures";
import { appRoutes } from "../test/api";
import { installFetchMock, jsonResponse, route } from "../test/http";
import { renderRoute } from "../test/renderRoute";

const session = makeSession(
  makeUserForRole("SUPERUSER", {
    id: "user-admin",
    email: "admin@example.com",
    display_name: "Administrator",
    mfa_enabled: true,
    mfa_required: true,
    last_login_at: "2026-10-25T20:00:00Z",
  }),
);

const deadEvent = makeOutboxEvent({
  id: "dead-1",
  dedupe_key: "test-email:dead",
  status: "DEAD_LETTER",
  attempts: 2,
  max_attempts: 2,
  last_error: "RuntimeError: forced SMTP failure",
});

describe("Outbox administration", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows a dead-letter reason, retries it, and queues a test email", async () => {
    let retried = false;
    let testEmailBody: unknown = null;
    installFetchMock(
      appRoutes(session, [
        route("GET", "/api/v1/admin/outbox/events", () =>
          jsonResponse({
            items: [deadEvent],
            total: 1,
            limit: 25,
            offset: 0,
          }),
        ),
        route("POST", "/api/v1/admin/outbox/events/dead-1/retry", () => {
          retried = true;
          return jsonResponse({
            event: {
              ...deadEvent,
              status: "PENDING",
              max_attempts: deadEvent.max_attempts + 6,
            },
          });
        }),
        route(
          "POST",
          "/api/v1/admin/outbox/test-email",
          async (request) => {
            testEmailBody = await request.clone().json();
            return jsonResponse(
              {
                event: {
                  ...deadEvent,
                  id: "queued-1",
                  status: "PENDING",
                  attempts: 0,
                },
                deduplicated: false,
              },
              202,
            );
          },
        ),
      ]),
    );

    renderRoute("/admin/outbox");

    expect(await screen.findByRole("heading", { name: "Outbox" })).toBeInTheDocument();
    expect(await screen.findByText("RuntimeError: forced SMTP failure")).toBeInTheDocument();
    const eventsHeading = await screen.findByRole("heading", { name: "Events" });
    const eventsLine = eventsHeading.closest(".title-with-count");
    expect(eventsLine).not.toBeNull();
    expect(within(eventsLine as HTMLElement).getByText("1")).toHaveClass(
      "count-chip",
    );
    expect(
      screen.getByText(
        "The message is queued now and sent automatically. Check the recipient and language before sending.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(/API only writes an outbox event/)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    await waitFor(() => expect(retried).toBe(true));
    expect(await screen.findByText(/returned to the queue/)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/^Recipient\b/), {
      target: { value: "test-recipient@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^Email language\b/), { target: { value: "en" } });
    fireEvent.click(screen.getByRole("button", { name: "Queue test email" }));

    await waitFor(() => {
      expect(testEmailBody).toEqual({
        recipient: "test-recipient@example.com",
        locale: "en",
      });
    });
    expect(await screen.findByText(/Test email queued/)).toBeInTheDocument();
  });
});
