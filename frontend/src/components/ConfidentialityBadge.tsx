import { useI18n } from "../i18n";
import { formatSchoolDateTime } from "../i18n/format";
import { StatusBadge } from "./StatusBadge";

export function ConfidentialityBadge({
  status,
  embargoUntil,
}: {
  status: string | null;
  embargoUntil?: string | null;
}) {
  const { t, locale } = useI18n();
  if (!status) {
    return <span className="muted">{t("tfe.topic.noConfidentiality")}</span>;
  }
  if (status === "APPROVED") {
    return (
      <>
        <span className="status-badge status-badge-ok">
          {t("tfe.confidentiality.confidential")}
        </span>
        {embargoUntil ? (
          <span className="cell-subtitle">
            {t("tfe.confidentiality.embargoUntil", {
              date: formatSchoolDateTime(embargoUntil, locale),
            })}
          </span>
        ) : null}
      </>
    );
  }
  return <StatusBadge status={status} />;
}
