import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { ApiRequestError, api, isApiProblem } from "../api/client";
import type { components } from "../api/schema";
import {
  canReadFoundation,
  hasAdminRole,
  isSuperuser,
  primaryRole,
  useAuth,
  type Role,
} from "../auth/session";
import { useI18n } from "../i18n";
import { formatSchoolTime } from "../i18n/format";
import type { TranslationKey } from "../i18n/resources";

type Readiness = components["schemas"]["ReadinessResponse"];
type SystemInfo = components["schemas"]["SystemInfo"];

const ROLE_TITLE: Record<Role, TranslationKey> = {
  SUPERUSER: "roleHome.SUPERUSER.title",
  CLERK_ADMIN: "roleHome.CLERK_ADMIN.title",
  CLERK_PLAIN: "roleHome.CLERK_PLAIN.title",
  VICEDEAN: "roleHome.VICEDEAN.title",
  DEGREE_COORDINATOR: "roleHome.DEGREE_COORDINATOR.title",
  PLAIN: "roleHome.PLAIN.title",
  STUDENT: "roleHome.STUDENT.title",
};

const ROLE_DESCRIPTION: Record<Role, TranslationKey> = {
  SUPERUSER: "roleHome.SUPERUSER.description",
  CLERK_ADMIN: "roleHome.CLERK_ADMIN.description",
  CLERK_PLAIN: "roleHome.CLERK_PLAIN.description",
  VICEDEAN: "roleHome.VICEDEAN.description",
  DEGREE_COORDINATOR: "roleHome.DEGREE_COORDINATOR.description",
  PLAIN: "roleHome.PLAIN.description",
  STUDENT: "roleHome.STUDENT.description",
};

const PLACEHOLDER_ROLES: Role[] = ["VICEDEAN", "DEGREE_COORDINATOR", "PLAIN", "STUDENT"];

async function fetchReadiness(): Promise<Readiness> {
  const { data, error, response } = await api.GET("/health/ready");
  if (!data) {
    throw new ApiRequestError(response.status, isApiProblem(error) ? error : undefined);
  }
  return data;
}

async function fetchSystemInfo(): Promise<SystemInfo> {
  const { data, error, response } = await api.GET("/api/v1/system/info");
  if (!data) {
    throw new ApiRequestError(response.status, isApiProblem(error) ? error : undefined);
  }
  return data;
}

function StatusBadge({ tone, children }: { tone: "ok" | "error" | "pending"; children: ReactNode }) {
  return <span className={`status-badge status-badge-${tone}`}>{children}</span>;
}

function ErrorSummary({ error, onRetry }: { error: Error; onRetry: () => void }) {
  const { t } = useI18n();
  const problem = error instanceof ApiRequestError ? error.problem : undefined;
  return (
    <div className="inline-error" role="alert">
      <p>{problem?.detail ?? error.message}</p>
      {problem ? (
        <p className="trace">
          {t("problem.codeLabel")} <code>{problem.code}</code> · {t("problem.traceLabel")}{" "}
          <code>{problem.trace_id}</code>
        </p>
      ) : null}
      <button type="button" className="button button-secondary" onClick={onRetry}>
        {t("common.tryAgain")}
      </button>
    </div>
  );
}

function RoleWorkspace() {
  const { session } = useAuth();
  const { t } = useI18n();
  if (!session) {
    return null;
  }
  const role = primaryRole(session.user);
  if (!role) {
    return null;
  }
  const foundation = canReadFoundation(session.user);
  const admin = hasAdminRole(session.user);
  const placeholder = PLACEHOLDER_ROLES.includes(role);

  return (
    <section className="panel panel-wide" aria-labelledby="role-heading">
      <p className="panel-kicker">{session.user.email}</p>
      <h2 id="role-heading">{t("home.workspaceActions")}</h2>
      <div className="link-row">
        {foundation ? (
          <>
            <Link className="button button-secondary" to="/admin/reference">
              {t("nav.reference")}
            </Link>
            <Link className="button button-secondary" to="/admin/people">
              {t("nav.people")}
            </Link>
          </>
        ) : null}
        {admin ? (
          <>
            <Link className="button button-secondary" to="/admin/outbox">
              {t("nav.outbox")}
            </Link>
            <Link className="button button-secondary" to="/admin/users">
              {t("nav.accounts")}
            </Link>
          </>
        ) : null}
        <Link className="button" to="/account/password">
          {t("home.accountSecurity")}
        </Link>
      </div>
      {placeholder ? <p className="empty-state">{t("roleHome.phase0Empty")}</p> : null}
    </section>
  );
}

