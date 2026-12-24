import { Link } from "react-router-dom";

import { useI18n } from "../i18n";

export function DossierIcon() {
  return (
    <svg
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <path d="M4 6h6l2 2h8v10H4z" />
      <path d="M8 12h8M8 15h5" />
    </svg>
  );
}

export function DossierLinkIcon({
  attemptId,
  thesisTitle,
}: {
  attemptId: string;
  thesisTitle: string;
}) {
  const { t } = useI18n();
  if (!attemptId) return null;
  const label = t("p35.dossier.actionFor", { title: thesisTitle });
  return (
    <Link
      className="row-icon-link"
      to={`/my-defence/dossier/${attemptId}`}
      aria-label={label}
      title={label}
    >
      <DossierIcon />
    </Link>
  );
}
