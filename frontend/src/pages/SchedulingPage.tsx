import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";

import type { components } from "../api/schema";
import { ApiRequestError } from "../api/client";
import { ActionFeedback } from "../components/ActionFeedback";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { Drawer } from "../components/Drawer";
import { FieldLabel } from "../components/FieldRequirement";
import { ProblemAlert } from "../components/ProblemAlert";
import { StatusBadge } from "../components/StatusBadge";
import { isClerk, isSuperuser, isViceDean, useAuth } from "../auth/session";
import { Pagination } from "./foundation/shared";
import {
  cancelAppointment,
  confirmAppointment,
  confirmSchedulingRun,
  createSchedulingRun,
  getSchedulingRun,
  listCallAppointments,
  listAppointmentTargetSlots,
  listCallsForSchedulingWithConsole,
  listRoomsForScheduling,
  listSchedulingRuns,
  moveAppointment,
  rescheduleAppointment,
} from "../features/scheduling/api";
import { useI18n } from "../i18n";
import { formatClock, formatSchoolDate } from "../i18n/format";

type DefenceCall = components["schemas"]["DefenceCallRead"];
type SchedulingRun = components["schemas"]["SchedulingRunRead"];
type Appointment = components["schemas"]["DefenceAppointmentRead"];
type AppointmentState = components["schemas"]["DefenceAppointmentState"];
type TargetSlot = components["schemas"]["AppointmentTargetSlotRead"];

const APPOINTMENT_STATES: AppointmentState[] = [
  "PROVISIONAL",
  "CONFIRMED",
  "CANCELLED",
  "SUPERSEDED",
];

type ActionKind = "move" | "reschedule" | "cancel";

type ActionState = {
  kind: ActionKind;
  appointment: Appointment;
} | null;

const RUN_STATUSES = [
  "PENDING",
  "RUNNING",
  "COMPLETED",
  "INFEASIBLE",
  "UNKNOWN",
  "FAILED",
] as const;

function canBulkConfirm(roles: readonly string[]): boolean {
  return roles.includes("SUPERUSER") || roles.includes("CLERK_ADMIN");
}

function canReschedule(roles: readonly string[]): boolean {
  return roles.includes("SUPERUSER") || roles.includes("CLERK_ADMIN");
}

