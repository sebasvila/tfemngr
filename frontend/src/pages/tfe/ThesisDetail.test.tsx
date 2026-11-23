import { fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { jsonResponse, route } from "../../test/http";
import {
  installTfe,
  renderTfe,
  session,
  teacherSession,
  thesis,
} from "./testSupport";

describe("thesis agreement screen", () => {
  it("returns to the overview when opened from the overview", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1?from=overview");

    expect(
      await screen.findByRole("link", { name: "Back to TFE overview" }),
    ).toHaveAttribute("href", "/overview");
  });

  it("returns to Committee service when opened from a committee", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1?from=committee");

    expect(
      await screen.findByRole("link", { name: "Back to Committee service" }),
    ).toHaveAttribute("href", "/my-defence");
  });

  it("labels the teacher return path to My theses", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(
      await screen.findByRole("link", { name: "Back to My theses" }),
    ).toHaveAttribute("href", "/theses-in-progress");
  });

  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("records the student acceptance", async () => {
    let accepted = false;
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse(
          accepted
            ? {
                ...thesis,
                agreement: {
                  ...thesis.agreement,
                  student_accepted_at: "2026-11-04T10:00:00Z",
                  student_accepted_by_user_id: "user-student",
                  student_accepted_thesis_version: 1,
                },
              }
            : thesis,
        ),
      ),
      route("POST", "/api/v1/theses/thesis-1/agreement/accept", () => {
        accepted = true;
        return jsonResponse(thesis);
      }),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByRole("heading", { name: "Reliable systems" })).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Back to My thesis" }),
    ).toHaveAttribute("href", "/theses/thesis-1/workspace");
    expect(screen.getByText("A topic about reliable systems.")).toBeInTheDocument();
    expect(screen.getByText("GINF · Computer engineering")).toBeInTheDocument();
    expect(screen.getByText("Bachelor")).toBeInTheDocument();
    expect(screen.getByText("Main knowledge area")).toBeInTheDocument();
    expect(screen.getByText("CS · Computer Science")).toBeInTheDocument();
    expect(
      screen.queryByText(
        "The thesis is created from the assigned topic and keeps its own snapshot.",
      ),
    ).not.toBeInTheDocument();
    expect(
      screen.getByText(
        "The advisor or tutor has already accepted the agreement. The student must accept it to request inscription.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByText("Advisor or tutor acceptance")).toBeInTheDocument();
    expect(screen.getByText("Student acceptance")).toBeInTheDocument();
    expect(screen.getByText("Registered stamps")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Accept agreement" }));
    expect(await screen.findByText("Acceptance recorded.")).toBeInTheDocument();
  });

  it("keeps later stamps not reached and numbers repeated supervisor roles", async () => {
    const twoCoAdvisors = {
      ...thesis,
      supervisors: [
        ...thesis.supervisors,
        {
          role: "CO_ADVISOR",
          teacher_id: "teacher-2",
          external_person_id: null,
          display_name: "Co One",
          organisation: null,
          email: "co1@example.com",
        },
        {
          role: "CO_ADVISOR",
          teacher_id: "teacher-3",
          external_person_id: null,
          display_name: "Co Two",
          organisation: null,
          email: "co2@example.com",
        },
      ],
    };
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(twoCoAdvisors)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByText("Registered stamps")).toBeInTheDocument();
    expect(screen.getByText("Co-advisor 1")).toBeInTheDocument();
    expect(screen.getByText("Co-advisor 2")).toBeInTheDocument();
    expect(
      screen.getByText("Waiting for the student to accept the agreement."),
    ).toBeInTheDocument();
    expect(screen.getByText("Starts once the agreement is complete.")).toBeInTheDocument();
    expect(screen.getAllByText("Not reached").length).toBeGreaterThanOrEqual(4);
  });

  it("rejects a draft thesis and returns to the published catalogue", async () => {
    let rejected = false;
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
      route("POST", "/api/v1/theses/thesis-1/reject", () => {
        rejected = true;
        return new Response(null, { status: 204 });
      }),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByRole("button", { name: "Reject thesis" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Reject thesis" }));
    const confirm = await screen.findByRole("alertdialog", { name: "Reject this thesis?" });
    expect(
      within(confirm).getByText(
        "The draft thesis is deleted and you cannot request “Reliable systems” again. The topic is published again for other students.",
      ),
    ).toBeInTheDocument();
    expect(rejected).toBe(false);
    fireEvent.click(within(confirm).getByRole("button", { name: "Reject thesis" }));
    expect(await screen.findByRole("heading", { name: "Thesis rejected" })).toBeInTheDocument();
    expect(rejected).toBe(true);
    expect(
      screen.getByText(
        "The draft thesis was deleted, your request was rejected, and the topic is published again.",
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Back to topics" })).toHaveAttribute(
      "href",
      "/topics",
    );
  });

  it("labels acceptance for the tutor in modality B", async () => {
    const tutorThesis = {
      ...thesis,
      modality: "B",
      supervisors: [
        {
          role: "TUTOR",
          teacher_id: "teacher-1",
          external_person_id: null,
          display_name: "Terry Teacher",
          organisation: null,
          email: "teacher@example.com",
        },
        {
          role: "ADVISOR",
          teacher_id: null,
          external_person_id: "external-1",
          display_name: "Elena Bosch",
          organisation: "Andorra Telecom",
          email: "elena@example.com",
        },
      ],
    };
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(tutorThesis)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByRole("heading", { name: "Reliable systems" })).toBeInTheDocument();
    expect(screen.getByText("Advisor or tutor acceptance")).toBeInTheDocument();
    expect(screen.queryByText("Advisor acceptance")).not.toBeInTheDocument();
    expect(screen.queryByText("Tutor acceptance")).not.toBeInTheDocument();
  });

  it("does not ask the topic owner to accept the auto-signed agreement", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByRole("heading", { name: "Reliable systems" })).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "student@example.com" }),
    ).toHaveAttribute("href", "mailto:student@example.com");
    expect(
      screen.queryByRole("link", { name: "teacher@example.com" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept agreement" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Reject thesis" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Withdraw acceptance" })).not.toBeInTheDocument();
  });

  it("shows the registrar rejection on the cancelled thesis", async () => {
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse({
          ...thesis,
          status: "CANCELLED",
          visible_state: "CLOSED",
          registrar_rejection: {
            reason: "THESIS_DATA_MISMATCH",
            notes: "The registrar rejected the inscription.",
            external_reference: "REG-REJECT-1",
            rejected_at: "2026-11-04T12:00:00Z",
          },
        }),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    expect(await screen.findByText("Registrar inscription rejected")).toBeInTheDocument();
    expect(
      screen.getByText("Reason: Thesis data mismatch. The topic is published again."),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept agreement" })).not.toBeInTheDocument();
  });

  it("does not offer acceptance while the Registrar's Office confirmation is pending", async () => {
    installTfe(session, [
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse({
          ...thesis,
          status: "PENDING_REGISTRAR_INSCRIPTION",
          visible_state: "AWAITING_INSCRIPTION",
          agreement: {
            ...thesis.agreement,
            student_accepted_at: "2026-11-04T10:00:00Z",
            approver_accepted_at: "2026-11-04T10:05:00Z",
          },
        }),
      ),
    ]);
    renderTfe("/theses/thesis-1");

    expect(
      await screen.findByText(
        "The agreement is complete and the inscription is pending with the Registrar's Office.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Accept agreement" })).not.toBeInTheDocument();
  });
});
