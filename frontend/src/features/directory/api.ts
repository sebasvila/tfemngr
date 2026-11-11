import { api } from "../../api/client";
import { unwrap, unwrapVoid } from "../../api/request";
import type { components } from "../../api/schema";

type DirectoryPerson = components["schemas"]["DirectoryPersonRead"];
type AccessState = components["schemas"]["AccountAccessState"];
type DisabledReason = components["schemas"]["DisabledReason"];
type PersonRelationship = components["schemas"]["PersonRelationship"];
type PersonCreateRequest = components["schemas"]["PersonCreateRequest"];
type PersonUpdateRequest = components["schemas"]["PersonUpdateRequest"];
type PersonRoleReplaceRequest =
  components["schemas"]["PersonRoleReplaceRequest"];
type StaffProfileUpdate = components["schemas"]["StaffProfileUpdate"];
type TeacherUpdate = components["schemas"]["TeacherUpdate"];
type StudentUpdate = components["schemas"]["StudentUpdate"];
type ExternalPersonUpdate = components["schemas"]["ExternalPersonUpdate"];
type ProfileAddRequest = components["schemas"]["ProfileAddRequest"];

export async function listDirectoryPeople({
  search = "",
  relationship = "",
  state = "",
  limit = 25,
  offset = 0,
}: {
  search?: string;
  relationship?: PersonRelationship | "";
  state?: AccessState | "";
  limit?: number;
  offset?: number;
}) {
  return unwrap(
    await api.GET("/api/v1/admin/people", {
      params: {
        query: {
          search: search || undefined,
          relationship: relationship || undefined,
          state: state || undefined,
          limit,
          offset,
        },
      },
    }),
  );
}

export async function listDirectoryDegrees(limit = 100, offset = 0) {
  return unwrap(
    await api.GET("/api/v1/degrees", {
      params: { query: { limit, offset } },
    }),
  );
}

export async function listDirectoryAreas(limit = 100, offset = 0) {
  return unwrap(
    await api.GET("/api/v1/knowledge-areas", {
      params: { query: { limit, offset } },
    }),
  );
}

export async function listDirectoryRoles() {
  return unwrap(await api.GET("/api/v1/admin/roles"));
}

export async function createPerson(body: PersonCreateRequest) {
  return unwrap(await api.POST("/api/v1/admin/people", { body }));
}

export async function updatePerson(
  personId: string,
  body: PersonUpdateRequest,
) {
  return unwrap(
    await api.PATCH("/api/v1/admin/people/{person_id}", {
      params: { path: { person_id: personId } },
      body,
    }),
  );
}

export async function updateStaffProfile(
  personId: string,
  body: StaffProfileUpdate,
) {
  return unwrap(
    await api.PATCH("/api/v1/admin/people/{person_id}/profiles/STAFF", {
      params: { path: { person_id: personId } },
      body,
    }),
  );
}

export async function updateTeacher(teacherId: string, body: TeacherUpdate) {
  return unwrap(
    await api.PATCH("/api/v1/teachers/{teacher_id}", {
      params: { path: { teacher_id: teacherId } },
      body,
    }),
  );
}

export async function updateStudent(studentId: string, body: StudentUpdate) {
  return unwrap(
    await api.PATCH("/api/v1/students/{student_id}", {
      params: { path: { student_id: studentId } },
      body,
    }),
  );
}

export async function updateExternalPerson(
  externalPersonId: string,
  body: ExternalPersonUpdate,
) {
  return unwrap(
    await api.PATCH("/api/v1/external-persons/{person_id}", {
      params: { path: { person_id: externalPersonId } },
      body,
    }),
  );
}

export async function replacePersonRoles(
  personId: string,
  body: PersonRoleReplaceRequest,
) {
  return unwrap(
    await api.PUT("/api/v1/admin/people/{person_id}/roles", {
      params: { path: { person_id: personId } },
      body,
    }),
  );
}

export async function addPersonProfile(
  personId: string,
  body: ProfileAddRequest,
): Promise<DirectoryPerson> {
  return unwrap(
    await api.POST("/api/v1/admin/people/{person_id}/profiles", {
      params: { path: { person_id: personId } },
      body,
    }),
  );
}

export async function changeProfileStatus(
  personId: string,
  kind: PersonRelationship,
  status: "ACTIVE" | "DISABLED",
  version: number,
): Promise<DirectoryPerson> {
  return unwrap(
    await api.POST(
      status === "ACTIVE"
        ? "/api/v1/admin/people/{person_id}/profiles/{kind}/enable"
        : "/api/v1/admin/people/{person_id}/profiles/{kind}/disable",
      {
        params: { path: { person_id: personId, kind } },
        body: { version },
      },
    ),
  );
}

export async function sendFirstLogin(personId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/admin/people/{person_id}/first-login", {
      params: { path: { person_id: personId } },
    }),
  );
}

export async function enableAccess(personId: string, version: number) {
  return unwrap(
    await api.POST("/api/v1/admin/people/{person_id}/access/enable", {
      params: { path: { person_id: personId } },
      body: { version, mode: "FIRST_LOGIN" },
    }),
  );
}

export async function disableAccess(
  personId: string,
  reason: DisabledReason,
  version: number,
) {
  return unwrap(
    await api.POST("/api/v1/admin/people/{person_id}/access/disable", {
      params: { path: { person_id: personId } },
      body: { reason, version },
    }),
  );
}

export async function issueTemporaryPassword(personId: string) {
  return unwrap(
    await api.POST("/api/v1/admin/people/{person_id}/temporary-password", {
      params: { path: { person_id: personId } },
    }),
  );
}

export async function resetUserMfa(userId: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/admin/users/{user_id}/reset-mfa", {
      params: { path: { user_id: userId } },
    }),
  );
}

export async function setMfaRequirement(
  personId: string,
  required: boolean,
  version: number,
) {
  return unwrap(
    await api.PUT("/api/v1/admin/people/{person_id}/mfa-requirement", {
      params: { path: { person_id: personId } },
      body: { required, version },
    }),
  );
}
