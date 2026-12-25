import { expect, test, type Page, type TestInfo } from "@playwright/test";
import { mkdirSync } from "node:fs";
import { join } from "node:path";

import {
  makeDirectoryPerson,
  makeSession,
  makeThesis,
  makeTopic,
  makeTopicRequest,
  makeUser,
} from "../../src/test/fixtures";

const list = (items: unknown[] = []) => ({
  items,
  total: items.length,
  limit: 100,
  offset: 0,
});

function sessionFor(role: string, locale: "en" | "ca" = "en") {
  return makeSession(
    makeUser({
      roles: [role as never],
      locale,
      mfa_enabled: true,
      mfa_required: true,
    }),
    { expires_at: "2026-12-01T08:00:00Z" },
  );
}

const topic = makeTopic({
  owner_teacher_id: "teacher-1",
  owner_name: "Terry Teacher",
  owner_email: "teacher@example.com",
  status: "OPEN",
});

const topicOptions = {
  areas: [{ id: "area-1", code: "CS", name: "Computer Science" }],
  current_teacher_id: "teacher-1",
  degrees: [
    {
      id: "degree-1",
      code: "GINF",
      name: "Computer Engineering",
      level: "UNDERGRADUATE",
      kind: "SINGLE",
      tfe_credits: 12,
    },
  ],
};

const directoryPerson = makeDirectoryPerson({
  id: "person-ada",
  first_name: "Ada",
  last_name: "Lovelace",
  display_name: "Ada Lovelace",
  short_name: "A. Lovelace",
  email: "ada@example.com",
  profiles: [{ kind: "TEACHER", status: "ACTIVE", version: 1 }],
  teacher: {
    id: "teacher-ada",
    department: null,
    employee_id: null,
    full_time: true,
    area_ids: [],
    degree_ids: [],
    status: "ACTIVE",
    version: 1,
  },
});

const directoryAdmin = makeDirectoryPerson({
  id: "person-admin",
  first_name: "Alex",
  last_name: "Admin",
  display_name: "Alex Admin",
  short_name: "A. Admin",
  email: "admin@example.com",
  profiles: [{ kind: "STAFF", status: "ACTIVE", version: 1 }],
  staff: {
    id: "staff-admin",
    department: null,
    employee_id: null,
    full_time: true,
    area_ids: [],
    degree_ids: [],
    status: "ACTIVE",
    version: 1,
  },
  account: {
    user_id: "user-admin",
    login_id: "admin",
    state: "ACTIVE",
    roles: ["SUPERUSER"],
    role_grants: [{ role: "SUPERUSER", degree_ids: [] }],
    mfa_enabled: true,
    mfa_required: true,
    disabled_reason: null,
    disabled_at: null,
    access_expires_at: null,
    last_login_at: null,
    is_last_active_superuser: false,
    version: 1,
  },
});

const directoryTeacher = makeDirectoryPerson({
  id: "person-teacher",
  first_name: "Tina",
  last_name: "Teacher",
  display_name: "Tina Teacher",
  short_name: "T. Teacher",
  email: "tina@example.com",
  profiles: [{ kind: "TEACHER", status: "ACTIVE", version: 1 }],
  teacher: {
    id: "teacher-tina",
    department: null,
    employee_id: null,
    full_time: true,
    area_ids: [],
    degree_ids: [],
    status: "ACTIVE",
    version: 1,
  },
  account: {
    user_id: "user-teacher",
    login_id: "teacher",
    state: "ACTIVE",
    roles: ["TEACHER"],
    role_grants: [{ role: "TEACHER", degree_ids: [] }],
    mfa_enabled: true,
    mfa_required: false,
    disabled_reason: null,
    disabled_at: null,
    access_expires_at: null,
    last_login_at: null,
    is_last_active_superuser: false,
    version: 1,
  },
});

const overviewTopics = [
  {
    id: "overview-topic-1",
    title: "Reliable systems",
    abstract: "A topic about reliable systems.",
    owner_name: "Terry Teacher",
    owner_short_name: "T. Teacher",
    modality: "A",
    main_area: { id: "area-1", code: "CS", name: "Computer Science" },
    secondary_area: null,
    degree_codes: ["GINF"],
    confidentiality_status: null,
    embargo_months: null,
  },
  {
    id: "overview-topic-2",
    title: "Secure telemetry",
    abstract: "A topic about secure telemetry.",
    owner_name: "Marta Puig",
    owner_short_name: "M. Puig",
    modality: "A",
    main_area: { id: "area-1", code: "CS", name: "Computer Science" },
    secondary_area: null,
    degree_codes: ["GTIC"],
    confidentiality_status: "APPROVED",
    embargo_months: 24,
  },
];

const overviewThesisDetail = makeThesis({
  id: "overview-thesis-1",
  student_person_id: "person-overview-student",
  title: "Reliable systems",
});

const overviewTheses = [
  {
    id: "overview-thesis-1",
    title: "Reliable systems",
    owner_name: "Terry Teacher",
    owner_short_name: "T. Teacher",
    student_name: "Ada Student",
    student_short_name: "A. Student",
    student_email: "ada@example.com",
    degree_codes: ["GINF"],
    primary_degree_code: "GINF",
    status: "PENDING_REGISTRAR_INSCRIPTION",
    visible_state: "AWAITING_INSCRIPTION",
    progress_visible: true,
    call_kind: "ORDINARY",
    term_code: "T1",
    term_name: "First term",
    academic_year_code: "2026-2027",
    modality: "A",
    supervisors: [
      {
        role: "ADVISOR",
        display_name: "Terry Teacher",
        organisation: null,
      },
    ],
    registrar_reference: null,
    registrar_confirmed_at: null,
    confidentiality_status: null,
    embargo_months: null,
    exceptional_approval_version_id: "version-2",
    dossier_attempt_id: "overview-attempt-1",
    access_log_version_id: "version-2",
    updated_at: "2026-11-05T10:00:00Z",
  },
];

const operationalThesis = makeThesis({
  id: "thesis-operational",
  title: "Reliable systems",
  status: "INSCRIBED",
  visible_state: "APPROVED_FOR_DEFENCE",
  registrar_reference: "HV-INSC-001",
  registrar_confirmed_at: "2026-11-12T10:00:00Z",
  enrolment: {
    attempt_id: "attempt-operational",
    source: "ORDINARY",
    enrolment_confirmed_at: "2026-11-21T10:00:00Z",
    call_code: "HV-ORD",
    call_name: "Ordinary call",
    call_kind: "ORDINARY" as const,
    term_code: "HV-T1",
    term_name: "Human fixture current term",
    academic_year_code: "2026-2027",
  },
  attempts: [
    {
      id: "attempt-operational",
      term_enrolment_id: "term-enrolment-operational",
      call_id: "call-1",
      call_code: "HV-ORD",
      call_name: "Ordinary call",
      call_kind: "ORDINARY",
      status: "APPROVED_FOR_DEFENCE",
      enrolment_source: "ORDINARY",
      enrolment_confirmed_at: "2026-11-21T10:00:00Z",
      additional_call_eligible_at: null,
      cancellation_reason: null,
      submitted_at: "2026-12-01T10:00:00Z",
      approved_at: "2026-12-02T10:10:00Z",
      appointments: [],
    },
  ],
});

const operationalSubmission = {
  id: "submission-operational",
  attempt_id: "attempt-operational",
  status: "LOCKED",
  locked_at: "2026-12-02T10:10:00Z",
  version: 3,
  active_version: {
    id: "version-3",
    submission_id: "submission-operational",
    version_number: 3,
    status: "ACTIVE",
    uploaded_by_user_id: "user-student",
    created_at: "2026-12-01T10:00:00Z",
    superseded_at: null,
    approved_at: "2026-12-02T10:10:00Z",
    files: [],
  },
  version_count: 3,
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-02T10:10:00Z",
};

const committeeDefenceOverview = {
  items: [
    {
      thesis_id: "overview-thesis-1",
      title: "Reliable systems",
      visible_state: "APPROVED_FOR_DEFENCE",
      student_name: "Ada Student",
      student_short_name: "A. Student",
      degree_id: "degree-ginf",
      primary_degree_code: "GINF",
      call_id: "call-1",
      call_kind: "ORDINARY",
      term_code: "T1",
      term_name: "First term",
      academic_year_code: "2026-2027",
      committee: {
        id: "committee-1",
        status: "ACTIVE",
        created_at: "2026-12-05T10:00:00Z",
        reused_from_committee_id: null,
        superseded_by_id: null,
        members: [
          {
            role: "PRESIDENT",
            teacher_id: "teacher-1",
            display_name: "Terry Teacher",
            short_name: "T. Teacher",
          },
          {
            role: "FIRST_VOCAL",
            teacher_id: "teacher-2",
            display_name: "Marta Puig",
            short_name: "M. Puig",
          },
          {
            role: "SECOND_VOCAL",
            teacher_id: "teacher-3",
            display_name: "Jordi Serra",
            short_name: "J. Serra",
          },
        ],
      },
      appointment: {
        id: "appointment-1",
        state: "CONFIRMED",
        source: "SCHEDULING_RUN",
        slot_date: "2027-01-21",
        start_time: "09:00:00",
        end_time: "10:00:00",
        room_code: "HV-R1",
        room_name: "Room 1",
        call_code: "HV-ORD",
        call_name: "Ordinary call",
        confirmed_at: "2027-01-15T10:00:00Z",
        cancelled_at: null,
        cancel_reason: null,
        superseded_by_id: null,
        created_at: "2027-01-08T10:00:00Z",
      },
    },
  ],
  total: 1,
  limit: 500,
  offset: 0,
  summary: {
    enrolled: 1,
    committee_assigned: 1,
    defence_scheduled: 1,
    needs_attention: 0,
  },
  degrees: [{ degree_id: "degree-ginf", code: "GINF" }],
  calls: [
    {
      call_id: "call-1",
      call_kind: "ORDINARY",
      term_code: "T1",
      term_name: "First term",
      academic_year_code: "2026-2027",
    },
  ],
};

const committeeDefenceHistory = {
  thesis_id: "overview-thesis-1",
  title: "Reliable systems",
  student_name: "Ada Student",
  student_short_name: "A. Student",
  degree_id: "degree-ginf",
  primary_degree_code: "GINF",
  call_id: "call-1",
  call_kind: "ORDINARY",
  term_code: "T1",
  term_name: "First term",
  academic_year_code: "2026-2027",
  committees: [
    committeeDefenceOverview.items[0].committee,
    {
      ...committeeDefenceOverview.items[0].committee,
      id: "committee-0",
      status: "SUPERSEDED",
      members: [
        committeeDefenceOverview.items[0].committee.members[0],
        {
          role: "FIRST_VOCAL",
          teacher_id: "teacher-4",
          display_name: "Núria Costa",
          short_name: "N. Costa",
        },
        committeeDefenceOverview.items[0].committee.members[2],
      ],
    },
  ],
  replacements: [
    {
      id: "replacement-1",
      created_at: "2026-12-12T10:00:00Z",
      status: "COMPLETED",
      mode: "PRE_SCHEDULING",
      scope: "SINGLE_MEMBER",
      old_committee_id: "committee-0",
      new_committee_id: "committee-1",
      replaced_member_role: "FIRST_VOCAL",
      replaced_member_name: "Marta Puig",
      requested_teacher_name: "Núria Costa",
      reason: "Documented committee issue.",
    },
  ],
  appointments: [
    committeeDefenceOverview.items[0].appointment,
    {
      ...committeeDefenceOverview.items[0].appointment,
      id: "appointment-0",
      state: "PROVISIONAL",
      slot_date: "2027-01-20",
      start_time: "12:00:00",
      end_time: "13:00:00",
      room_code: "HV-R2",
      superseded_by_id: "appointment-1",
      confirmed_at: null,
      created_at: "2027-01-02T10:00:00Z",
    },
  ],
};

const thesis = makeThesis();
const acceptedRequest = makeTopicRequest({
  status: "ACCEPTED",
  thesis_id: thesis.id,
  topic_title: thesis.title,
});

const confidentiality = {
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

const registrarTask = {
  academic_year_code: "2026-27",
  academic_year_id: "year-1",
  approver_name: "Terry Teacher",
  completed_at: null,
  completed_by_user_id: null,
  confidentiality_status: null,
  created_at: "2026-11-02T10:00:00Z",
  credits: 18,
  degree_code: "MINF",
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
  thesis_id: "thesis-1",
  thesis_status: "PENDING_REGISTRAR_INSCRIPTION",
  title: "Reliable systems",
  updated_at: "2026-11-02T10:00:00Z",
  version: 1,
};

const referenceYear = {
  id: "year-ref",
  code: "2026-2027",
  name: "Academic year 2026-2027",
  starts_on: "2026-09-01",
  ends_on: "2027-08-31",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

const referenceTerm = {
  id: "term-ref",
  academic_year_id: "year-ref",
  code: "T1",
  name: "First term",
  sequence: 1,
  starts_on: "2026-09-14",
  ends_on: "2027-01-31",
  inscription_deadline: "2026-11-30T23:59:00Z",
  enrolment_opens_at: "2026-09-01T08:00:00Z",
  enrolment_closes_at: "2026-09-30T23:59:00Z",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

const referenceCall = {
  id: "call-ref",
  term_id: "term-ref",
  code: "T1-ORD",
  name: "Ordinary call",
  kind: "ORDINARY",
  submission_deadline: "2026-11-15T23:59:00Z",
  enrolment_opens_at: "2026-09-01T08:00:00Z",
  enrolment_closes_at: "2026-09-30T23:59:00Z",
  defence_starts_on: "2026-12-01",
  defence_ends_on: "2026-12-03",
  consecutive_service_limit: null,
  max_simultaneous_defences: null,
  solver_time_limit_seconds: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2026-11-17",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

const slotsCall = {
  id: "call-slots",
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
  version: 1,
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

const slotsRoom = {
  id: "room-slots",
  code: "AULA-1",
  name: "Aula 1",
  concurrent_defences: 1,
  status: "ACTIVE",
  version: 1,
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

const slotsPattern = {
  id: "pattern-slots",
  call_id: "call-slots",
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
    call_id: "call-slots",
    pattern_id: "pattern-slots",
    slot_date: "2026-12-01",
    start_time: "09:00:00",
    end_time: "10:00:00",
    created_at: "2026-11-01T09:00:00Z",
  },
  {
    id: "slot-2",
    call_id: "call-slots",
    pattern_id: "pattern-slots",
    slot_date: "2026-12-01",
    start_time: "10:00:00",
    end_time: "11:00:00",
    created_at: "2026-11-01T09:00:00Z",
  },
];

const slotsBlackout = {
  id: "blackout-1",
  call_id: "call-slots",
  room_id: "room-slots",
  slot_id: "slot-1",
  slot_date: "2026-12-01",
  start_time: "09:00:00",
  end_time: "10:00:00",
  reason: "Maintenance",
  created_at: "2026-11-01T09:00:00Z",
};

const policyStudent = {
  id: "student-policy",
  first_name: "Ada",
  last_name: "Student",
  email: "ada@example.com",
  status: "ACTIVE",
  version: 1,
};

const policyTeacher = {
  id: "teacher-policy",
  first_name: "Ana",
  last_name: "Pérez",
  email: "ana@example.com",
  status: "ACTIVE",
  version: 1,
};

const policyTerm = {
  id: "term-policy",
  code: "T1",
  name: "First term",
  status: "ACTIVE",
  version: 1,
};

const policyCall = {
  id: "call-policy",
  term_id: "term-policy",
  code: "T1-ORD",
  name: "Ordinary call",
  status: "ACTIVE",
  defence_starts_on: "2026-12-01",
  defence_ends_on: "2026-12-18",
  version: 1,
};

const policyTopicRequestAccess = {
  student_id: "student-policy",
  status: "ALLOWED",
  reason: "Initial access",
  version: 1,
  created_by: null,
  updated_by: null,
  updated_by_name: null,
  effective_at: "2026-11-01T09:00:00Z",
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
  history: [
    {
      status: "ALLOWED",
      reason: "Initial access",
      changed_at: "2026-11-01T09:00:00Z",
      changed_by_name: "Administrator",
    },
  ],
};

const policyAvailability = {
  id: "policy-availability-1",
  teacher_id: "teacher-policy",
  teacher_first_name: "Ana",
  teacher_last_name: "Pérez",
  term_id: "term-policy",
  term_code: "T1",
  defence_call_id: null,
  defence_call_code: null,
  reason_category: "LEAVE",
  private_note: null,
  capacity_factor: "0.00",
  status: "ACTIVE",
  created_by: "user-admin",
  approved_by: "user-admin",
  version: 1,
  created_at: "2026-11-01T09:00:00Z",
  updated_at: "2026-11-01T09:00:00Z",
};

async function installApi(
  page: Page,
  session: ReturnType<typeof sessionFor> | null,
  data: Record<string, unknown> = {},
) {
  await page.route("**/api/v1/**", async (route) => {
    const { pathname } = new URL(route.request().url());
    if (pathname === "/api/v1/auth/session") {
      if (session) {
        await route.fulfill({ json: session });
      } else {
        await route.fulfill({
          status: 401,
          json: {
            type: "urn:tfemngr:auth",
            title: "Unauthorized",
            status: 401,
            detail: "Authentication required.",
            code: "UNAUTHORIZED",
            trace_id: "visual",
          },
        });
      }
      return;
    }
    if (Object.hasOwn(data, pathname)) {
      await route.fulfill({ json: data[pathname] });
      return;
    }
    if (pathname === "/api/v1/topics/form-options") {
      await route.fulfill({ json: topicOptions });
      return;
    }
    if (pathname === "/api/v1/admin/roles") {
      await route.fulfill({ json: { roles: [] } });
      return;
    }
    if (
      [
        "/api/v1/topic-requests",
        "/api/v1/topics",
        "/api/v1/confidentiality-requests",
        "/api/v1/registrar/tasks",
        "/api/v1/academic-years",
        "/api/v1/admin/people",
        "/api/v1/degrees",
        "/api/v1/knowledge-areas",
        "/api/v1/tfe-overview/theses",
        "/api/v1/approver/submissions",
        "/api/v1/me/committees",
        "/api/v1/me/defence-agenda",
      ].includes(pathname)
    ) {
      await route.fulfill({ json: list() });
      return;
    }
    await route.fulfill({ status: 404, json: {} });
  });
}

async function capture(page: Page, testInfo: TestInfo, name: string) {
  await page.evaluate(() => document.fonts.ready);
  await page.addStyleTag({
    content:
      "* { animation: none !important; transition: none !important; caret-color: transparent !important; }",
  });
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);

  const misplacedCounts = await page.evaluate(() => {
    const panelCounts = document.querySelectorAll(
      ".panel-heading > .count-chip",
    ).length;
    const railCounts = [
      ...document.querySelectorAll(
        ".app-nav:not(.compact) .nav-link > .nav-count",
      ),
    ];
    const railDrift = railCounts.filter((count) => {
      const label = count.previousElementSibling;
      if (!(label instanceof HTMLElement)) return true;
      const gap =
        count.getBoundingClientRect().left -
        label.getBoundingClientRect().right;
      return gap > 24;
    }).length;
    return { panelCounts, railDrift };
  });
  expect(
    misplacedCounts.panelCounts,
    "panel counters must sit inside the title line, not in the right margin",
  ).toBe(0);
  expect(
    misplacedCounts.railDrift,
    "rail counters must sit beside their labels, not in the right margin",
  ).toBe(0);

  const directory = join(
    process.cwd(),
    "..",
    "artifacts",
    "visual",
    "screens",
    testInfo.project.name,
  );
  mkdirSync(directory, { recursive: true });
  await page.screenshot({
    path: join(directory, `${name}.png`),
    fullPage: true,
  });
}

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    window.localStorage.setItem("tfemngr.locale", "en");
  });
});

