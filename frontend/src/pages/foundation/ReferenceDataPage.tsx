import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import type { components } from "../../api/schema";
import { canManageFoundation, useAuth } from "../../auth/session";
import { useI18n } from "../../i18n";
import { formatSchoolDate, formatSchoolDateTime } from "../../i18n/format";
import { CrudPanel, type ResourceConfig } from "./CrudPanel";
import { asString, type FormValues } from "./form";
import { fetchResourceList } from "./api";
import { toDateTimeInput } from "./format";
import { FoundationTabs } from "./shared";

type AcademicYear = components["schemas"]["AcademicYearRead"];
type Term = components["schemas"]["TermRead"];
type Degree = components["schemas"]["DegreeRead"];
type KnowledgeArea = components["schemas"]["KnowledgeAreaRead"];
type DefenceCall = components["schemas"]["DefenceCallRead"];

type Tab = "years" | "terms" | "degrees" | "areas" | "calls";

function statusPayload(values: FormValues, mode: "create" | "edit"): Record<string, unknown> {
  return mode === "edit" && asString(values, "status")
    ? { status: asString(values, "status") }
    : {};
}

function textPayload(values: FormValues, names: string[]): Record<string, unknown> {
  return Object.fromEntries(names.map((name) => [name, asString(values, name)]));
}

