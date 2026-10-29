import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Fragment, type FormEvent, useState } from "react";

import { api, ApiRequestError, isApiProblem, isStaleVersionError } from "../api/client";
import type { components } from "../api/schema";
import { hasAdminRole, isSuperuser, useAuth, type Role, type UserRead } from "../auth/session";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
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
  const values: PersonRelationship[] = [];
  if (person.teacher) values.push("TEACHER");
  if (person.student) values.push("STUDENT");
  if (person.external) values.push("EXTERNAL");
  if (values.length === 0 && person.account) values.push("STAFF");
  return values;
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
  const [busy, setBusy] = useState(false);

  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [idCard, setIdCard] = useState("");
  const [loginId, setLoginId] = useState("");
  const [relationship, setRelationship] = useState<PersonRelationship>("TEACHER");
  const [fullTime, setFullTime] = useState(true);
  const [areaIds, setAreaIds] = useState<string[]>([]);
  const [degreeIds, setDegreeIds] = useState<string[]>([]);
  const [registrar, setRegistrar] = useState("");
  const [studentDegree, setStudentDegree] = useState("");
  const [organisation, setOrganisation] = useState("");
  const [notes, setNotes] = useState("");
  const [selectedRoles, setSelectedRoles] = useState<Role[]>([]);
  const [roleScopes, setRoleScopes] = useState<Record<string, string[]>>({});

  const [editing, setEditing] = useState<DirectoryPerson | null>(null);
  const [editFirstName, setEditFirstName] = useState("");
  const [editLastName, setEditLastName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editIdCard, setEditIdCard] = useState("");
  const [editVersion, setEditVersion] = useState(1);
  const [editRoles, setEditRoles] = useState<Role[]>([]);
  const [editScopes, setEditScopes] = useState<Record<string, string[]>>({});
  const [editAccountVersion, setEditAccountVersion] = useState(1);
  const [editFullTime, setEditFullTime] = useState(true);
  const [editAreaIds, setEditAreaIds] = useState<string[]>([]);
  const [editDegreeIds, setEditDegreeIds] = useState<string[]>([]);
  const [editRegistrar, setEditRegistrar] = useState("");
  const [editStudentDegree, setEditStudentDegree] = useState("");
  const [editOrganisation, setEditOrganisation] = useState("");
  const [editNotes, setEditNotes] = useState("");
  const [editProfileVersion, setEditProfileVersion] = useState(1);
  const [disableReason, setDisableReason] = useState<DisabledReason>("ADMINISTRATIVE");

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

  if (!session || !actor) return null;

  const degrees = degreesQuery.data?.items ?? [];
  const areas = areasQuery.data?.items ?? [];
  const roleOptions = (rolesQuery.data?.roles ?? []).filter((option) => option.grantable);
  const roleLabel = new Map(
    roleOptions.map((option) => [option.value, t(ROLE_LABEL_KEYS[option.value])]),
  );
  const degreeLabel = new Map(degrees.map((degree) => [degree.id, degree.code]));

  const responsibilityOptions = roleOptions.filter((option) => {
    if (relationship === "TEACHER") {
      return option.value === "VICEDEAN" || option.value === "DEGREE_COORDINATOR";
    }
    if (relationship === "STAFF") {
      return !["TEACHER", "STUDENT", "VICEDEAN", "DEGREE_COORDINATOR"].includes(option.value);
    }
    return false;
  });

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["directory"] });
  }

  async function createPerson(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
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
          email: email || undefined,
          id_card_number: idCard || undefined,
          relationship,
          login_id: loginId || undefined,
          access_roles: grants,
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
              ? { organisation: organisation || undefined, notes: notes || undefined, status: "ACTIVE" }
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
      setRegistrar("");
      setStudentDegree("");
      setOrganisation("");
      setNotes("");
      setAreaIds([]);
      setDegreeIds([]);
      setSelectedRoles([]);
      setRoleScopes({});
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
    setEditRoles(account ? account.roles.filter((role) => role !== "TEACHER" && role !== "STUDENT") : []);
    setEditScopes(
      account
        ? Object.fromEntries(
            account.role_grants
              .filter((grant) => grant.role !== "TEACHER" && grant.role !== "STUDENT")
              .map((grant) => [grant.role, [...(grant.degree_ids ?? [])]]),
          )
        : {},
    );
    setEditAccountVersion(account?.version ?? 1);
    setEditFullTime(person.teacher?.full_time ?? true);
    setEditAreaIds([...(person.teacher?.area_ids ?? [])]);
    setEditDegreeIds([...(person.teacher?.degree_ids ?? [])]);
    setEditRegistrar(person.student?.registrar_user_id ?? "");
    setEditStudentDegree(person.student?.degree_id ?? "");
    setEditOrganisation(person.external?.organisation ?? "");
    setEditNotes(person.external?.notes ?? "");
    setEditProfileVersion(person.teacher?.version ?? person.student?.version ?? person.external?.version ?? 1);
    setError(null);
    setNotice(null);
    setTemporaryPassword(null);
  }

  async function saveIdentity(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { data, error: problem, response } = await api.PATCH(
        "/api/v1/admin/people/{person_id}",
        {
          params: { path: { person_id: editing.id } },
          body: {
            first_name: editFirstName,
            last_name: editLastName,
            email: editEmail,
            id_card_number: editIdCard,
            version: editVersion,
          },
        },
      );
      if (!data) throw requestError(response.status, problem);
      setNotice(t("directory.identityUpdated", { name: data.display_name }));
      setEditing(null);
      await refresh();
    } catch (caught) {
      if (isStaleVersionError(caught)) setEditing(null);
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.identityFailed")));
      await refresh();
    } finally {
      setBusy(false);
    }
  }

  async function saveRoles(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing?.account) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const currentAutomatic = editing.account.roles.filter(
        (role) => role === "TEACHER" || role === "STUDENT",
      );
      const grants = [...currentAutomatic, ...editRoles].map((role) => ({
        role,
        degree_ids: role === "DEGREE_COORDINATOR" ? (editScopes[role] ?? []) : [],
      }));
      const { data, error: problem, response } = await api.PUT(
        "/api/v1/admin/users/{user_id}/roles",
        {
          params: { path: { user_id: editing.account.user_id } },
          body: { grants, version: editAccountVersion },
        },
      );
      if (!data) throw requestError(response.status, problem);
      setNotice(t("directory.responsibilitiesUpdated", { name: data.display_name }));
      setEditing(null);
      await refresh();
    } catch (caught) {
      if (isStaleVersionError(caught)) setEditing(null);
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.responsibilitiesFailed")));
      await refresh();
    } finally {
      setBusy(false);
    }
  }

  async function saveRelationship(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!editing) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      let result;
      if (editing.teacher) {
        result = await api.PATCH("/api/v1/teachers/{teacher_id}", {
          params: { path: { teacher_id: editing.teacher.id } },
          body: {
            full_time: editFullTime,
            area_ids: editAreaIds,
            degree_ids: editDegreeIds,
            version: editProfileVersion,
          },
        });
      } else if (editing.student) {
        result = await api.PATCH("/api/v1/students/{student_id}", {
          params: { path: { student_id: editing.student.id } },
          body: {
            registrar_user_id: editRegistrar,
            degree_id: editStudentDegree,
            version: editProfileVersion,
          },
        });
      } else if (editing.external) {
        result = await api.PATCH("/api/v1/external-persons/{person_id}", {
          params: { path: { person_id: editing.external.id } },
          body: {
            organisation: editOrganisation || null,
            notes: editNotes || null,
            version: editProfileVersion,
          },
        });
      } else {
        setEditing(null);
        return;
      }
      if (!result.data) throw requestError(result.response.status, result.error);
      setNotice(t("directory.relationshipUpdated", { name: editing.display_name }));
      setEditing(null);
      await refresh();
    } catch (caught) {
      if (isStaleVersionError(caught)) setEditing(null);
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.relationshipFailed")));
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

  async function setAccessEnabled(person: DirectoryPerson, enabled: boolean) {
    if (!person.account) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const path = enabled
        ? "/api/v1/admin/people/{person_id}/access/enable"
        : "/api/v1/admin/people/{person_id}/access/disable";
      const body = enabled
        ? { version: person.account.version }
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
    } catch (caught) {
      if (isStaleVersionError(caught)) await refresh();
      setError(caught instanceof Error ? caught : new LocalizedError(t("directory.accessFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function forceTemporaryPassword(person: DirectoryPerson) {
    if (!person.account) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    setTemporaryPassword(null);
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

  function applySearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setOffset(0);
    setSearch(searchInput.trim());
  }

  function toggleRole(role: Role) {
    setEditRoles((current) =>
      current.includes(role) ? current.filter((item) => item !== role) : [...current, role],
    );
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

  function toggleCreationRole(role: Role) {
    setSelectedRoles((current) =>
      current.includes(role) ? current.filter((item) => item !== role) : [...current, role],
    );
  }

  const people = peopleQuery.data?.items ?? [];
  const total = peopleQuery.data?.total ?? 0;
  const roleOptionsForEditing = roleOptions.filter((option) => {
    if (!editing?.account) return false;
    const isStudent = Boolean(editing.student);
    if (isStudent) return false;
    if (editing.teacher) {
      return ["VICEDEAN", "DEGREE_COORDINATOR"].includes(option.value);
    }
    return !["TEACHER", "STUDENT", "VICEDEAN", "DEGREE_COORDINATOR"].includes(option.value);
  });

  return (
    <section className="page-stack">
      {error ? <ProblemAlert error={error} /> : null}
      {notice ? (
        <p className="form-success" role="status">
          {notice}
        </p>
      ) : null}
      {temporaryPassword ? (
        <article className="panel token-panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("directory.tempPasswordKicker")}</p>
              <h2>{t("directory.tempPasswordTitle")}</h2>
            </div>
            <span className="status-badge status-badge-pending">{t("directory.shownOnce")}</span>
          </div>
          <p>{t("directory.tempPasswordBody", { email: temporaryPassword.email })}</p>
          <code className="token-value">{temporaryPassword.password}</code>
        </article>
      ) : null}

      <div className="admin-grid">
        {canManage ? (
          <article className="panel">
            <p className="panel-kicker">{t("directory.createKicker")}</p>
            <h2>{t("directory.createTitle")}</h2>
            <form className="form-stack" onSubmit={createPerson}>
              <label>
                <span>{t("adminUsers.firstName")}</span>
                <input required value={firstName} onChange={(event) => setFirstName(event.target.value)} />
              </label>
              <label>
                <span>{t("adminUsers.lastName")}</span>
                <input required value={lastName} onChange={(event) => setLastName(event.target.value)} />
              </label>
              <label>
                <span>{t("adminUsers.email")}</span>
                <input
                  required={relationship !== "EXTERNAL"}
                  type="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                />
              </label>
              <label>
                <span>{t("adminUsers.idCardNumber")}</span>
                <input value={idCard} onChange={(event) => setIdCard(event.target.value)} />
              </label>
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
                          <span>{area.code} — {area.name}</span>
                        </label>
                      ))}
                    </div>
                  </fieldset>
                  <fieldset className="checkbox-panel field-span">
                    <legend>{t("people.teacher.degrees")}</legend>
                    <div className="checkbox-grid">
                      {degrees.map((degree) => (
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
                          <span>{degree.code} — {degree.name}</span>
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
                    <input required value={registrar} onChange={(event) => setRegistrar(event.target.value)} />
                  </label>
                  <label>
                    <span>{t("people.student.degree")}</span>
                    <select required value={studentDegree} onChange={(event) => setStudentDegree(event.target.value)}>
                      <option value="">{t("common.select")}</option>
                      {degrees.map((degree) => (
                        <option value={degree.id} key={degree.id}>
                          {degree.code} — {degree.name}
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
                    <input value={organisation} onChange={(event) => setOrganisation(event.target.value)} />
                  </label>
                  <label>
                    <span>{t("people.external.notes")}</span>
                    <textarea rows={3} value={notes} onChange={(event) => setNotes(event.target.value)} />
                  </label>
                </>
              ) : null}

              {responsibilityOptions.length > 0 ? (
                <fieldset className="checkbox-panel field-span">
                  <legend>{t("directory.responsibilities")}</legend>
                  {responsibilityOptions.map((option) => (
                    <div key={option.value}>
                      <label className="checkbox-row">
                        <input
                          type="checkbox"
                          checked={selectedRoles.includes(option.value)}
                          onChange={() => toggleCreationRole(option.value)}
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
                              <span>{degree.code} — {degree.name}</span>
                            </label>
                          ))}
                        </fieldset>
                      ) : null}
                    </div>
                  ))}
                </fieldset>
              ) : null}
              <button className="button" type="submit" disabled={busy || (relationship === "STAFF" && selectedRoles.length === 0)}>
                {busy ? t("common.working") : t("directory.createAction")}
              </button>
            </form>
          </article>
        ) : null}

        <article className={`panel ${canManage ? "panel-wide" : "admin-grid-single"}`}>
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("directory.directoryKicker")}</p>
              <h2>{t("directory.peopleCount", { count: total })}</h2>
            </div>
            <span className="status-badge status-badge-pending">
              {t("common.pageRange", {
                from: total === 0 ? 0 : offset + 1,
                to: Math.min(offset + PAGE_SIZE, total),
                total,
              })}
            </span>
          </div>
          <form className="filter-row" onSubmit={applySearch}>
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
            <div className="table-wrap">
              <table className="data-table admin-users-table directory-table">
                <thead>
                  <tr>
                    <th scope="col">{t("directory.personHeader")}</th>
                    <th scope="col">{t("directory.relationshipHeader")}</th>
                    <th scope="col">{t("directory.accessHeader")}</th>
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
                    const editable = canManage && person.access_visible;
                    const manageable = Boolean(actor && canManagePerson(actor, person));
                    return (
                      <Fragment key={person.id}>
                        <tr className="admin-user-row">
                          <td data-label={t("directory.personHeader")}>
                            <strong>{person.display_name}</strong>
                            <span className="cell-subtitle">{person.email ?? "—"}</span>
                          </td>
                          <td data-label={t("directory.relationshipHeader")}>
                            <div className="role-tags">
                              {relationships.length === 0 ? (
                                <span className="muted">{t("directory.relationship.STAFF")}</span>
                              ) : relationships.map((value) => (
                                <span className="role-tag" key={value}>{t(RELATIONSHIP_KEYS[value])}</span>
                              ))}
                            </div>
                          </td>
                          <td data-label={t("directory.accessHeader")}>
                            <span className="status-cell">
                              <span className={`status-badge ${accountState === "ACTIVE" ? "status-badge-ok" : accountState === "DISABLED" ? "status-badge-error" : "status-badge-pending"}`}>
                                {person.access_visible ? t(STATE_KEYS[accountState]) : t("directory.managedByAdministration")}
                              </span>
                              {account ? <span className="cell-subtitle">{account.login_id}</span> : null}
                              {account?.disabled_reason ? (
                                <span className="cell-subtitle">{t(REASON_KEYS[account.disabled_reason])}</span>
                              ) : null}
                            </span>
                          </td>
                          <td data-label={t("directory.responsibilitiesHeader")}>
                            <div className="role-tags">
                              {roles.filter((role) => role !== "TEACHER" && role !== "STUDENT").length === 0 ? (
                                <span className="muted">{t("directory.noResponsibilities")}</span>
                              ) : roles.filter((role) => role !== "TEACHER" && role !== "STUDENT").map((role) => {
                                const scopes = account?.role_grants.find((grant) => grant.role === role)?.degree_ids ?? [];
                                return (
                                  <span className="role-tag" key={role}>
                                    {roleLabel.get(role) ?? t(ROLE_LABEL_KEYS[role])}
                                    {scopes.length > 0 ? ` · ${scopes.map((id) => degreeLabel.get(id) ?? id).join(", ")}` : ""}
                                  </span>
                                );
                              })}
                            </div>
                          </td>
                          <td data-label={t("directory.lastSignIn")}>
                            {account?.last_login_at ? formatSchoolDateTime(account.last_login_at, locale) : t("adminUsers.never")}
                          </td>
                          <td data-label={t("directory.actionsHeader")}>
                            <div className="action-stack">
                              {editable ? (
                                <button type="button" className="button button-small button-secondary" onClick={() => startEditing(person)}>
                                  {t("common.edit")}
                                </button>
                              ) : null}
                              {account && person.access_visible && manageable ? (
                                <>
                                  {account.state !== "ACTIVE" ? (
                                    <button type="button" className="button button-small button-secondary" onClick={() => void sendFirstLogin(person)} disabled={busy || account.state === "DISABLED"}>
                                      {t("directory.sendLogin")}
                                    </button>
                                  ) : null}
                                  {account.state === "DISABLED" ? (
                                    <button type="button" className="button button-small" onClick={() => void setAccessEnabled(person, true)} disabled={busy}>
                                      {t("directory.enableAccess")}
                                    </button>
                                  ) : (
                                    <button type="button" className="button button-small button-danger" onClick={() => void setAccessEnabled(person, false)} disabled={busy}>
                                      {t("directory.disableAccess")}
                                    </button>
                                  )}
                                  {superuser && account.mfa_enabled ? (
                                    <button type="button" className="button button-small button-secondary" onClick={() => void resetMfa(person)} disabled={busy}>
                                      {t("adminUsers.resetMfa")}
                                    </button>
                                  ) : null}
                                  {superuser ? (
                                    <button type="button" className="button button-small button-secondary" onClick={() => void forceTemporaryPassword(person)} disabled={busy}>
                                      {t("directory.tempPassword")}
                                    </button>
                                  ) : null}
                                </>
                              ) : null}
                              {!person.access_visible && canManage ? (
                                <span className="muted">{t("directory.managedByAdministration")}</span>
                              ) : null}
                            </div>
                          </td>
                        </tr>
                        {editing?.id === person.id ? (
                          <tr>
                            <td className="role-editor-cell" colSpan={6} data-label="">
                              <form className="form-stack" onSubmit={saveIdentity}>
                                <fieldset className="role-editor">
                                  <legend>{t("directory.identityFor", { name: person.display_name })}</legend>
                                  <div className="form-grid">
                                    <label><span>{t("adminUsers.firstName")}</span><input value={editFirstName} onChange={(event) => setEditFirstName(event.target.value)} /></label>
                                    <label><span>{t("adminUsers.lastName")}</span><input value={editLastName} onChange={(event) => setEditLastName(event.target.value)} /></label>
                                    <label><span>{t("adminUsers.email")}</span><input type="email" value={editEmail} onChange={(event) => setEditEmail(event.target.value)} /></label>
                                    <label><span>{t("adminUsers.idCardNumber")}</span><input value={editIdCard} onChange={(event) => setEditIdCard(event.target.value)} /></label>
                                  </div>
                                  <div className="link-row">
                                    <button className="button" type="submit" disabled={busy}>{t("directory.saveIdentity")}</button>
                                    <button type="button" className="button button-secondary" onClick={() => setEditing(null)}>{t("common.cancel")}</button>
                                  </div>
                                </fieldset>
                              </form>
                              {person.teacher ? (
                                <form className="form-stack" onSubmit={saveRelationship}>
                                  <fieldset className="role-editor">
                                    <legend>{t("directory.relationshipFor", { name: person.display_name })}</legend>
                                    <label className="checkbox-row">
                                      <input type="checkbox" checked={editFullTime} onChange={(event) => setEditFullTime(event.target.checked)} />
                                      <span>{t("people.teacher.fullTime")}</span>
                                    </label>
                                    <fieldset className="checkbox-panel">
                                      <legend>{t("people.teacher.areas")}</legend>
                                      <div className="checkbox-grid">
                                        {areas.map((area) => (
                                          <label className="checkbox-row" key={area.id}>
                                            <input type="checkbox" checked={editAreaIds.includes(area.id)} onChange={(event) => setEditAreaIds((current) => event.target.checked ? [...current, area.id] : current.filter((id) => id !== area.id))} />
                                            <span>{area.code} — {area.name}</span>
                                          </label>
                                        ))}
                                      </div>
                                    </fieldset>
                                    <fieldset className="checkbox-panel">
                                      <legend>{t("people.teacher.degrees")}</legend>
                                      <div className="checkbox-grid">
                                        {degrees.map((degree) => (
                                          <label className="checkbox-row" key={degree.id}>
                                            <input type="checkbox" checked={editDegreeIds.includes(degree.id)} onChange={(event) => setEditDegreeIds((current) => event.target.checked ? [...current, degree.id] : current.filter((id) => id !== degree.id))} />
                                            <span>{degree.code} — {degree.name}</span>
                                          </label>
                                        ))}
                                      </div>
                                    </fieldset>
                                    <div className="link-row">
                                      <button className="button" type="submit" disabled={busy}>{t("directory.saveRelationship")}</button>
                                    </div>
                                  </fieldset>
                                </form>
                              ) : null}
                              {person.student ? (
                                <form className="form-stack" onSubmit={saveRelationship}>
                                  <fieldset className="role-editor">
                                    <legend>{t("directory.relationshipFor", { name: person.display_name })}</legend>
                                    <label><span>{t("people.student.registrar")}</span><input value={editRegistrar} onChange={(event) => setEditRegistrar(event.target.value)} /></label>
                                    <label><span>{t("people.student.degree")}</span><select value={editStudentDegree} onChange={(event) => setEditStudentDegree(event.target.value)}>{degrees.map((degree) => <option key={degree.id} value={degree.id}>{degree.code} — {degree.name}</option>)}</select></label>
                                    <div className="link-row"><button className="button" type="submit" disabled={busy}>{t("directory.saveRelationship")}</button></div>
                                  </fieldset>
                                </form>
                              ) : null}
                              {person.external ? (
                                <form className="form-stack" onSubmit={saveRelationship}>
                                  <fieldset className="role-editor">
                                    <legend>{t("directory.relationshipFor", { name: person.display_name })}</legend>
                                    <label><span>{t("people.external.organisation")}</span><input value={editOrganisation} onChange={(event) => setEditOrganisation(event.target.value)} /></label>
                                    <label><span>{t("people.external.notes")}</span><textarea rows={3} value={editNotes} onChange={(event) => setEditNotes(event.target.value)} /></label>
                                    <div className="link-row"><button className="button" type="submit" disabled={busy}>{t("directory.saveRelationship")}</button></div>
                                  </fieldset>
                                </form>
                              ) : null}
                              {person.account && roleOptionsForEditing.length > 0 ? (
                                <form className="form-stack" onSubmit={saveRoles}>
                                  <fieldset className="role-editor">
                                    <legend>{t("directory.responsibilitiesFor", { name: person.display_name })}</legend>
                                    {roleOptionsForEditing.map((option) => (
                                      <div key={option.value}>
                                        <label className="checkbox-row">
                                          <input type="checkbox" checked={editRoles.includes(option.value)} onChange={() => toggleRole(option.value)} />
                                          <span>
                                            {t(ROLE_LABEL_KEYS[option.value])}
                                            <small>{t(`role.${option.value}.description` as TranslationKey)}</small>
                                          </span>
                                        </label>
                                        {option.value === "DEGREE_COORDINATOR" && editRoles.includes(option.value) ? (
                                          <fieldset className="role-editor">
                                            <legend>{t("adminUsers.degreeScope")}</legend>
                                            {degrees.map((degree) => (
                                              <label className="checkbox-row" key={degree.id}>
                                                <input type="checkbox" checked={(editScopes[option.value] ?? []).includes(degree.id)} onChange={() => toggleRoleScope(option.value, degree.id)} />
                                                <span>{degree.code} — {degree.name}</span>
                                              </label>
                                            ))}
                                          </fieldset>
                                        ) : null}
                                      </div>
                                    ))}
                                    <div className="link-row">
                                      <button className="button" type="submit" disabled={busy}>{t("directory.saveResponsibilities")}</button>
                                    </div>
                                  </fieldset>
                                </form>
                              ) : null}
                              {person.account && person.access_visible ? (
                                <fieldset className="role-editor">
                                  <legend>{t("directory.accessActions")}</legend>
                                  <label>
                                    <span>{t("directory.disableReason")}</span>
                                    <select value={disableReason} onChange={(event) => setDisableReason(event.target.value as DisabledReason)}>
                                      {(Object.keys(REASON_KEYS) as DisabledReason[]).map((reason) => (
                                        <option value={reason} key={reason}>{t(REASON_KEYS[reason])}</option>
                                      ))}
                                    </select>
                                  </label>
                                  <div className="link-row">
                                    {person.account.state === "DISABLED" ? (
                                      <button type="button" className="button" onClick={() => void setAccessEnabled(person, true)} disabled={busy}>{t("directory.enableAccess")}</button>
                                    ) : (
                                      <button type="button" className="button button-danger" onClick={() => void setAccessEnabled(person, false)} disabled={busy}>{t("directory.disableAccess")}</button>
                                    )}
                                  </div>
                                </fieldset>
                              ) : null}
                            </td>
                          </tr>
                        ) : null}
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
      </div>
    </section>
  );
}
