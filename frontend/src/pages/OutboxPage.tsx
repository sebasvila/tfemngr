import { useQuery, useQueryClient } from "@tanstack/react-query";
import { type FormEvent, useState } from "react";

import { api, ApiRequestError, isApiProblem } from "../api/client";
import type { components } from "../api/schema";
import { ProblemAlert } from "../components/ProblemAlert";
import { useI18n } from "../i18n";
import { formatSchoolDateTime } from "../i18n/format";
import type { TranslationKey } from "../i18n/resources";
import { Pagination, ResourceTable } from "./foundation/shared";
import { LocalizedError } from "../errors";

type OutboxEvent = components["schemas"]["OutboxEventRead"];
type OutboxEventList = components["schemas"]["OutboxEventList"];
type OutboxStatus = components["schemas"]["OutboxStatus"];
type EmailLocale = components["schemas"]["EmailLocale"];

const PAGE_SIZE = 25;

const OUTBOX_STATUS_KEYS: Record<OutboxStatus, TranslationKey> = {
  PENDING: "outbox.status.PENDING",
  CLAIMED: "outbox.status.CLAIMED",
  COMPLETED: "outbox.status.COMPLETED",
  DEAD_LETTER: "outbox.status.DEAD_LETTER",
};

function requestError(status: number, error: unknown): ApiRequestError {
  return new ApiRequestError(status, isApiProblem(error) ? error : undefined);
}

function statusTone(status: OutboxStatus): string {
  if (status === "COMPLETED") {
    return "status-badge status-badge-ok";
  }
  if (status === "DEAD_LETTER") {
    return "status-badge status-badge-error";
  }
  return "status-badge status-badge-pending";
}

function formatEventLabel(event: OutboxEvent): string {
  return event.template_key ?? event.event_type;
}

