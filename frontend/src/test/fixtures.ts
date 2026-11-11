import type { components } from "../api/schema";

type UserRead = components["schemas"]["UserRead"];
type SessionState = components["schemas"]["SessionState"];
type Role = components["schemas"]["Role"];
type DirectoryPersonRead = components["schemas"]["DirectoryPersonRead"];
type TopicRead = components["schemas"]["TopicRead"];
type TopicRequestRead = components["schemas"]["TopicRequestRead"];
type ThesisRead = components["schemas"]["ThesisRead"];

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
  title: "Reliable systems",
  abstract: "A topic about reliable systems.",
  modality: "A",
  main_area_id: "area-1",
  secondary_area_id: null,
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

export function makeThesis(overrides: Partial<ThesisRead> = {}): ThesisRead {
  return { ...thesisDefaults, ...overrides };
}
