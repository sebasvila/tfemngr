import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, lazy, Suspense, useEffect, useState } from "react";

import { api, isStaleVersionError } from "../api/client";
import { unwrap, unwrapVoid } from "../api/request";
import { hasAdminRole, isSuperuser, useAuth } from "../auth/session";
import { ActionFeedback } from "../components/ActionFeedback";
import { LocalizedError } from "../errors";
import { useI18n } from "../i18n";
import { ROLE_LABEL_KEYS } from "../i18n/roles";
import { sortDirectoryPeople } from "./directoryOrder";
import { DirectoryAccountDialogs } from "./directory/DirectoryAccountDialogs";
import { DirectoryFilters } from "./directory/DirectoryFilters";
import { DirectoryTable } from "./directory/DirectoryTable";
import {
  PAGE_SIZE,
  type AccessState,
  type DirectoryAccountAction,
  type DirectoryPerson,
  type DisabledReason,
  type PersonRelationship,
} from "./directory/directoryRules";

const DirectoryCreateDrawer = lazy(() =>
  import("./directory/DirectoryCreateDrawer").then((module) => ({
    default: module.DirectoryCreateDrawer,
  })),
);

const DirectoryEditDrawer = lazy(() =>
  import("./directory/DirectoryEditDrawer").then((module) => ({
    default: module.DirectoryEditDrawer,
  })),
);

