import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Fragment, type FormEvent, useState } from "react";

import { api, ApiRequestError, isApiProblem, isStaleVersionError } from "../api/client";
import type { components } from "../api/schema";
import { isSuperuser, useAuth, type Role, type UserRead } from "../auth/session";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { formatSchoolDateTime } from "../i18n/format";
import {
  ROLE_DESCRIPTION_KEYS,
  ROLE_LABEL_KEYS,
} from "../i18n/roles";
import type { TranslationKey } from "../i18n/resources";
import { LocalizedError } from "../errors";

type UserList = components["schemas"]["UserList"];
type RoleList = components["schemas"]["RoleList"];
type DegreeList = components["schemas"]["DegreeList"];
type MfaPolicy = components["schemas"]["MfaPolicyRead"];
type UserStatus = components["schemas"]["UserStatus"];

type TokenNotice = {
  kind: "activation" | "reset";
  token: string;
  expiresAt: string;
  email: string;
};

const PAGE_SIZE = 25;

const USER_STATUS_KEYS: Record<UserStatus, TranslationKey> = {
  ACTIVE: "userStatus.ACTIVE",
  PENDING_ACTIVATION: "userStatus.PENDING_ACTIVATION",
  DISABLED: "userStatus.DISABLED",
};

function requestError(status: number, error: unknown): ApiRequestError {
  return new ApiRequestError(status, isApiProblem(error) ? error : undefined);
}

function canManageTarget(actor: UserRead, target: UserRead): boolean {
  if (actor.roles.includes("SUPERUSER")) {
    return true;
  }
  if (!actor.roles.includes("CLERK_ADMIN")) {
    return false;
  }
  return !target.roles.some((role) => role === "SUPERUSER" || role === "CLERK_ADMIN");
}

function statusTone(status: UserStatus): string {
  switch (status) {
    case "ACTIVE":
      return "status-badge-ok";
    case "PENDING_ACTIVATION":
      return "status-badge-pending";
    default:
      return "status-badge-error";
  }
}

