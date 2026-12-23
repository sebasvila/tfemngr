import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useMemo, useState } from "react";

import { ApiRequestError } from "../api/client";
import type { components } from "../api/schema";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { FieldLabel } from "../components/FieldRequirement";
import { REFERENCE_MAX_CHARS } from "../forms/textLimits";
import { CountChip } from "../components/CountChip";
import { ProblemAlert } from "../components/ProblemAlert";
import { LocalizedError } from "../errors";
import {
  createBlackouts,
  getSlotPattern,
  listBlackouts,
  listCallsForSlots,
  listRoomsForSlots,
  listSlots,
  releaseBlackout,
  upsertSlotPattern,
} from "../features/slots/api";
import { useI18n } from "../i18n";
import { formatSchoolWeekdayDate } from "../i18n";

type DefenceCall = components["schemas"]["DefenceCallRead"];
type SlotPattern = components["schemas"]["DefenceSlotPatternRead"];
type DefenceSlot = components["schemas"]["DefenceSlotRead"];
type RoomBlackout = components["schemas"]["RoomBlackoutRead"];
type RoomBlackoutCreate = components["schemas"]["RoomBlackoutCreate"];
type RoomBlackoutCreateResult =
  components["schemas"]["RoomBlackoutCreateResult"];
type BulkBlackoutScope = "DAY" | "CALL";

type BlackoutGroup = {
  roomId: string;
  label: string;
  items: RoomBlackout[];
};

function isoDatesBetween(start: string, end: string): string[] {
  const dates: string[] = [];
  const cursor = new Date(`${start}T12:00:00Z`);
  const last = new Date(`${end}T12:00:00Z`);
  while (cursor <= last) {
    dates.push(cursor.toISOString().slice(0, 10));
    cursor.setUTCDate(cursor.getUTCDate() + 1);
  }
  return dates;
}

function minutesOf(value: string): number {
  const [hours, minutes] = value.split(":");
  return Number(hours) * 60 + Number(minutes);
}

function timeLabel(value: string): string {
  return value.slice(0, 5);
}

function slotCountFor(start: string, end: string, size: number): number {
  if (!Number.isInteger(size) || size < 1) return 0;
  const duration = minutesOf(end) - minutesOf(start);
  if (duration <= 0 || duration % size !== 0) return 0;
  return duration / size;
}

