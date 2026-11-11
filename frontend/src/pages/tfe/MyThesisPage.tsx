import { Navigate } from "react-router-dom";

import { useI18n } from "../../i18n";
import { useMyThesis, useTopicRequests } from "../../features/tfe/queries";

/**
 * Resolves `/my-thesis` to the student's workspace.
 *
 * A student may have an agreed thesis (draft), only a pending request, or
 * neither. The acceptance step is part of the workspace, so a draft thesis
 * already has one. Without a thesis, the student belongs to their requests.
 */
export function MyThesisRedirect() {
  const { t } = useI18n();
  const myThesisQuery = useMyThesis();
  const requestsQuery = useTopicRequests("STUDENT", {
    enabled: myThesisQuery.isSuccess && !myThesisQuery.data,
  });

  if (myThesisQuery.isPending) {
    return <p className="loading-line">{t("common.loading")}</p>;
  }
  const thesis = myThesisQuery.data;
  if (thesis) {
    return <Navigate to={`/theses/${thesis.id}/workspace`} replace />;
  }
  if (requestsQuery.isPending) {
    return <p className="loading-line">{t("common.loading")}</p>;
  }
  const hasActiveRequest =
    requestsQuery.data?.items.some(
      (request) => request.status === "PENDING" || request.status === "ACCEPTED",
    ) ?? false;
  return <Navigate to={hasActiveRequest ? "/requests" : "/topics"} replace />;
}
