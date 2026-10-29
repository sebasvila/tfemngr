import { createContext, useContext } from "react";

import type { components } from "../api/schema";

export type SessionState = components["schemas"]["SessionState"];
export type NextStep = components["schemas"]["NextStep"];
export type UserRead = components["schemas"]["UserRead"];
export type Role = components["schemas"]["Role"];

export const sessionQueryKey = ["auth", "session"] as const;

export function nextStepPath(nextStep: NextStep | null | undefined): string {
  switch (nextStep) {
    case "CHANGE_PASSWORD":
      return "/account/password";
    case "MFA_SETUP":
      return "/account/mfa";
    case "MFA_VERIFY":
      return "/mfa";
    default:
      return "/";
  }
}

export function hasAdminRole(user: UserRead): boolean {
  return user.roles.some((role) => role === "SUPERUSER" || role === "CLERK_ADMIN");
}

export function isSuperuser(user: UserRead): boolean {
  return user.roles.includes("SUPERUSER");
}

export function canReadFoundation(user: UserRead): boolean {
  return user.roles.some(
    (role) => role === "SUPERUSER" || role === "CLERK_ADMIN" || role === "CLERK_PLAIN",
  );
}

export function canManageFoundation(user: UserRead): boolean {
  return hasAdminRole(user);
}

const ROLE_ORDER: Role[] = [
  "SUPERUSER",
  "CLERK_ADMIN",
  "CLERK_PLAIN",
  "VICEDEAN",
  "DEGREE_COORDINATOR",
  "TEACHER",
  "STUDENT",
];

export function primaryRole(user: UserRead): Role | null {
  for (const role of ROLE_ORDER) {
    if (user.roles.includes(role)) {
      return role;
    }
  }
  return null;
}

export type AuthContextValue = {
  session: SessionState | null;
  isLoading: boolean;
  isAuthenticated: boolean;
  login: (loginId: string, password: string) => Promise<SessionState>;
  logout: () => Promise<void>;
  setSession: (session: SessionState) => void;
  refresh: () => Promise<void>;
};

export const AuthContext = createContext<AuthContextValue | null>(null);

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext);
  if (!value) {
    throw new Error("useAuth must be used within AuthProvider");
  }
  return value;
}
