import { useQuery } from "@tanstack/react-query";
import { Navigate } from "react-router-dom";

import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";
import { useI18n } from "../../i18n";

type Thesis = components["schemas"]["ThesisRead"];
type TopicRequest = components["schemas"]["TopicRequestRead"];

/**
 * Resolves `/my-thesis` to the student's workspace.
 *
 * A student may have an agreed thesis (draft), only a pending request, or
 * neither. The acceptance step is part of the workspace, so a draft thesis
 * already has one. Without a thesis, the student belongs to their requests.
 */
export function MyThesisRedirect() {
  const { t } = useI18n();
  const myThesisQuery = useQuery({
    queryKey: ["tfe", "my-thesis"],
    queryFn: async () =>
      (await unwrap(await api.GET("/api/v1/my-thesis"))) as Thesis | null,
  });
  const requestsQuery = useQuery({
    queryKey: ["tfe", "student-requests"],
    enabled: myThesisQuery.isSuccess && !myThesisQuery.data,
    queryFn: async () =>
      unwrap(
        await api.GET("/api/v1/topic-requests", {
          params: { query: { workspace: "STUDENT", limit: 100, offset: 0 } },
        }),
      ),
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
      (request: TopicRequest) =>
        request.status === "PENDING" || request.status === "ACCEPTED",
    ) ?? false;
  return <Navigate to={hasActiveRequest ? "/requests" : "/topics"} replace />;
}
