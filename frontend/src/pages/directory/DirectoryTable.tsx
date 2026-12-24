import type { Role, UserRead } from "../../auth/session";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { ProblemAlert } from "../../components/ProblemAlert";
import {
  RowActions,
  type RowAction,
  type RowActionNote,
} from "../../components/RowActions";
import { ROLE_LABEL_KEYS } from "../../i18n/roles";
import {
  OPTIONAL_ROLES,
  PAGE_SIZE,
  REASON_KEYS,
  RELATIONSHIP_KEYS,
  STATE_KEYS,
  baselineRoles,
  canManagePerson,
  hasActiveInternalProfile,
  hasMfaEligibleProfile,
  personRelationships,
  type DirectoryAccountAction,
  type DirectoryPerson,
} from "./directoryRules";

type DirectoryRowProps = {
  person: DirectoryPerson;
  actor: UserRead;
  canManage: boolean;
  superuser: boolean;
  busy: boolean;
  roleLabel: Map<Role, string>;
  degreeLabel: Map<string, string>;
  degreeName: Map<string, string>;
  onEdit: (person: DirectoryPerson) => void;
  onSendFirstLogin: (person: DirectoryPerson) => void;
  onSetAccessEnabled: (person: DirectoryPerson, enabled: boolean) => void;
  onDisableAccess: (person: DirectoryPerson) => void;
  onSetMfaRequirement: (person: DirectoryPerson, required: boolean) => void;
  onAccountAction: (action: DirectoryAccountAction) => void;
};

