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
