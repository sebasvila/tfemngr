import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { appRoutes } from "../../test/api";
import { makeSession, makeThesis, makeTopicRequest, makeUser } from "../../test/fixtures";
import {
  installFetchMock,
  jsonResponse,
  route,
  type MockRoute,
} from "../../test/http";
import { renderRoute } from "../../test/renderRoute";
import { setViewportWidth } from "../../test/matchMedia";

const student = makeUser({ role_grants: [] });
const session = makeSession(student);
const thesis = makeThesis({
  created_at: "2026-11-04T09:00:00Z",
  updated_at: "2026-11-04T09:00:00Z",
});

const calendar = {
  academic_year_code: "HV-2026-2027",
  academic_year_id: "year-1",
  calls: [
    {
      call_id: "call-1",
      code: "HV-ORD",
      name: "Human fixture ordinary call",
      kind: "ORDINARY",
      enrolment_opens_at: "2026-11-07T00:00:00Z",
      enrolment_closes_at: "2026-11-28T22:59:00Z",
      submission_deadline: "2026-12-06T22:59:00Z",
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
  term_name: "Human fixture current term",
  thesis_id: "thesis-1",
  timezone: "Europe/Madrid",
};

function makeScheduledThesis(
  attemptStatus: "ENROLLED" | "UNDER_REVIEW" | "APPROVED_FOR_DEFENCE",
) {
  const scheduled = makeThesis({
    status: "INSCRIBED",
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
      call_name: "Human fixture ordinary call",
      call_kind: "ORDINARY" as const,
      term_code: "HV-T1",
      term_name: "Human fixture current term",
      academic_year_code: "2026-2027",
    },
    committee: {
      id: "committee-1",
      status: "ACTIVE",
      created_at: "2026-11-21T10:00:00Z",
      members: [
        {
          member_id: "member-president",
          teacher_id: "teacher-president",
          display_name: "President Teacher",
          role: "PRESIDENT",
        },
        {
          member_id: "member-first",
          teacher_id: "teacher-first",
          display_name: "Replacement Teacher",
          role: "FIRST_VOCAL",
        },
        {
          member_id: "member-second",
          teacher_id: "teacher-second",
          display_name: "Second Vocal Teacher",
          role: "SECOND_VOCAL",
        },
      ],
    },
    defence: {
      id: "appointment-1",
      state: "CONFIRMED",
      slot_date: "2026-12-21",
      start_time: "09:00:00",
      end_time: "10:00:00",
      room_code: "HV-R1",
      room_name: "Human fixture room 1",
      call_code: "HV-ORD",
      call_name: "Human fixture ordinary call",
      confirmed_at: "2026-11-21T10:00:00Z",
    },
  });
  const attempt = scheduled.attempts?.[0];
  if (!attempt) return scheduled;
  return {
    ...scheduled,
    attempts: [
      {
        ...attempt,
        status: attemptStatus,
        submitted_at:
          attemptStatus === "ENROLLED"
            ? attempt.submitted_at
            : "2026-12-01T10:00:00Z",
        ...(attemptStatus === "APPROVED_FOR_DEFENCE"
          ? { approved_at: "2026-12-02T10:10:00Z" }
          : {}),
      },
      ...(scheduled.attempts ?? []).slice(1),
    ],
  };
}

function activeRequest(thesisId: string | null, id: string) {
  return makeTopicRequest({
    id,
    topic_title: thesis.title,
    student_name: student.display_name,
    student_email: student.email,
    status: "ACCEPTED",
    thesis_id: thesisId,
    version: 2,
    created_at: thesis.created_at,
    updated_at: thesis.updated_at,
  });
}

function installBase(overrides: MockRoute[] = []) {
  return installFetchMock(
    appRoutes(session, [
      ...overrides,
      route("GET", "/api/v1/my-thesis", () => jsonResponse(thesis)),
      route("GET", "/api/v1/me/term-calendar", () => jsonResponse(calendar)),
      route("GET", "/api/v1/topic-requests", () =>
        jsonResponse({
          items: [activeRequest("thesis-1", "request-thesis")],
          total: 1,
          limit: 100,
          offset: 0,
        }),
      ),
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(thesis)),
    ]),
  );
}

