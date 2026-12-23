import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import type { components } from "../../api/schema";
import { canManageFoundation, useAuth } from "../../auth/session";
import { useI18n } from "../../i18n";
import { formatSchoolDate, formatSchoolDateTime } from "../../i18n/format";
import { CrudPanel, type ResourceConfig } from "./CrudPanel";
import { CODE_MAX_CHARS, LINE_MAX_CHARS, PARAGRAPH_MAX_CHARS, REFERENCE_MAX_CHARS } from "../../forms/textLimits";
import { asArray, asString, type FormValues } from "./form";
import {
  FOUNDATION_ENDPOINTS,
  fetchResourceList,
} from "../../features/foundation/api";
import { toDateTimeInput } from "./format";

type AcademicYear = components["schemas"]["AcademicYearRead"];
type Term = components["schemas"]["TermRead"];
type Degree = components["schemas"]["DegreeRead"];
type KnowledgeArea = components["schemas"]["KnowledgeAreaRead"];
type DefenceCall = components["schemas"]["DefenceCallRead"];
type Room = components["schemas"]["RoomRead"];

type Tab = "years" | "terms" | "degrees" | "areas" | "rooms" | "calls";

function statusPayload(values: FormValues, mode: "create" | "edit"): Record<string, unknown> {
  return mode === "edit" && asString(values, "status")
    ? { status: asString(values, "status") }
    : {};
}

function textPayload(values: FormValues, names: string[]): Record<string, unknown> {
  return Object.fromEntries(names.map((name) => [name, asString(values, name)]));
}

function optionalInt(values: FormValues, name: string): number | null {
  const value = asString(values, name).trim();
  return value ? Number(value) : null;
}

