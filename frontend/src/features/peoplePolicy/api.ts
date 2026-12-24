import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";

type StudentTopicRequestAccessRead =
  components["schemas"]["StudentTopicRequestAccessRead"];
type StudentTopicRequestAccessUpdate =
  components["schemas"]["StudentTopicRequestAccessUpdate"];
type TeacherAvailabilityExclusionCreate =
  components["schemas"]["TeacherAvailabilityExclusionCreate"];
type TeacherAvailabilityExclusionUpdate =
  components["schemas"]["TeacherAvailabilityExclusionUpdate"];
type TeacherAvailabilityExclusionList =
  components["schemas"]["TeacherAvailabilityExclusionList"];
type StudentList = components["schemas"]["StudentList"];
type TeacherList = components["schemas"]["TeacherList"];
type TermList = components["schemas"]["TermList"];
type DefenceCallList = components["schemas"]["DefenceCallList"];

export async function listStudentsForPolicy(
  params: {
    search?: string;
    status?: components["schemas"]["RecordStatus"];
    limit?: number;
    offset?: number;
  } = {},
): Promise<StudentList> {
  return unwrap(
    await api.GET("/api/v1/students", {
      params: {
        query: {
          limit: params.limit ?? 100,
          offset: params.offset ?? 0,
          search: params.search || undefined,
          status: params.status,
        },
      },
    }),
  );
}

export async function listTeachersForPolicy(
  params: {
    search?: string;
    status?: components["schemas"]["RecordStatus"];
    limit?: number;
    offset?: number;
  } = {},
): Promise<TeacherList> {
  return unwrap(
    await api.GET("/api/v1/teachers", {
      params: {
        query: {
          limit: params.limit ?? 100,
          offset: params.offset ?? 0,
          search: params.search || undefined,
          status: params.status,
        },
      },
    }),
  );
}

export async function listTermsForPolicy(): Promise<TermList> {
  return unwrap(
    await api.GET("/api/v1/terms", {
      params: { query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function listCallsForPolicy(): Promise<DefenceCallList> {
  return unwrap(
    await api.GET("/api/v1/defence-calls", {
      params: { query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function getStudentTopicRequestAccess(
  studentId: string,
): Promise<StudentTopicRequestAccessRead> {
  return unwrap(
    await api.GET("/api/v1/students/{student_id}/topic-request-access", {
      params: { path: { student_id: studentId } },
    }),
  );
}

export async function updateStudentTopicRequestAccess(
  studentId: string,
  body: StudentTopicRequestAccessUpdate,
): Promise<StudentTopicRequestAccessRead> {
  return unwrap(
    await api.PUT("/api/v1/students/{student_id}/topic-request-access", {
      params: { path: { student_id: studentId } },
      body,
    }),
  );
}

export async function listTeacherAvailability(): Promise<TeacherAvailabilityExclusionList> {
  return unwrap(
    await api.GET("/api/v1/teacher-availability-exclusions", {
      params: { query: { limit: 100, offset: 0 } },
    }),
  );
}

export async function createTeacherAvailability(
  body: TeacherAvailabilityExclusionCreate,
): Promise<components["schemas"]["TeacherAvailabilityExclusionRead"]> {
  return unwrap(
    await api.POST("/api/v1/teacher-availability-exclusions", { body }),
  );
}

export async function updateTeacherAvailability(
  exclusionId: string,
  body: TeacherAvailabilityExclusionUpdate,
): Promise<components["schemas"]["TeacherAvailabilityExclusionRead"]> {
  return unwrap(
    await api.PATCH("/api/v1/teacher-availability-exclusions/{exclusion_id}", {
      params: { path: { exclusion_id: exclusionId } },
      body,
    }),
  );
}

export async function listMyTeacherAvailability(): Promise<TeacherAvailabilityExclusionList> {
  return unwrap(
    await api.GET("/api/v1/me/teacher-availability-exclusions", {
      params: { query: { current_only: true } },
    }),
  );
}
