import type { RefObject } from "react";
import { NavLink } from "react-router-dom";

import { Icon } from "../Icon";
import { useI18n } from "../../i18n";
import { CompactNavIcon } from "./CompactNavIcon";
import { PrimaryNavigation } from "./PrimaryNavigation";
import type { LayoutNavModel } from "./layoutTypes";

const navLink = ({ isActive }: { isActive: boolean }) =>
  `nav-link${isActive ? " is-active" : ""}`;

type AuthenticatedSidebarProps = {
  model: LayoutNavModel;
  mobileNavOpen: boolean;
  sidebarRef: RefObject<HTMLElement | null>;
  sidebarCloseRef: RefObject<HTMLButtonElement | null>;
  accountLabel: string;
  loginId: string;
  signingOut: boolean;
  onClose: () => void;
  onSignOut: () => void;
};

export function AuthenticatedSidebar({
  model,
  mobileNavOpen,
  sidebarRef,
  sidebarCloseRef,
  accountLabel,
  loginId,
  signingOut,
  onClose,
  onSignOut,
}: AuthenticatedSidebarProps) {
  const { t } = useI18n();
  const compact = model.compact;
  return (
    <aside
      ref={sidebarRef}
      className={`app-sidebar${compact ? " compact" : ""}${mobileNavOpen ? " is-open" : ""}`}
    >
      <div className="sidebar-head">
        <NavLink className="brand" to="/" aria-label={t("app.name")}>
          <img className="upc-logo" src="/upc-logo.svg" alt="UPC" />
          {!compact ? (
            <span>
              <span className="brand-name">{t("app.name")}</span>
              <span className="brand-subtitle">{t("app.brandSubtitle")}</span>
            </span>
          ) : null}
        </NavLink>
        <button
          ref={sidebarCloseRef}
          className="sidebar-close"
          type="button"
          aria-label={t("nav.closeMenu")}
          title={t("nav.closeMenu")}
          onClick={onClose}
        >
          <Icon name="close" size="md" />
        </button>
      </div>
      <PrimaryNavigation model={model} />
      <div className="sidebar-bottom">
        <nav
          className={`sidebar-account${compact ? " compact" : ""}`}
          aria-label={t("nav.account")}
        >
          <NavLink
            to="/account"
            className={navLink}
            title={compact ? t("nav.account") : undefined}
          >
            {compact ? <CompactNavIcon name="account" /> : null}
            <span>{t("nav.account")}</span>
          </NavLink>
        </nav>
        {!compact ? (
          <div className="sidebar-user">
            <span className="avatar" aria-hidden="true">
              {accountLabel.slice(0, 2).toUpperCase()}
            </span>
            <span>
              <strong>{accountLabel}</strong>
              <small>{loginId}</small>
            </span>
          </div>
        ) : (
          <span
            className="avatar sidebar-avatar"
            title={accountLabel}
            aria-hidden="true"
          >
            {accountLabel.slice(0, 2).toUpperCase()}
          </span>
        )}
        <button
          type="button"
          className="sidebar-signout"
          onClick={onSignOut}
          disabled={signingOut}
          aria-label={signingOut ? t("auth.signingOut") : t("auth.signOut")}
          title={signingOut ? t("auth.signingOut") : t("auth.signOut")}
        >
          <Icon name="signOut" />
          {!compact
            ? signingOut
              ? t("auth.signingOut")
              : t("auth.signOut")
            : null}
        </button>
      </div>
    </aside>
  );
}
