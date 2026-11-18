import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useState } from "react";

import type { components } from "../api/schema";
import { ProblemAlert } from "../components/ProblemAlert";
import { LocalizedError } from "../errors";
import {
  createTeacherAvailability,
  getStudentAcademicState,
  listCallsForPolicy,
  listStudentsForPolicy,
  listTeacherAvailability,
  listTeachersForPolicy,
  listTermsForPolicy,
  updateStudentAcademicState,
  updateTeacherAvailability,
} from "../features/peoplePolicy/api";
import { useI18n } from "../i18n";
import type { TranslationKey } from "../i18n/resources";

type AcademicState = components["schemas"]["StudentAcademicStateRead"];
type StudentAcademicStatus = components["schemas"]["StudentAcademicStatus"];
type TeacherAvailability = components["schemas"]["TeacherAvailabilityExclusionRead"];
type TeacherAvailabilityReason = components["schemas"]["TeacherAvailabilityReason"];

const STATE_OPTIONS: Array<{ value: StudentAcademicStatus; key: TranslationKey }> = [
  { value: "ENROLLED", key: "people.policy.state.enrolled" },
  { value: "TFE_PENDING_ENROLMENT", key: "people.policy.state.pending" },
  { value: "SUSPENDED", key: "people.policy.state.suspended" },
  { value: "ON_LEAVE", key: "people.policy.state.onLeave" },
  { value: "GRADUATED", key: "people.policy.state.graduated" },
  { value: "NOT_ELIGIBLE", key: "people.policy.state.notEligible" },
];

const REASON_OPTIONS: Array<{ value: TeacherAvailabilityReason; key: TranslationKey }> = [
  { value: "LEAVE", key: "people.policy.reason.leave" },
  { value: "SABBATICAL", key: "people.policy.reason.sabbatical" },
  { value: "REDUCED_LOAD", key: "people.policy.reason.reducedLoad" },
  { value: "OTHER", key: "people.policy.reason.other" },
];

function studentLabel(student: components["schemas"]["StudentRead"]): string {
  return `${student.last_name}, ${student.first_name}`;
}

