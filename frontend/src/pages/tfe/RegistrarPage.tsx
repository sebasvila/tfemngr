import { useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import type { components } from "../../api/schema";
import { ProblemAlert } from "../../components/ProblemAlert";
import { Drawer } from "../../components/Drawer";
import { StatusBadge } from "../../components/StatusBadge";
import { LocalizedError } from "../../errors";
import { completeRegistrarTask } from "../../features/tfe/api";
import { useI18n } from "../../i18n";
import {
  MODALITY_KEYS,
  REGISTRAR_REASON_KEYS,
  statusKey,
} from "../../i18n/labels";
import { useAcademicYears, useRegistrarTasks } from "../../features/tfe/queries";
import { formatSchoolDateTime } from "../../i18n/format";
import { ResourceTable } from "../foundation/shared";

type RegistrarTask = components["schemas"]["RegistrarTaskRead"];
type RegistrarTaskStatus = components["schemas"]["RegistrarTaskStatus"];
type RegistrarOutcome = components["schemas"]["RegistrarOutcome"];
type RegistrarRejectionReason = components["schemas"]["RegistrarRejectionReason"];
type AcademicYear = components["schemas"]["AcademicYearRead"];

const REJECTION_REASONS: RegistrarRejectionReason[] = [
  "STUDENT_NOT_ELIGIBLE",
  "THESIS_DATA_MISMATCH",
  "ACADEMIC_YEAR_INVALID",
  "OTHER",
];

const STATUS_FILTERS: Array<RegistrarTaskStatus | ""> = [
  "",
  "PENDING",
  "COMPLETED",
  "FAILED",
  "CANCELLED",
];

function RegistrarCompleteDrawer({
  task,
  years,
  onClose,
  onSaved,
}: {
  task: RegistrarTask;
  years: AcademicYear[];
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const { t } = useI18n();
  const [outcome, setOutcome] = useState<RegistrarOutcome>("CONFIRMED");
  const [academicYearId, setAcademicYearId] = useState(
    task.academic_year_id ?? years[0]?.id ?? "",
  );
  const [externalReference, setExternalReference] = useState("");
  const [rejectionReason, setRejectionReason] =
    useState<RegistrarRejectionReason>("THESIS_DATA_MISMATCH");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await completeRegistrarTask(task.id, {
        outcome,
        academic_year_id: academicYearId,
        external_reference: externalReference.trim(),
        rejection_reason: outcome === "REJECTED" ? rejectionReason : null,
        notes: notes.trim() || null,
        version: task.version,
      });
      await onSaved();
      onClose();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.registrar.completeFailed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Drawer
      titleId="registrar-complete-title"
      title={t("tfe.registrar.completeTitle")}
      description={task.title ?? task.task_type}
      onClose={onClose}
      onSubmit={(event) => void submit(event)}
      footer={
        <>
          <button className="button button-secondary" type="button" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button className="button" type="submit" disabled={busy || !academicYearId}>
            {busy ? t("common.working") : t("tfe.registrar.complete")}
          </button>
        </>
      }
    >
      {error ? (
        <ProblemAlert error={error} message={t("tfe.registrar.completeFailed")} />
      ) : null}
      <dl className="facts">
        <div>
          <dt>{t("tfe.registrar.student")}</dt>
          <dd>
            {task.student_name ?? task.task_type}
            {task.student_registrar_user_id ? ` · ${task.student_registrar_user_id}` : ""}
          </dd>
        </div>
        <div>
          <dt>{t("tfe.registrar.degrees")}</dt>
          <dd>{task.degree_codes.join(" · ")}</dd>
        </div>
        <div>
          <dt>{t("tfe.registrar.approver")}</dt>
          <dd>{task.approver_name ?? "—"}</dd>
        </div>
      </dl>
      <label>
        <span>{t("tfe.registrar.outcome")}</span>
        <select value={outcome} onChange={(event) => setOutcome(event.target.value as RegistrarOutcome)}>
          <option value="CONFIRMED">{t("tfe.registrar.confirmed")}</option>
          <option value="REJECTED">{t("tfe.registrar.rejected")}</option>
        </select>
      </label>
      <label>
        <span>{t("tfe.registrar.academicYear")}</span>
        <select
          value={academicYearId}
          onChange={(event) => setAcademicYearId(event.target.value)}
          required
        >
          <option value="">{t("common.select")}</option>
          {years.map((year) => (
            <option key={year.id} value={year.id}>
              {year.code} — {year.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        <span>{t("tfe.registrar.externalReference")}</span>
        <input
          value={externalReference}
          onChange={(event) => setExternalReference(event.target.value)}
          required
        />
      </label>
      {outcome === "REJECTED" ? (
        <label>
          <span>{t("tfe.registrar.rejectionReason")}</span>
          <select
            value={rejectionReason}
            onChange={(event) => setRejectionReason(event.target.value as RegistrarRejectionReason)}
          >
            {REJECTION_REASONS.map((reason) => (
              <option key={reason} value={reason}>
                {t(REGISTRAR_REASON_KEYS[reason])}
              </option>
            ))}
          </select>
        </label>
      ) : null}
      <label>
        <span>{t("tfe.registrar.notes")}</span>
        <textarea
          value={notes}
          onChange={(event) => setNotes(event.target.value)}
          required={outcome === "REJECTED"}
        />
      </label>
    </Drawer>
  );
}

export function RegistrarPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const requestedStatus = searchParams.get("status");
  const initialStatus: RegistrarTaskStatus | "" =
    requestedStatus === "FAILED" ? "FAILED" : "PENDING";
  const [statusFilter, setStatusFilter] = useState<RegistrarTaskStatus | "">(initialStatus);
  const [selected, setSelected] = useState<RegistrarTask | null>(null);

  const tasksQuery = useRegistrarTasks(statusFilter);
  const yearsQuery = useAcademicYears();
  const tasks = tasksQuery.data?.items ?? [];
  const years = yearsQuery.data?.items ?? [];

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["tfe"] });
  }

  return (
    <div className="page-stack">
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
