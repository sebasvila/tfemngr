import { ApiRequestError, isApiProblem } from "./client";

type ApiResult<T> = {
  data?: T;
  error?: unknown;
  response: Response;
};

export async function unwrap<T>(result: ApiResult<T>): Promise<T> {
  if (result.data !== undefined) {
    return result.data;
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
