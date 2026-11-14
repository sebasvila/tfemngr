import { describe, expect, it } from "vitest";

import { makeTopic } from "../../../test/fixtures";
import {
  buildTopicFormBody,
  copyToForm,
  initialFormState,
  topicToForm,
  type TopicFormState,
} from "./topicForm";
import type { TopicFormOptions } from "./topicTypes";

const options: TopicFormOptions = {
  areas: [{ id: "area-first", code: "CS", name: "Computer Science" }],
  coadvisor_teachers: [],
  current_teacher_id: "teacher-1",
  degrees: [],
  external_persons: [],
};

const values: TopicFormState = {
  title: "  Reliable systems  ",
  abstract: "  A topic abstract.  ",
  modality: "A",
  main_area_id: "area-1",
  secondary_area_id: "area-2",
  degree_ids: ["degree-1"],
  coadvisor_teacher_id: "teacher-2",
  coadvisor_external_person_id: "external-2",
  external_advisor_id: "external-3",
};

describe("topic form conversion", () => {
  it("starts a new topic from the first available area", () => {
    expect(initialFormState({ kind: "new" }, options)).toEqual({
      title: "",
      abstract: "",
      modality: "A",
      main_area_id: "area-first",
      secondary_area_id: "",
      degree_ids: [],
      coadvisor_teacher_id: "",
      coadvisor_external_person_id: "",
      external_advisor_id: "",
    });
  });

  it("maps an existing topic and its prefill copy", () => {
    const topic = makeTopic({
      coadvisor: {
        display_name: "Co Advisor",
        short_name: "C. Advisor",
        email: "co@example.com",
        external_person_id: null,
        organisation: null,
        teacher_id: "teacher-2",
      },
      external_advisor: {
        display_name: "External Advisor",
        short_name: "E. Advisor",
        email: "external@example.com",
        external_person_id: "external-1",
        organisation: "External Labs",
      },
    });
    const expected = {
      title: topic.title,
      abstract: topic.abstract,
      modality: topic.modality,
      main_area_id: topic.main_area.id,
      secondary_area_id: "",
      degree_ids: ["degree-1"],
      coadvisor_teacher_id: "teacher-2",
      coadvisor_external_person_id: "",
      external_advisor_id: "external-1",
    };
    expect(topicToForm(topic)).toEqual(expected);
    expect(copyToForm(topic)).toEqual(expected);
    expect(initialFormState({ kind: "edit", topic }, options)).toEqual(expected);
    expect(initialFormState({ kind: "prefill", topic }, options)).toEqual(
      expected,
    );
  });

  it("trims text and keeps only the advisors for the selected modality", () => {
    expect(buildTopicFormBody(values)).toMatchObject({
      title: "Reliable systems",
      abstract: "A topic abstract.",
      modality: "A",
      secondary_area_id: "area-2",
      coadvisor_teacher_id: "teacher-2",
      coadvisor_external_person_id: "external-2",
      external_advisor_id: null,
    });
    expect(
      buildTopicFormBody({
        ...values,
        modality: "B",
        secondary_area_id: "",
      }),
    ).toMatchObject({
      secondary_area_id: null,
      coadvisor_teacher_id: null,
      coadvisor_external_person_id: null,
      external_advisor_id: "external-3",
    });
  });
});