async function expectOverviewTableHeadersContained(
  page: Page,
  tableSelector: string,
) {
  const problems = await page.evaluate((selector) => {
    const table = document.querySelector<HTMLElement>(selector);
    if (!table) return ["table not found"];
    const headers = [
      ...table.querySelectorAll<HTMLElement>("thead th"),
    ].filter(
      (header) =>
        !header.classList.contains("overview-detail-cell") &&
        !header.classList.contains("committee-defence-actions-cell") &&
        getComputedStyle(header).display !== "none",
    );
    const issues: string[] = [];
    for (const header of headers) {
      const cell = header.getBoundingClientRect();
      const range = document.createRange();
      range.selectNodeContents(header);
      const rects = [...range.getClientRects()].filter(
        (rect) => rect.width > 0 && rect.height > 0,
      );
      if (rects.length === 0) continue;
      const left = Math.min(...rects.map((rect) => rect.left));
      const right = Math.max(...rects.map((rect) => rect.right));
      if (left < cell.left - 1 || right > cell.right + 1) {
        issues.push(`${header.textContent?.trim() ?? "header"} overflows its cell`);
      }
    }
    return issues;
  }, tableSelector);
  expect(problems).toEqual([]);
}

test("home", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/topic-requests": list(),
    "/api/v1/topics": list([topic]),
    "/api/v1/tfe-overview/theses": list(),
  });
  await page.goto("/");
  await expect(page.getByRole("heading", { level: 1, name: "Home" })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Committee participation" }),
  ).toHaveCount(0);
  await capture(page, testInfo, "home");
});

test("home teacher pending reviews and committee participation", async ({
  page,
}, testInfo) => {
  const pendingSubmission = (index: number) => ({
    attempt_id: `attempt-${index}`,
    submission_id: `submission-${index}`,
    submission_version_id: `version-${index}`,
    version_number: 2,
    thesis_id: `thesis-${index}`,
    thesis_title: index === 1 ? "Reliable systems" : "Distributed tracing",
    student_id: `student-${index}`,
    student_display_name: index === 1 ? "Ada Student" : "Laia Ferrer",
    degree_code: index === 1 ? "GINF" : "MINF",
    degree_level: "UNDERGRADUATE",
    call_id: "call-1",
    call_code: "HV-ORD",
    call_kind: "ORDINARY",
    submission_deadline: "2099-12-06T21:59:00Z",
    checks_complete: false,
    evaluation_status: "DRAFT",
    private_notice_present: false,
  });
  const committee = {
    committee_id: "committee-1",
    call_id: "call-1",
    term_id: "term-1",
    attempt_id: "attempt-other",
    thesis_id: "thesis-other",
    thesis_title: "Secure telemetry",
    modality: "A",
    student_id: "student-other",
    student_name: "P. Vidal",
    student_full_name: "Pau Vidal",
    call_name: "Ordinary call",
    role: "PRESIDENT",
    member_id: "member-1",
    committee_status: "ACTIVE",
    member_count: 3,
  other_members: [
      {
        teacher_id: "teacher-2",
        role: "FIRST_VOCAL",
        short_name: "M. Puig",
        full_name: "Marta Puig",
      },
      {
        teacher_id: "teacher-3",
        role: "SECOND_VOCAL",
        short_name: "J. Serra",
        full_name: "Jordi Serra",
      },
    ],
    is_past: false,
    appointment: null,
    issue: null,
    replacement: null,
    issue_cutoff_weeks: 2,
    issue_cutoff_date: "2099-11-17",
    issue_window_open: true,
    version: 1,
    created_at: "2026-10-01T09:00:00Z",
    updated_at: "2026-10-01T09:00:00Z",
  };
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/topic-requests": list(),
    "/api/v1/topics": list([topic]),
    "/api/v1/tfe-overview/theses": list(),
    "/api/v1/approver/submissions": {
      items: [pendingSubmission(1), pendingSubmission(2)],
      total: 2,
      limit: 3,
      offset: 0,
    },
    "/api/v1/me/committees": list([committee]),
  });
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Awaiting your action" }),
  ).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Review submission" }).first(),
  ).toHaveAttribute("href", "/approver/submissions/version-1");
  await expect(
    page.getByRole("heading", { name: "Your context" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Committee participation" }),
  ).toBeVisible();
  if (testInfo.project.name === "desktop") {
    const nav = page.getByRole("navigation", { name: "Primary" });
    const queueLink = nav.getByRole("link", { name: /Submissions to review/ });
    await expect(queueLink.locator(".nav-count")).toHaveText("2");
  }
  await capture(page, testInfo, "home-teacher-work");
});

test("slots administration form", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("CLERK_ADMIN"), {
    "/api/v1/defence-calls": list([slotsCall]),
    "/api/v1/rooms": list([slotsRoom]),
    "/api/v1/defence-calls/call-slots/slot-patterns": list([slotsPattern]),
    "/api/v1/defence-calls/call-slots/slots": list(slots),
    "/api/v1/defence-calls/call-slots/blackouts": list([slotsBlackout]),
  });
  await page.goto("/admin/slots");
  await expect(
    page.getByRole("heading", { level: 1, name: "Defence slots" }),
  ).toBeVisible();
  await expect(
    page.getByText("1 of 3 defence dates excluded."),
  ).toBeVisible();
  await expect(
    page.getByText(
      "Saving a replacement deletes the current slots and their room blackouts.",
    ),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Block all day" }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Block all dates" }),
  ).toBeVisible();
  const patternColumns = await page
    .locator(".form-grid-compact")
    .evaluate(
      (element) =>
        getComputedStyle(element).gridTemplateColumns.split(" ").filter(Boolean)
          .length,
    );
  expect(patternColumns).toBe(testInfo.project.name === "mobile" ? 1 : 3);
  await expect(
    page.locator(".field-requirement.is-required").first(),
  ).toHaveCSS("text-transform", "lowercase");
  await expect(
    page.locator(".field-requirement.is-optional").first(),
  ).toBeVisible();
  await page.getByLabel("Reason").fill("Maintenance");
  await page.getByRole("button", { name: "Block all day" }).click();
  const dayDialog = page.getByRole("alertdialog");
  await expect(dayDialog).toBeVisible();
  await expect(
    dayDialog.getByRole("heading", {
      name: "Block this room for the whole day?",
    }),
  ).toBeVisible();
  await dayDialog.getByRole("button", { name: "Cancel" }).click();
  await expect(dayDialog).toBeHidden();
  await expect(
    page.getByRole("button", { name: /^Release blackout for AULA-1 — Aula 1 ·/ }),
  ).toBeVisible();
  await capture(page, testInfo, "slots-administration");
});

test("reference data tables show academic year and term context", async ({
  page,
}, testInfo) => {
  await installApi(page, sessionFor("CLERK_ADMIN"), {
    "/api/v1/academic-years": list([referenceYear]),
    "/api/v1/terms": list([referenceTerm]),
    "/api/v1/degrees": list([]),
    "/api/v1/knowledge-areas": list([]),
    "/api/v1/defence-calls": list([referenceCall]),
  });
  await page.goto("/admin/reference");
  await expect(
    page.getByRole("heading", { level: 1, name: "Reference data" }),
  ).toBeVisible();

  await page.getByRole("button", { name: "Terms" }).click();
  await expect(page.getByText("2026-2027", { exact: true })).toBeVisible();
  await expect(page.getByText("Academic year 2026-2027")).toBeVisible();
  await capture(page, testInfo, "reference-terms");

  await page.getByRole("button", { name: "Defence calls" }).click();
  await expect(page.getByText("T1 — First term")).toBeVisible();
  await expect(
    page.getByText("2026-2027 — Academic year 2026-2027"),
  ).toBeVisible();
  await capture(page, testInfo, "reference-calls");
});

test("people policy tabs and availability drawer", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("CLERK_ADMIN"), {
    "/api/v1/students": list([policyStudent]),
    "/api/v1/teachers": list([policyTeacher]),
    "/api/v1/terms": list([policyTerm]),
    "/api/v1/defence-calls": list([policyCall]),
    "/api/v1/students/student-policy/topic-request-access": policyTopicRequestAccess,
    "/api/v1/teacher-availability-exclusions": list([policyAvailability]),
  });
  await page.goto("/admin/people-policy");
  await expect(
    page.getByRole("heading", { level: 1, name: "People policy" }),
  ).toBeVisible();
  await expect(
    page.getByRole("tab", { name: "Topic requests" }),
  ).toHaveAttribute("aria-selected", "true");
  await expect(
    page.getByRole("combobox", { name: "Topic requests" }),
  ).toHaveValue("ALLOWED");
  await capture(page, testInfo, "people-policy-topic-requests");

  await page.getByRole("tab", { name: "Teacher availability" }).click();
  await expect(page.getByText("Pérez, Ana")).toBeVisible();
  await capture(page, testInfo, "people-policy-availability-table");
  const addButton = page.getByRole("button", { name: "Add exclusion" });
  await expect(addButton).toBeEnabled();
  await addButton.click();
  const drawer = page.getByRole("dialog");
  await expect(drawer).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Add availability exclusion" }),
  ).toBeVisible();
  const teacherCombobox = drawer.getByRole("combobox", { name: /^Teacher\b/ });
  await teacherCombobox.click();
  await teacherCombobox.fill("Ana");
  await drawer.getByRole("option", { name: /Pérez, Ana/ }).click();
  const capacity = page.getByLabel("Capacity factor");
  await expect(
    capacity.locator("xpath=..").locator(".field-requirement"),
  ).toHaveClass(/is-optional/);
  await page.getByLabel("Reason category").selectOption("REDUCED_LOAD");
  await expect(
    capacity.locator("xpath=..").locator(".field-requirement"),
  ).toHaveClass(/is-required/);
  await expect(capacity).toHaveAttribute("aria-required", "true");
  await expect(capacity).toHaveAttribute("type", "text");
  await expect(capacity).toHaveAttribute("inputmode", "decimal");
  await capacity.fill("1,5");
  await expect(
    page.getByText("Use a capacity factor between 0.00 and 1.00.", {
      exact: true,
    }),
  ).toBeVisible();
  await expect(capacity).toHaveAttribute("aria-invalid", "true");
  await capacity.fill("0,50");
  await expect(capacity).not.toHaveAttribute("aria-invalid", "true");
  await capture(page, testInfo, "people-policy-availability");
});

test("people policy availability in Catalan", async ({ page }, testInfo) => {
  await page.addInitScript(() => {
    window.localStorage.setItem("tfemngr.locale", "ca");
  });
  await installApi(page, sessionFor("CLERK_ADMIN", "ca"), {
    "/api/v1/students": list([policyStudent]),
    "/api/v1/teachers": list([policyTeacher]),
    "/api/v1/terms": list([policyTerm]),
    "/api/v1/defence-calls": list([policyCall]),
    "/api/v1/students/student-policy/topic-request-access": policyTopicRequestAccess,
    "/api/v1/teacher-availability-exclusions": list([
      { ...policyAvailability, term_id: "other-term", capacity_factor: "0.50" },
    ]),
  });
  await page.goto("/admin/people-policy?tab=availability");
  await expect(page.getByText("0,50")).toBeVisible();
  await page.getByRole("button", { name: "Afegeix una exclusió" }).click();
  const drawer = page.getByRole("dialog");
  await expect(
    drawer.getByRole("heading", {
      name: "Afegeix una exclusió de disponibilitat",
    }),
  ).toBeVisible();
  const teacherCombobox = drawer.getByRole("combobox", { name: /^Professor\b/ });
  await teacherCombobox.click();
  await teacherCombobox.fill("Ana");
  await drawer.getByRole("option", { name: /Pérez, Ana/ }).click();
  await drawer.getByLabel(/^Període acadèmic/).selectOption("term-policy");
  await drawer.getByLabel("Categoria del motiu").selectOption("OTHER");
  const capacity = drawer.getByLabel("Factor de capacitat");
  const catalanRequired = capacity
    .locator("xpath=..")
    .locator(".field-requirement.is-required");
  await expect(catalanRequired).toHaveText("Obligatori");
  await expect(catalanRequired).toHaveCSS("text-transform", "lowercase");
  await expect(
    drawer.locator(".field-requirement.is-optional").first(),
  ).toHaveText("Opcional");
  await capacity.fill("1,2");
  await expect(
    drawer.getByText("Utilitzeu un factor de capacitat entre 0,00 i 1,00.", {
      exact: true,
    }),
  ).toBeVisible();
  await capacity.fill("0.5");
  await expect(capacity).not.toHaveAttribute("aria-invalid", "true");
  await capture(page, testInfo, "people-policy-availability-ca");
});

test("overview dense tables and mobile column reduction", async ({
  page,
}, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN"), {
    "/api/v1/tfe-overview/topics": list(overviewTopics),
    "/api/v1/tfe-overview/theses": list(overviewTheses),
  });
  await page.goto("/overview");
  await expect(page).toHaveURL(/\/overview$/);
  await expect(
    page.getByRole("heading", { level: 1, name: "TFE overview" }),
  ).toBeVisible();
  await expect(page.getByText("Reliable systems")).toBeVisible();
  await expect(
    page.getByRole("columnheader", { name: /Advisor\/Tutor|Owner/ }),
  ).toBeVisible();
  await expectOverviewTableHeadersContained(page, ".overview-table-topics");
  const modalityHeader = page.getByRole("columnheader", { name: "Modality" });
  if (testInfo.project.name === "mobile") {
    await expect(modalityHeader).toBeHidden();
  } else {
    await expect(modalityHeader).toBeVisible();
  }
  await capture(page, testInfo, "overview-topics");

  await page
    .getByRole("button", {
      name: "Open offer details for Reliable systems",
    })
    .click();
  await expect(page.getByRole("dialog", { name: "Reliable systems" })).toBeVisible();
  await expect(page.locator(".drawer-layer.is-right")).toBeVisible();
  await page.keyboard.press("Escape");

  await page.getByRole("tab", { name: /Theses/ }).click();
  await expect(page).toHaveURL(/\/overview\?tab=theses$/);
  await expect(page.getByText("A. Student (GINF)")).toBeVisible();
  await expect(page.getByLabel("Status")).toBeVisible();
  await expect(page.getByLabel("Call and term")).toBeVisible();
  const statusHeader = page.getByRole("columnheader", { name: "Status" });
  if (testInfo.project.name === "mobile") {
    await expect(statusHeader).toBeHidden();
    await expect(
      page
        .locator(".overview-table-theses .overview-title-meta")
        .getByText("Ord. (T1)"),
    ).toBeVisible();
  } else {
    await expect(statusHeader).toBeVisible();
    await expect(
      page
        .locator(".overview-table-theses .overview-call-cell")
        .getByText("Ord. (T1)"),
    ).toBeVisible();
    await expect(
      page.locator(".overview-table-theses").getByText("Awaiting inscription"),
    ).toBeVisible();
  }
  const thesisLink = page.getByRole("link", {
    name: "Open thesis for Reliable systems",
  });
  await expect(thesisLink).toBeVisible();
  await expect(thesisLink).toHaveAttribute(
    "href",
    "/theses/overview-thesis-1?from=overview&tab=theses",
  );
  await expect(
    page.getByRole("link", {
      name: "Open exceptional approval for Reliable systems",
    }),
  ).toHaveAttribute(
    "href",
    "/submission-versions/version-2/exceptional-approval?from=overview&tab=theses",
  );
  await expect(
    page.getByRole("link", { name: "Open dossier for Reliable systems" }),
  ).toHaveAttribute(
    "href",
    "/my-defence/dossier/overview-attempt-1?from=overview&tab=theses",
  );
  await expect(
    page.getByRole("link", { name: "Open access log for Reliable systems" }),
  ).toHaveAttribute(
    "href",
    "/submission-versions/version-2/access-log?from=overview&tab=theses",
  );
  await expect(page.locator(".overview-table-theses")).toHaveClass(
    /has-four-actions/,
  );
  await expectOverviewTableHeadersContained(page, ".overview-table-theses");
  await capture(page, testInfo, "overview-theses");
});

