import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { ResourceTable } from "../foundation/shared";

type ThesisOverview = components["schemas"]["ThesisOverviewRead"];

export function ThesesInProgressPage() {
  const { t, locale } = useI18n();
  const thesesQuery = useQuery({
    queryKey: ["tfe", "my-theses"],
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/tfe-overview/theses", {
          params: { query: { scope: "MINE", limit: 100, offset: 0 } },
        }),
      ),
  });
  const theses = thesesQuery.data?.items ?? [];
  const coAdvised = theses.filter((thesis) => thesis.your_role === "CO_ADVISOR").length;

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.progress.kicker")}</p>
            <h2>{t("tfe.progress.section")}</h2>
            <p className="panel-note-copy">{t("tfe.progress.lede")}</p>
            {coAdvised > 0 ? (
              <p className="panel-note-copy">
                {t("tfe.progress.coAdvisedCount", { count: coAdvised })}
              </p>
            ) : null}
          </div>
        </div>
        {thesesQuery.isError ? (
          <ProblemAlert error={thesesQuery.error} message={t("tfe.progress.loadFailed")} />
        ) : null}
        {thesesQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}
        {!thesesQuery.isPending && theses.length === 0 ? (
          <p className="empty-state">{t("tfe.progress.empty")}</p>
        ) : null}
        {theses.length > 0 ? (
          <ResourceTable
            headers={[
              t("tfe.progress.thesis"),
              t("tfe.progress.student"),
              t("tfe.progress.degrees"),
              t("tfe.progress.role"),
              t("common.status"),
              t("tfe.progress.inscription"),
              t("tfe.progress.updated"),
            ]}
          >
            {theses.map((thesis: ThesisOverview) => (
              <tr key={thesis.id}>
                <td data-label={t("tfe.progress.thesis")}>
                  <Link to={`/theses/${thesis.id}`}>
                    <strong>{thesis.title}</strong>
                  </Link>
                  <span className="cell-subtitle">
                    {t(`tfe.modality.${thesis.modality}` as never)}
                  </span>
                </td>
                <td data-label={t("tfe.progress.student")}>
                  {thesis.student_name}
                  <span className="cell-subtitle">
                    <a href={`mailto:${thesis.student_email}`}>{thesis.student_email}</a>
                  </span>
                </td>
                <td data-label={t("tfe.progress.degrees")}>
                  {thesis.degree_codes.join(" · ")}
                </td>
                <td data-label={t("tfe.progress.role")}>
                  {thesis.your_role ? (
                    <span
                      className={`role-tag${thesis.your_role === "CO_ADVISOR" ? " is-readonly" : ""}`}
                    >
                      {t(`tfe.supervisor.${thesis.your_role}` as never)}
                    </span>
                  ) : (
                    <span className="muted">{t("tfe.progress.roleOther")}</span>
                  )}
                </td>
                <td data-label={t("common.status")}>
                  <StatusBadge status={thesis.status} />
                  {thesis.your_role === "CO_ADVISOR" ? (
                    <span className="cell-subtitle">{t("tfe.progress.readOnly")}</span>
                  ) : null}
                </td>
                <td data-label={t("tfe.progress.inscription")}>
                  {thesis.registrar_confirmed_at ? (
                    formatSchoolDateTime(thesis.registrar_confirmed_at, locale)
                  ) : thesis.registrar_reference ? (
                    thesis.registrar_reference
                  ) : (
                    <span className="muted">{t("tfe.overview.pending")}</span>
                  )}
                </td>
                <td data-label={t("tfe.progress.updated")}>
                  {formatSchoolDateTime(thesis.updated_at, locale)}
                </td>
              </tr>
            ))}
          </ResourceTable>
        ) : null}
      </section>
    </div>
  );
}
