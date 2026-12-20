import { api } from "../../api/client";
import { unwrap } from "../../api/request";
import type { components } from "../../api/schema";

export type EvaluationSchemeRead = components["schemas"]["EvaluationSchemeRead"];
export type EvaluationSchemeList = components["schemas"]["EvaluationSchemeList"];
export type EvaluationSchemeSummaryRead =
  components["schemas"]["EvaluationSchemeSummaryRead"];
export type EvaluationSchemeCreate =
  components["schemas"]["EvaluationSchemeCreate"];
export type EvaluationSchemeUpdate =
  components["schemas"]["EvaluationSchemeUpdate"];
export type EvaluationSchemeActivate =
  components["schemas"]["EvaluationSchemeActivate"];
export type DegreeLevel = components["schemas"]["DegreeLevel"];
export type EvaluationSchemeStatus = components["schemas"]["EvaluationSchemeStatus"];

export async function listEvaluationSchemes({
  level,
  status,
  limit = 100,
  offset = 0,
}: {
  level?: DegreeLevel;
  status?: EvaluationSchemeStatus;
  limit?: number;
  offset?: number;
} = {}) {
  return unwrap(
    await api.GET("/api/v1/evaluation-schemes", {
      params: {
        query: {
          level,
          status,
          limit,
          offset,
        },
      },
    }),
  );
}

export async function getEvaluationScheme(schemeId: string) {
  return unwrap(
    await api.GET("/api/v1/evaluation-schemes/{scheme_id}", {
      params: { path: { scheme_id: schemeId } },
    }),
  );
}

export async function createEvaluationScheme(body: EvaluationSchemeCreate) {
  return unwrap(
    await api.POST("/api/v1/admin/evaluation-schemes", {
      body,
    }),
  );
}

export async function updateEvaluationScheme(
  schemeId: string,
  body: EvaluationSchemeUpdate,
) {
  return unwrap(
    await api.PATCH("/api/v1/admin/evaluation-schemes/{scheme_id}", {
      params: { path: { scheme_id: schemeId } },
      body,
    }),
  );
}

export async function activateEvaluationScheme(
  schemeId: string,
  body: EvaluationSchemeActivate,
) {
  return unwrap(
    await api.POST("/api/v1/admin/evaluation-schemes/{scheme_id}/activate", {
      params: { path: { scheme_id: schemeId } },
      body,
    }),
  );
}
