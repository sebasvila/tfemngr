import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";
import { useSearchParams } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { canCorrectRegistrar, useAuth } from "../../auth/session";
import { ProblemAlert } from "../../components/ProblemAlert";
import { useDrawerDismiss } from "../../components/useDrawerDismiss";
import { StatusBadge } from "../../components/StatusBadge";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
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
  useDrawerDismiss(onClose);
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
      await unwrap(
        await api.POST("/api/v1/registrar/tasks/{task_id}/complete", {
          params: { path: { task_id: task.id } },
          body: {
            outcome,
            academic_year_id: academicYearId,
            external_reference: externalReference.trim(),
            rejection_reason: outcome === "REJECTED" ? rejectionReason : null,
            notes: notes.trim() || null,
            version: task.version,
          },
        }),
      );
      await onSaved();
      onClose();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.registrar.completeFailed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="drawer-layer">
      <button className="drawer-scrim" type="button" aria-label={t("common.cancel")} onClick={onClose} />
      <section className="drawer" role="dialog" aria-modal="true" aria-labelledby="registrar-complete-title">
        <header className="drawer-head">
          <div>
            <h2 id="registrar-complete-title">{t("tfe.registrar.completeTitle")}</h2>
            <p>{task.title}</p>
          </div>
          <button className="drawer-close" type="button" onClick={onClose} aria-label={t("common.close")}>
            ×
          </button>
        </header>
        <form className="drawer-form" onSubmit={(event) => void submit(event)}>
          <div className="drawer-body form-stack">
            {error ? (
              <ProblemAlert error={error} message={t("tfe.registrar.completeFailed")} />
            ) : null}
            <dl className="facts">
              <div>
                <dt>{t("tfe.registrar.student")}</dt>
                <dd>
                  {task.student_name}
                  {task.student_registrar_user_id ? ` · ${task.student_registrar_user_id}` : ""}
                </dd>
              </div>
              <div>
                <dt>{t("tfe.registrar.degrees")}</dt>
                <dd>{task.degree_codes.join(" · ")}</dd>
              </div>
              <div>
                <dt>{t("tfe.registrar.approver")}</dt>
                <dd>{task.approver_name}</dd>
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
                      {t(`tfe.registrar.reason.${reason}` as never)}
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
          </div>
          <footer className="drawer-foot">
            <button className="button button-secondary" type="button" onClick={onClose}>
              {t("common.cancel")}
            </button>
            <button className="button" type="submit" disabled={busy || !academicYearId}>
              {busy ? t("common.working") : t("tfe.registrar.complete")}
            </button>
          </footer>
        </form>
      </section>
    </div>
  );
}

export function RegistrarPage() {
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const requestedStatus = searchParams.get("status");
  const initialStatus: RegistrarTaskStatus | "" =
    requestedStatus === "FAILED" ? "FAILED" : "PENDING";
  const [statusFilter, setStatusFilter] = useState<RegistrarTaskStatus | "">(initialStatus);
  const [selected, setSelected] = useState<RegistrarTask | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const canCorrect = session ? canCorrectRegistrar(session.user) : false;

  const tasksQuery = useQuery({
    queryKey: ["tfe", "registrar", statusFilter],
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/registrar/tasks", {
          params: {
            query: {
              status: statusFilter || undefined,
              limit: 100,
              offset: 0,
            },
          },
        }),
      ),
  });
  const yearsQuery = useQuery({
    queryKey: ["tfe", "academic-years"],
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/academic-years", {
          params: { query: { limit: 100, offset: 0 } },
        }),
      ),
  });
  const tasks = tasksQuery.data?.items ?? [];
  const years = yearsQuery.data?.items ?? [];

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["tfe"] });
  }

  async function reopen(task: RegistrarTask) {
    setBusyId(task.id);
    setError(null);
    setNotice(null);
    try {
      await unwrap(
        await api.POST("/api/v1/registrar/tasks/{task_id}/reopen", {
          params: { path: { task_id: task.id } },
        }),
      );
      setNotice(t("tfe.registrar.reopened"));
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusyId(null);
    }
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
          <label className="filter-row">
            <span>{t("common.status")}</span>
            <select
              value={statusFilter}
              onChange={(event) => setStatusFilter(event.target.value as RegistrarTaskStatus | "")}
            >
              {STATUS_FILTERS.map((status) => (
                <option key={status || "all"} value={status}>
                  {status ? t(`status.${status}` as never) : t("common.allStatuses")}
                </option>
              ))}
            </select>
          </label>
        </div>
        {error ? <ProblemAlert error={error} message={t("tfe.actionFailed")} /> : null}
        {notice ? <p className="form-success">{notice}</p> : null}
        {tasksQuery.isError ? <ProblemAlert error={tasksQuery.error} /> : null}
        {tasksQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}
        {!tasksQuery.isPending && tasks.length === 0 ? (
          <p className="empty-state">{t("tfe.registrar.empty")}</p>
        ) : null}
        {tasks.length > 0 ? (
          <ResourceTable
            headers={[
              t("tfe.registrar.student"),
              t("tfe.registrar.thesis"),
              t("tfe.registrar.degrees"),
              t("common.status"),
              t("tfe.registrar.thesisStatus"),
              t("tfe.registrar.updated"),
              t("common.actions"),
            ]}
          >
            {tasks.map((task) => (
              <tr key={task.id}>
                <td data-label={t("tfe.registrar.student")}>
                  <strong>{task.student_name}</strong>
                  <span className="cell-subtitle">
                    {task.student_registrar_user_id ?? t("tfe.registrar.noRegistrarId")}
                  </span>
                </td>
                <td data-label={t("tfe.registrar.thesis")}>
                  <strong>{task.title}</strong>
                  <span className="cell-subtitle">
                    {t("tfe.registrar.creditsModality", {
                      credits: task.credits,
                      modality: t(`tfe.modality.${task.modality}` as never),
                    })}
                  </span>
                </td>
                <td data-label={t("tfe.registrar.degrees")}>{task.degree_codes.join(" · ")}</td>
                <td data-label={t("common.status")}>
                  <StatusBadge status={task.status} />
                </td>
                <td data-label={t("tfe.registrar.thesisStatus")}>
                  <StatusBadge status={task.thesis_status} />
                  {task.thesis_status === "CANCELLED" ? (
                    <span className="cell-subtitle">{t("tfe.registrar.thesisRemoved")}</span>
                  ) : null}
                </td>
                <td data-label={t("tfe.registrar.updated")}>
                  {formatSchoolDateTime(task.updated_at, locale)}
                  {task.external_reference ? (
                    <span className="cell-subtitle">
                      {t("tfe.registrar.reference", { reference: task.external_reference })}
                    </span>
                  ) : null}
                  {task.rejection_reason ? (
                    <span className="cell-subtitle">
                      {t(`tfe.registrar.reason.${task.rejection_reason}` as never)}
                    </span>
                  ) : null}
                </td>
                <td data-label={t("common.actions")}>
                  <div className="row-actions">
                    {task.status === "PENDING" ? (
                      <button className="button button-small" type="button" onClick={() => setSelected(task)}>
                        {t("tfe.registrar.complete")}
                      </button>
                    ) : null}
                    {task.status === "FAILED" &&
                    canCorrect &&
                    task.thesis_status !== "CANCELLED" ? (
                      <button
                        className="button button-small button-secondary"
                        type="button"
                        disabled={busyId === task.id}
                        onClick={() => void reopen(task)}
                      >
                        {t("tfe.registrar.reopen")}
                      </button>
                    ) : null}
                  </div>
                </td>
              </tr>
            ))}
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
