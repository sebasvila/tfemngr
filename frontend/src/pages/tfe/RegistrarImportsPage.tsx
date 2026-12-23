import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";

import type { components } from "../../api/schema";
import { ActionFeedback } from "../../components/ActionFeedback";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { Drawer } from "../../components/Drawer";
import { FieldLabel } from "../../components/FieldRequirement";
import { ProblemAlert } from "../../components/ProblemAlert";
import { RowActions } from "../../components/RowActions";
import { StatusBadge } from "../../components/StatusBadge";
import type { StatusTone } from "../../components/statusTone";
import { TitleWithCount } from "../../components/TitleWithCount";
import {
  applyRegistrarImport,
  discardRegistrarImport,
  downloadRegistrarImportErrors,
  downloadRegistrarImportTemplate,
  getRegistrarImport,
  listRegistrarImports,
  listRegistrarImportTemplates,
  uploadRegistrarImport,
} from "../../features/registrar/imports";
import { tfeKeys } from "../../features/tfe/queryKeys";
import { useI18n } from "../../i18n";
import type { TranslationKey } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { LocalizedError } from "../../errors";
import { ResourceTable } from "../foundation/shared";

type Batch = components["schemas"]["CsvImportBatchRead"];
type ImportStatus = "VALIDATED" | "APPLIED" | "REJECTED" | "DISCARDED" | "FAILED";
type BatchAction = "apply" | "discard";

const FILTER_STATUSES: ImportStatus[] = [
  "VALIDATED",
  "APPLIED",
  "REJECTED",
  "DISCARDED",
  "FAILED",
];

function importTone(status: string): StatusTone {
  if (status === "APPLIED") return "ok";
  if (status === "REJECTED" || status === "FAILED") return "error";
  if (status === "VALIDATED") return "pending";
  return "neutral";
}

function rowTone(status: string): StatusTone {
  if (status === "APPLIED") return "ok";
  if (status === "INVALID") return "error";
  return "neutral";
}

function importStatusKey(status: string): TranslationKey {
  return `tfe.imports.importStatus.${status}` as TranslationKey;
}

function rowStatusKey(status: string): TranslationKey {
  return `tfe.imports.rowStatus.${status}` as TranslationKey;
}

function fileSizeKb(size: number): number {
  return Math.max(1, Math.round(size / 1024));
}

