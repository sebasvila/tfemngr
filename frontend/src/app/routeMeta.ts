import type { SessionState, Role } from "../auth/session";
import type { TranslationKey } from "../i18n/resources";

export type RouteAccess = "public" | "session" | "complete" | readonly Role[];

export type NavGroup = "workspace" | "tfe" | "oversight" | "admin" | "account";

export type RouteMeta = {
  path: string;
  labelKey: TranslationKey;
  access: RouteAccess;
  nav?: {
    group: NavGroup;
    labelKey?: TranslationKey;
    roles?: readonly Role[];
  };
};

export const ROUTE_META: Record<string, RouteMeta> = {
  "/": {
    path: "/",
    labelKey: "nav.home",
    access: "public",
    nav: { group: "workspace" },
  },
  "/login": { path: "/login", labelKey: "auth.signIn", access: "public" },
  "/activate": {
    path: "/activate",
    labelKey: "token.activate.title",
    access: "public",
  },
  "/reset-password": {
    path: "/reset-password",
    labelKey: "token.reset.title",
    access: "public",
  },
  "/forgot-password": {
    path: "/forgot-password",
    labelKey: "forgot.title",
    access: "public",
  },
  "/mfa": { path: "/mfa", labelKey: "mfaVerify.title", access: "session" },
  "/mfa/setup": {
    path: "/mfa/setup",
    labelKey: "mfaSetup.nav",
    access: "session",
  },
  "/account": {
    path: "/account",
    labelKey: "nav.account",
    access: "complete",
    nav: { group: "account", labelKey: "nav.account" },
  },
  "/account/password": {
    path: "/account/password",
    labelKey: "nav.password",
    access: "session",
  },
  "/account/mfa": {
    path: "/account/mfa",
    labelKey: "nav.account",
    access: "complete",
  },
  "/topics": {
    path: "/topics",
    labelKey: "nav.topics",
    access: ["TEACHER", "STUDENT"],
    nav: {
      group: "tfe",
      labelKey: "nav.topics",
      roles: ["TEACHER", "STUDENT"],
    },
  },
  "/requests": {
    path: "/requests",
    labelKey: "nav.requests",
    access: ["TEACHER", "STUDENT"],
    nav: {
      group: "tfe",
      labelKey: "nav.requests",
      roles: ["TEACHER", "STUDENT"],
    },
  },
  "/topics/assigned/requests": {
    path: "/topics/assigned/requests",
    labelKey: "tfe.requests.historyTitle",
    access: ["TEACHER"],
  },
  "/theses-in-progress": {
    path: "/theses-in-progress",
    labelKey: "nav.myTheses",
    access: ["TEACHER"],
    nav: { group: "tfe", labelKey: "nav.myTheses", roles: ["TEACHER"] },
  },
  "/overview": {
    path: "/overview",
    labelKey: "nav.tfeOverview",
    access: [
      "VICEDEAN",
      "DEGREE_COORDINATOR",
      "CLERK_ADMIN",
      "CLERK_PLAIN",
      "SUPERUSER",
    ],
    nav: {
      group: "oversight",
      labelKey: "nav.tfeOverview",
      roles: [
        "VICEDEAN",
        "DEGREE_COORDINATOR",
        "CLERK_ADMIN",
        "CLERK_PLAIN",
        "SUPERUSER",
      ],
    },
  },
  "/committee-defence": {
    path: "/committee-defence",
    labelKey: "nav.committeeDefenceOverview",
    access: ["VICEDEAN", "DEGREE_COORDINATOR", "SUPERUSER"],
    nav: {
      group: "oversight",
      labelKey: "nav.committeeDefenceOverview",
      roles: ["VICEDEAN", "DEGREE_COORDINATOR", "SUPERUSER"],
    },
  },
  "/theses/:thesisId/workspace": {
    path: "/theses/:thesisId/workspace",
    labelKey: "nav.myThesis",
    access: ["STUDENT"],
    nav: { group: "tfe", labelKey: "nav.myThesis", roles: ["STUDENT"] },
  },
  "/my-thesis": {
    path: "/my-thesis",
    labelKey: "nav.myThesis",
    access: ["STUDENT"],
    nav: { group: "tfe", labelKey: "nav.myThesis", roles: ["STUDENT"] },
  },
  "/theses/:thesisId": {
    path: "/theses/:thesisId",
    labelKey: "nav.thesis",
    access: [
      "TEACHER",
      "VICEDEAN",
      "DEGREE_COORDINATOR",
      "STUDENT",
      "CLERK_ADMIN",
      "CLERK_PLAIN",
      "SUPERUSER",
    ],
  },
  "/confidentiality": {
    path: "/confidentiality",
    labelKey: "nav.confidentiality",
    access: ["VICEDEAN", "SUPERUSER"],
    nav: {
      group: "oversight",
      labelKey: "nav.confidentiality",
      roles: ["VICEDEAN", "SUPERUSER"],
    },
  },
  "/registrar": {
    path: "/registrar",
    labelKey: "nav.registrar",
    access: ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"],
    nav: {
      group: "admin",
      labelKey: "nav.registrar",
      roles: ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"],
    },
  },
  "/registrar/imports": {
    path: "/registrar/imports",
    labelKey: "nav.registrarImports",
    access: ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"],
  },
  "/admin/settings": {
    path: "/admin/settings",
    labelKey: "nav.settings",
    access: ["SUPERUSER", "CLERK_ADMIN"],
    nav: {
      group: "admin",
      labelKey: "nav.settings",
      roles: ["SUPERUSER", "CLERK_ADMIN"],
    },
  },
  "/admin/system": {
    path: "/admin/system",
    labelKey: "system.title",
    access: ["SUPERUSER"],
  },
  "/admin/users": {
    path: "/admin/users",
    labelKey: "nav.directory",
    access: "public",
  },
  "/admin/reference": {
    path: "/admin/reference",
    labelKey: "reference.title",
    access: ["SUPERUSER", "CLERK_ADMIN", "CLERK_PLAIN"],
    nav: {
      group: "admin",
      labelKey: "nav.reference",
      roles: ["SUPERUSER", "CLERK_ADMIN", "CLERK_PLAIN"],
    },
  },
  "/admin/slots": {
    path: "/admin/slots",
    labelKey: "slots.title",
    access: ["SUPERUSER", "CLERK_ADMIN"],
    nav: {
      group: "admin",
      labelKey: "nav.slots",
      roles: ["SUPERUSER", "CLERK_ADMIN"],
    },
  },
  "/admin/people": {
    path: "/admin/people",
    labelKey: "directory.title",
    access: ["SUPERUSER", "CLERK_ADMIN", "CLERK_PLAIN"],
    nav: {
      group: "admin",
      labelKey: "nav.directory",
      roles: ["SUPERUSER", "CLERK_ADMIN", "CLERK_PLAIN"],
    },
  },
  "/admin/people-policy": {
    path: "/admin/people-policy",
    labelKey: "people.policy.title",
    access: ["SUPERUSER", "CLERK_ADMIN"],
    nav: {
      group: "admin",
      labelKey: "nav.peoplePolicy",
      roles: ["SUPERUSER", "CLERK_ADMIN"],
    },
  },
  "/my-defence": {
    path: "/my-defence",
    labelKey: "nav.committeeService",
    access: ["TEACHER", "VICEDEAN", "DEGREE_COORDINATOR", "SUPERUSER"],
    nav: {
      group: "tfe",
      labelKey: "nav.committeeService",
      roles: ["TEACHER"],
    },
  },
  "/my-defence/dossier/:attemptId": {
    path: "/my-defence/dossier/:attemptId",
    labelKey: "p35.dossier.title",
    access: ["TEACHER", "VICEDEAN", "DEGREE_COORDINATOR", "SUPERUSER"],
  },
  "/approver/submissions": {
    path: "/approver/submissions",
    labelKey: "nav.approverQueue",
    access: ["TEACHER", "SUPERUSER"],
    nav: {
      group: "tfe",
      labelKey: "nav.approverQueue",
      roles: ["TEACHER"],
    },
  },
  "/approver/submissions/:versionId": {
    path: "/approver/submissions/:versionId",
    labelKey: "p35.approver.reviewTitle",
    access: ["TEACHER", "SUPERUSER"],
  },
  "/submission-versions/:versionId/exceptional-approval": {
    path: "/submission-versions/:versionId/exceptional-approval",
    labelKey: "p35.exceptional.title",
    access: ["VICEDEAN"],
  },
  "/submission-versions/:versionId/access-log": {
    path: "/submission-versions/:versionId/access-log",
    labelKey: "p35.accessLog.title",
    access: ["VICEDEAN", "CLERK_ADMIN", "SUPERUSER"],
  },
  "/scheduling": {
    path: "/scheduling",
    labelKey: "nav.scheduling",
    access: ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"],
    nav: {
      group: "oversight",
      labelKey: "nav.scheduling",
      roles: ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"],
    },
  },
  "/committees": {
    path: "/committees",
    labelKey: "nav.committeeManagement",
    access: ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"],
    nav: {
      group: "oversight",
      labelKey: "nav.committeeManagement",
      roles: ["CLERK_ADMIN", "CLERK_PLAIN", "SUPERUSER"],
    },
  },
  "/committee-review": {
    path: "/committee-review",
    labelKey: "nav.committeeReview",
    access: ["VICEDEAN", "SUPERUSER"],
    nav: {
      group: "oversight",
      labelKey: "nav.committeeReview",
      roles: ["VICEDEAN", "SUPERUSER"],
    },
  },
  "/committee-replacements": {
    path: "/committee-replacements",
    labelKey: "nav.committeeReplacements",
    access: ["CLERK_ADMIN", "SUPERUSER"],
    nav: {
      group: "oversight",
      labelKey: "nav.committeeReplacements",
      roles: ["CLERK_ADMIN", "SUPERUSER"],
    },
  },
  "/admin/outbox": {
    path: "/admin/outbox",
    labelKey: "outbox.title",
    access: ["SUPERUSER", "CLERK_ADMIN"],
    nav: {
      group: "admin",
      labelKey: "nav.outbox",
      roles: ["SUPERUSER", "CLERK_ADMIN"],
    },
  },
  "/admin/evaluation-schemes": {
    path: "/admin/evaluation-schemes",
    labelKey: "p33.schemes.title",
    access: ["SUPERUSER"],
    nav: {
      group: "admin",
      labelKey: "nav.evaluationSchemes",
      roles: ["SUPERUSER"],
    },
  },
};

export function canAccess(
  session: SessionState | null,
  access: RouteAccess,
): boolean {
  if (access === "public") return true;
  if (!session) return false;
  if (access === "session") return true;
  if (session.next_step) return false;
  if (access === "complete") return true;
  return access.some((role) => session.user.roles.includes(role));
}

export function canSeeNav(
  session: SessionState | null,
  meta: RouteMeta,
): boolean {
  if (!meta.nav || !session || session.next_step) return false;
  if (meta.nav.roles && !meta.nav.roles.some((role) => session.user.roles.includes(role))) {
    return false;
  }
  return canAccess(session, meta.access);
}

export function routeLabelKey(path: string): TranslationKey | undefined {
  return ROUTE_META[path]?.labelKey;
}
