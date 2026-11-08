import { useQuery } from "@tanstack/react-query";
import { Navigate } from "react-router-dom";

import { api } from "../../api/client";
import type { components } from "../../api/schema";
import { useI18n } from "../../i18n";

type Thesis = components["schemas"]["ThesisRead"];

export function MyThesisPage() {
  const { t } = useI18n();
  const myThesisQuery = useQuery({
    queryKey: ["tfe", "my-thesis"],
    queryFn: async () => {
      const result = await api.GET("/api/v1/my-thesis");
      if (result.response.status !== 200) {
        return null;
      }
      return (result.data ?? null) as Thesis | null;
    },
  });

  if (myThesisQuery.isPending) {
    return <p className="loading-line">{t("common.loading")}</p>;
  }
  const thesis = myThesisQuery.data;
  if (!thesis) {
    return <Navigate to="/topics" replace />;
  }
  return <Navigate to={`/theses/${thesis.id}`} replace />;
}
