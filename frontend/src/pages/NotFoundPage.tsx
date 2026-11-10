import { Link } from "react-router-dom";

import { useAuth } from "../auth/session";
import { useI18n } from "../i18n";

export function NotFoundPage() {
  const { t } = useI18n();
  const { session } = useAuth();
  // Inside the authenticated shell the top bar already carries the page h1.
  const TitleTag = session ? "h2" : "h1";
  return (
    <section className="standalone-message">
      <div className="message-card">
        <p className="eyebrow">{t("notFound.eyebrow")}</p>
        <TitleTag>{t("notFound.title")}</TitleTag>
        <p>{t("notFound.detail")}</p>
        <Link className="button" to="/">
          {t("notFound.back")}
        </Link>
      </div>
    </section>
  );
}