test("overview Theses tab round trip and unknown fallback", async ({
  page,
}, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN"), {
    "/api/v1/tfe-overview/topics": list(overviewTopics),
    "/api/v1/tfe-overview/theses": list(overviewTheses),
    [`/api/v1/theses/${overviewThesisDetail.id}`]: overviewThesisDetail,
  });
  await page.goto("/overview?tab=unknown");
  await expect(page.getByRole("tab", { name: /Open topics/ })).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await capture(page, testInfo, "overview-unknown-tab");

  await page.getByRole("tab", { name: /Theses/ }).click();
  await expect(page).toHaveURL(/\/overview\?tab=theses$/);
  const thesisLink = page.getByRole("link", {
    name: "Open thesis for Reliable systems",
  });
  await expect(thesisLink).toHaveAttribute(
    "href",
    "/theses/overview-thesis-1?from=overview&tab=theses",
  );
  await thesisLink.click();

  const backLink = page.getByRole("link", { name: "Back to TFE overview" });
  await expect(backLink).toHaveAttribute("href", "/overview?tab=theses");
  await expect(page).toHaveURL(
    /\/theses\/overview-thesis-1\?from=overview&tab=theses$/,
  );
  await capture(page, testInfo, "overview-thesis-from-theses-tab");

  await backLink.click();
  await expect(page).toHaveURL(/\/overview\?tab=theses$/);
  await expect(page.getByRole("tab", { name: /Theses/ })).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await expect(page.getByText("A. Student (GINF)")).toBeVisible();
});

test("overview Theses tab in Catalan", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN", "ca"), {
    "/api/v1/tfe-overview/topics": list(overviewTopics),
    "/api/v1/tfe-overview/theses": list(overviewTheses),
    [`/api/v1/theses/${overviewThesisDetail.id}`]: overviewThesisDetail,
  });
  await page.goto("/overview?tab=theses");
  await expect(page.getByRole("tab", { name: /Treballs/ })).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await expect(page.getByText("A. Student (GINF)")).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Obrir el registre d'accés de Reliable systems" }),
  ).toHaveAttribute(
    "href",
    "/submission-versions/version-2/access-log?from=overview&tab=theses",
  );
  await expectOverviewTableHeadersContained(page, ".overview-table-theses");
  await capture(page, testInfo, "overview-theses-ca");

  await page
    .getByRole("link", { name: "Obrir el treball de Reliable systems" })
    .click();
  await expect(
    page.getByRole("link", { name: "Tornar a la visió general del TFE" }),
  ).toHaveAttribute("href", "/overview?tab=theses");
});

test("overview Theses headers fit in Catalan at medium width", async ({
  page,
}, testInfo) => {
  test.skip(
    testInfo.project.name !== "desktop",
    "Checks the medium-width table layout.",
  );
  await page.setViewportSize({ width: 1184, height: 900 });
  await installApi(page, sessionFor("VICEDEAN", "ca"), {
    "/api/v1/tfe-overview/topics": list(overviewTopics),
    "/api/v1/tfe-overview/theses": list(overviewTheses),
  });
  await page.goto("/overview?tab=theses");
  await expect(page.getByText("A. Student (GINF)")).toBeVisible();
  await expectOverviewTableHeadersContained(page, ".overview-table-theses");
});

test("committee and defence overview", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN"), {
    "/api/v1/tfe-overview/committee-defence": committeeDefenceOverview,
    "/api/v1/tfe-overview/committee-defence/overview-thesis-1/history":
      committeeDefenceHistory,
  });
  await page.goto("/committee-defence");
  await expect(
    page.getByRole("heading", { level: 1, name: "Committee and defence overview" }),
  ).toBeVisible();
  await expect(page.locator("#committee-defence-title")).toHaveText(
    "Committee and defence",
  );
  await expect(page.getByText("Reliable systems")).toBeVisible();
  await expect(page.getByRole("combobox", { name: "Committee" })).toBeVisible();
  await expect(page.getByRole("combobox", { name: "Appointment" })).toBeVisible();
  if (testInfo.project.name === "mobile") {
    await expect(page.locator(".committee-defence-cards")).toBeVisible();
  } else {
    await expect(page.locator(".committee-defence-table")).toBeVisible();
    await expect(
      page.locator(".committee-defence-table").getByText("Confirmed"),
    ).toBeVisible();
  }
  await capture(page, testInfo, "committee-defence-overview");

  await page
    .getByRole("button", {
      name: "Open committee and appointment history for Reliable systems",
    })
    .click();
  const drawer = page.getByRole("dialog");
  await expect(drawer.getByText("Committee history")).toBeVisible();
  await expect(drawer.getByText("Defence appointment history")).toBeVisible();
  await expect(drawer.getByText("Marta Puig → Núria Costa")).toBeVisible();
  await capture(page, testInfo, "committee-defence-history");
});

test("committee and defence overview in Catalan", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN", "ca"), {
    "/api/v1/tfe-overview/committee-defence": committeeDefenceOverview,
  });
  await page.goto("/committee-defence");
  await expect(
    page.getByRole("heading", {
      level: 1,
      name: "Visió general de tribunals i defenses",
    }),
  ).toBeVisible();
  await expect(page.locator("#committee-defence-title")).toHaveText(
    "Tribunals i defenses",
  );
  await expect(page.getByText("Reliable systems")).toBeVisible();
  await capture(page, testInfo, "committee-defence-overview-ca");
});

test("committee and defence overview columns stay balanced at medium widths", async ({
  page,
}, testInfo) => {
  test.skip(
    testInfo.project.name !== "desktop",
    "Checks the desktop table layout at medium viewport widths.",
  );
  await installApi(page, sessionFor("VICEDEAN", "ca"), {
    "/api/v1/tfe-overview/committee-defence": committeeDefenceOverview,
  });
  for (const width of [1184, 1024, 981]) {
    await page.setViewportSize({ width, height: 900 });
    await page.goto("/committee-defence");
    await expect(page.locator(".committee-defence-table")).toBeVisible();
    await expect(page.getByText("Reliable systems")).toBeVisible();
    await expectOverviewTableHeadersContained(page, ".committee-defence-table");
    const metrics = await page.evaluate(() => {
      const table = document.querySelector<HTMLElement>(
        ".committee-defence-table",
      );
      const wrapper = table?.closest<HTMLElement>(".overview-table-wrap");
      const tableRect = table?.getBoundingClientRect();
      const actionsCell = table?.querySelector<HTMLElement>(
        "tbody td.committee-defence-actions-cell",
      );
      const actions = actionsCell?.querySelector<HTMLElement>(
        ".committee-defence-actions",
      );
      const actionsRect = actions?.getBoundingClientRect();
      const cellRect = actionsCell?.getBoundingClientRect();
      const columns = table
        ? [...table.querySelectorAll<HTMLElement>("thead th")].map((header) =>
            Number((header.getBoundingClientRect().width / (tableRect?.width ?? 1)).toFixed(3)),
          )
        : [];
      return {
        docOverflow:
          document.documentElement.scrollWidth -
          document.documentElement.clientWidth,
        tableFits:
          !tableRect || !wrapper
            ? false
            : tableRect.width <= wrapper.getBoundingClientRect().width + 1,
        actionsFit:
          !actionsRect ||
          !cellRect ||
          (actionsRect.left >= cellRect.left - 1 &&
            actionsRect.right <= cellRect.right + 1),
        columns,
      };
    });
    expect(metrics.docOverflow).toBeLessThanOrEqual(1);
    expect(metrics.tableFits).toBe(true);
    expect(metrics.actionsFit).toBe(true);
    expect(metrics.columns).toHaveLength(6);
    expect(metrics.columns[0]).toBeGreaterThanOrEqual(0.17);
    expect(metrics.columns[1]).toBeGreaterThanOrEqual(0.12);
    expect(metrics.columns[2]).toBeGreaterThanOrEqual(0.16);
    expect(metrics.columns[3]).toBeGreaterThanOrEqual(0.15);
    expect(metrics.columns[4]).toBeGreaterThanOrEqual(0.25);
    expect(metrics.columns[5]).toBeGreaterThanOrEqual(0.09);
    await capture(
      page,
      testInfo,
      `committee-defence-overview-${width}`,
    );
  }
});

test("icon controls remain visible at tablet width", async ({
  page,
}, testInfo) => {
  test.skip(
    testInfo.project.name !== "desktop",
    "Checks the 768px tablet layout.",
  );
  await page.setViewportSize({ width: 768, height: 900 });
  await installApi(page, sessionFor("VICEDEAN"), {
    "/api/v1/tfe-overview/committee-defence": committeeDefenceOverview,
  });
  await page.goto("/committee-defence");
  await expect(page.locator(".committee-defence-cards")).toBeVisible();
  const history = page.getByRole("button", {
    name: "Open committee and appointment history for Reliable systems",
  });
  await expect(history).toHaveAttribute("title", "Open history");
  await expect(history.locator('svg[data-icon="history"]')).toBeVisible();
  const thesis = page.getByRole("link", {
    name: "Open thesis for Reliable systems",
  });
  await expect(thesis).toHaveAttribute("title", "Open thesis");
  await expect(thesis.locator('svg[data-icon="thesis"]')).toBeVisible();
  const overflow = await page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );
  expect(overflow).toBeLessThanOrEqual(1);
  await capture(page, testInfo, "committee-defence-overview-768");
});

test("overview keeps long titles inside the table", async ({
  page,
}, testInfo) => {
  test.skip(
    testInfo.project.name !== "desktop",
    "Checks the medium-width table layout.",
  );
  await page.setViewportSize({ width: 1184, height: 900 });
  const longTitle =
    "Un Titol Extremadament Llarg que Ofereix Possibilitats Per Veure Com es Presentat";
  await installApi(page, sessionFor("VICEDEAN"), {
    "/api/v1/tfe-overview/topics": list([
      {
        ...overviewTopics[0],
        title: longTitle,
      },
    ]),
    "/api/v1/tfe-overview/theses": list([
      {
        ...overviewTheses[0],
        title: longTitle,
      },
    ]),
  });
  await page.goto("/overview");
  await expect(
    page.getByRole("button", {
      name: /Open offer details for Un Titol/,
    }),
  ).toBeVisible();

  const measure = (selector: string) =>
    page.evaluate((tableSelector) => {
      const table = document.querySelector<HTMLElement>(tableSelector);
      const cell = table?.querySelector<HTMLElement>(
        "tbody td.overview-title-cell",
      );
      const title = cell?.querySelector<HTMLElement>(".overview-title");
      const nextCell = cell?.nextElementSibling as HTMLElement | null;
      let nextVisible = nextCell;
      while (
        nextVisible &&
        nextVisible.getBoundingClientRect().width === 0
      ) {
        nextVisible = nextVisible.nextElementSibling as HTMLElement | null;
      }
      const wrapper = table?.closest<HTMLElement>(".overview-table-wrap");
      if (!table || !cell || !title || !wrapper) return null;
      const cellRect = cell.getBoundingClientRect();
      const titleRect = title.getBoundingClientRect();
      return {
        docOverflow:
          document.documentElement.scrollWidth -
          document.documentElement.clientWidth,
        tableWidth: table.getBoundingClientRect().width,
        wrapperWidth: wrapper.getBoundingClientRect().width,
        cellWidth: cellRect.width,
        cellRight: cellRect.right,
        nextLeft: nextVisible?.getBoundingClientRect().left ?? cellRect.right,
        titleWidth: titleRect.width,
        titleRight: titleRect.right,
      };
    }, selector);

  const topics = await measure(".overview-table-topics");
  await expectOverviewTableHeadersContained(page, ".overview-table-topics");
  expect(topics).not.toBeNull();
  expect(topics!.docOverflow).toBeLessThanOrEqual(1);
  expect(topics!.tableWidth).toBeLessThanOrEqual(topics!.wrapperWidth + 1);
  expect(topics!.titleWidth).toBeLessThanOrEqual(topics!.cellWidth + 1);
  expect(topics!.titleRight).toBeLessThanOrEqual(topics!.cellRight + 1);
  expect(topics!.cellRight).toBeLessThanOrEqual(topics!.nextLeft + 1);

  await page.getByRole("tab", { name: /Theses/ }).click();
  await expect(
    page.getByRole("link", {
      name: /Open exceptional approval for Un Titol/,
    }),
  ).toBeVisible();
  const theses = await measure(".overview-table-theses");
  await expectOverviewTableHeadersContained(page, ".overview-table-theses");
  expect(theses).not.toBeNull();
  expect(theses!.docOverflow).toBeLessThanOrEqual(1);
  expect(theses!.tableWidth).toBeLessThanOrEqual(theses!.wrapperWidth + 1);
  expect(theses!.titleWidth).toBeLessThanOrEqual(theses!.cellWidth + 1);
  expect(theses!.titleRight).toBeLessThanOrEqual(theses!.cellRight + 1);
  expect(theses!.cellRight).toBeLessThanOrEqual(theses!.nextLeft + 1);

  await capture(page, testInfo, "overview-long-title");
});

test("searchable advisor combobox with large synthetic dataset", async ({
  page,
}, testInfo) => {
  const teacherNames = [
    "Núria Mirabal",
    "Oriol Mir",
    "Laia Miró",
    "Marta Miralles",
    "Jordi Mir",
    "Clara Mir",
    "Pau Miró",
    "Anna Mira",
    "David Miralles",
    "Elena Mir",
    "Roger Miró",
    "Sofia Mira",
    "Albert Miralles",
    "Helena Mir",
    "Víctor Miró",
  ];
  const externalNames = [
    "Mireia Miralles",
    "Jordi Mir",
    "Laura Miró",
    "Xavier Mira",
    "Núria Mir",
    "Pau Miralles",
    "Clara Miró",
    "Sergi Mir",
    "Aina Mira",
    "Marc Miralles",
    "Berta Mir",
    "Ivan Miró",
  ];
  const teachers = Array.from({ length: 180 }, (_, index) => ({
    id: `teacher-syn-${index}`,
    display_name: teacherNames[index] ?? `Teacher ${index + 1}`,
    email: `teacher${index + 1}@example.com`,
    organisation: null,
    degree_ids: [],
  }));
  const externals = Array.from({ length: 1150 }, (_, index) => ({
    id: `external-syn-${index}`,
    display_name: externalNames[index] ?? `External Advisor ${index + 1}`,
    email: `external${index + 1}@example.org`,
    organisation:
      index % 2 === 0
        ? "Fundació Innovació Digital"
        : "Consultoria Tècnica del Vallès",
    degree_ids: [],
  }));

  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/topics": list(),
    "/api/v1/topic-requests": list(),
  });
  await page.route("**/api/v1/topics/advisor-options**", async (route) => {
    const url = new URL(route.request().url());
    const group = url.searchParams.get("group");
    const search = (url.searchParams.get("search") ?? "").toLocaleLowerCase();
    const limit = Number(url.searchParams.get("limit") ?? "10");
    const offset = Number(url.searchParams.get("offset") ?? "0");
    const source = group === "teacher" ? teachers : externals;
    const matches = source.filter((item) =>
      [item.display_name, item.email, item.organisation ?? ""]
        .join(" ")
        .toLocaleLowerCase()
        .includes(search),
    );
    await route.fulfill({
      json: {
        items: matches.slice(offset, offset + limit),
        total: matches.length,
        limit,
        offset,
      },
    });
  });

  await page.goto("/topics");
  const newTopic = page.getByRole("button", { name: "New topic" });
  await expect(newTopic).toBeEnabled();
  await newTopic.click();
  const dialog = page.getByRole("dialog", { name: "Create topic" });
  await expect(dialog).toBeVisible();
  await dialog.getByRole("combobox", { name: /^Co-advisor/ }).click();
  const search = dialog.getByRole("combobox", { name: /^Co-advisor/ });
  await search.fill("mir");
  await expect(dialog.getByText("Internal teachers")).toBeVisible();
  await expect(dialog.getByText("External persons")).toBeVisible();
  await expect(dialog.getByText("10 of 15")).toBeVisible();
  await expect(dialog.getByText("10 of 12")).toBeVisible();
  await expect(
    dialog.getByText("Showing 20 of 27 matches"),
  ).toBeVisible();
  await expect(dialog.locator('.combobox-panel [role="option"]')).toHaveCount(20);
  await capture(page, testInfo, "selection-combobox-large");
  await dialog.getByRole("option", { name: /Mireia Miralles/ }).click();
  await expect(
    dialog.getByRole("combobox", { name: /^Co-advisor/ }),
  ).toContainText("Mireia Miralles");
  await capture(page, testInfo, "selection-combobox-selected");
});

test("topics and the lazy topic drawer", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/topics": list([topic]),
    "/api/v1/topic-requests": list(),
  });
  await page.goto("/topics");
  await expect(page.getByRole("tab", { name: /Offers/ })).toBeVisible();
  await expect(page.getByText("Reliable systems")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Return to draft" }),
  ).toBeVisible();
  await expect(
    page.getByLabel("More actions for Reliable systems"),
  ).toHaveCount(0);
  await capture(page, testInfo, "topics");

  await page.getByRole("button", { name: "New topic" }).click();
  await expect(page.getByRole("dialog", { name: "Create topic" })).toBeVisible();
  const topicRequired = page
    .locator(".drawer .field-requirement.is-required")
    .first();
  await expect(topicRequired).toHaveCSS("text-transform", "lowercase");
  await expect(topicRequired).toHaveCSS("color", "rgb(0, 90, 156)");
  await expect(
    page.locator(".drawer legend .field-requirement.is-required"),
  ).toHaveCount(1);
  await capture(page, testInfo, "topics-create-drawer");
});

test("directory and the lazy create drawer", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("CLERK_ADMIN"), {
    "/api/v1/admin/people": list([directoryPerson]),
    "/api/v1/topic-requests": list(),
  });
  await page.goto("/admin/people");
  await expect(page.getByRole("heading", { name: "People & access" })).toBeVisible();
  await expect(page.getByText("A. Lovelace")).toBeVisible();
  await capture(page, testInfo, "directory");

  await page.getByRole("button", { name: "Add person" }).click();
  const createDialog = page.getByRole("dialog", { name: "Add person" });
  await expect(createDialog).toBeVisible();
  await expect(
    createDialog.locator(".field-requirement.is-required").first(),
  ).toHaveCSS("text-transform", "lowercase");
  await expect(
    createDialog.locator(".field-requirement.is-optional").first(),
  ).toHaveCSS("color", "rgb(100, 112, 120)");
  await capture(page, testInfo, "directory-create-drawer");
});

