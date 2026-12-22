import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import type { components } from "../../api/schema";
import { ProblemAlert } from "../../components/ProblemAlert";
import { StatusBadge } from "../../components/StatusBadge";
import { useI18n } from "../../i18n";
import {
  MODALITY_KEYS,
  REGISTRAR_REASON_KEYS,
  statusKey,
} from "../../i18n/labels";
import {
  downloadEligibilityCandidates,
  downloadEnrolmentCandidates,
  downloadInscriptionCandidates,
} from "../../features/registrar/actions";
import {
  useRegistrarCalls,
  useRegistrarTerms,
} from "../../features/registrar/queries";
import { useAcademicYears, useRegistrarTasks } from "../../features/tfe/queries";
import { formatSchoolDateTime } from "../../i18n/format";
import { ResourceTable } from "../foundation/shared";
import { RegistrarCompleteDrawer } from "./RegistrarCompleteDrawer";

type RegistrarTask = components["schemas"]["RegistrarTaskRead"];
type RegistrarTaskStatus = components["schemas"]["RegistrarTaskStatus"];
const STATUS_FILTERS: Array<RegistrarTaskStatus | ""> = [
  "",
  "PENDING",
  "COMPLETED",
  "FAILED",
  "CANCELLED",
];

export function RegistrarPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const requestedStatus = searchParams.get("status");
  const initialStatus: RegistrarTaskStatus | "" =
    requestedStatus === "FAILED" ? "FAILED" : "PENDING";
  const [statusFilter, setStatusFilter] = useState<RegistrarTaskStatus | "">(initialStatus);
  const [selected, setSelected] = useState<RegistrarTask | null>(null);
  const [downloadTermId, setDownloadTermId] = useState("");
  const [downloadCallId, setDownloadCallId] = useState("");
  const [downloadError, setDownloadError] = useState<Error | null>(null);

  const tasksQuery = useRegistrarTasks(statusFilter);
  const yearsQuery = useAcademicYears();
  const termsQuery = useRegistrarTerms();
  const tasks = tasksQuery.data?.items ?? [];
  const years = yearsQuery.data?.items ?? [];
  const terms = termsQuery.data?.items ?? [];
  const effectiveDownloadTermId = downloadTermId || terms[0]?.id || "";
  const callsQuery = useRegistrarCalls(effectiveDownloadTermId, Boolean(effectiveDownloadTermId));
  const calls = callsQuery.data?.items ?? [];
  const effectiveDownloadCallId = downloadCallId || calls[0]?.id || "";

  async function download(kind: "inscription" | "eligibility" | "enrolment") {
    setDownloadError(null);
    try {
      if (kind === "inscription") {
        await downloadInscriptionCandidates();
      } else if (!effectiveDownloadTermId) {
        return;
      } else if (kind === "eligibility") {
        await downloadEligibilityCandidates(effectiveDownloadTermId);
      } else if (effectiveDownloadCallId) {
        await downloadEnrolmentCandidates(effectiveDownloadTermId, effectiveDownloadCallId);
      }
    } catch (caught) {
      setDownloadError(
        caught instanceof Error
          ? caught
          : new Error(t("tfe.registrar.downloads.failed")),
      );
    }
  }

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["tfe"] });
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div className="panel-heading-text">
            <p className="panel-kicker">{t("tfe.registrar.downloads.kicker")}</p>
            <h2 className="panel-title">{t("tfe.registrar.downloads.title")}</h2>
            <p className="panel-note-copy">{t("tfe.registrar.downloads.lede")}</p>
          </div>
        </div>
        {downloadError ? <ProblemAlert error={downloadError} /> : null}
        <div className="filter-row registrar-download-row">
          <label>
            <span>{t("tfe.registrar.actions.term")}</span>
            <select
              value={effectiveDownloadTermId}
              onChange={(event) => {
                setDownloadTermId(event.target.value);
                setDownloadCallId("");
              }}
              disabled={terms.length === 0}
            >
              {terms.length === 0 ? (
                <option value="">{t("tfe.registrar.downloads.noTerms")}</option>
              ) : (
                terms.map((term) => (
                  <option key={term.id} value={term.id}>
                    {term.code} — {term.name}
                  </option>
                ))
              )}
            </select>
          </label>
          <label>
            <span>{t("tfe.registrar.actions.call")}</span>
            <select
              value={effectiveDownloadCallId}
              onChange={(event) => setDownloadCallId(event.target.value)}
              disabled={calls.length === 0}
            >
              {calls.length === 0 ? (
                <option value="">{t("tfe.registrar.downloads.noCalls")}</option>
              ) : (
                calls.map((call) => (
                  <option key={call.id} value={call.id}>
                    {call.code} — {call.name}
                  </option>
                ))
              )}
            </select>
          </label>
          <button className="button button-secondary" type="button" onClick={() => void download("inscription")}>
            {t("tfe.registrar.downloads.inscription")}
          </button>
          <button
            className="button button-secondary"
            type="button"
            disabled={!effectiveDownloadTermId}
            onClick={() => void download("eligibility")}
          >
            {t("tfe.registrar.downloads.eligibility")}
          </button>
          <button
            className="button button-secondary"
            type="button"
            disabled={!effectiveDownloadTermId || !effectiveDownloadCallId}
            onClick={() => void download("enrolment")}
          >
            {t("tfe.registrar.downloads.enrolment")}
          </button>
        </div>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.registrar.kicker")}</p>
            <h2>{t("tfe.registrar.title")}</h2>
            <p className="panel-note-copy">{t("tfe.registrar.lede")}</p>
          </div>
          <div className="panel-heading-actions">
            <Link className="button button-secondary" to="/registrar/imports">
              {t("nav.registrarImports")}
            </Link>
            <div className="filter-row filter-row-single">
              <label>
                <span>{t("common.status")}</span>
                <select
                  value={statusFilter}
                  onChange={(event) => setStatusFilter(event.target.value as RegistrarTaskStatus | "")}
                >
                  {STATUS_FILTERS.map((status) => (
                    <option key={status || "all"} value={status}>
                      {status ? t(statusKey(status)) : t("common.allStatuses")}
                    </option>
                  ))}
                </select>
              </label>
            </div>
          </div>
        </div>
        {tasksQuery.isError ? <ProblemAlert error={tasksQuery.error} /> : null}
        {tasksQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}
        {!tasksQuery.isPending && tasks.length === 0 ? (
          <p className="empty-state">{t("tfe.registrar.empty")}</p>
        ) : null}
        {tasks.length > 0 ? (
          <ResourceTable
                responsive
            headers={[
              t("tfe.registrar.student"),
              t("tfe.registrar.thesis"),
              t("tfe.registrar.degrees"),
              t("tfe.registrar.taskStatus"),
              t("tfe.registrar.thesisStatus"),
              t("tfe.registrar.updated"),
              t("common.actions"),
            ]}
          >
            {tasks.map((task) => {
              const taskTitle = task.title ?? task.task_type;
              const studentName = task.student_name ?? task.task_type;
              const studentShortName = task.student_short_name ?? studentName;
              const creditsModality =
                task.credits !== null && task.modality !== null
                  ? t("tfe.registrar.creditsModality", {
                      credits: task.credits,
                      modality: t(MODALITY_KEYS[task.modality]),
                    })
                  : null;
              return (
                <tr key={task.id}>
                  <td data-label={t("tfe.registrar.student")}>
                    <strong title={studentName}>{studentShortName}</strong>
                    <span className="cell-subtitle">
                      {task.student_registrar_user_id ?? t("tfe.registrar.noRegistrarId")}
                    </span>
                  </td>
                  <td data-label={t("tfe.registrar.thesis")}>
                    {task.thesis_id ? (
                      <Link className="cell-link" to={`/theses/${task.thesis_id}?from=registrar`}>
                        {taskTitle}
                      </Link>
                    ) : (
                      <span className="cell-link">{taskTitle}</span>
                    )}
                    {creditsModality ? (
                      <span className="cell-subtitle">{creditsModality}</span>
                    ) : null}
                  </td>
                  <td data-label={t("tfe.registrar.degrees")}>
                    {task.degree_codes.join(" · ")}
                  </td>
                  <td data-label={t("common.status")}>
                    <StatusBadge status={task.status} />
                  </td>
                  <td data-label={t("tfe.registrar.thesisStatus")}>
                    {task.thesis_status ? (
                      <>
                        <StatusBadge status={task.thesis_status} />
                        {task.thesis_status === "CANCELLED" ? (
                          <span className="cell-subtitle">
                            {t("tfe.registrar.thesisRemoved")}
                          </span>
                        ) : null}
                      </>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td data-label={t("tfe.registrar.updated")}>
                    {formatSchoolDateTime(task.updated_at, locale)}
                    {task.external_reference ? (
                      <span className="cell-subtitle">
                        {t("tfe.registrar.reference", {
                          reference: task.external_reference,
                        })}
                      </span>
                    ) : null}
                    {task.rejection_reason ? (
                      <span className="cell-subtitle">
                        {t(REGISTRAR_REASON_KEYS[task.rejection_reason])}
                      </span>
                    ) : null}
                  </td>
                  <td className="row-actions-cell" data-label={t("common.actions")}>
                    <div className="row-actions">
                      {task.status === "PENDING" &&
                      task.task_type === "THESIS_INSCRIPTION" ? (
                        <button
                          className="button button-small button-secondary"
                          type="button"
                          onClick={() => setSelected(task)}
                        >
                          {t("tfe.registrar.complete")}
                        </button>
                      ) : null}
                    </div>
                  </td>
                </tr>
              );
            })}
          </ResourceTable>
        ) : null}
      </section>
      {selected ? (
        <RegistrarCompleteDrawer
          task={selected}
          years={years}
          onClose={() => setSelected(null)}
          onSaved={refresh}
        />
      ) : null}
    </div>
  );
}
