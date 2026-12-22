import type { components } from "../../api/schema";

export type ThesisAttemptHistory =
  components["schemas"]["ThesisAttemptHistoryRead"];
export type ThesisAppointmentHistory =
  components["schemas"]["ThesisAppointmentHistoryRead"];
export type ThesisCallKind = components["schemas"]["DefenceCallKind"];

/**
 * Collapse reschedules within a call to the latest appointment row. A
 * superseded row is used only when no current or cancelled row remains.
 */
export function latestAppointment(
  attempt: ThesisAttemptHistory,
): ThesisAppointmentHistory | null {
  const appointments = attempt.appointments ?? [];
  const active = appointments.filter(
    (appointment) => appointment.state !== "SUPERSEDED",
  );
  return active.at(-1) ?? appointments.at(-1) ?? null;
}

export function attemptForCall(
  attempts: ThesisAttemptHistory[] | undefined,
  kind: ThesisCallKind,
): ThesisAttemptHistory | undefined {
  return (attempts ?? []).find((attempt) => attempt.call_kind === kind);
}

const ACTIVE_ATTEMPT_STATUSES: ReadonlySet<ThesisAttemptHistory["status"]> =
  new Set([
    "ENROLLED",
    "UNDER_REVIEW",
    "APPROVED_FOR_DEFENCE",
    "DEFENDED",
  ]);

/**
 * Match the backend's displayed attempt: the linked attempt when known,
 * otherwise the newest active attempt, falling back to the newest attempt.
 */
export function currentAttempt(
  attempts: ThesisAttemptHistory[] | undefined,
  attemptId?: string | null,
): ThesisAttemptHistory | undefined {
  const list = attempts ?? [];
  if (attemptId) {
    const match = list.find((attempt) => attempt.id === attemptId);
    if (match) return match;
  }
  return (
    [...list].reverse().find((attempt) =>
      ACTIVE_ATTEMPT_STATUSES.has(attempt.status),
    ) ?? list.at(-1)
  );
}
