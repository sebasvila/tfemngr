import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";

import type { components } from "../api/schema";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { ProblemAlert } from "../components/ProblemAlert";
import { Tabs } from "../components/Tabs";
import { tabPanelProps } from "../components/tabIds";
import { LocalizedError } from "../errors";
import {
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
import { AvailabilityDrawer } from "./peoplePolicy/AvailabilityDrawer";
import {
  STATE_OPTIONS,
  reasonKey,
  type StudentAcademicStatus,
} from "./peoplePolicy/options";

type AcademicState = components["schemas"]["StudentAcademicStateRead"];
type TeacherAvailability =
  components["schemas"]["TeacherAvailabilityExclusionRead"];
type PolicyTab = "academic" | "availability";

function studentLabel(student: components["schemas"]["StudentRead"]): string {
  return `${student.last_name}, ${student.first_name}`;
}

export function PeoplePolicyPage() {
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const [tab, setTab] = useState<PolicyTab>(() =>
    searchParams.get("tab") === "availability" ? "availability" : "academic",
  );

  const [studentId, setStudentId] = useState("");
  const [state, setState] = useState<StudentAcademicStatus>("ENROLLED");
  const [reason, setReason] = useState("");
  const [stateBusy, setStateBusy] = useState(false);
  const [stateError, setStateError] = useState<Error | null>(null);
  const [stateNotice, setStateNotice] = useState<string | null>(null);

  const [availabilityBusy, setAvailabilityBusy] = useState(false);
  const [availabilityError, setAvailabilityError] = useState<Error | null>(null);
  const [availabilityNotice, setAvailabilityNotice] = useState<string | null>(
    null,
  );
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [cancelTarget, setCancelTarget] = useState<TeacherAvailability | null>(
    null,
  );

  const studentsQuery = useQuery({
    queryKey: ["people-policy", "students"],
    queryFn: listStudentsForPolicy,
  });
  const teachersQuery = useQuery({
    queryKey: ["people-policy", "teachers"],
    queryFn: () => listTeachersForPolicy(),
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
  const teachers = teachersQuery.data?.items ?? [];
  const terms = termsQuery.data?.items ?? [];
  const calls = callsQuery.data?.items ?? [];
  const availability: TeacherAvailability[] =
    availabilityQuery.data?.items ?? [];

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

  useEffect(() => {
    const nextTab: PolicyTab =
      searchParams.get("tab") === "availability" ? "availability" : "academic";
    setTab((current) => (current === nextTab ? current : nextTab));
  }, [searchParams]);

  function changeTab(next: PolicyTab) {
    setTab(next);
    const nextParams = new URLSearchParams(searchParams);
    if (next === "academic") {
      nextParams.delete("tab");
    } else {
      nextParams.set("tab", next);
    }
    setSearchParams(nextParams, { replace: true });
  }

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
          : new LocalizedError(t("people.policy.stateSaveFailed")),
      );
    } finally {
      setStateBusy(false);
    }
  }

  async function refreshAvailabilityAfterCreate() {
    await queryClient.invalidateQueries({
      queryKey: ["people-policy", "availability"],
    });
    setAvailabilityNotice(t("people.policy.availabilityCreated"));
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
          : new LocalizedError(t("people.policy.availabilityCancelFailed")),
      );
    } finally {
      setAvailabilityBusy(false);
      setCancelTarget(null);
    }
  }

  const createDisabled =
    teachersQuery.isLoading ||
    termsQuery.isLoading ||
    teachers.length === 0 ||
    terms.length === 0;
  const cancelTeacher = cancelTarget
    ? `${cancelTarget.teacher_last_name}, ${cancelTarget.teacher_first_name}`
    : "";
  const cancelPeriod = cancelTarget
    ? `${cancelTarget.term_code} · ${
        cancelTarget.defence_call_code ?? t("people.policy.wholeTerm")
      }`
    : "";

  return (
    <div className="page-stack">
      <Tabs
        id="people-policy"
        label={t("people.policy.tabsLabel")}
        value={tab}
        onChange={changeTab}
        items={[
          { value: "academic", label: t("people.policy.tabAcademic") },
          { value: "availability", label: t("people.policy.tabAvailability") },
        ]}
      />

      {tab === "academic" ? (
        <div {...tabPanelProps("people-policy", "academic")}>
          <section className="panel">
            {studentsQuery.isError ? (
              <ProblemAlert error={studentsQuery.error} />
            ) : null}
            {stateQuery.isError ? <ProblemAlert error={stateQuery.error} /> : null}
            {stateError ? (
              <ProblemAlert
                error={stateError}
                message={t("people.policy.stateSaveFailed")}
              />
            ) : null}
            {stateNotice ? (
              <p className="form-success" role="status">
                {stateNotice}
              </p>
            ) : null}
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
              {studentsQuery.isPending ? (
                <p className="loading-line" role="status">
                  {t("common.loading")}
                </p>
              ) : !selectedStudent ? (
                <p className="panel-note-copy">{t("people.policy.noStudent")}</p>
              ) : stateQuery.isPending ? (
                <p className="loading-line" role="status">
                  {t("common.loading")}
                </p>
              ) : academicState ? (
                <>
                  <form
                    className="form-stack"
                    onSubmit={(event) => void saveAcademicState(event)}
                  >
                    <label>
                      <span>{t("people.policy.stateField")}</span>
                      <select
                        value={state}
                        onChange={(event) =>
                          setState(event.target.value as StudentAcademicStatus)
                        }
                      >
                        {STATE_OPTIONS.map((option) => (
                          <option key={option.value} value={option.value}>
                            {t(option.key)}
                          </option>
                        ))}
                      </select>
                    </label>
                    {state !== academicState.state ? (
                      <p className="field-help">
                        {t("people.policy.savedState", {
                          state: t(
                            STATE_OPTIONS.find(
                              (option) => option.value === academicState.state,
                            )?.key ?? "people.policy.state.enrolled",
                          ),
                        })}
                      </p>
                    ) : null}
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
                      <button
                        className="button"
                        type="submit"
                        disabled={stateBusy}
                      >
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
        </div>
      ) : (
        <div {...tabPanelProps("people-policy", "availability")}>
          <section className="panel">
            <div className="panel-heading">
              <p className="panel-note-copy">
                {t("people.policy.availabilityLede")}
              </p>
              <div className="panel-heading-actions">
                <button
                  className="button"
                  type="button"
                  disabled={createDisabled}
                  onClick={() => setDrawerOpen(true)}
                >
                  {t("people.policy.createAction")}
                </button>
              </div>
            </div>
            {availabilityError ? (
              <ProblemAlert
                error={availabilityError}
                message={t("people.policy.availabilityCancelFailed")}
              />
            ) : null}
            {availabilityNotice ? (
              <p className="form-success" role="status">
                {availabilityNotice}
              </p>
            ) : null}
            {availabilityQuery.isError ? (
              <ProblemAlert error={availabilityQuery.error} />
            ) : null}
            {availabilityQuery.isPending ? (
              <p className="loading-line" role="status">
                {t("common.loading")}
              </p>
            ) : availability.length === 0 ? (
              <p className="empty-state">
                {t("people.policy.noAvailability")}
              </p>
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
                        <td data-label={t("people.policy.teacher")}>
                          {item.teacher_last_name}, {item.teacher_first_name}
                        </td>
                        <td data-label={t("people.policy.term")}>
                          {item.term_code}
                        </td>
                        <td data-label={t("people.policy.call")}>
                          {item.defence_call_code ?? t("people.policy.wholeTerm")}
                        </td>
                        <td data-label={t("people.policy.reasonCategory")}>
                          {t(reasonKey(item.reason_category))}
                        </td>
                        <td data-label={t("people.policy.capacity")}>
                          {item.capacity_factor}
                        </td>
                        <td data-label={t("people.policy.status")}>
                          {item.status === "ACTIVE"
                            ? t("common.statusActive")
                            : t("people.policy.cancelled")}
                        </td>
                        <td
                          data-label={t("people.policy.actions")}
                          className="row-actions-cell"
                        >
                          {item.status === "ACTIVE" ? (
                            <button
                              className="button button-small button-danger"
                              type="button"
                              disabled={availabilityBusy}
                              onClick={() => setCancelTarget(item)}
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
          </section>
        </div>
      )}

      {drawerOpen ? (
        <AvailabilityDrawer
          teachers={teachers}
          terms={terms}
          calls={calls}
          availability={availability}
          onClose={() => setDrawerOpen(false)}
          onSaved={refreshAvailabilityAfterCreate}
        />
      ) : null}

      {cancelTarget ? (
        <ConfirmDialog
          title={t("people.policy.cancelExclusionTitle")}
          description={t("people.policy.cancelExclusionBody", {
            teacher: cancelTeacher,
            period: cancelPeriod,
          })}
          confirmLabel={t("people.policy.cancelExclusionConfirm")}
          busy={availabilityBusy}
          onConfirm={() => void cancelAvailability(cancelTarget)}
          onCancel={() => setCancelTarget(null)}
        />
      ) : null}
    </div>
  );
}
