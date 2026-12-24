import { useQueryClient } from "@tanstack/react-query";
import { lazy, useDeferredValue, useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";

import { ActionFeedback } from "../../../components/ActionFeedback";
import { ConfidentialityBadge } from "../../../components/ConfidentialityBadge";
import { CountChip } from "../../../components/CountChip";
import { ConfirmDialog } from "../../../components/ConfirmDialog";
import { ProblemAlert } from "../../../components/ProblemAlert";
import { RowActions, type RowAction } from "../../../components/RowActions";
import { TopicDetailButton } from "../../../components/TopicDetailButton";
import { StatusBadge } from "../../../components/StatusBadge";
import { Tabs } from "../../../components/Tabs";
import { tabPanelProps } from "../../../components/tabIds";
import { LocalizedError } from "../../../errors";
import { disableTopic, openTopic } from "../../../features/tfe/api";
import {
  useTopicFormOptions,
  useTopics,
} from "../../../features/tfe/queries";
import { useI18n } from "../../../i18n";
import type { TranslationKey } from "../../../i18n";
import { formatSchoolDateTime } from "../../../i18n/format";
import {
  MODALITY_KEYS,
  REGISTRAR_REASON_KEYS,
} from "../../../i18n/labels";
import { Pagination, ResourceTable } from "../../foundation/shared";
import { DrawerBoundary } from "./DrawerBoundary";
import { TopicSupervisors } from "./TopicSupervisors";
import type { TopicDraft } from "./topicForm";
import type { Topic } from "./topicTypes";

const AbstractDrawer = lazy(() =>
  import("./AbstractDrawer").then((module) => ({
    default: module.AbstractDrawer,
  })),
);
const ConfidentialityDrawer = lazy(() =>
  import("./ConfidentialityDrawer").then((module) => ({
    default: module.ConfidentialityDrawer,
  })),
);
const TopicFormDrawer = lazy(() =>
  import("./TopicFormDrawer").then((module) => ({
    default: module.TopicFormDrawer,
  })),
);

const STAGE_LABELS: Record<string, TranslationKey> = {
  DRAFT: "tfe.topic.stageDraft",
  AGREED: "tfe.topic.stagePending",
  PENDING_REGISTRAR_INSCRIPTION: "tfe.topic.stagePending",
  INSCRIBED: "tfe.topic.stageInscribed",
  REGISTRAR_INSCRIPTION_REJECTED: "tfe.topic.stagePending",
  CANCELLED: "tfe.topic.stageCancelled",
};

export function TeacherTopics() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [searchParams] = useSearchParams();
  const [tab, setTab] = useState<"offers" | "assigned">(
    searchParams.get("tab") === "assigned" ? "assigned" : "offers",
  );
  const [draft, setDraft] = useState<TopicDraft | undefined>(undefined);
  const [confidentialityTopic, setConfidentialityTopic] =
    useState<Topic | null>(null);
  const [abstractTopic, setAbstractTopic] = useState<Topic | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [draftTarget, setDraftTarget] = useState<Topic | null>(null);
  const [searchInput, setSearchInput] = useState("");
  const [offset, setOffset] = useState(0);
  const search = useDeferredValue(searchInput.trim());

  useEffect(() => {
    setOffset(0);
  }, [search, tab]);

  const optionsQuery = useTopicFormOptions();
  const topicsQuery = useTopics({
    search,
    assigned: tab === "assigned",
    limit: 25,
    offset,
  });
  const topics = topicsQuery.data?.items ?? [];
  const options = optionsQuery.data;
  const assignedTopics = topics.filter(
    (topic) => topic.status === "ASSIGNED",
  );
  const offers = topics.filter((topic) => topic.status !== "ASSIGNED");
  const statusCounts = topicsQuery.data?.status_counts;
  const hasStatusCounts = Boolean(
    statusCounts && Object.keys(statusCounts).length > 0,
  );
  const assignedCount = hasStatusCounts
    ? (statusCounts?.ASSIGNED ?? 0)
    : assignedTopics.length;
  const offerCount = hasStatusCounts
    ? Object.values(statusCounts ?? {}).reduce((sum, value) => sum + value, 0) -
      assignedCount
    : offers.length;
  const topicTotal = topicsQuery.data?.total ?? 0;

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["tfe"] });
  }

  async function runAction(topic: Topic, path: "open" | "disable") {
    setBusyId(topic.id);
    setError(null);
    setNotice(null);
    try {
      if (path === "open") {
        await openTopic(topic.id);
      } else {
        await disableTopic(topic.id);
      }
      setNotice(
        t(path === "open" ? "tfe.notice.opened" : "tfe.notice.disabled"),
      );
      await refresh();
    } catch (caught) {
      setError(
        caught instanceof Error
          ? caught
          : new LocalizedError(t("tfe.actionFailed")),
      );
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
                REGISTRAR_REASON_KEYS[thesis.registrar_rejection_reason],
              )}
            </span>
          ) : null}
        </>
      );
    }
    const stageLabel = STAGE_LABELS[thesis.status];
    return (
      <StatusBadge
        status={thesis.status}
        label={stageLabel ? t(stageLabel) : undefined}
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
        <Tabs
          id="teacher-topics"
          label={t("tfe.teacher.tabsLabel")}
          value={tab}
          onChange={(next) => {
            setTab(next);
            setOffset(0);
          }}
          items={[
            {
              value: "offers",
              label: (
                <>
                  {t("tfe.topic.tabOffers")} <CountChip count={offerCount} />
                </>
              ),
            },
            {
              value: "assigned",
              label: (
                <>
                  {t("tfe.topic.tabAssigned")}{" "}
                  <CountChip count={assignedCount} />
                </>
              ),
            },
          ]}
        />
        <div className="filter-row">
          <label>
            <span>{t("tfe.overview.search")}</span>
            <input
              type="search"
              value={searchInput}
              placeholder={t("tfe.teacher.searchPlaceholder")}
              onChange={(event) => setSearchInput(event.target.value)}
            />
          </label>
        </div>
        <ActionFeedback
          error={error}
          errorMessage={t("tfe.actionFailed")}
          notice={notice}
          busy={topicsQuery.isPending}
        />
        {topicsQuery.isError ? (
          <ProblemAlert error={topicsQuery.error} />
        ) : null}

        {tab === "offers" ? (
          <div {...tabPanelProps("teacher-topics", "offers")}>
            {!topicsQuery.isPending && offers.length === 0 ? (
              <p className="empty-state">
                {search
                  ? t("tfe.teacher.noSearchResults")
                  : t("tfe.teacher.empty")}
              </p>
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
                  const isOwner =
                    options?.current_teacher_id === topic.owner_teacher_id;
                  const confidentiality = topic.confidentiality?.status;
                  const canOpen =
                    isOwner &&
                    topic.status === "DRAFT" &&
                    confidentiality !== "PENDING";
                  const canRequestConfidentiality =
                    isOwner &&
                    topic.status === "DRAFT" &&
                    confidentiality !== "PENDING" &&
                    confidentiality !== "APPROVED";
                  const offerActions: RowAction[] = [];
                  if (isOwner && topic.status === "DRAFT") {
                    offerActions.push({
                      key: "edit",
                      node: (
                        <button
                          className="button button-small button-secondary"
                          type="button"
                          onClick={() => setDraft({ kind: "edit", topic })}
                        >
                          {t("tfe.action.edit")}
                        </button>
                      ),
                    });
                    if (canOpen) {
                      offerActions.push({
                        key: "open",
                        node: (
                          <button
                            className="button button-small button-secondary"
                            type="button"
                            onClick={() => void runAction(topic, "open")}
                            disabled={busyId === topic.id}
                          >
                            {t("tfe.action.open")}
                          </button>
                        ),
                      });
                    }
                    if (canRequestConfidentiality) {
                      offerActions.push({
                        key: "confidentiality",
                        node: (
                          <button
                            className="button button-small button-secondary"
                            type="button"
                            onClick={() => setConfidentialityTopic(topic)}
                          >
                            {t("tfe.action.confidentiality")}
                          </button>
                        ),
                      });
                    }
                  }
                  if (isOwner && topic.status === "OPEN") {
                    offerActions.push({
                      key: "disable",
                      node: (
                        <button
                          className="button button-small button-danger"
                          type="button"
                          onClick={() => setDraftTarget(topic)}
                          disabled={busyId === topic.id}
                        >
                          {t("tfe.action.disable")}
                        </button>
                      ),
                    });
                  }
                  return (
                    <tr key={topic.id}>
                      <td data-label={t("tfe.column.topic")}>
                        <strong title={topic.title}>{topic.title}</strong>
                        <TopicSupervisors
                          topic={topic}
                          compact
                          showOwner={false}
                        />
                        {!isOwner ? (
                          <span className="cell-subtitle">
                            {t("tfe.teacher.readOnly")}
                          </span>
                        ) : null}
                        {topic.last_interest_at ? (
                          <span className="cell-subtitle">
                            {t("tfe.topic.lastInterest", {
                              date: formatSchoolDateTime(
                                topic.last_interest_at,
                                locale,
                              ),
                            })}
                          </span>
                        ) : null}
                      </td>
                      <td data-label={t("tfe.column.modality")}>
                        {t(MODALITY_KEYS[topic.modality])}
                      </td>
                      <td data-label={t("tfe.column.degrees")}>
                        {topic.degrees
                          .map((degree) => degree.code)
                          .join(" · ")}
                      </td>
                      <td data-label={t("tfe.column.status")}>
                        <StatusBadge status={topic.status} />
                      </td>
                      <td data-label={t("tfe.column.confidentiality")}>
                        <ConfidentialityBadge
                          status={topic.confidentiality?.status ?? null}
                          months={
                            topic.confidentiality?.window_months ?? null
                          }
                        />
                      </td>
                      <td
                        className="row-actions-cell"
                        data-label={t("common.actions")}
                      >
                        <RowActions
                          label={t("common.moreActionsFor", {
                            name: topic.title,
                          })}
                          tooltip={t("common.moreActions")}
                          actions={offerActions}
                          inlineFrom={1000}
                          trailing={
                            <TopicDetailButton
                              label={t("tfe.topic.openDetails", {
                                title: topic.title,
                              })}
                              tooltip={t("tfe.topic.openDetailsTooltip")}
                              onClick={() => setAbstractTopic(topic)}
                            />
                          }
                        />
                      </td>
                    </tr>
                  );
                })}
              </ResourceTable>
            ) : null}
          </div>
        ) : (
          <div {...tabPanelProps("teacher-topics", "assigned")}>
            {!topicsQuery.isPending && assignedTopics.length === 0 ? (
              <p className="empty-state">
                {search
                  ? t("tfe.teacher.noSearchResults")
                  : t("tfe.topic.assignedEmpty")}
              </p>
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
                  const owned =
                    options?.current_teacher_id === topic.owner_teacher_id;
                  const assignedActions: RowAction[] = [];
                  if (thesis) {
                    assignedActions.push({
                      key: "thesis",
                      node: (
                        <Link
                          className="button button-small button-secondary"
                          to={`/theses/${thesis.id}?from=assigned`}
                        >
                          {thesis.status === "CANCELLED"
                            ? t("tfe.requests.viewRejectedThesis")
                            : t("tfe.student.openThesis")}
                        </Link>
                      ),
                    });
                  }
                  if (owned) {
                    assignedActions.push({
                      key: "requests",
                      node: (
                        <Link
                          className="button button-small button-secondary"
                          to={`/topics/assigned/requests?topic=${topic.id}`}
                        >
                          {t("tfe.topic.requests")}
                        </Link>
                      ),
                    });
                  }
                  if (
                    owned &&
                    (thesis?.status === "INSCRIBED" ||
                      thesis?.status === "CANCELLED")
                  ) {
                    assignedActions.push({
                      key: "reuse",
                      node: (
                        <button
                          className="button button-small button-secondary"
                          type="button"
                          disabled={!options}
                          onClick={() => reuse(topic)}
                        >
                          {t("tfe.topic.reuse")}
                        </button>
                      ),
                    });
                  }
                  return (
                    <tr key={topic.id}>
                      <td data-label={t("tfe.column.topic")}>
                        <strong>{topic.title}</strong>
                      </td>
                      <td data-label={t("tfe.topic.assignedStudent")}>
                        {thesis ? (
                          <span title={thesis.student_name}>
                            {thesis.student_short_name}
                            {thesis.primary_degree_code ? (
                              <> ({thesis.primary_degree_code})</>
                            ) : null}
                          </span>
                        ) : (
                          <span className="muted">—</span>
                        )}
                      </td>
                      <td data-label={t("tfe.topic.stage")}>
                        {thesisStage(topic) ?? (
                          <span className="muted">—</span>
                        )}
                      </td>
                      <td
                        className="row-actions-cell"
                        data-label={t("common.actions")}
                      >
                        <RowActions
                          label={t("common.moreActionsFor", {
                            name: thesis?.student_name ?? topic.title,
                          })}
                          tooltip={t("common.moreActions")}
                          actions={assignedActions}
                          inlineFrom={1000}
                        />
                      </td>
                    </tr>
                  );
                })}
              </ResourceTable>
            ) : null}
          </div>
        )}
        <Pagination
          total={topicTotal}
          limit={25}
          offset={offset}
          onChange={setOffset}
        />
      </section>
      {draft !== undefined && options ? (
        <DrawerBoundary>
          <TopicFormDrawer
            key={draft.kind === "edit" ? draft.topic.id : "new-topic"}
            draft={draft}
            options={options}
            onClose={() => setDraft(undefined)}
            onSaved={refresh}
          />
        </DrawerBoundary>
      ) : null}
      {confidentialityTopic ? (
        <DrawerBoundary>
          <ConfidentialityDrawer
            topic={confidentialityTopic}
            onClose={() => {
              setConfidentialityTopic(null);
            }}
            onSaved={refresh}
          />
        </DrawerBoundary>
      ) : null}
      {abstractTopic ? (
        <DrawerBoundary>
          <AbstractDrawer
            topic={abstractTopic}
            onClose={() => setAbstractTopic(null)}
          />
        </DrawerBoundary>
      ) : null}
      {draftTarget ? (
        <ConfirmDialog
          title={t("tfe.topic.confirmDraftTitle", {
            title: draftTarget.title,
          })}
          description={
            draftTarget.confidentiality?.status === "APPROVED"
              ? `${t("tfe.topic.confirmDraftBody")} ${t("tfe.topic.confirmDraftConfidentiality")}`
              : t("tfe.topic.confirmDraftBody")
          }
          confirmLabel={t("tfe.action.disable")}
          busy={busyId === draftTarget.id}
          onCancel={() => setDraftTarget(null)}
          onConfirm={() => {
            void runAction(draftTarget, "disable").finally(() =>
              setDraftTarget(null),
            );
          }}
        />
      ) : null}
    </div>
  );
}
