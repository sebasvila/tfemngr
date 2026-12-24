import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";

import type { components } from "../api/schema";
import { ConfirmDialog } from "../components/ConfirmDialog";
import { ProblemAlert } from "../components/ProblemAlert";
import { SearchableCombobox, type SearchableOption } from "../components/SearchableCombobox";
import { SelectField } from "../components/SelectField";
import { TextAreaField } from "../components/TextAreaField";
import { ACCESS_REASON_MIN_CHARS, PARAGRAPH_MAX_CHARS } from "../forms/textLimits";
import { Tabs } from "../components/Tabs";
import { tabPanelProps } from "../components/tabIds";
import { LocalizedError } from "../errors";
import {
  getStudentTopicRequestAccess,
  listCallsForPolicy,
  listStudentsForPolicy,
  listTeacherAvailability,
  listTermsForPolicy,
  updateStudentTopicRequestAccess,
  updateTeacherAvailability,
} from "../features/peoplePolicy/api";
import { useI18n } from "../i18n";
import { formatDecimal, formatSchoolDateTime } from "../i18n/format";
import { AvailabilityDrawer } from "./peoplePolicy/AvailabilityDrawer";
import {
  ACCESS_OPTIONS,
  accessKey,
  reasonKey,
  type TopicRequestAccessStatus,
} from "./peoplePolicy/options";

type TopicRequestAccess =
  components["schemas"]["StudentTopicRequestAccessRead"];
type Student = components["schemas"]["StudentRead"];
type TeacherAvailability =
  components["schemas"]["TeacherAvailabilityExclusionRead"];
type PolicyTab = "topicRequests" | "availability";

function studentLabel(student: components["schemas"]["StudentRead"]): string {
  return `${student.last_name}, ${student.first_name}`;
}

function studentOption(student: Student): SearchableOption {
  return {
    id: student.id,
    label: studentLabel(student),
    secondary: student.email,
  };
}