export function AdminUsersPage() {
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<UserStatus | "">("");
  const [offset, setOffset] = useState(0);
  const [loginId, setLoginId] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [email, setEmail] = useState("");
  const [idCardNumber, setIdCardNumber] = useState("");
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [tokenNotice, setTokenNotice] = useState<TokenNotice | null>(null);
  const [busy, setBusy] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editRoles, setEditRoles] = useState<Role[]>([]);
  const [editScopes, setEditScopes] = useState<Record<string, string[]>>({});
  const [editVersion, setEditVersion] = useState(1);
  const [editFirstName, setEditFirstName] = useState("");
  const [editLastName, setEditLastName] = useState("");
  const [editEmail, setEditEmail] = useState("");
  const [editIdCard, setEditIdCard] = useState("");

  const usersQuery = useQuery({
    queryKey: ["admin", "users", search, statusFilter, offset],
    queryFn: async () => {
      const { data, error: problem, response } = await api.GET("/api/v1/admin/users", {
        params: {
          query: {
            search: search || undefined,
            status: statusFilter || undefined,
            limit: PAGE_SIZE,
            offset,
          },
        },
      });
      if (!data) {
        throw requestError(response.status, problem);
      }
      return data as UserList;
    },
  });

  const degreesQuery = useQuery({
    queryKey: ["reference", "degrees"],
    queryFn: async () => {
      const { data, error: problem, response } = await api.GET("/api/v1/degrees", {
        params: { query: { limit: 100, offset: 0 } },
      });
      if (!data) {
        throw requestError(response.status, problem);
      }
      return data as DegreeList;
    },
  });

  const rolesQuery = useQuery({
    queryKey: ["admin", "roles"],
    queryFn: async () => {
      const { data, error: problem, response } = await api.GET("/api/v1/admin/roles");
      if (!data) {
        throw requestError(response.status, problem);
      }
      return data as RoleList;
    },
  });

  const mfaPolicyQuery = useQuery({
    queryKey: ["admin", "mfa-policy"],
    enabled: session ? isSuperuser(session.user) : false,
    queryFn: async () => {
      const { data, error: problem, response } = await api.GET("/api/v1/admin/mfa-policy");
      if (!data) {
        throw requestError(response.status, problem);
      }
      return data as MfaPolicy;
    },
  });

  if (!session) {
    return null;
  }
  const actor = session.user;
  const superuser = isSuperuser(actor);
  const roleOptions = rolesQuery.data?.roles ?? [];
  const degrees = degreesQuery.data?.items ?? [];
  const roleLabel = new Map(
    roleOptions.map((option) => [option.value, t(ROLE_LABEL_KEYS[option.value])]),
  );

  async function refreshUsers() {
    await queryClient.invalidateQueries({ queryKey: ["admin", "users"] });
  }

  async function createUser(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    setTokenNotice(null);
    try {
      const { data, error: problem, response } = await api.POST("/api/v1/admin/users", {
        body: {
          login_id: loginId,
          first_name: firstName,
          last_name: lastName,
          email,
          id_card_number: idCardNumber || undefined,
        },
      });
      if (!data) {
        throw requestError(response.status, problem);
      }
      setTokenNotice({
        kind: "activation",
        token: data.activation_token,
        expiresAt: data.activation_expires_at,
        email: data.user.email,
      });
      setNotice(t("adminUsers.invitationCreated", { email: data.user.email }));
      setLoginId("");
      setFirstName("");
      setLastName("");
      setEmail("");
      setIdCardNumber("");
      await refreshUsers();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("adminUsers.invitationFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function issueToken(user: UserRead, kind: "activation" | "reset") {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const result =
        kind === "activation"
          ? await api.POST("/api/v1/admin/users/{user_id}/activation-token", {
              params: { path: { user_id: user.id } },
            })
          : await api.POST("/api/v1/admin/users/{user_id}/password-reset-token", {
              params: { path: { user_id: user.id } },
            });
      if (!result.data) {
        throw requestError(result.response.status, result.error);
      }
      setTokenNotice({
        kind,
        token: result.data.token,
        expiresAt: result.data.expires_at,
        email: user.email,
      });
      setNotice(
        kind === "activation"
          ? t("adminUsers.activationTokenIssued")
          : t("adminUsers.resetTokenIssued"),
      );
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("adminUsers.tokenFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function changeStatus(user: UserRead, status: UserStatus) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { data, error: problem, response } = await api.PATCH(
        "/api/v1/admin/users/{user_id}",
        {
          params: { path: { user_id: user.id } },
          body: { status, version: user.version },
        },
      );
      if (!data) {
        throw requestError(response.status, problem);
      }
      setNotice(
        t("adminUsers.statusChanged", {
          email: data.email,
          status: t(USER_STATUS_KEYS[data.status]),
        }),
      );
      await refreshUsers();
    } catch (caught) {
      if (isStaleVersionError(caught) && editingId === user.id) {
        setEditingId(null);
      }
      setError(caught instanceof Error ? caught : new LocalizedError(t("adminUsers.statusFailed")));
      await refreshUsers();
    } finally {
      setBusy(false);
    }
  }

  async function resetMfa(user: UserRead) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { data, error: problem, response } = await api.POST(
        "/api/v1/admin/users/{user_id}/reset-mfa",
        { params: { path: { user_id: user.id } } },
      );
      if (!data) {
        throw requestError(response.status, problem);
      }
      setNotice(t("adminUsers.mfaReset", { email: data.email }));
      await refreshUsers();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("adminUsers.mfaResetFailed")));
      await refreshUsers();
    } finally {
      setBusy(false);
    }
  }

  function startEditing(user: UserRead) {
    setEditingId(user.id);
    setEditRoles([...user.roles]);
    setEditScopes(
      Object.fromEntries(
        user.role_grants.map((grant) => [grant.role, [...(grant.degree_ids ?? [])]]),
      ),
    );
    setEditVersion(user.version);
    setEditFirstName(user.first_name);
    setEditLastName(user.last_name);
    setEditEmail(user.email);
    setEditIdCard(user.id_card_number ?? "");
    setError(null);
  }

  function toggleRole(role: Role) {
    setEditRoles((current) =>
      current.includes(role) ? current.filter((item) => item !== role) : [...current, role],
    );
  }

  function toggleDegree(role: Role, degreeId: string) {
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

  async function saveIdentity(user: UserRead) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { data, error: problem, response } = await api.PATCH(
        "/api/v1/admin/users/{user_id}",
        {
          params: { path: { user_id: user.id } },
          body: {
            first_name: editFirstName,
            last_name: editLastName,
            email: editEmail,
            id_card_number: editIdCard,
            version: user.version,
          },
        },
      );
      if (!data) {
        throw requestError(response.status, problem);
      }
      setNotice(t("adminUsers.identityUpdated", { email: data.email }));
      setEditingId(null);
      await refreshUsers();
    } catch (caught) {
      if (isStaleVersionError(caught)) {
        setEditingId(null);
      }
      setError(caught instanceof Error ? caught : new LocalizedError(t("adminUsers.identityFailed")));
      await refreshUsers();
    } finally {
      setBusy(false);
    }
  }

  async function saveRoles(user: UserRead) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { data, error: problem, response } = await api.PUT(
        "/api/v1/admin/users/{user_id}/roles",
        {
          params: { path: { user_id: user.id } },
          body: {
            grants: editRoles.map((role) => ({
              role,
              degree_ids: role === "DEGREE_COORDINATOR" ? (editScopes[role] ?? []) : [],
            })),
            version: editVersion,
          },
        },
      );
      if (!data) {
        throw requestError(response.status, problem);
      }
      setNotice(t("adminUsers.rolesUpdated", { email: data.email }));
      setEditingId(null);
      await refreshUsers();
    } catch (caught) {
      if (isStaleVersionError(caught)) {
        setEditingId(null);
      }
      setError(caught instanceof Error ? caught : new LocalizedError(t("adminUsers.rolesFailed")));
      await refreshUsers();
    } finally {
      setBusy(false);
    }
  }

  async function toggleMfaPolicy(required: boolean) {
    if (!mfaPolicyQuery.data) {
      return;
    }
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { data, error: problem, response } = await api.PUT("/api/v1/admin/mfa-policy", {
        body: {
          clerks_required: required,
          version: mfaPolicyQuery.data.version,
        },
      });
      if (!data) {
        throw requestError(response.status, problem);
      }
      setNotice(t("adminUsers.mfaPolicyUpdated"));
      await queryClient.invalidateQueries({ queryKey: ["admin", "mfa-policy"] });
      await refreshUsers();
    } catch (caught) {
      if (isStaleVersionError(caught)) {
        await queryClient.invalidateQueries({ queryKey: ["admin", "mfa-policy"] });
      }
      setError(caught instanceof Error ? caught : new LocalizedError(t("adminUsers.mfaPolicyFailed")));
    } finally {
      setBusy(false);
    }
  }

  function applySearch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setOffset(0);
    setSearch(searchInput.trim());
  }

  const users = usersQuery.data?.items ?? [];
  const total = usersQuery.data?.total ?? 0;

  return (
    <section className="page-stack">
      {error ? <ProblemAlert error={error} /> : null}
      {notice ? (
        <p className="form-success" role="status">
          {notice}
        </p>
      ) : null}

      {tokenNotice ? (
        <article className="panel token-panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("adminUsers.tokenKicker")}</p>
              <h2>
                {tokenNotice.kind === "activation"
                  ? t("adminUsers.activationLink")
                  : t("adminUsers.resetLink")}
              </h2>
            </div>
            <span className="status-badge status-badge-pending">
              {t("adminUsers.shownOnce")}
            </span>
          </div>
          <p>
            {t("adminUsers.sendLink", {
              email: tokenNotice.email,
              date: formatSchoolDateTime(tokenNotice.expiresAt, locale),
            })}
          </p>
          <code className="token-value">{tokenNotice.token}</code>
          <div className="link-row">
            <a
              className="button"
              href={`/${tokenNotice.kind === "activation" ? "activate" : "reset-password"}?token=${encodeURIComponent(tokenNotice.token)}`}
            >
              {t("adminUsers.openLink")}
            </a>
          </div>
        </article>
      ) : null}

      {superuser && mfaPolicyQuery.data ? (
        <article className="panel security-policy-panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("adminUsers.mfaPolicyKicker")}</p>
              <h2>{t("adminUsers.mfaPolicyTitle")}</h2>
            </div>
            <span className="status-badge status-badge-pending">
              {mfaPolicyQuery.data.clerks_required
                ? t("adminUsers.mfaPolicyEnabled")
                : t("adminUsers.mfaPolicyDisabled")}
            </span>
          </div>
          <label className="checkbox-row">
            <input
              type="checkbox"
              checked={mfaPolicyQuery.data.clerks_required}
              disabled={busy}
              onChange={(event) => void toggleMfaPolicy(event.target.checked)}
            />
            <span>
              {t("adminUsers.mfaPolicyToggle")}
              <small>{t("adminUsers.mfaPolicyHelp")}</small>
            </span>
          </label>
        </article>
      ) : null}
      {superuser && mfaPolicyQuery.isError ? (
        <ProblemAlert error={mfaPolicyQuery.error} />
      ) : null}

      <div className="admin-grid">
        <article className="panel">
          <p className="panel-kicker">{t("adminUsers.inviteKicker")}</p>
          <h2>{t("adminUsers.createTitle")}</h2>
          <form className="form-stack" onSubmit={createUser}>
            <label>
              <span>{t("adminUsers.loginId")}</span>
              <input
                required
                autoComplete="username"
                value={loginId}
                onChange={(event) => setLoginId(event.target.value)}
              />
            </label>
            <label>
              <span>{t("adminUsers.firstName")}</span>
              <input
                required
                value={firstName}
                onChange={(event) => setFirstName(event.target.value)}
              />
            </label>
            <label>
              <span>{t("adminUsers.lastName")}</span>
              <input
                required
                value={lastName}
                onChange={(event) => setLastName(event.target.value)}
              />
            </label>
            <label>
              <span>{t("adminUsers.email")}</span>
              <input
                type="email"
                required
                value={email}
                onChange={(event) => setEmail(event.target.value)}
              />
            </label>
            <label>
              <span>{t("adminUsers.idCardNumber")}</span>
              <input
                value={idCardNumber}
                onChange={(event) => setIdCardNumber(event.target.value)}
              />
            </label>
            <button className="button" type="submit" disabled={busy}>
              {busy ? t("common.working") : t("adminUsers.createInvitation")}
            </button>
          </form>
        </article>

        <article className="panel panel-wide">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("adminUsers.directoryKicker")}</p>
              <h2>{t("adminUsers.accountCount", { count: total })}</h2>
            </div>
            <span className="status-badge status-badge-pending">
              {t("adminUsers.perPage", { count: PAGE_SIZE })}
            </span>
          </div>
          <form className="filter-row" onSubmit={applySearch}>
            <label>
              <span>{t("common.search")}</span>
              <input
                placeholder={t("adminUsers.searchPlaceholder")}
                value={searchInput}
                onChange={(event) => setSearchInput(event.target.value)}
              />
            </label>
            <label>
              <span>{t("common.status")}</span>
              <select
                value={statusFilter}
                onChange={(event) => {
                  setOffset(0);
                  setStatusFilter(event.target.value as UserStatus | "");
                }}
              >
                <option value="">{t("common.allStatuses")}</option>
                <option value="ACTIVE">{t("userStatus.ACTIVE")}</option>
                <option value="PENDING_ACTIVATION">{t("adminUsers.pendingActivation")}</option>
                <option value="DISABLED">{t("userStatus.DISABLED")}</option>
              </select>
            </label>
            <button className="button button-secondary" type="submit">
              {t("common.apply")}
            </button>
          </form>

          {usersQuery.isPending ? <p className="loading-line">{t("adminUsers.loading")}</p> : null}
          {usersQuery.isError ? (
            <ProblemAlert error={usersQuery.error ?? new LocalizedError(t("adminUsers.loadFailed"))} />
          ) : null}
          {!usersQuery.isPending && !usersQuery.isError && users.length === 0 ? (
            <p className="empty-state">{t("adminUsers.empty")}</p>
          ) : null}

          {users.length > 0 ? (
            <div className="table-wrap">
              <table className="data-table admin-users-table">
                <thead>
                  <tr>
                    <th scope="col">{t("adminUsers.accountHeader")}</th>
                    <th scope="col">{t("adminUsers.rolesHeader")}</th>
                    <th scope="col">{t("adminUsers.statusHeader")}</th>
                    <th scope="col">{t("adminUsers.lastSignIn")}</th>
                    <th scope="col">{t("adminUsers.actionsHeader")}</th>
                  </tr>
                </thead>
                <tbody>
                  {users.map((user) => {
                    const manageable = canManageTarget(actor, user);
                    const editing = editingId === user.id;
                    return (
                      <Fragment key={user.id}>
                        <tr className="admin-user-row">
                          <td data-label={t("adminUsers.accountHeader")}>
                            <strong>{user.display_name}</strong>
                            <span className="cell-subtitle">{user.login_id}</span>
                            <span className="cell-subtitle">{user.email}</span>
                          </td>
                          <td data-label={t("adminUsers.rolesHeader")}>
                            <div className="role-tags">
                              {user.roles.length === 0 ? (
                                <span className="muted">{t("adminUsers.noRoles")}</span>
                              ) : (
                                user.roles.map((role) => {
                                  const degreeIds =
                                    user.role_grants.find((grant) => grant.role === role)
                                      ?.degree_ids ?? [];
                                  const degreeCodes = degreeIds
                                    .map((degreeId) => degrees.find((degree) => degree.id === degreeId)?.code)
                                    .filter(Boolean)
                                    .join(", ");
                                  return (
                                    <span className="role-tag" key={role}>
                                      {roleLabel.get(role) ?? role}
                                      {degreeCodes ? ` · ${degreeCodes}` : ""}
                                    </span>
                                  );
                                })
                              )}
                            </div>
                          </td>
                          <td className="status-column" data-label={t("adminUsers.statusHeader")}>
                            <span className="status-cell">
                              <span className={`status-badge ${statusTone(user.status)}`}>
                                {t(USER_STATUS_KEYS[user.status])}
                              </span>
                              {user.mfa_enabled ? (
                                <span className="cell-subtitle">{t("adminUsers.mfaEnabled")}</span>
                              ) : null}
                            </span>
                          </td>
                          <td data-label={t("adminUsers.lastSignIn")}>
                            {user.last_login_at
                              ? formatSchoolDateTime(user.last_login_at, locale)
                              : t("adminUsers.never")}
                          </td>
                          <td data-label={t("adminUsers.actionsHeader")}>
                            <div className="action-stack">
                              {manageable ? (
                                <>
                                  <button
                                    type="button"
                                    className="button button-small button-secondary"
                                    onClick={() => startEditing(user)}
                                    disabled={!roleOptions.length}
                                  >
                                    {t("adminUsers.editRoles")}
                                  </button>
                                  {user.status === "PENDING_ACTIVATION" ? (
                                    <button
                                      type="button"
                                      className="button button-small"
                                      onClick={() => void issueToken(user, "activation")}
                                      disabled={busy}
                                    >
                                      {t("adminUsers.newActivationLink")}
                                    </button>
                                  ) : null}
                                  {user.status === "ACTIVE" ? (
                                    <>
                                      <button
                                        type="button"
                                        className="button button-small button-secondary"
                                        onClick={() => void issueToken(user, "reset")}
                                        disabled={busy}
                                      >
                                        {t("adminUsers.resetToken")}
                                      </button>
                                      {superuser && user.mfa_enabled ? (
                                        <button
                                          type="button"
                                          className="button button-small button-secondary"
                                          onClick={() => void resetMfa(user)}
                                          disabled={busy}
                                        >
                                          {t("adminUsers.resetMfa")}
                                        </button>
                                      ) : null}
                                      <button
                                        type="button"
                                        className="button button-small button-danger"
                                        onClick={() => void changeStatus(user, "DISABLED")}
                                        disabled={busy}
                                      >
                                        {t("common.disable")}
                                      </button>
                                    </>
                                  ) : null}
                                  {user.status === "DISABLED" ? (
                                    <button
                                      type="button"
                                      className="button button-small"
                                      onClick={() => void changeStatus(user, "ACTIVE")}
                                      disabled={busy}
                                    >
                                      {t("common.enable")}
                                    </button>
                                  ) : null}
                                </>
                              ) : (
                                <span className="muted">{t("adminUsers.managedBySuperuser")}</span>
                              )}
                            </div>
                          </td>
                        </tr>
                        {editing ? (
                          <tr>
                            <td className="role-editor-cell" colSpan={5} data-label="">
                              <fieldset className="role-editor">
                                <legend>{t("adminUsers.identityFor", { email: user.email })}</legend>
                                <div className="form-stack">
                                  <label>
                                    <span>{t("adminUsers.loginId")}</span>
                                    <input value={user.login_id} readOnly />
                                  </label>
                                  <label>
                                    <span>{t("adminUsers.firstName")}</span>
                                    <input
                                      value={editFirstName}
                                      onChange={(event) => setEditFirstName(event.target.value)}
                                    />
                                  </label>
                                  <label>
                                    <span>{t("adminUsers.lastName")}</span>
                                    <input
                                      value={editLastName}
                                      onChange={(event) => setEditLastName(event.target.value)}
                                    />
                                  </label>
                                  <label>
                                    <span>{t("adminUsers.email")}</span>
                                    <input
                                      type="email"
                                      value={editEmail}
                                      onChange={(event) => setEditEmail(event.target.value)}
                                    />
                                  </label>
                                  <label>
                                    <span>{t("adminUsers.idCardNumber")}</span>
                                    <input
                                      value={editIdCard}
                                      onChange={(event) => setEditIdCard(event.target.value)}
                                    />
                                  </label>
                                  <div className="link-row">
                                    <button
                                      type="button"
                                      className="button"
                                      onClick={() => void saveIdentity(user)}
                                      disabled={busy}
                                    >
                                      {t("adminUsers.saveIdentity")}
                                    </button>
                                  </div>
                                </div>
                              </fieldset>
                              <fieldset className="role-editor">
                                <legend>{t("adminUsers.rolesFor", { email: user.email })}</legend>
                                {roleOptions.map((option) => (
                                  <div key={option.value}>
                                    <label className="checkbox-row">
                                      <input
                                        type="checkbox"
                                        checked={editRoles.includes(option.value)}
                                        disabled={!option.grantable}
                                        onChange={() => toggleRole(option.value)}
                                      />
                                      <span>
                                        <strong>{t(ROLE_LABEL_KEYS[option.value])}</strong>
                                        <small>{t(ROLE_DESCRIPTION_KEYS[option.value])}</small>
                                      </span>
                                    </label>
                                    {option.requires_scope && editRoles.includes(option.value) ? (
                                      <fieldset className="role-editor">
                                        <legend>{t("adminUsers.degreeScope")}</legend>
                                        {degrees.map((degree) => (
                                          <label key={degree.id} className="checkbox-row">
                                            <input
                                              type="checkbox"
                                              checked={(editScopes[option.value] ?? []).includes(
                                                degree.id,
                                              )}
                                              onChange={() => toggleDegree(option.value, degree.id)}
                                            />
                                            <span>{degree.name}</span>
                                          </label>
                                        ))}
                                      </fieldset>
                                    ) : null}
                                  </div>
                                ))}
                                <div className="link-row">
                                  <button
                                    type="button"
                                    className="button"
                                    onClick={() => void saveRoles(user)}
                                    disabled={busy}
                                  >
                                    {t("adminUsers.saveRoles")}
                                  </button>
                                  <button
                                    type="button"
                                    className="button button-secondary"
                                    onClick={() => setEditingId(null)}
                                  >
                                    {t("common.cancel")}
                                  </button>
                                </div>
                              </fieldset>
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
            <button
              type="button"
              className="button button-secondary"
              disabled={offset === 0}
              onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
            >
              {t("common.previous")}
            </button>
            <span>
              {t("common.pageRange", {
                from: total === 0 ? 0 : offset + 1,
                to: Math.min(offset + PAGE_SIZE, total),
                total,
              })}
            </span>
            <button
              type="button"
              className="button button-secondary"
              disabled={offset + PAGE_SIZE >= total}
              onClick={() => setOffset(offset + PAGE_SIZE)}
            >
              {t("common.next")}
            </button>
          </div>
        </article>
      </div>
    </section>
  );
}
