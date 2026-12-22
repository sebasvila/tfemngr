import { useDeferredValue, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import type { components } from "../../api/schema";
import { useAuth } from "../../auth/session";
import { CountChip } from "../../components/CountChip";
import { Drawer } from "../../components/Drawer";
import { MarkdownText } from "../../components/MarkdownText";
import { StatusText } from "../../components/StatusText";
import { Tabs } from "../../components/Tabs";
import { TopicDetailButton } from "../../components/TopicDetailButton";
import { tabPanelProps } from "../../components/tabIds";
import { useI18n } from "../../i18n";
import { CALL_KIND_KEYS, MODALITY_KEYS, VISIBLE_STATE_KEYS, statusKey } from "../../i18n/labels";
import type { ThesisCallKind, ThesisVisibleState } from "../../i18n/labels";
import {
  useOverviewTopicsInfinite,
  useThesesInfinite,
} from "../../features/tfe/queries";
import {
  overviewTabFromSearch,
  withOverviewOrigin,
  type OverviewTab,
} from "../../features/tfe/overviewContext";
import type {
  DefenceCallKind,
  OverviewConfidentialityFilter,
} from "../../features/tfe/api";
import { LoadMore } from "../foundation/shared";
import { ActionFeedback } from "../../components/ActionFeedback";

type TopicOverview = components["schemas"]["TopicOverviewRead"];
type ThesisOverview = components["schemas"]["ThesisOverviewRead"];

type Filters = {
  search: string;
  degree: string;
  confidentiality: string;
  state: string;
  callTerm: string;
};

type CallTermOption = {
  value: string;
  callKind: ThesisCallKind;
  termCode: string | null;
  academicYearCode: string | null;
};

const OVERVIEW_PAGE_SIZE = 50;
const EMPTY_FILTERS: Filters = {
  search: "",
  degree: "",
  confidentiality: "",
  state: "",
  callTerm: "",
};
const NOT_CONFIDENTIAL = "NOT_CONFIDENTIAL";
const NO_CALL = "NO_CALL";
const CONFIDENTIALITY_VALUES = [
  NOT_CONFIDENTIAL,
  "APPROVED",
  "PENDING",
  "REJECTED",
  "WITHDRAWN",
] as const;
const VISIBLE_STATES = Object.keys(
  VISIBLE_STATE_KEYS,
) as ThesisVisibleState[];

function callTermValue(thesis: ThesisOverview): string {
  if (!thesis.call_kind) return "";
  return [
    thesis.call_kind,
    thesis.academic_year_code ?? "",
    thesis.term_code ?? "",
  ].join("|");
}

function parseCallTermFilter(value: string): {
  callKind?: DefenceCallKind;
  academicYearCode?: string;
  termCode?: string;
  noCall?: boolean;
} {
  if (!value) return {};
  if (value === NO_CALL) return { noCall: true };
  const [callKind, academicYearCode, termCode] = value.split("|");
  return {
    callKind: callKind as DefenceCallKind | undefined,
    academicYearCode: academicYearCode || undefined,
    termCode: termCode || undefined,
  };
}

function shortCallLabel(
  kind: ThesisCallKind,
  t: ReturnType<typeof useI18n>["t"],
) {
  return t(
    kind === "ADDITIONAL"
      ? "tfe.overview.callShortAdditional"
      : "tfe.overview.callShortOrdinary",
  );
}

function callTermOptionLabel(
  option: CallTermOption,
  t: ReturnType<typeof useI18n>["t"],
) {
  return [
    shortCallLabel(option.callKind, t),
    option.termCode,
    option.academicYearCode,
  ]
    .filter(Boolean)
    .join(" · ");
}

function thesisCallTermLabel(
  thesis: ThesisOverview,
  t: ReturnType<typeof useI18n>["t"],
) {
  if (!thesis.call_kind) return "-";
  const call = shortCallLabel(thesis.call_kind, t);
  return thesis.term_code ? `${call} (${thesis.term_code})` : call;
}

function thesisCallTermTitle(
  thesis: ThesisOverview,
  t: ReturnType<typeof useI18n>["t"],
) {
  if (!thesis.call_kind) return undefined;
  return [
    t(CALL_KIND_KEYS[thesis.call_kind]),
    thesis.academic_year_code,
    thesis.term_code,
    thesis.term_name,
  ]
    .filter(Boolean)
    .join(" · ");
}

function confidentialityLabel(
  status: string | null,
  t: ReturnType<typeof useI18n>["t"],
) {
  if (status === NOT_CONFIDENTIAL || !status) {
    return t("tfe.overview.notConfidential");
  }
  if (status === "APPROVED") return t("tfe.confidentiality.confidential");
  return t(statusKey(status));
}

function OverviewConfidentiality({
  status,
  months,
}: {
  status: string | null;
  months: number | null;
}) {
  const { t } = useI18n();
  if (!status) {
    return <span className="overview-muted">{t("tfe.overview.notConfidential")}</span>;
  }
  if (status === "APPROVED") {
    return (
      <span
        className="overview-status overview-status-ok"
        title={
          months
            ? t("tfe.confidentiality.embargoMonths", { count: months })
            : undefined
        }
      >
        {t("tfe.confidentiality.confidential")}
        {months ? ` (${months}m)` : ""}
      </span>
    );
  }
  return <StatusText status={status} />;
}

function OverviewFilters({
  value,
  degrees,
  states,
  callTerms,
  hasNoCall,
  onChange,
  searchPlaceholder,
}: {
  value: Filters;
  degrees: string[];
  states?: ThesisVisibleState[];
  callTerms?: CallTermOption[];
  hasNoCall?: boolean;
  onChange: (next: Filters) => void;
  searchPlaceholder: string;
}) {
  const { t } = useI18n();
  return (
    <div className="filter-row overview-filter-row">
      <label className="overview-filter-search">
        <span>{t("tfe.overview.search")}</span>
        <input
          type="search"
          value={value.search}
          placeholder={searchPlaceholder}
          onChange={(event) =>
            onChange({ ...value, search: event.target.value })
          }
        />
      </label>
      {degrees.length > 1 ? (
        <label className="overview-filter-degree">
          <span>{t("tfe.overview.degree")}</span>
          <select
            value={value.degree}
            onChange={(event) =>
              onChange({ ...value, degree: event.target.value })
            }
          >
            <option value="">{t("tfe.overview.allDegrees")}</option>
            {degrees.map((degree) => (
              <option key={degree} value={degree}>
                {degree}
              </option>
            ))}
          </select>
        </label>
      ) : null}
      {callTerms ? (
        <label className="overview-filter-call-term">
          <span>{t("tfe.overview.callTerm")}</span>
          <select
            value={value.callTerm}
            onChange={(event) =>
              onChange({ ...value, callTerm: event.target.value })
            }
          >
            <option value="">{t("tfe.overview.allCallTerms")}</option>
            {callTerms.map((option) => (
              <option key={option.value} value={option.value}>
                {callTermOptionLabel(option, t)}
              </option>
            ))}
            {hasNoCall ? (
              <option value={NO_CALL}>{t("tfe.overview.noCall")}</option>
            ) : null}
          </select>
        </label>
      ) : null}
      <label className="overview-filter-confidentiality">
        <span>{t("tfe.overview.confidentiality")}</span>
        <select
          value={value.confidentiality}
          onChange={(event) =>
            onChange({ ...value, confidentiality: event.target.value })
          }
        >
          <option value="">{t("tfe.overview.allConfidentiality")}</option>
          {CONFIDENTIALITY_VALUES.map((status) => (
            <option key={status} value={status}>
              {confidentialityLabel(status, t)}
            </option>
          ))}
        </select>
      </label>
      {states ? (
        <label className="overview-filter-state">
          <span>{t("common.status")}</span>
          <select
            value={value.state}
            onChange={(event) =>
              onChange({ ...value, state: event.target.value })
            }
          >
            <option value="">{t("common.allStatuses")}</option>
            {states.map((state) => (
              <option key={state} value={state}>
                {t(VISIBLE_STATE_KEYS[state])}
              </option>
            ))}
          </select>
        </label>
      ) : null}
    </div>
  );
}

function uniqueDegrees(values: (string | null | undefined)[]) {
  return Array.from(new Set(values.filter(Boolean) as string[])).sort((a, b) =>
    a.localeCompare(b),
  );
}

function ExceptionalApprovalIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M12 3l7 3v5c0 4.2-2.8 7.4-7 9-4.2-1.6-7-4.8-7-9V6z" />
      <path d="M12 8v5M12 16h.01" />
    </svg>
  );
}

function DossierIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M4 6h6l2 2h8v10H4z" />
      <path d="M8 12h8M8 15h5" />
    </svg>
  );
}

function AccessLogIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M5 4h14v16H5z" />
      <path d="M8 8h8M8 12h5M8 16h3" />
      <circle cx="15.5" cy="15.5" r="2.3" />
      <path d="M17.2 17.2L20 20" />
    </svg>
  );
}

export function OverviewPage() {
  const { t } = useI18n();
  const { session } = useAuth();
  const isViceDean = Boolean(session?.user.roles.includes("VICEDEAN"));
  const isCoordinator = Boolean(
    session?.user.roles.includes("DEGREE_COORDINATOR"),
  );
  const canOpenDossier = isViceDean || isCoordinator;
  const canReadAccessLog = Boolean(
    session?.user.roles.some((role) =>
      ["SUPERUSER", "CLERK_ADMIN", "VICEDEAN"].includes(role),
    ),
  );
  const [searchParams, setSearchParams] = useSearchParams();
  const tab = overviewTabFromSearch(searchParams);
  const [topicFilters, setTopicFilters] = useState<Filters>(EMPTY_FILTERS);
  const [thesisFilters, setThesisFilters] = useState<Filters>(EMPTY_FILTERS);
  const [offerTopic, setOfferTopic] = useState<TopicOverview | null>(null);

  function changeTab(next: OverviewTab) {
    const nextParams = new URLSearchParams(searchParams);
    if (next === "theses") {
      nextParams.set("tab", "theses");
    } else {
      nextParams.delete("tab");
    }
    setSearchParams(nextParams, { replace: true });
  }

  const deferredTopicSearch = useDeferredValue(topicFilters.search.trim());
  const deferredThesisSearch = useDeferredValue(thesisFilters.search.trim());
  const topicsQuery = useOverviewTopicsInfinite({
    limit: OVERVIEW_PAGE_SIZE,
    search: deferredTopicSearch || undefined,
    degreeCode: topicFilters.degree || undefined,
    confidentiality: (topicFilters.confidentiality ||
      undefined) as OverviewConfidentialityFilter | undefined,
  });
  const callTermFilter = parseCallTermFilter(thesisFilters.callTerm);
  const thesesQuery = useThesesInfinite("ALL", {
    limit: OVERVIEW_PAGE_SIZE,
    search: deferredThesisSearch || undefined,
    degreeCode: thesisFilters.degree || undefined,
    confidentiality: (thesisFilters.confidentiality ||
      undefined) as OverviewConfidentialityFilter | undefined,
    callKind: callTermFilter.callKind,
    academicYearCode: callTermFilter.academicYearCode,
    termCode: callTermFilter.termCode,
    noCall: callTermFilter.noCall,
    visibleState: (thesisFilters.state ||
      undefined) as ThesisVisibleState | undefined,
  });
  const topics = useMemo(
    () => topicsQuery.data?.pages.flatMap((page) => page.items) ?? [],
    [topicsQuery.data],
  );
  const theses = useMemo(
    () => thesesQuery.data?.pages.flatMap((page) => page.items) ?? [],
    [thesesQuery.data],
  );
  const topicCount = topicsQuery.data?.pages[0]?.total ?? 0;
  const thesisCount = thesesQuery.data?.pages[0]?.total ?? 0;
  const activeQuery = tab === "theses" ? thesesQuery : topicsQuery;

  const topicDegreeOptions = useMemo(() => {
    const serverDegrees = topicsQuery.data?.pages[0]?.degrees;
    return serverDegrees && serverDegrees.length > 0
      ? serverDegrees
      : uniqueDegrees(topics.flatMap((topic) => topic.degree_codes));
  }, [topics, topicsQuery.data]);
  const thesisDegreeOptions = useMemo(() => {
    const serverDegrees = thesesQuery.data?.pages[0]?.degrees;
    return serverDegrees && serverDegrees.length > 0
      ? serverDegrees
      : uniqueDegrees(theses.map((thesis) => thesis.primary_degree_code));
  }, [theses, thesesQuery.data]);
  const thesisCallTermOptions = useMemo(() => {
    const options = new Map<string, CallTermOption>();
    const serverCalls = thesesQuery.data?.pages[0]?.calls;
    if (serverCalls !== undefined) {
      for (const call of serverCalls) {
        const value = [
          call.call_kind,
          call.academic_year_code,
          call.term_code,
        ].join("|");
        if (!options.has(value)) {
          options.set(value, {
            value,
            callKind: call.call_kind,
            termCode: call.term_code || null,
            academicYearCode: call.academic_year_code || null,
          });
        }
      }
    } else {
      for (const thesis of theses) {
        if (!thesis.call_kind) continue;
        const value = callTermValue(thesis);
        if (options.has(value)) continue;
        options.set(value, {
          value,
          callKind: thesis.call_kind,
          termCode: thesis.term_code ?? null,
          academicYearCode: thesis.academic_year_code ?? null,
        });
      }
    }
    return Array.from(options.values()).sort((left, right) => {
      const year = (right.academicYearCode ?? "").localeCompare(
        left.academicYearCode ?? "",
      );
      if (year !== 0) return year;
      const term = (left.termCode ?? "").localeCompare(
        right.termCode ?? "",
      );
      if (term !== 0) return term;
      return left.callKind === right.callKind
        ? 0
        : left.callKind === "ORDINARY"
          ? -1
          : 1;
    });
  }, [theses, thesesQuery.data]);
  const hasThesesWithoutCall =
    thesesQuery.data?.pages[0]?.has_no_call ??
    theses.some((thesis) => !thesis.call_kind);
  const hasTopicFilters = Boolean(
    topicFilters.search ||
      topicFilters.degree ||
      topicFilters.confidentiality,
  );
  const hasThesisFilters = Boolean(
    thesisFilters.search ||
      thesisFilters.degree ||
      thesisFilters.confidentiality ||
      thesisFilters.callTerm ||
      thesisFilters.state,
  );
  const hasExceptionalActions =
    isViceDean &&
    theses.some((thesis) => Boolean(thesis.exceptional_approval_version_id));
  const maxExtraActions = theses.reduce((maximum, thesis) => {
    const extra =
      (isViceDean && thesis.exceptional_approval_version_id ? 1 : 0) +
      (canOpenDossier && thesis.dossier_attempt_id ? 1 : 0) +
      (canReadAccessLog && thesis.access_log_version_id ? 1 : 0);
    return Math.max(maximum, extra);
  }, 0);
  const thesisTableActionClasses = [
    hasExceptionalActions ? "has-exceptional-actions" : "",
    maxExtraActions > 0 ? "has-extra-actions" : "",
    maxExtraActions > 1 ? "has-many-actions" : "",
    maxExtraActions > 2 ? "has-four-actions" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.overview.kicker")}</p>
            <p className="panel-note-copy">{t("tfe.overview.lede")}</p>
          </div>
        </div>
        <div className="overview-tabs">
          <Tabs
            id="tfe-overview"
            label={t("tfe.overview.tabsLabel")}
            value={tab}
            onChange={changeTab}
            items={[
              {
                value: "topics",
                label: (
                  <>
                    {t("tfe.overview.topicsTab")}{" "}
                    <CountChip count={topicCount} />
                  </>
                ),
              },
              {
                value: "theses",
                label: (
                  <>
                    {t("tfe.overview.thesesTab")}{" "}
                    <CountChip count={thesisCount} />
                  </>
                ),
              },
            ]}
          />
        </div>
        <ActionFeedback
          error={activeQuery.isError ? activeQuery.error : null}
          errorMessage={t("tfe.overview.loadFailed")}
          busy={activeQuery.isPending}
        />

        <div {...tabPanelProps("tfe-overview", tab)}>
          {tab === "topics" ? (
            <>
              <OverviewFilters
                value={topicFilters}
                degrees={topicDegreeOptions}
                onChange={setTopicFilters}
                searchPlaceholder={t("tfe.overview.searchTopics")}
              />
              {!topicsQuery.isPending && topics.length === 0 ? (
                <p className="empty-state">
                  {hasTopicFilters
                    ? t("tfe.overview.noFilterResults")
                    : t("tfe.overview.topicsEmpty")}
                </p>
              ) : null}
              {topics.length > 0 ? (
                <div className="overview-table-wrap">
                  <table className="data-table overview-table overview-table-topics">
                    <thead>
                      <tr>
                        <th scope="col" className="overview-title-cell">
                          {t("tfe.overview.topic")}
                        </th>
                        <th
                          scope="col"
                          className="overview-hide-mobile overview-hide-medium"
                        >
                          {t("tfe.overview.modality")}
                        </th>
                        <th scope="col" className="overview-owner-cell">
                          <span className="overview-label-full">
                            {t("tfe.overview.advisor")}
                          </span>
                          <span className="overview-label-short">
                            {t("tfe.overview.ownerShort")}
                          </span>
                        </th>
                        <th scope="col">{t("tfe.overview.degrees")}</th>
                        <th scope="col" className="overview-hide-mobile">
                          {t("tfe.overview.confidentiality")}
                        </th>
                        <th scope="col" className="overview-detail-cell">
                          <span className="visually-hidden">
                            {t("tfe.overview.offerDetails")}
                          </span>
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {topics.map((topic) => (
                        <tr key={topic.id}>
                          <td className="overview-title-cell">
                            <span
                              className="overview-title"
                              title={topic.title}
                            >
                              {topic.title}
                            </span>
                          </td>
                          <td className="overview-hide-mobile overview-hide-medium">
                            {t(MODALITY_KEYS[topic.modality])}
                          </td>
                          <td className="overview-owner-cell">
                            <span
                              className="overview-owner"
                              title={topic.owner_name}
                            >
                              {topic.owner_short_name}
                            </span>
                          </td>
                          <td>
                            <span
                              className="overview-cell-text"
                              title={topic.degree_codes.join(" · ")}
                            >
                              {topic.degree_codes.join(" · ")}
                            </span>
                          </td>
                          <td className="overview-hide-mobile">
                            <OverviewConfidentiality
                              status={topic.confidentiality_status}
                              months={topic.embargo_months}
                            />
                          </td>
                          <td className="overview-detail-cell">
                            <TopicDetailButton
                              label={t("tfe.overview.openOffer", {
                                title: topic.title,
                              })}
                              onClick={() => setOfferTopic(topic)}
                            />
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
              <LoadMore
                total={topicCount}
                loaded={topics.length}
                busy={topicsQuery.isFetchingNextPage}
                onLoadMore={() => void topicsQuery.fetchNextPage()}
              />
            </>
          ) : (
            <>
              <OverviewFilters
                value={thesisFilters}
                degrees={thesisDegreeOptions}
                states={VISIBLE_STATES}
                callTerms={thesisCallTermOptions}
                hasNoCall={hasThesesWithoutCall}
                onChange={setThesisFilters}
                searchPlaceholder={t("tfe.overview.searchTheses")}
              />
              {!thesesQuery.isPending && theses.length === 0 ? (
                <p className="empty-state">
                  {hasThesisFilters
                    ? t("tfe.overview.noFilterResults")
                    : t("tfe.overview.thesesEmpty")}
                </p>
              ) : null}
              {theses.length > 0 ? (
                <div className="overview-table-wrap">
                  <table
                    className={`data-table overview-table overview-table-theses${
                      thesisTableActionClasses
                        ? ` ${thesisTableActionClasses}`
                        : ""
                    }`}
                  >
                    <thead>
                      <tr>
                        <th scope="col" className="overview-title-cell">
                          {t("tfe.overview.thesis")}
                        </th>
                        <th
                          scope="col"
                          className="overview-hide-mobile overview-hide-medium"
                        >
                          {t("tfe.overview.modality")}
                        </th>
                        <th scope="col" className="overview-call-cell overview-hide-mobile">
                          {t("tfe.overview.call")}
                        </th>
                        <th scope="col" className="overview-owner-cell">
                          <span className="overview-label-full">
                            {t("tfe.overview.advisor")}
                          </span>
                          <span className="overview-label-short">
                            {t("tfe.overview.ownerShort")}
                          </span>
                        </th>
                        <th
                          scope="col"
                          className="overview-hide-mobile overview-confidentiality-cell"
                        >
                          {t("tfe.overview.confidentiality")}
                        </th>
                        <th scope="col" className="overview-student-cell">
                          {t("tfe.overview.student")}
                        </th>
                        <th
                          scope="col"
                          className="overview-hide-mobile overview-status-cell"
                        >
                          {t("common.status")}
                        </th>
                        <th scope="col" className="overview-detail-cell">
                          <span className="visually-hidden">
                            {t("tfe.overview.thesisDetails")}
                          </span>
                        </th>
                      </tr>
                    </thead>
                    <tbody>
                      {theses.map((thesis) => (
                        <tr key={thesis.id}>
                          <td className="overview-title-cell">
                            <span
                              className="overview-title"
                              title={thesis.title}
                            >
                              {thesis.title}
                            </span>
                            {thesis.call_kind ? (
                              <span
                                className="overview-title-meta"
                                title={thesisCallTermTitle(thesis, t)}
                              >
                                {thesisCallTermLabel(thesis, t)}
                              </span>
                            ) : null}
                          </td>
                          <td className="overview-hide-mobile overview-hide-medium">
                            {t(MODALITY_KEYS[thesis.modality])}
                          </td>
                          <td
                            className="overview-call-cell overview-hide-mobile"
                            title={thesisCallTermTitle(thesis, t)}
                          >
                            {thesisCallTermLabel(thesis, t)}
                          </td>
                          <td className="overview-owner-cell">
                            <span
                              className="overview-owner"
                              title={thesis.owner_name}
                            >
                              {thesis.owner_short_name}
                            </span>
                          </td>
                          <td className="overview-hide-mobile overview-confidentiality-cell">
                            <OverviewConfidentiality
                              status={thesis.confidentiality_status}
                              months={thesis.embargo_months}
                            />
                          </td>
                          <td className="overview-student-cell">
                            <span
                              className="overview-cell-text"
                              title={`${thesis.student_name}${
                                thesis.primary_degree_code
                                  ? ` (${thesis.primary_degree_code})`
                                  : ""
                              }`}
                            >
                              {thesis.student_short_name}
                              {thesis.primary_degree_code ? (
                                <> ({thesis.primary_degree_code})</>
                              ) : null}
                            </span>
                          </td>
                          <td className="overview-hide-mobile overview-status-cell">
                            <StatusText
                              status={thesis.visible_state}
                              label={t(
                                VISIBLE_STATE_KEYS[thesis.visible_state],
                              )}
                            />
                          </td>
                          <td className="overview-detail-cell">
                            <div className="overview-row-actions">
                              {isViceDean &&
                              thesis.exceptional_approval_version_id ? (
                                <Link
                                  className="overview-detail-link overview-exceptional-link"
                                  to={withOverviewOrigin(
                                    `/submission-versions/${thesis.exceptional_approval_version_id}/exceptional-approval`,
                                    "theses",
                                  )}
                                  aria-label={t(
                                    "p35.exceptional.actionFor",
                                    { title: thesis.title },
                                  )}
                                  title={t("p35.exceptional.actionFor", {
                                    title: thesis.title,
                                  })}
                                >
                                  <ExceptionalApprovalIcon />
                                </Link>
                              ) : null}
                              {canOpenDossier && thesis.dossier_attempt_id ? (
                                <Link
                                  className="overview-detail-link overview-dossier-link"
                                  to={withOverviewOrigin(
                                    `/my-defence/dossier/${thesis.dossier_attempt_id}`,
                                    "theses",
                                  )}
                                  aria-label={t("p35.dossier.actionFor", {
                                    title: thesis.title,
                                  })}
                                  title={t("p35.dossier.actionFor", {
                                    title: thesis.title,
                                  })}
                                >
                                  <DossierIcon />
                                </Link>
                              ) : null}
                              {canReadAccessLog && thesis.access_log_version_id ? (
                                <Link
                                  className="overview-detail-link overview-access-log-link"
                                  to={withOverviewOrigin(
                                    `/submission-versions/${thesis.access_log_version_id}/access-log`,
                                    "theses",
                                  )}
                                  aria-label={t("p35.accessLog.actionFor", {
                                    title: thesis.title,
                                  })}
                                  title={t("p35.accessLog.actionFor", {
                                    title: thesis.title,
                                  })}
                                >
                                  <AccessLogIcon />
                                </Link>
                              ) : null}
                              <Link
                                className="overview-detail-link"
                                to={withOverviewOrigin(
                                  `/theses/${thesis.id}`,
                                  "theses",
                                )}
                                aria-label={t("tfe.overview.openThesis", {
                                  title: thesis.title,
                                })}
                                title={t("tfe.overview.openThesis", {
                                  title: thesis.title,
                                })}
                              >
                                <svg viewBox="0 0 24 24" aria-hidden="true">
                                  <path d="M6 3h8l4 4v14H6z" />
                                  <path d="M14 3v4h4" />
                                  <path d="M9 12h6M9 16h6" />
                                </svg>
                              </Link>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              ) : null}
              <LoadMore
                total={thesisCount}
                loaded={theses.length}
                busy={thesesQuery.isFetchingNextPage}
                onLoadMore={() => void thesesQuery.fetchNextPage()}
              />
            </>
          )}
        </div>
      </section>

      {offerTopic ? (
        <Drawer
          titleId="overview-offer-title"
          kicker={t("tfe.overview.offerDetail")}
          side="right"
          title={offerTopic.title}
          description={
            <>
              <span className="cell-subtitle">
                {t("tfe.overview.advisor")}: {offerTopic.owner_name}
              </span>
              {offerTopic.coadvisor ? (
                <span className="cell-subtitle">
                  {t("tfe.supervisor.CO_ADVISOR")}:{" "}
                  {offerTopic.coadvisor.display_name}
                </span>
              ) : null}
              {offerTopic.external_advisor ? (
                <span className="cell-subtitle">
                  {t("tfe.supervisor.EXTERNAL_ADVISOR")}:{" "}
                  {offerTopic.external_advisor.display_name}
                </span>
              ) : null}
              <span className="cell-subtitle">
                {t(MODALITY_KEYS[offerTopic.modality])} ·{" "}
                {offerTopic.degree_codes.join(" · ")}
              </span>
              <span className="cell-subtitle">
                {t("tfe.detail.mainArea")}: {offerTopic.main_area.name}
              </span>
              {offerTopic.secondary_area ? (
                <span className="cell-subtitle">
                  {t("tfe.detail.secondaryArea")}:{" "}
                  {offerTopic.secondary_area.name}
                </span>
              ) : null}
              <div className="abstract-confidentiality">
                <OverviewConfidentiality
                  status={offerTopic.confidentiality_status}
                  months={offerTopic.embargo_months}
                />
              </div>
            </>
          }
          onClose={() => setOfferTopic(null)}
          wide
          bodyClassName=""
        >
          <MarkdownText source={offerTopic.abstract} />
        </Drawer>
      ) : null}
    </div>
  );
}
