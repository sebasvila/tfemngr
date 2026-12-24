import type { RefObject } from "react";
import { NavLink } from "react-router-dom";

import { Icon } from "../Icon";
import { LocaleSwitcher } from "../LocaleSwitcher";
import { useI18n } from "../../i18n";
import type { TranslationKey } from "../../i18n/resources";

type AppTopbarProps = {
  mobileNavOpen: boolean;
  menuButtonRef: RefObject<HTMLButtonElement | null>;
  onToggleMenu: () => void;
  pageLabel: TranslationKey;
  accountLabel: string;
  email: string;
  mfaTitle: boolean;
};

export function AppTopbar({
  mobileNavOpen,
  menuButtonRef,
  onToggleMenu,
  pageLabel,
  accountLabel,
  email,
  mfaTitle,
}: AppTopbarProps) {
  const { t } = useI18n();
  return (
    <header className="app-topbar">
      <div className="topbar-leading">
        <button
          ref={menuButtonRef}
          className="mobile-menu-button"
          type="button"
          aria-label={t("nav.menu")}
          title={t("nav.menu")}
          aria-expanded={mobileNavOpen}
          aria-controls="app-sidebar-nav"
          onClick={onToggleMenu}
        >
          <Icon name="menu" size="md" />
        </button>
        <NavLink className="mobile-brand" to="/" aria-label={t("app.name")}>
          <img className="upc-logo" src="/upc-logo.svg" alt="UPC" />
          <span>{t("app.name")}</span>
        </NavLink>
        <div className="breadcrumb">
          <span>{t("app.name")}</span>
          <i aria-hidden="true">/</i>
          {mfaTitle ? (
            <strong>{t(pageLabel)}</strong>
          ) : (
            <h1 className="topbar-title">{t(pageLabel)}</h1>
          )}
        </div>
      </div>
      <div className="topbar-actions">
        <LocaleSwitcher />
        <span className="topbar-avatar" title={email} aria-hidden="true">
          {accountLabel.slice(0, 2).toUpperCase()}
        </span>
      </div>
    </header>
  );
}