export function RegistrarImportsPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [uploadTemplateId, setUploadTemplateId] = useState("");
  const [templateFilter, setTemplateFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState<ImportStatus | "">("");
  const [file, setFile] = useState<File | null>(null);
  const [selectedBatchId, setSelectedBatchId] = useState<string | null>(null);
  const [confirmAction, setConfirmAction] = useState<{
    kind: BatchAction;
    batch: Batch;
  } | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [pageError, setPageError] = useState<{
    error: Error;
    message?: string;
  } | null>(null);
  const [batchError, setBatchError] = useState<{
    error: Error;
    message: string;
  } | null>(null);

  const templatesQuery = useQuery({
    queryKey: tfeKeys.registrarImportTemplates,
    queryFn: listRegistrarImportTemplates,
  });
  const batchesQuery = useQuery({
    queryKey: tfeKeys.registrarImports(templateFilter, statusFilter, 100, 0),
    queryFn: () =>
      listRegistrarImports({
        templateId: templateFilter || undefined,
        status: statusFilter || undefined,
        limit: 100,
        offset: 0,
      }),
  });
  const detailQuery = useQuery({
    queryKey: tfeKeys.registrarImport(selectedBatchId ?? ""),
    queryFn: () => getRegistrarImport(selectedBatchId!),
    enabled: Boolean(selectedBatchId),
  });

  const templates = useMemo(
    () => templatesQuery.data?.items ?? [],
    [templatesQuery.data],
  );
  const batches = useMemo(
    () => batchesQuery.data?.items ?? [],
    [batchesQuery.data],
  );
  const detail = detailQuery.data;

  useEffect(() => {
    if (!uploadTemplateId && templates.length > 0) {
      setUploadTemplateId(templates[0].id);
    }
  }, [templates, uploadTemplateId]);

  const selectedTemplate =
    templates.find((template) => template.id === uploadTemplateId) ?? null;

  function templateLabel(templateId: string): string {
    return (
      templates.find((template) => template.id === templateId)?.filename ??
      templateId
    );
  }

  const uploadMutation = useMutation({
    mutationFn: (nextFile: File) => uploadRegistrarImport(nextFile),
    onSuccess: (result) => {
      const knownBatch = batches.some((batch) => batch.id === result.id);
      queryClient.setQueryData(tfeKeys.registrarImport(result.id), result);
      void queryClient.invalidateQueries({
        queryKey: tfeKeys.registrarImportsAll,
      });
      setNotice(
        knownBatch
          ? t("tfe.imports.uploadReused")
          : t("tfe.imports.uploadSuccess", {
              valid: result.valid_count,
              invalid: result.invalid_count,
            }),
      );
      setPageError(null);
      setBatchError(null);
      setSelectedBatchId(result.id);
      setFile(null);
      if (fileInputRef.current) fileInputRef.current.value = "";
    },
    onError: (mutationError: Error) =>
      setPageError({
        error: mutationError,
        message: t("tfe.imports.uploadFailed"),
      }),
  });

  const applyMutation = useMutation({
    mutationFn: (batchId: string) => applyRegistrarImport(batchId),
    onSuccess: (result) => {
      queryClient.setQueryData(tfeKeys.registrarImport(result.id), result);
      void queryClient.invalidateQueries({
        queryKey: tfeKeys.registrarImportsAll,
      });
      setConfirmAction(null);
      setBatchError(null);
      setNotice(t("tfe.imports.appliedNotice"));
      setSelectedBatchId(result.id);
    },
    onError: (mutationError: Error) => {
      setConfirmAction(null);
      setBatchError({
        error: mutationError,
        message: t("tfe.imports.applyFailed"),
      });
    },
  });

  const discardMutation = useMutation({
    mutationFn: (batchId: string) => discardRegistrarImport(batchId),
    onSuccess: (result) => {
      queryClient.setQueryData(tfeKeys.registrarImport(result.id), result);
      void queryClient.invalidateQueries({
        queryKey: tfeKeys.registrarImportsAll,
      });
      setConfirmAction(null);
      setBatchError(null);
      setNotice(t("tfe.imports.discardedNotice"));
      setSelectedBatchId(result.id);
    },
    onError: (mutationError: Error) => {
      setConfirmAction(null);
      setBatchError({
        error: mutationError,
        message: t("tfe.imports.discardFailed"),
      });
    },
  });

  const busy =
    applyMutation.isPending ||
    discardMutation.isPending;

  function submitUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNotice(null);
    setPageError(null);
    if (!file) {
      setPageError({ error: new LocalizedError(t("tfe.imports.requiredFile")) });
      return;
    }
    uploadMutation.mutate(file);
  }

  async function downloadTemplate() {
    if (!selectedTemplate) return;
    setPageError(null);
    try {
      await downloadRegistrarImportTemplate(selectedTemplate.id);
    } catch (caught) {
      setPageError({
        error: caught instanceof Error ? caught : new Error("download"),
        message: t("tfe.imports.downloadFailed"),
      });
    }
  }

  async function downloadReport(batch: Batch) {
    setBatchError(null);
    try {
      await downloadRegistrarImportErrors(batch.id);
    } catch (caught) {
      setBatchError({
        error: caught instanceof Error ? caught : new Error("download"),
        message: t("tfe.imports.downloadFailed"),
      });
    }
  }

  function openBatch(batchId: string) {
    setBatchError(null);
    setSelectedBatchId(batchId);
  }

  function closeBatch() {
    setSelectedBatchId(null);
    setBatchError(null);
  }

  function requestAction(kind: BatchAction, batch: Batch) {
    setBatchError(null);
    setConfirmAction({ kind, batch });
  }

  function confirmBatchAction() {
    if (!confirmAction) return;
    if (confirmAction.kind === "apply") {
      applyMutation.mutate(confirmAction.batch.id);
    } else {
      discardMutation.mutate(confirmAction.batch.id);
    }
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.imports.kicker")}</p>
            <h2>{t("tfe.imports.title")}</h2>
            <p className="panel-note-copy">{t("tfe.imports.lede")}</p>
          </div>
          <Link className="button button-secondary" to="/registrar">
            {t("tfe.imports.back")}
          </Link>
        </div>

        {templatesQuery.isError ? (
          <ProblemAlert
            error={templatesQuery.error as Error}
            message={t("tfe.imports.templatesLoadFailed")}
          />
        ) : templatesQuery.isPending ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : templates.length === 0 ? (
          <p className="panel-note-copy">{t("tfe.imports.noTemplates")}</p>
        ) : (
          <form className="form-stack" onSubmit={submitUpload}>
            <div className="form-grid">
              <label>
                <FieldLabel label={t("tfe.imports.template")} requirement="required" />
                <select
                  aria-required="true"
                  value={uploadTemplateId}
                  onChange={(event) => setUploadTemplateId(event.target.value)}
                >
                  {templates.map((template) => (
                    <option key={template.id} value={template.id}>
                      {template.filename}
                    </option>
                  ))}
                </select>
                <span className="field-help">
                  {t("tfe.imports.templateHelp")}
                </span>
              </label>
              <div className="import-template-actions">
                <button
                  className="button button-secondary"
                  type="button"
                  onClick={() => void downloadTemplate()}
                >
                  {t("tfe.imports.downloadTemplate")}
                </button>
                {selectedTemplate ? (
                  <details className="diagnostics-disclosure">
                    <summary>{t("tfe.imports.templateColumns")}</summary>
                    <p className="cell-subtitle">
                      {selectedTemplate.columns.join(" · ")}
                    </p>
                  </details>
                ) : null}
              </div>
            </div>

            <label>
              <FieldLabel label={t("tfe.imports.file")} requirement="required" />
              <input
                ref={fileInputRef}
                type="file"
                accept=".csv,text/csv"
                aria-required="true"
                onChange={(event) => {
                  setFile(event.target.files?.[0] ?? null);
                  setPageError(null);
                  setNotice(null);
                }}
              />
              {file ? (
                <span className="field-help">
                  {t("tfe.imports.fileSelected", {
                    name: file.name,
                    size: fileSizeKb(file.size),
                  })}
                </span>
              ) : (
                <span className="field-help">
                  {t("tfe.imports.requiredFile")}
                </span>
              )}
            </label>

            <ActionFeedback
              error={pageError?.error ?? null}
              errorMessage={pageError?.message}
              notice={notice}
            />

            <div className="form-actions">
              <button
                className="button"
                type="submit"
                disabled={!file || uploadMutation.isPending}
              >
                {uploadMutation.isPending
                  ? t("tfe.imports.uploading")
                  : t("tfe.imports.upload")}
              </button>
            </div>
          </form>
        )}
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.imports.kicker")}</p>
            <TitleWithCount count={batchesQuery.data?.total}>
              <h2>{t("tfe.imports.batchesTitle")}</h2>
            </TitleWithCount>
            <p className="panel-note-copy">{t("tfe.imports.batchesLede")}</p>
          </div>
        </div>
        <div className="filter-row">
          <label>
            {t("tfe.imports.filterTemplate")}
            <select
              value={templateFilter}
              onChange={(event) => setTemplateFilter(event.target.value)}
            >
              <option value="">{t("tfe.imports.allTemplates")}</option>
              {templates.map((template) => (
                <option key={template.id} value={template.id}>
                  {template.filename}
                </option>
              ))}
            </select>
          </label>
          <label>
            {t("tfe.imports.filterStatus")}
            <select
              value={statusFilter}
              onChange={(event) =>
                setStatusFilter(event.target.value as ImportStatus | "")
              }
            >
              <option value="">{t("tfe.imports.allStatuses")}</option>
              {FILTER_STATUSES.map((status) => (
                <option key={status} value={status}>
                  {t(importStatusKey(status))}
                </option>
              ))}
            </select>
          </label>
        </div>

        {batchesQuery.isError ? (
          <ProblemAlert
            error={batchesQuery.error as Error}
            message={t("tfe.imports.loadFailed")}
          />
        ) : batchesQuery.isPending ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : batches.length === 0 ? (
          <p className="panel-note-copy">{t("tfe.imports.empty")}</p>
        ) : (
          <ResourceTable
            responsive
            headers={[
              t("tfe.imports.templateColumn"),
              t("tfe.imports.statusColumn"),
              t("tfe.imports.rowsColumn"),
              t("tfe.imports.uploadedColumn"),
              t("tfe.imports.actionsColumn"),
            ]}
          >
            {batches.map((batch) => {
              const actions = [
                {
                  key: "review",
                  node: (
                    <button
                      className="button button-small button-secondary"
                      type="button"
                      onClick={() => openBatch(batch.id)}
                    >
                      {t("tfe.imports.review")}
                    </button>
                  ),
                },
                ...(batch.status === "VALIDATED"
                  ? [
                      {
                        key: "apply",
                        node: (
                          <button
                            className="button button-small"
                            type="button"
                            onClick={() => requestAction("apply", batch)}
                          >
                            {t("tfe.imports.apply")}
                          </button>
                        ),
                      },
                      {
                        key: "discard",
                        node: (
                          <button
                            className="button button-small button-danger"
                            type="button"
                            onClick={() => requestAction("discard", batch)}
                          >
                            {t("tfe.imports.discard")}
                          </button>
                        ),
                      },
                    ]
                  : []),
                {
                  key: "report",
                  node: (
                    <button
                      className="button button-small button-secondary"
                      type="button"
                      onClick={() => void downloadReport(batch)}
                    >
                      {t("tfe.imports.report")}
                    </button>
                  ),
                },
              ];
              return (
                <tr key={batch.id}>
                  <td data-label={t("tfe.imports.templateColumn")}>
                    <strong>{templateLabel(batch.template_id)}</strong>
                    <span className="cell-subtitle">{batch.file_name}</span>
                    <span
                      className="cell-subtitle import-checksum"
                      title={batch.checksum}
                    >
                      {t("tfe.imports.checksum", {
                        checksum: batch.checksum.slice(0, 12),
                      })}
                    </span>
                  </td>
                  <td data-label={t("tfe.imports.statusColumn")}>
                    <StatusBadge
                      status={batch.status}
                      label={t(importStatusKey(batch.status))}
                      tone={importTone(batch.status)}
                    />
                    {batch.error_code ? (
                      <span className="cell-subtitle">{batch.error_code}</span>
                    ) : null}
                  </td>
                  <td data-label={t("tfe.imports.rowsColumn")}>
                    <strong>
                      {t("tfe.imports.rowSummary", {
                        rows: batch.row_count,
                      })}
                    </strong>
                    <span className="cell-subtitle">
                      {t("tfe.imports.validInvalid", {
                        valid: batch.valid_count,
                        invalid: batch.invalid_count,
                      })}
                    </span>
                    {batch.applied_count > 0 ? (
                      <span className="cell-subtitle">
                        {t("tfe.imports.appliedCount", {
                          count: batch.applied_count,
                        })}
                      </span>
                    ) : null}
                  </td>
                  <td data-label={t("tfe.imports.uploadedColumn")}>
                    {formatSchoolDateTime(batch.created_at, locale)}
                    {batch.applied_at ? (
                      <span className="cell-subtitle">
                        {t("tfe.imports.appliedAt")}{" "}
                        {formatSchoolDateTime(batch.applied_at, locale)}
                      </span>
                    ) : null}
                  </td>
                  <td className="row-actions-cell">
                    <RowActions
                      label={t("tfe.imports.actionsColumn")}
                      actions={actions}
                      inlineFrom={{ 2: 1100, 3: 1200, 4: 1400 }}
                    />
                  </td>
                </tr>
              );
            })}
          </ResourceTable>
        )}
        <ActionFeedback error={batchError?.error ?? null} errorMessage={batchError?.message} />
      </section>

      {selectedBatchId ? (
        <Drawer
          titleId="registrar-import-batch-title"
          kicker={t("tfe.imports.batchKicker")}
          title={detail?.file_name ?? t("tfe.imports.batchTitle")}
          onClose={closeBatch}
          wide
          footer={
            detail ? (
              <div className="form-actions">
                <button
                  className="button button-secondary"
                  type="button"
                  onClick={closeBatch}
                >
                  {t("tfe.imports.close")}
                </button>
                <button
                  className="button button-secondary"
                  type="button"
                  onClick={() => void downloadReport(detail)}
                >
                  {t("tfe.imports.report")}
                </button>
                {detail.status === "VALIDATED" ? (
                  <>
                    <button
                      className="button button-danger"
                      type="button"
                      onClick={() => requestAction("discard", detail)}
                      disabled={busy}
                    >
                      {t("tfe.imports.discard")}
                    </button>
                    <button
                      className="button"
                      type="button"
                      onClick={() => requestAction("apply", detail)}
                      disabled={busy}
                    >
                      {t("tfe.imports.apply")}
                    </button>
                  </>
                ) : null}
              </div>
            ) : undefined
          }
        >
          {detailQuery.isError ? (
            <ProblemAlert
              error={detailQuery.error as Error}
              message={t("tfe.imports.batchLoadFailed")}
            />
          ) : detailQuery.isPending || !detail ? (
            <p className="loading-line" role="status">
              {t("common.loading")}
            </p>
          ) : (
            <>
              <dl className="thesis-facts">
                <div>
                  <dt>{t("tfe.imports.template")}</dt>
                  <dd>{templateLabel(detail.template_id)}</dd>
                </div>
                <div>
                  <dt>{t("tfe.imports.statusColumn")}</dt>
                  <dd>
                    <StatusBadge
                      status={detail.status}
                      label={t(importStatusKey(detail.status))}
                      tone={importTone(detail.status)}
                    />
                  </dd>
                </div>
                <div>
                  <dt>{t("tfe.imports.rowsColumn")}</dt>
                  <dd>
                    {t("tfe.imports.rowSummary", {
                      rows: detail.row_count,
                    })}{" "}
                    ·{" "}
                    {t("tfe.imports.validInvalid", {
                      valid: detail.valid_count,
                      invalid: detail.invalid_count,
                    })}
                    {detail.applied_count > 0
                      ? ` · ${t("tfe.imports.appliedCount", {
                          count: detail.applied_count,
                        })}`
                      : ""}
                  </dd>
                </div>
                <div>
                  <dt>{t("tfe.imports.uploadedAt")}</dt>
                  <dd>{formatSchoolDateTime(detail.created_at, locale)}</dd>
                </div>
                {detail.applied_at ? (
                  <div>
                    <dt>{t("tfe.imports.appliedAt")}</dt>
                    <dd>{formatSchoolDateTime(detail.applied_at, locale)}</dd>
                  </div>
                ) : null}
                <div>
                  <dt>{t("tfe.imports.checksumLabel")}</dt>
                  <dd className="import-checksum">{detail.checksum}</dd>
                </div>
                {detail.error_code ? (
                  <div>
                    <dt>{t("tfe.imports.batchError")}</dt>
                    <dd>
                      <code>{detail.error_code}</code>
                      {detail.error_message ? <span className="readonly-text">{` · ${detail.error_message}`}</span> : ""}
                    </dd>
                  </div>
                ) : null}
              </dl>

              <ActionFeedback
                error={batchError?.error ?? null}
                errorMessage={batchError?.message}
              />

              <h3>{t("tfe.imports.dryRunTitle")}</h3>
              {detail.rows.length === 0 ? (
                <p className="panel-note-copy">
                  {t("tfe.imports.dryRunEmpty")}
                </p>
              ) : (
                <ul className="import-row-list">
                  {detail.rows.map((row) => (
                    <li key={row.id} className="import-row">
                      <div className="import-row-head">
                        <strong>
                          {t("tfe.imports.rowNumber", {
                            number: row.row_number,
                          })}
                        </strong>
                        <StatusBadge
                          status={row.status}
                          label={t(rowStatusKey(row.status))}
                          tone={rowTone(row.status)}
                        />
                      </div>
                      <span className="cell-subtitle">
                        {row.external_reference ?? "—"}
                      </span>
                      {row.error_code ? (
                        <span className="cell-subtitle import-row-error readonly-text">
                          <code>{row.error_code}</code>
                          {row.error_field ? ` · ${row.error_field}` : ""}
                          {row.error_message ? <span className="readonly-text">{` · ${row.error_message}`}</span> : ""}
                        </span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}
        </Drawer>
      ) : null}

      {confirmAction ? (
        <ConfirmDialog
          title={
            confirmAction.kind === "apply"
              ? t("tfe.imports.applyTitle")
              : t("tfe.imports.discardTitle")
          }
          description={
            confirmAction.kind === "apply"
              ? t("tfe.imports.applyDescription", {
                  valid: confirmAction.batch.valid_count,
                  invalid: confirmAction.batch.invalid_count,
                })
              : t("tfe.imports.discardDescription")
          }
          confirmLabel={
            confirmAction.kind === "apply"
              ? t("tfe.imports.applyConfirm")
              : t("tfe.imports.discardConfirm")
          }
          tone={confirmAction.kind === "discard" ? "danger" : "primary"}
          busy={busy}
          onCancel={() => setConfirmAction(null)}
          onConfirm={confirmBatchAction}
        />
      ) : null}
    </div>
  );
}