test("row menu overlays the table without reflowing it", async ({
  page,
}, testInfo) => {
  test.skip(
    testInfo.project.name !== "desktop",
    "Checks the wide-table breakpoint.",
  );
  await page.setViewportSize({ width: 1100, height: 900 });
  await installApi(page, sessionFor("SUPERUSER"), {
    "/api/v1/admin/people": list([directoryAdmin]),
    "/api/v1/topic-requests": list(),
  });
  await page.goto("/admin/people");
  await expect(page.getByText("A. Admin")).toBeVisible();
  await expect(page.getByRole("button", { name: "Edit" })).toHaveCount(0);

  const table = page.locator(".directory-table");
  const before = await table.boundingBox();
  const trigger = page.getByRole("button", {
    name: "More actions for Alex Admin",
  });
  const triggerBefore = await trigger.boundingBox();

  await trigger.click();
  await expect(
    page.getByRole("group", { name: "More actions for Alex Admin" }),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: "Edit" })).toBeVisible();

  const after = await table.boundingBox();
  const triggerAfter = await trigger.boundingBox();
  expect(after?.height).toBe(before?.height);
  expect(triggerAfter?.top).toBe(triggerBefore?.top);
});

test("directory row actions follow the available table width", async ({
  page,
}, testInfo) => {
  test.skip(
    testInfo.project.name !== "desktop",
    "Checks the wide-table action breakpoints.",
  );
  await page.setViewportSize({ width: 1440, height: 900 });
  await installApi(page, sessionFor("SUPERUSER"), {
    "/api/v1/admin/people": list([directoryAdmin, directoryTeacher]),
    "/api/v1/topic-requests": list(),
  });
  await page.goto("/admin/people");

  const adminRow = page.locator("tr", { hasText: "A. Admin" });
  const teacherRow = page.locator("tr", { hasText: "T. Teacher" });

  await expect(adminRow.getByRole("button", { name: "Edit" })).toBeVisible();
  await expect(
    adminRow.getByRole("button", { name: "Temporary password" }),
  ).toBeVisible();
  const adminActionRows = await adminRow
    .locator(".row-actions button")
    .evaluateAll(
      (nodes) =>
        new Set(
          nodes.map((node) => Math.round(node.getBoundingClientRect().top)),
        ).size,
    );
  expect(adminActionRows).toBe(1);

  await expect(teacherRow.getByRole("button", { name: "Edit" })).toHaveCount(
    0,
  );
  const teacherTrigger = teacherRow.getByRole("button", {
    name: "More actions for Tina Teacher",
  });
  await expect(teacherTrigger).toBeVisible();
  await teacherTrigger.click();
  const teacherMenu = page.getByRole("group", {
    name: "More actions for Tina Teacher",
  });
  for (const label of [
    "Edit",
    "Disable sign-in",
    "Disable MFA",
    "Reset MFA",
    "Temporary password",
  ]) {
    await expect(teacherMenu.getByRole("button", { name: label })).toBeVisible();
  }
  await page.keyboard.press("Escape");

  await page.setViewportSize({ width: 1360, height: 900 });
  await expect(adminRow.getByRole("button", { name: "Edit" })).toHaveCount(0);
  await expect(
    adminRow.getByRole("button", { name: "More actions for Alex Admin" }),
  ).toBeVisible();
  await expect
    .poll(() =>
      page.evaluate(
        () =>
          document.documentElement.scrollWidth -
          document.documentElement.clientWidth,
      ),
    )
    .toBeLessThanOrEqual(1);
});

test("theses in progress by visible state", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/tfe-overview/theses": list([
      {
        id: "thesis-1",
        title: "Reliable systems",
        owner_name: "Terry Teacher",
        owner_short_name: "T. Teacher",
        student_name: "Ada Student",
        student_short_name: "A. Student",
        student_email: "student@example.com",
        degree_codes: ["GINF"],
        primary_degree_code: "GINF",
        status: "INSCRIBED",
        visible_state: "SUBMISSION_PENDING",
        progress_visible: true,
        call_kind: "ORDINARY",
        modality: "A",
        your_role: "ADVISOR",
        student_accepted_at: "2026-11-05T09:00:00Z",
        approver_accepted_at: "2026-11-04T09:00:00Z",
        supervisors: [],
        committee: { status: "ACTIVE", member_count: 3 },
        defence: {
          id: "appointment-1",
          state: "CONFIRMED",
          slot_date: "2026-12-21",
          start_time: "09:00:00",
          end_time: "10:00:00",
          room_code: "HV-R1",
          room_name: "HV-R1",
          call_code: "HV-ORD",
          call_name: "Ordinary call",
          confirmed_at: "2026-11-20T10:00:00Z",
        },
        registrar_reference: "HV-INSC-001",
        registrar_confirmed_at: "2026-11-12T10:00:00Z",
        confidentiality_status: null,
        embargo_months: null,
        updated_at: "2026-11-21T10:00:00Z",
      },
      {
        id: "thesis-2",
        title: "Embedded systems",
        owner_name: "Terry Teacher",
        owner_short_name: "T. Teacher",
        student_name: "Cesc Student",
        student_short_name: "C. Student",
        student_email: "cesc@example.com",
        degree_codes: ["GINF"],
        primary_degree_code: "GINF",
        status: "DRAFT",
        visible_state: "STUDENT_AGREEMENT_PENDING",
        progress_visible: true,
        modality: "A",
        your_role: "ADVISOR",
        student_accepted_at: null,
        approver_accepted_at: "2026-11-04T09:00:00Z",
        supervisors: [],
        committee: null,
        defence: null,
        registrar_reference: null,
        registrar_confirmed_at: null,
        confidentiality_status: null,
        embargo_months: null,
        updated_at: "2026-11-05T10:00:00Z",
      },
    ]),
  });
  await page.goto("/theses-in-progress");
  await expect(
    page.getByRole("heading", { name: "Theses by progress" }),
  ).toBeVisible();
  await expect(page.getByText("Reliable systems")).toBeVisible();
  await expect(page.getByText("Submission pending")).toBeVisible();
  await expect(page.getByText("Student agreement pending")).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Open thesis for Reliable systems" }),
  ).toHaveAttribute("href", "/theses/thesis-1");
  await capture(page, testInfo, "theses-in-progress");
});

const workspaceThesis = makeThesis({
  status: "INSCRIBED",
  visible_state: "SUBMISSION_PENDING",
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
const workspaceCalendar = {
  thesis_id: workspaceThesis.id,
  academic_year_id: "year-1",
  academic_year_code: "HV-2026-2027",
  term_id: "term-1",
  term_code: "HV-T1",
  term_name: "Human fixture current term",
  inscription_deadline: "2026-11-26T22:59:00Z",
  timezone: "Europe/Madrid",
  current_call_id: "call-1",
  next_action: "ENROLLED",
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
};

test("my thesis process adapts at 820px width", async ({ page }, testInfo) => {
  test.skip(
    testInfo.project.name !== "desktop",
    "Checks the tablet-width process layout.",
  );
  await page.setViewportSize({ width: 820, height: 1000 });
  await installApi(page, sessionFor("STUDENT"), {
    "/api/v1/topic-requests": list([acceptedRequest]),
    [`/api/v1/theses/${workspaceThesis.id}`]: workspaceThesis,
    "/api/v1/me/term-calendar": workspaceCalendar,
  });
  await page.goto(`/theses/${workspaceThesis.id}/workspace`);
  const processPanel = page.locator("section", { hasText: "Thesis process" });
  await expect(processPanel.locator(".process-mobile")).toBeVisible();
  await expect(processPanel.locator(".process-desktop")).toHaveCount(0);
  const metrics = await processPanel.locator(".process-measure").evaluate((element) => {
    const stages = [...element.querySelectorAll(".process-mobile-stage")];
    const panel = element.closest("section") as HTMLElement;
    return {
      scrollFits: element.scrollWidth <= element.clientWidth + 1,
      stageCount: stages.length,
      lastStageRight: stages.at(-1)?.getBoundingClientRect().right ?? 0,
      panelRight: panel.getBoundingClientRect().right,
    };
  });
  expect(metrics.scrollFits).toBe(true);
  expect(metrics.stageCount).toBe(7);
  expect(metrics.lastStageRight).toBeLessThanOrEqual(metrics.panelRight);
  await capture(page, testInfo, "my-thesis-state-820");
});

test("my thesis state and shared detail panels", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("STUDENT"), {
    "/api/v1/topic-requests": list([acceptedRequest]),
    [`/api/v1/theses/${workspaceThesis.id}`]: workspaceThesis,
    "/api/v1/me/term-calendar": workspaceCalendar,
  });
  await page.goto(`/theses/${workspaceThesis.id}/workspace`);
  await expect(page.getByRole("tab", { name: "State and actions" })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Submit your thesis" }),
  ).toBeVisible();
  const processPanel = page.locator("section", { hasText: "Thesis process" });
  if (testInfo.project.name === "mobile") {
    await expect(
      processPanel.locator(".process-mobile-stage.is-current .process-mobile-rail"),
    ).toHaveCSS("background-color", "rgb(132, 98, 29)");
    await expect(
      processPanel.locator(".process-mobile-stage.is-done .process-mobile-rail").first(),
    ).toHaveCSS("background-color", "rgb(46, 107, 79)");
    await expect(
      page.locator("section.my-thesis-next-action .panel-heading"),
    ).toHaveCSS("flex-direction", "column");
  }
  await capture(page, testInfo, "my-thesis-state");

  await page.getByRole("tab", { name: "Detail" }).click();
  await expect(
    page.getByRole("heading", { name: workspaceThesis.title }),
  ).toBeVisible();
  const approvalStamp = page.locator(".stamp-list li", {
    hasText: "Approval for defence",
  });
  await expect(approvalStamp).toHaveCount(1);
  await expect(approvalStamp).toContainText("Not reached");
  const facts = page.locator(".thesis-facts");
  await expect(facts).toContainText("Ordinary enrolment · HV-ORD");
  await expect(facts).toContainText(
    "HV-T1 · Human fixture current term · 2026-2027",
  );
  await expect(facts).toContainText("Confirmed 21 Nov 2026, 11:00");
  await expect(facts).toContainText("Thesis status");
  await expect(facts.getByText("Enrolled", { exact: true })).toBeVisible();
  await capture(page, testInfo, "my-thesis-detail");
});

test("my thesis additional-call history", async ({ page }, testInfo) => {
  const ordinaryAttempt = {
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
  };
  const additionalAttempt = {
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
  };
  const additionalThesis = makeThesis({
    status: "INSCRIBED",
    visible_state: "SUBMISSION_PENDING",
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
      attempt_id: "attempt-add",
      source: "ADDITIONAL",
      enrolment_confirmed_at: "2026-12-02T10:00:00Z",
      call_code: "HV-ADD",
      call_name: "Human fixture additional call",
      call_kind: "ADDITIONAL" as const,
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
      id: "appointment-add",
      state: "CONFIRMED",
      slot_date: "2027-01-21",
      start_time: "09:00:00",
      end_time: "10:00:00",
      room_code: "HV-R1",
      room_name: "Human fixture room 1",
      call_code: "HV-ADD",
      call_name: "Human fixture additional call",
      confirmed_at: "2026-12-15T10:00:00Z",
    },
    attempts: [ordinaryAttempt, additionalAttempt],
  });
  await installApi(page, sessionFor("STUDENT"), {
    "/api/v1/topic-requests": list([acceptedRequest]),
    [`/api/v1/theses/${additionalThesis.id}`]: additionalThesis,
    "/api/v1/me/term-calendar": {
      thesis_id: additionalThesis.id,
      academic_year_id: "year-1",
      academic_year_code: "HV-2026-2027",
      term_id: "term-1",
      term_code: "HV-T1",
      term_name: "Human fixture current term",
      inscription_deadline: "2026-11-26T22:59:00Z",
      timezone: "Europe/Madrid",
      current_call_id: "call-add",
      next_action: "ENROLLED",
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
          is_current: false,
        },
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
    },
  });
  await page.goto(`/theses/${additionalThesis.id}/workspace`);
  const processPanel = page.locator("section", { hasText: "Thesis process" });
  if (testInfo.project.name === "mobile") {
    await expect(processPanel.locator(".process-mobile.has-fork")).toBeVisible();
    await expect(
      processPanel.locator(".process-mobile-branches"),
    ).toBeVisible();
    await expect(
      processPanel.locator(".process-mobile-rail"),
    ).toHaveCount(11);
  } else {
    await expect(processPanel.locator(".process-track-main")).toBeVisible();
    await expect(
      processPanel.locator(".process-track-additional"),
    ).toBeVisible();
  }
  await expect(
    processPanel.getByText("Additional call", { exact: true }),
  ).toBeVisible();
  await expect(
    processPanel.getByText("Not approved for defence", { exact: true }),
  ).toBeVisible();
  await expect(processPanel.getByText("Deadline 06/12/2026")).toBeVisible();
  await expect(processPanel.getByText("10/01/2027")).toBeVisible();
  await expect(processPanel.getByText("21/01/2027")).toBeVisible();
  await expect(page.getByText("Additional call · HV-ADD")).toHaveCount(1);
  await capture(page, testInfo, "my-thesis-additional-call-state");

  await page.getByRole("tab", { name: "Detail" }).click();
  await expect(page.getByText("Additional defence appointment")).toBeVisible();
  const approvalStamps = page.locator(".stamp-list li", {
    hasText: "Approval for defence",
  });
  await expect(approvalStamps).toHaveCount(2);
  await expect(approvalStamps.nth(0)).toContainText("Not reached");
  await expect(approvalStamps.nth(1)).toContainText("Not reached");
  const facts = page.locator(".thesis-facts");
  await expect(facts).toContainText("Additional enrolment · HV-ADD");
  await expect(facts).toContainText(
    "HV-T1 · Human fixture current term · 2026-2027",
  );
  await expect(facts).toContainText("Confirmed 2 Dec 2026, 11:00");
  await expect(facts).toContainText("Thesis status");
  await expect(facts.getByText("Enrolled", { exact: true })).toBeVisible();
  await capture(page, testInfo, "my-thesis-additional-call-detail");
});

test("thesis approval for defence stamps", async ({ page }, testInfo) => {
  const agreement = {
    id: "agreement-1",
    student_accepted_at: "2026-11-05T09:00:00Z",
    approver_accepted_at: "2026-11-04T09:00:00Z",
    student_accepted_by_user_id: "user-student",
    approver_accepted_by_user_id: "user-teacher",
    student_accepted_thesis_version: 1,
    approver_accepted_thesis_version: 1,
    version: 2,
  };
  const committee = {
    id: "committee-1",
    status: "ACTIVE" as const,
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
        display_name: "First Vocal Teacher",
        role: "FIRST_VOCAL",
      },
      {
        member_id: "member-second",
        teacher_id: "teacher-second",
        display_name: "Second Vocal Teacher",
        role: "SECOND_VOCAL",
      },
    ],
  };
  const ordinaryAppointment = {
    id: "appointment-normal",
    state: "CONFIRMED" as const,
    slot_date: "2026-12-21",
    start_time: "09:00:00",
    end_time: "10:00:00",
    room_code: "HV-R1",
    room_name: "Room 1",
    call_code: "HV-ORD",
    call_name: "Ordinary call",
    confirmed_at: "2026-12-15T10:00:00Z",
    cancelled_at: null,
    cancel_reason: null,
    superseded_by_id: null,
  };
  const ordinaryApprovedAttempt = {
    id: "attempt-normal",
    term_enrolment_id: "term-enrolment-normal",
    call_id: "call-1",
    call_code: "HV-ORD",
    call_name: "Ordinary call",
    call_kind: "ORDINARY" as const,
    status: "APPROVED_FOR_DEFENCE" as const,
    enrolment_source: "ORDINARY" as const,
    enrolment_confirmed_at: "2026-11-21T10:00:00Z",
    additional_call_eligible_at: null,
    cancellation_reason: null,
    submitted_at: "2026-12-01T10:00:00Z",
    approved_at: "2026-12-02T10:10:00Z",
    appointments: [ordinaryAppointment],
  };
  const normalThesis = makeThesis({
    id: "thesis-approval-normal",
    status: "INSCRIBED",
    visible_state: "APPROVED_FOR_DEFENCE",
    registrar_confirmed_at: "2026-11-12T10:00:00Z",
    registrar_reference: "HV-INSC-001",
    agreement,
    committee,
    enrolment: {
      attempt_id: "attempt-normal",
      source: "ORDINARY",
      enrolment_confirmed_at: "2026-11-21T10:00:00Z",
      call_code: "HV-ORD",
      call_name: "Ordinary call",
      call_kind: "ORDINARY" as const,
      term_code: "HV-T1",
      term_name: "Human fixture current term",
      academic_year_code: "2026-2027",
    },
    defence: {
      id: "appointment-normal",
      state: "CONFIRMED",
      slot_date: "2026-12-21",
      start_time: "09:00:00",
      end_time: "10:00:00",
      room_code: "HV-R1",
      room_name: "Room 1",
      call_code: "HV-ORD",
      call_name: "Ordinary call",
      confirmed_at: "2026-12-15T10:00:00Z",
    },
    attempts: [ordinaryApprovedAttempt],
  });
  const exceptionalThesis = makeThesis({
    ...normalThesis,
    id: "thesis-approval-exceptional",
    enrolment: {
      ...normalThesis.enrolment!,
      attempt_id: "attempt-exceptional",
    },
    defence: {
      ...normalThesis.defence!,
      id: "appointment-exceptional",
    },
    attempts: [
      {
        ...ordinaryApprovedAttempt,
        id: "attempt-exceptional",
        term_enrolment_id: "term-enrolment-exceptional",
        expired_at: "2026-12-06T22:59:00Z",
        expiry_reason: "SUBMISSION_DEADLINE_PASSED",
        approved_at: "2026-12-08T10:10:00Z",
        appointments: [
          { ...ordinaryAppointment, id: "appointment-exceptional" },
        ],
      },
    ],
  });
  const additionalAppointment = {
    ...ordinaryAppointment,
    id: "appointment-additional",
    slot_date: "2027-01-21",
    call_code: "HV-ADD",
    call_name: "Additional call",
    confirmed_at: "2027-01-15T10:00:00Z",
  };
  const additionalThesis = makeThesis({
    ...normalThesis,
    id: "thesis-approval-additional",
    enrolment: {
      attempt_id: "attempt-additional",
      source: "ADDITIONAL",
      enrolment_confirmed_at: "2026-12-02T10:00:00Z",
      call_code: "HV-ADD",
      call_name: "Additional call",
      call_kind: "ADDITIONAL" as const,
      term_code: "HV-T1",
      term_name: "Human fixture current term",
      academic_year_code: "2026-2027",
    },
    defence: {
      id: "appointment-additional",
      state: "CONFIRMED",
      slot_date: "2027-01-21",
      start_time: "09:00:00",
      end_time: "10:00:00",
      room_code: "HV-R1",
      room_name: "Room 1",
      call_code: "HV-ADD",
      call_name: "Additional call",
      confirmed_at: "2027-01-15T10:00:00Z",
    },
    attempts: [
      {
        ...ordinaryApprovedAttempt,
        id: "attempt-ordinary",
        term_enrolment_id: "term-enrolment-ordinary",
        status: "EXPIRED",
        submitted_at: null,
        approved_at: null,
        additional_call_eligible_at: "2026-12-06T22:59:00Z",
        appointments: [],
      },
      {
        ...ordinaryApprovedAttempt,
        id: "attempt-additional",
        term_enrolment_id: "term-enrolment-additional",
        call_id: "call-add",
        call_code: "HV-ADD",
        call_name: "Additional call",
        call_kind: "ADDITIONAL",
        enrolment_source: "ADDITIONAL",
        enrolment_confirmed_at: "2026-12-02T10:00:00Z",
        submitted_at: "2027-01-10T10:00:00Z",
        approved_at: "2027-01-12T10:10:00Z",
        appointments: [additionalAppointment],
      },
    ],
  });
  await installApi(page, sessionFor("TEACHER"), {
    [`/api/v1/theses/${normalThesis.id}`]: normalThesis,
    [`/api/v1/theses/${exceptionalThesis.id}`]: exceptionalThesis,
    [`/api/v1/theses/${additionalThesis.id}`]: additionalThesis,
  });

  const approvalStamps = page.locator(".stamp-list li", {
    hasText: "Approval for defence",
  });

  await page.goto(`/theses/${normalThesis.id}`);
  await expect(approvalStamps).toHaveCount(1);
  await expect(approvalStamps.first()).toContainText(
    "The submission for call HV-ORD was approved for defence.",
  );
  await expect(approvalStamps.first()).toContainText("2 Dec 2026, 11:10");
  await expect(
    page.getByText("Advisor or tutor acceptance", { exact: true }),
  ).toBeVisible();
  await capture(page, testInfo, "thesis-approval-normal");

  await page.goto(`/theses/${exceptionalThesis.id}`);
  await expect(approvalStamps).toHaveCount(1);
  await expect(approvalStamps.first()).toContainText(
    "The submission for call HV-ORD was approved for defence.",
  );
  await expect(approvalStamps.first()).toContainText("8 Dec 2026, 11:10");
  await expect(approvalStamps.first()).not.toContainText("Not reached");
  await capture(page, testInfo, "thesis-approval-exceptional");

  await page.goto(`/theses/${additionalThesis.id}`);
  await expect(approvalStamps).toHaveCount(2);
  await expect(approvalStamps.nth(0)).toContainText("Not reached");
  await expect(approvalStamps.nth(1)).toContainText(
    "The submission for call HV-ADD was approved for defence.",
  );
  await expect(approvalStamps.nth(1)).toContainText("12 Jan 2027, 11:10");
  await capture(page, testInfo, "thesis-approval-additional");
});

