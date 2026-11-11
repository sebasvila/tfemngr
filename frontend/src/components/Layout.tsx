import { useQuery } from "@tanstack/react-query";
import { Suspense, useEffect, useRef, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";

import { api } from "../api/client";
import { unwrap } from "../api/request";
import {
  canReadFoundation,
  canReadSettings,
  hasAdminRole,
  isClerk,
  isSuperuser,
  isViceDean,
  nextStepPath,
  useAuth,
} from "../auth/session";
import { LocaleSwitcher } from "./LocaleSwitcher";
import { useDialogFocus } from "./useDialogFocus";
import { useI18n } from "../i18n";
import type { TranslationKey } from "../i18n/resources";

const PAGE_LABELS: Record<string, TranslationKey> = {
  "/": "nav.home",
  "/login": "auth.signIn",
  "/activate": "token.activate.title",
  "/reset-password": "token.reset.title",
  "/forgot-password": "forgot.title",
  "/mfa": "mfaVerify.title",
  "/mfa/setup": "mfaSetup.nav",
  "/admin/reference": "reference.title",
  "/admin/people": "directory.title",
  "/admin/outbox": "outbox.title",
  "/admin/settings": "nav.settings",
  "/admin/system": "system.title",
  "/topics": "nav.topics",
  "/requests": "nav.requests",
  "/theses-in-progress": "nav.myTheses",
  "/overview": "nav.tfeOverview",
  "/confidentiality": "nav.confidentiality",
  "/registrar": "nav.registrar",
  "/account/password": "nav.password",
  "/account/mfa": "nav.security",
  "/my-thesis": "nav.myThesis",
};

function CompactNavIcon({
  name,
}: {
  name: "home" | "security" | "topics" | "thesis" | "requests" | "registrar" | "settings";
}) {
  if (name === "home") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M3 10.5 12 3l9 7.5" />
        <path d="M5 9.5V21h14V9.5" />
      </svg>
    );
  }
  if (name === "security") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3 5 6v5c0 4.3 2.8 8.2 7 10 4.2-1.8 7-5.7 7-10V6z" />
        <path d="m9 12 2 2 4-4" />
      </svg>
    );
  }
  if (name === "topics") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 4h11a3 3 0 0 1 3 3v13H8a3 3 0 0 1-3-3z" />
        <path d="M8 4v16" />
      </svg>
    );
  }
  if (name === "thesis") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M6 3h8l4 4v14H6z" />
        <path d="M14 3v4h4" />
        <path d="M9 12h6M9 16h6" />
      </svg>
    );
  }
  if (name === "requests") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M4 5h16v14H4z" />
        <path d="m4 7 8 6 8-6" />
      </svg>
    );
  }
  if (name === "registrar") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 4h14v16H5z" />
        <path d="m8 12 2.2 2.2L16 8.5" />
      </svg>
    );
  }
  if (name === "settings") {
    return (
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r="3" />
        <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M18.4 5.6l-2.1 2.1M7.7 16.3l-2.1 2.1" />
      </svg>
    );
  }
  return null;
}


