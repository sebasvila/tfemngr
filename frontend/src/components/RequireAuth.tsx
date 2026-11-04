import type { ReactNode } from "react";
import { Link, Navigate, useLocation } from "react-router-dom";

import {
  canReadFoundation,
  hasAdminRole,
  nextStepPath,
  useAuth,
  type Role,
} from "../auth/session";
import { useI18n } from "../i18n";

export function LoadingPanel() {
  const { t } = useI18n();
  return (
    <section className="standalone-message" aria-live="polite">
      <div className="message-card">
        <p className="eyebrow">{t("session.checkingEyebrow")}</p>
        <h1>{t("session.checkingTitle")}</h1>
        <p>{t("session.checkingDetail")}</p>
      </div>
    </section>
  );
}

export function ForbiddenPage() {
  const { t } = useI18n();
  return (
    <section className="standalone-message">
      <div className="message-card">
        <p className="eyebrow">{t("forbidden.eyebrow")}</p>
        <h1>{t("forbidden.title")}</h1>
        <p>{t("forbidden.detail")}</p>
        <Link className="button" to="/">
          {t("forbidden.back")}
        </Link>
      </div>
    </section>
  );
}

export function RequireSession({ children }: { children: ReactNode }) {
  const { session, isLoading } = useAuth();
  const location = useLocation();

  if (isLoading) {
    return <LoadingPanel />;
  }
  if (!session) {
    const next = `${location.pathname}${location.search}`;
    return <Navigate to={`/login?next=${encodeURIComponent(next)}`} replace />;
  }
  return children;
}

export function RequireCompleteSession({ children }: { children: ReactNode }) {
  const { session } = useAuth();
  if (!session) {
    return <LoadingPanel />;
  }
  if (session.next_step) {
    return <Navigate to={nextStepPath(session.next_step)} replace />;
  }
  return children;
}

export function RequireAdmin({ children }: { children: ReactNode }) {
  const { session } = useAuth();
  if (!session) {
    return <LoadingPanel />;
  }
  if (!hasAdminRole(session.user)) {
    return <ForbiddenPage />;
  }
  return children;
}

export function RequireRoles({
  roles,
  children,
}: {
  roles: Role[];
  children: ReactNode;
}) {
  const { session } = useAuth();
  if (!session) {
    return <LoadingPanel />;
  }
  if (!roles.some((role) => session.user.roles.includes(role))) {
    return <ForbiddenPage />;
  }
  return children;
}

export function RequireFoundationReader({ children }: { children: ReactNode }) {
  const { session } = useAuth();
  if (!session) {
    return <LoadingPanel />;
  }
  if (!canReadFoundation(session.user)) {
    return <ForbiddenPage />;
  }
  return children;
}