test("confidentiality queue", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN"), {
    "/api/v1/confidentiality-requests": list([confidentiality]),
    "/api/v1/topic-requests": list(),
  });
  await page.goto("/confidentiality");
  await expect(page.getByText("Industrial systems")).toBeVisible();
  await capture(page, testInfo, "confidentiality");
});

test("registrar queue", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("CLERK_PLAIN"), {
    "/api/v1/registrar/tasks": list([registrarTask]),
    "/api/v1/topic-requests": list(),
  });
  await page.goto("/registrar");
  await expect(page.getByText("Reliable systems").first()).toBeVisible();
  await capture(page, testInfo, "registrar");
});

test("registrar CSV imports", async ({ page }, testInfo) => {
  const importTemplate = {
    id: "eligibility-v1",
    filename: "tfemngr-eligibility-v1.csv",
    permission: "ELIGIBILITY_IMPORT",
    columns: [
      "template_version",
      "external_reference",
      "student_registrar_user_id",
    ],
  };
  const importBatch = {
    id: "batch-1",
    template_id: "eligibility-v1",
    status: "VALIDATED",
    file_name: "eligibility.csv",
    checksum: "0123456789abcdef0123456789abcdef",
    file_size: 2048,
    row_count: 3,
    valid_count: 2,
    invalid_count: 1,
    applied_count: 0,
    uploaded_by_user_id: "user-clerkadmin",
    task_id: null,
    error_code: null,
    error_message: null,
    created_at: "2026-11-25T09:00:00Z",
    updated_at: "2026-11-25T09:00:00Z",
    applied_at: null,
  };
  const importDetail = {
    ...importBatch,
    rows: [
      {
        id: "row-1",
        batch_id: "batch-1",
        row_number: 1,
        external_reference: "HV-EL-1",
        status: "VALID",
        error_code: null,
        error_field: null,
        error_message: null,
        thesis_id: "thesis-1",
        student_id: "student-1",
        teacher_id: null,
        person_id: null,
        term_id: "term-1",
        call_id: "call-1",
        event_id: null,
        created_at: "2026-11-25T09:00:00Z",
        updated_at: "2026-11-25T09:00:00Z",
      },
      {
        id: "row-2",
        batch_id: "batch-1",
        row_number: 2,
        external_reference: "HV-UNKNOWN",
        status: "INVALID",
        error_code: "ROW_UNKNOWN_REFERENCE",
        error_field: "student_registrar_user_id",
        error_message: "The student does not exist.",
        thesis_id: null,
        student_id: null,
        teacher_id: null,
        person_id: null,
        term_id: null,
        call_id: null,
        event_id: null,
        created_at: "2026-11-25T09:00:00Z",
        updated_at: "2026-11-25T09:00:00Z",
      },
    ],
  };
  await installApi(page, sessionFor("CLERK_ADMIN"), {
    "/api/v1/registrar/import-templates": list([importTemplate]),
    "/api/v1/registrar/imports": list([importBatch]),
    "/api/v1/registrar/imports/batch-1": importDetail,
  });
  await page.goto("/registrar/imports");
  await expect(
    page.getByRole("heading", { level: 1, name: "CSV imports" }),
  ).toBeVisible();
  await expect(page.getByText("eligibility.csv", { exact: true })).toBeVisible();
  await capture(page, testInfo, "registrar-imports");
  await page.getByRole("button", { name: "Review" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Dry-run outcomes" }),
  ).toBeVisible();
  await expect(page.getByText(/ROW_UNKNOWN_REFERENCE/)).toBeVisible();
  await capture(page, testInfo, "registrar-imports-batch");
});

test("committee console", async ({ page }, testInfo) => {
  const runSummary = {
    id: "run-1",
    call_id: "call-1",
    term_id: "term-1",
    scope: "CALL",
    trigger: "MAIN",
    status: "COMPLETED",
    policy_version: "committee-policy-v1",
    target_count: 1,
    assigned_count: 1,
    reused_count: 0,
    diagnostic_count: 0,
    requested_by_user_id: null,
    started_at: "2026-11-25T09:00:00Z",
    completed_at: "2026-11-25T09:00:02Z",
    version: 1,
    created_at: "2026-11-25T09:00:00Z",
    updated_at: "2026-11-25T09:00:02Z",
  };
  const committeeSummary = {
    id: "committee-1",
    run_id: "run-1",
    attempt_id: "attempt-1",
    thesis_id: "thesis-1",
    thesis_title: "Reliable systems",
    student_id: "student-1",
    student_name: "Ada Student",
    term_id: "term-1",
    call_id: "call-1",
    status: "ACTIVE",
    policy_version: "committee-policy-v1",
    reused_from_committee_id: null,
    superseded_by_id: null,
    member_count: 3,
    members: [
      {
        id: "member-1",
        teacher_id: "teacher-1",
        display_name: "Tina Teacher",
        role: "PRESIDENT",
      },
      {
        id: "member-2",
        teacher_id: "teacher-2",
        display_name: "Terry Teacher",
        role: "FIRST_VOCAL",
      },
      {
        id: "member-3",
        teacher_id: "teacher-3",
        display_name: "Tara Teacher",
        role: "SECOND_VOCAL",
      },
    ],
    version: 1,
    created_at: "2026-11-25T09:00:02Z",
    updated_at: "2026-11-25T09:00:02Z",
  };
  const committeeDetail = {
    ...committeeSummary,
    members: committeeSummary.members.map((member) => ({
      ...member,
      committee_id: "committee-1",
      full_time_snapshot: true,
      area_ids: ["area-1"],
      degree_ids: ["degree-1"],
      service_count: 1,
      weighted_load: "0.500000",
      rule_trace: { full_time: true, degree: true, main_area: true },
      version: 1,
      created_at: "2026-11-25T09:00:02Z",
      updated_at: "2026-11-25T09:00:02Z",
    })),
  };
  const runDetail = {
    ...runSummary,
    parameters: {},
    diagnostics: [],
    committees: [committeeDetail],
    scope_limited: false,
  };
  const committeeCalls = {
    items: [
      {
        id: "call-1",
        code: "T1-ORD",
        name: "Ordinary call",
        term_id: "term-1",
        status: "ACTIVE",
      },
    ],
    total: 1,
    limit: 25,
    offset: 0,
  };
  await installApi(page, sessionFor("CLERK_ADMIN"), {
    "/api/v1/committee-calls": committeeCalls,
    "/api/v1/committee-console": {
      calls: committeeCalls,
      default_call_id: "call-1",
      runs: list([runSummary]),
      committees: list([committeeSummary]),
    },
    "/api/v1/defence-calls/call-1/committee-runs": list([runSummary]),
    "/api/v1/defence-calls/call-1/committees": list([committeeSummary]),
    "/api/v1/committee-runs/run-1": runDetail,
    "/api/v1/committees/committee-1": committeeDetail,
  });
  await page.goto("/committees");
  await expect(
    page.getByRole("heading", { level: 1, name: "Committees" }),
  ).toBeVisible();
  await expect(page.getByText("Reliable systems").first()).toBeVisible();
  await capture(page, testInfo, "committees");

  await page.getByRole("button", { name: "Review" }).nth(0).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByText("This run has no diagnostics.")).toBeVisible();
  await capture(page, testInfo, "committees-run");
  await page.getByRole("button", { name: "Close" }).first().click();

  await page.getByRole("button", { name: "Review" }).nth(1).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByText("Rule trace").first()).toBeVisible();
  await capture(page, testInfo, "committees-detail");
});

test("public login", async ({ page }, testInfo) => {
  await installApi(page, null);
  await page.goto("/login");
  await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
  await capture(page, testInfo, "login");
});

const p27Call = {
  id: "call-1",
  term_id: "term-1",
  code: "T1-ORD",
  name: "Ordinary call",
  kind: "ORDINARY",
  submission_deadline: "2026-11-15T23:59:00Z",
  enrolment_opens_at: "2026-09-01T08:00:00Z",
  enrolment_closes_at: "2026-11-15T23:59:00Z",
  defence_starts_on: "2026-12-01",
  defence_ends_on: "2026-12-18",
  consecutive_service_limit: null,
  max_simultaneous_defences: null,
  solver_time_limit_seconds: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2026-11-17",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-01T09:00:00Z",
  updated_at: "2026-10-01T09:00:00Z",
};

const p27Run = {
  id: "run-1",
  call_id: "call-1",
  term_id: "term-1",
  scope: "CALL",
  trigger: "MAIN",
  status: "COMPLETED",
  solver_status: "FEASIBLE",
  policy_version: "scheduling-policy-v1",
  target_count: 1,
  assigned_count: 1,
  created_count: 1,
  changed_count: 0,
  diagnostic_count: 0,
  requested_by_user_id: "user-admin",
  error_code: null,
  error_message: null,
  started_at: "2026-10-02T09:00:00Z",
  completed_at: "2026-10-02T09:01:00Z",
  version: 1,
  created_at: "2026-10-02T09:00:00Z",
  updated_at: "2026-10-02T09:01:00Z",
};

const p27Appointment = {
  id: "appt-1",
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  student_id: "student-1",
  student_name: "Ada Student",
  committee_id: "committee-1",
  call_id: "call-1",
  slot_id: "slot-1",
  slot_date: "2026-12-02",
  start_time: "09:00:00",
  end_time: "10:00:00",
  room_id: "room-1",
  room_code: "AULA-1",
  room_name: "Aula 1",
  state: "PROVISIONAL",
  source: "SCHEDULING_RUN",
  pinned: false,
  run_id: "run-1",
  confirmed_by_user_id: null,
  confirmed_at: null,
  cancelled_by_user_id: null,
  cancelled_at: null,
  cancel_reason: null,
  superseded_by_id: null,
  version: 1,
  created_at: "2026-10-02T09:00:00Z",
  updated_at: "2026-10-02T09:00:00Z",
};

const p27MyCommittee = {
  committee_id: "committee-1",
  call_id: "call-1",
  term_id: "term-1",
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  modality: "A",
  student_id: "student-1",
  student_name: "A. Student",
  student_full_name: "Ada Student",
  call_name: "Ordinary call",
  role: "PRESIDENT",
  member_id: "member-1",
  committee_status: "ACTIVE",
  member_count: 3,
  other_members: [
    {
      teacher_id: "teacher-2",
      role: "FIRST_VOCAL",
      short_name: "M. Puig",
      full_name: "Marta Puig",
    },
    {
      teacher_id: "teacher-3",
      role: "SECOND_VOCAL",
      short_name: "J. Serra",
      full_name: "Jordi Serra",
    },
  ],
  is_past: false,
  appointment: {
    id: "appt-1",
    state: "CONFIRMED",
    slot_id: "slot-1",
    slot_date: "2026-12-02",
    start_time: "09:00:00",
    end_time: "10:00:00",
    room_id: "room-1",
    room_code: "AULA-1",
    room_name: "Aula 1",
  },
  issue: null,
  replacement: null,
  issue_cutoff_weeks: 2,
  issue_cutoff_date: "2026-11-17",
  issue_window_open: true,
  version: 1,
  created_at: "2026-10-01T09:00:00Z",
  updated_at: "2026-10-01T09:00:00Z",
};

test("scheduling runs and appointments", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("CLERK_ADMIN"), {
    "/api/v1/defence-calls": list([p27Call]),
    "/api/v1/rooms": list([slotsRoom]),
    "/api/v1/scheduling-console": {
      calls: list([p27Call]),
      rooms: list([slotsRoom]),
      default_call_id: "call-1",
      runs: list([p27Run]),
      appointments: list([p27Appointment]),
    },
    "/api/v1/defence-calls/call-1/scheduling-runs": list([p27Run]),
    "/api/v1/scheduling-runs/run-1": {
      ...p27Run,
      parameters: {},
      diagnostics: [],
      appointments: [p27Appointment],
    },
    "/api/v1/defence-calls/call-1/appointments": list([p27Appointment]),
    "/api/v1/defence-appointments/appt-1/target-slots": list([
      {
        id: "slot-2",
        call_id: "call-1",
        slot_date: "2026-12-03",
        start_time: "10:00:00",
        end_time: "11:00:00",
      },
      {
        id: "slot-3",
        call_id: "call-1",
        slot_date: "2026-12-03",
        start_time: "11:00:00",
        end_time: "12:00:00",
      },
      {
        id: "slot-4",
        call_id: "call-1",
        slot_date: "2026-12-04",
        start_time: "09:00:00",
        end_time: "10:00:00",
      },
    ]),
  });
  await page.goto("/scheduling");
  await expect(
    page.getByRole("heading", { name: "Scheduling runs and appointments" }),
  ).toBeVisible();
  await expect(page.getByText("Reliable systems")).toBeVisible();
  await capture(page, testInfo, "scheduling");

  const reviewRun = page.getByRole("button", { name: "Review plan" });
  await reviewRun.click();
  await expect(page.getByText("Plan diagnostics")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Confirm plan" }),
  ).toBeVisible();
  await expect(
    page.getByText(
      "Review the provisional appointments and diagnostics before confirming this plan.",
    ),
  ).toBeVisible();
  await capture(page, testInfo, "scheduling-run-detail");

  await page.getByRole("button", { name: "Close run details" }).click();
  await expect(page.getByText("Plan diagnostics")).not.toBeVisible();
  await expect(reviewRun).toBeFocused();

  await page.getByRole("button", { name: "Move" }).click();
  const moveDialog = page.getByRole("dialog");
  await moveDialog
    .getByRole("combobox", { name: /Candidate target slots/ })
    .click();
  await expect(
    moveDialog.getByRole("option", { name: /10:00 – 11:00/ }),
  ).toBeVisible();
  await expect(moveDialog.getByText(/3 Dec 2026/).first()).toBeVisible();
  await capture(page, testInfo, "scheduling-slot-picker");
  await moveDialog
    .getByRole("option", { name: /10:00 – 11:00/ })
    .click();
  await expect(
    moveDialog.getByRole("combobox", { name: /Candidate target slots/ }),
  ).toContainText("10:00 – 11:00");
  await moveDialog.getByRole("button", { name: "Cancel" }).click();
});

