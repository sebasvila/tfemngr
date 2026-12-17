import type { ReactNode } from "react";

import { useI18n } from "../../i18n";

export function Pagination({
  total,
  limit,
  offset,
  onChange,
}: {
  total: number;
  limit: number;
  offset: number;
  onChange: (offset: number) => void;
}) {
  const { t } = useI18n();
  return (
    <div className="pagination">
      <button
        type="button"
        className="button button-secondary"
        disabled={offset === 0}
        onClick={() => onChange(Math.max(0, offset - limit))}
      >
        {t("common.previous")}
      </button>
      <span>
        {t("common.pageRange", {
          from: total === 0 ? 0 : offset + 1,
          to: Math.min(offset + limit, total),
          total,
        })}
      </span>
      <button
        type="button"
        className="button button-secondary"
        disabled={offset + limit >= total}
        onClick={() => onChange(offset + limit)}
      >
        {t("common.next")}
      </button>
    </div>
  );
}

export function LoadMore({
  total,
  loaded,
  busy = false,
  onLoadMore,
}: {
  total: number;
  loaded: number;
  busy?: boolean;
  onLoadMore: () => void;
}) {
  const { t } = useI18n();
  if (total <= 0) return null;
  const hasMore = loaded < total;
  return (
    <div className="pagination load-more-controls">
      <span>
        {t("common.showingCount", {
          shown: Math.min(loaded, total),
          total,
        })}
      </span>
      {hasMore ? (
        <button
          type="button"
          className="button button-secondary"
          disabled={busy}
          onClick={onLoadMore}
        >
          {busy ? t("common.loadingMore") : t("common.loadMore")}
        </button>
      ) : null}
    </div>
  );
}

export function ResourceTable({
  headers,
  children,
  responsive = false,
}: {
  headers: string[];
  children: ReactNode;
  /** Switches to record cards earlier, for the dense TFE lists. */
  responsive?: boolean;
}) {
  return (
    <div className={`table-wrap${responsive ? " table-wrap-responsive" : ""}`}>
      <table className="data-table">
        <thead>
          <tr>
            {headers.map((header) => (
              <th scope="col" key={header}>
                {header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}