export function SlotsPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();

  const [selectedCallId, setSelectedCallId] = useState("");
  const [startTime, setStartTime] = useState("09:00");
  const [endTime, setEndTime] = useState("14:00");
  const [slotSize, setSlotSize] = useState("60");
  const [excludedDates, setExcludedDates] = useState<string[]>([]);
  const [patternBusy, setPatternBusy] = useState(false);
  const [patternError, setPatternError] = useState<Error | null>(null);
  const [patternNotice, setPatternNotice] = useState<string | null>(null);
  const [confirmPattern, setConfirmPattern] = useState(false);

  const [selectedDay, setSelectedDay] = useState("");
  const [roomId, setRoomId] = useState("");
  const [selectedSlotIds, setSelectedSlotIds] = useState<string[]>([]);
  const [reason, setReason] = useState("");
  const [blackoutBusy, setBlackoutBusy] = useState(false);
  const [blackoutError, setBlackoutError] = useState<Error | null>(null);
  const [blackoutNotice, setBlackoutNotice] = useState<string | null>(null);
  const [blackoutWarning, setBlackoutWarning] = useState(false);
  const [bulkConfirm, setBulkConfirm] = useState<BulkBlackoutScope | null>(
    null,
  );
  const [releaseTarget, setReleaseTarget] = useState<RoomBlackout | null>(null);
  const [releasingId, setReleasingId] = useState<string | null>(null);
  const [releaseError, setReleaseError] = useState<Error | null>(null);
  const [releaseNotice, setReleaseNotice] = useState<string | null>(null);

  const callsQuery = useQuery({
    queryKey: ["slots", "calls"],
    queryFn: listCallsForSlots,
  });
  const roomsQuery = useQuery({
    queryKey: ["slots", "rooms"],
    queryFn: listRoomsForSlots,
  });

  const calls: DefenceCall[] = callsQuery.data?.items ?? [];
  const effectiveCallId = selectedCallId || calls[0]?.id || "";
  const selectedCall = calls.find((call) => call.id === effectiveCallId);
  const rooms = useMemo(
    () => (roomsQuery.data?.items ?? []).filter((room) => room.status === "ACTIVE"),
    [roomsQuery.data?.items],
  );

  const callDates = useMemo(
    () =>
      selectedCall
        ? isoDatesBetween(selectedCall.defence_starts_on, selectedCall.defence_ends_on)
        : [],
    [selectedCall],
  );

  const patternQuery = useQuery({
    queryKey: ["slots", "pattern", effectiveCallId],
    queryFn: () => getSlotPattern(effectiveCallId),
    enabled: Boolean(effectiveCallId),
  });
  const pattern: SlotPattern | undefined = patternQuery.data?.items[0];

  const blackoutsQuery = useQuery({
    queryKey: ["slots", "blackouts", effectiveCallId],
    queryFn: () => listBlackouts(effectiveCallId),
    enabled: Boolean(effectiveCallId),
  });
  const blackouts = useMemo(
    () => blackoutsQuery.data?.items ?? [],
    [blackoutsQuery.data?.items],
  );

  const slotsQuery = useQuery({
    queryKey: ["slots", "list", effectiveCallId, selectedDay],
    queryFn: () => listSlots(effectiveCallId, selectedDay),
    enabled: Boolean(effectiveCallId && selectedDay && pattern),
  });
  const slots: DefenceSlot[] = slotsQuery.data?.items ?? [];
  const blackoutsReady = !blackoutsQuery.isPending && !blackoutsQuery.isError;

  const activeDates = useMemo(
    () => callDates.filter((date) => !excludedDates.includes(date)),
    [callDates, excludedDates],
  );

  const slotSizeNumber = Number(slotSize);
  const windowMinutes = minutesOf(endTime) - minutesOf(startTime);
  const windowInvalid = !startTime || !endTime || windowMinutes <= 0;
  const slotSizeInvalid =
    !windowInvalid &&
    (!Number.isInteger(slotSizeNumber) || slotSizeNumber < 1);
  const windowNotDivisible =
    !windowInvalid &&
    !slotSizeInvalid &&
    windowMinutes % slotSizeNumber !== 0;
  const patternFeedback = !startTime || !endTime
    ? t("slots.validationWindowRequired")
    : windowInvalid
      ? t("slots.validationWindowOrder")
      : slotSizeInvalid
        ? t("slots.validationSlotSize")
        : windowNotDivisible
          ? t("slots.validationNotDivisible", {
              duration: windowMinutes,
              size: slotSizeNumber,
            })
          : null;
  const slotCountPerDay = patternFeedback ? 0 : slotCountFor(startTime, endTime, slotSizeNumber);
  const patternValid = patternFeedback === null;
  const generatedSlotCount = activeDates.length * slotCountPerDay;

  useEffect(() => {
    setStartTime("09:00");
    setEndTime("14:00");
    setSlotSize("60");
    setExcludedDates([]);
    setSelectedDay("");
    setSelectedSlotIds([]);
    setReason("");
    setPatternError(null);
    setPatternNotice(null);
    setBlackoutError(null);
    setBlackoutNotice(null);
    setBlackoutWarning(false);
    setBulkConfirm(null);
    setReleaseError(null);
    setReleaseNotice(null);
  }, [effectiveCallId]);

  useEffect(() => {
    if (!pattern) return;
    setStartTime(timeLabel(pattern.start_time));
    setEndTime(timeLabel(pattern.end_time));
    setSlotSize(String(pattern.slot_size_minutes));
    const knownDates = new Set(callDates);
    setExcludedDates(pattern.excluded_dates.filter((date) => knownDates.has(date)));
  }, [pattern, callDates]);

  useEffect(() => {
    if (activeDates.length === 0) {
      setSelectedDay("");
      return;
    }
    if (!selectedDay || !activeDates.includes(selectedDay)) {
      setSelectedDay(activeDates[0]);
    }
  }, [activeDates, selectedDay]);

  useEffect(() => {
    if (rooms.length === 0) {
      if (roomId) setRoomId("");
      return;
    }
    if (!roomId || !rooms.some((room) => room.id === roomId)) {
      setRoomId(rooms[0].id);
    }
  }, [roomId, rooms]);

  useEffect(() => {
    setSelectedSlotIds([]);
  }, [selectedDay, roomId]);

  const blockedSlotIds = useMemo(
    () =>
      new Set(
        blackouts
          .filter((item) => item.room_id === roomId && item.slot_date === selectedDay)
          .map((item) => item.slot_id),
      ),
    [blackouts, roomId, selectedDay],
  );

  const roomById = useMemo(
    () => new Map(rooms.map((room) => [room.id, room])),
    [rooms],
  );
  const selectedRoom = roomById.get(roomId);
  const selectedRoomLabel = selectedRoom
    ? `${selectedRoom.code} — ${selectedRoom.name}`
    : t("slots.selectPlaceholder");

  const blackoutGroups = useMemo<BlackoutGroup[]>(() => {
    const groups = new Map<string, RoomBlackout[]>();
    for (const item of blackouts) {
      const current = groups.get(item.room_id) ?? [];
      current.push(item);
      groups.set(item.room_id, current);
    }
    return Array.from(groups.entries())
      .map(([groupId, items]) => {
        const room = roomById.get(groupId);
        return {
          roomId: groupId,
          label: room ? `${room.code} — ${room.name}` : groupId,
          items: [...items].sort((left, right) =>
            `${left.slot_date}${left.start_time}`.localeCompare(
              `${right.slot_date}${right.start_time}`,
            ),
          ),
        };
      })
      .sort((left, right) => left.label.localeCompare(right.label));
  }, [blackouts, roomById]);

  function toggleExcluded(date: string) {
    setExcludedDates((current) =>
      (current.includes(date)
        ? current.filter((item) => item !== date)
        : [...current, date]
      ).sort(),
    );
  }

  function validatePattern(): boolean {
    if (!patternValid) {
      setPatternError(new LocalizedError(t("slots.patternInvalid")));
      return false;
    }
    if (activeDates.length === 0) {
      setPatternError(new LocalizedError(t("slots.noActiveDates")));
      return false;
    }
    return true;
  }

  function submitPattern(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!effectiveCallId || !validatePattern()) return;
    if (pattern) {
      setConfirmPattern(true);
      return;
    }
    void savePattern();
  }

  async function savePattern() {
    if (!effectiveCallId) return;
    setPatternBusy(true);
    setPatternError(null);
    setPatternNotice(null);
    try {
      await upsertSlotPattern(effectiveCallId, {
        start_time: `${startTime}:00`,
        end_time: `${endTime}:00`,
        slot_size_minutes: slotSizeNumber,
        excluded_dates: excludedDates,
      });
      setConfirmPattern(false);
      setPatternNotice(t("slots.patternSaved"));
      setSelectedSlotIds([]);
      await queryClient.invalidateQueries({
        queryKey: ["slots", "pattern", effectiveCallId],
      });
      await queryClient.invalidateQueries({
        queryKey: ["slots", "list", effectiveCallId],
      });
      await queryClient.invalidateQueries({
        queryKey: ["slots", "blackouts", effectiveCallId],
      });
    } catch (caught) {
      setConfirmPattern(false);
      setPatternError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("slots.patternSaveFailed")),
      );
    } finally {
      setPatternBusy(false);
    }
  }

  async function submitBlackout(
    body: RoomBlackoutCreate,
    notice: (result: RoomBlackoutCreateResult) => string,
  ): Promise<void> {
    if (!effectiveCallId) return;
    setBlackoutBusy(true);
    setBlackoutError(null);
    setBlackoutNotice(null);
    setBlackoutWarning(false);
    try {
      const result = await createBlackouts(effectiveCallId, body);
      setBlackoutNotice(notice(result));
      setBlackoutWarning(result.conflicted > 0);
      setSelectedSlotIds([]);
      setReason("");
      await queryClient.invalidateQueries({
        queryKey: ["slots", "blackouts", effectiveCallId],
      });
    } catch (caught) {
      if (caught instanceof ApiRequestError && caught.problem?.code === "CONFLICT") {
        setBlackoutError(new LocalizedError(t("slots.blackoutConflict")));
      } else if (
        caught instanceof ApiRequestError &&
        caught.problem?.code === "BLACKOUT_CONFLICTS_CONFIRMED"
      ) {
        setBlackoutError(
          new LocalizedError(t("slots.blackoutConfirmedConflict")),
        );
      } else {
        setBlackoutError(
          caught instanceof Error
            ? caught
            : new LocalizedError(t("slots.blackoutFailed")),
        );
      }
    } finally {
      setBlackoutBusy(false);
    }
  }

  async function saveBlackout(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (
      !effectiveCallId ||
      !roomId ||
      !selectedDay ||
      selectedSlotIds.length === 0 ||
      !reason.trim()
    ) {
      return;
    }
    await submitBlackout(
      {
        scope: "SLOTS",
        room_id: roomId,
        slot_ids: selectedSlotIds,
        reason: reason.trim(),
      },
      () => t("slots.blackoutSaved"),
    );
  }

  function openBulkConfirm(scope: BulkBlackoutScope) {
    if (
      blackoutBusy ||
      !blackoutsReady ||
      !roomId ||
      !reason.trim() ||
      (scope === "DAY" && !selectedDay)
    ) {
      return;
    }
    setBulkConfirm(scope);
  }

  async function saveBulkBlackout() {
    if (!bulkConfirm || !roomId || !reason.trim()) {
      setBulkConfirm(null);
      return;
    }
    const scope = bulkConfirm;
    const body: RoomBlackoutCreate =
      scope === "DAY"
        ? {
            scope,
            room_id: roomId,
            slot_date: selectedDay,
            reason: reason.trim(),
          }
        : {
            scope,
            room_id: roomId,
            reason: reason.trim(),
          };
    await submitBlackout(body, (result) =>
      t("slots.bulkResult", {
        created: result.created,
        already: result.already_blocked,
        conflicted: result.conflicted,
      }),
    );
    setBulkConfirm(null);
  }

  async function confirmRelease() {
    if (!releaseTarget || !effectiveCallId) return;
    const target = releaseTarget;
    setReleasingId(target.id);
    setReleaseError(null);
    setReleaseNotice(null);
    try {
      await releaseBlackout(effectiveCallId, target.id);
      setReleaseTarget(null);
      setReleaseNotice(t("slots.releaseSaved"));
      await queryClient.invalidateQueries({
        queryKey: ["slots", "blackouts", effectiveCallId],
      });
    } catch (caught) {
      setReleaseTarget(null);
      if (caught instanceof ApiRequestError && caught.status === 404) {
        setReleaseNotice(t("slots.releaseMissing"));
        await queryClient.invalidateQueries({
          queryKey: ["slots", "blackouts", effectiveCallId],
        });
      } else {
        setReleaseError(
          caught instanceof Error
            ? caught
            : new LocalizedError(t("slots.releaseFailed")),
        );
      }
    } finally {
      setReleasingId(null);
    }
  }

  const periodLabel = selectedCall
    ? `${formatSchoolWeekdayDate(
        selectedCall.defence_starts_on,
        locale,
      )} – ${formatSchoolWeekdayDate(selectedCall.defence_ends_on, locale)}`
    : t("common.none");
  const releaseRoom = releaseTarget ? roomById.get(releaseTarget.room_id) : undefined;
  const releaseRoomLabel = releaseRoom
    ? `${releaseRoom.code} — ${releaseRoom.name}`
    : releaseTarget?.room_id ?? "";
  const releaseTargetLabel = releaseTarget
    ? `${releaseRoomLabel} · ${formatSchoolWeekdayDate(
        releaseTarget.slot_date,
        locale,
      )} · ${timeLabel(releaseTarget.start_time)}–${timeLabel(releaseTarget.end_time)}`
    : "";

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>{t("slots.title")}</h2>
            <p className="panel-note-copy">{t("slots.lede")}</p>
          </div>
        </div>
        {callsQuery.isError ? <ProblemAlert error={callsQuery.error} /> : null}
        {callsQuery.isPending ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : calls.length === 0 ? (
          <p className="empty-state">{t("slots.noCalls")}</p>
        ) : (
          <div className="form-stack">
            <label>
              <span>{t("slots.call")}</span>
              <select
                value={effectiveCallId}
                onChange={(event) => setSelectedCallId(event.target.value)}
              >
                {calls.map((call) => (
                  <option key={call.id} value={call.id}>
                    {call.code} — {call.name}
                  </option>
                ))}
              </select>
            </label>
            {selectedCall ? (
              <dl className="facts facts-tight">
                <div>
                  <dt>{t("slots.defencePeriod")}</dt>
                  <dd>{periodLabel}</dd>
                </div>
                <div>
                  <dt>{t("slots.dailyWindow")}</dt>
                  <dd>
                    {patternQuery.isLoading
                      ? t("common.loading")
                      : pattern
                        ? `${startTime}–${endTime}`
                        : t("common.none")}
                  </dd>
                </div>
                <div>
                  <dt>{t("slots.slotLength")}</dt>
                  <dd>
                    {patternQuery.isLoading ? (
                      t("common.loading")
                    ) : pattern ? (
                      t("slots.minutes", { count: slotSizeNumber })
                    ) : (
                      t("common.none")
                    )}
                  </dd>
                </div>
              </dl>
            ) : null}
          </div>
        )}
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2 className="panel-title">{t("slots.patternTitle")}</h2>
            <p className="panel-note-copy">{t("slots.patternLede")}</p>
          </div>
        </div>
        {patternQuery.isError ? <ProblemAlert error={patternQuery.error} /> : null}
        {patternError ? (
          <ProblemAlert
            error={patternError}
            message={
              patternError instanceof LocalizedError
                ? undefined
                : t("slots.patternSaveFailed")
            }
          />
        ) : null}
        {patternNotice ? (
          <p className="form-success" role="status">
            {patternNotice}
          </p>
        ) : null}
        {patternQuery.isLoading ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : (
        <form className="form-stack" onSubmit={submitPattern}>
          <div className="form-grid form-grid-compact">
            <label>
              <FieldLabel label={t("slots.startTime")} requirement="required" />
              <input
                type="time"
                value={startTime}
                aria-invalid={windowInvalid}
                aria-describedby={
                  windowInvalid ? "slots-pattern-feedback" : undefined
                }
                onChange={(event) => setStartTime(event.target.value)}
                required
              />
            </label>
            <label>
              <FieldLabel label={t("slots.endTime")} requirement="required" />
              <input
                type="time"
                value={endTime}
                aria-invalid={windowInvalid}
                aria-describedby={
                  windowInvalid ? "slots-pattern-feedback" : undefined
                }
                onChange={(event) => setEndTime(event.target.value)}
                required
              />
            </label>
            <label>
              <FieldLabel label={t("slots.slotSize")} requirement="required" />
              <input
                type="number"
                min={1}
                max={1440}
                value={slotSize}
                aria-invalid={slotSizeInvalid || windowNotDivisible}
                aria-describedby={
                  slotSizeInvalid || windowNotDivisible
                    ? "slots-pattern-feedback"
                    : undefined
                }
                onChange={(event) => setSlotSize(event.target.value)}
                required
              />
            </label>
          </div>
          {patternFeedback ? (
            <p
              className="field-error"
              id="slots-pattern-feedback"
              role="alert"
              aria-live="polite"
            >
              {patternFeedback}
            </p>
          ) : (
            <p className="field-help">{t("slots.patternInvalidHelp")}</p>
          )}
          <fieldset className="checkbox-panel">
            <legend><FieldLabel label={t("slots.defenceDates")} requirement="optional" /></legend>
            <div className="checkbox-panel-head">
              <p className="field-help">
                {t("slots.excludedCount", {
                  count: excludedDates.length,
                  total: callDates.length,
                })}
              </p>
              <div className="button-row">
                <button
                  className="button button-secondary button-small"
                  type="button"
                  onClick={() => setExcludedDates([...callDates].sort())}
                >
                  {t("slots.selectAll")}
                </button>
                <button
                  className="button button-secondary button-small"
                  type="button"
                  onClick={() => setExcludedDates([])}
                >
                  {t("slots.clearAll")}
                </button>
              </div>
            </div>
            <p className="field-help">{t("slots.excludedHelp")}</p>
            <div className="checkbox-grid checkbox-grid-auto">
              {callDates.map((date) => (
                <label className="checkbox-row" key={date}>
                  <input
                    type="checkbox"
                    checked={excludedDates.includes(date)}
                    onChange={() => toggleExcluded(date)}
                  />
                  <span>
                    {formatSchoolWeekdayDate(date, locale)}
                    <small>
                      {excludedDates.includes(date)
                        ? t("slots.excludedNoSlots")
                        : slotCountPerDay > 0
                          ? t("slots.includedSlots", { count: slotCountPerDay })
                          : t("slots.included")}
                    </small>
                  </span>
                </label>
              ))}
            </div>
            {activeDates.length === 0 ? (
              <p className="field-error" role="alert">
                {t("slots.noActiveDates")}
              </p>
            ) : null}
          </fieldset>
          <div className="button-row">
            <button
              className="button"
              type="submit"
              disabled={patternBusy || !patternValid || activeDates.length === 0}
            >
              {patternBusy ? t("common.saving") : t("common.save")}
            </button>
            <span className="field-help">
              {t("slots.generatedSummary", {
                dates: activeDates.length,
                slots: generatedSlotCount,
              })}
            </span>
          </div>
        </form>
        )}
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2 className="panel-title">{t("slots.blockRoomTitle")}</h2>
            <p className="panel-note-copy">{t("slots.blockRoomLede")}</p>
          </div>
        </div>
        {roomsQuery.isError ? <ProblemAlert error={roomsQuery.error} /> : null}
        {blackoutError ? (
          <ProblemAlert
            error={blackoutError}
            message={
              blackoutError instanceof LocalizedError
                ? undefined
                : t("slots.blackoutFailed")
            }
          />
        ) : null}
        {blackoutNotice ? (
          <p
            className={blackoutWarning ? "form-warning" : "form-success"}
            role={blackoutWarning ? "alert" : "status"}
          >
            {blackoutNotice}
          </p>
        ) : null}
        {patternQuery.isLoading ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : !pattern ? (
          <p className="empty-state">{t("slots.noPatternHelp")}</p>
        ) : activeDates.length === 0 ? (
          <p className="empty-state">{t("slots.noActiveDates")}</p>
        ) : roomsQuery.isLoading ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : rooms.length === 0 ? (
          <p className="empty-state">{t("slots.noRooms")}</p>
        ) : (
          <form className="form-stack" onSubmit={(event) => void saveBlackout(event)}>
            <div className="form-grid">
              <label>
                <FieldLabel label={t("slots.room")} requirement="required" />
                <select
                  value={roomId}
                  onChange={(event) => setRoomId(event.target.value)}
                  required
                >
                  <option value="">{t("slots.selectPlaceholder")}</option>
                  {rooms.map((room) => (
                    <option key={room.id} value={room.id}>
                      {room.code} — {room.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <FieldLabel label={t("slots.reason")} requirement="required" />
                <input
                  type="text"
                  value={reason}
                  maxLength={REFERENCE_MAX_CHARS}
                  onChange={(event) => setReason(event.target.value)}
                  required
                />
              </label>
            </div>
            <fieldset className="checkbox-panel">
              <legend><FieldLabel label={t("slots.blackoutDate")} requirement="required" /></legend>
              <div className="button-row">
                {activeDates.map((date) => (
                  <button
                    className={
                      date === selectedDay
                        ? "button"
                        : "button button-secondary"
                    }
                    key={date}
                    type="button"
                    aria-pressed={date === selectedDay}
                    onClick={() => setSelectedDay(date)}
                  >
                    {formatSchoolWeekdayDate(date, locale)}
                  </button>
                ))}
              </div>
            </fieldset>
            <fieldset
              className="checkbox-panel"
              aria-describedby="slots-for-room-help"
            >
              <legend>
                <FieldLabel
                  label={t("slots.slotsForRoom", { room: selectedRoomLabel })}
                  requirement="optional"
                />
              </legend>
              <p className="field-help" id="slots-for-room-help">
                {t("slots.slotsForRoomHelp")}
              </p>
              {!roomId ? (
                <p className="field-help">{t("slots.selectRoom")}</p>
              ) : null}
              {slotsQuery.isError ? <ProblemAlert error={slotsQuery.error} /> : null}
              {slotsQuery.isPending ? (
                <p className="loading-line" role="status">
                  {t("common.loading")}
                </p>
              ) : slots.length === 0 ? (
                <p className="empty-state">{t("slots.noSlotsForDay")}</p>
              ) : (
                <div className="checkbox-grid checkbox-grid-auto">
                  {slots.map((slot) => {
                    const blocked = blockedSlotIds.has(slot.id);
                    return (
                      <label
                        className={`checkbox-row slot-choice${
                          blocked ? " slot-blocked" : ""
                        }`}
                        key={slot.id}
                      >
                        <input
                          type="checkbox"
                          checked={selectedSlotIds.includes(slot.id)}
                          disabled={blocked || !roomId || !blackoutsReady}
                          onChange={() =>
                            setSelectedSlotIds((current) =>
                              current.includes(slot.id)
                                ? current.filter((item) => item !== slot.id)
                                : [...current, slot.id],
                            )
                          }
                        />
                        <span>
                          {timeLabel(slot.start_time)}–{timeLabel(slot.end_time)}
                          {blocked ? <small>{t("slots.blocked")}</small> : null}
                        </span>
                      </label>
                    );
                  })}
                </div>
              )}
            </fieldset>
            <div className="form-actions">
              <span className="field-help">
                {t("slots.selectedSlots", { count: selectedSlotIds.length })}
              </span>
              <div className="button-row">
                <button
                  className="button button-secondary"
                  type="button"
                  disabled={
                    blackoutBusy ||
                    !blackoutsReady ||
                    !roomId ||
                    !selectedDay ||
                    !reason.trim()
                  }
                  onClick={() => openBulkConfirm("DAY")}
                >
                  {t("slots.blockAllDay")}
                </button>
                <button
                  className="button button-danger"
                  type="button"
                  disabled={
                    blackoutBusy ||
                    !blackoutsReady ||
                    !roomId ||
                    !reason.trim()
                  }
                  onClick={() => openBulkConfirm("CALL")}
                >
                  {t("slots.blockAllDates")}
                </button>
                <button
                  className="button"
                  type="submit"
                  disabled={
                    blackoutBusy ||
                    !blackoutsReady ||
                    !roomId ||
                    !selectedDay ||
                    selectedSlotIds.length === 0 ||
                    !reason.trim()
                  }
                >
                  {blackoutBusy ? t("common.saving") : t("slots.blockSelected")}
                </button>
              </div>
            </div>
          </form>
        )}
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2 className="panel-title">{t("slots.existingTitle")}</h2>
            <p className="panel-note-copy">{t("slots.existingLede")}</p>
          </div>
        </div>
        {releaseError ? (
          <ProblemAlert
            error={releaseError}
            message={
              releaseError instanceof LocalizedError
                ? undefined
                : t("slots.releaseFailed")
            }
          />
        ) : null}
        {releaseNotice ? (
          <p className="form-success" role="status">
            {releaseNotice}
          </p>
        ) : null}
        {blackoutsQuery.isError ? <ProblemAlert error={blackoutsQuery.error} /> : null}
        {blackoutsQuery.isPending ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : blackoutGroups.length === 0 ? (
          <p className="empty-state">{t("slots.noBlackouts")}</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("slots.date")}</th>
                  <th>{t("slots.time")}</th>
                  <th>{t("slots.reason")}</th>
                  <th>{t("common.actions")}</th>
                </tr>
              </thead>
              {blackoutGroups.map((group) => (
                <tbody key={group.roomId}>
                  <tr className="request-topic-row">
                    <th colSpan={4}>
                      <div className="table-group-label">
                        <strong>{group.label}</strong>
                        <CountChip count={group.items.length} />
                      </div>
                    </th>
                  </tr>
                  {group.items.map((item) => (
                    <tr key={item.id}>
                      <td>{formatSchoolWeekdayDate(item.slot_date, locale)}</td>
                      <td>
                        {timeLabel(item.start_time)}–{timeLabel(item.end_time)}
                      </td>
                      <td><span className="readonly-inline">{item.reason}</span></td>
                      <td className="row-actions-cell">
                        <button
                          className="icon-button"
                          type="button"
                          aria-label={t("slots.release")}
                          title={t("slots.release")}
                          disabled={releasingId === item.id}
                          onClick={() => setReleaseTarget(item)}
                        >
                          <svg
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="2"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            aria-hidden="true"
                          >
                            <rect x="5" y="11" width="14" height="10" rx="2" />
                            <path d="M8 11V7a4 4 0 0 1 7.2-2.4" />
                          </svg>
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              ))}
            </table>
          </div>
        )}
      </section>

      {confirmPattern ? (
        <ConfirmDialog
          title={t("slots.replaceTitle")}
          description={t("slots.replaceBody", {
            slots: generatedSlotCount,
            blackouts: blackouts.length,
          })}
          confirmLabel={t("slots.replaceConfirm")}
          busy={patternBusy}
          onConfirm={() => void savePattern()}
          onCancel={() => setConfirmPattern(false)}
        />
      ) : null}

      {releaseTarget ? (
        <ConfirmDialog
          title={t("slots.releaseTitle")}
          description={t("slots.releaseBody", { target: releaseTargetLabel })}
          confirmLabel={t("slots.release")}
          tone="primary"
          busy={releasingId !== null}
          onConfirm={() => void confirmRelease()}
          onCancel={() => setReleaseTarget(null)}
        />
      ) : null}

      {bulkConfirm ? (
        <ConfirmDialog
          title={t(
            bulkConfirm === "DAY"
              ? "slots.bulkDayTitle"
              : "slots.bulkCallTitle",
          )}
          description={
            bulkConfirm === "DAY"
              ? t("slots.bulkDayBody", {
                  room: selectedRoomLabel,
                  date: formatSchoolWeekdayDate(selectedDay, locale),
                })
              : t("slots.bulkCallBody", {
                  room: selectedRoomLabel,
                  dates: activeDates.length,
                })
          }
          confirmLabel={t(
            bulkConfirm === "DAY" ? "slots.blockAllDay" : "slots.blockAllDates",
          )}
          tone={bulkConfirm === "DAY" ? "primary" : "danger"}
          busy={blackoutBusy}
          onConfirm={() => void saveBulkBlackout()}
          onCancel={() => setBulkConfirm(null)}
        />
      ) : null}
    </div>
  );
}