export function Layout() {
  const { session, logout } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const location = useLocation();
  const [signingOut, setSigningOut] = useState(false);
  const [signOutRequested, setSignOutRequested] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const sidebarRef = useRef<HTMLElement>(null);
  const sidebarCloseRef = useRef<HTMLButtonElement>(null);
  const menuButtonRef = useRef<HTMLButtonElement>(null);
  useDialogFocus({
    active: mobileNavOpen,
    containerRef: sidebarRef,
    onClose: () => setMobileNavOpen(false),
    initialFocusRef: sidebarCloseRef,
    triggerRef: menuButtonRef,
  });

  useEffect(() => {
    setMobileNavOpen(false);
  }, [location.pathname]);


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
    } catch {
      setSignOutRequested(false);
      setError(t("auth.signOutFailed"));
    } finally {
      setSigningOut(false);
    }
  }

  const admin = session ? hasAdminRole(session.user) : false;
  const superuser = session ? isSuperuser(session.user) : false;
  const foundationReader = session ? canReadFoundation(session.user) : false;
  const viceDean = session ? isViceDean(session.user) : false;
  const clerk = session ? isClerk(session.user) : false;
  const settingsReader = session ? canReadSettings(session.user) : false;
  const topicWorkspace = Boolean(
    session?.user.roles.some((role) => role === "TEACHER" || role === "STUDENT"),
  );
  const teacherWorkspace = Boolean(session?.user.roles.includes("TEACHER"));
  const studentWorkspace = Boolean(session?.user.roles.includes("STUDENT"));
  const dualWorkspace = teacherWorkspace && studentWorkspace;
  const overviewReader = Boolean(
    teacherWorkspace || viceDean || clerk || superuser,
  );
  const requestsLabel = teacherWorkspace ? t("nav.requests") : t("tfe.student.requestsTitle");
  const topicsLabel = dualWorkspace
    ? t("nav.topicsNeutral")
    : studentWorkspace
      ? t("nav.studentCatalogue")
      : t("nav.topics");
  const stepPath = session ? nextStepPath(session.next_step) : "/";
  const fullSession = Boolean(session && !session.next_step);
  // The slim rail is the student workspace; staff keep the full rail.
  const compact = Boolean(
    session &&
      studentWorkspace &&
      !teacherWorkspace &&
      !viceDean &&
      !foundationReader,
  );
  const securityGate = Boolean(session && location.pathname === "/mfa/setup");
  // The page title follows the rail label, with the two role-sensitive
  // destinations resolved first.
  const pageLabel: TranslationKey =
    location.pathname === "/topics"
      ? dualWorkspace
        ? "nav.topicsNeutral"
        : studentWorkspace
          ? "nav.studentCatalogue"
          : "nav.topics"
      : location.pathname === "/requests"
        ? teacherWorkspace
          ? "nav.requests"
          : "tfe.student.requestsTitle"
        : location.pathname.startsWith("/theses/")
          ? location.pathname.endsWith("/workspace")
            ? "nav.myThesis"
            : "nav.thesis"
          : PAGE_LABELS[location.pathname] ?? "notFound.title";
  useEffect(() => {
    document.title = `${t(pageLabel)} · ${t("app.name")}`;
  }, [pageLabel, t]);
  const accountLabel = session?.user.display_name ?? "";
  const separateWorkspace = location.pathname.endsWith("/workspace");
  const studentRequestsQuery = useQuery({
    queryKey: ["tfe", "student-requests"],
    enabled: Boolean(
      fullSession && studentWorkspace && !teacherWorkspace && !separateWorkspace,
    ),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topic-requests", {
          params: { query: { workspace: "STUDENT", limit: 100, offset: 0 } },
        }),
      ),
  });
  const teacherRequestsQuery = useQuery({
    queryKey: ["tfe", "requests", "teacher"],
    enabled: Boolean(fullSession && teacherWorkspace && !separateWorkspace),
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topic-requests", {
          params: {
            query: { workspace: "TEACHER", limit: 100, offset: 0 },
          },
        }),
      ),
  });
  const pendingDecisionCount =
    teacherRequestsQuery.data?.items.filter(
      (request) => request.status === "PENDING" && request.topic_status === "OPEN",
    ).length ?? 0;
  const studentHasActiveRequest =
    studentRequestsQuery.data?.items.some(
      (request) => request.status === "PENDING" || request.status === "ACCEPTED",
    ) ?? false;
  const studentHasActiveThesis =
    studentRequestsQuery.data?.items.some(
      (request) =>
        (request.status === "PENDING" || request.status === "ACCEPTED") &&
        request.thesis_id !== null,
    ) ?? false;
  const showTopicsNav = teacherWorkspace || !studentHasActiveRequest;
  const myThesisHref = location.pathname.startsWith("/theses/")
    ? location.pathname.endsWith("/workspace")
      ? location.pathname
      : `${location.pathname}/workspace`
    : "/my-thesis";

  const navLink = ({ isActive }: { isActive: boolean }) =>
    `nav-link${isActive ? " is-active" : ""}`;

  const primaryNav = (
    <nav id="app-sidebar-nav" className={`app-nav${compact ? " compact" : ""}`} aria-label={t("nav.primary")}>
      {!compact ? <p className="nav-group-label">{t("nav.workspace")}</p> : null}
      <NavLink to="/" end className={navLink} title={compact ? t("nav.home") : undefined}>
        {compact ? <CompactNavIcon name="home" /> : null}
        <span>{t("nav.home")}</span>
      </NavLink>

      {fullSession && topicWorkspace ? (
        <>
          {!compact ? <p className="nav-group-label">{t("nav.tfeGroup")}</p> : null}
          {studentWorkspace && studentHasActiveThesis ? (
            <NavLink
              to={myThesisHref}
              className={navLink}
              title={compact ? t("nav.myThesis") : undefined}
            >
              {compact ? <CompactNavIcon name="thesis" /> : null}
              <span>{t("nav.myThesis")}</span>
            </NavLink>
          ) : null}
          {showTopicsNav ? (
            <NavLink to="/topics" className={navLink} title={compact ? topicsLabel : undefined}>
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{topicsLabel}</span>
            </NavLink>
          ) : null}
          <NavLink to="/requests" className={navLink} title={compact ? requestsLabel : undefined}>
            {compact ? <CompactNavIcon name="requests" /> : null}
            <span>{requestsLabel}</span>
            {pendingDecisionCount > 0 ? (
              <span className="nav-count">{pendingDecisionCount}</span>
            ) : null}
          </NavLink>
          {teacherWorkspace ? (
            <NavLink
              to="/theses-in-progress"
              className={navLink}
              title={compact ? t("nav.myTheses") : undefined}
            >
              {compact ? <CompactNavIcon name="topics" /> : null}
              <span>{t("nav.myTheses")}</span>
            </NavLink>
          ) : null}
        </>
      ) : null}

      {fullSession && overviewReader ? (
        <>
          {!compact ? <p className="nav-group-label">{t("nav.oversightGroup")}</p> : null}
          <NavLink
            to="/overview"
            className={navLink}
            title={compact ? t("nav.tfeOverview") : undefined}
          >
            {compact ? <CompactNavIcon name="topics" /> : null}
            <span>{t("nav.tfeOverview")}</span>
          </NavLink>
        </>
      ) : null}

      {fullSession && viceDean ? (
        <NavLink to="/confidentiality" className={navLink} title={compact ? t("nav.confidentiality") : undefined}>
          {compact ? <CompactNavIcon name="topics" /> : null}
          <span>{t("nav.confidentiality")}</span>
        </NavLink>
      ) : null}

      {fullSession && (clerk || superuser) ? (
        <NavLink to="/registrar" className={navLink} title={compact ? t("nav.registrar") : undefined}>
          {compact ? <CompactNavIcon name="registrar" /> : null}
          <span>{t("nav.registrar")}</span>
        </NavLink>
      ) : null}

      {session?.next_step ? (
        <NavLink to={stepPath} className={navLink}>
          {compact ? <CompactNavIcon name="home" /> : null}
          <span>{t("nav.securitySetup")}</span>
        </NavLink>
      ) : null}

      {fullSession && foundationReader ? (
        <>
          {!compact ? <p className="nav-group-label">{t("nav.adminSections")}</p> : null}
          <NavLink to="/admin/people" className={navLink}>
            <span>{t("nav.directory")}</span>
          </NavLink>
          <NavLink to="/admin/reference" className={navLink}>
            <span>{t("nav.reference")}</span>
          </NavLink>
        </>
      ) : null}

      {fullSession && admin ? (
        <>
          <NavLink to="/admin/outbox" className={navLink}>
            <span>{t("nav.outbox")}</span>
          </NavLink>
        </>
      ) : null}

      {fullSession && settingsReader ? (
        <NavLink to="/admin/settings" className={navLink} title={compact ? t("nav.settings") : undefined}>
          {compact ? <CompactNavIcon name="settings" /> : null}
          <span>{t("nav.settings")}</span>
        </NavLink>
      ) : null}

      {superuser ? (
        <a className="nav-link nav-api-link" href="/api/docs">
          <span>{t("nav.api")}</span>
        </a>
      ) : null}
    </nav>
  );

  const routeContent = (
    <Suspense
      fallback={
        <p className="loading-line" role="status">
          {t("common.loading")}
        </p>
      }
    >
      <Outlet />
    </Suspense>
  );

  if (session && securityGate) {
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
              <small>{session.user.login_id}</small>
            </span>
            <LocaleSwitcher />
            <button
              type="button"
              className="security-shell-signout"
              onClick={() => void signOut()}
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
          {routeContent}
        </main>
      </div>
    );
  }

  if (!session) {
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
            {location.pathname === "/login" ? null : (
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
        <main id="main-content" className="public-main">
          {routeContent}
        </main>
        <footer className="site-footer">
          <p>{t("app.footerPhase")}</p>
        </footer>
      </div>
    );
  }

  return (
    <div className={`app-shell${compact ? " is-compact" : ""}`}>
      <a className="skip-link" href="#main-content">
        {t("nav.skip")}
      </a>
      <div
        className={`nav-overlay${mobileNavOpen ? " is-open" : ""}`}
        aria-hidden="true"
        onClick={() => setMobileNavOpen(false)}
      />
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
            onClick={() => setMobileNavOpen(false)}
          >
            ×
          </button>
        </div>
        {primaryNav}
        <div className="sidebar-bottom">
          {session ? (
            <nav
              className={`sidebar-account${compact ? " compact" : ""}`}
              aria-label={t("nav.accountGroup")}
            >
              {!compact ? (
                <p className="nav-group-label sidebar-account-label">
                  {t("nav.accountGroup")}
                </p>
              ) : null}
              <NavLink
                to="/account/mfa"
                className={navLink}
                title={compact ? t("nav.security") : undefined}
              >
                {compact ? <CompactNavIcon name="security" /> : null}
                <span>{t("nav.security")}</span>
              </NavLink>
              <NavLink
                to="/account/password"
                className={navLink}
                title={compact ? t("nav.password") : undefined}
              >
                {compact ? <CompactNavIcon name="security" /> : null}
                <span>{t("nav.password")}</span>
              </NavLink>
            </nav>
          ) : null}
          {!compact ? (
            <div className="sidebar-user">
              <span className="avatar" aria-hidden="true">
                {accountLabel.slice(0, 2).toUpperCase()}
              </span>
              <span>
                <strong>{accountLabel}</strong>
                <small>{session.user.login_id}</small>
              </span>
            </div>
          ) : (
            <span className="avatar sidebar-avatar" title={accountLabel} aria-hidden="true">
              {accountLabel.slice(0, 2).toUpperCase()}
            </span>
          )}
          <button
            type="button"
            className="sidebar-signout"
            onClick={() => void signOut()}
            disabled={signingOut}
            title={signingOut ? t("auth.signingOut") : t("auth.signOut")}
          >
            <span aria-hidden="true">↪</span>
            {!compact ? (signingOut ? t("auth.signingOut") : t("auth.signOut")) : null}
          </button>
        </div>
      </aside>

      <div className="app-main">
        <header className="app-topbar">
          <div className="topbar-leading">
            <button
              ref={menuButtonRef}
              className="mobile-menu-button"
              type="button"
              aria-label={t("nav.menu")}
              aria-expanded={mobileNavOpen}
              aria-controls="app-sidebar-nav"
              onClick={() => setMobileNavOpen((current) => !current)}
            >
              <span aria-hidden="true">☰</span>
            </button>
            <NavLink className="mobile-brand" to="/" aria-label={t("app.name")}>
              <img className="upc-logo" src="/upc-logo.svg" alt="UPC" />
              <span>{t("app.name")}</span>
            </NavLink>
            <div className="breadcrumb">
              <span>{t("app.name")}</span>
              <i aria-hidden="true">/</i>
              {location.pathname === "/mfa" ? (
                <strong>{t(pageLabel)}</strong>
              ) : (
                <h1 className="topbar-title">{t(pageLabel)}</h1>
              )}
            </div>
          </div>
          <div className="topbar-actions">
            <LocaleSwitcher />
            <span className="topbar-avatar" title={session.user.email} aria-hidden="true">
              {accountLabel.slice(0, 2).toUpperCase()}
            </span>
          </div>
        </header>
        {error ? (
          <p className="header-error" role="alert">
            {error}
          </p>
        ) : null}
        <main id="main-content" className="main-content">
          {routeContent}
        </main>
        <footer className="site-footer">
          <p>{t("app.footerPhase")}</p>
        </footer>
      </div>
    </div>
  );
}
