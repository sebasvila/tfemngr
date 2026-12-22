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
  thesis,
  topic,
} from "./testSupport";

describe("student topic catalogue", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows the student catalogue and sends a topic request", async () => {
    let requested = false;
    installTfe(session, [
      listRoute("/api/v1/topics", [topic]),
      route("POST", "/api/v1/topics/topic-1/requests", () => {
        requested = true;
        return jsonResponse({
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
        });
      }),
    ]);
    renderTfe("/topics");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Topics catalogue" }),
    ).toBeInTheDocument();
    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "teacher@example.com" })).toHaveAttribute(
      "href",
      "mailto:teacher@example.com",
    );
    // Interest from other students is not shown in the catalogue.
    expect(screen.queryByText(/Last interest/)).not.toBeInTheDocument();
    const primaryNav = screen.getByRole("navigation", { name: "Primary" });
    expect(within(primaryNav).getByRole("link", { name: "Topics catalogue" })).toHaveAttribute(
      "href",
      "/topics",
    );
    expect(within(primaryNav).getByRole("link", { name: "My requests" })).toHaveAttribute(
      "href",
      "/requests",
    );
    expect(
      within(screen.getByRole("main")).queryByRole("link", { name: "My requests" }),
    ).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Request topic" }));
    const confirm = await screen.findByRole("alertdialog", {
      name: "Request “Reliable systems”?",
    });
    expect(within(confirm).getByText(/one active request at a time/)).toBeInTheDocument();
    expect(requested).toBe(false);
    fireEvent.click(within(confirm).getByRole("button", { name: "Request topic" }));
    await waitFor(() => expect(requested).toBe(true));
    const sentNotice = await screen.findByRole("status");
    expect(sentNotice).toHaveTextContent("Request sent to the topic advisor or tutor.");
  });

  it("sends nothing when the student cancels a topic request", async () => {
    let requested = false;
    installTfe(session, [
      listRoute("/api/v1/topics", [topic]),
      route("POST", "/api/v1/topics/topic-1/requests", () => {
        requested = true;
        return jsonResponse({});
      }),
    ]);
    renderTfe("/topics");

    const requestButton = await screen.findByRole("button", { name: "Request topic" });
    // A keyboard user activates the focused button; focus must come back to it.
    requestButton.focus();
    fireEvent.click(requestButton);
    const confirm = await screen.findByRole("alertdialog");
    expect(within(confirm).getByRole("button", { name: "Cancel" })).toHaveFocus();
    fireEvent.keyDown(confirm, { key: "Escape" });
    await waitFor(() => expect(screen.queryByRole("alertdialog")).not.toBeInTheDocument());
    expect(requestButton).toHaveFocus();
    expect(requested).toBe(false);
  });

  it("allows a student to reapply after an assigned-other closure", async () => {
    let requested = false;
    installTfe(session, [
      listRoute("/api/v1/topics", [topic]),
      listRoute("/api/v1/topic-requests", [
        {
          id: "request-closed",
          topic_id: "topic-1",
          topic_title: topic.title,
          student_id: "student-1",
          student_name: student.display_name,
          student_email: student.email,
          degree_id: "degree-1",
          degree_code: "GINF",
          status: "CANCELLED",
          closed_reason: "TOPIC_ASSIGNED_OTHER",
          topic_status: "OPEN",
          thesis_id: null,
          version: 1,
          created_at: topic.created_at,
          updated_at: topic.updated_at,
        },
      ]),
      route("POST", "/api/v1/topics/topic-1/requests", () => {
        requested = true;
        return jsonResponse({});
      }),
    ]);
    renderTfe("/topics");

    const requestButton = await screen.findByRole("button", { name: "Request topic" });
    expect(requestButton).toBeEnabled();
    fireEvent.click(requestButton);
    fireEvent.click(
      within(await screen.findByRole("alertdialog")).getByRole("button", {
        name: "Request topic",
      }),
    );
    await waitFor(() => expect(requested).toBe(true));
    const sentNotice = await screen.findByRole("status");
    expect(sentNotice).toHaveTextContent("Request sent to the topic advisor or tutor.");
  });

  it("explains a withdrawn request instead of disabling the request action", async () => {
    const withdrawn = {
      id: "request-withdrawn",
      topic_id: "topic-1",
      topic_title: topic.title,
      student_id: "student-1",
      student_name: student.display_name,
      student_email: student.email,
      degree_id: "degree-1",
      degree_code: "GINF",
      status: "CANCELLED",
      topic_status: "OPEN",
      thesis_id: null,
      version: 2,
      created_at: topic.created_at,
      updated_at: topic.updated_at,
    };
    installTfe(session, [
      listRoute("/api/v1/topics", [topic]),
      listRoute("/api/v1/topic-requests", [withdrawn]),
    ]);
    renderTfe("/topics");

    expect(await screen.findByText("Withdrawn")).toBeInTheDocument();
    expect(screen.getByText("You withdrew this request.")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Request topic" }),
    ).not.toBeInTheDocument();
  });

  it("uses offer terminology on the Catalan student catalogue", async () => {
    const catalanSession = {
      ...session,
      user: { ...student, locale: "ca" },
    };
    installTfe(catalanSession);
    renderTfe("/topics");

    expect(
      await screen.findByRole("heading", { level: 1, name: "Catàleg d'ofertes" }),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("Només veieu les ofertes de projecte que podeu sol·licitar."),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("No hi ha ofertes de projecte publicades per a la vostra titulació."),
    ).toBeInTheDocument();
  });

  it("opens the full rendered abstract from the catalogue", async () => {
    installTfe(session, [
      listRoute("/api/v1/topics", [
        {
          ...topic,
          abstract: "A **formatted** abstract.\n\n- first point\n- second point",
          secondary_area: {
            id: "area-2",
            code: "MATH",
            name: "Mathematics",
          },
        },
      ]),
    ]);
    renderTfe("/topics");

    const trigger = await screen.findByRole("button", {
      name: "Open full abstract for Reliable systems",
    });
    expect(trigger).toHaveTextContent(
      "A formatted abstract. first point second point",
    );
    fireEvent.click(trigger);

    const dialog = await screen.findByRole("dialog", { name: "Reliable systems" });
    expect((await within(dialog).findByText("formatted")).tagName).toBe("STRONG");
    expect(within(dialog).getByText("first point").tagName).toBe("LI");
    expect(within(dialog).getByText("second point").tagName).toBe("LI");
    expect(
      within(dialog).getByText("Main knowledge area: Computer Science"),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByText("Secondary knowledge area: Mathematics"),
    ).toBeInTheDocument();
  });

  it("labels topic supervisors by academic role", async () => {
    const advisorTopic = {
      ...topic,
      id: "topic-a",
      title: "Advisor topic",
      coadvisor: {
        teacher_id: "teacher-2",
        external_person_id: null,
        display_name: "Co Teacher",
        short_name: "C. Teacher",
        organisation: null,
        email: "co.teacher@example.com",
      },
    };
    const tutorTopic = {
      ...topic,
      id: "topic-b",
      title: "Tutor topic",
      modality: "B",
      coadvisor: null,
      external_advisor: {
        external_person_id: "external-1",
        display_name: "Elena Bosch",
        short_name: "E. Bosch",
        organisation: "ACME",
        email: "elena@example.com",
      },
    };
    installTfe(session, [
      listRoute("/api/v1/topics", [advisorTopic, tutorTopic]),
    ]);
    renderTfe("/topics");

    expect(await screen.findByText(/Advisor: T. Teacher/)).toBeInTheDocument();
    expect(screen.getByText(/Co-advisor: C. Teacher/)).toBeInTheDocument();
    expect(screen.getByText(/Tutor: T. Teacher/)).toBeInTheDocument();
    expect(screen.getByText(/External advisor: E. Bosch/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "co.teacher@example.com" })).toHaveAttribute(
      "href",
      "mailto:co.teacher@example.com",
    );
    expect(screen.getByRole("link", { name: "elena@example.com" })).toHaveAttribute(
      "href",
      "mailto:elena@example.com",
    );
    expect(screen.queryByText(/Owner:/)).not.toBeInTheDocument();
  });

  it("shows the last interest timestamp with the topic, not confidentiality", async () => {
    installTfe(teacherSession, [
      listRoute("/api/v1/topics", [
        { ...topic, last_interest_at: "2026-11-04T12:00:00Z" },
      ]),
    ]);
    renderTfe("/topics");

    const lastInterest = await screen.findByText(/Last interest:/);
    expect(lastInterest.closest("td")).toHaveAttribute("data-label", "Topic");
    const confidentiality = screen.getByText("Not confidential").closest("td");
    expect(confidentiality).toHaveAttribute("data-label", "Confidentiality");
    expect(within(confidentiality as HTMLElement).queryByText(/Last interest:/)).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "teacher@example.com" }),
    ).not.toBeInTheDocument();
  });

  it("labels approved confidentiality as confidential and shows the embargo window", async () => {
    const confidentialTopic = {
      ...topic,
      confidentiality: {
        id: "confidentiality-1",
        topic_id: "topic-1",
        topic_title: topic.title,
        owner_name: "Terry Teacher",
        reason: "CONFIDENTIAL_INDUSTRY_CONTRACT",
        justification: "The contract requires restricted access.",
        status: "APPROVED",
        window_months: 24,
        decision_note: null,
        decided_at: "2026-11-05T10:00:00Z",
        version: 1,
        created_at: "2026-11-04T10:00:00Z",
        updated_at: "2026-11-05T10:00:00Z",
      },
    };
    installTfe(teacherSession, [
      listRoute("/api/v1/topics", [confidentialTopic]),
    ]);
    renderTfe("/topics");

    expect(await screen.findByText("Confidential")).toBeInTheDocument();
    expect(screen.getByText("Embargo: 24 months")).toBeInTheDocument();
    expect(screen.queryByText("Approved")).not.toBeInTheDocument();
  });

  it("keeps single and double degree offerings mutually exclusive", async () => {
    installTfe(teacherSession);
    renderTfe("/topics");

    const newTopic = await screen.findByRole("button", { name: "New topic" });
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "My topics",
      }),
    ).toHaveAttribute("href", "/topics");
    await waitFor(() => expect(newTopic).toBeEnabled());
    fireEvent.click(newTopic);
    const dialog = await screen.findByRole("dialog", { name: "Create topic" });
    fireEvent.change(within(dialog).getByRole("textbox", { name: /^Title\b/ }), {
      target: { value: "New reliable systems" },
    });
    fireEvent.change(within(dialog).getByRole("textbox", { name: /Abstract/ }), {
      target: { value: "**Important** abstract" },
    });
    expect((await within(dialog).findByText("Important")).tagName).toBe("STRONG");
    const create = within(dialog).getByRole("button", { name: "Create topic" });
    expect(create).toBeEnabled();
    fireEvent.click(create);
    expect(
      await within(dialog).findByText("Select at least one degree."),
    ).toBeInTheDocument();
    const single = within(dialog).getByRole("checkbox", {
      name: /GINFComputer engineering/,
    });
    const double = within(dialog).getByRole("checkbox", { name: /DDST/ });

    fireEvent.click(double);
    expect(double).toBeChecked();
    expect(
      within(dialog).queryByText("Select at least one degree."),
    ).not.toBeInTheDocument();

    fireEvent.click(single);
    expect(single).toBeChecked();
    expect(double).not.toBeChecked();

    fireEvent.click(double);
    expect(double).toBeChecked();
    expect(single).not.toBeChecked();

    const secondSingle = within(dialog).getByRole("checkbox", { name: /GINF2/ });
    fireEvent.click(single);
    fireEvent.click(secondSingle);
    expect(single).toBeChecked();
    expect(secondSingle).toBeChecked();
    expect(double).not.toBeChecked();
  });

  it("redirects an assigned student from published topics to the thesis", async () => {
    installTfe(session, [
      listRoute("/api/v1/topic-requests", [makeTopicRequest({
      status: "ACCEPTED",
      thesis_id: "thesis-1",
      topic_title: topic.title,
      student_name: student.display_name,
    })]),
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/topics");

    expect(
      await screen.findByRole("tab", { name: "State and actions" }),
    ).toBeInTheDocument();
    // The state tab carries the process, not the title; the detail tab has it.
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "State and actions" })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: "Detail" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Published topics" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "TFE" })).not.toBeInTheDocument();
  });

  it("redirects an inscribed student from published topics to the inscribed thesis", async () => {
    installTfe(session, [
      listRoute("/api/v1/topic-requests", [makeTopicRequest({
      status: "ACCEPTED",
      thesis_id: "thesis-1",
      topic_title: topic.title,
      student_name: student.display_name,
    })]),
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse({
          ...thesis,
          status: "INSCRIBED",
          registrar_reference: "REG-INSC-1",
          registrar_confirmed_at: "2026-11-05T10:00:00Z",
          agreement: {
            ...thesis.agreement,
            student_accepted_at: "2026-11-04T10:00:00Z",
            approver_accepted_at: "2026-11-04T09:00:00Z",
          },
        }),
      ),
    ]);
    renderTfe("/topics");

    expect(
      await screen.findByRole("tab", { name: "State and actions" }),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "Detail" }));
    expect(
      await screen.findByText("Registrar inscription"),
    ).toBeInTheDocument();
    expect(screen.getByText("Confirmed with reference REG-INSC-1.")).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Published topics" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "TFE" })).not.toBeInTheDocument();
  });

  it("redirects a student with a pending request from published topics to their requests", async () => {
    installTfe(session, [
      listRoute("/api/v1/topic-requests", [
        makeTopicRequest({
          status: "PENDING",
          thesis_id: null,
          topic_title: topic.title,
          student_name: student.display_name,
        }),
      ]),
    ]);
    renderTfe("/topics");

    expect(await screen.findByRole("heading", { name: "My requests" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Published topics" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "TFE" })).not.toBeInTheDocument();
  });

  it("searches and pages the student catalogue on the server", async () => {
    const calls: URLSearchParams[] = [];
    installTfe(session, [
      route("GET", "/api/v1/topics", (request) => {
        const params = new URL(request.url).searchParams;
        calls.push(params);
        const offset = Number(params.get("offset") ?? 0);
        const items =
          offset === 0
            ? Array.from({ length: 25 }, (_, index) => ({
                ...topic,
                id: `topic-${index}`,
                title: index === 0 ? "Reliable systems" : `Topic ${index}`,
              }))
            : [{ ...topic, id: "topic-26", title: "Secure telemetry" }];
        return jsonResponse({ items, total: 26, limit: 25, offset });
      }),
    ]);
    renderTfe("/topics");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(screen.getByText("1–25 of 26")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    expect(await screen.findByText("Secure telemetry")).toBeInTheDocument();
    expect(screen.getByText("26–26 of 26")).toBeInTheDocument();
    await waitFor(() =>
      expect(calls.some((params) => params.get("offset") === "25")).toBe(true),
    );
    fireEvent.change(
      screen.getByPlaceholderText("Search title or advisor/tutor"),
      { target: { value: "secure" } },
    );
    await waitFor(() =>
      expect(
        calls.some(
          (params) =>
            params.get("search") === "secure" && params.get("offset") === "0",
        ),
      ).toBe(true),
    );
  });

});