export function OutboxPage() {
  const { t, locale } = useI18n();
  const queryClient = useQueryClient();
  const [statusFilter, setStatusFilter] = useState<OutboxStatus | "">("");
  const [offset, setOffset] = useState(0);
  const [recipient, setRecipient] = useState("");
  const [emailLocale, setEmailLocale] = useState<EmailLocale>("ca");
  const [busy, setBusy] = useState(false);
  const [retryingId, setRetryingId] = useState<string | null>(null);
  const [error, setError] = useState<Error | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const eventsQuery = useQuery({
    queryKey: ["admin", "outbox", statusFilter, offset],
    queryFn: async () => {
      const { data, error: problem, response } = await api.GET("/api/v1/admin/outbox/events", {
        params: {
          query: {
            status: statusFilter || undefined,
            limit: PAGE_SIZE,
            offset,
          },
        },
      });
      if (!data) {
        throw requestError(response.status, problem);
      }
      return data as OutboxEventList;
    },
    refetchInterval: 5_000,
  });

  const list: OutboxEventList = eventsQuery.data ?? {
    items: [],
    total: 0,
    limit: PAGE_SIZE,
    offset,
  };

  async function refresh() {
    await queryClient.invalidateQueries({ queryKey: ["admin", "outbox"] });
  }

  async function queueTestEmail(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      const { data, error: problem, response } = await api.POST(
        "/api/v1/admin/outbox/test-email",
        {
          body: { recipient: recipient.trim(), locale: emailLocale },
        },
      );
      if (!data) {
        throw requestError(response.status, problem);
      }
      setNotice(
        data.deduplicated
          ? t("outbox.deduplicated", { id: data.event.id })
          : t("outbox.queued", { id: data.event.id }),
      );
      setRecipient("");
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("outbox.queueFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function retry(event: OutboxEvent) {
    setRetryingId(event.id);
    setError(null);
    setNotice(null);
    try {
      const { data, error: problem, response } = await api.POST(
        "/api/v1/admin/outbox/events/{event_id}/retry",
        {
          params: { path: { event_id: event.id } },
        },
      );
      if (!data) {
        throw requestError(response.status, problem);
      }
      setNotice(t("outbox.retried", { id: event.id }));
      await refresh();
    } catch (caught) {
      setError(caught instanceof Error ? caught : new LocalizedError(t("outbox.retryFailed")));
    } finally {
      setRetryingId(null);
    }
  }

  return (
    <section className="page-stack">

      {error ? <ProblemAlert error={error} /> : null}
      {notice ? <p className="form-success" role="status">{notice}</p> : null}

      <div className="admin-grid">
        <article className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("outbox.testKicker")}</p>
              <h2>{t("outbox.testTitle")}</h2>
            </div>
          </div>
          <p className="panel-note-copy">{t("outbox.testDescription")}</p>
          <form className="form-stack" onSubmit={(event) => void queueTestEmail(event)}>
            <label>
              <span>{t("outbox.recipient")}</span>
              <input
                type="email"
                required
                value={recipient}
                onChange={(event) => setRecipient(event.target.value)}
                placeholder={t("outbox.recipientPlaceholder")}
              />
            </label>
            <label>
              <span>{t("outbox.emailLanguage")}</span>
              <select
                value={emailLocale}
                onChange={(event) => setEmailLocale(event.target.value as EmailLocale)}
              >
                <option value="ca">{t("language.ca")}</option>
                <option value="en">{t("language.en")}</option>
              </select>
            </label>
            <button className="button" type="submit" disabled={busy}>
              {busy ? t("common.queueing") : t("outbox.queueTest")}
            </button>
          </form>
        </article>

        <article className="panel">
          <div className="panel-heading">
            <div>
              <p className="panel-kicker">{t("outbox.workerKicker")}</p>
              <h2>{t("outbox.eventsTitle")}</h2>
            </div>
            <span className="status-badge status-badge-neutral">
              {t("outbox.total", { count: list.total })}
            </span>
          </div>
          <div className="filter-row">
            <label>
              <span>{t("common.status")}</span>
              <select
                aria-label={t("outbox.statusFilter")}
                value={statusFilter}
                onChange={(event) => {
                  setStatusFilter(event.target.value as OutboxStatus | "");
                  setOffset(0);
                }}
              >
                <option value="">{t("common.allStatuses")}</option>
                {(Object.keys(OUTBOX_STATUS_KEYS) as OutboxStatus[]).map((status) => (
                  <option key={status} value={status}>
                    {t(OUTBOX_STATUS_KEYS[status])}
                  </option>
                ))}
              </select>
            </label>
          </div>

          {eventsQuery.isLoading ? (
            <p className="loading-line">{t("outbox.loading")}</p>
          ) : eventsQuery.isError ? (
            <ProblemAlert error={eventsQuery.error} />
          ) : list.items.length === 0 ? (
            <p className="muted">{t("outbox.empty")}</p>
          ) : (
            <>
              <ResourceTable
                headers={[
                  t("outbox.created"),
                  t("outbox.event"),
                  t("outbox.recipientHeader"),
                  t("outbox.attempts"),
                  t("outbox.status"),
                  t("outbox.reason"),
                ]}
              >
                {list.items.map((event) => (
                  <tr key={event.id}>
                    <td data-label={t("outbox.created")}>
                      {formatSchoolDateTime(event.created_at, locale)}
                    </td>
                    <td data-label={t("outbox.event")}>
                      <strong>{formatEventLabel(event)}</strong>
                      <span className="cell-subtitle break-code">{event.id}</span>
                    </td>
                    <td data-label={t("outbox.recipientHeader")}>{event.recipient ?? "—"}</td>
                    <td data-label={t("outbox.attempts")}>
                      {event.attempts} / {event.max_attempts}
                    </td>
                    <td data-label={t("outbox.status")}>
                      <span className={statusTone(event.status)}>
                        {t(OUTBOX_STATUS_KEYS[event.status])}
                      </span>
                    </td>
                    <td data-label={t("outbox.reason")}>
                      {event.last_error ? (
                        <span className="inline-error break-code">{event.last_error}</span>
                      ) : (
                        <span className="muted">—</span>
                      )}
                      {event.status === "DEAD_LETTER" ? (
                        <button
                          type="button"
                          className="button button-small button-secondary"
                          disabled={retryingId === event.id}
                          onClick={() => void retry(event)}
                        >
                          {retryingId === event.id
                            ? t("common.retrying")
                            : t("common.retry")}
                        </button>
                      ) : null}
                    </td>
                  </tr>
                ))}
              </ResourceTable>
              <Pagination
                total={list.total}
                limit={list.limit}
                offset={offset}
                onChange={setOffset}
              />
            </>
          )}
        </article>
      </div>
    </section>
  );
}
