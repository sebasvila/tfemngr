import { jsonResponse, route, type MockRoute } from "./http";

export const unauthorizedProblem = {
  type: "urn:tfemngr:problem:not-authenticated",
  title: "Unauthorized",
  status: 401,
  detail: "Sign in to continue.",
  instance: "/api/v1/auth/session",
  code: "NOT_AUTHENTICATED",
  trace_id: "trace-auth-1",
  errors: [],
};

export function sessionRoute(session: unknown | null): MockRoute {
  return route("GET", "/api/v1/auth/session", () =>
    session
      ? jsonResponse(session)
      : jsonResponse(unauthorizedProblem, 401),
  );
}

export function listRoute(
  path: string,
  items: unknown[] = [],
  limit = 100,
): MockRoute {
  return route("GET", path, () =>
    jsonResponse({
      items,
      total: items.length,
      limit,
      offset: 0,
    }),
  );
}

export function appRoutes(
  session: unknown | null,
  routes: MockRoute[] = [],
): MockRoute[] {
  return [sessionRoute(session), ...routes];
}
