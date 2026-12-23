import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";

import type { components } from "../api/schema";
import { ActionFeedback } from "../components/ActionFeedback";
import { CountChip } from "../components/CountChip";
import { Drawer } from "../components/Drawer";
import { FieldLabel } from "../components/FieldRequirement";
import { TextAreaField } from "../components/TextAreaField";
import { PARAGRAPH_MAX_CHARS } from "../forms/textLimits";
import { ProblemAlert } from "../components/ProblemAlert";
import { ReplacementStatusNotice } from "../components/ReplacementStatusNotice";
import { StatusBadge } from "../components/StatusBadge";
import { ThesisLinkIcon } from "../components/ThesisLinkIcon";
import { committeeReplacementTone } from "../components/statusTone";
import {
  getCommitteeReplacement,
  listCommitteeReplacements,
  rejectCommitteeReplacement,
  retryCommitteeReplacement,
} from "../features/committees/api";
import { useTheses } from "../features/tfe/queries";
import { useI18n } from "../i18n";
import { formatSchoolDate } from "../i18n/format";

type Replacement = components["schemas"]["CommitteeReplacementSummaryRead"];
type ReplacementStatus =
  components["schemas"]["CommitteeReplacementStatus"];
type ReplacementFilter = "ALL" | ReplacementStatus;
type ActionKind = "retry" | "reject";

const FILTERS: readonly ReplacementFilter[] = [
  "PENDING",
  "COMPLETED",
  "REJECTED",
  "ALL",
];

function modeLabel(
  t: ReturnType<typeof useI18n>["t"],
  mode: components["schemas"]["CommitteeReplacementMode"],
): string {
  if (mode === "PRE_SCHEDULING") return t("p27.review.modePreScheduling");
  if (mode === "POST_SCHEDULING_MOVABLE") return t("p27.review.modeMovable");
  return t("p27.review.modeFixed");
}

