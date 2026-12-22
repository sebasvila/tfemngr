import type { components } from "../api/schema";

type UserRead = components["schemas"]["UserRead"];
type SessionState = components["schemas"]["SessionState"];
type Role = components["schemas"]["Role"];
type DirectoryPersonRead = components["schemas"]["DirectoryPersonRead"];
type TopicRead = components["schemas"]["TopicRead"];
type TopicRequestRead = components["schemas"]["TopicRequestRead"];
type ThesisRead = components["schemas"]["ThesisRead"];
type ThesisAttemptHistoryRead = components["schemas"]["ThesisAttemptHistoryRead"];
type OutboxEventRead = components["schemas"]["OutboxEventRead"];
type ConfidentialityRead = components["schemas"]["ConfidentialityRead"];
type RegistrarTaskRead = components["schemas"]["RegistrarTaskRead"];
type AcademicYearRead = components["schemas"]["AcademicYearRead"];
type TermRead = components["schemas"]["TermRead"];
type DegreeRead = components["schemas"]["DegreeRead"];
type KnowledgeAreaRead = components["schemas"]["KnowledgeAreaRead"];

const userDefaults: UserRead = {
  id: "user-student",
  person_id: "person-student",
  login_id: "student",
  first_name: "Ada",
  last_name: "Student",
  display_name: "Ada Student",
  email: "student@example.com",
  id_card_number: null,
  registrar_user_id: "REG-1",
  locale: "en",
  status: "ACTIVE",
  roles: ["STUDENT"],
  role_grants: [{ role: "STUDENT", degree_ids: [] }],
  version: 1,
  person_version: 1,
  must_change_password: false,
  mfa_enabled: false,
  mfa_required: false,
  disabled_reason: null,
  disabled_at: null,
  access_expires_at: null,
  last_login_at: null,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

export function makeUser(overrides: Partial<UserRead> = {}): UserRead {
  const roles = overrides.roles ?? userDefaults.roles;
  return {
    ...userDefaults,
    ...overrides,
    roles,
    role_grants:
      overrides.role_grants ?? roles.map((role) => ({ role, degree_ids: [] })),
  };
}

export function makeUserForRole(
  role: Role,
  overrides: Partial<UserRead> = {},
): UserRead {
  const name = role.toLowerCase();
  return makeUser({
    id: `user-${name}`,
    person_id: `person-${name}`,
    login_id: name,
    first_name: role,
    last_name: "User",
    display_name: role,
    email: `${name}@example.com`,
    roles: [role],
    ...overrides,
  });
}

export function makeSession(
  user: UserRead = makeUser(),
  overrides: Partial<SessionState> = {},
): SessionState {
  return {
    user,
    next_step: null,
    csrf_token: "csrf-token",
    expires_at: "2026-10-26T08:00:00Z",
    ...overrides,
  };
}

const directoryPersonDefaults: DirectoryPersonRead = {
  id: "person-directory",
  first_name: "Dana",
  last_name: "Directory",
  display_name: "Dana Directory",
  short_name: "D. Directory",
  email: "dana@example.com",
  id_card_number: null,
  access_visible: true,
  profiles: [],
  staff: null,
  teacher: null,
  student: null,
  external: null,
  account: null,
  version: 1,
};

export function makeDirectoryPerson(
  overrides: Partial<DirectoryPersonRead> = {},
): DirectoryPersonRead {
  return { ...directoryPersonDefaults, ...overrides };
}

const topicDefaults: TopicRead = {
  id: "topic-1",
  owner_teacher_id: "teacher-1",
  owner_name: "Terry Teacher",
  owner_short_name: "T. Teacher",
  owner_email: "teacher@example.com",
  title: "Reliable systems",
  abstract: "A topic about reliable systems.",
  modality: "A",
  status: "OPEN",
  main_area: { id: "area-1", code: "CS", name: "Computer Science" },
  secondary_area: null,
  degrees: [
    {
      id: "degree-1",
      code: "GINF",
      name: "Computer engineering",
      level: "UNDERGRADUATE",
      kind: "SINGLE",
      tfe_credits: 12,
    },
  ],
  coadvisor: null,
  external_advisor: null,
  confidentiality: null,
  last_interest_at: null,
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

export function makeTopic(overrides: Partial<TopicRead> = {}): TopicRead {
  return { ...topicDefaults, ...overrides };
}

const requestDefaults: TopicRequestRead = {
  id: "request-1",
  topic_id: "topic-1",
  topic_title: "Reliable systems",
  student_id: "student-1",
  student_name: "Ada Student",
  student_short_name: "A. Student",
  student_email: "student@example.com",
  degree_id: "degree-1",
  degree_code: "GINF",
  status: "PENDING",
  topic_status: "OPEN",
  thesis_id: null,
  thesis_status: null,
  thesis_registrar_rejection: false,
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

export function makeTopicRequest(
  overrides: Partial<TopicRequestRead> = {},
): TopicRequestRead {
  return { ...requestDefaults, ...overrides };
}

const thesisDefaults: ThesisRead = {
  id: "thesis-1",
  student_id: "student-1",
  student_person_id: "person-student",
  student_name: "Ada Student",
  student_email: "student@example.com",
  source_topic_id: "topic-1",
  degree_id: "degree-1",
  status: "DRAFT",
  visible_state: "STUDENT_AGREEMENT_PENDING",
  title: "Reliable systems",
  abstract: "A topic about reliable systems.",
  modality: "A",
  main_area_id: "area-1",
  main_area: { id: "area-1", code: "CS", name: "Computer Science" },
  secondary_area_id: null,
  secondary_area: null,
  credits: 12,
  registrar_reference: null,
  degrees: [
    {
      degree_id: "degree-1",
      kind: "PRIMARY",
      code: "GINF",
      name: "Computer engineering",
      level: "UNDERGRADUATE",
      tfe_credits: 12,
    },
  ],
  supervisors: [
    {
      role: "ADVISOR",
      teacher_id: "teacher-1",
      external_person_id: null,
      display_name: "Terry Teacher",
      organisation: null,
      email: "teacher@example.com",
    },
  ],
  agreement: {
    id: "agreement-1",
    student_accepted_at: null,
    approver_accepted_at: "2026-11-04T09:00:00Z",
    student_accepted_by_user_id: null,
    approver_accepted_by_user_id: "user-teacher",
    student_accepted_thesis_version: null,
    approver_accepted_thesis_version: 1,
    version: 1,
  },
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

function attemptsForThesis(thesis: ThesisRead): ThesisAttemptHistoryRead[] {
  if (thesis.attempts && thesis.attempts.length > 0) return thesis.attempts;
  const enrolment = thesis.enrolment;
  if (!enrolment) return [];
  const callKind =
    enrolment.call_kind ??
    (enrolment.source === "ADDITIONAL" ? "ADDITIONAL" : "ORDINARY");
  const callId = `call-${callKind.toLowerCase()}`;
  const appointments =
    thesis.defence && thesis.defence.call_code === enrolment.call_code
      ? [
          {
            id: thesis.defence.id,
            state: thesis.defence.state,
            slot_date: thesis.defence.slot_date,
            start_time: thesis.defence.start_time,
            end_time: thesis.defence.end_time,
            room_code: thesis.defence.room_code,
            room_name: thesis.defence.room_name,
            call_code: thesis.defence.call_code,
            call_name: thesis.defence.call_name,
            confirmed_at: thesis.defence.confirmed_at,
            cancelled_at: null,
            cancel_reason: null,
            superseded_by_id: null,
          },
        ]
      : [];
  return [
    {
      id: enrolment.attempt_id,
      term_enrolment_id: `term-enrolment-${enrolment.attempt_id}`,
      call_id: callId,
      call_code: enrolment.call_code,
      call_name: enrolment.call_name,
      call_kind: callKind,
      status:
        thesis.visible_state === "UNDER_REVIEW"
          ? "UNDER_REVIEW"
          : thesis.visible_state === "APPROVED_FOR_DEFENCE"
            ? "APPROVED_FOR_DEFENCE"
            : thesis.visible_state === "DEFENDED"
              ? "DEFENDED"
              : "ENROLLED",
      enrolment_source: enrolment.source,
      enrolment_confirmed_at: enrolment.enrolment_confirmed_at,
      additional_call_eligible_at: null,
      cancellation_reason: null,
      appointments,
    },
  ];
}

export function makeThesis(overrides: Partial<ThesisRead> = {}): ThesisRead {
  const merged = { ...thesisDefaults, ...overrides };
  return {
    ...merged,
    attempts: overrides.attempts ?? attemptsForThesis(merged),
  };
}

const outboxEventDefaults: OutboxEventRead = {
  id: "outbox-1",
  event_type: "notification.email.requested",
  schema_version: 1,
  aggregate_type: "notification",
  aggregate_id: "outbox-1",
  dedupe_key: "test-email:outbox-1",
  status: "PENDING",
  attempts: 0,
  max_attempts: 8,
  available_at: "2026-10-26T08:00:00Z",
  claimed_by: null,
  last_error: null,
  created_at: "2026-10-26T07:55:00Z",
  updated_at: "2026-10-26T08:00:00Z",
  completed_at: null,
  recipient: "test-recipient@example.com",
  request_id: null,
  template_key: "test-message",
  locale: "ca",
};

export function makeOutboxEvent(
  overrides: Partial<OutboxEventRead> = {},
): OutboxEventRead {
  return { ...outboxEventDefaults, ...overrides };
}

const confidentialityDefaults: ConfidentialityRead = {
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

export function makeConfidentialityRequest(
  overrides: Partial<ConfidentialityRead> = {},
): ConfidentialityRead {
  return { ...confidentialityDefaults, ...overrides };
}

const registrarTaskDefaults: RegistrarTaskRead = {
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
  thesis_id: "thesis-1",
  thesis_status: "PENDING_REGISTRAR_INSCRIPTION",
  title: "Reliable systems",
  updated_at: "2026-11-02T10:00:00Z",
  version: 1,
};

export function makeRegistrarTask(
  overrides: Partial<RegistrarTaskRead> = {},
): RegistrarTaskRead {
  return { ...registrarTaskDefaults, ...overrides };
}

const academicYearDefaults: AcademicYearRead = {
  id: "year-1",
  code: "2026-2027",
  name: "Academic year 2026-2027",
  starts_on: "2026-09-01",
  ends_on: "2027-08-31",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

export function makeAcademicYear(
  overrides: Partial<AcademicYearRead> = {},
): AcademicYearRead {
  return { ...academicYearDefaults, ...overrides };
}

const termDefaults: TermRead = {
  id: "term-1",
  academic_year_id: "year-1",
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

export function makeTerm(overrides: Partial<TermRead> = {}): TermRead {
  return { ...termDefaults, ...overrides };
}

const degreeDefaults: DegreeRead = {
  id: "degree-1",
  code: "GINF",
  name: "Degree in Computer Engineering",
  level: "UNDERGRADUATE",
  kind: "SINGLE",
  tfe_credits: 12,
  base_degrees: [],
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

export function makeDegree(overrides: Partial<DegreeRead> = {}): DegreeRead {
  return { ...degreeDefaults, ...overrides };
}

const areaDefaults: KnowledgeAreaRead = {
  id: "area-1",
  code: "CS",
  name: "Computer Science",
  description: "Algorithms and systems.",
  status: "ACTIVE",
  version: 1,
  created_at: "2026-10-25T19:00:00Z",
  updated_at: "2026-10-25T19:00:00Z",
};

export function makeKnowledgeArea(
  overrides: Partial<KnowledgeAreaRead> = {},
): KnowledgeAreaRead {
  return { ...areaDefaults, ...overrides };
}
