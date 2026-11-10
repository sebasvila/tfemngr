import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Fragment, type FormEvent, useEffect, useRef, useState } from "react";

import { api, ApiRequestError, isApiProblem, isStaleVersionError } from "../api/client";
import type { components } from "../api/schema";
import { hasAdminRole, isSuperuser, useAuth, type Role, type UserRead } from "../auth/session";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { useDialogFocus } from "../components/useDialogFocus";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { sortDirectoryPeople } from "./directoryOrder";
import { ROLE_LABEL_KEYS } from "../i18n/roles";
import { formatSchoolDateTime } from "../i18n/format";
import type { TranslationKey } from "../i18n/resources";
import { LocalizedError } from "../errors";

type DirectoryList = components["schemas"]["DirectoryPersonList"];
type DirectoryPerson = components["schemas"]["DirectoryPersonRead"];
type RoleList = components["schemas"]["RoleList"];
type DegreeList = components["schemas"]["DegreeList"];
type AreaList = components["schemas"]["KnowledgeAreaList"];
type PersonRelationship = components["schemas"]["PersonRelationship"];
type AccessState = components["schemas"]["AccountAccessState"];
type DisabledReason = components["schemas"]["DisabledReason"];

const PAGE_SIZE = 25;

const STATE_KEYS: Record<AccessState, TranslationKey> = {
  NO_ACCOUNT: "directory.state.NO_ACCOUNT",
  FIRST_LOGIN_PENDING: "directory.state.FIRST_LOGIN_PENDING",
  PASSWORD_CHANGE_REQUIRED: "directory.state.PASSWORD_CHANGE_REQUIRED",
  ACTIVE: "directory.state.ACTIVE",
  DISABLED: "directory.state.DISABLED",
};

const OPTIONAL_ROLES = new Set([
  "SUPERUSER",
  "CLERK_ADMIN",
  "VICEDEAN",
  "DEGREE_COORDINATOR",
]);

const ROLE_PROFILE_TYPE: Partial<Record<Role, PersonRelationship>> = {
  SUPERUSER: "STAFF",
  CLERK_ADMIN: "STAFF",
  VICEDEAN: "TEACHER",
  DEGREE_COORDINATOR: "TEACHER",
};

function sameStrings(left: readonly string[], right: readonly string[]): boolean {
  return left.length === right.length && left.every((value, index) => value === right[index]);
}