export function SchedulingPage() {
  const { t, locale } = useI18n();
  const { session } = useAuth();
  const queryClient = useQueryClient();
  const user = session!.user;
  const roles = user.roles;

  const [selectedCallId, setSelectedCallId] = useState("");
  const [selectedRunId, setSelectedRunId] = useState("");
  const runTriggerRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const [runStatus, setRunStatus] = useState("");
  const [runOffset, setRunOffset] = useState(0);
  const [appointmentOffset, setAppointmentOffset] = useState(0);
  const [appointmentState, setAppointmentState] = useState<AppointmentState | "">("");
  const [appointmentDate, setAppointmentDate] = useState("");
  const [appointmentRoomId, setAppointmentRoomId] = useState("");
  const [action, setAction] = useState<ActionState>(null);
  const [confirmTarget, setConfirmTarget] = useState<Appointment | null>(null);
  const [confirmRunTarget, setConfirmRunTarget] = useState<SchedulingRun | null>(
    null,
  );
  const [slotId, setSlotId] = useState("");
  const [reason, setReason] = useState("");
  const [actionError, setActionError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const canReadRuns = isClerk(user) || isSuperuser(user) || isViceDean(user);
  const canRun = isClerk(user) || isSuperuser(user);
  const canConfirmAppointment = isClerk(user) || isSuperuser(user);
  const canMove = isClerk(user) || isSuperuser(user);

  const callsQuery = useQuery({
    queryKey: ["scheduling", "calls"],
    queryFn: () => listCallsForSchedulingWithConsole(queryClient),
  });
  const roomsQuery = useQuery({
    queryKey: ["scheduling", "rooms"],
    queryFn: listRoomsForScheduling,
    enabled: Boolean(selectedCallId || callsQuery.data?.items.length),
  });
  const calls: DefenceCall[] = callsQuery.data?.items ?? [];
  // Prefer the nearest upcoming ordinary call. The reference list can contain
  // seeded future calls and is ordered by submission deadline, so simply taking
  // the first ordinary row can open an empty schedule.
  const byStart = (left: DefenceCall, right: DefenceCall) =>
    left.defence_starts_on.localeCompare(right.defence_starts_on);
  const defaultCall =
    [...calls].filter((call) => call.kind === "ORDINARY").sort(byStart)[0] ??
    [...calls].sort(byStart)[0];
  const effectiveCallId = selectedCallId || defaultCall?.id || "";
  const selectedCall = calls.find((call) => call.id === effectiveCallId);

  const runsQuery = useQuery({
    queryKey: ["scheduling", "runs", effectiveCallId, runStatus, runOffset],
    queryFn: () =>
      listSchedulingRuns(
        effectiveCallId,
        (runStatus || undefined) as
          | components["schemas"]["SchedulingRunStatus"]
          | undefined,
        { limit: 50, offset: runOffset },
      ),
    enabled: Boolean(effectiveCallId && canReadRuns),
    refetchInterval: (query) => {
      const items = query.state.data?.items ?? [];
      return items.some((item) => item.status === "PENDING" || item.status === "RUNNING")
        ? 5000
        : false;
    },
  });
  const runs: components["schemas"]["SchedulingRunSummaryRead"][] =
    runsQuery.data?.items ?? [];

  const runDetailQuery = useQuery({
    queryKey: ["scheduling", "run", selectedRunId],
    queryFn: () => getSchedulingRun(selectedRunId),
    enabled: Boolean(selectedRunId),
    refetchOnMount: "always",
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return status === "PENDING" || status === "RUNNING" ? 5000 : false;
    },
  });

  const appointmentsQuery = useQuery({
    queryKey: [
      "scheduling",
      "appointments",
      effectiveCallId,
      appointmentState,
      appointmentDate,
      appointmentRoomId,
      appointmentOffset,
    ],
    queryFn: () =>
      listCallAppointments(effectiveCallId, {
        state: appointmentState || undefined,
        slotDate: appointmentDate || undefined,
        roomId: appointmentRoomId || undefined,
        limit: 50,
        offset: appointmentOffset,
      }),
    enabled: Boolean(effectiveCallId),
  });
  const appointments: Appointment[] = appointmentsQuery.data?.items ?? [];
  const rooms = useMemo(
    () =>
      (roomsQuery.data?.items ?? []).filter((room) => room.status === "ACTIVE"),
    [roomsQuery.data?.items],
  );

  const targetSlotsQuery = useQuery({
    queryKey: [
      "scheduling",
      "target-slots",
      action?.appointment.id,
      action?.appointment.version,
    ],
    queryFn: () => listAppointmentTargetSlots(action!.appointment.id),
    enabled: Boolean(action && action.kind !== "cancel"),
  });
  const targetSlots: TargetSlot[] = useMemo(
    () => targetSlotsQuery.data?.items ?? [],
    [targetSlotsQuery.data?.items],
  );

  useEffect(() => {
    setSelectedRunId("");
    setRunOffset(0);
    setAppointmentOffset(0);
    setAppointmentState("");
    setAppointmentDate("");
    setAppointmentRoomId("");
    setAction(null);
    setConfirmTarget(null);
    setConfirmRunTarget(null);
    setNotice(null);
    setActionError(null);
  }, [effectiveCallId]);

  useEffect(() => {
    if (!action) {
      setSlotId("");
      setReason("");
      setActionError(null);
    }
  }, [action]);

  const runMutation = useMutation({
    mutationFn: () =>
      createSchedulingRun(effectiveCallId, { scope: "CALL", trigger: "MAIN" }),
    onSuccess: (run) => {
      setNotice(t("p27.scheduling.runRequested"));
      setSelectedRunId(run.id);
      void queryClient.invalidateQueries({ queryKey: ["scheduling", "runs"] });
    },
    onError: (error: Error) => setActionError(error),
  });

  const confirmRunMutation = useMutation({
    mutationFn: (run: SchedulingRun) =>
      confirmSchedulingRun(run.id, run.version),
    onSuccess: () => {
      setConfirmRunTarget(null);
      setNotice(t("p27.scheduling.runConfirmed"));
      void queryClient.invalidateQueries({ queryKey: ["scheduling"] });
    },
    onError: (error: Error) => setActionError(error),
  });

  const confirmMutation = useMutation({
    mutationFn: (appointment: Appointment) =>
      confirmAppointment(appointment.id, appointment.version),
    onSuccess: () => {
      setConfirmTarget(null);
      setNotice(t("p27.scheduling.actionConfirmed"));
      void queryClient.invalidateQueries({ queryKey: ["scheduling"] });
    },
    onError: (error: Error) => setActionError(error),
  });

  const actionMutation = useMutation({
    mutationFn: async () => {
      if (!action) throw new Error("No action selected");
      const { appointment, kind } = action;
      if (kind === "move") {
        return moveAppointment(
          appointment.id,
          appointment.version,
          slotId,
          reason || undefined,
        );
      }
      if (kind === "reschedule") {
        return rescheduleAppointment(
          appointment.id,
          appointment.version,
          slotId,
          reason,
        );
      }
      return cancelAppointment(appointment.id, appointment.version, reason);
    },
    onSuccess: () => {
      const kind = action?.kind;
      setAction(null);
      setNotice(
        kind === "move"
          ? t("p27.scheduling.actionMoved")
          : kind === "reschedule"
            ? t("p27.scheduling.actionRescheduled")
            : t("p27.scheduling.actionCancelled"),
      );
      void queryClient.invalidateQueries({ queryKey: ["scheduling"] });
    },
    onError: (error: Error) => {
      setActionError(error);
      if (action?.kind !== "cancel") {
        void targetSlotsQuery.refetch();
      }
    },
  });

  const selectedRun = runDetailQuery.data;
  const selectedProvisionalCount =
    selectedRun?.appointments.filter(
      (appointment) => appointment.state === "PROVISIONAL",
    ).length ?? 0;
  const confirmRunProvisionalCount =
    confirmRunTarget?.appointments.filter(
      (appointment) => appointment.state === "PROVISIONAL",
    ).length ?? 0;

  function closeRunDetail() {
    const trigger = selectedRunId
      ? runTriggerRefs.current[selectedRunId]
      : null;
    setConfirmRunTarget(null);
    setSelectedRunId("");
    trigger?.focus();
  }

  function openAction(kind: ActionKind, appointment: Appointment) {
    setNotice(null);
    setAction({ kind, appointment });
  }

  function submitAction() {
    setActionError(null);
    if (action?.kind !== "cancel" && !slotId) {
      setActionError(new Error(t("p27.scheduling.slotRequired")));
      return;
    }
    if ((action?.kind === "reschedule" || action?.kind === "cancel") && !reason.trim()) {
      setActionError(new Error(t("p27.scheduling.reasonRequired")));
      return;
    }
    actionMutation.mutate();
  }

  const actionTitle =
    action?.kind === "move"
      ? t("p27.scheduling.moveTitle")
      : action?.kind === "reschedule"
        ? t("p27.scheduling.rescheduleTitle")
        : t("p27.scheduling.cancelTitle");
  const actionRule =
    actionError instanceof ApiRequestError
      ? actionError.problem?.errors?.find(
          (error) => error.message === "SLOT_PAST",
        )
      : undefined;
  const actionErrorMessage = actionRule
    ? t("p27.scheduling.slotPast")
    : actionError instanceof ApiRequestError &&
        actionError.problem?.code === "APPOINTMENT_CONSTRAINT_VIOLATED"
      ? t("p27.scheduling.targetSlotUnavailable")
      : t("p27.scheduling.actionFailed");

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p27.scheduling.kicker")}</p>
            <h2>{t("p27.scheduling.title")}</h2>
            <p className="panel-note-copy">
              {canReadRuns
                ? t("p27.scheduling.description")
                : t("p27.scheduling.readOnlyDescription")}
            </p>
          </div>
          <div className="panel-heading-actions">
            <Link className="button button-secondary" to="/committees">
              {t("nav.committeeManagement")}
            </Link>
            {canRun ? (
              <button
                className="button"
                type="button"
                disabled={!effectiveCallId || runMutation.isPending}
                onClick={() => {
                  setNotice(null);
                  setActionError(null);
                  runMutation.mutate();
                }}
              >
                {runMutation.isPending
                  ? t("p27.scheduling.requestingRun")
                  : t("p27.scheduling.requestRun")}
              </button>
            ) : null}
          </div>
        </div>
        <div className="filter-row">
          <label>
            {t("p27.scheduling.call")}
            <select
              value={effectiveCallId}
              onChange={(event) => setSelectedCallId(event.target.value)}
            >
              {calls.map((call) => (
                <option key={call.id} value={call.id}>
                  {call.code} · {call.name}
                </option>
              ))}
            </select>
          </label>
          {canReadRuns ? (
            <label>
              {t("p27.scheduling.runStatusFilter")}
              <select
                value={runStatus}
                onChange={(event) => {
                  setRunStatus(event.target.value);
                  setRunOffset(0);
                }}
              >
                <option value="">{t("p27.scheduling.allStatuses")}</option>
                {RUN_STATUSES.map((status) => (
                  <option key={status} value={status}>
                    {t(`status.${status}`)}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
        </div>
        {selectedCall ? (
          <p className="panel-note-copy">
            {formatSchoolDate(selectedCall.defence_starts_on, locale)} –{" "}
            {formatSchoolDate(selectedCall.defence_ends_on, locale)}
          </p>
        ) : null}
        <ActionFeedback
          error={actionError}
          errorMessage={actionErrorMessage}
          notice={notice}
          busy={runMutation.isPending || actionMutation.isPending}
        />
        {callsQuery.error ? (
          <ProblemAlert
            error={callsQuery.error as Error}
            message={t("p27.scheduling.loadFailed")}
          />
        ) : null}
      </section>

      {canReadRuns ? (
        <section className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p27.scheduling.runsKicker")}</p>
              <h2>{t("p27.scheduling.runsTitle")}</h2>
            </div>
            <button
              className="button button-secondary button-small"
              type="button"
              onClick={() => void runsQuery.refetch()}
            >
              {t("p27.scheduling.refresh")}
            </button>
          </div>
          {runsQuery.error ? (
            <ProblemAlert
              error={runsQuery.error as Error}
              message={t("p27.scheduling.loadFailed")}
            />
          ) : null}
          {runs.length === 0 ? (
            <p className="panel-note-copy">{t("p27.scheduling.noRuns")}</p>
          ) : (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>{t("p27.scheduling.created")}</th>
                    <th>{t("p27.scheduling.status")}</th>
                    <th>{t("p27.scheduling.targets")}</th>
                    <th>{t("p27.scheduling.diagnostics")}</th>
                    <th>{t("p27.scheduling.actions")}</th>
                  </tr>
                </thead>
                <tbody>
                  {runs.map((run) => (
                    <tr key={run.id}>
                      <td>{formatSchoolDate(run.created_at.slice(0, 10), locale)}</td>
                      <td>
                        <StatusBadge status={run.status} />
                      </td>
                      <td>
                        {run.assigned_count} / {run.target_count}
                      </td>
                      <td>{run.diagnostic_count}</td>
                      <td>
                        <div className="button-row">
                          <button
                            ref={(element) => {
                              runTriggerRefs.current[run.id] = element;
                            }}
                            className="button button-secondary button-small"
                            type="button"
                            aria-controls={
                              run.id === selectedRunId
                                ? "scheduling-run-detail"
                                : undefined
                            }
                            aria-expanded={run.id === selectedRunId}
                            onClick={() => setSelectedRunId(run.id)}
                          >
                            {t("p27.scheduling.openRun")}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {runsQuery.data && runsQuery.data.total > 0 ? (
            <Pagination
              total={runsQuery.data.total}
              limit={50}
              offset={runOffset}
              onChange={setRunOffset}
            />
          ) : null}
        </section>
      ) : null}

      {selectedRun ? (
        <section
          className="panel"
          id="scheduling-run-detail"
          aria-labelledby="scheduling-run-detail-title"
        >
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("p27.scheduling.runDetailKicker")}</p>
              <h2 id="scheduling-run-detail-title">
                {t("p27.scheduling.runDetailTitle")}
              </h2>
            </div>
            <div className="panel-heading-actions">
              <StatusBadge status={selectedRun.status} />
              <button
                className="button button-secondary button-small"
                type="button"
                aria-label={t("p27.scheduling.closeRun")}
                onClick={closeRunDetail}
              >
                {t("common.close")}
              </button>
            </div>
          </div>
          <dl className="thesis-facts">
            <div>
              <dt>{t("p27.scheduling.status")}</dt>
              <dd>{t(`status.${selectedRun.status}`)}</dd>
            </div>
            <div>
              <dt>{t("p27.scheduling.targets")}</dt>
              <dd>
                {selectedRun.assigned_count} / {selectedRun.target_count}
              </dd>
            </div>
            <div>
              <dt>{t("p27.scheduling.diagnostics")}</dt>
              <dd>{selectedRun.diagnostic_count}</dd>
            </div>
            <div>
              <dt>{t("p27.scheduling.policy")}</dt>
              <dd>{selectedRun.policy_version}</dd>
            </div>
          </dl>
          {selectedRun.error_code ? (
            <p className="inline-error">
              {selectedRun.error_code}: {selectedRun.error_message}
            </p>
          ) : null}
          {selectedRun.diagnostics.length > 0 ? (
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>{t("p27.scheduling.diagnosticCode")}</th>
                    <th>{t("p27.scheduling.diagnosticMessage")}</th>
                    <th>{t("p27.scheduling.blockingRules")}</th>
                  </tr>
                </thead>
                <tbody>
                  {selectedRun.diagnostics.map((diagnostic) => (
                    <tr key={`${diagnostic.code}-${diagnostic.attempt_id ?? "call"}`}>
                      <td>{diagnostic.code}</td>
                      <td>{diagnostic.message}</td>
                      <td>{diagnostic.blocking_rules.join(", ")}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : null}
          {canBulkConfirm(roles) ? (
            selectedRun.status === "COMPLETED" ? (
              selectedProvisionalCount > 0 ? (
                <>
                  <p className="panel-note-copy">
                    {t("p27.scheduling.confirmRunHint")}
                  </p>
                  <div className="form-actions">
                    <button
                      className="button"
                      type="button"
                      onClick={() => setConfirmRunTarget(selectedRun)}
                    >
                      {t("p27.scheduling.confirmRun")}
                    </button>
                  </div>
                </>
              ) : (
                <p className="panel-note-copy">
                  {t("p27.scheduling.noProvisional")}
                </p>
              )
            ) : selectedRun.status === "PENDING" ||
              selectedRun.status === "RUNNING" ? (
              <p className="panel-note-copy">
                {t("p27.scheduling.confirmRunPending")}
              </p>
            ) : (
              <p className="panel-note-copy">
                {t("p27.scheduling.confirmRunUnavailable")}
              </p>
            )
          ) : null}
        </section>
      ) : null}

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p27.scheduling.scheduleKicker")}</p>
            <h2>{t("p27.scheduling.scheduleTitle")}</h2>
            <p className="panel-note-copy">
              {t("p27.scheduling.scheduleDescription")}
            </p>
          </div>
          <button
            className="button button-secondary button-small"
            type="button"
            onClick={() => void appointmentsQuery.refetch()}
          >
            {t("p27.scheduling.refresh")}
          </button>
        </div>
        <div className="filter-row">
          <label>
            {t("p27.scheduling.state")}
            <select
              value={appointmentState}
              onChange={(event) => {
                setAppointmentState(event.target.value as AppointmentState | "");
                setAppointmentOffset(0);
              }}
            >
              <option value="">{t("p27.scheduling.allStatuses")}</option>
              {APPOINTMENT_STATES.map((state) => (
                <option key={state} value={state}>
                  {t(`status.${state}`)}
                </option>
              ))}
            </select>
          </label>
          <label>
            {t("p27.scheduling.appointmentDate")}
            <input
              type="date"
              value={appointmentDate}
              onChange={(event) => {
                setAppointmentDate(event.target.value);
                setAppointmentOffset(0);
              }}
            />
          </label>
          <label>
            {t("p27.scheduling.room")}
            <select
              value={appointmentRoomId}
              onChange={(event) => {
                setAppointmentRoomId(event.target.value);
                setAppointmentOffset(0);
              }}
            >
              <option value="">{t("p27.scheduling.allRooms")}</option>
              {rooms.map((room) => (
                <option key={room.id} value={room.id}>
                  {room.code} — {room.name}
                </option>
              ))}
            </select>
          </label>
        </div>
        {appointmentsQuery.error ? (
          <ProblemAlert
            error={appointmentsQuery.error as Error}
            message={t("p27.scheduling.loadFailed")}
          />
        ) : null}
        {appointments.length === 0 ? (
          <p className="panel-note-copy">{t("p27.scheduling.noAppointments")}</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("p27.scheduling.date")}</th>
                  <th>{t("p27.scheduling.thesis")}</th>
                  <th>{t("p27.scheduling.room")}</th>
                  <th>{t("p27.scheduling.state")}</th>
                  <th>{t("p27.scheduling.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {appointments.map((appointment) => (
                  <tr key={appointment.id}>
                    <td>
                      <strong>
                        {formatSchoolDate(appointment.slot_date, locale)}
                      </strong>
                      <span className="cell-subtitle">
                        {formatClock(appointment.start_time)} –{" "}
                        {formatClock(appointment.end_time)}
                      </span>
                    </td>
                    <td>
                      <strong>{appointment.thesis_title}</strong>
                      <span className="cell-subtitle">
                        {appointment.student_name}
                      </span>
                    </td>
                    <td>{appointment.room_name}</td>
                    <td>
                      <StatusBadge status={appointment.state} />
                    </td>
                    <td>
                      <div className="button-row">
                        {canConfirmAppointment &&
                        appointment.state === "PROVISIONAL" ? (
                          <button
                            className="button button-small"
                            type="button"
                            onClick={() => {
                              setNotice(null);
                              setActionError(null);
                              setConfirmTarget(appointment);
                            }}
                          >
                            {t("p27.scheduling.confirm")}
                          </button>
                        ) : null}
                        {canMove && appointment.state === "PROVISIONAL" ? (
                          <button
                            className="button button-secondary button-small"
                            type="button"
                            onClick={() => openAction("move", appointment)}
                          >
                            {t("p27.scheduling.move")}
                          </button>
                        ) : null}
                        {canReschedule(roles) &&
                        appointment.state === "CONFIRMED" ? (
                          <button
                            className="button button-secondary button-small"
                            type="button"
                            onClick={() =>
                              openAction("reschedule", appointment)
                            }
                          >
                            {t("p27.scheduling.reschedule")}
                          </button>
                        ) : null}
                        {canConfirmAppointment &&
                        (appointment.state === "PROVISIONAL" ||
                          appointment.state === "CONFIRMED") ? (
                          <button
                            className="button button-danger button-small"
                            type="button"
                            onClick={() => openAction("cancel", appointment)}
                          >
                            {t("p27.scheduling.cancel")}
                          </button>
                        ) : null}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        {appointmentsQuery.data && appointmentsQuery.data.total > 0 ? (
          <Pagination
            total={appointmentsQuery.data.total}
            limit={50}
            offset={appointmentOffset}
            onChange={setAppointmentOffset}
          />
        ) : null}
      </section>

      {action ? (
        <Drawer
          titleId="scheduling-action-title"
          title={actionTitle}
          description={
            action.kind === "cancel"
              ? t("p27.scheduling.cancelDescription")
              : t("p27.scheduling.actionDescription")
          }
          onClose={() => setAction(null)}
          onSubmit={(event) => {
            event.preventDefault();
            submitAction();
          }}
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={() => setAction(null)}
              >
                {t("common.cancel")}
              </button>
              <button
                className="button"
                type="submit"
                disabled={actionMutation.isPending}
              >
                {actionMutation.isPending
                  ? t("common.saving")
                  : t("p27.scheduling.submit")}
              </button>
            </div>
          }
        >
          <p className="panel-note-copy">
            {action.appointment.thesis_title} ·{" "}
            {formatSchoolDate(action.appointment.slot_date, locale)}{" "}
            {formatClock(action.appointment.start_time)}
          </p>
          {action.kind !== "cancel" ? (
            targetSlotsQuery.isLoading ? (
              <p className="loading-line" role="status">
                {t("common.loading")}
              </p>
            ) : targetSlotsQuery.isError ? (
              <ProblemAlert
                error={targetSlotsQuery.error as Error}
                message={t("p27.scheduling.targetSlotsLoadFailed")}
              />
            ) : targetSlots.length === 0 ? (
              <p className="panel-note-copy">
                {t("p27.scheduling.noTargetSlots")}
              </p>
            ) : (
              <label>
                <FieldLabel
                  label={t("p27.scheduling.slotCandidates")}
                  requirement="required"
                />
                <select
                  value={slotId}
                  onChange={(event) => setSlotId(event.target.value)}
                  required
                  aria-required="true"
                >
                  <option value="">{t("p27.scheduling.selectSlot")}</option>
                  {targetSlots.map((slot) => (
                    <option key={slot.id} value={slot.id}>
                      {formatSchoolDate(slot.slot_date, locale)}{" "}
                      {formatClock(slot.start_time)} –{" "}
                      {formatClock(slot.end_time)}
                    </option>
                  ))}
                </select>
                <span className="field-help">
                  {t("p27.scheduling.slotCandidatesHelp")}
                </span>
              </label>
            )
          ) : null}
          <label>
            <FieldLabel
              label={t("p27.scheduling.reason")}
              requirement={action.kind === "move" ? "optional" : "required"}
            />
            <textarea
              value={reason}
              onChange={(event) => setReason(event.target.value)}
              required={action.kind !== "move"}
              aria-required={action.kind === "move" ? undefined : true}
              aria-describedby="scheduling-reason-help"
            />
            <span className="field-help" id="scheduling-reason-help">
              {t("p27.scheduling.reasonHelp")}
            </span>
          </label>
          <ActionFeedback error={actionError} errorMessage={actionErrorMessage} />
        </Drawer>
      ) : null}

      {confirmTarget ? (
        <ConfirmDialog
          title={t("p27.scheduling.confirmAppointmentTitle")}
          description={t("p27.scheduling.confirmAppointmentBody", {
            thesis: confirmTarget.thesis_title,
          })}
          confirmLabel={t("p27.scheduling.confirm")}
          busy={confirmMutation.isPending}
          onCancel={() => setConfirmTarget(null)}
          onConfirm={() => confirmMutation.mutate(confirmTarget)}
        />
      ) : null}

      {confirmRunTarget ? (
        <ConfirmDialog
          title={t("p27.scheduling.confirmRunTitle")}
          description={t("p27.scheduling.confirmRunBody", {
            count: confirmRunProvisionalCount,
          })}
          confirmLabel={t("p27.scheduling.confirmRun")}
          busy={confirmRunMutation.isPending}
          onCancel={() => setConfirmRunTarget(null)}
          onConfirm={() => confirmRunMutation.mutate(confirmRunTarget)}
        />
      ) : null}
    </div>
  );
}
