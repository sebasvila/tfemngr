import { type FormEvent, useState } from "react";

import { api } from "../../../api/client";
import { unwrap } from "../../../api/request";
import { Drawer } from "../../../components/Drawer";
import { MarkdownText } from "../../../components/MarkdownText";
import { ProblemAlert } from "../../../components/ProblemAlert";
import { LocalizedError } from "../../../errors";
import { useI18n } from "../../../i18n";
import {
  buildTopicFormBody,
  initialFormState,
  type TopicDraft,
  type TopicFormState,
} from "./topicForm";
import type {
  ThesisModality,
  TopicFormOptions,
} from "./topicTypes";

export function TopicFormDrawer({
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
  const [values, setValues] = useState<TopicFormState>(() =>
    initialFormState(draft, options),
  );
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<Error | null>(null);
  const [degreeError, setDegreeError] = useState(false);

  function setField<K extends keyof TopicFormState>(
    name: K,
    value: TopicFormState[K],
  ) {
    setValues((current) => ({ ...current, [name]: value }));
  }

  function toggleDegree(degreeId: string) {
    setDegreeError(false);
    const selectedDegree = options.degrees.find(
      (degree) => degree.id === degreeId,
    );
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
      const body = buildTopicFormBody(values);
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
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("tfe.form.saveFailed")),
      );
    } finally {
      setBusy(false);
    }
  }

  return (
    <Drawer
      titleId="topic-form-title"
      title={
        draft.kind === "edit"
          ? t("tfe.form.editTitle")
          : t("tfe.form.createTitle")
      }
      description={t("tfe.form.description")}
      onClose={onClose}
      onSubmit={(event) => void submit(event)}
      footer={
        <>
          <button
            className="button button-secondary"
            type="button"
            onClick={onClose}
          >
            {t("common.cancel")}
          </button>
          <button className="button" type="submit" disabled={busy}>
            {busy
              ? t("common.saving")
              : draft.kind === "edit"
                ? t("common.save")
                : t("tfe.form.create")}
          </button>
        </>
      }
    >
      {error ? (
        <ProblemAlert error={error} message={t("tfe.form.saveFailed")} />
      ) : null}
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
          <p className="drawer-section-title">
            {t("tfe.form.abstractPreview")}
          </p>
          <MarkdownText source={values.abstract} />
        </div>
      ) : null}
      <div className="form-grid">
        <label>
          <span>{t("tfe.form.modality")}</span>
          <select
            value={values.modality}
            onChange={(event) =>
              setField(
                "modality",
                event.target.value as ThesisModality,
              )
            }
          >
            <option value="A">{t("tfe.modality.A")}</option>
            <option value="B">{t("tfe.modality.B")}</option>
          </select>
        </label>
        <label>
          <span>{t("tfe.form.mainArea")}</span>
          <select
            value={values.main_area_id}
            onChange={(event) =>
              setField("main_area_id", event.target.value)
            }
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
            onChange={(event) =>
              setField("secondary_area_id", event.target.value)
            }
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
                coadvisor_external_person_id:
                  kind === "external" ? id : "",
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
                  <option
                    key={person.id}
                    value={`external:${person.id}`}
                  >
                    {person.display_name} — {person.organisation}
                  </option>
                ))}
              </optgroup>
            ) : null}
          </select>
          <small className="field-help">
            {t("tfe.form.coadvisorHint")}
          </small>
        </label>
      ) : (
        <label>
          <span>{t("tfe.form.externalAdvisor")}</span>
          <select
            value={values.external_advisor_id}
            onChange={(event) =>
              setField("external_advisor_id", event.target.value)
            }
            required
          >
            <option value="">{t("common.select")}</option>
            {options.external_persons.map((person) => (
              <option key={person.id} value={person.id}>
                {person.display_name} — {person.organisation}
              </option>
            ))}
          </select>
          <small className="field-help">
            {t("tfe.form.externalAdvisorHint")}
          </small>
        </label>
      )}
    </Drawer>
  );
}
