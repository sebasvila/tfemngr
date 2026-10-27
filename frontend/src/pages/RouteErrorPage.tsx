import { isRouteErrorResponse, Link, useRouteError } from "react-router-dom";

import { useI18n } from "../i18n";

export function RouteErrorPage() {
  const { t } = useI18n();
  const error = useRouteError();
  const status = isRouteErrorResponse(error) ? error.status : 500;
  const title =
    isRouteErrorResponse(error) && error.status === 404
      ? t("notFound.title")
      : isRouteErrorResponse(error) && error.status === 403
        ? t("forbidden.title")
        : t("routeError.titleFallback");
  const detail = t("routeError.detailFallback");

  return (
    <section className="standalone-message" role="alert">
      <div className="message-card">
        <p className="eyebrow">{t("routeError.eyebrow", { status })}</p>
        <h1>{title}</h1>
        <p>{detail}</p>
        <div className="link-row">
          <Link className="button" to="/">
            {t("routeError.home")}
          </Link>
          <button type="button" className="button button-secondary" onClick={() => window.location.reload()}>
            {t("routeError.reload")}
          </button>
        </div>
      </div>
    </section>
  );
}
