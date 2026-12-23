import { useMutation, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useState } from "react";

import type { components } from "../../api/schema";
import { ActionFeedback } from "../../components/ActionFeedback";
import { FieldLabel } from "../../components/FieldRequirement";
import { TextAreaField } from "../../components/TextAreaField";
import { PARAGRAPH_MAX_CHARS, REFERENCE_MAX_CHARS } from "../../forms/textLimits";
import { ProblemAlert } from "../../components/ProblemAlert";
import { useAcademicYears } from "../../features/tfe/queries";
import {
  cancelRegistrarAttempt,
  confirmRegistrarEnrolment,
  recordRegistrarEligibility,
  uninscribeThesis,
} from "../../features/registrar/actions";
import { useRegistrarActions } from "../../features/registrar/queries";
import { useI18n } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { RegistrarCompleteDrawer } from "./RegistrarCompleteDrawer";

type RegistrarTask = components["schemas"]["RegistrarTaskRead"];
type EligibilityResult = components["schemas"]["EligibilityResult"];
type EnrolmentSource = components["schemas"]["ThesisAttemptEnrolmentSource"];

const REASON_CODES = [
  "NOT_ENROLLED",
  "ACADEMIC_STATE",
  "MISSING_REQUIREMENTS",
  "OTHER",
] as const;

const ACTIVE_ATTEMPT_STATUSES = new Set([
  "ENROLLED",
  "UNDER_REVIEW",
  "APPROVED_FOR_DEFENCE",
  "DEFENDED",
]);

function today(): string {
  return new Date().toISOString().slice(0, 10);
}

function sourceForCall(kind: string | undefined): EnrolmentSource {
  return kind === "ADDITIONAL" ? "ADDITIONAL" : "ORDINARY";
}

