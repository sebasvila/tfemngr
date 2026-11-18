import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useState } from "react";

import type { components } from "../api/schema";
import { ProblemAlert } from "../components/ProblemAlert";
import { LocalizedError } from "../errors";
import {
  createBlackouts,
  getSlotPattern,
  listBlackouts,
  listCallsForSlots,
  listRoomsForSlots,
  listSlots,
  upsertSlotPattern,
} from "../features/slots/api";
import { useI18n } from "../i18n";

type DefenceCall = components["schemas"]["DefenceCallRead"];
type SlotPattern = components["schemas"]["DefenceSlotPatternRead"];
type DefenceSlot = components["schemas"]["DefenceSlotRead"];

export function SlotsPage() {
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const [callId, setCallId] = useState("");
  const [startTime, setStartTime] = useState("09:00");
  const [endTime, setEndTime] = useState("14:00");
  const [slotSize, setSlotSize] = useState("60");
  const [excludedDates, setExcludedDates] = useState("");
  const [patternBusy, setPatternBusy] = useState(false);
  const [patternError, setPatternError] = useState<Error | null>(null);
  const [patternNotice, setPatternNotice] = useState<string | null>(null);

  const [roomId, setRoomId] = useState("");
  const [blackoutSlotIds, setBlackoutSlotIds] = useState<string[]>([]);
  const [blackoutReason, setBlackoutReason] = useState("");
  const [blackoutBusy, setBlackoutBusy] = useState(false);
  const [blackoutError, setBlackoutError] = useState<Error | null>(null);
  const [blackoutNotice, setBlackoutNotice] = useState<string | null>(null);

  const callsQuery = useQuery({
    queryKey: ["slots", "calls"],
    queryFn: listCallsForSlots,
  });
  const roomsQuery = useQuery({
    queryKey: ["slots", "rooms"],
    queryFn: listRoomsForSlots,
  });
  const calls: DefenceCall[] = callsQuery.data?.items ?? [];
  const effectiveCallId = callId || calls[0]?.id || "";
  const patternQuery = useQuery({
    queryKey: ["slots", "pattern", effectiveCallId],
    queryFn: () => getSlotPattern(effectiveCallId),
    enabled: Boolean(effectiveCallId),
  });
  const slotsQuery = useQuery({
    queryKey: ["slots", "list", effectiveCallId],
    queryFn: () => listSlots(effectiveCallId),
    enabled: Boolean(effectiveCallId),
  });
  const blackoutsQuery = useQuery({
    queryKey: ["slots", "blackouts", effectiveCallId],
    queryFn: () => listBlackouts(effectiveCallId),
    enabled: Boolean(effectiveCallId),
  });
  const pattern: SlotPattern | undefined = patternQuery.data?.items[0];
  const slots: DefenceSlot[] = slotsQuery.data?.items ?? [];
  const rooms = (roomsQuery.data?.items ?? []).filter((room) => room.status === "ACTIVE");
  const blackouts = blackoutsQuery.data?.items ?? [];

  useEffect(() => {
    if (!pattern) return;
    setStartTime(pattern.start_time.slice(0, 5));
    setEndTime(pattern.end_time.slice(0, 5));
    setSlotSize(String(pattern.slot_size_minutes));
    setExcludedDates(pattern.excluded_dates.join(", "));
  }, [pattern]);

  async function savePattern(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!effectiveCallId) return;
    setPatternBusy(true);
    setPatternError(null);
    setPatternNotice(null);
    try {
      const dates = excludedDates
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);
      await upsertSlotPattern(effectiveCallId, {
        start_time: `${startTime}:00`,
        end_time: `${endTime}:00`,
        slot_size_minutes: Number(slotSize),
        excluded_dates: dates,
      });
      setPatternNotice(t("slots.patternSaved"));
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
      setPatternError(
        caught instanceof Error ? caught : new LocalizedError(t("slots.saveFailed")),
      );
    } finally {
      setPatternBusy(false);
    }
  }

  async function saveBlackouts(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!effectiveCallId || !roomId || blackoutSlotIds.length === 0) return;
    setBlackoutBusy(true);
    setBlackoutError(null);
    setBlackoutNotice(null);
    try {
      await createBlackouts(effectiveCallId, {
        room_id: roomId,
        slot_ids: blackoutSlotIds,
        reason: blackoutReason.trim(),
      });
      setBlackoutNotice(t("slots.blackoutSaved"));
      setBlackoutSlotIds([]);
      setBlackoutReason("");
      await queryClient.invalidateQueries({
        queryKey: ["slots", "blackouts", effectiveCallId],
      });
    } catch (caught) {
      setBlackoutError(
        caught instanceof Error ? caught : new LocalizedError(t("slots.saveFailed")),
      );
    } finally {
      setBlackoutBusy(false);
    }
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("slots.eyebrow")}</p>
            <h2>{t("slots.title")}</h2>
            <p className="panel-note-copy">{t("slots.lede")}</p>
          </div>
        </div>
        <label>
          <span>{t("slots.call")}</span>
          <select
            value={effectiveCallId}
            onChange={(event) => {
              setCallId(event.target.value);
              setBlackoutSlotIds([]);
            }}
          >
            {calls.map((call) => (
              <option key={call.id} value={call.id}>
                {call.code} — {call.name}
              </option>
            ))}
          </select>
        </label>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h3>{t("slots.patternTitle")}</h3>
            <p className="panel-note-copy">{t("slots.patternLede")}</p>
          </div>
        </div>
        {patternError ? <ProblemAlert error={patternError} message={t("slots.saveFailed")} /> : null}
        {patternNotice ? <p className="form-success" role="status">{patternNotice}</p> : null}
        {patternQuery.isError ? <ProblemAlert error={patternQuery.error} /> : null}
        <form className="form-stack" onSubmit={(event) => void savePattern(event)}>
          <div className="form-grid">
            <label>
              <span>{t("slots.startTime")}</span>
              <input type="time" value={startTime} onChange={(event) => setStartTime(event.target.value)} required />
            </label>
            <label>
              <span>{t("slots.endTime")}</span>
              <input type="time" value={endTime} onChange={(event) => setEndTime(event.target.value)} required />
            </label>
            <label>
              <span>{t("slots.slotSize")}</span>
              <input type="number" min={1} value={slotSize} onChange={(event) => setSlotSize(event.target.value)} required />
            </label>
            <label>
              <span>{t("slots.excludedDates")}</span>
              <input
                type="text"
                value={excludedDates}
                onChange={(event) => setExcludedDates(event.target.value)}
                placeholder="2026-12-08, 2026-12-09"
              />
            </label>
          </div>
          <p className="field-help">{t("slots.excludedHelp")}</p>
          <div>
            <button className="button" type="submit" disabled={patternBusy}>
              {patternBusy ? t("common.saving") : t("common.save")}
            </button>
          </div>
        </form>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h3>{t("slots.generatedTitle")}</h3>
            <p className="panel-note-copy">{t("slots.generatedLede")}</p>
          </div>
        </div>
        {slotsQuery.isError ? <ProblemAlert error={slotsQuery.error} /> : null}
        <p className="panel-note-copy">
          {t("slots.generatedCount", { count: slots.length })}
        </p>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>{t("slots.date")}</th>
                <th>{t("slots.start")}</th>
                <th>{t("slots.end")}</th>
              </tr>
            </thead>
            <tbody>
              {slots.map((slot) => (
                <tr key={slot.id}>
                  <td>{slot.slot_date}</td>
                  <td>{slot.start_time.slice(0, 5)}</td>
                  <td>{slot.end_time.slice(0, 5)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h3>{t("slots.blackoutTitle")}</h3>
            <p className="panel-note-copy">{t("slots.blackoutLede")}</p>
          </div>
        </div>
        {blackoutError ? <ProblemAlert error={blackoutError} message={t("slots.saveFailed")} /> : null}
        {blackoutNotice ? <p className="form-success" role="status">{blackoutNotice}</p> : null}
        {blackoutsQuery.isError ? <ProblemAlert error={blackoutsQuery.error} /> : null}
        <form className="form-stack" onSubmit={(event) => void saveBlackouts(event)}>
          <div className="form-grid">
            <label>
              <span>{t("slots.room")}</span>
              <select value={roomId} onChange={(event) => setRoomId(event.target.value)} required>
                <option value="">{t("slots.selectPlaceholder")}</option>
                {rooms.map((room) => (
                  <option key={room.id} value={room.id}>
                    {room.code} — {room.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>{t("slots.reason")}</span>
              <input
                type="text"
                value={blackoutReason}
                onChange={(event) => setBlackoutReason(event.target.value)}
                required
                maxLength={500}
              />
            </label>
          </div>
          <label>
            <span>{t("slots.slots")}</span>
            <select
              multiple
              value={blackoutSlotIds}
              onChange={(event) => {
                setBlackoutSlotIds(
                  Array.from(event.target.selectedOptions).map((option) => option.value),
                );
              }}
              required
            >
              {slots.map((slot) => (
                <option key={slot.id} value={slot.id}>
                  {slot.slot_date} · {slot.start_time.slice(0, 5)}–{slot.end_time.slice(0, 5)}
                </option>
              ))}
            </select>
          </label>
          <div>
            <button className="button" type="submit" disabled={blackoutBusy}>
              {blackoutBusy ? t("common.saving") : t("slots.addBlackout")}
            </button>
          </div>
        </form>
        {blackouts.length === 0 ? (
          <p className="panel-note-copy">{t("slots.noBlackouts")}</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("slots.date")}</th>
                  <th>{t("slots.start")}</th>
                  <th>{t("slots.end")}</th>
                  <th>{t("slots.room")}</th>
                  <th>{t("slots.reason")}</th>
                </tr>
              </thead>
              <tbody>
                {blackouts.map((item) => (
                  <tr key={item.id}>
                    <td>{item.slot_date}</td>
                    <td>{item.start_time.slice(0, 5)}</td>
                    <td>{item.end_time.slice(0, 5)}</td>
                    <td>{rooms.find((room) => room.id === item.room_id)?.code ?? item.room_id}</td>
                    <td>{item.reason}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  );
}
