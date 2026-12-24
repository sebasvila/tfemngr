import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { jsonResponse, route } from "../../test/http";
import { readStyles } from "../../test/styles";
import {
  installTeacherTopics,
  installTfe,
  renderTfe,
  teacherSession,
  topic,
} from "./testSupport";

describe("teacher topic tabs", () => {
  beforeEach(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
    document.cookie = "tfemngr_csrf=test-csrf; path=/";
  });

  afterEach(() => {
    vi.unstubAllGlobals();
    window.localStorage.removeItem("tfemngr.locale");
    document.cookie = "tfemngr_csrf=; Max-Age=0; path=/";
  });


  const assignedTopic = {
    ...topic,
    id: "topic-2",
    title: "Predictive maintenance",
    status: "ASSIGNED",
    thesis: {
      id: "thesis-2",
      student_name: "Ada Student",
      student_short_name: "A. Student",
      degree_codes: ["GINF"],
      primary_degree_code: "GINF",
      status: "INSCRIBED",
      registrar_reference: "REG-7",
      registrar_confirmed_at: "2026-11-06T10:00:00Z",
      registrar_rejection_reason: null,
      registrar_rejected_at: null,
    },
  };

  it("renders few row actions directly and keeps destructive styling", async () => {
    const draftTopic = {
      ...topic,
      id: "topic-draft",
      title: "Draft systems",
      status: "DRAFT",
    };
    installTeacherTopics([draftTopic, topic]);
    renderTfe("/topics");

    const publish = await screen.findByRole("button", { name: "Publish" });
    expect(publish).toHaveClass("button-secondary");
    expect(screen.getByRole("button", { name: "New topic" })).not.toHaveClass(
      "button-secondary",
    );

    expect(
      screen.getByRole("button", { name: "Return to draft" }),
    ).toHaveClass("button-danger");
    expect(
      screen.queryByLabelText("More actions for Reliable systems"),
    ).not.toBeInTheDocument();
  });

  it("asks before returning a published topic to draft", async () => {
    let disabled = false;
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
    installTeacherTopics([confidentialTopic], [
      route("POST", "/api/v1/topics/topic-1/disable", () => {
        disabled = true;
        return jsonResponse({ ...confidentialTopic, status: "DRAFT" });
      }),
    ]);
    renderTfe("/topics");

    fireEvent.click(await screen.findByRole("button", { name: "Return to draft" }));
    const confirm = await screen.findByRole("alertdialog", {
      name: "Return “Reliable systems” to draft?",
    });
    expect(
      within(confirm).getByText(
        "The topic stops being published. Pending requests are cancelled and their students are notified. The approved confidentiality is withdrawn; request it again before publishing.",
      ),
    ).toBeInTheDocument();
    expect(disabled).toBe(false);
    fireEvent.click(within(confirm).getByRole("button", { name: "Return to draft" }));
    await waitFor(() => expect(disabled).toBe(true));
    expect(await screen.findByText("Topic returned to draft.")).toBeInTheDocument();
  });

  it("separates assigned offers from the offers tab", async () => {
    installTeacherTopics([topic, assignedTopic]);
    renderTfe("/topics");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(document.querySelector(".table-wrap-responsive")).toBeInTheDocument();
    expect(document.querySelector("td.row-actions-cell")).toBeInTheDocument();
    expect(screen.queryByText("Predictive maintenance")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("tab", { name: /Assigned/ }));

    expect(await screen.findByText("Predictive maintenance")).toBeInTheDocument();
    expect(screen.getByText("A. Student (GINF)")).toBeInTheDocument();
    expect(screen.getByText("Inscribed")).toBeInTheDocument();
    expect(screen.queryByText("Reliable systems")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Open thesis" })).toHaveAttribute(
      "href",
      "/theses/thesis-2?from=assigned",
    );
    expect(screen.getByRole("link", { name: "Requests" })).toHaveAttribute(
      "href",
      "/topics/assigned/requests?topic=topic-2",
    );
  });

  it("underlines every inline link, including muted ones", async () => {
    installTeacherTopics([
      {
        ...topic,
        coadvisor: {
          teacher_id: "teacher-2",
          external_person_id: null,
          display_name: "Co Teacher",
          short_name: "C. Teacher",
          organisation: null,
          email: "co@example.com",
        },
      },
    ]);
    renderTfe("/topics");

    // jsdom does not load the stylesheet, so the rule is asserted against the
    // stylesheet itself and the markup that it must reach.
    const email = await screen.findByRole("link", { name: "co@example.com" });
    expect(email.parentElement).toHaveClass("cell-subtitle");

    const css = readStyles();
    expect(css).toMatch(
      /a \{[^}]*text-decoration: underline;[^}]*\}/,
    );
    expect(css).toMatch(
      /\.cell-subtitle a,\s*\.thesis-fact-sub a,[^{]*\{[^}]*color: var\(--accent\);/,
    );
  });

  it("keeps neutral row actions distinct from the row hover", () => {
    const css = readStyles();
    expect(css).toMatch(/--control-hover: var\(--paper-2\);/);
    expect(css).toMatch(
      /\.button-secondary:hover \{[^}]*background: var\(--control-hover\);/,
    );
    expect(css).not.toMatch(
      /\.button-secondary:hover \{[^}]*background: var\(--surface-2\)/,
    );
  });

  it("opens a teacher's offer detail from the trailing icon", async () => {
    installTeacherTopics([{ ...topic, abstract: "Full abstract text." }]);
    renderTfe("/topics");

    const detailButton = await screen.findByRole("button", {
      name: "Open offer details for Reliable systems",
    });
    expect(detailButton).toHaveAttribute("title", "Open offer details");
    expect(
      detailButton.querySelector('svg[data-icon="topicDetail"]'),
    ).not.toBeNull();
    fireEvent.click(detailButton);

    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByText("Full abstract text.")).toBeInTheDocument();
  });

  it("renders the offer title as plain text with a trailing detail icon", async () => {
    installTeacherTopics([topic]);
    renderTfe("/topics");

    expect(await screen.findByText("Reliable systems")).toBeInTheDocument();
    expect(
      screen.queryByRole("button", {
        name: "Open full abstract for Reliable systems",
      }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole("button", {
        name: "Open offer details for Reliable systems",
      }),
    ).toBeInTheDocument();
  });

  it("shows the tab counts as count chips", async () => {
    installTeacherTopics([topic, assignedTopic]);
    renderTfe("/topics");

    const offers = await screen.findByRole("tab", { name: /Offers/ });
    const assigned = screen.getByRole("tab", { name: /Assigned/ });
    expect(await within(offers).findByText("1")).toHaveClass("count-chip");
    expect(within(assigned).getByText("1")).toHaveClass("count-chip");
  });

  it("returns to the assigned tab when the thesis was opened from there", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/theses/thesis-2", () =>
        jsonResponse({
          id: "thesis-2",
          student_id: "student-1",
          student_person_id: "person-student",
          student_name: "Ada Student",
          student_email: "ada@example.com",
          source_topic_id: "topic-2",
          degree_id: "degree-1",
          status: "PENDING_REGISTRAR_INSCRIPTION",
          title: "Predictive maintenance",
          abstract: "An abstract.",
          modality: "A",
          main_area_id: "area-1",
          main_area: { id: "area-1", code: "CS", name: "Computer Science" },
          secondary_area_id: null,
          secondary_area: null,
          credits: 12,
          registrar_reference: null,
          degrees: [],
          supervisors: [],
          your_role: { role: "ADVISOR", can_act: true },
          agreement: null,
          registrar_confirmed_at: null,
          registrar_rejection: null,
          version: 1,
          created_at: "2026-11-04T09:00:00Z",
          updated_at: "2026-11-04T09:00:00Z",
        }),
      ),
    ]);
    renderTfe("/theses/thesis-2?from=assigned");

    expect(
      await screen.findByRole("link", { name: "Back to assigned offers" }),
    ).toHaveAttribute("href", "/topics?tab=assigned");
  });

  it("searches server advisor options and groups internal and external people", async () => {
    const requests: string[] = [];
    installTeacherTopics([], [
      route("GET", "/api/v1/topics/advisor-options", (request) => {
        const url = new URL(request.url);
        requests.push(`${url.pathname}?${url.searchParams.toString()}`);
        if (url.searchParams.get("group") === "teacher") {
          return jsonResponse({
            items: [
              {
                id: "teacher-2",
                display_name: "Núria Mirabal",
                email: "n.mirabal@example.com",
                organisation: null,
                degree_ids: [],
              },
            ],
            total: 179,
            limit: 10,
            offset: 0,
          });
        }
        return jsonResponse({
          items: [
            {
              id: "external-2",
              display_name: "Mireia Miralles",
              email: "m.miralles@example.org",
              organisation: "Fundació Innovació Digital",
              degree_ids: [],
            },
          ],
          total: 1150,
          limit: 10,
          offset: 0,
        });
      }),
    ]);
    renderTfe("/topics");

    const newTopic = await screen.findByRole("button", { name: "New topic" });
    await waitFor(() => expect(newTopic).toBeEnabled());
    fireEvent.click(newTopic);
    const dialog = await screen.findByRole("dialog", { name: "Create topic" });
    fireEvent.click(
      within(dialog).getByRole("combobox", { name: /^Co-advisor/ }),
    );
    const search = within(dialog).getByRole("combobox", {
      name: /^Co-advisor/,
    });
    fireEvent.change(search, { target: { value: "mir" } });

    expect(
      await within(dialog).findByText("Internal teachers", {}, { timeout: 2000 }),
    ).toBeInTheDocument();
    expect(within(dialog).getByText("External persons")).toBeInTheDocument();
    expect(
      within(dialog).getByRole("option", { name: /Núria Mirabal/ }),
    ).toBeInTheDocument();
    const externalOption = within(dialog).getByRole("option", {
      name: /Mireia Miralles/,
    });
    expect(externalOption).toHaveTextContent("Fundació Innovació Digital");
    fireEvent.click(externalOption);
    expect(
      within(dialog).getByRole("combobox", { name: /^Co-advisor/ }),
    ).toHaveTextContent("Mireia Miralles");
    expect(
      requests.some(
        (value) => value.includes("group=teacher") && value.includes("search=mir"),
      ),
    ).toBe(true);
    expect(
      requests.some(
        (value) => value.includes("group=external") && value.includes("search=mir"),
      ),
    ).toBe(true);
  });

  it("requires and submits the raw external advisor id for modality B", async () => {
    let createdBody: unknown = null;
    installTeacherTopics([], [
      route("GET", "/api/v1/topics/advisor-options", (request) => {
        const url = new URL(request.url);
        if (url.searchParams.get("group") !== "external") {
          return jsonResponse({ items: [], total: 0, limit: 10, offset: 0 });
        }
        return jsonResponse({
          items: [
            {
              id: "external-2",
              display_name: "Mireia Miralles",
              email: "m.miralles@example.org",
              organisation: "Fundació Innovació Digital",
              degree_ids: [],
            },
          ],
          total: 1,
          limit: 20,
          offset: 0,
        });
      }),
      route("POST", "/api/v1/topics", async (request) => {
        createdBody = await request.clone().json();
        return jsonResponse(
          {
            ...topic,
            id: "topic-new",
            modality: "B",
            external_advisor: {
              display_name: "Mireia Miralles",
              short_name: "M. Miralles",
              email: "m.miralles@example.org",
              external_person_id: "external-2",
              organisation: "Fundació Innovació Digital",
            },
          },
          201,
        );
      }),
    ]);
    renderTfe("/topics");

    const newTopic = await screen.findByRole("button", { name: "New topic" });
    await waitFor(() => expect(newTopic).toBeEnabled());
    fireEvent.click(newTopic);
    const dialog = await screen.findByRole("dialog", { name: "Create topic" });
    fireEvent.change(within(dialog).getByRole("textbox", { name: /^Title\b/ }), {
      target: { value: "External topic" },
    });
    fireEvent.change(
      within(dialog).getByRole("textbox", { name: /^Abstract\b/ }),
      { target: { value: "An external topic abstract." } },
    );
    fireEvent.change(
      within(dialog).getByRole("combobox", { name: /^Modality\b/ }),
      { target: { value: "B" } },
    );
    fireEvent.click(
      within(dialog).getByRole("checkbox", { name: /^GINFComputer/ }),
    );

    fireEvent.click(
      within(dialog).getByRole("button", { name: "Create topic" }),
    );
    expect(
      within(dialog).getByText("Select an external advisor to continue."),
    ).toBeInTheDocument();
    expect(createdBody).toBeNull();

    fireEvent.click(
      within(dialog).getByRole("combobox", { name: /^External advisor\b/ }),
    );
    const search = within(dialog).getByRole("combobox", {
      name: /^External advisor\b/,
    });
    fireEvent.change(search, { target: { value: "mir" } });
    const option = await within(dialog).findByRole(
      "option",
      { name: /Mireia Miralles/ },
      { timeout: 2000 },
    );
    expect(option).toHaveTextContent("Fundació Innovació Digital");
    fireEvent.click(option);
    expect(
      within(dialog).getByRole("combobox", { name: /^External advisor\b/ }),
    ).toHaveTextContent("Mireia Miralles");
    expect(
      within(dialog).queryByText("Select an external advisor to continue."),
    ).not.toBeInTheDocument();

    fireEvent.click(
      within(dialog).getByRole("button", { name: "Create topic" }),
    );
    await waitFor(() =>
      expect(createdBody).toEqual({
        title: "External topic",
        abstract: "An external topic abstract.",
        modality: "B",
        main_area_id: "area-1",
        secondary_area_id: null,
        degree_ids: ["degree-1"],
        coadvisor_teacher_id: null,
        coadvisor_external_person_id: null,
        external_advisor_id: "external-2",
      }),
    );
  });

  it("keeps the stored external advisor label when editing a modality B topic", async () => {
    const externalTopic = {
      ...topic,
      id: "topic-external",
      title: "External supervision",
      modality: "B",
      status: "DRAFT",
      external_advisor: {
        display_name: "Mireia Miralles",
        short_name: "M. Miralles",
        email: "m.miralles@example.org",
        external_person_id: "external-2",
        organisation: "Fundació Innovació Digital",
      },
    };
    installTeacherTopics([externalTopic]);
    renderTfe("/topics");

    fireEvent.click(await screen.findByRole("button", { name: "Edit" }));
    const dialog = await screen.findByRole("dialog", { name: "Edit topic" });
    const advisor = within(dialog).getByRole("combobox", {
      name: /^External advisor\b/,
    });
    expect(advisor).toHaveTextContent("Mireia Miralles");
    expect(advisor).toHaveTextContent("Fundació Innovació Digital");
    expect(
      within(dialog).getByRole("button", { name: "Clear selection" }),
    ).toBeInTheDocument();
  });

  it("prefills the new-offer form from an inscribed offer without creating it", async () => {
    let created = false;
    installTeacherTopics([assignedTopic], [
      route("POST", "/api/v1/topics", () => {
        created = true;
        return jsonResponse(topic, 201);
      }),
    ]);
    renderTfe("/topics");

    await screen.findByRole("heading", { level: 1, name: "My topics" });
    fireEvent.click(screen.getByRole("tab", { name: /Assigned/ }));
    fireEvent.click(await screen.findByRole("button", { name: "Reuse as new offer" }));

    const dialog = await screen.findByRole("dialog", { name: "Create topic" });
    expect(
      within(dialog).getByRole("textbox", { name: /Title/ }),
    ).toHaveValue("Predictive maintenance");
    expect(created).toBe(false);
  });

  it("keeps the thesis title as a bold link to the thesis page", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/tfe-overview/theses", () =>
        jsonResponse({
          items: [
            {
              id: "thesis-1",
              title: "Reliable systems",
              student_name: "Ada Student",
              student_email: "ada@example.com",
              degree_codes: ["GINF"],
              status: "INSCRIBED",
              visible_state: "ENROLMENT_PENDING",
              progress_visible: true,
              committee: null,
              defence: null,
              modality: "A",
              your_role: "ADVISOR",
              supervisors: [],
              registrar_reference: "REG-1",
              registrar_confirmed_at: "2026-11-06T10:00:00Z",
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-06T10:00:00Z",
            },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        }),
      ),
    ]);
    renderTfe("/theses-in-progress");

    const titleLink = await screen.findByRole("link", { name: "Reliable systems" });
    expect(titleLink).toHaveAttribute("href", "/theses/thesis-1");
    expect(titleLink).toHaveClass("cell-link");
  });

  it("keeps the empty My theses heading free of a duplicate topics action", async () => {
    installTfe(teacherSession);
    renderTfe("/theses-in-progress");

    expect(
      await screen.findByText("You have no active theses."),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Back to topics" }),
    ).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "Primary" })).getByRole("link", {
        name: "My topics",
      }),
    ).toHaveAttribute("href", "/topics");
  });

  it("marks a co-advised thesis as read-only", async () => {
    installTfe(teacherSession, [
      route("GET", "/api/v1/tfe-overview/theses", () =>
        jsonResponse({
          items: [
            {
              id: "thesis-3",
              title: "Urban mobility",
              student_name: "Eli Student",
              student_email: "eli@example.com",
              degree_codes: ["DDST"],
              status: "INSCRIBED",
              visible_state: "ENROLMENT_PENDING",
              progress_visible: true,
              committee: null,
              defence: null,
              modality: "A",
              your_role: "CO_ADVISOR",
              supervisors: [],
              registrar_reference: "REG-9",
              registrar_confirmed_at: "2026-11-06T10:00:00Z",
              confidentiality_status: null,
              embargo_months: null,
              updated_at: "2026-11-06T10:00:00Z",
            },
          ],
          total: 1,
          limit: 100,
          offset: 0,
        }),
      ),
    ]);
    renderTfe("/theses-in-progress");

    expect(await screen.findByText("Co-advisor")).toBeInTheDocument();
    expect(screen.getByText("Co-advisor view — read only")).toBeInTheDocument();
    expect(screen.getByText(/1 as co-advisor, read only/)).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Enrolment and submission", level: 3 }),
    ).toBeInTheDocument();
  });
});

