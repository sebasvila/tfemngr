import { Link } from "react-router-dom";

import { useI18n } from "../i18n";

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
      className="row-icon-link"
      to={`/theses/${thesisId}${from ? `?from=${from}` : ""}`}
      aria-label={t("p27.committees.openThesisFor", { thesis: thesisTitle })}
      title={t("p27.committees.openThesis")}
    >
      <svg
        viewBox="0 0 24 24"
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M6 3h8l4 4v14H6z" />
        <path d="M14 3v4h4" />
        <path d="M9 13h6M9 17h4" />
      </svg>
    </Link>
  );
}
