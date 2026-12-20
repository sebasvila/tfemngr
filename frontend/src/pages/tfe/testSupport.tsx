import type { MockRoute } from "../../test/http";
import { appRoutes, listRoute } from "../../test/api";
import {
  makeSession,
  makeThesis,
  makeTopic,
  makeUser,
} from "../../test/fixtures";
import { installFetchMock, jsonResponse, route } from "../../test/http";
import { renderRoute } from "../../test/renderRoute";

export const student = makeUser({ role_grants: [] });
export const session = makeSession(student);

export const teacherSession = makeSession(
  makeUser({
    id: "user-teacher",
    person_id: "person-teacher",
    login_id: "teacher",
    first_name: "Terry",
    last_name: "Teacher",
    display_name: "Terry Teacher",
    email: "teacher@example.com",
    registrar_user_id: null,
    roles: ["TEACHER"],
    role_grants: [],
  }),
);

export const clerkAdminSession = makeSession(
  makeUser({
    id: "user-clerkadmin",
    person_id: "person-clerkadmin",
    login_id: "clerkadmin",
    first_name: "Casey",
    last_name: "Clerk",
    display_name: "Casey Clerk",
    email: "clerkadmin@example.com",
    registrar_user_id: null,
    roles: ["CLERK_ADMIN", "CLERK_PLAIN"],
    role_grants: [],
  }),
);

export const vicedeanSession = makeSession(
  makeUser({
    id: "user-vicedean",
    person_id: "person-vicedean",
    login_id: "vicedean",
    first_name: "Vera",
    last_name: "Vice",
    display_name: "Vera Vice",
    email: "vicedean@example.com",
    registrar_user_id: null,
    roles: ["VICEDEAN", "TEACHER"],
    role_grants: [],
  }),
);

export const topicFormOptions = {
  current_teacher_id: "teacher-1",
  degrees: [
    {
      id: "degree-1",
      code: "GINF",
      name: "Computer engineering",
      level: "UNDERGRADUATE",
      kind: "SINGLE",
      tfe_credits: 12,
    },
    {
      id: "degree-2",
      code: "GINF2",
      name: "Computer engineering (second)",
      level: "UNDERGRADUATE",
      kind: "SINGLE",
      tfe_credits: 12,
    },
    {
      id: "degree-double",
      code: "DDST",
      name: "Double degree in computer engineering",
      level: "UNDERGRADUATE",
      kind: "DOUBLE",
      tfe_credits: 24,
    },
  ],
  areas: [{ id: "area-1", code: "CS", name: "Computer Science" }],
  coadvisor_teachers: [],
  external_persons: [],
};

export const topic = makeTopic();
export const thesis = makeThesis();

export function installTfe(
  userSession: unknown,
  extraRoutes: MockRoute[] = [],
) {
  return installFetchMock(
    appRoutes(userSession, [
      ...extraRoutes,
      listRoute("/api/v1/topic-requests"),
      listRoute("/api/v1/topics"),
      listRoute("/api/v1/tfe-overview/theses"),
      listRoute("/api/v1/confidentiality-requests"),
      listRoute("/api/v1/registrar/tasks"),
      listRoute("/api/v1/academic-years"),
      listRoute("/api/v1/approver/submissions"),
      listRoute("/api/v1/me/committees"),
      route("GET", "/api/v1/topics/form-options", () =>
        jsonResponse(topicFormOptions),
      ),
      route(
        "GET",
        /^\/api\/v1\/registrar\/theses\/[^/]+\/actions$/,
        (request) => {
          const match = new URL(request.url).pathname.match(
            /theses\/([^/]+)\/actions$/,
          );
          return jsonResponse({
            thesis_id: match?.[1] ?? "thesis-1",
            thesis_status: thesis.status,
            thesis_version: thesis.version,
            student_id: "student-1",
            student_registrar_user_id: "REG-1",
            degree_codes: ["GINF"],
            terms: [],
            calls: [],
            eligibility: [],
            attempts: [],
            inscription_task: null,
            can_record_eligibility: true,
            can_correct_eligibility: true,
            can_uninscribe: false,
            can_confirm_enrolment: true,
            can_cancel_enrolment: true,
            can_complete_inscription: true,
          });
        },
      ),
      route("GET", "/api/v1/admin/roles", () =>
        jsonResponse({ roles: [] }),
      ),
    ]),
  );
}

export function installStudentTopics(
  items: unknown[],
  extraRoutes: MockRoute[] = [],
) {
  return installTfe(session, [
    listRoute("/api/v1/topics", items),
    ...extraRoutes,
  ]);
}

export function installTeacherTopics(
  items: unknown[],
  extraRoutes: MockRoute[] = [],
) {
  return installTfe(teacherSession, [
    listRoute("/api/v1/topics", items),
    ...extraRoutes,
  ]);
}

export function renderTfe(path = "/topics") {
  return renderRoute(path);
}
