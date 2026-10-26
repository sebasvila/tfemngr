import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";

import {
  canReadFoundation,
  hasAdminRole,
  useAuth,
} from "../../auth/session";
import { useI18n } from "../../i18n";

export function FoundationTabs() {
  const { session } = useAuth();
  const { t } = useI18n();
  if (!session) {
    return null;
  }
  const foundation = canReadFoundation(session.user);
  const admin = hasAdminRole(session.user);

  return (
    <nav className="tab-row" aria-label={t("nav.adminSections")}>
      {foundation ? (
        <>
          <NavLink
            to="/admin/reference"
            className={({ isActive }) => (isActive ? "tab-link is-active" : "tab-link")}
          >
            {t("nav.reference")}
          </NavLink>
          <NavLink
            to="/admin/people"
            className={({ isActive }) => (isActive ? "tab-link is-active" : "tab-link")}
          >
            {t("nav.people")}
          </NavLink>
        </>
      ) : null}
      {admin ? (
        <>
          <NavLink
            to="/admin/outbox"
            className={({ isActive }) => (isActive ? "tab-link is-active" : "tab-link")}
          >
            {t("nav.outbox")}
          </NavLink>
          <NavLink
            to="/admin/users"
            className={({ isActive }) => (isActive ? "tab-link is-active" : "tab-link")}
          >
            {t("nav.accounts")}
          </NavLink>
        </>
      ) : null}
    </nav>
  );
}

export function Pagination({
  total,
  limit,
  offset,
  onChange,
}: {
  total: number;
  limit: number;
  offset: number;
  onChange: (offset: number) => void;
}) {
  const { t } = useI18n();
  return (
    <div className="pagination">
      <button
        type="button"
        className="button button-secondary"
        disabled={offset === 0}
        onClick={() => onChange(Math.max(0, offset - limit))}
      >
        {t("common.previous")}
      </button>
      <span>
        {t("common.pageRange", {
          from: total === 0 ? 0 : offset + 1,
          to: Math.min(offset + limit, total),
          total,
        })}
      </span>
      <button
        type="button"
        className="button button-secondary"
        disabled={offset + limit >= total}
        onClick={() => onChange(offset + limit)}
      >
        {t("common.next")}
      </button>
    </div>
  );
}

export function ResourceTable({
  headers,
  children,
}: {
  headers: string[];
  children: ReactNode;
}) {
  return (
    <div className="table-wrap">
      <table className="data-table">
        <thead>
          <tr>
            {headers.map((header) => (
              <th scope="col" key={header}>
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}
