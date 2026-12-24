import { type FormEvent, useState } from "react";

import { Drawer } from "../../../components/Drawer";
import { FieldLabel } from "../../../components/FieldRequirement";
import { TextAreaField } from "../../../components/TextAreaField";
import { LINE_MAX_CHARS, PAGE_MAX_CHARS } from "../../../forms/textLimits";
import { MarkdownText } from "../../../components/MarkdownText";
import { ProblemAlert } from "../../../components/ProblemAlert";
import { SearchableCombobox, type SearchableOption } from "../../../components/SearchableCombobox";
import { SelectField } from "../../../components/SelectField";
import { LocalizedError } from "../../../errors";
import {
  createTopic,
  listTopicAdvisorOptions,
  updateTopic,
} from "../../../features/tfe/api";
import { useI18n } from "../../../i18n";
import {
  buildTopicFormBody,
  initialFormState,
  type TopicDraft,
  type TopicFormState,
} from "./topicForm";
import type {
  ThesisModality,
  Topic,
  TopicFormOptions,
} from "./topicTypes";

function coadvisorOption(topic: Topic): SearchableOption | null {
  const coadvisor = topic.coadvisor;
  if (!coadvisor) return null;
  if (coadvisor.teacher_id) {
    return {
      id: `teacher:${coadvisor.teacher_id}`,
      label: coadvisor.display_name,
      secondary: coadvisor.email ?? undefined,
      group: "internal",
    };
  }
  if (coadvisor.external_person_id) {
    return {
      id: `external:${coadvisor.external_person_id}`,
      label: coadvisor.display_name,
      secondary: coadvisor.organisation ?? coadvisor.email ?? undefined,
      group: "external",
    };
  }
  return null;
}

