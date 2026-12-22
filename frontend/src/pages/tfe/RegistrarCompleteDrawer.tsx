import { type FormEvent, useState } from "react";

import type { components } from "../../api/schema";
import { Drawer } from "../../components/Drawer";
import { FieldLabel } from "../../components/FieldRequirement";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import { completeRegistrarTask } from "../../features/tfe/api";
import { useI18n } from "../../i18n";
import { REGISTRAR_REASON_KEYS } from "../../i18n/labels";

type RegistrarTask = components["schemas"]["RegistrarTaskRead"];
type RegistrarOutcome = components["schemas"]["RegistrarOutcome"];
type RegistrarRejectionReason = components["schemas"]["RegistrarRejectionReason"];
type AcademicYear = components["schemas"]["AcademicYearRead"];

const REJECTION_REASONS: RegistrarRejectionReason[] = [
  "STUDENT_NOT_ELIGIBLE",
  "THESIS_DATA_MISMATCH",
  "ACADEMIC_YEAR_INVALID",
  "OTHER",
];

export function RegistrarCompleteDrawer({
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
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("tfe.registrar.completeFailed")),
      );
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
        <FieldLabel label={t("tfe.registrar.outcome")} requirement="required" />
        <select
          aria-required="true"
          value={outcome}
          onChange={(event) => setOutcome(event.target.value as RegistrarOutcome)}
        >
          <option value="CONFIRMED">{t("tfe.registrar.confirmed")}</option>
          <option value="REJECTED">{t("tfe.registrar.rejected")}</option>
        </select>
      </label>
      <label>
        <FieldLabel label={t("tfe.registrar.academicYear")} requirement="required" />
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
        <FieldLabel label={t("tfe.registrar.externalReference")} requirement="required" />
        <input
          value={externalReference}
          onChange={(event) => setExternalReference(event.target.value)}
          required
        />
      </label>
      {outcome === "REJECTED" ? (
        <label>
          <FieldLabel label={t("tfe.registrar.rejectionReason")} requirement="required" />
          <select
            aria-required="true"
            value={rejectionReason}
            onChange={(event) =>
              setRejectionReason(event.target.value as RegistrarRejectionReason)
            }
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
        <FieldLabel
          label={t("tfe.registrar.notes")}
          requirement={outcome === "REJECTED" ? "required" : "optional"}
        />
        <textarea
          value={notes}
          onChange={(event) => setNotes(event.target.value)}
          required={outcome === "REJECTED"}
          aria-required={outcome === "REJECTED" ? true : undefined}
          aria-describedby="registrar-notes-help"
        />
        <span className="field-help" id="registrar-notes-help">
          {t("tfe.registrar.notesHelp")}
        </span>
      </label>
    </Drawer>
  );
}
