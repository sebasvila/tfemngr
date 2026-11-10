import { useQuery } from "@tanstack/react-query";
import { Fragment } from "react";
import { Link } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { useI18n } from "../../i18n";
import type { TranslationKey } from "../../i18n/resources";
import { formatSchoolDateTime } from "../../i18n/format";
import { ResourceTable } from "../foundation/shared";

type ThesisOverview = components["schemas"]["ThesisOverviewRead"];

type Ball =
  | "NEEDS_YOU"
  | "STUDENT"
  | "REGISTRAR"
  | "INSCRIBED"
  | "CANCELLED";

const GROUPS: { ball: Ball; titleKey: TranslationKey; order: number }[] = [
  { ball: "NEEDS_YOU", titleKey: "tfe.progress.groupNeedsYou", order: 0 },
  { ball: "STUDENT", titleKey: "tfe.progress.groupStudent", order: 1 },
  { ball: "REGISTRAR", titleKey: "tfe.progress.groupRegistrar", order: 2 },
  { ball: "INSCRIBED", titleKey: "tfe.progress.groupInscribed", order: 3 },
  { ball: "CANCELLED", titleKey: "tfe.progress.groupCancelled", order: 4 },
];

function holdsBall(thesis: ThesisOverview): Ball {
  if (thesis.your_role === "CO_ADVISOR") {
    return thesis.status === "INSCRIBED" ? "INSCRIBED" : "STUDENT";
  }
  if (thesis.status === "CANCELLED") return "CANCELLED";
  if (thesis.status === "INSCRIBED") return "INSCRIBED";
  if (thesis.status === "PENDING_REGISTRAR_INSCRIPTION") return "REGISTRAR";
  if (thesis.status === "DRAFT") {
    // The advisor accepts by assignment, so an open draft waits for the student.
    return thesis.student_accepted_at ? "REGISTRAR" : "STUDENT";
  }
  return "STUDENT";
}

function stageLabel(thesis: ThesisOverview): TranslationKey {
  if (thesis.status === "CANCELLED") return "tfe.progress.stageCancelled";
  if (thesis.status === "INSCRIBED") return "tfe.progress.stageInscribed";
  if (thesis.status === "PENDING_REGISTRAR_INSCRIPTION") {
    return "tfe.progress.stagePendingInscription";
  }
  return thesis.student_accepted_at
    ? "tfe.progress.stageAgreed"
    : "tfe.progress.stageStudentAgreement";
}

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
  const groups = GROUPS.map((group) => ({
    ...group,
    theses: theses.filter((thesis) => holdsBall(thesis) === group.ball),
  })).filter((group) => group.theses.length > 0);
  const needsYou = groups.find((group) => group.ball === "NEEDS_YOU")?.theses.length ?? 0;

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.progress.kicker")}</p>
            <h2>{t("tfe.progress.section")}</h2>
            <p className="panel-note-copy">{t("tfe.progress.lede")}</p>
            {theses.length > 0 ? (
              <p className="panel-note-copy">
                {t("tfe.progress.summary", { count: theses.length, needsYou })}
                {coAdvised > 0 ? ` ${t("tfe.progress.coAdvisedCount", { count: coAdvised })}` : ""}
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
        {groups.length > 0 ? (
          <ResourceTable
            responsive
            headers={[
              t("tfe.progress.thesis"),
              t("tfe.progress.student"),
              t("tfe.progress.degrees"),
              t("tfe.progress.role"),
              t("common.status"),
              t("tfe.progress.inscription"),
            ]}
          >
            {groups.map((group) => (
              <Fragment key={group.ball}>
                <tr className="request-topic-row progress-group-row">
                  <th colSpan={6} scope="colgroup">
                    <div className="progress-group-head">
                      <h3 id={`group-${group.ball}`}>{t(group.titleKey)}</h3>
                      <span className="muted">{group.theses.length}</span>
                    </div>
                  </th>
                </tr>
                {group.theses.map((thesis: ThesisOverview) => (
                  <tr key={thesis.id}>
                    <td data-label={t("tfe.progress.thesis")}>
                      <Link className="cell-link" to={`/theses/${thesis.id}`}>
                        {thesis.title}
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
                      <StatusBadge status={thesis.status} label={t(stageLabel(thesis))} />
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
                  </tr>
                ))}
              </Fragment>
            ))}
          </ResourceTable>
        ) : null}
      </section>
    </div>
  );
}
