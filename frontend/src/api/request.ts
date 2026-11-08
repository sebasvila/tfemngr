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
