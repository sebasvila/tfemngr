import { type FormEvent, useState } from "react";

import { ApiRequestError } from "../../api/client";
import type { components } from "../../api/schema";
import { Drawer } from "../../components/Drawer";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import { createTeacherAvailability } from "../../features/peoplePolicy/api";
import { useI18n } from "../../i18n";
import { findAvailabilityConflict } from "./availabilityOverlap";
import { REASON_OPTIONS, reasonKey, type TeacherAvailabilityReason } from "./options";

type Teacher = components["schemas"]["TeacherRead"];
type Term = components["schemas"]["TermRead"];
type DefenceCall = components["schemas"]["DefenceCallRead"];
type AvailabilityExclusion =
  components["schemas"]["TeacherAvailabilityExclusionRead"];

export function AvailabilityDrawer({
  teachers,
  terms,
  calls,
  availability,
  onClose,
  onSaved,
}: {
  teachers: Teacher[];
  terms: Term[];
  calls: DefenceCall[];
  availability: AvailabilityExclusion[];
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const { t } = useI18n();
  const [teacherId, setTeacherId] = useState("");
  const [termId, setTermId] = useState("");
  const [callId, setCallId] = useState("");
  const [reason, setReason] = useState<TeacherAvailabilityReason>("LEAVE");
  const [capacity, setCapacity] = useState("");
  const [privateNote, setPrivateNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  const callsForTerm = calls.filter((call) => call.term_id === termId);
  const conflict = findAvailabilityConflict({
    teacherId,
    termId,
    callId,
    availability,
    calls,
  });
  const existing = availability.filter(
    (item) =>
      item.status === "ACTIVE" &&
      item.teacher_id === teacherId &&
      item.term_id === termId,
  );

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!teacherId || !termId || conflict) return;
    setBusy(true);
    setError(null);
    try {
      await createTeacherAvailability({
        teacher_id: teacherId,
        term_id: termId,
        defence_call_id: callId || undefined,
        reason_category: reason,
        capacity_factor: capacity ? Number(capacity) : undefined,
        private_note: privateNote.trim() || undefined,
      });
      await onSaved();
      onClose();
    } catch (caught) {
      if (caught instanceof ApiRequestError && caught.problem?.code === "CONFLICT") {
        setError(new LocalizedError(t("people.policy.availabilityOverlap")));
      } else {
        setError(
          caught instanceof Error
            ? caught
            : new LocalizedError(t("people.policy.availabilityCreateFailed")),
        );
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <Drawer
      titleId="availability-exclusion-title"
      title={t("people.policy.availabilityDrawerTitle")}
      description={t("people.policy.availabilityDrawerDescription")}
      onClose={onClose}
      onSubmit={(event) => void submit(event)}
      footer={
        <>
          <button
            className="button button-secondary"
            type="button"
            onClick={onClose}
            disabled={busy}
          >
            {t("common.cancel")}
          </button>
          <button
            className="button"
            type="submit"
            disabled={busy || !teacherId || !termId || Boolean(conflict)}
          >
            {busy ? t("common.saving") : t("people.policy.createAction")}
          </button>
        </>
      }
    >
      {error ? (
        <ProblemAlert
          error={error}
          message={
            error instanceof LocalizedError
              ? undefined
              : t("people.policy.availabilityCreateFailed")
          }
        />
      ) : null}
      <label>
        <span>{t("people.policy.teacher")}</span>
        <select
          value={teacherId}
          onChange={(event) => setTeacherId(event.target.value)}
          required
        >
          <option value="">{t("people.policy.selectPlaceholder")}</option>
          {teachers.map((teacher) => (
            <option key={teacher.id} value={teacher.id}>
              {teacher.last_name}, {teacher.first_name}
            </option>
          ))}
        </select>
      </label>
      <label>
        <span>{t("people.policy.term")}</span>
        <select
          value={termId}
          onChange={(event) => {
            setTermId(event.target.value);
            setCallId("");
          }}
          required
        >
          <option value="">{t("people.policy.selectPlaceholder")}</option>
          {terms.map((term) => (
            <option key={term.id} value={term.id}>
              {term.code} — {term.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        <span>{t("people.policy.call")}</span>
        <select
          value={callId}
          onChange={(event) => setCallId(event.target.value)}
          disabled={!termId}
        >
          <option value="">{t("people.policy.wholeTerm")}</option>
          {callsForTerm.map((call) => (
            <option key={call.id} value={call.id}>
              {call.code} — {call.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        <span>{t("people.policy.reasonCategory")}</span>
        <select
          value={reason}
          onChange={(event) =>
            setReason(event.target.value as TeacherAvailabilityReason)
          }
        >
          {REASON_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {t(option.key)}
            </option>
          ))}
        </select>
      </label>
      <label>
        <span>{t("people.policy.capacity")}</span>
        <input
          type="number"
          min={0}
          max={1}
          step={0.01}
          value={capacity}
          onChange={(event) => setCapacity(event.target.value)}
          placeholder={t("people.policy.capacityPlaceholder")}
        />
      </label>
      <label>
        <span>{t("people.policy.privateNote")}</span>
        <textarea
          rows={3}
          value={privateNote}
          maxLength={2000}
          onChange={(event) => setPrivateNote(event.target.value)}
        />
      </label>
      {existing.length > 0 ? (
        <div>
          <p className="field-help">{t("people.policy.existingForScope")}</p>
          <ul className="plain-list">
            {existing.map((item) => (
              <li key={item.id}>
                {item.defence_call_code ?? t("people.policy.wholeTerm")} ·{" "}
                {t(reasonKey(item.reason_category))}
              </li>
            ))}
          </ul>
        </div>
      ) : null}
      {conflict ? (
        <p className="field-error" role="alert">
          {t("people.policy.availabilityOverlap")}
        </p>
      ) : null}
    </Drawer>
  );
}
