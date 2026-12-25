import { useQuery } from "@tanstack/react-query";
import { Link, useParams, useSearchParams } from "react-router-dom";

import { FileDownloadButton } from "../components/FileDownloadButton";
import { ProblemAlert } from "../components/ProblemAlert";
import { ApiRequestError } from "../api/client";
import { useI18n } from "../i18n";
import {
  formatClock,
  formatSchoolDate,
  formatSchoolDateTime,
} from "../i18n/format";
import { DEGREE_LEVEL_KEYS, statusKey } from "../i18n/labels";
import { downloadDossierFile, getDossier } from "../features/dossier/api";
import {
  overviewHref,
  overviewOriginFromSearch,
  withOverviewOrigin,
} from "../features/tfe/overviewContext";

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function CommitteeDossierPage() {
  const { attemptId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const thesisId = searchParams.get("thesisId");
  const fromAgenda = searchParams.get("from") === "agenda";
  const overviewOrigin = overviewOriginFromSearch(searchParams);
  const backHref = thesisId
    ? overviewOrigin
      ? withOverviewOrigin(`/theses/${thesisId}`, overviewOrigin)
      : `/theses/${thesisId}`
    : overviewOrigin
      ? overviewHref(overviewOrigin)
      : fromAgenda
        ? "/my-defence"
        : "/my-defence?tab=committee";
  const { t, locale } = useI18n();
  const query = useQuery({
    queryKey: ["dossier", attemptId],
    queryFn: () => getDossier(attemptId),
    enabled: Boolean(attemptId),
    retry: false,
  });

  const notAvailable =
    query.error instanceof ApiRequestError &&
    query.error.problem?.code === "SUBMISSION_DOSSIER_NOT_AVAILABLE";

  return (
    <div className="page-stack dossier-page">
      <div className="link-row">
        <Link
          className="button button-small button-secondary"
          to={backHref}
        >
          {thesisId
            ? t("p35.dossier.backToThesis")
            : overviewOrigin
              ? t("tfe.thesis.backOverview")
              : fromAgenda
                ? t("p35.dossier.backToAgenda")
                : t("p35.dossier.backToCommittees")}
        </Link>
      </div>

      {query.isPending ? (
        <p className="loading-line" role="status">{t("common.loading")}</p>
      ) : null}

      {notAvailable ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p35.dossier.kicker")}</p>
              <h2>{t("p35.dossier.notAvailable")}</h2>
              <p className="panel-note-copy">{t("p35.dossier.notAvailableHelp")}</p>
            </div>
          </div>
        </section>
      ) : null}

      {query.isError && !notAvailable ? (
        <ProblemAlert
          error={query.error as Error}
          message={t("p35.dossier.loadFailed")}
        />
      ) : null}

      {query.data ? (
        <>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <p className="panel-kicker">{t("p35.dossier.kicker")}</p>
                <h2>{t("p35.dossier.metadataTitle")}</h2>
                <p className="panel-note-copy">{query.data.thesis_title}</p>
              </div>
            </div>
            <dl className="facts-tight">
              <div>
                <dt>{t("p35.dossier.student")}</dt>
                <dd>{query.data.student_display_name}</dd>
              </div>
              <div>
                <dt>{t("p35.dossier.degree")}</dt>
                <dd>
                  {query.data.primary_degree_code} ·{" "}
                  {t(DEGREE_LEVEL_KEYS[query.data.degree_level])} ·{" "}
                  {t("tfe.thesis.creditsValue", {
                    count: query.data.credits,
                  })}
                </dd>
              </div>
              <div>
                <dt>{t("p35.dossier.call")}</dt>
                <dd>
                  {query.data.call_code} · {query.data.call_name}
                </dd>
              </div>
              <div>
                <dt>{t("p35.dossier.term")}</dt>
                <dd>
                  {query.data.term_code} · {query.data.term_name}
                </dd>
              </div>
              <div>
                <dt>{t("p35.dossier.deadline")}</dt>
                <dd>
                  {formatSchoolDateTime(query.data.submission_deadline, locale)}
                </dd>
              </div>
              <div>
                <dt>{t("p35.dossier.approvedVersion")}</dt>
                <dd>
                  v{query.data.version.version_number}
                  {query.data.version.approved_at
                    ? ` · ${formatSchoolDateTime(query.data.version.approved_at, locale)}`
                    : ""}
                </dd>
              </div>
            </dl>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div className="panel-heading-text">
                <h2>{t("p35.dossier.files")}</h2>
                <p className="panel-note-copy">
                  {t("p35.dossier.filesDescription")}
                </p>
              </div>
            </div>
            <ul className="submission-file-list">
              {(query.data.version.files ?? []).map((file) => {
                const filename = file.display_filename || file.original_filename;
                return (
                  <li key={file.id}>
                    <span className="submission-file-meta">
                      <strong>{t(`p35.common.kind.${file.file_kind}`)}</strong>{" "}
                      {filename} · {formatBytes(file.size_bytes)}
                    </span>
                    <FileDownloadButton
                      ariaLabel={t("p35.dossier.downloadFile", {
                        filename,
                      })}
                      onDownload={() =>
                        downloadDossierFile(attemptId, file.file_kind, filename)
                      }
                    />
                  </li>
                );
              })}
            </ul>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h2>{t("p35.dossier.privateNotice")}</h2>
              </div>
            </div>
            {query.data.private_notice ? (
              <>
                <p className="panel-body-text readonly-text">
                  {query.data.private_notice.content}
                </p>
                <p className="cell-subtitle">
                  {t("p35.dossier.frozenAt")}:{" "}
                  {formatSchoolDateTime(
                    query.data.private_notice.frozen_at,
                    locale,
                  )}
                </p>
              </>
            ) : (
              <p className="panel-note-copy">
                {t("p35.dossier.privateNoticeEmpty")}
              </p>
            )}
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div className="panel-heading-text">
                <h2>{t("p35.dossier.committee")}</h2>
              </div>
            </div>
            <dl className="facts-tight">
              {(query.data.committee.members ?? []).map((member) => (
                <div key={`${member.role}-${member.teacher_id}`}>
                  <dt>{t(`p27.committeeRole.${member.role}`)}</dt>
                  <dd>{member.display_name}</dd>
                </div>
              ))}
            </dl>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h2>{t("p35.dossier.appointment")}</h2>
              </div>
            </div>
            {query.data.appointment ? (
              <dl className="facts-tight">
                <div>
                  <dt>{t("p35.dossier.slot")}</dt>
                  <dd>
                    {formatSchoolDate(
                      query.data.appointment.slot_date,
                      locale,
                    )}{" "}
                    · {formatClock(query.data.appointment.start_time)}–
                    {formatClock(query.data.appointment.end_time)}
                  </dd>
                </div>
                <div>
                  <dt>{t("p35.dossier.room")}</dt>
                  <dd>
                    {query.data.appointment.room_code} ·{" "}
                    {query.data.appointment.room_name}
                  </dd>
                </div>
                <div>
                  <dt>{t("p35.common.status")}</dt>
                  <dd>
                    {query.data.appointment.state === "CONFIRMED"
                      ? t("p35.dossier.appointmentConfirmed")
                      : t(statusKey(query.data.appointment.state))}
                    {query.data.appointment.state === "CONFIRMED" &&
                    query.data.appointment.confirmed_at
                      ? ` · ${formatSchoolDateTime(
                          query.data.appointment.confirmed_at,
                          locale,
                        )}`
                      : ""}
                  </dd>
                </div>
              </dl>
            ) : (
              <p className="panel-note-copy">{t("p35.dossier.notScheduled")}</p>
            )}
          </section>
        </>
      ) : null}
    </div>
  );
}