function DirectoryRow({
  person,
  actor,
  canManage,
  superuser,
  busy,
  roleLabel,
  degreeLabel,
  degreeName,
  onEdit,
  onSendFirstLogin,
  onSetAccessEnabled,
  onDisableAccess,
  onSetMfaRequirement,
  onAccountAction,
}: DirectoryRowProps) {
  const { t, locale } = useI18n();
  const account = person.account;
  const accountState = account?.state ?? "NO_ACCOUNT";
  const relationships = personRelationships(person);
  const roles = account?.roles ?? [];
  const manageable = canManagePerson(actor, person);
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
  const showMfaStatusLine = Boolean(
    account && mfaEligible && !mfaSetupPending,
  );
  const mfaStatusLine = account?.mfa_enabled
    ? { label: t("directory.mfaProtected"), tone: "mfa-status-protected" }
    : account?.mfa_required
      ? { label: t("directory.mfaSetupPending"), tone: "mfa-status-pending" }
      : {
          label: t("directory.mfaNotRequired"),
          tone: "mfa-status-not-required",
        };
  const editable =
    canManage && person.access_visible && (!person.account || manageable);
  const optionalRoles = roles.filter((role) => OPTIONAL_ROLES.has(role));
  const rowActions: RowAction[] = [];
  const rowNotes: RowActionNote[] = [];

  if (editable) {
    rowActions.push({
      key: "edit",
      node: (
        <button
          type="button"
          className="button button-small button-secondary"
          onClick={() => onEdit(person)}
        >
          {t("common.edit")}
        </button>
      ),
    });
  }

  if (account && person.access_visible && manageable) {
    if (account.state !== "ACTIVE" && account.state !== "DISABLED") {
      rowActions.push({
        key: "send-login",
        node: (
          <button
            type="button"
            className="button button-small button-secondary"
            onClick={() => onSendFirstLogin(person)}
            disabled={busy}
          >
            {t("directory.sendLogin")}
          </button>
        ),
      });
    }
    if (account.state === "DISABLED") {
      if (hasActiveInternalProfile(person)) {
        rowActions.push({
          key: "enable-access",
          node: (
            <button
              type="button"
              className="button button-small button-secondary"
              onClick={() => onSetAccessEnabled(person, true)}
              disabled={busy}
            >
              {t("directory.enableAccess")}
            </button>
          ),
        });
      } else {
        rowNotes.push({
          key: "enable-access-blocked",
          node: (
            <span className="row-menu-note">
              {t("directory.enableAccessBlockedNoActiveProfile")}
            </span>
          ),
        });
      }
    } else if (account.is_last_active_superuser) {
      rowNotes.push({
        key: "last-superuser",
        node: (
          <span className="row-menu-note">
            {t("directory.lastSuperuserCannotDisable")}
          </span>
        ),
      });
    } else {
      rowActions.push({
        key: "disable-access",
        node: (
          <button
            type="button"
            className="button button-small button-danger"
            onClick={() => onDisableAccess(person)}
            disabled={busy}
          >
            {t("directory.disableAccess")}
          </button>
        ),
      });
    }
    if (superuser && mfaEligible && !mfaMandatory) {
      rowActions.push({
        key: "mfa-requirement",
        node: (
          <button
            type="button"
            className={`button button-small ${mfaActive ? "button-danger" : "button-secondary"}`}
            onClick={() => onSetMfaRequirement(person, !mfaActive)}
            disabled={busy}
          >
            {mfaActive
              ? t("directory.disableMfa")
              : t("directory.requireMfa")}
          </button>
        ),
      });
    }
    if (superuser && account.mfa_enabled) {
      rowActions.push({
        key: "reset-mfa",
        node: (
          <button
            type="button"
            className="button button-small button-secondary"
            onClick={() => onAccountAction({ kind: "resetMfa", person })}
            disabled={busy}
          >
            {t("adminUsers.resetMfa")}
          </button>
        ),
      });
    }
    if (superuser) {
      rowActions.push({
        key: "temporary-password",
        node: (
          <button
            type="button"
            className="button button-small button-secondary"
            onClick={() => onAccountAction({ kind: "tempPassword", person })}
            disabled={busy}
          >
            {t("directory.tempPassword")}
          </button>
        ),
      });
    }
  }

  return (
    <tr className="admin-user-row">
      <td data-label={t("directory.personHeader")}>
        <strong title={person.display_name}>{person.short_name}</strong>
        <span className="cell-subtitle">{person.email ?? "—"}</span>
        {account ? (
          <span className="cell-subtitle cell-login">{account.login_id}</span>
        ) : null}
      </td>
      <td data-label={t("directory.profilesAccessHeader")}>
        <div className="profiles-access">
          <div className="role-tags">
            {relationships.length === 0 ? (
              <span className="muted">—</span>
            ) : (
              relationships.map((value) => (
                <span className="role-tag" key={value}>
                  {t(RELATIONSHIP_KEYS[value])}
                </span>
              ))
            )}
          </div>
          <span className="status-cell">
            <span className={`status-badge ${displayStateTone}`}>
              {displayStateLabel}
            </span>
            {showMfaStatusLine ? (
              <span
                className={`cell-subtitle mfa-status-line ${mfaStatusLine.tone}`}
              >
                {mfaStatusLine.label}
              </span>
            ) : null}
            {account?.disabled_reason ? (
              <span className="cell-subtitle">
                {t(REASON_KEYS[account.disabled_reason])}
              </span>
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
          {optionalRoles.map((role) => {
            const scopes =
              account?.role_grants.find((grant) => grant.role === role)
                ?.degree_ids ?? [];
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
          {baselineRoles(person).length === 0 && optionalRoles.length === 0 ? (
            <span className="muted">{t("directory.noResponsibilities")}</span>
          ) : null}
        </div>
      </td>
      <td data-label={t("directory.lastSignIn")}>
        {account?.last_login_at
          ? formatSchoolDateTime(account.last_login_at, locale)
          : t("adminUsers.never")}
      </td>
      <td data-label={t("directory.actionsHeader")}>
        <RowActions
          label={t("directory.moreActionsFor", { name: person.display_name })}
          tooltip={t("common.moreActions")}
          actions={rowActions}
          notes={rowNotes}
          inlineFrom={{ 3: 1300, 4: 1440 }}
        />
        {!person.access_visible && canManage ? (
          <span className="muted">
            {t("directory.managedByAdministration")}
          </span>
        ) : null}
      </td>
    </tr>
  );
}

type DirectoryTableProps = {
  people: DirectoryPerson[];
  total: number;
  offset: number;
  isPending: boolean;
  error: Error | null;
  actor: UserRead;
  canManage: boolean;
  superuser: boolean;
  busy: boolean;
  roleLabel: Map<Role, string>;
  degreeLabel: Map<string, string>;
  degreeName: Map<string, string>;
  onPage: (offset: number) => void;
  onEdit: (person: DirectoryPerson) => void;
  onSendFirstLogin: (person: DirectoryPerson) => void;
  onSetAccessEnabled: (person: DirectoryPerson, enabled: boolean) => void;
  onDisableAccess: (person: DirectoryPerson) => void;
  onSetMfaRequirement: (person: DirectoryPerson, required: boolean) => void;
  onAccountAction: (action: DirectoryAccountAction) => void;
};

export function DirectoryTable({
  people,
  total,
  offset,
  isPending,
  error,
  actor,
  canManage,
  superuser,
  busy,
  roleLabel,
  degreeLabel,
  degreeName,
  onPage,
  onEdit,
  onSendFirstLogin,
  onSetAccessEnabled,
  onDisableAccess,
  onSetMfaRequirement,
  onAccountAction,
}: DirectoryTableProps) {
  const { t } = useI18n();
  return (
    <>
      {isPending ? (
        <p className="loading-line">{t("directory.loading")}</p>
      ) : null}
      {error ? <ProblemAlert error={error} /> : null}
      {!isPending && !error && people.length === 0 ? (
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
              {people.map((person) => (
                <DirectoryRow
                  key={person.id}
                  person={person}
                  actor={actor}
                  canManage={canManage}
                  superuser={superuser}
                  busy={busy}
                  roleLabel={roleLabel}
                  degreeLabel={degreeLabel}
                  degreeName={degreeName}
                  onEdit={onEdit}
                  onSendFirstLogin={onSendFirstLogin}
                  onSetAccessEnabled={onSetAccessEnabled}
                  onDisableAccess={onDisableAccess}
                  onSetMfaRequirement={onSetMfaRequirement}
                  onAccountAction={onAccountAction}
                />
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
      <div className="pagination">
        <button
          type="button"
          className="button button-secondary"
          disabled={offset === 0}
          onClick={() => onPage(Math.max(0, offset - PAGE_SIZE))}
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
          onClick={() => onPage(offset + PAGE_SIZE)}
        >
          {t("common.next")}
        </button>
      </div>
    </>
  );
}