describe("student My thesis workspace", () => {
  beforeEach(() => {
    setViewportWidth(1440);
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    setViewportWidth(1440);
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });

  it("shows the process diagram and the acceptance action first", async () => {
    let accepted = false;
    installBase([
      route("POST", "/api/v1/theses/thesis-1/agreement/accept", () => {
        accepted = true;
        return jsonResponse(thesis);
      }),
    ]);

    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("tab", { name: "State and actions" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "My thesis" })).toBeInTheDocument();
    expect(screen.getByText("Thesis process")).toBeInTheDocument();
    expect(
      screen.getByText(/^Amber marks the current step/),
    ).toHaveClass("panel-footnote");
    expect(screen.getByText("Request accepted")).toBeInTheDocument();
    expect(screen.getByText("04/11/2026")).toBeInTheDocument();
    expect(screen.getAllByText("Defence and result").length).toBeGreaterThan(0);
    expect(
      screen.getByRole("heading", {
        name: "Accept the thesis agreement",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "The advisor or tutor has already accepted it; your acceptance is the last step before inscription.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText("No action required")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Accept agreement" }));
    await waitFor(() => expect(accepted).toBe(true));
    expect(await screen.findByText("Request accepted")).toBeInTheDocument();
  });

  it("renders the agreement actions at the same control height", async () => {
    installBase();
    renderRoute("/theses/thesis-1/workspace");

    const accept = await screen.findByRole("button", { name: "Accept agreement" });
    const reject = screen.getByRole("button", { name: "Reject thesis" });
    expect(accept).toHaveClass("button");
    expect(accept).not.toHaveClass("button-small");
    expect(reject).toHaveClass("button", "button-danger");
    expect(reject).not.toHaveClass("button-small");
  });

  it("does not mark inscription as pending before the agreement is complete", async () => {
    installBase();

    renderRoute("/theses/thesis-1/workspace");

    await screen.findByRole("tab", { name: "State and actions" });
    fireEvent.click(screen.getByRole("tab", { name: "Detail" }));

    await screen.findByText("Registrar inscription");
    expect(
      screen.getByText("Starts once the agreement is complete."),
    ).toBeInTheDocument();
    expect(screen.getAllByText("Not reached").length).toBeGreaterThan(0);
    // The advisor accepted on assignment; the student's step is theirs to take
    // and inscription has not started yet.
    expect(
      screen.getByText("Waiting for the student to accept the agreement."),
    ).toBeInTheDocument();

  });

  it("shows the detail tab without the state card", async () => {
    installBase();

    renderRoute("/theses/thesis-1/workspace");

    await screen.findByRole("tab", { name: "State and actions" });
    expect(screen.queryByRole("heading", { name: "Reliable systems" })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: "Detail" }));

    expect(
      await screen.findByRole("heading", { name: "Reliable systems" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Registered stamps")).toBeInTheDocument();
    expect(screen.queryByText("Thesis process")).not.toBeInTheDocument();
  });

  it("resolves /my-thesis to the student thesis workspace", async () => {
    installBase();

    renderRoute("/my-thesis");

    expect(
      await screen.findByRole("tab", { name: "State and actions" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "My thesis" })).toBeInTheDocument();
    expect(document.title).toBe("My thesis · OficinaTFE");
    const nav = screen.getByRole("navigation", { name: "Primary" });
    const navLinks = within(nav).getAllByRole("link");
    expect(navLinks[0]).toHaveTextContent("Home");
    expect(navLinks[1]).toHaveTextContent("My thesis");
    expect(screen.queryByRole("button", { name: "View full detail" })).not.toBeInTheDocument();
    expect(screen.queryByRole("link", { name: "View full detail" })).not.toBeInTheDocument();
  });

  it("keeps the shell around the account page for a student with a thesis", async () => {
    installBase();

    renderRoute("/account");

    // The My thesis entry appears only once the student's requests have loaded,
    // which is when the active-thesis state applies.
    const nav = await screen.findByRole("navigation", { name: "Primary" });
    expect(await within(nav).findByRole("link", { name: "My thesis" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 1, name: "Account" })).toBeInTheDocument();
    expect(document.title).toBe("Account · OficinaTFE");
    expect(await screen.findByRole("heading", { name: "Password" })).toBeInTheDocument();
    expect(screen.queryByText(/thesis workspace is loading/)).not.toBeInTheDocument();
  });

  it("shows an unknown address inside the shell for a student with a thesis", async () => {
    installBase();

    renderRoute("/no-such-page");

    const nav = await screen.findByRole("navigation", { name: "Primary" });
    expect(await within(nav).findByRole("link", { name: "My thesis" })).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { level: 1, name: "Page not found" }),
    ).toBeInTheDocument();
    expect(screen.queryByText(/thesis workspace is loading/)).not.toBeInTheDocument();
  });

  it("marks the waiting states as requiring no action", async () => {
    installBase([
      route("GET", "/api/v1/theses/thesis-1", () =>
        jsonResponse({ ...thesis, status: "PENDING_REGISTRAR_INSCRIPTION" }),
      ),
    ]);

    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("heading", {
        name: "Wait for the Registrar's Office inscription",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("No action required")).toBeInTheDocument();
    expect(
      screen.getByText(
        "The agreement is complete and the inscription is pending with the Registrar's Office. We will notify you when it is confirmed.",
      ),
    ).toBeInTheDocument();
  });

  it("hides an inscribed thesis from the teacher request inbox", async () => {
    const inscribed = {
      ...activeRequest("thesis-1", "request-inscribed"),
      status: "ACCEPTED",
      topic_status: "ASSIGNED",
      thesis_status: "INSCRIBED",
    };
    installBase([
      route("GET", "/api/v1/topic-requests", () =>
        jsonResponse({
          items: [inscribed, activeRequest(null, "request-inscribed-null")],
          total: 2,
          limit: 100,
          offset: 0,
        }),
      ),
    ]);

    renderRoute("/requests");

    expect(await screen.findByRole("heading", { name: "My requests" })).toBeInTheDocument();
    expect(screen.queryByText("Inscribed")).not.toBeInTheDocument();
  });

  it("shows the confirmed committee and defence with calendar dates", async () => {
    const confirmed = makeScheduledThesis("ENROLLED");
    installBase([
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(confirmed)),
    ]);

    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("heading", { name: "Submit your thesis" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "The thesis submission is the next step. Your defence appointment is already confirmed for 21 Dec 2026, 09:00–10:00 in Human fixture room 1.",
      ),
    ).toBeInTheDocument();
    const currentStage = screen.getByRole("listitem", { current: "step" });
    expect(within(currentStage).getByText("Submission")).toBeInTheDocument();
    expect(
      within(currentStage).getByText("Deadline 06/12/2026"),
    ).toBeInTheDocument();
    const defenceStage = screen
      .getByText("Defence and result")
      .closest(".stage");
    expect(defenceStage).toHaveClass("is-scheduled");
    expect(
      screen.getByRole("heading", {
        name: "Who will assess the thesis, and where",
      }),
    ).toBeInTheDocument();
    expect(screen.getByText("President Teacher")).toBeInTheDocument();
    expect(screen.getByText("Replacement Teacher")).toBeInTheDocument();
    expect(screen.getByText("Second Vocal Teacher")).toBeInTheDocument();
    expect(screen.getByText("President")).toBeInTheDocument();
    expect(screen.getByText("First vocal")).toBeInTheDocument();
    expect(screen.getByText("Second vocal")).toBeInTheDocument();
    expect(screen.getByText("Human fixture room 1 · HV-R1")).toBeInTheDocument();
    expect(
      screen.getByText("HV-ORD · Human fixture ordinary call"),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("Deadline 06/12/2026"),
    ).toBeInTheDocument();
    expect(screen.getByText("HV-2026-2027")).toBeInTheDocument();
    expect(
      screen.getByText("HV-T1 · Human fixture current term"),
    ).toBeInTheDocument();
    expect(screen.getByText("26 Nov 2026")).toBeInTheDocument();
    expect(screen.getByText("7 Nov 2026 – 28 Nov 2026")).toBeInTheDocument();
    expect(screen.getByText("6 Dec 2026")).toBeInTheDocument();
    expect(
      screen.getByText("21 Dec 2026 – 4 Jan 2027"),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "View defence details" }),
    ).toHaveAttribute("href", "#committee-defence");
    expect(
      screen.queryByRole("link", { name: "Open my defence" }),
    ).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: "Detail" }));

    expect(await screen.findByText("Academic facts")).toBeInTheDocument();
    expect(screen.getByText("Registered stamps")).toBeInTheDocument();
    expect(screen.getByText("Committee appointed")).toBeInTheDocument();
    expect(screen.getByText("Ordinary defence appointment")).toBeInTheDocument();
    expect(screen.getByText(/Enrolled/)).toBeInTheDocument();
    expect(
      screen.getByText(
        "Confirmed for 21 Dec 2026, 09:00–10:00 in Human fixture room 1.",
      ),
    ).toBeInTheDocument();
    const approvalStamp = screen
      .getByText("Approval for defence")
      .closest("li") as HTMLElement;
    expect(within(approvalStamp).getByText("Not reached")).toBeInTheDocument();
  });

  it("moves to defence preparation once the review approves it", async () => {
    const submitted = makeScheduledThesis("APPROVED_FOR_DEFENCE");
    installBase([
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(submitted)),
    ]);

    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("heading", { name: "Prepare for your defence" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Your defence is confirmed for 21 Dec 2026, 09:00–10:00 in Human fixture room 1.",
      ),
    ).toBeInTheDocument();
    const submissionStage = screen.getByText("Submission").closest(".stage");
    expect(submissionStage).toHaveClass("is-done");
    expect(within(submissionStage as HTMLElement).getByText("Submitted")).toBeInTheDocument();
    const defenceStage = screen
      .getByText("Defence and result")
      .closest(".stage");
    expect(defenceStage).toHaveClass("is-scheduled");
    expect(
      screen.queryByRole("listitem", { current: "step" }),
    ).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: "Detail" }));

    expect(
      await screen.findByText("The thesis has been submitted."),
    ).toBeInTheDocument();
    expect(screen.getByText("1 Dec 2026, 11:00")).toBeInTheDocument();
    expect(screen.getByText("Ordinary defence appointment")).toBeInTheDocument();
    const approvalStamp = screen
      .getByText("Approval for defence")
      .closest("li") as HTMLElement;
    expect(
      within(approvalStamp).getByText(
        "The submission for call HV-ORD was approved for defence.",
      ),
    ).toBeInTheDocument();
    expect(
      within(approvalStamp).getByText("2 Dec 2026, 11:10"),
    ).toBeInTheDocument();
  });

  it("shows ordinary and additional call history without replacing the current academic facts", async () => {
    const base = makeScheduledThesis("ENROLLED");
    const additionalCalendar = {
      ...calendar,
      calls: [
        { ...calendar.calls[0], is_current: false },
        {
          call_id: "call-add",
          code: "HV-ADD",
          name: "Human fixture additional call",
          kind: "ADDITIONAL",
          enrolment_opens_at: "2026-12-01T00:00:00Z",
          enrolment_closes_at: "2026-12-15T22:59:00Z",
          submission_deadline: "2027-01-10T22:59:00Z",
          defence_starts_on: "2027-01-20",
          defence_ends_on: "2027-02-05",
          is_current: true,
        },
      ],
      current_call_id: "call-add",
    };
    const additionalThesis = {
      ...base,
      enrolment: {
        ...base.enrolment!,
        attempt_id: "attempt-add",
        source: "ADDITIONAL" as const,
        call_code: "HV-ADD",
        call_name: "Human fixture additional call",
        call_kind: "ADDITIONAL" as const,
        term_code: "HV-T1",
        term_name: "Human fixture current term",
        academic_year_code: "2026-2027",
        enrolment_confirmed_at: "2026-12-02T10:00:00Z",
      },
      defence: {
        ...base.defence!,
        id: "appointment-add",
        slot_date: "2027-01-21",
        call_code: "HV-ADD",
        call_name: "Human fixture additional call",
        confirmed_at: "2026-12-15T10:00:00Z",
      },
      attempts: [
        {
          id: "attempt-ord",
          call_id: "call-1",
          call_code: "HV-ORD",
          call_name: "Human fixture ordinary call",
          call_kind: "ORDINARY" as const,
          status: "CANCELLED" as const,
          enrolment_source: "ORDINARY" as const,
          enrolment_confirmed_at: "2026-11-21T10:00:00Z",
          additional_call_eligible_at: "2026-12-06T22:59:00Z",
          cancellation_reason: "Replaced by the additional-call enrolment.",
          appointments: [
            {
              id: "appointment-ord",
              state: "CANCELLED" as const,
              slot_date: "2026-12-21",
              start_time: "09:00:00",
              end_time: "10:00:00",
              room_code: "HV-R1",
              room_name: "Human fixture room 1",
              call_code: "HV-ORD",
              call_name: "Human fixture ordinary call",
              confirmed_at: "2026-11-21T10:00:00Z",
              cancelled_at: "2026-12-02T10:00:00Z",
              cancel_reason: "Replaced by the additional-call enrolment.",
              superseded_by_id: null,
            },
          ],
        },
        {
          id: "attempt-add",
          call_id: "call-add",
          call_code: "HV-ADD",
          call_name: "Human fixture additional call",
          call_kind: "ADDITIONAL" as const,
          status: "ENROLLED" as const,
          enrolment_source: "ADDITIONAL" as const,
          enrolment_confirmed_at: "2026-12-02T10:00:00Z",
          additional_call_eligible_at: null,
          cancellation_reason: null,
          appointments: [
            {
              id: "appointment-add",
              state: "CONFIRMED" as const,
              slot_date: "2027-01-21",
              start_time: "09:00:00",
              end_time: "10:00:00",
              room_code: "HV-R1",
              room_name: "Human fixture room 1",
              call_code: "HV-ADD",
              call_name: "Human fixture additional call",
              confirmed_at: "2026-12-15T10:00:00Z",
              cancelled_at: null,
              cancel_reason: null,
              superseded_by_id: null,
            },
          ],
        },
      ],
    };
    installFetchMock(
      appRoutes(session, [
        route("GET", "/api/v1/my-thesis", () => jsonResponse(additionalThesis)),
        route("GET", "/api/v1/me/term-calendar", () =>
          jsonResponse(additionalCalendar),
        ),
        route("GET", "/api/v1/topic-requests", () =>
          jsonResponse({
            items: [activeRequest("thesis-1", "request-thesis")],
            total: 1,
            limit: 100,
            offset: 0,
          }),
        ),
        route("GET", "/api/v1/theses/thesis-1", () =>
          jsonResponse(additionalThesis),
        ),
      ]),
    );

    renderRoute("/theses/thesis-1/workspace");

    const processPanel = (await screen.findByText("Thesis process")).closest(
      "section",
    );
    expect(processPanel).not.toBeNull();
    expect(within(processPanel as HTMLElement).getByText("Additional call")).toBeInTheDocument();
    const mainTrack = processPanel?.querySelector(".process-track-main");
    const additionalTrack = processPanel?.querySelector(".process-track-additional");
    expect(mainTrack).not.toBeNull();
    expect(additionalTrack).not.toBeNull();
    expect(
      within(mainTrack as HTMLElement).getByText("Not approved for defence"),
    ).toBeInTheDocument();
    expect(
      within(mainTrack as HTMLElement)
        .getByText("Approved for defence")
        .closest(".stage"),
    ).toHaveClass("is-failed");
    expect(
      within(additionalTrack as HTMLElement)
        .getByText("Submission")
        .closest(".stage"),
    ).toHaveClass("is-current");

    const dates = screen.getByText("Known dates").closest("section");
    expect(dates).not.toBeNull();
    expect(within(dates as HTMLElement).getByText("Ordinary call · HV-ORD")).toBeInTheDocument();
    expect(within(dates as HTMLElement).getByText("Additional call · HV-ADD")).toBeInTheDocument();
    expect(within(dates as HTMLElement).getByText("1 Dec 2026 – 15 Dec 2026")).toBeInTheDocument();
    expect(within(dates as HTMLElement).getByText("10 Jan 2027")).toBeInTheDocument();
    expect(within(dates as HTMLElement).getByText("20 Jan 2027 – 5 Feb 2027")).toBeInTheDocument();

    const committeeDefence = document.querySelector("#committee-defence");
    expect(committeeDefence).not.toBeNull();
    expect(
      within(committeeDefence as HTMLElement).getByText(/HV-ADD/),
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("tab", { name: "Detail" }));
    expect(await screen.findByText("Registered stamps")).toBeInTheDocument();

    const facts = screen.getByText("Academic facts").closest("section");
    expect(facts).not.toBeNull();
    expect(
      within(facts as HTMLElement).getAllByText(/HV-ADD/).length,
    ).toBeGreaterThan(0);
    expect(within(facts as HTMLElement).queryByText(/HV-ORD/)).not.toBeInTheDocument();
    expect(facts).toHaveTextContent("Additional enrolment · HV-ADD");
    expect(facts).toHaveTextContent(
      "HV-T1 · Human fixture current term · 2026-2027",
    );
    expect(facts).toHaveTextContent("Confirmed 2 Dec 2026, 11:00");
    expect(facts).toHaveTextContent("Thesis status");
    expect(facts).toHaveTextContent("Enrolled");
    expect(screen.getByText("Ordinary enrolment")).toBeInTheDocument();
    expect(screen.getByText("Additional enrolment")).toBeInTheDocument();
    expect(screen.getByText("Ordinary defence appointment")).toBeInTheDocument();
    expect(screen.getByText("Additional defence appointment")).toBeInTheDocument();
    const approvalStamps = screen
      .getAllByText("Approval for defence")
      .map((element) => element.closest("li") as HTMLElement);
    expect(approvalStamps).toHaveLength(2);
    expect(within(approvalStamps[0]).getByText("Not reached")).toBeInTheDocument();
    expect(within(approvalStamps[1]).getByText("Not reached")).toBeInTheDocument();
    expect(screen.getByText("The attempt was cancelled.")).toBeInTheDocument();
    expect(
      screen.getByText("The defence appointment was cancelled."),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "Confirmed for 21 Jan 2027, 09:00–10:00 in Human fixture room 1.",
      ),
    ).toBeInTheDocument();
  });

  it("waits for the thesis review after submission", async () => {
    const underReview = makeScheduledThesis("UNDER_REVIEW");
    installBase([
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(underReview)),
    ]);

    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("heading", { name: "Wait for the thesis review" }),
    ).toBeInTheDocument();
    expect(screen.getByText("No action required")).toBeInTheDocument();
    const submissionStage = screen.getByText("Submission").closest(".stage");
    expect(submissionStage).toHaveClass("is-done");
    const defenceStage = screen
      .getByText("Defence and result")
      .closest(".stage");
    expect(defenceStage).toHaveClass("is-scheduled");
  });

  it("reflects the term calendar next action", async () => {
    const inscribed = makeThesis({
      status: "INSCRIBED",
      registrar_confirmed_at: "2026-11-12T10:00:00Z",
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
    });
    installBase([
      route("GET", "/api/v1/me/term-calendar", () =>
        jsonResponse({ ...calendar, next_action: "ENROL" }),
      ),
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(inscribed)),
    ]);

    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByRole("heading", {
        name: "Complete official enrolment",
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        /The enrolment window is open for HV-ORD · Human fixture ordinary call/,
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText("No action required")).not.toBeInTheDocument();
  });

  it("shows waiting committee and defence states without a my-defence link", async () => {
    installBase();

    renderRoute("/theses/thesis-1/workspace");

    expect(
      await screen.findByText("The committee is not assigned yet."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("The defence is not confirmed yet."),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Open my defence" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "View defence details" }),
    ).not.toBeInTheDocument();
  });

  it("sends a student with only a pending request to their requests", async () => {
    installBase([
      route("GET", "/api/v1/my-thesis", () => jsonResponse(null)),
      route("GET", "/api/v1/topic-requests", () =>
        jsonResponse({
          items: [{ ...activeRequest(null, "request-pending"), status: "PENDING", thesis_id: null }],
          total: 1,
          limit: 100,
          offset: 0,
        }),
      ),
    ]);

    renderRoute("/my-thesis");

    const myThesisNav = await waitFor(() =>
      screen.getByRole("navigation", { name: "Primary" }),
    );
    expect(
      within(myThesisNav).queryByRole("link", { name: "My thesis" }),
    ).not.toBeInTheDocument();
    expect(
      await screen.findByRole("heading", { name: "My requests" }),
    ).toBeInTheDocument();
  });

  it("renders mobile workflow rails from the actual stage states", async () => {
    setViewportWidth(390);
    const enrolled = makeScheduledThesis("ENROLLED");
    installBase([
      route("GET", "/api/v1/my-thesis", () => jsonResponse(enrolled)),
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(enrolled)),
    ]);
    renderRoute("/theses/thesis-1/workspace");

    const processPanel = (await screen.findByText("Thesis process")).closest(
      "section",
    ) as HTMLElement;
    expect(processPanel.querySelector(".process-desktop")).toBeNull();
    const stages = [...processPanel.querySelectorAll(".process-mobile-stage")];
    expect(stages).toHaveLength(7);
    expect(stages[3]).toHaveClass("is-done");
    expect(stages[4]).toHaveClass("is-current");
    expect(processPanel.querySelectorAll(".process-mobile-rail")).toHaveLength(7);
    expect(
      stages[4]?.querySelector(".process-mobile-rail"),
    ).toHaveClass("process-mobile-rail");
  });

  it("adapts the process diagram to the narrow layout at 820px", async () => {
    setViewportWidth(820);
    const enrolled = makeScheduledThesis("ENROLLED");
    installBase([
      route("GET", "/api/v1/my-thesis", () => jsonResponse(enrolled)),
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(enrolled)),
    ]);
    renderRoute("/theses/thesis-1/workspace");

    const processPanel = (await screen.findByText("Thesis process")).closest(
      "section",
    ) as HTMLElement;
    expect(processPanel.querySelector(".process-desktop")).toBeNull();
    expect(processPanel.querySelector(".process-mobile")).not.toBeNull();
    expect(processPanel.querySelectorAll(".process-mobile-stage")).toHaveLength(7);
  });

  it("uses Panel title headings across workspace panels", async () => {
    const enrolled = makeScheduledThesis("ENROLLED");
    installBase([
      route("GET", "/api/v1/my-thesis", () => jsonResponse(enrolled)),
      route("GET", "/api/v1/theses/thesis-1", () => jsonResponse(enrolled)),
    ]);
    renderRoute("/theses/thesis-1/workspace");

    for (const name of [
      "Thesis process",
      "Submit your thesis",
      "Who will assess the thesis, and where",
      "Known dates",
      "Supervision",
    ]) {
      expect(
        await screen.findByRole("heading", { level: 2, name }),
      ).toBeInTheDocument();
    }
  });

});
