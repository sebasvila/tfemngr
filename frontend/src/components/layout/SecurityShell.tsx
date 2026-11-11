import type { ReactNode } from "react";

import { LocaleSwitcher } from "../LocaleSwitcher";
import { useI18n } from "../../i18n";

type SecurityShellProps = {
  error: string | null;
  accountLabel: string;
  loginId: string;
  signingOut: boolean;
  onSignOut: () => void;
  children: ReactNode;
};

export function SecurityShell({
  error,
  accountLabel,
  loginId,
  signingOut,
  onSignOut,
  children,
}: SecurityShellProps) {
  const { t } = useI18n();
  return (
    <div className="security-shell">
      <a className="skip-link" href="#main-content">
        {t("nav.skip")}
      </a>
      <header className="security-shell-topbar">
        <div className="security-shell-brand">
          <img className="upc-logo" src="/upc-logo.svg" alt="UPC" />
          <span>
            <strong>{t("app.name")}</strong>
            <small>{t("app.brandSubtitle")}</small>
          </span>
        </div>
        <span className="security-shell-context">{t("mfaSetup.context")}</span>
        <div className="security-shell-account">
          <span className="security-shell-user">
            <strong>{accountLabel}</strong>
            <small>{loginId}</small>
          </span>
          <LocaleSwitcher />
          <button
            type="button"
            className="security-shell-signout"
            onClick={onSignOut}
            disabled={signingOut}
          >
            {signingOut ? t("auth.signingOut") : t("auth.signOut")}
          </button>
        </div>
      </header>
      {error ? (
        <p className="header-error" role="alert">
          {error}
        </p>
      ) : null}
      <main id="main-content" className="security-shell-main">
        {children}
      </main>
    </div>
  );
}
