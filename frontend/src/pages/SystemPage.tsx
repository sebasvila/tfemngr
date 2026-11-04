import { useQuery } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { ApiRequestError, api, isApiProblem } from "../api/client";
import type { components } from "../api/schema";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { formatSchoolTime } from "../i18n/format";

type Readiness = components["schemas"]["ReadinessResponse"];
type SystemInfo = components["schemas"]["SystemInfo"];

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

function RuntimeBadge({ tone, children }: { tone: "ok" | "error" | "pending"; children: ReactNode }) {
  return <span className={`status-badge status-badge-${tone}`}>{children}</span>;
}

function ErrorSummary({ error, onRetry }: { error: Error; onRetry: () => void }) {
  const { t } = useI18n();
  return (
    <div>
      <ProblemAlert error={error} message={t("system.loadFailed")} />
      <button type="button" className="button button-secondary" onClick={onRetry}>
        {t("common.tryAgain")}
      </button>
    </div>
  );
}

export function SystemPage() {
  const { t, locale } = useI18n();
  const readiness = useQuery({
    queryKey: ["health", "ready"],
    queryFn: fetchReadiness,
  });
  const info = useQuery({
    queryKey: ["system", "info"],
    queryFn: fetchSystemInfo,
  });

  return (
    <div className="page-stack">
      <p className="page-intro">{t("system.lede")}</p>
      <section className="status-grid" aria-label={t("home.runtimeStatus")}>
        <article className="panel" aria-labelledby="api-status-heading">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("home.apiKicker")}</p>
              <h2 id="api-status-heading">{t("home.apiTitle")}</h2>
            </div>
            {readiness.isPending ? <RuntimeBadge tone="pending">{t("home.checking")}</RuntimeBadge> : null}
            {readiness.isSuccess ? <RuntimeBadge tone="ok">{t("home.operational")}</RuntimeBadge> : null}
            {readiness.isError ? <RuntimeBadge tone="error">{t("home.unavailable")}</RuntimeBadge> : null}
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
            {info.isPending ? <RuntimeBadge tone="pending">{t("home.loading")}</RuntimeBadge> : null}
            {info.isSuccess ? <RuntimeBadge tone="ok">{t("home.connected")}</RuntimeBadge> : null}
            {info.isError ? <RuntimeBadge tone="error">{t("home.unavailable")}</RuntimeBadge> : null}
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
      <div>
        <Link className="button button-secondary" to="/">
          {t("system.backHome")}
        </Link>
      </div>
    </div>
  );
}
