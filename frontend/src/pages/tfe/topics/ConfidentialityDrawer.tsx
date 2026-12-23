import { type FormEvent, useState } from "react";

import { Drawer } from "../../../components/Drawer";
import { FieldLabel } from "../../../components/FieldRequirement";
import { TextAreaField } from "../../../components/TextAreaField";
import { CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS, PAGE_MAX_CHARS } from "../../../forms/textLimits";
import { ProblemAlert } from "../../../components/ProblemAlert";
import { LocalizedError } from "../../../errors";
import { createConfidentialityRequest } from "../../../features/tfe/api";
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
  const [justificationError, setJustificationError] = useState<string | null>(null);

  function validateJustification(value: string): string | null {
    return value.trim().length < CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS
      ? t("form.minCharacters", { min: CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS })
      : null;
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const validation = validateJustification(justification);
    setJustificationError(validation);
    if (validation) return;
    setBusy(true);
    setError(null);
    try {
      await createConfidentialityRequest(topic.id, {
        reason,
        justification: justification.trim(),
      });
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
        <FieldLabel label={t("tfe.confidentiality.reason")} requirement="required" />
        <select
          aria-required="true"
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
      <TextAreaField
        id="confidentiality-justification"
        label={t("tfe.confidentiality.justification")}
        requirement="required"
        value={justification}
        onChange={(value) => {
          setJustification(value);
          if (justificationError) setJustificationError(validateJustification(value));
        }}
        onBlur={(value) => setJustificationError(validateJustification(value))}
        maxLength={PAGE_MAX_CHARS}
        minLength={CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS}
        rows={8}
        help={`${t("tfe.confidentiality.help")} ${t("form.minCharacters", { min: CONFIDENTIALITY_JUSTIFICATION_MIN_CHARS })}`}
        error={justificationError}
        errorId="confidentiality-justification-error"
      />
    </Drawer>
  );
}
