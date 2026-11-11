import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useMemo, type ReactNode } from "react";

import {
  getSession,
  login as loginRequest,
  logout as logoutRequest,
} from "../features/auth/api";
import {
  AuthContext,
  sessionQueryKey,
  type AuthContextValue,
} from "./session";

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: sessionQueryKey,
    queryFn: getSession,
    retry: false,
    staleTime: 15_000,
  });

  const value = useMemo<AuthContextValue>(
    () => ({
      session: query.data ?? null,
      isLoading: query.isPending,
      isAuthenticated: Boolean(query.data),
      async login(loginId, password) {
        const data = await loginRequest(loginId, password);
        queryClient.setQueryData(sessionQueryKey, data);
        await queryClient.invalidateQueries({ queryKey: ["admin"] });
        return data;
      },
      async logout() {
        await logoutRequest();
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
