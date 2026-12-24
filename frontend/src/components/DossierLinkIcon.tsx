import { Link } from "react-router-dom";

import { useI18n } from "../i18n";
import { Icon } from "./Icon";

export function DossierLinkIcon({
  attemptId,
  thesisTitle,
  from,
}: {
  attemptId: string;
  thesisTitle: string;
  from?: string;
}) {
  const { t } = useI18n();
  if (!attemptId) return null;
  return (
    <Link
      className="icon-action"
      to={`/my-defence/dossier/${attemptId}${from ? `?from=${from}` : ""}`}
      aria-label={t("p35.dossier.actionFor", { title: thesisTitle })}
      title={t("p35.dossier.action")}
    >
      <Icon name="dossier" />
    </Link>
  );
}