test("teacher Agenda page and past marker", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/me/defence-agenda": list([
      {
        id: "appt-1",
        attempt_id: "attempt-1",
        thesis_id: "thesis-1",
        thesis_title: "Reliable systems",
        student_name: "A. Student",
        call_id: "call-1",
        call_name: "Ordinary call",
        slot_id: "slot-1",
        slot_date: "2027-01-12",
        start_time: "09:00:00",
        end_time: "10:00:00",
        room_id: "room-1",
        room_code: "AULA-1",
        room_name: "Aula 1",
        committee_id: "committee-1",
        state: "CONFIRMED",
        version: 1,
        role_kind: "COMMITTEE",
        role: "PRESIDENT",
        is_past: false,
      },
      {
        id: "appt-2",
        attempt_id: "attempt-2",
        thesis_id: "thesis-2",
        thesis_title: "Secure telemetry for embedded devices",
        student_name: "M. Puig",
        call_id: "call-1",
        call_name: "Ordinary call",
        slot_id: "slot-2",
        slot_date: "2027-01-13",
        start_time: "10:30:00",
        end_time: "11:30:00",
        room_id: "room-2",
        room_code: "AULA-2",
        room_name: "Aula 2",
        committee_id: "committee-2",
        state: "CONFIRMED",
        version: 1,
        role_kind: "SUPERVISION",
        role: "ADVISOR",
        is_past: false,
      },
      {
        id: "appt-3",
        attempt_id: "attempt-3",
        thesis_id: "thesis-3",
        thesis_title: "Energy-aware scheduling for edge nodes",
        student_name: "J. Soler",
        call_id: "call-1",
        call_name: "Ordinary call",
        slot_id: "slot-3",
        slot_date: "2026-12-18",
        start_time: "11:00:00",
        end_time: "12:00:00",
        room_id: "room-3",
        room_code: "AULA-3",
        room_name: "Aula 3",
        committee_id: "committee-3",
        state: "CONFIRMED",
        version: 1,
        role_kind: "COMMITTEE",
        role: "SECOND_VOCAL",
        is_past: true,
      },
    ]),
    "/api/v1/me/committees": list([p27MyCommittee]),
    "/api/v1/me/teacher-availability-exclusions": list(),
  });
  await page.goto("/my-defence");
  await expect(
    page.getByRole("heading", { level: 1, name: "Agenda" }),
  ).toBeVisible();
  await expect(page.getByRole("tab", { name: "Agenda" })).toHaveAttribute(
    "aria-selected",
    "true",
  );
  await expect(
    page.getByRole("button", { name: "Download calendar (.ics)" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: /Past appointments · last 30 days/ }),
  ).toBeVisible();
  await expect(page.locator(".my-defence-agenda-table tr.is-past")).toHaveCount(1);
  await expect(
    page.locator(".my-defence-agenda-table tr.is-past .agenda-past-badge"),
  ).toHaveText("Past");
  await expect(page.locator(".my-defence-agenda-table a")).toHaveCount(0);
  await capture(page, testInfo, "my-defence-agenda");
  await page.getByRole("tab", { name: /Committee participation/ }).click();
  await expect(
    page.getByRole("heading", { name: "Active committee memberships" }),
  ).toBeVisible();
});

test("committee participation and availability exclusions", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/me/committees": list([
      p27MyCommittee,
      {
        ...p27MyCommittee,
        committee_id: "committee-2",
        thesis_id: "thesis-2",
        thesis_title:
          "A very long thesis title that must truncate inside the committee participation table",
        role: "FIRST_VOCAL",
        member_id: "member-2",
        issue_window_open: false,
      },
    ]),
    "/api/v1/me/teacher-availability-exclusions": list([
      {
        id: "availability-1",
        term_code: "T1",
        defence_call_code: null,
        reason_category: "LEAVE",
        capacity_factor: "0.00",
        private_note: "Medical leave.",
      },
      {
        id: "availability-2",
        term_code: "T1",
        defence_call_code: "HV",
        reason_category: "REDUCED_LOAD",
        capacity_factor: "0.50",
        private_note: null,
      },
    ]),
  });
  await page.goto("/my-defence?tab=committee");
  await expect(
    page.getByRole("heading", { name: "Active committee memberships" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Approved availability exclusions" }),
  ).toBeVisible();
  const availabilityLine = page
    .getByRole("heading", { name: "Approved availability exclusions" })
    .locator("xpath=ancestor::div[contains(@class, 'title-with-count')]");
  await expect(availabilityLine.locator(".count-chip")).toHaveText("2");
  await expect(page.getByText("Reliable systems")).toBeVisible();
  const committeeTable = page.locator(".my-defence-committees-table");
  if (testInfo.project.name === "desktop") {
    await expect(
      committeeTable.getByRole("columnheader", { name: "Committee" }),
    ).toHaveCount(1);
  }
  await expect(committeeTable.locator('td[data-label="Committee"]')).toHaveCount(
    2,
  );
  await expect(committeeTable.getByText("Appointed")).toHaveCount(2);
  await expect(committeeTable.getByTitle("Marta Puig")).toHaveCount(2);
  await expect(committeeTable.getByTitle("Jordi Serra")).toHaveCount(2);
  await expect(committeeTable.getByText("3 members")).toHaveCount(0);
  await expect(
    committeeTable.locator('.overview-title[title="Reliable systems"]'),
  ).toBeVisible();
  await expect(
    committeeTable.locator(
      '.overview-title[title="A very long thesis title that must truncate inside the committee participation table"]',
    ),
  ).toBeVisible();
  await expect(
    committeeTable.locator('td[data-label="Student"] .overview-cell-text').first(),
  ).toHaveCSS("font-weight", "400");
  await expect(
    committeeTable.getByRole("link", { name: "Open dossier for Reliable systems" }),
  ).toHaveClass("icon-action");
  await expect(page.getByText("Closes 17 Nov 2026")).toBeVisible();
  await expect(page.getByText("Medical leave.")).toBeVisible();
  await capture(page, testInfo, "committee-service");
});

test("committee participation without availability exclusions", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/me/committees": list([p27MyCommittee]),
    "/api/v1/me/teacher-availability-exclusions": list(),
  });
  await page.goto("/my-defence?tab=committee");
  await expect(
    page.getByRole("heading", { name: "Active committee memberships" }),
  ).toBeVisible();
  await expect(page.getByText("Reliable systems")).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Approved availability exclusions" }),
  ).toHaveCount(0);
  await expect(page.getByText("Availability")).toHaveCount(0);
  await expect(page.getByText("No current approved exclusions.")).toHaveCount(0);
  await capture(page, testInfo, "committee-service-no-availability");
});

test("committee issue queue", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN"), {
    "/api/v1/committee-issues": list([
      {
        id: "issue-1",
        committee_id: "committee-1",
        thesis_id: "thesis-1",
        thesis_title: "Reliable systems",
        call_name: "Ordinary call",
        committee_member_id: "member-1",
        teacher_id: "teacher-1",
        teacher_name: "Tina Teacher",
        member_role: "PRESIDENT",
        reason: "I cannot continue serving.",
        status: "OPEN",
        decided_by_user_id: null,
        decided_at: null,
        decision_reason: null,
        replacement_id: null,
        replacement_status: null,
        replacement_mode: null,
        version: 1,
        created_at: "2026-10-05T09:00:00Z",
        updated_at: "2026-10-05T09:00:00Z",
      },
    ]),
  });
  await page.goto("/committee-review");
  await expect(page.getByText("Tina Teacher")).toBeVisible();
  await expect(page.getByRole("button", { name: "Accept" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Dismiss" })).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Open thesis for Reliable systems" }),
  ).toBeVisible();
  await capture(page, testInfo, "committee-review");
});

test("clerk replacement queue", async ({ page }, testInfo) => {
  const replacement = {
    id: "replacement-1",
    issue_id: "issue-1",
    old_committee_id: "committee-1",
    thesis_id: "thesis-1",
    thesis_title: "Reliable systems",
    call_name: "Ordinary call",
    replaced_teacher_name: "Tina Teacher",
    replaced_member_role: "PRESIDENT",
    new_committee_id: null,
    old_appointment_id: null,
    new_appointment_id: null,
    run_id: null,
    mode: "PRE_SCHEDULING",
    scope: "SINGLE_MEMBER",
    replaced_committee_member_id: "member-1",
    requested_teacher_id: null,
    requested_teacher_name: null,
    status: "PENDING",
    reason: "The president cannot continue.",
    decision_reason: null,
    requested_by_user_id: "user-vicedean",
    completed_by_user_id: null,
    completed_at: null,
    diagnostic_count: 1,
    version: 1,
    created_at: "2026-10-06T09:00:00Z",
    updated_at: "2026-10-06T09:00:00Z",
  };
  const detail = {
    ...replacement,
    issue: {
      id: "issue-1",
      committee_id: "committee-1",
      committee_member_id: "member-1",
      teacher_id: "teacher-1",
      created_by_user_id: "user-teacher",
      decided_by_user_id: "user-vicedean",
      decided_at: "2026-10-05T10:00:00Z",
      decision_reason: null,
      reason: "I cannot continue serving.",
      status: "REPLACEMENT_PENDING",
      version: 2,
      created_at: "2026-10-05T09:00:00Z",
      updated_at: "2026-10-05T10:00:00Z",
    },
    revalidation: {},
    diagnostics: [
      {
        code: "COMMITTEE_REPLACEMENT_INFEASIBLE",
        attempt_id: null,
        thesis_id: "thesis-1",
        message: "No eligible teacher can replace this committee member.",
        blocking_rules: ["NO_ELIGIBLE_REPLACEMENT"],
      },
    ],
    old_committee: null,
    new_committee: null,
  };
  const orderableThesis = {
    id: "thesis-order-1",
    title: "Secure telemetry",
    owner_name: "Terry Teacher",
    owner_short_name: "T. Teacher",
    student_name: "Ada Student",
    student_short_name: "A. Student",
    student_email: "ada@example.com",
    degree_codes: ["GINF"],
    primary_degree_code: "GINF",
    status: "INSCRIBED",
    visible_state: "APPROVED_FOR_DEFENCE",
    progress_visible: true,
    modality: "A",
    your_role: null,
    student_accepted_at: null,
    approver_accepted_at: null,
    supervisors: [],
    committee: { status: "ACTIVE", member_count: 3 },
    defence: {
      id: "defence-order-1",
      state: "PROVISIONAL",
      slot_date: "2026-12-03",
      start_time: "10:00:00",
      end_time: "11:00:00",
      room_code: "AULA-2",
      room_name: "Aula 2",
      call_code: "T1-ORD",
      call_name: "Ordinary call",
      confirmed_at: null,
    },
    registrar_reference: null,
    registrar_confirmed_at: null,
    confidentiality_status: null,
    embargo_months: null,
    updated_at: "2026-11-05T10:00:00Z",
  };
  await installApi(page, sessionFor("CLERK_ADMIN"), {
    "/api/v1/committee-replacements": list([replacement]),
    "/api/v1/committee-replacements/replacement-1": detail,
    "/api/v1/tfe-overview/theses": list([orderableThesis]),
  });
  await page.goto("/committee-replacements");
  await expect(page.getByText("Reliable systems")).toBeVisible();
  await expect(page.getByRole("button", { name: "Retry" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Reject" })).toBeVisible();
  await expect(
    page.getByRole("link", { name: "Open thesis for Reliable systems" }),
  ).toBeVisible();
  await capture(page, testInfo, "committee-replacements");
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await expect(page.getByText("Replacement not completed yet")).toBeVisible();
  await expect(
    page.getByText("No teacher in the current pool meets all the rules."),
  ).toBeVisible();
  await capture(page, testInfo, "committee-replacements-retry");

  await page.getByRole("button", { name: "Close" }).click();
  await page.getByRole("button", { name: "Order replacement" }).click();
  const orderDialog = page.getByRole("dialog");
  await expect(
    orderDialog.getByRole("heading", {
      name: "Order a committee replacement",
    }),
  ).toBeVisible();
  await expect(orderDialog.getByText("Secure telemetry")).toBeVisible();
  await expect(
    orderDialog.getByRole("radiogroup", { name: /Thesis selection\s+Required/i }),
  ).toHaveAttribute("aria-required", "true");
  await expect(
    orderDialog.locator("legend .field-requirement, .field-label .field-requirement").filter({
      hasText: /Required/i,
    }),
  ).not.toHaveCount(0);
  await capture(page, testInfo, "committee-replacements-order");
});

const p35Version = {
  id: "version-1",
  submission_id: "submission-1",
  version_number: 2,
  status: "ACTIVE" as const,
  uploaded_by_user_id: "user-student",
  created_at: "2026-12-01T10:00:00Z",
  superseded_at: null,
  approved_at: null,
  files: [
    {
      id: "file-1",
      file_kind: "MANUSCRIPT" as const,
      original_filename: "thesis-v2.pdf",
      display_filename: "ada-student_reliable-systems_hv-ord_v2.pdf",
      media_type: "application/pdf",
      size_bytes: 1200,
      sha256: "a".repeat(64),
      created_at: "2026-12-01T10:00:00Z",
    },
  ],
};

const committeeDossierFixture = {
  attempt_id: "attempt-1",
  thesis_id: "thesis-1",
  thesis_title: "Reliable systems",
  student_id: "student-1",
  student_display_name: "Ada Student",
  primary_degree_code: "GINF",
  degree_level: "UNDERGRADUATE",
  credits: 12,
  call_id: "call-1",
  call_code: "HV-ORD",
  call_name: "Ordinary call",
  call_kind: "ORDINARY",
  submission_deadline: "2026-12-01T10:00:00Z",
  term_id: "term-1",
  term_code: "HV-T1",
  term_name: "Current term",
  submission_id: "submission-1",
  version: {
    ...p35Version,
    approved_at: "2026-12-02T10:10:00Z",
    status: "ACTIVE",
  },
  private_notice: {
    content: "Committee-private context for the defence panel.",
    frozen_at: "2026-12-02T10:10:00Z",
  },
  committee: {
    id: "committee-1",
    members: [
      {
        teacher_id: "teacher-1",
        display_name: "Terry Teacher",
        role: "PRESIDENT",
      },
      {
        teacher_id: "teacher-2",
        display_name: "Marta Puig",
        role: "FIRST_VOCAL",
      },
      {
        teacher_id: "teacher-3",
        display_name: "Jordi Serra",
        role: "SECOND_VOCAL",
      },
    ],
  },
  appointment: {
    id: "appt-1",
    state: "CONFIRMED",
    slot_id: "slot-1",
    slot_date: "2026-12-21",
    start_time: "09:00:00",
    end_time: "10:00:00",
    room_id: "room-1",
    room_code: "R1",
    room_name: "Room 1",
    confirmed_at: "2026-12-15T10:00:00Z",
  },
};

test("student submission upload and history surface", async ({
  page,
}, testInfo) => {
  const submissionThesis = makeThesis({
    status: "INSCRIBED",
    visible_state: "SUBMISSION_PENDING",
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
      call_name: "Ordinary call",
      call_kind: "ORDINARY" as const,
      term_code: "HV-T1",
      term_name: "Human fixture current term",
      academic_year_code: "2026-2027",
    },
    attempts: [
      {
        id: "attempt-1",
        term_enrolment_id: "term-enrolment-1",
        call_id: "call-1",
        call_code: "HV-ORD",
        call_name: "Ordinary call",
        call_kind: "ORDINARY",
        status: "UNDER_REVIEW",
        enrolment_source: "ORDINARY",
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        additional_call_eligible_at: null,
        cancellation_reason: null,
        appointments: [],
      },
    ],
  });
  await installApi(page, sessionFor("STUDENT"), {
    "/api/v1/topic-requests": list([acceptedRequest]),
    [`/api/v1/theses/${submissionThesis.id}`]: submissionThesis,
    "/api/v1/me/term-calendar": {
      thesis_id: submissionThesis.id,
      academic_year_id: "year-1",
      academic_year_code: "HV-2026-2027",
      term_id: "term-1",
      term_code: "HV-T1",
      term_name: "Current term",
      inscription_deadline: "2026-11-26T22:59:00Z",
      timezone: "Europe/Madrid",
      current_call_id: "call-1",
      next_action: "ENROLLED",
      calls: [
        {
          call_id: "call-1",
          code: "HV-ORD",
          name: "Ordinary call",
          kind: "ORDINARY",
          enrolment_opens_at: "2026-11-07T00:00:00Z",
          enrolment_closes_at: "2026-11-28T22:59:00Z",
          submission_deadline: "2099-12-06T22:59:00Z",
          defence_starts_on: "2026-12-21",
          defence_ends_on: "2027-01-04",
          is_current: true,
        },
      ],
    },
    "/api/v1/attempts/attempt-1/submission": {
      id: "submission-1",
      attempt_id: "attempt-1",
      status: "OPEN",
      locked_at: null,
      version: 2,
      active_version: p35Version,
      version_count: 2,
      created_at: "2026-12-01T10:00:00Z",
      updated_at: "2026-12-01T10:00:00Z",
    },
    "/api/v1/submissions/submission-1/versions": list([
      p35Version,
      {
        ...p35Version,
        id: "version-0",
        version_number: 1,
        status: "SUPERSEDED",
        superseded_at: "2026-12-01T10:00:00Z",
        files: [
          {
            ...p35Version.files[0],
            id: "file-0",
            original_filename: "thesis-v1.pdf",
            display_filename: "ada-student_reliable-systems_hv-ord_v1.pdf",
          },
        ],
      },
    ]),
  });
  await page.goto(`/theses/${submissionThesis.id}/workspace`);
  await expect(
    page.getByRole("heading", { name: "Submission and versions" }),
  ).toBeVisible();
  const facts = page.locator(".submission-facts");
  await expect(facts.getByText("Call · HV-ORD")).toBeVisible();
  await expect(facts.getByText(/Open for submission/)).toBeVisible();
  await expect(facts.locator("div").first()).toHaveCSS("display", "flex");
  await expect(facts.locator("dt").first()).toHaveCSS("text-transform", "uppercase");
  const history = page.locator(".submission-history");
  await expect(history.getByText("Active", { exact: true })).toBeVisible();
  await expect(page.getByText("Active version v2")).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Upload replacement version" }),
  ).toBeVisible();
  await expect(
    page.getByText(/ada-student_reliable-systems_hv-ord_v2\.pdf/),
  ).toBeVisible();
  const stackedFile = page.locator(".submission-file-list-stacked li").first();
  await expect(stackedFile).toHaveCSS("align-items", "center");
  await expect(
    stackedFile.locator(".submission-file-meta-stacked"),
  ).toHaveCSS("display", "grid");
  await expect(stackedFile.locator("strong")).toHaveText("Manuscript");
  await expect(stackedFile.locator(".file-download-control")).toBeVisible();
  await expect(
    page.locator(".submission-panel .field-requirement.is-required"),
  ).toHaveText("Required");
  await expect(
    page.locator(".submission-panel .field-requirement.is-optional"),
  ).toHaveText("Optional");
  await expect(
    page.getByText("A .zip, .tar.gz, or .tgz file."),
  ).toBeVisible();
  await capture(page, testInfo, "student-submission");
});

test("co-advisor read-only submission surface", async ({ page }, testInfo) => {
  const coAdvisorThesis = makeThesis({
    status: "INSCRIBED",
    visible_state: "UNDER_REVIEW",
    your_role: { role: "CO_ADVISOR", can_act: false },
    enrolment: {
      attempt_id: "attempt-1",
      source: "ORDINARY",
      enrolment_confirmed_at: "2026-11-21T10:00:00Z",
      call_code: "HV-ORD",
      call_name: "Ordinary call",
      call_kind: "ORDINARY" as const,
      term_code: "HV-T1",
      term_name: "Human fixture current term",
      academic_year_code: "2026-2027",
    },
    attempts: [
      {
        id: "attempt-1",
        term_enrolment_id: "term-enrolment-1",
        call_id: "call-1",
        call_code: "HV-ORD",
        call_name: "Ordinary call",
        call_kind: "ORDINARY",
        status: "UNDER_REVIEW",
        enrolment_source: "ORDINARY",
        enrolment_confirmed_at: "2026-11-21T10:00:00Z",
        additional_call_eligible_at: null,
        cancellation_reason: null,
        appointments: [],
      },
    ],
  });
  await installApi(page, sessionFor("TEACHER"), {
    [`/api/v1/theses/${coAdvisorThesis.id}`]: coAdvisorThesis,
    "/api/v1/attempts/attempt-1/submission": {
      id: "submission-1",
      attempt_id: "attempt-1",
      status: "OPEN",
      locked_at: null,
      version: 2,
      active_version: p35Version,
      version_count: 1,
      created_at: "2026-12-01T10:00:00Z",
      updated_at: "2026-12-01T10:00:00Z",
    },
    "/api/v1/submissions/submission-1/versions": list([p35Version]),
  });
  await page.goto(`/theses/${coAdvisorThesis.id}`);
  await expect(
    page.getByRole("heading", { name: "Submission and versions" }),
  ).toBeVisible();
  const facts = page.locator(".submission-facts");
  await expect(facts.getByText("Call · HV-ORD")).toBeVisible();
  await expect(facts.getByText("Submission status")).toBeVisible();
  await expect(facts.getByText("Open for submission")).toBeVisible();
  await expect(
    page.getByText(
      "Co-advisor access is read-only. Review and approval actions are not available.",
    ),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: /Upload/ })).toHaveCount(0);
  await expect(
    page.locator(".submission-history").getByText("Active", { exact: true }),
  ).toBeVisible();
  await expect(page.getByText("Active version v2")).toHaveCount(0);
  await capture(page, testInfo, "co-advisor-submission");
});