export function HomePage() {
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const readiness = useQuery({
    queryKey: ["health", "ready"],
    queryFn: fetchReadiness,
  });
  const info = useQuery({
    queryKey: ["system", "info"],
    queryFn: fetchSystemInfo,
  });

  const role = session ? primaryRole(session.user) : null;
  const showStatus = !session || isSuperuser(session.user);
  const title = role ? t(ROLE_TITLE[role]) : t("home.publicTitle");
  const lede = role ? t(ROLE_DESCRIPTION[role]) : t("home.publicLede");

  return (
    <div className="page-stack">
      <section className="hero">
        <p className="eyebrow">{session ? t("home.roleEyebrow") : t("home.publicEyebrow")}</p>
        <h1>{title}</h1>
        <p className="lede">{lede}</p>
      </section>

      <RoleWorkspace />

      {showStatus ? (
        <section className="status-grid" aria-label={t("home.runtimeStatus")}>
          <article className="panel" aria-labelledby="api-status-heading">
            <div className="panel-heading">
              <div>
                <p className="panel-kicker">{t("home.apiKicker")}</p>
                <h2 id="api-status-heading">{t("home.apiTitle")}</h2>
              </div>
              {readiness.isPending ? <StatusBadge tone="pending">{t("home.checking")}</StatusBadge> : null}
              {readiness.isSuccess ? <StatusBadge tone="ok">{t("home.operational")}</StatusBadge> : null}
              {readiness.isError ? <StatusBadge tone="error">{t("home.unavailable")}</StatusBadge> : null}
            </div>

            <div aria-live="polite">
              {readiness.isPending ? <p className="loading-line">{t("home.contacting")}</p> : null}
              {readiness.isError ? (
                <ErrorSummary error={readiness.error} onRetry={() => void readiness.refetch()} />
              ) : null}
              {readiness.isSuccess ? (
                <dl className="facts">
                  <div>
                    <dt>{t("home.status")}</dt>
                    <dd>{readiness.data.status}</dd>
                  </div>
                  <div>
                    <dt>{t("home.apiVersion")}</dt>
                    <dd>{readiness.data.version}</dd>
                  </div>
                  <div>
                    <dt>{t("home.schemaRevision")}</dt>
                    <dd>
                      <code>{readiness.data.checks.schema_revision}</code>
                    </dd>
                  </div>
                </dl>
              ) : null}
            </div>

            <p className="panel-footnote">
              <a href="/health/ready">{t("home.openReadiness")}</a>
            </p>
          </article>

          <article className="panel" aria-labelledby="version-heading">
            <div className="panel-heading">
              <div>
                <p className="panel-kicker">{t("home.deploymentKicker")}</p>
                <h2 id="version-heading">{t("home.versionTitle")}</h2>
              </div>
              {info.isPending ? <StatusBadge tone="pending">{t("home.loading")}</StatusBadge> : null}
              {info.isSuccess ? <StatusBadge tone="ok">{t("home.connected")}</StatusBadge> : null}
              {info.isError ? <StatusBadge tone="error">{t("home.unavailable")}</StatusBadge> : null}
            </div>

            <div aria-live="polite">
              {info.isPending ? <p className="loading-line">{t("home.readingMetadata")}</p> : null}
              {info.isError ? (
                <ErrorSummary error={info.error} onRetry={() => void info.refetch()} />
              ) : null}
              {info.isSuccess ? (
                <dl className="facts">
                  <div>
                    <dt>{t("home.application")}</dt>
                    <dd>{info.data.name}</dd>
                  </div>
                  <div>
                    <dt>{t("home.environment")}</dt>
                    <dd>{info.data.environment}</dd>
                  </div>
                  <div>
                    <dt>{t("home.contract")}</dt>
                    <dd>{info.data.api_version}</dd>
                  </div>
                  <div>
                    <dt>{t("home.schoolTime")}</dt>
                    <dd>{formatSchoolTime(info.data.server_time, locale)}</dd>
                  </div>
                </dl>
              ) : null}
            </div>

            <p className="panel-footnote">
              <a href="/api/v1/system/info">{t("home.openVersion")}</a>
            </p>
          </article>
        </section>
      ) : null}

      {!session ? (
        <section className="panel panel-wide" aria-labelledby="identity-heading">
          <p className="panel-kicker">{t("home.identityKicker")}</p>
          <h2 id="identity-heading">{t("home.publicIdentityTitle")}</h2>
          <p>{t("home.identityBody")}</p>
          <div className="link-row">
            <Link className="button" to="/login">
              {t("login.submit")}
            </Link>
            <a className="button button-secondary" href="/api/docs">
              {t("home.apiDocs")}
            </a>
          </div>
        </section>
      ) : null}
    </div>
  );
}
