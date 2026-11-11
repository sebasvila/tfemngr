import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, type KeyboardEvent, useRef, useState } from "react";
import { Link, Navigate, useSearchParams } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { ConfidentialityBadge } from "../../components/ConfidentialityBadge";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { MarkdownText } from "../../components/MarkdownText";
import { markdownExcerpt } from "../../components/markdown";
import { ProblemAlert } from "../../components/ProblemAlert";
import { RowMenu } from "../../components/RowMenu";
import { useDialogFocus } from "../../components/useDialogFocus";
import { StatusBadge } from "../../components/StatusBadge";
import { LocalizedError } from "../../errors";
import { useI18n } from "../../i18n";
import type { TranslationKey } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { ResourceTable } from "../foundation/shared";

type Topic = components["schemas"]["TopicRead"];
type TopicFormOptions = components["schemas"]["TopicFormOptions"];
type TopicRequest = components["schemas"]["TopicRequestRead"];
type ConfidentialityReason = components["schemas"]["ConfidentialityReason"];
type ThesisModality = components["schemas"]["ThesisModality"];

type Mode = "teacher" | "student";

const REASONS: ConfidentialityReason[] = [
  "NON_ANONYMIZABLE_PERSONAL_DATA",
  "CONFIDENTIAL_INDUSTRY_CONTRACT",
  "INVENTION_OR_PATENT",
];

const REQUEST_STATE_REASON: Record<TopicRequest["status"], TranslationKey> = {
  PENDING: "tfe.student.requestPendingReason",
  ACCEPTED: "tfe.student.requestAcceptedReason",
  REJECTED: "tfe.student.requestRejectedReason",
  CANCELLED: "tfe.student.requestWithdrawnReason",
};

type TopicFormState = {
  title: string;
  abstract: string;
  modality: ThesisModality;
  main_area_id: string;
  secondary_area_id: string;
  degree_ids: string[];
  coadvisor_teacher_id: string;
  coadvisor_external_person_id: string;
  external_advisor_id: string;
};

function emptyTopicForm(options: TopicFormOptions | undefined): TopicFormState {
  return {
    title: "",
    abstract: "",
    modality: "A",
    main_area_id: options?.areas[0]?.id ?? "",
    secondary_area_id: "",
    degree_ids: [],
    coadvisor_teacher_id: "",
    coadvisor_external_person_id: "",
    external_advisor_id: "",
  };
}

function topicToForm(topic: Topic): TopicFormState {
  return {
    title: topic.title,
    abstract: topic.abstract,
    modality: topic.modality,
    main_area_id: topic.main_area.id,
    secondary_area_id: topic.secondary_area?.id ?? "",
    degree_ids: topic.degrees.map((degree) => degree.id),
    coadvisor_teacher_id: topic.coadvisor?.teacher_id ?? "",
    coadvisor_external_person_id: topic.coadvisor?.external_person_id ?? "",
    external_advisor_id: topic.external_advisor?.external_person_id ?? "",
  };
}

type TopicDraft =
  | { kind: "new" }
  | { kind: "edit"; topic: Topic }
  | { kind: "prefill"; topic: Topic };

function copyToForm(topic: Topic): TopicFormState {
  const base = topicToForm(topic);
  return {
    ...base,
    coadvisor_teacher_id: topic.coadvisor?.teacher_id ?? "",
    coadvisor_external_person_id: topic.coadvisor?.external_person_id ?? "",
    external_advisor_id: topic.external_advisor?.external_person_id ?? "",
  };
}

function initialFormState(draft: TopicDraft, options: TopicFormOptions): TopicFormState {
  if (draft.kind === "new") return emptyTopicForm(options);
  if (draft.kind === "edit") return topicToForm(draft.topic);
  return copyToForm(draft.topic);
}