export function CommitteeReplacementsPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [searchParams, setSearchParams] = useSearchParams();
  const [filter, setFilter] = useState<ReplacementFilter>("PENDING");
  const [action, setAction] = useState<{
    kind: ActionKind;
    replacementId: string;
  } | null>(null);
  const [allowMovable, setAllowMovable] = useState(false);
  const [rejectReason, setRejectReason] = useState("");
  const [pendingOutcome, setPendingOutcome] = useState<
    components["schemas"]["CommitteeReplacementRead"] | null
  >(null);
  const [orderOpen, setOrderOpen] = useState(false);
  const [orderSearch, setOrderSearch] = useState("");
  const [orderTarget, setOrderTarget] = useState<string | null>(null);
  const [orderError, setOrderError] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const replacementsQuery = useQuery({
    queryKey: ["committee-replacements", "list", filter],
    queryFn: () =>
      listCommitteeReplacements(
        filter === "ALL" ? {} : { status: filter },
      ),
  });
  const replacements: Replacement[] = replacementsQuery.data?.items ?? [];

  const orderThesesQuery = useTheses("ALL", {
    enabled: orderOpen,
    limit: 500,
  });
  const orderTheses = useMemo(() => {
    const query = orderSearch.trim().toLocaleLowerCase();
    return (orderThesesQuery.data?.items ?? []).filter((thesis) => {
      if (!thesis.committee || thesis.committee.status !== "ACTIVE") {
        return false;
      }
      if (thesis.committee.member_count <= 0) {
        return false;
      }
      if (["CLOSED", "DEFENDED"].includes(thesis.visible_state)) {
        return false;
      }
      if (
        thesis.defence &&
        !["PROVISIONAL", "CONFIRMED"].includes(thesis.defence.state)
      ) {
        return false;
      }
      if (!query) return true;
      return [thesis.title, thesis.student_name, thesis.owner_name].some(
        (value) => value.toLocaleLowerCase().includes(query),
      );
    });
  }, [orderSearch, orderThesesQuery.data]);

  const detailQuery = useQuery({
    queryKey: ["committee-replacements", "detail", action?.replacementId],
    queryFn: () => getCommitteeReplacement(action!.replacementId),
    enabled: Boolean(action),
  });
  const detail = detailQuery.data;

  useEffect(() => {
    const replacementId = searchParams.get("replacement");
    if (replacementId) {
      setAction({ kind: "retry", replacementId });
    }
  }, [searchParams]);

  function openAction(kind: ActionKind, replacement: Replacement) {
    setNotice(null);
    setError(null);
    setAllowMovable(false);
    setRejectReason("");
    setPendingOutcome(null);
    setAction({ kind, replacementId: replacement.id });
  }

  function closeAction() {
    setAction(null);
    setError(null);
    setAllowMovable(false);
    setRejectReason("");
    setPendingOutcome(null);
    if (searchParams.has("replacement")) {
      const next = new URLSearchParams(searchParams);
      next.delete("replacement");
      setSearchParams(next, { replace: true });
    }
  }

  function openOrder() {
    setNotice(null);
    setError(null);
    setOrderSearch("");
    setOrderTarget(null);
    setOrderError(null);
    setOrderOpen(true);
  }

  function closeOrder() {
    setOrderOpen(false);
    setOrderSearch("");
    setOrderTarget(null);
    setOrderError(null);
  }

  const retryMutation = useMutation({
    mutationFn: () => {
      if (!detail) throw new Error(t("p27.replacements.notLoaded"));
      return retryCommitteeReplacement(detail.id, {
        version: detail.version,
        mode: allowMovable ? "POST_SCHEDULING_MOVABLE" : undefined,
      });
    },
    onSuccess: (replacement) => {
      void queryClient.invalidateQueries({
        queryKey: ["committee-replacements"],
      });
      void queryClient.invalidateQueries({ queryKey: ["committee-review"] });
      if (replacement.status === "COMPLETED") {
        setPendingOutcome(null);
        setNotice(t("p27.replacements.retryCompleted"));
        closeAction();
      } else {
        setPendingOutcome(replacement);
      }
    },
    onError: (mutationError: Error) => setError(mutationError),
  });

  const rejectMutation = useMutation({
    mutationFn: () => {
      if (!detail) throw new Error(t("p27.replacements.notLoaded"));
      return rejectCommitteeReplacement(detail.id, {
        version: detail.version,
        reason: rejectReason.trim() || undefined,
      });
    },
    onSuccess: () => {
      setPendingOutcome(null);
      setNotice(t("p27.replacements.rejectedNotice"));
      void queryClient.invalidateQueries({
        queryKey: ["committee-replacements"],
      });
      void queryClient.invalidateQueries({ queryKey: ["committee-review"] });
      closeAction();
    },
    onError: (mutationError: Error) => setError(mutationError),
  });

  const loadError = replacementsQuery.error as Error | null;
  const detailError = detailQuery.error as Error | null;
  const summary = replacements.find(
    (replacement) => replacement.id === action?.replacementId,
  );
  const diagnostics = pendingOutcome?.diagnostics ?? detail?.diagnostics ?? [];
  const currentMode = pendingOutcome?.mode ?? detail?.mode;
  const modalTitle =
    action?.kind === "reject"
      ? t("p27.replacements.rejectTitle")
      : t("p27.replacements.retryTitle");

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p27.replacements.kicker")}</p>
            <h2>{t("p27.replacements.title")}</h2>
            <p className="panel-note-copy">{t("p27.replacements.description")}</p>
          </div>
          <div className="link-row">
            <button className="button" type="button" onClick={openOrder}>
              {t("p27.replacements.orderReplacement")}
            </button>
            <Link className="button button-secondary" to="/overview">
              {t("p27.replacements.findThesis")}
            </Link>
          </div>
        </div>
        <div className="filter-row">
          <label>
            {t("p27.review.filterStatus")}
            <select
              value={filter}
              onChange={(event) => {
                setFilter(event.target.value as ReplacementFilter);
                setNotice(null);
                setError(null);
              }}
            >
              {FILTERS.map((value) => (
                <option key={value} value={value}>
                  {value === "ALL"
                    ? t("p27.review.allStatuses")
                    : t(`p27.replacementStatus.${value}`)}
                </option>
              ))}
            </select>
          </label>
        </div>
        <ActionFeedback error={error} notice={notice} />
        {loadError ? (
          <ProblemAlert
            error={loadError}
            message={t("p27.replacements.loadFailed")}
          />
        ) : null}
      </section>

      <section className="panel">
        {replacementsQuery.isLoading ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : replacements.length === 0 ? (
          <p className="panel-note-copy">
            {filter === "PENDING"
              ? t("p27.replacements.allCaughtUp")
              : t("p27.replacements.noReplacements")}
          </p>
        ) : (
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>{t("p27.review.committee")}</th>
                  <th>{t("p27.replacements.origin")}</th>
                  <th>{t("p27.review.member")}</th>
                  <th>{t("p27.review.scope")}</th>
                  <th>{t("p27.review.mode")}</th>
                  <th>{t("p27.review.status")}</th>
                  <th>{t("p27.review.diagnostics")}</th>
                  <th>{t("p27.review.created")}</th>
                  <th>{t("p27.review.actions")}</th>
                </tr>
              </thead>
              <tbody>
                {replacements.map((replacement) => (
                  <tr key={replacement.id}>
                    <td>
                      <strong>{replacement.thesis_title}</strong>
                      <span className="cell-subtitle">
                        {replacement.call_name}
                      </span>
                    </td>
                    <td>
                      {replacement.issue_id
                        ? t("p27.replacements.originIssue")
                        : t("p27.replacements.originExceptional")}
                    </td>
                    <td>
                      <strong>{replacement.replaced_teacher_name ?? "—"}</strong>
                      <span className="cell-subtitle">
                        {replacement.replaced_member_role
                          ? t(
                              `p27.committeeRole.${replacement.replaced_member_role}`,
                            )
                          : "—"}
                      </span>
                      {replacement.requested_teacher_name ? (
                        <span className="cell-subtitle">
                          {t("p27.replacements.requestedTeacher", {
                            name: replacement.requested_teacher_name,
                          })}
                        </span>
                      ) : null}
                    </td>
                    <td>
                      {replacement.scope === "FULL_COMMITTEE"
                        ? t("p27.review.scopeFull")
                        : t("p27.review.scopeSingle")}
                    </td>
                    <td>{modeLabel(t, replacement.mode)}</td>
                    <td>
                      <StatusBadge
                        status={replacement.status}
                        label={t(
                          `p27.replacementStatus.${replacement.status}`,
                        )}
                        tone={committeeReplacementTone(replacement.status)}
                      />
                      {replacement.completed_at ? (
                        <span className="cell-subtitle">
                          {formatSchoolDate(
                            replacement.completed_at.slice(0, 10),
                            locale,
                          )}
                        </span>
                      ) : null}
                      {replacement.decision_reason ? (
                        <span className="cell-subtitle readonly-text">
                          {replacement.decision_reason}
                        </span>
                      ) : null}
                    </td>
                    <td>
                      {replacement.diagnostic_count > 0 ? (
                        <CountChip count={replacement.diagnostic_count} />
                      ) : (
                        "—"
                      )}
                    </td>
                    <td>
                      {formatSchoolDate(
                        replacement.created_at.slice(0, 10),
                        locale,
                      )}
                    </td>
                    <td className="row-actions-cell">
                      <div className="row-actions">
                        {replacement.status === "PENDING" ? (
                          <>
                            <button
                              className="button button-small"
                              type="button"
                              onClick={() => openAction("retry", replacement)}
                            >
                              {t("p27.replacements.retry")}
                            </button>
                            <button
                              className="button button-small button-destructive"
                              type="button"
                              onClick={() => openAction("reject", replacement)}
                            >
                              {t("p27.replacements.reject")}
                            </button>
                          </>
                        ) : null}
                        <ThesisLinkIcon
                          thesisId={replacement.thesis_id}
                          thesisTitle={replacement.thesis_title}
                          from="committee-replacements"
                        />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {action ? (
        <Drawer
          titleId="committee-replacement-action-title"
          title={modalTitle}
          description={
            action.kind === "reject"
              ? t("p27.replacements.rejectDescription")
              : t("p27.replacements.retryDescription")
          }
          onClose={closeAction}
          onSubmit={(event) => {
            event.preventDefault();
            setError(null);
            if (action.kind === "reject") {
              rejectMutation.mutate();
            } else {
              retryMutation.mutate();
            }
          }}
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={closeAction}
              >
                {t("common.cancel")}
              </button>
              <button
                className={
                  action.kind === "reject"
                    ? "button button-destructive"
                    : "button"
                }
                type="submit"
                disabled={
                  !detail ||
                  retryMutation.isPending ||
                  rejectMutation.isPending
                }
              >
                {retryMutation.isPending || rejectMutation.isPending
                  ? t("common.saving")
                  : action.kind === "reject"
                    ? t("p27.replacements.reject")
                    : t("p27.replacements.retry")}
              </button>
            </div>
          }
        >
          {detailError ? (
            <ProblemAlert
              error={detailError}
              message={t("p27.replacements.loadFailed")}
            />
          ) : detailQuery.isLoading || !detail ? (
            <p className="loading-line" role="status">
              {t("common.loading")}
            </p>
          ) : (
            <>
              <p className="panel-note-copy">
                {detail.issue ? (
                  <>
                    {t("p27.replacements.issueLinked")} ·{" "}
                    <span className="readonly-text">{detail.issue.reason}</span>
                  </>
                ) : null}
              </p>
              <dl className="thesis-facts">
                <div>
                  <dt>{t("p27.review.reason")}</dt>
                  <dd><span className="readonly-text">{detail.reason}</span></dd>
                </div>
                <div>
                  <dt>{t("p27.review.scope")}</dt>
                  <dd>
                    {detail.scope === "FULL_COMMITTEE"
                      ? t("p27.review.scopeFull")
                      : t("p27.review.scopeSingle")}
                  </dd>
                </div>
                <div>
                  <dt>{t("p27.review.mode")}</dt>
                  <dd>{modeLabel(t, detail.mode)}</dd>
                </div>
                <div>
                  <dt>{t("p27.review.member")}</dt>
                  <dd>
                    {summary?.replaced_teacher_name ?? "—"}
                    {summary?.replaced_member_role
                      ? ` · ${t(`p27.committeeRole.${summary.replaced_member_role}`)}`
                      : ""}
                  </dd>
                </div>
              </dl>
              <ReplacementStatusNotice
                diagnostics={diagnostics}
                mode={currentMode}
                audience="clerk"
              />
              {action.kind === "retry" &&
              detail.mode === "POST_SCHEDULING_FIXED" ? (
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    checked={allowMovable}
                    onChange={(event) => setAllowMovable(event.target.checked)}
                  />
                  <span>{t("p27.replacements.allowMovable")}</span>
                </label>
              ) : null}
              {action.kind === "reject" ? (
                <TextAreaField
                  id="committee-replacement-reject-reason"
                  label={t("p27.replacements.rejectReason")}
                  requirement="optional"
                  value={rejectReason}
                  onChange={setRejectReason}
                  maxLength={PARAGRAPH_MAX_CHARS}
                  rows={4}
                />
              ) : null}
              <ActionFeedback
                error={error}
                errorMessage={
                  action.kind === "reject"
                    ? t("p27.replacements.rejectFailed")
                    : t("p27.replacements.retryFailed")
                }
              />
            </>
          )}
        </Drawer>
      ) : null}

      {orderOpen ? (
        <Drawer
          titleId="order-replacement-title"
          title={t("p27.replacements.orderTitle")}
          description={t("p27.replacements.orderDescription")}
          bodyClassName="order-thesis-body"
          onClose={closeOrder}
          onSubmit={(event) => {
            event.preventDefault();
            if (!orderTarget) {
              setOrderError(t("p27.replacements.orderSelectThesis"));
              return;
            }
            const target = orderTarget;
            closeOrder();
            navigate(
              `/theses/${target}?from=committee-replacements&replace=1`,
            );
          }}
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={closeOrder}
              >
                {t("common.cancel")}
              </button>
              <button className="button" type="submit">
                {t("p27.replacements.orderContinue")}
              </button>
            </div>
          }
        >
          <label className="order-thesis-search">
            {t("p27.replacements.orderSearch")}
            <input
              type="search"
              value={orderSearch}
              placeholder={t("p27.replacements.orderSearchPlaceholder")}
              onChange={(event) => {
                setOrderSearch(event.target.value);
                setOrderError(null);
              }}
            />
          </label>
          {orderThesesQuery.error ? (
            <ProblemAlert
              error={orderThesesQuery.error as Error}
              message={t("p27.replacements.orderLoadFailed")}
            />
          ) : orderThesesQuery.isLoading ? (
            <p className="loading-line" role="status">
              {t("common.loading")}
            </p>
          ) : orderTheses.length === 0 ? (
            <p className="panel-note-copy">
              {t("p27.replacements.orderEmpty")}
            </p>
          ) : (
            <>
              <FieldLabel
                id="order-thesis-group-label"
                label={t("p27.replacements.orderGroupLabel")}
                requirement="required"
              />
              <div
                className="order-thesis-list"
                role="radiogroup"
                aria-labelledby="order-thesis-group-label"
                aria-required="true"
                aria-describedby={orderError ? "order-thesis-error" : undefined}
              >
              {orderTheses.map((thesis) => (
                <label key={thesis.id} className="order-thesis-option">
                  <input
                    type="radio"
                    name="order-thesis"
                    value={thesis.id}
                    checked={orderTarget === thesis.id}
                    onChange={() => {
                      setOrderTarget(thesis.id);
                      setOrderError(null);
                    }}
                  />
                  <span>
                    <strong>{thesis.title}</strong>
                    <span className="cell-subtitle">
                      {thesis.student_name}
                      {thesis.primary_degree_code
                        ? ` · ${thesis.primary_degree_code}`
                        : ""}
                    </span>
                    <span className="cell-subtitle">
                      {thesis.defence
                        ? `${formatSchoolDate(
                            thesis.defence.slot_date,
                            locale,
                          )} · ${thesis.defence.call_name}`
                        : t("p27.committees.notScheduled")}
                    </span>
                  </span>
                </label>
              ))}
              </div>
            </>
          )}
          {orderError ? (
            <p className="inline-error" role="alert" id="order-thesis-error">
              {orderError}
            </p>
          ) : null}
        </Drawer>
      ) : null}
    </div>
  );
}