export function PeoplePolicyPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const [tab, setTab] = useState<PolicyTab>(() =>
    searchParams.get("tab") === "availability" ? "availability" : "topicRequests",
  );

  const studentRecords = useRef(new Map<string, Student>());
  const [studentSelection, setStudentSelection] = useState<
    Student | null | undefined
  >(undefined);
  const [accessDraft, setAccessDraft] =
    useState<TopicRequestAccessStatus | null>(null);
  const [reason, setReason] = useState("");
  const [reasonError, setReasonError] = useState<string | null>(null);
  const [stateBusy, setStateBusy] = useState(false);
  const [stateError, setStateError] = useState<Error | null>(null);
  const [stateNotice, setStateNotice] = useState<string | null>(null);
  const [confirmingBlock, setConfirmingBlock] = useState(false);

  const [availabilityBusy, setAvailabilityBusy] = useState(false);
  const [availabilityError, setAvailabilityError] = useState<Error | null>(null);
  const [availabilityNotice, setAvailabilityNotice] = useState<string | null>(
    null,
  );
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [cancelTarget, setCancelTarget] = useState<TeacherAvailability | null>(
    null,
  );

  const studentsSeedQuery = useQuery({
    queryKey: ["people-policy", "student-default"],
    queryFn: () => listStudentsForPolicy({ limit: 1, offset: 0 }),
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

  const initialStudent = studentsSeedQuery.data?.items[0] ?? null;
  const selectedStudent = studentSelection === undefined ? initialStudent : studentSelection;
  const terms = termsQuery.data?.items ?? [];
  const calls = callsQuery.data?.items ?? [];
  const availability: TeacherAvailability[] =
    availabilityQuery.data?.items ?? [];

  const effectiveStudentId = selectedStudent?.id ?? "";
  const stateQuery = useQuery({
    queryKey: ["people-policy", "topic-request-access", effectiveStudentId],
    queryFn: () => getStudentTopicRequestAccess(effectiveStudentId),
    enabled: Boolean(effectiveStudentId),
  });
  const topicRequestAccess: TopicRequestAccess | undefined = stateQuery.data;
  const accessStatus =
    accessDraft ?? topicRequestAccess?.status ?? "ALLOWED";

  useEffect(() => {
    setAccessDraft(null);
    setReason("");
    setReasonError(null);
    setConfirmingBlock(false);
  }, [effectiveStudentId]);

  useEffect(() => {
    const nextTab: PolicyTab =
      searchParams.get("tab") === "availability" ? "availability" : "topicRequests";
    setTab((current) => (current === nextTab ? current : nextTab));
  }, [searchParams]);

  function changeTab(next: PolicyTab) {
    setTab(next);
    const nextParams = new URLSearchParams(searchParams);
    if (next === "topicRequests") {
      nextParams.delete("tab");
    } else {
      nextParams.set("tab", next);
    }
    setSearchParams(nextParams, { replace: true });
  }

  async function saveTopicRequestAccess() {
    if (!topicRequestAccess) return;
    const validation = reason.trim().length < ACCESS_REASON_MIN_CHARS
      ? t("form.minCharacters", { min: ACCESS_REASON_MIN_CHARS })
      : null;
    setReasonError(validation);
    if (validation) return;
    setStateBusy(true);
    setStateError(null);
    setStateNotice(null);
    try {
      const updated = await updateStudentTopicRequestAccess(effectiveStudentId, {
        status: accessStatus,
        reason: reason.trim(),
        version: topicRequestAccess.version,
      });
      queryClient.setQueryData(
        ["people-policy", "topic-request-access", effectiveStudentId],
        updated,
      );
      setAccessDraft(null);
      setStateNotice(t("people.policy.accessSaved"));
      setReason("");
      setConfirmingBlock(false);
    } catch (caught) {
      setStateError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("people.policy.accessSaveFailed")),
      );
    } finally {
      setStateBusy(false);
    }
  }

  function submitTopicRequestAccess(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!topicRequestAccess) return;
    if (accessStatus === "BLOCKED" && topicRequestAccess.status !== "BLOCKED") {
      setConfirmingBlock(true);
      return;
    }
    void saveTopicRequestAccess();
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

  async function searchStudents(query: string) {
    const result = await listStudentsForPolicy({
      search: query,
      limit: 20,
      offset: 0,
    });
    for (const item of result.items) {
      studentRecords.current.set(item.id, item);
    }
    return {
      items: result.items.map(studentOption),
      total: result.total,
    };
  }

  const createDisabled =
    termsQuery.isLoading ||
    terms.length === 0;
  const cancelTeacher = cancelTarget
    ? `${cancelTarget.teacher_last_name}, ${cancelTarget.teacher_first_name}`
    : "";
  const cancelPeriod = cancelTarget
    ? `${cancelTarget.term_code} · ${
        cancelTarget.defence_call_code ?? t("people.policy.wholeTerm")
      }`
    : "";
  const accessHistory = topicRequestAccess?.history ?? [];

  return (
    <div className="page-stack">
      <Tabs
        id="people-policy"
        label={t("people.policy.tabsLabel")}
        value={tab}
        onChange={changeTab}
        items={[
          { value: "topicRequests", label: t("people.policy.tabTopicRequests") },
          { value: "availability", label: t("people.policy.tabAvailability") },
        ]}
      />

      {tab === "topicRequests" ? (
        <div {...tabPanelProps("people-policy", "topicRequests")}>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <p className="panel-kicker">{t("people.policy.eyebrow")}</p>
                <h2>{t("people.policy.topicRequestTitle")}</h2>
                <p className="panel-note-copy">{t("people.policy.topicRequestLede")}</p>
              </div>
            </div>
            {studentsSeedQuery.isError ? (
              <ProblemAlert error={studentsSeedQuery.error} />
            ) : null}
            {stateQuery.isError ? <ProblemAlert error={stateQuery.error} /> : null}
            {stateError ? (
              <ProblemAlert
                error={stateError}
                message={t("people.policy.accessSaveFailed")}
              />
            ) : null}
            {stateNotice ? (
              <p className="form-success" role="status">
                {stateNotice}
              </p>
            ) : null}
            <div className="form-stack">
              <SearchableCombobox
                id="policy-student"
                label={t("people.policy.student")}
                requirement="required"
                value={effectiveStudentId}
                selectedOption={selectedStudent ? studentOption(selectedStudent) : null}
                onChange={(option) => {
                  if (!option) {
                    setStudentSelection(null);
                    return;
                  }
                  setStudentSelection(studentRecords.current.get(option.id) ?? null);
                }}
                search={searchStudents}
                placeholder={t("common.combobox.searchPlaceholder")}
                disabled={studentsSeedQuery.isPending}
              />
              {studentsSeedQuery.isPending ? (
                <p className="loading-line" role="status">
                  {t("common.loading")}
                </p>
              ) : !selectedStudent ? (
                <p className="panel-note-copy">{t("people.policy.noStudent")}</p>
              ) : stateQuery.isPending ? (
                <p className="loading-line" role="status">
                  {t("common.loading")}
                </p>
              ) : topicRequestAccess ? (
                <>
                  <div className="form-stack">
                    <p className="panel-note-copy">
                      <strong>{t("people.policy.currentAccess")}:</strong>{" "}
                      {t(accessKey(topicRequestAccess.status))}
                    </p>
                    <p className="field-help">
                      {t("people.policy.sinceDate", {
                        date: formatSchoolDateTime(
                          topicRequestAccess.effective_at,
                          locale,
                        ),
                      })}
                    </p>
                    {topicRequestAccess.reason ? (
                      <p className="field-help readonly-text">
                        {t("people.policy.accessReason", {
                          reason: topicRequestAccess.reason,
                        })}
                      </p>
                    ) : null}
                    {topicRequestAccess.updated_by_name ? (
                      <p className="field-help">
                        {t("people.policy.changedBy", {
                          name: topicRequestAccess.updated_by_name,
                        })}
                      </p>
                    ) : null}
                  </div>
                  <form
                    className="form-stack"
                    onSubmit={submitTopicRequestAccess}
                  >
                    <SelectField
                      label={t("people.policy.accessField")}
                      requirement="required"
                      value={accessStatus}
                      onChange={(event) =>
                        setAccessDraft(event.target.value as TopicRequestAccessStatus)
                      }
                      options={ACCESS_OPTIONS.map((option) => ({
                        value: option.value,
                        label: t(option.key),
                      }))}
                    />
                    {accessStatus !== topicRequestAccess.status ? (
                      <p className="field-help">
                        {t("people.policy.savedAccess", {
                          access: t(accessKey(topicRequestAccess.status)),
                        })}
                      </p>
                    ) : null}
                    <TextAreaField
                      id="topic-access-reason"
                      label={t("people.policy.reason")}
                      requirement="required"
                      value={reason}
                      onChange={(value) => {
                        setReason(value);
                        if (reasonError) {
                          setReasonError(
                            value.trim().length < ACCESS_REASON_MIN_CHARS
                              ? t("form.minCharacters", {
                                  min: ACCESS_REASON_MIN_CHARS,
                                })
                              : null,
                          );
                        }
                      }}
                      onBlur={(value) =>
                        setReasonError(
                          value.trim().length < ACCESS_REASON_MIN_CHARS
                            ? t("form.minCharacters", {
                                min: ACCESS_REASON_MIN_CHARS,
                              })
                            : null,
                        )
                      }
                      maxLength={PARAGRAPH_MAX_CHARS}
                      minLength={ACCESS_REASON_MIN_CHARS}
                      rows={4}
                      help={t("form.minCharacters", { min: ACCESS_REASON_MIN_CHARS })}
                      error={reasonError}
                      errorId="topic-access-reason-error"
                    />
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
                  <div>
                    <h3>{t("people.policy.historyTitle")}</h3>
                    {accessHistory.length === 0 ? (
                      <p className="empty-state">
                        {t("people.policy.historyEmpty")}
                      </p>
                    ) : (
                      <div className="table-wrap">
                        <table className="data-table">
                          <thead>
                            <tr>
                              <th>{t("people.policy.historyDate")}</th>
                              <th>{t("people.policy.historyAccess")}</th>
                              <th>{t("people.policy.historyReason")}</th>
                              <th>{t("people.policy.historyActor")}</th>
                            </tr>
                          </thead>
                          <tbody>
                            {accessHistory.map((entry, index) => (
                              <tr key={`${entry.changed_at}-${index}`}>
                                <td>
                                  {formatSchoolDateTime(entry.changed_at, locale)}
                                </td>
                                <td>{t(accessKey(entry.status))}</td>
                                <td><span className="readonly-inline">{entry.reason}</span></td>
                                <td>{entry.changed_by_name ?? "—"}</td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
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
                          {formatDecimal(item.capacity_factor, locale, 2)}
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
          terms={terms}
          calls={calls}
          availability={availability}
          onClose={() => setDrawerOpen(false)}
          onSaved={refreshAvailabilityAfterCreate}
        />
      ) : null}

      {confirmingBlock && topicRequestAccess && selectedStudent ? (
        <ConfirmDialog
          title={t("people.policy.confirmBlockTitle", {
            student: studentLabel(selectedStudent),
          })}
          description={t("people.policy.confirmBlockBody")}
          confirmLabel={t("people.policy.confirmBlockAction")}
          busy={stateBusy}
          onConfirm={() => void saveTopicRequestAccess()}
          onCancel={() => setConfirmingBlock(false)}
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
