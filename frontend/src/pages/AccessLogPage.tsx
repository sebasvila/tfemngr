import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link, useParams, useSearchParams } from "react-router-dom";

import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { formatSchoolDateTime } from "../i18n/format";
import {
  listAccessLog,
  type SubmissionAccessKind,
  type SubmissionAccessRoleScope,
} from "../features/dossier/api";
import {
  overviewHref,
  overviewOriginFromSearch,
  withOverviewOrigin,
} from "../features/tfe/overviewContext";
import { Pagination, ResourceTable } from "./foundation/shared";

const ACCESS_KINDS: readonly SubmissionAccessKind[] = [
  "FILE_DOWNLOAD",
  "REVIEW_VIEW",
  "EXCEPTIONAL_REVIEW_VIEW",
  "DOSSIER_VIEW",
  "DOSSIER_FILE_DOWNLOAD",
];

const ROLE_SCOPES: readonly SubmissionAccessRoleScope[] = [
  "student_owner",
  "current_approver",
  "co_advisor",
  "current_committee",
  "vicdean_exceptional",
  "vicdean_oversight",
  "degree_coordinator_oversight",
];

export function AccessLogPage() {
  const { versionId = "" } = useParams();
  const [searchParams] = useSearchParams();
  const thesisId = searchParams.get("thesisId");
  const overviewOrigin = overviewOriginFromSearch(searchParams);
  const backHref = thesisId
    ? overviewOrigin
      ? withOverviewOrigin(`/theses/${thesisId}`, overviewOrigin)
      : `/theses/${thesisId}?from=overview`
    : overviewOrigin
      ? overviewHref(overviewOrigin)
      : "/overview";
  const { t, locale } = useI18n();
  const [accessKind, setAccessKind] = useState<SubmissionAccessKind | "">("");
  const [roleScope, setRoleScope] = useState<SubmissionAccessRoleScope | "">("");
  const [offset, setOffset] = useState(0);
  const limit = 25;
  const query = useQuery({
    queryKey: ["access-log", versionId, accessKind, roleScope, limit, offset],
    queryFn: () =>
      listAccessLog(versionId, {
        accessKind,
        roleScope,
        limit,
        offset,
      }),
    enabled: Boolean(versionId),
    placeholderData: (previous) => previous,
  });
  const data = query.data;
  const items = data?.items ?? [];

  return (
    <div className="page-stack access-log-page">
      <div className="link-row">
        <Link
          className="button button-small button-secondary"
          to={backHref}
        >
          {thesisId
            ? t("p35.accessLog.backToThesis")
            : t("tfe.thesis.backOverview")}
        </Link>
      </div>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <p className="panel-kicker">{t("p35.accessLog.kicker")}</p>
            <h2>{t("p35.accessLog.title")}</h2>
            <p className="panel-note-copy">{t("p35.accessLog.description")}</p>
          </div>
        </div>
        <div className="filter-row">
          <label>
            <span>{t("p35.accessLog.filterKind")}</span>
            <select
              value={accessKind}
              onChange={(event) => {
                setAccessKind(event.target.value as SubmissionAccessKind | "");
                setOffset(0);
              }}
            >
              <option value="">{t("p35.accessLog.allKinds")}</option>
              {ACCESS_KINDS.map((kind) => (
                <option key={kind} value={kind}>
                  {t(`p35.accessLog.kind.${kind}`)}
                </option>
              ))}
            </select>
          </label>
          <label>
            <span>{t("p35.accessLog.filterScope")}</span>
            <select
              value={roleScope}
              onChange={(event) => {
                setRoleScope(event.target.value as SubmissionAccessRoleScope | "");
                setOffset(0);
              }}
            >
              <option value="">{t("p35.accessLog.allScopes")}</option>
              {ROLE_SCOPES.map((scope) => (
                <option key={scope} value={scope}>
                  {t(`p35.accessLog.scope.${scope}`)}
                </option>
              ))}
            </select>
          </label>
        </div>
        {query.isError ? (
          <ProblemAlert
            error={query.error as Error}
            message={t("p35.accessLog.loadFailed")}
          />
        ) : null}
        {query.isPending ? (
          <p className="loading-line" role="status">{t("common.loading")}</p>
        ) : null}
        {data && items.length === 0 ? (
          <p className="empty-state">{t("p35.accessLog.empty")}</p>
        ) : null}
        {items.length > 0 ? (
          <ResourceTable
            responsive
            headers={[
              t("p35.accessLog.occurredAt"),
              t("p35.accessLog.actor"),
              t("p35.accessLog.kind"),
              t("p35.accessLog.scope"),
              t("p35.accessLog.versionStatus"),
              t("p35.accessLog.file"),
              t("p35.accessLog.grant"),
              t("p35.accessLog.request"),
              t("p35.accessLog.ipAddress"),
            ]}
          >
            {items.map((item) => (
              <tr key={item.id}>
                <td data-label={t("p35.accessLog.occurredAt")}>
                  {formatSchoolDateTime(item.occurred_at, locale)}
                </td>
                <td data-label={t("p35.accessLog.actor")}>
                  {item.actor_display_name ?? t("p35.accessLog.actorMissing")}
                </td>
                <td data-label={t("p35.accessLog.kind")}>
                  {t(`p35.accessLog.kind.${item.access_kind}`)}
                </td>
                <td data-label={t("p35.accessLog.scope")}>
                  {t(`p35.accessLog.scope.${item.role_scope}`)}
                </td>
                <td data-label={t("p35.accessLog.versionStatus")}>
                  {t(`p35.submission.versionStatus.${item.version_status}`)}
                </td>
                <td data-label={t("p35.accessLog.file")}>
                  {item.file_kind
                    ? `${t(`p35.common.kind.${item.file_kind}`)} · `
                    : ""}
                  {item.display_filename ?? item.original_filename ?? "—"}
                </td>
                <td data-label={t("p35.accessLog.grant")}>{item.access_grant_id ?? "—"}</td>
                <td data-label={t("p35.accessLog.request")}>{item.request_id ?? "—"}</td>
                <td data-label={t("p35.accessLog.ipAddress")}>{item.ip_address ?? "—"}</td>
              </tr>
            ))}
          </ResourceTable>
        ) : null}
        {data ? (
          <Pagination
            total={data.total}
            limit={data.limit}
            offset={data.offset}
            onChange={setOffset}
          />
        ) : null}
      </section>
    </div>
  );
}
