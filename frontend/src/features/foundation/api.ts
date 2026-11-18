import { api } from "../../api/client";
import { unwrap } from "../../api/request";

export const FOUNDATION_ENDPOINTS = {
  academicYears: "/api/v1/academic-years",
  terms: "/api/v1/terms",
  degrees: "/api/v1/degrees",
  areas: "/api/v1/knowledge-areas",
  rooms: "/api/v1/rooms",
  defenceCalls: "/api/v1/defence-calls",
} as const;

export type RecordStatus = "ACTIVE" | "DISABLED";

export type ListResponse<T> = {
  items: T[];
  total: number;
  limit: number;
  offset: number;
};

export type ListParams = {
  search?: string;
  status?: RecordStatus | "";
  limit: number;
  offset: number;
};

/**
 * The reference-data pages share one generic CRUD panel, so their endpoint
 * strings are selected at runtime. Keep the cast at this boundary; the OpenAPI
 * client still owns CSRF, response parsing and the problem payload.
 */
function resourcePath(endpoint: string): never {
  return endpoint as never;
}

export async function fetchResourceList<T>(
  endpoint: string,
  params: ListParams,
): Promise<ListResponse<T>> {
  return (await unwrap(
    await api.GET(resourcePath(endpoint) as never, {
      params: {
        query: {
          search: params.search || undefined,
          status: params.status || undefined,
          limit: params.limit,
          offset: params.offset,
        },
      },
    } as never),
  )) as ListResponse<T>;
}

export async function createResource<T>(
  endpoint: string,
  body: Record<string, unknown>,
): Promise<T> {
  return (await unwrap(
    await api.POST(resourcePath(endpoint) as never, {
      body: body as never,
    } as never),
  )) as T;
}

export async function updateResource<T>(
  endpoint: string,
  id: string,
  body: Record<string, unknown>,
): Promise<T> {
  const path = `${endpoint}/${encodeURIComponent(id)}` as never;
  return (await unwrap(
    await api.PATCH(path, {
      body: body as never,
    } as never),
  )) as T;
}
