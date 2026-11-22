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

const student = makeUser({ role_grants: [] });
const session = makeSession(student);
const thesis = makeThesis({
  created_at: "2026-11-04T09:00:00Z",
  updated_at: "2026-11-04T09:00:00Z",
});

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
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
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
});