export function DirectoryPage() {
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [relationshipFilter, setRelationshipFilter] = useState<
    PersonRelationship | ""
  >("");
  const [stateFilter, setStateFilter] = useState<AccessState | "">("");
  const [offset, setOffset] = useState(0);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [editing, setEditing] = useState<DirectoryPerson | null>(null);
  const [disableReason, setDisableReason] =
    useState<DisabledReason>("ADMINISTRATIVE");
  const [disableTarget, setDisableTarget] =
    useState<DirectoryPerson | null>(null);
  const [accountAction, setAccountAction] =
    useState<DirectoryAccountAction | null>(null);
  const [temporaryPassword, setTemporaryPassword] = useState<{
    email: string;
    password: string;
  } | null>(null);

  const actor = session?.user ?? null;
  const canManage = actor ? hasAdminRole(actor) : false;
  const superuser = actor ? isSuperuser(actor) : false;

  const peopleQuery = useQuery({
    queryKey: [
      "directory",
      "people",
      search,
      relationshipFilter,
      stateFilter,
      offset,
    ],
    queryFn: async () => {
      const data = await unwrap(
        await api.GET("/api/v1/admin/people", {
          params: {
            query: {
              search: search || undefined,
              relationship: relationshipFilter || undefined,
              state: stateFilter || undefined,
              limit: PAGE_SIZE,
              offset,
            },
          },
        }),
      );
      return data;
    },
  });

  const degreesQuery = useQuery({
    queryKey: ["reference", "degrees", "directory"],
    queryFn: async () => {
      const data = await unwrap(
        await api.GET("/api/v1/degrees", {
          params: { query: { limit: 100, offset: 0 } },
        }),
      );
      return data;
    },
  });

  const areasQuery = useQuery({
    queryKey: ["reference", "knowledge-areas", "directory"],
    queryFn: async () => {
      const data = await unwrap(
        await api.GET("/api/v1/knowledge-areas", {
          params: { query: { limit: 100, offset: 0 } },
        }),
      );
      return data;
    },
  });

  const rolesQuery = useQuery({
    queryKey: ["admin", "roles", "directory"],
    enabled: canManage,
    queryFn: async () => {
      const data = await unwrap(await api.GET("/api/v1/admin/roles"));
      return data;
    },
  });

  // The side drawers own their scroll lock; these page-level dialogs do not.
  useEffect(() => {
    if (!disableTarget && !accountAction && !temporaryPassword) return;
    const previousBodyOverflow = document.body.style.overflow;
    const previousHtmlOverflow = document.documentElement.style.overflow;
    document.body.style.overflow = "hidden";
    document.documentElement.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = previousBodyOverflow;
      document.documentElement.style.overflow = previousHtmlOverflow;
    };
  }, [disableTarget, accountAction, temporaryPassword]);

  if (!session || !actor) return null;

  const degrees = degreesQuery.data?.items ?? [];
  const areas = areasQuery.data?.items ?? [];
  const roleOptions = (rolesQuery.data?.roles ?? []).filter(
    (option) => option.grantable,
  );
  const roleLabel = new Map(
    roleOptions.map((option) => [
      option.value,
      t(ROLE_LABEL_KEYS[option.value]),
    ]),
  );
  const degreeLabel = new Map(
    degrees.map((degree) => [degree.id, degree.code]),
  );
  const degreeName = new Map(
    degrees.map((degree) => [degree.id, degree.name]),
  );
  const people = sortDirectoryPeople<DirectoryPerson>(
    peopleQuery.data?.items ?? [],
    locale,
  );
  const total = peopleQuery.data?.total ?? 0;

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["directory"] });
  }

  function openCreateDrawer() {
    setError(null);
    setCreateOpen(true);
  }

  function startEditing(person: DirectoryPerson) {
    setEditing(person);
    setError(null);
    setNotice(null);
    setTemporaryPassword(null);
  }

  async function handleCreated(email: string) {
    setNotice(t("directory.created", { email }));
    setCreateOpen(false);
    await refresh();
  }

  async function handleEditSaved(name: string) {
    setNotice(t("directory.personUpdated", { name }));
    setEditing(null);
    await refresh();
  }

  async function handleProfileAdded(name: string) {
    setNotice(t("directory.profileAdded", { name }));
    setEditing(null);
    await refresh();
  }

  async function handleEditStale(caught: Error) {
    setEditing(null);
    setError(caught);
    await refresh();
  }

  async function sendFirstLogin(person: DirectoryPerson) {
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await unwrapVoid(
        await api.POST("/api/v1/admin/people/{person_id}/first-login", {
          params: { path: { person_id: person.id } },
        }),
      );
      setNotice(
        t("directory.firstLoginSent", { email: person.email ?? "" }),
      );
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("directory.firstLoginFailed")),
      );
    } finally {
      setBusy(false);
    }
  }

  async function setAccessEnabled(
    person: DirectoryPerson,
    enabled: boolean,
  ): Promise<boolean> {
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
      const data = await unwrap(
        await api.POST(path, {
          params: { path: { person_id: person.id } },
          body,
        }),
      );
      setNotice(
        enabled
          ? t("directory.accessEnabled", { email: data.email ?? "" })
          : t("directory.accessDisabled", { email: data.email ?? "" }),
      );
      await refresh();
      return true;
    } catch (caught) {
      if (isStaleVersionError(caught)) await refresh();
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("directory.accessFailed")),
      );
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function confirmDisable() {
    if (!disableTarget) return;
    if (await setAccessEnabled(disableTarget, false)) {
      setDisableTarget(null);
    }
  }

  async function forceTemporaryPassword(person: DirectoryPerson) {
    if (!person.account) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    setTemporaryPassword(null);
    try {
      const data = await unwrap(
        await api.POST(
          "/api/v1/admin/people/{person_id}/temporary-password",
          { params: { path: { person_id: person.id } } },
        ),
      );
      setTemporaryPassword({
        email: person.email ?? "",
        password: data.temporary_password,
      });
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("directory.tempPasswordFailed")),
      );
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
      await unwrapVoid(
        await api.POST("/api/v1/admin/users/{user_id}/reset-mfa", {
          params: { path: { user_id: person.account.user_id } },
        }),
      );
      setNotice(
        t("directory.mfaReset", { email: person.email ?? "" }),
      );
      await refresh();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("directory.mfaResetFailed")),
      );
    } finally {
      setBusy(false);
    }
  }

  async function setMfaRequirement(
    person: DirectoryPerson,
    required: boolean,
  ) {
    if (!person.account) return;
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await unwrapVoid(
        await api.PUT("/api/v1/admin/people/{person_id}/mfa-requirement", {
          params: { path: { person_id: person.id } },
          body: { required, version: person.account.version },
        }),
      );
      setNotice(
        required
          ? t("directory.mfaRequirementEnabled", {
              email: person.email ?? "",
            })
          : t("directory.mfaRequirementDisabled", {
              email: person.email ?? "",
            }),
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

  function confirmAccountAction() {
    if (!accountAction) return;
    const { kind, person } = accountAction;
    void (kind === "resetMfa"
      ? resetMfa(person)
      : forceTemporaryPassword(person)
    ).finally(() => setAccountAction(null));
  }

  return (
    <section className="page-stack">
      <ActionFeedback error={error} notice={notice} />
      <div className="admin-grid admin-grid-single">
        <article className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">
                {t("directory.directoryKicker")}
              </p>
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

          <DirectoryFilters
            searchInput={searchInput}
            relationshipFilter={relationshipFilter}
            stateFilter={stateFilter}
            onSearchInputChange={setSearchInput}
            onRelationshipFilterChange={(value) => {
              setOffset(0);
              setRelationshipFilter(value);
            }}
            onStateFilterChange={(value) => {
              setOffset(0);
              setStateFilter(value);
            }}
            onSubmit={applySearch}
          />

          <DirectoryTable
            people={people}
            total={total}
            offset={offset}
            isPending={peopleQuery.isPending}
            error={
              peopleQuery.isError
                ? (peopleQuery.error ??
                  new LocalizedError(t("directory.loadFailed")))
                : null
            }
            actor={actor}
            canManage={canManage}
            superuser={superuser}
            busy={busy}
            roleLabel={roleLabel}
            degreeLabel={degreeLabel}
            degreeName={degreeName}
            onPage={setOffset}
            onEdit={startEditing}
            onSendFirstLogin={(person) => void sendFirstLogin(person)}
            onSetAccessEnabled={(person, enabled) => {
              void setAccessEnabled(person, enabled);
            }}
            onDisableAccess={setDisableTarget}
            onSetMfaRequirement={(person, required) => {
              void setMfaRequirement(person, required);
            }}
            onAccountAction={setAccountAction}
          />
        </article>
      </div>

      {createOpen && canManage ? (
        <Suspense
          fallback={
            <p className="loading-line" role="status">
              {t("common.loading")}
            </p>
          }
        >
          <DirectoryCreateDrawer
            degrees={degrees}
            areas={areas}
            roleOptions={roleOptions}
            busy={busy}
            setBusy={setBusy}
            error={error}
            setError={setError}
            setNotice={setNotice}
            onClose={() => setCreateOpen(false)}
            onCreated={handleCreated}
          />
        </Suspense>
      ) : null}

      {editing ? (
        <Suspense
          fallback={
            <p className="loading-line" role="status">
              {t("common.loading")}
            </p>
          }
        >
          <DirectoryEditDrawer
            key={editing.id}
            person={editing}
            degrees={degrees}
            areas={areas}
            roleOptions={roleOptions}
            roleLabel={roleLabel}
            busy={busy}
            setBusy={setBusy}
            error={error}
            setError={setError}
            setNotice={setNotice}
            onClose={() => setEditing(null)}
            onSaved={handleEditSaved}
            onProfileAdded={handleProfileAdded}
            onStale={handleEditStale}
            onRefresh={refresh}
          />
        </Suspense>
      ) : null}

      <DirectoryAccountDialogs
        busy={busy}
        disableTarget={disableTarget}
        disableReason={disableReason}
        onDisableReasonChange={setDisableReason}
        onCancelDisable={() => setDisableTarget(null)}
        onConfirmDisable={() => void confirmDisable()}
        accountAction={accountAction}
        onCancelAccountAction={() => setAccountAction(null)}
        onConfirmAccountAction={confirmAccountAction}
        temporaryPassword={temporaryPassword}
        onCloseTemporaryPassword={() => setTemporaryPassword(null)}
      />
    </section>
  );
}