function TopicFormDrawer({
  draft,
  options,
  onClose,
  onSaved,
}: {
  draft: TopicDraft;
  options: TopicFormOptions;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const { t } = useI18n();
  const containerRef = useRef<HTMLElement>(null);
  useDialogFocus({ active: true, containerRef, onClose });
  const [values, setValues] = useState<TopicFormState>(() => initialFormState(draft, options));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [degreeError, setDegreeError] = useState(false);

  function setField<K extends keyof TopicFormState>(name: K, value: TopicFormState[K]) {
    setValues((current) => ({ ...current, [name]: value }));
  }

  function toggleDegree(degreeId: string) {
    setDegreeError(false);
    const selectedDegree = options.degrees.find((degree) => degree.id === degreeId);
    if (selectedDegree?.kind === "DOUBLE") {
      setValues((current) => ({
        ...current,
        degree_ids: current.degree_ids.includes(degreeId) ? [] : [degreeId],
      }));
      return;
    }
    setValues((current) => {
      const singleDegreeIds = current.degree_ids.filter((id) => {
        const degree = options.degrees.find((item) => item.id === id);
        return degree?.kind === "SINGLE";
      });
      return {
        ...current,
        degree_ids: current.degree_ids.includes(degreeId)
          ? singleDegreeIds.filter((id) => id !== degreeId)
          : [...singleDegreeIds, degreeId],
      };
    });
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (values.degree_ids.length === 0) {
      setDegreeError(true);
      return;
    }
    setBusy(true);
    setError(null);
    try {
      const body = {
        title: values.title.trim(),
        abstract: values.abstract.trim(),
        modality: values.modality,
        main_area_id: values.main_area_id,
        secondary_area_id: values.secondary_area_id || null,
        degree_ids: values.degree_ids,
        coadvisor_teacher_id:
          values.modality === "A" ? values.coadvisor_teacher_id || null : null,
        coadvisor_external_person_id:
          values.modality === "A" ? values.coadvisor_external_person_id || null : null,
        external_advisor_id:
          values.modality === "B" ? values.external_advisor_id || null : null,
      };
      if (draft.kind === "edit") {
        await unwrap(
          await api.PATCH("/api/v1/topics/{topic_id}", {
            params: { path: { topic_id: draft.topic.id } },
            body: { ...body, version: draft.topic.version },
          }),
        );
      } else {
        await unwrap(await api.POST("/api/v1/topics", { body }));
      }
      await onSaved();
      onClose();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.form.saveFailed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="drawer-layer">
      <div className="drawer-scrim" aria-hidden="true" onClick={onClose} />
      <section
        ref={containerRef}
        className="drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="topic-form-title"
      >
        <header className="drawer-head">
          <div>
            <h2 id="topic-form-title">
              {draft.kind === "edit" ? t("tfe.form.editTitle") : t("tfe.form.createTitle")}
            </h2>
            <p>{t("tfe.form.description")}</p>
          </div>
          <button className="drawer-close" type="button" onClick={onClose} aria-label={t("common.close")}>
            ×
          </button>
        </header>
        <form className="drawer-form" onSubmit={(event) => void submit(event)}>
          <div className="drawer-body form-stack">
            {error ? <ProblemAlert error={error} message={t("tfe.form.saveFailed")} /> : null}
            <label>
              <span>{t("tfe.form.title")}</span>
              <input
                value={values.title}
                onChange={(event) => setField("title", event.target.value)}
                required
              />
            </label>
            <label>
              <span>{t("tfe.form.abstract")}</span>
              <textarea
                value={values.abstract}
                onChange={(event) => setField("abstract", event.target.value)}
                required
              />
              <small className="field-help">{t("tfe.form.abstractHint")}</small>
            </label>
            {values.abstract.trim() ? (
              <div className="abstract-form-preview">
                <p className="drawer-section-title">{t("tfe.form.abstractPreview")}</p>
                <MarkdownText source={values.abstract} />
              </div>
            ) : null}
            <div className="form-grid">
              <label>
                <span>{t("tfe.form.modality")}</span>
                <select
                  value={values.modality}
                  onChange={(event) => setField("modality", event.target.value as ThesisModality)}
                >
                  <option value="A">{t("tfe.modality.A")}</option>
                  <option value="B">{t("tfe.modality.B")}</option>
                </select>
              </label>
              <label>
                <span>{t("tfe.form.mainArea")}</span>
                <select
                  value={values.main_area_id}
                  onChange={(event) => setField("main_area_id", event.target.value)}
                  required
                >
                  {options.areas.map((area) => (
                    <option key={area.id} value={area.id}>
                      {area.code} — {area.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                <span>{t("tfe.form.secondaryArea")}</span>
                <select
                  value={values.secondary_area_id}
                  onChange={(event) => setField("secondary_area_id", event.target.value)}
                >
                  <option value="">{t("common.none")}</option>
                  {options.areas.map((area) => (
                    <option key={area.id} value={area.id}>
                      {area.code} — {area.name}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <fieldset
              className="checkbox-panel"
              aria-describedby={degreeError ? "topic-degrees-error" : undefined}
            >
              <legend>{t("tfe.form.degrees")}</legend>
              <div className="checkbox-grid">
                {options.degrees.map((degree) => (
                  <label className="checkbox-row" key={degree.id}>
                    <input
                      type="checkbox"
                      checked={values.degree_ids.includes(degree.id)}
                      onChange={() => toggleDegree(degree.id)}
                    />
                    <span>
                      <strong>{degree.code}</strong>
                      <small>{degree.name}</small>
                    </span>
                  </label>
                ))}
              </div>
              <p className="field-help">{t("tfe.form.degreesHint")}</p>
              {degreeError ? (
                <p className="field-error" id="topic-degrees-error" role="alert">
                  {t("tfe.form.degreesRequired")}
                </p>
              ) : null}
            </fieldset>
            {values.modality === "A" ? (
              <label>
                <span>{t("tfe.form.coadvisor")}</span>
                <select
                  value={
                    values.coadvisor_teacher_id
                      ? `teacher:${values.coadvisor_teacher_id}`
                      : values.coadvisor_external_person_id
                        ? `external:${values.coadvisor_external_person_id}`
                        : ""
                  }
                  onChange={(event) => {
                    const [kind, id = ""] = event.target.value.split(":", 2);
                    setValues((current) => ({
                      ...current,
                      coadvisor_teacher_id: kind === "teacher" ? id : "",
                      coadvisor_external_person_id: kind === "external" ? id : "",
                    }));
                  }}
                >
                  <option value="">{t("common.none")}</option>
                  {options.coadvisor_teachers.length > 0 ? (
                    <optgroup label={t("tfe.form.coadvisorInternalGroup")}>
                      {options.coadvisor_teachers.map((teacher) => (
                        <option key={teacher.id} value={`teacher:${teacher.id}`}>
                          {teacher.display_name} — {teacher.email}
                        </option>
                      ))}
                    </optgroup>
                  ) : null}
                  {options.external_persons.length > 0 ? (
                    <optgroup label={t("tfe.form.coadvisorExternalGroup")}>
                      {options.external_persons.map((person) => (
                        <option key={person.id} value={`external:${person.id}`}>
                          {person.display_name} — {person.organisation}
                        </option>
                      ))}
                    </optgroup>
                  ) : null}
                </select>
                <small className="field-help">{t("tfe.form.coadvisorHint")}</small>
              </label>
            ) : (
              <label>
                <span>{t("tfe.form.externalAdvisor")}</span>
                <select
                  value={values.external_advisor_id}
                  onChange={(event) => setField("external_advisor_id", event.target.value)}
                  required
                >
                  <option value="">{t("common.select")}</option>
                  {options.external_persons.map((person) => (
                    <option key={person.id} value={person.id}>
                      {person.display_name} — {person.organisation}
                    </option>
                  ))}
                </select>
                <small className="field-help">{t("tfe.form.externalAdvisorHint")}</small>
              </label>
            )}
          </div>
          <footer className="drawer-foot">
            <button className="button button-secondary" type="button" onClick={onClose}>
              {t("common.cancel")}
            </button>
            <button className="button" type="submit" disabled={busy}>
              {busy ? t("common.saving") : draft.kind === "edit" ? t("common.save") : t("tfe.form.create")}
            </button>
          </footer>
        </form>
      </section>
    </div>
  );
}

function ConfidentialityDrawer({
  topic,
  onClose,
  onSaved,
}: {
  topic: Topic;
  onClose: () => void;
  onSaved: () => Promise<void>;
}) {
  const { t } = useI18n();
  const containerRef = useRef<HTMLElement>(null);
  useDialogFocus({ active: true, containerRef, onClose });
  const [reason, setReason] = useState<ConfidentialityReason>("CONFIDENTIAL_INDUSTRY_CONTRACT");
  const [justification, setJustification] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await unwrap(
        await api.POST("/api/v1/topics/{topic_id}/confidentiality-requests", {
          params: { path: { topic_id: topic.id } },
          body: { reason, justification: justification.trim() },
        }),
      );
      await onSaved();
      onClose();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.confidentiality.failed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="drawer-layer">
      <div className="drawer-scrim" aria-hidden="true" onClick={onClose} />
      <section
        ref={containerRef}
        className="drawer"
        role="dialog"
        aria-modal="true"
        aria-labelledby="confidentiality-title"
      >
        <header className="drawer-head">
          <div>
            <h2 id="confidentiality-title">{t("tfe.confidentiality.title")}</h2>
            <p>{topic.title}</p>
          </div>
          <button className="drawer-close" type="button" onClick={onClose} aria-label={t("common.close")}>
            ×
          </button>
        </header>
        <form className="drawer-form" onSubmit={(event) => void submit(event)}>
          <div className="drawer-body form-stack">
            {error ? (
              <ProblemAlert
                error={error}
                message={t("tfe.confidentiality.failed")}
              />
            ) : null}
            <label>
              <span>{t("tfe.confidentiality.reason")}</span>
              <select value={reason} onChange={(event) => setReason(event.target.value as ConfidentialityReason)}>
                {REASONS.map((value) => (
                  <option key={value} value={value}>
                    {t(`tfe.confidentiality.reason.${value}` as never)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <span>{t("tfe.confidentiality.justification")}</span>
              <textarea
                value={justification}
                onChange={(event) => setJustification(event.target.value)}
                minLength={10}
                required
              />
            </label>
            <p className="field-help">{t("tfe.confidentiality.help")}</p>
          </div>
          <footer className="drawer-foot">
            <button className="button button-secondary" type="button" onClick={onClose}>
              {t("common.cancel")}
            </button>
            <button className="button" type="submit" disabled={busy}>
              {busy ? t("common.sending") : t("tfe.confidentiality.submit")}
            </button>
          </footer>
        </form>
      </section>
    </div>
  );
}

function TopicSupervisors({ topic }: { topic: Topic }) {
  const { t } = useI18n();
  const { session } = useAuth();
  const ownEmail = session?.user.email.toLowerCase();
  const lines =
    topic.modality === "B"
      ? [
          {
            label: t("tfe.supervisor.TUTOR"),
            name: topic.owner_name,
            email: topic.owner_email,
          },
          ...(topic.external_advisor
            ? [
                {
                  label: t("tfe.supervisor.EXTERNAL_ADVISOR"),
                  name: topic.external_advisor.display_name,
                  email: topic.external_advisor.email,
                },
              ]
            : []),
        ]
      : [
          {
            label: t("tfe.supervisor.ADVISOR"),
            name: topic.owner_name,
            email: topic.owner_email,
          },
          ...(topic.coadvisor
            ? [
                {
                  label: t("tfe.supervisor.CO_ADVISOR"),
                  name: topic.coadvisor.display_name,
                  email: topic.coadvisor.email,
                },
              ]
            : []),
        ];
  return (
    <>
      {lines.map((line) => (
        <span className="cell-subtitle" key={line.label}>
          {line.label}: {line.name}
          {line.email && line.email.toLowerCase() !== ownEmail ? (
            <>
              {" · "}
              <a href={`mailto:${line.email}`}>{line.email}</a>
            </>
          ) : null}
        </span>
      ))}
    </>
  );
}

function AbstractDrawer({ topic, onClose }: { topic: Topic; onClose: () => void }) {
  const { t } = useI18n();
  const containerRef = useRef<HTMLElement>(null);
  useDialogFocus({ active: true, containerRef, onClose });
  return (
    <div className="drawer-layer">
      <div className="drawer-scrim" aria-hidden="true" onClick={onClose} />
      <section
        ref={containerRef}
        className="drawer drawer-wide"
        role="dialog"
        aria-modal="true"
        aria-labelledby="topic-abstract-title"
      >
        <header className="drawer-head">
          <div>
            <p className="panel-kicker">{t("tfe.abstract.kicker")}</p>
            <h2 id="topic-abstract-title">{topic.title}</h2>
            <TopicSupervisors topic={topic} />
            <div className="abstract-confidentiality">
              <ConfidentialityBadge
                status={topic.confidentiality?.status ?? null}
                months={topic.confidentiality?.window_months ?? null}
              />
            </div>
          </div>
          <button
            className="drawer-close"
            type="button"
            onClick={onClose}
            aria-label={t("common.close")}
          >
            ×
          </button>
        </header>
        <div className="drawer-body">
          <MarkdownText source={topic.abstract} />
        </div>
      </section>
    </div>
  );
}

function TeacherTopics() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const [tab, setTab] = useState<"offers" | "assigned">(
    searchParams.get("tab") === "assigned" ? "assigned" : "offers",
  );
  const [draft, setDraft] = useState<TopicDraft | undefined>(undefined);
  const [confidentialityTopic, setConfidentialityTopic] = useState<Topic | null>(null);
  const [abstractTopic, setAbstractTopic] = useState<Topic | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [draftTarget, setDraftTarget] = useState<Topic | null>(null);

  const optionsQuery = useQuery({
    queryKey: ["tfe", "topic-form-options"],
    queryFn: async () => unwrap(await api.GET("/api/v1/topics/form-options")),
  });
  const topicsQuery = useQuery({
    queryKey: ["tfe", "topics"],
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topics", {
          params: { query: { limit: 100, offset: 0 } },
        }),
      ),
  });
  const topics = topicsQuery.data?.items ?? [];
  const options = optionsQuery.data;
  const assignedTopics = topics.filter((topic) => topic.status === "ASSIGNED");
  const offers = topics.filter((topic) => topic.status !== "ASSIGNED");

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["tfe"] });
  }

  async function runAction(topic: Topic, path: "open" | "disable") {
    setBusyId(topic.id);
    setError(null);
    setNotice(null);
    try {
      await unwrap(
        await api.POST(
          path === "open"
            ? "/api/v1/topics/{topic_id}/open"
            : "/api/v1/topics/{topic_id}/disable",
          { params: { path: { topic_id: topic.id } } },
        ),
      );
      setNotice(t(path === "open" ? "tfe.notice.opened" : "tfe.notice.disabled"));
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusyId(null);
    }
  }

  function reuse(topic: Topic) {
    setError(null);
    setNotice(t("tfe.topic.reused"));
    setDraft({ kind: "prefill", topic });
  }

  function thesisStage(topic: Topic) {
    const thesis = topic.thesis;
    if (!thesis) return null;
    if (thesis.status === "CANCELLED") {
      return (
        <>
          <StatusBadge status="CANCELLED" />
          {thesis.registrar_rejection_reason ? (
            <span className="cell-subtitle">
              {t(
                `tfe.registrar.reason.${thesis.registrar_rejection_reason}` as never,
              )}
            </span>
          ) : null}
        </>
      );
    }
    const stageLabel = {
      DRAFT: "tfe.topic.stageDraft",
      AGREED: "tfe.topic.stagePending",
      PENDING_REGISTRAR_INSCRIPTION: "tfe.topic.stagePending",
      INSCRIBED: "tfe.topic.stageInscribed",
      REGISTRAR_INSCRIPTION_REJECTED: "tfe.topic.stagePending",
      CANCELLED: "tfe.topic.stageCancelled",
    }[thesis.status];
    return (
      <StatusBadge
        status={thesis.status}
        label={stageLabel ? t(stageLabel as never) : undefined}
      />
    );
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.teacher.kicker")}</p>
            <p className="panel-note-copy">{t("tfe.teacher.lede")}</p>
          </div>
          <div className="panel-heading-actions">
            <button
              className="button"
              type="button"
              disabled={!options}
              onClick={() => setDraft({ kind: "new" })}
            >
              {t("tfe.teacher.create")}
            </button>
          </div>
        </div>
        <div className="tab-row" role="tablist" aria-label={t("tfe.teacher.tabsLabel")}>
          <button
            className={`tab-link${tab === "offers" ? " is-active" : ""}`}
            type="button"
            role="tab"
            aria-selected={tab === "offers"}
            onClick={() => setTab("offers")}
          >
            {t("tfe.topic.tabOffers")}{" "}
            <span className="muted">{t("tfe.topic.offersCount", { count: offers.length })}</span>
          </button>
          <button
            className={`tab-link${tab === "assigned" ? " is-active" : ""}`}
            type="button"
            role="tab"
            aria-selected={tab === "assigned"}
            onClick={() => setTab("assigned")}
          >
            {t("tfe.topic.tabAssigned")}{" "}
            <span className="muted">
              {t("tfe.topic.assignedCount", { count: assignedTopics.length })}
            </span>
          </button>
        </div>
        {error ? <ProblemAlert error={error} message={t("tfe.actionFailed")} /> : null}
        {topicsQuery.isError ? <ProblemAlert error={topicsQuery.error} /> : null}
        {notice ? <p className="form-success" role="status">{notice}</p> : null}
        {topicsQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}

        {tab === "offers" ? (
          <>
            {!topicsQuery.isPending && offers.length === 0 ? (
              <p className="empty-state">{t("tfe.teacher.empty")}</p>
            ) : null}
            {offers.length > 0 ? (
              <ResourceTable
                responsive
                headers={[
                  t("tfe.column.topic"),
                  t("tfe.column.modality"),
                  t("tfe.column.degrees"),
                  t("tfe.column.status"),
                  t("tfe.column.confidentiality"),
                  t("common.actions"),
                ]}
              >
                {offers.map((topic) => {
                  const isOwner = options?.current_teacher_id === topic.owner_teacher_id;
                  const confidentiality = topic.confidentiality?.status;
                  const canOpen =
                    isOwner && topic.status === "DRAFT" && confidentiality !== "PENDING";
                  const canRequestConfidentiality =
                    isOwner &&
                    topic.status === "DRAFT" &&
                    confidentiality !== "PENDING" &&
                    confidentiality !== "APPROVED";
                  return (
                    <tr key={topic.id}>
                      <td data-label={t("tfe.column.topic")}>
                        <button
                          className="abstract-preview cell-link"
                          type="button"
                          aria-label={t("tfe.abstract.openNamed", { title: topic.title })}
                          title={t("tfe.abstract.open")}
                          onClick={() => setAbstractTopic(topic)}
                        >
                          {topic.title}
                        </button>
                        <TopicSupervisors topic={topic} />
                        {!isOwner ? (
                          <span className="cell-subtitle">{t("tfe.teacher.readOnly")}</span>
                        ) : null}
                        {topic.last_interest_at ? (
                          <span className="cell-subtitle">
                            {t("tfe.topic.lastInterest", {
                              date: formatSchoolDateTime(topic.last_interest_at, locale),
                            })}
                          </span>
                        ) : null}
                      </td>
                      <td data-label={t("tfe.column.modality")}>
                        {t(`tfe.modality.${topic.modality}` as never)}
                      </td>
                      <td data-label={t("tfe.column.degrees")}>
                        {topic.degrees.map((degree) => degree.code).join(" · ")}
                      </td>
                      <td data-label={t("tfe.column.status")}>
                        <StatusBadge status={topic.status} />
                      </td>
                      <td data-label={t("tfe.column.confidentiality")}>
                        <ConfidentialityBadge
                          status={topic.confidentiality?.status ?? null}
                          months={topic.confidentiality?.window_months ?? null}
                        />
                      </td>
                      <td className="row-actions-cell" data-label={t("common.actions")}>
                        <div className="row-actions">
                          {isOwner && topic.status === "DRAFT" ? (
                            <>
                              <button
                                className="button button-small button-secondary"
                                type="button"
                                onClick={() => setDraft({ kind: "edit", topic })}
                              >
                                {t("tfe.action.edit")}
                              </button>
                              {canOpen ? (
                                <button
                                  className="button button-small button-secondary"
                                  type="button"
                                  onClick={() => void runAction(topic, "open")}
                                  disabled={busyId === topic.id}
                                >
                                  {t("tfe.action.open")}
                                </button>
                              ) : null}
                              {canRequestConfidentiality ? (
                                <button
                                  className="button button-small button-secondary"
                                  type="button"
                                  onClick={() => setConfidentialityTopic(topic)}
                                >
                                  {t("tfe.action.confidentiality")}
                                </button>
                              ) : null}
                            </>
                          ) : null}
                          {isOwner && topic.status === "OPEN" ? (
                            <RowMenu label={t("common.moreActionsFor", { name: topic.title })}>
                              <button
                                className="button button-small button-danger"
                                type="button"
                                onClick={() => setDraftTarget(topic)}
                                disabled={busyId === topic.id}
                              >
                                {t("tfe.action.disable")}
                              </button>
                            </RowMenu>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </ResourceTable>
            ) : null}
            {offers.length > 0 ? (
              <p className="panel-note-copy">{t("tfe.topic.assignedHint")}</p>
            ) : null}
          </>
        ) : (
          <>
            <p className="panel-note-copy">{t("tfe.topic.assignedLede")}</p>
            {!topicsQuery.isPending && assignedTopics.length === 0 ? (
              <p className="empty-state">{t("tfe.topic.assignedEmpty")}</p>
            ) : null}
            {assignedTopics.length > 0 ? (
              <ResourceTable
                responsive
                headers={[
                  t("tfe.column.topic"),
                  t("tfe.topic.assignedStudent"),
                  t("tfe.topic.stage"),
                  t("common.actions"),
                ]}
              >
                {assignedTopics.map((topic) => {
                  const thesis = topic.thesis;
                  const owned = options?.current_teacher_id === topic.owner_teacher_id;
                  return (
                    <tr key={topic.id}>
                      <td data-label={t("tfe.column.topic")}>
                        <strong>{topic.title}</strong>
                        <span className="cell-subtitle">
                          {topic.degrees.map((degree) => degree.code).join(" · ")}
                        </span>
                      </td>
                      <td data-label={t("tfe.topic.assignedStudent")}>
                        {thesis?.student_name ?? <span className="muted">—</span>}
                      </td>
                      <td data-label={t("tfe.topic.stage")}>
                        {thesisStage(topic) ?? <span className="muted">—</span>}
                      </td>
                      <td className="row-actions-cell" data-label={t("common.actions")}>
                        <div className="row-actions">
                          {thesis ? (
                            <Link
                              className="button button-small button-secondary"
                              to={`/theses/${thesis.id}?from=assigned`}
                            >
                              {thesis.status === "CANCELLED"
                                ? t("tfe.requests.viewRejectedThesis")
                                : t("tfe.student.openThesis")}
                            </Link>
                          ) : null}
                          {owned ? (
                            <Link
                              className="button button-small button-secondary"
                              to={`/requests?topic=${topic.id}`}
                            >
                              {t("tfe.topic.requests")}
                            </Link>
                          ) : null}
                          {owned &&
                          (thesis?.status === "INSCRIBED" || thesis?.status === "CANCELLED") ? (
                            <button
                              className="button button-small button-secondary"
                              type="button"
                              disabled={!options}
                              onClick={() => reuse(topic)}
                            >
                              {t("tfe.topic.reuse")}
                            </button>
                          ) : null}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </ResourceTable>
            ) : null}
          </>
        )}
      </section>
      {draft !== undefined && options ? (
        <TopicFormDrawer
          key={draft.kind === "edit" ? draft.topic.id : "new-topic"}
          draft={draft}
          options={options}
          onClose={() => setDraft(undefined)}
          onSaved={refresh}
        />
      ) : null}
      {confidentialityTopic ? (
        <ConfidentialityDrawer
          topic={confidentialityTopic}
          onClose={() => {
            setConfidentialityTopic(null);
          }}
          onSaved={refresh}
        />
      ) : null}
      {abstractTopic ? (
        <AbstractDrawer topic={abstractTopic} onClose={() => setAbstractTopic(null)} />
      ) : null}
      {draftTarget ? (
        <ConfirmDialog
          title={t("tfe.topic.confirmDraftTitle", { title: draftTarget.title })}
          description={
            draftTarget.confidentiality?.status === "APPROVED"
              ? `${t("tfe.topic.confirmDraftBody")} ${t("tfe.topic.confirmDraftConfidentiality")}`
              : t("tfe.topic.confirmDraftBody")
          }
          confirmLabel={t("tfe.action.disable")}
          busy={busyId === draftTarget.id}
          onCancel={() => setDraftTarget(null)}
          onConfirm={() => {
            void runAction(draftTarget, "disable").finally(() => setDraftTarget(null));
          }}
        />
      ) : null}
    </div>
  );
}

function StudentTopics() {
  const { t } = useI18n();
  const queryClient = useQueryClient();
  const [busyId, setBusyId] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [abstractTopic, setAbstractTopic] = useState<Topic | null>(null);
  const [requestTarget, setRequestTarget] = useState<Topic | null>(null);
  const [requestSent, setRequestSent] = useState(false);

  const requestsQuery = useQuery({
    queryKey: ["tfe", "student-requests"],
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topic-requests", {
          params: { query: { workspace: "STUDENT", limit: 100, offset: 0 } },
        }),
      ),
  });
  const requests: TopicRequest[] = requestsQuery.data?.items ?? [];
  const activeRequest = requests.find(
    (request) => request.status === "PENDING" || request.status === "ACCEPTED",
  );
  const topicsQuery = useQuery({
    queryKey: ["tfe", "student-topics"],
    enabled: requestsQuery.isSuccess && !activeRequest,
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topics", {
          params: { query: { limit: 100, offset: 0 } },
        }),
      ),
  });
  const topics = topicsQuery.data?.items ?? [];
  const requestByTopic = new Map(
    requests
      .filter((request) => request.closed_reason !== "TOPIC_ASSIGNED_OTHER")
      .map((request) => [request.topic_id, request]),
  );

  async function requestTopic(topic: Topic) {
    setBusyId(topic.id);
    setError(null);
    setNotice(null);
    try {
      await unwrap(
        await api.POST("/api/v1/topics/{topic_id}/requests", {
          params: { path: { topic_id: topic.id } },
        }),
      );
      setNotice(t("tfe.student.requestSent"));
      setRequestSent(true);
      await queryClient.invalidateQueries({ queryKey: ["tfe"] });
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("tfe.actionFailed")));
    } finally {
      setBusyId(null);
    }
  }

  if (requestsQuery.isPending) {
    return (
      <div className="page-stack">
        <p className="loading-line">{t("common.loading")}</p>
      </div>
    );
  }
  if (requestsQuery.isError) {
    return (
      <div className="page-stack">
        <ProblemAlert
          error={requestsQuery.error}
          message={t("tfe.student.loadFailed")}
        />
      </div>
    );
  }
  if (activeRequest) {
    // A request sent from here hides the catalogue, so its confirmation is
    // shown on the requests page instead.
    return (
      <Navigate
        to={activeRequest.thesis_id ? `/theses/${activeRequest.thesis_id}/workspace` : "/requests"}
        replace
        state={requestSent ? { notice: "requestSent" } : undefined}
      />
    );
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.student.kicker")}</p>
            <p className="panel-note-copy">{t("tfe.student.lede")}</p>
          </div>
        </div>
        {error ? (
          <ProblemAlert error={error} message={t("tfe.student.requestFailed")} />
        ) : null}
        {notice ? <p className="form-success" role="status">{notice}</p> : null}
        {topicsQuery.isPending ? <p className="loading-line">{t("common.loading")}</p> : null}
        {!topicsQuery.isPending && topics.length === 0 ? (
          <p className="empty-state">{t("tfe.student.empty")}</p>
        ) : null}
        {topics.length > 0 ? (
          <ResourceTable
                responsive
            headers={[
              t("tfe.column.topic"),
              t("tfe.column.modality"),
              t("tfe.column.degrees"),
              t("tfe.column.confidentiality"),
              t("common.actions"),
            ]}
          >
            {topics.map((topic) => {
              const previousRequest = requestByTopic.get(topic.id);
              return (
                <tr key={topic.id}>
                  <td data-label={t("tfe.column.topic")}>
                    <strong>{topic.title}</strong>
                    <TopicSupervisors topic={topic} />
                    <button
                      className="abstract-preview"
                      type="button"
                      aria-label={t("tfe.abstract.openNamed", { title: topic.title })}
                      title={t("tfe.abstract.open")}
                      onClick={() => setAbstractTopic(topic)}
                    >
                      {markdownExcerpt(topic.abstract)}
                    </button>
                  </td>
                  <td data-label={t("tfe.column.modality")}>{t(`tfe.modality.${topic.modality}` as never)}</td>
                  <td data-label={t("tfe.column.degrees")}>
                    {topic.degrees.map((degree) => degree.code).join(" · ")}
                  </td>
                  <td data-label={t("tfe.column.confidentiality")}>
                    <ConfidentialityBadge
                      status={topic.confidentiality?.status ?? null}
                      months={topic.confidentiality?.window_months ?? null}
                    />
                  </td>
                  <td className="row-actions-cell" data-label={t("common.actions")}>
                    {previousRequest ? (
                      <span className="status-cell">
                        {previousRequest.status === "CANCELLED" ? (
                          <span className="status-badge status-badge-neutral">
                            {t("tfe.student.requestWithdrawn")}
                          </span>
                        ) : (
                          <StatusBadge status={previousRequest.status} />
                        )}
                        <span className="cell-subtitle">
                          {t(REQUEST_STATE_REASON[previousRequest.status])}
                        </span>
                      </span>
                    ) : (
                      <div className="row-actions">
                        <button
                          className="button button-small button-secondary"
                          type="button"
                          disabled={busyId === topic.id}
                          onClick={() => setRequestTarget(topic)}
                        >
                          {busyId === topic.id
                            ? t("tfe.student.requesting")
                            : t("tfe.student.request")}
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              );
            })}
          </ResourceTable>
        ) : null}
      </section>
      {abstractTopic ? (
        <AbstractDrawer topic={abstractTopic} onClose={() => setAbstractTopic(null)} />
      ) : null}
      {requestTarget ? (
        <ConfirmDialog
          title={t("tfe.student.confirmRequestTitle", { title: requestTarget.title })}
          description={t("tfe.student.confirmRequestBody")}
          confirmLabel={t("tfe.student.request")}
          tone="primary"
          busy={busyId === requestTarget.id}
          onCancel={() => setRequestTarget(null)}
          onConfirm={() => {
            void requestTopic(requestTarget).finally(() => setRequestTarget(null));
          }}
        />
      ) : null}
    </div>
  );
}

export function TopicsPage() {
  const { session } = useAuth();
  const { t } = useI18n();
  const roles = session?.user.roles ?? [];
  const canManage = roles.includes("TEACHER");
  const canRequest = roles.includes("STUDENT");
  const [mode, setMode] = useState<Mode>(canManage ? "teacher" : "student");
  const teacherTabRef = useRef<HTMLButtonElement>(null);
  const studentTabRef = useRef<HTMLButtonElement>(null);
  const tabRefs = { teacher: teacherTabRef, student: studentTabRef };

  function selectMode(next: Mode) {
    setMode(next);
    tabRefs[next].current?.focus();
  }

  function onTabKeyDown(event: KeyboardEvent<HTMLDivElement>) {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    if (event.key === "Home") {
      selectMode("teacher");
      return;
    }
    if (event.key === "End") {
      selectMode("student");
      return;
    }
    // Two tabs, so either arrow wraps to the other one.
    selectMode(mode === "teacher" ? "student" : "teacher");
  }

  if (!canManage && !canRequest) {
    return <p className="empty-state">{t("forbidden.detail")}</p>;
  }
  const workspace =
    mode === "teacher" && canManage ? <TeacherTopics /> : <StudentTopics />;
  return (
    <div className="page-stack">
      {canManage && canRequest ? (
        <div
          className="workspace-switcher"
          role="tablist"
          aria-label={t("tfe.workspace")}
          onKeyDown={onTabKeyDown}
        >
          <button
            ref={teacherTabRef}
            id="topics-tab-teacher"
            type="button"
            role="tab"
            aria-selected={mode === "teacher"}
            aria-controls="topics-workspace-panel"
            tabIndex={mode === "teacher" ? 0 : -1}
            onClick={() => setMode("teacher")}
          >
            {t("tfe.mode.teacher")}
          </button>
          <button
            ref={studentTabRef}
            id="topics-tab-student"
            type="button"
            role="tab"
            aria-selected={mode === "student"}
            aria-controls="topics-workspace-panel"
            tabIndex={mode === "student" ? 0 : -1}
            onClick={() => setMode("student")}
          >
            {t("tfe.mode.student")}
          </button>
        </div>
      ) : null}
      {canManage && canRequest ? (
        <div
          id="topics-workspace-panel"
          role="tabpanel"
          aria-labelledby={`topics-tab-${mode}`}
        >
          {workspace}
        </div>
      ) : (
        workspace
      )}
    </div>
  );
}
