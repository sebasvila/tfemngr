import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { ConfidentialityBadge } from "../../components/ConfidentialityBadge";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { ResourceTable } from "../foundation/shared";

type TopicOverview = components["schemas"]["TopicOverviewRead"];
type ThesisOverview = components["schemas"]["ThesisOverviewRead"];

const THESIS_OVERVIEW_ROLES = ["VICEDEAN", "CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"];
const THESIS_OVERVIEW_SCOPE = "ALL" as const;

export function OverviewPage() {
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const [tab, setTab] = useState<"topics" | "theses">("topics");
  const roles = session?.user.roles ?? [];
  const canViewTheses = roles.some((role) => THESIS_OVERVIEW_ROLES.includes(role));

  const topicsQuery = useQuery({
    queryKey: ["tfe", "overview", "topics"],
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/tfe-overview/topics", {
          params: { query: { limit: 100, offset: 0 } },
        }),
      ),
  });
  const thesesQuery = useQuery({
    queryKey: ["tfe", "overview", "theses"],
    enabled: canViewTheses && tab === "theses",
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/tfe-overview/theses", {
          params: { query: { scope: THESIS_OVERVIEW_SCOPE, limit: 100, offset: 0 } },
        }),
      ),
  });
  const topics = topicsQuery.data?.items ?? [];
  const theses = thesesQuery.data?.items ?? [];
  const activeQuery = tab === "theses" ? thesesQuery : topicsQuery;

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.overview.kicker")}</p>
            <p className="panel-note-copy">{t("tfe.overview.lede")}</p>
          </div>
        </div>
        {canViewTheses ? (
          <div className="tab-row" role="tablist" aria-label={t("tfe.overview.tabsLabel")}>
            <button
              className={`tab-link${tab === "topics" ? " is-active" : ""}`}
              type="button"
              role="tab"
              aria-selected={tab === "topics"}
              onClick={() => setTab("topics")}
            >
              {t("tfe.overview.topicsTab")}
            </button>
            <button
              className={`tab-link${tab === "theses" ? " is-active" : ""}`}
              type="button"
              role="tab"
              aria-selected={tab === "theses"}
              onClick={() => setTab("theses")}
            >
              {t("tfe.overview.thesesTab")}
            </button>
          </div>
        ) : null}
        {activeQuery.isError ? (
          <ProblemAlert error={activeQuery.error} message={t("tfe.overview.loadFailed")} />
        ) : null}
        {activeQuery.isPending ? (
          <p className="loading-line">{t("common.loading")}</p>
        ) : null}

        {tab === "topics" ? (
          <>
            {!topicsQuery.isPending && topics.length === 0 ? (
              <p className="empty-state">{t("tfe.overview.topicsEmpty")}</p>
            ) : null}
            {topics.length > 0 ? (
              <ResourceTable
                responsive
                headers={[
                  t("tfe.overview.topic"),
                  t("tfe.overview.owner"),
                  t("tfe.overview.degrees"),
                  t("common.status"),
                  t("tfe.overview.student"),
                  t("tfe.overview.thesis"),
                  t("tfe.overview.confidentiality"),
                ]}
              >
                {topics.map((topic: TopicOverview) => (
                  <tr key={topic.id}>
                    <td data-label={t("tfe.overview.topic")}>
                      <strong>{topic.title}</strong>
                      <span className="cell-subtitle">
                        {topic.main_area_name} ·{" "}
                        {t(`tfe.modality.${topic.modality}` as never)}
                      </span>
                    </td>
                    <td data-label={t("tfe.overview.owner")}>{topic.owner_name}</td>
                    <td data-label={t("tfe.overview.degrees")}>
                      {topic.degree_codes.join(" · ")}
                    </td>
                    <td data-label={t("common.status")}>
                      <StatusBadge status={topic.status} />
                    </td>
                    <td data-label={t("tfe.overview.student")}>
                      {topic.assigned_student_name ?? (
                        <span className="muted">{t("common.none")}</span>
                      )}
                    </td>
                    <td data-label={t("tfe.overview.thesis")}>
                      {topic.thesis_status ? (
                        <StatusBadge status={topic.thesis_status} />
                      ) : (
                        <span className="muted">{t("tfe.overview.noThesis")}</span>
                      )}
                    </td>
                    <td data-label={t("tfe.overview.confidentiality")}>
                      <ConfidentialityBadge
                        status={topic.confidentiality_status}
                        months={topic.embargo_months}
                      />
                    </td>
                  </tr>
                ))}
              </ResourceTable>
            ) : null}
          </>
        ) : (
          <>
            {!thesesQuery.isPending && theses.length === 0 ? (
              <p className="empty-state">{t("tfe.overview.thesesEmpty")}</p>
            ) : null}
            {theses.length > 0 ? (
              <ResourceTable
                responsive
                headers={[
                  t("tfe.overview.thesis"),
                  t("tfe.overview.student"),
                  t("tfe.overview.degrees"),
                  t("common.status"),
                  t("tfe.overview.supervision"),
                  t("tfe.overview.inscription"),
                  t("tfe.overview.confidentiality"),
                ]}
              >
                {theses.map((thesis: ThesisOverview) => (
                  <tr key={thesis.id}>
                    <td data-label={t("tfe.overview.thesis")}>
                      <strong>{thesis.title}</strong>
                    </td>
                    <td data-label={t("tfe.overview.student")}>{thesis.student_name}</td>
                    <td data-label={t("tfe.overview.degrees")}>
                      {thesis.degree_codes.join(" · ")}
                    </td>
                    <td data-label={t("common.status")}>
                      <StatusBadge status={thesis.status} />
                    </td>
                    <td data-label={t("tfe.overview.supervision")}>
                      {thesis.supervisors.map((supervisor) => (
                        <span
                          className="cell-subtitle"
                          key={`${supervisor.role}-${supervisor.display_name}`}
                        >
                          {t(`tfe.supervisor.${supervisor.role}` as never)}:{" "}
                          {supervisor.display_name}
                          {supervisor.organisation ? ` · ${supervisor.organisation}` : ""}
                        </span>
                      ))}
                    </td>
                    <td data-label={t("tfe.overview.inscription")}>
                      {thesis.registrar_confirmed_at ? (
                        <>
                          <span>
                            {formatSchoolDateTime(thesis.registrar_confirmed_at, locale)}
                          </span>
                          {thesis.registrar_reference ? (
                            <span className="cell-subtitle">
                              {thesis.registrar_reference}
                            </span>
                          ) : null}
                        </>
                      ) : thesis.registrar_reference ? (
                        <span className="cell-subtitle">{thesis.registrar_reference}</span>
                      ) : (
                        <span className="muted">{t("tfe.overview.pending")}</span>
                      )}
                    </td>
                    <td data-label={t("tfe.overview.confidentiality")}>
                      <ConfidentialityBadge
                        status={thesis.confidentiality_status}
                        months={thesis.embargo_months}
                      />
                    </td>
                  </tr>
                ))}
              </ResourceTable>
            ) : null}
          </>
        )}
      </section>
    </div>
  );
}
