import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useRef, useState } from "react";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { ProblemAlert } from "../../components/ProblemAlert";
import { useDialogFocus } from "../../components/useDialogFocus";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { ResourceTable } from "../foundation/shared";

type Confidentiality = components["schemas"]["ConfidentialityRead"];

function ConfidentialityDecisionDrawer({
  request,
  onClose,
  onSaved,
}: {
  request: Confidentiality;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const { t, locale } = useI18n();
  const containerRef = useRef<HTMLElement>(null);
  useDialogFocus({ active: true, containerRef, onClose });
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  async function decide(decision: "APPROVED" | "REJECTED") {
    setBusy(true);
    setError(null);
    try {
      await unwrap(
        await api.POST("/api/v1/confidentiality-requests/{request_id}/decide", {
          params: { path: { request_id: request.id } },
          body: { decision, note: note.trim() || null, version: request.version },
        }),
      );
      await onSaved();
      onClose();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.confidentiality.decideFailed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="drawer-layer">
      <div className="drawer-scrim" aria-hidden="true" onClick={onClose} />
      <section
        ref={containerRef}
        className="drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="decision-title"
      >
        <header className="drawer-head">
          <div>
            <h2 id="decision-title">{t("tfe.confidentiality.reviewTitle")}</h2>
            <p>{request.topic_title}</p>
          </div>
          <button className="drawer-close" type="button" onClick={onClose} aria-label={t("common.close")}>
            ×
          </button>
        </header>
        <div className="drawer-body form-stack">
          {error ? (
            <ProblemAlert error={error} message={t("tfe.confidentiality.decideFailed")} />
          ) : null}
          <dl className="facts">
            <div>
              <dt>{t("tfe.confidentiality.owner")}</dt>
              <dd>{request.owner_name}</dd>
            </div>
            <div>
              <dt>{t("tfe.confidentiality.reason")}</dt>
              <dd>{t(`tfe.confidentiality.reason.${request.reason}` as never)}</dd>
            </div>
            <div>
              <dt>{t("tfe.confidentiality.requested")}</dt>
              <dd>{formatSchoolDateTime(request.created_at, locale)}</dd>
            </div>
          </dl>
          <p className="plain-list">{request.justification}</p>
          <label>
            <span>{t("tfe.confidentiality.note")}</span>
            <textarea value={note} onChange={(event) => setNote(event.target.value)} />
          </label>
        </div>
        <footer className="drawer-foot">
          <button className="button button-secondary" type="button" onClick={onClose}>
            {t("common.cancel")}
          </button>
          <button
            className="button button-secondary"
            type="button"
            disabled={busy}
            onClick={() => void decide("REJECTED")}
          >
            {t("tfe.confidentiality.reject")}
          </button>
          <button
            className="button"
            type="button"
            disabled={busy}
            onClick={() => void decide("APPROVED")}
          >
            {busy ? t("common.working") : t("tfe.confidentiality.approve")}
          </button>
        </footer>
      </section>
    </div>
  );
}

export function ConfidentialityPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState<Confidentiality | null>(null);

  const queueQuery = useQuery({
    queryKey: ["tfe", "confidentiality", "pending"],
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/confidentiality-requests", {
          params: { query: { status: "PENDING", limit: 100, offset: 0 } },
        }),
      ),
  });
  const requests = queueQuery.data?.items ?? [];

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["tfe"] });
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.confidentiality.kicker")}</p>
            <h2>{t("tfe.confidentiality.queueTitle")}</h2>
            <p className="panel-note-copy">{t("tfe.confidentiality.queueLede")}</p>
          </div>
        </div>
        {queueQuery.isError ? <ProblemAlert error={queueQuery.error} /> : null}
        {queueQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}
        {!queueQuery.isPending && requests.length === 0 ? (
          <p className="empty-state">{t("tfe.confidentiality.empty")}</p>
        ) : null}
        {requests.length > 0 ? (
          <ResourceTable
                responsive
            headers={[
              t("tfe.confidentiality.topic"),
              t("tfe.confidentiality.owner"),
              t("tfe.confidentiality.reason"),
              t("tfe.confidentiality.requested"),
              t("common.actions"),
            ]}
          >
            {requests.map((request) => (
              <tr key={request.id}>
                <td data-label={t("tfe.confidentiality.topic")}>
                  <strong>{request.topic_title}</strong>
                </td>
                <td data-label={t("tfe.confidentiality.owner")}>{request.owner_name}</td>
                <td data-label={t("tfe.confidentiality.reason")}>
                  {t(`tfe.confidentiality.reason.${request.reason}` as never)}
                </td>
                <td data-label={t("tfe.confidentiality.requested")}>
                  {formatSchoolDateTime(request.created_at, locale)}
                </td>
                <td className="row-actions-cell" data-label={t("common.actions")}>
                  <button
                    className="button button-small button-secondary"
                    type="button"
                    onClick={() => setSelected(request)}
                  >
                    {t("tfe.confidentiality.review")}
                  </button>
                </td>
              </tr>
            ))}
          </ResourceTable>
        ) : null}
      </section>
      {selected ? (
        <ConfidentialityDecisionDrawer
          request={selected}
          onClose={() => setSelected(null)}
          onSaved={refresh}
        />
      ) : null}
    </div>
  );
}
