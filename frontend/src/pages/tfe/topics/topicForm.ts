import type { components } from "../../../api/schema";
import type {
  ThesisModality,
  Topic,
  TopicFormOptions,
} from "./topicTypes";

type TopicCreate = components["schemas"]["TopicCreate"];

export type TopicFormState = {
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

export type TopicDraft =
  | { kind: "new" }
  | { kind: "edit"; topic: Topic }
  | { kind: "prefill"; topic: Topic };

export function emptyTopicForm(
  options: TopicFormOptions | undefined,
): TopicFormState {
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

export function topicToForm(topic: Topic): TopicFormState {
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

export function copyToForm(topic: Topic): TopicFormState {
  return topicToForm(topic);
}

export function initialFormState(
  draft: TopicDraft,
  options: TopicFormOptions,
): TopicFormState {
  if (draft.kind === "new") return emptyTopicForm(options);
  if (draft.kind === "edit") return topicToForm(draft.topic);
  return copyToForm(draft.topic);
}

export function buildTopicFormBody(values: TopicFormState): TopicCreate {
  return {
    title: values.title.trim(),
    abstract: values.abstract.trim(),
    modality: values.modality,
    main_area_id: values.main_area_id,
    secondary_area_id: values.secondary_area_id || null,
    degree_ids: values.degree_ids,
    coadvisor_teacher_id:
      values.modality === "A" ? values.coadvisor_teacher_id || null : null,
    coadvisor_external_person_id:
      values.modality === "A"
        ? values.coadvisor_external_person_id || null
        : null,
    external_advisor_id:
      values.modality === "B" ? values.external_advisor_id || null : null,
  };
}
