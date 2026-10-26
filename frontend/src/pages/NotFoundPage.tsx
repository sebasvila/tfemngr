import { Link } from "react-router-dom";

import { useI18n } from "../i18n";

export function NotFoundPage() {
  const { t } = useI18n();
  return (
    <section className="standalone-message">
      <div className="message-card">
        <p className="eyebrow">{t("notFound.eyebrow")}</p>
        <h1>{t("notFound.title")}</h1>
        <p>{t("notFound.detail")}</p>
        <Link className="button" to="/">
          {t("notFound.back")}
        </Link>
      </div>
    </section>
  );
}
