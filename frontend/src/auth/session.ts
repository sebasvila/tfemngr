import { createContext, useContext } from "react";

import type { components } from "../api/schema";

export type SessionState = components["schemas"]["SessionState"];
export type NextStep = components["schemas"]["NextStep"];
export type UserRead = components["schemas"]["UserRead"];
export type Role = components["schemas"]["Role"];
export type ProfileKind = components["schemas"]["PersonRelationship"];

export const sessionQueryKey = ["auth", "session"] as const;

export function safeNextPath(value: string | null | undefined): string {
  if (value && value.startsWith("/") && !value.startsWith("//")) {
    return value;
  }
  return "/";
}

export function nextStepPath(
  nextStep: NextStep | null | undefined,
  nextPath: string | null | undefined = "/",
): string {
  const destination = (() => {
    switch (nextStep) {
      case "CHANGE_PASSWORD":
        return "/account/password";
      case "MFA_SETUP":
        return "/mfa/setup";
      case "MFA_VERIFY":
        return "/mfa";
      default:
        return "/";
    }
  })();
  const returnTo = safeNextPath(nextPath);
  if (destination === "/") {
    return returnTo;
  }
  if (returnTo === "/") {
    return destination;
  }
  return `${destination}?next=${encodeURIComponent(returnTo)}`;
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

export function isStudent(user: UserRead): boolean {
  return user.roles.includes("STUDENT");
}

export function isTeacher(user: UserRead): boolean {
  return user.roles.some(
    (role) => role === "TEACHER" || role === "VICEDEAN" || role === "DEGREE_COORDINATOR",
  );
}

export function isViceDean(user: UserRead): boolean {
  return user.roles.includes("VICEDEAN");
}

export function isClerk(user: UserRead): boolean {
  return user.roles.some((role) => role === "CLERK_ADMIN" || role === "CLERK_PLAIN");
}

export function canReadSettings(user: UserRead): boolean {
  return user.roles.some((role) => role === "SUPERUSER" || role === "CLERK_ADMIN");
}

export function canCorrectRegistrar(user: UserRead): boolean {
  return user.roles.some((role) => role === "SUPERUSER" || role === "CLERK_ADMIN");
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

export function enabledProfiles(user: UserRead): ProfileKind[] {
  const profiles: ProfileKind[] = [];
  if (user.roles.some((role) => ["SUPERUSER", "CLERK_ADMIN", "CLERK_PLAIN"].includes(role))) {
    profiles.push("STAFF");
  }
  if (user.roles.some((role) => ["VICEDEAN", "DEGREE_COORDINATOR", "TEACHER"].includes(role))) {
    profiles.push("TEACHER");
  }
  if (user.roles.includes("STUDENT")) {
    profiles.push("STUDENT");
  }
  return profiles;
}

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
