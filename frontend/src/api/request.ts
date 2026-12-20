import { ApiRequestError, isApiProblem } from "./client";

type ApiResult<T> = {
  data?: T;
  error?: unknown;
  response: Response;
};

export async function unwrap<T>(result: ApiResult<T>): Promise<T> {
  if (result.response.ok) {
    return result.data as T;
  }
  throw new ApiRequestError(
    result.response.status,
    isApiProblem(result.error) ? result.error : undefined,
  );
}

export async function unwrapVoid(result: ApiResult<unknown>): Promise<void> {
  if (result.response.ok) {
    return;
  }
  throw new ApiRequestError(
    result.response.status,
    isApiProblem(result.error) ? result.error : undefined,
  );
}

function attachmentFilename(header: string | null, fallback: string): string {
  if (!header) return fallback;
  const extended = /filename\*=UTF-8''([^;]+)/i.exec(header);
  if (extended) {
    try {
      return decodeURIComponent(extended[1]);
    } catch {
      // Fall through to the plain filename parameter.
    }
  }
  const plain = /filename="?([^";]+)"?/i.exec(header);
  return plain?.[1] ?? fallback;
}

export async function downloadFile(
  path: string,
  fallbackName: string,
): Promise<void> {
  const target =
    typeof window === "undefined"
      ? path
      : new URL(path, window.location.origin).toString();
  const response = await fetch(target, {
    credentials: "same-origin",
    headers: { Accept: "*/*" },
  });
  if (!response.ok) {
    const problem: unknown = await response.json().catch(() => null);
    throw new ApiRequestError(
      response.status,
      isApiProblem(problem) ? problem : undefined,
    );
  }
  const blob = await response.blob();
  const filename = attachmentFilename(
    response.headers.get("Content-Disposition"),
    fallbackName,
  );
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}
