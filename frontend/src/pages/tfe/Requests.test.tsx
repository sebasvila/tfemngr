import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { listRoute } from "../../test/api";
import { makeTopicRequest } from "../../test/fixtures";
import { jsonResponse, route } from "../../test/http";
import {
  installTfe,
  renderTfe,
  session,
  student,
  teacherSession,
  topic,
} from "./testSupport";

describe("TFE request workflows", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("keeps My requests after assignment but removes the unused Back to topics action", async () => {
    installTfe(session, [
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          status: "ACCEPTED",
          thesis_id: "thesis-1",
          thesis_status: "PENDING_REGISTRAR_INSCRIPTION",
          topic_title: topic.title,
          student_name: student.display_name,
        }),
      ]),
    ]);
    renderTfe("/requests");

    expect(await screen.findByRole("heading", { name: "My requests" })).toBeInTheDocument();
    expect(await screen.findByRole("link", { name: "Open thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-1/workspace",
    );
    expect(screen.queryByRole("columnheader", { name: "Student" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "Back to topics" })).not.toBeInTheDocument();
  });

  it("keeps a student's pending request in their own list", async () => {
    installTfe(session, [
      route("GET", "/api/v1/my-thesis", () => jsonResponse(null)),
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          status: "PENDING",
          thesis_id: null,
          topic_title: "Reliable systems",
          student_name: student.display_name,
          student_email: student.email,
        }),
      ]),
    ]);
    renderTfe("/requests");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Withdraw request" })).toBeInTheDocument();
  });

  it("opens a requested topic's full details from the request row", async () => {
    installTfe(session, [
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          status: "PENDING",
          thesis_id: null,
          topic_title: topic.title,
          student_name: student.display_name,
          student_email: student.email,
        }),
      ]),
      route("GET", "/api/v1/topics/topic-1", () =>
        jsonResponse({
          ...topic,
          abstract: "Full requested topic details.",
          coadvisor: {
            teacher_id: "teacher-2",
            external_person_id: null,
            display_name: "Co Teacher",
            short_name: "C. Teacher",
            organisation: null,
            email: "co.teacher@example.com",
          },
        }),
      ),
    ]);
    renderTfe("/requests");

    fireEvent.click(
      await screen.findByRole("button", {
        name: "Open the offer details for Reliable systems",
      }),
    );

    const dialog = await screen.findByRole("dialog", { name: "Reliable systems" });
    expect(
      within(dialog).getByText("Full requested topic details."),
    ).toBeInTheDocument();
    expect(within(dialog).getByText(/Co-advisor: Co Teacher/)).toBeInTheDocument();
  });

  it("asks before withdrawing a request and does nothing on cancel", async () => {
    let withdrawn = 0;
    installTfe(session, [
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          status: "PENDING",
          thesis_id: null,
          topic_title: "Reliable systems",
          student_name: student.display_name,
          student_email: student.email,
        }),
      ]),
      route("POST", "/api/v1/topic-requests/request-1/withdraw", () => {
        withdrawn += 1;
        return jsonResponse({});
      }),
    ]);
    renderTfe("/requests");

    fireEvent.click(await screen.findByRole("button", { name: "Withdraw request" }));
    let confirm = await screen.findByRole("alertdialog", { name: "Withdraw your request?" });
    expect(
      within(confirm).getByText(
        "The advisor or tutor of “Reliable systems” is notified. You cannot request this topic again.",
      ),
    ).toBeInTheDocument();
    fireEvent.click(within(confirm).getByRole("button", { name: "Cancel" }));
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    expect(withdrawn).toBe(0);

    fireEvent.click(screen.getByRole("button", { name: "Withdraw request" }));
    confirm = await screen.findByRole("alertdialog", { name: "Withdraw your request?" });
    fireEvent.click(within(confirm).getByRole("button", { name: "Withdraw request" }));
    expect(await screen.findByText("Request withdrawn.")).toBeInTheDocument();
    expect(withdrawn).toBe(1);
  });

  it("shows the request confirmation on My requests after leaving the catalogue", async () => {
    let requested = false;
    const pending = {
      id: "request-1",
      topic_id: "topic-1",
      topic_title: topic.title,
      student_id: "student-1",
      student_name: student.display_name,
      degree_id: "degree-1",
      degree_code: "GINF",
      status: "PENDING",
      topic_status: "OPEN",
      thesis_id: null,
      version: 1,
      created_at: topic.created_at,
      updated_at: topic.updated_at,
    };
    installTfe(session, [
      listRoute("/api/v1/topics", [topic]),
      route("GET", "/api/v1/topic-requests", () =>
        jsonResponse({
          items: requested ? [pending] : [],
          total: requested ? 1 : 0,
          limit: 100,
          offset: 0,
        }),
      ),
      route("POST", "/api/v1/topics/topic-1/requests", () => {
        requested = true;
        return jsonResponse(pending);
      }),
    ]);
    const { router } = renderTfe("/topics");

    fireEvent.click(await screen.findByRole("button", { name: "Request topic" }));
    fireEvent.click(
      within(await screen.findByRole("alertdialog")).getByRole("button", {
        name: "Request topic",
      }),
    );

    expect(await screen.findByRole("heading", { name: "My requests" })).toBeInTheDocument();
    expect(screen.getByRole("status")).toHaveTextContent(
      "Request sent to the topic advisor or tutor.",
    );
    expect(router.state.location.pathname).toBe("/requests");
  });

  it("asks before rejecting a request and names the student", async () => {
    let rejected = false;
    const pending = {
      id: "pending-1",
      topic_id: "topic-2",
      topic_title: "Embedded systems",
      student_id: "student-3",
      student_name: "Cesc Student",
      student_email: "cesc@example.com",
      degree_id: "degree-1",
      degree_code: "GINF",
      status: "PENDING",
      topic_status: "OPEN",
      thesis_id: null,
      version: 1,
      created_at: "2026-11-05T09:00:00Z",
      updated_at: "2026-11-05T09:00:00Z",
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/topic-requests", () =>
        jsonResponse({
          items: rejected ? [] : [pending],
          total: rejected ? 0 : 1,
          limit: 100,
          offset: 0,
        }),
      ),
      route("POST", "/api/v1/topic-requests/pending-1/reject", () => {
        rejected = true;
        return jsonResponse({ ...pending, status: "REJECTED" });
      }),
    ]);
    renderTfe("/requests");

    fireEvent.click(await screen.findByRole("button", { name: "Reject" }));
    const confirm = await screen.findByRole("alertdialog", {
      name: "Reject Cesc Student’s request?",
    });
    expect(
      within(confirm).getByText(
        "Cesc Student is notified and cannot request “Embedded systems” again.",
      ),
    ).toBeInTheDocument();
    expect(rejected).toBe(false);
    fireEvent.click(within(confirm).getByRole("button", { name: "Reject request" }));
    expect(await screen.findByText("Request rejected.")).toBeInTheDocument();
    expect(rejected).toBe(true);
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
  });

  it("shows a draft thesis as awaiting the student's acceptance", async () => {
    installTfe(session, [
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          status: "ACCEPTED",
          topic_status: "ASSIGNED",
          thesis_id: "thesis-1",
          thesis_status: "DRAFT",
          topic_title: topic.title,
          student_name: student.display_name,
        }),
      ]),
    ]);
    renderTfe("/requests");

    expect(await screen.findByText("Awaiting your acceptance")).toBeInTheDocument();
    expect(screen.getByText("Draft thesis ready")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Review thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-1/workspace",
    );
  });

  it("groups teacher requests by topic", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/topic-requests", (request) => {
        expect(new URL(request.url).searchParams.get("workspace")).toBe("TEACHER");
        return jsonResponse({
          items: [
            makeTopicRequest({
              status: "ACCEPTED",
              topic_status: "ASSIGNED",
              thesis_id: "thesis-1",
              thesis_status: "DRAFT",
              topic_title: topic.title,
              student_name: student.display_name,
              student_email: student.email,
            }),
            makeTopicRequest({
              id: "request-2",
              status: "CANCELLED",
              closed_reason: "TOPIC_ASSIGNED_OTHER",
              topic_status: "ASSIGNED",
              topic_title: topic.title,
              student_name: "Bea Student",
            }),
            makeTopicRequest({
              id: "request-3",
              status: "PENDING",
              topic_id: "topic-2",
              topic_title: "Embedded systems",
              student_name: "Cesc Student",
            }),
          ],
          total: 3,
          limit: 100,
          offset: 0,
        });
      }),
    ]);
    renderTfe("/requests");

    expect(await screen.findByRole("heading", { level: 1, name: "Request inbox" })).toBeInTheDocument();
    // A decided request belongs to its assigned topic, not to the inbox.
    expect(await screen.findByText("Embedded systems")).toBeInTheDocument();
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.queryByText("Closed")).not.toBeInTheDocument();
    expect(screen.queryByText("Published")).not.toBeInTheDocument();
    const groupHeader = screen.getByText("Embedded systems").closest("tr");
    expect(groupHeader).not.toBeNull();
    expect(within(groupHeader as HTMLElement).getByText("1")).toHaveClass(
      "count-chip",
    );
    expect(
      screen.getByRole("columnheader", { name: "Requested" }),
    ).toBeInTheDocument();
    expect(screen.getByText("25 Oct 2026, 20:00")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Accept" })).toBeInTheDocument();
  });

  it("defaults the teacher inbox to pending decisions", async () => {
    const requests = [
      makeTopicRequest({
        id: "pending-1",
        status: "PENDING",
        topic_id: "topic-2",
        topic_title: "Embedded systems",
        student_name: "Cesc Student",
        student_email: "cesc@example.com",
        created_at: "2026-11-05T09:00:00Z",
        updated_at: "2026-11-05T09:00:00Z",
      }),
      makeTopicRequest({
        id: "decided-1",
        status: "ACCEPTED",
        topic_status: "ASSIGNED",
        thesis_id: "thesis-1",
        thesis_status: "INSCRIBED",
        topic_title: "Reliable systems",
        student_name: "Ada Student",
        student_email: "ada@example.com",
        created_at: "2026-11-04T09:00:00Z",
        updated_at: "2026-11-04T09:00:00Z",
      }),
    ];
    installTfe(teacherSession, [
      route("GET", "/api/v1/topic-requests", (request) => {
        const params = new URL(request.url).searchParams;
        const status = params.get("status");
        const topicStatus = params.get("topic_status");
        const limit = Number(params.get("limit") ?? 100);
        const offset = Number(params.get("offset") ?? 0);
        const filtered = requests.filter(
          (requestItem) =>
            (!status || requestItem.status === status) &&
            (!topicStatus || requestItem.topic_status === topicStatus),
        );
        return jsonResponse({
          items: filtered.slice(offset, offset + limit),
          total: filtered.length,
          limit,
          offset,
        });
      }),
    ]);
    renderTfe("/requests");

    expect(await screen.findByText("Embedded systems")).toBeInTheDocument();
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("columnheader", { name: "Thesis" }),
    ).not.toBeInTheDocument();
    const nav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(nav).getByRole("link", { name: /Request inbox/ })).toHaveTextContent("1");
  });

  it("shows an all-caught-up inbox with no pending decisions", async () => {
    installTfe(teacherSession);
    renderTfe("/requests");

    expect(await screen.findByRole("heading", { name: "All caught up" })).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Back to topics" }),
    ).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "My topics",
      }),
    ).toHaveAttribute("href", "/topics");
  });

  it("opens one topic's request history under My topics", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/topic-requests", (request) => {
        expect(new URL(request.url).searchParams.get("topic_id")).toBe("topic-1");
        return jsonResponse({
          items: [
            makeTopicRequest({
              status: "ACCEPTED",
              topic_status: "ASSIGNED",
              thesis_id: "thesis-1",
              thesis_status: "INSCRIBED",
              topic_title: "Reliable systems",
              student_name: "Ada Student",
              student_email: "ada@example.com",
            }),
          ],
          total: 1,
          limit: 100,
          offset: 0,
        });
      }),
    ]);
    const { router } = renderTfe("/topics/assigned/requests?topic=topic-1");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Request history" }),
    ).toBeInTheDocument();
    expect(await screen.findByText(/History of/)).toBeInTheDocument();
    expect(screen.getByText("Reliable systems")).toBeInTheDocument();
    expect(screen.queryByText("Assigned")).not.toBeInTheDocument();
    const back = screen.getByRole("link", { name: "Back to assigned offers" });
    expect(back).toHaveAttribute("href", "/topics?tab=assigned");
    expect(back).toHaveClass("button", "button-small", "button-secondary");
    expect(back.closest(".panel-heading-actions")).not.toBeNull();
    expect(
      screen.queryByRole("link", { name: "Show the whole inbox" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Open thesis" }),
    ).not.toBeInTheDocument();
    const nav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(nav).getByRole("link", { name: "My topics" })).toHaveClass(
      "is-active",
    );
    expect(router.state.location.pathname).toBe("/topics/assigned/requests");
  });

  it("redirects the old topic-filtered inbox link to the history route", async () => {
    installTfe(teacherSession, [
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          status: "ACCEPTED",
          topic_status: "ASSIGNED",
          thesis_id: "thesis-1",
          thesis_status: "INSCRIBED",
          topic_title: "Reliable systems",
          student_name: "Ada Student",
          student_email: "ada@example.com",
        }),
      ]),
    ]);
    const { router } = renderTfe("/requests?topic=topic-1");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Request history" }),
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/topics/assigned/requests");
      expect(router.state.location.search).toBe("?topic=topic-1");
    });
  });

  it("returns to the assigned tab when request history has no topic", async () => {
    installTfe(teacherSession);
    const { router } = renderTfe("/topics/assigned/requests");

    await waitFor(() => {
      expect(router.state.location.pathname).toBe("/topics");
      expect(router.state.location.search).toBe("?tab=assigned");
    });
  });

  it("shows a closed assigned-other request to the student", async () => {
    installTfe(session, [
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          id: "request-closed",
          status: "CANCELLED",
          closed_reason: "TOPIC_ASSIGNED_OTHER",
          topic_status: "ASSIGNED",
          topic_title: topic.title,
          student_name: student.display_name,
          student_email: student.email,
        }),
      ]),
    ]);
    renderTfe("/requests");

    expect(await screen.findByText("Closed")).toBeInTheDocument();
    expect(screen.getByText("Closed — no thesis")).toBeInTheDocument();
    expect(screen.queryByText("No thesis yet")).not.toBeInTheDocument();
    expect(screen.getByText("Topic assigned to another student")).toBeInTheDocument();
    expect(
      screen.getByRole("columnheader", { name: "Requested" }),
    ).toBeInTheDocument();
    expect(screen.getByText("25 Oct 2026, 20:00")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Withdraw request" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: student.email })).not.toBeInTheDocument();
  });

  it("links a pending request to its rejected thesis", async () => {
    installTfe(session, [
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          id: "request-pending",
          status: "PENDING",
          thesis_id: "thesis-1",
          thesis_status: "CANCELLED",
          thesis_registrar_rejection: true,
          topic_title: topic.title,
          student_name: student.display_name,
        }),
      ]),
    ]);
    renderTfe("/requests?topic=topic-1");

    expect(await screen.findByText("Inscription rejected")).toBeInTheDocument();
    expect(
      screen.getByText("Previous inscription rejected; the topic is published again."),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "View rejected thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-1/workspace",
    );
  });

  it("keeps assigned-topic requests out of the published inbox", async () => {
    installTfe(teacherSession, [
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          id: "request-pending",
          status: "PENDING",
          topic_status: "ASSIGNED",
          topic_title: topic.title,
          student_name: student.display_name,
        }),
      ]),
    ]);
    renderTfe("/requests");

    expect(await screen.findByRole("heading", { level: 1, name: "Request inbox" })).toBeInTheDocument();
    expect(
      await screen.findByRole("heading", { name: "All caught up" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("Topic assigned to another student"),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Reject" })).not.toBeInTheDocument();
  });

  it("leaves the topics destination to the rail in My requests", async () => {
    installTfe(session);
    renderTfe("/requests");

    expect(
      await screen.findByRole("heading", { level: 1, name: "My requests" }),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Back to topics" }),
    ).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "Topics catalogue",
      }),
    ).toHaveAttribute("href", "/topics");
  });

  it("loads more request pages without dropping existing rows", async () => {
    const first = makeTopicRequest({
      id: "request-1",
      status: "PENDING",
      thesis_id: null,
      topic_title: "Reliable systems",
      student_name: student.display_name,
      student_email: student.email,
    });
    const second = makeTopicRequest({
      id: "request-2",
      status: "PENDING",
      thesis_id: null,
      topic_title: "Embedded systems",
      student_name: student.display_name,
      student_email: student.email,
    });
    installTfe(session, [
      route("GET", "/api/v1/topic-requests", (request) => {
        const params = new URL(request.url).searchParams;
        const offset = Number(params.get("offset") ?? 0);
        const limit = Number(params.get("limit") ?? 100);
        return jsonResponse({
          items: offset === 0 ? [first] : [second],
          total: 2,
          limit,
          offset,
        });
      }),
    ]);
    renderTfe("/requests");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText("Showing 1 of 2")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Load more" }));
    expect(await screen.findByText("Embedded systems")).toBeInTheDocument();
    expect(screen.getByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText("Showing 2 of 2")).toBeInTheDocument();
  });

});
