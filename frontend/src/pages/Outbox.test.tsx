import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { createMemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import App from "../App";
import { routes } from "../app/routes";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function requestOf(input: RequestInfo | URL, init?: RequestInit): Request {
  return input instanceof Request ? input : new Request(String(input), init);
}

const adminUser = {
  id: "user-admin",
  email: "admin@example.com",
  display_name: "Administrator",
  locale: "en",
  status: "ACTIVE",
  roles: ["SUPERUSER"],
  version: 1,
  must_change_password: false,
  mfa_enabled: true,
  mfa_required: true,
  last_login_at: "2026-10-25T20:00:00Z",
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T20:00:00Z",
};

const session = {
  user: adminUser,
  next_step: null,
  csrf_token: "csrf-token",
  expires_at: "2026-10-26T08:00:00Z",
};

const deadEvent = {
  id: "dead-1",
  event_type: "notification.email.requested",
  schema_version: 1,
  aggregate_type: "notification",
  aggregate_id: "dead-1",
  dedupe_key: "test-email:dead",
  status: "DEAD_LETTER",
  attempts: 2,
  max_attempts: 2,
  available_at: "2026-10-26T08:00:00Z",
  claimed_by: null,
  last_error: "RuntimeError: forced SMTP failure",
  created_at: "2026-10-26T07:55:00Z",
  updated_at: "2026-10-26T08:00:00Z",
  completed_at: null,
  recipient: "test-recipient@example.com",
  template_key: "test-message",
  locale: "ca",
};

function renderPath(path: string) {
  const router = createMemoryRouter(routes, { initialEntries: [path] });
  return render(<App router={router} />);
}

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
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const request = requestOf(input, init);
      const path = new URL(request.url).pathname;
      if (path === "/api/v1/auth/session") {
        return jsonResponse(session);
      }
      if (path === "/api/v1/admin/outbox/events") {
        return jsonResponse({
          items: [deadEvent],
          total: 1,
          limit: 25,
          offset: 0,
        });
      }
      if (path === "/api/v1/admin/outbox/events/dead-1/retry") {
        retried = true;
        return jsonResponse({
          event: { ...deadEvent, status: "PENDING", max_attempts: deadEvent.max_attempts + 6 },
        });
      }
      if (path === "/api/v1/admin/outbox/test-email") {
        testEmailBody = await request.clone().json();
        return jsonResponse(
          {
            event: { ...deadEvent, id: "queued-1", status: "PENDING", attempts: 0 },
            deduplicated: false,
          },
          202,
        );
      }
      return jsonResponse({}, 404);
    });
    vi.stubGlobal("fetch", fetchMock);

    renderPath("/admin/outbox");

    expect(await screen.findByRole("heading", { name: "Outbox" })).toBeInTheDocument();
    expect(await screen.findByText("RuntimeError: forced SMTP failure")).toBeInTheDocument();
    expect(
      screen.getByText(
        "The message is queued now and sent automatically. Check the recipient and language before sending.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(/API only writes an outbox event/)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    await waitFor(() => expect(retried).toBe(true));
    expect(await screen.findByText(/returned to the queue/)).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Recipient"), {
      target: { value: "test-recipient@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Email language"), { target: { value: "en" } });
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