export function ReferenceDataPage() {
  const [tab, setTab] = useState<Tab>("years");
  const { session } = useAuth();
  const { t, locale } = useI18n();
  const readOnly = !session || !canManageFoundation(session.user);
  const queryClient = useQueryClient();
  const refreshOptions = () => queryClient.invalidateQueries({ queryKey: ["reference"] });
  const yearsQuery = useQuery({
    queryKey: ["reference", "academic-years", "options"],
    queryFn: () =>
      fetchResourceList<AcademicYear>("/api/v1/academic-years", { limit: 100, offset: 0 }),
  });
  const termsQuery = useQuery({
    queryKey: ["reference", "terms", "options"],
    queryFn: () => fetchResourceList<Term>("/api/v1/terms", { limit: 100, offset: 0 }),
  });
  const years = yearsQuery.data?.items ?? [];
  const terms = termsQuery.data?.items ?? [];
  const yearCodes = new Map(years.map((year) => [year.id, year.code]));

  const yearOptions = years.map((year) => ({
    value: year.id,
    label: `${year.code} — ${year.name}`,
  }));
  const termOptions = terms.map((term) => ({
    value: term.id,
    label: `${term.code} — ${yearCodes.get(term.academic_year_id) ?? t("reference.unknownYear")}`,
  }));
  const statusOptions = [
    { value: "ACTIVE", label: t("common.statusActive") },
    { value: "DISABLED", label: t("common.statusDisabled") },
  ];

  const yearConfig: ResourceConfig<AcademicYear> = {
    key: "reference-academic-years",
    title: t("reference.year.title"),
    singular: t("reference.year.singular"),
    description: t("reference.year.description"),
    endpoint: "/api/v1/academic-years",
    fields: [
      {
        name: "code",
        label: t("reference.year.code"),
        type: "text",
        required: true,
        placeholder: "2026-2027",
      },
      { name: "name", label: t("reference.year.name"), type: "text", required: true },
      { name: "starts_on", label: t("reference.year.startsOn"), type: "date", required: true },
      { name: "ends_on", label: t("reference.year.endsOn"), type: "date", required: true },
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
        header: t("reference.year.column"),
        render: (item) => (
          <>
            <strong>{item.code}</strong>
            <span className="cell-subtitle">{item.name}</span>
          </>
        ),
      },
      {
        header: t("reference.year.dates"),
        render: (item) =>
          `${formatSchoolDate(item.starts_on, locale)} – ${formatSchoolDate(item.ends_on, locale)}`,
      },
    ],
    initialValues: { code: "", name: "", starts_on: "", ends_on: "" },
    toForm: (item) => ({
      code: item.code,
      name: item.name,
      starts_on: item.starts_on,
      ends_on: item.ends_on,
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      ...textPayload(values, ["code", "name", "starts_on", "ends_on"]),
      ...statusPayload(values, mode),
    }),
    onSaved: refreshOptions,
  };

  const termConfig: ResourceConfig<Term> = {
    key: "reference-terms",
    title: t("reference.term.title"),
    singular: t("reference.term.singular"),
    description: t("reference.term.description"),
    endpoint: "/api/v1/terms",
    fields: [
      {
        name: "academic_year_id",
        label: t("reference.term.academicYear"),
        type: "select",
        required: true,
        options: yearOptions,
        edit: false,
      },
      {
        name: "code",
        label: t("reference.term.code"),
        type: "text",
        required: true,
        placeholder: "T1",
      },
      { name: "name", label: t("reference.term.name"), type: "text", required: true },
      {
        name: "sequence",
        label: t("reference.term.sequence"),
        type: "number",
        required: true,
        min: 1,
      },
      { name: "starts_on", label: t("reference.term.startsOn"), type: "date", required: true },
      { name: "ends_on", label: t("reference.term.endsOn"), type: "date", required: true },
      {
        name: "inscription_deadline",
        label: t("reference.term.inscriptionDeadline"),
        type: "datetime-local",
        required: true,
      },
      {
        name: "enrolment_opens_at",
        label: t("reference.term.enrolmentOpens"),
        type: "datetime-local",
        required: true,
      },
      {
        name: "enrolment_closes_at",
        label: t("reference.term.enrolmentCloses"),
        type: "datetime-local",
        required: true,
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
        header: t("reference.term.column"),
        render: (item) => (
          <>
            <strong>{item.code}</strong>
            <span className="cell-subtitle">
              {t("reference.term.sequenceLabel", {
                name: item.name,
                sequence: item.sequence,
              })}
            </span>
          </>
        ),
      },
      {
        header: t("reference.term.dates"),
        render: (item) =>
          `${formatSchoolDate(item.starts_on, locale)} – ${formatSchoolDate(item.ends_on, locale)}`,
      },
      {
        header: t("reference.term.deadline"),
        render: (item) => formatSchoolDateTime(item.inscription_deadline, locale),
      },
    ],
    initialValues: {
      academic_year_id: "",
      code: "",
      name: "",
      sequence: "1",
      starts_on: "",
      ends_on: "",
      inscription_deadline: "",
      enrolment_opens_at: "",
      enrolment_closes_at: "",
    },
    toForm: (item) => ({
      academic_year_id: item.academic_year_id,
      code: item.code,
      name: item.name,
      sequence: String(item.sequence),
      starts_on: item.starts_on,
      ends_on: item.ends_on,
      inscription_deadline: toDateTimeInput(item.inscription_deadline),
      enrolment_opens_at: toDateTimeInput(item.enrolment_opens_at),
      enrolment_closes_at: toDateTimeInput(item.enrolment_closes_at),
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      ...(mode === "create" ? { academic_year_id: asString(values, "academic_year_id") } : {}),
      ...textPayload(values, ["code", "name", "starts_on", "ends_on"]),
      sequence: Number(asString(values, "sequence")),
      inscription_deadline: new Date(asString(values, "inscription_deadline")).toISOString(),
      enrolment_opens_at: new Date(asString(values, "enrolment_opens_at")).toISOString(),
      enrolment_closes_at: new Date(asString(values, "enrolment_closes_at")).toISOString(),
      ...statusPayload(values, mode),
    }),
    onSaved: refreshOptions,
  };

  const degreeConfig: ResourceConfig<Degree> = {
    key: "reference-degrees",
    title: t("reference.degree.title"),
    singular: t("reference.degree.singular"),
    description: t("reference.degree.description"),
    endpoint: "/api/v1/degrees",
    fields: [
      {
        name: "code",
        label: t("reference.degree.code"),
        type: "text",
        required: true,
        placeholder: "GINF",
      },
      { name: "name", label: t("reference.degree.name"), type: "text", required: true },
      {
        name: "level",
        label: t("reference.degree.level"),
        type: "select",
        required: true,
        options: [
          { value: "UNDERGRADUATE", label: t("reference.degree.undergraduate") },
          { value: "MASTER", label: t("reference.degree.master") },
        ],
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
        header: t("reference.degree.column"),
        render: (item) => (
          <>
            <strong>{item.code}</strong>
            <span className="cell-subtitle">{item.name}</span>
          </>
        ),
      },
      {
        header: t("reference.degree.levelColumn"),
        render: (item) =>
          item.level === "MASTER"
            ? t("reference.degree.master")
            : t("reference.degree.undergraduate"),
      },
    ],
    initialValues: { code: "", name: "", level: "UNDERGRADUATE" },
    toForm: (item) => ({
      code: item.code,
      name: item.name,
      level: item.level,
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      ...textPayload(values, ["code", "name", "level"]),
      ...statusPayload(values, mode),
    }),
    onSaved: refreshOptions,
  };

  const areaConfig: ResourceConfig<KnowledgeArea> = {
    key: "reference-knowledge-areas",
    title: t("reference.area.title"),
    singular: t("reference.area.singular"),
    description: t("reference.area.description"),
    endpoint: "/api/v1/knowledge-areas",
    fields: [
      {
        name: "code",
        label: t("reference.area.code"),
        type: "text",
        required: true,
        placeholder: "CS",
      },
      { name: "name", label: t("reference.area.name"), type: "text", required: true },
      {
        name: "description",
        label: t("reference.area.descriptionField"),
        type: "textarea",
        placeholder: t("reference.area.descriptionPlaceholder"),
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
        header: t("reference.area.column"),
        render: (item) => (
          <>
            <strong>{item.code}</strong>
            <span className="cell-subtitle">{item.name}</span>
          </>
        ),
      },
      {
        header: t("reference.area.descriptionColumn"),
        render: (item) => item.description ?? "—",
      },
    ],
    initialValues: { code: "", name: "", description: "" },
    toForm: (item) => ({
      code: item.code,
      name: item.name,
      description: item.description ?? "",
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      ...textPayload(values, ["code", "name"]),
      description: asString(values, "description") || null,
      ...statusPayload(values, mode),
    }),
    onSaved: refreshOptions,
  };

  const callConfig: ResourceConfig<DefenceCall> = {
    key: "reference-defence-calls",
    title: t("reference.call.title"),
    singular: t("reference.call.singular"),
    description: t("reference.call.description"),
    endpoint: "/api/v1/defence-calls",
    fields: [
      {
        name: "term_id",
        label: t("reference.call.term"),
        type: "select",
        required: true,
        options: termOptions,
        edit: false,
      },
      {
        name: "code",
        label: t("reference.call.code"),
        type: "text",
        required: true,
        placeholder: "T2-ORD",
      },
      { name: "name", label: t("reference.call.name"), type: "text", required: true },
      {
        name: "kind",
        label: t("reference.call.kind"),
        type: "select",
        required: true,
        options: [
          { value: "ORDINARY", label: t("reference.call.ordinary") },
          { value: "ADDITIONAL", label: t("reference.call.additional") },
        ],
      },
      {
        name: "submission_deadline",
        label: t("reference.call.submissionDeadline"),
        type: "datetime-local",
        required: true,
      },
      {
        name: "defence_starts_on",
        label: t("reference.call.defenceStarts"),
        type: "date",
        required: true,
      },
      {
        name: "defence_ends_on",
        label: t("reference.call.defenceEnds"),
        type: "date",
        required: true,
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
        header: t("reference.call.column"),
        render: (item) => (
          <>
            <strong>{item.code}</strong>
            <span className="cell-subtitle">
              {t("reference.call.subtitle", {
                name: item.name,
                kind:
                  item.kind === "ORDINARY"
                    ? t("reference.call.ordinary")
                    : t("reference.call.additional"),
              })}
            </span>
          </>
        ),
      },
      {
        header: t("reference.call.deadlineColumn"),
        render: (item) => formatSchoolDateTime(item.submission_deadline, locale),
      },
      {
        header: t("reference.call.defencePeriod"),
        render: (item) =>
          `${formatSchoolDate(item.defence_starts_on, locale)} – ${formatSchoolDate(item.defence_ends_on, locale)}`,
      },
    ],
    initialValues: {
      term_id: "",
      code: "",
      name: "",
      kind: "ORDINARY",
      submission_deadline: "",
      defence_starts_on: "",
      defence_ends_on: "",
    },
    toForm: (item) => ({
      term_id: item.term_id,
      code: item.code,
      name: item.name,
      kind: item.kind,
      submission_deadline: toDateTimeInput(item.submission_deadline),
      defence_starts_on: item.defence_starts_on,
      defence_ends_on: item.defence_ends_on,
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      ...(mode === "create" ? { term_id: asString(values, "term_id") } : {}),
      ...textPayload(values, ["code", "name", "kind", "defence_starts_on", "defence_ends_on"]),
      submission_deadline: new Date(asString(values, "submission_deadline")).toISOString(),
      ...statusPayload(values, mode),
    }),
    onSaved: refreshOptions,
  };

  const tabLabels: Record<Tab, string> = {
    years: t("reference.tab.years"),
    terms: t("reference.tab.terms"),
    degrees: t("reference.tab.degrees"),
    areas: t("reference.tab.areas"),
    calls: t("reference.tab.calls"),
  };

  function renderPanel() {
    switch (tab) {
      case "terms":
        return <CrudPanel key="terms" config={termConfig} readOnly={readOnly} />;
      case "degrees":
        return <CrudPanel key="degrees" config={degreeConfig} readOnly={readOnly} />;
      case "areas":
        return <CrudPanel key="areas" config={areaConfig} readOnly={readOnly} />;
      case "calls":
        return <CrudPanel key="calls" config={callConfig} readOnly={readOnly} />;
      default:
        return <CrudPanel key="years" config={yearConfig} readOnly={readOnly} />;
    }
  }

  return (
    <section className="page-stack">
      <div className="hero">
        <p className="eyebrow">{t("reference.eyebrow")}</p>
        <h1>{t("reference.title")}</h1>
        <p className="lede">{t("reference.lede")}</p>
      </div>
      <FoundationTabs />
      <div className="tab-row" aria-label={t("reference.tabsLabel")}>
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
      <p className="muted">{t("reference.note")}</p>
    </section>
  );
}
