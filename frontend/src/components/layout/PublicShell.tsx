import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";

import { LocaleSwitcher } from "../LocaleSwitcher";
import { useI18n } from "../../i18n";

type PublicShellProps = {
  error: string | null;
  showSignIn: boolean;
  children: ReactNode;
};

export function PublicShell({ error, showSignIn, children }: PublicShellProps) {
  const { t } = useI18n();
  return (
    <div className="app-shell public-shell">
      <a className="skip-link" href="#main-content">
        {t("nav.skip")}
      </a>
      <header className="public-header">
        <NavLink className="brand" to="/" aria-label={t("app.name")}>
          <img className="upc-logo" src="/upc-logo.svg" alt="UPC" />
          <span>
            <span className="brand-name">{t("app.name")}</span>
            <span className="brand-subtitle">{t("app.brandSubtitle")}</span>
          </span>
        </NavLink>
        <div className="header-account">
          <LocaleSwitcher />
          {showSignIn ? (
            <NavLink className="button button-small" to="/login">
              {t("auth.signIn")}
            </NavLink>
          ) : null}
        </div>
      </header>
      {error ? (
        <p className="header-error" role="alert">
          {error}
        </p>
      ) : null}
      <main id="main-content" className="public-main">
        {children}
      </main>
      <footer className="site-footer">
        <p>{t("app.footerPhase")}</p>
      </footer>
    </div>
  );
}
