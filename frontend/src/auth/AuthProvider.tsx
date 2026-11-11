import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, type ReactNode } from "react";

import { ApiRequestError, api, isApiProblem } from "../api/client";
import { unwrap } from "../api/request";
import {
  AuthContext,
  sessionQueryKey,
  type AuthContextValue,
  type SessionState,
} from "./session";

async function fetchSession(): Promise<SessionState | null> {
  const result = await api.GET("/api/v1/auth/session");
  if (result.response.status === 401) {
    return null;
  }
  return unwrap(result);
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: sessionQueryKey,
    queryFn: fetchSession,
    retry: false,
    staleTime: 15_000,
  });

  const value = useMemo<AuthContextValue>(
    () => ({
      session: query.data ?? null,
      isLoading: query.isPending,
      isAuthenticated: Boolean(query.data),
      async login(loginId, password) {
        const data = await unwrap(
          await api.POST("/api/v1/auth/login", {
            body: { login_id: loginId, password },
          }),
        );
        queryClient.setQueryData(sessionQueryKey, data);
        await queryClient.invalidateQueries({ queryKey: ["admin"] });
        return data;
      },
      async logout() {
        const { error, response } = await api.POST("/api/v1/auth/logout");
        if (!response.ok && response.status !== 401) {
          throw new ApiRequestError(
            response.status,
            isApiProblem(error) ? error : undefined,
          );
        }
        queryClient.setQueryData(sessionQueryKey, null);
        queryClient.removeQueries({
          predicate: (candidate) => candidate.queryKey[0] !== "auth",
        });
      },
      setSession(session) {
        queryClient.setQueryData(sessionQueryKey, session);
      },
      async refresh() {
        await query.refetch();
      },
    }),
    [query, queryClient],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
