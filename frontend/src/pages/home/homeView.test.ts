import { describe, expect, it } from "vitest";

import type { components } from "../../api/schema";
import { translate } from "../../i18n/translate";
import {
  makeThesis,
  makeTopic,
  makeTopicRequest,
} from "../../test/fixtures";
import { buildHomeView } from "./homeView";

const t = (key: Parameters<typeof translate>[1], params?: Record<string, string | number>) =>
  translate("en", key, params);

const confidentiality: components["schemas"]["ConfidentialityRead"] = {
  created_at: "2026-11-01T10:00:00Z",
  decided_at: null,
  decision_note: null,
  id: "confidentiality-1",
  justification: "A confidential contract requires a bounded embargo.",
  owner_name: "Terry Teacher",
  owner_short_name: "T. Teacher",
  reason: "CONFIDENTIAL_INDUSTRY_CONTRACT",
  status: "PENDING",
  topic_id: "topic-2",
  topic_title: "Industrial systems",
  updated_at: "2026-11-01T10:00:00Z",
  version: 1,
  window_months: 12,
};

const registrarTask: components["schemas"]["RegistrarTaskRead"] = {
  academic_year_code: "2026-27",
  academic_year_id: "year-1",
  approver_name: "Terry Teacher",
  completed_at: null,
  completed_by_user_id: null,
  confidentiality_status: null,
  created_at: "2026-11-02T10:00:00Z",
  credits: 18,
  degree_codes: ["MINF"],
  external_reference: null,
  id: "registrar-1",
  modality: "A",
  notes: null,
  rejection_reason: null,
  status: "PENDING",
  student_name: "Ada Student",
  student_short_name: "A. Student",
  student_registrar_user_id: "REG-1",
  task_type: "THESIS_INSCRIPTION",
  thesis_id: "thesis-2",
  thesis_status: "PENDING_REGISTRAR_INSCRIPTION",
  title: "Reliable systems",
  updated_at: "2026-11-02T10:00:00Z",
  version: 1,
};

const teacherThesis: components["schemas"]["ThesisOverviewRead"] = {
  approver_accepted_at: null,
  confidentiality_status: null,
  degree_codes: ["GINF"],
  embargo_months: null,
  id: "thesis-3",
  modality: "A",
  owner_name: "Terry Teacher",
  owner_short_name: "T. Teacher",
  primary_degree_code: "GINF",
  registrar_confirmed_at: null,
  registrar_reference: null,
  status: "DRAFT",
  visible_state: "STUDENT_AGREEMENT_PENDING",
  progress_visible: true,
  committee: null,
  defence: null,
  student_email: "student@example.com",
  student_name: "Ada Student",
  student_short_name: "A. Student",
  supervisors: [],
  title: "Teacher draft",
  updated_at: "2026-11-03T10:00:00Z",
  your_role: "ADVISOR",
};

describe("home view", () => {
  it("orders and caps tasks across every scope", () => {
    const view = buildHomeView({
      hasStudent: true,
      hasTeacher: true,
      hasViceDean: true,
      hasClerk: true,
      hasSuperuser: false,
      studentThesis: makeThesis({
        status: "DRAFT",
        agreement: {
          ...makeThesis().agreement!,
          student_accepted_at: null,
        },
      }),
      studentPendingRequest: undefined,
      teacherPendingRequests: [makeTopicRequest()],
      teacherTheses: [teacherThesis],
      confidentialityRequests: [confidentiality],
      registrarTasks: [registrarTask],
      teacherTopics: [
        makeTopic({ status: "OPEN" }),
        makeTopic({ id: "topic-draft", status: "DRAFT" }),
        makeTopic({ id: "topic-assigned", status: "ASSIGNED" }),
      ],
      t,
    });

    expect(view.tasks.map((task) => task.scope)).toEqual([
      "STUDENT",
      "TEACHER",
      "TEACHER",
      "VICEDEAN",
      "REGISTRAR",
    ]);
    expect(view.visibleTasks).toHaveLength(3);
    expect(view.overflowTasks.map((task) => task.scope)).toEqual([
      "VICEDEAN",
      "REGISTRAR",
    ]);
    expect(view.overflowQueues.map(([href]) => href)).toEqual([
      "/confidentiality",
      "/registrar",
    ]);
    expect(view.showScope).toBe(true);
    expect(view.actionSummary).toBe("You have 5 pending actions.");
    expect(view.studentSummaryVisible).toBe(true);
    expect(view.topicCounts).toEqual({ open: 1, draft: 1, assigned: 1 });
  });

  it("selects the student state card when there is no action", () => {
    const view = buildHomeView({
      hasStudent: true,
      hasTeacher: false,
      hasViceDean: false,
      hasClerk: false,
      hasSuperuser: false,
      studentThesis: undefined,
      studentPendingRequest: makeTopicRequest({
        topic_title: "Graphics",
      }),
      teacherPendingRequests: [],
      teacherTheses: [],
      confidentialityRequests: [],
      registrarTasks: [],
      teacherTopics: [],
      t,
    });

    expect(view.tasks).toEqual([]);
    expect(view.actionSummary).toBe("You have no pending actions.");
    expect(view.studentStateCard).toMatchObject({
      titleKey: "home.student.pendingRequestTitle",
      bodyVars: { title: "Graphics" },
      actionHref: "/requests",
    });
    expect(view.genericEmpty).toBeNull();
  });
});