test("approver queue and review surface", async ({ page }, testInfo) => {
  const plagCheck = {
    id: "check-1",
    submission_version_id: "version-1",
    check_type: "PLAGIARISM",
    outcome: "NO_ISSUE",
    notes: "Checked against repository",
    recorded_by_user_id: "user-teacher",
    recorded_at: "2026-12-02T10:00:00Z",
    recording_mode: "NORMAL",
    exceptional_approval_id: null,
    version: 1,
    created_at: "2026-12-02T10:00:00Z",
    updated_at: "2026-12-02T10:00:00Z",
  };
  const draftEvaluation = {
    id: "evaluation-1",
    submission_version_id: "version-1",
    evaluation_scheme_id: "scheme-active",
    scheme_level: "UNDERGRADUATE",
    scheme_version_number: 1,
    rubric_id: "rubric-1",
    status: "DRAFT",
    dimensions: [
      {
        dimension_id: "dimension-1",
        position: 1,
        title: "Analysis",
        description: "Analyse the problem",
        weight_percent: 60,
        score: "8.00",
      },
      {
        dimension_id: "dimension-2",
        position: 2,
        title: "Writing",
        description: "Write clearly",
        weight_percent: 40,
        score: null,
      },
    ],
    score: null,
    created_by_user_id: "user-teacher",
    updated_by_user_id: "user-teacher",
    completed_by_user_id: null,
    frozen_by_user_id: null,
    exceptional_approval_id: null,
    version: 1,
    completed_at: null,
    frozen_at: null,
    created_at: "2026-12-02T10:00:00Z",
    updated_at: "2026-12-02T10:00:00Z",
  };
  const noticeDraft = {
    id: "notice-1",
    submission_version_id: "version-1",
    content: "Committee context draft",
    created_by_user_id: "user-teacher",
    updated_by_user_id: "user-teacher",
    recording_mode: "NORMAL",
    exceptional_approval_id: null,
    frozen_at: null,
    frozen_by_user_id: null,
    version: 1,
    created_at: "2026-12-02T10:00:00Z",
    updated_at: "2026-12-02T10:00:00Z",
  };
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/me/committees": list(),
    "/api/v1/approver/submissions": list([
      {
        attempt_id: "attempt-1",
        submission_id: "submission-1",
        submission_version_id: "version-1",
        version_number: 2,
        thesis_id: "thesis-1",
        thesis_title: "Reliable systems",
        student_id: "student-1",
        student_display_name: "Ada Student",
        degree_code: "GINF",
        degree_level: "UNDERGRADUATE",
        call_id: "call-1",
        call_code: "HV-ORD",
        call_kind: "ORDINARY",
        submission_deadline: "2099-12-06T22:59:00Z",
        checks_complete: false,
        evaluation_status: "DRAFT",
        private_notice_present: true,
      },
    ]),
    "/api/v1/submission-versions/version-1/review": {
      attempt_id: "attempt-1",
      submission_id: "submission-1",
      attempt_status: "UNDER_REVIEW",
      submission_status: "OPEN",
      submission_deadline: "2099-12-06T22:59:00Z",
      version: p35Version,
      checks: [plagCheck],
      evaluation: draftEvaluation,
      private_notice: noticeDraft,
      can_edit: true,
      can_approve: false,
    },
    "/api/v1/attempts/attempt-1": {
      id: "attempt-1",
      thesis_id: "thesis-1",
      status: "UNDER_REVIEW",
      version: 3,
    },
    "/api/v1/theses/thesis-1": thesis,
  });
  await page.goto("/approver/submissions");
  await expect(
    page.getByRole("heading", { level: 2, name: "Submissions to review" }),
  ).toBeVisible();
  await expect(page.getByText("Reliable systems")).toBeVisible();
  await capture(page, testInfo, "approver-queue");

  await page
    .getByRole("link", { name: "Review submission by Ada Student" })
    .click();
  await expect(page.getByText("Plagiarism declaration")).toBeVisible();
  await expect(
    page.getByRole("heading", { level: 2, name: "Reliable systems" }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { level: 2, name: "Review submission" }),
  ).toHaveCount(0);
  await expect(page.getByText("Submission review")).toHaveCount(0);
  const reviewFacts = page.locator(".approver-review-page .facts-tight").first();
  await expect(reviewFacts.getByText("Submission deadline")).toBeVisible();
  await expect(reviewFacts.getByText(/Under review/)).toBeVisible();
  await expect(reviewFacts.getByText(/v2 · Active/)).toBeVisible();
  await expect(reviewFacts.getByText("Computed score")).toHaveCount(0);
  await expect(reviewFacts.locator("div").first()).toHaveCSS("display", "flex");
  await expect(reviewFacts.locator("dt").first()).toHaveCSS(
    "text-transform",
    "uppercase",
  );
  await expect(
    page.getByRole("heading", { level: 2, name: "Advisor rubric evaluation" }),
  ).toBeVisible();
  await expect(page.getByText("Both required")).toHaveCount(0);
  await expect(page.locator(".review-check-card .status-badge")).toHaveCount(0);
  await expect(page.getByText("No issue found", { exact: true })).toHaveCount(0);
  await expect(page.getByText("Passed", { exact: true })).toHaveCount(0);
  await expect(
    page.locator(".review-check-card .field-requirement.is-required"),
  ).toHaveCount(2);
  await expect(
    page.locator(".approval-score-input .field-requirement.is-required").first(),
  ).toHaveCSS("text-transform", "lowercase");
  await expect(
    page.locator(".approval-field .field-requirement.is-optional").first(),
  ).toHaveCSS("text-transform", "lowercase");
  await expect(
    page.getByRole("textbox", { name: "Notice text" }),
  ).toHaveValue("Committee context draft");
  const analysisScore = page.getByLabel("Analysis Score (0.00–10.00)");
  await expect(analysisScore).toHaveAttribute("type", "text");
  await expect(analysisScore).toHaveAttribute("inputmode", "decimal");
  await analysisScore.fill("12");
  await expect(
    page.getByText("Use a score between 0.00 and 10.00.", { exact: true }),
  ).toBeVisible();
  await expect(analysisScore).toHaveAttribute("aria-invalid", "true");
  await capture(page, testInfo, "approver-review-invalid-score");
  await analysisScore.fill("8.123");
  await expect(
    page.getByText("Use at most two decimals.", { exact: true }),
  ).toBeVisible();
  await analysisScore.fill("abc");
  await expect(
    page.getByText("Enter a numeric score between 0.00 and 10.00.", {
      exact: true,
    }),
  ).toBeVisible();
  await analysisScore.fill("");
  await expect(analysisScore).not.toHaveAttribute("aria-invalid", "true");
  await analysisScore.fill("8,50");
  await expect(analysisScore).toHaveValue("8,50");
  await expect(
    page.getByText("Use a score between 0.00 and 10.00.", { exact: true }),
  ).toHaveCount(0);
  const plagiarismAck = page.getByRole("checkbox", {
    name: /I confirm the plagiarism check found no issue/i,
  });
  const formatAck = page.getByRole("checkbox", {
    name: /I confirm the format check passed/i,
  });
  await expect(plagiarismAck).toBeChecked();
  await expect(formatAck).not.toBeChecked();
  const saveCheckButton = page.getByRole("button", {
    name: "Save check · Plagiarism declaration",
  });
  const saveCheckActions = saveCheckButton.locator("xpath=..");
  const checkCardBox = await page
    .locator(".review-check-card")
    .first()
    .boundingBox();
  const saveCheckActionsBox = await saveCheckActions.boundingBox();
  const saveCheckButtonBox = await saveCheckButton.boundingBox();
  expect(saveCheckButtonBox!.width).toBeLessThan(checkCardBox!.width - 20);
  expect(saveCheckButtonBox!.width).toBeLessThan(saveCheckActionsBox!.width - 20);
  if (testInfo.project.name === "mobile") {
    expect(
      Math.abs(saveCheckButtonBox!.x - saveCheckActionsBox!.x),
    ).toBeLessThan(2);
  } else {
    expect(
      Math.abs(
        saveCheckButtonBox!.x +
          saveCheckButtonBox!.width -
          (saveCheckActionsBox!.x + saveCheckActionsBox!.width),
      ),
    ).toBeLessThan(2);
  }
  const approveButton = page.getByRole("button", {
    name: "Approve for defence",
  });
  const approveActions = approveButton.locator("xpath=..");
  const approveActionsBox = await approveActions.boundingBox();
  const approveButtonBox = await approveButton.boundingBox();
  expect(approveButtonBox!.width).toBeLessThan(approveActionsBox!.width - 20);
  if (testInfo.project.name === "mobile") {
    expect(
      Math.abs(approveButtonBox!.x - approveActionsBox!.x),
    ).toBeLessThan(2);
  } else {
    expect(
      Math.abs(
        approveButtonBox!.x +
          approveButtonBox!.width -
          (approveActionsBox!.x + approveActionsBox!.width),
      ),
    ).toBeLessThan(2);
  }
  await capture(page, testInfo, "approver-review");

  await page
    .getByRole("button", { name: "Save check · Format declaration" })
    .click();
  await expect(
    page.getByText("Confirm this declaration before saving.", { exact: true }),
  ).toBeVisible();
  await expect(formatAck).toHaveAttribute("aria-invalid", "true");
  await expect(
    page.getByText("Confirm the required check declaration before saving."),
  ).toBeVisible();
  await formatAck.check();
  await expect(formatAck).not.toHaveAttribute("aria-invalid", "true");
  await approveButton.click();
  await expect(
    page.getByText(
      "Complete both check declarations and submit the advisor evaluation before approving.",
    ),
  ).toBeVisible();
  await expect(
    page.getByText(
      "Save the required check declaration: Format declaration",
    ),
  ).toBeVisible();
  await expect(
    page.getByText(
      "Complete every rubric dimension before submitting the evaluation.",
    ),
  ).toBeVisible();
  await expect(page.getByRole("alertdialog")).toHaveCount(0);
  await capture(page, testInfo, "approver-review-validation");
});

test("approver frozen review surface", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/submission-versions/version-1/review": {
      attempt_id: "attempt-1",
      submission_id: "submission-1",
      attempt_status: "APPROVED_FOR_DEFENCE",
      submission_status: "LOCKED",
      submission_deadline: "2027-05-01T10:00:00Z",
      version: { ...p35Version, approved_at: "2026-12-02T10:10:00Z" },
      checks: [
        {
          id: "check-1",
          submission_version_id: "version-1",
          check_type: "PLAGIARISM",
          outcome: "NO_ISSUE",
          notes: "Checked against repository",
          recorded_by_user_id: "user-teacher",
          recorded_at: "2026-12-02T10:00:00Z",
          recording_mode: "NORMAL",
          exceptional_approval_id: null,
          version: 1,
          created_at: "2026-12-02T10:00:00Z",
          updated_at: "2026-12-02T10:00:00Z",
        },
      ],
      evaluation: {
        id: "evaluation-1",
        submission_version_id: "version-1",
        evaluation_scheme_id: "scheme-active",
        scheme_level: "UNDERGRADUATE",
        scheme_version_number: 1,
        rubric_id: "rubric-1",
        status: "FROZEN",
        dimensions: [
          {
            dimension_id: "dimension-1",
            position: 1,
            title: "Analysis",
            description: "Analyse the problem",
            weight_percent: 100,
            score: "8.00",
          },
        ],
        score: "8.00",
        created_by_user_id: "user-teacher",
        updated_by_user_id: "user-teacher",
        completed_by_user_id: "user-teacher",
        frozen_by_user_id: "user-teacher",
        exceptional_approval_id: null,
        version: 2,
        completed_at: "2026-12-02T10:00:00Z",
        frozen_at: "2026-12-02T10:10:00Z",
        created_at: "2026-12-02T10:00:00Z",
        updated_at: "2026-12-02T10:10:00Z",
      },
      private_notice: {
        id: "notice-1",
        submission_version_id: "version-1",
        content: "Private context",
        created_by_user_id: "user-teacher",
        updated_by_user_id: "user-teacher",
        recording_mode: "NORMAL",
        exceptional_approval_id: null,
        frozen_at: "2026-12-02T10:10:00Z",
        frozen_by_user_id: "user-teacher",
        version: 2,
        created_at: "2026-12-02T10:00:00Z",
        updated_at: "2026-12-02T10:10:00Z",
      },
      can_edit: false,
      can_approve: false,
    },
    "/api/v1/attempts/attempt-1": {
      id: "attempt-1",
      thesis_id: "thesis-1",
      version: 3,
      status: "APPROVED_FOR_DEFENCE",
    },
    "/api/v1/theses/thesis-1": makeThesis({
      id: "thesis-1",
      title: "Approved thesis",
      status: "INSCRIBED",
      registrar_confirmed_at: "2026-11-12T10:00:00Z",
      visible_state: "APPROVED_FOR_DEFENCE",
    }),
  });
  await page.goto("/approver/submissions/version-1");
  await expect(
    page.getByText(/The submission is locked after approval/),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { level: 2, name: "Approved thesis" }),
  ).toBeVisible();
  const frozenFacts = page.locator(".approver-review-page .facts-tight").first();
  await expect(frozenFacts.getByText(/Approved for defence/)).toBeVisible();
  await expect(frozenFacts.getByText(/v2 · Active/)).toBeVisible();
  await expect(frozenFacts.getByText("Computed score")).toBeVisible();
  await expect(frozenFacts.getByText("8.00")).toBeVisible();
  await expect(page.getByRole("button", { name: /Save check/ })).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Submit evaluation" }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Save notice" }),
  ).toHaveCount(0);
  await expect(
    page.getByRole("button", { name: "Approve for defence" }),
  ).toHaveCount(0);
  await expect(page.getByRole("checkbox")).toHaveCount(0);
  await expect(page.getByLabel("Analysis Score (0.00–10.00)")).toHaveCount(0);
  const readOnlyRow = page
    .getByText("1. Analysis")
    .locator("xpath=ancestor::div[contains(@class, 'rubric-row')]");
  await expect(readOnlyRow.getByText("8.00")).toBeVisible();
  await expect(readOnlyRow.locator("input")).toHaveCount(0);
  await expect(page.getByText("Private context")).toHaveClass("readonly-note");
  await capture(page, testInfo, "approver-review-frozen");
});