function activeProfileKinds(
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

function baselineRoles(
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

const RELATIONSHIP_KEYS: Record<PersonRelationship, TranslationKey> = {
  TEACHER: "directory.relationship.TEACHER",
  STUDENT: "directory.relationship.STUDENT",
  EXTERNAL: "directory.relationship.EXTERNAL",
  STAFF: "directory.relationship.STAFF",
};

const REASON_KEYS: Record<DisabledReason, TranslationKey> = {
  TFE_ENDED: "directory.reason.TFE_ENDED",
  LEFT_UNIVERSITY: "directory.reason.LEFT_UNIVERSITY",
  LEAVE: "directory.reason.LEAVE",
  SECURITY: "directory.reason.SECURITY",
  ADMINISTRATIVE: "directory.reason.ADMINISTRATIVE",
};

function requestError(status: number, error: unknown): ApiRequestError {
  return new ApiRequestError(status, isApiProblem(error) ? error : undefined);
}

function personRelationships(person: DirectoryPerson): PersonRelationship[] {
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

function missingProfileKinds(person: DirectoryPerson): PersonRelationship[] {
  const missing: PersonRelationship[] = [];
  if (!person.external) {
    if (!person.staff) missing.push("STAFF");
    if (!person.teacher) missing.push("TEACHER");
    if (!person.student) missing.push("STUDENT");
    if (!person.staff && !person.teacher && !person.student) missing.push("EXTERNAL");
  }
  return missing;
}

function hasActiveInternalProfile(person: DirectoryPerson): boolean {
  return (person.profiles ?? []).some(
    (profile) =>
      (profile.kind === "STAFF" || profile.kind === "TEACHER" || profile.kind === "STUDENT") &&
      profile.status === "ACTIVE",
  );
}

function hasMfaEligibleProfile(person: DirectoryPerson): boolean {
  return (person.profiles ?? []).some(
    (profile) =>
      (profile.kind === "STAFF" || profile.kind === "TEACHER") &&
      profile.status === "ACTIVE",
  );
}

function canManagePerson(actor: UserRead, person: DirectoryPerson): boolean {
  if (isSuperuser(actor)) return true;
  if (!hasAdminRole(actor) || !person.account) return false;
  return !person.account.roles.some(
    (role) => role === "SUPERUSER" || role === "CLERK_ADMIN",
  );
}

export function DirectoryPage() {
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [relationshipFilter, setRelationshipFilter] = useState<PersonRelationship | "">("");
  const [stateFilter, setStateFilter] = useState<AccessState | "">("");
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [temporaryPassword, setTemporaryPassword] = useState<{
    email: string;
    password: string;
  } | null>(null);
  const [copyState, setCopyState] = useState<"idle" | "copied" | "failed">("idle");
  const temporaryPasswordInput = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [createTab, setCreateTab] = useState<"identity" | "profile" | "responsibilities">("identity");

  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [idCard, setIdCard] = useState("");
  const [loginId, setLoginId] = useState("");
  const [relationship, setRelationship] = useState<PersonRelationship>("TEACHER");
  const [fullTime, setFullTime] = useState(true);
  const [areaIds, setAreaIds] = useState<string[]>([]);
  const [degreeIds, setDegreeIds] = useState<string[]>([]);
  const [staffPosition, setStaffPosition] = useState("");
  const [staffUnit, setStaffUnit] = useState("");
  const [staffEmployeeId, setStaffEmployeeId] = useState("");
  const [registrar, setRegistrar] = useState("");
  const [studentDegree, setStudentDegree] = useState("");
  const [organisation, setOrganisation] = useState("");
  const [notes, setNotes] = useState("");
  const [selectedRoles, setSelectedRoles] = useState<Role[]>([]);
  const [roleScopes, setRoleScopes] = useState<Record<string, string[]>>({});

  const [editing, setEditing] = useState<DirectoryPerson | null>(null);
  const createDrawerRef = useRef<HTMLElement>(null);
  const editDrawerRef = useRef<HTMLElement>(null);
  const temporaryPasswordRef = useRef<HTMLElement>(null);
  useDialogFocus({
    active: createOpen,
    containerRef: createDrawerRef,
    onClose: () => setCreateOpen(false),
  });
  useDialogFocus({
    active: Boolean(editing),
    containerRef: editDrawerRef,
    onClose: () => setEditing(null),
  });
  useDialogFocus({
    active: Boolean(temporaryPassword),
    containerRef: temporaryPasswordRef,
    onClose: closeTemporaryPassword,
  });
  const [editFirstName, setEditFirstName] = useState("");
  const [editLastName, setEditLastName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editIdCard, setEditIdCard] = useState("");
  const [editVersion, setEditVersion] = useState(1);
  const [editRoles, setEditRoles] = useState<Role[]>([]);
  const [editScopes, setEditScopes] = useState<Record<string, string[]>>({});
  const [editAccountVersion, setEditAccountVersion] = useState(1);
  const [editStaffPosition, setEditStaffPosition] = useState("");
  const [editStaffUnit, setEditStaffUnit] = useState("");
  const [editStaffEmployeeId, setEditStaffEmployeeId] = useState("");
  const [editFullTime, setEditFullTime] = useState(true);
  const [editAreaIds, setEditAreaIds] = useState<string[]>([]);
  const [editDegreeIds, setEditDegreeIds] = useState<string[]>([]);
  const [editRegistrar, setEditRegistrar] = useState("");
  const [editStudentDegree, setEditStudentDegree] = useState("");
  const [editOrganisation, setEditOrganisation] = useState("");
  const [editNotes, setEditNotes] = useState("");
  const [addKind, setAddKind] = useState<PersonRelationship>("STAFF");
  const [addOrganisation, setAddOrganisation] = useState("");
  const [addStudentDegree, setAddStudentDegree] = useState("");
  const [editStatuses, setEditStatuses] = useState<Record<string, "ACTIVE" | "DISABLED">>({});
  const [editTab, setEditTab] = useState<"identity" | "profiles" | "responsibilities">("identity");
  const [disableReason, setDisableReason] = useState<DisabledReason>("ADMINISTRATIVE");
  const [disableTarget, setDisableTarget] = useState<DirectoryPerson | null>(null);
  const [accountAction, setAccountAction] = useState<{
    kind: "resetMfa" | "tempPassword";
    person: DirectoryPerson;
  } | null>(null);

  const actor: UserRead | null = session?.user ?? null;
  const canManage = actor ? hasAdminRole(actor) : false;
  const superuser = actor ? isSuperuser(actor) : false;

  const peopleQuery = useQuery({
    queryKey: ["directory", "people", search, relationshipFilter, stateFilter, offset],
    queryFn: async () => {
      const { data, error: problem, response } = await api.GET("/api/v1/admin/people", {
        params: {
          query: {
            search: search || undefined,
            relationship: relationshipFilter || undefined,
            state: stateFilter || undefined,
            limit: PAGE_SIZE,
            offset,
          },
        },
      });
      if (!data) throw requestError(response.status, problem);
      return data as DirectoryList;
    },
  });

  const degreesQuery = useQuery({
    queryKey: ["reference", "degrees", "directory"],
    queryFn: async () => {
      const { data, error: problem, response } = await api.GET("/api/v1/degrees", {
        params: { query: { limit: 100, offset: 0 } },
      });
      if (!data) throw requestError(response.status, problem);
      return data as DegreeList;
    },
  });

  const areasQuery = useQuery({
    queryKey: ["reference", "knowledge-areas", "directory"],
    queryFn: async () => {
      const { data, error: problem, response } = await api.GET("/api/v1/knowledge-areas", {
        params: { query: { limit: 100, offset: 0 } },
      });
      if (!data) throw requestError(response.status, problem);
      return data as AreaList;
    },
  });

  const rolesQuery = useQuery({
    queryKey: ["admin", "roles", "directory"],
    enabled: canManage,
    queryFn: async () => {
      const { data, error: problem, response } = await api.GET("/api/v1/admin/roles");
      if (!data) throw requestError(response.status, problem);
      return data as RoleList;
    },
  });

  useEffect(() => {
    if (!createOpen && !editing) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setCreateOpen(false);
        setEditing(null);
      }
    };
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [createOpen, editing]);

  useEffect(() => {
    if (!createOpen && !editing && !disableTarget && !accountAction && !temporaryPassword) return;
    const previousBodyOverflow = document.body.style.overflow;
    const previousHtmlOverflow = document.documentElement.style.overflow;
    document.body.style.overflow = "hidden";
    document.documentElement.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previousBodyOverflow;
      document.documentElement.style.overflow = previousHtmlOverflow;
    };
  }, [createOpen, editing, disableTarget, accountAction, temporaryPassword]);

  if (!session || !actor) return null;

  const degrees = degreesQuery.data?.items ?? [];
  const singleDegrees = degrees.filter((degree) => degree.kind === "SINGLE");
  const areas = areasQuery.data?.items ?? [];
  const roleOptions = (rolesQuery.data?.roles ?? []).filter((option) => option.grantable);
  const roleLabel = new Map(
    roleOptions.map((option) => [option.value, t(ROLE_LABEL_KEYS[option.value])]),
  );
  const degreeLabel = new Map(degrees.map((degree) => [degree.id, degree.code]));

  function accountOptionalRoles(kind: PersonRelationship): Role[] {
    return (editing?.account?.role_grants ?? [])
      .map((grant) => grant.role)
      .filter(
        (role) =>
          OPTIONAL_ROLES.has(role) && ROLE_PROFILE_TYPE[role] === kind,
      );
  }

  function draftRolesFor(kind: PersonRelationship): Role[] {
    return editRoles.filter((role) => ROLE_PROFILE_TYPE[role] === kind);
  }

  function removeDraftRolesFor(kind: PersonRelationship): void {
    const removed = draftRolesFor(kind);
    setEditRoles((current) =>
      current.filter((role) => ROLE_PROFILE_TYPE[role] !== kind),
    );
    setEditScopes((current) => {
      const next = { ...current };
      for (const role of removed) {
        delete next[role];
      }
      return next;
    });
  }
  const degreeName = new Map(degrees.map((degree) => [degree.id, degree.name]));

  const responsibilityOptions = roleOptions.filter((option) => {
    if (relationship === "TEACHER") {
      return option.value === "VICEDEAN" || option.value === "DEGREE_COORDINATOR";
    }
    if (relationship === "STAFF") {
      return option.value === "SUPERUSER" || option.value === "CLERK_ADMIN";
    }
    return false;
  });

  function identityChanged(): boolean {
    if (!editing) return false;
    return (
      editFirstName !== editing.first_name ||
      editLastName !== editing.last_name ||
      editEmail !== (editing.email ?? "") ||
      editIdCard !== (editing.id_card_number ?? "")
    );
  }

  function profileChanged(kind: PersonRelationship): boolean {
    if (!editing) return false;
    if (kind === "STAFF" && editing.staff) {
      return (
        editStaffPosition !== (editing.staff.position ?? "") ||
        editStaffUnit !== (editing.staff.organisational_unit ?? "") ||
        editStaffEmployeeId !== (editing.staff.employee_id ?? "")
      );
    }
    if (kind === "TEACHER" && editing.teacher) {
      return (
        editFullTime !== editing.teacher.full_time ||
        !sameStrings([...editAreaIds].sort(), [...editing.teacher.area_ids].sort()) ||
        !sameStrings([...editDegreeIds].sort(), [...editing.teacher.degree_ids].sort())
      );
    }
    if (kind === "STUDENT" && editing.student) {
      return (
        editRegistrar !== (editing.student.registrar_user_id ?? "") ||
        editStudentDegree !== editing.student.degree_id
      );
    }
    if (kind === "EXTERNAL" && editing.external) {
      return (
        editOrganisation !== (editing.external.organisation ?? "") ||
        editNotes !== (editing.external.notes ?? "")
      );
    }
    return false;
  }

  function statusChanged(kind: PersonRelationship): boolean {
    if (!editing) return false;
    const profile = (editing.profiles ?? []).find((item) => item.kind === kind);
    return Boolean(profile && (editStatuses[kind] ?? profile.status) !== profile.status);
  }

  function effectiveProfileStatus(kind: PersonRelationship): "ACTIVE" | "DISABLED" | null {
    if (!editing) return null;
    const profile = (editing.profiles ?? []).find((item) => item.kind === kind);
    return editStatuses[kind] ?? (profile?.status ?? null);
  }

  function effectiveActiveInternalProfiles(): number {
    return (["STAFF", "TEACHER", "STUDENT"] as const).filter(
      (kind) => effectiveProfileStatus(kind) === "ACTIVE",
    ).length;
  }

  function canDisableProfile(kind: PersonRelationship): boolean {
    if (!editing || kind === "EXTERNAL") return false;
    if (effectiveProfileStatus(kind) !== "ACTIVE") return false;
    if (effectiveActiveInternalProfiles() <= 1) return false;
    return !(kind === "STAFF" && Boolean(editing.account?.is_last_active_superuser));
  }

  function profileDisableBlockedReason(kind: PersonRelationship): TranslationKey | null {
    if (!editing || effectiveProfileStatus(kind) !== "ACTIVE") return null;
    if (kind === "STAFF" && editing.account?.is_last_active_superuser) {
      return "directory.profileDisableBlockedLastSuperuser";
    }
    if (effectiveActiveInternalProfiles() <= 1) {
      return editing.account && editing.account.state !== "DISABLED"
        ? "directory.profileDisableBlockedLastActiveAccount"
        : "directory.profileDisableBlockedLastActive";
    }
    return null;
  }

  function editRoleScopeMissing(): boolean {
    return (
      effectiveProfileStatus("TEACHER") === "ACTIVE" &&
      editRoles.includes("DEGREE_COORDINATOR") &&
      (editScopes.DEGREE_COORDINATOR ?? []).length === 0
    );
  }

  function creationRoleScopeMissing(): boolean {
    return (
      selectedRoles.includes("DEGREE_COORDINATOR") &&
      (roleScopes.DEGREE_COORDINATOR ?? []).length === 0
    );
  }

  function addProfileBlocked(): boolean {
    if (addKind === "STUDENT") return !addStudentDegree;
    if (addKind === "EXTERNAL") return !addOrganisation.trim();
    return false;
  }

  function rolesChanged(): boolean {
    if (!editing?.account) return false;
    const original = new Map(
      editing.account.role_grants
        .filter((grant) => OPTIONAL_ROLES.has(grant.role))
        .map((grant) => [
          grant.role,
          [...(grant.degree_ids ?? [])].sort(),
        ]),
    );
    const next = new Map(
      editRoles.map((role) => [role, [...(editScopes[role] ?? [])].sort()]),
    );
    if (original.size !== next.size) return true;
    for (const [role, scopes] of next) {
      if (!original.has(role) || !sameStrings(original.get(role) ?? [], scopes)) return true;
    }
    return false;
  }

  function hasEditChanges(): boolean {
    return (
      identityChanged() ||
      profileChanged("STAFF") ||
      profileChanged("TEACHER") ||
      profileChanged("STUDENT") ||
      profileChanged("EXTERNAL") ||
      statusChanged("STAFF") ||
      statusChanged("TEACHER") ||
      statusChanged("STUDENT") ||
      rolesChanged()
    );
  }

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["directory"] });
  }

  async function savePerson(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing || !hasEditChanges() || editRoleScopeMissing()) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    let current = editing;
    const versions = new Map<PersonRelationship, number>(
      (editing.profiles ?? []).map((profile) => [profile.kind, profile.version]),
    );
    try {
      if (identityChanged()) {
        const response = await api.PATCH("/api/v1/admin/people/{person_id}", {
          params: { path: { person_id: editing.id } },
          body: {
            first_name: editFirstName,
            last_name: editLastName,
            email: editEmail,
            id_card_number: editIdCard,
            version: editVersion,
          },
        });
        if (!response.data) throw requestError(response.response.status, response.error);
        current = response.data;
      }

      if (editing.staff && profileChanged("STAFF")) {
        const response = await api.PATCH("/api/v1/admin/people/{person_id}/profiles/STAFF", {
          params: { path: { person_id: editing.id } },
          body: {
            position: editStaffPosition || null,
            organisational_unit: editStaffUnit || null,
            employee_id: editStaffEmployeeId || null,
            version: editing.staff.version,
          },
        });
        if (!response.data) throw requestError(response.response.status, response.error);
        current = response.data;
        if (current.staff) versions.set("STAFF", current.staff.version);
      }

      if (editing.teacher && profileChanged("TEACHER")) {
        const response = await api.PATCH("/api/v1/teachers/{teacher_id}", {
          params: { path: { teacher_id: editing.teacher.id } },
          body: {
            full_time: editFullTime,
            area_ids: editAreaIds,
            degree_ids: editDegreeIds,
            version: editing.teacher?.version ?? 1,
          },
        });
        if (!response.data) throw requestError(response.response.status, response.error);
        versions.set("TEACHER", response.data.version);
      }

      if (editing.student && profileChanged("STUDENT")) {
        const response = await api.PATCH("/api/v1/students/{student_id}", {
          params: { path: { student_id: editing.student.id } },
          body: {
            registrar_user_id: editRegistrar || null,
            degree_id: editStudentDegree,
            version: editing.student?.version ?? 1,
          },
        });
        if (!response.data) throw requestError(response.response.status, response.error);
        versions.set("STUDENT", response.data.version);
      }

      if (editing.external && profileChanged("EXTERNAL")) {
        const response = await api.PATCH("/api/v1/external-persons/{person_id}", {
          params: { path: { person_id: editing.external.id } },
          body: {
            organisation: editOrganisation || null,
            notes: editNotes || null,
            version: editing.external?.version ?? 1,
          },
        });
        if (!response.data) throw requestError(response.response.status, response.error);
        versions.set("EXTERNAL", response.data.version);
      }

      const statusKinds = ["STAFF", "TEACHER", "STUDENT"] as const;
      const enabledKinds = statusKinds.filter(
        (kind) => statusChanged(kind) && editStatuses[kind] === "ACTIVE",
      );
      const disabledKinds = statusKinds.filter(
        (kind) => statusChanged(kind) && editStatuses[kind] === "DISABLED",
      );
      for (const kind of [...enabledKinds, ...disabledKinds]) {
        const desired = editStatuses[kind];
        const profile = (current.profiles ?? []).find((item) => item.kind === kind);
        if (!desired || !profile) continue;
        const response = await api.POST(
          desired === "ACTIVE"
            ? "/api/v1/admin/people/{person_id}/profiles/{kind}/enable"
            : "/api/v1/admin/people/{person_id}/profiles/{kind}/disable",
          {
            params: { path: { person_id: editing.id, kind } },
            body: {
              version: versions.get(kind) ?? profile.version,
            },
          },
        );
        if (!response.data) throw requestError(response.response.status, response.error);
        current = response.data;
        for (const updated of current.profiles ?? []) {
          versions.set(updated.kind, updated.version);
        }
      }

      if (rolesChanged() && current.account) {
        const grants = editRoles.map((role) => ({
          role,
          degree_ids: role === "DEGREE_COORDINATOR" ? (editScopes[role] ?? []) : [],
        }));
        const response = await api.PUT("/api/v1/admin/people/{person_id}/roles", {
          params: { path: { person_id: editing.id } },
          body: { grants, version: current.account?.version ?? editAccountVersion },
        });
        if (!response.data) throw requestError(response.response.status, response.error);
        current = response.data;
      }

      setNotice(t("directory.personUpdated", { name: current.display_name }));
      setEditing(null);
      await refresh();
    } catch (caught) {
      if (isStaleVersionError(caught)) setEditing(null);
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.personUpdateFailed")));
      await refresh();
    } finally {
      setBusy(false);
    }
  }

  function openCreateDrawer() {
    setCreateTab("identity");
    setError(null);
    setCreateOpen(true);
  }

  async function createPerson(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const missingIdentity = !firstName.trim() || !lastName.trim() || !email.trim();
    const missingProfile =
      (relationship === "STUDENT" && !studentDegree) ||
      (relationship === "EXTERNAL" && !organisation.trim());
    const missingRoleScope = creationRoleScopeMissing();
    if (missingIdentity || missingProfile || missingRoleScope) {
      setCreateTab(
        missingIdentity ? "identity" : missingProfile ? "profile" : "responsibilities",
      );
      setError(new LocalizedError(t("directory.createRequired")));
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    setTemporaryPassword(null);
    try {
      const grants = selectedRoles.map((role) => ({
        role,
        degree_ids: role === "DEGREE_COORDINATOR" ? (roleScopes[role] ?? []) : [],
      }));
      const { data, error: problem, response } = await api.POST("/api/v1/admin/people", {
        body: {
          first_name: firstName,
          last_name: lastName,
          email,
          id_card_number: idCard || undefined,
          relationship,
          login_id: loginId || undefined,
          access_roles: grants,
          staff:
            relationship === "STAFF"
              ? {
                  position: staffPosition || undefined,
                  organisational_unit: staffUnit || undefined,
                  employee_id: staffEmployeeId || undefined,
                  status: "ACTIVE",
                }
              : undefined,
          teacher:
            relationship === "TEACHER"
              ? { full_time: fullTime, area_ids: areaIds, degree_ids: degreeIds, status: "ACTIVE" }
              : undefined,
          student:
            relationship === "STUDENT"
              ? { registrar_user_id: registrar, degree_id: studentDegree, status: "ACTIVE" }
              : undefined,
          external:
            relationship === "EXTERNAL"
              ? { organisation, notes: notes || undefined, status: "ACTIVE" }
              : undefined,
        },
      });
      if (!data) throw requestError(response.status, problem);
      setNotice(t("directory.created", { email: data.email ?? email }));
      setFirstName("");
      setLastName("");
      setEmail("");
      setIdCard("");
      setLoginId("");
      setStaffPosition("");
      setStaffUnit("");
      setStaffEmployeeId("");
      setRegistrar("");
      setStudentDegree("");
      setOrganisation("");
      setNotes("");
      setAreaIds([]);
      setDegreeIds([]);
      setSelectedRoles([]);
      setRoleScopes({});
      setCreateOpen(false);
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.createFailed")));
    } finally {
      setBusy(false);
    }
  }

  function startEditing(person: DirectoryPerson) {
    setEditing(person);
    setEditFirstName(person.first_name);
    setEditLastName(person.last_name);
    setEditEmail(person.email ?? "");
    setEditIdCard(person.id_card_number ?? "");
    setEditVersion(person.version);
    const account = person.account;
    const grants = account?.role_grants ?? [];
    setEditRoles(
      grants
        .map((grant) => grant.role)
        .filter((role): role is Role => OPTIONAL_ROLES.has(role)),
    );
    setEditScopes(
      Object.fromEntries(
        grants
          .filter((grant) => OPTIONAL_ROLES.has(grant.role))
          .map((grant) => [grant.role, [...(grant.degree_ids ?? [])]]),
      ),
    );
    setEditAccountVersion(account?.version ?? 1);
    setEditStaffPosition(person.staff?.position ?? "");
    setEditStaffUnit(person.staff?.organisational_unit ?? "");
    setEditStaffEmployeeId(person.staff?.employee_id ?? "");
    setEditFullTime(person.teacher?.full_time ?? true);
    setEditAreaIds([...(person.teacher?.area_ids ?? [])]);
    setEditDegreeIds([...(person.teacher?.degree_ids ?? [])]);
    setEditRegistrar(person.student?.registrar_user_id ?? "");
    setEditStudentDegree(person.student?.degree_id ?? "");
    setEditOrganisation(person.external?.organisation ?? "");
    setEditNotes(person.external?.notes ?? "");
    setAddKind(missingProfileKinds(person)[0] ?? "STAFF");
    setAddOrganisation("");
    setAddStudentDegree("");
    setEditStatuses(
      Object.fromEntries(
        (person.profiles ?? []).map((profile) => [profile.kind, profile.status]),
      ),
    );
    setEditTab("identity");
    setError(null);
    setNotice(null);
    setTemporaryPassword(null);
  }

  async function addProfile(event?: FormEvent<HTMLFormElement>) {
    event?.preventDefault();
    if (!editing || addProfileBlocked()) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const body: {
        kind: PersonRelationship;
        staff?: { status: "ACTIVE" };
        teacher?: { full_time: boolean; status: "ACTIVE" };
        student?: { degree_id: string; status: "ACTIVE" };
        external?: { organisation: string; status: "ACTIVE" };
      } = { kind: addKind };
      if (addKind === "STAFF") body.staff = { status: "ACTIVE" };
      if (addKind === "TEACHER") body.teacher = { full_time: true, status: "ACTIVE" };
      if (addKind === "STUDENT") body.student = { degree_id: addStudentDegree, status: "ACTIVE" };
      if (addKind === "EXTERNAL") body.external = { organisation: addOrganisation, status: "ACTIVE" };
      const { data, error: problem, response } = await api.POST(
        "/api/v1/admin/people/{person_id}/profiles",
        { params: { path: { person_id: editing.id } }, body },
      );
      if (!data) throw requestError(response.status, problem);
      setNotice(t("directory.profileAdded", { name: data.display_name }));
      setEditing(null);
      await refresh();
    } catch (caught) {
      if (isStaleVersionError(caught)) setEditing(null);
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.profileAddFailed")));
      await refresh();
    } finally {
      setBusy(false);
    }
  }

  async function sendFirstLogin(person: DirectoryPerson) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { error: problem, response } = await api.POST(
        "/api/v1/admin/people/{person_id}/first-login",
        { params: { path: { person_id: person.id } } },
      );
      if (!response.ok) throw requestError(response.status, problem);
      setNotice(t("directory.firstLoginSent", { email: person.email ?? "" }));
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.firstLoginFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function setAccessEnabled(person: DirectoryPerson, enabled: boolean): Promise<boolean> {
    if (!person.account) return false;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const path = enabled
        ? "/api/v1/admin/people/{person_id}/access/enable"
        : "/api/v1/admin/people/{person_id}/access/disable";
      const body = enabled
        ? { version: person.account.version, mode: "FIRST_LOGIN" as const }
        : { reason: disableReason, version: person.account.version };
      const { data, error: problem, response } = await api.POST(path, {
        params: { path: { person_id: person.id } },
        body,
      });
      if (!data) throw requestError(response.status, problem);
      setNotice(
        enabled
          ? t("directory.accessEnabled", { email: data.email ?? "" })
          : t("directory.accessDisabled", { email: data.email ?? "" }),
      );
      await refresh();
      return true;
    } catch (caught) {
      if (isStaleVersionError(caught)) await refresh();
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.accessFailed")));
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function confirmDisable() {
    if (!disableTarget) return;
    if (await setAccessEnabled(disableTarget, false)) setDisableTarget(null);
  }

  async function forceTemporaryPassword(person: DirectoryPerson) {
    if (!person.account) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    setTemporaryPassword(null);
    setCopyState("idle");
    try {
      const { data, error: problem, response } = await api.POST(
        "/api/v1/admin/people/{person_id}/temporary-password",
        { params: { path: { person_id: person.id } } },
      );
      if (!data) throw requestError(response.status, problem);
      setTemporaryPassword({ email: person.email ?? "", password: data.temporary_password });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.tempPasswordFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function copyTemporaryPassword() {
    if (!temporaryPassword) return;
    try {
      if (!navigator.clipboard?.writeText) throw new Error("clipboard unavailable");
      await navigator.clipboard.writeText(temporaryPassword.password);
      setCopyState("copied");
    } catch {
      setCopyState("failed");
      temporaryPasswordInput.current?.focus();
      temporaryPasswordInput.current?.select();
    }
  }

  function closeTemporaryPassword() {
    setTemporaryPassword(null);
    setCopyState("idle");
  }

  async function resetMfa(person: DirectoryPerson) {
    if (!person.account) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { error: problem, response } = await api.POST(
        "/api/v1/admin/users/{user_id}/reset-mfa",
        { params: { path: { user_id: person.account.user_id } } },
      );
      if (!response.ok) throw requestError(response.status, problem);
      setNotice(t("directory.mfaReset", { email: person.email ?? "" }));
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.mfaResetFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function setMfaRequirement(person: DirectoryPerson, required: boolean) {
    if (!person.account) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { data, error: problem, response } = await api.PUT(
        "/api/v1/admin/people/{person_id}/mfa-requirement",
        {
          params: { path: { person_id: person.id } },
          body: { required, version: person.account.version },
        },
      );
      if (!data) throw requestError(response.status, problem);
      setNotice(
        required
          ? t("directory.mfaRequirementEnabled", { email: person.email ?? "" })
          : t("directory.mfaRequirementDisabled", { email: person.email ?? "" }),
      );
      await refresh();
    } catch (caught) {
      if (isStaleVersionError(caught)) await refresh();
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("directory.mfaRequirementFailed")),
      );
    } finally {
      setBusy(false);
    }
  }

  function applySearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setOffset(0);
    setSearch(searchInput.trim());
  }

  function selectEditRole(kind: PersonRelationship, role: Role | null) {
    setEditRoles((current) => {
      const withoutKind = current.filter((item) => ROLE_PROFILE_TYPE[item] !== kind);
      return role ? [...withoutKind, role] : withoutKind;
    });
    if (kind === "TEACHER" && role !== "DEGREE_COORDINATOR") {
      setEditScopes((current) => {
        const next = { ...current };
        delete next.DEGREE_COORDINATOR;
        return next;
      });
    }
  }

  function toggleRoleScope(role: Role, degreeId: string) {
    setEditScopes((current) => {
      const selected = current[role] ?? [];
      return {
        ...current,
        [role]: selected.includes(degreeId)
          ? selected.filter((item) => item !== degreeId)
          : [...selected, degreeId],
      };
    });
  }

  function selectCreationRole(role: Role | null) {
    setSelectedRoles(role ? [role] : []);
    if (role !== "DEGREE_COORDINATOR") setRoleScopes({});
  }

  function profileStatusField(kind: PersonRelationship) {
    if (!editing) return null;
    const status = effectiveProfileStatus(kind);
    if (!status) return null;
    if (kind === "EXTERNAL") {
      return (
        <div className="profile-status-field">
          <span className="profile-status-label">{t("directory.profileStatus")}</span>
          <span className="status-badge status-badge-ok">{t("directory.profileActive")}</span>
          <span className="field-help">{t("directory.externalAlwaysActive")}</span>
        </div>
      );
    }
    const blockedReason = profileDisableBlockedReason(kind);
    if (status === "ACTIVE" && !canDisableProfile(kind)) {
      return (
        <div className="profile-status-field">
          <span className="profile-status-label">{t("directory.profileStatus")}</span>
          <span className="status-badge status-badge-ok">{t("directory.profileActive")}</span>
          {blockedReason ? <span className="field-help">{t(blockedReason)}</span> : null}
        </div>
      );
    }
    return (
      <div className="profile-status-field">
        <span className="profile-status-label">{t("directory.profileStatus")}</span>
        <label className="checkbox-row">
          <input
            type="checkbox"
            checked={status === "ACTIVE"}
            onChange={(event) => {
              const next = event.target.checked ? "ACTIVE" : "DISABLED";
              setEditStatuses((current) => ({
                ...current,
                [kind]: next,
              }));
              if (next === "DISABLED") {
                removeDraftRolesFor(kind);
              }
            }}
          />
          <span>{t("directory.profileEnabledLabel")}</span>
        </label>
        {status === "DISABLED" && accountOptionalRoles(kind).length > 0 ? (
          <div className="profile-role-loss-warning">
            <span className="field-help">{t("directory.rolesRemovedOnDisable")}</span>
            <span className="role-tags">
              {accountOptionalRoles(kind).map((role) => (
                <span className="role-tag" key={role}>
                  {roleLabel.get(role) ?? t(ROLE_LABEL_KEYS[role])}
                </span>
              ))}
            </span>
          </div>
        ) : null}
      </div>
    );
  }

  const people = sortDirectoryPeople<DirectoryPerson>(peopleQuery.data?.items ?? [], locale);
  const total = peopleQuery.data?.total ?? 0;
  const missingEditProfiles = editing ? missingProfileKinds(editing) : [];
  const editRoleGroups: Array<{
    kind: "STAFF" | "TEACHER";
    active: boolean;
    locked: boolean;
    selected: Role[];
    options: typeof roleOptions;
  }> = [];
  if (editing?.account) {
    for (const kind of ["STAFF", "TEACHER"] as const) {
      const profile = kind === "STAFF" ? editing.staff : editing.teacher;
      if (!profile) continue;
      const selected = draftRolesFor(kind);
      const active = effectiveProfileStatus(kind) === "ACTIVE";
      const options = roleOptions.filter(
        (option) => ROLE_PROFILE_TYPE[option.value] === kind,
      );
      editRoleGroups.push({
        kind,
        active,
        locked:
          kind === "STAFF" &&
          Boolean(editing.account.is_last_active_superuser) &&
          selected.includes("SUPERUSER"),
        selected,
        options: active ? options : [],
      });
    }
  }

  return (
    <section className="page-stack">
      {error ? <ProblemAlert error={error} /> : null}
      {notice ? (
        <p className="form-success" role="status">
          {notice}
        </p>
      ) : null}
      <div className="admin-grid admin-grid-single">
        <article className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("directory.directoryKicker")}</p>
              <h2>{t("directory.peopleCount", { count: total })}</h2>
            </div>
            <div className="panel-heading-actions">
              {canManage ? (
                <button
                  className="button"
                  type="button"
                  onClick={openCreateDrawer}
                >
                  <span aria-hidden="true">+ </span>
                  {t("directory.addPerson")}
                </button>
              ) : null}
              <span className="status-badge status-badge-neutral">
                {t("common.pageRange", {
                  from: total === 0 ? 0 : offset + 1,
                  to: Math.min(offset + PAGE_SIZE, total),
                  total,
                })}
              </span>
            </div>
          </div>
          <form className="filter-row directory-filter-row" onSubmit={applySearch}>
            <label>
              <span>{t("common.search")}</span>
              <input
                value={searchInput}
                placeholder={t("directory.searchPlaceholder")}
                onChange={(event) => setSearchInput(event.target.value)}
              />
            </label>
            <label>
              <span>{t("directory.relationship")}</span>
              <select
                value={relationshipFilter}
                onChange={(event) => {
                  setOffset(0);
                  setRelationshipFilter(event.target.value as PersonRelationship | "");
                }}
              >
                <option value="">{t("directory.allRelationships")}</option>
                {(Object.keys(RELATIONSHIP_KEYS) as PersonRelationship[]).map((value) => (
                  <option value={value} key={value}>{t(RELATIONSHIP_KEYS[value])}</option>
                ))}
              </select>
            </label>
            <label>
              <span>{t("directory.accessHeader")}</span>
              <select
                value={stateFilter}
                onChange={(event) => {
                  setOffset(0);
                  setStateFilter(event.target.value as AccessState | "");
                }}
              >
                <option value="">{t("directory.allStates")}</option>
                {(Object.keys(STATE_KEYS) as AccessState[]).map((value) => (
                  <option value={value} key={value}>{t(STATE_KEYS[value])}</option>
                ))}
              </select>
            </label>
            <button className="button button-secondary" type="submit">{t("common.apply")}</button>
          </form>

          {peopleQuery.isPending ? <p className="loading-line">{t("directory.loading")}</p> : null}
          {peopleQuery.isError ? (
            <ProblemAlert error={peopleQuery.error ?? new LocalizedError(t("directory.loadFailed"))} />
          ) : null}
          {!peopleQuery.isPending && !peopleQuery.isError && people.length === 0 ? (
            <p className="empty-state">{t("directory.empty")}</p>
          ) : null}
          {people.length > 0 ? (
            <div className="table-wrap directory-table-wrap">
              <table className="data-table admin-users-table directory-table">
                <thead>
                  <tr>
                    <th scope="col">{t("directory.personHeader")}</th>
                    <th scope="col">{t("directory.profilesAccessHeader")}</th>
                    <th scope="col">{t("directory.responsibilitiesHeader")}</th>
                    <th scope="col">{t("directory.lastSignIn")}</th>
                    <th scope="col">{t("directory.actionsHeader")}</th>
                  </tr>
                </thead>
                <tbody>
                  {people.map((person) => {
                    const account = person.account;
                    const accountState = account?.state ?? "NO_ACCOUNT";
                    const relationships = personRelationships(person);
                    const roles = account?.roles ?? [];
                    const manageable = Boolean(actor && canManagePerson(actor, person));
                    const mfaEligible = hasMfaEligibleProfile(person);
                    const mfaMandatory = Boolean(
                      account?.roles.some(
                        (role) => role === "SUPERUSER" || role === "CLERK_ADMIN",
                      ),
                    );
                    const mfaActive = Boolean(account?.mfa_required || account?.mfa_enabled);
                    const mfaSetupPending = Boolean(
                      account?.state === "ACTIVE" && account.mfa_required && !account.mfa_enabled,
                    );
                    const displayStateLabel = mfaSetupPending
                      ? t("directory.state.MFA_SETUP_PENDING")
                      : person.access_visible
                        ? t(STATE_KEYS[accountState])
                        : t("directory.managedByAdministration");
                    const displayStateTone = mfaSetupPending
                      ? "status-badge-pending"
                      : accountState === "ACTIVE"
                        ? "status-badge-ok"
                        : accountState === "DISABLED"
                          ? "status-badge-error"
                          : accountState === "NO_ACCOUNT"
                            ? "status-badge-neutral"
                            : "status-badge-pending";
                    const showMfaStatusLine = Boolean(account && mfaEligible && !mfaSetupPending);
                    const mfaStatusLine = account?.mfa_enabled
                      ? { label: t("directory.mfaProtected"), tone: "mfa-status-protected" }
                      : account?.mfa_required
                        ? { label: t("directory.mfaSetupPending"), tone: "mfa-status-pending" }
                        : { label: t("directory.mfaNotRequired"), tone: "mfa-status-not-required" };
                    const editable =
                      canManage && person.access_visible && (!person.account || manageable);
                    return (
                      <Fragment key={person.id}>
                        <tr className="admin-user-row">
                          <td data-label={t("directory.personHeader")}>
                            <strong>{person.display_name}</strong>
                            <span className="cell-subtitle">{person.email ?? "—"}</span>
                            {account ? <span className="cell-subtitle cell-login">{account.login_id}</span> : null}
                          </td>
                          <td data-label={t("directory.profilesAccessHeader")}>
                            <div className="profiles-access">
                              <div className="role-tags">
                                {relationships.length === 0 ? (
                                  <span className="muted">—</span>
                                ) : relationships.map((value) => (
                                  <span className="role-tag" key={value}>{t(RELATIONSHIP_KEYS[value])}</span>
                                ))}
                              </div>
                              <span className="status-cell">
                                <span className={`status-badge ${displayStateTone}`}>
                                  {displayStateLabel}
                                </span>
                                {showMfaStatusLine ? (
                                  <span className={`cell-subtitle mfa-status-line ${mfaStatusLine.tone}`}>
                                    {mfaStatusLine.label}
                                  </span>
                                ) : null}
                                {account?.disabled_reason ? (
                                  <span className="cell-subtitle">{t(REASON_KEYS[account.disabled_reason])}</span>
                                ) : null}
                              </span>
                            </div>
                          </td>
                          <td data-label={t("directory.responsibilitiesHeader")}>
                            <div className="role-tags">
                              {baselineRoles(person).map((role) => (
                                <span className="role-tag role-tag-baseline" key={`baseline-${role}`}>
                                  {roleLabel.get(role) ?? t(ROLE_LABEL_KEYS[role])}
                                </span>
                              ))}
                              {roles.filter((role) => OPTIONAL_ROLES.has(role)).map((role) => {
                                const scopes = account?.role_grants.find((grant) => grant.role === role)?.degree_ids ?? [];
                                return (
                                  <span className="role-tag role-tag-optional" key={role}>
                                    {roleLabel.get(role) ?? t(ROLE_LABEL_KEYS[role])}
                                    {scopes.length > 0 ? (
                                      <span
                                        className="scope-codes"
                                        title={scopes
                                          .map((id) => degreeName.get(id) ?? id)
                                          .join(", ")}
                                      >
                                        {` · ${scopes
                                          .map((id) => degreeLabel.get(id) ?? id)
                                          .join(", ")}`}
                                      </span>
                                    ) : null}
                                  </span>
                                );
                              })}
                              {baselineRoles(person).length === 0 && roles.filter((role) => OPTIONAL_ROLES.has(role)).length === 0 ? (
                                <span className="muted">{t("directory.noResponsibilities")}</span>
                              ) : null}
                            </div>
                          </td>
                          <td data-label={t("directory.lastSignIn")}>
                            {account?.last_login_at ? formatSchoolDateTime(account.last_login_at, locale) : t("adminUsers.never")}
                          </td>
                          <td data-label={t("directory.actionsHeader")}>
                            <div className="row-actions">
                              {editable ? (
                                <button type="button" className="button button-small button-secondary" onClick={() => startEditing(person)}>
                                  {t("common.edit")}
                                </button>
                              ) : null}
                              {account && person.access_visible && manageable ? (
                                <details className="row-menu">
                                  <summary aria-label={t("directory.moreActionsFor", { name: person.display_name })}>···</summary>
                                  <div className="row-menu-panel">
                                    {account.state !== "ACTIVE" && account.state !== "DISABLED" ? (
                                      <button type="button" className="button button-small button-secondary" onClick={() => void sendFirstLogin(person)} disabled={busy}>
                                        {t("directory.sendLogin")}
                                      </button>
                                    ) : null}
                                    {account.state === "DISABLED" ? (
                                      hasActiveInternalProfile(person) ? (
                                        <button type="button" className="button button-small button-secondary" onClick={() => void setAccessEnabled(person, true)} disabled={busy}>
                                          {t("directory.enableAccess")}
                                        </button>
                                      ) : (
                                        <span className="row-menu-note">{t("directory.enableAccessBlockedNoActiveProfile")}</span>
                                      )
                                    ) : account.is_last_active_superuser ? (
                                      <span className="row-menu-note">{t("directory.lastSuperuserCannotDisable")}</span>
                                    ) : (
                                      <button type="button" className="button button-small button-danger" onClick={() => setDisableTarget(person)} disabled={busy}>
                                        {t("directory.disableAccess")}
                                      </button>
                                    )}
                                    {superuser && mfaEligible && !mfaMandatory ? (
                                      <button
                                        type="button"
                                        className={`button button-small ${mfaActive ? "button-danger" : "button-secondary"}`}
                                        onClick={() => void setMfaRequirement(person, !mfaActive)}
                                        disabled={busy}
                                      >
                                        {mfaActive ? t("directory.disableMfa") : t("directory.requireMfa")}
                                      </button>
                                    ) : null}
                                    {superuser && account.mfa_enabled ? (
                                      <button type="button" className="button button-small button-secondary" onClick={() => setAccountAction({ kind: "resetMfa", person })} disabled={busy}>
                                        {t("adminUsers.resetMfa")}
                                      </button>
                                    ) : null}
                                    {superuser ? (
                                      <button type="button" className="button button-small button-secondary" onClick={() => setAccountAction({ kind: "tempPassword", person })} disabled={busy}>
                                        {t("directory.tempPassword")}
                                      </button>
                                    ) : null}
                                  </div>
                                </details>
                              ) : null}
                              {!person.access_visible && canManage ? (
                                <span className="muted">{t("directory.managedByAdministration")}</span>
                              ) : null}
                            </div>
                          </td>
                        </tr>
                      </Fragment>
                    );
                  })}
                </tbody>
              </table>
            </div>
          ) : null}
          <div className="pagination">
            <button type="button" className="button button-secondary" disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}>{t("common.previous")}</button>
            <span>{t("common.pageRange", { from: total === 0 ? 0 : offset + 1, to: Math.min(offset + PAGE_SIZE, total), total })}</span>
            <button type="button" className="button button-secondary" disabled={offset + PAGE_SIZE >= total} onClick={() => setOffset(offset + PAGE_SIZE)}>{t("common.next")}</button>
          </div>
        </article>
      {createOpen && canManage ? (
        <div className="drawer-layer is-open">
          <div
            className="drawer-scrim"
            aria-hidden="true"
            onClick={() => setCreateOpen(false)}
          />
          <aside
            ref={createDrawerRef}
            className="drawer drawer-wide"
            role="dialog"
            aria-modal="true"
            aria-labelledby="create-person-title"
          >
            <div className="drawer-head">
              <div>
                <p className="panel-kicker">{t("directory.createKicker")}</p>
                <h2 id="create-person-title">{t("directory.createTitle")}</h2>
                <p>{t("directory.createHelp")}</p>
              </div>
              <button
                className="drawer-close"
                type="button"
                aria-label={t("common.close")}
                autoFocus
                onClick={() => setCreateOpen(false)}
              >
                ×
              </button>
            </div>
            <div className="drawer-tabs" role="tablist" aria-label={t("directory.addTabs")}>
              {(["identity", "profile", "responsibilities"] as const).map((tab) => (
                <button
                  key={tab}
                  className={`drawer-tab${createTab === tab ? " is-active" : ""}`}
                  type="button"
                  role="tab"
                  aria-selected={createTab === tab}
                  onClick={() => setCreateTab(tab)}
                >
                  {t(`directory.addTab.${tab}` as TranslationKey)}
                </button>
              ))}
            </div>
            <form className="drawer-form" onSubmit={createPerson}>
              <div className="drawer-body form-stack">
                {error ? <ProblemAlert error={error} /> : null}

                {createTab === "identity" ? (
                  <section className="drawer-tab-panel">
                    <p className="drawer-section-title">{t("directory.sectionIdentity")}</p>
                    <div className="form-grid">
                      <label>
                        <span>{t("adminUsers.firstName")}</span>
                        <input required value={firstName} onChange={(event) => setFirstName(event.target.value)} />
                      </label>
                      <label>
                        <span>{t("adminUsers.lastName")}</span>
                        <input required value={lastName} onChange={(event) => setLastName(event.target.value)} />
                      </label>
                      <label className="field-span">
                        <span>{t("adminUsers.email")}</span>
                        <input
                          required
                          type="email"
                          value={email}
                          onChange={(event) => setEmail(event.target.value)}
                        />
                      </label>
                      <label>
                        <span>{t("adminUsers.idCardNumber")}</span>
                        <input value={idCard} onChange={(event) => setIdCard(event.target.value)} />
                      </label>
                      {relationship !== "EXTERNAL" ? (
                        <label>
                          <span>{t("directory.loginId")}</span>
                          <input
                            value={loginId}
                            placeholder={t("directory.loginIdAuto")}
                            onChange={(event) => setLoginId(event.target.value)}
                          />
                          <span className="field-help">{t("directory.loginIdHelp")}</span>
                        </label>
                      ) : null}
                    </div>
                  </section>
                ) : null}

                {createTab === "profile" ? (
                  <section className="drawer-tab-panel">
                    <p className="drawer-section-title">{t("directory.sectionProfile")}</p>
                    <label>
                      <span>{t("directory.relationship")}</span>
                      <select
                        value={relationship}
                        onChange={(event) => {
                          setRelationship(event.target.value as PersonRelationship);
                          setSelectedRoles([]);
                          setRoleScopes({});
                        }}
                      >
                        {(Object.keys(RELATIONSHIP_KEYS) as PersonRelationship[]).map((value) => (
                          <option key={value} value={value}>
                            {t(RELATIONSHIP_KEYS[value])}
                          </option>
                        ))}
                      </select>
                    </label>

                    {relationship === "STAFF" ? (
                      <div className="form-grid">
                        <label>
                          <span>{t("people.staff.position")}</span>
                          <input value={staffPosition} onChange={(event) => setStaffPosition(event.target.value)} />
                        </label>
                        <label>
                          <span>{t("people.staff.unit")}</span>
                          <input value={staffUnit} onChange={(event) => setStaffUnit(event.target.value)} />
                        </label>
                        <label>
                          <span>{t("people.staff.employeeId")}</span>
                          <input value={staffEmployeeId} onChange={(event) => setStaffEmployeeId(event.target.value)} />
                        </label>
                      </div>
                    ) : null}

                    {relationship === "TEACHER" ? (
                      <>
                        <label className="checkbox-row field-span">
                          <input type="checkbox" checked={fullTime} onChange={(event) => setFullTime(event.target.checked)} />
                          <span>{t("people.teacher.fullTime")}</span>
                        </label>
                        <fieldset className="checkbox-panel field-span">
                          <legend>{t("people.teacher.areas")}</legend>
                          <div className="checkbox-grid">
                            {areas.map((area) => (
                              <label className="checkbox-row" key={area.id}>
                                <input
                                  type="checkbox"
                                  checked={areaIds.includes(area.id)}
                                  onChange={(event) =>
                                    setAreaIds((current) =>
                                      event.target.checked
                                        ? [...current, area.id]
                                        : current.filter((id) => id !== area.id),
                                    )
                                  }
                                />
                                <span title={area.name}>{area.code}</span>
                              </label>
                            ))}
                          </div>
                        </fieldset>
                        <fieldset className="checkbox-panel field-span">
                          <legend>{t("people.teacher.degrees")}</legend>
                          <div className="checkbox-grid">
                            {singleDegrees.map((degree) => (
                              <label className="checkbox-row" key={degree.id}>
                                <input
                                  type="checkbox"
                                  checked={degreeIds.includes(degree.id)}
                                  onChange={(event) =>
                                    setDegreeIds((current) =>
                                      event.target.checked
                                        ? [...current, degree.id]
                                        : current.filter((id) => id !== degree.id),
                                    )
                                  }
                                />
                                <span title={degree.name}>{degree.code}</span>
                              </label>
                            ))}
                          </div>
                        </fieldset>
                      </>
                    ) : null}

                    {relationship === "STUDENT" ? (
                      <>
                        <label>
                          <span>{t("people.student.registrar")}</span>
                          <input value={registrar} onChange={(event) => setRegistrar(event.target.value)} />
                        </label>
                        <label>
                          <span>{t("people.student.degree")}</span>
                          <select required value={studentDegree} onChange={(event) => setStudentDegree(event.target.value)}>
                            <option value="">{t("common.select")}</option>
                            {degrees.map((degree) => (
                              <option value={degree.id} key={degree.id} title={degree.name}>
                                {degree.code}
                              </option>
                            ))}
                          </select>
                        </label>
                      </>
                    ) : null}

                    {relationship === "EXTERNAL" ? (
                      <>
                        <label>
                          <span>{t("people.external.organisation")}</span>
                          <input required value={organisation} onChange={(event) => setOrganisation(event.target.value)} />
                        </label>
                        <label>
                          <span>{t("people.external.notes")}</span>
                          <textarea rows={3} value={notes} onChange={(event) => setNotes(event.target.value)} />
                        </label>
                      </>
                    ) : null}
                  </section>
                ) : null}

                {createTab === "responsibilities" ? (
                  <section className="drawer-tab-panel">
                    <p className="drawer-section-title">{t("directory.optionalResponsibilities")}</p>
                    {responsibilityOptions.length > 0 ? (
                      <fieldset className="checkbox-panel field-span">
                        <legend>{t("directory.responsibilities")}</legend>
                        <label className="checkbox-row">
                          <input
                            type="radio"
                            name="create-role"
                            checked={selectedRoles.length === 0}
                            onChange={() => selectCreationRole(null)}
                          />
                          <span>{t("common.none")}</span>
                        </label>
                        {responsibilityOptions.map((option) => (
                          <div key={option.value}>
                            <label className="checkbox-row">
                              <input
                                type="radio"
                                name="create-role"
                                checked={selectedRoles.includes(option.value)}
                                onChange={() => selectCreationRole(option.value)}
                              />
                              <span>
                                {t(ROLE_LABEL_KEYS[option.value])}
                                <small>{t(`role.${option.value}.description` as TranslationKey)}</small>
                              </span>
                            </label>
                            {option.value === "DEGREE_COORDINATOR" && selectedRoles.includes(option.value) ? (
                              <fieldset className="role-editor">
                                <legend>{t("adminUsers.degreeScope")}</legend>
                                {degrees.map((degree) => (
                                  <label className="checkbox-row" key={degree.id}>
                                    <input
                                      type="checkbox"
                                      checked={(roleScopes[option.value] ?? []).includes(degree.id)}
                                      onChange={() => {
                                        setRoleScopes((current) => {
                                          const selected = current[option.value] ?? [];
                                          return {
                                            ...current,
                                            [option.value]: selected.includes(degree.id)
                                              ? selected.filter((id) => id !== degree.id)
                                              : [...selected, degree.id],
                                          };
                                        });
                                      }}
                                    />
                                    <span title={degree.name}>{degree.code}</span>
                                  </label>
                                ))}
                                {creationRoleScopeMissing() ? (
                                  <span className="field-error" role="alert">
                                    {t("directory.roleScopeRequired")}
                                  </span>
                                ) : null}
                              </fieldset>
                            ) : null}
                          </div>
                        ))}
                      </fieldset>
                    ) : (
                      <p className="muted">{t("directory.noResponsibilities")}</p>
                    )}
                  </section>
                ) : null}
              </div>
              <div className="drawer-foot">
                {creationRoleScopeMissing() ? (
                  <span className="save-state changed">{t("directory.roleScopeRequired")}</span>
                ) : null}
                <button
                  className="button button-secondary"
                  type="button"
                  onClick={() => setCreateOpen(false)}
                  disabled={busy}
                >
                  {t("common.cancel")}
                </button>
                <button
                  className="button"
                  type="submit"
                  disabled={busy || creationRoleScopeMissing()}
                >
                  {busy ? t("common.working") : t("directory.createAction")}
                </button>
              </div>
            </form>
          </aside>
        </div>
      ) : null}

      {editing ? (
        <div className="drawer-layer is-open">
          <div
            className="drawer-scrim"
            aria-hidden="true"
            onClick={() => setEditing(null)}
          />
          <aside
            ref={editDrawerRef}
            className="drawer drawer-wide"
            role="dialog"
            aria-modal="true"
            aria-labelledby="edit-person-title"
          >
            <div className="drawer-head">
              <div>
                <p className="panel-kicker">{t("directory.editKicker")}</p>
                <h2 id="edit-person-title">{t("directory.editTitle", { name: editing.display_name })}</h2>
                <p>{t("directory.editHelp")}</p>
              </div>
              <button
                className="drawer-close"
                type="button"
                aria-label={t("common.close")}
                onClick={() => setEditing(null)}
              >
                ×
              </button>
            </div>
            <div className="drawer-tabs" role="tablist" aria-label={t("directory.editTabs")}>
              {(["identity", "profiles", "responsibilities"] as const).map((tab) => (
                <button
                  key={tab}
                  className={`drawer-tab${editTab === tab ? " is-active" : ""}`}
                  type="button"
                  role="tab"
                  aria-selected={editTab === tab}
                  onClick={() => setEditTab(tab)}
                >
                  {t(`directory.editTab.${tab}` as TranslationKey)}
                </button>
              ))}
            </div>
            <form className="drawer-form" onSubmit={savePerson}>
              <div className="drawer-body form-stack">
                {error ? <ProblemAlert error={error} /> : null}

                {editTab === "identity" ? (
                  <section className="drawer-tab-panel">
                    <p className="drawer-section-title">{t("directory.sectionIdentity")}</p>
                    <div className="form-grid">
                      <label><span>{t("adminUsers.firstName")}</span><input value={editFirstName} onChange={(event) => setEditFirstName(event.target.value)} /></label>
                      <label><span>{t("adminUsers.lastName")}</span><input value={editLastName} onChange={(event) => setEditLastName(event.target.value)} /></label>
                      <label className="field-span"><span>{t("adminUsers.email")}</span><input type="email" value={editEmail} onChange={(event) => setEditEmail(event.target.value)} /></label>
                      <label><span>{t("adminUsers.idCardNumber")}</span><input value={editIdCard} onChange={(event) => setEditIdCard(event.target.value)} /></label>
                    </div>
                    <p className="drawer-section-title">{t("directory.accountSummary")}</p>
                    <div className="access-note">
                      <strong>{editing.account?.login_id ?? t("directory.noAccount")}</strong>
                      <br />
                      {editing.account ? t(STATE_KEYS[editing.account.state]) : t("directory.noAccount")}
                      <br />
                      {t("directory.accessManagedFromRow")}
                    </div>
                  </section>
                ) : null}

                {editTab === "profiles" ? (
                  <section className="drawer-tab-panel">
                    <p className="drawer-section-title">{t("directory.profilesFor", { name: editing.display_name })}</p>
                    {editing.staff ? (
                      <fieldset className="role-editor">
                        <legend>{t("directory.relationship.STAFF")}</legend>
                        <div className="form-grid">
                          <label><span>{t("people.staff.position")}</span><input value={editStaffPosition} onChange={(event) => setEditStaffPosition(event.target.value)} /></label>
                          <label><span>{t("people.staff.unit")}</span><input value={editStaffUnit} onChange={(event) => setEditStaffUnit(event.target.value)} /></label>
                          <label><span>{t("people.staff.employeeId")}</span><input value={editStaffEmployeeId} onChange={(event) => setEditStaffEmployeeId(event.target.value)} /></label>
                          {profileStatusField("STAFF")}
                        </div>
                      </fieldset>
                    ) : null}
                    {editing.teacher ? (
                      <fieldset className="role-editor">
                        <legend>{t("directory.relationship.TEACHER")}</legend>
                        <label className="checkbox-row"><input type="checkbox" checked={editFullTime} onChange={(event) => setEditFullTime(event.target.checked)} /><span>{t("people.teacher.fullTime")}</span></label>
                        <fieldset className="checkbox-panel"><legend>{t("people.teacher.areas")}</legend><div className="checkbox-grid">
                          {areas.map((area) => <label className="checkbox-row" key={area.id}><input type="checkbox" checked={editAreaIds.includes(area.id)} onChange={(event) => setEditAreaIds((current) => event.target.checked ? [...current, area.id] : current.filter((id) => id !== area.id))} /><span title={area.name}>{area.code}</span></label>)}
                        </div></fieldset>
                        <fieldset className="checkbox-panel"><legend>{t("people.teacher.degrees")}</legend><div className="checkbox-grid">
                          {singleDegrees.map((degree) => <label className="checkbox-row" key={degree.id}><input type="checkbox" checked={editDegreeIds.includes(degree.id)} onChange={(event) => setEditDegreeIds((current) => event.target.checked ? [...current, degree.id] : current.filter((id) => id !== degree.id))} /><span title={degree.name}>{degree.code}</span></label>)}
                        </div></fieldset>
                        {profileStatusField("TEACHER")}
                      </fieldset>
                    ) : null}
                    {editing.student ? (
                      <fieldset className="role-editor">
                        <legend>{t("directory.relationship.STUDENT")}</legend>
                        <label><span>{t("people.student.registrar")}</span><input value={editRegistrar} onChange={(event) => setEditRegistrar(event.target.value)} /></label>
                        <label><span>{t("people.student.degree")}</span><select value={editStudentDegree} onChange={(event) => setEditStudentDegree(event.target.value)}>{degrees.map((degree) => <option key={degree.id} value={degree.id} title={degree.name}>{degree.code}</option>)}</select></label>
                        {profileStatusField("STUDENT")}
                      </fieldset>
                    ) : null}
                    {editing.external ? (
                      <fieldset className="role-editor">
                        <legend>{t("directory.relationship.EXTERNAL")}</legend>
                        <label><span>{t("people.external.organisation")}</span><input value={editOrganisation} onChange={(event) => setEditOrganisation(event.target.value)} /></label>
                        <label><span>{t("people.external.notes")}</span><textarea rows={3} value={editNotes} onChange={(event) => setEditNotes(event.target.value)} /></label>
                        {profileStatusField("EXTERNAL")}
                      </fieldset>
                    ) : null}
                    {missingEditProfiles.length > 0 ? (
                      <div className="form-stack">
                        <fieldset className="role-editor">
                          <legend>{t("directory.addProfile", { name: editing.display_name })}</legend>
                          <label><span>{t("directory.profileKind")}</span>
                            <select value={addKind} onChange={(event) => setAddKind(event.target.value as PersonRelationship)}>
                              {missingEditProfiles.map((kind) => <option key={kind} value={kind}>{t(RELATIONSHIP_KEYS[kind])}</option>)}
                            </select>
                          </label>
                          {addKind === "STUDENT" ? (
                            <label>
                              <span>{t("people.student.degree")}</span>
                              <select value={addStudentDegree} onChange={(event) => setAddStudentDegree(event.target.value)}>
                                <option value="">{t("common.select")}</option>
                                {degrees.map((degree) => <option key={degree.id} value={degree.id} title={degree.name}>{degree.code}</option>)}
                              </select>
                              {!addStudentDegree ? <span className="field-help">{t("directory.addProfileDegreeRequired")}</span> : null}
                            </label>
                          ) : null}
                          {addKind === "EXTERNAL" ? (
                            <label>
                              <span>{t("people.external.organisation")}</span>
                              <input value={addOrganisation} onChange={(event) => setAddOrganisation(event.target.value)} />
                              {!addOrganisation.trim() ? <span className="field-help">{t("directory.addProfileOrganisationRequired")}</span> : null}
                            </label>
                          ) : null}
                          <button className="button button-secondary" type="button" onClick={() => void addProfile()} disabled={busy || addProfileBlocked()}>{t("directory.addProfileAction")}</button>
                        </fieldset>
                      </div>
                    ) : null}
                  </section>
                ) : null}

                {editTab === "responsibilities" ? (
                  <section className="drawer-tab-panel">
                    <p className="drawer-section-title">{t("directory.baselineResponsibilities")}</p>
                    <div className="role-tags">
                      {baselineRoles(editing, editStatuses).map((role) => <span className="role-tag role-tag-baseline" key={role}>{roleLabel.get(role) ?? t(ROLE_LABEL_KEYS[role])}</span>)}
                      {baselineRoles(editing, editStatuses).length === 0 ? <span className="muted">{t("directory.noResponsibilities")}</span> : null}
                    </div>
                    <p className="drawer-section-title">{t("directory.optionalResponsibilities")}</p>
                    {editRoleGroups.length === 0 ? (
                      <p className="muted">{t("directory.noResponsibilities")}</p>
                    ) : (
                      editRoleGroups.map((group) => (
                        <fieldset className="role-editor" key={group.kind}>
                          <legend>{t(RELATIONSHIP_KEYS[group.kind])}</legend>
                          {group.locked ? (
                            <div className="role-lock">
                              <span className="role-tag">{t(ROLE_LABEL_KEYS.SUPERUSER)}</span>
                              <span className="field-help">{t("directory.lastSuperuserRoleRequired")}</span>
                            </div>
                          ) : group.options.length === 0 ? (
                            <p className="field-help">
                              {group.active ? t("directory.noResponsibilities") : t("directory.roleRequiresActiveProfile")}
                            </p>
                          ) : (
                            <>
                              <label className="checkbox-row">
                                <input type="radio" name={`edit-role-${group.kind}`} checked={group.selected.length === 0} onChange={() => selectEditRole(group.kind, null)} />
                                <span>{t("common.none")}</span>
                              </label>
                              {group.options.map((option) => (
                                <label className="checkbox-row" key={option.value}>
                                  <input type="radio" name={`edit-role-${group.kind}`} checked={editRoles.includes(option.value)} onChange={() => selectEditRole(group.kind, option.value)} />
                                  <span>{t(ROLE_LABEL_KEYS[option.value])}<small>{t(`role.${option.value}.description` as TranslationKey)}</small></span>
                                </label>
                              ))}
                              {!group.active ? <p className="field-help">{t("directory.roleRequiresActiveProfile")}</p> : null}
                            </>
                          )}
                          {group.kind === "TEACHER" && group.active && editRoles.includes("DEGREE_COORDINATOR") ? (
                            <fieldset className="role-editor">
                              <legend>{t("adminUsers.degreeScope")}</legend>
                              {degrees.map((degree) => (
                                <label className="checkbox-row" key={degree.id}>
                                  <input type="checkbox" checked={(editScopes.DEGREE_COORDINATOR ?? []).includes(degree.id)} onChange={() => toggleRoleScope("DEGREE_COORDINATOR", degree.id)} />
                                  <span title={degree.name}>{degree.code}</span>
                                </label>
                              ))}
                              {editRoleScopeMissing() ? <span className="field-error" role="alert">{t("directory.roleScopeRequired")}</span> : null}
                            </fieldset>
                          ) : null}
                        </fieldset>
                      ))
                    )}
                    <p className="field-help">{t("directory.rolesNotRestored")}</p>
                  </section>
                ) : null}
              </div>
              <div className="drawer-foot">
                <span className={`save-state${editRoleScopeMissing() || hasEditChanges() ? " changed" : ""}`}>
                  {editRoleScopeMissing()
                    ? t("directory.roleScopeRequired")
                    : hasEditChanges()
                      ? t("directory.unsavedChanges")
                      : t("directory.noChanges")}
                </span>
                <div className="link-row">
                  <button className="button button-secondary" type="button" onClick={() => setEditing(null)} disabled={busy}>{t("common.cancel")}</button>
                  <button className="button" type="submit" disabled={busy || !hasEditChanges() || editRoleScopeMissing()}>{busy ? t("common.working") : t("directory.saveChanges")}</button>
                </div>
              </div>
            </form>
          </aside>
        </div>
      ) : null}

      {disableTarget ? (
        <ConfirmDialog
          kicker={t("directory.accessActions")}
          title={t("directory.disableAccessTitle", { name: disableTarget.display_name })}
          description={t("directory.disableAccessHelp")}
          confirmLabel={t("directory.disableAccess")}
          busy={busy}
          onCancel={() => setDisableTarget(null)}
          onConfirm={() => void confirmDisable()}
        >
          <label><span>{t("directory.disableReason")}</span><select value={disableReason} onChange={(event) => setDisableReason(event.target.value as DisabledReason)}>{(Object.keys(REASON_KEYS) as DisabledReason[]).map((reason) => <option value={reason} key={reason}>{t(REASON_KEYS[reason])}</option>)}</select></label>
        </ConfirmDialog>
      ) : null}

      {accountAction ? (
        <ConfirmDialog
          kicker={t("directory.accessActions")}
          title={
            accountAction.kind === "resetMfa"
              ? t("directory.confirmResetMfaTitle", { name: accountAction.person.display_name })
              : t("directory.confirmTempPasswordTitle", { name: accountAction.person.display_name })
          }
          description={
            accountAction.kind === "resetMfa"
              ? t("directory.confirmResetMfaBody")
              : t("directory.confirmTempPasswordBody")
          }
          confirmLabel={
            accountAction.kind === "resetMfa"
              ? t("adminUsers.resetMfa")
              : t("directory.confirmTempPassword")
          }
          busy={busy}
          onCancel={() => setAccountAction(null)}
          onConfirm={() => {
            const { kind, person } = accountAction;
            void (kind === "resetMfa" ? resetMfa(person) : forceTemporaryPassword(person)).finally(
              () => setAccountAction(null),
            );
          }}
        />
      ) : null}

      {temporaryPassword ? (
        <div className="drawer-layer dialog-layer is-open">
          <div className="dialog-backdrop" aria-hidden="true" />
          <aside
            ref={temporaryPasswordRef}
            className="dialog temporary-password-dialog"
            role="dialog"
            aria-modal="true"
            aria-labelledby="temporary-password-title"
            aria-describedby="temporary-password-help"
          >
            <div className="drawer-head">
              <div>
                <p className="panel-kicker">{t("directory.tempPasswordKicker")}</p>
                <h2 id="temporary-password-title">{t("directory.tempPasswordTitle")}</h2>
                <p id="temporary-password-help">
                  {t("directory.tempPasswordBody", { email: temporaryPassword.email })}
                </p>
              </div>
              <span className="status-badge status-badge-pending">{t("directory.shownOnce")}</span>
            </div>
            <div className="dialog-body">
              <div className="temporary-password-value">
                <input
                  ref={temporaryPasswordInput}
                  className="token-password-input"
                  aria-label={t("directory.tempPasswordTitle")}
                  value={temporaryPassword.password}
                  readOnly
                  onFocus={(event) => event.currentTarget.select()}
                />
                <button className="button button-secondary" type="button" autoFocus onClick={() => void copyTemporaryPassword()}>
                  {copyState === "copied" ? t("directory.copied") : t("directory.copyPassword")}
                </button>
              </div>
              {copyState === "failed" ? (
                <p className="field-error" role="alert">{t("directory.copyPasswordFailed")}</p>
              ) : null}
              <p className="field-help">{t("directory.tempPasswordNotice")}</p>
            </div>
            <div className="drawer-foot">
              <button className="button button-secondary" type="button" onClick={closeTemporaryPassword}>
                {t("common.close")}
              </button>
            </div>
          </aside>
        </div>
      ) : null}
      </div>
    </section>
  );
}
