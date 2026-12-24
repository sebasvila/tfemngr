import { type FormEvent, useState } from "react";

import { ApiRequestError } from "../../api/client";
import type { components } from "../../api/schema";
import { Drawer } from "../../components/Drawer";
import { FieldLabel, type FieldRequirementKind } from "../../components/FieldRequirement";
import { SearchableCombobox, type SearchableOption } from "../../components/SearchableCombobox";
import { SelectField } from "../../components/SelectField";
import { TextAreaField } from "../../components/TextAreaField";
import { PARAGRAPH_MAX_CHARS } from "../../forms/textLimits";
import { ProblemAlert } from "../../components/ProblemAlert";
import { LocalizedError } from "../../errors";
import {
  createTeacherAvailability,
  listTeachersForPolicy,
} from "../../features/peoplePolicy/api";
import { parseDecimalInput, type DecimalFailure } from "../../forms/decimal";
import { useI18n } from "../../i18n";
import type { TranslationKey } from "../../i18n/resources";
import { findAvailabilityConflict } from "./availabilityOverlap";
import { REASON_OPTIONS, reasonKey, type TeacherAvailabilityReason } from "./options";

type Term = components["schemas"]["TermRead"];
type DefenceCall = components["schemas"]["DefenceCallRead"];
type AvailabilityExclusion =
  components["schemas"]["TeacherAvailabilityExclusionRead"];

function requiresCapacity(reason: TeacherAvailabilityReason): boolean {
  return reason === "REDUCED_LOAD" || reason === "OTHER";
}

const CAPACITY_ERROR_KEYS: Record<DecimalFailure, TranslationKey> = {
  required: "people.policy.capacityRequired",
  format: "people.policy.capacityFormat",
  decimals: "people.policy.capacityDecimals",
  range: "people.policy.capacityRange",
};

function capacityErrorKey(
  raw: string,
  reason: TeacherAvailabilityReason,
  requireIfMissing: boolean,
): TranslationKey | null {
  const trimmed = raw.trim();
  if (!trimmed) {
    return requireIfMissing && requiresCapacity(reason)
      ? "people.policy.capacityRequired"
      : null;
  }
  const parsed = parseDecimalInput(raw);
  if (!parsed.ok) return CAPACITY_ERROR_KEYS[parsed.error];
  if (parsed.value < 0 || parsed.value > 1) {
    return "people.policy.capacityRange";
  }
  return null;
}

function normalizedCapacity(raw: string): string | undefined {
  const trimmed = raw.trim();
  if (!trimmed) return undefined;
  const parsed = parseDecimalInput(trimmed);
  return parsed.ok ? parsed.normalized : undefined;
}

export function AvailabilityDrawer({
  terms,
  calls,
  availability,
  onClose,
  onSaved,
}: {
  terms: Term[];
  calls: DefenceCall[];
  availability: AvailabilityExclusion[];
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const { t } = useI18n();
  const [teacher, setTeacher] = useState<SearchableOption | null>(null);
  const teacherId = teacher?.id ?? "";
  const [termId, setTermId] = useState("");
  const [callId, setCallId] = useState("");
  const [reason, setReason] = useState<TeacherAvailabilityReason>("LEAVE");
  const [capacity, setCapacity] = useState("");
  const [capacityError, setCapacityError] = useState<string | null>(null);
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
  const capacityRequirement: FieldRequirementKind = requiresCapacity(reason)
    ? "required"
    : "optional";

  function capacityMessage(
    raw: string,
    nextReason: TeacherAvailabilityReason,
    requireIfMissing = false,
  ): string | null {
    const key = capacityErrorKey(raw, nextReason, requireIfMissing);
    return key ? t(key) : null;
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextCapacityError = capacityMessage(capacity, reason, true);
    setCapacityError(nextCapacityError);
    if (!teacherId || !termId || conflict || nextCapacityError) return;
    setBusy(true);
    setError(null);
    try {
      await createTeacherAvailability({
        teacher_id: teacherId,
        term_id: termId,
        defence_call_id: callId || undefined,
        reason_category: reason,
        capacity_factor: normalizedCapacity(capacity),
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

  async function searchTeachers(query: string) {
    const result = await listTeachersForPolicy({
      search: query,
      limit: 20,
      offset: 0,
    });
    return {
      items: result.items.map((item) => ({
        id: item.id,
        label: `${item.last_name}, ${item.first_name}`,
        secondary: item.email,
      })),
      total: result.total,
    };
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
      <SearchableCombobox
        id="availability-teacher"
        label={t("people.policy.teacher")}
        requirement="required"
        value={teacherId}
        selectedOption={teacher}
        onChange={(option) => setTeacher(option)}
        search={searchTeachers}
        placeholder={t("common.combobox.searchPlaceholder")}
      />
      <SelectField
        label={t("people.policy.term")}
        requirement="required"
        value={termId}
        onChange={(event) => {
          setTermId(event.target.value);
          setCallId("");
        }}
        options={[
          { value: "", label: t("people.policy.selectPlaceholder") },
          ...terms.map((term) => ({
            value: term.id,
            label: `${term.code} — ${term.name}`,
          })),
        ]}
      />
      <SelectField
        label={t("people.policy.call")}
        requirement="optional"
        value={callId}
        disabled={!termId}
        onChange={(event) => setCallId(event.target.value)}
        options={[
          { value: "", label: t("people.policy.wholeTerm") },
          ...callsForTerm.map((call) => ({
            value: call.id,
            label: `${call.code} — ${call.name}`,
          })),
        ]}
      />
      <SelectField
        label={t("people.policy.reasonCategory")}
        requirement="required"
        value={reason}
        onChange={(event) => {
          const nextReason = event.target.value as TeacherAvailabilityReason;
          setReason(nextReason);
          if (capacityError) {
            setCapacityError(capacityMessage(capacity, nextReason));
          }
        }}
        options={REASON_OPTIONS.map((option) => ({
          value: option.value,
          label: t(option.key),
        }))}
      />
      <label>
        <FieldLabel
          label={t("people.policy.capacity")}
          requirement={capacityRequirement}
        />
        <input
          id="availability-capacity"
          type="text"
          inputMode="decimal"
          autoComplete="off"
          aria-required={capacityRequirement === "required" ? true : undefined}
          aria-invalid={capacityError ? true : undefined}
          aria-describedby={
            capacityError
              ? "availability-capacity-error availability-capacity-help"
              : "availability-capacity-help"
          }
          value={capacity}
          onChange={(event) => {
            const value = event.target.value;
            setCapacity(value);
            setCapacityError(capacityMessage(value, reason));
          }}
          onBlur={(event) => {
            const value = event.target.value;
            if (value.trim()) {
              setCapacityError(capacityMessage(value, reason));
            }
          }}
          placeholder={t("people.policy.capacityPlaceholder")}
        />
        {capacityError ? (
          <span
            className="field-error"
            id="availability-capacity-error"
            role="alert"
          >
            {capacityError}
          </span>
        ) : null}
        <span className="field-help" id="availability-capacity-help">
          {t("people.policy.capacityHelp")}
        </span>
      </label>
      <TextAreaField
        id="availability-private-note"
        label={t("people.policy.privateNote")}
        requirement="optional"
        value={privateNote}
        onChange={setPrivateNote}
        maxLength={PARAGRAPH_MAX_CHARS}
        rows={4}
      />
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
