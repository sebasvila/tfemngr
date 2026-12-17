import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useMemo, useState } from "react";
import { Link } from "react-router-dom";

import type { components } from "../../api/schema";
import { isClerk, isSuperuser, useAuth } from "../../auth/session";
import { ActionFeedback } from "../../components/ActionFeedback";
import { ConfirmDialog } from "../../components/ConfirmDialog";
import { CountChip } from "../../components/CountChip";
import { Drawer } from "../../components/Drawer";
import { ProblemAlert } from "../../components/ProblemAlert";
import { RowActions } from "../../components/RowActions";
import { StatusBadge } from "../../components/StatusBadge";
import { ThesisLinkIcon } from "../../components/ThesisLinkIcon";
import { TitleWithCount } from "../../components/TitleWithCount";
import type { StatusTone } from "../../components/statusTone";
import {
  createCommitteeRun,
  getCommittee,
  getCommitteeRun,
  listCallCommittees,
  listCommitteeCallsWithConsole,
  listCommitteeRuns,
} from "../../features/committees/api";
import { useI18n } from "../../i18n";
import type { TranslationKey } from "../../i18n";
import { formatSchoolDateTime } from "../../i18n/format";
import { statusKey } from "../../i18n/labels";
import { Pagination, ResourceTable } from "../foundation/shared";

type CommitteeCall = components["schemas"]["CommitteeCallRead"];
type CommitteeRunSummary = components["schemas"]["CommitteeRunSummaryRead"];
type CommitteeSummary = components["schemas"]["CommitteeSummaryRead"];
type CommitteeStatus = components["schemas"]["CommitteeStatus"];
type CommitteeRunStatus = components["schemas"]["CommitteeRunStatus"];

const RUN_STATUSES: CommitteeRunStatus[] = [
  "PENDING",
  "RUNNING",
  "COMPLETED",
  "PARTIAL",
  "FAILED",
];
const COMMITTEE_STATUSES: CommitteeStatus[] = ["ACTIVE", "SUPERSEDED"];

function runTone(status: CommitteeRunStatus): StatusTone {
  if (status === "COMPLETED") return "ok";
  if (status === "FAILED") return "error";
  if (status === "PENDING" || status === "RUNNING" || status === "PARTIAL") {
    return "pending";
  }
  return "neutral";
}

function committeeTone(status: CommitteeStatus): StatusTone {
  return status === "ACTIVE" ? "ok" : "neutral";
}

function triggerKey(trigger: string): TranslationKey {
  return `tfe.committees.runTrigger.${trigger}` as TranslationKey;
}

function scopeKey(scope: string): TranslationKey {
  return `tfe.committees.runScope.${scope}` as TranslationKey;
}