test("VICEDEAN exceptional approval surface", async ({ page }, testInfo) => {
  const existingCheck = {
    id: "check-1",
    submission_version_id: "version-1",
    check_type: "PLAGIARISM",
    outcome: "NO_ISSUE",
    notes: "Existing check",
    recorded_by_user_id: "user-teacher",
    recorded_at: "2026-12-02T10:00:00Z",
    recording_mode: "NORMAL",
    exceptional_approval_id: null,
    version: 1,
    created_at: "2026-12-02T10:00:00Z",
    updated_at: "2026-12-02T10:00:00Z",
  };
  const schemeData = {
    id: "scheme-active",
    level: "UNDERGRADUATE",
    version_number: 1,
    status: "ACTIVE",
    advisor_rubric_title: "Advisor rubric",
    advisor_dimension_count: 2,
    version: 2,
    created_at: "2026-11-01T10:00:00Z",
    updated_at: "2026-11-01T10:00:00Z",
    activated_at: "2026-11-01T10:00:00Z",
    retired_at: null,
    created_by_user_id: "user-clerkadmin",
    activated_by_user_id: "user-clerkadmin",
    retired_by_user_id: null,
    advisor_weight_percent: null,
    committee_weight_percent: null,
    honors_threshold: null,
    rounding_rule: null,
    advisor_rubric: {
      id: "rubric-1",
      kind: "ADVISOR",
      title: "Advisor rubric",
      version: 1,
      dimensions: [
        {
          id: "dimension-1",
          position: 1,
          title: "Analysis",
          description: "Analyse the problem",
          weight_percent: 60,
        },
        {
          id: "dimension-2",
          position: 2,
          title: "Writing",
          description: "Write clearly",
          weight_percent: 40,
        },
      ],
    },
    committee_rubric: null,
  };
  await installApi(page, sessionFor("VICEDEAN"), {
    "/api/v1/submission-versions/version-1/exceptional-review": {
      attempt_id: "attempt-1",
      attempt_status: "EXPIRED",
      attempt_version: 3,
      submission_id: "submission-1",
      version: p35Version,
      submission_deadline: "2026-12-01T10:00:00Z",
      deadline_override: true,
      checks: [existingCheck],
      missing_check_types: ["FORMAT"],
      evaluation: null,
      evaluation_reusable: false,
      private_notice: null,
      private_notice_reusable: false,
      original_approver_teacher_id: "01a29a5f-d54a-73c5-b603-502d4c7d9c81",
      original_approver_display_name: "Owner Teacher",
      can_approve: true,
    },
    "/api/v1/attempts/attempt-1": {
      id: "attempt-1",
      thesis_id: "thesis-1",
      status: "EXPIRED",
      version: 3,
    },
    "/api/v1/theses/thesis-1": thesis,
    "/api/v1/evaluation-schemes": list([schemeData]),
    "/api/v1/evaluation-schemes/scheme-active": schemeData,
  });
  await page.goto("/submission-versions/version-1/exceptional-approval");
  await expect(page.getByText("Format declaration")).toBeVisible();
  await expect(
    page.getByText("Plagiarism declaration · No issue found"),
  ).toBeVisible();
  await expect(
    page.getByText(
      "The submission deadline has passed. This exceptional approval records a deadline override.",
    ),
  ).toBeVisible();
  const facts = page.locator(".exceptional-approval-page .facts-tight").first();
  await expect(facts.getByText("Submission deadline")).toBeVisible();
  await expect(facts.getByText(/Expired/)).toBeVisible();
  await expect(facts.getByText("Original approver")).toBeVisible();
  await expect(facts.getByText("Owner Teacher")).toBeVisible();
  await expect(facts.getByText("Attempt status")).toHaveCount(0);
  await expect(
    page.getByText("01a29a5f-d54a-73c5-b603-502d4c7d9c81"),
  ).toHaveCount(0);
  await expect(facts.locator("div").first()).toHaveCSS("display", "flex");
  await expect(page.getByText("All required")).toHaveCount(0);
  await expect(page.locator(".review-check-card .status-badge")).toHaveCount(0);
  await expect(page.getByText("Passed", { exact: true })).toHaveCount(0);
  await expect(
    page.locator(".review-check-card .field-requirement.is-required"),
  ).toHaveCount(1);
  await expect(
    page
      .locator(".review-check-card .field-requirement")
      .first(),
  ).toHaveCSS("text-transform", "lowercase");
  await expect(
    page.getByRole("checkbox", { name: /format check passed/i }),
  ).toBeVisible();
  await expect(
    page.getByRole("textbox", { name: "Notice text" }),
  ).toBeVisible();
  await expect(page.getByRole("textbox", { name: "Reason" })).toBeVisible();
  const approveExceptionally = page.getByRole("button", {
    name: "Approve exceptionally",
  });
  await expect(approveExceptionally).toBeVisible();
  const exceptionalActionRow = approveExceptionally.locator("xpath=..");
  const exceptionalRowBox = await exceptionalActionRow.boundingBox();
  const exceptionalButtonBox = await approveExceptionally.boundingBox();
  expect(exceptionalButtonBox!.width).toBeLessThan(exceptionalRowBox!.width - 20);
  if (testInfo.project.name === "mobile") {
    expect(
      Math.abs(exceptionalButtonBox!.x - exceptionalRowBox!.x),
    ).toBeLessThan(2);
  } else {
    expect(
      Math.abs(
        exceptionalButtonBox!.x +
          exceptionalButtonBox!.width -
          (exceptionalRowBox!.x + exceptionalRowBox!.width),
      ),
    ).toBeLessThan(2);
  }
  const analysisScore = page.getByLabel("Analysis Score (0.00–10.00)");
  await expect(analysisScore).toHaveAttribute("type", "text");
  await expect(analysisScore).toHaveAttribute("inputmode", "decimal");
  await analysisScore.fill("12");
  await expect(
    page.getByText("Use a score between 0.00 and 10.00.", { exact: true }),
  ).toBeVisible();
  await expect(analysisScore).toHaveAttribute("aria-invalid", "true");
  await capture(page, testInfo, "exceptional-approval-invalid-score");
  await analysisScore.fill("8.123");
  await expect(
    page.getByText("Use at most two decimals.", { exact: true }),
  ).toBeVisible();
  await analysisScore.fill("abc");
  await expect(
    page.getByText("Enter a numeric score between 0.00 and 10.00.", {
      exact: true,
    }),
  ).toBeVisible();
  await analysisScore.fill("");
  await expect(analysisScore).not.toHaveAttribute("aria-invalid", "true");
  await analysisScore.fill("8,50");
  await expect(analysisScore).toHaveValue("8,50");
  await expect(
    page.getByText("Use a score between 0.00 and 10.00.", { exact: true }),
  ).toHaveCount(0);
  await capture(page, testInfo, "exceptional-approval");
});

test("VICEDEAN exceptional approval submission review and missing approver", async ({
  page,
}, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN"), {
    "/api/v1/submission-versions/version-1/exceptional-review": {
      attempt_id: "attempt-1",
      attempt_status: "UNDER_REVIEW",
      attempt_version: 4,
      submission_id: "submission-1",
      version: p35Version,
      submission_deadline: "2099-12-01T10:00:00Z",
      deadline_override: false,
      checks: [],
      missing_check_types: [],
      evaluation: null,
      evaluation_reusable: true,
      private_notice: null,
      private_notice_reusable: false,
      original_approver_teacher_id: null,
      original_approver_display_name: null,
      can_approve: true,
    },
    "/api/v1/attempts/attempt-1": {
      id: "attempt-1",
      thesis_id: "thesis-1",
      status: "UNDER_REVIEW",
      version: 4,
    },
    "/api/v1/theses/thesis-1": thesis,
  });
  await page.goto("/submission-versions/version-1/exceptional-approval");
  const facts = page.locator(".exceptional-approval-page .facts-tight").first();
  await expect(facts.getByText("Submission deadline")).toBeVisible();
  await expect(facts.getByText(/Under review/)).toBeVisible();
  await expect(facts.getByText("Original approver")).toBeVisible();
  await expect(facts.getByText("Not recorded")).toBeVisible();
  await expect(facts.getByText("Attempt status")).toHaveCount(0);
  await expect(facts.getByText("—")).toHaveCount(0);
  await capture(page, testInfo, "exceptional-approval-review");
});

test("evaluation scheme detail surface", async ({ page }, testInfo) => {
  const schemeData = {
    id: "scheme-active",
    level: "UNDERGRADUATE",
    version_number: 1,
    status: "ACTIVE",
    advisor_rubric_title: "Undergraduate advisor rubric",
    advisor_dimension_count: 4,
    version: 2,
    created_at: "2026-11-01T10:00:00Z",
    updated_at: "2026-11-01T10:00:00Z",
    activated_at: "2026-11-01T10:00:00Z",
    retired_at: null,
    created_by_user_id: "user-superuser",
    activated_by_user_id: "user-superuser",
    retired_by_user_id: null,
    advisor_weight_percent: null,
    committee_weight_percent: null,
    honors_threshold: null,
    rounding_rule: null,
    advisor_rubric: {
      id: "rubric-1",
      kind: "ADVISOR",
      title: "Undergraduate advisor rubric",
      version: 1,
      dimensions: [
        {
          id: "dimension-1",
          position: 1,
          title: "Problem definition and objectives",
          description:
            "Defines the problem, scope, and objectives clearly and relates them to the project context.",
          weight_percent: 20,
        },
        {
          id: "dimension-2",
          position: 2,
          title: "Methodology and technical work",
          description:
            "Applies an appropriate methodology and demonstrates sound technical execution.",
          weight_percent: 30,
        },
        {
          id: "dimension-3",
          position: 3,
          title: "Results and analysis",
          description:
            "Presents verifiable results and analyses them critically against the objectives.",
          weight_percent: 25,
        },
        {
          id: "dimension-4",
          position: 4,
          title: "Conclusions and contribution",
          description:
            "Draws justified conclusions and explains the contribution and limitations of the work.",
          weight_percent: 25,
        },
      ],
    },
    committee_rubric: null,
  };
  await installApi(page, sessionFor("SUPERUSER"), {
    "/api/v1/committee-issues": list(),
    "/api/v1/committee-replacements": list(),
    "/api/v1/evaluation-schemes": list([schemeData]),
    [`/api/v1/evaluation-schemes/${schemeData.id}`]: schemeData,
  });
  await page.goto("/admin/evaluation-schemes");
  await page
    .getByRole("button", { name: "Open scheme version Undergraduate v1" })
    .click();
  await expect(
    page.getByRole("heading", {
      level: 3,
      name: "Undergraduate advisor rubric",
    }),
  ).toBeVisible();
  await expect(
    page.getByText(
      "Defines the problem, scope, and objectives clearly and relates them to the project context.",
    ),
  ).toBeVisible();
  if (testInfo.project.name === "desktop") {
    await expect(
      page.getByRole("navigation", { name: "Primary" }).getByRole("link", {
        name: "Evaluation schemes",
      }),
    ).toHaveAttribute("aria-current", "page");
  }
  const schemeRequired = page
    .locator(".field-requirement.is-required")
    .first();
  await expect(schemeRequired).toBeVisible();
  await expect(schemeRequired).toHaveCSS("text-transform", "lowercase");
  await expect(
    page.getByRole("combobox", { name: /^Degree level Required$/ }),
  ).toHaveAttribute("aria-required", "true");
  await expect(
    page.getByRole("combobox", { name: /^Copy from scheme Optional$/ }),
  ).not.toHaveAttribute("aria-required");
  await capture(page, testInfo, "evaluation-scheme-detail");
});

test("committee dossier surface", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/me/committees": list(),
    "/api/v1/attempts/attempt-1/dossier": committeeDossierFixture,
  });
  await page.goto("/my-defence/dossier/attempt-1");
  for (const name of [
    "Dossier metadata",
    "Manuscript and auxiliary material",
    "Private approver notice",
    "Committee",
    "Defence appointment",
  ]) {
    await expect(
      page.getByRole("heading", { level: 2, name }),
    ).toBeVisible();
  }
  await expect(page.getByText("Files of the approved version.")).toBeVisible();
  await expect(
    page.getByText("GINF · Bachelor · 12 credits"),
  ).toBeVisible();
  const dossierCommittee = page.locator(".dossier-page section", {
    has: page.getByRole("heading", { level: 2, name: "Committee" }),
  });
  await expect(dossierCommittee.locator("dl.facts-tight")).toContainText(
    "President",
  );
  await expect(dossierCommittee.locator("dl.facts-tight")).toContainText(
    "Terry Teacher",
  );
  await expect(dossierCommittee.locator(".committee-members")).toHaveCount(0);
  await expect(page.getByText("Committee-private context for the defence panel.")).toBeVisible();
  await expect(
    page.getByText("Confirmed · 15 Dec 2026, 11:00"),
  ).toBeVisible();
  await expect(page.getByText(/^Confirmed/)).toHaveCount(1);
  await expect(page.getByText("SHA-256")).toHaveCount(0);
  await expect(page.getByText("a".repeat(64))).toHaveCount(0);
  await capture(page, testInfo, "committee-dossier");
});

test("committee dossier surface in Catalan", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER", "ca"), {
    "/api/v1/me/committees": list(),
    "/api/v1/attempts/attempt-1/dossier": {
      ...committeeDossierFixture,
      appointment: {
        ...committeeDossierFixture.appointment,
        state: "PROVISIONAL",
        confirmed_at: null,
      },
    },
  });
  await page.goto("/my-defence/dossier/attempt-1");
  for (const name of [
    "Metadades del dossier",
    "Memòria i material complementari",
    "Informe privat del director o tutor",
    "Tribunal",
    "Nomenament de defensa",
  ]) {
    await expect(
      page.getByRole("heading", { level: 2, name }),
    ).toBeVisible();
  }
  await expect(page.getByText("Fitxers de la versió aprovada.")).toBeVisible();
  await expect(page.getByText("GINF · Grau · 12 crèdits")).toBeVisible();
  await expect(page.getByText("Provisional")).toBeVisible();
  await expect(page.getByText(/^Confirmat/)).toHaveCount(0);
  await capture(page, testInfo, "committee-dossier-ca");
});

test("committee dossier surface without appointment", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("TEACHER"), {
    "/api/v1/me/committees": list(),
    "/api/v1/attempts/attempt-1/dossier": {
      ...committeeDossierFixture,
      appointment: null,
    },
  });
  await page.goto("/my-defence/dossier/attempt-1");
  await expect(
    page.getByRole("heading", { level: 2, name: "Defence appointment" }),
  ).toBeVisible();
  await expect(page.getByText("Not scheduled")).toBeVisible();
  await capture(page, testInfo, "committee-dossier-unscheduled");
});

test("operational Academic facts replace the submission status panel", async ({
  page,
}, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN"), {
    [`/api/v1/theses/${operationalThesis.id}`]: operationalThesis,
    "/api/v1/attempts/attempt-operational/submission": operationalSubmission,
    "/api/v1/confidentiality-requests": list(),
    "/api/v1/committee-issues": list(),
    "/api/v1/topic-requests": list(),
  });
  await page.goto(`/theses/${operationalThesis.id}?from=overview&tab=theses`);
  await expect(
    page.getByText("Academic facts", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Submission and review status" }),
  ).toHaveCount(0);
  await expect(page.locator(".oversight-submission-panel")).toHaveCount(0);
  const facts = page.locator(".thesis-facts");
  await expect(facts).toContainText("Ordinary enrolment · HV-ORD");
  await expect(facts).toContainText(
    "HV-T1 · Human fixture current term · 2026-2027",
  );
  await expect(facts).toContainText("Confirmed 21 Nov 2026, 11:00");
  await expect(facts).toContainText("Thesis status");
  await expect(
    facts.getByText("Approved for defence", { exact: true }),
  ).toBeVisible();
  await expect(facts.getByText("Submission", { exact: true })).toBeVisible();
  await expect(facts.getByText("Locked after approval")).toBeVisible();
  await expect(facts.getByText("Active version v3")).toBeVisible();
  await expect(facts.getByText(/Locked 2 Dec 2026/)).toBeVisible();
  await capture(page, testInfo, "thesis-operational-academic-facts");
});

test("operational Academic facts in Catalan", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("VICEDEAN", "ca"), {
    [`/api/v1/theses/${operationalThesis.id}`]: operationalThesis,
    "/api/v1/attempts/attempt-operational/submission": operationalSubmission,
    "/api/v1/confidentiality-requests": list(),
    "/api/v1/committee-issues": list(),
    "/api/v1/topic-requests": list(),
  });
  await page.goto(`/theses/${operationalThesis.id}?from=overview&tab=theses`);
  await expect(
    page.getByText("Dades acadèmiques", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("heading", { name: "Estat del lliurament i la revisió" }),
  ).toHaveCount(0);
  const facts = page.locator(".thesis-facts");
  await expect(facts).toContainText("Matrícula ordinària · HV-ORD");
  await expect(facts).toContainText(
    "HV-T1 · Human fixture current term · 2026-2027",
  );
  await expect(facts).toContainText("Confirmada el 21 de nov. 2026, 11:00");
  await expect(facts).toContainText("Estat del treball");
  await expect(
    facts.getByText("Autoritzat per a defensa", { exact: true }),
  ).toBeVisible();
  await expect(facts.getByText("Lliurament", { exact: true })).toBeVisible();
  await expect(
    facts.getByText("Bloquejat després de l'aprovació"),
  ).toBeVisible();
  await expect(facts.getByText("Versió activa v3")).toBeVisible();
  await expect(facts.getByText(/Bloquejat el /)).toBeVisible();
  await capture(page, testInfo, "thesis-operational-academic-facts-ca");
});

test("operational submission access log surface", async ({ page }, testInfo) => {
  await installApi(page, sessionFor("CLERK_ADMIN"), {
    "/api/v1/submission-versions/version-1/access-log": {
      items: [
        {
          id: "log-1",
          occurred_at: "2026-12-02T10:00:00Z",
          actor_user_id: "user-teacher",
          actor_display_name: "Terry Teacher",
          access_kind: "FILE_DOWNLOAD",
          role_scope: "current_approver",
          version_status: "ACTIVE",
          file_object_id: "file-1",
          file_kind: "MANUSCRIPT",
          original_filename: "thesis-v2.pdf",
          display_filename: "ada-student_reliable-systems_hv-ord_v2.pdf",
          access_grant_id: "grant-1",
          request_id: "req-1",
          ip_address: "127.0.0.1",
        },
      ],
      total: 1,
      limit: 25,
      offset: 0,
    },
  });
  await page.goto("/submission-versions/version-1/access-log");
  await expect(
    page.getByRole("heading", { level: 2, name: "Submission access log" }),
  ).toBeVisible();
  await expect(page.getByText("Terry Teacher")).toBeVisible();
  await capture(page, testInfo, "submission-access-log");
});