function externalAdvisorOption(topic: Topic): SearchableOption | null {
  const advisor = topic.external_advisor;
  if (!advisor) return null;
  return {
    id: advisor.external_person_id,
    label: advisor.display_name,
    secondary: advisor.organisation ?? advisor.email ?? undefined,
  };
}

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
  const [externalAdvisorError, setExternalAdvisorError] = useState(false);
  const [selectedCoadvisor, setSelectedCoadvisor] = useState<SearchableOption | null>(() =>
    draft.kind === "new" ? null : coadvisorOption(draft.topic),
  );
  const [selectedExternalAdvisor, setSelectedExternalAdvisor] =
    useState<SearchableOption | null>(() =>
      draft.kind === "new" ? null : externalAdvisorOption(draft.topic),
    );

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
    if (values.modality === "B" && !values.external_advisor_id) {
      setExternalAdvisorError(true);
      return;
    }
    setExternalAdvisorError(false);
    setBusy(true);
    setError(null);
    try {
      const body = buildTopicFormBody(values);
      if (draft.kind === "edit") {
        await updateTopic(draft.topic.id, {
          ...body,
          version: draft.topic.version,
        });
      } else {
        await createTopic(body);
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

  async function searchCoadvisors(query: string) {
    const [teachers, externals] = await Promise.all([
      listTopicAdvisorOptions({ group: "teacher", search: query, limit: 10 }),
      listTopicAdvisorOptions({ group: "external", search: query, limit: 10 }),
    ]);
    return {
      items: [
        ...teachers.items.map((item) => ({
          id: `teacher:${item.id}`,
          label: item.display_name,
          secondary: item.email,
          group: "internal",
        })),
        ...externals.items.map((item) => ({
          id: `external:${item.id}`,
          label: item.display_name,
          secondary: item.organisation ?? item.email,
          group: "external",
        })),
      ],
      total: teachers.total + externals.total,
      groupTotals: { internal: teachers.total, external: externals.total },
    };
  }

  async function searchExternalAdvisors(query: string) {
    const result = await listTopicAdvisorOptions({
      group: "external",
      search: query,
      limit: 20,
    });
    return {
      items: result.items.map((item) => ({
        id: item.id,
        label: item.display_name,
        secondary: [item.organisation, item.email].filter(Boolean).join(" · "),
      })),
      total: result.total,
    };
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
        <FieldLabel label={t("tfe.form.title")} requirement="required" />
        <input
          value={values.title}
          maxLength={LINE_MAX_CHARS}
          onChange={(event) => setField("title", event.target.value)}
          required
        />
      </label>
      <TextAreaField
        id="topic-abstract"
        label={t("tfe.form.abstract")}
        requirement="required"
        value={values.abstract}
        onChange={(value) => setField("abstract", value)}
        maxLength={PAGE_MAX_CHARS}
        rows={8}
        help={t("tfe.form.abstractHint")}
      />
      {values.abstract.trim() ? (
        <div className="abstract-form-preview">
          <p className="drawer-section-title">
            {t("tfe.form.abstractPreview")}
          </p>
          <MarkdownText source={values.abstract} />
        </div>
      ) : null}
      <div className="form-grid">
        <SelectField
          label={t("tfe.form.modality")}
          requirement="required"
          value={values.modality}
          onChange={(event) =>
            setField("modality", event.target.value as ThesisModality)
          }
          options={[
            { value: "A", label: t("tfe.modality.A") },
            { value: "B", label: t("tfe.modality.B") },
          ]}
        />
        <SelectField
          label={t("tfe.form.mainArea")}
          requirement="required"
          value={values.main_area_id}
          onChange={(event) => setField("main_area_id", event.target.value)}
          options={options.areas.map((area) => ({
            value: area.id,
            label: `${area.code} — ${area.name}`,
          }))}
        />
        <SelectField
          label={t("tfe.form.secondaryArea")}
          requirement="optional"
          value={values.secondary_area_id}
          onChange={(event) => setField("secondary_area_id", event.target.value)}
          options={[
            { value: "", label: t("common.none") },
            ...options.areas.map((area) => ({
              value: area.id,
              label: `${area.code} — ${area.name}`,
            })),
          ]}
        />
      </div>
      <fieldset
        className="checkbox-panel"
        aria-describedby={degreeError ? "topic-degrees-error" : undefined}
      >
        <legend><FieldLabel label={t("tfe.form.degrees")} requirement="required" /></legend>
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
        <SearchableCombobox
          id="topic-coadvisor"
          label={t("tfe.form.coadvisor")}
          requirement="optional"
          value={
            values.coadvisor_teacher_id
              ? `teacher:${values.coadvisor_teacher_id}`
              : values.coadvisor_external_person_id
                ? `external:${values.coadvisor_external_person_id}`
                : ""
          }
          selectedOption={selectedCoadvisor}
          onChange={(option) => {
            setSelectedCoadvisor(option);
            if (!option) {
              setValues((current) => ({
                ...current,
                coadvisor_teacher_id: "",
                coadvisor_external_person_id: "",
              }));
              return;
            }
            const [kind, id = ""] = option.id.split(":", 2);
            setValues((current) => ({
              ...current,
              coadvisor_teacher_id: kind === "teacher" ? id : "",
              coadvisor_external_person_id: kind === "external" ? id : "",
            }));
          }}
          search={searchCoadvisors}
          groups={[
            { key: "internal", label: t("tfe.form.coadvisorInternalGroup") },
            { key: "external", label: t("tfe.form.coadvisorExternalGroup") },
          ]}
          placeholder={t("common.combobox.searchPlaceholder")}
          help={t("tfe.form.coadvisorHint")}
        />
      ) : (
        <SearchableCombobox
          id="topic-external-advisor"
          label={t("tfe.form.externalAdvisor")}
          requirement="required"
          value={values.external_advisor_id}
          selectedOption={selectedExternalAdvisor}
          onChange={(option) => {
            setSelectedExternalAdvisor(option);
            setExternalAdvisorError(false);
            setField("external_advisor_id", option?.id ?? "");
          }}
          search={searchExternalAdvisors}
          placeholder={t("common.combobox.searchPlaceholder")}
          help={t("tfe.form.externalAdvisorHint")}
          error={
            externalAdvisorError
              ? t("tfe.form.externalAdvisorRequired")
              : null
          }
        />
      )}
    </Drawer>
  );
}
