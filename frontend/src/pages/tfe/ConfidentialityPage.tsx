import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import type { components } from "../../api/schema";
import { Drawer } from "../../components/Drawer";
import { TextAreaField } from "../../components/TextAreaField";
import { PARAGRAPH_MAX_CHARS } from "../../forms/textLimits";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import { decideConfidentialityRequest } from "../../features/tfe/api";
import { useI18n } from "../../i18n";
import { CONFIDENTIALITY_REASON_KEYS } from "../../i18n/labels";
import { useConfidentialityRequests } from "../../features/tfe/queries";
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
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  async function decide(decision: "APPROVED" | "REJECTED") {
    setBusy(true);
    setError(null);
    try {
      await decideConfidentialityRequest(request.id, {
        decision,
        note: note.trim() || null,
        version: request.version,
      });
      await onSaved();
      onClose();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.confidentiality.decideFailed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <Drawer
      titleId="decision-title"
      title={t("tfe.confidentiality.reviewTitle")}
      description={request.topic_title}
      onClose={onClose}
      footer={
        <>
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
        </>
      }
    >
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
          <dd>{t(CONFIDENTIALITY_REASON_KEYS[request.reason])}</dd>
        </div>
        <div>
          <dt>{t("tfe.confidentiality.requested")}</dt>
          <dd>{formatSchoolDateTime(request.created_at, locale)}</dd>
        </div>
      </dl>
      <p className="plain-list readonly-text">{request.justification}</p>
      <TextAreaField
        id="confidentiality-decision-note"
        label={t("tfe.confidentiality.note")}
        requirement="optional"
        value={note}
        onChange={setNote}
        maxLength={PARAGRAPH_MAX_CHARS}
        rows={4}
      />
    </Drawer>
  );
}

export function ConfidentialityPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [selected, setSelected] = useState<Confidentiality | null>(null);

  const queueQuery = useConfidentialityRequests("PENDING");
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
                <td data-label={t("tfe.confidentiality.owner")}>
                  <span title={request.owner_name}>
                    {request.owner_short_name}
                  </span>
                </td>
                <td data-label={t("tfe.confidentiality.reason")}>
                  {t(CONFIDENTIALITY_REASON_KEYS[request.reason])}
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
