import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import type { components } from "../../api/schema";
import { canManageFoundation, useAuth } from "../../auth/session";
import { useI18n } from "../../i18n";
import { CrudPanel, type ResourceConfig } from "./CrudPanel";
import { asArray, asBoolean, asString } from "./form";
import { fetchResourceList } from "./api";
import { FoundationTabs } from "./shared";

type Degree = components["schemas"]["DegreeRead"];
type KnowledgeArea = components["schemas"]["KnowledgeAreaRead"];
type UserRead = components["schemas"]["UserRead"];
type Teacher = components["schemas"]["TeacherRead"];
type Student = components["schemas"]["StudentRead"];
type ExternalPerson = components["schemas"]["ExternalPersonRead"];

type Tab = "teachers" | "students" | "external";

function statusPayload(values: Record<string, unknown>, mode: "create" | "edit") {
  return mode === "edit" && values.status ? { status: values.status } : {};
}

function personName(item: { first_name: string; last_name: string }): string {
  return `${item.first_name} ${item.last_name}`;
}

export function PeoplePage() {
  const [tab, setTab] = useState<Tab>("teachers");
  const { session } = useAuth();
  const { t } = useI18n();
  const readOnly = !session || !canManageFoundation(session.user);
  const degreesQuery = useQuery({
    queryKey: ["reference", "degrees", "options"],
    queryFn: () => fetchResourceList<Degree>("/api/v1/degrees", { limit: 100, offset: 0 }),
  });
  const areasQuery = useQuery({
    queryKey: ["reference", "knowledge-areas", "options"],
    queryFn: () =>
      fetchResourceList<KnowledgeArea>("/api/v1/knowledge-areas", { limit: 100, offset: 0 }),
  });
  const usersQuery = useQuery({
    queryKey: ["admin", "users", "options"],
    queryFn: () => fetchResourceList<UserRead>("/api/v1/admin/users", { limit: 100, offset: 0 }),
    enabled: !readOnly,
  });

  const degrees = degreesQuery.data?.items ?? [];
  const areas = areasQuery.data?.items ?? [];
  const users = usersQuery.data?.items ?? [];
  const degreeNames = new Map(degrees.map((degree) => [degree.id, `${degree.code} — ${degree.name}`]));
  const areaNames = new Map(areas.map((area) => [area.id, `${area.code} — ${area.name}`]));
  const userEmails = new Map(users.map((user) => [user.id, user.email]));

  const degreeOptions = degrees.map((degree) => ({
    value: degree.id,
    label: `${degree.code} — ${degree.name}`,
  }));
  const areaOptions = areas.map((area) => ({
    value: area.id,
    label: `${area.code} — ${area.name}`,
  }));
  const userOptions = users.map((user) => ({
    value: user.id,
    label: `${user.email} (${user.display_name})`,
  }));
  const statusOptions = [
    { value: "ACTIVE", label: t("common.statusActive") },
    { value: "DISABLED", label: t("common.statusDisabled") },
  ];

  const teacherConfig: ResourceConfig<Teacher> = {
    key: "people-teachers",
    title: t("people.teacher.title"),
    singular: t("people.teacher.singular"),
    description: t("people.teacher.description"),
    endpoint: "/api/v1/teachers",
    fields: [
      {
        name: "first_name",
        label: t("people.teacher.firstName"),
        type: "text",
        required: true,
      },
      {
        name: "last_name",
        label: t("people.teacher.lastName"),
        type: "text",
        required: true,
      },
      {
        name: "email",
        label: t("people.teacher.email"),
        type: "email",
        required: true,
      },
      {
        name: "full_time",
        label: t("people.teacher.fullTime"),
        type: "checkbox",
      },
      {
        name: "area_ids",
        label: t("people.teacher.areas"),
        type: "checkboxes",
        options: areaOptions,
      },
      {
        name: "degree_ids",
        label: t("people.teacher.degrees"),
        type: "checkboxes",
        options: degreeOptions,
      },
      {
        name: "user_id",
        label: t("people.teacher.linkedAccount"),
        type: "select",
        options: userOptions,
        help: t("people.teacher.accountHelp"),
      },
      {
        name: "status",
        label: t("reference.field.status"),
        type: "select",
        create: false,
        options: statusOptions,
      },
    ],
    columns: [
      {
        header: t("people.teacher.column"),
        render: (item) => (
          <>
            <strong>{personName(item)}</strong>
            <span className="cell-subtitle">{item.email}</span>
          </>
        ),
      },
      {
        header: t("people.teacher.commitment"),
        render: (item) =>
          item.full_time
            ? t("people.teacher.fullTimeLabel")
            : t("people.teacher.partTimeLabel"),
      },
      {
        header: t("people.teacher.areasDegrees"),
        render: (item) => (
          <>
            <span>{item.area_ids.map((id) => areaNames.get(id) ?? id).join(", ") || "—"}</span>
            <span className="cell-subtitle">
              {item.degree_ids.map((id) => degreeNames.get(id) ?? id).join(", ") ||
                t("people.teacher.noDegrees")}
            </span>
          </>
        ),
      },
      {
        header: t("people.teacher.account"),
        render: (item) =>
          item.user_id
            ? userEmails.get(item.user_id) ?? item.user_id
            : t("people.teacher.noAccount"),
      },
    ],
    initialValues: {
      first_name: "",
      last_name: "",
      email: "",
      full_time: true,
      area_ids: [],
      degree_ids: [],
      user_id: "",
    },
    toForm: (item) => ({
      first_name: item.first_name,
      last_name: item.last_name,
      email: item.email,
      full_time: item.full_time,
      area_ids: item.area_ids,
      degree_ids: item.degree_ids,
      user_id: item.user_id ?? "",
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      first_name: asString(values, "first_name"),
      last_name: asString(values, "last_name"),
      email: asString(values, "email"),
      full_time: asBoolean(values, "full_time"),
      area_ids: asArray(values, "area_ids"),
      degree_ids: asArray(values, "degree_ids"),
      user_id: asString(values, "user_id") || null,
      ...statusPayload(values, mode),
    }),
  };

  const studentConfig: ResourceConfig<Student> = {
    key: "people-students",
    title: t("people.student.title"),
    singular: t("people.student.singular"),
    description: t("people.student.description"),
    endpoint: "/api/v1/students",
    fields: [
      {
        name: "first_name",
        label: t("people.student.firstName"),
        type: "text",
        required: true,
      },
      {
        name: "last_name",
        label: t("people.student.lastName"),
        type: "text",
        required: true,
      },
      {
        name: "email",
        label: t("people.student.email"),
        type: "email",
        required: true,
      },
      {
        name: "id_card_number",
        label: t("people.student.idCard"),
        type: "text",
        required: true,
      },
      {
        name: "registrar_reference",
        label: t("people.student.registrar"),
        type: "text",
        required: true,
      },
      {
        name: "degree_id",
        label: t("people.student.degree"),
        type: "select",
        required: true,
        options: degreeOptions,
        edit: false,
      },
      {
        name: "user_id",
        label: t("people.student.linkedAccount"),
        type: "select",
        options: userOptions,
        help: t("people.student.accountHelp"),
      },
      {
        name: "status",
        label: t("reference.field.status"),
        type: "select",
        create: false,
        options: statusOptions,
      },
    ],
    columns: [
      {
        header: t("people.student.column"),
        render: (item) => (
          <>
            <strong>{personName(item)}</strong>
            <span className="cell-subtitle">{item.email}</span>
          </>
        ),
      },
      {
        header: t("people.student.degree"),
        render: (item) => degreeNames.get(item.degree_id) ?? item.degree_id,
      },
      {
        header: t("people.student.registrarColumn"),
        render: (item) => (
          <>
            <span>{item.registrar_reference}</span>
            <span className="cell-subtitle">
              {t("people.student.idLabel", { id: item.id_card_number })}
            </span>
          </>
        ),
      },
      {
        header: t("people.student.account"),
        render: (item) =>
          item.user_id
            ? userEmails.get(item.user_id) ?? item.user_id
            : t("people.student.noAccount"),
      },
    ],
    initialValues: {
      first_name: "",
      last_name: "",
      email: "",
      id_card_number: "",
      registrar_reference: "",
      degree_id: "",
      user_id: "",
    },
    toForm: (item) => ({
      first_name: item.first_name,
      last_name: item.last_name,
      email: item.email,
      id_card_number: item.id_card_number,
      registrar_reference: item.registrar_reference,
      degree_id: item.degree_id,
      user_id: item.user_id ?? "",
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      first_name: asString(values, "first_name"),
      last_name: asString(values, "last_name"),
      email: asString(values, "email"),
      id_card_number: asString(values, "id_card_number"),
      registrar_reference: asString(values, "registrar_reference"),
      ...(mode === "create" ? { degree_id: asString(values, "degree_id") } : {}),
      user_id: asString(values, "user_id") || null,
      ...statusPayload(values, mode),
    }),
  };

  const externalConfig: ResourceConfig<ExternalPerson> = {
    key: "people-external",
    title: t("people.external.title"),
    singular: t("people.external.singular"),
    description: t("people.external.description"),
    endpoint: "/api/v1/external-persons",
    fields: [
      {
        name: "first_name",
        label: t("people.external.firstName"),
        type: "text",
        required: true,
      },
      {
        name: "last_name",
        label: t("people.external.lastName"),
        type: "text",
        required: true,
      },
      {
        name: "email",
        label: t("people.external.email"),
        type: "email",
      },
      {
        name: "organisation",
        label: t("people.external.organisation"),
        type: "text",
      },
      {
        name: "notes",
        label: t("people.external.notes"),
        type: "textarea",
      },
      {
        name: "status",
        label: t("reference.field.status"),
        type: "select",
        create: false,
        options: statusOptions,
      },
    ],
    columns: [
      {
        header: t("people.external.column"),
        render: (item) => (
          <>
            <strong>{personName(item)}</strong>
            <span className="cell-subtitle">
              {item.email ?? t("people.external.noEmail")}
            </span>
          </>
        ),
      },
      {
        header: t("people.external.organisationColumn"),
        render: (item) => item.organisation ?? "—",
      },
      {
        header: t("people.external.notesColumn"),
        render: (item) => item.notes ?? "—",
      },
    ],
    initialValues: { first_name: "", last_name: "", email: "", organisation: "", notes: "" },
    toForm: (item) => ({
      first_name: item.first_name,
      last_name: item.last_name,
      email: item.email ?? "",
      organisation: item.organisation ?? "",
      notes: item.notes ?? "",
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      first_name: asString(values, "first_name"),
      last_name: asString(values, "last_name"),
      email: asString(values, "email") || null,
      organisation: asString(values, "organisation") || null,
      notes: asString(values, "notes") || null,
      ...statusPayload(values, mode),
    }),
  };

  const tabLabels: Record<Tab, string> = {
    teachers: t("people.tab.teachers"),
    students: t("people.tab.students"),
    external: t("people.tab.external"),
  };

  function renderPanel() {
    switch (tab) {
      case "students":
        return <CrudPanel key="students" config={studentConfig} readOnly={readOnly} />;
      case "external":
        return <CrudPanel key="external" config={externalConfig} readOnly={readOnly} />;
      default:
        return <CrudPanel key="teachers" config={teacherConfig} readOnly={readOnly} />;
    }
  }

  return (
    <section className="page-stack">
      <div className="hero">
        <p className="eyebrow">{t("people.eyebrow")}</p>
        <h1>{t("people.title")}</h1>
        <p className="lede">{t("people.lede")}</p>
      </div>
      <FoundationTabs />
      <div className="tab-row" aria-label={t("people.tabsLabel")}>
        {(Object.keys(tabLabels) as Tab[]).map((key) => (
          <button
            type="button"
            className={key === tab ? "tab-link is-active" : "tab-link"}
            key={key}
            onClick={() => setTab(key)}
          >
            {tabLabels[key]}
          </button>
        ))}
      </div>
      {renderPanel()}
      <p className="muted">{t("people.note")}</p>
    </section>
  );
}
