import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useRef, useState } from "react";

import { ProblemAlert } from "../../components/ProblemAlert";
import { FieldLabel } from "../../components/FieldRequirement";
import { FileDownloadButton } from "../../components/FileDownloadButton";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import {
  downloadSubmissionFile,
  getAttemptSubmission,
  listSubmissionVersions,
  type SubmissionFileRead,
  type SubmissionVersionRead,
  uploadSubmission,
} from "../../features/submissions/api";

export type SubmissionAttemptContext = {
  id: string;
  status: string;
  call_code?: string;
  call_name?: string;
};

function newIdempotencyKey(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `submission-${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function VersionFiles({
  version,
}: {
  version: SubmissionVersionRead;
}) {
  const { t } = useI18n();
  return (
    <ul className="submission-file-list submission-file-list-stacked">
      {(version.files ?? []).map((file: SubmissionFileRead) => {
        const filename = file.display_filename || file.original_filename;
        return (
          <li key={file.id}>
            <span className="submission-file-meta submission-file-meta-stacked">
              <strong>{t(`p35.common.kind.${file.file_kind}`)}</strong>
              <span>
                {filename} · {formatBytes(file.size_bytes)}
              </span>
            </span>
            <FileDownloadButton
              label={t("p35.common.download")}
              ariaLabel={t("p35.submission.downloadFile", {
                filename,
              })}
              onDownload={() =>
                downloadSubmissionFile(version.id, file.file_kind, filename)
              }
            />
          </li>
        );
      })}
    </ul>
  );
}

export function SubmissionPanel({
  attempt,
  deadline,
  enabled = true,
  readOnly = false,
}: {
  attempt: SubmissionAttemptContext;
  deadline?: string | null;
  enabled?: boolean;
  readOnly?: boolean;
}) {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [manuscript, setManuscript] = useState<File | null>(null);
  const [auxiliary, setAuxiliary] = useState<File | null>(null);
  const [formKey, setFormKey] = useState(0);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const idempotencyKey = useRef(newIdempotencyKey());

  const submissionQuery = useQuery({
    queryKey: ["submissions", "attempt", attempt.id],
    queryFn: () => getAttemptSubmission(attempt.id),
    enabled,
  });
  const submission = submissionQuery.data ?? null;
  const versionsQuery = useQuery({
    queryKey: ["submissions", "versions", submission?.id],
    queryFn: () => listSubmissionVersions(submission!.id),
    enabled: Boolean(submission),
  });
  const versions = versionsQuery.data?.items ?? [];

  const uploadMutation = useMutation({
    mutationFn: () =>
      uploadSubmission(attempt.id, {
        manuscript: manuscript!,
        auxiliary,
        expectedActiveVersionId: submission?.active_version?.id ?? null,
        idempotencyKey: idempotencyKey.current,
      }),
    onSuccess: async (result) => {
      setError(null);
      setNotice(
        result.replayed
          ? t("p35.submission.replayed")
          : submission?.active_version
            ? t("p35.submission.replaced")
            : t("p35.submission.uploaded"),
      );
      setManuscript(null);
      setAuxiliary(null);
      setFormKey((value) => value + 1);
      idempotencyKey.current = newIdempotencyKey();
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["submissions", "attempt", attempt.id] }),
        queryClient.invalidateQueries({ queryKey: ["submissions", "versions"] }),
        queryClient.invalidateQueries({ queryKey: ["tfe"] }),
        queryClient.invalidateQueries({ queryKey: ["my-defence"] }),
      ]);
    },
    onError: (caught: unknown) => {
      setNotice(null);
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("p35.submission.uploadFailed")),
      );
    },
    onSettled: () => setUploading(false),
  });

  if (!enabled) return null;

  const attemptActive = attempt.status === "ENROLLED" || attempt.status === "UNDER_REVIEW";
  const beforeDeadline = deadline ? new Date(deadline).getTime() > Date.now() : true;
  const locked = submission?.status === "LOCKED";
  const submissionReady = !submissionQuery.isPending && !submissionQuery.isError;
  const canUpload =
    !readOnly && submissionReady && attemptActive && beforeDeadline && !locked;
  const uploadBlockedReason = locked
    ? t("p35.submission.lockedReason")
    : !beforeDeadline
      ? t("p35.submission.deadlineReason")
      : !attemptActive
        ? t("p35.submission.notAvailableReason")
        : null;
  const isReplacement = Boolean(submission?.active_version);

  function submitUpload(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNotice(null);
    setError(null);
    if (!manuscript) {
      setError(new LocalizedError(t("p35.submission.manuscriptRequired")));
      return;
    }
    setUploading(true);
    uploadMutation.mutate();
  }

  const submissionStatusKey =
    submission?.status === "LOCKED"
      ? "p35.submission.status.LOCKED"
      : attemptActive && beforeDeadline
        ? "p35.submission.status.OPEN"
        : "p35.submission.status.UNAVAILABLE";
  const historyRendered = Boolean(submission) && versionsQuery.isSuccess;

  return (
    <section className="panel submission-panel" aria-labelledby="submission-panel-title">
      <div className="panel-heading">
        <div>
          <p className="panel-kicker">{t("p35.submission.kicker")}</p>
          <h2 id="submission-panel-title">{t("p35.submission.title")}</h2>
          <p className="panel-note-copy">
            {readOnly
              ? t("p35.submission.readOnlyDescription")
              : t("p35.submission.description")}
          </p>
          {readOnly ? (
            <p className="panel-note-copy">{t("p35.submission.readOnlyNote")}</p>
          ) : null}
        </div>
      </div>

      {submissionQuery.isError ? (
        <ProblemAlert
          error={submissionQuery.error as Error}
          message={t("p35.submission.loadFailed")}
        />
      ) : null}
      {notice ? (
        <p className="form-success" role="status">
          {notice}
        </p>
      ) : null}
      {error ? (
        <ProblemAlert
          error={error}
          message={
            error instanceof LocalizedError
              ? undefined
              : t("p35.submission.uploadFailed")
          }
        />
      ) : null}

      {submissionQuery.isPending ? (
        <p className="loading-line" role="status">
          {t("common.loading")}
        </p>
      ) : null}

      <dl className="facts facts-tight submission-facts">
        {!readOnly || deadline ? (
          <div>
            <dt>{t("p35.submission.deadline")}</dt>
            <dd>
              {deadline
                ? formatSchoolDateTime(deadline, locale)
                : t("p35.submission.noDeadline")}
              {" · "}
              {t(submissionStatusKey)}
            </dd>
          </div>
        ) : (
          <div>
            <dt>{t("p35.submission.statusLabel")}</dt>
            <dd>{t(submissionStatusKey)}</dd>
          </div>
        )}
        {attempt.call_code ? (
          <div>
            <dt>{t("p35.submission.callLabel", { call: attempt.call_code })}</dt>
            <dd>{attempt.call_name ?? attempt.call_code}</dd>
          </div>
        ) : null}
      </dl>

      {!submissionQuery.isPending && !historyRendered ? (
        submission?.active_version ? (
          <p className="panel-note-copy">
            {t("p35.submission.activeVersion", {
              version: submission.active_version.version_number,
            })}
          </p>
        ) : (
          <p className="panel-note-copy">{t("p35.submission.noActiveVersion")}</p>
        )
      ) : null}

      {readOnly ? null : canUpload ? (
        <form
          className="form-stack submission-upload-form"
          key={formKey}
          onSubmit={submitUpload}
        >
          <div>
            <p className="panel-kicker">{t("p35.submission.uploadKicker")}</p>
            <h3>{t("p35.submission.uploadTitle")}</h3>
            <p className="panel-note-copy">
              {isReplacement
                ? t("p35.submission.replacementDescription")
                : t("p35.submission.uploadDescription")}
            </p>
          </div>
          <label>
            <FieldLabel
              label={t("p35.submission.manuscript")}
              requirement="required"
            />
            <input
              type="file"
              accept=".pdf,application/pdf"
              aria-required="true"
              onChange={(event) => {
                setManuscript(event.target.files?.[0] ?? null);
                idempotencyKey.current = newIdempotencyKey();
              }}
            />
            <span className="field-help">{t("p35.submission.manuscriptHelp")}</span>
          </label>
          <label>
            <FieldLabel
              label={t("p35.submission.auxiliary")}
              requirement="optional"
            />
            <input
              type="file"
              accept=".zip,.tar.gz,.tgz,application/zip,application/gzip"
              onChange={(event) => {
                setAuxiliary(event.target.files?.[0] ?? null);
                idempotencyKey.current = newIdempotencyKey();
              }}
            />
            <span className="field-help">{t("p35.submission.auxiliaryHelp")}</span>
          </label>
          <div className="form-actions">
            <button className="button" type="submit" disabled={uploading}>
              {uploading
                ? t("p35.submission.uploading")
                : isReplacement
                  ? t("p35.submission.replace")
                  : t("p35.submission.upload")}
            </button>
          </div>
        </form>
      ) : uploadBlockedReason ? (
        <p className="panel-note-copy">{uploadBlockedReason}</p>
      ) : null}

      <div className="submission-history">
        <p className="panel-kicker">{t("p35.submission.historyTitle")}</p>
        {versionsQuery.isPending && submission ? (
          <p className="loading-line">{t("common.loading")}</p>
        ) : null}
        {versionsQuery.isSuccess && versions.length === 0 ? (
          <p className="panel-note-copy">{t("p35.submission.noVersions")}</p>
        ) : null}
        {versions.length > 0 ? (
          <div className="table-wrap table-wrap-responsive">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">{t("p35.common.version")}</th>
                  <th scope="col">{t("p35.common.status")}</th>
                  <th scope="col">{t("p35.submission.uploadedAt")}</th>
                  <th scope="col">{t("p35.submission.filesInVersion")}</th>
                </tr>
              </thead>
              <tbody>
                {versions.map((version) => (
                  <tr key={version.id}>
                    <td data-label={t("p35.common.version")}>
                      <strong>v{version.version_number}</strong>
                    </td>
                    <td data-label={t("p35.common.status")}>
                      <span
                        className={`status-badge ${
                          version.status === "ACTIVE"
                            ? "status-badge-ok"
                            : "status-badge-neutral"
                        }`}
                      >
                        {t(`p35.submission.versionStatus.${version.status}`)}
                      </span>
                      {version.approved_at ? (
                        <span className="cell-subtitle">
                          {t("p35.submission.approvedAt")}:{" "}
                          {formatSchoolDateTime(version.approved_at, locale)}
                        </span>
                      ) : null}
                      {version.superseded_at ? (
                        <span className="cell-subtitle">
                          {t("p35.submission.supersededAt")}:{" "}
                          {formatSchoolDateTime(version.superseded_at, locale)}
                        </span>
                      ) : null}
                    </td>
                    <td data-label={t("p35.submission.uploadedAt")}>
                      {formatSchoolDateTime(version.created_at, locale)}
                    </td>
                    <td
                      className="submission-history-files-cell"
                      data-label={t("p35.submission.filesInVersion")}
                    >
                      <VersionFiles version={version} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : null}
      </div>
    </section>
  );
}
