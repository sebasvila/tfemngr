import type { components } from "../../api/schema";
import { hasAdminRole, isSuperuser, type Role, type UserRead } from "../../auth/session";
import type { TranslationKey } from "../../i18n/resources";

export type DirectoryPerson = components["schemas"]["DirectoryPersonRead"];
export type PersonRelationship = components["schemas"]["PersonRelationship"];
export type AccessState = components["schemas"]["AccountAccessState"];
export type DisabledReason = components["schemas"]["DisabledReason"];
export type DirectoryDegree = components["schemas"]["DegreeRead"];
export type DirectoryArea = components["schemas"]["KnowledgeAreaRead"];
export type RoleOption = components["schemas"]["RoleOption"];

export type DirectoryAccountAction = {
  kind: "resetMfa" | "tempPassword";
  person: DirectoryPerson;
};

export const PAGE_SIZE = 25;

export const STATE_KEYS: Record<AccessState, TranslationKey> = {
  NO_ACCOUNT: "directory.state.NO_ACCOUNT",
  FIRST_LOGIN_PENDING: "directory.state.FIRST_LOGIN_PENDING",
  PASSWORD_CHANGE_REQUIRED: "directory.state.PASSWORD_CHANGE_REQUIRED",
  ACTIVE: "directory.state.ACTIVE",
  DISABLED: "directory.state.DISABLED",
};

export const OPTIONAL_ROLES = new Set([
  "SUPERUSER",
  "CLERK_ADMIN",
  "VICEDEAN",
  "DEGREE_COORDINATOR",
]);

export const ROLE_PROFILE_TYPE: Partial<Record<Role, PersonRelationship>> = {
  SUPERUSER: "STAFF",
  CLERK_ADMIN: "STAFF",
  VICEDEAN: "TEACHER",
  DEGREE_COORDINATOR: "TEACHER",
};

export const RELATIONSHIP_KEYS: Record<PersonRelationship, TranslationKey> = {
  TEACHER: "directory.relationship.TEACHER",
  STUDENT: "directory.relationship.STUDENT",
  EXTERNAL: "directory.relationship.EXTERNAL",
  STAFF: "directory.relationship.STAFF",
};

export const REASON_KEYS: Record<DisabledReason, TranslationKey> = {
  TFE_ENDED: "directory.reason.TFE_ENDED",
  LEFT_UNIVERSITY: "directory.reason.LEFT_UNIVERSITY",
  LEAVE: "directory.reason.LEAVE",
  SECURITY: "directory.reason.SECURITY",
  ADMINISTRATIVE: "directory.reason.ADMINISTRATIVE",
};

export function sameStrings(
  left: readonly string[],
  right: readonly string[],
): boolean {
  return (
    left.length === right.length &&
    left.every((value, index) => value === right[index])
  );
}

export function activeProfileKinds(
  person: DirectoryPerson,
  statuses?: Partial<Record<PersonRelationship, "ACTIVE" | "DISABLED">>,
): Set<PersonRelationship> {
  if (person.profiles && person.profiles.length > 0) {
    return new Set(
      person.profiles
        .filter(
          (profile) => (statuses?.[profile.kind] ?? profile.status) === "ACTIVE",
        )
        .map((profile) => profile.kind),
    );
  }
  const active = new Set<PersonRelationship>();
  if (person.staff) active.add("STAFF");
  if (person.teacher) active.add("TEACHER");
  if (person.student) active.add("STUDENT");
  if (person.external) active.add("EXTERNAL");
  return active;
}

export function baselineRoles(
  person: DirectoryPerson,
  statuses?: Partial<Record<PersonRelationship, "ACTIVE" | "DISABLED">>,
): Role[] {
  const active = activeProfileKinds(person, statuses);
  const roles: Role[] = [];
  if (active.has("STAFF")) roles.push("CLERK_PLAIN");
  if (active.has("TEACHER")) roles.push("TEACHER");
  if (active.has("STUDENT")) roles.push("STUDENT");
  return roles;
}

export function personRelationships(
  person: DirectoryPerson,
): PersonRelationship[] {
  if (person.profiles && person.profiles.length > 0) {
    return person.profiles
      .filter((profile) => profile.status === "ACTIVE")
      .map((profile) => profile.kind);
  }
  const values: PersonRelationship[] = [];
  if (person.staff) values.push("STAFF");
  if (person.teacher) values.push("TEACHER");
  if (person.student) values.push("STUDENT");
  if (person.external) values.push("EXTERNAL");
  return values;
}

export function missingProfileKinds(
  person: DirectoryPerson,
): PersonRelationship[] {
  const missing: PersonRelationship[] = [];
  if (!person.external) {
    if (!person.staff) missing.push("STAFF");
    if (!person.teacher) missing.push("TEACHER");
    if (!person.student) missing.push("STUDENT");
    if (!person.staff && !person.teacher && !person.student) {
      missing.push("EXTERNAL");
    }
  }
  return missing;
}

export function hasActiveInternalProfile(person: DirectoryPerson): boolean {
  return (person.profiles ?? []).some(
    (profile) =>
      (profile.kind === "STAFF" ||
        profile.kind === "TEACHER" ||
        profile.kind === "STUDENT") &&
      profile.status === "ACTIVE",
  );
}

export function hasMfaEligibleProfile(person: DirectoryPerson): boolean {
  return (person.profiles ?? []).some(
    (profile) =>
      (profile.kind === "STAFF" || profile.kind === "TEACHER") &&
      profile.status === "ACTIVE",
  );
}

export function canManagePerson(
  actor: UserRead,
  person: DirectoryPerson,
): boolean {
  if (isSuperuser(actor)) return true;
  if (!hasAdminRole(actor) || !person.account) return false;
  return !person.account.roles.some(
    (role) => role === "SUPERUSER" || role === "CLERK_ADMIN",
  );
}

export function accountOptionalRoles(
  person: DirectoryPerson | null,
  kind: PersonRelationship,
): Role[] {
  return (person?.account?.role_grants ?? [])
    .map((grant) => grant.role)
    .filter(
      (role) => OPTIONAL_ROLES.has(role) && ROLE_PROFILE_TYPE[role] === kind,
    );
}

export function draftRolesFor(roles: readonly Role[], kind: PersonRelationship): Role[] {
  return roles.filter((role) => ROLE_PROFILE_TYPE[role] === kind);
}

export function editRoleScopeMissing(
  teacherStatus: "ACTIVE" | "DISABLED" | null,
  roles: readonly Role[],
  scopes: Record<string, string[]>,
): boolean {
  return (
    teacherStatus === "ACTIVE" &&
    roles.includes("DEGREE_COORDINATOR") &&
    (scopes.DEGREE_COORDINATOR ?? []).length === 0
  );
}

export function creationRoleScopeMissing(
  roles: readonly Role[],
  scopes: Record<string, string[]>,
): boolean {
  return (
    roles.includes("DEGREE_COORDINATOR") &&
    (scopes.DEGREE_COORDINATOR ?? []).length === 0
  );
}