export function CommitteesPage() {
  const { t, locale } = useI18n();
  const { session } = useAuth();
  const user = session!.user;
  const queryClient = useQueryClient();
  const canRun = isClerk(user) || isSuperuser(user);
  const isCoordinator = user.roles.includes("DEGREE_COORDINATOR");
  const [callId, setCallId] = useState("");
  const [runStatusFilter, setRunStatusFilter] = useState<CommitteeRunStatus | "">("");
  const [committeeStatusFilter, setCommitteeStatusFilter] =
    useState<CommitteeStatus | "">("");
  const [runOffset, setRunOffset] = useState(0);
  const [committeeOffset, setCommitteeOffset] = useState(0);
  const [selectedRunId, setSelectedRunId] = useState<string | null>(null);
  const [selectedCommittee, setSelectedCommittee] =
    useState<CommitteeSummary | null>(null);
  const [confirmRun, setConfirmRun] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);

  const callsQuery = useQuery({
    queryKey: ["committees", "calls"],
    queryFn: () => listCommitteeCallsWithConsole(queryClient),
  });
  const calls = useMemo(
    () => callsQuery.data?.items ?? [],
    [callsQuery.data],
  );

  useEffect(() => {
    if (!callId && calls.length > 0) {
      setCallId(calls[0].id);
    }
  }, [callId, calls]);

  const runsQuery = useQuery({
    queryKey: ["committees", "runs", callId, runStatusFilter, runOffset],
    queryFn: () =>
      listCommitteeRuns(callId, runStatusFilter || undefined, {
        limit: 25,
        offset: runOffset,
      }),
    enabled: Boolean(callId),
  });
  const committeesQuery = useQuery({
    queryKey: [
      "committees",
      "list",
      callId,
      committeeStatusFilter,
      committeeOffset,
    ],
    queryFn: () =>
      listCallCommittees(callId, committeeStatusFilter || undefined, {
        limit: 50,
        offset: committeeOffset,
      }),
    enabled: Boolean(callId),
  });
  const runDetailQuery = useQuery({
    queryKey: ["committees", "run", selectedRunId],
    queryFn: () => getCommitteeRun(selectedRunId!),
    enabled: Boolean(selectedRunId),
  });
  const committeeDetailQuery = useQuery({
    queryKey: ["committees", "committee", selectedCommittee?.id],
    queryFn: () => getCommittee(selectedCommittee!.id),
    enabled: Boolean(selectedCommittee),
  });

  const runs = runsQuery.data?.items ?? [];
  const committees = committeesQuery.data?.items ?? [];
  const runDetail = runDetailQuery.data;
  const committeeDetail = committeeDetailQuery.data;

  const runMutation = useMutation({
    mutationFn: () => createCommitteeRun(callId),
    onSuccess: (run) => {
      setConfirmRun(false);
      setError(null);
      setNotice(t("tfe.committees.runStarted"));
      setSelectedRunId(run.id);
      void queryClient.invalidateQueries({ queryKey: ["committees"] });
    },
    onError: (mutationError: Error) => {
      setConfirmRun(false);
      setError(mutationError);
    },
  });

  function closeRun() {
    setSelectedRunId(null);
  }

  function closeCommittee() {
    setSelectedCommittee(null);
  }

  return (
    <div className="page-stack">
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.committees.kicker")}</p>
            <h2>{t("tfe.committees.title")}</h2>
            <p className="panel-note-copy">{t("tfe.committees.lede")}</p>
          </div>
          <div className="panel-heading-actions">
            {canRun ? (
              <Link className="button button-secondary" to="/scheduling">
                {t("tfe.committees.scheduling")}
              </Link>
            ) : null}
            {canRun ? (
              <button
                className="button"
                type="button"
                onClick={() => setConfirmRun(true)}
                disabled={!callId || runMutation.isPending}
              >
                {t("tfe.committees.runAssignment")}
              </button>
            ) : null}
          </div>
        </div>

        {callsQuery.isError ? (
          <ProblemAlert
            error={callsQuery.error as Error}
            message={t("tfe.committees.callsLoadFailed")}
          />
        ) : callsQuery.isPending ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : calls.length === 0 ? (
          <p className="panel-note-copy">{t("tfe.committees.noCalls")}</p>
        ) : (
          <div className="filter-row">
            <label>
              {t("tfe.committees.call")}
              <select
                value={callId}
                onChange={(event) => {
                  setCallId(event.target.value);
                  setRunOffset(0);
                  setCommitteeOffset(0);
                  setSelectedRunId(null);
                  setSelectedCommittee(null);
                  setNotice(null);
                  setError(null);
                }}
              >
                {calls.map((call: CommitteeCall) => (
                  <option key={call.id} value={call.id}>
                    {call.code} — {call.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
        )}

        {!canRun ? (
          <p className="panel-note-copy">{t("tfe.committees.readOnlyNote")}</p>
        ) : null}
        <ActionFeedback error={error} notice={notice} />
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.committees.kicker")}</p>
            <TitleWithCount count={runsQuery.data?.total}>
              <h2>{t("tfe.committees.runsTitle")}</h2>
            </TitleWithCount>
            <p className="panel-note-copy">{t("tfe.committees.runsLede")}</p>
          </div>
        </div>
        <div className="filter-row filter-row-single">
          <label>
            {t("tfe.committees.runStatusFilter")}
            <select
              value={runStatusFilter}
              onChange={(event) => {
                setRunStatusFilter(event.target.value as CommitteeRunStatus | "");
                setRunOffset(0);
              }}
            >
              <option value="">{t("common.allStatuses")}</option>
              {RUN_STATUSES.map((status) => (
                <option key={status} value={status}>
                  {t(statusKey(status))}
                </option>
              ))}
            </select>
          </label>
        </div>
        {runsQuery.isError ? (
          <ProblemAlert
            error={runsQuery.error as Error}
            message={t("tfe.committees.runsLoadFailed")}
          />
        ) : runsQuery.isPending ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : runs.length === 0 ? (
          <p className="panel-note-copy">{t("tfe.committees.noRuns")}</p>
        ) : (
          <ResourceTable
            responsive
            headers={[
              t("common.status"),
              t("tfe.committees.scope"),
              t("tfe.committees.targetCount"),
              t("tfe.committees.assignedCount"),
              t("tfe.committees.diagnosticCount"),
              t("tfe.committees.completedAt"),
              t("common.actions"),
            ]}
          >
            {runs.map((run: CommitteeRunSummary) => (
              <tr key={run.id}>
                <td data-label={t("common.status")}>
                  <StatusBadge
                    status={run.status}
                    label={t(statusKey(run.status))}
                    tone={runTone(run.status)}
                  />
                </td>
                <td data-label={t("tfe.committees.scope")}>
                  <strong>{t(scopeKey(run.scope))}</strong>
                  <span className="cell-subtitle">
                    {t(triggerKey(run.trigger))}
                  </span>
                </td>
                <td data-label={t("tfe.committees.targetCount")}>
                  {run.target_count}
                </td>
                <td data-label={t("tfe.committees.assignedCount")}>
                  <strong>{run.assigned_count}</strong>
                  <span className="cell-subtitle">
                    {t("tfe.committees.reusedCount")}: {run.reused_count}
                  </span>
                </td>
                <td data-label={t("tfe.committees.diagnosticCount")}>
                  {run.diagnostic_count > 0 ? (
                    <CountChip count={run.diagnostic_count} />
                  ) : (
                    "—"
                  )}
                </td>
                <td data-label={t("tfe.committees.completedAt")}>
                  {run.completed_at
                    ? formatSchoolDateTime(run.completed_at, locale)
                    : formatSchoolDateTime(run.created_at, locale)}
                </td>
                <td className="row-actions-cell">
                  <div className="row-actions">
                    <button
                      className="button button-small button-secondary"
                      type="button"
                      onClick={() => setSelectedRunId(run.id)}
                    >
                      {t("tfe.committees.reviewRun")}
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </ResourceTable>
        )}
        {runsQuery.data && runsQuery.data.total > 0 ? (
          <Pagination
            total={runsQuery.data.total}
            limit={25}
            offset={runOffset}
            onChange={setRunOffset}
          />
        ) : null}
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("tfe.committees.kicker")}</p>
            <TitleWithCount count={committeesQuery.data?.total}>
              <h2>{t("tfe.committees.committeesTitle")}</h2>
            </TitleWithCount>
            <p className="panel-note-copy">
              {t("tfe.committees.committeesLede")}
            </p>
          </div>
        </div>
        <div className="filter-row filter-row-single">
          <label>
            {t("tfe.committees.committeeStatusFilter")}
            <select
              value={committeeStatusFilter}
              onChange={(event) => {
                setCommitteeStatusFilter(
                  event.target.value as CommitteeStatus | "",
                );
                setCommitteeOffset(0);
              }}
            >
              <option value="">{t("common.allStatuses")}</option>
              {COMMITTEE_STATUSES.map((status) => (
                <option key={status} value={status}>
                  {t(statusKey(status))}
                </option>
              ))}
            </select>
          </label>
        </div>
        {committeesQuery.isError ? (
          <ProblemAlert
            error={committeesQuery.error as Error}
            message={t("tfe.committees.committeesLoadFailed")}
          />
        ) : committeesQuery.isPending ? (
          <p className="loading-line" role="status">
            {t("common.loading")}
          </p>
        ) : committees.length === 0 ? (
          <p className="panel-note-copy">{t("tfe.committees.noCommittees")}</p>
        ) : (
          <ResourceTable
            responsive
            headers={[
              t("tfe.committees.committeeColumn"),
              t("common.status"),
              t("tfe.committees.members"),
              t("common.actions"),
            ]}
          >
            {committees.map((committee: CommitteeSummary) => (
              <tr key={committee.id}>
                <td data-label={t("tfe.committees.committeeColumn")}>
                  <strong>{committee.thesis_title}</strong>
                  <span className="cell-subtitle">{committee.student_name}</span>
                </td>
                <td data-label={t("common.status")}>
                  <StatusBadge
                    status={committee.status}
                    label={t(statusKey(committee.status))}
                    tone={committeeTone(committee.status)}
                  />
                </td>
                <td data-label={t("tfe.committees.members")}>
                  <strong>
                    {t("tfe.committees.memberCount", {
                      count: committee.member_count,
                    })}
                  </strong>
                  {committee.members.map((member) => (
                    <span className="cell-subtitle" key={member.id}>
                      {member.display_name} ·{" "}
                      {t(`p27.committeeRole.${member.role}`)}
                    </span>
                  ))}
                </td>
                <td className="row-actions-cell">
                  <RowActions
                    label={t("common.actions")}
                    actions={[
                      {
                        key: "review",
                        node: (
                          <button
                            className="button button-small button-secondary"
                            type="button"
                            onClick={() => setSelectedCommittee(committee)}
                          >
                            {t("tfe.committees.reviewCommittee")}
                          </button>
                        ),
                      },
                    ]}
                    trailing={
                      <ThesisLinkIcon
                        thesisId={committee.thesis_id}
                        thesisTitle={committee.thesis_title}
                        from="committees"
                      />
                    }
                  />
                </td>
              </tr>
            ))}
          </ResourceTable>
        )}
        {committeesQuery.data && committeesQuery.data.total > 0 ? (
          <Pagination
            total={committeesQuery.data.total}
            limit={50}
            offset={committeeOffset}
            onChange={setCommitteeOffset}
          />
        ) : null}
        {isCoordinator ? (
          <p className="panel-note-copy">
            {t("tfe.committees.committeeScopeNote")}
          </p>
        ) : null}
      </section>

      {selectedRunId ? (
        <Drawer
          titleId="committee-run-title"
          kicker={t("tfe.committees.runDetailKicker")}
          title={
            runDetail
              ? `${t(scopeKey(runDetail.scope))} · ${t(triggerKey(runDetail.trigger))}`
              : t("tfe.committees.runDetailTitle")
          }
          onClose={closeRun}
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={closeRun}
              >
                {t("tfe.committees.close")}
              </button>
            </div>
          }
        >
          {runDetailQuery.isError ? (
            <ProblemAlert
              error={runDetailQuery.error as Error}
              message={t("tfe.committees.runsLoadFailed")}
            />
          ) : runDetailQuery.isPending || !runDetail ? (
            <p className="loading-line" role="status">
              {t("common.loading")}
            </p>
          ) : (
            <>
              <dl className="thesis-facts">
                <div>
                  <dt>{t("common.status")}</dt>
                  <dd>
                    <StatusBadge
                      status={runDetail.status}
                      label={t(statusKey(runDetail.status))}
                      tone={runTone(runDetail.status)}
                    />
                  </dd>
                </div>
                <div>
                  <dt>{t("tfe.committees.targetCount")}</dt>
                  <dd>{runDetail.target_count}</dd>
                </div>
                <div>
                  <dt>{t("tfe.committees.assignedCount")}</dt>
                  <dd>{runDetail.assigned_count}</dd>
                </div>
                <div>
                  <dt>{t("tfe.committees.reusedCount")}</dt>
                  <dd>{runDetail.reused_count}</dd>
                </div>
                <div>
                  <dt>{t("tfe.committees.diagnosticCount")}</dt>
                  <dd>{runDetail.diagnostic_count}</dd>
                </div>
                <div>
                  <dt>{t("tfe.committees.startedAt")}</dt>
                  <dd>
                    {runDetail.started_at
                      ? formatSchoolDateTime(runDetail.started_at, locale)
                      : "—"}
                  </dd>
                </div>
                <div>
                  <dt>{t("tfe.committees.completedAt")}</dt>
                  <dd>
                    {runDetail.completed_at
                      ? formatSchoolDateTime(runDetail.completed_at, locale)
                      : "—"}
                  </dd>
                </div>
                <div>
                  <dt>{t("tfe.committees.policyVersion")}</dt>
                  <dd>{runDetail.policy_version}</dd>
                </div>
              </dl>
              {runDetail.scope_limited ? (
                <p className="panel-note-copy">
                  {t("tfe.committees.scopeLimited")}
                </p>
              ) : null}
              <h3>{t("tfe.committees.diagnosticsTitle")}</h3>
              {runDetail.diagnostics.length === 0 ? (
                <p className="panel-note-copy">
                  {t("tfe.committees.noDiagnostics")}
                </p>
              ) : (
                <ul className="import-row-list">
                  {runDetail.diagnostics.map((diagnostic, index) => (
                    <li
                      className="import-row"
                      key={`${diagnostic.code}-${index}`}
                    >
                      <div className="import-row-head">
                        <strong>{diagnostic.code}</strong>
                      </div>
                      <span className="cell-subtitle">
                        {diagnostic.message}
                      </span>
                      {diagnostic.blocking_rules.length > 0 ? (
                        <span className="cell-subtitle">
                          {diagnostic.blocking_rules.join(" · ")}
                        </span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}
        </Drawer>
      ) : null}

      {selectedCommittee ? (
        <Drawer
          titleId="committee-detail-title"
          kicker={t("tfe.committees.committeeDetailKicker")}
          title={selectedCommittee.thesis_title}
          onClose={closeCommittee}
          wide
          footer={
            <div className="form-actions">
              <button
                className="button button-secondary"
                type="button"
                onClick={closeCommittee}
              >
                {t("tfe.committees.close")}
              </button>
            </div>
          }
        >
          {committeeDetailQuery.isError ? (
            <ProblemAlert
              error={committeeDetailQuery.error as Error}
              message={t("tfe.committees.committeesLoadFailed")}
            />
          ) : committeeDetailQuery.isPending || !committeeDetail ? (
            <p className="loading-line" role="status">
              {t("common.loading")}
            </p>
          ) : (
            <>
              <dl className="thesis-facts">
                <div>
                  <dt>{t("common.status")}</dt>
                  <dd>
                    <StatusBadge
                      status={committeeDetail.status}
                      label={t(statusKey(committeeDetail.status))}
                      tone={committeeTone(committeeDetail.status)}
                    />
                  </dd>
                </div>
                <div>
                  <dt>{t("tfe.committees.members")}</dt>
                  <dd>{selectedCommittee.member_count}</dd>
                </div>
              </dl>
              <h3>{t("tfe.committees.members")}</h3>
              <ul className="import-row-list">
                {committeeDetail.members.map((member) => (
                  <li className="import-row" key={member.id}>
                    <div className="import-row-head">
                      <strong>{member.display_name}</strong>
                      <span className="cell-subtitle">
                        {t(`p27.committeeRole.${member.role}`)}
                      </span>
                    </div>
                    <span className="cell-subtitle">
                      {t("tfe.committees.memberFullTime")}:{" "}
                      {member.full_time_snapshot ? t("tfe.committees.yes") : t("tfe.committees.no")}
                    </span>
                    <span className="cell-subtitle">
                      {t("tfe.committees.memberAreas")}: {member.area_ids.length} ·{" "}
                      {t("tfe.committees.memberDegrees")}:{" "}
                      {member.degree_ids.length} ·{" "}
                      {t("tfe.committees.memberServiceCount")}:{" "}
                      {member.service_count} ·{" "}
                      {t("tfe.committees.memberLoad")}: {member.weighted_load}
                    </span>
                    <details className="diagnostics-disclosure">
                      <summary>{t("tfe.committees.ruleTrace")}</summary>
                      <pre className="committee-rule-trace">
                        {JSON.stringify(member.rule_trace, null, 2)}
                      </pre>
                    </details>
                  </li>
                ))}
              </ul>
            </>
          )}
        </Drawer>
      ) : null}

      {confirmRun ? (
        <ConfirmDialog
          title={t("tfe.committees.runConfirmTitle")}
          description={t("tfe.committees.runConfirmBody")}
          confirmLabel={t("tfe.committees.runAssignment")}
          tone="primary"
          busy={runMutation.isPending}
          onCancel={() => setConfirmRun(false)}
          onConfirm={() => runMutation.mutate()}
        />
      ) : null}
    </div>
  );
}