export function PeoplePolicyPage() {
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const [studentId, setStudentId] = useState("");
  const [state, setState] = useState<StudentAcademicStatus>("ENROLLED");
  const [reason, setReason] = useState("");
  const [stateBusy, setStateBusy] = useState(false);
  const [stateError, setStateError] = useState<Error | null>(null);
  const [stateNotice, setStateNotice] = useState<string | null>(null);

  const [teacherId, setTeacherId] = useState("");
  const [termId, setTermId] = useState("");
  const [callId, setCallId] = useState("");
  const [availabilityReason, setAvailabilityReason] =
    useState<TeacherAvailabilityReason>("LEAVE");
  const [capacity, setCapacity] = useState("");
  const [privateNote, setPrivateNote] = useState("");
  const [availabilityBusy, setAvailabilityBusy] = useState(false);
  const [availabilityError, setAvailabilityError] = useState<Error | null>(null);
  const [availabilityNotice, setAvailabilityNotice] = useState<string | null>(null);

  const studentsQuery = useQuery({
    queryKey: ["people-policy", "students"],
    queryFn: listStudentsForPolicy,
  });
  const teachersQuery = useQuery({
    queryKey: ["people-policy", "teachers"],
    queryFn: listTeachersForPolicy,
  });
  const termsQuery = useQuery({
    queryKey: ["people-policy", "terms"],
    queryFn: listTermsForPolicy,
  });
  const callsQuery = useQuery({
    queryKey: ["people-policy", "calls"],
    queryFn: listCallsForPolicy,
  });
  const availabilityQuery = useQuery({
    queryKey: ["people-policy", "availability"],
    queryFn: listTeacherAvailability,
  });

  const students = studentsQuery.data?.items ?? [];
  const effectiveStudentId = studentId || students[0]?.id || "";
  const selectedStudent = students.find((item) => item.id === effectiveStudentId);
  const stateQuery = useQuery({
    queryKey: ["people-policy", "academic-state", effectiveStudentId],
    queryFn: () => getStudentAcademicState(effectiveStudentId),
    enabled: Boolean(effectiveStudentId),
  });
  const academicState: AcademicState | undefined = stateQuery.data;

  useEffect(() => {
    if (!academicState) return;
    setState(academicState.state);
    setReason(academicState.reason);
  }, [academicState]);

  const teachers = teachersQuery.data?.items ?? [];
  const terms = termsQuery.data?.items ?? [];
  const calls = (callsQuery.data?.items ?? []).filter(
    (call) => !termId || call.term_id === termId,
  );
  const availability = availabilityQuery.data?.items ?? [];
  const teacherNames = new Map(
    teachers.map((teacher) => [
      teacher.id,
      `${teacher.last_name}, ${teacher.first_name}`,
    ]),
  );
  const termCodes = new Map(terms.map((term) => [term.id, term.code]));
  const callCodes = new Map(calls.map((call) => [call.id, call.code]));

  async function saveAcademicState(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!academicState) return;
    setStateBusy(true);
    setStateError(null);
    setStateNotice(null);
    try {
      await updateStudentAcademicState(effectiveStudentId, {
        state,
        reason: reason.trim(),
        version: academicState.version,
      });
      setStateNotice(t("people.policy.stateSaved"));
      await queryClient.invalidateQueries({
        queryKey: ["people-policy", "academic-state", effectiveStudentId],
      });
    } catch (caught) {
      setStateError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("people.policy.saveFailed")),
      );
    } finally {
      setStateBusy(false);
    }
  }

  async function createAvailability(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!teacherId || !termId) return;
    setAvailabilityBusy(true);
    setAvailabilityError(null);
    setAvailabilityNotice(null);
    try {
      await createTeacherAvailability({
        teacher_id: teacherId,
        term_id: termId,
        defence_call_id: callId || undefined,
        reason_category: availabilityReason,
        capacity_factor: capacity ? Number(capacity) : undefined,
        private_note: privateNote.trim() || undefined,
      });
      setAvailabilityNotice(t("people.policy.availabilityCreated"));
      setPrivateNote("");
      setCapacity("");
      await queryClient.invalidateQueries({
        queryKey: ["people-policy", "availability"],
      });
    } catch (caught) {
      setAvailabilityError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("people.policy.saveFailed")),
      );
    } finally {
      setAvailabilityBusy(false);
    }
  }

  async function cancelAvailability(item: TeacherAvailability) {
    setAvailabilityBusy(true);
    setAvailabilityError(null);
    setAvailabilityNotice(null);
    try {
      await updateTeacherAvailability(item.id, {
        status: "CANCELLED",
        version: item.version,
      });
      setAvailabilityNotice(t("people.policy.availabilityCancelled"));
      await queryClient.invalidateQueries({
        queryKey: ["people-policy", "availability"],
      });
    } catch (caught) {
      setAvailabilityError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("people.policy.saveFailed")),
      );
    } finally {
      setAvailabilityBusy(false);
    }
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("people.policy.eyebrow")}</p>
            <h2>{t("people.policy.title")}</h2>
            <p className="panel-note-copy">{t("people.policy.lede")}</p>
          </div>
        </div>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h3>{t("people.policy.academicTitle")}</h3>
            <p className="panel-note-copy">{t("people.policy.academicLede")}</p>
          </div>
        </div>
        {studentsQuery.isError ? <ProblemAlert error={studentsQuery.error} /> : null}
        {stateQuery.isError ? <ProblemAlert error={stateQuery.error} /> : null}
        {stateError ? <ProblemAlert error={stateError} message={t("people.policy.saveFailed")} /> : null}
        {stateNotice ? <p className="form-success" role="status">{stateNotice}</p> : null}
        <div className="form-stack">
          <label>
            <span>{t("people.policy.student")}</span>
            <select
              value={effectiveStudentId}
              onChange={(event) => setStudentId(event.target.value)}
            >
              {students.map((student) => (
                <option key={student.id} value={student.id}>
                  {studentLabel(student)} · {student.email}
                </option>
              ))}
            </select>
          </label>
          {selectedStudent && academicState ? (
            <>
              <dl className="facts">
                <div>
                  <dt>{t("people.policy.currentState")}</dt>
                  <dd>{t(STATE_OPTIONS.find((item) => item.value === academicState.state)?.key ?? "people.policy.state.enrolled")}</dd>
                </div>
                <div>
                  <dt>{t("people.policy.version")}</dt>
                  <dd>{academicState.version}</dd>
                </div>
              </dl>
              <form className="form-stack" onSubmit={(event) => void saveAcademicState(event)}>
                <label>
                  <span>{t("people.policy.stateField")}</span>
                  <select
                    value={state}
                    onChange={(event) => setState(event.target.value as StudentAcademicStatus)}
                  >
                    {STATE_OPTIONS.map((option) => (
                      <option key={option.value} value={option.value}>
                        {t(option.key)}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  <span>{t("people.policy.reason")}</span>
                  <textarea
                    rows={3}
                    value={reason}
                    maxLength={2000}
                    required
                    onChange={(event) => setReason(event.target.value)}
                  />
                </label>
                <div>
                  <button className="button" type="submit" disabled={stateBusy}>
                    {stateBusy ? t("common.saving") : t("common.save")}
                  </button>
                </div>
              </form>
            </>
          ) : (
            <p className="panel-note-copy">{t("people.policy.noStudent")}</p>
          )}
        </div>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h3>{t("people.policy.availabilityTitle")}</h3>
            <p className="panel-note-copy">{t("people.policy.availabilityLede")}</p>
          </div>
        </div>
        {availabilityError ? (
          <ProblemAlert error={availabilityError} message={t("people.policy.saveFailed")} />
        ) : null}
        {availabilityNotice ? <p className="form-success" role="status">{availabilityNotice}</p> : null}
        {availabilityQuery.isError ? <ProblemAlert error={availabilityQuery.error} /> : null}
        {availability.length === 0 ? (
          <p className="panel-note-copy">{t("people.policy.noAvailability")}</p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("people.policy.teacher")}</th>
                  <th>{t("people.policy.term")}</th>
                  <th>{t("people.policy.call")}</th>
                  <th>{t("people.policy.reasonCategory")}</th>
                  <th>{t("people.policy.capacity")}</th>
                  <th>{t("people.policy.status")}</th>
                  <th>{t("people.policy.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {availability.map((item) => (
                  <tr key={item.id}>
                    <td>{teacherNames.get(item.teacher_id) ?? item.teacher_id}</td>
                    <td>{termCodes.get(item.term_id) ?? item.term_code}</td>
                    <td>{item.defence_call_id ? callCodes.get(item.defence_call_id) ?? item.defence_call_code : t("common.none")}</td>
                    <td>{t(REASON_OPTIONS.find((option) => option.value === item.reason_category)?.key ?? "people.policy.reason.other")}</td>
                    <td>{item.capacity_factor}</td>
                    <td>{item.status === "ACTIVE" ? t("common.statusActive") : t("people.policy.cancelled")}</td>
                    <td>
                      {item.status === "ACTIVE" ? (
                        <button
                          className="button button-secondary"
                          type="button"
                          disabled={availabilityBusy}
                          onClick={() => void cancelAvailability(item)}
                        >
                          {t("people.policy.cancelAction")}
                        </button>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <form className="form-stack" onSubmit={(event) => void createAvailability(event)}>
          <div className="form-grid">
            <label>
              <span>{t("people.policy.teacher")}</span>
              <select value={teacherId} onChange={(event) => setTeacherId(event.target.value)} required>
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
              <select value={callId} onChange={(event) => setCallId(event.target.value)}>
                <option value="">{t("people.policy.wholeTerm")}</option>
                {calls.map((call) => (
                  <option key={call.id} value={call.id}>
                    {call.code} — {call.name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>{t("people.policy.reasonCategory")}</span>
              <select
                value={availabilityReason}
                onChange={(event) => setAvailabilityReason(event.target.value as TeacherAvailabilityReason)}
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
          </div>
          <label>
            <span>{t("people.policy.privateNote")}</span>
            <textarea
              rows={2}
              value={privateNote}
              maxLength={2000}
              onChange={(event) => setPrivateNote(event.target.value)}
            />
          </label>
          <div>
            <button className="button" type="submit" disabled={availabilityBusy}>
              {availabilityBusy ? t("common.saving") : t("people.policy.createAction")}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
