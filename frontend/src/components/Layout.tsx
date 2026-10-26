import { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";

import {
  canReadFoundation,
  hasAdminRole,
  nextStepPath,
  useAuth,
} from "../auth/session";
import { LocaleSwitcher } from "./LocaleSwitcher";
import { useI18n } from "../i18n";

export function Layout() {
  const { session, logout } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [signingOut, setSigningOut] = useState(false);
  const [signOutRequested, setSignOutRequested] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!signOutRequested || session) {
      return;
    }
    setSignOutRequested(false);
    navigate("/login", { replace: true });
  }, [navigate, session, signOutRequested]);

  async function signOut() {
    setSigningOut(true);
    setSignOutRequested(true);
    setError(null);
    try {
      await logout();
    } catch (caught) {
      setSignOutRequested(false);
      setError(caught instanceof Error ? caught.message : t("problem.INTERNAL_ERROR"));
    } finally {
      setSigningOut(false);
    }
  }

  const admin = session ? hasAdminRole(session.user) : false;
  const foundationReader = session ? canReadFoundation(session.user) : false;
  const stepPath = session ? nextStepPath(session.next_step) : "/";
  const fullSession = Boolean(session && !session.next_step);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        {t("nav.skip")}
      </a>
      <header className="site-header">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">
            TF
          </span>
          <div>
            <p className="brand-name">TFEMngr</p>
            <p className="brand-subtitle">{t("app.brandSubtitle")}</p>
          </div>
        </div>
        <nav aria-label={t("nav.primary")}>
          <NavLink
            to="/"
            end
            className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")}
          >
            {t("nav.system")}
          </NavLink>
          {session?.next_step ? (
            <NavLink
              to={stepPath}
              className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")}
            >
              {t("nav.securitySetup")}
            </NavLink>
          ) : null}
          {fullSession && foundationReader ? (
            <>
              <NavLink
                to="/admin/reference"
                className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")}
              >
                {t("nav.reference")}
              </NavLink>
              <NavLink
                to="/admin/people"
                className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")}
              >
                {t("nav.people")}
              </NavLink>
            </>
          ) : null}
          {fullSession && admin ? (
            <>
              <NavLink
                to="/admin/outbox"
                className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")}
              >
                {t("nav.outbox")}
              </NavLink>
              <NavLink
                to="/admin/users"
                className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")}
              >
                {t("nav.accounts")}
              </NavLink>
            </>
          ) : null}
          {session ? (
            <NavLink
              to="/account/mfa"
              className={({ isActive }) => (isActive ? "nav-link is-active" : "nav-link")}
            >
              {t("nav.security")}
            </NavLink>
          ) : null}
          <a className="nav-link" href="/api/docs">
            {t("nav.api")}
          </a>
        </nav>
        <div className="header-account">
          <LocaleSwitcher />
          {session ? (
            <>
              <span title={session.user.email}>{session.user.display_name}</span>
              <button
                type="button"
                className="button button-small button-secondary"
                onClick={() => void signOut()}
                disabled={signingOut}
              >
                {signingOut ? t("auth.signingOut") : t("auth.signOut")}
              </button>
            </>
          ) : (
            <NavLink className="button button-small" to="/login">
              {t("auth.signIn")}
            </NavLink>
          )}
        </div>
      </header>
      {error ? (
        <p className="header-error" role="alert">
          {error}
        </p>
      ) : null}

      <main id="main-content" className="main-content">
        <Outlet />
      </main>

      <footer className="site-footer">
        <p>{t("app.footerPhase")}</p>
        <p>{t("app.footerApi")}</p>
      </footer>
    </div>
  );
}
