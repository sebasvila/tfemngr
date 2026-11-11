import { describe, expect, it } from "vitest";

import type { components } from "../../api/schema";
import { makeDirectoryPerson, makeUserForRole } from "../../test/fixtures";
import {
  accountOptionalRoles,
  baselineRoles,
  canManagePerson,
  creationRoleScopeMissing,
  draftRolesFor,
  editRoleScopeMissing,
  hasActiveInternalProfile,
  hasMfaEligibleProfile,
  missingProfileKinds,
  personRelationships,
  sameStrings,
} from "./directoryRules";

type Account = components["schemas"]["DirectoryAccountRead"];

function account(
  roles: components["schemas"]["Role"][] = [],
  overrides: Partial<Account> = {},
): Account {
  return {
    access_expires_at: null,
    disabled_at: null,
    disabled_reason: null,
    is_last_active_superuser: false,
    last_login_at: null,
    login_id: "directory-user",
    mfa_enabled: false,
    mfa_required: false,
    role_grants: [],
    roles,
    state: "ACTIVE",
    user_id: "user-directory",
    version: 1,
    ...overrides,
  };
}

describe("directory rules", () => {
  it("reads active profiles first and falls back to legacy profile objects", () => {
    const person = makeDirectoryPerson({
      profiles: [
        { kind: "STAFF", status: "ACTIVE", version: 1 },
        { kind: "TEACHER", status: "DISABLED", version: 1 },
      ],
      staff: {
        id: "staff-1",
        position: null,
        organisational_unit: null,
        employee_id: null,
        status: "ACTIVE",
        version: 1,
      },
      teacher: {
        id: "teacher-1",
        department: null,
        employee_id: null,
        full_time: true,
        area_ids: [],
        degree_ids: [],
        status: "ACTIVE",
        version: 1,
      },
    });
    expect(personRelationships(person)).toEqual(["STAFF"]);
    expect(baselineRoles(person)).toEqual(["CLERK_PLAIN"]);
    expect(baselineRoles(person, { TEACHER: "ACTIVE" })).toEqual([
      "CLERK_PLAIN",
      "TEACHER",
    ]);

    const legacy = makeDirectoryPerson({
      profiles: [],
      teacher: person.teacher,
    });
    expect(personRelationships(legacy)).toEqual(["TEACHER"]);
    expect(baselineRoles(legacy)).toEqual(["TEACHER"]);
  });

  it("lists only the profiles that can still be added", () => {
    const staff = makeDirectoryPerson({
      staff: {
        id: "staff-1",
        position: null,
        organisational_unit: null,
        employee_id: null,
        status: "ACTIVE",
        version: 1,
      },
    });
    expect(missingProfileKinds(staff)).toEqual(["TEACHER", "STUDENT"]);
    expect(missingProfileKinds(makeDirectoryPerson())).toEqual([
      "STAFF",
      "TEACHER",
      "STUDENT",
      "EXTERNAL",
    ]);
    expect(
      missingProfileKinds(
        makeDirectoryPerson({
          external: {
            id: "external-1",
            organisation: "External Labs",
            notes: null,
            status: "ACTIVE",
            version: 1,
          },
        }),
      ),
    ).toEqual([]);
  });

  it("keeps internal and MFA eligibility tied to active profiles", () => {
    const person = makeDirectoryPerson({
      profiles: [
        { kind: "STAFF", status: "ACTIVE", version: 1 },
        { kind: "TEACHER", status: "DISABLED", version: 1 },
      ],
    });
    expect(hasActiveInternalProfile(person)).toBe(true);
    expect(hasMfaEligibleProfile(person)).toBe(true);

    const student = makeDirectoryPerson({
      profiles: [{ kind: "STUDENT", status: "ACTIVE", version: 1 }],
    });
    expect(hasActiveInternalProfile(student)).toBe(true);
    expect(hasMfaEligibleProfile(student)).toBe(false);
    expect(
      hasActiveInternalProfile(
        makeDirectoryPerson({
          profiles: [{ kind: "STAFF", status: "DISABLED", version: 1 }],
        }),
      ),
    ).toBe(false);
  });

  it("limits management of privileged accounts", () => {
    const admin = makeUserForRole("CLERK_ADMIN");
    const superuser = makeUserForRole("SUPERUSER");
    expect(
      canManagePerson(admin, makeDirectoryPerson({ account: account(["TEACHER"]) })),
    ).toBe(true);
    expect(
      canManagePerson(admin, makeDirectoryPerson({ account: account(["SUPERUSER"]) })),
    ).toBe(false);
    expect(canManagePerson(admin, makeDirectoryPerson({ account: null }))).toBe(
      false,
    );
    expect(
      canManagePerson(
        makeUserForRole("TEACHER"),
        makeDirectoryPerson({ account: account(["TEACHER"]) }),
      ),
    ).toBe(false);
    expect(
      canManagePerson(superuser, makeDirectoryPerson({ account: account(["SUPERUSER"]) })),
    ).toBe(true);
  });

  it("filters optional roles by profile kind and validates degree scopes", () => {
    const person = makeDirectoryPerson({
      account: account(["SUPERUSER", "DEGREE_COORDINATOR"], {
        role_grants: [
          { role: "SUPERUSER", degree_ids: [] },
          { role: "DEGREE_COORDINATOR", degree_ids: ["degree-1"] },
        ],
      }),
    });
    expect(accountOptionalRoles(person, "STAFF")).toEqual(["SUPERUSER"]);
    expect(accountOptionalRoles(person, "TEACHER")).toEqual(["DEGREE_COORDINATOR"]);
    expect(draftRolesFor(["TEACHER", "VICEDEAN"], "TEACHER")).toEqual(["VICEDEAN"]);
    expect(
      creationRoleScopeMissing(["DEGREE_COORDINATOR"], {}),
    ).toBe(true);
    expect(
      creationRoleScopeMissing(["DEGREE_COORDINATOR"], {
        DEGREE_COORDINATOR: ["degree-1"],
      }),
    ).toBe(false);
    expect(editRoleScopeMissing("ACTIVE", ["DEGREE_COORDINATOR"], {})).toBe(true);
    expect(editRoleScopeMissing("DISABLED", ["DEGREE_COORDINATOR"], {})).toBe(false);
    expect(editRoleScopeMissing(null, ["DEGREE_COORDINATOR"], {})).toBe(false);
  });

  it("compares scope lists by position and length", () => {
    expect(sameStrings(["a", "b"], ["a", "b"])).toBe(true);
    expect(sameStrings(["a", "b"], ["b", "a"])).toBe(false);
    expect(sameStrings(["a"], ["a", "b"])).toBe(false);
  });
});