function codeAndName(item: { code: string; name: string }): string {
  return `${item.code} — ${item.name}`;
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
      fetchResourceList<AcademicYear>(FOUNDATION_ENDPOINTS.academicYears, { limit: 100, offset: 0 }),
  });
  const termsQuery = useQuery({
    queryKey: ["reference", "terms", "options"],
    queryFn: () => fetchResourceList<Term>(FOUNDATION_ENDPOINTS.terms, { limit: 100, offset: 0 }),
  });
  const degreesQuery = useQuery({
    queryKey: ["reference", "degrees", "options"],
    queryFn: () => fetchResourceList<Degree>(FOUNDATION_ENDPOINTS.degrees, { limit: 100, offset: 0 }),
  });
  const years = yearsQuery.data?.items ?? [];
  const terms = termsQuery.data?.items ?? [];
  const allDegrees = degreesQuery.data?.items ?? [];
  const yearsById = new Map(years.map((year) => [year.id, year]));
  const termsById = new Map(terms.map((term) => [term.id, term]));

  const yearOptions = years.map((year) => ({
    value: year.id,
    label: `${year.code} — ${year.name}`,
  }));
  const termOptions = terms.map((term) => ({
    value: term.id,
    label: `${term.code} — ${
      yearsById.get(term.academic_year_id)?.code ?? t("reference.unknownYear")
    }`,
  }));
  const statusOptions = [
    { value: "ACTIVE", label: t("common.statusActive") },
    { value: "DISABLED", label: t("common.statusDisabled") },
  ];
  const singleDegreeOptions = allDegrees
    .filter((degree) => degree.kind === "SINGLE" && degree.status === "ACTIVE")
    .map((degree) => ({
      value: degree.id,
      label: `${degree.code} — ${degree.name}`,
      level: degree.level,
    }));

  const yearConfig: ResourceConfig<AcademicYear> = {
    key: "reference-academic-years",
    title: t("reference.year.title"),
    singular: t("reference.year.singular"),
    description: t("reference.year.description"),
    endpoint: FOUNDATION_ENDPOINTS.academicYears,
    fields: [
      {
        name: "code",
        label: t("reference.year.code"),
        type: "text",
        required: true,
        maxLength: CODE_MAX_CHARS,
        placeholder: "2026-2027",
      },
      { name: "name", label: t("reference.year.name"), type: "text", required: true, maxLength: REFERENCE_MAX_CHARS },
      { name: "starts_on", label: t("reference.year.startsOn"), type: "date", required: true },
      { name: "ends_on", label: t("reference.year.endsOn"), type: "date", required: true },
      {
        name: "status",
        label: t("reference.field.status"),
        type: "select",
        required: true,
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
    itemLabel: codeAndName,
  };

  const termConfig: ResourceConfig<Term> = {
    key: "reference-terms",
    title: t("reference.term.title"),
    singular: t("reference.term.singular"),
    description: t("reference.term.description"),
    endpoint: FOUNDATION_ENDPOINTS.terms,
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
        maxLength: CODE_MAX_CHARS,
        placeholder: "T1",
      },
      { name: "name", label: t("reference.term.name"), type: "text", required: true, maxLength: REFERENCE_MAX_CHARS },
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
        required: true,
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
        header: t("reference.term.academicYear"),
        render: (item) => {
          const year = yearsById.get(item.academic_year_id);
          if (!year) return t("reference.unknownYear");
          return (
            <>
              <strong>{year.code}</strong>
              <span className="cell-subtitle">{year.name}</span>
            </>
          );
        },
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
    itemLabel: codeAndName,
  };

  const degreeConfig: ResourceConfig<Degree> = {
    key: "reference-degrees",
    title: t("reference.degree.title"),
    singular: t("reference.degree.singular"),
    description: t("reference.degree.description"),
    endpoint: FOUNDATION_ENDPOINTS.degrees,
    fields: [
      {
        name: "code",
        label: t("reference.degree.code"),
        type: "text",
        required: true,
        maxLength: CODE_MAX_CHARS,
        placeholder: "GINF",
      },
      { name: "name", label: t("reference.degree.name"), type: "text", required: true, maxLength: LINE_MAX_CHARS },
      {
        name: "kind",
        label: t("reference.degree.kind"),
        type: "select",
        required: true,
        create: true,
        edit: false,
        options: [
          { value: "SINGLE", label: t("reference.degree.single") },
          { value: "DOUBLE", label: t("reference.degree.double") },
        ],
        help: t("reference.degree.kindHelp"),
      },
      {
        name: "level",
        label: t("reference.degree.level"),
        type: "select",
        required: true,
        options: [
          { value: "UNDERGRADUATE", label: t("reference.degree.undergraduate") },
          { value: "MASTER", label: t("reference.degree.master") },
        ],
        help: t("reference.degree.levelHelp"),
        onChange: (_value, values) =>
          asString(values, "kind") === "DOUBLE"
            ? { base_degree_ids: [] }
            : undefined,
      },
      {
        name: "tfe_credits",
        label: t("reference.degree.tfeCredits"),
        type: "number",
        min: 1,
        required: true,
        visible: (values) => asString(values, "kind") === "SINGLE",
        disabled: (values, mode) => mode === "edit" && values.tfe_credits_locked === true,
        help: t("reference.degree.creditsHelp"),
      },
      {
        name: "base_degree_ids",
        label: t("reference.degree.baseDegrees"),
        type: "checkboxes",
        required: true,
        options: (values) => {
          const level = asString(values, "level");
          return singleDegreeOptions.filter((option) => option.level === level);
        },
        create: true,
        edit: false,
        visible: (values, mode) =>
          mode === "create" && asString(values, "kind") === "DOUBLE",
        help: t("reference.degree.baseDegreesHelp"),
      },
      {
        name: "status",
        label: t("reference.field.status"),
        type: "select",
        required: true,
        create: false,
        options: statusOptions,
      },
    ],
    columns: [
      {
        header: t("reference.degree.column"),
        render: (item) => (
          <>
            <strong title={item.name}>{item.code}</strong>
            <span className="cell-subtitle">{item.name}</span>
          </>
        ),
      },
      {
        header: t("reference.degree.kindColumn"),
        render: (item) =>
          item.kind === "DOUBLE"
            ? t("reference.degree.double")
            : t("reference.degree.single"),
      },
      {
        header: t("reference.degree.creditsColumn"),
        render: (item) =>
          item.tfe_credits === null ? "—" : String(item.tfe_credits),
      },
      {
        header: t("reference.degree.baseDegreesColumn"),
        render: (item) =>
          item.kind === "DOUBLE"
            ? item.base_degrees.map((base) => base.code).join(" + ")
            : "—",
      },
    ],
    initialValues: {
      code: "",
      name: "",
      kind: "SINGLE",
      level: "UNDERGRADUATE",
      tfe_credits: "",
      tfe_credits_locked: false,
      base_degree_ids: [],
    },
    toForm: (item) => ({
      code: item.code,
      name: item.name,
      kind: item.kind,
      level: item.level,
      tfe_credits: item.tfe_credits === null ? "" : String(item.tfe_credits),
      tfe_credits_locked: item.kind === "SINGLE" && item.tfe_credits !== null,
      base_degree_ids: item.base_degrees.map((base) => base.id),
      status: item.status,
    }),
    toPayload: (values, mode) => {
      const kind = asString(values, "kind");
      const basePayload: Record<string, unknown> = {
        ...textPayload(values, ["code", "name"]),
        ...statusPayload(values, mode),
      };
      if (kind === "SINGLE") {
        basePayload.level = asString(values, "level");
        const credits = asString(values, "tfe_credits");
        if (credits) {
          basePayload.tfe_credits = Number(credits);
        }
      } else if (mode === "create") {
        basePayload.kind = "DOUBLE";
        basePayload.level = asString(values, "level");
        basePayload.base_degree_ids = asArray(values, "base_degree_ids");
      }
      if (mode === "create") {
        basePayload.kind = kind;
      }
      return basePayload;
    },
    onSaved: refreshOptions,
    itemLabel: codeAndName,
    disableWarning: (item) =>
      item.kind === "SINGLE"
        ? t("reference.degree.disableWarningSingle")
        : t("reference.degree.disableWarning"),
  };

  const areaConfig: ResourceConfig<KnowledgeArea> = {
    key: "reference-knowledge-areas",
    title: t("reference.area.title"),
    singular: t("reference.area.singular"),
    description: t("reference.area.description"),
    endpoint: FOUNDATION_ENDPOINTS.areas,
    fields: [
      {
        name: "code",
        label: t("reference.area.code"),
        type: "text",
        required: true,
        maxLength: CODE_MAX_CHARS,
        placeholder: "CS",
      },
      { name: "name", label: t("reference.area.name"), type: "text", required: true, maxLength: LINE_MAX_CHARS },
      {
        name: "description",
        label: t("reference.area.descriptionField"),
        type: "textarea",
        maxLength: PARAGRAPH_MAX_CHARS,
        rows: 4,
        placeholder: t("reference.area.descriptionPlaceholder"),
      },
      {
        name: "status",
        label: t("reference.field.status"),
        type: "select",
        required: true,
        create: false,
        options: statusOptions,
      },
    ],
    columns: [
      {
        header: t("reference.area.column"),
        render: (item) => (
          <strong title={item.name}>{item.code}</strong>
        ),
      },
      {
        header: t("reference.area.descriptionColumn"),
        render: (item) => <span className="readonly-inline">{item.description ?? "—"}</span>,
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
    itemLabel: codeAndName,
  };

  const roomConfig: ResourceConfig<Room> = {
    key: "reference-rooms",
    title: t("reference.room.title"),
    singular: t("reference.room.singular"),
    description: t("reference.room.description"),
    endpoint: FOUNDATION_ENDPOINTS.rooms,
    fields: [
      {
        name: "code",
        label: t("reference.room.code"),
        type: "text",
        required: true,
        maxLength: CODE_MAX_CHARS,
        placeholder: "AULA-1",
      },
      { name: "name", label: t("reference.room.name"), type: "text", required: true, maxLength: REFERENCE_MAX_CHARS },
      {
        name: "concurrent_defences",
        label: t("reference.room.concurrentDefences"),
        type: "number",
        required: true,
        min: 1,
        help: t("reference.room.concurrentHelp"),
      },
      {
        name: "status",
        label: t("reference.field.status"),
        type: "select",
        required: true,
        create: false,
        options: statusOptions,
      },
    ],
    columns: [
      {
        header: t("reference.room.column"),
        render: (item) => (
          <>
            <strong>{item.code}</strong>
            <span className="cell-subtitle">{item.name}</span>
          </>
        ),
      },
      {
        header: t("reference.room.concurrentDefences"),
        render: (item) => item.concurrent_defences,
      },
    ],
    initialValues: { code: "", name: "", concurrent_defences: "1" },
    toForm: (item) => ({
      code: item.code,
      name: item.name,
      concurrent_defences: String(item.concurrent_defences),
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      ...textPayload(values, ["code", "name"]),
      concurrent_defences: Number(asString(values, "concurrent_defences")),
      ...statusPayload(values, mode),
    }),
    itemLabel: codeAndName,
  };

  const callConfig: ResourceConfig<DefenceCall> = {
    key: "reference-defence-calls",
    title: t("reference.call.title"),
    singular: t("reference.call.singular"),
    description: t("reference.call.description"),
    endpoint: FOUNDATION_ENDPOINTS.defenceCalls,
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
        maxLength: CODE_MAX_CHARS,
        placeholder: "T2-ORD",
      },
      { name: "name", label: t("reference.call.name"), type: "text", required: true, maxLength: REFERENCE_MAX_CHARS },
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
        name: "consecutive_service_limit",
        label: t("reference.call.consecutiveServiceLimit"),
        type: "number",
        min: 1,
        help: t("reference.call.consecutiveServiceHelp"),
      },
      {
        name: "max_simultaneous_defences",
        label: t("reference.call.maxSimultaneousDefences"),
        type: "number",
        min: 1,
        help: t("reference.call.maxSimultaneousHelp"),
      },
      {
        name: "solver_time_limit_seconds",
        label: t("reference.call.solverTimeLimit"),
        type: "number",
        min: 1,
        help: t("reference.call.solverTimeHelp"),
      },
      {
        name: "issue_cutoff_weeks",
        label: t("reference.call.issueCutoffWeeks"),
        type: "number",
        min: 0,
        max: 52,
        help: t("reference.call.issueCutoffWeeksHelp"),
      },
      {
        name: "status",
        label: t("reference.field.status"),
        type: "select",
        required: true,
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
        header: t("reference.call.termYear"),
        render: (item) => {
          const term = termsById.get(item.term_id);
          if (!term) return t("reference.unknownTerm");
          const year = yearsById.get(term.academic_year_id);
          return (
            <>
              <strong>
                {term.code} — {term.name}
              </strong>
              <span className="cell-subtitle">
                {year
                  ? `${year.code} — ${year.name}`
                  : t("reference.unknownYear")}
              </span>
            </>
          );
        },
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
      {
        header: t("reference.call.issueCutoffColumn"),
        render: (item) => formatSchoolDate(item.issue_cutoff_date, locale),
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
      consecutive_service_limit: "",
      max_simultaneous_defences: "",
      solver_time_limit_seconds: "",
      issue_cutoff_weeks: "2",
    },
    toForm: (item) => ({
      term_id: item.term_id,
      code: item.code,
      name: item.name,
      kind: item.kind,
      submission_deadline: toDateTimeInput(item.submission_deadline),
      defence_starts_on: item.defence_starts_on,
      defence_ends_on: item.defence_ends_on,
      consecutive_service_limit: item.consecutive_service_limit
        ? String(item.consecutive_service_limit)
        : "",
      max_simultaneous_defences: item.max_simultaneous_defences
        ? String(item.max_simultaneous_defences)
        : "",
      solver_time_limit_seconds: item.solver_time_limit_seconds
        ? String(item.solver_time_limit_seconds)
        : "",
      issue_cutoff_weeks: String(item.issue_cutoff_weeks),
      status: item.status,
    }),
    toPayload: (values, mode) => ({
      ...(mode === "create" ? { term_id: asString(values, "term_id") } : {}),
      ...textPayload(values, ["code", "name", "kind", "defence_starts_on", "defence_ends_on"]),
      submission_deadline: new Date(asString(values, "submission_deadline")).toISOString(),
      consecutive_service_limit: optionalInt(values, "consecutive_service_limit"),
      max_simultaneous_defences: optionalInt(values, "max_simultaneous_defences"),
      solver_time_limit_seconds: optionalInt(values, "solver_time_limit_seconds"),
      issue_cutoff_weeks: optionalInt(values, "issue_cutoff_weeks"),
      ...statusPayload(values, mode),
    }),
    onSaved: refreshOptions,
    itemLabel: codeAndName,
  };

  const tabLabels: Record<Tab, string> = {
    years: t("reference.tab.years"),
    terms: t("reference.tab.terms"),
    degrees: t("reference.tab.degrees"),
    areas: t("reference.tab.areas"),
    rooms: t("reference.tab.rooms"),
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
      case "rooms":
        return <CrudPanel key="rooms" config={roomConfig} readOnly={readOnly} />;
      case "calls":
        return <CrudPanel key="calls" config={callConfig} readOnly={readOnly} />;
      default:
        return <CrudPanel key="years" config={yearConfig} readOnly={readOnly} />;
    }
  }

  return (
    <section className="page-stack">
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
