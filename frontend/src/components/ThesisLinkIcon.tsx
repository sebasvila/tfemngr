import { Link } from "react-router-dom";

import { useI18n } from "../i18n";
import { Icon } from "./Icon";

type ThesisLinkIconProps = {
  thesisId: string;
  thesisTitle: string;
  from?: string;
};

export function ThesisLinkIcon({
  thesisId,
  thesisTitle,
  from,
}: ThesisLinkIconProps) {
  const { t } = useI18n();
  if (!thesisId) return null;
  return (
    <Link
      className="icon-action"
      to={`/theses/${thesisId}${from ? `?from=${from}` : ""}`}
      aria-label={t("p27.committees.openThesisFor", { thesis: thesisTitle })}
      title={t("p27.committees.openThesis")}
    >
      <Icon name="thesis" />
    </Link>
  );
}
