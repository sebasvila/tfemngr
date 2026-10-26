import { ApiRequestError, isApiProblem, readCookie } from "../../api/client";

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

function apiUrl(path: string): string {
  if (typeof window === "undefined") {
    return path;
  }
  return new URL(path, window.location.origin).toString();
}

function csrfHeaders(): HeadersInit {
  const token = readCookie("tfemngr_csrf");
  return token ? { "X-CSRF-Token": token } : {};
}

async function parseResponse<T>(response: Response): Promise<T> {
  if (response.ok) {
    return (await response.json()) as T;
  }
  let problem: unknown;
  try {
    problem = await response.json();
  } catch {
    problem = undefined;
  }
  throw new ApiRequestError(response.status, isApiProblem(problem) ? problem : undefined);
}

export async function fetchResourceList<T>(
  endpoint: string,
  params: ListParams,
): Promise<ListResponse<T>> {
  const search = new URLSearchParams({
    limit: String(params.limit),
    offset: String(params.offset),
  });
  if (params.search) {
    search.set("search", params.search);
  }
  if (params.status) {
    search.set("status", params.status);
  }
  const response = await fetch(apiUrl(`${endpoint}?${search.toString()}`), {
    credentials: "same-origin",
    headers: { Accept: "application/json" },
  });
  return parseResponse<ListResponse<T>>(response);
}

export async function createResource<T>(
  endpoint: string,
  body: Record<string, unknown>,
): Promise<T> {
  const response = await fetch(apiUrl(endpoint), {
    method: "POST",
    credentials: "same-origin",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...csrfHeaders(),
    },
    body: JSON.stringify(body),
  });
  return parseResponse<T>(response);
}

export async function updateResource<T>(
  endpoint: string,
  id: string,
  body: Record<string, unknown>,
): Promise<T> {
  const response = await fetch(apiUrl(`${endpoint}/${encodeURIComponent(id)}`), {
    method: "PATCH",
    credentials: "same-origin",
    headers: {
      Accept: "application/json",
      "Content-Type": "application/json",
      ...csrfHeaders(),
    },
    body: JSON.stringify(body),
  });
  return parseResponse<T>(response);
}
