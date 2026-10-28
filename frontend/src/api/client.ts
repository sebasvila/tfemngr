import createClient from "openapi-fetch";

import type { paths } from "./schema";

/**
 * Typed API client generated from the backend OpenAPI contract.
 *
 * `schema.d.ts` is generated with `npm run api:generate`; do not edit it by
 * hand. The runtime client is small enough to keep next to the contract.
 */
export const CSRF_COOKIE_NAME = "tfemngr_csrf";

export function readCookie(name: string): string | null {
  if (typeof document === "undefined") {
    return null;
  }
  const prefix = `${encodeURIComponent(name)}=`;
  for (const part of document.cookie.split(";")) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return null;
}

export const api = createClient<paths>({
  baseUrl: typeof window === "undefined" ? "" : window.location.origin,
  fetch: (request) => globalThis.fetch(request),
  headers: {
    Accept: "application/json",
  },
});

api.use({
  onRequest({ request }) {
    const method = request.method.toUpperCase();
    if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
      const csrfToken = readCookie(CSRF_COOKIE_NAME);
      if (csrfToken) {
        request.headers.set("X-CSRF-Token", csrfToken);
      }
    }
    return request;
  },
});

export type ApiProblem = {
  type: string;
  title: string;
  status: number;
  detail: string;
  instance: string;
  code: string;
  trace_id: string;
  errors: Array<{ field: string; message: string }>;
};

export class ApiRequestError extends Error {
  readonly status: number;
  readonly problem?: ApiProblem;

  constructor(status: number, problem?: ApiProblem) {
    super(problem?.detail ?? `Request failed with status ${status}`);
    this.name = "ApiRequestError";
    this.status = status;
    this.problem = problem;
  }
}

export function isStaleVersionError(error: unknown): boolean {
  return error instanceof ApiRequestError && error.problem?.code === "STALE_VERSION";
}

export function isApiProblem(value: unknown): value is ApiProblem {
  if (!value || typeof value !== "object") {
    return false;
  }
  const candidate = value as Partial<ApiProblem>;
  return (
    typeof candidate.code === "string" &&
    typeof candidate.detail === "string" &&
    typeof candidate.trace_id === "string"
  );
}
