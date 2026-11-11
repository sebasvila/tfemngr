import { vi } from "vitest";

export function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

export function requestOf(
  input: RequestInfo | URL,
  init?: RequestInit,
): Request {
  return input instanceof Request ? input : new Request(String(input), init);
}

export type MockHandler = (
  request: Request,
) => Response | Promise<Response> | undefined;

export type MockRoute = {
  method?: string;
  path: string | RegExp;
  handler: MockHandler;
};

export type MockFallback = (request: Request) => Response | Promise<Response>;

export function route(
  method: string,
  path: string | RegExp,
  handler: MockHandler,
): MockRoute {
  return { method, path, handler };
}

/** Match a path regardless of the HTTP method. */
export function anyRoute(
  path: string | RegExp,
  handler: MockHandler,
): MockRoute {
  return { path, handler };
}

export function emptyList(items: unknown[] = [], limit = 100) {
  return {
    items,
    total: items.length,
    limit,
    offset: 0,
  };
}

export function installFetchMock(
  routes: MockRoute[],
  fallback?: MockFallback,
) {
  const mock = createFetchMock(routes, fallback);
  vi.stubGlobal("fetch", mock);
  return mock;
}

export function createFetchMock(
  routes: MockRoute[],
  fallback: MockFallback = () => jsonResponse({}, 404),
) {
  return vi.fn(async (input: RequestInfo | URL, init?: RequestInit): Promise<Response> => {
    const request = requestOf(input, init);
    const path = new URL(request.url).pathname;
    for (const candidate of routes) {
      if (candidate.method && candidate.method !== request.method) continue;
      const matches =
        typeof candidate.path === "string"
          ? candidate.path === path
          : candidate.path.test(path);
      if (!matches) continue;
      const response = await candidate.handler(request);
      if (response) return response;
    }
    return fallback(request);
  });
}
