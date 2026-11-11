import { type FormEvent, useState } from "react";

import { api } from "../../../api/client";
import { unwrap } from "../../../api/request";
import { Drawer } from "../../../components/Drawer";
import { ProblemAlert } from "../../../components/ProblemAlert";
import { LocalizedError } from "../../../errors";
import { useI18n } from "../../../i18n";
import { CONFIDENTIALITY_REASON_KEYS } from "../../../i18n/labels";
import type { ConfidentialityReason, Topic } from "./topicTypes";

const REASONS: ConfidentialityReason[] = [
  "NON_ANONYMIZABLE_PERSONAL_DATA",
  "CONFIDENTIAL_INDUSTRY_CONTRACT",
  "INVENTION_OR_PATENT",
];

export function ConfidentialityDrawer({
  topic,
  onClose,
  onSaved,
}: {
  topic: Topic;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const { t } = useI18n();
  const [reason, setReason] = useState<ConfidentialityReason>(
    "CONFIDENTIAL_INDUSTRY_CONTRACT",
  );
  const [justification, setJustification] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await unwrap(
        await api.POST(
          "/api/v1/topics/{topic_id}/confidentiality-requests",
          {
            params: { path: { topic_id: topic.id } },
            body: { reason, justification: justification.trim() },
          },
        ),
      );
      await onSaved();
      onClose();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("tfe.confidentiality.failed")),
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <Drawer
      titleId="confidentiality-title"
      title={t("tfe.confidentiality.title")}
      description={topic.title}
      onClose={onClose}
      onSubmit={(event) => void submit(event)}
      footer={
        <>
          <button
            className="button button-secondary"
            type="button"
            onClick={onClose}
          >
            {t("common.cancel")}
          </button>
          <button className="button" type="submit" disabled={busy}>
            {busy ? t("common.sending") : t("tfe.confidentiality.submit")}
          </button>
        </>
      }
    >
      {error ? (
        <ProblemAlert
          error={error}
          message={t("tfe.confidentiality.failed")}
        />
      ) : null}
      <label>
        <span>{t("tfe.confidentiality.reason")}</span>
        <select
          value={reason}
          onChange={(event) =>
            setReason(event.target.value as ConfidentialityReason)
          }
        >
          {REASONS.map((value) => (
            <option key={value} value={value}>
              {t(CONFIDENTIALITY_REASON_KEYS[value])}
            </option>
          ))}
        </select>
      </label>
      <label>
        <span>{t("tfe.confidentiality.justification")}</span>
        <textarea
          value={justification}
          onChange={(event) => setJustification(event.target.value)}
          minLength={10}
          required
        />
      </label>
      <p className="field-help">{t("tfe.confidentiality.help")}</p>
    </Drawer>
  );
}
