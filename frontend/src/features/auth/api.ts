import { ApiRequestError, api, isApiProblem } from "../../api/client";
import { unwrap, unwrapVoid } from "../../api/request";
import type { SessionState } from "../../auth/session";

export async function getSession(): Promise<SessionState | null> {
  const result = await api.GET("/api/v1/auth/session");
  if (result.response.status === 401) {
    return null;
  }
  return unwrap(result);
}

export async function login(loginId: string, password: string) {
  return unwrap(
    await api.POST("/api/v1/auth/login", {
      body: { login_id: loginId, password },
    }),
  );
}

export async function logout(): Promise<void> {
  const { error, response } = await api.POST("/api/v1/auth/logout");
  if (!response.ok && response.status !== 401) {
    throw new ApiRequestError(
      response.status,
      isApiProblem(error) ? error : undefined,
    );
  }
}

export async function requestPasswordReset(identifier: string): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/auth/password-reset/request", {
      body: { identifier },
    }),
  );
}

export async function activateAccount(
  token: string,
  password: string,
): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/auth/activate", {
      body: { token, password },
    }),
  );
}

export async function resetPassword(
  token: string,
  newPassword: string,
): Promise<void> {
  await unwrapVoid(
    await api.POST("/api/v1/auth/reset-password", {
      body: { token, new_password: newPassword },
    }),
  );
}

export async function changePassword(
  currentPassword: string,
  newPassword: string,
) {
  return unwrap(
    await api.POST("/api/v1/auth/change-password", {
      body: {
        current_password: currentPassword,
        new_password: newPassword,
      },
    }),
  );
}

export async function verifyMfa(code: string) {
  return unwrap(
    await api.POST("/api/v1/auth/mfa/verify", {
      body: { code },
    }),
  );
}

export async function startMfaSetup() {
  return unwrap(await api.POST("/api/v1/auth/mfa/setup"));
}

export async function enableMfa(code: string) {
  return unwrap(
    await api.POST("/api/v1/auth/mfa/enable", {
      body: { code },
    }),
  );
}