export function RegistrarActionsPanel({
  thesisId,
  enabled,
}: {
  thesisId: string;
  enabled: boolean;
}) {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const actionsQuery = useRegistrarActions(thesisId, enabled);
  const yearsQuery = useAcademicYears({ enabled });
  const context = actionsQuery.data;
  const [termId, setTermId] = useState("");
  const [callId, setCallId] = useState("");
  const [source, setSource] = useState<EnrolmentSource>("ORDINARY");
  const [result, setResult] = useState<EligibilityResult>("ELIGIBLE");
  const [reasonCode, setReasonCode] = useState<string>("NOT_ENROLLED");
  const [reasonText, setReasonText] = useState("");
  const [eligibilityReference, setEligibilityReference] = useState("");
  const [decidedOn, setDecidedOn] = useState(today());
  const [eligibilityCorrectionReason, setEligibilityCorrectionReason] = useState("");
  const [enrolmentReference, setEnrolmentReference] = useState("");
  const [enrolledOn, setEnrolledOn] = useState(today());
  const [lateReason, setLateReason] = useState("");
  const [enrolmentCorrectionReason, setEnrolmentCorrectionReason] = useState("");
  const [grantEligibility, setGrantEligibility] = useState(false);
  const [uninscriptionReason, setUninscriptionReason] = useState("");
  const [cancelReason, setCancelReason] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [completingTask, setCompletingTask] = useState<RegistrarTask | null>(null);

  const effectiveTermId = termId || context?.terms[0]?.id || "";
  const termCalls = context?.calls.filter((call) => call.term_id === effectiveTermId) ?? [];
  const effectiveCallId = callId || termCalls[0]?.id || "";
  const selectedCall = termCalls.find((call) => call.id === effectiveCallId);
  const currentEligibility = context?.eligibility.find(
    (decision) => decision.superseded_by_id === null,
  );
  const eligibilityEffective = Boolean(
    currentEligibility &&
      currentEligibility.result === "ELIGIBLE" &&
      selectedCall &&
      new Date(currentEligibility.decided_at) <=
        new Date(selectedCall.enrolment_closes_at),
  );
  const needsEligibilityGrant =
    Boolean(selectedCall) && source !== "ADDITIONAL" && !eligibilityEffective;
  const eligibilityWindowOpen = context?.attempts.length === 0;
  const canShowEligibilityForm = Boolean(
    context &&
      eligibilityWindowOpen &&
      (currentEligibility
        ? context.can_correct_eligibility
        : context.can_record_eligibility),
  );
  const currentAttempt = context?.attempts.find(
    (attempt) => attempt.term_id === effectiveTermId && attempt.call_id === effectiveCallId,
  );
  const activeAttempt = Boolean(
    currentAttempt && ACTIVE_ATTEMPT_STATUSES.has(currentAttempt.status),
  );

  useEffect(() => {
    setSource(sourceForCall(selectedCall?.kind));
    setGrantEligibility(false);
  }, [selectedCall?.id, selectedCall?.kind]);

  async function refresh() {
    await Promise.all([
      queryClient.invalidateQueries({ queryKey: ["tfe"] }),
      queryClient.invalidateQueries({ queryKey: ["registrar"] }),
    ]);
  }

  const eligibilityMutation = useMutation({
    mutationFn: () =>
      recordRegistrarEligibility(thesisId, {
        result,
        reason_code: result === "NOT_ELIGIBLE" ? reasonCode : null,
        reason_text: result === "NOT_ELIGIBLE" ? reasonText.trim() || null : null,
        external_reference: eligibilityReference.trim(),
        decided_on: decidedOn,
        supersedes_decision_id: currentEligibility?.id ?? null,
        correction_reason: currentEligibility
          ? eligibilityCorrectionReason.trim()
          : null,
        notes: null,
      }),
    onSuccess: async () => {
      setNotice(t("tfe.registrar.actions.saved"));
      setEligibilityReference("");
      setEligibilityCorrectionReason("");
      setError(null);
      await refresh();
    },
    onError: (caught: Error) => setError(caught),
  });

  const enrolmentMutation = useMutation({
    mutationFn: () =>
      confirmRegistrarEnrolment(thesisId, {
        term_id: effectiveTermId,
        call_id: effectiveCallId,
        enrolment_source: source,
        enrolled_on: enrolledOn,
        external_reference: enrolmentReference.trim(),
        late_reason: source === "LATE_ORDINARY" ? lateReason.trim() || null : null,
        correction_reason:
          currentAttempt?.status === "CANCELLED" || grantEligibility
            ? enrolmentCorrectionReason.trim()
            : null,
        grant_eligibility: needsEligibilityGrant && grantEligibility,
        expected_attempt_id:
          currentAttempt?.status === "CANCELLED" ? currentAttempt.id : null,
        notes: null,
      }),
    onSuccess: async () => {
      setNotice(t("tfe.registrar.actions.saved"));
      setEnrolmentReference("");
      setLateReason("");
      setEnrolmentCorrectionReason("");
      setError(null);
      await refresh();
    },
    onError: (caught: Error) => setError(caught),
  });

  const cancelMutation = useMutation({
    mutationFn: () => {
      if (!currentAttempt) throw new Error(t("tfe.registrar.actions.failed"));
      return cancelRegistrarAttempt(currentAttempt.id, {
        reason: cancelReason.trim(),
        version: currentAttempt.version,
      });
    },
    onSuccess: async () => {
      setNotice(t("tfe.registrar.actions.saved"));
      setCancelReason("");
      setError(null);
      await refresh();
    },
    onError: (caught: Error) => setError(caught),
  });

  const uninscriptionMutation = useMutation({
    mutationFn: () => {
      if (!context) throw new Error(t("tfe.registrar.actions.failed"));
      return uninscribeThesis(thesisId, {
        reason: uninscriptionReason.trim(),
        version: context.thesis_version,
      });
    },
    onSuccess: async () => {
      setNotice(t("tfe.registrar.actions.saved"));
      setUninscriptionReason("");
      setError(null);
      await refresh();
    },
    onError: (caught: Error) => setError(caught),
  });

  async function submitEligibility(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNotice(null);
    setError(null);
    try {
      await eligibilityMutation.mutateAsync();
    } catch {
      // The mutation state carries the localized problem presentation.
    }
  }

  async function submitUninscription(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNotice(null);
    setError(null);
    try {
      await uninscriptionMutation.mutateAsync();
    } catch {
      // The mutation state carries the localized problem presentation.
    }
  }

  async function submitEnrolment(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNotice(null);
    setError(null);
    try {
      await enrolmentMutation.mutateAsync();
    } catch {
      // The mutation state carries the localized problem presentation.
    }
  }

  async function submitCancel(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setNotice(null);
    setError(null);
    try {
      await cancelMutation.mutateAsync();
    } catch {
      // The mutation state carries the localized problem presentation.
    }
  }

  if (!enabled) return null;
  if (actionsQuery.isPending) {
    return <p className="loading-line">{t("common.loading")}</p>;
  }
  if (actionsQuery.isError) {
    return <ProblemAlert error={actionsQuery.error} />;
  }
  if (!context) return null;

  const busy =
    eligibilityMutation.isPending ||
    enrolmentMutation.isPending ||
    uninscriptionMutation.isPending ||
    cancelMutation.isPending;

  return (
    <section className="panel registrar-actions-panel" aria-labelledby="registrar-actions-title">
      <div className="panel-heading">
        <div className="panel-heading-text">
          <p className="panel-kicker">{t("tfe.registrar.actions.kicker")}</p>
          <h2 className="panel-title" id="registrar-actions-title">
            {t("tfe.registrar.actions.title")}
          </h2>
          <p className="panel-note-copy">{t("tfe.registrar.actions.lede")}</p>
        </div>
      </div>
      {error ? (
        <ProblemAlert error={error} message={t("tfe.registrar.actions.failed")} />
      ) : null}
      {notice ? <ActionFeedback notice={notice} /> : null}

      <div className="registrar-action-grid">
        <article className="registrar-action-card">
          <h3>{t("tfe.registrar.actions.inscription")}</h3>
          {context.inscription_task ? (
            <>
              <p className="registrar-action-copy">
                {context.inscription_task.title ?? context.inscription_task.task_type}
              </p>
              <button
                className="button button-small"
                type="button"
                onClick={() => setCompletingTask(context.inscription_task)}
              >
                {t("tfe.registrar.actions.completeInscription")}
              </button>
            </>
          ) : (
            <p className="empty-state">{t("tfe.registrar.actions.noInscription")}</p>
          )}
          {context.can_uninscribe ? (
            <form
              className="registrar-action-form"
              onSubmit={(event) => void submitUninscription(event)}
            >
              <p className="registrar-action-note">
                {t("tfe.registrar.actions.uninscriptionHelp")}
              </p>
              <TextAreaField
                id="registrar-uninscription-reason"
                label={t("tfe.registrar.actions.uninscriptionReason")}
                requirement="required"
                value={uninscriptionReason}
                onChange={setUninscriptionReason}
                maxLength={PARAGRAPH_MAX_CHARS}
                rows={4}
              />
              <button
                className="button button-small button-secondary"
                type="submit"
                disabled={busy}
              >
                {uninscriptionMutation.isPending
                  ? t("common.working")
                  : t("tfe.registrar.actions.uninscribe")}
              </button>
            </form>
          ) : context.thesis_status === "INSCRIBED" ? (
            <p className="registrar-action-note">
              {t("tfe.registrar.actions.uninscriptionBlocked")}
            </p>
          ) : null}
        </article>

        <article className="registrar-action-card">
          <h3>{t("tfe.registrar.actions.eligibility")}</h3>
          <p className="registrar-action-copy">
            {currentEligibility
              ? `${t("tfe.registrar.actions.current")}: ${currentEligibility.result} · ${formatSchoolDateTime(
                  currentEligibility.decided_at,
                  locale,
                )}`
              : t("tfe.registrar.actions.noEligibility")}
          </p>
          {canShowEligibilityForm ? (
          <form className="registrar-action-form" onSubmit={(event) => void submitEligibility(event)}>
            <label>
              <FieldLabel label={t("tfe.registrar.actions.result")} requirement="required" />
              <select
                aria-required="true"
                value={result}
                onChange={(event) => setResult(event.target.value as EligibilityResult)}
              >
                <option value="ELIGIBLE">{t("tfe.registrar.actions.eligible")}</option>
                <option value="NOT_ELIGIBLE">{t("tfe.registrar.actions.notEligible")}</option>
              </select>
            </label>
            {result === "NOT_ELIGIBLE" ? (
              <>
                <label>
                  <FieldLabel label={t("tfe.registrar.actions.reasonCode")} requirement="required" />
                  <select
                    aria-required="true"
                    value={reasonCode}
                    onChange={(event) => setReasonCode(event.target.value)}
                  >
                    {REASON_CODES.map((code) => (
                      <option key={code} value={code}>
                        {code}
                      </option>
                    ))}
                  </select>
                </label>
                <TextAreaField
                  id="registrar-reason-text"
                  label={t("tfe.registrar.actions.reasonText")}
                  requirement={reasonCode === "OTHER" ? "required" : "optional"}
                  value={reasonText}
                  onChange={setReasonText}
                  maxLength={PARAGRAPH_MAX_CHARS}
                  rows={4}
                  help={t("tfe.registrar.actions.reasonTextHelp")}
                  helpId="registrar-reason-text-help"
                />
              </>
            ) : null}
            <label>
              <FieldLabel label={t("tfe.registrar.externalReference")} requirement="required" />
              <input
                value={eligibilityReference}
                maxLength={REFERENCE_MAX_CHARS}
                onChange={(event) => setEligibilityReference(event.target.value)}
                required
              />
            </label>
            <label>
              <FieldLabel label={t("tfe.registrar.actions.decidedOn")} requirement="required" />
              <input
                type="date"
                value={decidedOn}
                onChange={(event) => setDecidedOn(event.target.value)}
                required
              />
            </label>
            {currentEligibility ? (
              <TextAreaField
                id="registrar-eligibility-correction-reason"
                label={t("tfe.registrar.actions.correctionReason")}
                requirement="required"
                value={eligibilityCorrectionReason}
                onChange={setEligibilityCorrectionReason}
                maxLength={PARAGRAPH_MAX_CHARS}
                rows={4}
              />
            ) : null}
            <button className="button button-small" type="submit" disabled={busy}>
              {currentEligibility
                ? t("tfe.registrar.actions.saveCorrection")
                : t("tfe.registrar.actions.saveEligibility")}
            </button>
          </form>
          ) : (
            <p className="registrar-action-note">
              {context.attempts.length > 0
                ? t("tfe.registrar.actions.eligibilityWindowClosed")
                : t("tfe.registrar.actions.eligibilityCorrectionRestricted")}
            </p>
          )}
        </article>

        <article className="registrar-action-card">
          <h3>{t("tfe.registrar.actions.enrolment")}</h3>
          <p className="registrar-action-copy">
            {currentAttempt
              ? `${currentAttempt.status} · ${currentAttempt.enrolment_source}`
              : t("tfe.registrar.actions.noAttempts")}
          </p>
          {currentAttempt?.status === "CANCELLED" ? (
            <p className="registrar-action-note">{t("tfe.registrar.actions.expectedAttempt")}</p>
          ) : null}
          <form className="registrar-action-form" onSubmit={(event) => void submitEnrolment(event)}>
            <label>
              <FieldLabel label={t("tfe.registrar.actions.term")} requirement="required" />
              <select
                aria-required="true"
                value={effectiveTermId}
                onChange={(event) => {
                  setTermId(event.target.value);
                  setCallId("");
                }}
              >
                {context.terms.map((term) => (
                  <option key={term.id} value={term.id}>
                    {term.academic_year_code} · {term.code} — {term.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <FieldLabel label={t("tfe.registrar.actions.call")} requirement="required" />
              <select aria-required="true" value={effectiveCallId} onChange={(event) => setCallId(event.target.value)}>
                {termCalls.map((call) => (
                  <option key={call.id} value={call.id}>
                    {call.code} — {call.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <FieldLabel label={t("tfe.registrar.actions.enrolmentSource")} requirement="required" />
              <select
                aria-required="true"
                value={source}
                onChange={(event) => setSource(event.target.value as EnrolmentSource)}
              >
                {selectedCall?.kind === "ADDITIONAL" ? (
                  <option value="ADDITIONAL">{t("tfe.registrar.actions.additional")}</option>
                ) : (
                  <>
                    <option value="ORDINARY">{t("tfe.registrar.actions.ordinary")}</option>
                    <option value="LATE_ORDINARY">{t("tfe.registrar.actions.lateOrdinary")}</option>
                  </>
                )}
              </select>
            </label>
            <label>
              <FieldLabel label={t("tfe.registrar.actions.enrolledOn")} requirement="required" />
              <input
                type="date"
                value={enrolledOn}
                onChange={(event) => setEnrolledOn(event.target.value)}
                required
              />
            </label>
            <label>
              <FieldLabel label={t("tfe.registrar.externalReference")} requirement="required" />
              <input
                value={enrolmentReference}
                maxLength={REFERENCE_MAX_CHARS}
                onChange={(event) => setEnrolmentReference(event.target.value)}
                required
              />
            </label>
            {source === "LATE_ORDINARY" ? (
              <TextAreaField
                id="registrar-late-reason"
                label={t("tfe.registrar.actions.lateReason")}
                requirement="required"
                value={lateReason}
                onChange={setLateReason}
                maxLength={PARAGRAPH_MAX_CHARS}
                rows={4}
              />
            ) : null}
            {needsEligibilityGrant ? (
              <div className="registrar-action-note">
                <span>{t("tfe.registrar.actions.eligibilityRequired")}</span>
                {context.can_grant_eligibility ? (
                  <label className="checkbox-row">
                    <input
                      type="checkbox"
                      checked={grantEligibility}
                      aria-required="true"
                      onChange={(event) => setGrantEligibility(event.target.checked)}
                    />
                    <span>
                      <FieldLabel
                        label={t("tfe.registrar.actions.grantEligibility")}
                        requirement="required"
                      />
                      <small>{t("tfe.registrar.actions.grantEligibilityHelp")}</small>
                    </span>
                  </label>
                ) : null}
              </div>
            ) : null}
            {currentAttempt?.status === "CANCELLED" || grantEligibility ? (
              <TextAreaField
                id="registrar-enrolment-correction-reason"
                label={t("tfe.registrar.actions.correctionReason")}
                requirement="required"
                value={enrolmentCorrectionReason}
                onChange={setEnrolmentCorrectionReason}
                maxLength={PARAGRAPH_MAX_CHARS}
                rows={4}
              />
            ) : null}
            <button
              className="button button-small"
              type="submit"
              disabled={busy || activeAttempt || (needsEligibilityGrant && !grantEligibility)}
            >
              {currentAttempt?.status === "CANCELLED"
                ? t("tfe.registrar.actions.saveCorrection")
                : t("tfe.registrar.actions.saveEnrolment")}
            </button>
          </form>
          {activeAttempt ? (
            <form className="registrar-action-form" onSubmit={(event) => void submitCancel(event)}>
              <TextAreaField
                id="registrar-cancel-reason"
                label={t("tfe.registrar.actions.cancelReason")}
                requirement="required"
                value={cancelReason}
                onChange={setCancelReason}
                maxLength={PARAGRAPH_MAX_CHARS}
                rows={4}
              />
              <button className="button button-small button-secondary" type="submit" disabled={cancelMutation.isPending}>
                {t("tfe.registrar.actions.cancelAttempt")}
              </button>
            </form>
          ) : null}
        </article>
      </div>

      <div className="registrar-action-history">
        <h3>{t("tfe.registrar.actions.history")}</h3>
        {context.eligibility.length === 0 && context.attempts.length === 0 ? (
          <p className="empty-state">{t("tfe.registrar.actions.noHistory")}</p>
        ) : (
          <ul>
            {context.eligibility.map((decision) => (
              <li key={decision.id}>
                <strong>{t("tfe.registrar.actions.eligibility")}</strong>
                <span>
                  {decision.result} · {formatSchoolDateTime(decision.decided_at, locale)} ·{" "}
                  {decision.external_reference}
                  {decision.superseded_by_id ? ` · ${t("tfe.registrar.actions.superseded")}` : ""}
                </span>
              </li>
            ))}
            {context.attempts.map((attempt) => {
              const call = context.calls.find((item) => item.id === attempt.call_id);
              return (
                <li key={attempt.id}>
                  <strong>{t("tfe.registrar.actions.enrolment")}</strong>
                  <span>
                    {attempt.status} · {call?.code ?? attempt.call_id} ·{" "}
                    {formatSchoolDateTime(attempt.enrolment_confirmed_at, locale)}
                  </span>
                  {attempt.cancellation_reason ? (
                    <span className="readonly-inline"> · {attempt.cancellation_reason}</span>
                  ) : null}
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {completingTask ? (
        <RegistrarCompleteDrawer
          task={completingTask}
          years={yearsQuery.data?.items ?? []}
          onClose={() => setCompletingTask(null)}
          onSaved={refresh}
        />
      ) : null}
    </section>
  );
}
